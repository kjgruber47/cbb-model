# Player-value study, step 3 of 8 (Dec 22, 2026). Run the numbered files in order from the repo root:
#   for f in scripts/player_values/[1-8]_*.py; do python $f; done      (working files go to $PV_DIR)
import os
REPO = os.getcwd(); os.makedirs(os.environ.get("PV_DIR", REPO + "/data/interim/players"), exist_ok=True)
os.chdir(os.environ.get("PV_DIR", REPO + "/data/interim/players"))
"""Per team-game lineup-change features: 5 * sum_i (expected share today - share the team's rating reflects) * x_i.
Two versions of 'expected today': oracle (who actually played) and bet-time (only earlier games).
x_i = shrunk per-40 box rates to date + minutes. Everything uses games strictly before this one."""
import numpy as np, pandas as pd, sys
ST=["pts","fgm","fga","fg3m","fg3a","ftm","fta","oreb","dreb","ast","stl","blk","tov","pf"]
L=16.0      # locked Dec 22 on 2012-19
K=150.0; PW,PCAP=0.5,600.0   # shrink minutes; last season's minutes count half, up to 600
a=pd.read_parquet("avail_rows.parquet"); a=a[a.season<=2019]
KB=[-1,0,1,2,3,5,9,999]; TB=[0,.07,.10,.13,1]
a["mk"]=pd.cut(a.miss,KB,labels=False); a["tb"]=pd.cut(a.typ,TB,labels=False)
MULT=np.zeros((7,4))
for (m,t),x in a.groupby(["mk","tb"]): MULT[m,t]=(x.share.sum()/x.typ.sum())
print("expected-minutes multiplier (rows = games missed 0,1,2,3,4-5,6-9,10+):"); print(MULT.round(2))
out=[]; prev=None; pstate=[]
for y in range(2010,2028):
    p=pd.read_parquet(f"pg_{y}.parquet")
    p["share"]=p["min"]/p.groupby(["game_id","team_id"])["min"].transform("sum")
    lg=(p[ST].sum()/p["min"].sum()).to_numpy(float)            # season league rate per minute (level only; cancels within team)
    tot=p.groupby("athlete_id")[["min",*ST]].sum()
    prevd={k:v for k,v in zip(prev.index,prev.to_numpy(float))} if prev is not None else {}
    prev=tot
    for t,g in p.groupby("team_id"):
        gm=g[["game_id","game_date"]].drop_duplicates().sort_values(["game_date","game_id"]); gid=gm.game_id.to_numpy(); n=len(gid)
        if n<5: continue
        gi={k:i for i,k in enumerate(gid)}; ath=g.athlete_id.unique(); ai={x:i for i,x in enumerate(ath)}; N=len(ath)
        r=g.athlete_id.map(ai).to_numpy(); c=g.game_id.map(gi).to_numpy()
        S=np.zeros((N,n)); S[r,c]=g.share; P=S>0
        X=np.zeros((N,n,len(ST))); X[r,c]=g[ST].to_numpy(float); M=np.zeros((N,n)); M[r,c]=g["min"]
        pm=np.zeros(N); px=np.zeros((N,len(ST)))
        for i,x in enumerate(ath):
            v=prevd.get(x)
            if v is not None and v[0]>0: w=PW*min(1,PCAP/v[0]); pm[i]=v[0]*w; px[i]=v[1:]*w
        cS,cP,cM,cX=S.cumsum(1),P.cumsum(1),M.cumsum(1),X.cumsum(1)
        for j in range(1,n):
            np_=cP[:,j-1]; k=np_>0
            typ=np.where(k,cS[:,j-1]/np.maximum(np_,1),0); nrm=typ.sum()
            if nrm<=0: continue
            base=(cS[:,j-1]+L*typ/nrm)/(j+L)                         # what the rating reflects
            last=np.where(k,j-1-(j-1-np.argmax(P[:,:j][:,::-1],axis=1)),0)
            mi=np.searchsorted(KB,last,side="left")-1; ti=np.clip(np.searchsorted(TB,typ,side="left")-1,0,3)
            bt=typ*MULT[mi,ti]; bt=np.where(k,bt,0); bt/=bt.sum()
            pl=np.where(typ>=.04,P[:,j].astype(float),np_/j)         # small roles: play rate, not today's (blowout) use
            orc=typ*pl
            if orc.sum()<=.2: continue
            new=S[(~k)&P[:,j],j].sum()                               # minutes to players with no earlier game (unknown)
            orc/=orc.sum()
            rate=(cX[:,j-1]+px+K*lg)/((cM[:,j-1]+pm+K)[:,None])*40
            mpg=typ*200
            Z=np.column_stack([rate,mpg])
            reg=typ>=.10                                             # regulars: 20+ mpg
            o=reg&~P[:,j]&(last<10); ms=reg&(last>0)&(last<10)
            out.append((y,gid[j],t,j,new,(typ*o).sum()*200,(typ*ms).sum()*200,
                        *(5*((orc-base)@Z)),*(5*((bt-base)@Z)),*(5*((orc-bt)@Z))))
    print(y,len(out),flush=True)
F=ST+["mpg"]
cols=["season","game_id","team_id","j","new_min","reg_min_out","reg_min_missed_last"]+[f"o_{f}" for f in F]+[f"b_{f}" for f in F]+[f"d_{f}" for f in F]
d=pd.DataFrame(out,columns=cols); d.to_parquet("feat.parquet",index=False); print(d.shape)
print(d[["reg_min_out","reg_min_missed_last"]].gt(0).mean())
