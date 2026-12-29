"""Fade the luckier shooting team at real NY book prices: 2023-24 to 2025-26 every-book history and this season's live books, game-day lines only."""
import numpy as np, pandas as pd
from cbb.fetch.odds_api import NY_BOOKS
from cbb.evaluate import paper as P
g = pd.read_parquet("data/interim/luck_gap.parquet").dropna(subset=["gap"]); ny = set(pd.read_csv("data/external/ny_teams.csv").team_id)
g = g[~(g.home_id.isin(ny) | g.away_id.isin(ny))]
el = pd.concat([pd.read_csv("data/processed/espn_lines.csv.gz", usecols=["game_id", "close_margin"]), P.dk_lines()[["game_id", "close_margin"]]]).drop_duplicates("game_id", keep="last")
raw = pd.read_csv("/home/claude/work/oa_hist_matched.csv.gz", low_memory=False, usecols=["game_id", "snap", "tip", "book_key", "home_spread", "home_price", "away_price"])
L = pd.concat([pd.read_csv(f, low_memory=False) for f in sorted(__import__("glob").glob("data/live/books/2026-*.csv"))]); print(list(L.columns))
def run(raw, nm):
    r = raw[raw.book_key.isin(NY_BOOKS)].copy(); r["snap"], r["tip"] = pd.to_datetime(r.snap, utc=True, format="mixed"), pd.to_datetime(r.tip, utc=True, format="mixed"); r = r[r.snap < r.tip]
    r = r.merge(g, on="game_id").merge(el, on="game_id"); r = r[r.snap.dt.tz_convert("America/New_York").dt.strftime("%Y-%m-%d") == r.date]
    r["s"] = -np.sign(r.gap); r["sp"] = r.s * r.home_spread; r["pr"] = pd.Series(np.where(r.s > 0, r.home_price, r.away_price)).fillna(-110).to_numpy()
    r = r[r.pr.between(-135, 130)]; r["sc"] = r.sp + np.where(r.pr < 0, r.pr + 110, r.pr - 90) / 20
    first = r.groupby("game_id").snap.transform("min"); f = r[r.snap == first].sort_values("sc").groupby("game_id").last().reset_index()
    f["res"] = f.sp + f.s * f.margin; f["pay"] = np.where(f.pr < 0, 100 / -f.pr, f.pr / 100); f["ret"] = np.where(f.res > 0, f.pay, np.where(f.res < 0, -1, 0)); f["lv"] = f.sp + f.s * f.close_margin
    for lo, hi in ((0, 2), (2, 4), (4, 6), (6, 99), (8, 99)):
        q = f[f.gap.abs().between(lo, hi, inclusive="left")]
        def d(x): return f"{int((x.res>0).sum())}-{int((x.res<0).sum())} {100*(x.res>0).sum()/max((x.res!=0).sum(),1):.1f}% ret {100*x.ret.mean():+.1f}% (se {100*x.ret.std()/len(x)**.5:.1f}) lv {x.lv.mean():+.2f}"
        print(f"  {nm} gap {lo}-{hi}: {d(q)} | " + " ".join(f"{s}: {int((x.res>0).sum())}-{int((x.res<0).sum())} {100*x.ret.mean():+.1f}%" for s, x in q.groupby("season")))
    return f
f = run(raw, "history"); f.to_parquet("data/interim/luck_fade_bets.parquet", index=False)
q = f[f.gap.abs() >= 4]; q["faded"] = np.where(q.gap > 0, q.home_id, q.away_id)
for c in (["season", "faded"], ["date"]):
    k = q.groupby(c).ret.agg(["sum", "size"]); m = q.ret.mean(); print("clustered se by", c, round(100 * np.sqrt(((k["sum"] - m * k["size"]) ** 2).sum()) / len(q), 2), "mean", round(100 * m, 2), "n", len(q))
print("months", " ".join(f"{m}: {int((x.res>0).sum())}-{int((x.res<0).sum())} {100*x.ret.mean():+.1f}%" for m, x in q.groupby(q.date.str[5:7])))
v = pd.read_csv("data/backtests/v2.csv.gz", usecols=["game_id", "pred_margin"]).merge(pd.read_csv("data/backtests/v1.csv.gz", usecols=["game_id", "pred_margin"]), on="game_id", suffixes=("_2", "_1")); q = q.merge(v, on="game_id")
for m in ("1", "2"):
    e = q.sp + q.s * q["pred_margin_" + m]; print(f"v{m} on the fade side by", " | ".join(f"{k}: {int((x.res>0).sum())}-{int((x.res<0).sum())} {100*x.ret.mean():+.1f}% lv {x.lv.mean():+.2f}" for k, x in q.groupby(pd.cut(e, [-99, -4, -2, 0, 2, 4, 99]))))
L = L.rename(columns={"snapshot_utc": "snap", "commence_utc": "tip", "home_spread_price": "home_price", "away_spread_price": "away_price"}); run(L, "this season, live NY books")
# DraftKings' first game-day line this season, from the 30-minute log
log = P.model_numbers().merge(P.dk_lines()[["game_id", "start", "close_margin"]], on="game_id").dropna(subset=["market_margin"]); log["t"] = pd.to_datetime(log.run, utc=True); log = log[log.t < pd.to_datetime(log.start, utc=True)]
log = log[log.t.dt.tz_convert("America/New_York").dt.strftime("%Y-%m-%d") == log.date.astype(str).str[:10]].sort_values("t").drop_duplicates("game_id")
k = log[["game_id", "market_margin", "close_margin"]].merge(g[g.season == 2027], on="game_id"); k["s"] = -np.sign(k.gap); k["res"] = k.s * (k.margin - k.market_margin); k["lv"] = k.s * (k.close_margin - k.market_margin)
for lo, hi in ((0, 2), (2, 4), (4, 6), (6, 99), (4, 99)):
    x = k[k.gap.abs().between(lo, hi, inclusive="left")]; print(f"  2027 DK first game-day line, no NY schools, gap {lo}-{hi}: {int((x.res>0).sum())}-{int((x.res<0).sum())} {100*(x.res>0).sum()/(x.res!=0).sum():.1f}% lv {x.lv.mean():+.2f}")
