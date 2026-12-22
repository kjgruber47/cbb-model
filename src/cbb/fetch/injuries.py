"""Log ESPN's men's college basketball injury list (Dec 22, 2026).

ESPN's league feed answers "who is listed right now" and keeps no history, so every change is logged here
with the time we saw it; that is what lets us check later whether it was known before a line moved or a game
tipped. One request per loop. Only who, status and dates are kept (the repo is public: no medical details).

  data/live/injuries_latest.csv      everyone listed now
  data/live/injuries/log_YYYY-MM.csv append-only changes: seen_utc, event (new / changed / cleared), then the row
  data/live/injuries_status.txt      last fetch, counts, newest report

Usage: python -m cbb.fetch.injuries
"""
from __future__ import annotations

import collections
import datetime as dt
import re
import sys

import pandas as pd

from cbb.fetch.espn_live import get_json
from cbb.paths import LIVE, ensure

URL = "https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball/injuries"
COLS = ["team_id", "team", "athlete_id", "name", "status", "type", "reported", "return_date", "season_out"]
KEY = ["team_id", "athlete_id", "name"]
WATCH = ["status", "type", "return_date", "season_out"]          # a change in any of these is logged
ID = re.compile(r"/id/(\d+)")
HEAD = re.compile(r"/(\d+)\.png")
SEASON = re.compile(r"(rest|remainder) of the (\d{4}-\d{2,4} )?season|season-ending|out for the (year|season)|"
                    r"miss the (entire |rest of the |remainder of the )?(\d{4}-\d{2,4} )?season|redshirt", re.I)


def _d(x):
    return x if isinstance(x, dict) else {}


def _l(x):
    return x if isinstance(x, list) else []


def _athlete_id(a: dict) -> str:
    """ESPN often omits athlete.id here; the player link and headshot carry it."""
    if a.get("id"):
        return str(a["id"])
    for link in _l(a.get("links")):
        m = ID.search(str(_d(link).get("href") or ""))
        if m:
            return m.group(1)
    h = a.get("headshot")
    m = HEAD.search(str(_d(h).get("href") if isinstance(h, dict) else h or ""))
    return m.group(1) if m else ""


def parse(payload: dict | None) -> pd.DataFrame:
    rows = []
    for t in _l(_d(payload).get("injuries")):
        t = _d(t)
        for r in _l(t.get("injuries")):
            r = _d(r)
            a = _d(r.get("athlete"))
            text = " ".join(str(r.get(k) or "") for k in ("shortComment", "longComment"))
            rows.append({"team_id": str(t.get("id") or ""), "team": str(t.get("displayName") or ""),
                         "athlete_id": _athlete_id(a), "name": str(a.get("displayName") or ""),
                         "status": str(r.get("status") or ""), "type": str(_d(r.get("type")).get("name") or ""),
                         "reported": str(r.get("date") or ""),
                         "return_date": str(_d(r.get("details")).get("returnDate") or ""),
                         "season_out": "True" if SEASON.search(text) else "False"})
    return pd.DataFrame(rows, columns=COLS).drop_duplicates(KEY)


def changes(old: pd.DataFrame, new: pd.DataFrame, now: str) -> pd.DataFrame:
    o = {tuple(r[k] for k in KEY): r for r in old.to_dict("records")}
    n = {tuple(r[k] for k in KEY): r for r in new.to_dict("records")}
    out = [{"seen_utc": now, "event": "new" if k not in o else "changed", **r} for k, r in n.items()
           if k not in o or any(o[k][c] != r[c] for c in WATCH)]
    out += [{"seen_utc": now, "event": "cleared", **r} for k, r in o.items() if k not in n]
    return pd.DataFrame(out, columns=["seen_utc", "event", *COLS])


def refresh() -> str:
    now = dt.datetime.now(dt.timezone.utc)
    stamp = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    payload = get_json(URL)
    if not isinstance(payload, dict) or "injuries" not in payload:
        # Not an empty list: leave the last good list alone rather than logging everyone as cleared.
        msg = f"injuries: no usable answer ({'404' if payload is None else sorted(_d(payload))[:8]})"
        (LIVE / "injuries_status.txt").write_text(f"last_fetch_utc: {stamp}\n{msg}\n")
        return msg
    new = parse(payload)
    f = LIVE / "injuries_latest.csv"
    old = pd.read_csv(f, dtype=str, keep_default_na=False) if f.exists() else pd.DataFrame(columns=COLS)
    ch = changes(old, new, stamp)
    ensure(LIVE / "injuries")
    if len(ch):
        log = LIVE / "injuries" / f"log_{now:%Y-%m}.csv"
        ch.to_csv(log, mode="a", header=not log.exists(), index=False)
    new.sort_values(["team", "name"]).to_csv(f, index=False)
    st = ", ".join(f"{k or 'blank'} {v}" for k, v in collections.Counter(new.status).most_common())
    ev = ", ".join(f"{k} {v}" for k, v in collections.Counter(ch.event).items()) or "none"
    msg = (f"injuries: {len(new)} players on {new.team_id.nunique()} teams ({st}); changes: {ev}; "
           f"no player id: {int((new.athlete_id == '').sum())}; newest report: {new.reported.max() if len(new) else '-'}")
    (LIVE / "injuries_status.txt").write_text(f"last_fetch_utc: {stamp}\n{msg}\n")
    return msg


if __name__ == "__main__":
    print(refresh())
    sys.exit(0)
