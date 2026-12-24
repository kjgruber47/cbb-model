# CBB dashboard: read-only view of kjgruber47/cbb-model (shallow copy synced to /root/cbb-data). Never writes the repo.
import csv, os, time
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from flask import Flask, request, render_template_string, redirect
from markupsafe import Markup
import markdown as md
R = os.environ.get("CBB_REPO", "/root/cbb-data"); L = R + "/data/live"; ET = ZoneInfo("America/New_York")
app = Flask(__name__)

def rows(p):
    try:
        with open(p, newline="") as f: return list(csv.DictReader(f))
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
        out.append({"tip": r["start_et"], "start": r.get("start_utc") or "", "home": h, "away": a,
            "neutral": r.get("neutral") == "True", "early": r.get("early_season") == "True",
            "model": line(h, a, pm), "market": line(h, a, mm), "open": line(h, a, om), "edge": e, "mm": mm, "pm": pm,
            "dog": None if not e or not mm else ((e > 0) == (mm < 0)),   # model's side is DraftKings' underdog
            "side": None if not e else (h if e > 0 else a),
            "move": None if mm is None or om is None or mm == om else (mm - om, h if mm > om else a),
            "ptot": num(r["pred_total"]), "mtot": num(r["market_total"]), "otot": num(r["open_total"]), "tedge": num(r["total_edge"]),
            "ny": r.get("home_id") in ny or r.get("away_id") in ny,
            "final": f"Final {s.get('away_score')}-{s.get('home_score')}" if st == "STATUS_FINAL" else ("Live" if st in ("STATUS_IN_PROGRESS", "STATUS_HALFTIME", "STATUS_END_PERIOD") else ""),
            "books": books(bk.get(r["game_id"], []), h, a), "avail": avail(bk.get(r["game_id"], []), f["team"] == h, num(f.get("flagged_spread"))) if f and num(f.get("flagged_spread")) is not None and not (r.get("home_id") in ny or r.get("away_id") in ny) else None, "play": p, "fl": f, "kind": "PLAY" if (p and p.get("rule") == "True") or (f and f.get("qualifies_now") == "True") else "PLAYED" if f else None if not p else ("PLAY" if p.get("rule") == "True" else "CLOSE" if p.get("near") == "True" else "TRACKED" if p.get("tracked_fav") == "True" else None)})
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
        e = pe.get(r["game_id"]); x["pe"] = []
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
    for x, r in zip(out, pr):
        x["bet"] = prefill(r, x["home"], x["away"], x["edge"], num(r["market_margin"]), bk.get(r["game_id"], []), x["kind"], x["play"], x["fl"], x.get("avail"))
    return out
DT = "<" + chr(33) + "DOCTYPE html>"
NAV = [("today", "/cbb", "Today"), ("tomorrow", "/cbb/tomorrow", "Tomorrow"), ("table", "/cbb/table", "Table"), ("ratings", "/cbb/ratings", "Ratings"), ("grades", "/cbb/grades", "Grades"), ("bets", "/cbb/bets", "Bets")]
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
.tag.ny{background:#6b2d2d}.tag.p{background:#c9a227;color:#111}.tag.c{background:#2e4f80}.tag.e{background:#3d3d22}
.pl{margin-top:6px;padding:6px;border-radius:6px;font-size:13px}.pl.play{background:#12301c}.pl.close{background:#132338}.dim{color:#7d8594}.btn{display:inline-block;margin-top:6px;padding:4px 10px;border-radius:6px;background:#1f2530;color:#cfd6e4;text-decoration:none;font-size:12px}.pl.played{background:#10282c}.card.played{border-color:#3a8f8f}.tag.pd{background:#2f6f6f}.good{color:#7bd389}.bad{color:#ff8a65}.pos{color:#7bd389;font-weight:600}
table{border-collapse:collapse;width:100%;font-size:13px}th,td{padding:5px 6px;border-bottom:1px solid #262c38;text-align:right}
th:nth-child(-n+2),td:nth-child(-n+2){text-align:left}th a{color:#cfd6e4}.scroll{overflow-x:auto}
.md table{width:auto}.md td,.md th{text-align:left}.md{font-size:14px}
table.sheet td,table.sheet th{white-space:nowrap}table.sheet td:nth-child(2){white-space:normal;min-width:180px}
tr.rp td{background:#13261a}tr.rd td{background:#0f2224}
input{background:#1f2530;color:#e6e6e6;border:1px solid #333b4a;border-radius:6px;padding:5px}
</style></head><body><nav>{% for k, u, t in nav %}<a href="{{ u }}" class="{{ 'on' if k == title else '' }}">{{ t }}</a>{% endfor %}</nav>
<main><div class="st">Model loop last ran {{ st.last }}{% if st.age is not none %} ({{ st.age|round|int }} min ago){% endif %}, failures {{ st.fails }}{% if st.stale %} <span class="warn">STALE: over 90 min old</span>{% endif %}. Read-only copy of kjgruber47/cbb-model.</div>
{{ body }}</main></body></html>"""
SLATE = """<div class="bar"><b>{{ label }}</b> &middot; {{ n }} games{% if nplay %} &middot; <span class="tag p">{{ nplay }} play{{ 's' if nplay > 1 else '' }}</span>{% endif %} &middot; sort: {% for k, t in (('edge', 'edge'), ('tip', 'tip'), ('tedge', 'total edge')) %}<a href="?sort={{ k }}{{ '&emin=' ~ f.emin if f.emin != '' else '' }}{{ '&emax=' ~ f.emax if f.emax != '' else '' }}{{ '&dogs=1' if f.dogs else '' }}">{{ t }}</a>{{ ' | ' if not loop.last else '' }}{% endfor %} &middot; <a href="/cbb/table?day={{ 'tomorrow' if 'Tomorrow' in label else 'today' }}">table view</a></div>
{% if g is none %}<p>Not posted yet.</p>{% else %}<div class="grid">{% for x in g %}
<div class="card {{ 'play' if x.kind == 'PLAY' else 'close' if x.kind == 'CLOSE' else 'played' if x.kind == 'PLAYED' else '' }}">
<div class="top"><span>{{ x.tip }}{% if x.final %} &middot; {{ x.final }}{% endif %}</span><span>{% if x.kind == 'PLAY' %}<span class="tag p">PLAY</span>{% elif x.kind == 'PLAYED' %}<span class="tag pd">PLAYED</span>{% elif x.kind == 'CLOSE' %}<span class="tag c">CLOSE</span>{% elif x.kind == 'TRACKED' %}<span class="tag">tracked, not bet</span>{% endif %}{% if x.ny %}<span class="tag ny">NY school</span>{% endif %}{% if x.early %}<span class="tag e">early</span>{% endif %}{% if x.neutral %}<span class="tag">neutral</span>{% endif %}{% if x.score and x.score.top %}<span class="tag c">TOP 4-5</span>{% endif %}{% if x.v2 and x.v2.tag %}<span class="tag">{{ x.v2.tag }}</span>{% endif %}{% if x.tedge is not none and x.tedge|abs >= 6 %}<span class="tag">v1 total: {{ 'OVER' if x.tedge > 0 else 'UNDER' }} {{ '%.1f'|format(x.tedge|abs) }}</span>{% endif %}{% if x.v2 and x.v2.tedge is not none and x.v2.tedge|abs >= 6 %}<span class="tag">v2 total: {{ 'OVER' if x.v2.tedge > 0 else 'UNDER' }} {{ '%.1f'|format(x.v2.tedge|abs) }}</span>{% endif %}</span></div>
<div class="teams">{{ x.away }} @ {{ x.home }}</div>
<div class="kv"><span>Edge</span><span class="{{ 'pos' if x.kind == 'PLAY' else '' }}">{% if x.edge is none %}-{% else %}{{ '%.1f'|format(x.edge|abs) }} toward {{ x.side }}{% endif %}</span>
<span>DraftKings</span><span>{{ x.market }}{% if x.move %} <small>(open {{ x.open }}; moved {{ '%.1f'|format(x.move[0]|abs) }} toward {{ x.move[1] }})</small>{% endif %}</span>
<span>Model</span><span>{{ x.model }}</span>{% if x.v2 %}<span class="dim">v2 (shadow)</span><span class="dim">{{ x.v2.model }}{% if x.v2.side %} &middot; edge {{ '%.1f'|format(x.v2.edge|abs) }} toward {{ x.v2.side }}{% endif %}{% if x.v2.tot is not none %} &middot; total {{ '%.1f'|format(x.v2.tot) }}{% if x.v2.tedge is not none %} ({{ '%+.1f'|format(x.v2.tedge) }}){% endif %}{% endif %}</span>{% endif %}
{% if x.score %}<span>Play score</span><span>{{ '%.1f'|format(x.score.v) }} <small class="dim">(typical play 1.0){% if x.score.top %} &middot; top group of 4-5s: tracked, not a rule play{% endif %}</small></span>{% endif %}
{% if x.ny %}<span>NY books</span><span class="dim">not bettable (NY school)</span>{% elif x.books.ny_h %}<span>NY best</span><span>{{ x.books.ny_a }}<br>{{ x.books.ny_h }}</span>{% endif %}
{% if x.kind in ('PLAY', 'CLOSE') and x.play %}<span>Offshore</span><span>{{ (x.books.off_h if x.play.team == x.home else x.books.off_a) or '-' }}</span>{% endif %}
<span class="dim">Total</span><span class="dim">DK {{ x.mtot if x.mtot is not none else '-' }} &middot; model {{ '%.1f'|format(x.ptot) if x.ptot is not none else '-' }}{% if x.tedge is not none %} ({{ '%+.1f'|format(x.tedge) }}){% endif %}</span></div>
{% if x.fl and x.kind in ('PLAY', 'PLAYED') %}<div class="pl {{ 'play' if x.kind == 'PLAY' else 'played' }}"><b>{{ x.kind }} {{ x.fl.team }} at {{ '%+g'|format(x.fl.flagged_spread|float) }} ({{ x.fl.flagged_units }}u)</b> &middot; flagged {{ x.fl.flagged_when }}{% if x.fl.spread_now %} &middot; now {{ '%+g'|format(x.fl.spread_now|float) }}{% endif %}{% if x.fl.move_since_flag %}{% set mv = x.fl.move_since_flag|float %}{% if mv < 0 %} &middot; <span class="good">line moved {{ '%.1f'|format(-mv) }} our way</span>{% elif mv > 0 %} &middot; <span class="bad">line moved {{ '%.1f'|format(mv) }} against</span>{% endif %}{% endif %}{% if x.kind == 'PLAY' and x.play and x.play.rule == 'True' %}<br>DraftKings now {{ '%+g'|format(x.play.spread|float) }} &middot; {{ x.play.units }}u &middot; take down to {{ '%+g'|format(x.play.take_down_to|float) }}{% if x.play.ny_book %}<br>Best NY: {{ x.play.ny_book }} {{ '%+g'|format(x.play.ny_spread|float) }} ({{ x.play.ny_price }}) &middot; {{ x.play.ny_units }}u{% endif %}{% endif %}{% if x.kind == 'PLAYED' and x.avail %}<br><span class="good">Still available: {{ x.avail }}</span>{% endif %}</div>{% elif x.kind == 'PLAY' %}<div class="pl play"><b>PLAY {{ x.play.team }} {{ '%+g'|format(x.play.spread|float) }}</b> at DraftKings &middot; {{ x.play.units }}u &middot; take down to {{ '%+g'|format(x.play.take_down_to|float) }} &middot; edge {{ x.play.edge }}{% if x.play.ny_book %}<br>Best NY: {{ x.play.ny_book }} {{ '%+g'|format(x.play.ny_spread|float) }} ({{ x.play.ny_price }}) &middot; {{ x.play.ny_units }}u{% endif %}</div>{% elif x.kind == 'CLOSE' %}<div class="pl close">Close: {{ x.play.team }} {{ '%+g'|format(x.play.spread|float) }} at DraftKings, edge {{ x.play.edge }}. 1u if another NY book has {{ '%+g'|format(x.play.take_down_to|float) }} or better.</div>{% endif %}
{% if x.star_ours %}<div class="pl" style="background:#3a1f14">&#9888; {{ x.star_ours.team }}'s star {{ x.star_ours.name }}{% if x.star_ours.share %} ({{ '%.0f'|format(100*x.star_ours.share) }}% of their points){% endif %} missed their last game. The model can't see it; teams in this spot have covered well below normal. Check whether he plays.</div>{% endif %}{% for so in x.stars_out if not x.star_ours or so.team != x.star_ours.team %}<div class="m" style="color:#d9a066">&#9888; Star out last game: {{ so.name }} ({{ so.team }}{% if so.share %}, {{ '%.0f'|format(100*so.share) }}% of pts{% endif %})</div>{% endfor %}{% for q in x.pe %}<div class="m">{{ q.team }} without last game: {{ q.who }}. {{ x.side }}'s edge <b>{{ '%.1f'|format(q['in']) }}</b> if back, <b>{{ '%.1f'|format(q['out']) }}</b> if out</div>{% endfor %}{% if x.warn == 'jump' %}<div class="pl" style="background:#3a1f14">&#9888; DraftKings jumped {{ '%g'|format(x.jump) }} pts against this side at once before the flag: likely news (injury, suspension) the model can't see. Check before betting.</div>{% elif x.warn == 'late' %}<div class="pl" style="background:#3a1f14">&#9888; Late move: this play appeared close to tip because DraftKings moved against this side. Likely late news (lineups, injury): check before betting.</div>{% endif %}
<a class="btn" href="/cbb/bets/new?{{ x.bet|urlencode }}">I bet this</a>
</div>{% endfor %}</div>{% endif %}"""
RAT = """<div class="bar"><b>Team ratings</b> &middot; {{ f }} &middot; <form style="display:inline" method="get"><input name="q" value="{{ q }}" placeholder="filter team"><input type="hidden" name="sort" value="{{ sort }}"></form></div>
<div class="scroll"><table><tr>{% for k, t in cols %}<th><a href="?sort={{ k }}&q={{ q }}">{{ t }}</a></th>{% endfor %}</tr>
{% for r in rs %}<tr><td>{{ r['rank'] }}</td><td>{{ r['team'] }}{% if r['ny'] %} <span class="tag ny">NY</span>{% endif %}</td><td>{{ r['off'] }}</td><td>{{ r['def'] }}</td><td>{{ r['net'] }}</td><td>{{ r['tempo'] }}</td><td>{{ r['games'] }}</td></tr>{% endfor %}</table></div>"""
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
    return page(key, render_template_string(FILTERS, f=o, table=False) + render_template_string(
        SLATE, g=g, label=label + " " + d.strftime("%a %b %-d"), n=n, nplay=nplay, f=o))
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
<td>{{ x.away }} @ {{ x.home }}{% if x.ny %} <span class="tag ny">NY</span>{% endif %}{% if x.neutral %} <span class="tag">N</span>{% endif %}</td>
<td>{% if x.kind == 'PLAY' %}<span class="tag p">PLAY</span>{% elif x.kind == 'PLAYED' %}<span class="tag pd">PLAYED</span>{% elif x.kind == 'CLOSE' %}<span class="tag c">CLOSE</span>{% elif x.kind == 'TRACKED' %}<span class="tag">tracked</span>{% endif %}{% if x.warn == 'jump' %} <span class="tag" style="background:#6b3a1f" title="DraftKings jumped 2+ pts against this side at once before the flag: check news">&#9888; jump {{ '%g'|format(x.jump) }}</span>{% elif x.warn == 'late' %} <span class="tag" style="background:#6b3a1f" title="Play appeared close to tip because DraftKings moved against this side: check news">&#9888; late move</span>{% endif %}{% if x.star_ours %} <span class="tag" style="background:#6b3a1f" title="Our side's star missed its last game: check whether he plays">&#9888; star out</span>{% elif x.stars_out %} <span class="tag" title="{% for so in x.stars_out %}{{ so.team }}: {{ so.name }} missed last game. {% endfor %}">star out: {{ x.stars_out|map(attribute='team')|join(', ') }}</span>{% endif %}{% if x.v2 and x.v2.tag %} <span class="tag">{{ x.v2.tag }}</span>{% endif %}</td>
<td>{{ x.market }}</td><td>{{ x.model }}</td>
<td class="{{ 'pos' if x.kind == 'PLAY' else '' }}">{{ '%.1f'|format(x.edge|abs) if x.edge is not none else '-' }}</td>
<td>{{ x.side or '-' }}{% if x.dog %} <small class="dim">dog</small>{% endif %}</td>
<td>{% if x.v2 and x.v2.edge is not none %}{{ '%.1f'|format(x.v2.edge|abs) }} <small class="dim">{{ x.v2.side }}</small>{% else %}-{% endif %}</td>
<td>{% if x.score %}{{ '%.1f'|format(x.score.v) }}{% if x.score.top %} <span class="tag c">TOP 4-5</span>{% endif %}{% else %}-{% endif %}</td>
<td>{{ x.mtot if x.mtot is not none else '-' }}</td><td>{{ '%.1f'|format(x.ptot) if x.ptot is not none else '-' }}</td>
<td>{{ '%+.1f'|format(x.tedge) if x.tedge is not none else '-' }}</td>
<td>{{ '%+.1f'|format(x.v2.tedge) if x.v2 and x.v2.tedge is not none else '-' }}</td>
<td>{% if x.ny %}<span class="dim">-</span>{% elif x.side %}{{ (x.books.ny_h if x.side == x.home else x.books.ny_a) or '-' }}{% else %}-{% endif %}</td>
<td><a href="/cbb/bets/new?{{ x.bet|urlencode }}" style="color:#cfd6e4">bet</a></td></tr>{% endfor %}</table></div>
<p style="font-size:12px;color:#9aa3b2">Edge = model minus DraftKings, toward the team shown. Total edge: + = model over the DraftKings total. Play score = points the line should move our way, for underdogs 4+ off (typical play 1.0; information only). Best NY line is for the model's side (points + cents rule). Totals are information only, never plays.</p>{% endif %}"""
@app.route("/cbb/table")
def r_table():
    o = opts(); d = today() + timedelta(days=1 if o["day"] == "tomorrow" else 0)
    allg = games(d); g = apply(allg, o)
    q = ("&emin=%s" % o["emin"] if o["emin"] != "" else "") + ("&emax=%s" % o["emax"] if o["emax"] != "" else "") + ("&dogs=1" if o["dogs"] else "")
    cols = [("tip", "Tip"), ("game", "Game"), (None, "Status"), ("dk", "DraftKings"), (None, "Model"), ("edge", "Edge"), (None, "Side"),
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
    if not fs: return page("ratings", "<p>No ratings yet.</p>")
    ny = {x["team_id"] for x in (rows(R + "/data/external/ny_teams.csv") or [])}
    rs = rows(d + "/" + fs[-1]); q = request.args.get("q", "").strip().lower(); s = request.args.get("sort", "rank")
    for r in rs: r["ny"] = r.get("team_id") in ny
    if q: rs = [r for r in rs if q in r["team"].lower()]
    if s == "team": rs.sort(key=lambda r: r["team"])
    elif s in ("off", "def", "net", "tempo", "games"): rs.sort(key=lambda r: -(num(r[s]) or 0))
    else: rs.sort(key=lambda r: num(r["rank"]) or 0)
    cols = [("rank", "#"), ("team", "Team"), ("off", "Off"), ("def", "Def"), ("net", "Net"), ("tempo", "Tempo"), ("games", "G")]
    return page("ratings", render_template_string(RAT, rs=rs, q=q, sort=s, cols=cols, f=fs[-1][:-4]))
@app.route("/cbb/grades")
def r_grades():
    try: t = open(L + "/grades.md").read()
    except FileNotFoundError: t = "No grades yet."
    return page("grades", '<div class="md">' + md.markdown(t, extensions=["tables"]) + "</div>")

import bets as _bets
_bets.register(app, page, L)
