"""Data for the dashboard's team sheets and the 'last 3 vs model' column (Dec 29, 2026; Kyle: something like Haslametrics' and Torvik's team pages).
Display only: nothing here feeds the model, the plays or the stakes. Uses only what the loop already has (no Odds API credits).

data/live/teams/
  games.csv     one row per team and finished game: what v1 said that morning ('should'), what happened ('did'), and the split:
                beat = margin minus the model's margin; luck = points from threes and free throws above the shooters' usual rates, own minus
                opponent's (cbb.model.luck); rest of it = beat - luck. off_* / def_* are points per 100 possessions. Blank against non-D-I teams.
  schedule.csv  every game still to come between D-I teams, at today's v1 ratings
  stats.csv     one row per team: ratings and shooting / turnover / rebounding / free-throw numbers against an average opponent, with ranks;
                where the shots come from (o_ / d_ rim, mid = share of shots; rimfg, midfg; mix = eFG% an average team would get from them; cbb.predict.zones)
  leagues.csv   one row per team: league record so far, projected league record, chance of finishing first (cbb.predict.leagues)
  players.csv   one row per player: box-score averages, shooting, our player rating (cbb.model.players), games missed in a row
  meta.txt      what the files were made from; nothing is rebuilt until that changes
Rewritten only when the day, the box scores or the results change.
"""
from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd
from scipy.stats import norm

from cbb.build.games import build_season
from cbb.model.luck import game_luck, league_rates
from cbb.paths import LIVE, RAW, RAW_ESPN, ensure
from cbb.predict import zones as Z
from cbb.predict.leagues import league_games, standings

VERSION = "4"
DIR = LIVE / "teams"
MARGIN_SD = 11.0
# ESPN conference ids -> names, checked against the 2026-27 members
CONF = {1: "America East", 2: "ACC", 3: "Atlantic 10", 4: "Big East", 5: "Big Sky", 6: "Big South", 7: "Big Ten", 8: "Big 12", 9: "Big West", 10: "CAA",
        11: "Conference USA", 12: "Ivy", 13: "MAAC", 14: "MAC", 16: "MEAC", 18: "Missouri Valley", 19: "NEC", 20: "Ohio Valley", 21: "Pac-12", 22: "Patriot",
        23: "SEC", 24: "Southern", 25: "Southland", 26: "SWAC", 27: "Sun Belt", 29: "WCC", 30: "UAC", 44: "Mountain West", 45: "Horizon", 46: "ASUN",
        49: "Summit", 62: "American"}
# stat -> (made, out of, bigger is better for the offense)
STATS = {"efg": (lambda g, s, o: g[f"{s}_fgm"] + .5 * g[f"{s}_fg3m"], lambda g, s, o: g[f"{s}_fga"], True),
         "tov": (lambda g, s, o: g[f"{s}_tov"], lambda g, s, o: g.poss, False),
         "orb": (lambda g, s, o: g[f"{s}_oreb"], lambda g, s, o: g[f"{s}_oreb"] + g[f"{o}_dreb"], True),
         "ftr": (lambda g, s, o: g[f"{s}_fta"], lambda g, s, o: g[f"{s}_fga"], True),
         "fg2": (lambda g, s, o: g[f"{s}_fgm"] - g[f"{s}_fg3m"], lambda g, s, o: g[f"{s}_fga"] - g[f"{s}_fg3a"], True),
         "fg3": (lambda g, s, o: g[f"{s}_fg3m"], lambda g, s, o: g[f"{s}_fg3a"], True),
         "r3a": (lambda g, s, o: g[f"{s}_fg3a"], lambda g, s, o: g[f"{s}_fga"], True)}
RIDGE = 3.0          # games of 'average team' mixed into each adjusted stat


def schedule(season: int) -> pd.DataFrame:
    s = pd.read_csv(RAW_ESPN / f"mbb_schedule_{season}.csv", low_memory=False, usecols=[
        "game_id", "game_date", "start_date", "home_id", "away_id", "home_location", "away_location", "home_score", "away_score", "neutral_site",
        "conference_competition", "status_type_completed", "status_period", "home_conference_id", "away_conference_id",
        "tournament_id", "notes_headline"]).drop_duplicates("game_id", keep="last")
    s["date"], s["league"] = s.game_date.astype(str).str[:10], league_games(s)
    return s


def model_said(dates) -> pd.DataFrame:
    """v1's numbers for each game from that day's own prediction file (ratings through the day before: no hindsight)."""
    out = []
    for d in sorted(set(dates)):
        f = LIVE / "predictions" / f"{d}.csv"
        if f.exists():
            p = pd.read_csv(f, usecols=["game_id", "date", "home_id", "pred_margin", "pred_total", "pred_poss"])
            out.append(p[p.date.astype(str).str[:10] == d])
    return pd.concat(out).drop_duplicates("game_id").rename(columns={"home_id": "p_home"}).drop(columns="date") if out else pd.DataFrame(
        columns=["game_id", "p_home", "pred_margin", "pred_total", "pred_poss"])


def game_rows(s: pd.DataFrame, box: pd.DataFrame, luck: pd.DataFrame, close: pd.DataFrame, said: pd.DataFrame | None = None) -> pd.DataFrame:
    """said = the model's pregame numbers (default: this season's daily files; cbb.build.team_history passes the backtest's)."""
    g = s[s.status_type_completed == True].copy()  # noqa: E712
    g = g.merge(box[["game_id", "poss", "poss_ok"]], on="game_id", how="left").merge(model_said(g.date) if said is None else said, on="game_id", how="left").merge(close, on="game_id", how="left")
    flip = np.where(g.p_home.isna() | (g.p_home == g.home_id), 1.0, np.where(g.p_home == g.away_id, -1.0, np.nan))
    m = g.pred_margin * flip
    lk = luck.assign(luck=(luck.own_t - luck.opp_t + luck.own_f - luck.opp_f) * luck.poss / 69).set_index(["game_id", "team"]).luck
    out = []
    for me, op, k in (("home", "away", 1), ("away", "home", -1)):
        r = pd.DataFrame({"game_id": g.game_id, "date": g.date, "team_id": g[f"{me}_id"], "opp_id": g[f"{op}_id"], "opp": g[f"{op}_location"],
                          "site": np.where(g.neutral_site.fillna(False).astype(bool), "N", "H" if k > 0 else "A"), "conf": g.league.astype(int),
                          "pts": g[f"{me}_score"], "opp_pts": g[f"{op}_score"], "ot": (g.status_period.fillna(2) - 2).clip(lower=0).astype(int),
                          "should": (g.pred_total + k * m) / 2, "opp_should": (g.pred_total - k * m) / 2})
        r["beat"] = (r.pts - r.opp_pts) - k * m
        r["luck"] = [lk.get(i) for i in zip(g.game_id, g[f"{me}_id"])]
        r["dk"] = -k * g.close_margin                                                   # DraftKings' closing spread for this team
        r["ats"] = np.where(r.dk.isna(), "", np.select([r.pts - r.opp_pts + r.dk > 0, r.pts - r.opp_pts + r.dk < 0], ["W", "L"], "P"))
        ok = g.poss.where(g.poss_ok.fillna(False).astype(bool))
        r["off_should"], r["off_did"] = 100 * r.should / g.pred_poss, 100 * r.pts / ok
        r["def_should"], r["def_did"] = 100 * r.opp_should / g.pred_poss, 100 * r.opp_pts / ok
        out.append(r)
    return pd.concat(out).sort_values(["team_id", "date", "game_id"])


def adjusted(g: pd.DataFrame, teams: np.ndarray) -> pd.DataFrame:
    """Each stat for an offense and a defense against an average opponent: weighted ridge on finished D-I games."""
    ix, n = {t: i for i, t in enumerate(teams)}, len(teams)
    out = pd.DataFrame(index=teams)
    for name, (made, of, up) in STATS.items():
        num, den, o, d, h = [], [], [], [], []
        for s, e, k in (("home", "away", 1), ("away", "home", -1)):
            num.append(made(g, s, e)); den.append(of(g, s, e)); o.append(g[f"{s}_id"].map(ix)); d.append(g[f"{e}_id"].map(ix))
            h.append(np.where(g.neutral, 0, k))
        num, den, o, d, h = (np.concatenate(x).astype(float) for x in (num, den, o, d, h))
        ok = den > 0
        num, den, o, d, h = num[ok], den[ok], o[ok].astype(int), d[ok].astype(int), h[ok]
        mu, w = num.sum() / den.sum(), den / den.mean()
        X = np.zeros((len(o), 2 * n + 1)); r = np.arange(len(o)); X[r, o] = 1; X[r, n + d] = 1; X[:, -1] = h
        A = X.T @ (X * w[:, None]); A[np.arange(2 * n), np.arange(2 * n)] += RIDGE; A[-1, -1] += 1e-6
        b = np.linalg.solve(A, X.T @ (w * (num / den - mu)))
        out[f"o_{name}"], out[f"d_{name}"] = 100 * (mu + b[:n]), 100 * (mu + b[n:2 * n])
        out[f"o_{name}_rk"] = out[f"o_{name}"].rank(ascending=not up, method="min").astype(int)
        out[f"d_{name}_rk"] = out[f"d_{name}"].rank(ascending=up and name != "r3a", method="min").astype(int)      # three-point share: 1st = most, both ways
    ft = pd.concat([g[["home_id", "home_ftm", "home_fta"]].set_axis(["t", "m", "a"], axis=1), g[["away_id", "away_ftm", "away_fta"]].set_axis(["t", "m", "a"], axis=1)]).groupby("t").sum()
    out["o_ft"] = (100 * ft.m / ft.a).reindex(teams)
    out["o_ft_rk"] = out.o_ft.rank(ascending=False, method="min")
    return out


def team_rows(ratings, names: pd.DataFrame, g: pd.DataFrame, rows: pd.DataFrame, s: pd.DataFrame, luck: pd.DataFrame, leagues: dict = CONF) -> pd.DataFrame:
    t = ratings.table().merge(names, on="team_id", how="left")
    x = pd.concat([s[["home_id", "home_conference_id"]].set_axis(["t", "c"], axis=1), s[["away_id", "away_conference_id"]].set_axis(["t", "c"], axis=1)]).dropna()
    conf = x.groupby("t").c.agg(lambda v: int(v.mode().iloc[0]))
    t["conf"] = t.team_id.map(conf).map(leagues).fillna("")
    t = t[t.conf != ""].copy()                                                          # drops placeholders (TBD) and non-D-I teams
    t["rank"] = t.net.rank(ascending=False, method="first").astype(int)
    # The ratings' zero is not the average team (its net is about -6 this season; it cancels in any game), so center them for display:
    # off_eff / def_eff = points per 100 possessions against an average D-I team.
    mo, md = t.off.mean(), t["def"].mean()
    t["off"], t["def"], t["net"] = t.off - mo, t["def"] - md, t.net - mo - md
    t["off_eff"], t["def_eff"] = ratings.mu + mo - md + t.off, ratings.mu + mo - md - t["def"]
    t["off_rk"], t["def_rk"], t["tempo_rk"] = (t[c].rank(ascending=False, method="min").astype(int) for c in ("off", "def", "tempo"))
    t["conf_rk"] = t.groupby("conf")["rank"].rank(method="min").astype(int)
    r = rows.assign(w=(rows.pts > rows.opp_pts).astype(int), l=(rows.pts < rows.opp_pts).astype(int))
    for a, q in (("", r), ("conf_", r[r.conf == 1])):
        z = q.groupby("team_id")[["w", "l"]].sum()
        t[a + "w"], t[a + "l"] = (t.team_id.map(z[c]).fillna(0).astype(int) for c in ("w", "l"))
    c = r[r.ats != ""].groupby("team_id").ats.value_counts().unstack(fill_value=0).reindex(columns=["W", "L", "P"], fill_value=0)
    t["ats_w"], t["ats_l"], t["ats_p"] = (t.team_id.map(c[k]).fillna(0).astype(int) for k in "WLP")
    v = rows.dropna(subset=["beat"]).sort_values(["date", "game_id"]).assign(real=lambda q: q.beat - q.luck)
    last = v.groupby("team_id").tail(3).groupby("team_id")
    t["l3_n"], t["l3_beat"], t["l3_real"] = t.team_id.map(last.size()), t.team_id.map(last.beat.mean()), t.team_id.map(last.real.agg(lambda q: q.mean() if q.notna().all() else np.nan))
    t["l3_games"] = t.team_id.map(last.beat.agg(lambda q: " ".join(f"{b:+.0f}" for b in q))).fillna("")
    lk = luck.assign(v=luck.own_t - luck.opp_t + luck.own_f - luck.opp_f).groupby("team").v
    t["luck"] = t.team_id.map(lk.mean()).where(t.team_id.map(lk.size()) >= 3)
    t["luck_rk"] = t.luck.rank(ascending=False, method="min")
    return t.merge(adjusted(g[g.home_id.isin(t.team_id) & g.away_id.isin(t.team_id)], np.array(sorted(set(t.team_id)))), left_on="team_id", right_index=True).sort_values("rank")


def player_rows(season: int, ratings, prev: pd.DataFrame | None = None) -> pd.DataFrame:
    from cbb.model import players as P
    pg = P.load(season)
    x = pd.read_csv(RAW / "espn_players" / f"player_box_{season}.csv", low_memory=False, usecols=["athlete_id", "athlete_jersey", "athlete_position_abbreviation", "game_date"])
    x = x.dropna(subset=["athlete_id"]).sort_values("game_date").drop_duplicates("athlete_id", keep="last").set_index("athlete_id")
    t = ratings.table().set_index("team_id")
    r = P.season_ratings(pg, P.prev_totals(season - 1) if prev is None else prev, (t.net - t.net.mean()) * t.tempo / 100).set_index(["team_id", "athlete_id"]).rating
    a = pg.groupby(["team_id", "athlete_id"]).agg(name=("name", "last"), g=("game_id", "nunique"), last=("game_id", "last"), **{c: (c, "sum") for c in ("min", *P.STATS)}).reset_index()
    a["rating"] = [r.get(k) for k in zip(a.team_id, a.athlete_id)]
    a["pos"], a["no"] = a.athlete_id.map(x.athlete_position_abbreviation), a.athlete_id.map(x.athlete_jersey)
    gm = pg[["team_id", "game_id", "game_date"]].drop_duplicates().sort_values(["game_date", "game_id"])
    order = {k: i for k, i in zip(zip(gm.team_id, gm.game_id), gm.groupby("team_id").cumcount())}
    lastg = pg.sort_values(["game_date", "game_id"]).groupby(["team_id", "athlete_id"]).game_id.last()
    n = gm.groupby("team_id").size()
    a["missed"] = [int(n[t] - 1 - order[(t, lastg[(t, p)])]) for t, p in zip(a.team_id, a.athlete_id)]
    a["share"] = 100 * a.pts / a.groupby("team_id").pts.transform("sum")
    a["reb"] = a.oreb + a.dreb
    for c in ("min", "pts", "reb", "ast", "stl", "blk", "tov"):
        a[c + "_g"] = a[c] / a.g
    a = a[a.team_id.isin(t.index) & (a["min"] >= 10)]
    return a[["team_id", "athlete_id", "name", "no", "pos", "g", "missed", "min_g", "pts_g", "reb_g", "ast_g", "stl_g", "blk_g", "tov_g", "share", "fgm", "fga", "fg3m", "fg3a", "ftm", "fta",
              "rating"]].sort_values(["team_id", "min_g"], ascending=[True, False])


def refresh(season: int, today: dt.date, ratings, p, start, train: pd.DataFrame, prev: pd.DataFrame, d1: set) -> str:
    from cbb.evaluate.paper import dk_lines
    from cbb.model.drift import days_in
    from cbb.model.ratings import predict
    s, box = schedule(season), build_season(season)
    pbox, plays = RAW / "espn_players" / f"player_box_{season}.csv", Z.download(season)
    meta = f"{VERSION} {today} games={int((s.status_type_completed == True).sum())} box={len(box)} players={pbox.stat().st_size if pbox.exists() else 0} plays={plays.stat().st_size if plays else 0}"  # noqa: E712
    ensure(DIR)
    f = DIR / "meta.txt"
    if f.exists() and f.read_text().strip() == meta:
        return "team sheets: nothing new"
    played = box[box.home_id.isin(d1) & box.away_id.isin(d1) & box.poss_ok].copy()
    played["date"] = pd.to_datetime(played.game_date)
    luck = game_luck(played, league_rates(prev))
    rows = game_rows(s, box, luck, dk_lines()[["game_id", "close_margin"]])
    names = pd.concat([s[["home_id", "home_location"]].set_axis(["team_id", "team"], axis=1), s[["away_id", "away_location"]].set_axis(["team_id", "team"], axis=1)]).drop_duplicates("team_id")
    stats, shots = team_rows(ratings, names, played, rows, s, luck), None
    try:                                                                                # the rest of the sheets don't need the play-by-play
        if plays:
            shots = Z.shots(plays)
            stats = stats.merge(Z.team_zones(Z.per_game(shots, played), stats), on="team_id", how="left")
    except Exception as e:  # noqa: BLE001
        print(f"shot zones skipped: {type(e).__name__}: {e}")
    stats.to_csv(DIR / "stats.csv", index=False, float_format="%.2f")
    rows[rows.team_id.isin(d1)].to_csv(DIR / "games.csv", index=False, float_format="%.1f")
    n = s[(s.status_type_completed != True) & (s.date >= str(today)) & s.home_id.isin(d1) & s.away_id.isin(d1)].copy()  # noqa: E712
    n["neutral"], n["conference_game"], n["dos"] = n.neutral_site.fillna(False).astype(bool), n.conference_competition, days_in(pd.to_datetime(n.date), start)
    q = predict(ratings, n, p)
    n = n[["game_id", "date", "home_id", "away_id", "home_location", "away_location", "neutral", "league"]].rename(columns={"home_location": "home", "away_location": "away"}).merge(
        q[["game_id", "pred_margin", "pred_total"]], on="game_id")
    n["home_win"] = norm.cdf(n.pred_margin / MARGIN_SD)
    n.sort_values(["date", "game_id"]).to_csv(DIR / "schedule.csv", index=False, float_format="%.2f")
    standings(stats, n[n.league]).to_csv(DIR / "leagues.csv", index=False, float_format="%.4f")
    pl = player_rows(season, ratings)
    if shots is not None:
        pl = pl.merge(Z.player_zones(shots), on=["team_id", "athlete_id"], how="left")
        pl[Z.Z] = pl[Z.Z].fillna(0)
    pl.to_csv(DIR / "players.csv", index=False, float_format="%.1f")
    f.write_text(meta + "\n")
    return f"team sheets: {len(rows)} team-games, {len(n)} games to come, {len(pl)} players"
