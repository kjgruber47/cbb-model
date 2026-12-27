"""Pick the games and moments for the first-half / team-total check (Dec 26, 2026) -> data/external/oddsapi_halves/plan.csv.
24 games from 2025-26, Nov 15 - Mar 8, evening tips: 14 underdogs our model liked by 4+ (the games we'd bet) and 10 between two top-60
teams. First a look 1 h before tip for all 24, then 8 h and 20 h before, game by game, until the credit cap stops it."""
import pandas as pd

raw = pd.read_csv("/home/claude/work/oa_hist_matched.csv.gz", usecols=["game_id", "event_id", "season", "tip", "home_team", "away_team"], low_memory=False)
e = raw[raw.season == 2026].drop_duplicates("game_id"); e["tip"] = pd.to_datetime(e.tip, utc=True)
et = e.tip.dt.tz_convert("America/New_York"); e = e[(et.dt.hour >= 17) & (et >= "2025-11-15") & (et < "2026-03-09")]
q = pd.read_parquet("data/interim/play_rows.parquet"); ours = set(q[(q.src == "hist") & (q.season == 2026) & (q.edge >= 4)].game_id)
t = pd.read_csv("data/interim/types_2020_2026.csv.gz", usecols=["game_id", "h_rank", "a_rank"]); top = set(t[(t.h_rank <= 60) & (t.a_rank <= 60)].game_id)
a = e[e.game_id.isin(ours)].sample(14, random_state=7).assign(kind="ours"); b = e[e.game_id.isin(top - ours)].sample(10, random_state=7).assign(kind="top60")
g = pd.concat([a.assign(k=[i / 14 for i in range(14)]), b.assign(k=[i / 10 + .01 for i in range(10)])]).sort_values("k")      # mixed evenly
rows = [(h, r) for r in g.itertuples() for h in (1,)] + [(h, r) for r in g.itertuples() for h in (8, 20)]
out = pd.DataFrame([{"n": i, "hours_before": h, "kind": r.kind, "game_id": r.game_id, "event_id": r.event_id, "tip": r.tip.strftime("%Y-%m-%dT%H:%M:%SZ"),
                     "date_req": (r.tip - pd.Timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M:%SZ"), "home": r.home_team, "away": r.away_team} for i, (h, r) in enumerate(rows)])
out.to_csv("data/external/oddsapi_halves/plan.csv", index=False); print(len(out)); print(out.head(26).to_string())
