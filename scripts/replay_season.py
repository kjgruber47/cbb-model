"""Replay the current season walk-forward with a given model config and score it against
our own DraftKings open/close snapshots (Dec 2026, v2 research).

    PYTHONPATH=src python scripts/replay_season.py v1            # params.json as is
    PYTHONPATH=src python scripts/replay_season.py v2 --luck-3p 0.5 --rest-b2b 1.2

Same procedure as live: roster prior for 2027 (data/external/preseason/prior_2027.csv),
D-I = last season's D-I plus teams with 10+ scheduled games, refit each game day on
earlier games only. Writes data/backtests/replay_2027_<tag>.csv.gz.
"""
import argparse
import json
from dataclasses import replace

import numpy as np
import pandas as pd

from cbb.evaluate import backtest as bt
from cbb.evaluate import paper
from cbb.model.ratings import Params
from cbb.paths import BACKTESTS
from cbb.predict.daily import PARAMS_FILE, d1_teams, with_roster_prior

ap = argparse.ArgumentParser()
ap.add_argument("tag")
ap.add_argument("--luck-3p", type=float, default=0.0)
ap.add_argument("--luck-ft", type=float, default=0.0)
ap.add_argument("--rest-b2b", type=float, default=0.0)
ap.add_argument("--lam-tempo", type=float)
ap.add_argument("--recency-floor", type=float)
ap.add_argument("--tempo-half-life", type=float)
a = ap.parse_args()
p = replace(Params(**json.loads(PARAMS_FILE.read_text())), luck_3p=a.luck_3p, luck_ft=a.luck_ft, rest_b2b=a.rest_b2b)
if a.lam_tempo is not None:
    p = replace(p, lam_tempo=a.lam_tempo)
if a.recency_floor is not None:
    p = replace(p, recency_floor=a.recency_floor)
if a.tempo_half_life is not None:
    p = replace(p, tempo_half_life=a.tempo_half_life)

games = bt.add_rest(bt.load_games())
last_d1 = set(games[(games.season == 2026) & games.home_d1].home_id) | set(games[(games.season == 2026) & games.away_d1].away_id)
d1 = d1_teams(2027, last_d1)
cur = games.season == 2027
games.loc[cur, "home_d1"] = games.loc[cur, "home_id"].isin(d1)
games.loc[cur, "away_d1"] = games.loc[cur, "away_id"].isin(d1)

orig = bt.roster_prior
bt.roster_prior = lambda base, data, season: with_roster_prior(base, 2027) if season == 2027 else orig(base, data, season)
roster = pd.read_csv("data/processed/preseason_features.csv.gz")
preds = bt.run(games, [2027], p, verbose=False, roster=roster)
d = bt.attach(preds, games)
d.to_csv(BACKTESTS / f"replay_2027_{a.tag}.csv.gz", index=False)

# score vs DraftKings (canonical orientation)
L = paper.dk_lines()
cn = paper.canonical([2027])[["game_id", "c_home", "c_away"]]
x = d.merge(cn, on="game_id").merge(L, on="game_id")
flip = x.home_id == x.c_away
for c in ("pred_margin", "margin"):
    x.loc[flip, c] = -x.loc[flip, c]
x = x[(x.home_id == x.c_home) | flip]
x = x[x.date >= "2026-11-06"]
c = x.dropna(subset=["close_margin", "pred_margin", "margin"])
gap = (c.margin - c.pred_margin).abs().mean() - (c.margin - c.close_margin).abs().mean()
print(f"[{a.tag}] games {len(c)}  model extra error vs DraftKings close {gap:+.3f} pts/game")
y = c.dropna(subset=["open_margin"])
y = y[(y.open_margin != 0) & (np.minimum(y.home_games, y.away_games) >= 4)]
side = np.sign(y.pred_margin - y.open_margin)
edge = (y.pred_margin - y.open_margin).abs()
k = (edge >= 5) & ((side * np.sign(y.open_margin)) < 0)
y, side = y[k], side[k]
res = np.sign(y.margin - y.open_margin) * side
clv = side * (y.close_margin - y.open_margin)
w, l = int((res > 0).sum()), int((res < 0).sum())
print(f"[{a.tag}] rule-type plays vs DraftKings opener (Nov 6 on): {len(y)}  {w}-{l}  line value {clv.mean():+.2f}")
t = c.dropna(subset=["close_total", "pred_total"])
print(f"[{a.tag}] totals extra error vs DraftKings close {(t.total - t.pred_total).abs().mean() - (t.total - t.close_total).abs().mean():+.3f}")

# totals flags: model 6+ off DraftKings' opening total
t = t.dropna(subset=["open_total"])
e = t.pred_total - t.open_total
t, e = t[e.abs() >= 6], e[e.abs() >= 6]
res = np.sign((t.total - t.open_total) * np.sign(e))
w, l = int((res > 0).sum()), int((res < 0).sum())
print(f"[{a.tag}] totals 6+ vs DraftKings opener: {len(t)}  {w}-{l} ({100*w/max(w+l,1):.1f}%)  line value {((t.close_total - t.open_total) * np.sign(e)).mean():+.2f}")
for lo, hi in ((6, 8), (8, 99)):
    k = (e.abs() >= lo) & (e.abs() < hi)
    print(f"   {lo}-{hi}: {int(k.sum())}  {int((res[k] > 0).sum())}-{int((res[k] < 0).sum())}")
