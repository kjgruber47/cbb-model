"""Do the league projections hold up? v1 ratings (roster prior) as of Jan 1 / Jan 20 / Feb 10 of 2014-26, rest of each league season vs what happened.
Fit TAU and SD on 2014-19, check on 2020-26. Run: PYTHONPATH=src python scripts/standings_check.py"""
import json
import sys
from dataclasses import replace

import numpy as np
import pandas as pd

from cbb.evaluate.backtest import d1_games, load_games, roster_prior
from cbb.model.drift import season_start
from cbb.model.ratings import Params, Prior, fit, predict
from cbb.paths import PROCESSED, RAW_ESPN
from cbb.predict import leagues as L
from cbb.predict.daily import PARAMS_FILE

OUT = PROCESSED.parent / "interim" / "standings_check.csv.gz"


def build():
    p = Params(**json.loads(open(PARAMS_FILE).read()))
    games = d1_games(load_games())
    roster = pd.read_csv(PROCESSED / "preseason_features.csv.gz")
    starts = games.groupby("season").date.apply(season_start)
    games["dos"] = (games.date - games.season.map(starts)).dt.days.clip(lower=0)
    prior, out = Prior.flat(hca=p.hca_prior), []
    pf = replace(p, lam_eff=p.lam_final, lam_tempo=p.lam_final, recency_floor=1.0, tempo_half_life=None, lam_def=None, lam_ret=0.0)
    for y in range(2012, 2027):
        sg = games[games.season == y].sort_values("date")
        teams = np.array(sorted(set(sg.home_id) | set(sg.away_id)))
        sp = roster_prior(prior, roster, y)
        if y >= 2014:
            s = pd.read_csv(RAW_ESPN / f"mbb_schedule_{y}.csv", low_memory=False).drop_duplicates("game_id", keep="last")
            s = s[L.league_games(s) & s.status_type_completed.eq(True)]
            lg = sg[sg.game_id.isin(s.game_id)].merge(s[["game_id", "home_conference_id"]].rename(columns={"home_conference_id": "conf"}), on="game_id")
            for asof in (f"{y}-01-01", f"{y}-01-20", f"{y}-02-10"):
                d = pd.Timestamp(asof)
                r = fit(sg[sg.date < d], teams, sp, p, as_of=d)
                q = lg.merge(predict(r, lg, p)[["game_id", "pred_margin"]], on="game_id")
                out.append(pd.DataFrame({"season": y, "day": asof[5:], "conf": q.conf, "game_id": q.game_id, "home": q.home_id, "away": q.away_id, "margin": q.margin, "pred": q.pred_margin, "done": q.date < d}))
        prior = Prior.from_ratings(fit(sg, teams, sp, pf, as_of=sg.date.max() + pd.Timedelta(days=1)), p)
        print(y, len(sg), flush=True)
    pd.concat(out).to_csv(OUT, index=False)


def loglik(x, tau, sd):
    """Normal model by league: margin - pred = shift(home) - shift(away) + noise."""
    ll = 0.0
    for _, g in x.groupby(["season", "conf"]):
        t = {k: i for i, k in enumerate(sorted(set(g.home) | set(g.away)))}
        Z = np.zeros((len(g), len(t))); r = np.arange(len(g)); Z[r, g.home.map(t)] = 1; Z[r, g.away.map(t)] = -1
        V = sd**2 * np.eye(len(g)) + tau**2 * Z @ Z.T
        e = (g.margin - g.pred).to_numpy()
        ll += -.5 * (np.linalg.slogdet(V)[1] + e @ np.linalg.solve(V, e))
    return ll


def check(x, tau, sd):
    rows = []
    for (y, a, c), g in x.groupby(["season", "day", "conf"]):
        t = sorted(set(g.home) | set(g.away)); ix = {k: i for i, k in enumerate(t)}
        if len(t) < 6:
            continue
        hw = (g.margin > 0).to_numpy(); h, aw = g.home.map(ix).to_numpy(), g.away.map(ix).to_numpy()
        won = np.bincount(np.where(hw, h, aw), minlength=len(t)); lost = np.bincount(np.where(hw, aw, h), minlength=len(t))
        k = g.done.to_numpy(); w0 = np.bincount(np.where(hw, h, aw)[k], minlength=len(t)); l0 = np.bincount(np.where(hw, aw, h)[k], minlength=len(t))
        z = L.simulate(t, w0, l0, h[~k], aw[~k], g.pred.to_numpy()[~k], sims=4000, tau=tau, sd=sd)
        pct = won / (won + lost); first = pct >= pct.max() - 1e-9
        rows.append(pd.DataFrame({"season": y, "day": a, "conf": c, "wins": z["wins"], "actual": won, "lo": z["lo"], "hi": z["hi"], "share": z["share"], "first": first,
                                  "pit": (z["draws"] < won).mean(0) + .5 * (z["draws"] == won).mean(0), "sdw": z["draws"].std(0)}))
    return pd.concat(rows)


if __name__ == "__main__":
    if "build" in sys.argv or not OUT.exists():
        build()
    x = pd.read_csv(OUT)
    tr, te = x[x.season <= 2019], x[x.season >= 2020]
    for a in ("01-01", "01-20", "02-10"):
        q = tr[(tr.day == a) & ~tr.done]
        g = {(t, s): loglik(q, t, s) for t in (0, 1, 1.5, 2, 2.5, 3, 3.5, 4) for s in (10, 10.5, 11, 11.5)}
        b = max(g, key=g.get)
        q2 = te[(te.day == a) & ~te.done]
        print(a, "best tau, sd on 2014-19:", b, "| 2020-26 log-lik vs tau 0:", round(loglik(q2, *b) - max(loglik(q2, 0, s) for s in (10.5, 11, 11.5)), 1))
    for tau in (0.0, *map(float, [v for v in sys.argv[1:] if v[0].isdigit()] or ["2.5"])):
        r = check(x, tau, L.SD)
        for lab, z in (("2014-19", r[r.season <= 2019]), ("2020-26", r[r.season >= 2020])):
            for a, v in z.groupby("day"):
                print(f"tau {tau} {lab} {a}: teams {len(v)}, wins off by {(v.wins - v.actual).abs().mean():.2f}, inside 10-90% {((v.actual >= v.lo) & (v.actual <= v.hi)).mean():.1%}, "
                      f"pit sd {v.pit.std():.3f} (0.289 ideal), title Brier {((v.share - v['first'])**2).mean():.4f}")
        z = r[(r.day == "01-01") & (r.season >= 2020)]
        print("Jan 1, 2020-26: chance given for at least a share of first, and how often it happened\n", z.assign(b=pd.cut(z.share, [-.01, .02, .1, .25, .5, .75, .9, 1])).groupby("b", observed=True).agg(n=("first", "size"), said=("share", "mean"), happened=("first", "mean")).round(3).to_string())
