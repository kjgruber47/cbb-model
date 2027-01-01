"""Every NY book (plus offshore books) from The Odds API, matched to ESPN game ids.

One call to /v4/sports/basketball_ncaab/odds returns every upcoming game. Cost (The Odds
API): with the bookmakers parameter, each group of up to 10 books counts as 1 region, and each
region costs 1 credit per market. Exactly 10 books x spreads, moneylines, totals = 3 credits a
pull; an 11th book would double it. Pulled once per snapshot-loop pass (every 30 min; every 10 min 4-10 pm ET since Jan 1, 2027: ~170 credits a day), skipped 1-8 am ET and when
no game tips in the next 48 h, and stopped entirely below RESERVE credits left.

Books kept (Dec 16, 2026):
  NY-licensed: DraftKings, FanDuel, BetMGM, Caesars, Fanatics, BetRivers, theScore Bet
  (formerly ESPN Bet), Bally Bet. Resorts World Bet (the 9th NY book) is not covered.
  Offshore (bettable on NY schools): MyBookie, BetOnline (trimmed Dec 16 to stay at 10 books).

Writes:
  data/live/books/YYYY-MM.csv   append-only, a row only when a book's numbers change
  data/live/books_latest.csv    every book's current numbers per game (overwritten each pull)
  data/live/oddsapi_status.txt  last pull, credits left, unmatched games
Numbers are from the ESPN home team's view (home_spread -4.5 = ESPN home team favored by 4.5),
matched by team name and tip time, so they line up with data/live/odds and predictions.
The API key comes from the ODDS_API_KEY secret and is never printed or written.
"""
from __future__ import annotations

import csv
import datetime as dt
import difflib
import os
import re

import pandas as pd

from cbb.paths import LIVE, ensure

SPORT = "basketball_ncaab"
URL = f"https://api.the-odds-api.com/v4/sports/{SPORT}/odds/"
MARKETS = "spreads,h2h,totals"
RESERVE = 3000           # stop pulling with fewer credits than this left ...
RESERVE_DEC = 200        # ... but not in Dec 2026: the rest went to the 2023-24 history (Kyle, Dec 22)


def reserve(now: dt.datetime) -> int:
    return RESERVE_DEC if (now.year, now.month) == (2026, 12) else RESERVE


QUIET_ET = range(1, 8)   # no pulls 1:00-7:59 am ET (lines barely move)

NY_BOOKS = {
    "draftkings": "DraftKings", "fanduel": "FanDuel", "betmgm": "BetMGM",
    "williamhill_us": "Caesars", "fanatics": "Fanatics", "betrivers": "BetRivers",
    "espnbet": "theScore Bet", "ballybet": "Bally Bet",
}
OFFSHORE_BOOKS = {"mybookieag": "MyBookie", "betonlineag": "BetOnline"}
BOOKS = {**NY_BOOKS, **OFFSHORE_BOOKS}
assert len(BOOKS) <= 10, "11+ books bills as 2 regions: double the credits"

VALUES = ["home_spread", "home_spread_price", "away_spread_price", "home_ml", "away_ml",
          "total", "over_price", "under_price"]
FIELDS = ["snapshot_utc", "game_id", "event_id", "commence_utc", "home_id", "away_id", "home", "away",
          "book_key", "book", "ny", "book_update"] + VALUES
STATUS = LIVE / "oddsapi_status.txt"


def _norm(name: str) -> str:
    s = name.lower().replace("&", "and").replace("'", "").replace("’", "")
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _sim(a: str, b: str) -> float:
    a, b = _norm(a), _norm(b)
    if a == b:
        return 1.0
    r = difflib.SequenceMatcher(None, a, b).ratio()
    # Same mascot (last word) is strong evidence; different mascots is strong evidence against.
    if a.split()[-1:] == b.split()[-1:]:
        r += 0.15
    return min(r, 1.0)


def match(events: list[dict], slate: pd.DataFrame) -> dict[str, tuple[str, bool]]:
    """event id -> (ESPN game_id, odds_home_is_espn_home). Candidates tip within 3 h of the
    event's commence time; the best name match wins if clearly good and clearly best."""
    slate = slate.copy()
    slate["t"] = pd.to_datetime(slate.start_utc, utc=True)
    out = {}
    for e in events:
        t = pd.Timestamp(e["commence_time"])
        c = slate[(slate.t - t).abs() <= pd.Timedelta(hours=3)]
        scored = []
        for r in c.itertuples():
            same = _sim(e["home_team"], r.home) + _sim(e["away_team"], r.away)
            swap = _sim(e["home_team"], r.away) + _sim(e["away_team"], r.home)
            scored.append((max(same, swap), str(r.game_id), same >= swap))
        scored.sort(reverse=True)
        if scored and scored[0][0] >= 1.3 and (len(scored) == 1 or scored[0][0] - scored[1][0] >= 0.2):
            out[e["id"]] = (scored[0][1], scored[0][2])
    return out


def rows_for(events: list[dict], matched: dict, slate: pd.DataFrame, snap: str) -> list[dict]:
    games = slate.assign(game_id=slate.game_id.astype(str)).set_index("game_id")
    rows = []
    for e in events:
        if e["id"] not in matched:
            continue
        gid, _ = matched[e["id"]]
        g = games.loc[gid]
        # Which API team name is the ESPN home team (outcomes are listed by team name).
        h_name = e["home_team"] if matched[e["id"]][1] else e["away_team"]
        for b in e.get("bookmakers", []):
            if b["key"] not in BOOKS:
                continue
            r = {"snapshot_utc": snap, "game_id": gid, "event_id": e["id"], "commence_utc": e["commence_time"],
                 "home_id": g.home_id, "away_id": g.away_id, "home": g.home, "away": g.away,
                 "book_key": b["key"], "book": BOOKS[b["key"]], "ny": b["key"] in NY_BOOKS,
                 "book_update": b.get("last_update")}
            for m in b.get("markets", []):
                oc = m.get("outcomes", [])
                if m["key"] == "spreads":
                    for o in oc:
                        if o["name"] == h_name:
                            r["home_spread"], r["home_spread_price"] = o.get("point"), o.get("price")
                        else:
                            r["away_spread_price"] = o.get("price")
                elif m["key"] == "h2h":
                    for o in oc:
                        r["home_ml" if o["name"] == h_name else "away_ml"] = o.get("price")
                elif m["key"] == "totals":
                    for o in oc:
                        if o["name"] == "Over":
                            r["total"], r["over_price"] = o.get("point"), o.get("price")
                        elif o["name"] == "Under":
                            r["under_price"] = o.get("price")
            rows.append(r)
    return rows


def _last_values(path) -> dict:
    if not path.exists():
        return {}
    old = pd.read_csv(path, dtype={"game_id": str})
    last = old.groupby(["game_id", "book_key"]).tail(1)
    return {(r.game_id, r.book_key): tuple(getattr(r, v) for v in VALUES) for r in last.itertuples()}


def _same(a, b) -> bool:
    return all((pd.isna(x) and pd.isna(y)) or (not pd.isna(x) and not pd.isna(y) and float(x) == float(y))
               for x, y in zip(a, b))


def save(rows: list[dict], snap: str) -> int:
    ensure(LIVE / "books")
    path = LIVE / "books" / f"{snap[:7]}.csv"
    last = _last_values(path)
    new = [r for r in rows
           if not ((r["game_id"], r["book_key"]) in last
                   and _same(last[(r["game_id"], r["book_key"])], tuple(r.get(v) for v in VALUES)))]
    if new:
        fresh = not path.exists()
        with path.open("a", newline="") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
            if fresh:
                w.writeheader()
            w.writerows(new)
    pd.DataFrame(rows, columns=FIELDS).to_csv(LIVE / "books_latest.csv", index=False)
    return len(new)


def _status(lines: list[str]) -> None:
    STATUS.write_text("\n".join(lines) + "\n")


def _previous_remaining(now: dt.datetime) -> int | None:
    """Credits left after the last pull, or None if that was before the monthly reset (1st, 00:00 UTC):
    without that check a pull stopped by the reserve would never start again."""
    if STATUS.exists():
        text = STATUS.read_text()
        m, d = re.search(r"credits remaining: (\d+)", text), re.search(r"last pull: (\d{4}-\d{2})", text)
        if m and d and d.group(1) == now.strftime("%Y-%m"):
            return int(m.group(1))
    return None


def _free_check(key: str, requests) -> int | None:
    """Credits left right now, from the /sports list (free). Used only when the last count was under the reserve, so a
    reset that comes late on the 1st, or a plan change, can't leave the pulls switched off for the month."""
    try:
        r = requests.get("https://api.the-odds-api.com/v4/sports/", params={"apiKey": key}, timeout=30)
        return int(float(r.headers["x-requests-remaining"])) if r.status_code == 200 else None
    except (requests.RequestException, KeyError, ValueError):     # never print the error: its URL has the key
        return None


def main(argv: list[str] | None = None) -> int:
    import argparse
    import requests
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="pull even in quiet hours")
    args = ap.parse_args(argv)
    key = os.environ.get("ODDS_API_KEY", "").strip()
    if not key:
        print("odds api: no ODDS_API_KEY, skipped")
        return 0
    now = dt.datetime.now(dt.timezone.utc)
    snap = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    et_hour = pd.Timestamp(now).tz_convert("America/New_York").hour
    if et_hour in QUIET_ET and not args.force:
        print("odds api: quiet hours, skipped")
        return 0
    left = _previous_remaining(now)
    if left is not None and left < reserve(now):
        left = _free_check(key, requests) or left      # the count may have been reset (or topped up) since
        if left < reserve(now):
            print(f"odds api: {left} credits left (< {reserve(now)} reserve), skipped")
            return 0
    slate_f = LIVE / "slate_latest.csv"
    slate = pd.read_csv(slate_f, dtype={"game_id": str}) if slate_f.exists() else pd.DataFrame()
    if len(slate):
        t = pd.to_datetime(slate.start_utc, utc=True)
        slate = slate[(t > pd.Timestamp(now) - pd.Timedelta(hours=1)) & (slate.status == "STATUS_SCHEDULED")]
    if not len(slate):
        print("odds api: no scheduled games on the slate, skipped")
        return 0
    params = {"apiKey": key, "bookmakers": ",".join(BOOKS), "markets": MARKETS, "oddsFormat": "american",
              "dateFormat": "iso",
              "commenceTimeTo": (now + dt.timedelta(hours=48)).strftime("%Y-%m-%dT%H:%M:%SZ")}
    try:
        r = requests.get(URL, params=params, timeout=30)
    except requests.RequestException as e:
        print(f"odds api: request failed ({type(e).__name__})")   # never print the URL: it has the key
        return 0
    if r.status_code != 200:
        msg = ""
        try:
            msg = str(r.json().get("message", ""))[:200]
        except Exception:
            pass
        print(f"odds api: HTTP {r.status_code} {msg}")
        _status([f"last pull: {snap}", f"status: FAILED (HTTP {r.status_code}) {msg}"])
        return 0
    events = [e for e in r.json() if pd.Timestamp(e["commence_time"]) > pd.Timestamp(now)]  # pregame only
    matched = match(events, slate)
    rows = rows_for(events, matched, slate, snap)
    written = save(rows, snap)
    unmatched = [f"{e['away_team']} at {e['home_team']} ({e['commence_time']})"
                 for e in events if e["id"] not in matched]
    books_seen = sorted({x["book"] for x in rows})
    h = r.headers
    _status([f"last pull: {snap}", "status: OK",
             f"credits remaining: {h.get('x-requests-remaining')}",
             f"credits used: {h.get('x-requests-used')}",
             f"cost of last pull: {h.get('x-requests-last')}",
             f"events: {len(events)}, matched to ESPN: {len(matched)}, book rows: {len(rows)}, changed: {written}",
             f"books seen: {', '.join(books_seen)}",
             f"unmatched ({len(unmatched)}):"] + [f"  {u}" for u in unmatched])
    print(f"odds api: {len(events)} events, {len(matched)} matched, {written} changed rows, "
          f"{h.get('x-requests-remaining')} credits left")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
