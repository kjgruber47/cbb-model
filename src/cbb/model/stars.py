"""Star availability from player box scores (Dec 22, 2026).

A team's star: its top player by season-to-date minutes among players with MIN_GAMES+ games,
MIN_MPG+ minutes per game and MIN_SHARE+ of the team's points in the games he played. What matters
at bet time is whether the star missed the team's previous game (out again ~2/3 of the time).

Study (2014-26, scripts/star_eval.py): with the star out the model overrates his team by ~1.6-2.2
pts (3.6 when he scores 27%+) and the closing line by ~0.6-0.9; teams whose star missed the last
game covered 47.5% vs the close, 45.5% vs the open (27%+ stars: 41.2% / 35.5%).

  states(pb)  -> one row per team-game with a star: missed_prev (known before the game),
                 played (this game), share, mpg, name
  current(pb) -> one row per team: its star as of all games so far and whether he missed the
                 team's most recent game
  refresh(season) -> download the season's player box (at most every REFRESH_H hours) and write
                 data/live/stars.csv (current) for the play list, alerts and dashboard
"""
from __future__ import annotations

import time

import numpy as np
import pandas as pd

from cbb.paths import LIVE

MIN_GAMES, MIN_MPG, MIN_SHARE = 4, 28.0, 0.18
FADE_SHARE = 0.27          # the paper-tracked fade angle uses stars at 27%+ of team points
REFRESH_H = 3.0
COLS = ["game_id", "game_date", "team_id", "athlete_id", "athlete_display_name", "minutes", "points"]


def load(season: int) -> pd.DataFrame:
    from cbb.build.players import RAW_PLAYERS
    pb = pd.read_csv(RAW_PLAYERS / f"player_box_{season}.csv", low_memory=False, usecols=COLS)
    pb["mins"] = pd.to_numeric(pb.minutes, errors="coerce").fillna(0)
    pb["pts"] = pd.to_numeric(pb.points, errors="coerce").fillna(0)
    return pb.sort_values(["team_id", "game_date", "game_id"])


def _walk(pb: pd.DataFrame):
    """Yield (team, game_id, game_date, star info before the game, set of players who played)."""
    for team, g in pb.groupby("team_id", sort=False):
        hist, team_pts, last_played, names = {}, [], {}, {}
        for (gid, gdate), gg in g.groupby(["game_id", "game_date"], sort=False):
            star = None
            cand = []
            for a, h in hist.items():
                if len(h["min"]) >= MIN_GAMES and np.mean(h["min"]) >= MIN_MPG:
                    tp = sum(team_pts[i] for i in h["gidx"])
                    share = sum(h["pts"]) / tp if tp > 0 else 0
                    if share >= MIN_SHARE:
                        cand.append((np.mean(h["min"]), a, share))
            if cand:
                mpg, a, share = max(cand)
                star = {"athlete_id": a, "name": names.get(a, ""), "share": share, "mpg": mpg,
                        "missed_prev": last_played.get(a) is False}
            played = set(gg.loc[gg.mins > 0, "athlete_id"])
            yield team, gid, gdate, star, played
            gi = len(team_pts)
            team_pts.append(gg.pts.sum())
            for a, nm, m, p in zip(gg.athlete_id, gg.athlete_display_name, gg.mins, gg.pts):
                names[a] = nm
                if m > 0:
                    h = hist.setdefault(a, {"min": [], "pts": [], "gidx": []})
                    h["min"].append(m); h["pts"].append(p); h["gidx"].append(gi)
            for a in hist:
                last_played[a] = a in played
        # after the last game: the team's current star
        cand = []
        for a, h in hist.items():
            if len(h["min"]) >= MIN_GAMES and np.mean(h["min"]) >= MIN_MPG:
                tp = sum(team_pts[i] for i in h["gidx"])
                share = sum(h["pts"]) / tp if tp > 0 else 0
                if share >= MIN_SHARE:
                    cand.append((np.mean(h["min"]), a, share))
        if cand:
            mpg, a, share = max(cand)
            yield team, None, g.game_date.max(), {"athlete_id": a, "name": names.get(a, ""), "share": share,
                                                  "mpg": mpg, "missed_prev": last_played.get(a) is False}, None


def states(pb: pd.DataFrame) -> pd.DataFrame:
    rows = [{"game_id": gid, "team_id": t, "game_date": d, **s, "played": s["athlete_id"] in p}
            for t, gid, d, s, p in _walk(pb) if gid is not None and s]
    return pd.DataFrame(rows)


def current(pb: pd.DataFrame) -> pd.DataFrame:
    rows = [{"team_id": t, "last_game_date": d, **s} for t, gid, d, s, p in _walk(pb) if gid is None and s]
    out = pd.DataFrame(rows).rename(columns={"missed_prev": "missed_last"})
    out["box_through"] = pb.game_date.max()
    return out


def refresh(season: int) -> str:
    """Download the season's player box (if older than REFRESH_H h) and write data/live/stars.csv."""
    from cbb.build.players import RAW_PLAYERS, download
    f = RAW_PLAYERS / f"player_box_{season}.csv"
    if f.exists() and time.time() - f.stat().st_mtime > REFRESH_H * 3600:
        f.unlink()
    download(season)
    pb = load(season)
    cur = current(pb)
    cur.to_csv(LIVE / "stars.csv", index=False, float_format="%.3f")
    st = states(pb)[["game_id", "team_id", "athlete_id", "name", "share", "mpg", "missed_prev", "played"]]
    st.to_csv(LIVE / "star_games.csv", index=False, float_format="%.3f")
    n = int(cur.missed_last.sum())
    return f"stars: {len(cur)} teams with a star, {n} missed their last game (box through {cur.box_through.max()})"


def read_live() -> tuple[pd.DataFrame | None, pd.DataFrame | None]:
    """(current stars per team, per team-game states) as written by refresh()."""
    a, b = LIVE / "stars.csv", LIVE / "star_games.csv"
    return (pd.read_csv(a) if a.exists() else None, pd.read_csv(b) if b.exists() else None)


def star_out(live, game_id, team_id) -> dict | None:
    """The team's star if he missed the team's game before this one, else None. Games already in the
    box score use their own pre-game state; upcoming games use the team's current state."""
    cur, games = live
    try:
        gid, tid = int(game_id), int(team_id)
    except (TypeError, ValueError):
        return None
    if games is not None and len(games):
        r = games[(games.game_id == gid) & (games.team_id == tid)]
        if len(r):
            r = r.iloc[0]
            return r.to_dict() if bool(r.missed_prev) else None
    if cur is not None and len(cur):
        r = cur[cur.team_id == tid]
        if len(r) and bool(r.missed_last.iloc[0]):
            return r.iloc[0].to_dict()
    return None
