"""Past seasons for the dashboard's team sheets, ratings and league pages (Dec 29, 2026). Display only; made once, not part of the loop.

data/external/team_history/
  seasons.csv.gz            one row per team and season: record, league finish, final ranks, preseason rank, against the spread, shooting luck, postseason
  {season}_stats.csv.gz     as data/live/teams/stats.csv, at the final v1 ratings (all games in)
  {season}_games.csv.gz     as games.csv; 'should' = the backtest's number that morning (ratings through the day before), so no hindsight
  {season}_players.csv.gz   as players.csv
  {season}_ranks.csv.gz     our rank before the season, every Monday, and at the end
'dk' in games is the closing spread: the median of sportsbooks on ESPN, else ThePredictionTracker's line. Games where the two sources disagree about the
favorite (data/processed/line_conflicts.csv) are left blank. Lines cover ~70% of games through 2017-18, then nearly all.

Needs data/processed (games, lines, espn_lines, line_conflicts, preseason_features), data/backtests/v1.csv.gz, the player boxes, and play-by-play:
  PYTHONPATH=src python -m cbb.build.team_history --pbp-dir /path [--seasons 2014-2026]
"""
from __future__ import annotations

import argparse
import re
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from cbb.evaluate.backtest import d1_games, load_games, parse_seasons, roster_prior
from cbb.model import players as P
from cbb.model.drift import season_start
from cbb.model.luck import game_luck, league_rates
from cbb.model.ratings import Prior, fit
from cbb.paths import BACKTESTS, PROCESSED, ROOT, ensure
from cbb.predict import teams as T
from cbb.predict import zones as Z
from cbb.predict.daily import load_params

DIR = ROOT / "data" / "external" / "team_history"
# Two games ESPN's 2016-17 file doesn't have (First Four, March 14, 2017): home, away, scores, note
MISSING = {2017: [(2306, 154, 95, 88, "MEN'S BASKETBALL CHAMPIONSHIP - MIDWEST REGION - FIRST FOUR", "Kansas State", "Wake Forest"),
                  (116, 2443, 67, 66, "MEN'S BASKETBALL CHAMPIONSHIP - EAST REGION - FIRST FOUR", "Mount St. Mary's", "New Orleans")]}
POST = {(2021, 2670): "NCAA 1st round"}       # VCU: out without playing (COVID)
TEAM_COVER, PLAYER_COVER = .80, .97          # share of games with play-by-play needed to show team zones / players' zones
NCAA = re.compile(r"^(?:NCAA )?MEN'S BASKETBALL CHAMPIONSHIP(?: - (?:SOUTH|EAST|WEST|MIDWEST)(?: REGION(?:AL)?)?)? - (.+?)(?: AT .*)?$")
DEPTH = ["FIRST FOUR", "1ST ROUND", "2ND ROUND", "SWEET 16", "ELITE 8", "FINAL FOUR", "NATIONAL CHAMPIONSHIP"]
LABEL = {"FIRST FOUR": "First Four", "1ST ROUND": "NCAA 1st round", "2ND ROUND": "NCAA 2nd round", "SWEET 16": "Sweet 16", "ELITE 8": "Elite 8", "FINAL FOUR": "Final Four",
         "NATIONAL CHAMPIONSHIP": "Title game"}
OTHER = [("NIT", r"^NIT\b"), ("Crown", r"BASKETBALL CROWN"), ("CBI", r"\bCBI\b"), ("CIT", r"^CIT\b"), ("Basketball Classic", r"THE BASKETBALL CLASSIC"), ("Vegas 16", r"^VEGAS 16")]


def leagues(season: int) -> dict:
    return T.CONF | {30: "WAC" if season <= 2026 else "UAC", 43: "Independent"}


def postseason(s: pd.DataFrame, season: int) -> tuple[dict, set]:
    """team -> how the postseason ended; the league tournament winners."""
    q = s[(s.date >= f"{season}-02-20") & s.notes_headline.notna()].sort_values(["date", "game_id"])
    txt = q.notes_headline.str.upper().str.strip()
    won = np.where(q.home_score > q.away_score, q.home_id, q.away_id)
    out, champs = {}, set()
    for r, n, w in zip(q.itertuples(), txt, won):
        both, m = (r.home_id, r.away_id), NCAA.match(n)
        done = r.status_type_completed == True  # noqa: E712
        if m:
            k = m.group(1).strip()
            if season <= 2015:                                                          # the First Four was called the 1st round then
                k = {"1ST ROUND": "FIRST FOUR", "2ND ROUND": "1ST ROUND", "3RD ROUND": "2ND ROUND"}.get(k, k)
            if k not in DEPTH:
                raise ValueError(f"{season}: unknown NCAA round {n}")
            for t in both:
                out[t] = "Won the title" if k == DEPTH[-1] and done and t == w else LABEL[k]
        elif done and r.conference_competition == True and re.search(r"[-:] *(FINALS?|CHAMPIONSHIP|CHAMPIONSHIP GAME|TITLE GAME)$", n):  # noqa: E712
            champs.add(int(w))
        elif done:
            ev = next((name for name, pat in OTHER if re.search(pat, n)), None)
            for t in both if ev else ():
                if t not in out or not out[t].startswith(("NCAA", "First", "Sweet", "Elite", "Final", "Title", "Won the title")):
                    out[t] = f"Won the {ev}" if t == w and re.search(r"- *(CHAMPIONSHIP|FINALS?|CHAMPIONSHIP GAME)$|CHAMPIONSHIP GAME", n) else ev
    return out, champs


def schedule(season: int) -> pd.DataFrame:
    s = T.schedule(season)
    add = [{"game_id": -i, "game_date": f"{season}-03-14", "date": f"{season}-03-14", "home_id": h, "away_id": a, "home_location": hn, "away_location": an, "home_score": hs, "away_score": aw,
            "neutral_site": True, "conference_competition": False, "status_type_completed": True, "status_period": 2, "notes_headline": note, "league": False}
           for i, (h, a, hs, aw, note, hn, an) in enumerate(MISSING.get(season, []), 1)]
    return pd.concat([s, pd.DataFrame(add)], ignore_index=True).astype({"game_id": "int64", "league": bool}) if add else s


def places(t: pd.DataFrame, s: pd.DataFrame) -> pd.Series:
    """Finish in the league by win percentage: '1', 'T-2'. From the schedule, so a league mate we can't rate (too few box scores) still counts."""
    g = s[s.league & (s.status_type_completed == True)]  # noqa: E712
    hw = g.home_score > g.away_score
    x = pd.concat([pd.DataFrame({"t": g.home_id, "c": g.home_conference_id, "w": hw}), pd.DataFrame({"t": g.away_id, "c": g.away_conference_id, "w": ~hw})])
    x = x[x.c != 43]                                                                      # independents
    pct = x.groupby(["c", "t"]).w.mean().round(6)
    rk = pct.groupby("c").rank(ascending=False, method="min").astype(int)
    tie = pct.reset_index().groupby(["c", "w"]).t.transform("size").to_numpy() > 1
    return t.team_id.map({k[1]: f"T-{r}" if e else str(r) for (k, r), e in zip(rk.items(), tie)}).fillna("")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--pbp-dir", type=Path, required=True)
    ap.add_argument("--seasons", default="2014-2026")
    a = ap.parse_args(argv)
    seasons, p = parse_seasons(a.seasons), load_params()
    games = d1_games(load_games())
    starts = games.groupby("season").date.apply(season_start)
    games["dos"] = (games.date - games.season.map(starts)).dt.days.clip(lower=0)
    roster = pd.read_csv(PROCESSED / "preseason_features.csv.gz")
    every = pd.read_csv(PROCESSED / "games.csv.gz", usecols=["game_id", "season", "poss", "poss_ok"])
    said = pd.read_csv(BACKTESTS / "v1.csv.gz", usecols=["game_id", "home_id", "pred_margin", "pred_total", "pred_poss"]).rename(columns={"home_id": "p_home"})
    close = pd.read_csv(PROCESSED / "espn_lines.csv.gz", usecols=["game_id", "close_margin"]).merge(pd.read_csv(PROCESSED / "lines.csv.gz", usecols=["game_id", "line"]), on="game_id", how="outer")
    close["close_margin"] = close.close_margin.fillna(close.line)
    close = close[~close.game_id.isin(pd.read_csv(PROCESSED / "line_conflicts.csv").game_id)][["game_id", "close_margin"]].drop_duplicates("game_id")
    pf = replace(p, lam_eff=p.lam_final, lam_tempo=p.lam_final, recency_floor=1.0, tempo_half_life=None, lam_def=None, lam_ret=0.0)
    ensure(DIR)
    prior, allrows = Prior.flat(hca=p.hca_prior), []
    for y in range(2012, max(seasons) + 1):                                              # same warm-up as the v1 backtest
        sg = games[games.season == y].sort_values("date")
        teams = np.array(sorted(set(sg.home_id) | set(sg.away_id)))
        sp = roster_prior(prior, roster, y)
        end = sg.date.max() + pd.Timedelta(days=1)
        if y in seasons:
            r = fit(sg, teams, sp, p, as_of=end)
            s = schedule(y)
            names = pd.concat([s[[f"{k}_id", f"{k}_location"]].set_axis(["team_id", "team"], axis=1) for k in ("home", "away")]).drop_duplicates("team_id")
            luck = game_luck(sg, league_rates(games[games.season == y - 1]))
            rows = T.game_rows(s, every[every.season == y], luck, close, said)
            t = T.team_rows(r, names, sg, rows, s, luck, leagues(y))
            ids = set(t.team_id)
            f, shots, cover = a.pbp_dir / f"p{y}.parquet", None, 0.0
            if f.exists():
                shots = Z.shots(f)
                z = Z.per_game(shots, sg)
                cover = len(z) / len(sg)
                if cover >= TEAM_COVER:
                    t = t.merge(Z.team_zones(z, t), on="team_id", how="left")
            # our rank before the season, every Monday, and at the end
            days, hist = [sg.date.min()] + [d for d in pd.date_range(sg.date.min(), end, freq="W-MON") if sg.date.min() < d < end] + [end], []
            for d in days:
                q = (r if d == end else fit(sg[sg.date < d], teams, sp, p, as_of=d)).table()
                q = q[q.team_id.isin(ids)]
                hist.append(pd.DataFrame({"date": str(d.date()), "team_id": q.team_id, "rank": q.net.rank(ascending=False, method="first").astype(int), "net": q.net - q.net.mean()}))
            hist = pd.concat(hist)
            t["pre_rk"] = t.team_id.map(hist[hist.date == str(days[0].date())].set_index("team_id")["rank"])
            post, champs = postseason(s, y)
            post |= {k: v for (yy, k), v in POST.items() if yy == y}
            t["place"], t["post"], t["champ"] = places(t, s), t.team_id.map(post).fillna(""), t.team_id.isin(champs).astype(int)
            t["beat"] = t.team_id.map(rows.groupby("team_id").beat.mean())
            t = t.drop(columns=[c for c in t if c.startswith("l3_")])
            pl = T.player_rows(y, r, P.totals(P.load(y - 1)))
            pl = pl[pl.team_id.isin(ids)].drop(columns="missed")
            if shots is not None and cover >= PLAYER_COVER:
                pl = pl.merge(Z.player_zones(shots), on=["team_id", "athlete_id"], how="left")
                pl[Z.Z] = pl[Z.Z].fillna(0)
            gz = {"index": False, "compression": {"method": "gzip", "mtime": 1}}          # same bytes for the same data
            t.to_csv(DIR / f"{y}_stats.csv.gz", float_format="%.2f", **gz)
            rows[rows.team_id.isin(ids)].to_csv(DIR / f"{y}_games.csv.gz", float_format="%.1f", **gz)
            pl.to_csv(DIR / f"{y}_players.csv.gz", float_format="%.1f", **gz)
            hist.to_csv(DIR / f"{y}_ranks.csv.gz", float_format="%.1f", **gz)
            allrows.append(t.assign(season=y, nt=len(t))[["season", "team_id", "team", "conf", "conf_w", "conf_l", "place", "champ", "w", "l", "rank", "pre_rk", "net", "off_rk", "def_rk", "tempo_rk",
                                                         "ats_w", "ats_l", "ats_p", "beat", "luck", "luck_rk", "post", "nt"]])
            k = t.post.value_counts()
            print(f"{y}: {len(t)} teams, {len(rows)} team-games, lines {rows[rows.should.notna()].dk.notna().mean():.0%}, model number {rows[rows.opp_id.isin(ids) & rows.team_id.isin(ids)].should.notna().mean():.1%}, "
                  f"zones {cover:.0%}, players {len(pl)}, league tournament winners {len(champs & ids)}, NCAA teams {k[[x for x in k.index if x in (*LABEL.values(), 'Won the title')]].sum()}, "
                  f"champion {', '.join(t[t.post == 'Won the title'].team)}, No. 1 {t.team.iloc[0]}", flush=True)
        prior = Prior.from_ratings(fit(sg, teams, sp, pf, as_of=end), p)
    pd.concat(allrows).to_csv(DIR / "seasons.csv.gz", float_format="%.2f", index=False, compression={"method": "gzip", "mtime": 1})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
