"""Luck fade, narrowing it down, step 1 (Dec 29, 2026): one row per game, every season, with what was known that morning.
Home minus away, points per 69 possessions, averages over the season so far (3+ games each), shooter's rate as in luck_fade.py:
  t_own / t_opp  threes above the shooters' own rate: the team's / its opponents';  f_own / f_opp  free throws;  w_own / w_opp  twos
  n = fewest games either team has played; att = threes attempted so far (fewer of the two); v1, v2 margins; adj = known absences; rest. -> data/interim/luck_rows.parquet"""
import sys
import numpy as np, pandas as pd
b = ["pts", "fgm", "fga", "fg3m", "fg3a", "ftm", "fta"]; use = ["game_id", "season", "game_date", "home_id", "away_id", "home_team", "away_team", "poss", "home_d1", "away_d1", "margin", "neutral", "conference_game"] + [f"{s}_{x}" for s in ("home", "away") for x in b]
G = pd.read_csv("data/processed/games.csv.gz", usecols=use); G = pd.concat([G[G.season < 2027], pd.read_csv(sys.argv[1])[use]])
last = set(G[(G.season == 2026) & G.home_d1].home_id) | set(G[(G.season == 2026) & G.away_d1].away_id); G["date"] = G.game_date.astype(str).str[:10]
G = G[np.where(G.season < 2027, G.home_d1.astype(bool) & G.away_d1.astype(bool), G.home_id.isin(last) & G.away_id.isin(last)) & (G.poss > 40)]
T = []
for s, o in (("home", "away"), ("away", "home")):
    q = pd.DataFrame({"game_id": G.game_id, "season": G.season, "date": G.date, "side": s, "team": G[f"{s}_id"], "opp": G[f"{o}_id"], "poss": G.poss, "mt": G[f"{s}_fg3m"], "at": G[f"{s}_fg3a"], "mf": G[f"{s}_ftm"], "af": G[f"{s}_fta"]})
    q["mw"], q["aw"] = G[f"{s}_fgm"] - q.mt, G[f"{s}_fga"] - q["at"]; T.append(q)
t = pd.concat(T).sort_values(["team", "season", "date", "game_id"]).reset_index(drop=True); c = [t.team, t.season]
for k, pts, sh in (("t", 3, 250), ("f", 1, 100), ("w", 2, 250)):
    lg = t.groupby("season")[["m" + k, "a" + k]].sum(); r = (lg["m" + k] / lg["a" + k]).shift().bfill(); ex = t["m" + k] - t["a" + k] * t.season.map(r); at = t["a" + k]
    t[k] = 69 * pts * (ex - at * (ex.groupby(c).cumsum() - ex) / (at.groupby(c).cumsum() - at + sh)) / t.poss
t = t.merge(t[["game_id", "team", "t", "f", "w"]].rename(columns={"team": "opp", "t": "to", "f": "fo", "w": "wo"}), on=["game_id", "opp"]).sort_values(["team", "season", "date", "game_id"]).reset_index(drop=True)
g = t.groupby(["team", "season"]); t["n"] = g.cumcount(); t["att"] = g["at"].cumsum() - t["at"]
for k in ("t", "f", "w", "to", "fo", "wo"): t["m_" + k] = (g[k].cumsum() - t[k]) / t.n.where(t.n >= 3)
h, a = t[t.side == "home"].set_index("game_id"), t[t.side == "away"].set_index("game_id"); d = G.set_index("game_id")[["season", "date", "home_id", "away_id", "home_team", "away_team", "margin", "neutral", "conference_game"]].copy()
for n, k in (("t_own", "t"), ("t_opp", "to"), ("f_own", "f"), ("f_opp", "fo"), ("w_own", "w"), ("w_opp", "wo")): d[n] = h["m_" + k] - a["m_" + k]
d["n"], d["att"] = np.minimum(h.n, a.n), np.minimum(h.att, a.att); d = d.reset_index()
el = pd.read_csv("data/processed/espn_lines.csv.gz", usecols=["game_id", "close_margin", "open_margin"]); el = el[~el.game_id.isin(set(pd.read_csv("data/processed/line_conflicts.csv").game_id))]
from cbb.evaluate import paper as P
L = P.dk_lines()[["game_id", "close_margin", "open_margin"]]; d = d.merge(pd.concat([el, L]).drop_duplicates("game_id", keep="last"), on="game_id", how="left")
v = [pd.read_csv(f"data/backtests/{x}.csv.gz", usecols=["game_id", "pred_margin"] + (["home_rest", "away_rest"] if x == "v1" else [])).rename(columns={"pred_margin": x}) for x in ("v1", "v2")]
d = d.merge(v[0], on="game_id", how="left").merge(v[1], on="game_id", how="left").merge(pd.read_parquet("/home/claude/work/players/scored.parquet", columns=["game_id", "adj_b"]).drop_duplicates("game_id"), on="game_id", how="left")
d["luck"] = d.t_own - d.t_opp + d.f_own - d.f_opp; d.to_parquet("data/interim/luck_rows.parquet", index=False); print(len(d), d.groupby("season")[["close_margin", "luck", "v2", "adj_b"]].count().to_string())
