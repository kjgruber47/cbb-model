"""Luck fade, narrowing it down, step 2: look for filters on 2012-13 to 2018-19 ONLY (vs the closing line)."""
import numpy as np, pandas as pd
d = pd.read_parquet("data/interim/luck_rows.parquet"); d = d[d.season.between(2013, 2019)].dropna(subset=["close_margin", "luck", "v2"]).copy()
s = -np.sign(d.luck); d["s"], d["g"] = s, d.luck.abs(); d["r"] = s * (d.margin - d.close_margin)
d["v2e"], d["v1e"] = s * (d.v2 - d.close_margin), s * (d.v1 - d.close_margin); d["sp"] = -s * d.close_margin; d["absn"] = s * d.adj_b.fillna(0)
d["month"] = d.date.str[5:7].astype(int); d["own"] = -s * d.t_own; d["opp"] = s * d.t_opp; d["ft"] = -s * (d.f_own - d.f_opp); d["two"] = s * (d.w_own - d.w_opp)
rb = (d.home_rest == 1).astype(int) - (d.away_rest == 1).astype(int); d["b2b"] = s * -rb
def rec(x): w, l = int((x.r > 0).sum()), int((x.r < 0).sum()); return f"{w}-{l} {100*w/max(w+l,1):.1f}%"
q = d[d.g >= 4]; print("base 4+", rec(q), "avg cover margin", round(q.r.mean(), 2))
cuts = {"g": [4, 5, 6, 8, 10, 99], "v2e": [-99, -3, -1.5, 0, 1.5, 3, 99], "v1e": [-99, -3, -1.5, 0, 1.5, 3, 99], "sp": [-99, -12, -5, 0, 5, 12, 99], "absn": [-99, -.5, -.05, .05, .5, 99], "n": [2, 5, 8, 12, 18, 99], "own": [-99, 0, 2, 4, 6, 99],
        "opp": [-99, 0, 2, 4, 6, 99], "ft": [-99, -1, 0, 1, 2, 99], "two": [-99, -4, -1, 1, 4, 99], "b2b": [-2, -.5, .5, 2], "month": [0, 1, 2, 3, 10, 11, 12]}
for c, k in cuts.items(): print(f"  {c:6s}", " | ".join(f"{i.left:g}..{i.right:g} {rec(x)} {x.r.mean():+.2f}" for i, x in q.groupby(pd.cut(q[c], k)) if len(x)))
q2 = q.copy(); print("  site", {k: rec(x) for k, x in q2.groupby(np.where(q2.neutral.astype(bool), "neutral", np.where(q2.s > 0, "home", "away")))}, "conf", {k: rec(x) for k, x in q2.groupby("conference_game")})
def ols(X, y):
    X = np.column_stack([np.ones(len(y)), X]); b, *_ = np.linalg.lstsq(X, y, rcond=None); e = y - X @ b; V = np.linalg.inv(X.T @ X); return b, b / np.sqrt(np.diag(V @ (X.T * e ** 2) @ X @ V))
# every game, home view: what predicts the close's miss?
e = pd.read_parquet("data/interim/luck_rows.parquet"); e = e[e.season.between(2013, 2019)].dropna(subset=["close_margin", "luck", "v2"]); e["adj"] = e.adj_b.fillna(0); e["b2b"] = (e.away_rest == 1).astype(int) - (e.home_rest == 1).astype(int)
e["v2d"] = e.v2 - e.close_margin; y = (e.margin - e.close_margin).to_numpy()
for f in (["t_own", "t_opp", "f_own", "f_opp"], ["t_own", "t_opp", "f_own", "f_opp", "w_own", "w_opp"], ["t_own", "t_opp", "f_own", "f_opp", "w_own", "w_opp", "v2d", "adj", "b2b"], ["luck", "v2d", "adj", "b2b"]):
    b, t = ols(e[f].to_numpy(float), y); print("  close's miss:", " ".join(f"{n} {x:+.3f}({w:+.1f})" for n, x, w in zip(["const"] + f, b, t)))
