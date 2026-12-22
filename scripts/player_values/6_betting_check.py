# Player-value study, step 6 of 8 (Dec 22, 2026). Run the numbered files in order from the repo root:
#   for f in scripts/player_values/[1-8]_*.py; do python $f; done      (working files go to $PV_DIR)
import os
REPO = os.getcwd(); os.makedirs(os.environ.get("PV_DIR", REPO + "/data/interim/players"), exist_ok=True)
os.chdir(os.environ.get("PV_DIR", REPO + "/data/interim/players"))
import numpy as np, pandas as pd
from scipy.stats import norm
d=pd.read_parquet("scored.parquet"); R=REPO+"/data/"
tr=pd.read_csv(R+"backtests/v2.csv.gz",usecols=["game_id","line","line_open"]); d=d.merge(tr,on="game_id",how="left")
v1=pd.read_csv(R+"backtests/v1.csv.gz",usecols=["game_id","pred_margin"]).rename(columns={"pred_margin":"v1"}); d=d.merge(v1,on="game_id",how="left")
def rule(x,p,o,c,ret=False):
    y=x.dropna(subset=[o,c]); p=p.loc[y.index]; y=y.assign(p=p); y=y[(y[o]!=0)&((y[o]-y[c]).abs()<=6)&(np.minimum(y.home_games,y.away_games)>=4)]
    e=y.p-y[o]; k=(e.abs()>=5)&(np.sign(e)*np.sign(y[o])<0); y,s=y[k],np.sign(e[k])
    if ret: return set(y.game_id)
    r=np.sign(y.margin-y[o])*s; w,l=int((r>0).sum()),int((r<0).sum()); cl=s*(y[c]-y[o])
    return f"n={len(y):3d} {w}-{l} ({100*w/max(w+l,1):.1f}%) line value {cl.mean():+.2f} total {cl.sum():+.0f}"
for lab,o,c,x in (("vs ESPN openers 2024-26","open_margin","close_margin",d[d.season.between(2024,2026)]),("vs tracker openers 2021-26","line_open","line",d[d.season.between(2021,2026)])):
    print(lab)
    for n,p in (("v1",x.v1),("v1 + availability",x.v1+x.adj_b),("v2",x.pred_margin),("v2 + availability",x.pred_margin+x.adj_b)): print(f"  {n:20s}",rule(x,p,o,c))
    a=rule(x,x.v1,o,c,True); b=rule(x,x.v1+x.adj_b,o,c,True)
    for n,s in (("v1 plays kept",a&b),("v1 plays dropped by it",a-b),("new plays it adds",b-a)):
        z=x[x.game_id.isin(s)]; print(f"    {n:24s}",rule(z,z.v1+np.sign(z.v1-z[o])*50 if n!="new plays it adds" else z.v1+z.adj_b,o,c) if len(z) else "none")
print("\nBet in the direction of the availability adjustment alone (all games, teams 4+ games in):")
for lab,x in (("2012-19",d[d.season<=2019]),("2020-26",d[d.season.between(2020,2026)])):
    for lo in (1,1.5,2,2.5):
        z=x[x.adj_b.abs()>=lo]; s=np.sign(z.adj_b); 
        def rec(col):
            m=z[col].notna()&((z[col]-z.close_margin).abs()<=6 if col=="open_margin" else True); r=(s*(z.margin-z[col]))[m]; w,l=(r>0).sum(),(r<0).sum(); return f"{w}-{l} ({100*w/max(w+l,1):.1f}%)"
        print(f"  {lab} |adj|>={lo}: n={len(z):4d}  vs close {rec('close_margin'):20s} vs open {rec('open_margin')}")
