# Player-value study, step 7 of 8 (Dec 22, 2026). Run the numbered files in order from the repo root:
#   for f in scripts/player_values/[1-8]_*.py; do python $f; done      (working files go to $PV_DIR)
import os
REPO = os.getcwd(); os.makedirs(os.environ.get("PV_DIR", REPO + "/data/interim/players"), exist_ok=True)
os.chdir(os.environ.get("PV_DIR", REPO + "/data/interim/players"))
"""Season player ratings, points per 40 min vs an average D-I player: box value + the constant that makes the
team's minutes-weighted ratings add up to its opponent-adjusted net rating."""
import numpy as np, pandas as pd, json
W=json.load(open("weights.json")); F=W["features"]; b=np.array(W["weights"]); ST=F[:-1]; K,PW,PCAP=150.,.5,600.
ts=pd.read_csv(REPO+"/data/processed/team_seasons.csv.gz")
ts=ts[ts.season<2027]
prev=None; out=[]
for y in range(2010,2028):
    p=pd.read_parquet(f"pg_{y}.parquet"); tm=p.groupby(["game_id","team_id"])["min"].transform("sum"); p["share"]=p["min"]/tm
    lg=(p[ST].sum()/p["min"].sum()).to_numpy(float)
    a=p.groupby(["team_id","athlete_id"]).agg(name=("name","last"),pos=("pos","last"),games=("game_id","nunique"),min=("min","sum"),typ=("share","mean"),**{s:(s,"sum") for s in ST}).reset_index()
    a["min_share"]=a["min"]/a.groupby("team_id")["min"].transform("sum")
    if prev is not None:
        q=a[["athlete_id"]].merge(prev,on="athlete_id",how="left").fillna(0); w=(PW*np.minimum(1,PCAP/q["min"].clip(lower=1))).to_numpy(); pm=q["min"].to_numpy()*w; px=q[ST].to_numpy(float)*w[:,None]
    else: pm=np.zeros(len(a)); px=np.zeros((len(a),len(ST)))
    prev=p.groupby("athlete_id")[["min",*ST]].sum().reset_index()
    rate=(a[ST].to_numpy(float)+px+K*lg)/((a["min"].to_numpy(float)+pm+K)[:,None])*40
    lgr=lg*40; mpg=a.typ.clip(upper=.2).to_numpy()*200      # some non-D-I box scores list one player
    a["box"]=(rate-lgr)@b[:-1]+(mpg-20)*b[-1]
    a["season"]=y; out.append(a.drop(columns=ST))
d=pd.concat(out,ignore_index=True).merge(ts[["season","team_id","net","tempo"]],on=["season","team_id"],how="left")
lvl=ts.groupby("season").net.mean(); d["net40"]=(d.net-d.season.map(lvl))*0.68
d["adj"]=(d.net40-(5*d.min_share*d.box).groupby([d.season,d.team_id]).transform("sum"))/5
d["rating"]=d.box+d.adj
d.to_parquet("player_ratings.parquet",index=False)
print(d[["box","rating"]].describe().round(2).to_string())
for y in (2024,2025,2026):
    x=d[(d.season==y)&(d["min"]>=600)].nlargest(12,"rating"); print(y,", ".join(f"{n} {r:+.1f}" for n,r in zip(x.name,x.rating)))
