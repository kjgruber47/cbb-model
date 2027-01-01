"""Backfill: every-book spreads at fixed times of day for past seasons, from The Odds API's
historical endpoint (Dec 16, 2026; for best-line / earliest-book / line-shopping tests).

Historical snapshot = the closest stored snapshot at or before `date`; cost 10 credits per
region per market. Same 10 books as the live pull (1 bookmaker group), spreads only = 10
credits a snapshot.

Plan: data/external/oddsapi_hist/plan.csv (built from the ESPN schedules): for each day with
games (and the day before), snapshots at 11:00, 17:00, 21:00 and 00:30 (next day) ET.
2025-26 first, then 2024-25: ~1,190 snapshots, ~11,900 credits. 2023-24 (added Dec 22) at 11:00, 17:00 and
21:00 ET only: ~460 snapshots, ~4,600 credits. 2022-23 and 2021-22 (added Jan 1, 2027) the same way: 878
snapshots, 8,780 credits; they ask for the whole 'us' region instead of our 10 books (see `query`).

Writes data/external/oddsapi_hist/{season}/{day}.csv.gz (the API's own team names; matched to
ESPN ids at analysis time) and status.csv (one row per finished snapshot), committing as it
goes. Resumable; stops at FLOOR credits left so the live loop keeps its share, and stops if a
snapshot ever costs more than 10. The key (ODDS_API_KEY) is never printed.
"""
from __future__ import annotations

import os
import time

import pandas as pd

from cbb.fetch.odds_api import BOOKS, NY_BOOKS, SPORT
from cbb.paths import EXTERNAL, ensure

URL = f"https://api.the-odds-api.com/v4/historical/sports/{SPORT}/odds/"
# Books licensed for mobile betting in NY that are gone now; they only show up in the seasons pulled by region (before 2023-24).
NY_BOOKS_EVER = {**NY_BOOKS, "pointsbetus": "PointsBet", "wynnbet": "WynnBET"}
DIR = EXTERNAL / "oddsapi_hist"
PLAN = DIR / "plan.csv"
STATUS = DIR / "status.csv"
# Leave this many credits for the live loop. Dec 2026: only ~1,000 were needed to the Jan 1 reset (~110 a day), and
# unused credits expire, so 2023-24 was bought with the rest (Kyle, Dec 22). Back to 5,000 from January.
FLOOR = 1500 if time.time() < 1798761600 else 5000          # 1798761600 = 2027-01-01T00:00Z
MAX_COST = 10
CHECK_AFTER = 6             # after this many snapshots of an older season (in one run) ...
CHECK_SHARE = 0.30          # ... stop if fewer than this share of its games have a DraftKings line (~90% from 2023-24 on)

COLS = ["date_req", "snapshot_ts", "event_id", "commence_time", "home_team", "away_team", "book_key",
        "book_update", "home_point", "home_price", "away_point", "away_price"]


def query(season: int) -> dict:
    """Which books to ask for. Before 2023-24 three of our ten weren't in the API yet (first seen: theScore / ESPN Bet Nov 2023,
    Bally Bet Nov 2024, Fanatics Dec 2024), so take the whole 'us' region: the same 10 credits, and it brings any other US book
    listed then (PointsBet and WynnBET were licensed in NY at the time)."""
    return {"regions": "us"} if int(season) < 2024 else {"bookmakers": ",".join(BOOKS)}


def flatten(date_req: str, body: dict) -> list[dict]:
    rows = []
    for e in body.get("data", []):
        for b in e.get("bookmakers", []):
            for m in b.get("markets", []):
                if m.get("key") != "spreads":
                    continue
                r = {"date_req": date_req, "snapshot_ts": body.get("timestamp"), "event_id": e["id"],
                     "commence_time": e["commence_time"], "home_team": e["home_team"],
                     "away_team": e["away_team"], "book_key": b["key"], "book_update": m.get("last_update")}
                for o in m.get("outcomes", []):
                    side = "home" if o["name"] == e["home_team"] else "away"
                    r[f"{side}_point"], r[f"{side}_price"] = o.get("point"), o.get("price")
                rows.append(r)
    return rows


def main(argv: list[str] | None = None) -> int:
    import argparse
    import requests
    ap = argparse.ArgumentParser()
    ap.add_argument("--minutes", type=float, default=45, help="stop after this long (resumable)")
    ap.add_argument("--max-snapshots", type=int, default=10_000)
    args = ap.parse_args(argv)
    key = os.environ.get("ODDS_API_KEY", "").strip()
    if not key:
        print("no ODDS_API_KEY")
        return 1
    plan = pd.read_csv(PLAN)
    done = set(pd.read_csv(STATUS).date_req) if STATUS.exists() else set()
    todo = plan[~plan.date_utc.isin(done)]
    print(f"{len(todo)} of {len(plan)} snapshots to go")
    end = time.time() + args.minutes * 60
    n, status_rows, stop, timeup = 0, [], "", False
    seen: dict = {}                                # season -> [snapshots, games listed, games with a DraftKings line]
    for (season, day), grp in todo.groupby(["season", "day"], sort=False):
        day_rows = []
        for d in grp.date_utc:
            if time.time() > end or n >= args.max_snapshots:
                timeup = True                      # not a stop: the next round carries on
                break
            for attempt in range(4):
                try:
                    r = requests.get(URL, params={"apiKey": key, **query(season),
                                                  "markets": "spreads", "oddsFormat": "american",
                                                  "dateFormat": "iso", "date": d}, timeout=60)
                except requests.RequestException as e:
                    print(f"request failed ({type(e).__name__}), retrying")   # never print the URL
                    time.sleep(5 * (attempt + 1))
                    continue
                if r.status_code == 429:
                    time.sleep(5 * (attempt + 1))
                    continue
                break
            else:
                stop = "repeated request failures"
                break
            if r.status_code != 200:
                try:
                    msg = str(r.json().get("message", ""))[:200]
                except Exception:
                    msg = ""
                stop = f"HTTP {r.status_code} {msg}"
                break
            cost = int(r.headers.get("x-requests-last") or 0)
            left = int(r.headers.get("x-requests-remaining") or 0)
            body = r.json()
            rows = flatten(d, body)
            day_rows += rows
            c = seen.setdefault(season, [0, 0, 0])
            c[0] += 1
            c[1] += len(body.get("data", []))
            c[2] += len({x["event_id"] for x in rows if x["book_key"] == "draftkings"})
            status_rows.append({"date_req": d, "season": season, "snapshot_ts": body.get("timestamp"),
                                "events": len(body.get("data", [])), "cost": cost, "credits_left": left})
            n += 1
            if cost > MAX_COST:
                stop = f"snapshot cost {cost} > {MAX_COST}: check the bookmakers parameter"
                break
            if left < FLOOR:
                stop = f"credits left {left} < floor {FLOOR}"
                break
            if int(season) < 2024 and c[0] == CHECK_AFTER and c[2] < CHECK_SHARE * max(c[1], 1):
                stop = f"{season}: only {c[2]} of {c[1]} games in the first {c[0]} snapshots have a DraftKings line"
                break
            time.sleep(0.3)
        if day_rows:
            ensure(DIR / str(season))
            f = DIR / str(season) / f"{day}.csv.gz"
            new = pd.DataFrame(day_rows, columns=COLS)
            if f.exists():
                new = pd.concat([pd.read_csv(f), new], ignore_index=True)
            new.to_csv(f, index=False, compression="gzip")
        if status_rows:
            st = pd.DataFrame(status_rows)
            if STATUS.exists():
                st = pd.concat([pd.read_csv(STATUS), st], ignore_index=True)
            st.to_csv(STATUS, index=False)
            status_rows = []
        if stop or timeup:
            break
    total_done = len(pd.read_csv(STATUS)) if STATUS.exists() else 0
    msg = f"took {n} snapshots this run; {total_done} of {len(plan)} done" + (f"; stopped: {stop}" if stop else "")
    print(msg)
    (DIR / "progress.txt").write_text(msg + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
