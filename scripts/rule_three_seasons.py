"""The rule on every-book lines for 2023-24, 2024-25 and 2025-26 (Dec 22, 2026). Same three times of day each season
(11 am, 5 pm, 9 pm ET), DraftKings trigger, bet at the best NY book (points + cents/20), NY schools excluded, line value vs the
ESPN consensus close. Run analysis_oddsapi_hist.py first.   PYTHONPATH=src python scripts/rule_three_seasons.py"""
import numpy as np
import pandas as pd
from scipy.stats import norm

from cbb.fetch.odds_api import NY_BOOKS

raw = pd.read_csv("/home/claude/work/oa_hist_matched.csv.gz", low_memory=False)
raw["hr"] = pd.to_datetime(raw.date_req, utc=True).dt.tz_convert("America/New_York").dt.hour
raw = raw[raw.hr.isin([11, 17, 21])]
el = pd.read_csv("data/processed/espn_lines.csv.gz", usecols=["game_id", "close_margin"])
ny = set(pd.read_csv("data/external/ny_teams.csv").team_id)


def flags(tag, lo, hi, side):
    d = pd.read_csv(f"data/backtests/{tag}.csv.gz").merge(el, on="game_id")
    d = d[d.season.between(2024, 2026) & (np.minimum(d.home_games, d.away_games) >= 4) & ~(d.home_id.isin(ny) | d.away_id.isin(ny))]
    x = raw[raw.book_key == "draftkings"][["game_id", "snap", "tip", "home_spread"]].merge(
        d[["game_id", "season", "date", "pred_margin", "margin", "close_margin", "conference_game", "neutral"]], on="game_id")
    x = x[x.home_spread != 0].dropna(subset=["pred_margin", "close_margin"]).sort_values("snap")
    x["side"] = np.sign(x.pred_margin + x.home_spread)
    x["edge"] = (x.pred_margin + x.home_spread).abs()
    x["dog"] = x.side * x.home_spread > 0
    y = x[(x.edge >= lo) & (x.dog == (side == "dog"))].groupby("game_id", as_index=False).first()
    y = y[y.edge < hi]
    b = raw[raw.book_key.isin(NY_BOOKS)].merge(y[["game_id", "snap", "side"]], on=["game_id", "snap"])
    b["sp"] = np.where(b.side > 0, b.home_spread, -b.home_spread)
    b["pr"] = pd.Series(np.where(b.side > 0, b.home_price, b.away_price)).fillna(-110).to_numpy()
    b["sc"] = b.sp + np.where(b.pr < 0, b.pr + 110, b.pr - 90) / 20
    b = b.sort_values("sc").groupby("game_id").last()[["sp", "pr"]]
    return y.merge(b, left_on="game_id", right_index=True)


def show(y, lab):
    if len(y) < 3:
        print(f"  {lab:20s} {len(y)}")
        return
    res = np.sign(y.side * y.margin + y.sp)
    clv = y.sp + y.side * y.close_margin
    dec = np.where(y.pr < 0, 100 / -y.pr, y.pr / 100)
    u = np.where(res > 0, dec, np.where(res < 0, -1, 0))
    n = len(y)
    print(f"  {lab:20s} n={n:4d}  {(res > 0).sum():3d}-{(res < 0).sum():<3d} {100 * (res > 0).sum() / max((res != 0).sum(), 1):5.1f}%  line value {clv.mean():+.2f} +-{clv.std() / n ** .5:.2f}"
          f"  return {100 * u.mean():+5.1f}% +-{100 * u.std() / n ** .5:.0f}  close-implied win {100 * norm.cdf(clv / 11.4).mean():.1f}%, need {100 * (1 / (1 + dec)).mean():.1f}%")


if __name__ == "__main__":
    for tag in ("v1", "v2"):
        for lab, lo, hi, side in (("UNDERDOG 5+ (the rule)", 5, 99, "dog"), ("underdog 4-5", 4, 5, "dog"), ("favorite 5+", 5, 99, "fav")):
            y = flags(tag, lo, hi, side)
            print(f"== {tag}: {lab}")
            show(y, "all three")
            for s in (2024, 2025, 2026):
                show(y[y.season == s], f"{s - 1}-{str(s)[2:]}")
            if side == "dog" and lo == 5:
                md = y.date.str[5:7]
                show(y[md.isin(["11", "12"])], "Nov-Dec")
                show(y[~md.isin(["11", "12"])], "Jan on")
                for a, b in ((5, 6), (6, 8), (8, 99)):
                    show(y[(y.edge >= a) & (y.edge < b)], f"edge {a}-{b}")
                h = (pd.to_datetime(y.tip) - pd.to_datetime(y.snap)).dt.total_seconds() / 3600
                show(y[h < 6], "flagged <6 h to tip")
                show(y[h >= 6], "flagged 6+ h")
                nt = y.neutral.astype(bool)
                show(y[~nt & (y.side > 0)], "home dog")
                show(y[~nt & (y.side < 0)], "road dog")
                show(y[nt], "neutral")
                show(y[y.sp >= 16], "+16 or more")
                show(y[y.sp < 16], "under +16")
