"""Which shot zones can be trusted? ESPN's shot distances come from each arena's scorer. For every zone definition: (1) how well a team's share at home matches its
share on the road, (2) error on held-out games of offense + defense + home, with and without an arena effect shared by both teams.
Run: PYTHONPATH=src python scripts/zone_check.py /path/to/play_by_play_2027.parquet"""
import sys

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

d = pq.ParquetFile(sys.argv[1]).read(columns=["game_id", "team_id", "home_team_id", "away_team_id", "is_field_goal", "is_made_shot", "text", "shot_distance"]).to_pandas()
s = pd.read_csv(sys.argv[2], low_memory=False, usecols=["game_id", "neutral_site"]).drop_duplicates("game_id").set_index("game_id").neutral_site
f = d[d.is_field_goal.fillna(False).astype(bool)].copy(); t = f.text.fillna("").str.lower()
three, lab, D = t.str.contains("three point"), t.str.contains("layup|dunk|tip"), f.shot_distance
f["m"] = f.is_made_shot.fillna(False).astype(int); f["neutral"] = f.game_id.map(s).fillna(False).astype(bool); two = ~three
Z = {"three": three, "label: layup/dunk/tip": lab & two, "label: other two": two & ~lab, "<=4 ft": two & (D <= 4), "<=6 ft": two & (D <= 6), "<=8 ft": two & (D <= 8),
     "<=10 ft": two & (D <= 10), "5-10 ft": two & D.between(5, 10), "7-10+": two & (D > 6), "10+ ft two": two & (D > 10),
     "layup/dunk/tip or <=4": two & (lab | (D <= 4)), "layup/dunk/tip or <=4, else <=10": two & ~lab & (D > 4) & (D <= 10)}
teams = sorted(set(f.home_team_id) | set(f.away_team_id)); ix = {k: i for i, k in enumerate(teams)}; n = len(teams)


def frame(num, den):
    q = pd.DataFrame({"g": f.game_id, "t": f.team_id, "h": f.home_team_id, "a": f.away_team_id, "neu": f.neutral, "x": num.astype(int), "n": den.astype(int)})
    r = q.groupby(["g", "t", "h", "a", "neu"], as_index=False).agg(x=("x", "sum"), n=("n", "sum"))
    return r[(r.n > 0) & ((r.t == r.h) | (r.t == r.a))]


def design(r):
    X = np.zeros((len(r), 3 * n + 1)); i = np.arange(len(r)); opp = np.where(r.t == r.h, r.a, r.h)
    X[i, r.t.map(ix)] = 1; X[i, n + pd.Series(opp).map(ix).to_numpy()] = 1; ok = ~r.neu.to_numpy()
    X[i[ok], 2 * n + r.h.map(ix).to_numpy()[ok]] = 1; X[:, -1] = np.where(r.neu, 0, np.where(r.t == r.h, 1, -1))
    return X


def fit(X, y, w, lam, arena):
    A = X.T @ (X * w[:, None]); k = np.arange(3 * n); A[k, k] += np.r_[np.full(2 * n, lam), np.full(n, arena)]; A[-1, -1] += 1e-6
    return np.linalg.solve(A, X.T @ (w * y))


games = np.array(sorted(f.game_id.unique())); fold = dict(zip(games, np.random.default_rng(0).integers(0, 5, len(games))))
for name, num, den in [(k, v, np.ones(len(f), bool)) for k, v in Z.items()] + [("FG% " + k, v & (f.m == 1), v) for k, v in Z.items() if k in ("three", "<=4 ft", "label: layup/dunk/tip", "10+ ft two", "5-10 ft", "label: other two")]:
    r = frame(num, den); mu = r.x.sum() / r.n.sum(); w = (r.n / r.n.mean()).to_numpy(float); y = (r.x / r.n - mu).to_numpy(float); X = design(r); k = r.g.map(fold).to_numpy()
    home, road = r[r.t == r.h].groupby("t")[["x", "n"]].sum(), r[r.t == r.a].groupby("t")[["x", "n"]].sum(); j = (home.x / home.n)[home.n > 60].to_frame("h").join((road.x / road.n)[road.n > 60].rename("a"), how="inner")
    base = np.average(y ** 2, weights=w); out = []
    for lam in (3, 10, 30):
        for ar in (1e9, 30, 10, 5, 2):
            e = np.zeros(len(r))
            for q in range(5):
                b = fit(X[k != q], y[k != q], w[k != q], lam, ar); e[k == q] = y[k == q] - X[k == q] @ b
            out.append((1 - np.average(e ** 2, weights=w) / base, lam, ar))
    no, yes = max(o for o in out if o[2] == 1e9), max(o for o in out if o[2] < 1e9)
    b = fit(X, y, w, yes[1], yes[2])
    print(f"{name:34s} avg {mu:.3f} | home vs road {j.h.corr(j.a):.2f} | explained on held-out games: {no[0]:.3f} (ridge {no[1]}) -> with arena {yes[0]:.3f} (ridge {yes[1]}, arena {yes[2]}) | sd offense {b[:n].std():.3f} defense {b[n:2*n].std():.3f} arena {b[2*n:3*n].std():.3f}", flush=True)
