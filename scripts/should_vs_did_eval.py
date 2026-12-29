"""Step 2 of should_vs_did.py: does each part repeat, and does recent form predict the next game beyond v1, v2 and the close?"""
import numpy as np, pandas as pd
t = pd.read_parquet("data/interim/should_did.parquet"); C = ["r", "l3", "l2", "lft", "rest"]; T = t.season <= 2019
t["luck_"] = t.l3 + t.l2 + t.lft; t["luck__a"] = t.l3_a + t.l2_a + t.lft_a
def ols(X, y):
    X = np.column_stack([np.ones(len(y)), X]); b, *_ = np.linalg.lstsq(X, y, rcond=None); e = y - X @ b
    V = np.linalg.inv(X.T @ X); return b[1:], (b / np.sqrt(np.diag(V @ (X.T * e ** 2) @ X @ V)))[1:]
print("1) Repeats? odd games vs even games within a season (teams with 20+ games), correlation: 2012-19 / 2020-26")
q = t[t.groupby(["team", "season"]).game_id.transform("size") >= 20]
for side, sf in (("own offense", ""), ("defense (what opponents did)", "_a")):
    for x in ("r", "l3", "l2", "lft", "rest"):
        out = []
        for m in (True, False):
            z = q[(q.season <= 2019) == m]; p = z.pivot_table(index=["team", "season"], columns=z.n % 2, values=x + sf); out.append(p.corr().iloc[0, 1])
        print(f"   {side:30s} {x:5s} {out[0]:+.2f} / {out[1]:+.2f}")
el = pd.read_csv("data/processed/espn_lines.csv.gz", usecols=["game_id", "close_margin", "open_margin"])
b1 = pd.read_csv("data/backtests/v1.csv.gz", usecols=["game_id", "pred_margin", "margin", "home_games", "away_games", "date"]).rename(columns={"pred_margin": "v1"})
b2 = pd.read_csv("data/backtests/v2.csv.gz", usecols=["game_id", "pred_margin"]).rename(columns={"pred_margin": "v2"})
f = [f"{y}_{N}" for N in (3, 5, 8, 40) for x in C for y in (x, x + "_a", "net_" + x)]
h, a = t[t.side == "home"].set_index("game_id"), t[t.side == "away"].set_index("game_id"); ix = h.index.intersection(a.index)
d = (h.loc[ix, f] - a.loc[ix, f]).mul(h.loc[ix, "poss"] * 0 + 0.69, axis=0); d["season"] = h.loc[ix, "season"]        # per ~69 possessions = points a game
d = d.reset_index().merge(b1, on="game_id").merge(b2, on="game_id").merge(el, on="game_id", how="left")
print("\n2) Next game's miss (points) per 1 pt/game of 'did better than should have' over the last N games. coefficient (t)")
for N in (3, 5, 8, 40):
    for who in ("v1", "v2", "close_margin"):
        for nm, m in (("2012-19", d.season <= 2019), ("2020-26", d.season >= 2020)):
            z = d[m].dropna(subset=[who, f"net_r_{N}", f"net_rest_{N}"]); y = (z.margin - z[who]).to_numpy()
            b, s = ols(z[[f"net_r_{N}"]].to_numpy(), y); bb, ss = ols(z[[f"net_{x}_{N}" for x in ("l3", "l2", "lft", "rest")]].to_numpy(), y)
            print(f"   last {N:2d} {who[:5]:5s} {nm} n {len(z):6d} | all {b[0]:+.3f} ({s[0]:+.1f}) | threes {bb[0]:+.3f} ({ss[0]:+.1f}) twos {bb[1]:+.3f} ({ss[1]:+.1f}) FT {bb[2]:+.3f} ({ss[2]:+.1f}) rest {bb[3]:+.3f} ({ss[3]:+.1f})")
d.to_parquet("data/interim/should_did_games.parquet", index=False)
