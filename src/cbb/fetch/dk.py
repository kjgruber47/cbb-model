"""Clean DraftKings rows from ESPN's odds feed.

ESPN quirks handled here (found Nov 5 and Dec 11, 2026):
  - DraftKings appears as both "DraftKings" and "Draft Kings", alternating by snapshot, plus
    in-game "... - Live Odds" entries: keep both spellings, drop live.
  - At neutral sites ESPN sometimes swaps which team it calls "home" partway through, and not
    everywhere at once: the current line can flip hours before the team names do, the 'open'
    phase keeps its pre-swap orientation, and at the swap itself some rows pair the new home
    team with the old sign, even within one snapshot.
Every row is put in a reference orientation (given home/away team ids) via the row's own
home_id; rows on the wrong side of the game's typical pregame line by a wide margin are dropped.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def dk_only(o: pd.DataFrame) -> pd.DataFrame:
    book = o.provider.astype(str).str.lower().str.replace(" ", "")
    return o[book.str.startswith("draftkings") & ~book.str.contains("live")].copy()


def orient(o: pd.DataFrame, ref: pd.DataFrame) -> pd.DataFrame:
    """Put each row in the orientation of `ref` (game_id, ref_home, ref_away).

    Adds 'margin' (reference home margin = -home spread, flipped when the row's home team is
    the reference away team) and 'total'; swaps moneylines on flipped rows; drops rows whose
    teams don't match the reference (e.g. bracket placeholders) and feed errors at a swap.
    """
    o = o.merge(ref, on="game_id", how="inner")
    o["margin"] = -pd.to_numeric(o.home_spread, errors="coerce")
    o["total"] = pd.to_numeric(o.total, errors="coerce")
    flip = o.home_id == o.ref_away
    o = o[(o.home_id == o.ref_home) | flip].copy()
    flip = o.home_id == o.ref_away
    o.loc[flip, "margin"] = -o.loc[flip, "margin"]
    if {"home_ml", "away_ml"} <= set(o):
        h, a = o.loc[flip, "home_ml"].copy(), o.loc[flip, "away_ml"].copy()
        o.loc[flip, "home_ml"], o.loc[flip, "away_ml"] = a, h
    o["snap"] = pd.to_datetime(o.snapshot_utc, utc=True)
    o["start"] = pd.to_datetime(o.start_utc, utc=True)
    # Feed errors: wrong side of the game's median pregame line, both clearly off zero.
    pre = o[(o.phase == "current") & (o.snap < o.start)]
    med = o.game_id.map(pre.groupby("game_id").margin.median())
    bad = (med.abs() >= 2) & (o.margin.abs() >= 2) & (np.sign(o.margin) == -np.sign(med))
    o = o[~bad]
    # ESPN gives two DraftKings readings per snapshot, 'scoreboard' and 'core', which can differ. Keep core where both have a
    # number: it is what the live alerts use. (Until Dec 22 the order was left to an unstable sort, so a play could drop in
    # and out of the grades between passes: Milwaukee +5.5, Dec 15, read as 4.5 or 5.5.)
    core = o.source.eq("core") if "source" in o else pd.Series(True, index=o.index)
    o = o.assign(_has=o.margin.notna(), _core=core).sort_values(["snap", "game_id", "phase", "_has", "_core"], kind="stable")
    twin = o.duplicated(["snap", "game_id", "phase"], keep="last") & o._has
    return o[~twin].drop(columns=["_has", "_core"])


# The gap across zero. DraftKings and most other books post nothing between -1.5 and +1.5, so a game near pick'em flips between the two: 3 points on
# paper, but only wins and losses by exactly 1 lie in between (no ties). D-I games with a close within 1.5: 6.2% ended there in 2013-19 and 5.8% in
# 2020-26, against 3.6% for an ordinary point, so the gap is worth about 1.5-1.7 points.
ZERO_GAP = 1.5


def even_scale(m):
    """A home margin (or a spread) on a scale where moves can be added up: as is outside +-1.5, the gap across zero shrunk from 3 points to ZERO_GAP."""
    m = np.asarray(m, dtype=float)
    a = np.abs(m)
    return np.sign(m) * np.where(a >= 1.5, a - 1.5 + ZERO_GAP / 2, a * ZERO_GAP / 3)


JUMP_PTS = 2.0     # sudden-move warning: a move this big against our side within STEP_MIN minutes
STEP_MIN = 29.0    # one old 30-min pass. (Jan 1, 2027: evening passes are 10 min apart, which would split one jump into two small steps.)
JUMP_HOURS = 6.0   # ... within this many hours before the flag
# (Dec 19: was 1.0. A 1-pt step is ordinary DraftKings movement, often the move that creates the
# play, and it put a warning on nearly every evening play. Live Nov 6 - Dec 18 rule plays: no step
# 24-19 +2.35 line value; 1-pt step 20-7 +1.04; 2+ pts 6-6 +0.75.)
LATE_HOURS = 3.0   # late warning: the play appeared within this many hours of tip ...
LATE_STEP = 0.5    # ... because DraftKings moved this much against our side ...
LATE_WINDOW = 0.75 # ... in this many hours before the flag (the snapshot that created it)


def news_warning(cur: pd.DataFrame, game_id, side: float, flagged, start) -> tuple[str, float, object]:
    """Warning for a play that may rest on news the model can't see: ('jump', pts, when) for a
    JUMP_PTS+ single step against our side in the JUMP_HOURS before the flag; ('late', pts, when)
    for a play created by a move against us within LATE_HOURS of tip; else ('', 0, NaT)."""
    j, t = biggest_jump(cur, game_id, side, flagged, JUMP_HOURS)
    if j >= JUMP_PTS:
        return "jump", j, t
    if not (pd.isna(flagged) or pd.isna(start)):
        f, s0 = pd.Timestamp(flagged), pd.Timestamp(start)
        f = f.tz_localize("UTC") if f.tzinfo is None else f.tz_convert("UTC")
        s0 = s0.tz_localize("UTC") if s0.tzinfo is None else s0.tz_convert("UTC")
        if (s0 - f).total_seconds() / 3600 < LATE_HOURS:
            j2, t2 = biggest_jump(cur, game_id, side, f, LATE_WINDOW)
            if j2 >= LATE_STEP:
                return "late", j2, t2
    return "", j, t


def biggest_jump(cur: pd.DataFrame, game_id, side: float, until, hours: float = JUMP_HOURS):
    """Largest move of DraftKings' current line AGAINST `side` (+1 home, -1 away) from one snapshot to the next, or
    within STEP_MIN minutes if there were several, in the `hours` before `until`, in points, and when it happened.

    `cur`: DraftKings 'current' rows already oriented (game_id, snap, margin = home margin).
    A move against our side = the home margin moving away from it: -(change in margin) * side. Crossing from -1.5 to +1.5 counts as 1.5 points
    (even_scale; until Jan 2, 2027 as 3, which put a false 'check news' on Chicago State +1.5 that morning).
    Live Nov 6 - Dec 16, 2026: rule plays with no such step of 1+ pt had +2.42 pts line value
    (n=43); with one, +0.88 to +1.00 (n=46): usually news the model can't see (Troy, Dec 16)."""
    if pd.isna(until) or not len(cur):
        return 0.0, pd.NaT
    until = pd.Timestamp(until)
    until = until.tz_localize("UTC") if until.tzinfo is None else until.tz_convert("UTC")
    x = cur[(cur.game_id == game_id) & (cur.snap <= until)].sort_values("snap")
    x = x.dropna(subset=["margin"])
    if len(x) < 2:
        return 0.0, pd.NaT
    m = even_scale(x.margin)
    t = x.snap.dt.tz_convert("UTC").dt.tz_localize(None).to_numpy()
    # the line in force STEP_MIN before each move (rows are stored only when a number changes)
    was = np.searchsorted(t, t[1:] - np.timedelta64(int(STEP_MIN * 60), "s"), side="right") - 1
    back = np.where(was >= 0, m[np.maximum(was, 0)], m[:-1])
    against = np.maximum(-(m[1:] - m[:-1]) * side, -(m[1:] - back) * side)
    recent = t[1:] >= (until - pd.Timedelta(hours=hours)).tz_localize(None).to_datetime64()
    if not recent.any():
        return 0.0, pd.NaT
    i = int(np.argmax(np.where(recent, against, -np.inf)))
    return float(max(against[i], 0.0)), pd.Timestamp(t[1:][i], tz="UTC") if against[i] > 0 else pd.NaT
