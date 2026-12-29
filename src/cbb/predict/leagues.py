"""Conference standings and how each league race should finish (Dec 29, 2026; for the dashboard's Leagues pages). Display only.

The rest of the league schedule is played out many times at today's v1 ratings. Each run also shifts every team up or down for the whole rest of the season
(TAU), because ratings are never exactly right: without that the favorites look too safe. TAU and SD were fitted on 2014-19 and checked on 2020-26
(scripts/standings_check.py).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

SIMS = 20000
SD = 10.5            # one game's spread around the model's margin, once the season-long shift is taken out
TAU = 2.5            # how far off a team's rating is for the rest of the season, points a game
HOME = 3.3


def league_games(s: pd.DataFrame) -> pd.Series:
    """Which rows of ESPN's schedule count in league standings. ESPN flags any game between league mates, so take out conference tournaments (from
    late February) and league mates who met at a neutral site in a November / December event."""
    year = int(s.game_date.astype(str).str[:4].max())
    d = s.game_date.astype(str).str[:10]
    flag = s.conference_competition.fillna(False).astype(bool)
    neutral = s.neutral_site.fillna(False).astype(bool)
    title = s.tournament_id.notna() | s.notes_headline.fillna("").str.contains("tournament|championship", case=False)
    return flag & ~(title & (d >= f"{year}-02-20")) & ~(neutral & (d < f"{year}-01-01"))


def simulate(teams: list[int], w: np.ndarray, l: np.ndarray, home: np.ndarray, away: np.ndarray, margin: np.ndarray, sims: int = SIMS,
             tau: float = TAU, sd: float = SD, seed: int = 1) -> dict:
    """One league. w / l = league record so far; home / away = positions in `teams` of the games to come; margin = the model's home margin.
    Returns, per team: average final wins, 10th and 90th percentile, chance of at least a share of first, chance of finishing alone in first, average place."""
    rng, n = np.random.default_rng(seed), len(teams)
    wins = np.tile(np.asarray(w, float), (sims, 1))
    games = np.asarray(w, float) + np.asarray(l, float)
    if len(home):
        shift = rng.normal(0, tau, (sims, n))
        m = margin + shift[:, home] - shift[:, away] + rng.normal(0, sd, (sims, len(home)))
        hw = m > 0
        for j, (h, a) in enumerate(zip(home, away)):
            wins[:, h] += hw[:, j]; wins[:, a] += ~hw[:, j]
            games[h] += 1; games[a] += 1
    pct = wins / np.maximum(games, 1)
    top = pct.max(axis=1, keepdims=True)
    first = pct >= top - 1e-9
    place = np.stack([(pct > pct[:, [i]] + 1e-9).sum(axis=1) + 1 + ((np.abs(pct - pct[:, [i]]) < 1e-9).sum(axis=1) - 1) / 2 for i in range(n)], axis=1)
    return {"wins": wins.mean(axis=0), "lo": np.percentile(wins, 10, axis=0), "hi": np.percentile(wins, 90, axis=0), "share": first.mean(axis=0),
            "alone": (first & (first.sum(axis=1, keepdims=True) == 1)).mean(axis=0), "place": place.mean(axis=0), "games": games, "draws": wins}


def standings(t: pd.DataFrame, n: pd.DataFrame) -> pd.DataFrame:
    """One row per team. t = teams.team_rows (conf, league record, net), n = league games to come (home_id, away_id, neutral, pred_margin)."""
    out, net = [], t.set_index("team_id").net
    for conf, g in t.groupby("conf"):
        ids = list(g.team_id); ix = {k: i for i, k in enumerate(ids)}
        q = n[n.home_id.isin(ids) & n.away_id.isin(ids)]
        h, a = q.home_id.map(ix).to_numpy(int), q.away_id.map(ix).to_numpy(int)
        z = simulate(ids, g.conf_w.to_numpy(), g.conf_l.to_numpy(), h, a, q.pred_margin.to_numpy(float))
        edge = np.where(q.neutral.astype(bool), 0.0, HOME)                               # how hard each game to come is, in points
        hard = pd.concat([pd.Series(.69 * q.away_id.map(net).to_numpy() - edge, index=q.home_id), pd.Series(.69 * q.home_id.map(net).to_numpy() + edge, index=q.away_id)])
        r = pd.DataFrame({"team_id": ids, "conf": conf, "w": g.conf_w.to_numpy(), "l": g.conf_l.to_numpy(), "games": z["games"].astype(int), "proj_w": z["wins"], "lo": z["lo"], "hi": z["hi"],
                          "share": z["share"], "alone": z["alone"], "place": z["place"]})
        r["left"] = r.games - r.w - r.l
        r["hard"] = r.team_id.map(hard.groupby(level=0).mean())
        r["hard_rk"] = r.hard.rank(ascending=False, method="min")
        out.append(r.sort_values(["proj_w", "share"], ascending=False))
    return pd.concat(out)
