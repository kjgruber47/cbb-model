"""Grade the live paper-trading record against DraftKings and final scores.

For every completed D-I game the model priced before tip-off:
  - the model's number: the last logged prediction before the start time
    (and, for the opener test, the first one logged),
  - DraftKings' opening and closing numbers (pregame only; ESPN's in-game
    "Live Odds" entries are dropped; "Draft Kings" and "DraftKings" are the same book),
  - the final score.

Reports, for spreads and totals:
  - mean absolute error of model, opener and closer against results,
  - against-the-spread record vs the close and vs the open, by size of disagreement
    (pushes excluded; break-even at -110 is 52.4%),
  - line movement: how often the line moved toward the model between open and close.

Usage:
    python -m cbb.evaluate.paper                    # everything logged so far
    python -m cbb.evaluate.paper --since 2026-11-03
    python -m cbb.evaluate.paper --write            # also save data/live/grades.md
"""
from __future__ import annotations

import argparse
import sys

import numpy as np
import pandas as pd

from cbb.fetch.dk import even_scale
from cbb.paths import LIVE, RAW_ESPN

BUCKETS = [(0, 2), (2, 4), (4, 6), (6, 99)]


# ORIENTATION. At neutral sites ESPN sometimes swaps which team it calls "home" partway
# through, and not everywhere at once: the odds feed's current line can flip hours before the
# team names do, and the 'open' phase keeps the original orientation after a swap. Everything
# here is turned into the orientation of the final schedule file (canonical home team) before
# any comparison. Bracket placeholders ("TBD", ids -1/-2) are dropped: they are not bets.


def _season_of(date: pd.Series) -> pd.Series:
    d = pd.to_datetime(date)
    return d.dt.year + (d.dt.month >= 8).astype(int)


def canonical(seasons) -> pd.DataFrame:
    """Final home/away team ids and names per game, from the ESPN schedule files."""
    frames = []
    for s in sorted(set(int(x) for x in seasons)):
        f = RAW_ESPN / f"mbb_schedule_{s}.csv"
        if f.exists():
            frames.append(pd.read_csv(f, low_memory=False, usecols=[
                "game_id", "home_id", "away_id", "home_location", "away_location"]))
    c = pd.concat(frames).drop_duplicates("game_id", keep="last")
    return c.rename(columns={"home_id": "c_home", "away_id": "c_away",
                             "home_location": "c_home_name", "away_location": "c_away_name"})


def _dk_rows() -> pd.DataFrame:
    """DraftKings pregame-feed rows (both spellings, no in-game 'Live Odds'), with canonical ids."""
    from cbb.fetch.dk import dk_only, orient
    o = dk_only(pd.concat([pd.read_csv(f) for f in sorted((LIVE / "odds").glob("*.csv"))], ignore_index=True))
    c = canonical(_season_of(o.game_date).unique())
    c = c[(c.c_home > 0) & (c.c_away > 0)]
    ref = c[["game_id", "c_home", "c_away"]].rename(columns={"c_home": "ref_home", "c_away": "ref_away"})
    return orient(o, ref)


def dk_lines() -> pd.DataFrame:
    """Pregame DraftKings open and close per game, as canonical home margins."""
    o = _dk_rows()
    # Close: ESPN's 'close' phase as of tip-off (the feed keeps updating during the game);
    # failing that, the last 'current' seen before tip-off.
    grace = pd.Timedelta(minutes=10)
    close = o[(o.phase == "close") & (o.snap <= o.start + grace)].groupby("game_id")[["margin", "total"]].last()
    pre = o[(o.phase == "current") & (o.snap < o.start)].groupby("game_id")[["margin", "total"]].last()
    close = close.combine_first(pre)
    # Open: its first recording only (later copies can carry a pre-swap orientation).
    opn = o[o.phase == "open"].groupby("game_id")[["margin", "total"]].first()
    out = close.add_prefix("close_").join(opn.add_prefix("open_"), how="outer")
    out["start"] = o.groupby("game_id").start.first()
    return out.reset_index()


PRED_DIR = LIVE / "predictions"
V2_START = "2026-12-17"   # shadow model v2 logging began (params_v2.json)
T30_START = "2026-12-19"  # 30-day tempo totals: first full day logged (params_t30.json)
STAR_START = "2026-12-23"  # star-out fade watch: tracked from here (found Dec 22 on 2014-26)
SCORE_START = "2026-12-24"   # play score live test (cbb.predict.score); fitted on games through Dec 16
LUCK_START = "2026-12-29"    # fade the luckier shooting team (cbb.predict.luck): logged from this day


def model_numbers(pred_dir=None) -> pd.DataFrame:
    """Pregame model numbers per game from the append-only log, with the DraftKings line the
    run compared against, both as canonical home margins. Rows whose teams or line orientation
    cannot be resolved (bracket placeholders, unknown names) are dropped."""
    log = pd.concat([pd.read_csv(f) for f in sorted((pred_dir or PRED_DIR).glob("log_*.csv"))],
                    ignore_index=True)
    log["run"] = pd.to_datetime(log.run_utc, utc=True)
    log = log.merge(canonical(_season_of(log.date).unique()), on="game_id", how="inner")
    # The model's orientation: which team the log row called home.
    same = log.home == log.c_home_name
    swap = (log.home == log.c_away_name) & (log.away == log.c_home_name)
    log = log[(same & (log.away == log.c_away_name)) | swap].copy()
    swap = log.home == log.c_away_name
    log.loc[swap, "pred_margin"] = -log.loc[swap, "pred_margin"]
    # The line on offer at each run: the last cleaned DraftKings 'current' row at or before the
    # run (not the number the run logged, which could be mis-oriented during a swap).
    cur = _dk_rows()
    cur = cur[cur.phase == "current"][["game_id", "snap", "margin", "total"]].rename(
        columns={"margin": "market_margin", "total": "market_total"})
    log = log.drop(columns=["market_margin", "market_total"]).sort_values("run")
    log = pd.merge_asof(log, cur.sort_values("snap"), left_on="run", right_on="snap", by="game_id",
                        direction="backward")  # a line stands until the feed changes it
    return log.sort_values("run")[["game_id", "run", "date", "away", "home", "neutral",
                                   "pred_margin", "pred_total", "market_margin", "market_total"]]


def results(seasons: list[int]) -> pd.DataFrame:
    frames = []
    for s in seasons:
        f = RAW_ESPN / f"mbb_schedule_{s}.csv"
        if f.exists():
            d = pd.read_csv(f, low_memory=False, usecols=["game_id", "status_type_completed",
                                                          "home_score", "away_score"])
            frames.append(d[d.status_type_completed == True])  # noqa: E712
    r = pd.concat(frames).drop_duplicates("game_id")
    r["actual_margin"] = r.home_score - r.away_score
    r["actual_total"] = r.home_score + r.away_score
    return r[["game_id", "actual_margin", "actual_total"]]


def write_results(seasons: list[int]) -> None:
    """data/live/results.csv: every completed game this season with its final score, from ESPN's
    full schedule file (complete, unlike the live odds feed's STATUS_FINAL rows)."""
    frames = []
    for s in seasons:
        f = RAW_ESPN / f"mbb_schedule_{s}.csv"
        if f.exists():
            d = pd.read_csv(f, low_memory=False, usecols=[
                "game_id", "game_date", "status_type_completed", "home_id", "away_id",
                "home_location", "away_location", "home_score", "away_score"])
            frames.append(d[d.status_type_completed == True])  # noqa: E712
    r = pd.concat(frames).drop_duplicates("game_id").rename(columns={
        "game_date": "date", "home_location": "home", "away_location": "away"})
    r = r[["game_id", "date", "home_id", "away_id", "home", "away", "home_score", "away_score"]]
    r.sort_values(["date", "game_id"]).to_csv(LIVE / "results.csv", index=False)


def assemble(seasons: list[int], since: str | None = None) -> pd.DataFrame:
    lines = dk_lines()
    log = model_numbers().drop(columns=["market_margin", "market_total"]).merge(
        lines[["game_id", "start"]], on="game_id")
    pre = log[log.run < log.start]
    first = pre.groupby("game_id")[["pred_margin", "pred_total"]].first().add_suffix("_first")
    last = pre.groupby("game_id").last()
    g = last.join(first).reset_index().drop(columns=["start"])
    g = g.merge(lines, on="game_id").merge(results(seasons), on="game_id")
    if since:
        g = g[g.date >= since]
    return g


def ats(pred, line, actual):
    """+1 win, -1 loss, 0 push, NaN when the model agrees with the line or data is missing."""
    side = np.sign(pred - line)
    res = np.sign(actual - line)
    out = side * res
    out[(side == 0) | np.isnan(side) | np.isnan(res)] = np.nan
    return out


def record(w: pd.Series) -> str:
    w = w.dropna()
    wins, losses = (w == 1).sum(), (w == -1).sum()
    n = wins + losses
    pct = f"{100 * wins / n:.1f}%" if n else "-"
    return f"{wins}-{losses} ({pct})"


def report(g: pd.DataFrame) -> str:
    out = [f"Games graded: {len(g)} ({g.date.min()} to {g.date.max()})", ""]
    for kind, pred, real in (("Spreads", "pred_margin", "actual_margin"),
                             ("Totals", "pred_total", "actual_total")):
        key = "margin" if kind == "Spreads" else "total"
        c, o = f"close_{key}", f"open_{key}"
        out += [f"## {kind}", ""]
        has = g.dropna(subset=[pred, c, real])
        out.append(f"Mean absolute error, {len(has)} games: model {(has[pred] - has[real]).abs().mean():.2f}, "
                   f"DraftKings close {(has[c] - has[real]).abs().mean():.2f}"
                   + (f", open {(has[o] - has[real]).abs().mean():.2f}" if has[o].notna().any() else ""))
        out.append(f"Model minus close, average: {(has[pred] - has[c]).mean():+.2f}")
        out += ["", "| Disagreement | vs close | vs open | Line moved toward model |",
                "| --- | --- | --- | --- |"]
        w_close = pd.Series(ats(g[pred].to_numpy(), g[c].to_numpy(), g[real].to_numpy()), index=g.index)
        first = f"{pred}_first"
        w_open = pd.Series(ats(g[first].to_numpy(), g[o].to_numpy(), g[real].to_numpy()), index=g.index)
        d_close = (g[pred] - g[c]).abs()
        d_open = (g[first] - g[o]).abs()
        move = np.sign(g[c] - g[o]) * np.sign(g[first] - g[o])  # +1 toward model, -1 away
        for lo, hi in BUCKETS + [(2, 99), (4, 99)]:
            label = f"{lo}+ pts" if hi == 99 else f"{lo}-{hi} pts"
            mc = (d_close >= lo) & (d_close < hi)
            mo = (d_open >= lo) & (d_open < hi)
            mv = move[mo].dropna()
            toward = f"{(mv == 1).sum()} of {(mv != 0).sum()} that moved" if len(mv) else "-"
            out.append(f"| {label} | {record(w_close[mc])} | {record(w_open[mo])} | {toward} |")
        out.append("")
    return "\n".join(out)


# Candidate rule, fixed Dec 11, 2026 after looking at Nov 6 - Dec 10 games (clean data):
# bet the spread the first time the model is RULE_PTS+ off DraftKings' line on offer, the
# model's side is the underdog, and both teams have played RULE_MIN_GAMES+ games; bet at that
# line. Only games from FORWARD_START on test it honestly.
#   - Edge size: line value rises ~0.35 pts per point of disagreement, live and vs ESPN BET /
#     DraftKings openers 2024-26; 4-5 pt underdog flags were only about break-even.
#   - Games played: flags while a team has 0-3 games were weak live and in 2024-26.
#   - Underdog only: this season's evidence only. In 2020-26 favorite-side flags did as well,
#     so favorite-side RULE_PTS+ flags are tracked alongside.
FLAG_PTS = 4.0
RULE_PTS = 5.0
RULE_MIN_GAMES = 4
FORWARD_START = "2026-12-12"


def games_before(seasons: list[int]) -> pd.DataFrame:
    """Completed games per team as (team, date) rows, for counting games played before a date."""
    frames = []
    for s in seasons:
        f = RAW_ESPN / f"mbb_schedule_{s}.csv"
        if f.exists():
            d = pd.read_csv(f, low_memory=False, usecols=["game_date", "home_id", "away_id", "status_type_completed"])
            d = d[d.status_type_completed == True]  # noqa: E712
            frames += [d[["game_date", "home_id"]].set_axis(["date", "team"], axis=1),
                       d[["game_date", "away_id"]].set_axis(["date", "team"], axis=1)]
    return pd.concat(frames)


def flagged_bets(seasons: list[int], since: str | None = None, until: str | None = None,
                 pts: float = FLAG_PTS, pred_dir=None) -> pd.DataFrame:
    """Spread bets at the line on offer: the first pregame log row where the model is
    `pts`+ off DraftKings' then-current line. One bet per game."""
    from scipy.stats import norm
    lines = dk_lines()
    res = results(seasons)
    log = model_numbers(pred_dir).merge(lines[["game_id", "start", "close_margin"]], on="game_id")
    log = log[(log.run < log.start)].dropna(subset=["pred_margin", "market_margin"])
    if since:
        log = log[log.date >= since]
    if until:
        log = log[log.date < until]
    x = log[(log.pred_margin - log.market_margin).abs() >= pts]
    b = x.sort_values("run").groupby("game_id").first().reset_index().merge(res, on="game_id")
    b["side"] = np.sign(b.pred_margin - b.market_margin)          # +1 home, -1 away
    b["on_dog"] = (b.side * np.sign(b.market_margin)) < 0
    b["edge"] = (b.pred_margin - b.market_margin).abs()
    b["won"] = np.sign(b.actual_margin - b.market_margin) * b.side
    b["clv"] = b.side * (even_scale(b.close_margin) - even_scale(b.market_margin))   # + = close moved our way
    resid = (lines.merge(res, on="game_id").pipe(lambda d: d.actual_margin - d.close_margin)).dropna()
    sd = resid.std() if len(resid) > 200 else 11.5
    b["implied"] = norm.cdf(b.clv / sd)                           # win prob if the close is right
    # Fewest games either team had completed before the game date.
    ids = canonical(seasons)[["game_id", "c_home", "c_away"]]
    b = b.merge(ids, on="game_id", how="left")
    gp = games_before(seasons)
    def n(team, date):
        return int(((gp.team == team) & (gp.date < date)).sum())
    b["min_games"] = [min(n(h, d), n(a, d)) for h, a, d in zip(b.c_home, b.c_away, b.date)]
    # Sudden-move warning (Dec 18): biggest DraftKings step against our side in the 6 h before the flag.
    from cbb.fetch.dk import biggest_jump
    cur = _dk_rows()
    cur = cur[cur.phase == "current"][["game_id", "snap", "margin"]]
    b["jump"] = [biggest_jump(cur, gid, sd, run)[0] for gid, sd, run in zip(b.game_id, b.side, b.run)] if len(b) else []
    try:   # our side's star missed the team's previous game (cbb.model.stars; needs data/live/star_games.csv)
        from cbb.model.stars import read_live, star_out
        live = read_live()
        b["star_out"] = [bool(star_out(live, gid, ch if sd > 0 else ca))
                         for gid, sd, ch, ca in zip(b.game_id, b.side, b.c_home, b.c_away)] if len(b) else []
    except Exception as e:  # noqa: BLE001
        print(f"star column skipped: {type(e).__name__}: {e}")
    return b


def totals_bets(seasons: list[int], since: str | None = None, pts: float = 6.0, pred_dir=None) -> pd.DataFrame:
    """Totals bets at the number on offer: the first pregame log row where the model's total is
    `pts`+ off DraftKings' then-current total; over if the model is higher."""
    from scipy.stats import norm
    lines = dk_lines()
    res = results(seasons)
    log = model_numbers(pred_dir).merge(lines[["game_id", "start", "close_total"]], on="game_id")
    log = log[(log.run < log.start)].dropna(subset=["pred_total", "market_total"])
    if since:
        log = log[log.date >= since]
    x = log[(log.pred_total - log.market_total).abs() >= pts]
    b = x.sort_values("run").groupby("game_id").first().reset_index().merge(res, on="game_id")
    b["side"] = np.sign(b.pred_total - b.market_total)            # +1 over, -1 under
    b["won"] = np.sign(b.actual_total - b.market_total) * b.side
    b["clv"] = b.side * (b.close_total - b.market_total)
    resid = (lines.merge(res, on="game_id").pipe(lambda d: d.actual_total - d.close_total)).dropna()
    b["implied"] = norm.cdf(b.clv / (resid.std() if len(resid) > 200 else 16.5))
    return b


def every_game(seasons: list[int], v2_dir) -> list[str]:
    """Every finished game since V2_START, both models' last pregame numbers, paired: how far each
    sits from DraftKings' close and from the final score. Information only (no switch rule)."""
    lines = dk_lines()
    res = results(seasons)

    def last(pred_dir):
        m = model_numbers(pred_dir).merge(lines[["game_id", "start"]], on="game_id")
        m = m[(m.run < m.start) & (m.date >= V2_START)]
        return m.groupby("game_id")[["pred_margin", "pred_total"]].last()
    g = last(None).join(last(v2_dir), lsuffix="_1", rsuffix="_2", how="inner").reset_index()
    g = g.merge(lines[["game_id", "close_margin", "close_total"]], on="game_id").merge(res, on="game_id")

    def line(label, a, b):
        ok = a.notna() & b.notna()
        a, b = a[ok], b[ok]
        if len(a) < 2:
            return f"| {label} | {len(a)} | - | - | - |"
        d = a - b
        t = d.mean() / (d.std() / np.sqrt(len(d))) if d.std() > 0 else 0.0
        return f"| {label} | {len(a)} | {a.mean():.2f} | {b.mean():.2f} | {d.mean():+.2f} (t {t:.1f}) |"
    return ["", "Every finished game since v2 started, each model's last pregame number (same games). "
            "Lower is better; positive difference = v2 better; t of 2+ is a clear difference.", "",
            "| Average distance | Games | v1 | v2 | v1 minus v2 |", "| --- | --- | --- | --- | --- |",
            line("Spread: model to DraftKings close", (g.pred_margin_1 - g.close_margin).abs(), (g.pred_margin_2 - g.close_margin).abs()),
            line("Spread: model to final margin", (g.pred_margin_1 - g.actual_margin).abs(), (g.pred_margin_2 - g.actual_margin).abs()),
            line("Total: model to DraftKings close", (g.pred_total_1 - g.close_total).abs(), (g.pred_total_2 - g.close_total).abs()),
            line("Total: model to final total", (g.pred_total_1 - g.actual_total).abs(), (g.pred_total_2 - g.actual_total).abs())]


def shadow_report(seasons: list[int]) -> list[str]:
    """v1 (live) vs shadow v2 on the same games and the same DraftKings numbers, from V2_START."""
    from cbb.predict.plays import ny_teams
    v2_dir = LIVE / "predictions_v2"
    if not v2_dir.exists() or not any(v2_dir.glob("log_*.csv")):
        return []
    ny = ny_teams()

    def rule(b):
        if not len(b):
            return b
        return b[b.on_dog & (b.min_games >= RULE_MIN_GAMES) & ~(b.c_home.isin(ny) | b.c_away.isin(ny))]

    def row(label, x):
        if not len(x):
            return f"| {label} | 0 | - | - | - |"
        return (f"| {label} | {len(x)} | {record(x.won.replace(0, np.nan))} | {x.clv.mean():+.2f} | "
                f"{100 * x.implied.mean():.1f}% |")
    r1 = rule(flagged_bets(seasons, since=V2_START, pts=RULE_PTS))
    r2 = rule(flagged_bets(seasons, since=V2_START, pts=RULE_PTS, pred_dir=v2_dir))
    t1 = totals_bets(seasons, since=V2_START)
    t2 = totals_bets(seasons, since=V2_START, pred_dir=v2_dir)
    both = set(r1.game_id) & set(r2.game_id) if len(r1) and len(r2) else set()
    games = every_game(seasons, v2_dir)
    return ["", f"### Shadow model v2 vs live v1 (games from {V2_START}; v2 logged only, never alerted)", "",
            "v2 = half of each team's 3-point shooting luck removed + a back-to-back rest term; its totals "
            "come from a separate fit with faster-moving pace ratings (params_v2.json). Backtest 2020-26: "
            "extra error vs the close 0.176 -> 0.129 pts/game (spreads), 0.242 -> 0.156 (totals).", "",
            "| Bets | n | Record | Line moved our way (pts) | Fair win % if close is right |",
            "| --- | --- | --- | --- | --- |",
            row("Rule plays, v1 (live)", r1), row("Rule plays, v2 (shadow)", r2),
            row("  v2 only (v1 didn't flag)", r2[~r2.game_id.isin(both)] if len(r2) else r2),
            row("  v1 only (v2 didn't flag)", r1[~r1.game_id.isin(both)] if len(r1) else r1),
            row("Totals 6+ off DraftKings, v1", t1), row("Totals 6+ off DraftKings, v2", t2)] + games


def star_report(seasons: list[int]) -> list[str]:
    """Watch (not played): bet AGAINST a team whose star missed its previous game (cbb.model.stars),
    at DraftKings' opener and at the close. 2014-26: 27%+ stars 64.5% vs the open, 58.8% vs the close."""
    f = LIVE / "star_games.csv"
    if not f.exists():
        return []
    from cbb.model.stars import FADE_SHARE
    st = pd.read_csv(f)
    st = st[st.missed_prev.astype(bool)]
    can = canonical(seasons)[["game_id", "c_home", "c_away"]]
    g = (st.merge(can, on="game_id").merge(dk_lines(), on="game_id").merge(results(seasons), on="game_id")
         .dropna(subset=["actual_margin"]))
    g["sgn"] = np.where(g.team_id == g.c_home, 1, np.where(g.team_id == g.c_away, -1, 0))
    g = g[g.sgn != 0]
    g["date"] = pd.to_datetime(g.start, utc=True).dt.tz_convert("America/New_York").dt.strftime("%Y-%m-%d")

    def rec(x, line):
        x = x.dropna(subset=[line])
        r = -x.sgn * (x.actual_margin - x[line])          # + = the fade covered
        w, l = int((r > 0).sum()), int((r < 0).sum())
        return f"{w}-{l} ({100 * w / max(w + l, 1):.1f}%)" if w + l else "-"

    def row(lab, x):
        lv = (-x.sgn * (even_scale(x.close_margin) - even_scale(x.open_margin))).mean()
        return (f"| {lab} | {len(x)} | {rec(x, 'open_margin')} | {rec(x, 'close_margin')} | "
                f"{lv:+.2f} |" if len(x) else f"| {lab} | 0 | - | - | - |")
    big = g[g.share >= FADE_SHARE]
    return ["", "### Watch: fade the team whose star missed its last game (not played)", "",
            f"Star = top player by minutes, 28+ mpg, 18%+ of team points; bet against his team at DraftKings' "
            f"opener / close. 2014-26: {100 * FADE_SHARE:.0f}%+ stars 64.5% vs the open, 58.8% vs the close "
            "(all stars 54.7% / 52.5%). Tracked from " + STAR_START + "; earlier games are a look back.", "",
            "| Games | Fades | vs DK open | vs DK close | Close moved toward the fade |", "| --- | --- | --- | --- | --- |",
            row(f"From {STAR_START}, star {100 * FADE_SHARE:.0f}%+ of points", big[big.date >= STAR_START]),
            row(f"From {STAR_START}, all stars", g[g.date >= STAR_START]),
            row(f"Look back (before {STAR_START}), star {100 * FADE_SHARE:.0f}%+", big[big.date < STAR_START]),
            row(f"Look back (before {STAR_START}), all stars", g[g.date < STAR_START])]


def score_report(seasons: list[int]) -> list[str]:
    """Play score live test (cbb.predict.score): the top group of 4-5 pt underdogs vs the other 4-5s, and rule plays by score,
    each at DraftKings' line the first time it got there. No NY schools. From SCORE_START."""
    from cbb.predict.score import TOP
    head = ["", f"### Play score: which plays are best (games from {SCORE_START}; information only)", "",
            f"Top group = underdogs 4-5 pts off that score {TOP:g}+ (v1 and v2 agree, found early, nobody important missing). On seasons the "
            "score hadn't seen: top group 68-46 (+1.04 line value), other 4-5s 163-166 (+0.35). Checked Jan 1 on two more, 2021-22 and 2022-23: top group "
            "10-13 (+0.16), the rest 46-49 (+0.32), so not confirmed there. About 0.7 is needed to beat -110.", ""]
    f = LIVE / "score_log.csv"
    if not f.exists():
        return head + ["No finished games yet."]
    b = pd.read_csv(f)
    b = b[(b.date >= SCORE_START) & (b.ny_school.astype(str) != "True")]
    b = (b.merge(canonical(seasons)[["game_id", "c_home", "c_away"]], on="game_id").merge(dk_lines()[["game_id", "close_margin"]], on="game_id")
         .merge(results(seasons), on="game_id").dropna(subset=["actual_margin", "close_margin"]))
    b["sgn"] = np.where(b.team_id == b.c_home, 1, np.where(b.team_id == b.c_away, -1, 0))
    b = b[b.sgn != 0]
    if not len(b):
        return head + ["No finished games yet."]
    b["won"] = np.sign(b.sgn * b.actual_margin + b.spread)
    b["clv"] = b.sgn * even_scale(b.close_margin) + even_scale(b.spread)
    top = b[b.kind == "top"]
    rest = b[(b.kind == "first") & ~b.game_id.isin(top.game_id)]
    rule = b[b.kind == "rule"]

    def row(lab, x):
        return f"| {lab} | {len(x)} | {record(x.won.replace(0, np.nan))} | {x.clv.mean():+.2f} |" if len(x) else f"| {lab} | 0 | - | - |"
    return head + ["| Underdogs | n | Record | Line moved our way (pts) |", "| --- | --- | --- | --- |",
                   row("**Top group, 4-5 pts off**", top), row("Other 4-5 pts off", rest),
                   row("Rule plays scoring 1.2+", rule[rule.score >= 1.2]), row("Rule plays scoring 0.6-1.2", rule[(rule.score >= .6) & (rule.score < 1.2)]),
                   row("Rule plays scoring under 0.6", rule[rule.score < .6])]


def luck_bets(seasons: list[int]) -> pd.DataFrame:
    """Finished games from the hot-shooting log, graded at the number logged that morning: DraftKings (won, clv) and best NY line (ny_won, ret)."""
    f = LIVE / "luck_log.csv"
    b = pd.read_csv(f) if f.exists() else pd.DataFrame()
    if not len(b):
        return b
    b = b[(b.date.astype(str) >= LUCK_START) & (b.ny_school.astype(str) != "True")]
    b = (b.merge(canonical(seasons)[["game_id", "c_home", "c_away"]], on="game_id").merge(dk_lines()[["game_id", "close_margin"]], on="game_id")
         .merge(results(seasons), on="game_id").dropna(subset=["actual_margin", "close_margin"]))
    b["sgn"] = np.where(b.team_id == b.c_home, 1, np.where(b.team_id == b.c_away, -1, 0))
    b = b[b.sgn != 0].copy()
    b["won"] = np.sign(b.sgn * b.actual_margin + b.spread)
    b["clv"] = b.sgn * even_scale(b.close_margin) + even_scale(b.spread)
    sp, pr = b.ny_spread.fillna(b.spread), b.ny_price.fillna(-110.0)
    b["ny_won"] = np.sign(b.sgn * b.actual_margin + sp)
    b["ret"] = np.where(b.ny_won > 0, np.where(pr < 0, 100 / pr.abs(), pr / 100), np.where(b.ny_won < 0, -1.0, 0.0))
    return b


def luck_report(seasons: list[int]) -> list[str]:
    """Hot-shooting picks: bet against the luckier shooting team (cbb.predict.luck), at DraftKings' line and the best NY line when logged
    (first pass after 9 am ET on game day). No NY schools. From LUCK_START, plus today's games. Not part of the rule; on the dashboard's
    Today page with one morning notification since Jan 1, 2027 (Kyle bets them if he likes, 1 unit)."""
    from cbb.predict.luck import GAP, OUT, THREES, V2_EDGE, why
    from cbb.predict.plays import _line, _spread
    head = ["", f"### Hot-shooting picks: bet against teams on lucky shooting (games from {LUCK_START})", "",
            "Separate from the model's rule. Since Jan 1 they're on the Today page with one notification a morning; 1 unit each if you bet them, and no more than half a "
            "point worse than the morning number (a full point worse was only break-even over five seasons). Still a live test, graded here at the morning number.", "",
            f"Luck = points a game from threes and free throws above the shooters' usual rates, minus the same for opponents. When two teams are {GAP:g}+ points "
            f"apart, take the unlucky one if at least one sign agrees: **v2** is {V2_EDGE:g}+ points off the line on that side, the lucky team is **missing players** "
            f"({OUT:g}+ points more), or its **own threes** are very hot ({THREES:g}+ points a game). Against the closing line in 2013-26: 2499-1992 (55.6%) with a sign, "
            "51.5% without. At the best NY line on game-day mornings, 2021-22 to 2025-26: 1130-870 (56.5%), +7.9% a bet, ahead in all five seasons; DraftKings alone "
            "+5.1%. The signs were picked with some of those seasons in view, so expect less: about 54%. "
            "This season before tracking (Nov 12 - Dec 28, DraftKings' morning line): 136-109 with a sign, 230-215 without. Break-even is 52.4%. "
            "Judge it after about 150-200 graded picks: even the winning seasons had losing stretches of 9 to 18 units.", ""]
    ft = LIVE / "luck_today.csv"
    today = []
    if ft.exists():
        u = pd.read_csv(ft)
        if len(u):
            today = ["", "**Today's picks**", "", "| Tip (ET) | Unlucky team | DraftKings | Best NY line | Luck gap | Why |", "| --- | --- | --- | --- | --- | --- |"]
            tip = pd.to_datetime(u.start_utc, utc=True).dt.tz_convert("America/New_York").dt.strftime("%-I:%M %p")
            for t, r in zip(tip, u.itertuples()):
                site = " (neutral)" if str(r.neutral) == "True" else (" (home)" if r.side > 0 else " (away)")
                today.append(f"| {t} | {r.team}{site} vs {r.opp} | {_spread(r.spread)} | {_line(r.ny_book, r.ny_spread, r.ny_price)} | {r.gap:.1f} | {why(r)} |")
    b = luck_bets(seasons)
    if not len(b):
        return head + ["No finished games yet."] + today

    def row(lab, x):
        return (f"| {lab} | {len(x)} | {record(x.won.replace(0, np.nan))} | {record(x.ny_won.replace(0, np.nan))} | {100 * x.ret.mean():+.1f}% | {x.clv.mean():+.2f} |"
                if len(x) else f"| {lab} | 0 | - | - | - | - |")
    yes = lambda c: b[c].astype(str) == "True"
    return head + ["| Games | n | DraftKings line | Best NY line | Return at best NY line | Line moved our way (pts) |", "| --- | --- | --- | --- | --- | --- |",
                   row("**With a sign (the pick)**", b[b.signs >= 1]), row("v2 agrees", b[yes("sign_model")]), row("Lucky team missing players", b[yes("sign_out")]),
                   row("Lucky team's own threes very hot", b[yes("sign_threes")]), row("No sign (for comparison)", b[b.signs == 0])] + today


def t30_report(seasons: list[int]) -> list[str]:
    """Totals only: v1, v2 and the 30-day tempo version on the same games, from T30_START."""
    dirs = {"v1": None, "v2": LIVE / "predictions_v2", "30-day tempo": LIVE / "predictions_t30"}
    if not all(d is None or any(d.glob("log_*.csv")) for d in dirs.values()):
        return []
    lines, res = dk_lines(), results(seasons)
    last = {}
    for k, d in dirs.items():
        m = model_numbers(d).merge(lines[["game_id", "start"]], on="game_id")
        m = m[(m.run < m.start) & (m.date >= T30_START)]
        last[k] = m.groupby("game_id").pred_total.last()
    g = pd.DataFrame(last).dropna().reset_index()
    g = (g.merge(lines[["game_id", "close_total"]], on="game_id").merge(res, on="game_id")
         .dropna(subset=["close_total", "actual_total"]))
    head = ["", f"### 30-day tempo totals (games from {T30_START}; logged only, never alerted)", "",
            "v2's totals with faster-fading tempo: a game's weight halves every 30 days, last season counts as "
            "2.5 games (params_t30.json). Backtest 2020-26: extra totals error vs the close 0.156 -> 0.130 "
            "pts/game; no gain in November, most from January on. Spreads are not affected.", ""]
    if not len(g):
        return head + ["No finished games yet."]
    line_err = (g.close_total - g.actual_total).abs().mean()
    out = head + [f"Same {len(g)} finished games for all three, last pregame number. Lower is better.", "",
                  "| Totals | Distance to DraftKings close | Extra error vs the close | 6+ off DraftKings | Line moved our way (pts) |",
                  "| --- | --- | --- | --- | --- |"]
    for k, d in dirs.items():
        b = totals_bets(seasons, since=T30_START, pred_dir=d)
        rec = f"{record(b.won.replace(0, np.nan))} | {b.clv.mean():+.2f}" if len(b) else "0 | -"
        out.append(f"| {k} | {(g[k] - g.close_total).abs().mean():.2f} | "
                   f"{(g[k] - g.actual_total).abs().mean() - line_err:+.2f} | {rec} |")
    d = (g["v2"] - g.actual_total).abs() - (g["30-day tempo"] - g.actual_total).abs()
    t = d.mean() / (d.std() / np.sqrt(len(d))) if len(d) > 1 and d.std() > 0 else 0.0
    return out + ["", f"30-day tempo better than v2 by {d.mean():+.3f} pts/game (t {t:.1f}; 2+ is a clear difference)."]


def flagged_report(b4: pd.DataFrame, b5: pd.DataFrame, b45: pd.DataFrame | None = None) -> list[str]:
    def row(label, x):
        if not len(x):
            return f"| {label} | 0 | - | - | - |"
        return (f"| {label} | {len(x)} | {record(x.won.replace(0, np.nan))} | {x.clv.mean():+.2f} | "
                f"{100 * x.implied.mean():.1f}% |")
    from cbb.predict.plays import ny_teams, stake
    ny = ny_teams()
    seasoned = b5.min_games >= RULE_MIN_GAMES
    is_ny = b5.c_home.isin(ny) | b5.c_away.isin(ny)
    rule = b5[b5.on_dog & seasoned & ~is_ny]

    def units(label, x):
        if not len(x):
            return f"| {label} | 0 | - | - |"
        u = x.edge.map(stake)
        pay = np.where(x.won == 1, 0.909, np.where(x.won == -1, -1.0, 0.0))
        won, ev = float((u * pay).sum()), float((u * (x.implied * 1.909 - 1)).sum())
        return f"| {label} | {u.sum():g}u | {won:+.1f}u ({100 * won / u.sum():+.1f}%) | {ev:+.1f}u ({100 * ev / u.sum():+.1f}%) |"
    staking = ["", "Stakes: a flat 1 unit on every play, at the DraftKings line when flagged, at -110. (Until Dec 22 this table used "
               "1.5 units at 6-8 pts of edge and 2 at 8+.) Expected = what the closing line implies.", "",
               "| Units | Risked | Won | Expected if close is right |", "| --- | --- | --- | --- |",
               units("Rule plays", rule), units("Tracked favorites, same filters", b5[~b5.on_dog & seasoned & ~is_ny])]
    out = ["| Bets | n | Record | Line moved our way (pts) | Fair win % if close is right |",
           "| --- | --- | --- | --- | --- |",
           row(f"**Rule: underdog, {RULE_PTS:g}+ pts, both teams {RULE_MIN_GAMES}+ games, no NY schools**", rule),
           row("  of which: DraftKings jumped 2+ pts against our side in one step (6 h before the flag)",
               rule[rule.jump >= 2.0] if "jump" in rule else rule.iloc[:0]),
           row("  of which: biggest step against was 1-1.5 pts (ordinary movement)",
               rule[(rule.jump >= 1.0) & (rule.jump < 2.0)] if "jump" in rule else rule.iloc[:0]),
           row("  of which: no step against", rule[rule.jump < 1.0] if "jump" in rule else rule.iloc[:0]),
           row("  of which: our side's star missed its last game", rule[rule.star_out.astype(bool)] if "star_out" in rule else rule.iloc[:0]),
           row("Rule play involving a NY school (not bettable in NY)", b5[b5.on_dog & seasoned & is_ny]),
           row(f"Favorite, {RULE_PTS:g}+ pts, both teams {RULE_MIN_GAMES}+ games (tracked)", b5[~b5.on_dog & seasoned & ~is_ny]),
           row(f"Underdog, {RULE_PTS:g}+ pts, a team with under {RULE_MIN_GAMES} games", b5[b5.on_dog & ~seasoned]),
           row(f"All {FLAG_PTS:g}+ flags", b4),
           row(f"Underdog, {FLAG_PTS:g}+ pts (first candidate)", b4[b4.on_dog]),
           row(f"Favorite, {FLAG_PTS:g}+ pts", b4[~b4.on_dog])]
    if b45 is not None and len(b45):
        # Watch (Dec 12, not played): home underdogs first flagged at 4.5-5 pts did better than road
        # ones in 2020-26 and 2024-26 but not this season; small samples, so tracked, not bet.
        ny45 = b45.c_home.isin(ny) | b45.c_away.isin(ny)
        home_dog = b45.on_dog & (b45.side > 0) & ~b45.neutral.astype(bool)
        out.append(row("Watch: home underdog, 4.5-5 pts, both teams 4+ games (not played)",
                       b45[home_dog & (b45.edge < RULE_PTS) & (b45.min_games >= RULE_MIN_GAMES) & ~ny45]))
    for m, x in rule.groupby(rule.date.str[:7]):
        out.append(row(f"Rule, {m}", x))
    return out + staking


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--since", help="only games on or after this date (YYYY-MM-DD)")
    ap.add_argument("--seasons", default="2027", help="comma-separated season labels")
    ap.add_argument("--write", action="store_true", help="save data/live/grades.md")
    args = ap.parse_args(argv)
    seasons = [int(s) for s in args.seasons.split(",")]
    g = assemble(seasons, args.since)
    bets = ["## Spread bets at the line on offer when flagged", "",
            "The first time the model is N+ pts off DraftKings' then-current line, bet the model's side "
            "at that line. \"Line moved our way\" is closing-line value: the best early sign of a real "
            "edge, far less noisy than the record. This season lines drift ~0.35 pts toward underdogs "
            "on their own from first posting to close (none in 2020-26), so the favorite/underdog "
            "split matters. DraftKings posts nothing between -1.5 and +1.5, and few games end there, so a flip "
            "between the two counts as 1.5 points, not 3 (since Jan 2).", "",
            f"### Forward test (games from {FORWARD_START}; rule fixed Dec 11)", "",
            "Yardstick: the same rule over five past seasons (2021-22 to 2025-26), at the best NY line but seen only three times a day, went 112-106 "
            "(51.4%), line value +0.55, return -1.7%. It takes about +0.67 to pay the vig. Seeing lines within minutes was worth about 0.2 more this season.", ""]
    def both(since, until=None):
        return (flagged_bets(seasons, since=since, until=until),
                flagged_bets(seasons, since=since, until=until, pts=RULE_PTS),
                flagged_bets(seasons, since=since, until=until, pts=4.5))
    bets += flagged_report(*both(max(FORWARD_START, args.since or "")))
    bets += ["", f"### Nov 6 - Dec 11 (the games the rule was found on: in-sample)", ""]
    bets += flagged_report(*both(max("2026-11-06", args.since or ""), FORWARD_START)) + [""]
    try:
        bets += shadow_report(seasons)
    except Exception as e:  # noqa: BLE001  never let the shadow break the grades
        print(f"shadow report skipped: {type(e).__name__}: {e}")
    try:
        bets += star_report(seasons) + [""]
    except Exception as e:  # noqa: BLE001  never let the watch break the grades
        print(f"star report skipped: {type(e).__name__}: {e}")
    try:
        bets += score_report(seasons) + [""]
    except Exception as e:  # noqa: BLE001  never let the watch break the grades
        print(f"score report skipped: {type(e).__name__}: {e}")
    try:
        bets += luck_report(seasons) + [""]
    except Exception as e:  # noqa: BLE001  never let the watch break the grades
        print(f"luck report skipped: {type(e).__name__}: {e}")
    try:
        bets += t30_report(seasons) + [""]
    except Exception as e:  # noqa: BLE001  never let the shadow break the grades
        print(f"t30 report skipped: {type(e).__name__}: {e}")
    text = "\n".join(bets) + "\n" + report(g)
    print(text)
    if args.write:
        try:  # final scores for the dashboard's bet grading (the live odds feed misses ~1 in 5 finals)
            write_results(seasons)
        except Exception as e:  # noqa: BLE001
            print(f"results.csv skipped: {type(e).__name__}: {e}")
        (LIVE / "grades.md").write_text(
            "# Paper-trading grades (DraftKings)\n\n"
            "Before Nov 5, 2026 the live ratings ignored this season's games (bug), so Nov 1-5 games "
            "were priced on preseason ratings alone. Break-even at -110 is 52.4%.\n\n" + text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
