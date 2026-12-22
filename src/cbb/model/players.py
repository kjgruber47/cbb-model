"""Box-score player values (Dec 22, 2026): how many points a team gains or loses when a player is in or out.

A player's value (points per 40 minutes on the floor) is a weighted sum of his shrunk per-40 box rates and his
minutes. The weights (players.json) were learned on 2012-19 from games whose lineup differed from the one the
team's rating reflects: model v2's miss ~ 5 * sum_i (share of minutes expected today - share in the rating) * value_i.
Tested once on 2020-26: with the lineup that actually played, v2's gap to the close 0.098 -> 0.034 (slope 1.03);
with only what is known before the game (who missed recent games), 0.098 -> 0.091.

  scenarios(pg, prev, team_id, outs=None) -> margin adjustments for a team's next game:
       'expected' (known absences, scaled), 'in' (everyone back) and 'out' (recent absentees sit again)
  season_ratings(pg, prev, team_net)      -> every player, comparable across teams (team net split by value)

pg / prev = player-game rows of the season / the one before (see load()). Study: scripts/player_values/.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from cbb.paths import RAW, ROOT

STATS = ["pts", "fgm", "fga", "fg3m", "fg3a", "ftm", "fta", "oreb", "dreb", "ast", "stl", "blk", "tov", "pf"]
RAW_NAMES = {"minutes": "min", "points": "pts", "field_goals_made": "fgm", "field_goals_attempted": "fga",
             "three_point_field_goals_made": "fg3m", "three_point_field_goals_attempted": "fg3a",
             "free_throws_made": "ftm", "free_throws_attempted": "fta", "offensive_rebounds": "oreb",
             "defensive_rebounds": "dreb", "assists": "ast", "steals": "stl", "blocks": "blk",
             "turnovers": "tov", "fouls": "pf"}
CFG_FILE = ROOT / "src" / "cbb" / "model" / "players.json"
CFG = json.loads(CFG_FILE.read_text())
WEIGHTS, SCALE = np.array(CFG["weights"]), CFG["scale"]      # weights: STATS + minutes per game
MULT = np.array(CFG["expected_minutes"])                     # by games missed in a row x usual minutes
L, K, PREV_W, PREV_CAP = CFG["L"], CFG["K"], CFG["prev_w"], CFG["prev_cap"]
MISS_BINS, SHARE_BINS = [-1, 0, 1, 2, 3, 5, 9, 999], [0, .07, .10, .13, 1]


def load(season: int) -> pd.DataFrame:
    """Player-game rows (players who played) with each player's share of his team's minutes."""
    p = pd.read_csv(RAW / "espn_players" / f"player_box_{season}.csv", low_memory=False,
                    usecols=["game_id", "game_date", "team_id", "athlete_id", "athlete_display_name", *RAW_NAMES])
    p = p.rename(columns={**RAW_NAMES, "athlete_display_name": "name"})
    for c in RAW_NAMES.values():
        p[c] = pd.to_numeric(p[c], errors="coerce").fillna(0.0)
    p = p[p["min"] > 0].dropna(subset=["athlete_id"]).drop_duplicates(["game_id", "team_id", "athlete_id"])
    p["share"] = p["min"] / p.groupby(["game_id", "team_id"])["min"].transform("sum")
    return p.astype({"game_id": "int64", "team_id": "int64", "athlete_id": "int64"})


def totals(prev: pd.DataFrame) -> pd.DataFrame:
    return prev.groupby("athlete_id")[["min", *STATS]].sum()


def _values(tot: np.ndarray, mins: np.ndarray, typ: np.ndarray, ids, prev_tot: pd.DataFrame, lg: np.ndarray) -> np.ndarray:
    """Points per 40 minutes (level is arbitrary: only differences within a team matter)."""
    q = prev_tot.reindex(ids).fillna(0.0).to_numpy(float)
    w = PREV_W * np.minimum(1.0, PREV_CAP / np.maximum(q[:, 0], 1.0))
    rate = 40 * (tot + q[:, 1:] * w[:, None] + K * lg) / (mins + q[:, 0] * w + K)[:, None]
    return rate @ WEIGHTS[:-1] + np.minimum(typ, .2) * 200 * WEIGHTS[-1]


def league_rate(pg: pd.DataFrame) -> np.ndarray:
    return (pg[STATS].sum() / pg["min"].sum()).to_numpy(float)


def team_state(pg_team: pd.DataFrame, prev_tot: pd.DataFrame, lg: np.ndarray) -> pd.DataFrame:
    """One row per player before the team's next game: usual share, share the rating reflects, value, games missed."""
    g = pg_team
    gm = g[["game_id", "game_date"]].drop_duplicates().sort_values(["game_date", "game_id"]).game_id.tolist()
    order, n = {k: i for i, k in enumerate(gm)}, len(gm)
    a = g.assign(o=g.game_id.map(order)).groupby("athlete_id").agg(
        name=("name", "last"), games=("game_id", "size"), min=("min", "sum"), sum_share=("share", "sum"), last=("o", "max"))
    tot = g.groupby("athlete_id")[STATS].sum().reindex(a.index).to_numpy(float)
    a["typ"] = a.sum_share / a.games
    a["missed"] = n - 1 - a["last"]
    a["base"] = (a.sum_share + L * a.typ / a.typ.sum()) / (n + L)
    a["value"] = _values(tot, a["min"].to_numpy(float), a.typ.to_numpy(), a.index, prev_tot, lg)
    mi = np.searchsorted(MISS_BINS, a.missed, side="left") - 1
    ti = np.clip(np.searchsorted(SHARE_BINS, a.typ, side="left") - 1, 0, 3)
    a["expected"] = a.typ * MULT[mi, ti]
    return a.reset_index()


def _adj(s: pd.DataFrame, share: np.ndarray) -> float:
    return float(5 * ((share / share.sum() - s.base) * s.value).sum())


def scenarios(s: pd.DataFrame, min_mpg: float = 20.0, max_missed: int = 9) -> dict:
    """Margin adjustments (points, + = better than the team's rating) for the next game."""
    reg = (s.typ * 200 >= min_mpg) & s.missed.between(1, max_missed)      # regulars who missed the last game(s)
    now = np.where(s.missed == 0, s.expected, 0.0)
    back, sit = now.copy(), now.copy()
    back[reg.to_numpy()] = s.typ[reg]
    exp = SCALE * _adj(s, s.expected.to_numpy())
    if not reg.any():
        return {"expected": exp, "in": exp, "out": exp, "who": []}
    return {"expected": exp, "in": _adj(s, back), "out": _adj(s, sit),
            "who": s[reg][["athlete_id", "name", "typ", "missed", "value"]].to_dict("records")}


def season_ratings(pg: pd.DataFrame, prev_tot: pd.DataFrame, net40: pd.Series) -> pd.DataFrame:
    """Season player ratings, points per 40 vs an average D-I player: value + the constant that makes the team's
    minutes-weighted ratings add up to its net rating (net40 = team_id -> net per 40 minutes vs average)."""
    lg = league_rate(pg)
    a = pg.groupby(["team_id", "athlete_id"]).agg(name=("name", "last"), games=("game_id", "nunique"),
                                                  min=("min", "sum"), typ=("share", "mean")).reset_index()
    tot = pg.groupby(["team_id", "athlete_id"])[STATS].sum().to_numpy(float)
    a["min_share"] = a["min"] / a.groupby("team_id")["min"].transform("sum")
    a["value"] = _values(tot, a["min"].to_numpy(float), a.typ.to_numpy(), a.athlete_id, prev_tot, lg)
    a["value"] -= 40 * lg @ WEIGHTS[:-1] + 20 * WEIGHTS[-1]
    team = (5 * a.min_share * a.value).groupby(a.team_id).transform("sum")
    a["rating"] = a.value + (a.team_id.map(net40) - team) / 5
    return a
