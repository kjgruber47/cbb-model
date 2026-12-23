"""Other uses of the every-book history (Dec 22, 2026; Kyle: "anything else to test on that season of data?").
Definitions fixed before looking; all three seasons, by season. Same broken-quote filter as analysis_oddsapi_hist.py (run it first).
 1. OUTLIER, no model: a NY book 1.5+ pts better than the median of the other books (4+ others) -> bet that side there.
 2. NEAR play: dog, DraftKings 4.5-5 off v1, another NY book has the 5+ line (the live "CBB play at <book>" alert).
 3. STAR fade: against a team whose 27%+ star missed its last game, first line of the day before / day of, best NY line.
    PYTHONPATH=src python scripts/book_lines_tests.py"""
import numpy as np
import pandas as pd
from scipy.stats import norm

from cbb.fetch.odds_api import NY_BOOKS

raw = pd.read_csv("/home/claude/work/oa_hist_matched.csv.gz", low_memory=False)
for c in ("snap", "tip"):
    raw[c] = pd.to_datetime(raw[c], utc=True)
el = pd.read_csv("data/processed/espn_lines.csv.gz", usecols=["game_id", "close_margin"])
d = pd.read_csv("data/backtests/v1.csv.gz").merge(el, on="game_id")
d = d[d.season.between(2024, 2026)].dropna(subset=["close_margin", "margin"])
ny = set(pd.read_csv("data/external/ny_teams.csv").team_id)
d["ny_school"] = d.home_id.isin(ny) | d.away_id.isin(ny)
r = raw.merge(d[["game_id", "season", "date", "margin", "close_margin", "pred_margin", "home_games", "away_games", "home_id", "away_id", "ny_school"]],
              on="game_id", suffixes=("_x", ""))
r = r[~r.ny_school]


def show(lab, sp, pr, side, margin, close, season):
    y = pd.DataFrame({"sp": sp, "pr": pr, "side": side, "m": margin, "c": close, "s": season}).dropna(subset=["sp", "c"])
    y["pr"] = y.pr.fillna(-110)
    for nm, q in [("all", y)] + [(f"{s - 1}-{str(s)[2:]}", y[y.s == s]) for s in (2024, 2025, 2026)]:
        if len(q) < 5:
            print(f"  {lab:34s} {nm:8s} n={len(q)}")
            continue
        res, clv = np.sign(q.side * q.m + q.sp), q.sp + q.side * q.c
        dec = np.where(q.pr < 0, 100 / -q.pr, q.pr / 100)
        u = np.where(res > 0, dec, np.where(res < 0, -1.0, 0.0))
        n = len(q)
        print(f"  {lab:34s} {nm:8s} n={n:5d} {(res > 0).sum():4d}-{(res < 0).sum():<4d} {100 * (res > 0).sum() / (res != 0).sum():5.1f}%  line value {clv.mean():+.2f} +-{clv.std() / n ** .5:.2f}"
              f"  return {100 * u.mean():+5.1f}% +-{100 * u.std() / n ** .5:.1f}  price {np.where(q.pr < 0, q.pr, q.pr).mean():.0f}  close-implied {100 * norm.cdf(clv / 11.4).mean():.1f}% need {100 * (1 / (1 + dec)).mean():.1f}%")


# 1. outliers (no model)
print("1. one NY book off the others' median")
g = r.groupby(["game_id", "snap"]).home_spread
r["n"] = g.transform("size")
piv = r.pivot_table(index=["game_id", "snap"], columns="book_key", values="home_spread")
A = piv.to_numpy()
others = np.full(A.shape, np.nan)
for j in range(A.shape[1]):
    B = np.delete(A, j, axis=1)
    ok = (~np.isnan(B)).sum(1) >= 4
    others[ok, j] = np.nanmedian(B[ok], axis=1)
o = pd.DataFrame(others, index=piv.index, columns=piv.columns).stack().rename("others").reset_index()
x = r.merge(o, on=["game_id", "snap", "book_key"])
x = x[x.book_key.isin(NY_BOOKS)].copy()
x["gap"] = x.home_spread - x.others                                   # + = better for the home side at this book
x["side"] = np.sign(x.gap)
x["sp"] = np.where(x.side > 0, x.home_spread, -x.home_spread)
x["pr"] = np.where(x.side > 0, x.home_price, x.away_price)
x["age"] = (x.snap - pd.to_datetime(x.book_update, utc=True)).dt.total_seconds() / 60
for lo, hi in ((1, 1.5), (1.5, 2), (2, 5)):
    y = x[(x.gap.abs() >= lo) & (x.gap.abs() < hi)].sort_values(["snap", "gap"]).groupby("game_id", as_index=False).first()
    show(f"{lo}-{hi} pts better", y.sp, y.pr, y.side, y.margin, y.close_margin, y.season)
y = x[x.gap.abs() >= 1.5].sort_values("snap").groupby("game_id", as_index=False).first()
y["ex"] = y.others * y.side + y.side * y.close_margin                 # the others' line vs the close: did the market move to the outlier?
print("   1.5+: quote age, minutes, median", round(y.age.median(), 1), "| 90th pct", round(y.age.quantile(.9), 1), "| by book", y.book_key.value_counts().to_dict())
print(f"   the other books' own line at that moment vs the close, our side: {y.ex.mean():+.2f}")

# 2. near plays
print("2. DraftKings 4.5-5 off, another NY book has 5+")
k = r[r.book_key == "draftkings"].copy()
k["side"] = np.sign(k.pred_margin + k.home_spread)
k["edge"] = (k.pred_margin + k.home_spread).abs()
k = k[(k.side * k.home_spread > 0) & (np.minimum(k.home_games, k.away_games) >= 4)]
first5 = k[k.edge >= 5].groupby("game_id").snap.min()
k = k[(k.edge >= 4.5) & (k.edge < 5)]
b = r[r.book_key.isin(NY_BOOKS) & (r.book_key != "draftkings")].merge(k[["game_id", "snap", "side"]], on=["game_id", "snap"])
b["sp"] = b.side * b.home_spread
b["pr"] = np.where(b.side > 0, b.home_price, b.away_price)
b = b[b.sp + b.side * b.pred_margin >= 5]
b["sc"] = b.sp + np.where(b.pr.fillna(-110) < 0, b.pr.fillna(-110) + 110, b.pr.fillna(-110) - 90) / 20
b = b.sort_values(["snap", "sc"], ascending=[True, False]).groupby("game_id", as_index=False).first()
show("all near plays", b.sp, b.pr, b.side, b.margin, b.close_margin, b.season)
later = b.game_id.map(first5)
q = b[~(later <= b.snap)]
show("not already a DraftKings play", q.sp, q.pr, q.side, q.margin, q.close_margin, q.season)

# 3. star fade (states from scripts/stars.py; 'missed last game' is known the night before)
print("3. against a team whose star missed its last game, best NY line")
st = pd.read_csv("/home/claude/work/star_states.csv.gz")
st = st[st.state.isin(["cont_out", "returns"])][["game_id", "team_id", "share"]]
f = r[r.book_key.isin(NY_BOOKS)].merge(st, on="game_id")
f = f[(f.team_id == f.home_id) | (f.team_id == f.away_id)]
f["side"] = np.where(f.team_id == f.home_id, -1, 1)                   # bet the opponent
f["sp"] = f.side * f.home_spread
f["pr"] = pd.Series(np.where(f.side > 0, f.home_price, f.away_price), index=f.index).fillna(-110)
f["sc"] = f.sp + np.where(f.pr < 0, f.pr + 110, f.pr - 90) / 20
f = f[f.groupby(["game_id", "team_id"]).book_key.transform("size") > 0]
for when, asc in (("first line", True), ("last line", False)):
    z = f.sort_values(["snap", "sc"], ascending=[asc, False]).groupby(["game_id", "team_id"], as_index=False).first()
    for lab, q in (("27%+ star", z[z.share >= .27]), ("22-27%", z[(z.share >= .22) & (z.share < .27)]), ("18-22%", z[z.share < .22])):
        show(f"{lab}, {when}", q.sp, q.pr, q.side, q.margin, q.close_margin, q.season)
