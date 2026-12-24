"""Do some kinds of underdogs cover more? (Kyle, Dec 23, 2026: e.g. bottom-100 teams with one player doing most of the scoring.)
Run team_types_fit.py 2013 2019 and 2020 2026 first.   PYTHONPATH=src python scripts/team_types_eval.py"""
import numpy as np
import pandas as pd

el = pd.read_csv("data/processed/espn_lines.csv.gz", usecols=["game_id", "open_margin", "close_margin"])
tr = pd.read_csv("data/backtests/v1.csv.gz", usecols=["game_id", "line", "line_open"])


def load():
    d = pd.concat([pd.read_csv(f"data/interim/types_{a}.csv.gz") for a in ("2013_2019", "2020_2026")])
    d = d.merge(el, on="game_id", how="left").merge(tr, on="game_id", how="left")
    d = d[~d.game_id.isin(pd.read_csv("data/processed/line_conflicts.csv").game_id)]        # sources disagree on the favorite
    lone = d.close_margin.isna() & d.neutral.astype(bool); d.loc[lone, ["line", "line_open"]] = np.nan      # neutral, one source: can't check
    d["close"] = d.close_margin.fillna(d.line)
    # opener: ESPN's sportsbook opener where there is one, else the tracker's; drop suspect ones (moves > 6, zero, home/away swaps)
    def ok(o, c): return o.where((o != 0) & ((o - c).abs() <= 6) & ~(((o + c).abs() <= 1) & (o.abs() >= 1.5)))
    d["open"] = ok(d.open_margin, d.close).fillna(ok(d.line_open, d.close))
    d = d.dropna(subset=["close", "pred_margin"]); d = d[np.minimum(d.home_games, d.away_games) >= 4]
    rows = []
    for me, op, s in (("h", "a", 1), ("a", "h", -1)):
        x = pd.DataFrame({"game_id": d.game_id, "season": d.season, "date": d.date, "home": s, "neutral": d.neutral,
                          "pred": s * d.pred_margin, "close": s * d.close, "open": s * d.open, "margin": s * d.margin, "n_teams": d.n_teams})
        for c in ("rank", "net", "tempo", "top1", "top2", "top5min", "r3", "best", "carry", "star_out"):
            x[c] = d[f"{me}_{c}"].to_numpy(); x["opp_" + c] = d[f"{op}_{c}"].to_numpy()
        rows.append(x)
    x = pd.concat(rows, ignore_index=True)
    x["low100"] = x["rank"] > x.n_teams - 100; x["star_out"] = x.star_out.map({True: True, "True": True}).fillna(False).astype(bool)
    x["vs_close"] = x.margin - x.close; x["vs_open"] = x.margin - x.open; x["lv"] = x.close - x.open   # + = the line moved to this team
    x["edge"] = x.pred - x.open; x["edge_c"] = x.pred - x.close
    return x


def rec(r):
    w, l = int((r > 0).sum()), int((r < 0).sum())
    return f"{w}-{l} {100 * w / max(w + l, 1):.1f}%"


def line(lab, x, col):
    x = x.dropna(subset=[col]); n = len(x)
    if n < 5: return print(f"  {lab:46s} n={n}")
    r = x[col]
    print(f"  {lab:46s} n={n:6d}  {rec(r):>18s}  vs line {r.mean():+.2f} (+-{r.std() / n ** .5:.2f})" + (f"  line value {x.lv.mean():+.2f}" if col == "vs_open" else ""))


if __name__ == "__main__":
    x = load(); print("games with a close", len(x) // 2, " with an opener", int(x.open.notna().sum() / 2))
    halves = (("2013-19", x.season <= 2019), ("2020-26", x.season >= 2020))
    big = x.top1 >= .25
    print("\nQUESTION: bottom-100 underdogs by best scorer's share of the points")
    for nm, col, dog in (("all underdogs, at the close", "vs_close", x.close < 0), ("all underdogs, at the opener", "vs_open", x.open < 0),
                         ("model 3+ on the underdog, at the opener", "vs_open", (x.open < 0) & (x.edge >= 3)),
                         ("model 4+ on the underdog, at the opener", "vs_open", (x.open < 0) & (x.edge >= 4)),
                         ("5+ on the underdog, at the opener (the rule)", "vs_open", (x.open < 0) & (x.edge >= 5))):
        print(nm)
        for hl, h in halves + (("all", x.season > 0),):
            for lab, k in (("bottom 100, one big scorer (25%+)", x.low100 & big), ("bottom 100, no big scorer", x.low100 & ~big),
                           ("other teams, one big scorer", ~x.low100 & big), ("other teams, no big scorer", ~x.low100 & ~big)):
                line(f"{hl} {lab}", x[dog & h & k], col)
    print("\nSame, big scorer available (didn't miss the last game)")
    for lab, k in (("bottom 100, big scorer healthy", x.low100 & big & ~x.star_out), ("bottom 100, 28%+ scorer healthy", x.low100 & (x.top1 >= .28) & ~x.star_out), ("bottom 100, big scorer missed last game", x.low100 & big & x.star_out)):
        line("close: " + lab, x[(x.close < 0) & k], "vs_close"); line("open, model 3+: " + lab, x[(x.open < 0) & (x.edge >= 3) & k], "vs_open")

    print("\nSCREEN: every kind of underdog, top fifth of each trait vs the bottom fifth (all underdogs vs the close; model 3+ dogs vs the opener)")
    x["slow"], x["opp_slow"] = -x.tempo, -x.opp_tempo; x["bad"] = x["rank"] / x.n_teams; x["fav_good"] = -x["opp_rank"] / x.n_teams
    traits = {"top1": "one big scorer", "top2": "two big scorers", "best": "a strong best player (rating)", "carry": "best player far above teammates",
              "top5min": "short bench (top 5 play most)", "r3": "shoots lots of threes", "slow": "slow pace", "bad": "low ranked",
              "fav_good": "facing a highly ranked favorite", "opp_top1": "favorite leans on one scorer", "opp_top5min": "favorite has a short bench",
              "opp_r3": "favorite shoots lots of threes", "opp_slow": "favorite plays slow"}
    def cmp(q, col, c):
        q = q.dropna(subset=[c, col]); lo, hi = q[c].quantile([.2, .8]); H, L = q[q[c] >= hi][col], q[q[c] <= lo][col]
        return H, L, (H.mean() - L.mean()) / np.sqrt(H.var() / len(H) + L.var() / len(L))
    for c, lab in traits.items():
        out = []
        for hl, h in halves:
            H, L, t = cmp(x[(x.close < 0) & h], "vs_close", c); out.append(f"{hl}: high {rec(H).split()[1]} low {rec(L).split()[1]} diff {H.mean() - L.mean():+.2f} t {t:+.1f}")
        for hl, h in halves:
            H, L, t = cmp(x[(x.open < 0) & (x.edge >= 3) & h], "vs_open", c); out.append(f"3+ {hl}: high {rec(H)} low {rec(L)} t {t:+.1f}")
        print(f"  {lab:34s} " + " | ".join(out))
    print("\nBottom-100 dogs with a really good player (best rating in the top 15% of all teams' best players that day)")
    x["bestpct"] = x.groupby("date").best.rank(pct=True)
    for hl, h in halves:
        line(f"{hl} bottom 100, really good player", x[(x.close < 0) & h & x.low100 & (x.bestpct >= .6)], "vs_close"); line(f"{hl} bottom 100, carry top fifth", x[(x.close < 0) & h & x.low100 & (x.carry >= x.carry.quantile(.8))], "vs_close")
