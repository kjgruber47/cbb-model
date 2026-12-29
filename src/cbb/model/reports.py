"""The conferences' official availability reports, matched to our games and players (Dec 29, 2026).

cbb.fetch.availability writes data/live/availability/now.csv: every player on every report up right now. `resolve` keeps the newest report for each
game, matches its teams to the slate and its names to box-score players, and writes data/live/availability/current.csv, which the with / without
edges (cbb.model.players) and the dashboard's matchup page read. Six conferences, league games only.
"""
from __future__ import annotations

import unicodedata

import numpy as np
import pandas as pd

from cbb.fetch.availability import DIR, VERSION
from cbb.fetch.odds_api import _sim
from cbb.paths import RAW

COLS = ["game_id", "team_id", "athlete_id", "player", "status", "conf", "report_type", "seen_utc"]
# Chance he plays. Out / Questionable / Available: Big Ten games Dec 1-13, 2026 (0 of 46, 6 of 14, 5 of 6); the other two are guesses.
PLAYS = {"Out": 0.0, "Doubtful": 0.1, "Questionable": 0.5, "Game Time Decision": 0.5, "Probable": 0.9, "Available": 0.9}
SUFFIX = {"jr", "sr", "ii", "iii", "iv", "v"}


def words(name: str) -> list[str]:
    n = "".join(c for c in unicodedata.normalize("NFKD", str(name).lower()) if not unicodedata.combining(c))          # ü -> u
    w = "".join(c if c.isalpha() else "" if c in "'.’" else " " for c in n).split()
    return w[:-1] if len(w) > 2 and w[-1] in SUFFIX else w


def _player(name: str, number: str, squad: pd.DataFrame):
    """The box-score athlete for a report name: same name (Jr. / II ignored), else same last name with the same number or first letter."""
    w = words(name)
    if not w or not len(squad):
        return np.nan
    hit = squad[squad.w.map(lambda v: "".join(v) == "".join(w))]
    if not len(hit):
        last = squad[squad.w.map(lambda v: bool(v) and v[-1] == w[-1])]
        hit = last[(last.no == str(number)) & (str(number) != "")]
        if not len(hit):
            hit = last[last.w.map(lambda v: v[0][0] == w[0][0])]
    return hit.athlete_id.iloc[0] if len(hit) == 1 else np.nan


def resolve(out: pd.DataFrame, season: int) -> pd.DataFrame:
    f = DIR / "now.csv"
    empty = pd.DataFrame(columns=COLS)
    n = pd.read_csv(f, dtype=str, keep_default_na=False) if f.exists() else empty
    if not len(n):
        empty.to_csv(DIR / "current.csv", index=False)
        return empty
    seen = pd.concat([pd.read_csv(x, dtype=str, keep_default_na=False) for x in sorted(DIR.glob("reports_*.csv"))]).drop_duplicates(VERSION).set_index(VERSION).seen_utc
    x = pd.read_csv(RAW / "espn_players" / f"player_box_{season}.csv", low_memory=False, usecols=["game_date", "team_id", "athlete_id", "athlete_display_name", "athlete_jersey"])
    x = x.dropna(subset=["athlete_id"]).sort_values("game_date").drop_duplicates(["team_id", "athlete_id"], keep="last")
    x["w"], x["no"] = x.athlete_display_name.map(words), pd.to_numeric(x.athlete_jersey, errors="coerce").map(lambda v: "" if pd.isna(v) else str(int(v)))
    rows = []
    n["pair"] = [" / ".join(sorted((a, b))) for a, b in zip(n.team, n.opponent)]
    for (date, _), g in n.groupby(["game_date", "pair"]):
        g = g[(g.publish_date + g.posted_time) == (g.publish_date + g.posted_time).max()]            # the newest version
        a, b = (list(dict.fromkeys(g.team)) + [g.opponent.iloc[0]])[:2]
        best = (0.0, None, None)
        for r in out[out.date.astype(str).str[:10] == date].itertuples():
            for ta, tb in (((r.home, r.home_id), (r.away, r.away_id)), ((r.away, r.away_id), (r.home, r.home_id))):
                q = min(_sim(a, ta[0]), _sim(b, tb[0]))
                if q > best[0]:
                    best = (q, r.game_id, {a: ta[1], b: tb[1]})
        if best[0] < 0.75:
            print(f"availability: no game found for {a} / {b} on {date}")
            continue
        when = seen.get(tuple(g[VERSION].iloc[0]), "")
        for r in g[g.status != ""].itertuples():
            t = best[2].get(r.team)
            rows.append([best[1], t, _player(r.player, r.number, x[x.team_id == t]), r.player, r.status, r.conf, r.report_type, when])
    d = pd.DataFrame(rows, columns=COLS)
    d["athlete_id"] = d.athlete_id.astype("Int64")
    d.to_csv(DIR / "current.csv", index=False)
    return d
