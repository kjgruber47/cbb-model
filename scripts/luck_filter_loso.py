"""Luck fade, narrowing it down, step 4: (1) simple filters combined, chosen on 2012-19 then 2020-26 then NY prices; (2) one number for how far off the line is,
fitted each time WITHOUT the season it is judged on, for every game; (3) this season, which nothing here has seen (needs live v2 / absences)."""
import sys; sys.path.insert(0, "scripts")
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()): import luck_filter_test as L
import itertools, numpy as np, pandas as pd
d = L.d0.dropna(subset=["close_margin", "v2"]); d = d[d.season.between(2013, 2026)]; tr, te = L.prep(d[d.season <= 2019], "close_margin"), L.prep(d[d.season >= 2020], "close_margin"); f = pd.read_parquet("data/interim/luck_filter_bets.parquet")
V = {"v2 0+": lambda q: q.v2e >= 0, "v2 1.5+": lambda q: q.v2e >= 1.5, "v2 3+": lambda q: q.v2e >= 3, "abs 0+": lambda q: q.ab > .05, "abs .5+": lambda q: q.ab >= .5, "own 4+": lambda q: q.own >= 4, "own 6+": lambda q: q.own >= 6, "two 0+": lambda q: q.two >= 0, "not v2 -1.5": lambda q: q.v2e > -1.5, "not abs -.5": lambda q: q.ab > -.5}
print("Pairs with gap 4+, best on 2012-19 with 40+ a season | 2020-26 | NY 11 am"); o = []
for a, b in itertools.combinations(V, 2):
    m = lambda q: (q.g >= 4) & V[a](q) & V[b](q); x = tr[m(tr)]
    if len(x) >= 280: w = (x.r > 0).sum() / (x.r != 0).sum(); o.append((w, a, b, L.rec(x), L.rec(te[m(te)]), L.rec(f[m(f)])))
for w, *r in sorted(o, reverse=True)[:12]: print("  ", " + ".join(r[:2]).ljust(24), " | ".join(r[2:]))
print("Correlation across all pairs of win rate 2012-19 vs 2020-26:", round(np.corrcoef([x[0] for x in o], [float(x[4].split()[1][:-1]) for x in o])[0, 1], 2), "n", len(o))
votes = lambda q: (q.v2e >= 1.5).astype(int) + (q.ab >= .5).astype(int) + (q.own >= 4).astype(int) + (q.two >= 1).astype(int)
print("How many of 4 agree (v2 1.5+, absences .5+, own threes 4+, twos 1+), gap 4+")
for k in range(5): print("  ", k, " | ".join(L.rec(q[(q.g >= 4) & (votes(q) == k)]) for q in (tr, te, f)))
print("   2+", " | ".join(L.rec(q[(q.g >= 4) & (votes(q) >= 2)]) for q in (tr, te, f)))
print("\nOne number per game, fitted without the season judged (all games, side = its sign)")
d = d.copy(); f = f.copy(); d["P"], f["P"] = np.nan, np.nan; base = d.copy()
for s in range(2013, 2027):
    z = base[base.season != s]; b, _ = L.ols(L.X(z, "close_margin"), (z.margin - z.close_margin).to_numpy()); d.loc[d.season == s, "P"] = L.X(base[base.season == s], "close_margin") @ b
    m = f.season == s
    if m.any(): f.loc[m, "P"] = L.X(f[m], "line") @ b
d["s"], f["s"] = np.sign(d.P), np.sign(f.P); d["r"] = d.s * (d.margin - d.close_margin); f0 = f.copy()
raw = f.copy()
for lo, hi in ((0, .5), (.5, .75), (.75, 1), (1, 1.25), (1.25, 1.5), (1.5, 9), (1, 9)):
    q = d[d.P.abs().between(lo, hi, inclusive="left")]; g4 = q[(q.luck.abs() >= 4) & (np.sign(q.luck) != q.s)]; k = f[(f.P.abs().between(lo, hi, inclusive="left")) & (f.g >= 4) & (np.sign(f.luck) != f.s)]
    print(f"   {lo}-{hi}: 2013-19 {L.rec(q[q.season<=2019])} | 2020-26 {L.rec(q[q.season>=2020])} | gap 4+ all years {L.rec(g4)} | gap 4+ NY {L.rec(k)}")
q = d[d.P.abs() >= 1]; print("   1+ vs close by season", " ".join(f"{s}:{int((x.r>0).sum())}-{int((x.r<0).sum())}" for s, x in q.groupby("season")))
z = base; b, t = L.ols(L.X(z, "close_margin"), (z.margin - z.close_margin).to_numpy()); print("   all-season weights", " ".join(f"{n} {x:+.3f}({w:+.1f})" for n, x, w in zip(L.F + ["v2-line"], b, t)))
