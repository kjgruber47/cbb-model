"""Box-score player values (Dec 22, 2026): how many points a team gains or loses when a player is in or out.

A player's value (points per 40 minutes on the floor) is a weighted sum of his shrunk per-40 box rates and his
minutes. The weights (players.json) were learned on 2012-19 from games whose lineup differed from the one the
team's rating reflects: model v2's miss ~ 5 * sum_i (share of minutes expected today - share in the rating) * value_i.
Tested once on 2020-26: with the lineup that actually played, v2's gap to the close 0.098 -> 0.034 (slope 1.03);
with only what is known before the game (who missed recent games), 0.098 -> 0.091.

  scenarios(pg, prev, team_id, outs=None) -> margin adjustments for a team's next game:
       'expected' (known absences, scaled), 'in' (everyone back) and 'out' (recent absentees sit again)
  edges(out, pg, prev_tot)                -> per priced game: the model's edge with each side's missing regulars in / out
  refresh(out, season)                    -> the live job: writes data/live/player_edges.csv (display only)
  season_ratings(pg, prev, team_net)      -> every player, comparable across teams (team net split by value)

pg / prev = player-game rows of the season / the one before (see load()). Study: scripts/player_values/.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from cbb.paths import EXTERNAL, LIVE, RAW, ROOT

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


# How often a 20+ mpg regular plays the next game after missing this many in a row (stable 2012-19 vs 2020-26).
BACK = {1: "about 1 in 2", 2: "about 1 in 3", 3: "about 1 in 4", 4: "about 1 in 7", 5: "about 1 in 7"}   # 6-9: ~9%
MIN_SWING = 0.75           # points between 'in' and 'out' worth showing


def prev_totals(season: int) -> pd.DataFrame:
    """Season totals per player: the small committed file if there (the live job), else the raw player box."""
    f = EXTERNAL / f"player_totals_{season}.csv.gz"
    return pd.read_csv(f).set_index("athlete_id") if f.exists() else totals(load(season))


def _who(s: dict) -> str:
    """'BJ Davis (34 mpg, missed 1)', biggest swing first."""
    w = sorted(s["who"], key=lambda x: -x["typ"])
    return ", ".join(f"{x['name']} ({x['typ'] * 200:.0f} mpg, missed {int(x['missed'])})" for x in w)


def edges(out: pd.DataFrame, pg: pd.DataFrame, prev_tot: pd.DataFrame) -> pd.DataFrame:
    """For each priced game with a recently missing regular on either side: the model's edge (from the side it is on
    now) if that team's absentees are back ('in') or sit again ('out'), the other team at its expected lineup.
    BEFORE each team's next game, so only right for games whose teams' last games are in the player box."""
    lg, by, memo = league_rate(pg), {t: g for t, g in pg.groupby("team_id")}, {}

    def sc(t):
        if t not in memo:
            memo[t] = scenarios(team_state(by[t], prev_tot, lg)) if t in by else {"expected": 0., "in": 0., "out": 0., "who": []}
        return memo[t]

    rows = []
    for r in out.dropna(subset=["pred_margin", "market_margin"]).itertuples():
        e = r.pred_margin - r.market_margin
        side = 1.0 if e >= 0 else -1.0
        ours, theirs = (r.home_id, r.away_id) if side > 0 else (r.away_id, r.home_id)
        u, t = sc(int(ours)), sc(int(theirs))
        show_u, show_t = abs(u["in"] - u["out"]) >= MIN_SWING, abs(t["in"] - t["out"]) >= MIN_SWING
        if not (show_u or show_t):
            continue
        e = abs(e)
        rows.append({"game_id": r.game_id, "team": r.home if side > 0 else r.away, "opp": r.away if side > 0 else r.home,
                     "edge": e, "edge_expected": e + u["expected"] - t["expected"],
                     "ours_out": _who(u) if show_u else "", "edge_ours_in": e + u["in"] - t["expected"] if show_u else np.nan,
                     "edge_ours_out": e + u["out"] - t["expected"] if show_u else np.nan,
                     "ours_missed": max((int(w["missed"]) for w in u["who"]), default=0) if show_u else 0,
                     "theirs_out": _who(t) if show_t else "", "edge_theirs_in": e + u["expected"] - t["in"] if show_t else np.nan,
                     "edge_theirs_out": e + u["expected"] - t["out"] if show_t else np.nan,
                     "theirs_missed": max((int(w["missed"]) for w in t["who"]), default=0) if show_t else 0,
                     "box_through": pg.game_date.max()})
    return pd.DataFrame(rows, columns=EDGE_COLS)


def adjustments(out: pd.DataFrame, pg: pd.DataFrame, prev_tot: pd.DataFrame) -> pd.DataFrame:
    """Known absences as a home-margin adjustment for every priced game (the study's bet-time `adj_b`), for cbb.predict.score."""
    lg, by, memo = league_rate(pg), {t: g for t, g in pg.groupby("team_id")}, {}

    def exp(t):
        if t not in memo:
            memo[t] = scenarios(team_state(by[t], prev_tot, lg))["expected"] if t in by else 0.0
        return memo[t]
    g = out.dropna(subset=["pred_margin", "market_margin"])
    return pd.DataFrame({"game_id": g.game_id, "home_id": g.home_id,
                         "adj_home": [exp(int(h)) - exp(int(a)) for h, a in zip(g.home_id, g.away_id)]})


EDGE_COLS = ["game_id", "team", "opp", "edge", "edge_expected", "ours_out", "edge_ours_in", "edge_ours_out", "ours_missed",
             "theirs_out", "edge_theirs_in", "edge_theirs_out", "theirs_missed", "box_through"]


def refresh(out: pd.DataFrame, season: int) -> str:
    """Write data/live/player_edges.csv for the play list, alerts and dashboard. Uses the player box that
    cbb.model.stars.refresh downloads."""
    pg = load(season)
    prev_tot = prev_totals(season - 1)
    adjustments(out, pg, prev_tot).to_csv(LIVE / "player_adj.csv", index=False, float_format="%.3f")
    e = edges(out, pg, prev_tot)
    e.to_csv(LIVE / "player_edges.csv", index=False, float_format="%.2f")
    return f"player edges: {len(e)} games with a missing regular worth {MIN_SWING:g}+ pts (box through {pg.game_date.max()})"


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
