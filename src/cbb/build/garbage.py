"""Garbage-time cut from play-by-play (Dec 21, 2026).

For each game, find the first moment the game is decided -- in regulation, the lead reaches
max(MIN_LEAD, k * SD_GAME * sqrt(seconds_left / 2400)) -- and count each team's box stats up
to that play. The ratings fit can then use the pre-cutoff part of a blowout (all of it for
games never decided early). Output per k: data/processed/garbage_k{k}.csv.gz with
game_id, cut_min (elapsed minutes at the cut; NaN = never decided) and pre_* counts.

Source: sportsdataverse play_by_play_YYYY.parquet (espn_mens_college_basketball_pbp release),
downloaded to PBP_DIR. Games with no play-by-play are absent (= no cut).

  PYTHONPATH=src python -m cbb.build.garbage --pbp-dir /path/to/pbp --k 2.5 3 3.5
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from cbb.paths import PROCESSED

SD_GAME = 11.5      # sd of a full game's margin around expectation (pts)
MIN_LEAD = 10       # never decided below this lead
COLS = ["game_id", "season", "home_score", "away_score", "period_number", "clock_minutes", "clock_seconds",
        "team_id", "home_team_id", "away_team_id", "is_field_goal", "is_made_shot", "is_free_throw",
        "is_offensive_rebound", "is_turnover", "scoring_play", "text"]
STATS = ["fga", "fg3a", "fg3m", "fgm", "fta", "ftm", "oreb", "tov"]


def load(path: Path) -> pd.DataFrame:
    import pyarrow.parquet as pq
    f = pq.ParquetFile(path)
    d = f.read(columns=[c for c in COLS if c in f.schema.names]).to_pandas()
    d = d.reset_index(drop=True)
    d["order"] = np.arange(len(d))           # file order = play order within a game
    # Seconds left in regulation from period + clock (the files' own *_seconds_remaining columns
    # assume 4 x 10-minute quarters before 2022-23). Overtime = 0.
    clock = d.clock_minutes.fillna(0) * 60 + d.clock_seconds.fillna(0)
    d["t_left"] = np.where(d.period_number <= 2, (2 - d.period_number) * 1200 + clock, 0).astype(float)
    return d


def flags(d: pd.DataFrame) -> pd.DataFrame:
    txt = d.text.fillna("").str.lower()
    fg = d.is_field_goal.fillna(False).astype(bool)
    made = d.is_made_shot.fillna(False).astype(bool)
    ft = d.is_free_throw.fillna(False).astype(bool)
    three = fg & txt.str.contains("three point")
    out = pd.DataFrame({
        "fga": fg, "fgm": fg & made, "fg3a": three, "fg3m": three & made,
        "fta": ft, "ftm": ft & (d.scoring_play.fillna(False).astype(bool) | made),
        "oreb": d.is_offensive_rebound.fillna(False).astype(bool),
        "tov": d.is_turnover.fillna(False).astype(bool),
    }).astype(np.int8)
    return out


def cut_points(d: pd.DataFrame, k: float) -> pd.Series:
    """Order index of the deciding play per game (NaN if never decided in regulation)."""
    reg = d.period_number <= 2
    t = d.t_left
    lead = (d.home_score - d.away_score).abs()
    need = np.maximum(MIN_LEAD, k * SD_GAME * np.sqrt(t / 2400.0))
    hit = reg & (lead >= need) & (t < 2400)
    first = d[hit].groupby("game_id").order.min()
    return first


def build(d: pd.DataFrame, k: float) -> pd.DataFrame:
    f = flags(d)
    first = cut_points(d, k)
    cut = d.game_id.map(first)
    pre = cut.isna() | (d.order <= cut)
    home = (d.team_id == d.home_team_id)
    away = (d.team_id == d.away_team_id)
    rows = []
    agg = {}
    for side, m in (("home", home), ("away", away)):
        s = f[pre & m].groupby(d.game_id[pre & m]).sum()
        s.columns = [f"pre_{side}_{c}" for c in s.columns]
        agg[side] = s
    at = d[d.order.isin(first.values)].set_index("game_id")
    out = pd.concat([agg["home"], agg["away"]], axis=1).fillna(0)
    out["cut_min"] = np.nan
    out.loc[at.index, "cut_min"] = (2400 - at.t_left) / 60
    out.loc[at.index, "pre_home_pts"] = at.home_score
    out.loc[at.index, "pre_away_pts"] = at.away_score
    out = out[out.cut_min.notna()]          # only decided games need pre_ stats
    return out.reset_index().rename(columns={"index": "game_id"})


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pbp-dir", required=True, type=Path)
    ap.add_argument("--k", type=float, nargs="+", default=[3.0])
    ap.add_argument("--seasons", default="2012-2027")
    a = ap.parse_args(argv)
    lo, hi = map(int, a.seasons.split("-"))
    res = {k: [] for k in a.k}
    for y in range(lo, hi + 1):
        p = a.pbp_dir / f"play_by_play_{y}.parquet"
        if not p.exists():
            print(f"{y}: no file"); continue
        d = load(p)
        for k in a.k:
            b = build(d, k); b["season"] = y
            res[k].append(b)
            print(f"{y} k={k}: {len(b)} decided games", flush=True)
    for k, parts in res.items():
        out = pd.concat(parts, ignore_index=True)
        out.to_csv(PROCESSED / f"garbage_k{k:g}.csv.gz", index=False)
        print(f"wrote garbage_k{k:g}.csv.gz ({len(out)} games)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
