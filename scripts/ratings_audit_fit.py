"""Ratings audit, step 1 (Dec 26, 2026): v2's ratings before every game, taken apart. Args: first last season.
-> data/interim/audit_A_B.csv.gz (per game: each side's O, D, T, their preseason values, league averages, prediction)."""
import json, os, sys
from dataclasses import replace
import numpy as np, pandas as pd
from cbb.evaluate import backtest as bt
from cbb.model.drift import season_start
from cbb.model.ratings import Params, Prior, fit, predict

a, b = int(sys.argv[1]), int(sys.argv[2])
cfg = json.loads(open("src/cbb/model/params.json").read()); cfg.update(json.loads(open("src/cbb/model/params_v2.json").read())["spread"]); p = Params(**cfg)
g = bt.d1_games(bt.add_rest(bt.load_games())); st = g.groupby("season").date.apply(season_start); g["dos"] = (g.date - g.season.map(st)).dt.days.clip(lower=0)
ro = pd.read_csv("data/processed/preseason_features.csv.gz"); prior = Prior.flat(hca=p.hca_prior); R = []
for s in range(a - 2, b + 1):
    sg = g[g.season == s].sort_values("date"); teams = np.array(sorted(set(sg.home_id) | set(sg.away_id))); sp = bt.roster_prior(prior, ro, s)
    if s >= a:
        pO, pD, pT = sp.vectors(teams, p)
        for d in sg.date.unique():
            r = fit(sg[sg.date < d], teams, sp, p, as_of=d); t = sg[sg.date == d]; o = predict(r, t, p); ix = r.lookup()
            for side in ("home", "away"):
                i = t[side + "_id"].map(ix).to_numpy()
                for n, v in (("O", r.O), ("D", r.D), ("T", r.T), ("pO", pO), ("pD", pD), ("pT", pT)): o[f"{side[0]}_{n}"] = v[i]
            o["mu"], o["tmu"], o["season"], o["date"], o["dos"] = r.mu, r.tmu, s, d, t.dos.to_numpy(); R.append(o)
        print(s, flush=True)
    f = fit(sg, teams, sp, replace(p, lam_eff=p.lam_final, lam_tempo=p.lam_final, recency_floor=1.0), as_of=sg.date.max() + pd.Timedelta(days=1)); prior = Prior.from_ratings(f, p)
os.makedirs("data/interim", exist_ok=True); pd.concat(R).to_csv(f"data/interim/audit_{a}_{b}.csv.gz", index=False)
