"""Play score (Dec 23, 2026; Kyle OK'd it live as information): how many points the line should move our way from here.

score = BASE + EDGE x edge + V2 x (v2's edge - v1's edge) + HOURS x ln(1 + hours to tip) + ABSENCES x known absences
        (absences in points from our side's view, + = helps us; from box scores: cbb.model.players 'expected')
Fitted on every moment the model liked an underdog by 2+ points at DraftKings, 2023-24 to Dec 16, 2026
(scripts/play_quality_rows.py, play_quality_eval.py; no hindsight). A typical rule play scores about 1.0.

It changes nothing about the rule or the stakes. What it does:
  - `add` puts score on candidates (plays.csv, plays.md, alerts, dashboard)
  - TOP GROUP: underdogs 4-5 points off that score TOP+ and were not already rule plays. Tested on seasons the score had not
    seen: 68-46, +1.04 line value, vs 163-166, +0.35 for the other 4-5s. The cut was picked on those games, so it needs a live test.
    Jan 1, 2027, two more seasons (2021-22, 2022-23; scripts/rule_five_seasons.py): 10-13, +0.16 vs 46-49, +0.32: not confirmed.
  - `refresh` writes data/live/play_scores.csv (every upcoming underdog 4+ off), appends data/live/score_log.csv (first time each
    game was 4-5 off, first time in the top group, first time a rule play) and sends one silent push per top-group game.
    Pushes are remembered in data/live/score_alerted.csv, not plays_alerted.csv (dashboard/remind.py reads that one).
Graded by cbb.evaluate.paper.score_report from SCORE_START.
"""
from __future__ import annotations

import os

import numpy as np
import pandas as pd

from cbb.paths import LIVE

BASE, EDGE, V2, HOURS, ABSENCES = -0.557, 0.158, 0.154, 0.304, 0.152
FLOOR, TOP, TYPICAL = 4.0, 0.9, 1.0
LOG_COLS = ["run_utc", "kind", "game_id", "date", "start_utc", "team_id", "team", "opp", "spread", "edge", "v2x", "hours_to_tip", "absences",
            "score", "ny_school"]


def value(edge, v2x, hours, absences=0.0):
    return BASE + EDGE * edge + V2 * v2x + HOURS * np.log1p(np.maximum(hours, 0)) + ABSENCES * absences


def _v2_minus_v1() -> pd.DataFrame:
    """v2 - v1 home margin per game, both fitted on the same games (the last pass's shadow file has both)."""
    files = sorted((LIVE / "predictions_v2").glob("20*.csv"))
    if not files:
        return pd.DataFrame(columns=["home_id", "d"])
    x = pd.read_csv(files[-1], usecols=["game_id", "home_id", "pred_margin", "v1_pred_margin"]).drop_duplicates("game_id").set_index("game_id")
    return pd.DataFrame({"home_id": x.home_id, "d": x.pred_margin - x.v1_pred_margin})


def _absences() -> pd.DataFrame:
    """Known absences as a home-margin adjustment per game (cbb.model.players.refresh writes it each pass)."""
    f = LIVE / "player_adj.csv"
    return pd.read_csv(f).drop_duplicates("game_id").set_index("game_id") if f.exists() else pd.DataFrame(columns=["home_id", "adj_home"])


def add(g: pd.DataFrame) -> pd.DataFrame:
    """v2x, absences, score and top_group on a plays.candidates frame. Score is blank without v2's number; never raises."""
    g = g.copy()
    g["v2x"], g["absences"], g["score"], g["top_group"] = np.nan, 0.0, np.nan, False
    try:
        for col, src, name in (("v2x", _v2_minus_v1(), "d"), ("absences", _absences(), "adj_home")):
            v, home = g.game_id.map(src[name]), g.game_id.map(src.home_id)
            v = v.where(home == g.home_id, -v) * g.side              # a neutral-site home/away swap flips the sign
            g[col] = v if col == "v2x" else v.fillna(0.0)
        g["score"] = np.where(g.dog, value(g.edge, g.v2x, g.hours_to_tip, g.absences), np.nan)
        was_play = g.flagged_utc.notna() if "flagged_utc" in g else False
        g["top_group"] = g.dog & (g.min_games >= 4) & (g.edge >= FLOOR) & (g.edge < 5.0) & (g.score >= TOP) & ~was_play
    except Exception as e:  # noqa: BLE001  information only: never block a play
        print(f"play score skipped: {type(e).__name__}: {e}")
    return g


def note(r) -> str:
    """One line for alerts: 'Play score 1.4 (a typical play is 1.0)'."""
    s = getattr(r, "score", np.nan)
    if pd.isna(s):
        return ""
    top = " Top group of the 4-5 point plays: being tracked, not a rule play." if getattr(r, "top_group", False) else ""
    return f"Play score {s:.1f} (a typical play is {TYPICAL:.1f}).{top}"


def upcoming(out: pd.DataFrame, season: int, today) -> pd.DataFrame:
    """Every upcoming underdog the model likes by FLOOR+ at DraftKings, both teams 4+ games in, with its score."""
    from cbb.predict.plays import candidates, first_flagged
    g = add(first_flagged(candidates(out, season, today, floor=FLOOR)))
    return g[g.dog & (g.min_games >= 4)].sort_values("start_utc")


def section(g: pd.DataFrame) -> list[str]:
    """plays.md: the top group now."""
    from cbb.predict.plays import _spread
    t = g[g.top_group]
    lines = ["## Top group, 4-5 points off (tracked, not rule plays)", "",
             f"Underdogs 4-5 pts off DraftKings with a play score of {TOP:g}+: both model versions like them, they're found early, and "
             "nobody important is known to be missing. The score is how many points the line should move our way (a typical rule play: 1.0). On "
             "seasons it hadn't seen: 68-46, +1.0 line value, vs 163-166 for the other 4-5s. On two more, checked Jan 1: 10-13, no better "
             "than the rest. Being tested live.", ""]
    if not len(t):
        return lines + ["_None right now._", ""]
    lines += ["| Tip (ET) | Team | DraftKings now | Model edge | v2 edge | Score |", "| --- | --- | --- | --- | --- | --- |"]
    for r in t.itertuples():
        site = " (neutral)" if r.neutral else (" (home)" if r.side > 0 else " (away)")
        ny = " **NY school: not bettable in NY**" if r.ny_school else ""
        lines.append(f"| {r.start_et} | **{r.team}**{site} vs {r.opp}{ny} | {_spread(r.spread)} | {r.edge:.1f} | {r.edge + r.v2x:.1f} | {r.score:.1f} |")
    return lines + [""]


def _log(g: pd.DataFrame, now: pd.Timestamp) -> int:
    """First time each game was 4-5 off ('first'), in the top group ('top') and a rule play ('rule')."""
    f = LIVE / "score_log.csv"
    old = pd.read_csv(f) if f.exists() else pd.DataFrame(columns=LOG_COLS)
    seen = set(zip(old.game_id, old.kind))
    g = g[g.score.notna()].copy()
    g["team_id"], g["run_utc"] = np.where(g.side > 0, g.home_id, g.away_id), now.strftime("%Y-%m-%dT%H:%M:%SZ")
    new = []
    for kind, k in (("first", (g.edge < 5.0) & g.flagged_utc.isna()), ("top", g.top_group), ("rule", g.edge >= 5.0)):
        x = g[k & ~g.game_id.map(lambda i, kind=kind: (i, kind) in seen).astype(bool)]
        new.append(x.assign(kind=kind)[LOG_COLS])
    new = pd.concat(new)
    if len(new):
        new.to_csv(f, mode="a", header=not f.exists(), index=False, float_format="%.3f")
    return len(new)


def notify(g: pd.DataFrame, now: pd.Timestamp) -> int:
    """One silent push per top-group game. Skipped if a play or 'check other books' alert already carried the score."""
    from cbb.predict.plays import _alerted, _spread, ntfy, player_note
    if not os.environ.get("CBB_NTFY_TOPIC"):
        return 0
    f = LIVE / "score_alerted.csv"
    done = pd.read_csv(f) if f.exists() else pd.DataFrame(columns=["game_id", "alerted_utc", "start_utc", "text"])
    a = _alerted()
    told = set(done.game_id) | set(a[(a.kind == "play") | a.text.astype(str).str.contains("top group")].game_id)
    new = []
    for r in g[g.top_group & ~g.ny_school].itertuples():
        if r.game_id in told:
            continue
        site = "neutral" if r.neutral else ("home" if r.side > 0 else "away")
        title = f"Top 4-5 point play: {r.team} {_spread(r.spread)}"
        pn = player_note(r) if hasattr(r, "ours_out") else ""
        body = (f"Not a rule play: being tracked.\nvs {r.opp} ({site}) · tip {r.start_et} ET\n"
                f"Model edge {r.edge:.1f} at DraftKings {_spread(r.spread)} · v2 edge {r.edge + r.v2x:.1f}\n"
                f"Play score {r.score:.1f} (a typical rule play is {TYPICAL:.1f})" + (f"\n{pn}" if pn else ""))
        if ntfy(title, body, priority="low", tags="mag"):
            new.append({"game_id": r.game_id, "alerted_utc": now.isoformat(), "start_utc": r.start_utc, "text": title})
    if new:
        pd.concat([done, pd.DataFrame(new)], ignore_index=True).to_csv(f, index=False)
    return len(new)


def refresh(out: pd.DataFrame, season: int, today) -> str:
    from cbb.predict.plays import add_players
    now = pd.Timestamp.now(tz="UTC")
    g = add_players(upcoming(out, season, today))
    cols = ["game_id", "date", "start_utc", "team", "opp", "spread", "edge", "v2x", "hours_to_tip", "absences", "score", "top_group", "ny_school"]
    g[cols].to_csv(LIVE / "play_scores.csv", index=False, float_format="%.2f")
    n = _log(g, now)
    return f"play scores: {len(g)} underdogs 4+ off, {int(g.top_group.sum())} in the top group, {n} logged, {notify(g, now)} notified"
