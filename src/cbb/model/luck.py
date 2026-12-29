"""Shooting luck per team (Dec 29, 2026; Kyle's 'should vs did' idea from Haslametrics).

For every game: points from threes and free throws above what the shooters' own rate BEFORE that game says (rate shrunk to last
season's league rate with 250 / 100 attempts), per 69 possessions. A team's luck = its average so far, own minus opponents'.
Hot three-point and free-throw shooting mostly doesn't last, and the betting line gives too much credit for it.
Same numbers as scripts/luck_filter_rows.py (checked). Used by cbb.predict.luck (watch only).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

KINDS = {"t": ("fg3m", "fg3a", 3, 250), "f": ("ftm", "fta", 1, 100)}
MIN_GAMES = 3


def league_rates(prev: pd.DataFrame) -> dict:
    """Last season's D-I make rates."""
    return {k: (prev[f"home_{m}"].sum() + prev[f"away_{m}"].sum()) / (prev[f"home_{a}"].sum() + prev[f"away_{a}"].sum())
            for k, (m, a, _, _) in KINDS.items()}


def game_luck(games: pd.DataFrame, rates: dict) -> pd.DataFrame:
    """One row per team and finished D-I game: own_t (own threes), opp_t (opponent's), own_f, opp_f, per 69 possessions, and poss."""
    rows = []
    for s, o in (("home", "away"), ("away", "home")):
        q = pd.DataFrame({"game_id": games.game_id, "date": games.date, "team": games[f"{s}_id"], "opp": games[f"{o}_id"], "poss": games.poss})
        for k, (m, a, _, _) in KINDS.items():
            q["m" + k], q["a" + k] = games[f"{s}_{m}"], games[f"{s}_{a}"]
        rows.append(q)
    t = pd.concat(rows).sort_values(["team", "date", "game_id"]).reset_index(drop=True)
    for k, (_, _, pts, shrink) in KINDS.items():
        extra, att = t["m" + k] - t["a" + k] * rates[k], t["a" + k]
        skill = (extra.groupby(t.team).cumsum() - extra) / (att.groupby(t.team).cumsum() - att + shrink)      # his rate before this game
        t["own_" + k] = 69 * pts * (extra - att * skill) / t.poss
    return t.merge(t[["game_id", "team", "own_t", "own_f"]].rename(columns={"team": "opp", "own_t": "opp_t", "own_f": "opp_f"}), on=["game_id", "opp"])


def team_luck(games: pd.DataFrame, rates: dict) -> pd.DataFrame:
    """One row per team, from this season's finished D-I games: n, own_t (own threes), opp_t (opponents'), own_f, opp_f, luck.
    Blank under MIN_GAMES games."""
    t = game_luck(games, rates)
    c = ["own_t", "opp_t", "own_f", "opp_f"]
    g = t.groupby("team")
    out = g[c].mean()
    out["n"] = g.size()
    out.loc[out.n < MIN_GAMES, c] = np.nan
    out["luck"] = out.own_t - out.opp_t + out.own_f - out.opp_f
    return out
