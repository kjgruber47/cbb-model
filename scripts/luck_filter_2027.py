"""Luck fade, narrowing it down, step 5: this season (never used above). Weights from 2012-13 to 2025-26 vs the close, frozen.
Lines: DraftKings' first number after 9 am ET on game day (30-minute log) and the close. No NY schools."""
import sys; sys.path.insert(0, "scripts")
import io, contextlib, json
with contextlib.redirect_stdout(io.StringIO()): import luck_filter_test as L
import numpy as np, pandas as pd
from cbb.evaluate import paper as P
z = L.d0[L.d0.season.between(2013, 2026)].dropna(subset=["close_margin", "v2"]); B, t = L.ols(L.X(z, "close_margin"), (z.margin - z.close_margin).to_numpy()); print(dict(zip(L.F + ["v2_line"], B.round(4))))
d = L.d0[L.d0.season == 2027].drop(columns=["v2", "adj_b", "adj", "b2b"]); r = pd.read_csv("data/backtests/replay_2027_v2.csv.gz", usecols=["game_id", "pred_margin", "home_rest", "away_rest"]).rename(columns={"pred_margin": "v2", "home_rest": "hr", "away_rest": "ar"})
d = d.merge(r, on="game_id").merge(pd.read_csv("data/interim/absences_2027.csv").rename(columns={"adj_b": "adj"}), on="game_id"); d["b2b"] = (d.ar == 1).astype(int) - (d.hr == 1).astype(int)
ny = set(pd.read_csv("data/external/ny_teams.csv").team_id); d = d[~(d.home_id.isin(ny) | d.away_id.isin(ny))]
log = P.model_numbers().merge(P.dk_lines()[["game_id", "start"]], on="game_id").dropna(subset=["market_margin"]); log["t"] = pd.to_datetime(log.run, utc=True); log = log[log.t < pd.to_datetime(log.start, utc=True)]; et = log.t.dt.tz_convert("America/New_York")
log = log[(et.dt.strftime("%Y-%m-%d") == log.date.astype(str).str[:10]) & (et.dt.hour >= 9)].sort_values("t").drop_duplicates("game_id")[["game_id", "market_margin"]].rename(columns={"market_margin": "dk"})
d = d.merge(log, on="game_id", how="left"); print("games", len(d), d.date.min(), d.date.max(), "with a game-day line", d.dk.notna().sum())
def rec(x, ln):
    r = x.s * (x.margin - x[ln]); w, l = int((r > 0).sum()), int((r < 0).sum()); return f"{w}-{l} {100*w/max(w+l,1):.1f}% cover margin {r.mean():+.2f}" + (f" lv {(x.s*(x.close_margin-x[ln])).mean():+.2f}" if ln == "dk" else "")
for ln in ("dk", "close_margin"):
    q = d.dropna(subset=[ln, "close_margin", "v2"]).copy(); q["P"] = L.X(q, ln) @ B; q["s"] = -np.sign(q.luck); q["e"] = q.s * q.P; q["ab"] = q.s * q.adj; q["v2e"] = q.s * (q.v2 - q[ln]); q["own"] = -q.s * q.t_own; g = q[q.luck.abs() >= 4]; print(ln)
    for n, m in (("gap 4+, all", g.e > -99), ("number under 0", g.e < 0), ("0-0.5", g.e.between(0, .5, inclusive="left")), ("0.5-1", g.e.between(.5, 1, inclusive="left")), ("1+", g.e >= 1), ("1-1.5", g.e.between(1, 1.5, inclusive="left")), ("1.5+", g.e >= 1.5), ("absences .5+", g.ab >= .5), ("v2 1.5+", g.v2e >= 1.5), ("v2 3+", g.v2e >= 3), ("own threes 6+", g.own >= 6)): print(f"   {n:16s} {len(g[m]):4d} {rec(g[m], ln)}")
    a = q.copy(); a["s"] = np.sign(a.P); 
    for lo, hi in ((0, .5), (.5, 1), (1, 1.5), (1.5, 9), (1, 9)): x = a[a.P.abs().between(lo, hi, inclusive="left")]; print(f"   every game, number {lo}-{hi}: {len(x)} {rec(x, ln)}")
c = d.dropna(subset=["close_margin", "v2"]); b, t = L.ols(L.X(c, "close_margin"), (c.margin - c.close_margin).to_numpy()); print("this season's own weights", " ".join(f"{n} {x:+.2f}({w:+.1f})" for n, x, w in zip(L.F + ["v2-line"], b, t)))
print("\nThree plain signs, gap 4+: v2 3+, absences .5+, own threes 6+")
h = L.d0.dropna(subset=["close_margin", "v2"]); tr, te = L.prep(h[h.season <= 2019], "close_margin"), L.prep(h[h.season.between(2020, 2026)], "close_margin"); f = pd.read_parquet("data/interim/luck_filter_bets.parquet")
now = d.dropna(subset=["dk", "close_margin", "v2"]).copy(); now["season"] = 2027; now = L.prep(now.assign(adj_b=now.adj), "dk"); nc = L.prep(d.dropna(subset=["close_margin", "v2"]).assign(season=2027), "close_margin")
k = lambda q: (q.v2e >= 3).astype(int) + (q.ab >= .5).astype(int) + (q.own >= 6).astype(int)
for n, m in (("all", lambda q: k(q) >= 0), ("none", lambda q: k(q) == 0), ("any", lambda q: k(q) >= 1), ("exactly one", lambda q: k(q) == 1), ("two or more", lambda q: k(q) >= 2), ("v2 3+ only", lambda q: q.v2e >= 3), ("abs", lambda q: q.ab >= .5), ("own", lambda q: q.own >= 6)):
    print(f"  {n:12s} 2013-19 {L.rec(tr[(tr.g>=4)&m(tr)])} | 2020-26 {L.rec(te[(te.g>=4)&m(te)])} | NY {L.rec(f[(f.g>=4)&m(f)])} | now DK {L.rec(now[(now.g>=4)&m(now)])} | now close {L.rec(nc[(nc.g>=4)&m(nc)])}")
a = pd.concat([tr, te]); q = a[(a.g >= 4) & (k(a) >= 1)]; print("  any, vs close by season", " ".join(f"{s}:{int((x.r>0).sum())}-{int((x.r<0).sum())}" for s, x in q.groupby("season")))
q = f[(f.g >= 4) & (k(f) >= 1)]; print("  any, NY by season", " ".join(f"{s}:{int((x.r>0).sum())}-{int((x.r<0).sum())} {100*x.ret.mean():+.1f}%" for s, x in q.groupby("season")), "months", " ".join(f"{s}:{int((x.r>0).sum())}-{int((x.r<0).sum())}" for s, x in q.groupby(q.date.str[5:7])))
# the same signs with NO luck gap: does luck matter, or are these just good signs?
for n, m in (("any, luck gap under 2", lambda q: (q.g < 2) & ((q.v2e >= 3) | (q.ab >= .5))), ("any, luck gap 4+", lambda q: (q.g >= 4) & ((q.v2e >= 3) | (q.ab >= .5)))): print(f"  {n:24s} {L.rec(tr[m(tr)])} | {L.rec(te[m(te)])} | {L.rec(f[m(f)])} | {L.rec(now[m(now)])}")
print("\nWith a sign, gap 4+, by our side's spread (+ = getting points)")
for q, ln in ((tr, "close_margin"), (te, "close_margin"), (f, "line"), (now, "dk"), (nc, "close_margin")): q["sp"] = -q.s * q[ln]
for lo, hi in ((-99, -.25), (-.25, 6), (6, 12), (12, 20), (20, 99), (12, 99), (-99, 12)):
    m = lambda q: (q.g >= 4) & (k(q) >= 1) & (q.sp > lo) & (q.sp <= hi)
    print(f"  {lo:>5}..{hi:<3} 2013-19 {L.rec(tr[m(tr)])} | 2020-26 {L.rec(te[m(te)])} | NY {L.rec(f[m(f)])} | now {L.rec(now[m(now)])}")
q = a[(a.g >= 4) & (k(a) >= 1)].copy(); q["sp"] = -q.s * q.close_margin; q = q[q.sp <= 12]; print("  up to +12, vs close by season", " ".join(f"{s}:{int((x.r>0).sum())}-{int((x.r<0).sum())}" for s, x in q.groupby("season")))
