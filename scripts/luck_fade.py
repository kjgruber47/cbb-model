"""Fade the luckier shooting team (Dec 29, 2026): strictly pregame version, all seasons + this one (unseen), and real NY prices.
luck = average over the team's games so far of points per 69 possessions from threes and free throws made above the shooter's own rate
before that game (shrunk to LAST season's league rate; 250 / 100 attempts), own minus opponents'. gap = home luck - away luck. 3+ games each."""
import sys
import numpy as np, pandas as pd
from cbb.evaluate import paper as P
K = {"3": (3, 250), "f": (1, 100)}

def luck(G: pd.DataFrame) -> pd.DataFrame:
    T = []
    for s, o in (("home", "away"), ("away", "home")):
        T.append(pd.DataFrame({"game_id": G.game_id, "season": G.season, "date": G.date, "side": s, "team": G[f"{s}_id"], "opp": G[f"{o}_id"], "poss": G.poss,
                               "m3": G[f"{s}_fg3m"], "a3": G[f"{s}_fg3a"], "mf": G[f"{s}_ftm"], "af": G[f"{s}_fta"]}))
    t = pd.concat(T).sort_values(["team", "season", "date", "game_id"]).reset_index(drop=True); t["x"] = 0.0
    for q, (pts, k) in K.items():
        lg = t.groupby("season")[[f"m{q}", f"a{q}"]].sum(); r = (lg[f"m{q}"] / lg[f"a{q}"]).shift().bfill(); base = t.season.map(r)
        ex = t[f"m{q}"] - t[f"a{q}"] * base; c = [t.team, t.season]; att = t[f"a{q}"]
        t["x"] += 69 * pts * (ex - att * (ex.groupby(c).cumsum() - ex) / (att.groupby(c).cumsum() - att + k)) / t.poss
    t = t.merge(t[["game_id", "team", "x"]].rename(columns={"team": "opp", "x": "xo"}), on=["game_id", "opp"]).sort_values(["team", "season", "date", "game_id"])
    t["net"] = t.x - t.xo; c = t.groupby(["team", "season"]).net; t["n"] = c.cumcount(); t["luck"] = (c.cumsum() - t.net) / t.n.where(t.n >= 3)
    return t

if __name__ == "__main__":
    b = ["pts", "fg3m", "fg3a", "ftm", "fta"]
    G = pd.read_csv("data/processed/games.csv.gz", usecols=["game_id", "season", "game_date", "home_id", "away_id", "home_team", "away_team", "poss", "poss_ok", "home_d1", "away_d1", "margin", "neutral"] + [f"{s}_{x}" for s in ("home", "away") for x in b])
    cur = sys.argv[1] if len(sys.argv) > 1 else None     # this season, from cbb.build.games.build_season(2027)
    if cur: G = pd.concat([G[G.season < 2027], pd.read_csv(cur)[G.columns]])
    last = set(G[(G.season == 2026) & G.home_d1].home_id) | set(G[(G.season == 2026) & G.away_d1].away_id)
    G["date"] = G.game_date.astype(str).str[:10]
    ok = np.where(G.season < 2027, G.home_d1.astype(bool) & G.away_d1.astype(bool), G.home_id.isin(last) & G.away_id.isin(last)); G = G[ok & (G.poss > 40)]
    t = luck(G); h, a = t[t.side == "home"].set_index("game_id"), t[t.side == "away"].set_index("game_id")
    g = G.set_index("game_id")[["season", "date", "margin", "home_id", "away_id", "home_team", "away_team", "neutral"]].join(h.luck.rename("lh")).join(a.luck.rename("la")).reset_index(); g["gap"] = g.lh - g.la
    g.to_parquet("data/interim/luck_gap.parquet", index=False)
    el = pd.read_csv("data/processed/espn_lines.csv.gz", usecols=["game_id", "close_margin", "open_margin"]); el = el[~el.game_id.isin(set(pd.read_csv("data/processed/line_conflicts.csv").game_id))]
    def rec(q, ln="close_margin"):
        r = -np.sign(q.gap) * (q.margin - q[ln]); w, l = int((r > 0).sum()), int((r < 0).sum()); return f"{w}-{l} {100*w/max(w+l,1):.1f}%"
    z = g[g.season < 2027].merge(el, on="game_id").dropna(subset=["gap", "close_margin"]); print("sd", round(z.gap.std(), 2), "share 6+", round((z.gap.abs() >= 6).mean(), 3))
    for nm, m in (("2012-19", z.season <= 2019), ("2020-26", z.season >= 2020)):
        q = z[m]; print(nm, "vs close", " | ".join(f"{lo}-{hi} {rec(q[q.gap.abs().between(lo, hi, inclusive='left')])}" for lo, hi in ((0, 2), (2, 4), (4, 6), (6, 8), (8, 99), (4, 99), (6, 99))))
    q = z[z.gap.abs() >= 6]; print("6+ by season", " ".join(f"{s}:{rec(x)}" for s, x in q.groupby("season")))
    L = P.dk_lines(); print(list(L.columns)); q = g[g.season == 2027].dropna(subset=["gap"]).merge(L, on="game_id", suffixes=("", "_dk")); print("this season games", len(q), q.date.min(), q.date.max())
    q["cmp"] = q.close_margin
    for ln in [c for c in ("open_margin", "close_margin") if c in q]:
        k = q.dropna(subset=[ln, "close_margin"]); print("2027 vs DK", ln, " | ".join(f"{lo}-{hi} {rec(k[k.gap.abs().between(lo, hi, inclusive='left')], ln)}" for lo, hi in ((0, 2), (2, 4), (4, 6), (6, 8), (8, 99), (4, 99), (6, 99))),
              "| line value 6+", round((-np.sign(k.gap) * (k.close_margin - k[ln]))[k.gap.abs() >= 6].mean(), 2))
