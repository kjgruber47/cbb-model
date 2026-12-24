"""Rule-type plays (live this season + the three seasons of real book lines) by kind of underdog, and whether its top scorer played
(Dec 23, 2026). Needs team_types_fit.py output, analysis_oddsapi_hist.py output and this season's player box.
    PYTHONPATH=src python scripts/team_types_plays.py"""
import sys; sys.path.insert(0, 'scripts')
import numpy as np, pandas as pd, io, contextlib, glob, re
import team_types_eval as T
from cbb.evaluate import paper as P
from cbb.model import players as pl
from scipy.stats import norm
x=T.load()
def r2(q,col): return T.rec(q[col])+f" n={len(q)}"
# live season
pg=pl.load(2027); iP='pts'
tm=pg.groupby(['team_id','game_id','game_date'])[iP].sum().rename('tp').reset_index()
def top1(team,date):
    t=tm[(tm.team_id==team)&(tm.game_date<date)]
    if len(t)<4: return np.nan
    q=pg[(pg.team_id==team)&(pg.game_date<date)].merge(t[['game_id','tp']],on='game_id'); a=q.groupby('athlete_id').agg(p=('pts','sum'),t=('tp','sum'),n=('game_id','nunique')); a=a[a.n>=.5*len(t)]
    return (a.p/a.t).max()
R={re.search(r'(\d{4}-\d\d-\d\d)',f).group(1):pd.read_csv(f).set_index('team_id') for f in glob.glob('data/live/ratings/*.csv')}; days=sorted(R)

def star(pgx,team,date,gid,thr=.5):
    q=pgx[pgx.team_id==team]; gm=q[['game_id','game_date']].drop_duplicates().sort_values(['game_date','game_id']); prev=gm[gm.game_date<date].game_id.tolist()
    if len(prev)<4: return (np.nan,None,None,None)
    h=q[q.game_id.isin(prev)].merge(h_tot.loc[team].reset_index()[['game_id','tp']] if False else tot[(tot.team_id==team)][['game_id','tp']],on='game_id'); a=h.groupby('athlete_id').agg(p=('pts','sum'),t=('tp','sum'),n=('game_id','nunique'),m=('min','sum')); a=a[a.n>=.5*len(prev)]; sh=a.p/a.t
    if not len(sh): return (np.nan,None,None,None)
    s0=sh.idxmax(); now=q[(q.game_id==gid)&(q.athlete_id==s0)]; played=len(now)>0; mins=float(now['min'].sum()); last=((q.game_id==prev[-1])&(q.athlete_id==s0)).any()
    have=(q.game_id==gid).any()
    return (sh.max(),played if have else None,last,mins/(a.m[s0]/a.n[s0]) if have else None)
rows=[]
ny=set(pd.read_csv('data/external/ny_teams.csv').team_id)
b=P.flagged_bets([2027],since='2026-11-06',pts=4); b=b[b.on_dog&(b.min_games>=4)&~(b.c_home.isin(ny)|b.c_away.isin(ny))].copy(); b['tid']=np.where(b.side>0,b.c_home,b.c_away).astype(int); b['oid']=np.where(b.side>0,b.c_away,b.c_home).astype(int)
b5=P.flagged_bets([2027],since='2026-11-06',pts=5); b5=set(b5[b5.on_dog&(b5.min_games>=4)].game_id)
def look(t,d):
    k=[y for y in days if y<=d]; r=R[k[-1]]; return (r.loc[t,'rank'],len(r)) if t in r.index else (np.nan,np.nan)
pgx=pg; tot=tm
for z in b.itertuples():
    rk,nt=look(z.tid,z.date); rows.append(('live',2027,z.game_id,z.date,z.tid,z.game_id in b5,z.edge,rk,nt,z.won,z.clv,z.side*(z.actual_margin-z.market_margin))+star(pgx,z.tid,z.date,int(z.game_id)))
import rule_three_seasons as Q
y4=Q.flags('v1',4,99,'dog'); y5=set(Q.flags('v1',5,99,'dog').game_id); F=x[['game_id','home','rank','n_teams']]; y4=y4.merge(F,left_on=['game_id','side'],right_on=['game_id','home'],how='left')
gm=pd.read_csv('data/processed/games.csv.gz',usecols=['game_id','home_id','away_id']).set_index('game_id')
for s in (2024,2025,2026):
    pgx=pl.load(s); tot=pgx.groupby(['team_id','game_id','game_date'])['pts'].sum().rename('tp').reset_index()
    for z in y4[y4.season==s].itertuples():
        t=int(gm.loc[z.game_id,'home_id' if z.side>0 else 'away_id']); r=np.sign(z.side*z.margin+z.sp); gd=pgx[pgx.game_id==z.game_id].game_date.max()
        rows.append(('books',s,z.game_id,gd,t,z.game_id in y5,z.edge,z.rank,z.n_teams,r,z.sp+z.side*z.close_margin,z.side*z.margin+z.sp)+star(pgx,t,gd,int(z.game_id)))
d=pd.DataFrame(rows,columns=['src','season','gid','date','team','rule','edge','rank','n','won','lv','res','top1','played','last','minr']); d['low']=d['rank']>d.n-100; d.to_pickle('/tmp/plays_star.pkl')
def rr(z): return f"{(z.won>0).sum()}-{(z.won<0).sum()} res {z.res.mean():+.1f} lv {z.lv.mean():+.2f}"
for ru in (True,False):
    q=d[d.rule] if ru else d
    print('RULE 5+' if ru else '4+')
    for lab,k in (('bottom100 25%+',q.low&(q.top1>=.25)),('bottom100 rest',q.low&(q.top1<.25)),('others 25%+',~q.low&(q.top1>=.25)),('others rest',~q.low&(q.top1<.25))):
        z=q[k&q.played.notna()]; pl_=z.played.astype(bool); ls=z['last'].astype(bool); print(f"  {lab:16s} n={len(z)} all {rr(z)} | top scorer PLAYED {pl_.mean():.0%}: {rr(z[pl_])} | sat: {rr(z[~pl_])} | played but <60% of usual min {(z.minr[pl_]<.6).sum()} | missed last game {(~ls).sum()}: {rr(z[~ls])}")
print(d[d.rule&d.low&(d.top1>=.25)][['src','season','date','team','edge','rank','top1','played','last','minr','won','res','lv']].round(2).to_string())
