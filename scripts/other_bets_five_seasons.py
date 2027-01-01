"""Side checks for rule_five_seasons.py (Jan 1, 2027): two watch-list bets at real NY prices over five seasons, then what the rule's numbers say
about bigger gaps, favorites, shopping and waiting. The two bets' results vs the closing line were already in the 2013-26 studies, so
2021-22 and 2022-23 are a new PRICE test here, not new evidence that they win. The cuts of the rule are after the fact: description, not a new rule.
Run analysis_oddsapi_hist.py --match-only and rule_five_seasons.py first.   PYTHONPATH=src python scripts/other_bets_five_seasons.py"""
import contextlib
import io
import sys

import numpy as np
import pandas as pd
from scipy.stats import norm

sys.path.insert(0, "scripts")
with contextlib.redirect_stdout(io.StringIO()):
    import luck_filter_test as L
    import rule_five_seasons as R
from cbb.fetch.odds_api_hist import NY_BOOKS_EVER

NEW, W = R.NEW, R.W


def line(x, lab):
    """x: res (result vs the bet line), lv, pr, season."""
    if len(x) < 5:
        print(f"  {lab:30s} n={len(x)}")
        return
    dec = np.where(x.pr < 0, 100 / -x.pr, x.pr / 100)
    u = np.where(x.res > 0, dec, np.where(x.res < 0, -1, 0))
    w, l, n = int((x.res > 0).sum()), int((x.res < 0).sum()), len(x)
    print(f"  {lab:30s} n={n:5d} {w:4d}-{l:<4d} {100 * w / max(w + l, 1):5.1f}%  return {100 * u.mean():+5.1f}% +-{100 * u.std() / n ** .5:.1f}  line value {x.lv.mean():+.2f} (t {x.lv.mean() / (x.lv.std() / n ** .5):.1f})")


def seasons(x, lab):
    print(lab)
    line(x[x.season.isin(NEW)], "2021-22 + 2022-23")
    for s, g in x.groupby("season"):
        line(g, f"  {s - 1}-{str(s)[2:]}")
    line(x[~x.season.isin(NEW)], "2023-24 to 2025-26")
    line(x, "all five")


def best_ny(raw, side):
    """Best NY number per game and look for `side` (+1 home / -1 away, aligned to raw's rows)."""
    r = raw.assign(s=side)
    r["sp"] = r.s * r.home_spread
    r["pr"] = pd.Series(np.where(r.s > 0, r.home_price, r.away_price), index=r.index).fillna(-110)
    r = r[r.pr.between(-135, 130)]
    r["sc"] = r.sp + np.where(r.pr < 0, r.pr + 110, r.pr - 90) / 20
    return r


raw = pd.read_csv(W + "oa_hist_matched.csv.gz", low_memory=False)
raw = raw[raw.book_key.isin(NY_BOOKS_EVER)].copy()
t = pd.to_datetime(raw.date_req, utc=True).dt.tz_convert("America/New_York")
raw["day"], raw["hr"] = t.dt.strftime("%Y-%m-%d"), t.dt.hour
ny = set(pd.read_csv("data/external/ny_teams.csv").team_id)

# A. hot shooting: bet against the luckier team, gap 4+, with at least one plain sign; best NY line at 11 am on game day
g = L.d0[L.d0.season.between(2022, 2026) & ~(L.d0.home_id.isin(ny) | L.d0.away_id.isin(ny))].dropna(subset=["close_margin", "v2"])
r = raw[raw.hr == 11].drop(columns="season").merge(g, on="game_id")
r = r[r.day == r.date.astype(str).str[:10]]
f = best_ny(r, -np.sign(r.luck)).sort_values("sc").groupby("game_id").last().reset_index()
f["line"] = -f.home_spread
f = L.prep(f, "line")
f["res"], f["lv"] = f.r, f.s * (f.close_margin - f.line)
sign = (f.v2e >= 3) | (f.ab >= .5) | (f.own >= 6)
seasons(f[(f.g >= 4) & sign], "A. Hot-shooting picks (gap 4+ and a plain sign), best NY line at 11 am")
seasons(f[(f.g >= 4) & ~sign], "   gap 4+ with no sign")
seasons(f[f.g < 2], "   gap under 2 (should be nothing: about -4%)")
q = f[(f.g >= 4) & sign].copy()
dec = np.where(q.pr < 0, 100 / -q.pr, q.pr / 100)
q["u"] = np.where(q.res > 0, dec, np.where(q.res < 0, -1, 0))
k = q.groupby("date").u.agg(["sum", "size"])
print(f"   return {100 * q.u.mean():+.1f}%, standard error clustered by day {100 * np.sqrt(((k['sum'] - q.u.mean() * k['size']) ** 2).sum()) / len(q):.1f}")
f.to_parquet("data/interim/luck_bets_five.parquet", index=False)

# B. against a team whose star missed its last game, first look
st = pd.read_csv(W + "star_states.csv.gz")
st = st[st.state.isin(["cont_out", "returns"]) & st.season.between(2022, 2026)][["game_id", "team_id", "share"]]
b = pd.read_csv("data/backtests/v1.csv.gz", usecols=["game_id", "margin", "home_id", "away_id"]).merge(
    pd.read_csv("data/processed/espn_lines.csv.gz", usecols=["game_id", "close_margin"]), on="game_id").dropna(subset=["close_margin"])
b = b[~(b.home_id.isin(ny) | b.away_id.isin(ny))]
z = raw.merge(st, on="game_id").merge(b, on="game_id")
z = best_ny(z, np.where(z.team_id == z.home_id, -1, 1)).sort_values(["snap", "sc"], ascending=[True, False]).groupby(["game_id", "team_id"], as_index=False).first()
z["res"], z["lv"] = z.sp + z.s * z.margin, z.sp + z.s * z.close_margin
seasons(z[z.share >= .27], "B. Against a team whose 27%+ star missed its last game, best NY line at the first look")
seasons(z[(z.share >= .18) & (z.share < .27)], "   18-27% stars")

# C. the rule's own plays, after the fact
x = R.load()
x = x[(np.minimum(x.home_games, x.away_games) >= 4) & ~(x.home_id.isin(ny) | x.away_id.isin(ny)) & (x.home_spread != 0)].dropna(subset=["close_margin"])
x["res"], x["lv"] = x.sp + x.side * x.margin, x.sp + x.side * x.close_margin
dog, fav = R.first(x, 5, 99), R.first(x, 5, 99, dog=False)
print("C. Five seasons, by size of the gap (underdogs, first look at 5+)")
for lo, hi in ((5, 6), (6, 7), (7, 8), (8, 99)):
    line(dog[(dog.edge >= lo) & (dog.edge < hi)], f"{lo}-{hi}")
print("   first look at which the gap is at least")
for lo in (4, 5, 6, 7):
    line(R.first(x, lo, 99), f"{lo}+ underdogs")
line(fav, "5+ favorites")
line(pd.concat([dog, fav]), "5+ either side")
d = dog.assign(pr=-110.0, res=dog.sp_dk + dog.side * dog.margin, lv=dog.sp_dk + dog.side * dog.close_margin)
line(d, "the rule at DraftKings, -110")
nx = x[["game_id", "snap", "side", "sp", "pr", "home_spread", "margin", "close_margin", "season", "hrs"]].merge(dog[["game_id", "snap", "side"]].rename(columns={"snap": "s0", "side": "side0"}), on="game_id")
nx = nx[(nx.snap > nx.s0) & (nx.side == nx.side0)].sort_values("snap").groupby("game_id", as_index=False).first()
nx["res"], nx["lv"] = nx.sp + nx.side * nx.margin, nx.sp + nx.side * nx.close_margin
print("   waiting one look (4-14 h) on plays that had another one")
line(dog[dog.game_id.isin(nx.game_id)], "bet at the flag")
line(nx, "bet at the next look")
need = lambda p: 11.4 * norm.ppf(p)
print(f"   line value needed to break even at these prices: {need((1 / (1 + np.where(dog.pr < 0, 100 / -dog.pr, dog.pr / 100))).mean()):.2f} points")
