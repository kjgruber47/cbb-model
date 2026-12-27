"""Team ratings: offense, defense and tempo, fit by weighted ridge regression.

Efficiency model (points per 100 possessions), two rows per game:
    ppp_home = mu + O[home] - D[away] + hca * at_home
    ppp_away = mu + O[away] - D[home] - hca * at_home
Tempo model (possessions per 40 minutes), one row per game:
    tempo    = tmu + T[home] + T[away]

Each rating is pulled toward a prior (last season's rating, regressed toward
average) with a strength measured in games: lam=8 means the prior counts like
8 games of evidence. Games are weighted by recency and by possessions.

Prediction for a game:
    poss       = tmu + T[home] + T[away]
    home_pts   = poss * (mu + O[home] - D[away] + hca * at_home) / 100
    away_pts   = poss * (mu + O[away] - D[home] - hca * at_home) / 100
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from scipy import sparse


@dataclass
class Params:
    lam_eff: float = 3.0          # prior strength, in games, for O and D during the season
    lam_tempo: float = 3.0        # prior strength, in games, for T
    lam_final: float = 1.0        # light shrinkage for the season-end fit that seeds next season
    lam_mu: float = 200.0         # prior strength for the league average
    lam_hca: float = 1e7          # effectively fixed: early-season fits otherwise inflate it
    hca_prior: float = 2.2        # per side, points per 100 poss (about 3 pts total)
    recency_full: float = 40.0    # games this many days old or newer get full weight ...
    recency_floor: float = 1.0    # ... then weight falls linearly to this floor at 2x that age
    regress: float = 0.70         # share of last season's rating carried forward
    new_team_net: float = -14.0   # prior net rating for teams new to D-I
    blowout_cap: float | None = None  # cap |ppp_home - ppp_away| at this value
    # Overtime: P(OT) = ot_p0 * exp(-margin^2 / (2 * ot_scale^2)); an OT game averages
    # ot_periods extra 5-minute periods (each ~1/8 of a game's points). Fit on 2014-19.
    ot_p0: float = 0.086
    ot_scale: float = 11.44
    ot_periods: float = 1.23
    # Day-of-season drift in pace and efficiency (cbb.model.drift). Needs a 'dos'
    # column (days since the season opener) on the games passed to fit/predict.
    season_drift: bool = False
    # Added to the regulation total so it targets the typical (median) game, which
    # overtime pushes a little above regulation. Median of actual minus regulation
    # prediction on training seasons 2012-19 (with season_drift on).
    total_offset: float = 0.0
    # Non-conference home games (buy games, mostly): actual margins run larger than the
    # ratings predict, more so in mismatches. Calibrated as margin = int + slope * model
    # on training seasons; applied to non-neutral games flagged conference_game == False
    # within nc_home_days of the opener (needs 'conference_game' and 'dos' columns).
    nc_home_slope: float = 1.0
    nc_home_int: float = 0.0
    nc_home_days: float = 90.0
    # ---- v2 candidates (Dec 2026; all off by default = v1 behaviour) ----
    # Shooting luck: in the fit, remove this share of each side's 3-point (and free-throw)
    # makes above/below what the shooting team's own season-to-date rate predicts
    # (rates shrunk toward the league with luck_shrink_3 / luck_shrink_ft attempts).
    luck_3p: float = 0.0
    luck_ft: float = 0.0
    luck_shrink_3: float = 250.0
    luck_shrink_ft: float = 100.0
    # Rest: points of margin lost by a team playing on the day after a game (needs
    # 'home_rest' / 'away_rest' columns, days since each team's previous game).
    rest_b2b: float = 0.0
    # Tempo only (Dec 18, 2026; off by default): a game's weight in the tempo fit halves
    # every this many days, instead of recency_full / recency_floor. Efficiency unaffected.
    tempo_half_life: float | None = None
    # Garbage-time cut (Dec 21): games carry pre_* stats (cbb.build.garbage) counted up to the play
    # where the game was decided; the fit uses pre + garbage_w * (full - pre). None = off.
    garbage_w: float | None = None
    # Shot-zone luck (Dec 21): like luck_3p for two-point shots at the rim (layup/dunk/tip) and from
    # mid-range (other twos), from play-by-play counts (cbb.build.zones: {side}_rimm/rima/midm/mida).
    luck_rim: float = 0.0
    luck_mid: float = 0.0
    luck_shrink_rim: float = 250.0
    luck_shrink_mid: float = 250.0
    # Separate prior strength for defense (Dec 22; None = lam_eff for both). Games of evidence the prior counts for.
    lam_def: float | None = None
    # ---- v3 candidates (Dec 26, 2026 ratings audit; off by default) ----
    # Conference effects: each conference gets its own O and D shift, pulled toward 0 with this strength (games of evidence), so
    # non-league results move every team in the league. Needs Prior.conf (team id -> conference id). None = off.
    lam_conf: float | None = None
    # Correlation between the two teams' scoring misses in one game (hot rims, whistles, pace of scoring): the fit then trusts
    # the margin more than each side's points. 0 = off.
    rho_game: float = 0.0
    # Prior strength by roster continuity: a team's O and D prior counts for lam_eff * exp(lam_ret * z) games, z = (share of last
    # season's minutes returning - 0.56) / 0.18, held to [-3, 2.5]; teams without a prior season get z = -3. Needs Prior.ret. 0 = off.
    lam_ret: float = 0.0
    # Home court follows the league slowly: next season's fixed value = (1 - hca_learn) x this one + hca_learn x what this season's
    # games say (used by the season roll-over, cbb.evaluate.backtest.run). 0 = the constant hca_prior.
    hca_learn: float = 0.0


def drift_terms(games: pd.DataFrame, p: Params) -> tuple[np.ndarray, np.ndarray]:
    """Expected pace (poss/40) and efficiency (pts/100) offsets for each game's date."""
    if not p.season_drift or "dos" not in games or len(games) == 0:
        return np.zeros(len(games)), np.zeros(len(games))
    from cbb.model.drift import terms
    return terms(games.dos.to_numpy())


@dataclass
class Ratings:
    teams: np.ndarray                     # team ids, index order of O, D, T
    O: np.ndarray
    D: np.ndarray
    T: np.ndarray
    mu: float
    hca: float
    tmu: float
    games: np.ndarray = field(default=None)  # games played per team

    def table(self) -> pd.DataFrame:
        return pd.DataFrame({
            "team_id": self.teams, "off": self.O, "def": self.D, "net": self.O + self.D,
            "tempo": self.tmu + self.T,  # possessions per 40 vs an average opponent
            "games": self.games.astype(int),
        })

    def lookup(self) -> dict:
        return {t: i for i, t in enumerate(self.teams)}


@dataclass
class Prior:
    """Starting values for a season. Missing teams get new-team defaults."""
    O: dict
    D: dict
    T: dict
    mu: float
    tmu: float
    hca: float
    conf: dict | None = None               # team id -> conference id this season (for Params.lam_conf)
    ret: dict | None = None                # team id -> share of last season's minutes returning (for Params.lam_ret)

    @classmethod
    def flat(cls, mu: float = 103.0, tmu: float = 68.0, hca: float = 1.6) -> "Prior":
        return cls({}, {}, {}, mu, tmu, hca)

    @classmethod
    def from_ratings(cls, r: Ratings, p: Params) -> "Prior":
        k = p.regress
        return cls(
            O=dict(zip(r.teams, k * r.O)), D=dict(zip(r.teams, k * r.D)), T=dict(zip(r.teams, k * r.T)),
            mu=r.mu, tmu=r.tmu, hca=r.hca,
        )

    def vectors(self, teams: np.ndarray, p: Params):
        half = p.new_team_net / 2
        O = np.array([self.O.get(t, half) for t in teams])
        D = np.array([self.D.get(t, half) for t in teams])
        T = np.array([self.T.get(t, 0.0) for t in teams])
        return O, D, T


def recency_weights(days_ago: np.ndarray, full: float, floor: float) -> np.ndarray:
    """Torvik-style: 1.0 up to `full` days old, then linear down to `floor` at 2*full days."""
    if floor >= 1.0:
        return np.ones_like(days_ago, dtype=float)
    slope = (1.0 - floor) / full
    return np.clip(1.0 - slope * (days_ago - full), floor, 1.0)


def _rates(games: pd.DataFrame, made: str, att: str, n: int, hi, ai, shrink: float, side: str):
    """Season-to-date shooting rate per team (both sides of its games), shrunk to the league,
    plus the league's home/away split for `side` (shooting better at home is not luck)."""
    hm, ha = games[f"home_{made}"].to_numpy(), games[f"home_{att}"].to_numpy()
    am, aa = games[f"away_{made}"].to_numpy(), games[f"away_{att}"].to_numpy()
    m = np.bincount(hi, hm, n) + np.bincount(ai, am, n)
    a = np.bincount(hi, ha, n) + np.bincount(ai, aa, n)
    league = m.sum() / max(a.sum(), 1)
    site = (hm.sum() / max(ha.sum(), 1)) if side == "home" else (am.sum() / max(aa.sum(), 1))
    return (m + shrink * league) / (a + shrink) + (site - league)


def luck_adjust(games: pd.DataFrame, side: str, idx, n: int, p: "Params") -> np.ndarray:
    """Points to add to `side`'s score to remove p.luck_3p / p.luck_ft of its shooting luck:
    makes minus what its own (shrunk) season-to-date rate predicts on the attempts it took."""
    hi = games.home_id.map(games.attrs["idx"]).to_numpy()
    ai = games.away_id.map(games.attrs["idx"]).to_numpy()
    adj = np.zeros(len(games))
    if p.luck_3p:
        r3 = _rates(games, "fg3m", "fg3a", n, hi, ai, p.luck_shrink_3, side)
        luck = games[f"{side}_fg3m"].to_numpy() - r3[idx] * games[f"{side}_fg3a"].to_numpy()
        adj -= p.luck_3p * 3 * luck
    for share, made, att, shrink in ((p.luck_rim, "rimm", "rima", p.luck_shrink_rim),
                                     (p.luck_mid, "midm", "mida", p.luck_shrink_mid)):
        if share and f"home_{att}" in games:
            r = _rates(games, made, att, n, hi, ai, shrink, side)
            luck = games[f"{side}_{made}"].to_numpy() - r[idx] * games[f"{side}_{att}"].to_numpy()
            adj -= share * 2 * luck
    if p.luck_ft:
        rf = _rates(games, "ftm", "fta", n, hi, ai, p.luck_shrink_ft, side)
        luck = games[f"{side}_ftm"].to_numpy() - rf[idx] * games[f"{side}_fta"].to_numpy()
        adj -= p.luck_ft * luck
    return adj


GARBAGE_STATS = ["pts", "fga", "fg3a", "fg3m", "fgm", "fta", "ftm", "oreb", "tov"]


def garbage_view(games: pd.DataFrame, w: float) -> pd.DataFrame:
    """Box stats for the fit with garbage time cut (w=0) or down-weighted (0<w<1): for decided games,
    pre + w * (full - pre); possessions and minutes follow."""
    g = games
    cut = g.cut_min.notna() & (g.cut_min < g.minutes)
    if not cut.any():
        return g
    g = g.copy()
    num = [c for c in g.columns if c in ("minutes", "poss") or any(
        c == f"{s}_{x}" for s in ("home", "away") for x in GARBAGE_STATS)]
    g[num] = g[num].astype(float)
    for side in ("home", "away"):
        for s in GARBAGE_STATS:
            full, pre = f"{side}_{s}", f"pre_{side}_{s}"
            if full not in g or pre not in g:
                continue
            pv = g.loc[cut, pre].clip(upper=g.loc[cut, full])
            g.loc[cut, full] = pv + w * (g.loc[cut, full] - pv)
    poss_h = g.home_fga - g.home_oreb + g.home_tov + 0.475 * g.home_fta
    poss_a = g.away_fga - g.away_oreb + g.away_tov + 0.475 * g.away_fta
    g.loc[cut, "poss"] = ((poss_h + poss_a) / 2)[cut].clip(lower=5)
    g.loc[cut, "minutes"] = g.loc[cut, "cut_min"] + w * (g.loc[cut, "minutes"] - g.loc[cut, "cut_min"])
    return g


def fit(games: pd.DataFrame, teams: np.ndarray, prior: Prior, p: Params,
        as_of: pd.Timestamp | None = None) -> Ratings:
    """Fit ratings from `games` (D-I vs D-I, completed, before the prediction date)."""
    n = len(teams)
    idx = {t: i for i, t in enumerate(teams)}
    pO, pD, pT = prior.vectors(teams, p)

    if len(games) == 0:
        return Ratings(teams, pO, pD, pT, prior.mu, prior.hca, prior.tmu, np.zeros(n))

    games = games.copy()
    if p.garbage_w is not None and "cut_min" in games:
        games = garbage_view(games, p.garbage_w)
    games.attrs["idx"] = idx
    hi = games.home_id.map(idx).to_numpy()
    ai = games.away_id.map(idx).to_numpy()
    at_home = (~games.neutral.to_numpy()).astype(float)
    poss = games.poss.to_numpy()
    t_adj, e_adj = drift_terms(games, p)
    home_pts = games.home_pts.to_numpy().astype(float)
    away_pts = games.away_pts.to_numpy().astype(float)
    if (p.luck_3p or p.luck_ft or p.luck_rim or p.luck_mid) and "home_fg3a" in games:
        home_pts = home_pts + luck_adjust(games, "home", hi, n, p)
        away_pts = away_pts + luck_adjust(games, "away", ai, n, p)
    ppp_h = 100 * home_pts / poss - e_adj
    ppp_a = 100 * away_pts / poss - e_adj
    if p.blowout_cap:
        mid = (ppp_h + ppp_a) / 2
        gap = np.clip(ppp_h - ppp_a, -p.blowout_cap, p.blowout_cap)
        ppp_h, ppp_a = mid + gap / 2, mid - gap / 2

    as_of = as_of if as_of is not None else games.date.max() + pd.Timedelta(days=1)
    days_ago = (as_of - games.date).dt.days.to_numpy().astype(float)
    w_game = recency_weights(days_ago, p.recency_full, p.recency_floor)
    w_eff = w_game * poss / 68.0

    # ---- efficiency: params = [mu, hca, O_0..O_n-1, D_0..D_n-1]
    m = len(games)
    rows = np.arange(2 * m)
    off_team = np.concatenate([hi, ai])
    def_team = np.concatenate([ai, hi])
    hsign = np.concatenate([at_home, -at_home])
    y = np.concatenate([ppp_h, ppp_a])
    w = np.concatenate([w_eff, w_eff])

    k = 2 + 2 * n
    X = sparse.csr_matrix(
        (np.concatenate([np.ones(2 * m), hsign, np.ones(2 * m), -np.ones(2 * m)]),
         (np.concatenate([rows, rows, rows, rows]),
          np.concatenate([np.zeros(2 * m, int), np.ones(2 * m, int), 2 + off_team, 2 + n + def_team]))),
        shape=(2 * m, k),
    )
    lam_def = p.lam_eff if p.lam_def is None else p.lam_def
    trust = np.ones(n)
    if p.lam_ret and prior.ret is not None:
        trust = np.exp(p.lam_ret * np.clip([(prior.ret[t] - 0.56) / 0.18 if t in prior.ret else -3.0 for t in teams], -3.0, 2.5))
    lam = np.concatenate([[p.lam_mu, p.lam_hca], p.lam_eff * trust, lam_def * trust])
    prior_vec = np.concatenate([[prior.mu, prior.hca], pO, pD])
    ci, nc = None, 0
    if p.lam_conf is not None and prior.conf:
        ids = sorted({prior.conf[t] for t in teams if t in prior.conf})
        ci = np.array([ids.index(prior.conf[t]) if t in prior.conf else -1 for t in teams])
        nc = len(ids)
        Z = sparse.csr_matrix((np.ones((ci >= 0).sum()), (np.flatnonzero(ci >= 0), ci[ci >= 0])), shape=(n, nc))
        X = sparse.hstack([X, X[:, 2:2 + n] @ Z, X[:, 2 + n:] @ Z]).tocsr()
        lam = np.concatenate([lam, np.full(2 * nc, p.lam_conf)])
        prior_vec = np.concatenate([prior_vec, np.zeros(2 * nc)])
    if p.rho_game:                       # rows h, a -> (h + a) and (h - a), each scaled to unit noise
        cs, cd = 1 / np.sqrt(2 * (1 + p.rho_game)), 1 / np.sqrt(2 * (1 - p.rho_game))
        Xh, Xa, yh, ya = X[:m], X[m:], y[:m], y[m:]
        X = sparse.vstack([(Xh + Xa) * cs, (Xh - Xa) * cd]).tocsr()
        y = np.concatenate([(yh + ya) * cs, (yh - ya) * cd])
    XtW = X.T.multiply(w)
    A = (XtW @ X).toarray() + np.diag(lam)
    b = XtW @ y + lam * prior_vec
    beta = np.linalg.solve(A, b)
    mu, hca, O, D = beta[0], beta[1], beta[2:2 + n], beta[2 + n:2 + 2 * n]
    if nc:
        in_c = ci >= 0
        O, D = O.copy(), D.copy()
        O[in_c] += beta[2 + 2 * n:2 + 2 * n + nc][ci[in_c]]
        D[in_c] += beta[2 + 2 * n + nc:][ci[in_c]]

    # ---- tempo: params = [tmu, T_0..T_n-1]
    tempo = 40 * poss / games.minutes.to_numpy() - t_adj
    Xt = sparse.csr_matrix(
        (np.concatenate([np.ones(m), np.ones(m), np.ones(m)]),
         (np.concatenate([np.arange(m)] * 3), np.concatenate([np.zeros(m, int), 1 + hi, 1 + ai]))),
        shape=(m, 1 + n),
    )
    lam_t = np.concatenate([[p.lam_mu], np.full(n, p.lam_tempo)])
    prior_t = np.concatenate([[prior.tmu], pT])
    w_tempo = w_game if p.tempo_half_life is None else 0.5 ** (days_ago / p.tempo_half_life)
    XtWt = Xt.T.multiply(w_tempo)
    At = (XtWt @ Xt).toarray() + np.diag(lam_t)
    bt = XtWt @ tempo + lam_t * prior_t
    bt_ = np.linalg.solve(At, bt)
    tmu, T = bt_[0], bt_[1:]

    played = np.bincount(np.concatenate([hi, ai]), minlength=n)
    return Ratings(teams, O, D, T, mu, hca, tmu, played)


def predict(r: Ratings, games: pd.DataFrame, p: Params | None = None) -> pd.DataFrame:
    """Expected possessions, points, margin and regulation total for each game."""
    p = p or Params()
    idx = r.lookup()
    hi = games.home_id.map(idx)
    ai = games.away_id.map(idx)
    ok = hi.notna() & ai.notna()
    hi = hi.fillna(0).astype(int).to_numpy()
    ai = ai.fillna(0).astype(int).to_numpy()
    at_home = (~games.neutral.to_numpy()).astype(float)
    t_adj, e_adj = drift_terms(games, p)
    poss = r.tmu + r.T[hi] + r.T[ai] + t_adj
    home_ppp = r.mu + r.O[hi] - r.D[ai] + r.hca * at_home + e_adj
    away_ppp = r.mu + r.O[ai] - r.D[hi] - r.hca * at_home + e_adj
    out = pd.DataFrame({
        "game_id": games.game_id.to_numpy(),
        "pred_poss": poss,
        "pred_home_pts": poss * home_ppp / 100,
        "pred_away_pts": poss * away_ppp / 100,
        "home_games": r.games[hi], "away_games": r.games[ai],
    })
    out["pred_margin"] = out.pred_home_pts - out.pred_away_pts
    if (p.nc_home_slope != 1.0 or p.nc_home_int != 0.0) and {"conference_game", "dos"} <= set(games):
        nc = ((games.conference_game == False).to_numpy() & (at_home == 1)  # noqa: E712
              & (games.dos.to_numpy() < p.nc_home_days))
        m = out.pred_margin.to_numpy()
        delta = np.where(nc, p.nc_home_int + (p.nc_home_slope - 1.0) * m, 0.0)
        out["pred_home_pts"] += delta / 2   # margin moves; total unchanged
        out["pred_away_pts"] -= delta / 2
        out["pred_margin"] = m + delta
    if p.rest_b2b and {"home_rest", "away_rest"} <= set(games):
        hb = (games.home_rest.to_numpy() == 1).astype(float)
        ab = (games.away_rest.to_numpy() == 1).astype(float)
        delta = p.rest_b2b * (ab - hb)
        out["pred_home_pts"] += delta / 2
        out["pred_away_pts"] -= delta / 2
        out["pred_margin"] = out.pred_margin + delta
    # Expected overtime adds points (not margin) in games expected to be close.
    regulation = out.pred_home_pts + out.pred_away_pts
    # pred_total targets the typical game, which is what totals lines price: the
    # regulation total plus a small fixed offset (Params.total_offset). Adding the full
    # expected overtime (the mean) made it worse against lines (2020-26 backtest);
    # that mean is kept for reference only.
    out["pred_total"] = regulation + p.total_offset
    p_ot = p.ot_p0 * np.exp(-out.pred_margin ** 2 / (2 * p.ot_scale ** 2))
    out["p_ot"] = p_ot
    out["pred_total_with_ot"] = regulation * (1 + p_ot * p.ot_periods / 8)
    out.loc[~ok.to_numpy(), ["pred_margin", "pred_total"]] = np.nan
    return out
