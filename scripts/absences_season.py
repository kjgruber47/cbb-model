"""Known absences before every game of one season, as the live job computes them (cbb.model.players 'expected'), home minus away points.
Args: season. Needs the player box for that season. -> data/interim/absences_<season>.csv"""
import sys
import pandas as pd
from cbb.model import players as P
s = int(sys.argv[1]); pg = P.load(s); pg["game_date"] = pg.game_date.astype(str).str[:10]; prev = P.prev_totals(s - 1)
g = pd.read_csv(sys.argv[2] if len(sys.argv) > 2 else "data/processed/games.csv.gz", usecols=["game_id", "season", "game_date", "home_id", "away_id"]); g = g[g.season == s]; g["date"] = g.game_date.astype(str).str[:10]; R = []
for d, x in g.groupby("date"):
    p = pg[pg.game_date < d]
    if not len(p): continue
    lg = P.league_rate(p); by = {t: q for t, q in p.groupby("team_id")}
    e = {t: P.scenarios(P.team_state(by[t], prev, lg))["expected"] if t in by else 0.0 for t in set(x.home_id) | set(x.away_id)}
    R += [(i, e[h] - e[a]) for i, h, a in zip(x.game_id, x.home_id, x.away_id)]
pd.DataFrame(R, columns=["game_id", "adj_b"]).to_csv(f"data/interim/absences_{s}.csv", index=False); print(len(R), pg.game_date.max())
