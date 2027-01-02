"""Hot-shooting picks (Dec 29, 2026): bet against the luckier shooting team. Not a rule play. Watch only until Jan 1, 2027; since then (Kyle's yes)
on the dashboard's Today page with ONE notification a morning (`notify`), 1 unit if he bets them. What is logged and graded hasn't changed.

Pick = the UNLUCKY team, when the two teams' shooting luck (cbb.model.luck) is GAP+ points a game apart AND at least one plain sign agrees:
  model  v2 is V2_EDGE+ points off the line on the unlucky side
  out    known absences cost the lucky team OUT+ more points than the unlucky one (cbb.model.players, box scores)
  threes the lucky team's OWN hot threes are worth THREES+ points a game more than the unlucky team's
Study (scripts/luck_filter_*.py) vs the closing line, 2012-13 to 2025-26: with a sign 2499-1992 (55.6%), above 50% in all 14 seasons; without one 51.5%;
the same signs without a luck gap 51.3%. The signs were chosen partly on these seasons, so expect less. Stacking more filters did not carry over.
At the best NY line, 11 am on game day, 2021-22 to 2025-26 (scripts/other_bets_five_seasons.py, Jan 1, 2027): 1130-870 (56.5%), +7.9% (+-2.3).

Each game is logged once, on game day, the first pass after START_HOUR ET, at DraftKings' line then (and the best NY line), which is how it was tested.
  data/live/luck_log.csv    append-only: every game with a GAP+ luck gap, signs or not
  data/live/luck_today.csv  today's not-yet-started ones with a sign, for grades.md and the notification
  data/live/luck_alerted.csv  the one notification sent per day
How far down to take one: half a point worse than the morning's best NY number (SLACK). Same five seasons at a worse number, -110: half a point
+4.1%, a full point 0.0% (54.6 / 52.4%), before allowing for the signs having been picked on some of them.
Graded by cbb.evaluate.paper.luck_report from LUCK_START.
"""
from __future__ import annotations

import os

import numpy as np
import pandas as pd

from cbb.model.luck import league_rates, team_luck
from cbb.paths import LIVE

GAP, V2_EDGE, OUT, THREES, START_HOUR = 4.0, 3.0, 0.5, 6.0, 9
SLACK = 0.5          # points worse than the morning number that are still worth taking (the dashboard uses the same)
GRADES_URL = "https://github.com/kjgruber47/cbb-model/blob/main/data/live/grades.md"
LOG = ["run_utc", "game_id", "date", "start_utc", "team_id", "team", "opp", "neutral", "side", "spread", "gap", "sign_model", "sign_out", "sign_threes", "signs",
       "v2_edge", "absences", "threes", "min_games", "ny_school", "ny_book", "ny_spread", "ny_price"]


def picks(out: pd.DataFrame, luck: pd.DataFrame, today) -> pd.DataFrame:
    """Today's not-yet-started games with a line and a GAP+ luck gap, from the unlucky team's side."""
    from cbb.predict.plays import best_lines, ny_teams
    from cbb.predict.score import _absences
    now = pd.Timestamp.now(tz="UTC")
    g = out.dropna(subset=["market_margin"]).copy()
    g = g[(g.date.astype(str).str[:10] == str(today)) & (pd.to_datetime(g.start_utc, utc=True) > now)]
    h, a = luck.reindex(g.home_id), luck.reindex(g.away_id)
    diff = pd.Series(h.luck.to_numpy() - a.luck.to_numpy(), index=g.index)
    g["side"], g["gap"] = -np.sign(diff), diff.abs()                         # +1 = the home team is the unlucky one
    g["threes"] = -g.side * (h.own_t.to_numpy() - a.own_t.to_numpy())
    g["min_games"] = np.minimum(h.n.to_numpy(), a.n.to_numpy())
    g = g[g.gap >= GAP].copy()
    files = sorted((LIVE / "predictions_v2").glob("20*.csv"))
    v2 = pd.read_csv(files[-1], usecols=["game_id", "home_id", "pred_margin"]).drop_duplicates("game_id").set_index("game_id") if files else pd.DataFrame(columns=["home_id", "pred_margin"])
    ab = _absences()
    for col, src, name in (("v2", v2, "pred_margin"), ("absences", ab, "adj_home")):
        x, home = g.game_id.map(src[name]).astype(float), g.game_id.map(src.home_id)
        g[col] = x.where(home == g.home_id, -x)                              # a neutral-site home/away swap flips the sign
    g["v2_edge"], g["absences"] = g.side * (g.v2 - g.market_margin), g.side * g.absences
    g["spread"] = -g.side * g.market_margin                                  # + = the unlucky team is getting points
    g["edge"] = g.v2_edge
    g["sign_model"], g["sign_out"], g["sign_threes"] = g.v2_edge >= V2_EDGE, g.absences >= OUT, g.threes >= THREES
    g["signs"] = g[["sign_model", "sign_out", "sign_threes"]].sum(axis=1)
    home = g.side > 0
    g["team_id"], g["team"], g["opp"] = np.where(home, g.home_id, g.away_id), np.where(home, g.home, g.away), np.where(home, g.away, g.home)
    ny = ny_teams()
    g["ny_school"] = g.home_id.isin(ny) | g.away_id.isin(ny)
    return best_lines(g).sort_values("start_utc")


def why(r) -> str:
    """Plain reasons, e.g. 'v2 is 3.4 pts off the line, recent absences hurt the opponent more (0.8 pts)'. Absences = who missed the last games (box
    scores), not the league's report for this one."""
    w = []
    if r.sign_model:
        w.append(f"v2 is {r.v2_edge:.1f} pts off the line")
    if r.sign_out:
        w.append(f"recent absences hurt the opponent more ({r.absences:.1f} pts)")
    if r.sign_threes:
        w.append(f"opponent's own threes are very hot ({r.threes:.1f} pts a game)")
    return ", ".join(w)


def refresh(out: pd.DataFrame, train: pd.DataFrame, prev: pd.DataFrame, today) -> str:
    now = pd.Timestamp.now(tz="UTC")
    today_f, log_f = LIVE / "luck_today.csv", LIVE / "luck_log.csv"
    if now.tz_convert("America/New_York").hour < START_HOUR or str(now.tz_convert("America/New_York").date()) != str(today):
        today_f.unlink(missing_ok=True)
        return f"luck watch: waiting for {START_HOUR} am ET"
    g = picks(out, team_luck(train, league_rates(prev)), today)
    g["run_utc"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    old = set(pd.read_csv(log_f, usecols=["game_id"]).game_id) if log_f.exists() else set()
    new = g[~g.game_id.isin(old)]
    if len(new):
        new[LOG].to_csv(log_f, mode="a", header=not log_f.exists(), index=False, float_format="%.3f")
    # Today's list = what was logged (its line and signs then), games not started yet.
    lg = pd.read_csv(log_f) if log_f.exists() else pd.DataFrame(columns=LOG)
    up = lg[(lg.date.astype(str).str[:10] == str(today)) & (lg.signs >= 1) & (lg.ny_school.astype(str) != "True") & (pd.to_datetime(lg.start_utc, utc=True) > now)]
    up.to_csv(today_f, index=False)
    return f"luck watch: {len(g)} games with a {GAP:g}+ luck gap still to come, {int((g.signs >= 1).sum())} with a sign, {len(new)} new in the log"


def notify(today, seasons: list[int]) -> str:
    """One notification a day with that morning's picks, from the first full pass that has any. Later additions only show on the Today page."""
    from cbb.predict.plays import _line, _spread, ntfy
    f, done_f = LIVE / "luck_today.csv", LIVE / "luck_alerted.csv"
    up = pd.read_csv(f) if f.exists() else pd.DataFrame()
    done = pd.read_csv(done_f) if done_f.exists() else pd.DataFrame(columns=["date", "alerted_utc", "n", "text"])
    if not len(up) or str(today) in set(done.date.astype(str)) or not os.environ.get("CBB_NTFY_TOPIC"):
        return "hot-shooting picks: nothing to send"
    up = up.assign(t=pd.to_datetime(up.start_utc, utc=True)).sort_values("t")
    lines = []
    for r in up.itertuples():
        num = _line(r.ny_book, r.ny_spread, r.ny_price) if not pd.isna(r.ny_spread) else f"DraftKings {_spread(r.spread)}"
        where = f"vs {r.opp} (neutral)" if str(r.neutral) == "True" else f"{'vs' if r.side > 0 else 'at'} {r.opp}"
        lines.append(f"{r.team} {where}: {num}, {r.t.tz_convert('America/New_York').strftime('%-I:%M %p')}")
    body = "\n".join(lines) + f"\n\n1 unit each if you bet them, and nothing more than {'half a point' if SLACK == .5 else f'{SLACK:g} points'} worse than shown. Not rule plays: still being tested."
    try:  # the live record, for honesty; never hold up the message over it
        from cbb.evaluate.paper import luck_bets
        b = luck_bets(seasons)
        b = b[b.signs >= 1]
        body += f" Live so far: {int((b.ny_won > 0).sum())}-{int((b.ny_won < 0).sum())} ({b.ret.sum():+.1f} units)."
    except Exception as e:  # noqa: BLE001
        print(f"hot-shooting record left out: {type(e).__name__}: {e}")
    title = f"{len(up)} hot-shooting pick{'s' if len(up) > 1 else ''} today"
    if not ntfy(title, body, priority="default", tags="fire", click=GRADES_URL):
        return "hot-shooting picks: send failed, trying again next pass"
    row = pd.DataFrame([{"date": str(today), "alerted_utc": pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%dT%H:%M:%SZ"), "n": len(up), "text": title}])
    pd.concat([done, row], ignore_index=True).to_csv(done_f, index=False)
    return f"hot-shooting picks: {len(up)} sent"
