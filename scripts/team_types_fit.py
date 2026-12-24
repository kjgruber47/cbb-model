"""Step 1 for team_types_eval.py (Dec 23, 2026): before every game, each team's rating and rank (v1, the live model) and
what kind of team it is from box scores to date. Args: first last season. Writes data/interim/types_A_B.csv.gz.
Per side: rank (1 = best of that day's D-I teams), net, tempo, and from games already played (4+ needed):
  top1 / top2  share of the team's points by its best one / two scorers (games they played, 50%+ of the team's games)
  best         best regular's player rating (points per 40 min, comparable across teams); carry = best minus the others' average
  top5min      share of minutes played by the five most-used players; r3 = share of shots that are threes
  star_out     the top scorer missed the team's last game"""
import json, sys
import numpy as np, pandas as pd
from cbb.evaluate import backtest as bt
from cbb.model import players as pl
from cbb.model.drift import season_start
from cbb.model.ratings import Params, Prior, fit, predict
from dataclasses import replace

a, b = int(sys.argv[1]), int(sys.argv[2])
p = Params(**json.loads(open("src/cbb/model/params.json").read()))
g = bt.d1_games(bt.add_rest(bt.load_games())); st = g.groupby("season").date.apply(season_start)
g["dos"] = (g.date - g.season.map(st)).dt.days.clip(lower=0)
ro = pd.read_csv("data/processed/preseason_features.csv.gz"); prior = Prior.flat(hca=p.hca_prior)
nst = len(pl.STATS); iP, i3, iF = pl.STATS.index("pts"), pl.STATS.index("fg3a"), pl.STATS.index("fga")


def team_feats(pg, prev_tot, lg):
    """{(team_id, game_id): features from that team's earlier games}"""
    out = {}
    for t, x in pg.groupby("team_id", sort=False):
        gm = x[["game_id", "game_date"]].drop_duplicates().sort_values(["game_date", "game_id"]); gid = gm.game_id.to_numpy(); n = len(gid)
        if n < 5: continue
        gi = {k: i for i, k in enumerate(gid)}; ath = x.athlete_id.unique(); ai = {k: i for i, k in enumerate(ath)}; N = len(ath)
        r, c = x.athlete_id.map(ai).to_numpy(), x.game_id.map(gi).to_numpy()
        M = np.zeros((N, n)); M[r, c] = x["min"]; X = np.zeros((N, n, nst)); X[r, c] = x[pl.STATS].to_numpy(float); P = M > 0
        tp = X[:, :, iP].sum(0); cM, cX, cP = M.cumsum(1), X.cumsum(1), P.cumsum(1); cTP = (P * tp).cumsum(1); tm = M.sum(0).cumsum()
        for j in range(4, n):
            k = j - 1; reg = cP[:, k] >= 0.5 * j
            if reg.sum() < 5: continue
            sh = np.where(reg, cX[:, k, iP] / np.maximum(cTP[:, k], 1), 0); o = np.argsort(-sh)
            ms = cM[:, k] / tm[k]; mpg = cM[:, k] / np.maximum(cP[:, k], 1); fga = cX[:, k, iF].sum()
            v = pl._values(cX[:, k], cM[:, k], mpg, ath, prev_tot, lg); big = reg & (mpg >= 20)
            f = {"top1": sh[o[0]], "top2": sh[o[0]] + sh[o[1]], "star_out": bool(~P[o[0], k]), "top5min": np.sort(ms)[::-1][:5].sum(),
                 "r3": cX[:, k, i3].sum() / max(fga, 1), "vbar": (ms * v).sum(), "vtop": v[big].max() if big.any() else np.nan}
            if big.any():
                q = int(np.argmax(np.where(big, v, -1e9))); w = ms.copy(); w[q] = 0; f["carry"] = v[q] - (w * v).sum() / w.sum()
            out[(t, gid[j])] = f
    return out


R = []
for s in range(a - 2, b + 1):
    sg = g[g.season == s].sort_values("date"); teams = np.array(sorted(set(sg.home_id) | set(sg.away_id))); sp = bt.roster_prior(prior, ro, s)
    if s >= a:
        pg = pl.load(s); F = team_feats(pg, pl.totals(pl.load(s - 1)), pl.league_rate(pg))
        for d in sg.date.unique():
            r = fit(sg[sg.date < d], teams, sp, p, as_of=d); t = sg[sg.date == d]; o = predict(r, t, p); ix = r.lookup()
            net = r.O + r.D; rk = pd.Series(-net).rank().to_numpy(); o = o[["game_id", "pred_margin", "home_games", "away_games"]].copy()
            for side, col in (("h", "home_id"), ("a", "away_id")):
                i = t[col].map(ix).to_numpy(); o[side + "_id"] = t[col].to_numpy(); o[side + "_net"] = net[i]; o[side + "_rank"] = rk[i]; o[side + "_tempo"] = r.T[i]
                fs = pd.DataFrame([F.get((int(tid), int(gid)), {}) for tid, gid in zip(t[col], t.game_id)], index=o.index)
                for cc in ("top1", "top2", "star_out", "top5min", "r3", "vbar", "vtop", "carry"): o[f"{side}_{cc}"] = fs[cc] if cc in fs else np.nan
            o["n_teams"] = len(teams); o["season"] = s; o["date"] = d; o["margin"] = t.margin.to_numpy(); o["neutral"] = t.neutral.to_numpy(); R.append(o)
        print(s, sum(len(x) for x in R), flush=True)
    f = fit(sg, teams, sp, replace(p, lam_eff=p.lam_final, lam_tempo=p.lam_final, recency_floor=1.0), as_of=sg.date.max() + pd.Timedelta(days=1)); prior = Prior.from_ratings(f, p)
d = pd.concat(R)
for side in "ha":      # player rating comparable across teams: team net per 40 split by value (as players.season_ratings)
    d[side + "_best"] = d[side + "_vtop"] - d[side + "_vbar"] + d[side + "_net"] * 0.68 / 5
import os; os.makedirs("data/interim", exist_ok=True); d.to_csv(f"data/interim/types_{a}_{b}.csv.gz", index=False)
