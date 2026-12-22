# Player-value study, step 5 of 8 (Dec 22, 2026). Run the numbered files in order from the repo root:
#   for f in scripts/player_values/[1-8]_*.py; do python $f; done      (working files go to $PV_DIR)
import os
REPO = os.getcwd(); os.makedirs(os.environ.get("PV_DIR", REPO + "/data/interim/players"), exist_ok=True)
os.chdir(os.environ.get("PV_DIR", REPO + "/data/interim/players"))
import numpy as np, pandas as pd, json
from scipy.stats import norm
d=pd.read_parquet("games_feat.parquet"); F=[c[2:] for c in d.columns if c.startswith("o_") and c!="o_gs"]
tr=d.season.between(2012,2019).to_numpy(); O=d[[f"o_{s}" for s in F]].to_numpy(float); B=d[[f"b_{s}" for s in F]].to_numpy(float); y=d.err.to_numpy()
sd=O[tr].std(0); Z=O/sd; b=np.linalg.solve(Z[tr].T@Z[tr]+2000*np.eye(len(F)),Z[tr].T@y[tr])/sd
q=B@b; k=(q[tr]@y[tr])/(q[tr]@q[tr]); print("scale",round(k,3)); json.dump({"features":F,"weights":b.tolist(),"scale":k},open("weights.json","w"))
d["adj_o"]=O@b; d["adj_b"]=k*q; d["h_val"]=k*(d[[f"h_b_{s}" for s in F]].to_numpy(float)@b); d["a_val"]=k*(d[[f"a_b_{s}" for s in F]].to_numpy(float)@b)
d["h_o"]=d[[f"h_o_{s}" for s in F]].to_numpy(float)@b; d["a_o"]=d[[f"a_o_{s}" for s in F]].to_numpy(float)@b
d.to_parquet("scored.parquet",index=False)
te=d[(d.season>=2020)&(d.season<=2026)].dropna(subset=["close_margin"]).copy()
gap=lambda x,p:(x.margin-p).abs().mean()-(x.margin-x.close_margin).abs().mean()
print(f"TEST 2020-26, {len(te)} games with a close (teams 4+ games in)")
for n,p in (("v2",te.pred_margin),("v2 + who actually played",te.pred_margin+te.adj_o),("v2 + known at bet time",te.pred_margin+te.adj_b)):
    a=(te.err.abs()-(te.margin-p).abs()); print(f"  {n:26s} gap to close {gap(te,p):+.4f}   gain {a.mean():.4f} (t {a.mean()/a.std()*len(a)**.5:.1f})")
te["g"]=te.err.abs()-(te.margin-te.pred_margin-te.adj_b).abs(); print("  gain by season:",te.groupby("season").g.mean().round(4).to_dict())
print("  slope of result on adj: oracle %.2f, bet-time %.2f"%((te.adj_o@te.err)/(te.adj_o@te.adj_o),(te.adj_b@te.err)/(te.adj_b@te.adj_b)))
for lo,hi in ((0,.5),(.5,1),(1,2),(2,9)):
    x=te[te.adj_b.abs().between(lo,hi)]; s=np.sign(x.adj_b); print(f"  |adj| {lo}-{hi}: n={len(x):5d} mean adj {x.adj_b.abs().mean():.2f}  model missed by {(s*x.err).mean():+.2f}  close missed by {(s*(x.margin-x.close_margin)).mean():+.2f}  gap {gap(x,x.pred_margin):+.3f} -> {gap(x,x.pred_margin+x.adj_b):+.3f}")
