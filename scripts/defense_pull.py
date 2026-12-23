"""Separate prior strength for offense and defense (Dec 22, 2026; Kyle: losing dogs are often defense-first).
Compares data/backtests/ld_{off}{def}.csv.gz with a baseline: gap to the ESPN close, paired change, by month.

    PYTHONPATH=src python scripts/defense_pull.py BASE TAG [TAG ...] [--from 2012 --to 2019]"""
import argparse

import numpy as np
import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("base")
ap.add_argument("tags", nargs="+")
ap.add_argument("--from", dest="a", type=int, default=2012)
ap.add_argument("--to", dest="b", type=int, default=2019)
z = ap.parse_args()
el = pd.read_csv("data/processed/espn_lines.csv.gz", usecols=["game_id", "close_margin", "close_total"])


def load(tag):
    d = pd.read_csv(f"data/backtests/{tag}.csv.gz", usecols=["game_id", "season", "date", "pred_margin", "pred_total", "margin", "total"])
    return d[d.season.between(z.a, z.b)].merge(el, on="game_id").dropna(subset=["pred_margin", "close_margin"]).set_index("game_id")


b = load(z.base)
eb, ec = (b.margin - b.pred_margin).abs(), (b.margin - b.close_margin).abs()
mon = b.date.str[5:7]
print(f"{len(b)} games, seasons {z.a}-{z.b}; gap = extra error vs the close, pts/game; change vs {z.base} (minus = better)")
print(f"{z.base:10s} gap {eb.mean() - ec.mean():.4f}  Nov {(eb - ec)[mon == '11'].mean():.3f}  Dec {(eb - ec)[mon == '12'].mean():.3f}  Jan+ {(eb - ec)[mon < '05'].mean():.3f}")
for t in z.tags:
    d = load(t).reindex(b.index)
    e = (d.margin - d.pred_margin).abs()
    ch = e - eb
    s = ch.groupby(b.season).mean()
    print(f"{t:10s} gap {e.mean() - ec.mean():.4f}  Nov {(e - ec)[mon == '11'].mean():.3f}  Dec {(e - ec)[mon == '12'].mean():.3f}  Jan+ {(e - ec)[mon < '05'].mean():.3f}"
          f"  change {ch.mean():+.4f} +-{ch.std() / np.sqrt(len(ch)):.4f}  better in {(s < 0).sum()}/{len(s)} seasons"
          f"  totals change {((d.total - d.pred_total).abs() - (b.total - b.pred_total).abs()).mean():+.4f}")
