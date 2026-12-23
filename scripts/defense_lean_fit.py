"""Step 1 for defense_lean_eval.py: each date's ratings on v2 settings, saved to /tmp/lean_A_B.csv.gz (args: first last season)."""
# Is the model too high on defense-first teams? Rebuild each date's O and D with v2 settings and regress its miss on lean.
import json, sys
import numpy as np, pandas as pd
from dataclasses import replace
from cbb.evaluate import backtest as bt
from cbb.model.ratings import Params, Prior, fit, predict
from cbb.model.drift import season_start
import datetime
a,b=int(sys.argv[1]),int(sys.argv[2])
p=replace(Params(**json.loads(open('src/cbb/model/params.json').read())),luck_3p=.5,rest_b2b=1.2)
g=bt.d1_games(bt.add_rest(bt.load_games())); st=g.groupby('season').date.apply(season_start); g['dos']=(g.date-g.season.map(st)).dt.days.clip(lower=0)
ro=pd.read_csv('data/processed/preseason_features.csv.gz'); prior=Prior.flat(hca=p.hca_prior); R=[]
for s in range(a-2,b+1):
    sg=g[g.season==s].sort_values('date'); teams=np.array(sorted(set(sg.home_id)|set(sg.away_id))); sp=bt.roster_prior(prior,ro,s)
    if s>=a:
        for d in sg.date.unique():
            r=fit(sg[sg.date<d],teams,sp,p,as_of=d); t=sg[sg.date==d]; o=predict(r,t,p); ix=r.lookup(); h=t.home_id.map(ix).to_numpy(); w=t.away_id.map(ix).to_numpy()
            lean=r.D-r.O; o['hl']=lean[h]; o['al']=lean[w]; o['season']=s; o['date']=d; o['margin']=t.margin.to_numpy(); R.append(o[['game_id','season','date','pred_margin','margin','hl','al','home_games','away_games']])
    f=fit(sg,teams,sp,replace(p,lam_eff=p.lam_final,lam_tempo=p.lam_final,recency_floor=1.0),as_of=sg.date.max()+pd.Timedelta(days=1)); prior=Prior.from_ratings(f,p)
pd.concat(R).to_csv(f'/tmp/lean_{a}_{b}.csv.gz',index=False)
