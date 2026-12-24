"""Step 1 for play_quality_eval.py (Dec 23, 2026): one row per game and moment when the model (v1) likes the underdog by 2+ points at
DraftKings' line, with everything known then. History = every-book snapshots 2023-24 to 2025-26 (11 am, 5 pm, 9 pm, 12:30 am ET);
live = this season's 30-minute DraftKings log. Both teams 4+ games in, no NY schools.
  edge, v2x (v2's edge minus v1's), hrs to tip, move (points the dog has gained since DraftKings' first line), sp (dog's points), home / neutral,
  conf, mg (fewest games either team has played), avail (known absences, dog's view, pts), gap (DraftKings' dog points minus the other books'
  median), nb (other books up), lv = points the line then moved our way by the close, res = result vs DraftKings' line then
Needs analysis_oddsapi_hist.py output, /home/claude/work/players/scored.parquet and data/interim/types_*.csv.gz. -> data/interim/play_rows.parquet"""
import numpy as np
import pandas as pd

from cbb.evaluate import paper as P
from cbb.fetch.odds_api import NY_BOOKS

ny = set(pd.read_csv("data/external/ny_teams.csv").team_id)
el = pd.read_csv("data/processed/espn_lines.csv.gz", usecols=["game_id", "close_margin"])
v1 = pd.read_csv("data/backtests/v1.csv.gz", usecols=["game_id", "season", "date", "pred_margin", "margin", "home_games", "away_games", "home_id", "away_id", "neutral", "conference_game"])
v2 = pd.read_csv("data/backtests/v2.csv.gz", usecols=["game_id", "pred_margin"]).rename(columns={"pred_margin": "v2"})
av = pd.read_parquet("/home/claude/work/players/scored.parquet", columns=["game_id", "adj_b"])
ty = pd.concat([pd.read_csv(f"data/interim/types_{a}.csv.gz", usecols=["game_id", "h_rank", "a_rank"]) for a in ("2013_2019", "2020_2026")])

raw = pd.read_csv("/home/claude/work/oa_hist_matched.csv.gz", low_memory=False)
raw["snap"], raw["tip"] = pd.to_datetime(raw.snap, utc=True), pd.to_datetime(raw.tip, utc=True)
raw = raw[raw.snap < raw.tip].sort_values("snap")
g = v1[v1.season.between(2024, 2026)].merge(v2, on="game_id").merge(el, on="game_id").merge(av, on="game_id", how="left").merge(ty, on="game_id", how="left")
g = g[(np.minimum(g.home_games, g.away_games) >= 4) & ~(g.home_id.isin(ny) | g.away_id.isin(ny))].dropna(subset=["close_margin", "pred_margin"])
dk = raw[raw.book_key == "draftkings"][["game_id", "snap", "tip", "home_spread", "home_price", "away_price"]].drop_duplicates(["game_id", "snap"])
dk["first"] = dk.groupby("game_id").home_spread.transform("first"); dk["nth"] = dk.groupby("game_id").cumcount()
oth = raw[raw.book_key != "draftkings"].groupby(["game_id", "snap"]).home_spread.agg(med="median", nb="count").reset_index()
h = dk.merge(g, on="game_id").merge(oth, on=["game_id", "snap"], how="left"); h["src"] = "hist"

seas = [2027]
lines = P.dk_lines(); log = P.model_numbers().merge(lines[["game_id", "start", "close_margin"]], on="game_id").merge(P.results(seas), on="game_id")
log = log[(log.run < log.start)].dropna(subset=["pred_margin", "market_margin"]).sort_values("run")
log = log.merge(P.canonical(seas)[["game_id", "c_home", "c_away"]], on="game_id"); log = log[(log.date >= "2026-11-06") & ~(log.c_home.isin(ny) | log.c_away.isin(ny))]
gp = P.games_before(seas); cnt = {t: np.sort(x.date.to_numpy()) for t, x in gp.groupby("team")}
n = lambda t, d: int(np.searchsorted(cnt.get(t, np.array([])), d))
u = log.drop_duplicates("game_id"); mg = {i: min(n(a, d), n(b, d)) for i, a, b, d in zip(u.game_id, u.c_home, u.c_away, u.date)}
r2 = pd.concat([pd.read_csv("data/backtests/replay_2027_v2.csv.gz", usecols=["game_id", "pred_margin"])]).rename(columns={"pred_margin": "v2"}).drop_duplicates("game_id")
sc = pd.read_csv("data/raw/espn/mbb_schedule_2027.csv", low_memory=False, usecols=["game_id", "conference_competition"]).rename(columns={"conference_competition": "conference_game"}).drop_duplicates("game_id")
w = pd.DataFrame({"game_id": log.game_id, "snap": pd.to_datetime(log.run, utc=True), "tip": pd.to_datetime(log.start, utc=True), "home_spread": -log.market_margin, "pred_margin": log.pred_margin,
                  "margin": log.actual_margin, "close_margin": log.close_margin, "date": log.date, "neutral": log.neutral, "season": 2027})
w["home_games"] = w["away_games"] = w.game_id.map(mg); w = w[w.home_games >= 4]
w["first"] = w.groupby("game_id").home_spread.transform("first"); w["nth"] = w.groupby("game_id").cumcount(); w["src"] = "live"
w = w.merge(r2, on="game_id", how="left").merge(sc, on="game_id", how="left").merge(av, on="game_id", how="left")

x = pd.concat([h, w], ignore_index=True)
x["s"] = np.sign(x.pred_margin + x.home_spread); x["edge"] = (x.pred_margin + x.home_spread).abs(); x["sp"] = x.s * x.home_spread
x = x[(x.sp > 0) & (x.edge >= 2)].copy()
x["v2x"] = x.s * (x.v2 + x.home_spread) - x.edge; x["hrs"] = (x.tip - x.snap).dt.total_seconds() / 3600; x["move"] = x.s * (x.home_spread - x["first"])
x["home"] = ((x.s > 0) & ~x.neutral.astype(bool)).astype(float); x["neut"] = x.neutral.astype(float); x["conf"] = pd.to_numeric(x.conference_game.replace({True: 1, False: 0, "True": 1, "False": 0}), errors="coerce")
x["mg"] = np.minimum(x.home_games, x.away_games); x["avail"] = x.s * x.adj_b; x["gap"] = x.s * (x.home_spread - x.med); x["month"] = x.date.str[5:7].astype(int)
x["rank"], x["opp_rank"] = np.where(x.s > 0, x.h_rank, x.a_rank), np.where(x.s > 0, x.a_rank, x.h_rank)
x["lv"] = x.sp + x.s * x.close_margin; x["res"] = x.sp + x.s * x.margin
x["dkp"] = np.where(x.s > 0, x.home_price, x.away_price)
b = raw[raw.book_key.isin(NY_BOOKS)].merge(x.loc[x.src == "hist", ["game_id", "snap", "s"]], on=["game_id", "snap"])   # best NY number then
b["bsp"] = b.s * b.home_spread; b["bpr"] = pd.Series(np.where(b.s > 0, b.home_price, b.away_price)).fillna(-110).to_numpy(); b["score"] = b.bsp + np.where(b.bpr < 0, b.bpr + 110, b.bpr - 90) / 20
b = b.sort_values("score").groupby(["game_id", "snap"]).last()[["bsp", "bpr"]].reset_index(); x = x.merge(b, on=["game_id", "snap"], how="left")
keep = ["src", "season", "date", "month", "game_id", "snap", "nth", "s", "edge", "v2x", "hrs", "move", "sp", "home", "neut", "conf", "mg", "avail", "gap", "nb", "rank", "opp_rank", "lv", "res", "dkp", "bsp", "bpr"]
x[keep].to_parquet("data/interim/play_rows.parquet", index=False)
f = x.sort_values("snap").groupby(["src", "season", "game_id"]).first().reset_index()
print(x.groupby(["src", "season"]).agg(rows=("edge", "size"), games=("game_id", "nunique"), lv=("lv", "mean"), gap=("gap", lambda v: v.notna().mean()), v2=("v2x", lambda v: v.notna().mean()), av=("avail", lambda v: v.notna().mean())).round(2))
