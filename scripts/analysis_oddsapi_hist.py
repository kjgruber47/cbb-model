"""Odds API history (2021-22 to 2023-24 at 3 snapshots a day; 2024-25, 2025-26 at 4): match to ESPN games, then (2023-24 on)
A) which books post first / how soft their first lines are,
B) the rule (5+ dog vs DraftKings, both teams 4+ games) bet at DraftKings vs best NY vs best incl. offshore,
C) how much shopping adds."""
import glob
import sys

import numpy as np
import pandas as pd
from scipy.stats import norm

sys.path.insert(0, "src")
from cbb.fetch.odds_api import match, NY_BOOKS, BOOKS  # noqa: E402
from cbb.fetch.odds_api_hist import NY_BOOKS_EVER  # noqa: E402

H = "data/external/oddsapi_hist"
raw = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(f"{H}/20*/*.csv.gz"))], ignore_index=True)
_t = pd.to_datetime(raw.commence_time, utc=True)
raw["season"] = _t.dt.year + (_t.dt.month >= 7)
print("rows", len(raw), "events", raw.event_id.nunique())

# --- match events to ESPN games
sch = []
for s in sorted(raw.season.unique()):
    d = pd.read_csv(f"data/raw/espn/mbb_schedule_{s}.csv", low_memory=False,
                    usecols=["id", "date", "home_id", "away_id", "home_display_name", "away_display_name"])
    sch.append(d)
sch = pd.concat(sch).rename(columns={"id": "game_id", "date": "start_utc", "home_display_name": "home",
                                     "away_display_name": "away"})
sch["game_id"] = sch.game_id.astype(str)
ev = raw.drop_duplicates("event_id")[["event_id", "commence_time", "home_team", "away_team"]]
ev = ev.rename(columns={"event_id": "id"}).to_dict("records")
sch["d"] = pd.to_datetime(sch.start_utc, utc=True).dt.date
m = {}
for day, grp in pd.DataFrame(ev).groupby(pd.to_datetime(pd.DataFrame(ev).commence_time, utc=True).dt.date):
    cand = sch[(sch.d >= day - pd.Timedelta(days=1)) & (sch.d <= day + pd.Timedelta(days=1))]
    m.update(match(grp.to_dict("records"), cand))
print(f"matched {len(m)} of {len(ev)} events")
raw = raw[raw.event_id.isin(m)].copy()
raw["game_id"] = raw.event_id.map(lambda e: m[e][0])
# The API swaps home/away for some neutral-site events between snapshots (45 of 17,374): m[e][1] is for the names in the
# event's first row, so rows with the names the other way round flip. (Until Dec 22, 2026 one orientation was used for all
# of an event's rows, which made ~18 false plays with 5-30 pt "edges" and mis-graded results.)
first_home = {e["id"]: e["home_team"] for e in ev}
same = pd.Series([m[e][1] == (h == first_home[e]) for e, h in zip(raw.event_id, raw.home_team)], index=raw.index)
raw["home_spread"] = np.where(same, raw.home_point, raw.away_point)        # ESPN-home view
raw["home_price"] = np.where(same, raw.home_price, raw.away_price)
raw["away_price"] = np.where(same, raw.away_price, raw.home_price)
raw = raw.dropna(subset=["home_spread"])
raw["snap"] = pd.to_datetime(raw.snapshot_ts, utc=True)
# A book whose line is 5+ pts from the median of the others at the same time is a broken quote, not an offer: drop it.
_med = raw.groupby(["game_id", "snap"]).home_spread.transform("median")
_n = raw.groupby(["game_id", "snap"]).home_spread.transform("size")
_bad = (_n >= 3) & ((raw.home_spread - _med).abs() >= 5)
print(f"broken quotes dropped: {_bad.sum()} of {len(raw)}")
raw = raw[~_bad]
# Pregame only, by BOTH clocks: the API's tip time is now and then hours late, and its "line" is then an in-game one (Iowa State -
# Kentucky, March 22, 2026: +11.5 on a 5.5-point favorite, counted as a rule win until Jan 1, 2027).
_es = pd.to_datetime(raw.game_id.map(sch.drop_duplicates("game_id").set_index("game_id").start_utc), utc=True)
raw["tip"] = pd.concat([pd.to_datetime(raw.commence_time, utc=True), _es], axis=1).min(axis=1)
_late = raw.snap >= raw.tip
print(f"looks after tip dropped: {_late.sum()} rows in {raw[_late].game_id.nunique()} games")
raw = raw[~_late].copy()
# Wrong team favored: a quote that mirrors the game's usual line (Montana State +7 at DraftKings' first look, -8 everywhere after). Only on
# lines of 5+, where that can't be ordinary movement.
_m = raw.groupby("game_id").home_spread.transform("median")
_mir = ((raw.home_spread + _m).abs() <= 2) & (_m.abs() >= 5)
print(f"wrong-side quotes dropped: {_mir.sum()} in {raw[_mir].game_id.nunique()} games")
raw = raw[~_mir]
raw["book"] = raw.book_key.map({**BOOKS, **NY_BOOKS_EVER}).fillna(raw.book_key)
raw["ny"] = raw.book_key.isin(NY_BOOKS_EVER)
raw.to_csv("/home/claude/work/oa_hist_matched.csv.gz", index=False)
if "--match-only" in sys.argv:
    print(raw.groupby("season").agg(rows=("game_id", "size"), games=("game_id", "nunique"), books=("book_key", "nunique")).to_string())
    sys.exit()
raw = raw[raw.season >= 2024]                                              # the Dec 16-22 analysis below: three seasons, our ten books

# --- results and model
hist = pd.read_csv("data/backtests/v1.csv.gz", dtype={"game_id": str})
hist = hist[hist.season.isin([2024, 2025, 2026])]
el = pd.read_csv("data/processed/espn_lines.csv.gz", dtype={"game_id": str})[["game_id", "close_margin"]]
g = hist.merge(el, on="game_id", how="left")
g = g[g.game_id.isin(raw.game_id)]
# consensus close from this data: median of all books at the last pregame snapshot
last = raw[raw.snap == raw.groupby("game_id").snap.transform("max")]
g = g.merge(last.groupby("game_id").home_spread.median().rename("oa_close_spread"), on="game_id", how="left")
g["close_m"] = (-g.oa_close_spread).fillna(g.close_margin)
SD = 11.4
print("games with model + lines:", len(g))

# ---- A) who posts first, and how soft
first = raw.sort_values("snap").groupby(["game_id", "book"]).first().reset_index()
first = first.merge(g[["game_id", "close_m"]], on="game_id")
first["err"] = (-first.home_spread - first.close_m).abs()
firsts = first.groupby("game_id").snap.transform("min")
first["is_first"] = first.snap == firsts
first["hrs_before"] = (first.tip - first.snap).dt.total_seconds() / 3600
A = first.groupby("book").agg(games=("game_id", "nunique"), first_or_tied=("is_first", "mean"),
                              median_hrs_before_tip=("hrs_before", "median"),
                              first_line_off_close=("err", "mean")).sort_values("first_or_tied", ascending=False)
print("\n== A) first lines by book (share of games where the book was among the first to post; how far its first line was from the close)")
print(A.round(2).to_string())

# ---- B) the rule at each snapshot
def cents(p):
    p = p.astype(float).fillna(-110)
    return np.where(p < 0, p + 110, p - 90)

r = raw.merge(g[["game_id", "pred_margin", "home_games", "away_games", "margin", "close_m", "season"]].rename(
    columns={"season": "s"}), on="game_id")
r = r[np.minimum(r.home_games, r.away_games) >= 4]
dk = r[r.book_key == "draftkings"].copy()
dk["edge_h"] = dk.pred_margin - (-dk.home_spread)                  # + = model likes home more than DK
dk["side"] = np.sign(dk.edge_h)
dk["dog"] = (dk.side * np.sign(-dk.home_spread)) < 0               # side is the underdog at DK
q = dk[(dk.edge_h.abs() >= 5) & dk.dog & (dk.home_spread != 0)].sort_values("snap")
flag = q.groupby("game_id").first().reset_index()[["game_id", "snap", "side", "home_spread", "home_price",
                                                     "away_price", "pred_margin", "margin", "close_m", "s"]]
print(f"\n== B) rule flags (DraftKings-triggered, at 4x/day snapshots): {len(flag)}")


def best_at(fl, books):
    out = []
    for f in fl.itertuples():
        x = r[(r.game_id == f.game_id) & (r.snap == f.snap) & r.book_key.isin(books)]
        if not len(x):
            out.append((np.nan, np.nan, None))
            continue
        ours = (x.home_spread if f.side > 0 else -x.home_spread)
        price = (x.home_price if f.side > 0 else x.away_price)
        score = ours + cents(price) / 20
        i = int(np.argmax(score.values))
        out.append((ours.values[i], price.values[i], x.book.values[i]))
    return out


def grade(fl, spread, price, label):
    y = fl.assign(spread=spread, price=price).dropna(subset=["spread"])
    team_margin = y.side * y.margin
    res = np.sign(team_margin + y.spread)
    # our spread at close = -(side * close_margin); clv = spread now - spread at close
    clv = y.spread - (-(y.side * y.close_m))
    p = y.price.astype(float).fillna(-110)
    dec = np.where(p < 0, 1 + 100 / -p, 1 + p / 100)
    units = np.where(res > 0, dec - 1, np.where(res < 0, -1, 0))
    w, l = (res > 0).sum(), (res < 0).sum()
    print(f"{label:34s} n={len(y):4d}  {w}-{l} ({100 * w / max(w + l, 1):.1f}%)  "
          f"avg spread gain vs DK {np.nanmean(y.spread - y.dk_spread):+.2f}  avg price {p.mean():.0f}  "
          f"CLV {clv.mean():+.2f}  fair {100 * norm.cdf(clv / SD).mean():.1f}%  ROI {100 * units.mean():+.1f}%")


flag["dk_spread"] = np.where(flag.side > 0, flag.home_spread, -flag.home_spread)
flag["dk_price"] = np.where(flag.side > 0, flag.home_price, flag.away_price)
ny = best_at(flag, list(NY_BOOKS))
allb = best_at(flag, list(BOOKS))
flag["ny_spread"], flag["ny_price"], flag["ny_book"] = zip(*ny)
flag["all_spread"], flag["all_price"], flag["all_book"] = zip(*allb)
for s in (None, 2024, 2025, 2026):
    f = flag if s is None else flag[flag.s == s]
    print(f"-- {'all three seasons' if s is None else s}")
    grade(f, f.dk_spread, f.dk_price, "bet at DraftKings")
    grade(f, f.ny_spread, f.ny_price, "bet at best NY book")
    grade(f, f.all_spread, f.all_price, "bet at best incl. offshore")
print("\nbest NY book chosen:", flag.ny_book.value_counts().to_dict())
print("best overall chosen:", flag.all_book.value_counts().to_dict())

# Rule triggered by ANY NY book (best NY line 5+ off the model), not just DraftKings
nyr = r[r.ny].copy()
nyr["ours_home"] = nyr.home_spread
rows = []
for (gid, snap), x in nyr.groupby(["game_id", "snap"]):
    pm = x.pred_margin.iloc[0]
    for side in (1, -1):
        sp = x.home_spread if side > 0 else -x.home_spread
        pr = x.home_price if side > 0 else x.away_price
        if (sp <= 0).all():
            continue                                          # not the underdog
        sc = sp + cents(pr) / 20
        i = int(np.argmax(sc.values))
        edge = sp.values[i] + side * pm
        if edge >= 5 and sp.values[i] > 0:
            rows.append({"game_id": gid, "snap": snap, "side": side, "spread": sp.values[i], "price": pr.values[i],
                         "edge": edge, "margin": x.margin.iloc[0], "close_m": x.close_m.iloc[0], "s": x.s.iloc[0]})
anyf = pd.DataFrame(rows).sort_values("snap").groupby("game_id").first().reset_index()
anyf["dk_spread"] = np.nan
print(f"\n== rule triggered by the best NY line instead of DraftKings: {len(anyf)} plays "
      f"({len(set(anyf.game_id) - set(flag.game_id))} not flagged by DraftKings)")
grade(anyf, anyf.spread, anyf.price, "best-NY-triggered, bet at best NY")
extra = anyf[~anyf.game_id.isin(flag.game_id)]
grade(extra, extra.spread, extra.price, "  only the extra plays")
flag.to_csv("/home/claude/work/oa_rule_flags.csv", index=False)
