"""Ratings audit, step 3 (Dec 26, 2026): try the fixes. Tune on 2012-19, then check the winner once on 2020-26.
    python scripts/ratings_v3.py run train name:lam_eff=5,lam_conf=8,rho_game=0.2 ...     (two at a time)
    python scripts/ratings_v3.py show train base name1 name2 ...
base = v2's spread settings. Everything is compared with base on the same games (paired, by day)."""
import json, sys
from multiprocessing import Pool
import numpy as np, pandas as pd
from cbb.evaluate import backtest as bt
from cbb.model.ratings import Params

SEAS = {"train": list(range(2012, 2020)), "test": list(range(2020, 2027))}


def one(a):
    split, spec = a; name, _, kv = spec.partition(":")
    cfg = json.loads(open("src/cbb/model/params.json").read()); cfg.update(json.loads(open("src/cbb/model/params_v2.json").read())["spread"])
    cfg.update({k: float(v) for k, v in (x.split("=") for x in kv.split(",") if x)})
    d = bt.run(bt.add_rest(bt.load_games()), SEAS[split], Params(**cfg), verbose=False, roster=pd.read_csv("data/processed/preseason_features.csv.gz"))
    d[["game_id", "season", "date", "pred_margin", "pred_total"]].to_parquet(f"data/interim/v3_{split}_{name}.parquet"); return name


def show(split, names):
    g = pd.read_csv("data/processed/games.csv.gz", usecols=["game_id", "margin", "total", "minutes"]); el = pd.read_csv("data/processed/espn_lines.csv.gz", usecols=["game_id", "close_margin", "close_total"])
    L = lambda n: pd.read_parquet(f"data/interim/v3_{split}_{n}.parquet").set_index("game_id")
    b = L(names[0]).join(g.set_index("game_id")).join(el.set_index("game_id")); mo = pd.to_datetime(b.date).dt.month
    print(f"{'':14s} {'miss vs results':>16s} {'change (95%)':>22s} {'Nov':>7s} {'Dec':>7s} {'Jan+':>7s} | {'dist. to close':>14s} {'gap to close':>12s} | seasons better | total: dist. to close")
    for n in names:
        x = L(n).reindex(b.index); e = (b.margin - x.pred_margin).abs(); e0 = (b.margin - b.pred_margin).abs(); dd = e - e0; k = b.close_margin.notna()
        day = dd.groupby(b.date).sum(); se = np.sqrt((day ** 2).sum()) / len(dd); dc = (b.close_margin - x.pred_margin).abs()[k].mean(); gap = (e - (b.margin - b.close_margin).abs())[k].mean()
        s = dd.groupby(b.season).mean(); mm = [dd[mo.isin(m)].mean() for m in ([11], [12], [1, 2, 3, 4])]
        print(f"{n:14s} {e.mean():16.4f} {dd.mean():+9.4f} (+-{1.96 * se:.4f}) " + " ".join(f"{v:+7.3f}" for v in mm) + f" | {dc:14.3f} {gap:12.4f} | {(s < 0).sum()} of {len(s)}         | {(b.close_total - x.pred_total).abs().mean():.3f}")


if __name__ == "__main__":
    if sys.argv[1] == "run":
        with Pool(2) as p:
            for n in p.imap_unordered(one, [(sys.argv[2], s) for s in sys.argv[3:]]): print("done", n, flush=True)
    else: show(sys.argv[2], sys.argv[3:])
