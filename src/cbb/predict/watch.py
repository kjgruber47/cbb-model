"""Watch-only notifications (Dec 22, 2026; Kyle): a game where a team's 27%+ star missed its last game. NOT a play: the
fade is only being tracked (cbb.evaluate.paper.star_report). One low-priority (silent) ntfy push per game and team.

Sent ones are remembered in data/live/watch_alerted.csv, separate from plays_alerted.csv, which the dashboard's bet
reminders read. Needs the CBB_NTFY_TOPIC secret like the play alerts; without it nothing is sent or recorded.
"""
from __future__ import annotations

import os

import numpy as np
import pandas as pd

from cbb.model.stars import FADE_SHARE, read_live
from cbb.paths import LIVE, RAW_ESPN

COLS = ["game_id", "team_id", "alerted_utc", "start_utc", "text"]


def box_behind(season: int, now: pd.Timestamp) -> pd.DataFrame:
    """(team_id, game_date) of every scheduled game that has already started."""
    s = pd.read_csv(RAW_ESPN / f"mbb_schedule_{season}.csv", low_memory=False, usecols=["date", "game_date", "home_id", "away_id"])
    s = s[pd.to_datetime(s["date"], utc=True, errors="coerce") <= now]
    return pd.concat([s[["home_id", "game_date"]].set_axis(["team_id", "d"], axis=1),
                      s[["away_id", "game_date"]].set_axis(["team_id", "d"], axis=1)])


def games(out: pd.DataFrame, season: int) -> pd.DataFrame:
    """Upcoming priced games with such a star, one row per fade: opp = the side to follow, spread = its line."""
    cur, _ = read_live()
    if cur is None or not len(cur):
        return pd.DataFrame()
    now = pd.Timestamp.now(tz="UTC")
    st = cur[cur.missed_last.astype(str).eq("True") & (cur.share >= FADE_SHARE)]
    if not len(st):
        return pd.DataFrame()
    # Skip a team that has played since the last box score we have: he may already be back. It's checked again next pass.
    last = box_behind(season, now).groupby("team_id").d.max()
    st = st[np.array([str(last.get(t, "")) <= str(d) for t, d in zip(st.team_id, st.last_game_date)])].set_index("team_id")
    g = out.dropna(subset=["market_margin"])
    g = g[pd.to_datetime(g.start_utc, utc=True) > now].sort_values("start_utc")
    rows, seen = [], set()
    # side: +1 = follow the home team (the away side's star is out), -1 = follow the away team
    for r in g.itertuples():
        for tid, team, opp, side in ((r.home_id, r.home, r.away, -1), (r.away_id, r.away, r.home, 1)):
            if tid in st.index and tid not in seen:
                seen.add(tid)                                  # only the team's next game
                s = st.loc[tid]
                opp_margin = r.market_margin if side > 0 else -r.market_margin      # the market's margin for the opponent
                rows.append({"game_id": r.game_id, "team_id": int(tid), "team": team, "opp": opp, "star": s["name"],
                             "share": s.share, "spread": -opp_margin,
                             "side": side, "start_utc": r.start_utc, "start_et": r.start_et, "neutral": r.neutral,
                             "home_id": r.home_id, "away_id": r.away_id})
    return pd.DataFrame(rows)


def notify(out: pd.DataFrame, season: int) -> str:
    from cbb.predict.plays import _spread, ntfy, ny_teams
    g = games(out, season)
    f = LIVE / "watch_alerted.csv"
    done = pd.read_csv(f) if f.exists() else pd.DataFrame(columns=COLS)
    sent, ny, new = set(zip(done.game_id, done.team_id)), ny_teams(), []
    for r in g.itertuples():
        if not os.environ.get("CBB_NTFY_TOPIC") or (r.game_id, r.team_id) in sent:
            continue
        title = f"Watch only: {r.opp} {_spread(r.spread)} vs {r.team}"
        body = (f"Not a play, just following along.\n{r.star} ({100 * r.share:.0f}% of {r.team}'s points) missed their last "
                f"game. Betting against teams in this spot went 55-30 over the last three seasons.\n"
                f"Tip {r.start_et} ET · DraftKings {r.opp} {_spread(r.spread)}\n"
                "A star who missed the last game sits again about 2 times in 3.")
        if r.home_id in ny or r.away_id in ny:
            body += "\nNY school: not at NY books."
        if ntfy(title, body, priority="low", tags="eyes"):
            new.append({"game_id": r.game_id, "team_id": r.team_id, "alerted_utc": pd.Timestamp.now(tz="UTC").isoformat(),
                        "start_utc": r.start_utc, "text": title})
    if new:
        pd.concat([done, pd.DataFrame(new)], ignore_index=True)[COLS].to_csv(f, index=False)
    return f"star watch: {len(g)} upcoming, {len(new)} notified"
