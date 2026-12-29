"""Where each team's shots come from, for the dashboard's team sheets and matchup pages (Dec 29, 2026). Display only.

Play-by-play for the current season (sportsdataverse, updated daily; ~45 MB) splits twos into 'at the rim' (ESPN's shot type: layup, dunk, tip) and
mid-range (every other two); threes come from the box score. ESPN's shot type is used, not its distance in feet: arenas record distance very differently
(a team's share of shots inside 4 feet correlates 0.24 between home and road, by shot type 0.44, threes 0.69). What bias the shot type still has is taken
out with one number per arena shared by both teams (scripts/zone_check.py).
"""
from __future__ import annotations

import time
from pathlib import Path

import numpy as np
import pandas as pd

from cbb.paths import RAW, ensure

URL = "https://github.com/sportsdataverse/sportsdataverse-data/releases/download/espn_mens_college_basketball_pbp/play_by_play_{season}.parquet"
REFRESH_H = 3
RIDGE = 3.0          # games of 'average team' mixed in, as in cbb.predict.teams
ARENA = 5.0          # games of 'average scorer' mixed into each arena's own number
COLS = ["game_id", "team_id", "home_team_id", "away_team_id", "is_field_goal", "is_made_shot", "text", "type_text", "shooter_player_id"]


def path(season: int) -> Path:
    return RAW / "espn_pbp" / f"play_by_play_{season}.parquet"


def download(season: int) -> Path | None:
    """The season's play-by-play, fetched again at most every REFRESH_H hours. None without pyarrow or without a file."""
    try:
        import pyarrow  # noqa: F401
    except ImportError:
        print("shot zones: pyarrow is not installed in this run yet")
        return None
    import requests
    f = path(season)
    if f.exists() and time.time() - f.stat().st_mtime < REFRESH_H * 3600:
        return f
    ensure(f.parent)
    try:
        with requests.get(URL.format(season=season), stream=True, timeout=120) as r:
            r.raise_for_status()
            tmp = f.with_suffix(".part")
            with tmp.open("wb") as o:
                for c in r.iter_content(1 << 20):
                    o.write(c)
            tmp.replace(f)
    except Exception as e:  # noqa: BLE001  an older copy is fine
        print(f"shot zones: download failed: {type(e).__name__}: {str(e)[:100]}")
    return f if f.exists() else None


def shots(f: Path) -> pd.DataFrame:
    """One row per two-point shot: game, side, shooter, at the rim or not, made or not."""
    import pyarrow.parquet as pq
    d = pq.ParquetFile(f).read(columns=COLS).to_pandas()
    d = d[d.is_field_goal.fillna(False).astype(bool) & ~d.text.fillna("").str.lower().str.contains("three point")]
    side = np.where(d.team_id == d.home_team_id, "home", np.where(d.team_id == d.away_team_id, "away", ""))
    x = pd.DataFrame({"game_id": d.game_id, "side": side, "team_id": d.team_id, "athlete_id": d.shooter_player_id,
                      "rim": d.type_text.isin(["LayUpShot", "DunkShot", "TipShot"]).astype(int), "made": d.is_made_shot.fillna(False).astype(int)})
    x["rima"], x["rimm"], x["mida"], x["midm"] = x.rim, x.rim * x.made, 1 - x.rim, (1 - x.rim) * x.made
    return x[x.side != ""]


Z = ["rimm", "rima", "midm", "mida"]


def per_game(x: pd.DataFrame, g: pd.DataFrame) -> pd.DataFrame:
    """Box-scored games with their zone counts; games whose twos don't match the box score within 10% are dropped."""
    s = x.groupby(["game_id", "side"])[Z].sum().unstack("side", fill_value=0)
    s.columns = [f"{side}_{c}" for c, side in s.columns]
    q = g.merge(s.reset_index(), on="game_id")
    ok = np.ones(len(q), bool)
    for side in ("home", "away"):
        two = q[f"{side}_fga"] - q[f"{side}_fg3a"]
        ok &= ((q[f"{side}_rima"] + q[f"{side}_mida"] - two).abs() <= .1 * two).to_numpy()
    return q[ok]


def _fit(g: pd.DataFrame, teams: np.ndarray, made: str, of: tuple[str, ...], arena: float | None) -> tuple[np.ndarray, np.ndarray]:
    """made / of for each offense and each defense against an average opponent, in an average arena."""
    ix, n = {t: i for i, t in enumerate(teams)}, len(teams)
    num = np.concatenate([g[f"{s}_{made}"] for s in ("home", "away")]).astype(float)
    den = np.concatenate([sum(g[f"{s}_{c}"] for c in of) for s in ("home", "away")]).astype(float)
    h, a, ntl = g.home_id.map(ix).to_numpy(), g.away_id.map(ix).to_numpy(), g.neutral.to_numpy(bool)
    o, d, site, at = np.r_[h, a], np.r_[a, h], np.r_[np.where(ntl, 0, 1), np.where(ntl, 0, -1)], np.r_[h, h]
    k = 3 if arena else 2
    X, r = np.zeros((len(o), k * n + 1)), np.arange(len(o))
    X[r, o], X[r, n + d], X[:, -1] = 1, 1, site
    if arena:
        X[r[site != 0], 2 * n + at[site != 0]] = 1
    ok = den > 0
    X, num, den = X[ok], num[ok], den[ok]
    mu, w = num.sum() / den.sum(), den / den.mean()
    A, i = X.T @ (X * w[:, None]), np.arange(k * n)
    A[i, i] += np.r_[np.full(2 * n, RIDGE), np.full(n if arena else 0, arena or 0)]
    A[-1, -1] += 1e-6
    b = np.linalg.solve(A, X.T @ (w * (num / den - mu)))
    return 100 * (mu + b[:n]), 100 * (mu + b[n:2 * n])


def team_zones(q: pd.DataFrame, t: pd.DataFrame) -> pd.DataFrame:
    """Columns to add to stats.csv. q = per_game, t = team_rows (for the three-point share and percentage). Shares of the three zones add to 100."""
    teams = t.team_id.to_numpy()
    q = q[q.home_id.isin(teams) & q.away_id.isin(teams)]
    out = pd.DataFrame({"team_id": teams})
    split = _fit(q, teams, "rima", ("rima", "mida"), ARENA)                 # share of twos at the rim
    for s, p in zip("od", split):
        twos = 100 - t[f"{s}_r3a"].to_numpy()
        out[f"{s}_rim"], out[f"{s}_mid"] = twos * p / 100, twos * (100 - p) / 100
    for z in ("rim", "mid"):
        for s, p in zip("od", _fit(q, teams, z + "m", (z + "a",), None)):
            out[f"{s}_{z}fg"] = p
    avg = {z: out[[f"o_{z}fg", f"d_{z}fg"]].to_numpy().mean() for z in ("rim", "mid")} | {"3": t[["o_fg3", "d_fg3"]].to_numpy().mean()}
    for s in "od":                                                          # eFG% an average team would get from these shots
        out[f"{s}_mix"] = (out[f"{s}_rim"] * avg["rim"] + out[f"{s}_mid"] * avg["mid"] + 1.5 * t[f"{s}_r3a"].to_numpy() * avg["3"]) / 100
        for c in ("rim", "mid"):
            out[f"{s}_{c}_rk"] = out[f"{s}_{c}"].rank(ascending=False, method="min")                     # 1st = most, both ways
        for c in ("rimfg", "midfg", "mix"):
            out[f"{s}_{c}_rk"] = out[f"{s}_{c}"].rank(ascending=s == "d", method="min")                  # 1st = best
    return out


def player_zones(x: pd.DataFrame) -> pd.DataFrame:
    p = x.dropna(subset=["athlete_id"])
    return p.groupby(["team_id", p.athlete_id.astype("int64")])[Z].sum().reset_index()
