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
    return o[~bad].sort_values("snap")
