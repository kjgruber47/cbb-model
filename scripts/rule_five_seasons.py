"""The rule on five seasons of every-book lines, with no hindsight (Jan 1, 2027).

PLAN, written before the 2021-22 and 2022-23 lines were in:
  Question 1, the one that counts: does the rule hold up in 2021-22 + 2022-23? Same rule as live: first look at which v1 is 5+ points off
    DraftKings' line, on the underdog, both teams 4+ games in, no NY schools; bet at the best NY line at that look (points + cents / 20).
    Looks at 11 am, 5 pm and 9 pm ET in every season. The model's number at each look is what the live model would have said that day:
    ratings from games before the day of the LOOK (v1_lag0 / 1 / 2 backtests). The Dec 22 three-season test used game-day ratings for lines
    seen the night before, which peeked at that night's results; all seasons are redone here the honest way.
    Judged on line value (points the ESPN close moved our way) first, record second. From 2023-26 expect about +0.9 and 53%.
    Holds up = line value clearly above zero (t 2+). About 90 plays can't settle a win rate: +-5 points is noise.
    Shown in advance as a side cut: 2021-22 without teams that sat out 2020-21 (they had no last season to rate them on, a one-off).
  Question 2, one look each on the same two seasons, for things chosen on later data: (a) 4-5 point dogs, play score 0.9+ vs the rest (live
    weights); (b) rule plays by play score; (c) favorites 5+; (d) v2's rule plays; (e) near plays (DraftKings 4.5-5, another NY book 5+).
  Not new evidence, but never priced at NY lines before (their results vs the close were already in the 2013-26 studies): hot-shooting fade and
    27%+ star fade, in scripts/other_bets_five_seasons.py.

Run scripts/analysis_oddsapi_hist.py --match-only first, and the lagged backtests:
  python -m cbb.evaluate.backtest --seasons 2012-2026 --prior roster [--luck-3p 0.5 --rest-b2b 1.2] --lag {0,1,2} --tag {v1,v2}_lag{0,1,2}
PYTHONPATH=src python scripts/rule_five_seasons.py"""
import sys

import numpy as np
import pandas as pd
from scipy.stats import norm

from cbb.fetch.odds_api_hist import NY_BOOKS_EVER
from cbb.predict.score import value

NEW, OLD = (2022, 2023), (2024, 2025, 2026)
W = "/home/claude/work/"


def load():
    """Every pregame DraftKings look (11, 17, 21 ET) with v1 and v2 as of that day, and the best NY line for each side."""
    raw = pd.read_csv(W + "oa_hist_matched.csv.gz", low_memory=False)
    t = pd.to_datetime(raw.date_req, utc=True).dt.tz_convert("America/New_York")
    raw["look"], raw["hr"] = t.dt.tz_localize(None).dt.normalize(), t.dt.hour
    raw = raw[raw.hr.isin([11, 17, 21])].copy()
    raw["snap"], raw["tip"] = pd.to_datetime(raw.snap, utc=True, format="mixed"), pd.to_datetime(raw.tip, utc=True, format="mixed")
    k = ["game_id", "pred_margin", "home_games", "away_games"]
    P = []
    for lag in (0, 1, 2):
        a = pd.read_csv(f"data/backtests/v1_lag{lag}.csv.gz", usecols=k + ["season", "date", "margin", "neutral", "conference_game", "home_id", "away_id"])
        b = pd.read_csv(f"data/backtests/v2_lag{lag}.csv.gz", usecols=["game_id", "pred_margin"]).rename(columns={"pred_margin": "v2"})
        P.append(a.merge(b, on="game_id").assign(lag=lag))
    P = pd.concat(P)
    P = P[P.season.between(2022, 2026)]
    P["look"] = pd.to_datetime(P.date) - pd.to_timedelta(P.lag, unit="D")
    el = pd.read_csv("data/processed/espn_lines.csv.gz", usecols=["game_id", "close_margin"])
    P = P.merge(el, on="game_id", how="left")
    x = raw[raw.book_key == "draftkings"][["game_id", "look", "hr", "snap", "tip", "home_spread"]].drop_duplicates(["game_id", "snap"])
    x = x.merge(P, on=["game_id", "look"]).dropna(subset=["pred_margin"])
    x["edge_h"] = x.pred_margin + x.home_spread                      # + = the model likes the home team more than DraftKings does
    x["side"], x["edge"] = np.sign(x.edge_h), x.edge_h.abs()
    x["dog"] = x.side * x.home_spread > 0
    x["sp_dk"] = x.side * x.home_spread
    x["v2x"] = x.side * (x.v2 - x.pred_margin)
    x["hrs"] = (x.tip - x.snap).dt.total_seconds() / 3600
    b = raw[raw.book_key.isin(NY_BOOKS_EVER)].merge(x[["game_id", "snap", "side"]], on=["game_id", "snap"])
    b["sp"] = b.side * b.home_spread
    b["pr"] = pd.Series(np.where(b.side > 0, b.home_price, b.away_price)).fillna(-110).to_numpy()
    b["sc"] = b.sp + np.where(b.pr < 0, b.pr + 110, b.pr - 90) / 20
    x = x.merge(b.sort_values("sc").groupby(["game_id", "snap"]).last()[["sp", "pr", "book_key"]].reset_index(), on=["game_id", "snap"])
    # All books' median at the last look: stands in where the ESPN close is missing (two sources disagreed on the favorite; the books settle
    # it) or 5+ points away from it (added Jan 1 after the first run, with the two line filters in analysis_oddsapi_hist.py).
    last = raw[raw.snap == raw.groupby("game_id").snap.transform("max")].groupby("game_id").home_spread.median()
    x["oa_close"] = -x.game_id.map(last)
    x["espn_close"] = x.close_margin
    x["close_margin"] = x.close_margin.where((x.close_margin - x.oa_close).abs() < 5, x.oa_close)
    return x


def absences(x):
    """Known absences as points for our side (cbb.model.players study). The night before a game the number is only right if neither team plays that night."""
    a = pd.read_parquet(W + "players/scored.parquet", columns=["game_id", "adj_b"]).drop_duplicates("game_id").set_index("game_id").adj_b
    g = pd.read_csv("data/processed/games.csv.gz", usecols=["game_date", "home_id", "away_id"])
    played = set(zip(g.game_date, g.home_id)) | set(zip(g.game_date, g.away_id))
    day = x.look.dt.strftime("%Y-%m-%d")
    busy = np.array([(d, h) in played or (d, v) in played for d, h, v in zip(day, x.home_id, x.away_id)]) & (x.lag > 0).to_numpy()
    return np.where(busy, 0.0, x.side * x.game_id.map(a).fillna(0.0))


def first(x, lo, hi, dog=True, e="edge"):
    """First look at which the edge is lo+; kept only if it is still under hi then."""
    y = x[(x[e] >= lo) & (x.dog == dog)].sort_values("snap").groupby("game_id", as_index=False).first()
    return y[y[e] < hi]


def show(y, lab, close="close_margin"):
    y = y.dropna(subset=[close, "sp"])
    if len(y) < 3:
        print(f"  {lab:34s} n={len(y)}")
        return
    res, lv = np.sign(y.side * y.margin + y.sp), y.sp + y.side * y[close]
    dec = np.where(y.pr < 0, 100 / -y.pr, y.pr / 100)
    u = np.where(res > 0, dec, np.where(res < 0, -1, 0))
    n, w, l = len(y), int((res > 0).sum()), int((res < 0).sum())
    print(f"  {lab:34s} n={n:4d} {w:3d}-{l:<3d} {100 * w / max(w + l, 1):5.1f}%  line value {lv.mean():+.2f} (t {lv.mean() / (lv.std() / n ** .5):.1f})"
          f"  return {100 * u.mean():+5.1f}% +-{100 * u.std() / n ** .5:.0f}  fair {100 * norm.cdf(lv / 11.4).mean():.1f}% vs need {100 * (1 / (1 + dec)).mean():.1f}%")


def both(y, lab):
    print(f"== {lab}")
    have = sorted(y.season.unique())
    if set(NEW) & set(have):
        show(y[y.season.isin(NEW)], "NEW: 2021-22 + 2022-23")
    for s in have:
        show(y[y.season == s], f"  {s - 1}-{str(s)[2:]}")
    show(y[y.season.isin(OLD)], "2023-24 to 2025-26")
    if set(NEW) & set(have):
        show(y, "all five")


if __name__ == "__main__":
    x = load()
    ny = set(pd.read_csv("data/external/ny_teams.csv").team_id)
    x = x[(np.minimum(x.home_games, x.away_games) >= 4) & ~(x.home_id.isin(ny) | x.away_id.isin(ny)) & (x.home_spread != 0)]
    if "--old" in sys.argv:
        x = x[x.season.isin(OLD)]
    print(f"{len(x)} looks, {x.game_id.nunique()} games;", x.groupby("season").game_id.nunique().to_dict())
    x["absent"] = absences(x)
    x["score"] = value(x.edge, x.v2x, x.hrs, x.absent)
    r = first(x, 5, 99)
    both(r, "1. THE RULE: v1 5+ off DraftKings, underdog, best NY line")
    print("  close taken from the books' last look:", int((r.close_margin != r.espn_close).sum()))
    show(r[r.lag == 0], "game-day lines only, all")
    show(r[r.lag > 0], "seen the day before or earlier, all")
    if (x.season == 2022).any():
        new = pd.read_csv("data/processed/preseason_features.csv.gz")
        out = set(new[(new.season == 2022) & (new.new_d1 == 1)].team_id)
        q = r[(r.season == 2022) & (r.home_id.isin(out) | r.away_id.isin(out))]
        show(q, "2021-22 with a team that sat out")
        show(r[r.season.isin(NEW) & ~r.game_id.isin(q.game_id)], "NEW without those")
    d = first(x, 4, 5)
    d["top"] = d.score >= 0.9
    both(d[d.top], "2a. 4-5 points off, play score 0.9+ (top group)")
    both(d[~d.top], "    4-5 points off, the rest")
    for lo, hi in ((1.2, 9), (0.9, 1.2), (0.6, 0.9), (-9, 0.6)):
        both(r[(r.score >= lo) & (r.score < hi)], f"2b. rule plays with a play score of {lo} to {hi}")
    both(first(x, 5, 99, dog=False), "2c. favorites 5+ (tracked, not played)")
    z = x.assign(edge2=(x.v2 + x.home_spread).abs(), side2=np.sign(x.v2 + x.home_spread))
    z = z[z.side2 == z.side]                                         # same side as v1, so the best line on file is the right one
    both(first(z, 5, 99, e="edge2"), "2d. v2's rule plays (where v1 leans the same way)")
    near = first(x, 4.5, 5)
    near = near[(near.sp - near.sp_dk + near.edge) >= 5]
    both(near, "2e. near plays: DraftKings 4.5-5, another NY book 5+")
    r.to_csv(W + "rule5_plays.csv", index=False)
