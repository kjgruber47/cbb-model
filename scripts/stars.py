"""Part 2 of the player question (Dec 22): when a team's star misses games, is the model off, and is
the market already right? Star = top player by season-to-date minutes with 4+ games played,
28+ min/game and 18%+ of the team's points when he plays. States per team-game:
  new_out   missed this game, played the previous one   (bet-time: usually NOT known)
  cont_out  missed this game and the previous one       (bet-time: 'missed last game' known)
  returns   played this game after missing the previous one(s)
  normal    played this game and the previous one
Errors are from the team's view: actual - prediction (positive = team did better than predicted).
"""
import numpy as np, pandas as pd

import sys
SEASONS = [int(a) for a in sys.argv[1:]] or range(2014, 2027)
rows = []
for y in SEASONS:
    pb = pd.read_csv(f"/home/claude/cbb-model/data/raw/espn_players/player_box_{y}.csv", low_memory=False,
                     usecols=["game_id", "game_date", "team_id", "athlete_id", "minutes", "points", "did_not_play"])
    pb["mins"] = pd.to_numeric(pb.minutes, errors="coerce").fillna(0)
    pb["pts"] = pd.to_numeric(pb.points, errors="coerce").fillna(0)
    pb = pb.sort_values(["team_id", "game_date", "game_id"])
    for team, g in pb.groupby("team_id", sort=False):
        hist, team_pts, prev_played = {}, [], None   # athlete -> [min, pts]; prev game's star-played flag per athlete
        last_played = {}
        for gid, gg in g.groupby("game_id", sort=False):
            played = set(gg.loc[gg.mins > 0, "athlete_id"])
            # star from games before this one
            star, info = None, None
            cand = []
            tot_pts = sum(team_pts) if team_pts else 0
            for a, h in hist.items():
                n = len(h["min"])
                if n >= 4 and np.mean(h["min"]) >= 28 and tot_pts > 0:
                    share = sum(h["pts"]) / sum(team_pts[i] for i in h["gidx"])
                    if share >= 0.18:
                        cand.append((np.mean(h["min"]), a, share))
            if cand:
                _, star, share = max(cand)
                now = star in played
                before = last_played.get(star)
                if before is not None:
                    state = ("normal" if before else "returns") if now else ("cont_out" if not before else "new_out")
                    rows.append({"game_id": gid, "team_id": team, "season": y, "state": state, "share": share,
                                 "star_min": np.mean(hist[star]["min"])})
            # update history
            gi = len(team_pts)
            team_pts.append(gg.pts.sum())
            for a, m, p in zip(gg.athlete_id, gg.mins, gg.pts):
                if m > 0:
                    h = hist.setdefault(a, {"min": [], "pts": [], "gidx": []})
                    h["min"].append(m); h["pts"].append(p); h["gidx"].append(gi)
            for a in hist:
                last_played[a] = a in played
    print(y, len(rows), flush=True)
s = pd.DataFrame(rows)
s.to_csv("/home/claude/work/star_states" + ("_" + "_".join(sys.argv[1:]) if sys.argv[1:] else "") + ".csv.gz", index=False)
print(s.state.value_counts())
