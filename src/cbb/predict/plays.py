"""Live play list for the candidate rule, plus alerts for new plays.

Rule (fixed Dec 11, 2026; see cbb.evaluate.paper RULE_*): the model is RULE_PTS+ off
DraftKings' current line, the model's side is the underdog, and both teams have played
RULE_MIN_GAMES+ games. Stake: 1 unit on every play (flat since Dec 22, 2026).

Writes every pass:
  data/live/plays.md   current plays (not yet tipped); near plays, where DraftKings is NEAR_PTS
                       to RULE_PTS off and another book may have the qualifying line; tracked
                       favorite-side plays; plays alerted earlier that no longer qualify
  data/live/plays.csv  the same plays as rows
Alerts: each new play is pushed once through ntfy (secret CBB_NTFY_TOPIC; optional
CBB_NTFY_SERVER, CBB_NTFY_TOKEN); data/live/plays_alerted.csv remembers what was sent.
Test with the "Test play alert" workflow or `python -m cbb.predict.plays --test-alert`. Games involving a New York school
(data/external/ny_teams.csv) can't be bet at NY-licensed books: listed, marked, not alerted.

Timing (Nov 6 - Dec 10): most plays appear 6 pm - midnight ET when next-day lines post,
~21 h before tip. Line value left if bet 0/1/3/6/12 h after the flag: +1.8/+1.5/+1.3/+1.1/+0.8.
"""
from __future__ import annotations

import math
import os

import numpy as np
import pandas as pd

from cbb.paths import EXTERNAL, LIVE

RULE_PTS = 5.0
RULE_MIN_GAMES = 4
NEAR_PTS = 4.5      # "check other books": DraftKings 4.5-5 off; another book may have the qualifying line
# (edge at least, units). Flat 1 unit since Dec 22, 2026 (how Kyle bets). Until then 1 at 5-6, 1.5 at 6-8, 2 at 8+; three
# seasons of corrected lines gave the tiers no real gain (+2.1% vs +1.8% flat, 140 plays; only 7 at 8+).
STAKES = [(5.0, 1.0)]


def stake(edge: float) -> float:
    for lo, units in STAKES:
        if edge >= lo:
            return units
    return 0.0


def ny_teams() -> set:
    f = EXTERNAL / "ny_teams.csv"
    return set(pd.read_csv(f).team_id) if f.exists() else set()


def games_played(season: int, today) -> dict:
    """Completed games per team before today (all opponents), from the schedule file."""
    from cbb.paths import RAW_ESPN
    s = pd.read_csv(RAW_ESPN / f"mbb_schedule_{season}.csv", low_memory=False,
                    usecols=["game_date", "home_id", "away_id", "status_type_completed"])
    s = s[(s.status_type_completed == True) & (s.game_date < str(today))]  # noqa: E712
    return pd.concat([s.home_id, s.away_id]).value_counts().to_dict()


def _spread(x: float) -> str:
    return "PK" if x == 0 else f"{x:+g}"


def candidates(out: pd.DataFrame, season: int, today, floor: float = NEAR_PTS) -> pd.DataFrame:
    """Every priced, not-yet-started game where the model is `floor`+ off the line (NEAR_PTS for the play list;
    cbb.predict.score looks from 4)."""
    now = pd.Timestamp.now(tz="UTC")
    g = out.dropna(subset=["pred_margin", "market_margin"]).copy()
    g = g[pd.to_datetime(g.start_utc, utc=True) > now]
    gp = games_played(season, today)
    ny = ny_teams()
    g["side"] = np.sign(g.pred_margin - g.market_margin)            # +1 home, -1 away
    g["edge"] = (g.pred_margin - g.market_margin).abs()
    g = g[(g.edge >= floor) & (g.market_margin != 0)]
    g["dog"] = (g.side * np.sign(g.market_margin)) < 0
    g["min_games"] = [min(gp.get(h, 0), gp.get(a, 0)) for h, a in zip(g.home_id, g.away_id)]
    g["ny_school"] = g.home_id.isin(ny) | g.away_id.isin(ny)
    g["team"] = np.where(g.side > 0, g.home, g.away)
    g["opp"] = np.where(g.side > 0, g.away, g.home)
    # Our team's spread (+ = getting points) and the model's margin for our team.
    g["spread"] = np.where(g.side > 0, -g.market_margin, g.market_margin)
    team_margin = g.side * g.pred_margin
    # Worst spread still worth betting: edge stays at RULE_PTS (rounded to a half point).
    g["take_down_to"] = [math.ceil((RULE_PTS - m) * 2) / 2 for m in team_margin]
    g["units"] = g.edge.map(stake)
    # Context: our team's spread at DraftKings' opener, and the move since (+ = we now get more
    # points than the opener: the line moved against the model), and hours to tip.
    g["open_spread"] = np.where(g.side > 0, -g.open_margin, g.open_margin) if "open_margin" in g else np.nan
    g["move"] = g.spread - g.open_spread
    g["hours_to_tip"] = (pd.to_datetime(g.start_utc, utc=True) - now).dt.total_seconds() / 3600
    # + = the other systems' average also sits on our side of DraftKings' line
    g["others"] = other_systems(g, season)
    g["others_vs_line"] = g.side * (g.others - g.market_margin)
    seasoned = g.min_games >= RULE_MIN_GAMES
    full = g.edge >= RULE_PTS
    g["rule"] = g.dog & seasoned & full
    g["near"] = g.dog & seasoned & ~full          # needs the line in take_down_to, at another book
    g["tracked_fav"] = ~g.dog & seasoned & full
    return g


def other_systems(g: pd.DataFrame, season: int) -> pd.Series:
    """ThePredictionTracker's average of ~30 public systems for each game, as a home margin in
    the game's own orientation (NaN where the file or a team name isn't matched)."""
    yy = season - 1 - 2000
    f = LIVE / "tracker" / f"ncaabb{yy:02d}.csv.gz"
    xw_f = EXTERNAL / "tracker_crosswalk.csv"
    if not f.exists() or not xw_f.exists() or not len(g):
        return pd.Series(np.nan, index=g.index)
    t = pd.read_csv(f, na_values=["."])
    if "lineavg" not in t:
        return pd.Series(np.nan, index=g.index)
    xw = dict(zip(*pd.read_csv(xw_f).T.values))
    t["date"] = pd.to_datetime(t.date, format="%m/%d/%Y", errors="coerce").dt.strftime("%Y-%m-%d")
    t["h"], t["a"] = t.home.map(xw), t.road.map(xw)
    t = t.dropna(subset=["h", "a", "lineavg"])
    same = {(d, int(h), int(a)): v for d, h, a, v in zip(t.date, t.h, t.a, t.lineavg)}
    out = []
    for d, h, a in zip(g.date, g.home_id, g.away_id):
        if (d, h, a) in same:
            out.append(same[(d, h, a)])
        elif (d, a, h) in same:
            out.append(-same[(d, a, h)])
        else:
            out.append(np.nan)
    return pd.Series(out, index=g.index)


def best_lines(g: pd.DataFrame) -> pd.DataFrame:
    """Best spread for our team at any NY book and at any offshore book, from The Odds API
    (data/live/books_latest.csv, written by cbb.fetch.odds_api; ignored if over 45 min old,
    i.e. not from this loop pass or the one before).
    Edge and units at the best NY line use the same model margin as the DraftKings edge.
    The rule itself still triggers on DraftKings only (fixed for the forward test)."""
    cols = ["ny_book", "ny_spread", "ny_price", "ny_edge", "ny_units", "off_book", "off_spread", "off_price"]
    g = g.copy()
    for c in cols:
        g[c] = pd.Series(None if c.endswith("book") else np.nan, index=g.index,
                         dtype=object if c.endswith("book") else float)
    f = LIVE / "books_latest.csv"
    if not f.exists() or not len(g):
        return g
    b = pd.read_csv(f, dtype={"game_id": str})
    if not len(b) or "home_spread" not in b:
        return g
    snap = pd.to_datetime(b.snapshot_utc, utc=True).max()
    if pd.Timestamp.now(tz="UTC") - snap > pd.Timedelta(minutes=45):
        return g
    b = b.dropna(subset=["home_spread"])
    by_game = {k: v for k, v in b.groupby("game_id")}
    for i, r in g.iterrows():
        x = by_game.get(str(r.game_id))
        if x is None:
            continue
        ours = pd.DataFrame({"book": x.book, "ny": x.ny.astype(str) == "True",
                             "spread": x.home_spread if r.side > 0 else -x.home_spread,
                             "price": x.home_spread_price if r.side > 0 else x.away_spread_price})
        ours["score"] = ours.spread + _cents(ours.price) / 20
        for flag, pre in ((True, "ny"), (False, "off")):
            y = ours[ours.ny == flag].sort_values(["score", "spread"], ascending=False)
            if len(y):
                g.at[i, f"{pre}_book"] = y.book.iloc[0]
                g.at[i, f"{pre}_spread"] = y.spread.iloc[0]
                g.at[i, f"{pre}_price"] = y.price.iloc[0]
        if not pd.isna(g.at[i, "ny_spread"]):
            g.at[i, "ny_edge"] = r.edge + g.at[i, "ny_spread"] - r.spread
            g.at[i, "ny_units"] = stake(g.at[i, "ny_edge"])
    return g


def _cents(price: pd.Series) -> pd.Series:
    """Price in cents vs -110 (-105 -> +5, -134 -> -24, +100 -> +10); missing = -110."""
    p = price.astype(float).fillna(-110.0)
    return np.where(p < 0, p + 110, p - 90)


# Best line rule, shared with Kyle's dashboard (Dec 16): adjusted = points + cents / 20, i.e. each
# half point = 10 cents. +27 at -110 (27.0) beats +27.5 at -134 (26.3). A flat scale for now;
# a half point is worth less on big spreads. Change both places together.
def _line(book, spread, price) -> str:
    if pd.isna(spread):
        return "-"
    p = "" if pd.isna(price) else f" ({int(price):+d})"
    return f"{book} {_spread(spread)}{p}"


# Other systems (Dec 12): when their average is on the other side of the line from the model,
# line value was about -0.4 (4-5 pts of edge) and ~0 (5+) in 2020-26 and 2024-26: rare (~4 plays
# a season). Shown as context, tracked forward; stakes unchanged.
# What the context means, from rule plays Nov 6 - Dec 11 (in-sample, ~80 plays; with edge size
# held fixed the movement effect is not yet significant, timing borderline): line value at the
# opener +2.5 pts vs +1.1 once the line had moved against the model; flagged 18+ h before tip
# +2.3 vs about +1.0 later. Context only: stakes don't change (a possible later step).
def context(r) -> str:
    bits = []
    if pd.isna(r.open_spread):
        bits.append("Opener not seen")
    elif abs(r.move) < 0.25:
        bits.append(f"At DraftKings' opener ({_spread(r.open_spread)}): strongest spot so far")
    elif r.move > 0:
        bits.append(f"Opened {_spread(r.open_spread)}, now {_spread(r.spread)}: moved {r.move:g} pts against the model "
                    "(weaker spot so far)")
    else:
        bits.append(f"Opened {_spread(r.open_spread)}, now {_spread(r.spread)}: moved {-r.move:g} pts toward the model already")
    if not pd.isna(r.others_vs_line):
        their = r.side * r.others          # their margin for our team
        if r.others_vs_line < 0:
            bits.append(f"Other systems' average ({_spread(round(-their * 2) / 2)}) is on the other side of the line: "
                        "a weak spot historically")
        else:
            bits.append(f"Other systems agree (their average {_spread(round(-their * 2) / 2)})")
    h = r.hours_to_tip
    when = f"{int(h)}h {int((h % 1) * 60):02d}m" if h < 48 else f"{h / 24:.1f} days"
    bits.append(f"Tip in {when}" + (" (late flag: weaker so far)" if h < 18 else ""))
    return ". ".join(bits)


def dk_current(out: pd.DataFrame) -> pd.DataFrame:
    """DraftKings 'current' rows of the last two months, oriented like `out` (its home/away ids)."""
    from cbb.fetch.dk import dk_only, orient
    files = sorted((LIVE / "odds").glob("*.csv"))[-2:]
    if not files or not len(out):
        return pd.DataFrame(columns=["game_id", "snap", "margin"])
    o = dk_only(pd.concat([pd.read_csv(f, low_memory=False) for f in files], ignore_index=True))
    o = o[(o.source == "core") & (o.phase == "current")] if "source" in o else o[o.phase == "current"]
    o["game_id"] = o.game_id.astype(int)
    ref = out[["game_id", "home_id", "away_id"]].rename(columns={"home_id": "ref_home", "away_id": "ref_away"})
    return orient(o, ref.assign(game_id=ref.game_id.astype(int)))[["game_id", "snap", "margin"]]


def add_jumps(g: pd.DataFrame, out: pd.DataFrame) -> pd.DataFrame:
    """News warning (Dec 18; narrowed Dec 19, see cbb.fetch.dk.news_warning): `jump` = biggest single
    DraftKings step against our side in the JUMP_HOURS before the flag (or now, if not flagged yet);
    `warn` = 'jump' (JUMP_PTS+ step), 'late' (play created by a move within LATE_HOURS of tip) or ''."""
    from cbb.fetch.dk import news_warning
    g = g.copy()
    g["jump"], g["jump_utc"], g["warn"] = 0.0, pd.NaT, ""
    if not len(g):
        return add_stars(g)
    try:
        cur = dk_current(out)
    except Exception as e:  # noqa: BLE001  context only: never block a play
        print(f"jump check skipped: {type(e).__name__}: {e}")
        return add_stars(g)
    now = pd.Timestamp.now(tz="UTC")
    starts = out.set_index("game_id").start_utc
    res = [news_warning(cur, int(r.game_id), r.side, r.flagged_utc if not pd.isna(r.flagged_utc) else now,
                        starts.get(r.game_id)) for r in g.itertuples()]
    g["warn"] = [w for w, _, _ in res]
    g["jump"] = [j for _, j, _ in res]
    g["jump_utc"] = pd.to_datetime([t for _, _, t in res], utc=True)
    return add_stars(g)


def add_stars(g: pd.DataFrame) -> pd.DataFrame:
    """star_out / star_share: our side's star if he missed the team's last game (cbb.model.stars).
    2014-26: the model overrates such teams by ~2 pts and they covered 47.5% vs the close."""
    g = g.copy()
    g["star_out"], g["star_share"] = "", np.nan
    try:
        from cbb.model.stars import read_live, star_out
        live = read_live()
        for i, r in g.iterrows():
            ours = r.home_id if r.side > 0 else r.away_id
            s = star_out(live, r.game_id, ours)
            if s:
                g.at[i, "star_out"], g.at[i, "star_share"] = s["name"], s["share"]
    except Exception as e:  # noqa: BLE001  context only: never block a play
        print(f"star check skipped: {type(e).__name__}: {e}")
    return g


def add_players(g: pd.DataFrame) -> pd.DataFrame:
    """The edge with each side's recently missing regulars in and out (data/live/player_edges.csv, written just
    before the play list by cbb.model.players.refresh). Display only: rule and stakes don't use it."""
    cols = ["ours_out", "edge_ours_in", "edge_ours_out", "ours_missed", "theirs_out", "edge_theirs_in", "edge_theirs_out",
            "theirs_missed", "report", "ours_rep", "theirs_rep", "edge_rep", "edge_rep_lo", "edge_rep_hi"]
    f = LIVE / "player_edges.csv"
    try:
        e = pd.read_csv(f).drop_duplicates("game_id").set_index("game_id")
        g = g.copy()
        same = g.game_id.map(e.team) == g.team            # the model still on the side the file was written for
        for c in cols:
            g[c] = g.game_id.map(e[c]).where(same) if c in e else np.nan
    except Exception as x:  # noqa: BLE001  context only: never block a play
        print(f"player edges not added: {type(x).__name__}: {x}")
        g = g.assign(**{c: np.nan for c in cols})
    for c in ("ours_out", "theirs_out", "report", "ours_rep", "theirs_rep"):
        g[c] = g[c].astype(object).where(g[c].notna(), "")
    return g


def player_note(r) -> str:
    """'Our side, out last game: BJ Davis (28 mpg, missed 1). Edge 5.3 if back, 2.6 if out.' per side with a missing regular."""
    from cbb.model.players import BACK
    notes = []
    if isinstance(getattr(r, "report", ""), str) and getattr(r, "report", ""):      # the league's own report is in: no guessing
        said = [f"{lab}: {t}" for lab, t in (("Our side", r.ours_rep), ("Opponent", r.theirs_rep)) if isinstance(t, str) and t]
        span = "" if pd.isna(r.edge_rep_lo) else f" ({r.edge_rep_lo:.1f} to {r.edge_rep_hi:.1f} depending on who plays)"
        return f"{r.report} injury report. {'. '.join(said)}. Edge {r.edge_rep:.1f} with that counted{span}."
    for who, back, sit, missed, label in (
            (getattr(r, "ours_out", ""), "edge_ours_in", "edge_ours_out", "ours_missed", "Our side"),
            (getattr(r, "theirs_out", ""), "edge_theirs_in", "edge_theirs_out", "theirs_missed", "Opponent")):
        if not isinstance(who, str) or not who:
            continue
        odds = ""
        if who.count("missed ") == 1:               # one player: how often he'd be expected back
            odds = f" Players in his spot return for the next game {BACK.get(int(getattr(r, missed)), 'about 1 in 11')} times."
        notes.append(f"{label}, out last game: {who}. Edge {getattr(r, back):.1f} if back, {getattr(r, sit):.1f} if out.{odds}")
    return "\n".join(notes)


def jump_note(r) -> str:
    """Warning lines when the play may rest on something the model can't see: a big or late
    DraftKings move (news), or our side's star having missed its last game."""
    notes = []
    w = getattr(r, "warn", "")
    if isinstance(w, str) and w:
        j = r.jump
        when = _et(r.jump_utc) if not pd.isna(r.jump_utc) else "recently"
        if w == "jump":
            notes.append(f"⚠ Sudden move: DraftKings jumped {j:g} pts against this side at once ({when} ET). Likely "
                         "news (injury, suspension) the model can't see: check before betting.")
        else:
            notes.append(f"⚠ Late move: this play appeared close to tip because DraftKings moved {j:g} against this "
                         f"side ({when} ET). Likely late news (lineups, injury): check before betting.")
    so = getattr(r, "star_out", "")
    if isinstance(so, str) and so:
        sh = getattr(r, "star_share", np.nan)
        share = f", {100 * sh:.0f}% of their points" if not pd.isna(sh) else ""
        notes.append(f"⚠ Star out last game: {so}{share}. The model can't see it; teams in this spot "
                     "have covered well below normal. Check whether he plays.")
    return "\n".join(notes)


def first_flagged(g: pd.DataFrame) -> pd.DataFrame:
    """When each candidate first reached RULE_PTS+ on the same side, from the paper log
    (rows in the same home/away orientation as now), and the DraftKings line then."""
    files = sorted((LIVE / "predictions").glob("log_*.csv"))[-2:]
    if not files or not len(g):
        return g.assign(flagged_utc=pd.NaT, flagged_spread=np.nan)
    log = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
    log = log.merge(g[["game_id", "home", "side"]].rename(columns={"home": "home_now"}), on="game_id")
    log = log[(log.home == log.home_now) & log.market_margin.notna()]
    log = log[log.side * (log.pred_margin - log.market_margin) >= RULE_PTS].sort_values("run_utc")
    f = log.groupby("game_id").first()
    g = g.copy()
    g["flagged_utc"] = pd.to_datetime(g.game_id.map(f.run_utc), utc=True)
    first_mm = g.game_id.map(f.market_margin)
    g["flagged_spread"] = np.where(g.side > 0, -first_mm, first_mm)
    return g


def _since(r) -> str:
    veto = "; others disagree" if (not pd.isna(r.others_vs_line) and r.others_vs_line < 0) else ""
    return _since_open(r) + veto


def _since_open(r) -> str:
    if pd.isna(r.open_spread):
        return "opener not seen"
    if abs(r.move) < 0.25:
        return f"at opener {_spread(r.open_spread)}"
    return f"opened {_spread(r.open_spread)}, {abs(r.move):g} " + ("against model" if r.move > 0 else "toward model")


def _et(ts) -> str:
    return "" if pd.isna(ts) else pd.Timestamp(ts).tz_convert("America/New_York").strftime("%a %-I:%M %p")


def write(out: pd.DataFrame, season: int, today) -> pd.DataFrame:
    from cbb.predict.score import add as add_score
    g = add_score(add_players(add_jumps(best_lines(first_flagged(candidates(out, season, today))), out)))
    now = pd.Timestamp.now(tz="UTC")
    cols = ["game_id", "date", "start_et", "team", "opp", "neutral", "spread", "take_down_to", "units",
            "edge", "pred_margin", "market_margin", "others", "min_games", "ny_school", "rule", "near", "tracked_fav",
            "flagged_utc", "flagged_spread", "odds_as_of",
            "ny_book", "ny_spread", "ny_price", "ny_edge", "ny_units", "off_book", "off_spread", "off_price",
            "jump", "jump_utc", "warn", "star_out", "star_share",
            "ours_out", "edge_ours_in", "edge_ours_out", "theirs_out", "edge_theirs_in", "edge_theirs_out", "report", "ours_rep", "theirs_rep", "edge_rep", "score", "top_group"]
    g = g.sort_values("start_utc")
    g[cols].to_csv(LIVE / "plays.csv", index=False, float_format="%.2f")

    def table(x, with_units=True):
        if not len(x):
            return ["_None right now._", ""]
        head = ("| Tip (ET) | Bet | DraftKings now | Best NY book | Offshore | Take it down to | Units | Model edge "
                "| Since open | Flagged | Line then |")
        rows = [head, "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
        for r in x.itertuples():
            site = " (neutral)" if r.neutral else (" (home)" if r.side > 0 else " (away)")
            ny = " **NY school: not bettable in NY**" if r.ny_school else ""
            then = "" if pd.isna(r.flagged_spread) else _spread(r.flagged_spread)
            units = f"{r.units:g}" if with_units else "-"
            if with_units and not pd.isna(r.ny_units) and r.ny_units != r.units:
                units += f" ({r.ny_units:g} at best NY)"
            jmp = {"jump": f" ⚠ jumped {r.jump:g} against", "late": " ⚠ late move"}.get(getattr(r, "warn", ""), "") if isinstance(getattr(r, "warn", ""), str) else ""
            so = getattr(r, "star_out", "")
            if isinstance(so, str) and so:
                jmp += f" ⚠ star out last game ({so})"
            rows.append(f"| {r.start_et} | **{r.team} {_spread(r.spread)}**{site} vs {r.opp}{ny}{jmp} | "
                        f"{_spread(r.spread)} | {_line(r.ny_book, r.ny_spread, r.ny_price)} | "
                        f"{_line(r.off_book, r.off_spread, r.off_price)} | {_spread(r.take_down_to)} | {units} | {r.edge:.1f} | "
                        f"{_since(r)} | {_et(r.flagged_utc)} | {then} |")
        return rows + [""]

    lines = [f"# Plays (updated {_et(now)} ET)", "",
             "Rule (fixed Dec 11): model 5+ pts off DraftKings' current line, on the underdog, both teams "
             "4+ games played. Bet at your best available NY book. **Take it down to**: the worst spread "
             "still worth betting (model edge stays 5+). Every play is 1 unit. "
             "Most plays appear 6 pm - midnight ET; the edge fades "
             "fast (about half the line value is gone 12 hours later), so bet soon after the alert. "
             "**Since open**: plays at DraftKings' opener have done best so far (+2.5 pts line value vs "
             "+1.1 once the line moved against the model), as have flags 18+ h before tip; in-sample and "
             "not yet separate from edge size. **⚠ jumped**: DraftKings moved 2+ pts "
             "against this side in one step in the 6 h before the flag, usually news (injury, suspension) "
             "the model can't see. **⚠ star out last game**: our side's top player (28+ mpg, 18%+ of its points) "
             "missed its last game; the model doesn't know (2014-26: such teams covered 47.5% vs the close). "
             "**⚠ late move**: the play appeared within 3 h of tip because DraftKings "
             "moved against this side (late lineup news). Check before betting either. One-point steps are "
             "ordinary movement and get no warning.", "",
             "## Current plays", ""]
    lines += table(g[g.rule])
    pn = [f"- **{r.team}**: " + player_note(r).replace("\n", " ") for r in g[g.rule | g.near].itertuples() if player_note(r)]
    if pn:
        lines += ["## Missing regulars: the edge with them in and out", "",
                  "From box scores (who missed the last game), not news; the rule and stakes don't use it.", "", *pn, ""]
    lines += ["## Close: check other books", "",
              f"DraftKings is {NEAR_PTS:g}-{RULE_PTS:g} pts off the model. A play at 1 unit if another NY book "
              "has the **Need** line or better.", ""]
    near = g[g.near]
    if len(near):
        lines += ["| Tip (ET) | Team | DraftKings now | Need | Best NY book | Offshore | Model edge at DraftKings | Since open |",
                  "| --- | --- | --- | --- | --- | --- | --- | --- |"]
        for r in near.itertuples():
            site = " (neutral)" if r.neutral else (" (home)" if r.side > 0 else " (away)")
            ny = " **NY school: not bettable in NY**" if r.ny_school else ""
            have = " **(qualifies)**" if not pd.isna(r.ny_edge) and r.ny_edge >= RULE_PTS else ""
            lines.append(f"| {r.start_et} | **{r.team}**{site} vs {r.opp}{ny} | {_spread(r.spread)} | "
                         f"{_spread(r.take_down_to)} or better | {_line(r.ny_book, r.ny_spread, r.ny_price)}{have} | "
                         f"{_line(r.off_book, r.off_spread, r.off_price)} | {r.edge:.1f} | {_since(r)} |")
        lines.append("")
    else:
        lines += ["_None right now._", ""]
    try:   # 4-5 pt underdogs with a high play score (cbb.predict.score): information only
        from cbb.predict.score import section, upcoming
        lines += section(upcoming(out, season, today))
    except Exception as e:  # noqa: BLE001
        print(f"top-group list skipped: {type(e).__name__}: {e}")
    lines += ["## Tracked, not played: favorite side, same filters", "",
              "Favorite-side flags lost this season but were positive in 2020-26; listed for the record.", ""]
    lines += table(g[g.tracked_fav], with_units=False)
    alerted = _alerted()
    alerted = alerted[alerted.kind == "play"]
    gone = alerted[~alerted.game_id.isin(g[g.rule].game_id) & (pd.to_datetime(alerted.start_utc, utc=True) > now)]
    if len(gone):
        lines += ["## Alerted earlier, no longer at 5+ (line moved or model changed)", ""]
        lines += [f"- {r.text}" for r in gone.itertuples()] + [""]
    (LIVE / "plays.md").write_text("\n".join(lines))
    _alert(g[(g.rule | g.near) & ~g.ny_school], out)
    try:
        write_flagged(out, season, today)
    except Exception as e:                      # never let this break the play list or alerts
        print(f"flagged.csv not written: {type(e).__name__}: {e}")
    return g


def _alerted() -> pd.DataFrame:
    f = LIVE / "plays_alerted.csv"
    a = pd.read_csv(f) if f.exists() else pd.DataFrame(columns=["game_id", "kind", "alerted_utc", "start_utc", "text"])
    if "kind" not in a:
        a["kind"] = "play"                     # rows written before near-play alerts existed
    a["kind"] = a.kind.fillna("play")
    return a


PLAYS_URL = "https://github.com/kjgruber47/cbb-model/blob/main/data/live/plays.md"


def ntfy(title: str, message: str, priority: str = "high", tags: str = "basketball", click: str = PLAYS_URL) -> bool:
    """Push one notification through ntfy. Channel (topic) from the CBB_NTFY_TOPIC secret;
    optional CBB_NTFY_SERVER (default https://ntfy.sh) and CBB_NTFY_TOKEN (access token).
    Returns False when not configured or when the send fails."""
    import requests
    topic = os.environ.get("CBB_NTFY_TOPIC")
    if not topic:
        return False
    server = (os.environ.get("CBB_NTFY_SERVER") or "https://ntfy.sh").rstrip("/")
    # Title goes as a URL parameter: HTTP headers can't carry non-ASCII (e.g. "San José State").
    headers = {"Priority": priority, "Tags": tags, "Click": click}
    if os.environ.get("CBB_NTFY_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['CBB_NTFY_TOKEN']}"
    try:
        r = requests.post(f"{server}/{topic}", params={"title": title}, data=message.encode("utf-8"),
                          headers=headers, timeout=15)
        if r.ok:
            return True
        print(f"ntfy send failed: HTTP {r.status_code}")
    except requests.RequestException as e:
        print(f"ntfy send failed: {type(e).__name__}")   # never print the topic: it is the secret
    return False


def write_flagged(out: pd.DataFrame, season: int, today) -> pd.DataFrame:
    """Every game on today's and the next days' slate that qualified as a rule play at ANY point
    (from the paper log), so a play stays marked after its line moves: first flag time, the
    DraftKings line and edge then, units then, whether it was alerted, and DraftKings now.
    Writes data/live/flagged.csv (for the dashboard). move_since_flag < 0 = the line has since
    moved toward the model (the bet at the flag beat the market)."""
    cols = ["game_id", "date", "start_utc", "team", "opp", "flagged_utc", "flagged_spread", "flagged_edge",
            "flagged_units", "alerted", "ny_school", "spread_now", "move_since_flag", "qualifies_now",
            "jump_before_flag", "jump_utc", "warn_before_flag", "star_out_before_flag"]
    files = sorted((LIVE / "predictions").glob("log_*.csv"))[-2:]
    ids = set(out.game_id.astype(str))
    if not files or not ids:
        pd.DataFrame(columns=cols).to_csv(LIVE / "flagged.csv", index=False)
        return pd.DataFrame(columns=cols)
    log = pd.concat([pd.read_csv(f, dtype={"game_id": str}) for f in files], ignore_index=True)
    log = log[log.game_id.isin(ids) & log.market_margin.notna() & log.pred_margin.notna()].copy()
    now_rows = out.assign(game_id=out.game_id.astype(str)).set_index("game_id")
    # Pregame rows only: after tip DraftKings' line is an in-game line (Dec 19: Syracuse and Seton Hall
    # "flagged" 26 min after tip showed as plays on the dashboard; the alert step already skipped them).
    tip = pd.to_datetime(log.game_id.map(now_rows.start_utc), utc=True)
    log = log[pd.to_datetime(log.run_utc, utc=True) < tip]
    gp = games_played(season, today)
    ny = ny_teams()
    edge = log.pred_margin - log.market_margin
    log["team"] = np.where(edge > 0, log.home, log.away)
    log["opp"] = np.where(edge > 0, log.away, log.home)
    log["spread"] = np.where(edge > 0, -log.market_margin, log.market_margin)   # + = getting points
    log["edge_abs"] = edge.abs()
    q = log[(log.edge_abs >= RULE_PTS) & (log.spread > 0)].sort_values("run_utc")
    rows = []
    for (gid, team), x in q.groupby(["game_id", "team"]):
        r0, now = x.iloc[0], now_rows.loc[gid]
        h, a = now.home_id, now.away_id
        if min(gp.get(h, 0), gp.get(a, 0)) < RULE_MIN_GAMES:
            continue
        if team == now.home:
            spread_now, edge_now = -now.market_margin, now.pred_margin - now.market_margin
        elif team == now.away:
            spread_now, edge_now = now.market_margin, now.market_margin - now.pred_margin
        else:
            continue                                   # name no longer on this game (bracket change)
        rows.append({"game_id": gid, "date": now.date, "start_utc": now.start_utc, "team": team, "opp": r0.opp,
                     "flagged_utc": r0.run_utc, "flagged_spread": r0.spread, "flagged_edge": round(r0.edge_abs, 2),
                     "flagged_units": stake(r0.edge_abs), "alerted": False,
                     "ny_school": bool(h in ny or a in ny), "spread_now": spread_now,
                     "move_since_flag": spread_now - r0.spread,
                     "qualifies_now": bool(edge_now >= RULE_PTS and spread_now > 0),
                     "side": 1.0 if team == now.home else -1.0})
    f = pd.DataFrame(rows, columns=cols + ["side"])
    if len(f):
        try:   # news warning (cbb.fetch.dk.news_warning): big jump before the flag, or a late move-made play
            from cbb.fetch.dk import news_warning
            cur = dk_current(out)
            res = [news_warning(cur, int(r.game_id), r.side, pd.Timestamp(r.flagged_utc), r.start_utc)
                   for r in f.itertuples()]
            f["warn_before_flag"] = [w for w, _, _ in res]
            f["jump_before_flag"] = [j for _, j, _ in res]
            f["jump_utc"] = pd.to_datetime([t for _, _, t in res], utc=True)
        except Exception as e:  # noqa: BLE001
            print(f"flagged jump check skipped: {type(e).__name__}: {e}")
        try:   # our side's star missed the team's previous game (cbb.model.stars)
            from cbb.model.stars import read_live, star_out
            live = read_live()
            ids = now_rows[["home_id", "away_id"]]
            f["star_out_before_flag"] = [
                (star_out(live, r.game_id, ids.loc[r.game_id, "home_id" if r.side > 0 else "away_id"]) or {}).get("name", "")
                for r in f.itertuples()]
        except Exception as e:  # noqa: BLE001
            print(f"flagged star check skipped: {type(e).__name__}: {e}")
    f = f[cols]
    if len(f):
        al = _alerted()
        al = set(al[al.kind == "play"].game_id.astype(str))
        f["alerted"] = f.game_id.isin(al)
    f.sort_values("start_utc").to_csv(LIVE / "flagged.csv", index=False, float_format="%.2f")
    return f


def _books_note(r) -> str:
    """Line-shopping lines for an alert (empty if The Odds API has nothing for the game)."""
    out = ""
    if not pd.isna(r.ny_spread):
        out += f"Best NY: {_line(r.ny_book, r.ny_spread, r.ny_price)}"
        if r.ny_edge >= RULE_PTS:
            out += f" = {r.ny_units:g}u (edge {r.ny_edge:.1f})"
        else:
            out += f" (edge {r.ny_edge:.1f}: not enough)"
        out += "\n"
    if not pd.isna(r.off_spread):
        out += f"Offshore: {_line(r.off_book, r.off_spread, r.off_price)}\n"
    return out


def _alert(plays: pd.DataFrame, out: pd.DataFrame) -> None:
    """One ntfy push per new play, and one per new near play ("check other books"); a near play
    that later reaches RULE_PTS at DraftKings gets the regular play alert too. Each is
    remembered only once its push went through."""
    if not os.environ.get("CBB_NTFY_TOPIC"):
        return
    done = _alerted()
    sent = set(zip(done.game_id, done.kind))
    starts = out.set_index("game_id").start_utc
    from cbb.predict.score import note as score_note
    rows = []
    for r in plays.itertuples():
        kind = "near" if r.near else "play"
        if (r.game_id, kind) in sent or (kind == "near" and (r.game_id, "play") in sent):
            continue
        site = "neutral" if r.neutral else ("home" if r.side > 0 else "away")
        if kind == "play":
            # Header text must stay ASCII (HTTP headers); ntfy's "warning" tag draws the ⚠ itself.
            title = f"CBB play: {r.team} {_spread(r.spread)}" + (" - check news first" if jump_note(r) else "")
            text = (f"{r.team} {_spread(r.spread)} ({site}) vs {r.opp}, tip {r.start_et} ET: "
                    f"{r.units:g}u, take it down to {_spread(r.take_down_to)} (model edge {r.edge:.1f})")
            body = (f"{r.units:g}u · take it down to {_spread(r.take_down_to)}\n"
                    f"vs {r.opp} ({site}) · tip {r.start_et} ET\n"
                    f"Model edge {r.edge:.1f} pts at DraftKings {_spread(r.spread)}\n"
                    + (score_note(r) + "\n" if score_note(r) else "")
                    + (jump_note(r) + "\n" if jump_note(r) else "") + (player_note(r) + "\n" if player_note(r) else "")
                    + f"{_books_note(r)}{context(r)}")
            prio = "high"
        else:
            found = not pd.isna(r.ny_edge) and r.ny_edge >= RULE_PTS
            title = (f"CBB play at {r.ny_book}: {r.team} {_spread(r.ny_spread)}" if found
                     else f"Check other books: {r.team} {_spread(r.take_down_to)} or better")
            text = (f"{r.team} ({site}) vs {r.opp}, tip {r.start_et} ET: DraftKings {_spread(r.spread)} "
                    f"(edge {r.edge:.1f}); a 1u play at {_spread(r.take_down_to)} or better elsewhere"
                    + ("; top group" if getattr(r, "top_group", False) else ""))
            body = (f"DraftKings {_spread(r.spread)} is {r.edge:.1f} pts off the model.\n"
                    f"1u if another NY book has {_spread(r.take_down_to)} or better.\n"
                    f"vs {r.opp} ({site}) · tip {r.start_et} ET\n"
                    + (score_note(r) + "\n" if score_note(r) else "")
                    + (jump_note(r) + "\n" if jump_note(r) else "") + (player_note(r) + "\n" if player_note(r) else "")
                    + f"{_books_note(r)}{context(r)}")
            prio = "high" if found else "default"
        tags = "basketball,warning" if jump_note(r) else "basketball"
        if ntfy(title, body, priority=prio, tags=tags):
            rows.append({"game_id": r.game_id, "kind": kind, "alerted_utc": pd.Timestamp.now(tz="UTC").isoformat(),
                         "start_utc": starts.get(r.game_id), "text": text})
    if rows:
        pd.concat([done, pd.DataFrame(rows)], ignore_index=True).to_csv(LIVE / "plays_alerted.csv", index=False)


def main(argv: list[str] | None = None) -> int:
    """`python -m cbb.predict.plays --test-alert` sends one test push (for setup)."""
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--test-alert", action="store_true")
    args = ap.parse_args(argv)
    if args.test_alert:
        ok = ntfy("CBB model: test alert", "Alerts are set up. New plays will arrive like this.",
                  priority="default", tags="white_check_mark")
        print("test alert sent" if ok else "test alert NOT sent (is the CBB_NTFY_TOPIC secret set?)")
        return 0 if ok else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
