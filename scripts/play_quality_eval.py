"""Which underdog plays are best? (Kyle, Dec 23, 2026.) Run play_quality_rows.py first.
NO HINDSIGHT: backtest ratings use every game before the game's date, so for a line seen the day before they already know that evening's
results. History therefore keeps game-day lines only, and this season's v2 is v1 as logged at that moment + (v2 - v1 on equal data).
Every way of picking plays is judged the same way: take the first moment a game's score reaches a cut set so that each method makes the
same number of plays per season set as the rule (model v1 5+). Fitted scores never see the season they are judged on.
History returns are at the best NY number then; line value and records are vs DraftKings' line then.   python scripts/play_quality_eval.py"""
import numpy as np
import pandas as pd

x = pd.read_parquet("data/interim/play_rows.parquet").sort_values("snap")
x = x[(x.lv.abs() <= 8) & (x.edge <= 12) & x.v2x.notna()].copy()          # wrong-side or broken lines
x["v2e"] = x.edge + x.v2x; x["avg"] = (x.edge + x.v2e) / 2; x["lh"] = np.log1p(x.hrs); x["w"] = 1 / x.groupby("game_id").edge.transform("size")
x["avail"] = x.avail.fillna(0.0)
def replay(tag):
    r = pd.read_csv(f"data/backtests/replay_2027_{tag}.csv.gz", usecols=["game_id", "pred_margin"]).drop_duplicates("game_id"); return x.game_id.map(r.set_index("game_id").pred_margin)


live = x.season == 2027; x.loc[live, "v2x"] = (x.s * (replay("v2") - replay("v1")))[live]
day = pd.to_datetime(x.snap, utc=True).dt.tz_convert("America/New_York").dt.strftime("%Y-%m-%d")
x = x[(live | (day == x.date)) & x.v2x.notna()].copy()
x["v2e"] = x.edge + x.v2x; x["avg"] = (x.edge + x.v2e) / 2; x["w"] = 1 / x.groupby("game_id").edge.transform("size")
SEAS = {2024: "2023-24", 2025: "2024-25", 2026: "2025-26", 2027: "this season"}


def fit(d, F):
    X = np.column_stack([np.ones(len(d))] + [d[f] for f in F]).astype(float); w = d.w.to_numpy()[:, None]
    return np.linalg.solve((X * w).T @ X + 1e-6 * np.eye(X.shape[1]), (X * w).T @ d.lv.to_numpy())


def loso(F):
    s = pd.Series(np.nan, index=x.index)
    for y in SEAS:
        b = fit(x[x.season != y], F); k = x.season == y; s[k] = b[0] + sum(b[i + 1] * x.loc[k, f] for i, f in enumerate(F))
    return s


def pick(score, n):      # first moment each game reaches the cut that yields n games
    top = score.groupby(x.game_id).max().sort_values(ascending=False); cut = top.iloc[n - 1]
    return x[score >= cut].groupby("game_id").first().reset_index(), cut


def show(y, base=None):
    w, l = int((y.res > 0).sum()), int((y.res < 0).sum()); out = f"n={len(y):3d} {w:3d}-{l:<3d} {100 * w / max(w + l, 1):4.1f}%  line value {y.lv.mean():+.2f}  margin vs line {y.res.mean():+.1f}"
    h = y[y.bsp.notna()]
    if len(h) > 20:
        r = h.res - h.sp + h.bsp; dec = np.where(h.bpr < 0, 100 / -h.bpr, h.bpr / 100); out += f"  return {100 * np.where(r > 0, dec, np.where(r < 0, -1, 0)).mean():+5.1f}%"
    return out


if __name__ == "__main__":
    S = {"the rule: v1": x.edge, "v2 alone": x.v2e, "average of v1 and v2": x["avg"], "average + known absences": x["avg"] + x.avail,
         "fitted: v1, v2, hours, absences": loso(["edge", "v2x", "lh", "avail"]), "fitted, plus DraftKings vs others": None}
    x["g0"] = x.gap.clip(-2, 2).fillna(0); S["fitted, plus DraftKings vs others"] = loso(["edge", "v2x", "lh", "avail", "g0"])
    for lab, cutv in (("as many plays as the rule (5+)", 5.0), ("as many plays as v1 at 4+", 4.0)):
        print("==", lab)
        N = {y: x[(x.season == y) & (x.edge >= cutv)].game_id.nunique() for y in SEAS}
        for nm, sc in S.items():
            parts = []; cuts = []
            for y in SEAS:
                xs = x.season == y; keep = x; x_ = x[xs]; top = sc[xs].groupby(x_.game_id).max().sort_values(ascending=False); c = top.iloc[N[y] - 1]
                parts.append(x_[sc[xs] >= c].groupby("game_id").first().reset_index()); cuts.append(round(float(c), 1))
            a = pd.concat(parts); print(f"{nm:36s} {show(a)}   cuts {cuts}")
            print("      " + " | ".join(f"{SEAS[y]} {int((p.res > 0).sum())}-{int((p.res < 0).sum())} lv {p.lv.mean():+.2f}" for y, p in zip(SEAS, parts)))
    print("== is the fitted score really better than the rule? (same number of plays; games resampled 2,000 times)")
    sc = S["fitted: v1, v2, hours, absences"]; rng = np.random.default_rng(1)
    for cutv in (5.0, 4.0):
        A, B = [], []
        for y in SEAS:
            xs = x.season == y; x_ = x[xs]; nn = x_[x_.edge >= cutv].game_id.nunique()
            c = sc[xs].groupby(x_.game_id).max().sort_values(ascending=False).iloc[nn - 1]
            A.append(x_[x_.edge >= cutv].groupby("game_id").first()); B.append(x_[sc[xs] >= c].groupby("game_id").first())
        A, B = pd.concat(A), pd.concat(B); ids = A.index.union(B.index); m = pd.DataFrame(index=ids)
        for nm, z in (("a", A), ("b", B)): m[nm + "l"] = z.lv.reindex(ids); m[nm + "r"] = z.res.reindex(ids).map(lambda v: np.nan if v != v or v == 0 else float(v > 0))
        o = m.mean(); bs = np.array([[q["bl"].mean() - q["al"].mean(), q["br"].mean() - q["ar"].mean()] for q in (m.iloc[rng.integers(0, len(m), len(m))] for _ in range(2000))])
        print(f"  size of v1 {cutv:g}+: {len(A)} plays each, {len(A.index.intersection(B.index))} in common; line value {o.al:+.2f} -> {o.bl:+.2f} (change {o.bl - o.al:+.2f}, 95% {np.percentile(bs[:, 0], 2.5):+.2f} to {np.percentile(bs[:, 0], 97.5):+.2f});"
              f" win rate {100 * o.ar:.1f} -> {100 * o.br:.1f} (change {100 * (o.br - o.ar):+.1f}, 95% {100 * np.percentile(bs[:, 1], 2.5):+.1f} to {100 * np.percentile(bs[:, 1], 97.5):+.1f})")
        new = B.loc[B.index.difference(A.index)]; gone = A.loc[A.index.difference(B.index)]; print("     plays it adds  ", show(new)); print("     plays it drops ", show(gone))
    print("  weights fitted on all seasons:", dict(zip(["base", "edge", "v2 minus v1", "log(1 + hours)", "absences"], fit(x, ["edge", "v2x", "lh", "avail"]).round(3))))
    print("== fixed cuts"); y5 = x[x.edge >= 5].groupby("game_id").first().reset_index()
    for nm, sc in (("v1 5+ (the rule)", x.edge), ("average 5+", x["avg"]), ("average 4.5+", x["avg"]), ("average 4+", x["avg"]), ("both 5+", np.minimum(x.edge, x.v2e)), ("both 4+", np.minimum(x.edge, x.v2e)), ("either 5+", np.maximum(x.edge, x.v2e))):
        c = float(nm.split("+")[0].split()[-1]); y = x[sc >= c].groupby("game_id").first().reset_index(); print(f"{nm:20s} {show(y)}"); print("      " + " | ".join(f"{SEAS[s]} {int((p.res > 0).sum())}-{int((p.res < 0).sum())} lv {p.lv.mean():+.2f}" for s, p in y.groupby("season")))
    print("== the rule's plays split at the flag")
    for nm, k in (("average 5+ too", y5["avg"] >= 5), ("average under 5", y5["avg"] < 5), ("12+ h to tip", y5.hrs >= 12), ("4-12 h", y5.hrs.between(4, 12, inclusive="left")), ("under 4 h", y5.hrs < 4), ("average 5+ and 4+ h", (y5["avg"] >= 5) & (y5.hrs >= 4)), ("average under 5 and under 4 h", (y5["avg"] < 5) & (y5.hrs < 4))):
        print(f"{nm:30s} {show(y5[k])}"); print("      " + " | ".join(f"{SEAS[s]} {int((p.res > 0).sum())}-{int((p.res < 0).sum())} lv {p.lv.mean():+.2f}" for s, p in y5[k].groupby("season")))
    print("== a play in front of you: first moment v1 reaches 4+ (no look-ahead), by the fitted score's expected line value then")
    x["score"] = S["fitted: v1, v2, hours, absences"]
    for lab, lo, hi in (("rule plays, first moment at 5+", 5, 99), ("first moment at 4+, still under 5", 4, 5)):
        y = x[x.edge >= lo].groupby("game_id").first().reset_index(); y = y[y.edge < hi]; print(lab, show(y))
        for nm, k in (("score 1.2+", y.score >= 1.2), ("score 0.9-1.2", y.score.between(.9, 1.2, inclusive="left")), ("score 0.6-0.9", y.score.between(.6, .9, inclusive="left")), ("score under 0.6", y.score < .6),
                      ("v2 5+ too", y.v2e >= 5), ("v2 at least v1", y.v2x >= 0), ("v2 0-1 lower", y.v2x.between(-1, 0, inclusive="left")), ("v2 1+ lower", y.v2x < -1), ("v2 under 3.5", y.v2e < 3.5)):
            print(f"   {nm:16s} {show(y[k])}"); print("         " + " | ".join(f"{SEAS[s]} {int((p.res > 0).sum())}-{int((p.res < 0).sum())} lv {p.lv.mean():+.2f}" for s, p in y[k].groupby("season")))
