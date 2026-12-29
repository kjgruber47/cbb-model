"""Log the conferences' official player availability reports (Dec 22, 2026).

The SEC, ACC, Big 12 and Big Ten make their teams file a report before each conference game, and all publish
through one vendor's public viewer (app.hdintelligence.com, embedded on the conference sites). Two JSON calls:
  get-publish-public   the reports up now: every version (Initial / Update / Game Day), every player, status
  get-archive-public   the season so far, one row per player and game with the status at each version
Statuses only (Available / Probable / Questionable / Doubtful / Out / Game Time Decision); no medical details.

robots.txt is read first on every run and obeyed. One polite request per conference per loop; archive once a day.

  data/live/availability/log_YYYY-MM.csv       append-only: each not-fully-available player in each report version,
                                               with the time WE first saw it (the feed's own post time beside it)
  data/live/availability/reports_YYYY-MM.csv   append-only: every report version seen (so 'nobody listed' is known)
  data/live/availability/now.csv               the reports up right now, every listed player with his status, Available ones too
                                               (rewritten each pass; cbb.model.reports matches it to games and players)
  data/live/availability/archive_ORG_SEASON.csv  the vendor's archive, split by season; never shrinks
  data/live/availability/status.txt            last run: what each conference answered

Usage: python -m cbb.fetch.availability
"""
from __future__ import annotations

import datetime as dt
import re
import time
import urllib.robotparser

import pandas as pd
import requests

from cbb.fetch.espn_live import HEADERS
from cbb.paths import LIVE, ensure

SITE = "https://app.hdintelligence.com"
SPORT = "Men's Basketball"
ORGS = ["SEC", "ACC", "B12", "B10", "MAC", "American"]
DIR = LIVE / "availability"
ARCHIVE_HOURS = 20
NAME = re.compile(r"^\s*([A-Z/]{0,4})\s*#(\d+)\s+(.*?)\s*$")      # 'G #13 Name' (Big Ten) or '#13 Name' (ACC)
VERSION = ["conf", "report_id", "report_type", "publish_date", "posted_time"]
LOG = ["seen_utc", *VERSION, "game_date", "game_time", "team", "opponent", "number", "player", "status", "exempt"]
REP = ["seen_utc", *VERSION, "game_date", "game_time", "teams", "listed", "not_available"]


def allowed(session) -> tuple[bool, str]:
    """Does the site's robots.txt let us call these paths? No answer or a server error = no, for this run."""
    r = session.get(f"{SITE}/robots.txt", timeout=30)
    if r.status_code >= 500 or r.status_code in (401, 403):
        return False, f"robots.txt answered {r.status_code}"
    kind = r.headers.get("content-type", "")
    if r.status_code >= 400 or "html" in kind or r.text.lstrip().startswith("<"):
        return True, f"no robots.txt ({r.status_code}, {kind or 'no type'})"
    rp = urllib.robotparser.RobotFileParser()
    rp.parse(r.text.splitlines())
    ok = all(rp.can_fetch(HEADERS["User-Agent"], f"{SITE}/api/{p}") for p in ("get-publish-public", "get-archive-public"))
    return ok, "robots.txt: " + " | ".join(r.text.split("\n")[:8])[:300]


def call(session, path: str, org: str):
    """(payload or None, short description of the answer)."""
    r = session.post(f"{SITE}/api/{path}", json={"sport": SPORT, "organization": org, "conference": org},
                     headers={"Accept": "application/json"}, timeout=60)
    if r.status_code != 200:
        return None, f"HTTP {r.status_code}"
    try:
        return r.json(), "ok"
    except ValueError:
        return None, f"not JSON ({r.headers.get('content-type')})"


def _s(x) -> str:
    return "" if x is None else str(x).strip()


def parse_current(org: str, payload, seen: str) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """(not fully available players, one row per report, every listed player)."""
    log, reps, full = [], [], []
    for rid, rep in (payload.items() if isinstance(payload, dict) else []):
        if not isinstance(rep, dict) or not isinstance(rep.get("games"), list):
            continue
        foot = rep.get("footer") if isinstance(rep.get("footer"), dict) else {}
        head = {"seen_utc": seen, "conf": org, "report_id": _s(rid), "report_type": _s(rep.get("ReportType")),
                "publish_date": _s(rep.get("publishDate")), "posted_time": _s(rep.get("postedTime")),
                "game_date": _s(foot.get("date")), "game_time": _s(foot.get("time"))}
        sides = [g for g in rep["games"] if isinstance(g, dict)]
        names = [_s(g.get("teamDisplayName") or g.get("teamName")) for g in sides]
        listed = out = 0
        for g, team in zip(sides, names):
            for r in g.get("rows") or []:
                if not isinstance(r, dict):
                    continue
                listed += 1
                status = _s(r.get("status"))
                m = NAME.match(_s(r.get("name")))
                row = {**head, "team": team, "opponent": " / ".join(n for n in names if n != team),
                       "number": m.group(2) if m else "", "player": m.group(3) if m else _s(r.get("name")),
                       "status": status, "exempt": _s(r.get("exemptStatus"))}
                full.append(row)
                if status in ("", "Available"):
                    continue
                out += 1
                log.append(row)
        reps.append({**head, "teams": " / ".join(names), "listed": listed, "not_available": out})
    return pd.DataFrame(log, columns=LOG), pd.DataFrame(reps, columns=REP), pd.DataFrame(full, columns=LOG)


def append_new(kind: str, df: pd.DataFrame, key: list[str], now: dt.datetime) -> int:
    """Append rows not seen this month or last."""
    if df.empty:
        return 0
    prev = (now.replace(day=1) - dt.timedelta(days=1))
    seen = set()
    for m in (prev, now):
        f = DIR / f"{kind}_{m:%Y-%m}.csv"
        if f.exists():
            seen |= set(pd.read_csv(f, dtype=str, keep_default_na=False)[key].itertuples(index=False, name=None))
    new = df[[t not in seen for t in df[key].astype(str).itertuples(index=False, name=None)]]
    if len(new):
        f = DIR / f"{kind}_{now:%Y-%m}.csv"
        new.to_csv(f, mode="a", header=not f.exists(), index=False)
    return len(new)


def clean_names(now: dt.datetime) -> None:
    """Rows logged before Dec 29, 2026 kept '#13 ' in front of ACC names: split them, so they aren't logged twice."""
    f = DIR / f"log_{now:%Y-%m}.csv"
    if not f.exists():
        return
    d = pd.read_csv(f, dtype=str, keep_default_na=False)
    bad = d.player.str.match(r"^#\d+\s")
    if bad.any():
        d.loc[bad, "number"] = d.player[bad].str.extract(r"^#(\d+)", expand=False)
        d.loc[bad, "player"] = d.player[bad].str.replace(r"^#\d+\s+", "", regex=True)
        d.to_csv(f, index=False)


def save_archive(org: str, payload) -> str:
    rows = payload.get("data") if isinstance(payload, dict) else payload
    if not isinstance(rows, list) or not rows:
        return "archive empty"
    df = pd.DataFrame([r for r in rows if isinstance(r, dict)])
    if "Week" not in df:
        return f"archive {len(df)} rows, unknown columns {list(df.columns)[:12]}"
    day = pd.to_datetime(df["Week"], errors="coerce", utc=True, format="mixed")
    df["Week"] = day.dt.strftime("%Y-%m-%d")
    note = []
    for season, g in df.groupby((day.dt.year + (day.dt.month >= 8)).fillna(0).astype(int)):
        f = DIR / f"archive_{org}_{season}.csv"
        old = len(pd.read_csv(f, dtype=str)) if f.exists() else 0
        if len(g) >= old:                                   # the vendor starts over each season; keep what we have
            g.to_csv(f, index=False)
        note.append(f"{season}: {len(g)} rows {g.Week.min()}..{g.Week.max()}")
    return "archive " + "; ".join(note)


def archive_due(now: dt.datetime) -> bool:
    f = DIR / "archive_checked.txt"
    try:
        return now - dt.datetime.fromisoformat(f.read_text().strip()) > dt.timedelta(hours=ARCHIVE_HOURS)
    except (OSError, ValueError):
        return True


def refresh() -> str:
    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    seen = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    ensure(DIR)
    clean_names(now)
    s = requests.Session()
    s.headers.update(HEADERS)
    lines = [f"last_run_utc: {seen}"]
    try:
        ok, why = allowed(s)
    except requests.RequestException as e:
        ok, why = False, f"robots.txt: {type(e).__name__}"
    lines.append(why if ok else f"STOPPED: {why}")
    arch = ok and archive_due(now)
    n_rows = n_reps = answered = 0
    now_f = DIR / "now.csv"
    old = pd.read_csv(now_f, dtype=str, keep_default_na=False) if now_f.exists() else pd.DataFrame(columns=LOG)
    keep, up = [], []                                  # a conference that doesn't answer keeps its last rows
    for org in ORGS if ok else []:
        try:
            pub, a = call(s, "get-publish-public", org)
            log, reps, full = parse_current(org, pub, seen)
            (up.append(full) if a == "ok" else keep.append(org))
            n_rows += append_new("log", log, [*VERSION, "team", "player", "status"], now)
            n_reps += append_new("reports", reps, VERSION, now)
            types = ", ".join(f"{k or 'blank'} {v}" for k, v in reps.report_type.value_counts().items())
            days = f", games {reps.game_date.min()}..{reps.game_date.max()}" if len(reps) else ""
            msg = f"{org}: {a}, {len(reps)} reports ({types}){days}, {len(log)} players not fully available"
            answered += a == "ok"
            if arch:
                time.sleep(1)
                res, a2 = call(s, "get-archive-public", org)
                msg += " | " + (save_archive(org, res) if a2 == "ok" else f"archive {a2}")
        except Exception as e:  # noqa: BLE001  one conference's trouble shouldn't lose the others
            msg = f"{org}: {type(e).__name__}: {str(e)[:120]}"
            keep.append(org)
        lines.append(msg)
        time.sleep(1)
    if ok:
        pd.concat([*up, old[old.conf.isin(keep)]], ignore_index=True).to_csv(now_f, index=False)
    if arch and answered:
        (DIR / "archive_checked.txt").write_text(now.isoformat())
    if arch or not ok or not (DIR / "status_archive.txt").exists():
        (DIR / "status_archive.txt").write_text("\n".join(lines) + "\n")      # the once-a-day fuller version
    (DIR / "status.txt").write_text("\n".join(lines) + "\n")
    return f"availability: {answered}/{len(ORGS)} conferences answered, {n_reps} new report versions, {n_rows} new player rows"


if __name__ == "__main__":
    print(refresh())
