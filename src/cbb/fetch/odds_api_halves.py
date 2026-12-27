"""One-off check (Dec 26, 2026; Kyle): do NY books' first-half lines and team totals exist for college games in The Odds API's
history, how early, and at what odds? Decides whether a month of the $119 plan is worth it.

Per game and moment: /historical/sports/basketball_ncaab/events/{id}/odds, 10 credits per market RETURNED (empty answers are free);
the usual 10 books = 1 region; markets spreads_h1, totals_h1, team_totals = 30 credits at most a look.
Reads data/external/oddsapi_halves/plan.csv (scripts/halves_plan.py), writes lines.csv, status.csv and progress.txt there. Resumable.
Hard stops: CAP credits spent in all, FLOOR credits left on the account, or any look costing more than 30.
The key (ODDS_API_KEY) is never printed, nor any URL or error text that could hold it.
"""
from __future__ import annotations

import os
import time

import pandas as pd

from cbb.fetch.odds_api import BOOKS, SPORT
from cbb.paths import EXTERNAL

BASE = f"https://api.the-odds-api.com/v4/historical/sports/{SPORT}/events"
MARKETS = ("spreads_h1", "totals_h1", "team_totals")
DIR = EXTERNAL / "oddsapi_halves"
CAP, FLOOR, MAX_COST = 1200, 1000, 30          # the live loop needs ~110 a day to the Dec 31, 7 pm ET reset
COLS = ["n", "game_id", "hours_before", "kind", "date_req", "snapshot_ts", "book_key", "market", "last_update", "name", "description", "point", "price"]


def flatten(p, body: dict) -> list[dict]:
    e = body.get("data") or {}
    return [{"n": p.n, "game_id": p.game_id, "hours_before": p.hours_before, "kind": p.kind, "date_req": p.date_req, "snapshot_ts": body.get("timestamp"),
             "book_key": b["key"], "market": m["key"], "last_update": m.get("last_update"), "name": o.get("name"), "description": o.get("description"),
             "point": o.get("point"), "price": o.get("price")}
            for b in e.get("bookmakers", []) for m in b.get("markets", []) for o in m.get("outcomes", [])]


def main() -> int:
    import requests
    key = os.environ.get("ODDS_API_KEY", "").strip()
    if not key:
        print("no ODDS_API_KEY")
        return 1
    plan = pd.read_csv(DIR / "plan.csv")
    sf, lf = DIR / "status.csv", DIR / "lines.csv"
    status = pd.read_csv(sf).to_dict("records") if sf.exists() else []
    lines = pd.read_csv(lf).to_dict("records") if lf.exists() else []
    done, stop = {s["n"] for s in status}, ""
    try:      # what's left before spending anything (free call)
        r = requests.get("https://api.the-odds-api.com/v4/sports/", params={"apiKey": key}, timeout=30)
        left = int(float(r.headers.get("x-requests-remaining") or 0))
    except (requests.RequestException, ValueError):
        left = 0
    for p in plan[~plan.n.isin(done)].itertuples():
        spent = sum(s["cost"] for s in status)
        if spent + MAX_COST > CAP:
            stop = f"cap reached: {spent} of {CAP} credits"
            break
        if left - MAX_COST < FLOOR:
            stop = f"{left} credits left on the account (floor {FLOOR})"
            break
        r = None
        for attempt in range(4):
            try:
                r = requests.get(f"{BASE}/{p.event_id}/odds", timeout=60, params={
                    "apiKey": key, "bookmakers": ",".join(BOOKS), "markets": ",".join(MARKETS), "oddsFormat": "american", "dateFormat": "iso", "date": p.date_req})
            except requests.RequestException as e:
                print(f"request failed ({type(e).__name__}), retrying")
                r = None
            if r is not None and r.status_code != 429:
                break
            time.sleep(5 * (attempt + 1))
        if r is None or r.status_code == 429:
            stop = "repeated request failures"
            break
        if r.status_code not in (200, 404, 422):      # 404 / 422: this game or moment isn't in their history; note it and go on
            stop = f"HTTP {r.status_code}"
            break
        cost = int(float(r.headers.get("x-requests-last") or 0))
        left = int(float(r.headers.get("x-requests-remaining") or left))
        new = flatten(p, r.json()) if r.status_code == 200 else []
        lines += new
        status.append({"n": p.n, "game_id": p.game_id, "hours_before": p.hours_before, "kind": p.kind, "http": r.status_code, "cost": cost, "credits_left": left,
                       "books": len({x["book_key"] for x in new}), "markets": " ".join(sorted({x["market"] for x in new}))})
        if cost > MAX_COST:
            stop = f"a look cost {cost} (> {MAX_COST}): check the bookmakers parameter"
            break
        if len(status) >= 5 and all(s["http"] != 200 for s in status):
            stop = "the first 5 games aren't in their history under our ids"
            break
        time.sleep(0.3)
    pd.DataFrame(status).to_csv(sf, index=False)
    pd.DataFrame(lines, columns=COLS).to_csv(lf, index=False)
    msg = (f"{len(status)} of {len(plan)} looks done, {sum(s['cost'] for s in status)} credits spent, {left} left on the account"
           + (f"; stopped: {stop}" if stop else "; finished"))
    print(msg)
    (DIR / "progress.txt").write_text(msg + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
