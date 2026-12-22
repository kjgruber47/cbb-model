# Player-value study, step 2 of 8 (Dec 22, 2026). Run the numbered files in order from the repo root:
#   for f in scripts/player_values/[1-8]_*.py; do python $f; done      (working files go to $PV_DIR)
import os
REPO = os.getcwd(); os.makedirs(os.environ.get("PV_DIR", REPO + "/data/interim/players"), exist_ok=True)
os.chdir(os.environ.get("PV_DIR", REPO + "/data/interim/players"))
"""P(plays today | missed last k games, how many he'd played) and minutes when back. Train 2012-19; check 2020-26."""
import numpy as np, pandas as pd
rows=[]
for y in range(2012,2027):
    p=pd.read_parquet(f"pg_{y}.parquet",columns=["game_id","game_date","team_id","athlete_id","min"])
    p["share"]=p["min"]/p.groupby(["game_id","team_id"])["min"].transform("sum")
    for t,g in p.groupby("team_id"):
        gm=g[["game_id","game_date"]].drop_duplicates().sort_values(["game_date","game_id"]).game_id.to_numpy()
        if len(gm)<10: continue
        gi={k:i for i,k in enumerate(gm)}; ath=g.athlete_id.unique(); ai={a:i for i,a in enumerate(ath)}
        S=np.zeros((len(ath),len(gm))); S[g.athlete_id.map(ai),g.game_id.map(gi)]=g.share
        P=S>0
        for j in range(3,len(gm)):
            n=P[:,:j].sum(1); tot=S[:,:j].sum(1); typ=np.where(n>0,tot/np.maximum(n,1),0)
            ok=(n>=2)&(typ>=.04)
            idx=np.where(ok)[0]
            last=np.array([j-1-np.where(P[i,:j])[0].max() for i in idx])   # games missed in a row before this one
            rate=n[idx]/j
            for i,k,r in zip(idx,last,rate): rows.append((y,j,k,n[i],r,typ[i],P[i,j],S[i,j]))
d=pd.DataFrame(rows,columns="season j miss n rate typ played share".split())
d.to_parquet("avail_rows.parquet",index=False)
d["mk"]=pd.cut(d.miss,[-1,0,1,2,3,5,9,99],labels=["0","1","2","3","4-5","6-9","10+"])
d["tb"]=pd.cut(d.typ,[0,.07,.1,.13,.2],labels=["8-14mpg","14-20","20-26","26+"])
for lab,x in (("train 2012-19",d[d.season<=2019]),("2020-26",d[d.season>=2020])):
    print(lab); print(x.pivot_table(index="mk",columns="tb",values="played",aggfunc="mean",observed=True).round(3).to_string())
r=d[d.played]; r=r.assign(ratio=r.share/r.typ)
print("minutes vs typical when he plays:"); print(r[r.season<=2019].pivot_table(index="mk",columns="tb",values="ratio",aggfunc="mean",observed=True).round(2).to_string())
print(d.groupby("mk",observed=True).size().to_dict())
