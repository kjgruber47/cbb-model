"""Luck fade, narrowing it down, step 3: the filters picked on 2012-19 (luck_filter_train.py), on 2019-20 to 2025-26 and at real NY prices.
  A gap 4+ and v2 3+ pts on the unlucky side | B gap 4+ and the lucky team's OWN hot threes 4+ / 6+ pts a game better | C expected cover (regression fitted on 2012-19) at least x"""
import numpy as np, pandas as pd
from cbb.fetch.odds_api import NY_BOOKS
d0 = pd.read_parquet("data/interim/luck_rows.parquet").dropna(subset=["luck"]); d0["adj"] = d0.adj_b.fillna(0); d0["b2b"] = (d0.away_rest == 1).astype(int) - (d0.home_rest == 1).astype(int)
F = ["t_own", "t_opp", "f_own", "f_opp", "w_own", "w_opp", "adj", "b2b"]
def ols(X, y):
    b, *_ = np.linalg.lstsq(X, y, rcond=None); e = y - X @ b; V = np.linalg.inv(X.T @ X); return b, b / np.sqrt(np.diag(V @ (X.T * e ** 2) @ X @ V))
tr = d0[d0.season.between(2013, 2019)].dropna(subset=["close_margin", "v2"]); X = lambda q, ln: np.column_stack([q[F].to_numpy(float), (q.v2 - q[ln]).to_numpy(float)])
B, tt = ols(X(tr, "close_margin"), (tr.margin - tr.close_margin).to_numpy()); te = d0[d0.season.between(2020, 2026)].dropna(subset=["close_margin", "v2"]); B2, t2 = ols(X(te, "close_margin"), (te.margin - te.close_margin).to_numpy())
print("close's miss, coefficients 2012-19 -> 2020-26:", " ".join(f"{n} {x:+.3f}({a:+.1f}) -> {z:+.3f}({c:+.1f})" for n, x, a, z, c in zip(F + ["v2-line"], B, tt, B2, t2)))
def prep(q, ln):
    q = q.copy(); q["s"] = -np.sign(q.luck); q["g"] = q.luck.abs(); q["v2e"] = q.s * (q.v2 - q[ln]); q["own"] = -q.s * q.t_own; q["two"] = q.s * (q.w_own - q.w_opp); q["E"] = q.s * (X(q, ln) @ B); q["r"] = q.s * (q.margin - q[ln]); q["ab"] = q.s * q.adj; return q
def rec(x):
    w, l = int((x.r > 0).sum()), int((x.r < 0).sum()); o = f"{w}-{l} {100*w/max(w+l,1):.1f}%"
    return o + (f" ret {100*x.ret.mean():+.1f}%(se {100*x.ret.std()/max(len(x),1)**.5:.1f}) lv {x.lv.mean():+.2f}" if "ret" in x else "") + f" [{len(x)/x.season.nunique():.0f}/season]"
R = [("all 4+", lambda q: q.g >= 4), ("A v2 1.5+", lambda q: (q.g >= 4) & (q.v2e >= 1.5)), ("A v2 3+", lambda q: (q.g >= 4) & (q.v2e >= 3)), ("B own threes 4+", lambda q: (q.g >= 4) & (q.own >= 4)), ("B own threes 6+", lambda q: (q.g >= 4) & (q.own >= 6)),
     ("two 1+", lambda q: (q.g >= 4) & (q.two >= 1)), ("absences .5+", lambda q: (q.g >= 4) & (q.ab >= .5)), ("C E 1+", lambda q: (q.g >= 4) & (q.E >= 1)), ("C E 1.5+", lambda q: (q.g >= 4) & (q.E >= 1.5)), ("C E 2+", lambda q: (q.g >= 4) & (q.E >= 2)), ("C E 2.5+", lambda q: (q.g >= 4) & (q.E >= 2.5)),
     ("gap<2, v2 3+ (no luck)", lambda q: (q.g < 2) & (q.v2e >= 3)), ("gap<2, E 1.5+", lambda q: (q.g < 2) & (q.E >= 1.5))]
if __name__ == "__main__":
    a, b = prep(tr, "close_margin"), prep(te, "close_margin"); print("\nvs the close: 2012-19 (picked here) | 2020-26 (test)")
    for n, f in R: print(f"  {n:24s} {rec(a[f(a)]):32s} | {rec(b[f(b)])}")
    q = b[(b.g >= 4) & (b.E >= 1.5)]; print("  C 1.5+ by season", " ".join(f"{s}:{int((x.r>0).sum())}-{int((x.r<0).sum())}" for s, x in q.groupby("season")))
    raw = pd.read_csv("/home/claude/work/oa_hist_matched.csv.gz", low_memory=False, usecols=["game_id", "snap", "tip", "book_key", "home_spread", "home_price", "away_price"]); raw = raw[raw.book_key.isin(NY_BOOKS)]
    raw["snap"], raw["tip"] = pd.to_datetime(raw.snap, utc=True, format="mixed"), pd.to_datetime(raw.tip, utc=True, format="mixed"); et = raw.snap.dt.tz_convert("America/New_York"); raw["day"] = et.dt.strftime("%Y-%m-%d"); raw = raw[(raw.snap < raw.tip) & et.dt.hour.between(9, 13)]
    ny = set(pd.read_csv("data/external/ny_teams.csv").team_id); g = d0[~(d0.home_id.isin(ny) | d0.away_id.isin(ny))].dropna(subset=["close_margin", "v2"]); r = raw.merge(g, on="game_id"); r = r[r.day == r.date]
    r["s"] = -np.sign(r.luck); r["pr"] = pd.Series(np.where(r.s > 0, r.home_price, r.away_price)).fillna(-110).to_numpy(); r = r[r.pr.between(-135, 130)]; r["sc"] = r.s * r.home_spread + np.where(r.pr < 0, r.pr + 110, r.pr - 90) / 20
    f = r.sort_values("sc").groupby("game_id").last().reset_index(); f["line"] = -f.home_spread; f = prep(f, "line"); pay = np.where(f.pr < 0, 100 / -f.pr, f.pr / 100); f["ret"] = np.where(f.r > 0, pay, np.where(f.r < 0, -1, 0)); f["lv"] = f.s * (f.close_margin - f.line)
    print("\nBest NY line 11 am, 2023-24 to 2025-26")
    for n, h in R: q = f[h(f)]; print(f"  {n:24s} {rec(q)} | " + " ".join(f"{s}: {int((x.r>0).sum())}-{int((x.r<0).sum())} {100*x.ret.mean():+.0f}%" for s, x in q.groupby("season")))
    f.to_parquet("data/interim/luck_filter_bets.parquet", index=False)
