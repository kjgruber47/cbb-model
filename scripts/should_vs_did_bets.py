"""Step 3 of should_vs_did.py: can the luck gap be bet, and does it sharpen our underdog plays (game-day lines only)?"""
import numpy as np, pandas as pd
d = pd.read_parquet("data/interim/should_did_games.parquet"); ex = set(pd.read_csv("data/processed/line_conflicts.csv").game_id)
d = d[~d.game_id.isin(ex)].copy()
def ols(X, y):
    X = np.column_stack([np.ones(len(y)), X]); b, *_ = np.linalg.lstsq(X, y, rcond=None); e = y - X @ b
    V = np.linalg.inv(X.T @ X); return b[1:], (b / np.sqrt(np.diag(V @ (X.T * e ** 2) @ X @ V)))[1:]
print("Close's miss on each side's season-to-date luck (pts a game): own threes, opponents' threes, own FT, opponents' FT")
for nm, m in (("2012-19", d.season <= 2019), ("2020-26", d.season >= 2020)):
    z = d[m].dropna(subset=["close_margin", "l3_40", "l3_a_40"]); b, s = ols(z[["l3_40", "l3_a_40", "lft_40", "lft_a_40"]].to_numpy(), (z.margin - z.close_margin).to_numpy())
    print("  ", nm, len(z), " ".join(f"{x:+.3f} ({y:+.1f})" for x, y in zip(b, s)))
d["luck"] = d.net_l3_40 + d.net_lft_40; print("sd of the gap between two teams, pts/game", round(d.luck.std(), 2))
print("\nBet AGAINST the luckier team, gap in points a game: record (share), line value vs open")
for ln in ("close_margin", "open_margin"):
    for nm, m in (("2012-19", d.season <= 2019), ("2020-26", d.season >= 2020)):
        z = d[m].dropna(subset=[ln, "luck", "close_margin"]); z = z[(z.open_margin - z.close_margin).abs() <= 6] if ln == "open_margin" else z; o = []
        for lo, hi in ((0, 2), (2, 4), (4, 6), (6, 8), (8, 99), (6, 99)):
            q = z[z.luck.abs().between(lo, hi, inclusive="left")]; s = -np.sign(q.luck); r = s * (q.margin - q[ln]); w, l = int((r > 0).sum()), int((r < 0).sum())
            o.append(f"{lo}-{hi}: {w}-{l} {100*w/max(w+l,1):.1f}%" + (f" {(s*(q.close_margin-q[ln])).mean():+.2f}" if ln == "open_margin" else ""))
        print("  ", ln[:5], nm, " | ".join(o))
z = d.dropna(subset=["close_margin", "luck"]); z = z[z.luck.abs() >= 6]; r = -np.sign(z.luck) * (z.margin - z.close_margin)
print("   6+ vs close by season:", " ".join(f"{s}:{int((x>0).sum())}-{int((x<0).sum())}" for s, x in r.groupby(z.season)))
print("\nOur plays: rows when v1 liked a dog 2+ on game-day lines; luck from the dog's view (+ = our dog has been the luckier team)")
p = pd.read_parquet("data/interim/play_rows.parquet"); print(p.groupby("src").season.unique().to_dict())
p = p[p.src == "hist"]; p["et"] = pd.to_datetime(p.snap, utc=True).dt.tz_convert("America/New_York"); p = p[p.et.dt.strftime("%Y-%m-%d") == p.date.astype(str).str[:10]]
p = p.merge(d[["game_id", "luck", "net_l3_40", "net_lft_40", "net_l2_40", "net_rest_40", "net_r_5"]], on="game_id"); s = p.s
for c in ("luck", "net_l3_40", "net_lft_40", "net_l2_40", "net_rest_40", "net_r_5"): p[c] = p.s * p[c]
f = p[p.edge >= 3].sort_values("snap").drop_duplicates("game_id").dropna(subset=["luck", "v2x"]); f["avail"] = f.avail.fillna(0); f["lh"] = np.log1p(f.hrs)
for y in ("lv", "res"):
    for cols in (["edge", "luck"], ["edge", "v2x"], ["edge", "v2x", "luck"], ["edge", "v2x", "lh", "avail", "net_l3_40", "net_lft_40", "net_l2_40", "net_rest_40"]):
        b, t = ols(f[cols].to_numpy(), f[y].to_numpy()); print("  ", y, len(f), " ".join(f"{c} {x:+.3f}({w:+.1f})" for c, x, w in zip(cols, b, t)))
for lo, hi in ((5, 99), (4, 5), (4, 99)):
    q = p[p.edge >= lo].sort_values("snap").drop_duplicates("game_id"); q = q[q.edge < hi].dropna(subset=["luck"]); o = []
    for nm, m in (("dog unluckier 2+", q.luck <= -2), ("about even", q.luck.abs() < 2), ("dog luckier 2+", q.luck >= 2)):
        k = q[m]; o.append(f"{nm}: {int((k.res>0).sum())}-{int((k.res<0).sum())} {k.lv.mean():+.2f}")
    print(f"   edge {lo}-{hi}:", " | ".join(o))
