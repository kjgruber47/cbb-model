"""Compare backtest versions on the same yardsticks (Dec 2026, v2 research).

    PYTHONPATH=src python scripts/compare_versions.py v1 rest12 l3_05 ...

For each tag in data/backtests/<tag>.csv.gz:
  - spreads: model's extra error vs the ESPN close (pts/game), held-out 2020-26 and training 2012-19,
    November and Dec-Mar
  - rule plays (dog, 5+, both teams 4+ games) vs ESPN openers 2024-26 (suspect openers dropped)
    and vs the tracker's opener 2021-26: count, record, line value
  - totals: model's extra error vs the ESPN closing total, and 6+ total flags vs openers 2024-26
"""
import sys

import numpy as np
import pandas as pd
from scipy.stats import norm

el = pd.read_csv("data/processed/espn_lines.csv.gz",
                 usecols=["game_id", "open_margin", "close_margin", "open_total", "close_total"])


CONFLICT = set(pd.read_csv("data/processed/line_conflicts.csv").game_id)     # sources disagree on the favorite (Dec 23)


def rule(x, open_col, close_col):
    x = x[~x.game_id.isin(CONFLICT)]
    y = x.dropna(subset=[open_col, close_col, "pred_margin"])
    # opener ~ minus the close = the source swapped home/away between the two (neutral sites), not a real move (Dec 22)
    y = y[~(((y[open_col] + y[close_col]).abs() <= 1) & (y[open_col].abs() >= 1.5))]
    y = y[(y[open_col] != 0) & ((y[open_col] - y[close_col]).abs() <= 6)
          & (np.minimum(y.home_games, y.away_games) >= 4)]
    side = np.sign(y.pred_margin - y[open_col])
    edge = (y.pred_margin - y[open_col]).abs()
    k = (edge >= 5) & ((side * np.sign(y[open_col])) < 0)
    y, side = y[k], side[k]
    res = np.sign(y.margin - y[open_col]) * side
    clv = side * (y[close_col] - y[open_col])
    w, l = int((res > 0).sum()), int((res < 0).sum())
    return f"{len(y):4d} {w:3d}-{l:<3d} {100 * w / max(w + l, 1):5.1f}%  lv {clv.mean():+.2f} fair {100 * norm.cdf(clv / 11.4).mean():.1f}%"


def one(tag):
    d = pd.read_csv(f"data/backtests/{tag}.csv.gz").merge(el, on="game_id", how="left")
    out = {"tag": tag}
    for lab, x in (("test", d[d.season >= 2020]), ("train", d[d.season <= 2019])):
        c = x.dropna(subset=["close_margin", "pred_margin"])
        out[f"spread_gap_{lab}"] = (c.margin - c.pred_margin).abs().mean() - (c.margin - c.close_margin).abs().mean()
        nov = c[c.date.str[5:7] == "11"]
        out[f"nov_gap_{lab}"] = (nov.margin - nov.pred_margin).abs().mean() - (nov.margin - nov.close_margin).abs().mean()
        t = x.dropna(subset=["close_total", "pred_total"])
        out[f"total_gap_{lab}"] = (t.total - t.pred_total).abs().mean() - (t.total - t.close_total).abs().mean()
    d2 = d[d.season >= 2024]
    out["rule_espn_open_2024_26"] = rule(d2, "open_margin", "close_margin")
    d3 = d[d.season >= 2021]
    out["rule_tracker_open_2021_26"] = rule(d3, "line_open", "line")
    # totals flags 6+ vs ESPN opener
    t = d2.dropna(subset=["open_total", "close_total", "pred_total"])
    t = t[(t.open_total - t.close_total).abs() <= 10]
    e = t.pred_total - t.open_total
    t, e = t[e.abs() >= 6], e[e.abs() >= 6]
    res = np.sign((t.total - t.open_total) * np.sign(e))
    w, l = int((res > 0).sum()), int((res < 0).sum())
    out["totals6_open_2024_26"] = f"{len(t)} {w}-{l} {100 * w / max(w + l, 1):.1f}% lv {((t.close_total - t.open_total) * np.sign(e)).mean():+.2f}"
    return out


if __name__ == "__main__":
    rows = [one(t) for t in sys.argv[1:]]
    df = pd.DataFrame(rows).set_index("tag")
    num = df.select_dtypes("number").round(3)
    pd.set_option("display.width", 200)
    print(num.to_string())
    print()
    print(df.select_dtypes("object").to_string())
