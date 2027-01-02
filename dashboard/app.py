# CBB dashboard: read-only view of kjgruber47/cbb-model (shallow copy synced to /root/cbb-data). Never writes the repo.
import csv, gzip, os, time
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode
from zoneinfo import ZoneInfo
from flask import Flask, request, render_template_string, redirect
from markupsafe import Markup
import markdown as md
R = os.environ.get("CBB_REPO", "/root/cbb-data"); L = R + "/data/live"; H = R + "/data/external/team_history"; ET = ZoneInfo("America/New_York")
app = Flask(__name__)

def rows(p):
    try:
        with (gzip.open(p, "rt", newline="") if p.endswith(".gz") else open(p, newline="")) as f: return list(csv.DictReader(f))
    except FileNotFoundError:
        return None
def num(x):
    try: return float(x)
    except (TypeError, ValueError): return None
def line(home, away, m):   # m = home margin, positive = home favored
    if m is None: return "-"
    m = round(m, 1)
    if m > 0: return f"{home} -{m:g}"
    if m < 0: return f"{away} -{-m:g}"
    return "pick'em"
def status():
    s = {}
    try:
        for ln in open(L + "/loop_status.txt"):
            if ":" in ln:
                k, v = ln.split(":", 1); s[k.strip()] = v.strip()
    except FileNotFoundError:
        pass
    age = None
    if s.get("last_run_utc"):
        t = datetime.strptime(s["last_run_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        age = (datetime.now(timezone.utc) - t).total_seconds() / 60
    return {"last": s.get("last_run_utc", "?"), "age": age, "stale": age is None or age > 90,
            "fails": s.get("loop_failures", "?")}
def today(): return datetime.now(ET).date()
def odds(x): return "" if x is None else f"{x:+.0f}"
def sp(x): return "PK" if x == 0 else f"{x:+g}"
def cents(p):   # price vs -110 in cents; missing = -110
    if p is None: return 0
    return p + 110 if p < 0 else p - 90
def best(rs, home):   # best line for one side: adjusted = points + cents/20 (half point = 10 cents); ties -> more points
    k = "home_spread_price" if home else "away_spread_price"
    c = []
    for r in rs:
        v = num(r["home_spread"])
        if v is None: continue
        pts = v * (1 if home else -1); pr = num(r[k])
        c.append((pts + cents(pr) / 20, pts, pr if pr is not None else -110, r["book"]))
    if not c: return None
    b = max(c); return (b[1], b[2], b[3])
def when(t):
    try: return datetime.fromisoformat(t.replace("Z", "+00:00")).astimezone(ET).strftime("%a %-I:%M %p ET")
    except Exception: return t
def books(rs, h, a):
    ny = [r for r in rs if r["ny"] == "True"]; off = [r for r in rs if not r["ny"] == "True"]
    f = lambda t, b: None if not b else f"{t} {sp(b[0])} ({odds(b[1])} {b[2]})"
    return {"ny_h": f(h, best(ny, True)), "ny_a": f(a, best(ny, False)), "off_h": f(h, best(off, True)), "off_a": f(a, best(off, False))}
def avail(rs, home, need):   # NY books still at the flagged number or better; best by the same adjusted rule
    k = [r for r in rs if r["ny"] == "True" and num(r["home_spread"]) is not None and num(r["home_spread"]) * (1 if home else -1) >= need]
    b = best(k, home)
    return None if not b else f"{b[2]} {sp(b[0])} ({odds(b[1])})"
def prefill(r, h, a, e, mm, rs, kind, p, f, av):   # values for the "I bet this" form
    t = (p or {}).get("team") or (f or {}).get("team") or (None if not e else (h if e > 0 else a))
    if not t: t = h
    home = t == h; b = best([x for x in rs if x["ny"] == "True"], home)
    line, price, book = (b[0], b[1], b[2]) if b else ((-mm if home else mm) if mm is not None else "", -110, "DraftKings")
    rule = kind == "PLAY" or (kind == "PLAYED" and bool(av))   # PLAYED but a NY book still has the flagged number = still a play
    u = (p.get("units") if p and p.get("rule") == "True" else (f or {}).get("flagged_units")) if rule else 1
    v = {"game_id": r["game_id"], "game_date": r.get("date", ""), "matchup": f"{a} @ {h}", "team": t, "side": "home" if home else "away",
         "kind": "spread", "line": line, "price": price, "units": u or 1, "book": book, "rule_at_bet": 1 if rule else 0,
         "edge_at_bet": "" if e is None else round(e if home else -e, 2), "dk_at_bet": "" if mm is None else (-mm if home else mm)}
    return {k: ("" if x is None else x) for k, x in v.items()}
SLACK = .5   # a hot-shooting pick is good to half a point worse than its morning number (cbb.predict.luck)
def hot_rows(d=None): return [q for q in rows(L + "/luck_log.csv") or [] if (num(q["signs"]) or 0) >= 1 and q["ny_school"] != "True" and (d is None or q["date"][:10] == str(d))]
def hot_num(q): return (num(q["ny_spread"]), num(q["ny_price"]), q["ny_book"]) if num(q["ny_spread"]) is not None else (num(q["spread"]), None, "DraftKings")   # the number logged that morning
def hot_record():   # every finished pick at its morning number
    res = {r["game_id"]: r for r in rows(L + "/results.csv") or []}; w = l = 0; u = 0.0
    for q in hot_rows():
        r = res.get(q["game_id"])
        if not r or num(r["home_score"]) is None or num(r["away_score"]) is None: continue
        pts, pr, _ = hot_num(q); m = (num(r["home_score"]) - num(r["away_score"])) * (1 if r["home_id"] == q["team_id"] else -1) + pts; pr = pr or -110
        if m > 0: w += 1; u += 100 / -pr if pr < 0 else pr / 100
        elif m < 0: l += 1; u -= 1
    return {"w": w, "l": l, "u": u}
def hot_picks(d, allg):   # today's hot-shooting picks: the morning number, what the NY books have now, how it ended
    xs = {x["gid"]: x for x in allg or []}; sc = {s["game_id"]: s for s in rows(L + "/slate_latest.csv") or []}; out = []
    for q in hot_rows(d):
        x, t = xs.get(q["game_id"]), q["team_id"]; home = x["hid"] == t if x else num(q["side"]) > 0
        pts, pr, bk = hot_num(q); floor = pts + cents(pr) / 20 - SLACK; s = sc.get(q["game_id"], {}); st = s.get("status", "")
        rs = [b for b in (x or {}).get("rs") or [] if b["ny"] == "True"]; now = best(rs, rs[0]["home_id"] == t) if rs else None
        dk = None if not x or x["mm"] is None else (-x["mm"] if home else x["mm"]); res = None
        if st == "STATUS_FINAL" and num(s.get("home_score")) is not None:
            m = (num(s["home_score"]) - num(s["away_score"])) * (1 if s["home_id"] == t else -1) + pts; res = "won" if m > 0 else "lost" if m < 0 else "push"
        why = f"{q['opp']} has been luckier by {num(q['gap']) or 0:.1f} points a game" + (", mostly on its own threes" if q["sign_threes"] == "True" else "") + (", and recent absences hurt it more" if q["sign_out"] == "True" else "") + (f". v2 is {num(q['v2_edge']) or 0:.1f} points off the line on this side" if q["sign_model"] == "True" else "")
        play = x["bet"] if x and x["kind"] in ("PLAY", "PLAYED") else None; same = play and play["team"] == q["team"]
        b = now or (pts, pr if pr is not None else -110, bk)
        bet = dict(play, notes="hot shooting") if same else {"game_id": q["game_id"], "game_date": q["date"][:10], "matchup": f"{q['opp']} @ {q['team']}" if home else f"{q['team']} @ {q['opp']}", "team": q["team"], "side": "home" if home else "away",
            "kind": "spread", "line": b[0], "price": b[1], "units": 1, "book": b[2], "rule_at_bet": 0, "edge_at_bet": "", "dk_at_bet": "" if dk is None else dk, "notes": "hot shooting"}
        out.append({"gid": q["game_id"], "start": q["start_utc"], "tip": x["tip"] if x else when(q["start_utc"]), "team": q["team"], "tid": t, "opp": q["opp"], "oid": (x["aid"] if home else x["hid"]) if x else "", "at": "vs" if home or q["neutral"] == "True" else "at", "neutral": q["neutral"] == "True",
            "am": f"{bk} {sp(pts)} ({odds(pr) or '-110'})", "pts": pts, "good": sp(pts - SLACK), "now": f"{now[2]} {sp(now[0])} ({odds(now[1])})" if now else None, "ok": now is not None and now[0] + cents(now[1]) / 20 >= floor - .1, "dk": None if dk is None else sp(dk),
            "why": why, "state": x["final"] if x else "", "res": res, "rep": x["rep"] if x else None, "both": bool(same), "clash": bool(play and not same and x["kind"] == "PLAY"), "bet": {k: ("" if v is None else v) for k, v in bet.items()}})
    return sorted(out, key=lambda z: (z["res"] is not None, z["start"]))
def team_stats(y=""): return {t["team_id"]: t for t in (rows(f"{H}/{y}_stats.csv.gz" if y else L + "/teams/stats.csv") or [])}   # y = a past season
def last3(t):   # average margin vs the model over the last 3 rated games; real = without hot threes and free throws
    b = num((t or {}).get("l3_beat"))
    return None if b is None else {"beat": b, "real": num(t.get("l3_real")), "games": t.get("l3_games", ""), "n": int(num(t.get("l3_n")) or 0)}
def games(d):
    pd = L + "/predictions"   # files are named by run date but hold today + 2 days: newest 3 runs, keep rows whose own date matches
    fs = sorted((x for x in os.listdir(pd) if x[:4].isdigit() and x.endswith(".csv")), reverse=True)[:3] if os.path.isdir(pd) else []
    pr, seen = [], set()
    for fn in fs:
        for r in rows(pd + "/" + fn) or []:
            if r.get("date") == str(d) and r["game_id"] not in seen:
                seen.add(r["game_id"]); pr.append(r)
    if not pr: return None
    ny = {x["team_id"] for x in (rows(R + "/data/external/ny_teams.csv") or [])}
    plays = {p["game_id"]: p for p in (rows(L + "/plays.csv") or [])}
    sl = {s["game_id"]: s for s in (rows(L + "/slate_latest.csv") or [])}
    fl = {f["game_id"]: f for f in (rows(L + "/flagged.csv") or [])}
    bk = {}
    for b in rows(L + "/books_latest.csv") or []: bk.setdefault(b["game_id"], []).append(b)
    out = []
    for r in pr:
        h, a = r["home"], r["away"]
        pm, mm, om, e = num(r["pred_margin"]), num(r["market_margin"]), num(r["open_margin"]), num(r["edge"])
        s = sl.get(r["game_id"], {}); st = s.get("status", "")
        p = plays.get(r["game_id"]); f = fl.get(r["game_id"])
        if f: f["flagged_when"] = when(f.get("flagged_utc", ""))
        out.append({"gid": r["game_id"], "date": r.get("date", ""), "hid": r.get("home_id"), "aid": r.get("away_id"), "tip": r["start_et"], "start": r.get("start_utc") or "", "home": h, "away": a,
            "neutral": r.get("neutral") == "True", "early": r.get("early_season") == "True",
            "model": line(h, a, pm), "market": line(h, a, mm), "open": line(h, a, om), "edge": e, "mm": mm, "pm": pm,
            "dog": None if not e or not mm else ((e > 0) == (mm < 0)),   # model's side is DraftKings' underdog
            "side": None if not e else (h if e > 0 else a),
            "move": None if mm is None or om is None or mm == om else (mm - om, h if mm > om else a),
            "ptot": num(r["pred_total"]), "mtot": num(r["market_total"]), "otot": num(r["open_total"]), "tedge": num(r["total_edge"]),
            "ny": r.get("home_id") in ny or r.get("away_id") in ny,
            "final": f"Final {s.get('away_score')}-{s.get('home_score')}" if st == "STATUS_FINAL" else ("Live" if st in ("STATUS_IN_PROGRESS", "STATUS_HALFTIME", "STATUS_END_PERIOD") else ""),
            "books": books(bk.get(r["game_id"], []), h, a), "avail": avail(bk.get(r["game_id"], []), f["team"] == h, num(f.get("flagged_spread"))) if f and num(f.get("flagged_spread")) is not None and not (r.get("home_id") in ny or r.get("away_id") in ny) else None, "play": p, "fl": f, "kind": "PLAY" if (p and p.get("rule") == "True") or (f and f.get("qualifies_now") == "True") else "PLAYED" if f else None if not p else ("PLAY" if p.get("rule") == "True" else "CLOSE" if p.get("near") == "True" else "TRACKED" if p.get("tracked_fav") == "True" else None)})
    ts = team_stats()      # last 3 games vs the model, for each team (cbb.predict.teams)
    for x in out:
        x["l3h"], x["l3a"] = last3(ts.get(x["hid"])), last3(ts.get(x["aid"]))
        a, b = x["l3h"], x["l3a"]; k = lambda q: q["real"] if q["real"] is not None else q["beat"]
        x["l3gap"] = abs(k(a) - k(b)) if a and b else None
    v2 = {}; p2 = L + "/predictions_v2"   # shadow model: newest copy of each game across the last 3 runs, by the game's own date
    for fn in (sorted((z for z in os.listdir(p2) if z[:4].isdigit() and z.endswith(".csv")), reverse=True)[:3] if os.path.isdir(p2) else []):
        for r2 in rows(p2 + "/" + fn) or []:
            if r2.get("date") == str(d): v2.setdefault(r2["game_id"], r2)
    for x, r in zip(out, pr):
        r2 = v2.get(r["game_id"]); x["v2"] = None
        if r2:
            def q(rr):   # rule filters: 5+ edge, on the underdog side, both teams 4+ games, no NY school
                e, m = num(rr["edge"]), num(rr["market_margin"]); hg, ag = num(rr.get("home_games")) or 0, num(rr.get("away_games")) or 0
                if e is None or m is None or abs(e) < 5 or x["ny"] or hg < 4 or ag < 4: return False
                return (e > 0 and m < 0) or (e < 0 and m > 0)
            e2 = num(r2["edge"]); b2, b1 = q(r2), q(r)
            x["v2"] = {"model": line(x["home"], x["away"], num(r2["pred_margin"])), "edge": e2, "side": None if not e2 else (x["home"] if e2 > 0 else x["away"]),
                       "tot": num(r2["pred_total"]), "tedge": num(r2.get("total_edge")), "tag": "v2 5+" if b2 and not b1 else "v1 5+ only" if b1 and not b2 else ""}
    for x in out:   # sudden-move warning: biggest DraftKings step against the play's side before its flag
        js = [num((x["play"] or {}).get("jump")), num((x["fl"] or {}).get("jump_before_flag"))]
        js = [j for j in js if j is not None]
        x["jump"] = max(js) if js and x["kind"] in ("PLAY", "PLAYED", "CLOSE") else None
        # warn: 'jump' (2+ pts at once) or 'late' (play created by a move close to tip); 1-pt steps are ordinary
        ws = [(x["play"] or {}).get("warn") or "", (x["fl"] or {}).get("warn_before_flag") or ""]
        if not any(ws) and x["jump"] is not None and x["jump"] >= 2: ws = ["jump"]
        x["warn"] = ("jump" if "jump" in ws else "late" if "late" in ws else "") if x["kind"] in ("PLAY", "PLAYED", "CLOSE") else ""
    ps = {s["game_id"]: s for s in (rows(L + "/play_scores.csv") or [])}      # play score (cbb.predict.score): underdogs 4+ off, information only
    for x, r in zip(out, pr):
        s = ps.get(r["game_id"]); v = num((s or {}).get("score"))
        x["score"] = None if v is None or x["final"] or s.get("team") != x["side"] else {"v": v, "top": s.get("top_group") == "True"}
    pe = {e["game_id"]: e for e in (rows(L + "/player_edges.csv") or [])}     # edge with missing regulars in / out (cbb.model.players)
    for x, r in zip(out, pr):
        e = pe.get(r["game_id"]); x["pe"], x["rep"] = [], None
        if e and e.get("report") and e.get("team") == x["side"] and not x["final"] and num(e.get("edge_rep")) is not None:      # the league's own report is in
            x["rep"] = {"conf": e["report"], "when": when(e.get("report_utc", "")), "said": [f"{t}: {w}" for t, w in ((e["team"], e.get("ours_rep")), (e["opp"], e.get("theirs_rep"))) if w],
                        "edge": num(e["edge_rep"]), "lo": num(e.get("edge_rep_lo")), "hi": num(e.get("edge_rep_hi"))}
        if e and e.get("team") == x["side"] and not x["final"]:
            for team, who, a, b in ((e["team"], "ours_out", "edge_ours_in", "edge_ours_out"), (e["opp"], "theirs_out", "edge_theirs_in", "edge_theirs_out")):
                if e.get(who) and num(e.get(a)) is not None and num(e.get(b)) is not None:
                    x["pe"].append({"team": team, "who": e[who], "in": num(e[a]), "out": num(e[b])})
    cur = {c["team_id"]: c for c in (rows(L + "/stars.csv") or [])}          # star out last game (cbb.model.stars)
    sg = {(g["game_id"], g["team_id"]): g for g in (rows(L + "/star_games.csv") or [])}
    for x, r in zip(out, pr):
        x["stars_out"], x["star_ours"] = [], None
        for tid, tname in ((r.get("home_id"), x["home"]), (r.get("away_id"), x["away"])):
            g = sg.get((r["game_id"], tid))
            c = g if g else cur.get(tid)
            out_ = c and (c.get("missed_prev") if g else c.get("missed_last")) == "True"
            if out_:
                e = {"team": tname, "name": c.get("name", ""), "share": num(c.get("share"))}
                x["stars_out"].append(e)
                ours = (x["fl"] or {}).get("team") or x["side"]
                if x["kind"] in ("PLAY", "PLAYED", "CLOSE") and ours == tname: x["star_ours"] = e
    hot = {q["game_id"]: q["team"] for q in hot_rows(d)}
    for x in out: x["hot"], x["rs"] = hot.get(x["gid"]), bk.get(x["gid"], [])
    for x, r in zip(out, pr):
        x["bet"] = prefill(r, x["home"], x["away"], x["edge"], num(r["market_margin"]), bk.get(r["game_id"], []), x["kind"], x["play"], x["fl"], x.get("avail"))
    return out
DT = "<" + chr(33) + "DOCTYPE html>"
NAV = [("today", "/cbb", "Today"), ("tomorrow", "/cbb/tomorrow", "Tomorrow"), ("table", "/cbb/table", "Table"), ("ratings", "/cbb/ratings", "Ratings"), ("leagues", "/cbb/leagues", "Leagues"), ("grades", "/cbb/grades", "Grades"), ("bets", "/cbb/bets", "Bets")]
BASE = """{{ dt|safe }}<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>CBB {{ title }}</title><style>
body{margin:0;background:#0f1115;color:#e6e6e6;font:15px/1.4 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
nav{display:flex;gap:4px;padding:8px;background:#161a21;position:sticky;top:0;flex-wrap:wrap;z-index:2}
nav a{color:#cfd6e4;text-decoration:none;padding:6px 10px;border-radius:6px;background:#1f2530}nav a.on{background:#c9a227;color:#111}
main{padding:10px;max-width:1150px;margin:auto}.st{font-size:12px;color:#9aa3b2;margin:2px 0 10px}.warn{color:#ff8a65;font-weight:600}
.bar{display:flex;gap:6px;align-items:center;margin-bottom:8px;font-size:13px;flex-wrap:wrap}.bar a{color:#cfd6e4}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:10px}
.card{background:#171b22;border:1px solid #262c38;border-radius:10px;padding:10px}.card.play{border-color:#c9a227;box-shadow:0 0 0 1px #c9a227}.card.close{border-color:#5c8dd6}
.top{display:flex;justify-content:space-between;gap:6px;font-size:12px;color:#9aa3b2}.teams{font-weight:600;margin:4px 0}
.kv{display:grid;grid-template-columns:auto 1fr;gap:2px 10px;font-size:13px}.kv>span:nth-child(odd){color:#9aa3b2}
.tag{display:inline-block;font-size:11px;padding:1px 6px;border-radius:4px;margin-left:3px;background:#2a3140;color:#e6e6e6}
.tag.ny{background:#6b2d2d}.tag.h{background:#6d3a86}.card.hot{border-color:#9a5fb8}.tag.p{background:#c9a227;color:#111}.tag.c{background:#2e4f80}.tag.e{background:#3d3d22}
.pl{margin-top:6px;padding:6px;border-radius:6px;font-size:13px}.pl.play{background:#12301c}.pl.close{background:#132338}.dim{color:#7d8594}.btn{display:inline-block;margin-top:6px;padding:4px 10px;border-radius:6px;background:#1f2530;color:#cfd6e4;text-decoration:none;font-size:12px}.pl.played{background:#10282c}.card.played{border-color:#3a8f8f}.tag.pd{background:#2f6f6f}.good{color:#7bd389}.bad{color:#ff8a65}.pos{color:#7bd389;font-weight:600}
table{border-collapse:collapse;width:100%;font-size:13px}th,td{padding:5px 6px;border-bottom:1px solid #262c38;text-align:right}
th:nth-child(-n+2),td:nth-child(-n+2){text-align:left}th a{color:#cfd6e4}.scroll{overflow-x:auto}
.md table{width:auto}.md td,.md th{text-align:left}.md{font-size:14px}
table.sheet td,table.sheet th{white-space:nowrap}table.sheet td:nth-child(2){white-space:normal;min-width:180px}
.teams a,a.tm{color:inherit;text-decoration:none;border-bottom:1px dotted #5a6377}.teams a:hover,a.tm:hover{border-bottom-color:#c9a227}
main.wide{max-width:1850px}table.ts th:first-child,table.ts td:first-child{text-align:left}table.ts th,table.ts td{text-align:right}table.ts .l{text-align:left}
@media(max-width:600px){.sbs small{display:block}table.ts.sbs td{white-space:normal}.chart text{font-size:21px}.chart svg [stroke-width="2"]{stroke-width:4}}
h1{font-size:22px;margin:4px 0}h2{font-size:15px;margin:18px 0 6px}.tiles{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px;margin:10px 0}
.tile{background:#171b22;border:1px solid #262c38;border-radius:8px;padding:8px 10px}.tile small{color:#9aa3b2;display:block;font-size:12px}.tile b{font-size:18px;font-weight:600}
table.ts td,table.ts th{white-space:nowrap}table.ts tr.fut td{color:#9aa3b2}.note{font-size:12px;color:#9aa3b2;margin:6px 0}
.chart{position:relative;max-width:860px;background:#171b22;border:1px solid #262c38;border-radius:8px;padding:8px}.chart svg{display:block;width:100%;height:auto}.tip{position:absolute;display:none;pointer-events:none;background:#0f1115;border:1px solid #3a4356;border-radius:6px;padding:4px 8px;font-size:12px;white-space:nowrap}
.m{font-size:13px;margin-top:4px}.rep{padding:6px;border-radius:6px;background:#1f2530}.two{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));gap:4px 22px}.two>div{min-width:0}.mu{max-width:560px}table.ts td.mid{text-align:center;color:#9aa3b2}table.ts tr.b td{color:#7bd389}
tr.rp td{background:#13261a}tr.rd td{background:#0f2224}
input,select{background:#1f2530;color:#e6e6e6;border:1px solid #333b4a;border-radius:6px;padding:5px}
</style></head><body><nav>{% for k, u, t in nav %}<a href="{{ u }}" class="{{ 'on' if k == title else '' }}">{{ t }}</a>{% endfor %}</nav>
<main class="{{ 'wide' if title == 'table' else '' }}"><div class="st">Model loop last ran {{ st.last }}{% if st.age is not none %} ({{ st.age|round|int }} min ago){% endif %}, failures {{ st.fails }}{% if st.stale %} <span class="warn">STALE: over 90 min old</span>{% endif %}. Read-only copy of kjgruber47/cbb-model.</div>
{{ body }}</main></body></html>"""
CARD = """<div class="card {{ 'play' if x.kind == 'PLAY' else 'close' if x.kind == 'CLOSE' else 'played' if x.kind == 'PLAYED' else '' }}">
<div class="top"><span>{{ x.tip }}{% if x.final %} &middot; {{ x.final }}{% endif %}</span><span>{% if x.kind == 'PLAY' %}<span class="tag p">PLAY</span>{% elif x.kind == 'PLAYED' %}<span class="tag pd">PLAYED</span>{% elif x.kind == 'CLOSE' %}<span class="tag c">CLOSE</span>{% elif x.kind == 'TRACKED' %}<span class="tag">tracked, not bet</span>{% endif %}{% if x.ny %}<span class="tag ny">NY school</span>{% endif %}{% if x.early %}<span class="tag e">early</span>{% endif %}{% if x.neutral %}<span class="tag">neutral</span>{% endif %}{% if x.hot %}<span class="tag h">hot-shooting pick: {{ x.hot }}</span>{% endif %}{% if x.score and x.score.top %}<span class="tag c">TOP 4-5</span>{% endif %}{% if x.v2 and x.v2.tag %}<span class="tag">{{ x.v2.tag }}</span>{% endif %}{% if x.tedge is not none and x.tedge|abs >= 6 %}<span class="tag">v1 total: {{ 'OVER' if x.tedge > 0 else 'UNDER' }} {{ '%.1f'|format(x.tedge|abs) }}</span>{% endif %}{% if x.v2 and x.v2.tedge is not none and x.v2.tedge|abs >= 6 %}<span class="tag">v2 total: {{ 'OVER' if x.v2.tedge > 0 else 'UNDER' }} {{ '%.1f'|format(x.v2.tedge|abs) }}</span>{% endif %}</span></div>
<div class="teams"><a href="/cbb/team/{{ x.aid }}">{{ x.away }}</a> @ <a href="/cbb/team/{{ x.hid }}">{{ x.home }}</a></div>
<div class="kv"><span>Edge</span><span class="{{ 'pos' if x.kind == 'PLAY' else '' }}">{% if x.edge is none %}-{% elif not x.side %}0.0{% else %}{{ '%.1f'|format(x.edge|abs) }} toward {{ x.side }}{% endif %}</span>
<span>DraftKings</span><span>{{ x.market }}{% if x.move %} <small>(open {{ x.open }}; moved {{ '%.1f'|format(x.move[0]|abs) }} toward {{ x.move[1] }})</small>{% endif %}</span>
<span>Model</span><span>{{ x.model }}</span>{% if x.v2 %}<span class="dim">v2 (shadow)</span><span class="dim">{{ x.v2.model }}{% if x.v2.side %} &middot; edge {{ '%.1f'|format(x.v2.edge|abs) }} toward {{ x.v2.side }}{% endif %}{% if x.v2.tot is not none %} &middot; total {{ '%.1f'|format(x.v2.tot) }}{% if x.v2.tedge is not none %} ({{ '%+.1f'|format(x.v2.tedge) }}){% endif %}{% endif %}</span>{% endif %}
{% if x.score %}<span>Play score</span><span>{{ '%.1f'|format(x.score.v) }} <small class="dim">(typical play 1.0){% if x.score.top %} &middot; top group of 4-5s: tracked, not a rule play{% endif %}</small></span>{% endif %}
{% if x.ny %}<span>NY books</span><span class="dim">not bettable (NY school)</span>{% elif x.books.ny_h %}<span>NY best</span><span>{{ x.books.ny_a }}<br>{{ x.books.ny_h }}</span>{% endif %}
{% if x.kind in ('PLAY', 'CLOSE') and x.play %}<span>Offshore</span><span>{{ (x.books.off_h if x.play.team == x.home else x.books.off_a) or '-' }}</span>{% endif %}
<span class="dim">Total</span><span class="dim">DK {{ x.mtot if x.mtot is not none else '-' }} &middot; model {{ '%.1f'|format(x.ptot) if x.ptot is not none else '-' }}{% if x.tedge is not none %} ({{ '%+.1f'|format(x.tedge) }}){% endif %}</span></div>
{% if x.fl and x.kind in ('PLAY', 'PLAYED') %}<div class="pl {{ 'play' if x.kind == 'PLAY' else 'played' }}"><b>{{ x.kind }} {{ x.fl.team }} at {{ '%+g'|format(x.fl.flagged_spread|float) }} ({{ x.fl.flagged_units }}u)</b> &middot; flagged {{ x.fl.flagged_when }}{% if x.fl.spread_now %} &middot; now {{ '%+g'|format(x.fl.spread_now|float) }}{% endif %}{% if x.fl.move_since_flag %}{% set mv = x.fl.move_since_flag|float %}{% if mv < 0 %} &middot; <span class="good">line moved {{ '%.1f'|format(-mv) }} our way</span>{% elif mv > 0 %} &middot; <span class="bad">line moved {{ '%.1f'|format(mv) }} against</span>{% endif %}{% endif %}{% if x.kind == 'PLAY' and x.play and x.play.rule == 'True' %}<br>DraftKings now {{ '%+g'|format(x.play.spread|float) }} &middot; {{ x.play.units }}u &middot; take down to {{ '%+g'|format(x.play.take_down_to|float) }}{% if x.play.ny_book %}<br>Best NY: {{ x.play.ny_book }} {{ '%+g'|format(x.play.ny_spread|float) }} ({{ '%+.0f'|format(x.play.ny_price|float) if x.play.ny_price else '-110' }}) &middot; {{ x.play.ny_units }}u{% endif %}{% endif %}{% if x.kind == 'PLAYED' and x.avail %}<br><span class="good">Still available: {{ x.avail }}</span>{% endif %}</div>{% elif x.kind == 'PLAY' %}<div class="pl play"><b>PLAY {{ x.play.team }} {{ '%+g'|format(x.play.spread|float) }}</b> at DraftKings &middot; {{ x.play.units }}u &middot; take down to {{ '%+g'|format(x.play.take_down_to|float) }} &middot; edge {{ x.play.edge }}{% if x.play.ny_book %}<br>Best NY: {{ x.play.ny_book }} {{ '%+g'|format(x.play.ny_spread|float) }} ({{ '%+.0f'|format(x.play.ny_price|float) if x.play.ny_price else '-110' }}) &middot; {{ x.play.ny_units }}u{% endif %}</div>{% elif x.kind == 'CLOSE' %}<div class="pl close">Close: {{ x.play.team }} {{ '%+g'|format(x.play.spread|float) }} at DraftKings, edge {{ x.play.edge }}. 1u if another NY book has {{ '%+g'|format(x.play.take_down_to|float) }} or better.</div>{% endif %}
{% if x.star_ours %}<div class="pl" style="background:#3a1f14">&#9888; {{ x.star_ours.team }}'s star {{ x.star_ours.name }}{% if x.star_ours.share %} ({{ '%.0f'|format(100*x.star_ours.share) }}% of their points){% endif %} missed their last game. The model can't see it; teams in this spot have covered well below normal. Check whether he plays.</div>{% endif %}{% for so in x.stars_out if not x.star_ours or so.team != x.star_ours.team %}<div class="m" style="color:#d9a066">&#9888; Star out last game: {{ so.name }} ({{ so.team }}{% if so.share %}, {{ '%.0f'|format(100*so.share) }}% of pts{% endif %})</div>{% endfor %}{% if x.rep %}<div class="m rep"><b>{{ x.rep.conf }} injury report</b> <small class="dim">{{ x.rep.when }}</small>{% for t in x.rep.said %}<br>{{ t }}{% endfor %}<br>{{ x.side }}'s edge with that counted: <b>{{ '%.1f'|format(x.rep.edge) }}</b>{% if x.rep.lo is not none %} ({{ '%.1f'|format(x.rep.lo) }} to {{ '%.1f'|format(x.rep.hi) }} depending on who plays){% endif %}</div>{% endif %}{% for q in x.pe %}<div class="m">{{ q.team }} without last game: {{ q.who }}. {{ x.side }}'s edge <b>{{ '%.1f'|format(q['in']) }}</b> if back, <b>{{ '%.1f'|format(q['out']) }}</b> if out</div>{% endfor %}{% if x.warn == 'jump' %}<div class="pl" style="background:#3a1f14">&#9888; DraftKings jumped {{ '%g'|format(x.jump) }} pts against this side at once before the flag: likely news (injury, suspension) the model can't see. Check before betting.</div>{% elif x.warn == 'late' %}<div class="pl" style="background:#3a1f14">&#9888; Late move: this play appeared close to tip because DraftKings moved against this side. Likely late news (lineups, injury): check before betting.</div>{% endif %}
<a class="btn" href="/cbb/bets/new?{{ x.bet|urlencode }}">I bet this</a>{% if not solo %} <a class="btn" href="/cbb/game/{{ x.gid }}">Matchup</a>{% endif %}
</div>"""
HOT = """{% if hot %}<div class="bar"><b>Hot-shooting picks</b> &middot; {{ hot|length }} today &middot; 1 unit each &middot; live record {{ r.w }}-{{ r.l }} ({{ '%+.1f'|format(r.u) }}u){% if nplay %} &middot; <a href="#games">{{ nplay }} rule play{{ 's' if nplay > 1 else '' }} below</a>{% endif %}</div>
<p class="note" style="margin-top:0">Bet on the team below: its opponent has been making more threes and free throws than its shooters normally do, and that tends to fade. Separate from the model's rule and still being tested.</p>
<div class="grid" style="margin-bottom:18px">{% for q in hot %}<div class="card hot"><div class="top"><span>{{ q.tip }}{% if q.state %} &middot; {{ q.state }}{% endif %}</span><span><span class="tag h">HOT SHOOTING</span>{% if q.both %}<span class="tag p">also a rule play</span>{% endif %}{% if q.neutral %}<span class="tag">neutral</span>{% endif %}</span></div>
<div class="teams"><a href="/cbb/team/{{ q.tid }}">{{ q.team }}</a> <span class="pos">{{ q.pts|sp }}</span> <span class="dim">{{ q.at }}</span> {% if q.oid %}<a href="/cbb/team/{{ q.oid }}">{{ q.opp }}</a>{% else %}{{ q.opp }}{% endif %}</div>
<div class="kv">{% if not q.state %}<span>Best NY now</span><span>{% if not q.now %}<span class="dim">no line right now</span>{% elif q.ok %}{{ q.now }} <span class="dim">&middot; good to {{ q.good }}</span>{% else %}<span class="bad">{{ q.now }}: moved too far, skip it</span>{% endif %}</span>{% endif %}
<span>This morning</span><span>{{ q.am }}{% if not q.state and q.dk %} <span class="dim">&middot; DraftKings now {{ q.dk }}</span>{% endif %}</span>
<span>Why</span><span>{{ q.why }}</span>{% if q.rep %}<span>Injury report</span><span>{{ q.rep.said|join('; ') }}</span>{% endif %}</div>
{% if q.res %}<div class="pl {{ 'play' if q.res == 'won' else 'played' if q.res == 'push' else '' }}"{% if q.res == 'lost' %} style="background:#3a1f14"{% endif %}><b>{{ {'won': 'Covered', 'lost': "Didn't cover", 'push': 'Push'}[q.res] }}</b> at this morning's number</div>{% elif q.clash %}<div class="pl" style="background:#3a1f14">The model's rule play in this game is on {{ q.opp }}. Betting both sides only pays the vig: pick one or skip it.</div>{% endif %}
{% if not q.state %}<a class="btn" href="/cbb/bets/new?{{ q.bet|urlencode }}">I bet this</a> {% endif %}<a class="btn" href="/cbb/game/{{ q.gid }}">Matchup</a></div>{% endfor %}</div>{% else %}<div class="bar"><b>Hot-shooting picks</b> &middot; {{ none }}</div>{% endif %}"""
SLATE = """<div class="bar"><b>{{ label }}</b> &middot; {{ n }} games{% if nplay %} &middot; <span class="tag p">{{ nplay }} play{{ 's' if nplay > 1 else '' }}</span>{% endif %} &middot; sort: {% for k, t in (('edge', 'edge'), ('tip', 'tip'), ('tedge', 'total edge')) %}<a href="?sort={{ k }}{{ '&emin=' ~ f.emin if f.emin != '' else '' }}{{ '&emax=' ~ f.emax if f.emax != '' else '' }}{{ '&dogs=1' if f.dogs else '' }}">{{ t }}</a>{{ ' | ' if not loop.last else '' }}{% endfor %} &middot; <a href="/cbb/table?day={{ 'tomorrow' if 'Tomorrow' in label else 'today' }}">table view</a></div>
{% if g is none %}<p>Not posted yet.</p>{% else %}<div class="grid">{% for x in g %}
""" + CARD + """{% endfor %}</div>{% endif %}"""
RAT = """<div class="bar"><b>Team ratings</b> &middot; {{ f }} &middot; {{ pick }} <form style="display:inline" method="get"><input name="q" value="{{ q }}" placeholder="filter team"><input type="hidden" name="sort" value="{{ sort }}">{% if y %}<input type="hidden" name="season" value="{{ y }}">{% endif %}</form></div>
<div class="scroll"><table><tr>{% for k, t in cols %}<th><a href="?sort={{ k }}&q={{ q }}{{ '&season=' ~ y if y else '' }}">{{ t }}</a></th>{% endfor %}</tr>
{% for r in rs %}<tr><td>{{ r['rank'] }}</td><td><a class="tm" href="/cbb/team/{{ r['team_id'] }}{{ '?season=' ~ y if y else '' }}">{{ r['team'] }}</a>{% if r['ny'] %} <span class="tag ny">NY</span>{% endif %}</td><td>{{ r['off'] }}</td><td>{{ r['def'] }}</td><td>{{ r['net'] }}</td><td>{{ r['tempo'] }}</td><td>{{ r['games'] }}</td></tr>{% endfor %}</table></div>"""
FILTERS = """<form method="get" class="bar" style="gap:8px">
<span>Edge &ge; <input name="emin" value="{{ f.emin }}" inputmode="decimal" style="width:48px"></span>
<span>&le; <input name="emax" value="{{ f.emax }}" inputmode="decimal" style="width:48px"></span>
<label><input type="checkbox" name="dogs" value="1" {{ 'checked' if f.dogs else '' }}> underdogs only</label>
{% if table %}<input type="hidden" name="day" value="{{ f.day }}">{% endif %}
<input type="hidden" name="sort" value="{{ f.sort }}"><input type="hidden" name="dir" value="{{ f.dir }}">
<button type="submit" style="padding:4px 10px">Apply</button>{% if f.active %} <a href="?{{ 'day=' ~ f.day ~ '&' if table else '' }}sort={{ f.sort }}">clear</a>{% endif %}</form>"""
SORTS = {   # key -> (label, value used to sort; None sorts last)
    "tip": ("Tip", lambda x: x["start"] or None), "edge": ("Edge", lambda x: abs(x["edge"]) if x["edge"] is not None else None),
    "tedge": ("Total edge", lambda x: abs(x["tedge"]) if x["tedge"] is not None else None),
    "v2edge": ("v2 edge", lambda x: abs(x["v2"]["edge"]) if x.get("v2") and x["v2"]["edge"] is not None else None),
    "v2tedge": ("v2 total edge", lambda x: abs(x["v2"]["tedge"]) if x.get("v2") and x["v2"].get("tedge") is not None else None),
    "score": ("Play score", lambda x: x["score"]["v"] if x.get("score") else None),
    "l3": ("Last 3 vs model", lambda x: x.get("l3gap")),
    "dk": ("DraftKings", lambda x: abs(x["mm"]) if x["mm"] is not None else None),
    "total": ("DK total", lambda x: x["mtot"]), "game": ("Game", lambda x: x["away"] + x["home"])}
def opts():
    a = request.args
    def f(k):
        try: return float(a.get(k, "")) if a.get(k, "").strip() else None
        except ValueError: return None
    s = a.get("sort", "edge"); s = s if s in SORTS else "edge"
    d = a.get("dir") or ("asc" if s in ("tip", "game") else "desc")
    o = {"emin": f("emin"), "emax": f("emax"), "dogs": a.get("dogs") == "1", "sort": s, "dir": "asc" if d == "asc" else "desc",
         "day": "tomorrow" if a.get("day") == "tomorrow" else "today"}
    o["active"] = o["emin"] is not None or o["emax"] is not None or o["dogs"]
    o["emin"] = "" if o["emin"] is None else o["emin"]; o["emax"] = "" if o["emax"] is None else o["emax"]
    return o
def apply(g, o):
    """Filter by |spread edge| (min/max) and the model's side being DraftKings' underdog; then sort."""
    if g is None: return None
    if o["emin"] != "": g = [x for x in g if x["edge"] is not None and abs(x["edge"]) >= o["emin"]]
    if o["emax"] != "": g = [x for x in g if x["edge"] is not None and abs(x["edge"]) <= o["emax"]]
    if o["dogs"]: g = [x for x in g if x["dog"]]
    k = SORTS[o["sort"]][1]
    have = [x for x in g if k(x) is not None]; miss = [x for x in g if k(x) is None]
    return sorted(have, key=k, reverse=o["dir"] == "desc") + miss
def page(key, body):
    return render_template_string(BASE, dt=DT, title=key, nav=NAV, st=status(), body=Markup(body))
def slate(d, key, label):
    o = opts(); allg = games(d); g = apply(allg, o)
    nplay = sum(1 for x in g or [] if x["kind"] == "PLAY")
    n = f"{len(g or [])} of {len(allg)}" if allg is not None and o["active"] else len(g or [])
    top = ""
    if key == "today" and allg:   # cbb.predict.luck logs them on the first full pass after 9 am ET
        ready = any(q["date"][:10] == str(d) for q in rows(L + "/luck_log.csv") or []) or datetime.now(ET).hour >= 10
        top = render_template_string(HOT, hot=hot_picks(d, allg), r=hot_record(), nplay=nplay, none="none today" if ready else "out just after 9 am ET") + '<span id="games" style="scroll-margin-top:90px"></span>'
    return page(key, top + render_template_string(FILTERS, f=o, table=False) + render_template_string(
        SLATE, g=g, label=label + " " + d.strftime("%a %b %-d"), n=n, nplay=nplay, f=o))
app.add_template_filter(sp, "sp")
@app.route("/cbb")
@app.route("/cbb/")
def r_today(): return slate(today(), "today", "Today")
@app.route("/cbb/tomorrow")
def r_tomorrow(): return slate(today() + timedelta(days=1), "tomorrow", "Tomorrow")
TABLE = """<div class="bar"><b>{{ label }}</b> &middot; {{ n }} games{% if nplay %} &middot; <span class="tag p">{{ nplay }} play{{ 's' if nplay > 1 else '' }}</span>{% endif %} &middot;
<a href="?day=today">today</a> | <a href="?day=tomorrow">tomorrow</a> &middot; click a column to sort</div>
{% if g is none %}<p>Not posted yet.</p>{% else %}<div class="scroll"><table class="sheet"><tr>
{% for k, t in cols %}{% if k %}<th><a href="?day={{ f.day }}&sort={{ k }}&dir={{ 'asc' if f.sort == k and f.dir == 'desc' else 'desc' }}{{ q }}">{{ t }}{{ (' &darr;' if f.dir == 'desc' else ' &uarr;')|safe if f.sort == k else '' }}</a></th>{% else %}<th>{{ t }}</th>{% endif %}{% endfor %}</tr>
{% for x in g %}<tr class="{{ 'rp' if x.kind == 'PLAY' else 'rd' if x.kind == 'PLAYED' else '' }}">
<td>{{ x.tip }}{% if x.final %}<br><small class="dim">{{ x.final }}</small>{% endif %}</td>
<td><a class="tm" href="/cbb/team/{{ x.aid }}">{{ x.away }}</a> @ <a class="tm" href="/cbb/team/{{ x.hid }}">{{ x.home }}</a>{% if x.ny %} <span class="tag ny">NY</span>{% endif %}{% if x.neutral %} <span class="tag">N</span>{% endif %}</td>
<td>{% if x.kind == 'PLAY' %}<span class="tag p">PLAY</span>{% elif x.kind == 'PLAYED' %}<span class="tag pd">PLAYED</span>{% elif x.kind == 'CLOSE' %}<span class="tag c">CLOSE</span>{% elif x.kind == 'TRACKED' %}<span class="tag">tracked</span>{% endif %}{% if x.hot %} <span class="tag h">hot-shooting: {{ x.hot }}</span>{% endif %}{% if x.warn == 'jump' %} <span class="tag" style="background:#6b3a1f" title="DraftKings jumped 2+ pts against this side at once before the flag: check news">&#9888; jump {{ '%g'|format(x.jump) }}</span>{% elif x.warn == 'late' %} <span class="tag" style="background:#6b3a1f" title="Play appeared close to tip because DraftKings moved against this side: check news">&#9888; late move</span>{% endif %}{% if x.star_ours %} <span class="tag" style="background:#6b3a1f" title="Our side's star missed its last game: check whether he plays">&#9888; star out</span>{% elif x.stars_out %} <span class="tag" title="{% for so in x.stars_out %}{{ so.team }}: {{ so.name }} missed last game. {% endfor %}">star out: {{ x.stars_out|map(attribute='team')|join(', ') }}</span>{% endif %}{% if x.v2 and x.v2.tag %} <span class="tag">{{ x.v2.tag }}</span>{% endif %}</td>
<td>{{ x.market }}</td><td>{{ x.model }}</td>
<td class="{{ 'pos' if x.kind == 'PLAY' else '' }}">{{ '%.1f'|format(x.edge|abs) if x.edge is not none else '-' }}</td>
<td>{{ x.side or '-' }}{% if x.dog %} <small class="dim">dog</small>{% endif %}</td>
<td>{% for n, q in ((x.away, x.l3a), (x.home, x.l3h)) %}{% if q %}<span title="Last {{ q.n }}: {{ q.games }}"><small class="dim">{{ n }}</small> <b class="{{ 'good' if q.beat > 0 else 'bad' }}">{{ '%+.1f'|format(q.beat) }}</b>{% if q.real is not none %} <small>({{ '%+.1f'|format(q.real) }})</small>{% endif %}</span>{% else %}<small class="dim">{{ n }} -</small>{% endif %}{{ '<br>'|safe if loop.first else '' }}{% endfor %}</td>
<td>{% if x.v2 and x.v2.edge is not none %}{{ '%.1f'|format(x.v2.edge|abs) }} <small class="dim">{{ x.v2.side }}</small>{% else %}-{% endif %}</td>
<td>{% if x.score %}{{ '%.1f'|format(x.score.v) }}{% if x.score.top %} <span class="tag c">TOP 4-5</span>{% endif %}{% else %}-{% endif %}</td>
<td>{{ x.mtot if x.mtot is not none else '-' }}</td><td>{{ '%.1f'|format(x.ptot) if x.ptot is not none else '-' }}</td>
<td>{{ '%+.1f'|format(x.tedge) if x.tedge is not none else '-' }}</td>
<td>{{ '%+.1f'|format(x.v2.tedge) if x.v2 and x.v2.tedge is not none else '-' }}</td>
<td>{% if x.ny %}<span class="dim">-</span>{% elif x.side %}{{ (x.books.ny_h if x.side == x.home else x.books.ny_a) or '-' }}{% else %}-{% endif %}</td>
<td><a href="/cbb/bets/new?{{ x.bet|urlencode }}" style="color:#cfd6e4">bet</a> &middot; <a href="/cbb/game/{{ x.gid }}" style="color:#cfd6e4">matchup</a></td></tr>{% endfor %}</table></div>
<p style="font-size:12px;color:#9aa3b2">Edge = model minus DraftKings, toward the team shown. Total edge: + = model over the DraftKings total. Play score = points the line should move our way, for underdogs 4+ off (typical play 1.0; information only). Last 3 vs model = average points better or worse than the model expected over each team's last 3 games; in brackets, the same without hot or cold threes and free throws, which is the part that tends to last (sorting uses it: biggest gap between the two teams first). Best NY line is for the model's side (points + cents rule). Totals are information only, never plays.</p>{% endif %}"""
@app.route("/cbb/table")
def r_table():
    o = opts(); d = today() + timedelta(days=1 if o["day"] == "tomorrow" else 0)
    allg = games(d); g = apply(allg, o)
    q = ("&emin=%s" % o["emin"] if o["emin"] != "" else "") + ("&emax=%s" % o["emax"] if o["emax"] != "" else "") + ("&dogs=1" if o["dogs"] else "")
    cols = [("tip", "Tip"), ("game", "Game"), (None, "Status"), ("dk", "DraftKings"), (None, "Model"), ("edge", "Edge"), (None, "Side"), ("l3", "Last 3 vs model"),
            ("v2edge", "v2 edge"), ("score", "Play score"), ("total", "DK total"), (None, "Model total"), ("tedge", "Total edge"), ("v2tedge", "v2 total edge"),
            (None, "Best NY (side)"), (None, "")]
    nplay = sum(1 for x in g or [] if x["kind"] == "PLAY")
    n = f"{len(g or [])} of {len(allg)}" if allg is not None and o["active"] else len(g or [])
    label = ("Tomorrow " if o["day"] == "tomorrow" else "Today ") + d.strftime("%a %b %-d")
    return page("table", render_template_string(FILTERS, f=o, table=True) + render_template_string(
        TABLE, g=g, f=o, cols=cols, q=q, n=n, nplay=nplay, label=label))
@app.route("/cbb/ratings")
def r_ratings():
    d = L + "/ratings"; fs = sorted(x for x in os.listdir(d) if x.endswith(".csv")) if os.path.isdir(d) else []
    y = past()
    if not fs and not y: return page("ratings", "<p>No ratings yet.</p>")
    ny = {x["team_id"] for x in (rows(R + "/data/external/ny_teams.csv") or [])}
    rs = list(team_stats(y).values()) if y else rows(d + "/" + fs[-1]); q = request.args.get("q", "").strip().lower(); s = request.args.get("sort", "rank")
    mean = {k: sum(num(r[k]) or 0 for r in rs) / len(rs) for k in ("off", "def", "net")}      # show against the average team
    for r in rs: r.update({k: f"{(num(r[k]) or 0) - mean[k]:+.2f}" for k in mean}); r["ny"] = not y and r.get("team_id") in ny
    if q: rs = [r for r in rs if q in r["team"].lower()]
    if s == "team": rs.sort(key=lambda r: r["team"])
    elif s in ("off", "def", "net", "tempo", "games"): rs.sort(key=lambda r: -(num(r[s]) or 0))
    else: rs.sort(key=lambda r: num(r["rank"]) or 0)
    cols = [("rank", "#"), ("team", "Team"), ("off", "Off"), ("def", "Def"), ("net", "Net"), ("tempo", "Tempo"), ("games", "G")]
    return page("ratings", render_template_string(RAT, rs=rs, q=q, sort=s, cols=cols, y=y, pick=pick(y), f=yl(y) + ", final" if y else fs[-1][:-4]))
TEAM = """<div class="bar"><a href="/cbb/ratings{{ ys }}">&larr; all teams</a> <form method="get" action="/cbb/team" style="display:inline"><input name="q" placeholder="find a team" style="width:150px"></form> {{ pick }}</div>
<h1>{{ t.team }}{% if y %}, {{ y|yl }}{% endif %}</h1><div class="note">{{ t.w }}-{{ t.l }}{% if t.conf %} &middot; {% if lg or y %}<a class="tm" href="/cbb/league/{{ t.conf|slug }}{{ ys }}">{{ t.conf }}</a>{% else %}{{ t.conf }}{% endif %} ({{ t.conf_w }}-{{ t.conf_l }}, {{ t.conf_rk|ord }} by our ratings){% endif %}{% if t.ny %} &middot; <span class="tag ny">NY school: not bettable in NY</span>{% endif %} &middot; {% if y %}final numbers, every game in{% else %}numbers through {{ through }}{% endif %}{% if hist %} &middot; <a style="color:inherit" href="#seasons">season by season</a>{% endif %}</div>
<div class="tiles">{% for k, v, n in tiles %}<div class="tile"><small>{{ k }}</small><b>{{ v }}</b><small>{{ n }}</small></div>{% endfor %}</div>
{% if ch %}<h2>Our rank by {{ 'week' if y else 'day' }}</h2><div class="chart" id="rk"><svg viewBox="0 0 {{ ch.w }} {{ ch.h }}" role="img" aria-label="Our rank by {{ 'week, finished' if y else 'day, now' }} {{ ch.now }}">
{% for y, l in ch.yt %}<line x1="{{ ch.l }}" x2="{{ ch.r }}" y1="{{ y }}" y2="{{ y }}" stroke="#262c38"/><text x="{{ ch.l - 6 }}" y="{{ y + 4 }}" text-anchor="end" font-size="11" fill="#9aa3b2">{{ l }}</text>{% endfor %}
{% for x, l in ch.xt %}<text x="{{ x }}" y="{{ ch.h - 4 }}" text-anchor="middle" font-size="11" fill="#9aa3b2">{{ l }}</text>{% endfor %}
<polyline points="{{ ch.pts }}" fill="none" stroke="#c9a227" stroke-width="2" stroke-linejoin="round"/><circle cx="{{ ch.ex }}" cy="{{ ch.ey }}" r="4" fill="#c9a227" stroke="#171b22" stroke-width="2"/><text x="{{ ch.ex + 8 }}" y="{{ ch.ey + 4 }}" font-size="12" fill="#e6e6e6">{{ ch.now }}</text>
<line id="xh" y1="{{ ch.t }}" y2="{{ ch.b }}" stroke="#5a6377" visibility="hidden"/><circle id="xd" r="4" fill="#c9a227" stroke="#171b22" stroke-width="2" visibility="hidden"/></svg><div class="tip"></div></div>
<script>(function(){var D={{ ch.data|tojson }},c=document.getElementById("rk"),s=c.querySelector("svg"),t=c.querySelector(".tip"),h=document.getElementById("xh"),d=document.getElementById("xd");
function mv(e){var r=s.getBoundingClientRect(),k={{ ch.w }}/r.width,x=(e.clientX-r.left)*k,b=D[0];D.forEach(function(p){if(Math.abs(p[0]-x)<Math.abs(b[0]-x))b=p});h.setAttribute("x1",b[0]);h.setAttribute("x2",b[0]);d.setAttribute("cx",b[0]);d.setAttribute("cy",b[1]);h.setAttribute("visibility","visible");d.setAttribute("visibility","visible");
t.textContent=b[2]+": "+b[3]+" (net "+b[4]+")";t.style.display="block";var l=b[0]/k+16;if(l+t.offsetWidth>r.width)l=b[0]/k-t.offsetWidth;t.style.left=Math.max(4,l)+"px";t.style.top="10px"}
function out(){t.style.display="none";h.setAttribute("visibility","hidden");d.setAttribute("visibility","hidden")}s.addEventListener("pointermove",mv);s.addEventListener("pointerdown",mv);s.addEventListener("pointerleave",out)})()</script>{% endif %}
<h2>Against an average opponent</h2><div class="scroll"><table class="ts"><tr><th></th>{% for l in heads %}<th>{{ l }}</th>{% endfor %}</tr>
{% for n, cs in sides %}<tr><td><b>{{ n }}</b></td>{% for v, r, c in cs %}<td>{{ v }}{% if r %}<br><small class="{{ 'dim' if not c else 'good' if r <= 60 else 'bad' if r > nt - 60 else 'dim' }}">{{ r|ord }}</small>{% endif %}</td>{% endfor %}</tr>{% endfor %}</table></div>
<p class="note">Adjusted for opponents and home court; ranks out of {{ nt }}, 1st is best (for the share of shots that are threes, 1st is most). Defense shows what opponents do against them.</p>
{% if zn %}<h2>Where the shots come from</h2><div class="scroll"><table class="ts zn"><tr><th></th><th>Their shots</th><th>They make</th><th>Shots allowed</th><th>Opponents make</th><th>Average team</th></tr>
{% for z in zn %}<tr><td>{{ z.n }}</td>{% for v, r, c in z.cells %}<td>{{ v }}<br><small class="{{ 'dim' if not c else 'good' if r <= 60 else 'bad' if r > nt - 60 else 'dim' }}">{{ r|ord }}{{ '' if c else ' most' }}</small></td>{% endfor %}<td class="dim">{{ z.avg }}</td></tr>{% endfor %}
<tr><td>Shot quality, eFG%</td>{% for v, r in mix %}<td>{{ v }}<br><small class="{{ 'good' if r <= 60 else 'bad' if r > nt - 60 else 'dim' }}">{{ r|ord }}</small></td><td>{{ did[loop.index0][0] }}<br><small class="dim">{{ did[loop.index0][1] }}</small></td>{% endfor %}<td class="dim">{{ mixavg }}</td></tr></table></div>
<p class="note">At the rim = layups, dunks and tips; mid-range = every other two. Adjusted for opponents, and for how each arena's scorer labels shots. Shot quality = the eFG% an average team would shoot from the same spots; next to it, what they really shoot. Making shots at the rim is a skill. Mid-range and three-point percentages bounce around a lot, so trust the shares more.</p>{% endif %}
<h2>Schedule: what the model expected, and what happened</h2><div class="scroll"><table class="ts"><tr><th>Date</th><th class="l">Opponent</th><th>Should</th><th>Did</th><th>Vs model</th><th>Hot shooting</th><th>Without it</th><th>Offense</th><th>Defense</th><th>{{ 'Close' if y else 'DK close' }}</th><th>ATS</th></tr>
{% for g in gs %}{% if g.did %}<tr><td>{{ g.date }}</td><td class="l">{{ g.at }} {% if g.rk %}<a class="tm" href="/cbb/team/{{ g.opp_id }}{{ ys }}">{{ g.opp }}</a> <small class="dim">{{ g.rk }}</small>{% else %}{{ g.opp }}{% endif %}</td><td>{{ g.should or '-' }}</td><td>{{ g.did }}</td>{% for v in (g.beat, g.luck, g.real, g.off, g.dfn) %}<td class="{{ '' if v is none else 'good' if v > 0 else 'bad' if v < 0 else '' }}">{{ '-' if v is none else '%+.1f'|format(v) }}</td>{% endfor %}<td>{{ g.dk }}</td><td>{{ g.ats or '-' }}</td></tr>
{% else %}<tr class="fut"><td>{{ g.date }}</td><td class="l">{{ g.at }} {% if g.rk %}<a class="tm" href="/cbb/team/{{ g.opp_id }}{{ ys }}">{{ g.opp }}</a> <small class="dim">{{ g.rk }}</small>{% else %}{{ g.opp }}{% endif %}</td><td><a class="tm" href="/cbb/game/{{ g.gid }}">{{ g.should }}</a></td><td colspan="8" class="l">{{ g.win }}% to win</td></tr>{% endif %}{% endfor %}</table></div>
<p class="note">Should = {% if y %}what today's model would have said that morning, knowing only the games before it. Close = the closing line{{ ' (about 70% of games have one this far back)' if y < '2019' else '' }}.{% else %}the model's number that morning; games still to come use today's ratings.{% endif %} Vs model = points better or worse than expected. Hot shooting = points from threes and free throws above the shooters' usual rates, minus the opponent's; it mostly doesn't last. Offense and defense = points per 100 possessions better (+) or worse (-) than expected. Small numbers after names are our ranks. No model number against teams outside Division I.</p>
<h2>Players</h2>{% if ps %}<div class="scroll"><table class="ts"><tr>{% for h in ('Player', '', 'G', 'Min', 'Pts', 'Reb', 'Ast', 'Stl', 'Blk', 'TO', '% of pts') + (('At rim', 'Mid-range') if pz else ('2P',)) + ('3P', 'FT', 'eFG', 'Our rating') %}<th>{{ h }}</th>{% endfor %}</tr>
{% for p in ps %}<tr><td>{% if p.no != '' %}<small class="dim">#{{ p.no }}</small> {% endif %}{{ p.name }}{% if p.missed %} <span class="tag" style="background:#6b3a1f">missed last {{ p.missed if p.missed > 1 else 'game' }}</span>{% endif %}</td><td class="dim">{{ p.pos }}</td>{% for v in p.cells %}<td>{{ v }}</td>{% endfor %}</tr>{% endfor %}</table></div>
<p class="note">Per game, except shooting. Our rating = points per 40 minutes better than an average Division I player, from box scores and the team's rating.</p>{% else %}<p>No player numbers yet.</p>{% endif %}
{% if hist %}<h2 id="seasons">Season by season</h2><div class="scroll"><table class="ts"><tr>{% for h in ('Season', 'Record', 'League', 'Finish', 'Before the season', 'Final rank', 'Offense', 'Defense', 'Pace', 'ATS', 'Vs model', 'Shooting luck', 'Postseason') %}<th>{{ h }}</th>{% endfor %}</tr>
{% for q in hist %}<tr{% if q.on %} style="background:#1f2530"{% endif %}><td><a class="tm" href="/cbb/team/{{ t.team_id }}{{ '?season=' ~ q.y if q.y else '' }}">{{ q.label }}</a></td>{% for v in q.cells %}<td>{{ v }}</td>{% endfor %}{% for v in (q.beat, q.luck) %}<td class="{{ '' if v is none else 'good' if v >= 0.05 else 'bad' if v <= -0.05 else '' }}">{{ '-' if v is none else '%+.1f'|format(v) }}</td>{% endfor %}<td>{{ q.post }}</td></tr>{% endfor %}</table></div>
<p class="note">Before the season and final = our national rank with no games played and with all of them in; offense, defense and pace are ranks too. Vs model = points a game better or worse than the model expected. ATS uses the closing line; before 2018-19 only about 70% of games have one. There was no postseason in 2020.</p>{% endif %}"""
app.add_template_filter(lambda y: f"{int(y) - 1}-{int(y) % 100:02d}", "yl")
@app.template_filter("ord")
def ordinal(n):
    try: n = int(float(n))
    except (TypeError, ValueError): return "-"
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"
def rank_days(tid, y=""):   # (date, rank, net) by day since Nov 1 from the daily ratings files; by week for a past season
    if y: return [(q["date"], int(q["rank"]), num(q["net"]) or 0) for q in rows(f"{H}/{y}_ranks.csv.gz") or [] if q["team_id"] == tid]
    d = L + "/ratings"; h = []
    for fn in sorted(x for x in os.listdir(d) if x.endswith(".csv") and x[5:7] != "10") if os.path.isdir(d) else []:
        rs = rows(d + "/" + fn) or []; r = next((q for q in rs if q["team_id"] == tid), None)
        if r: h.append((fn[:-4], int(num(r["rank"]) or 0), (num(r["net"]) or 0) - sum(num(q["net"]) or 0 for q in rs) / len(rs)))
    return h
def rank_chart(h):
    if len(h) < 5: return None
    w, ht, l, rr, t, b = 760, 200, 48, 690, 14, 168
    lo, hi = min(x[1] for x in h), max(x[1] for x in h); pad = max(4, (hi - lo) * .12); lo, hi = max(1, lo - pad), hi + pad
    X = lambda i: round(l + (rr - l) * i / (len(h) - 1), 1); Y = lambda v: round(t + (b - t) * (v - lo) / (hi - lo), 1)
    step = next(s for s in (5, 10, 20, 25, 50, 100, 200) if (hi - lo) / s <= 5)
    yt = [(Y(v), v) for v in range(step, int(hi) + 1, step) if v >= lo]; dt_ = [datetime.strptime(x[0], "%Y-%m-%d") for x in h]
    k = max(1, len(h) // 6); xt = [(X(i), dt_[i].strftime("%b %-d")) for i in range(0, len(h) - k // 2, k)]
    return {"w": w, "h": ht, "l": l, "r": rr, "t": t, "b": b, "yt": yt, "xt": xt, "pts": " ".join(f"{X(i)},{Y(x[1])}" for i, x in enumerate(h)), "ex": X(len(h) - 1), "ey": Y(h[-1][1]),
            "now": ordinal(h[-1][1]), "data": [[X(i), Y(x[1]), dt_[i].strftime("%b %-d"), ordinal(x[1]), f"{x[2]:+.1f}"] for i, x in enumerate(h)]}
def team_games(tid, ts, y=""):
    rk = lambda i: (ts.get(i) or {}).get("rank"); day = lambda d: datetime.strptime(d, "%Y-%m-%d").strftime("%a %b %-d"); out, seen = [], set()
    for g in rows(f"{H}/{y}_games.csv.gz" if y else L + "/teams/games.csv") or []:
        if g["team_id"] != tid: continue
        seen.add(g["game_id"]); f = {k: num(g[k]) for k in ("pts", "opp_pts", "should", "opp_should", "beat", "luck", "dk", "off_should", "off_did", "def_should", "def_did")}
        d = lambda a, b: None if f[a] is None or f[b] is None else f[a] - f[b]
        out.append({"k": g["date"], "date": day(g["date"]), "at": {"H": "vs", "A": "@", "N": "vs (n)"}.get(g["site"], ""), "opp": g["opp"], "opp_id": g["opp_id"], "rk": rk(g["opp_id"]),
                    "should": None if f["should"] is None else f"{f['should']:.0f}-{f['opp_should']:.0f}", "did": f"{'W' if f['pts'] > f['opp_pts'] else 'L'} {f['pts']:.0f}-{f['opp_pts']:.0f}" + ("" if g["ot"] in ("0", "") else " OT"),
                    "beat": f["beat"], "luck": f["luck"], "real": d("beat", "luck"), "off": d("off_did", "off_should"), "dfn": d("def_should", "def_did"), "dk": "-" if f["dk"] is None else sp(f["dk"]), "ats": g["ats"]})
    for g in () if y else rows(L + "/teams/schedule.csv") or []:
        if tid not in (g["home_id"], g["away_id"]) or g["game_id"] in seen: continue
        h = g["home_id"] == tid; m, t = num(g["pred_margin"]) or 0, num(g["pred_total"]) or 0; w = num(g["home_win"]) or 0; o = g["away_id"] if h else g["home_id"]
        a, b = (t + (m if h else -m)) / 2, (t - (m if h else -m)) / 2
        out.append({"gid": g["game_id"], "k": g["date"], "date": day(g["date"]), "at": "vs (n)" if g["neutral"] == "True" else "vs" if h else "@", "opp": g["away"] if h else g["home"], "opp_id": o, "rk": rk(o), "should": f"{a:.0f}-{b:.0f}", "did": None,
                    "win": min(99, max(1, round(100 * (w if h else 1 - w))))})
    return sorted(out, key=lambda g: g["k"])
@app.route("/cbb/team")
def r_team_find():
    q = request.args.get("q", "").strip().lower(); ts = team_stats().values(); m = [t for t in ts if q and q in t["team"].lower()]
    e = [t for t in m if t["team"].lower() == q]
    if len(e or m) == 1: return redirect("/cbb/team/" + (e or m)[0]["team_id"])
    return redirect("/cbb/ratings?" + urlencode({"q": q}))
@app.route("/cbb/team/<int:tid>")
def r_team(tid):
    tid = str(tid); y = past(); ts = team_stats(y); t = ts.get(tid); hr = [q for q in rows(H + "/seasons.csv.gz") or [] if q["team_id"] == tid][::-1]
    if not t: return page("ratings", Markup("<p>No sheet for that team{}. {}</p>").format(f" in {yl(y)}" if y else " yet", pick(y, [q["season"] for q in hr]) if hr else ""))
    t["ny"] = not y and tid in {x["team_id"] for x in (rows(R + "/data/external/ny_teams.csv") or [])}
    n = lambda k, f="{:.1f}": "-" if num(t.get(k)) is None else f.format(num(t[k])); rk = lambda k: int(num(t.get(k)) or 0) or None; l3 = None if y else last3(t); gs = team_games(tid, ts, y); rd = rank_days(tid, y)
    tiles = [("Our rating", ordinal(t["rank"]), f"{n('net', '{:+.1f}')} per 100 vs average"), ("Offense", n("off_eff"), ordinal(t["off_rk"])), ("Defense", n("def_eff"), ordinal(t["def_rk"])),
             ("Pace", n("tempo"), ordinal(t["tempo_rk"]) + " fastest"), ("Against the spread", ats(t), "vs the closing line" if y else "vs DraftKings' close")]
    if y: tiles += [("Before the season", ordinal(t["pre_rk"]), f"finished {ordinal(t['rank'])}"), ("League", place(t["place"]), f"{t['conf_w']}-{t['conf_l']}" + (", won the league tournament" if t["champ"] == "1" else "")), ("Postseason", t["post"] or "-", "" if t["post"] else "cancelled in 2020" if y == "2020" else "none"),
                    ("Vs model", n("beat", "{:+.1f}"), "points a game vs expected")]
    if l3: tiles.append((f"Last {l3['n']} vs model", f"{l3['beat']:+.1f}", "" if l3["real"] is None else f"{l3['real']:+.1f} without hot shooting"))
    lg = None if y else next((r for r in league_rows() if r["team_id"] == tid), None)
    if lg: tiles.append(("Should finish, league", lg["proj"], f"{ordinal(round(lg['place']))} place on average, {lg['first'] if lg['share'] else '0%'} to finish first"))
    if num(t.get("luck")) is not None: tiles.append(("Shooting luck", n("luck", "{:+.1f}"), f"points a game, {ordinal(t['luck_rk'])} luckiest"))
    ks = [("efg", "eFG%"), ("fg2", "2P%"), ("fg3", "3P%"), ("r3a", "3s, % of shots"), ("tov", "Turnovers %"), ("orb", "Off. boards %"), ("ftr", "FT per 100 shots")]
    sides = [("Offense", [(n("off_eff"), rk("off_rk"), 1)] + [(n("o_" + k), rk(f"o_{k}_rk"), k != "r3a") for k, _ in ks] + [(n("o_ft"), rk("o_ft_rk"), 1)]),
             ("Defense", [(n("def_eff"), rk("def_rk"), 1)] + [(n("d_" + k), rk(f"d_{k}_rk"), k != "r3a") for k, _ in ks] + [("", None, 0)])]
    zn, mix, did, mixavg = [], [], [], ""; pr = rows(f"{H}/{y}_players.csv.gz" if y else L + "/teams/players.csv") or []; pz = bool(pr) and "rima" in pr[0]
    if num(t.get("o_rim")) is not None and (pz or y):
        mean = lambda k: sum(num(q[k]) or 0 for q in ts.values()) / len(ts)
        zn = [{"n": lab, "cells": [(n("o_" + a) + "%", rk(f"o_{a}_rk"), 0), (n("o_" + b) + "%", rk(f"o_{b}_rk"), 1), (n("d_" + a) + "%", rk(f"d_{a}_rk"), 0), (n("d_" + b) + "%", rk(f"d_{b}_rk"), 1)], "avg": f"{mean('o_' + a):.0f}% of shots, make {mean('o_' + b):.0f}%"}
              for lab, a, b in (("At the rim", "rim", "rimfg"), ("Mid-range", "mid", "midfg"), ("Threes", "r3a", "fg3"))]
        mix, did, mixavg = [(n(s + "_mix"), rk(s + "_mix_rk")) for s in "od"], [(n(s + "_efg"), f"{w} {ordinal(t[s + '_efg_rk'])}") for s, w in (("o", "shoot"), ("d", "allow"))], f"{mean('o_mix'):.1f}"
    ps = []
    for p in pr:
        if p["team_id"] != tid: continue
        v = {k: num(p[k]) or 0 for k in ("g", "fgm", "fga", "fg3m", "fg3a", "ftm", "fta")} | {"missed": 0 if y else num(p["missed"]) or 0}; f = lambda k: "-" if num(p[k]) is None else f"{num(p[k]):.1f}"
        sh = lambda m, a: f"{m:.0f}-{a:.0f}" + (f" {m / a:.3f}".replace(" 0.", " .") if a else ""); no = num(p["no"])
        ps.append({"name": p["name"], "no": "" if no is None else f"{no:.0f}", "pos": p["pos"], "missed": int(v["missed"]), "cells": [f"{v['g']:.0f}"] + [f(k) for k in ("min_g", "pts_g", "reb_g", "ast_g", "stl_g", "blk_g", "tov_g")]
                   + [f"{num(p['share']) or 0:.0f}%"] + ([sh(num(p["rimm"]) or 0, num(p["rima"]) or 0), sh(num(p["midm"]) or 0, num(p["mida"]) or 0)] if pz else [sh(v["fgm"] - v["fg3m"], v["fga"] - v["fg3a"])]) + [sh(v["fg3m"], v["fg3a"]), sh(v["ftm"], v["fta"]), f"{100 * (v['fgm'] + .5 * v['fg3m']) / v['fga']:.1f}" if v["fga"] else "-",
                      "-" if num(p["rating"]) is None else f"{num(p['rating']) + 0.0:+.1f}"]})
    done = [g for g in gs if g["did"]]; hist = []
    def row(q, k, label, pre, fin, post): return {"y": k, "on": k == y, "label": label, "beat": num(q.get("beat")), "luck": num(q.get("luck")), "post": post, "cells": [f"{q['w']}-{q['l']}", f"{q['conf']} {q['conf_w']}-{q['conf_l']}", fin, pre, ordinal(q["rank"]), ordinal(q["off_rk"]), ordinal(q["def_rk"]), ordinal(q["tempo_rk"]), ats(q)]}
    if hr:
        c = t if not y else team_stats().get(tid); now = today(); v = [g["beat"] for g in (gs if not y else team_games(tid, {})) if g["did"] and g["beat"] is not None]; cd = rd if not y else rank_days(tid)
        if c: hist.append(row({**c, "beat": sum(v) / len(v) if v else None}, "", yl(now.year + (now.month > 6)) + " so far", ordinal(cd[0][1]) if cd else "-", "-", "-"))
        hist += [row(q, q["season"], yl(q["season"]), ordinal(q["pre_rk"]), place(q["place"]) + (", won tournament" if q["champ"] == "1" else ""), q["post"] or "-") for q in hr]
    return page("ratings", render_template_string(TEAM, t=t, y=y, ys="?season=" + y if y else "", pick=pick(y, [q["season"] for q in hr]), hist=hist, pz=pz, lg=lg, tiles=tiles, ch=rank_chart(rd), heads=["Points per 100"] + [l for _, l in ks] + ["FT%"], sides=sides, nt=len(ts), zn=zn, mix=mix, did=did, mixavg=mixavg, gs=gs, ps=ps, through=done[-1]["date"] if done else "the preseason"))
LEAGUES = """<div class="bar"><b>Leagues</b> &middot; best to worst by average team rating</div>{% if ls %}<div class="scroll"><table class="ts"><tr><th>#</th><th class="l">League</th><th>Teams</th><th>Avg rating</th><th>In our top 50</th><th class="l">Favorites to finish first</th></tr>
{% for l in ls %}<tr><td>{{ loop.index }}</td><td class="l"><a class="tm" href="/cbb/league/{{ l.name|slug }}">{{ l.name }}</a></td><td>{{ l.n }}</td><td>{{ '%+.1f'|format(l.net) }}</td><td>{{ l.top or '-' }}</td><td class="l">{% for t in l.fav %}<a class="tm" href="/cbb/team/{{ t.team_id }}">{{ t.team }}</a> <small class="dim">{{ t.first }}</small>{{ ', ' if not loop.last else '' }}{% endfor %}</td></tr>{% endfor %}</table></div>
<p class="note">Rating = points per 100 possessions better than an average Division I team. Finish first = at least a share of the regular-season title.</p>{% else %}<p>No league numbers yet.</p>{% endif %}"""
LEAGUE = """<div class="bar"><a href="/cbb/leagues">&larr; all leagues</a> <select onchange="location='/cbb/league/'+this.value" aria-label="League">{% for n in names %}<option value="{{ n|slug }}"{{ ' selected' if n == name else '' }}>{{ n }}</option>{% endfor %}</select> {{ pick }}</div>
<h1>{{ name }}</h1><div class="note">{{ rank|ord }} best of {{ names|length }} leagues by average rating &middot; order: {% for k, t in (('', 'standings'), ('proj', 'projected finish'), ('rating', 'our rating')) %}{% if k == sort %}<b>{{ t }}</b>{% else %}<a style="color:inherit" href="?sort={{ k }}">{{ t }}</a>{% endif %}{{ ' | ' if not loop.last else '' }}{% endfor %}</div>
<div class="scroll"><table class="ts"><tr>{% for h in ('Team', 'League', 'All games', 'Our rating', 'Should finish', 'Likely wins', 'Finish first', 'Avg place', 'Games left', 'Schedule left', 'ATS') %}<th>{{ h }}</th>{% endfor %}</tr>
{% for t in ts %}<tr><td><small class="dim">{{ loop.index }}</small> <a class="tm" href="/cbb/team/{{ t.team_id }}">{{ t.team }}</a></td><td><b>{{ t.w }}-{{ t.l }}</b></td><td>{{ t.all }}</td><td>{{ t.net }} <small class="dim">{{ t.rank|ord }}</small></td><td>{{ t.proj }}</td><td>{{ t.range }}</td><td class="{{ 'pos' if t.share >= 0.25 else '' }}">{{ t.first }}</td><td>{{ '%.1f'|format(t.place) }}</td><td>{{ t.left }}</td><td>{{ t.hard }}</td><td>{{ t.ats }}</td></tr>{% endfor %}</table></div>
<p class="note">The rest of the league season played out 20,000 times at today's ratings. Should finish = average final league record. Likely wins = the middle 80% of runs. Finish first = at least a share of the regular-season title. Schedule left: 1st is the hardest in the league. Small numbers after ratings are our national ranks. ATS = all games against DraftKings' close. League tournaments, and league mates meeting in November or December events, don't count in the league record.</p>
{% if gs %}<h2>Next league games</h2><div class="scroll"><table class="ts"><tr><th>Date</th><th class="l">Game</th><th>Model</th><th>Chance to win</th></tr>{% for g in gs %}<tr><td>{{ g.date }}</td><td class="l"><a class="tm" href="/cbb/team/{{ g.away_id }}">{{ g.away }}</a> {{ g.at }} <a class="tm" href="/cbb/team/{{ g.home_id }}">{{ g.home }}</a></td><td><a class="tm" href="/cbb/game/{{ g.game_id }}">{{ g.line }}</a></td><td>{{ g.win }}</td></tr>{% endfor %}</table></div>{% endif %}
{% if done %}<h2>Latest league results</h2><div class="scroll"><table class="ts"><tr><th>Date</th><th class="l">Game</th><th>Model had</th><th>ATS</th></tr>{% for g in done %}<tr><td>{{ g.date }}</td><td class="l">{{ g.text }}</td><td>{{ g.line }}</td><td>{{ g.ats }}</td></tr>{% endfor %}</table></div>{% endif %}"""
@app.template_filter("slug")
def slug(n): return n.lower().replace(" ", "-")
def pct(p): return "-" if p is None or p <= 0 else "<1%" if p < .01 else ">99%" if .99 < p < 1 else f"{100 * p:.0f}%"
def league_rows():   # standings and projections per team (cbb.predict.leagues)
    out, ts = [], team_stats()
    for r in rows(L + "/teams/leagues.csv") or []:
        t = ts.get(r["team_id"])
        if not t: continue
        f = lambda k: num(r[k]) or 0; w = f("proj_w"); lo, hi = round(f("lo")), round(f("hi"))
        out.append({"team_id": r["team_id"], "team": t["team"], "conf": r["conf"], "w": int(f("w")), "l": int(f("l")), "all": f"{t['w']}-{t['l']}", "net": f"{num(t['net']) or 0:+.1f}", "netv": num(t["net"]) or 0, "rank": int(num(t["rank"]) or 0),
                    "pw": w, "proj": f"{w:.1f}-{f('games') - w:.1f}", "range": f"{lo}-{hi}" if hi > lo else f"{lo}", "share": f("share"), "first": pct(f("share")), "place": f("place"), "left": int(f("left")),
                    "hard": ordinal(r["hard_rk"]) if f("left") else "-", "ats": f"{t['ats_w']}-{t['ats_l']}" + (f"-{t['ats_p']}" if t["ats_p"] != "0" else "")})
    return out
def league_list():
    by = {}
    for r in league_rows(): by.setdefault(r["conf"], []).append(r)
    ls = [{"name": k, "n": len(v), "net": sum(t["netv"] for t in v) / len(v), "top": sum(t["rank"] <= 50 for t in v), "fav": sorted(v, key=lambda t: -t["share"])[:3], "ts": v} for k, v in by.items()]
    return sorted(ls, key=lambda q: -q["net"])
@app.route("/cbb/leagues")
def r_leagues(): return page("leagues", render_template_string(LEAGUES, ls=league_list()))
@app.route("/cbb/league/<name>")
def r_league(name):
    if past(): return past_league(name, past())
    ls = league_list(); i = next((i for i, q in enumerate(ls) if slug(q["name"]) == name), None)
    if i is None: return page("leagues", "<p>No standings for that league yet.</p>")
    q = ls[i]; s = request.args.get("sort", ""); s = s if s in ("proj", "rating") else ""; nm = {t["team_id"]: t["team"] for t in q["ts"]}
    ts = sorted(q["ts"], key=lambda t: t["rank"] if s == "rating" else (-t["pw"], t["place"]) if s else (t["l"] - t["w"], -t["w"], -t["pw"]))
    day = lambda d: datetime.strptime(d, "%Y-%m-%d").strftime("%a %b %-d"); gs, done = [], []
    for g in rows(L + "/teams/schedule.csv") or []:
        if g.get("league") != "True" or g["home_id"] not in nm or g["away_id"] not in nm or g["date"] < str(today()): continue
        m, w = num(g["pred_margin"]) or 0, num(g["home_win"]) or 0; f, p = (g["home"], w) if m >= 0 else (g["away"], 1 - w)
        gs.append({**g, "date": day(g["date"]), "k": g["date"], "at": "vs (n)" if g["neutral"] == "True" else "@", "line": line(g["home"], g["away"], m), "win": f"{f} {min(99, round(100 * p))}%"})
    gs.sort(key=lambda g: g["k"]); gs = [g for g in gs if g["k"] <= gs[min(len(gs), 8) - 1]["k"]][:20]      # whole days, about the next eight games
    for g in rows(L + "/teams/games.csv") or []:
        if g["conf"] != "1" or g["team_id"] not in nm: continue
        a, b = num(g["pts"]) or 0, num(g["opp_pts"]) or 0
        if a < b: continue                                                                                       # one row per game: the winner's
        m = None if num(g["should"]) is None else num(g["should"]) - num(g["opp_should"]); at = {"H": "vs", "A": "@", "N": "vs (n)"}.get(g["site"], "")
        done.append({"k": g["date"], "date": day(g["date"]), "text": f"{nm[g['team_id']]} {a:.0f}, {at} {g['opp']} {b:.0f}" + ("" if g["ot"] in ("0", "") else " (OT)"), "line": "-" if m is None else line(nm[g["team_id"]], g["opp"], m),
                     "ats": {"W": f"{nm[g['team_id']]} covered", "L": f"{g['opp']} covered", "P": "push"}.get(g["ats"], "-")})
    done.sort(key=lambda g: g["k"], reverse=True)
    return page("leagues", render_template_string(LEAGUE, pick=pick(""), name=q["name"], names=sorted(x["name"] for x in ls), rank=i + 1, ts=ts, sort=s, gs=gs, done=done[:10]))
PAST = """<div class="bar"><a href="/cbb/ratings?season={{ y }}">&larr; {{ yl }} ratings</a> <select onchange="location='/cbb/league/'+this.value+'?season={{ y }}'" aria-label="League">{% for n in names %}<option value="{{ n|slug }}"{{ ' selected' if n == name else '' }}>{{ n }}</option>{% endfor %}</select> {{ pick }}</div>
<h1>{{ name }}, {{ yl }}</h1><div class="note">{% if name != 'Independent' %}{{ rank|ord }} best of {{ nl }} leagues by average rating &middot; {% endif %}final standings</div>
<div class="scroll"><table class="ts"><tr>{% for h in ('Team', 'League', 'All games', 'Our rating', 'Before the season', 'Offense', 'Defense', 'ATS', 'Vs model', 'Postseason') %}<th>{{ h }}</th>{% endfor %}</tr>
{% for t in ts %}<tr><td><small class="dim">{{ t.pl }}</small> <a class="tm" href="/cbb/team/{{ t.team_id }}?season={{ y }}">{{ t.team }}</a>{% if t.champ == '1' %} <span class="tag" style="background:#1f5a36">won tournament</span>{% endif %}</td><td><b>{{ t.conf_w }}-{{ t.conf_l }}</b></td><td>{{ t.w }}-{{ t.l }}</td><td>{{ t.netf }} <small class="dim">{{ t.rank|ord }}</small></td><td>{{ t.pre_rk|ord }}</td><td>{{ t.off_rk|ord }}</td><td>{{ t.def_rk|ord }}</td><td>{{ t.ats }}</td><td class="{{ '' if t.beatv is none else 'good' if t.beatv >= 0.05 else 'bad' if t.beatv <= -0.05 else '' }}">{{ '-' if t.beatv is none else '%+.1f'|format(t.beatv) }}</td><td>{{ t.post or '-' }}</td></tr>{% endfor %}</table></div>
<p class="note">Our rating = final, tournament games included, in points per 100 possessions better than an average Division I team; small numbers are national ranks. Vs model = points a game better or worse than the model expected. ATS uses the closing line{{ ' (about 70% of games have one this far back)' if y < 2019 else '' }}.</p>"""
def yl(y): return f"{int(y) - 1}-{int(y) % 100:02d}"      # 2026 -> 2025-26
def past(): y = request.args.get("season", ""); return y if y.isdigit() and os.path.exists(f"{H}/{y}_stats.csv.gz") else ""
def seasons():
    try: return sorted({x[:4] for x in os.listdir(H) if x.endswith("_stats.csv.gz")}, reverse=True)
    except FileNotFoundError: return []
def pick(y, have=None):   # season picker; '' = this season
    ys = seasons() if have is None else have; now = today(); cur = yl(now.year + (now.month > 6))
    if not ys: return ""
    return Markup('<select onchange="location=location.pathname+(this.value?\'?season=\'+this.value:\'\')" aria-label="Season"><option value="">{}</option>').format(cur) + Markup("").join(Markup('<option value="{}"{}>{}</option>').format(k, Markup(" selected") if k == y else "", yl(k)) for k in ys) + Markup("</select>")
def place(p): return "-" if not p else ("T-" + ordinal(p[2:]) if p.startswith("T-") else ordinal(p))
def ats(t): return f"{t['ats_w']}-{t['ats_l']}" + (f"-{t['ats_p']}" if t["ats_p"] != "0" else "")
def past_league(name, y):
    by = {}
    for t in team_stats(y).values(): by.setdefault(t["conf"], []).append(t)
    ls = sorted(((k, sum(num(t["net"]) or 0 for t in v) / len(v)) for k, v in by.items()), key=lambda q: (q[0] == "Independent", -q[1])); i = next((i for i, q in enumerate(ls) if slug(q[0]) == name), None)
    if i is None: return page("leagues", Markup("<p>No league by that name in {}. {}</p>").format(yl(y), pick(y)))
    ts = by[ls[i][0]]
    for t in ts: t.update(pl=place(t["place"]), netf=f"{num(t['net']) or 0:+.1f}", ats=ats(t), beatv=num(t["beat"]))
    ts.sort(key=lambda t: (int((t["place"] or "99").replace("T-", "")), int(t["rank"])))
    return page("leagues", render_template_string(PAST, y=int(y), yl=yl(y), name=ls[i][0], names=sorted(q[0] for q in ls), nl=sum(q[0] != "Independent" for q in ls), rank=i + 1, ts=ts, pick=pick(y)))
GAME = """{% if x %}<div class="two"><div>""" + CARD + """</div>{% if moves %}<div><h2 style="margin-top:0">DraftKings' line so far</h2><div class="scroll"><table class="ts"><tr><th>When</th><th>DraftKings</th><th>Model then</th></tr>{% for m in moves %}<tr><td>{{ m.t }}</td><td>{{ m.dk }}</td><td>{{ m.m }}</td></tr>{% endfor %}</table></div><p class="note">Checked every 30 minutes, every 10 from 4 to 10 pm ET; one row per change.</p></div>{% endif %}</div>{% else %}<h1>{{ A.team }} {{ 'vs' if neutral else '@' }} {{ H.team }}</h1><p class="note">{{ date }}. No line yet. At today's ratings the model has {{ proj }}.</p>{% endif %}
{% if luck %}<p class="note">Hot-shooting pick: {{ luck.team }}, because {{ luck.opp }} has been the luckier shooting team by {{ luck.gap }} points a game{{ luck.why }}. Separate from the model's rule.</p>{% endif %}
<div class="two"><div><h2>Side by side</h2><table class="ts sbs"><tr><th></th><th><a class="tm" href="/cbb/team/{{ A.team_id }}">{{ A.team }}</a></th><th><a class="tm" href="/cbb/team/{{ H.team_id }}">{{ H.team }}</a></th></tr>
{% for n, a, h in side %}<tr><td>{{ n }}</td><td>{{ a }}</td><td>{{ h }}</td></tr>{% endfor %}</table></div>
{% if bk %}<div><h2>Every book</h2><div class="scroll"><table class="ts"><tr><th>Book</th><th>{{ A.team }}</th><th>{{ H.team }}</th><th>Total</th></tr>{% for b in bk %}<tr><td>{{ b.book }}{% if not b.ny %} <small class="dim">offshore</small>{% endif %}</td><td class="{{ 'good' if b.ba else '' }}">{{ b.a }}</td><td class="{{ 'good' if b.bh else '' }}">{{ b.h }}</td><td>{{ b.t }}</td></tr>{% endfor %}</table></div>
<p class="note">Green = best NY line for that team (half a point counts the same as 10 cents). As of {{ bkt }}.{% if x and x.ny %} NY books can't take bets on this game (NY school).{% endif %}</p></div>{% endif %}</div>
{% for t in ball %}<h2>When {{ t.o }} has the ball</h2><div class="scroll"><table class="ts"><tr><th></th><th>{{ t.o }} offense</th><th>{{ t.d }} defense</th><th>Expected</th><th>Average team</th><th>Better by rank</th></tr>
{% for r in t.rows %}<tr><td>{{ r.n }}</td><td>{{ r.o }} <small class="dim">{{ r.ok|ord }}</small></td><td>{{ r.d }} <small class="dim">{{ r.dk|ord }}</small></td><td>{{ r.e }}</td><td class="dim">{{ r.m }}</td><td>{{ r.w }}</td></tr>{% endfor %}</table></div>{% endfor %}
<p class="note">Adjusted for opponents. Expected puts this offense and this defense together. Better by rank shows only gaps of 75+ places. The model already counts both teams' overall strength, so this is for seeing how, not extra points to add.</p>
<h2>Who's playing</h2><div class="two">{% for t in squads %}<div><b>{{ t.team }}</b>{% if t.rep %} <small class="dim">{{ t.rep }}</small>{% endif %}<table class="ts"><tr><th>Player</th><th>Min</th><th>Pts</th><th>Our rating</th></tr>{% for p in t.ps %}<tr><td>{{ p.name }}{% if p.st and (p.st != 'Available' or p.missed) %} <span class="tag" style="background:{{ '#6b2d2d' if p.st in ('Out', 'Doubtful') else '#1f5a36' if p.st == 'Available' else '#6b3a1f' }}">{{ p.st }}</span>{% endif %}{% if p.missed %} <span class="tag" style="background:#6b3a1f">missed last {{ p.missed if p.missed > 1 else 'game' }}</span>{% endif %}</td><td>{{ p.min }}</td><td>{{ p.pts }}</td><td>{{ p.r }}</td></tr>{% endfor %}</table>{% if t.also %}<p class="note">Also on the report: {{ t.also }}</p>{% endif %}</div>{% endfor %}</div>
<p class="note">Top nine by minutes. Missed games come from box scores, which run about a day behind. Out / Questionable come from the league's own report, when there is one (six leagues, league games only).</p>
<h2>Last five games</h2><div class="two">{% for t in form %}<div class="scroll"><b>{{ t.team }}</b><table class="ts"><tr><th>Date</th><th class="l">Opponent</th><th>Did</th><th>Vs model</th><th>Without hot shooting</th></tr>{% for g in t.gs %}<tr><td>{{ g.date }}</td><td class="l">{{ g.at }} {{ g.opp }}</td><td>{{ g.did }}</td>{% for v in (g.beat, g.real) %}<td class="{{ '' if v is none else 'good' if v > 0 else 'bad' if v < 0 else '' }}">{{ '-' if v is none else '%+.1f'|format(v) }}</td>{% endfor %}</tr>{% endfor %}</table></div>{% endfor %}</div>
{% if common %}<h2>Common opponents</h2><div class="scroll"><table class="ts"><tr><th>Opponent</th><th>{{ A.team }}</th><th>Vs model</th><th>{{ H.team }}</th><th>Vs model</th></tr>{% for c in common %}<tr><td>{{ c.opp }}</td>{% for g in (c.a, c.h) %}<td>{{ g.at }} {{ g.did }}</td><td class="{{ '' if g.beat is none else 'good' if g.beat > 0 else 'bad' if g.beat < 0 else '' }}">{{ '-' if g.beat is none else '%+.1f'|format(g.beat) }}</td>{% endfor %}</tr>{% endfor %}</table></div>{% endif %}"""
def find_game(gid):   # the card's data if the game is on a posted slate, else its row on the season schedule
    for k in (0, 1, 2, -1):
        for x in games(today() + timedelta(days=k)) or []:
            if x["gid"] == gid: return x, None
    return None, next((g for g in rows(L + "/teams/schedule.csv") or [] if g["game_id"] == gid), None)
def squad(tid, team, gid):   # top players, with the league report's status when there is one (cbb.model.reports)
    rp = [r for r in rows(L + "/availability/current.csv") or [] if r["game_id"] == gid and r["team_id"] == tid]; st = {r["athlete_id"]: r["status"] for r in rp if r["athlete_id"]}; ps = []
    for p in rows(L + "/teams/players.csv") or []:
        if p["team_id"] != tid: continue
        f = lambda k: "-" if num(p[k]) is None else f"{num(p[k]):.1f}"
        ps.append({"id": p["athlete_id"], "name": p["name"], "st": st.get(p["athlete_id"], ""), "missed": int(num(p["missed"]) or 0), "min": f("min_g"), "pts": f("pts_g"), "r": "-" if num(p["rating"]) is None else f"{num(p['rating']) + 0.0:+.1f}"})
    top = {p["id"] for p in ps[:9]}
    return {"team": team, "rep": f"{rp[0]['conf']} report, {when(rp[0]['seen_utc'])}" if rp else "", "ps": ps[:9], "also": ", ".join(f"{r['player']} ({r['status']})" for r in rp if r["status"] != "Available" and r["athlete_id"] not in top)}
def line_moves(x):   # every change of DraftKings' line for this game, from the prediction log
    d = datetime.strptime(x["date"], "%Y-%m-%d"); ms = sorted({(d - timedelta(days=4)).strftime("%Y-%m"), d.strftime("%Y-%m")}); out, last = [], None
    for m in ms:
        for r in rows(f"{L}/predictions/log_{m}.csv") or []:
            v = num(r["market_margin"])
            if r["game_id"] != x["gid"] or v is None or (x["start"] and r["run_utc"][:16] >= x["start"][:16]): continue
            k = 1 if r["home"] == x["home"] else -1
            if v * k != last: last = v * k; out.append({"t": when(r["run_utc"]), "dk": line(x["home"], x["away"], last), "m": line(x["home"], x["away"], None if num(r["pred_margin"]) is None else k * num(r["pred_margin"]))})
    return out
@app.route("/cbb/game/<gid>")
def r_game(gid):
    x, g = find_game(gid); ts = team_stats()
    if not x and not g: return page("today", "<p>That game isn't on the schedule we have.</p>")
    aid, hid, date = (x["aid"], x["hid"], x["date"]) if x else (g["away_id"], g["home_id"], g["date"]); A, H = ts.get(aid), ts.get(hid)
    if not A or not H: return page("today", (render_template_string('<div class="mu">' + CARD + "</div>", x=x, solo=True) if x else "") + "<p>No team numbers for this game yet.</p>")
    f = lambda t, k, s="{:.1f}": "-" if num(t.get(k)) is None else s.format(num(t[k])); o = lambda t, k: ordinal(t.get(k)); small = lambda a, b: Markup('{} <small class="dim">{}</small>').format(a, b)
    ga, gh = team_games(aid, ts), team_games(hid, ts); dA, dH = [q for q in ga if q["did"] and q["k"] < date], [q for q in gh if q["did"] and q["k"] < date]
    def rest(d):
        if not d: return "-"
        n = (datetime.strptime(date, "%Y-%m-%d") - datetime.strptime(d[-1]["k"], "%Y-%m-%d")).days
        return "played yesterday" if n == 1 else f"{n} days since last game"
    l3 = lambda t: "-" if not last3(t) else small(f"{last3(t)['beat']:+.1f}", "" if last3(t)["real"] is None else f"{last3(t)['real']:+.1f} without hot shooting")
    pair = lambda n, fn: (n, fn(A), fn(H))
    side = [pair("Record", lambda t: f"{t['w']}-{t['l']}"), pair("Our rating", lambda t: small(f(t, "net", "{:+.1f}"), o(t, "rank"))), pair("Offense", lambda t: small(f(t, "off_eff"), o(t, "off_rk"))),
            pair("Defense", lambda t: small(f(t, "def_eff"), o(t, "def_rk"))), pair("Pace", lambda t: small(f(t, "tempo"), o(t, "tempo_rk") + " fastest")), pair("Against the spread", lambda t: f"{t['ats_w']}-{t['ats_l']}" + (f"-{t['ats_p']}" if t["ats_p"] != "0" else "")),
            pair("Last 3 vs model", l3), pair("Shooting luck, pts a game", lambda t: small(f(t, "luck", "{:+.1f}"), "" if num(t.get("luck_rk")) is None else o(t, "luck_rk") + " luckiest")), ("Rest", rest(dA), rest(dH))]
    ks = [("efg", "eFG%"), ("fg2", "2P%"), ("fg3", "3P%"), ("r3a", "3s, % of shots"), ("tov", "Turnovers %"), ("orb", "Off. boards %"), ("ftr", "FT per 100 shots")]; ball = []
    if num(A.get("o_rim")) is not None and num(H.get("o_rim")) is not None:
        ks = [("efg", "eFG%"), ("rim", "At the rim, % of shots"), ("rimfg", "FG% at the rim"), ("mid", "Mid-range, % of shots"), ("midfg", "FG% mid-range"), ("r3a", "Threes, % of shots"), ("fg3", "3P%"), ("tov", "Turnovers %"), ("orb", "Off. boards %"), ("ftr", "FT per 100 shots")]
    for O, D in ((A, H), (H, A)):
        rs = []
        for k, lab in [("eff", "Points per 100")] + ks:
            a, b = ("off_eff", "def_eff") if k == "eff" else ("o_" + k, "d_" + k); ra, rb = ("off_rk", "def_rk") if k == "eff" else (a + "_rk", b + "_rk")
            m = [num(t[a]) for t in ts.values() if num(t.get(a)) is not None]; m = sum(m) / len(m); gap = (num(D[rb]) or 0) - (num(O[ra]) or 0)
            rs.append({"n": lab, "o": f(O, a), "ok": O[ra], "d": f(D, b), "dk": D[rb], "e": f"{num(O[a]) + num(D[b]) - m:.1f}", "m": f"{m:.1f}", "w": "" if k in ("r3a", "rim", "mid") or abs(gap) < 75 else f"{(O if gap > 0 else D)['team']} by {abs(gap):.0f}"})
        ball.append({"o": O["team"], "d": D["team"], "rows": rs})
    bs = [b for b in rows(L + "/books_latest.csv") or [] if b["game_id"] == gid]; bk = []
    if bs:
        ny = [b for b in bs if b["ny"] == "True"]; ba, bh = best(ny, False), best(ny, True)
        def cell(b, home):
            v, p = num(b["home_spread"]), num(b["home_spread_price" if home else "away_spread_price"])
            top = bh if home else ba; val = lambda pts, pr: round(pts + cents(pr) / 20, 3)
            return ("-", False) if v is None else (f"{sp(v if home else -v)} ({odds(p) or '-110'})", b["ny"] == "True" and top is not None and val(v if home else -v, p) == val(top[0], top[1]))
        for b in sorted(bs, key=lambda q: (q["ny"] != "True", q["book"])):
            (a, ia), (h, ih) = cell(b, False), cell(b, True); bk.append({"book": b["book"], "ny": b["ny"] == "True", "a": a, "h": h, "ba": ia, "bh": ih, "t": "-" if num(b.get("total")) is None else f"{num(b['total']):g}"})
    lk = next((q for q in rows(L + "/luck_log.csv") or [] if q["game_id"] == gid and (num(q["signs"]) or 0) >= 1 and q["ny_school"] != "True"), None)
    if lk:
        w = [t for c, t in (("sign_model", "v2 is 3+ points off the line on that side"), ("sign_out", f"recent absences hurt {lk['opp']} more"), ("sign_threes", f"{lk['opp']}'s own threes are very hot")) if lk[c] == "True"]
        lk = {"team": lk["team"], "opp": lk["opp"], "gap": f"{num(lk['gap']):.1f}", "why": ", and " + " and ".join(w) if w else ""}
    ho = {q["opp_id"]: q for q in dH}; common = [{"opp": q["opp"], "a": q, "h": ho[q["opp_id"]]} for q in dA if q["opp_id"] in ho]
    m = None if x else num(g["pred_margin"]); tt = None if x else num(g["pred_total"])
    return page("tomorrow" if date == str(today() + timedelta(days=1)) else "today", render_template_string(GAME, x=x, solo=True, A=A, H=H, side=side, ball=ball, bk=bk, bkt=when(max(b["snapshot_utc"] for b in bs)) if bs else "", luck=lk, common=common,
        moves=line_moves(x) if x else [], squads=[squad(aid, A["team"], gid), squad(hid, H["team"], gid)], form=[{"team": A["team"], "gs": dA[-5:][::-1]}, {"team": H["team"], "gs": dH[-5:][::-1]}], neutral=g and g["neutral"] == "True",
        date=datetime.strptime(date, "%Y-%m-%d").strftime("%A, %B %-d"), proj="" if x else f"{line(H['team'], A['team'], m)}, about {(tt + abs(m)) / 2:.0f}-{(tt - abs(m)) / 2:.0f}"))
@app.route("/cbb/grades")
def r_grades():
    try: t = open(L + "/grades.md").read()
    except FileNotFoundError: t = "No grades yet."
    return page("grades", '<div class="md">' + md.markdown(t, extensions=["tables"]) + "</div>")

import bets as _bets
_bets.register(app, page, L)
