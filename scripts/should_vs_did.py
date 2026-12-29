"""Haslametrics-style 'should vs did' (Dec 29, 2026; Kyle: does it show who is playing well vs just shooting well?).
Every game: points per 100 possessions a team scored / allowed minus what v2's pregame ratings said it should have. Split into
  l3   threes made above the shooter's own season rate so far (own and opponent's), 3 pts each
  l2   twos, same; lft free throws, same
  rest everything else: turnovers, offensive boards, shot mix, free throws earned, and any shot-making the season rate already knows
Then: (1) does each part repeat, (2) does the average of the last N games predict the next game's miss by v1, v2 and the closing line.
Needs data/interim/audit_*.csv.gz (ratings_audit_fit.py). -> data/interim/should_did.parquet (one row per team-game)"""
import numpy as np, pandas as pd

A = pd.concat([pd.read_csv(f"data/interim/audit_{x}.csv.gz", usecols=["game_id", "season", "date", "pred_poss", "pred_home_pts", "pred_away_pts", "pred_margin", "home_games", "away_games"]) for x in ("2012_2019", "2020_2026")])
box = ["pts", "fgm", "fga", "fg3m", "fg3a", "ftm", "fta", "oreb", "dreb", "tov"]
G = pd.read_csv("data/processed/games.csv.gz", usecols=["game_id", "home_id", "away_id", "home_team", "away_team", "neutral", "poss", "poss_ok", "margin", "conference_game"] + [f"{s}_{b}" for s in ("home", "away") for b in box])
g = A.merge(G, on="game_id"); g = g[g.poss_ok.astype(bool) & (g.poss > 40)].sort_values(["date", "game_id"]).reset_index(drop=True)

T = []
for s, o in (("home", "away"), ("away", "home")):
    t = pd.DataFrame({"game_id": g.game_id, "season": g.season, "date": g.date, "side": s, "team": g[f"{s}_id"], "opp": g[f"{o}_id"], "poss": g.poss, "should": 100 * g[f"pred_{s}_pts"] / g.pred_poss, "did": 100 * g[f"{s}_pts"] / g.poss})
    for b in box: t[b] = g[f"{s}_{b}"]
    T.append(t)
t = pd.concat(T).sort_values(["team", "season", "date", "game_id"]).reset_index(drop=True)
t["m2"], t["a2"] = t.fgm - t.fg3m, t.fga - t.fg3a
for made, att, pts, k, name in (("fg3m", "fg3a", 3, 250, "l3"), ("m2", "a2", 2, 250, "l2"), ("ftm", "fta", 1, 100, "lft")):
    lg = t.groupby(["season", "side"])[[made, att]].transform("sum"); base = lg[made] / lg[att]                    # league rate, home and away apart
    ex = t[made] - t[att] * base; c = [t.team, t.season]                                                           # makes above league, so far this season
    skill = (ex.groupby(c).cumsum() - ex) / (t[att].groupby(c).cumsum() - t[att] + k)
    t[name] = 100 * pts * (ex - t[att] * skill) / t.poss
t["r"] = t.did - t.should; t["luck"] = t.l3 + t.l2 + t.lft; t["rest"] = t.r - t.luck
c = ["r", "l3", "l2", "lft", "rest"]
o = t[["game_id", "team"] + c].rename(columns={"team": "opp", **{x: x + "_a" for x in c}}); t = t.merge(o, on=["game_id", "opp"])          # _a = what the opponent did
t = t.sort_values(["team", "season", "date", "game_id"]).reset_index(drop=True); t["n"] = t.groupby(["team", "season"]).cumcount()
for x in c: t["net_" + x] = t[x] - t[x + "_a"]
for N in (3, 5, 8, 40):                                                                                            # average of the previous N games
    for x in c:
        for y in (x, x + "_a", "net_" + x):
            t[f"{y}_{N}"] = t.groupby(["team", "season"])[y].transform(lambda v: v.shift().rolling(N, min_periods=3).mean())
t.to_parquet("data/interim/should_did.parquet", index=False); print(len(t), t[["r"] + c[1:]].std().round(1).to_dict())
