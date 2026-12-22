import numpy as np, pandas as pd
s = pd.read_csv("star_states.csv.gz")
s["run"] = s.groupby(["team_id","season"]).cumcount()
# consecutive missed games including this one (for cont_out)
s["miss"] = s.state.isin(["new_out","cont_out"]).astype(int)
s["streak"] = s.groupby(["team_id","season"]).miss.transform(lambda m: m.groupby((m==0).cumsum()).cumsum())
g = pd.read_csv("/home/claude/cbb-model/data/processed/games.csv.gz", usecols=["game_id","home_id","away_id","margin","neutral","home_d1","away_d1"])
v2 = pd.read_csv("/home/claude/cbb-model/data/backtests/v2.csv.gz", usecols=["game_id","pred_margin"])
el = pd.read_csv("/home/claude/cbb-model/data/processed/espn_lines.csv.gz", usecols=["game_id","close_margin","open_margin"])
d = s.merge(g, on="game_id").merge(v2, on="game_id").merge(el, on="game_id", how="left")
d = d[(d.home_d1==1)&(d.away_d1==1)]
d["sgn"] = np.where(d.team_id==d.home_id, 1, np.where(d.team_id==d.away_id, -1, 0)); d = d[d.sgn!=0]
d["model_err"] = d.sgn*(d.margin - d.pred_margin)
d["close_err"] = d.sgn*(d.margin - d.close_margin)
d["move"] = d.sgn*(d.close_margin - d.open_margin)          # + = line moved toward this team
d["model_vs_close"] = d.sgn*(d.pred_margin - d.close_margin) # + = model higher on this team than the close
d["cover"] = np.sign(d.close_err)
lab = {"normal":"star played this game and last","new_out":"star out, played last game (surprise)",
       "cont_out":"star out again (missed last game too)","returns":"star back after missing last game"}
def summ(x):
    c = x.dropna(subset=["close_margin"])
    w,l = (c.cover>0).sum(), (c.cover<0).sum()
    return pd.Series({"n":len(x), "model err":x.model_err.mean(), "close err":c.close_err.mean(),
                      "model - close":c.model_vs_close.mean(), "line move":c.move.mean(),
                      "team ATS vs close":f"{w}-{l} ({100*w/max(w+l,1):.1f}%)"})
pd.set_option("display.width",200)
print("All seasons 2014-26 (team's view; + = team did better than predicted):")
t = d.groupby("state").apply(summ).loc[["normal","new_out","cont_out","returns"]]; t.index=[lab[i] for i in t.index]
print(t.round(2).to_string())
print("\nStar out again, by games missed in a row (this one included):")
c = d[d.state=="cont_out"].copy(); c["streak_g"] = pd.cut(c.streak,[1,2,3,5,100],labels=["2nd game","3rd","4th-5th","6th+"])
print(c.groupby("streak_g",observed=True).apply(summ).round(2).to_string())
print("\nBy star's scoring share (surprise outs and second games out):")
o = d[d.state.isin(["new_out","cont_out"])].copy(); o["sh"]=pd.cut(o.share,[0.18,0.22,0.27,1],labels=["18-22%","22-27%","27%+"])
print(o.groupby(["state","sh"],observed=True).apply(summ).round(2).to_string())
print("\nHeld-out 2020-26 only:")
t = d[d.season>=2020].groupby("state").apply(summ).loc[["normal","new_out","cont_out","returns"]]; t.index=[lab[i] for i in t.index]
print(t.round(2).to_string())
d.to_pickle("star_eval.pkl")
