"""How slowly do other books follow DraftKings? (Dec 26, 2026; checklist row 12.) Live every-book lines since Dec 16, a pull every ~30 min.
A DraftKings move = 0.5+ pts between two pulls at most 45 min apart. "Team" = the side it moved toward (its number got worse).
    PYTHONPATH=src python scripts/book_lag.py"""
import numpy as np
import pandas as pd

b = pd.concat([pd.read_csv(f) for f in sorted(__import__("glob").glob("data/live/books/20*.csv"))])
b["s"], b["c"] = pd.to_datetime(b.snapshot_utc, utc=True), pd.to_datetime(b.commence_utc, utc=True)
b = b[(b.s < b.c) & b.home_spread.notna()]
pulls = pd.DatetimeIndex(sorted(b.s.unique())); NY = [x for x in b[b.ny].book.unique() if x != "DraftKings"]; ALL = list(b.book.unique())
res = pd.read_csv("data/live/results.csv"); res["m"] = res.home_score - res.away_score; res = res.drop_duplicates("game_id").set_index("game_id").m
W = {}
for g, x in b.groupby("game_id"):
    w = x.pivot_table(index="s", columns="book", values="home_spread", aggfunc="last"); p = pulls[(pulls >= x.s.min()) & (pulls < x.c.max())]
    p1 = x.pivot_table(index="s", columns="book", values="home_spread_price", aggfunc="last").reindex(p).ffill(); p2 = x.pivot_table(index="s", columns="book", values="away_spread_price", aggfunc="last").reindex(p).ffill()
    W[g] = (w.reindex(p).ffill().reindex(columns=ALL), p1.reindex(columns=ALL), p2.reindex(columns=ALL), x.c.max())
ev, vec = [], []
for g, (w, p1, p2, tip) in W.items():
    t = w.index; close = w.iloc[-1].median(); mins = np.diff(t.values).astype("timedelta64[m]").astype(int)
    med = {k: w.drop(columns=k).median(axis=1) for k in ALL}
    for k in ALL:
        gap = (med[k] - w[k]).to_numpy()[:-1]; mv = np.diff(w[k].to_numpy()); ok = (mins <= 45) & ~np.isnan(gap) & ~np.isnan(mv); vec += [(k, a, c) for a, c in zip(gap[ok], mv[ok])]
    d = w.DraftKings.to_numpy()
    for i in range(1, len(t)):
        if mins[i - 1] > 45 or np.isnan(d[i]) or np.isnan(d[i - 1]) or not .5 <= abs(d[i] - d[i - 1]) <= 4: continue
        s = 1 if d[i] < d[i - 1] else -1                       # +1: moved toward the home team (its number fell)
        for k in NY:
            y = s * w[k].to_numpy(); old, new = s * d[i - 1], s * d[i]
            if np.isnan(y[i - 1]) or np.isnan(y[i]): continue
            e = {"g": g, "t": t[i], "book": k, "size": abs(d[i] - d[i - 1]), "hrs": (tip - t[i]).total_seconds() / 3600, "before": y[i - 1] - old, "now": y[i] - old, "to_new": y[i] - new,
                 "lv": y[i] - s * close, "res": y[i] + s * res.get(g, np.nan), "price": (p1 if s > 0 else p2)[k].iloc[i]}
            for h in (30, 60, 120, 240):
                j = np.searchsorted(t.values, (t[i] + pd.Timedelta(minutes=h - 8)).to_datetime64()); e[f"a{h}"] = y[j] - old if j < len(t) else np.nan
            ev.append(e)
e = pd.DataFrame(ev); q = e[e.before.abs() <= .25]          # books that were level with DraftKings before it moved
m = e.drop_duplicates(["g", "t"]); print("DraftKings moves:", len(m), "in", m.g.nunique(), "games; size", m["size"].value_counts().head(4).to_dict())
print("\nBooks level with DraftKings just before the move: share still showing the OLD number (or better) for that team")
o = q.groupby("book").apply(lambda z: pd.Series({"n": len(z), "same pull": (z.now >= -.01).mean(), **{f"{h}m later": (z[f"a{h}"].dropna() >= -.01).mean() for h in (30, 60, 120, 240)}})); print(o.round(2).to_string())
for lab, z in (("0.5 moves", q[q["size"] < 1]), ("1+ moves", q[q["size"] >= 1])): print(lab, len(z), "same pull", round((z.now >= -.01).mean(), 2), {h: round((z[f"a{h}"].dropna() >= -.01).mean(), 2) for h in (30, 60, 120, 240)})
a = e.groupby(["g", "t"]).agg(size=("size", "first"), best=("now", "max"), b30=("a30", "max"), b60=("a60", "max"), b120=("a120", "max"), n=("book", "size")); a = a[a.n >= 3]
print("\nAny NY book still at DraftKings' old number or better: same pull", round((a.best >= -.01).mean(), 2), "30m", round((a.b30.dropna() >= -.01).mean(), 2), "60m", round((a.b60.dropna() >= -.01).mean(), 2), "120m", round((a.b120.dropna() >= -.01).mean(), 2), "n", len(a))
print("  after 1+ pt moves:", {c: round((a[a["size"] >= 1][c].dropna() >= -.01).mean(), 2) for c in ("best", "b30", "b60", "b120")}, "n", (a["size"] >= 1).sum())
v = pd.DataFrame(vec, columns=["book", "gap", "mv"]); v = v[v.gap.abs() >= .5]
print("\nWhen a book is 0.5+ off the others' median: share of the gap it closes in the next 30 min (low = leads, others come to it)"); print(v.groupby("book").apply(lambda z: pd.Series({"n": len(z), "closes": (z.gap * z.mv).sum() / (z.gap ** 2).sum()})).sort_values("closes").round(3).to_string())
print("\nTaking the stale number: NY book still at the old number (or better) when DraftKings' move shows up; line value vs the last median line")
r = e[e.now >= -.01].copy(); r["pts"] = np.where(r.price < 0, r.price + 110, r.price - 90) / 20; r = r.sort_values(["pts"]).groupby(["g", "t"]).last().reset_index()
for lab, k in (("all", r["size"] > 0), ("DraftKings moved 1+", r["size"] >= 1), ("1.5+", r["size"] >= 1.5), ("1+, 4+ h to tip", (r["size"] >= 1) & (r.hrs >= 4)), ("1+, under 4 h", (r["size"] >= 1) & (r.hrs < 4))):
    z = r[k].drop_duplicates("g"); pay = np.where(z.price < 0, 100 / -z.price, z.price / 100); x = z.res; ret = np.where(x > 0, pay, np.where(x < 0, -1, 0))[x.notna()]
    print(f"  {lab:22s} games {len(z):3d}  line value {z.lv.mean():+.2f} (+-{z.lv.std() / len(z) ** .5:.2f})  price in pts {z.pts.mean():+.2f}  record {(x > 0).sum()}-{(x < 0).sum()}  return {100 * ret.mean():+.1f}%")
