"""Rule options for conference play (Dec 22, 2026): which side and edge size, league games only, Dec 26 - conference
tournaments. Lines: ESPN BET/DraftKings openers (2024-26; 2014-17 as an older check), the tracker's openers (2020-26), and
DraftKings at 4 snapshots a day (2024-25, 2025-26; first time a game qualifies). Run after analysis_oddsapi_hist.py.

    PYTHONPATH=src python scripts/conference_rule.py"""
import numpy as np
import pandas as pd
from scipy.stats import norm

SD = 11.4
SNAP_SEASONS = [2024, 2025, 2026]          # 2023-24 has 3 snapshots a day, the others 4
el = pd.read_csv("data/processed/espn_lines.csv.gz", usecols=["game_id", "open_margin", "close_margin"])
RULES = [("dog 5+ (current rule)", "dog", 5, 99), ("fav 5+", "fav", 5, 99), ("either side 5+", "any", 5, 99),
         ("dog 4-5", "dog", 4, 5), ("fav 4-5", "fav", 4, 5), ("dog 4+", "dog", 4, 99), ("either side 4+", "any", 4, 99),
         ("dog 3-4", "dog", 3, 4), ("fav 3-4", "fav", 3, 4)]


def part(d):
    """league = regular-season conference games from Dec 26; tourney = neutral March league games."""
    md = d.date.str[5:10]
    late = (md >= "12-26") | (md < "04-15")
    c = d.conference_game.astype(str).str.lower().isin(["true", "1", "1.0"])
    return np.where(c & late & ~d.neutral.astype(bool), "league", np.where(c & late, "tourney", np.where(~c & (md > "10-01"), "nonconf", "other")))


def line(y, label, seasons):
    side = np.sign(y.pred_margin - y.o)
    res = np.sign((y.margin - y.o) * side)
    clv = side * (y.c - y.o)
    w, l = int((res > 0).sum()), int((res < 0).sum())
    n = len(y)
    if n < 2:
        return f"  {label:24s} {n:4d}"
    return (f"  {label:24s} {n:4d} ({n / seasons:5.1f}/yr) {w:3d}-{l:<3d} {100 * w / max(w + l, 1):5.1f}%  line value {clv.mean():+.2f} "
            f"+-{clv.std() / np.sqrt(n):.2f}  fair {100 * norm.cdf(clv / SD).mean():.1f}%")


def report(y, seasons, title):
    y = y[(y.o != 0) & (np.minimum(y.home_games, y.away_games) >= 4)].copy()
    y["edge"] = (y.pred_margin - y.o).abs()
    y["dog"] = np.sign(y.pred_margin - y.o) * np.sign(y.o) < 0
    print(f"{title}  [{len(y)} games]")
    for lab, s, lo, hi in RULES:
        k = (y.edge >= lo) & (y.edge < hi)
        if s != "any":
            k &= y.dog == (s == "dog")
        print(line(y[k], lab, seasons))


def openers(tag, o, c, seasons, which):
    d = pd.read_csv(f"data/backtests/{tag}.csv.gz").merge(el, on="game_id", how="left")
    d = d[d.season.isin(seasons)].dropna(subset=[o, c, "pred_margin"])
    d = d.assign(o=d[o], c=d[c])
    d = d[((d.o - d.c).abs() <= 6) & ~(((d.o + d.c).abs() <= 1) & (d.o.abs() >= 1.5))]      # second part: home/away swapped
    return d[part(d) == which]


def snapshots(tag, which, lo=3):
    """First DraftKings snapshot where the model is `thr`+ off, for each threshold separately."""
    raw = pd.read_csv("/home/claude/work/oa_hist_matched.csv.gz", low_memory=False)
    d = pd.read_csv(f"data/backtests/{tag}.csv.gz").merge(el[["game_id", "close_margin"]], on="game_id", how="left")
    d = d[d.season.isin(SNAP_SEASONS)]
    d = d[part(d) == which]
    raw = raw[raw.game_id.isin(d.game_id)]
    last = raw[raw.snap == raw.groupby("game_id").snap.transform("max")].groupby("game_id").home_spread.median()
    d["c"] = (-d.game_id.map(last)).fillna(d.close_margin)
    x = raw[raw.book_key == "draftkings"][["game_id", "snap", "home_spread"]].merge(d, on="game_id")
    x["o"] = -x.home_spread
    x = x[(x.o != 0) & (np.minimum(x.home_games, x.away_games) >= 4)].dropna(subset=["pred_margin", "c"]).sort_values("snap")
    x["edge"] = (x.pred_margin - x.o).abs()
    x["dog"] = np.sign(x.pred_margin - x.o) * np.sign(x.o) < 0
    print(f"DraftKings snapshots 2024-26, {tag}, {which}  [{x.game_id.nunique()} games]")
    for lab, s, lo, hi in RULES:
        k = x.edge >= lo
        if s != "any":
            k &= x.dog == (s == "dog")
        y = x[k].groupby("game_id").first()          # first time it reaches the lower bound
        print(line(y[y.edge < hi], lab, 3))


if __name__ == "__main__":
    for tag in ("v1", "v2"):
        print(f"\n######## {tag}")
        for which in ("league", "tourney", "nonconf"):
            report(openers(tag, "open_margin", "close_margin", [2024, 2025, 2026], which), 3, f"ESPN openers 2024-26, {tag}, {which}")
            if which == "league":
                report(openers(tag, "open_margin", "close_margin", [2014, 2015, 2016, 2017], which), 4, f"ESPN openers 2014-17, {tag}, {which}")
            report(openers(tag, "line_open", "line", range(2020, 2027), which), 7, f"tracker openers 2020-26, {tag}, {which}")
            snapshots(tag, which)
