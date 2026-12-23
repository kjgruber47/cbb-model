"""Does the model overrate defense-first teams? Run defense_lean_fit.py 2013 2019 and 2020 2026 first."""
import pandas as pd, numpy as np
el=pd.read_csv('data/processed/espn_lines.csv.gz',usecols=['game_id','close_margin','open_margin'])
for a,b in((2013,2019),(2020,2026)):
    d=pd.read_csv(f'/tmp/lean_{a}_{b}.csv.gz').merge(el,on='game_id').dropna(subset=['close_margin','pred_margin'])
    d['x']=d.hl-d.al; m=d.date.str[5:7]
    for lab,k in(('all',m>''),('Nov-Dec',m.isin(['11','12'])),('Jan on',~m.isin(['11','12']))):
        q=d[k]
        for nm,y in(('model miss',q.margin-q.pred_margin),('close miss',q.margin-q.close_margin)):
            z=q.x-q.x.mean(); bta=(z*(y-y.mean())).sum()/(z**2).sum(); se=y.std()/np.sqrt((z**2).sum()); print(a,b,lab,nm,f'{bta:+.4f} per pt of defensive lean, t {bta/se:+.1f}',len(q))
    # 4+ dog flags vs close by lean of the dog the model likes
    q=d[(d[['home_games','away_games']].min(axis=1)>=4)&d.open_margin.notna()&((d.open_margin-d.close_margin).abs()<=6)&(d.open_margin!=0)].copy(); s=np.sign(q.pred_margin-q.open_margin); q['s']=s
    q=q[((q.pred_margin-q.open_margin).abs()>=4)&(s*np.sign(q.open_margin)<0)]
    ln=np.where(q.s>0,q.hl,q.al); res=q.s*(q.margin-q.open_margin)
    for lab,k in(('defense-first 5+',ln>=5),('balanced',(ln<5)&(ln>-5)),('offense-first 5+',ln<=-5)):
        r=res[k]; print('   dog 4+ off opener',lab,f'{(r>0).sum()}-{(r<0).sum()}  avg vs line {r.mean():+.1f}  line value {(q.s*(q.close_margin-q.open_margin))[k].mean():+.2f}')
