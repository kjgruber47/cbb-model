# Player-value study, step 1 of 8 (Dec 22, 2026). Run the numbered files in order from the repo root:
#   for f in scripts/player_values/[1-8]_*.py; do python $f; done      (working files go to $PV_DIR)
import os
REPO = os.getcwd(); os.makedirs(os.environ.get("PV_DIR", REPO + "/data/interim/players"), exist_ok=True)
os.chdir(os.environ.get("PV_DIR", REPO + "/data/interim/players"))
"""Compact player-game table, one parquet per season (only players who played), from the ESPN player box."""
import pandas as pd, numpy as np, sys
S={"minutes":"min","points":"pts","field_goals_made":"fgm","field_goals_attempted":"fga","three_point_field_goals_made":"fg3m",
"three_point_field_goals_attempted":"fg3a","free_throws_made":"ftm","free_throws_attempted":"fta","offensive_rebounds":"oreb",
"defensive_rebounds":"dreb","assists":"ast","steals":"stl","blocks":"blk","turnovers":"tov","fouls":"pf"}
for y in range(2010,2028):
    p=pd.read_csv(REPO+f"/data/raw/espn_players/player_box_{y}.csv",low_memory=False,
        usecols=["game_id","game_date","team_id","athlete_id","athlete_display_name","starter","athlete_position_abbreviation",*S]).rename(columns=S)
    for c in S.values(): p[c]=pd.to_numeric(p[c],errors="coerce").fillna(0).astype("float32")
    n0=len(p); neg=(p["min"]<0).sum(); p=p[p["min"]>0].drop_duplicates(["game_id","team_id","athlete_id"])
    p=p.dropna(subset=["athlete_id"])
    p["season"]=y; p["starter"]=p.starter.fillna(False).astype(bool)
    p=p.rename(columns={"athlete_display_name":"name","athlete_position_abbreviation":"pos"})
    for c in ("game_id","team_id","athlete_id"): p[c]=p[c].astype("int64")
    t=p.groupby(["game_id","team_id"])["min"].agg(["sum","size"])
    p.to_parquet(f"pg_{y}.parquet",index=False)
    print(y,f"rows {len(p):6d} of {n0}  team-games {len(t):5d}  minutes sum median {t['sum'].median():.0f}, within 195-255: {t['sum'].between(195,255).mean():.1%}  players/team-game {t['size'].mean():.1f}",flush=True)
