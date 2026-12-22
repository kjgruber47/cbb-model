# Player-value study, step 4 of 8 (Dec 22, 2026). Run the numbered files in order from the repo root:
#   for f in scripts/player_values/[1-8]_*.py; do python $f; done      (working files go to $PV_DIR)
import os
REPO = os.getcwd(); os.makedirs(os.environ.get("PV_DIR", REPO + "/data/interim/players"), exist_ok=True)
os.chdir(os.environ.get("PV_DIR", REPO + "/data/interim/players"))
import numpy as np, pandas as pd
R=REPO+"/data/"
f=pd.read_parquet("feat.parquet")
v=pd.read_csv(R+"backtests/v2.csv.gz",usecols=["game_id","season","date","pred_margin","pred_poss","margin","home_id","away_id","home_games","away_games"])
el=pd.read_csv(R+"processed/espn_lines.csv.gz",usecols=["game_id","close_margin","open_margin"])
F=[c[2:] for c in f.columns if c.startswith("o_")]
num=[c for c in f.columns if c not in("season","game_id","team_id")]
d=v.merge(f.drop(columns="season").rename(columns={"team_id":"home_id",**{c:"h_"+c for c in num}}),on=["game_id","home_id"])
d=d.merge(f.drop(columns="season").rename(columns={"team_id":"away_id",**{c:"a_"+c for c in num}}),on=["game_id","away_id"]).merge(el,on="game_id",how="left")
for k in "obd":
    for s in F: d[f"{k}_{s}"]=d[f"h_{k}_{s}"]-d[f"a_{k}_{s}"]
d["err"]=d.margin-d.pred_margin
d=d.dropna(subset=["err"]); d=d[(d.h_j>=4)&(d.a_j>=4)]
GS=dict(pts=1,fgm=.4,fga=-.7,ftm=.4,fta=-.4,oreb=.7,dreb=.3,stl=1,ast=.7,blk=.7,pf=-.4,tov=-1)
for k in "obd": d[f"{k}_gs"]=sum(w*d[f"{k}_{s}"] for s,w in GS.items())
d.to_parquet("games_feat.parquet",index=False)
tr=d[d.season.between(2012,2019)]
print("train games",len(tr))
def ols(y,X):
    b,*_=np.linalg.lstsq(X,y,rcond=None); e=y-X@b; se=np.sqrt(np.diag(np.linalg.inv(X.T@X))*e.var()); return b,b/se
def cv(cols,lam=0,x=tr):
    """leave-one-season-out: reduction in squared error and abs error vs no adjustment"""
    X=x[cols].to_numpy(float); y=x.err.to_numpy(); sd=X.std(0); X=X/sd; p=np.zeros(len(x))
    for s in x.season.unique():
        m=(x.season!=s).to_numpy(); A=X[m].T@X[m]+lam*np.eye(X.shape[1]); p[~m]=X[~m]@np.linalg.solve(A,X[m].T@y[m])
    mae=np.abs(y)-np.abs(y-p); return (y**2-(y-p)**2).mean(), mae.mean(), mae.mean()/(mae.std()/np.sqrt(len(y))), p.std()
for k,lab in (("o","WHO ACTUALLY PLAYED"),("b","KNOWN AT BET TIME")):
    print("\n==",lab)
    sets={"points":["pts"],"minutes":["mpg"],"game score":["gs"],"points+minutes":["pts","mpg"],"game score+minutes":["gs","mpg"]}
    for n,c in sets.items():
        c=[f"{k}_{s}" for s in c]; b,t=ols(tr.err.to_numpy(),tr[c].to_numpy(float)); r=cv(c)
        print(f"{n:22s} coef {np.round(b,3)} t {np.round(t,1)}  | CV: sq err -{r[0]:.3f}  abs err -{r[1]:.4f} (t {r[2]:.1f})  sd of adj {r[3]:.2f}")
    allc=[f"{k}_{s}" for s in F]
    for lam in (0,100,300,1000,3000,10000):
        r=cv(allc,lam); print(f"all box stats ridge {lam:6d} | CV: sq err -{r[0]:.3f}  abs err -{r[1]:.4f} (t {r[2]:.1f}) sd {r[3]:.2f}")
