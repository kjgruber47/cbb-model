# Player-value study, step 8 of 8 (Dec 22, 2026). Run the numbered files in order from the repo root:
#   for f in scripts/player_values/[1-8]_*.py; do python $f; done      (working files go to $PV_DIR)
import os
REPO = os.getcwd(); os.makedirs(os.environ.get("PV_DIR", REPO + "/data/interim/players"), exist_ok=True)
os.chdir(os.environ.get("PV_DIR", REPO + "/data/interim/players"))
import numpy as np, pandas as pd, sys
d=pd.read_parquet("player_ratings.parquet")
print(d.nlargest(6,"box")[["season","team_id","name","games","min","typ","box"]].to_string()); print("share with box > 9:",(d.box>9).sum())
f=pd.read_csv(REPO+"/data/processed/preseason_features.csv.gz"); BASE=["prev_off","prev_def","ret_min","ret_val","lost_val","tin_min","tin_val","tin_level","new_d1","prev_net_x_ret"]
d["r"]=d.rating.where(d.rating.notna(),d.box-4).clip(-12,12); d["bx"]=d.box.clip(-6,10)
rows=[]
for y in range(2011,2027):
    prev=d[d.season==y-1]; cur=d[d.season==y]; main=prev.sort_values("min").drop_duplicates("athlete_id",keep="last").set_index("athlete_id")
    here=prev.set_index(["team_id","athlete_id"]); 
    for t,g in cur.groupby("team_id"):
        ids=g.athlete_id; k=[i for i in ids if i in main.index]; m=main.loc[k]; ret=m.team_id==t
        pt=prev[prev.team_id==t]; lost=pt[~pt.athlete_id.isin(ids)]
        s=lambda x,c: float((x.min_share*x[c]*5).sum())
        known=m.min_share.sum(); wr=float((m.min_share*m.r).sum()/known) if known>0 else -4
        top=np.sort((m.r*np.minimum(m.typ,.18)/.18).to_numpy())[::-1]; top=np.pad(top[:8],(0,max(0,8-len(top))),constant_values=-3.5)
        rows.append((y,t,s(m[ret],"r"),s(m[~ret],"r"),s(lost,"r"),s(m[ret],"bx"),s(m[~ret],"bx"),s(lost,"bx"),known,wr,top[:5].sum(),top[5:8].sum(),float((m.min_share*m.r.clip(lower=0)).sum()*5)))
n=pd.DataFrame(rows,columns="season team_id ret_r tin_r lost_r ret_bx tin_bx lost_bx known avg_r top5 next3 pos_r".split()); x=f.merge(n,on=["season","team_id"]); print(len(f),len(x))
def wf(cols,lam=1e-6):
    out=[]
    for y in range(2014,2027):
        tr,te=x[x.season<y],x[x.season==y]; A=np.column_stack([np.ones(len(tr)),tr[cols]]); B=np.column_stack([np.ones(len(te)),te[cols]]); sd=A.std(0); sd[0]=1
        A=A/sd;B=B/sd; p=sum(B@np.linalg.solve(A.T@A+lam*np.eye(A.shape[1]),A.T@tr[t].to_numpy()) for t in("off","def")); out.append(pd.DataFrame({"season":y,"e":te.net.to_numpy()-p}))
    e=pd.concat(out); return e
N={"current roster prior":BASE,"current + ratings (ret,in,lost)":BASE+["ret_r","tin_r","lost_r"],"current + all":BASE+["ret_r","tin_r","lost_r","top5","next3","known","ret_bx","tin_bx","lost_bx"],"swap":["prev_off","prev_def","ret_min","ret_bx","lost_bx","tin_min","tin_r","new_d1","prev_net_x_ret"]}
r=lambda e:np.sqrt((e**2).mean())
for drop in (False,True):
    print("\nteams that did not play the season before excluded" if drop else "\nall teams"); E={}
    for lam in (1e-6,3.):
        for k,c in N.items():
            e=wf(c,lam=lam); e["skip"]=np.concatenate([x[x.season==y].new_d1.to_numpy() for y in range(2014,2027)])
            if drop: e=e[e.skip==0]
            E[k,lam]=e; print(f"lam {lam:<6g} {k:34s}"," ".join(f"{y%100}:{r(e[e.season==y].e):.2f}" for y in range(2014,2027)),f"| 14-19 {r(e[e.season<=2019].e):.3f} 20-26 {r(e[e.season>=2020].e):.3f}")
    for k in list(N)[1:]:
        a,bb=E["current roster prior",3.],E[k,3.]; m=(a.season>=2020).to_numpy(); df=(a.e.abs()-bb.e.abs())[m]; print(f"   {k:34s} mean abs error 2020-26 {a.e.abs()[m].mean():.3f} -> {bb.e.abs()[m].mean():.3f} (t {df.mean()/df.std()*len(df)**.5:.1f}); better in {sum((a[a.season==y].e.abs().mean()>bb[bb.season==y].e.abs().mean()) for y in range(2020,2027))} of 8 seasons")
