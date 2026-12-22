"""Shot zones per team per game from play-by-play (Dec 21, 2026).

Two-point field goals split into rim (layup, dunk, tip) and mid-range (every other two: jumpers,
hooks, floaters); threes come from the box score as before. Writes data/processed/zones.csv.gz:
game_id, {home,away}_{rimm,rima,midm,mida}. Games without play-by-play are absent (the luck
adjustment then treats their zone luck as zero).

  PYTHONPATH=src python -m cbb.build.zones --pbp-dir /path/to/pbp
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from cbb.paths import PROCESSED

COLS = ["game_id", "team_id", "home_team_id", "away_team_id", "is_field_goal", "is_made_shot", "text"]


def season(path: Path) -> pd.DataFrame:
    import pyarrow.parquet as pq
    f = pq.ParquetFile(path)
    d = f.read(columns=COLS).to_pandas()
    d = d[d.is_field_goal.fillna(False).astype(bool)]
    txt = d.text.fillna("").str.lower()
    two = ~txt.str.contains("three point")
    rim = two & txt.str.contains(r"layup|dunk|tip")
    mid = two & ~rim
    made = d.is_made_shot.fillna(False).astype(bool)
    x = pd.DataFrame({"game_id": d.game_id,
                      "side": np.where(d.team_id == d.home_team_id, "home",
                                       np.where(d.team_id == d.away_team_id, "away", "")),
                      "rima": rim.astype(int), "rimm": (rim & made).astype(int),
                      "mida": mid.astype(int), "midm": (mid & made).astype(int)})
    x = x[x.side != ""]
    s = x.groupby(["game_id", "side"])[["rimm", "rima", "midm", "mida"]].sum().unstack("side")
    s.columns = [f"{side}_{stat}" for stat, side in s.columns]
    return s.fillna(0).astype(int).reset_index()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pbp-dir", required=True, type=Path)
    ap.add_argument("--seasons", default="2012-2027")
    a = ap.parse_args(argv)
    lo, hi = map(int, a.seasons.split("-"))
    parts = []
    for y in range(lo, hi + 1):
        p = a.pbp_dir / f"play_by_play_{y}.parquet"
        if p.exists():
            parts.append(season(p))
            print(f"{y}: {len(parts[-1])} games", flush=True)
    out = pd.concat(parts, ignore_index=True).drop_duplicates("game_id")
    out.to_csv(PROCESSED / "zones.csv.gz", index=False)
    print(f"wrote zones.csv.gz ({len(out)} games)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
