"""Ratings audit, step 2 (Dec 26, 2026): what is left in v2's misses? miss = result - prediction; mkt = closing line - prediction (far less
noise: what the market knows and we don't). Train 2012-19 | test 2020-26; t in brackets, by day clusters.  python scripts/ratings_audit.py"""
import numpy as np
import pandas as pd

g = pd.read_csv("data/processed/games.csv.gz", low_memory=False, usecols=["game_id", "home_id", "away_id", "neutral", "conference_game", "margin", "poss", "minutes", "home_pts", "away_pts", "tempo40"])
el = pd.read_csv("data/processed/espn_lines.csv.gz", usecols=["game_id", "close_margin", "close_total"])
d = pd.concat([pd.read_csv(f"data/interim/audit_{a}.csv.gz") for a in ("2012_2019", "2020_2026")]).merge(g, on="game_id").merge(el, on="game_id", how="left")
cf = []
for y in range(2012, 2027):
    s = pd.read_csv(f"data/raw/espn/mbb_schedule_{y}.csv", low_memory=False, usecols=["game_id", "home_conference_id", "away_conference_id"]).drop_duplicates("game_id"); cf.append(s)
d = d.merge(pd.concat(cf).drop_duplicates("game_id"), on="game_id", how="left")
d["miss"], d["mkt"], d["month"] = d.margin - d.pred_margin, d.close_margin - d.pred_margin, d.date.str[5:7].astype(int); d["site"] = (~d.neutral.astype(bool)).astype(float)
SPL = (("train", d.season <= 2019), ("test", d.season >= 2020))


def ols(x, F, y):
    x = x.dropna(subset=F + [y]); X = np.column_stack([np.ones(len(x))] + [x[f] for f in F]).astype(float); Y = x[y].to_numpy(float); A = np.linalg.inv(X.T @ X); b = A @ (X.T @ Y); r = Y - X @ b
    S = pd.DataFrame(X * r[:, None]).groupby(x.date.to_numpy()).sum().to_numpy(); return b, b / np.sqrt(np.diag(A @ (S.T @ S) @ A)), len(x)


def show(lab, F, sub=None, ys=("miss", "mkt")):
    print(lab)
    for y in ys:
        for nm, k in SPL:
            b, t, n = ols(d[k & (sub if sub is not None else True)], F, y); print(f"   {y:4s} {nm:5s} n={n:6d}  " + "  ".join(f"{f} {b[i + 1]:+.3f} ({t[i + 1]:+.1f})" for i, f in enumerate(F)) + f"  const {b[0]:+.2f} ({t[0]:+.1f})")


if __name__ == "__main__":
    print("1. home court by season: average miss at true home games (0 = the fixed 3.3 pts is right)"); h = d[d.site == 1].groupby("season")[["miss", "mkt"]].mean().round(2); print(h.T.to_string())
    d["ho"], d["hd"], d["ao"], d["ad"] = d.h_O, d.h_D, d.a_O, d.a_D
    show("2. do the four parts deserve the weight they get (0 = yes)", ["ho", "hd", "ao", "ad"])
    d["ix"] = (d.h_O * -d.a_D - d.a_O * -d.h_D) / 100 * d.pred_poss / 100 * 1.0      # extra margin if offense x defense multiplied
    d["big"] = d.pred_margin * d.pred_margin.abs() / 10
    show("3. multiplying offense and defense instead of adding (1 = multiply), and mismatches", ["ix", "big", "pred_margin"])
    d["chg"] = (d.h_O + d.h_D - d.h_pO - d.h_pD) - (d.a_O + d.a_D - d.a_pO - d.a_pD); d["pre"] = d.h_pO + d.h_pD - d.a_pO - d.a_pD
    d["chg"] *= .68; d["pre"] *= .68
    for nm, m in (("Nov", [11]), ("Dec", [12]), ("Jan-Mar", [1, 2, 3])): show(f"4. {nm}: rating change since preseason vs the preseason part (+ on change = we react too slowly)", ["chg", "pre"], d.month.isin(m))
    # 5 conference: how far each side's conference mates have beaten our predictions in earlier non-league games this season
    L = pd.concat([pd.DataFrame({"season": d.season, "date": d.date, "gid": d.game_id, "team": d[s + "_id"], "conf": d[f"{s}_conference_id"], "opp": d[f"{o}_conference_id"], "m": q * d.miss}) for s, o, q in (("home", "away", 1), ("away", "home", -1))])
    N = L[(L.conf != L.opp) & L.m.notna()].groupby(["season", "conf", "date"]).m.agg(["sum", "size"]).reset_index().sort_values("date"); N["cs"] = N.groupby(["season", "conf"])["sum"].cumsum() - N["sum"]; N["cn"] = N.groupby(["season", "conf"])["size"].cumsum() - N["size"]
    a = pd.merge_asof(L.assign(dt=pd.to_datetime(L.date)).sort_values("dt"), N.assign(dt=pd.to_datetime(N.date), S=N.cs + N["sum"], C=N.cn + N["size"])[["season", "conf", "dt", "S", "C"]].sort_values("dt"), on="dt", by=["season", "conf"], allow_exact_matches=False)
    a["cm"] = (a.S / (a.C + 40)).fillna(0); a = a.set_index(["gid", "team"]).cm; a = a[~a.index.duplicated()]
    d["confdiff"] = a.reindex(list(zip(d.game_id, d.home_id))).to_numpy() - a.reindex(list(zip(d.game_id, d.away_id))).to_numpy(); d["nonleague"] = d.home_conference_id != d.away_conference_id
    show("5. conference mates' results so far (non-league games; + = whole leagues are mis-rated)", ["confdiff"], d.nonleague)
    # 6 tempo
    d["tm"] = d.tempo40 - d.pred_poss; d["th"], d["ta"], d["tt"], d["tlow"] = d.h_T, d.a_T, d.h_T * d.a_T, np.minimum(d.h_T, d.a_T)
    show("6. pace: does each team's tempo carry full weight; does the slower team decide", ["th", "ta", "tlow"], ys=("tm",)); d["bl"] = d.pred_margin.abs(); show("   pace and mismatches", ["bl"], ys=("tm",))
    # 7 the two teams' scoring in one game
    ph, pa = 100 * d.home_pts / d.poss, 100 * d.away_pts / d.poss; eh = ph - (d.mu + d.h_O - d.a_D + 2.4 * d.site); ea = pa - (d.mu + d.a_O - d.h_D - 2.4 * d.site)
    for nm, k in SPL: print("7. correlation of the two teams' scoring misses in the same game", nm, round(np.corrcoef(eh[k & eh.notna() & ea.notna()], ea[k & eh.notna() & ea.notna()])[0, 1], 3), "sd", round(eh[k].std(), 1))
    # 8 recent form
    M = L.dropna(subset=["m"]).sort_values(["team", "season", "date"]); q = M.groupby(["team", "season"]).m; M["l1"], M["l3"] = q.shift(1), q.transform(lambda v: v.shift(1).rolling(3).mean()); M["old"] = q.transform(lambda v: v.shift(4).expanding(4).mean())
    M = M.set_index(["gid", "team"]); M = M[~M.index.duplicated()]
    for c in ("l1", "l3", "old"): d[c + "d"] = M[c].reindex(list(zip(d.game_id, d.home_id))).to_numpy() - M[c].reindex(list(zip(d.game_id, d.away_id))).to_numpy()
    show("8. recent form: last 3 games' misses vs older ones", ["l3d", "oldd"])
