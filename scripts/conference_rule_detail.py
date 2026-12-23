"""Detail for scripts/conference_rule.py: by season and month, best NY line, unique games. Run from the repo root."""
import sys; sys.path.insert(0,'scripts'); sys.path.insert(0,'src')
import numpy as np, pandas as pd
import conference_rule as C
from cbb.fetch.odds_api import NY_BOOKS
raw=pd.read_csv("/home/claude/work/oa_hist_matched.csv.gz",low_memory=False)
ny=set(pd.read_csv('data/external/ny_teams.csv').team_id)
def snap(tag,which='league'):
    d=pd.read_csv(f"data/backtests/{tag}.csv.gz").merge(C.el[["game_id","close_margin"]],on="game_id",how="left")
    d=d[d.season.isin([2024,2025,2026])]; d=d[C.part(d)==which]
    r=raw[raw.game_id.isin(d.game_id)]
    last=r[r.snap==r.groupby("game_id").snap.transform("max")].groupby("game_id").home_spread.median()
    d["c"]=(-d.game_id.map(last)).fillna(d.close_margin)
    x=r[r.book_key=="draftkings"][["game_id","snap","tip","home_spread","home_price","away_price"]].merge(d,on="game_id"); x["o"]=-x.home_spread
    x=x[(x.o!=0)&(np.minimum(x.home_games,x.away_games)>=4)].dropna(subset=["pred_margin","c"]).sort_values("snap")
    x["edge"]=(x.pred_margin-x.o).abs(); x["side"]=np.sign(x.pred_margin-x.o); x["dog"]=x.side*np.sign(x.o)<0
    return x,r
def best(y,r):
    b=r[r.book_key.isin(NY_BOOKS)].merge(y[["game_id","snap","side"]],on=["game_id","snap"])
    b["sp"]=np.where(b.side>0,b.home_spread,-b.home_spread); b["pr"]=np.where(b.side>0,b.home_price,b.away_price); b["pr"]=b.pr.fillna(-110)
    b["sc"]=b.sp+np.where(b.pr<0,b.pr+110,b.pr-90)/20
    b=b.sort_values("sc").groupby("game_id").last()[["sp","pr","book"]]
    return y.merge(b,left_on="game_id",right_index=True,how="left")
def show(y,lab):
    if len(y)<2: print(f"  {lab:26s} {len(y)}"); return
    res=np.sign(y.side*y.margin+y.sp); clv=y.sp+y.side*y.c; dec=np.where(y.pr<0,100/-y.pr,y.pr/100); u=np.where(res>0,dec,np.where(res<0,-1,0))
    print(f"  {lab:26s} n={len(y):4d} {(res>0).sum()}-{(res<0).sum()} best NY: line value {clv.mean():+.2f}+-{clv.std()/len(y)**.5:.2f} return {100*u.mean():+.1f}% +-{100*u.std()/len(y)**.5:.0f}")
for tag in ('v1','v2'):
    x,r=snap(tag); print('=====',tag,'league, DraftKings trigger, bet best NY line')
    # baseline drift of DK's first line toward the dog
    f=x.groupby('game_id').first(); print('  first DK line -> close, toward dog: %+.2f'%((-np.sign(f.o))*(f.c-f.o)).mean(), 'games',len(f))
    for lab,s,lo,hi in C.RULES[:7]:
        k=x.edge>=lo
        if s!='any': k&=x.dog==(s=='dog')
        y=x[k].groupby('game_id',as_index=False).first(); y=y[y.edge<hi]; y=y[~(y.home_id.isin(ny)|y.away_id.isin(ny))]
        y=best(y,r).dropna(subset=['sp']); show(y,lab)
        if lab.startswith(('dog 5','fav 5','dog 4-5')):
            for s_ in (2024,2025,2026): show(y[y.season==s_],f'   {s_}')
            for m in ('12','01','02','03'): show(y[y.date.str[5:7]==m],f'   month {m}')
    y=x[(x.edge>=5)&x.dog].groupby('game_id',as_index=False).first(); h=(pd.to_datetime(y.tip)-pd.to_datetime(y.snap)).dt.total_seconds()/3600
    fst=x.groupby('game_id').snap.first(); print('  dog 5+ qualified at first DK line:',(y.snap==y.game_id.map(fst)).sum(),'of',len(y))
# unique games 2020-26: tracker opener first, else ESPN opener, else DK snapshot; result at that line
print('===== unique league games 2020-26, first source that has it (DK snapshot > ESPN opener > tracker)')
for tag in ('v1','v2'):
    A=[]
    x,_=snap(tag); x=x[['game_id','season','o','c','margin','pred_margin','edge','side','dog']].assign(src='dk')
    for (o,c,ss,nm) in (('open_margin','close_margin',[2024,2025,2026],'espn'),('line_open','line',range(2020,2027),'trk')):
        d=C.openers(tag,o,c,ss,'league'); d=d[(d.o!=0)&(np.minimum(d.home_games,d.away_games)>=4)].copy()
        d['edge']=(d.pred_margin-d.o).abs(); d['side']=np.sign(d.pred_margin-d.o); d['dog']=d.side*np.sign(d.o)<0; A.append(d[['game_id','season','o','c','margin','pred_margin','edge','side','dog']].assign(src=nm))
    for lab,s,lo,hi in C.RULES[:5]:
        P=[]
        for z in [x]+A:
            k=z.edge>=lo
            if s!='any': k&=z.dog==(s=='dog')
            q=z[k].groupby('game_id',as_index=False).first(); P.append(q[q.edge<hi])
        u=pd.concat(P).drop_duplicates('game_id'); print(tag,C.line(u,lab,7)); 
        if lo==5 and s!='any': print('      by season', {int(sn):f"{int((np.sign((g.margin-g.o)*g.side)>0).sum())}-{int((np.sign((g.margin-g.o)*g.side)<0).sum())} {(g.side*(g.c-g.o)).mean():+.1f}" for sn,g in u.groupby('season')})
