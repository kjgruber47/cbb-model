"""Second alert for a play Kyle hasn't logged (Dec 18, 2026). Run by the server's cron every 10 min.

A play alert (or a "CBB play at <book>" alert) that went out 4+ hours ago, for a game that hasn't
started, that is still a play now, and that has no bet with its game id in the bet log, gets ONE
reminder. Reminders due 11 pm - 8 am ET wait until 8 am. Standalone: stdlib only, reads the synced
repo copy and the bets DB, writes only its own state file; never touches alerts, model or pages.

"Still a play" = data/live/plays.csv has the game as a rule play (DraftKings still 5+ on the
underdog) or its best NY line still gives a 5+ edge (ny_edge).

Environment: CBB_REPO, CBB_BETS (as the dashboard), CBB_NTFY_TOPIC (the same channel as the play
alerts; never printed), optional CBB_NTFY_SERVER (default https://ntfy.sh), CBB_NTFY_TOKEN,
CBB_DASH_URL (where the reminder's tap goes), CBB_REMIND_STATE (default: reminded.csv next to the
bets DB). `python remind.py --dry-run` prints what it would send and sends nothing.
"""
import csv
import os
import sqlite3
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
REPO = os.environ.get("CBB_REPO", "/root/cbb-data")
LIVE = REPO + "/data/live"
BETS = os.environ.get("CBB_BETS", "/root/cbb-dash/bets.db")
STATE = os.environ.get("CBB_REMIND_STATE", os.path.join(os.path.dirname(BETS), "reminded.csv"))
AFTER = timedelta(hours=4)          # remind this long after the first alert
QUIET = (23, 8)                     # no reminders from 11 pm to 8 am ET; they go out at 8 am


def rows(path):
    try:
        with open(path, newline="") as f:
            return list(csv.DictReader(f))
    except FileNotFoundError:
        return []


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def when(ts):
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except (AttributeError, ValueError):
        return None


def logged_games():
    """Game ids with any bet in the log."""
    if not os.path.exists(BETS):
        return set()
    c = sqlite3.connect(f"file:{BETS}?mode=ro", uri=True, timeout=10)
    try:
        return {str(r[0]) for r in c.execute("select game_id from bets where game_id is not null and game_id <> ''")}
    finally:
        c.close()


def due(now=None):
    """(game_id, title, message) for each reminder due now."""
    now = now or datetime.now(timezone.utc)
    h = now.astimezone(ET).hour
    if h >= QUIET[0] or h < QUIET[1]:
        return []
    done = {r["game_id"] for r in rows(STATE)}
    bets = logged_games()
    plays = {r["game_id"]: r for r in rows(LIVE + "/plays.csv")}
    first = {}
    for a in rows(LIVE + "/plays_alerted.csv"):           # first alert per game (play or near)
        t = when(a.get("alerted_utc", ""))
        if t and (a["game_id"] not in first or t < first[a["game_id"]][0]):
            first[a["game_id"]] = (t, a)
    out = []
    for gid, (t, a) in first.items():
        start = when(a.get("start_utc", ""))
        if gid in done or gid in bets or now - t < AFTER or not start or start <= now + timedelta(minutes=10):
            continue
        p = plays.get(gid)
        if not p:
            continue
        ny_edge = num(p.get("ny_edge"))
        at_dk = p.get("rule") == "True"
        elsewhere = ny_edge is not None and ny_edge >= 5
        if not (at_dk or elsewhere) or p.get("ny_school") == "True":
            continue
        spread = num(p.get("spread"))
        best = ""
        if p.get("ny_book") and num(p.get("ny_spread")) is not None:
            pr = num(p.get("ny_price"))
            best = f"Best NY: {p['ny_book']} {num(p['ny_spread']):+g}" + (f" ({pr:+.0f})" if pr is not None else "")
            if num(p.get("ny_units")):
                best += f" = {num(p['ny_units']):g}u"
        units = p.get("ny_units") if not at_dk and p.get("ny_units") else p.get("units")
        title = f"Reminder: {p['team']} still a play"
        msg = "\n".join(x for x in [
            f"Alerted {t.astimezone(ET).strftime('%a %-I:%M %p')} ET, not in your bet log yet.",
            (f"DraftKings {spread:+g}, take it down to {num(p['take_down_to']):+g} ({num(units):g}u)" if at_dk and spread is not None
             else "Not at DraftKings any more, but another NY book still has it:"),
            best,
            f"vs {p['opp']} · tip {start.astimezone(ET).strftime('%a %-I:%M %p')} ET",
            "Log it on the dashboard if you bet it; this is the only reminder."] if x)
        out.append((gid, title, msg))
    return out


def send(title, msg):
    topic = os.environ.get("CBB_NTFY_TOPIC")
    if not topic:
        return False
    server = (os.environ.get("CBB_NTFY_SERVER") or "https://ntfy.sh").rstrip("/")
    url = f"{server}/{topic}?" + urllib.parse.urlencode({"title": title})   # title as a param: may be non-ASCII
    headers = {"Priority": "default", "Tags": "basketball,bell"}
    if os.environ.get("CBB_DASH_URL"):
        headers["Click"] = os.environ["CBB_DASH_URL"]
    if os.environ.get("CBB_NTFY_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["CBB_NTFY_TOKEN"]
    try:
        req = urllib.request.Request(url, data=msg.encode("utf-8"), headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=15) as r:
            return 200 <= r.status < 300
    except Exception as e:  # noqa: BLE001  never print the URL: it holds the topic
        print(f"reminder send failed: {type(e).__name__}")
        return False


def main(argv):
    dry = "--dry-run" in argv
    items = due()
    if not items:
        print("no reminders due")
        return 0
    for gid, title, msg in items:
        if dry:
            print(f"[dry run] {title}\n{msg}\n")
            continue
        if send(title, msg):
            new = not os.path.exists(STATE)
            with open(STATE, "a", newline="") as f:
                w = csv.writer(f)
                if new:
                    w.writerow(["game_id", "reminded_utc"])
                w.writerow([gid, datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")])
            print(f"reminded: {title}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
