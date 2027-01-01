"""What catching a line within 30 minutes is worth against looking at 11 am, 5 pm and 9 pm ET (Jan 1, 2027): the rule on this season's own
DraftKings log, both ways, same games and same model numbers. Bridges rule_five_seasons.py (three looks a day) to the live alerts.
PYTHONPATH=src python scripts/looks_vs_live.py"""
import numpy as np
import pandas as pd

from cbb.evaluate import paper as P

S = [2027]
ny = set(pd.read_csv("data/external/ny_teams.csv").team_id)
lines = P.dk_lines()
log = P.model_numbers().merge(lines[["game_id", "start", "close_margin"]], on="game_id").merge(P.results(S), on="game_id").merge(P.canonical(S)[["game_id", "c_home", "c_away"]], on="game_id")
log["run"], log["start"] = pd.to_datetime(log.run, utc=True), pd.to_datetime(log.start, utc=True)
log = log[(log.run < log.start) & (log.date >= "2026-11-06") & ~(log.c_home.isin(ny) | log.c_away.isin(ny))].dropna(subset=["pred_margin", "market_margin", "close_margin"]).sort_values("run")
gp = P.games_before(S)
cnt = {t: np.sort(x.date.to_numpy()) for t, x in gp.groupby("team")}
n = lambda t, d: int(np.searchsorted(cnt.get(t, np.array([])), d))
u = log.drop_duplicates("game_id")
mg = {i: min(n(a, d), n(b, d)) for i, a, b, d in zip(u.game_id, u.c_home, u.c_away, u.date)}
log = log[log.game_id.map(mg) >= 4].copy()

# the same log as seen at 11, 17 and 21 ET only: the last row before each look
days = pd.date_range("2026-11-05", log.start.max().tz_convert("America/New_York").strftime("%Y-%m-%d"), freq="D", tz="America/New_York")
T = pd.DataFrame({"look": sorted((d + pd.Timedelta(hours=h)).tz_convert("UTC") for d in days for h in (11, 17, 21))})
T["look"] = T.look.astype(log.run.dtype)
parts = []
for gid, g in log.groupby("game_id"):
    w = T[(T.look >= g.run.min()) & (T.look < g.start.iloc[0])]
    if len(w):
        parts.append(pd.merge_asof(w, g, left_on="look", right_on="run"))
fixed = pd.concat(parts).assign(run=lambda d: d.look)


def plays(x, pts=5.0, hi=99):
    x = x.assign(side=np.sign(x.pred_margin - x.market_margin), edge=(x.pred_margin - x.market_margin).abs())
    x = x[(x.side * x.market_margin < 0) & (x.edge >= pts)].sort_values("run").drop_duplicates("game_id")
    x = x[x.edge < hi]
    return x.assign(sp=-x.side * x.market_margin, lv=x.side * (x.close_margin - x.market_margin), res=x.side * (x.actual_margin - x.market_margin))


def show(y, lab):
    w, l = int((y.res > 0).sum()), int((y.res < 0).sum())
    print(f"  {lab:44s} n={len(y):3d} {w}-{l}  line value {y.lv.mean():+.2f} +-{y.lv.std() / max(len(y), 1) ** .5:.2f}")


for lab, lo, hi in (("The rule (underdog, 5+)", 5, 99), ("Underdogs 4+", 4, 99)):
    a, b = plays(log, lo, hi), plays(fixed, lo, hi)
    print(lab)
    for nm, m in (("whole season", lambda y: y.date >= "2026-11-06"), ("before Dec 12 (the rule was found on these)", lambda y: y.date < "2026-12-12"), ("Dec 12 on", lambda y: y.date >= "2026-12-12")):
        show(a[m(a)], f"live log, {nm}")
        show(b[m(b)], f"three looks, {nm}")
    both = a.merge(b[["game_id", "lv", "run"]], on="game_id", suffixes=("", "_b"))
    d = both.lv - both.lv_b
    print(f"  plays both ways see: {len(both)}, line value {both.lv.mean():+.2f} live vs {both.lv_b.mean():+.2f} at the looks (difference {d.mean():+.2f} +-{d.std() / len(d) ** .5:.2f}), caught {((both.run_b - both.run).dt.total_seconds() / 3600).median():.1f} h earlier (median)")
    show(a[~a.game_id.isin(b.game_id)], "only the live log sees them")
    show(b[~b.game_id.isin(a.game_id)], "only the looks see them")
