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
            "model": line(h, a, pm), "market": line(h, a, mm), "open": line(h, a, om), "edge": e,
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
                       "tot": num(r2["pred_total"]), "tag": "v2 5+" if b2 and not b1 else "v1 5+ only" if b1 and not b2 else ""}
    for x, r in zip(out, pr):
        x["bet"] = prefill(r, x["home"], x["away"], x["edge"], num(r["market_margin"]), bk.get(r["game_id"], []), x["kind"], x["play"], x["fl"], x.get("avail"))
    return out
DT = "<" + chr(33) + "DOCTYPE html>"
NAV = [("today", "/cbb", "Today"), ("tomorrow", "/cbb/tomorrow", "Tomorrow"), ("ratings", "/cbb/ratings", "Ratings"), ("grades", "/cbb/grades", "Grades"), ("bets", "/cbb/bets", "Bets")]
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
input{background:#1f2530;color:#e6e6e6;border:1px solid #333b4a;border-radius:6px;padding:5px}
</style></head><body><nav>{% for k, u, t in nav %}<a href="{{ u }}" class="{{ 'on' if k == title else '' }}">{{ t }}</a>{% endfor %}</nav>
<main><div class="st">Model loop last ran {{ st.last }}{% if st.age is not none %} ({{ st.age|round|int }} min ago){% endif %}, failures {{ st.fails }}{% if st.stale %} <span class="warn">STALE: over 90 min old</span>{% endif %}. Read-only copy of kjgruber47/cbb-model.</div>
{{ body }}</main></body></html>"""
SLATE = """<div class="bar"><b>{{ label }}</b> &middot; {{ n }} games{% if nplay %} &middot; <span class="tag p">{{ nplay }} play{{ 's' if nplay > 1 else '' }}</span>{% endif %} &middot; sort: <a href="?sort=edge">edge</a> | <a href="?sort=tip">tip</a></div>
{% if g is none %}<p>Not posted yet.</p>{% else %}<div class="grid">{% for x in g %}
<div class="card {{ 'play' if x.kind == 'PLAY' else 'close' if x.kind == 'CLOSE' else 'played' if x.kind == 'PLAYED' else '' }}">
<div class="top"><span>{{ x.tip }}{% if x.final %} &middot; {{ x.final }}{% endif %}</span><span>{% if x.kind == 'PLAY' %}<span class="tag p">PLAY</span>{% elif x.kind == 'PLAYED' %}<span class="tag pd">PLAYED</span>{% elif x.kind == 'CLOSE' %}<span class="tag c">CLOSE</span>{% elif x.kind == 'TRACKED' %}<span class="tag">tracked, not bet</span>{% endif %}{% if x.ny %}<span class="tag ny">NY school</span>{% endif %}{% if x.early %}<span class="tag e">early</span>{% endif %}{% if x.neutral %}<span class="tag">neutral</span>{% endif %}{% if x.v2 and x.v2.tag %}<span class="tag">{{ x.v2.tag }}</span>{% endif %}</span></div>
<div class="teams">{{ x.away }} @ {{ x.home }}</div>
<div class="kv"><span>Edge</span><span class="{{ 'pos' if x.kind == 'PLAY' else '' }}">{% if x.edge is none %}-{% else %}{{ '%.1f'|format(x.edge|abs) }} toward {{ x.side }}{% endif %}</span>
<span>DraftKings</span><span>{{ x.market }}{% if x.move %} <small>(open {{ x.open }}; moved {{ '%.1f'|format(x.move[0]|abs) }} toward {{ x.move[1] }})</small>{% endif %}</span>
<span>Model</span><span>{{ x.model }}</span>{% if x.v2 %}<span class="dim">v2 (shadow)</span><span class="dim">{{ x.v2.model }}{% if x.v2.side %} &middot; edge {{ '%.1f'|format(x.v2.edge|abs) }} toward {{ x.v2.side }}{% endif %}{% if x.v2.tot is not none %} &middot; total {{ '%.1f'|format(x.v2.tot) }}{% endif %}</span>{% endif %}
{% if x.ny %}<span>NY books</span><span class="dim">not bettable (NY school)</span>{% elif x.books.ny_h %}<span>NY best</span><span>{{ x.books.ny_a }}<br>{{ x.books.ny_h }}</span>{% endif %}
{% if x.kind in ('PLAY', 'CLOSE') and x.play %}<span>Offshore</span><span>{{ (x.books.off_h if x.play.team == x.home else x.books.off_a) or '-' }}</span>{% endif %}
<span class="dim">Total</span><span class="dim">DK {{ x.mtot if x.mtot is not none else '-' }} &middot; model {{ '%.1f'|format(x.ptot) if x.ptot is not none else '-' }}{% if x.tedge is not none %} ({{ '%+.1f'|format(x.tedge) }}){% endif %}</span></div>
{% if x.fl and x.kind in ('PLAY', 'PLAYED') %}<div class="pl {{ 'play' if x.kind == 'PLAY' else 'played' }}"><b>{{ x.kind }} {{ x.fl.team }} at {{ '%+g'|format(x.fl.flagged_spread|float) }} ({{ x.fl.flagged_units }}u)</b> &middot; flagged {{ x.fl.flagged_when }}{% if x.fl.spread_now %} &middot; now {{ '%+g'|format(x.fl.spread_now|float) }}{% endif %}{% if x.fl.move_since_flag %}{% set mv = x.fl.move_since_flag|float %}{% if mv < 0 %} &middot; <span class="good">line moved {{ '%.1f'|format(-mv) }} our way</span>{% elif mv > 0 %} &middot; <span class="bad">line moved {{ '%.1f'|format(mv) }} against</span>{% endif %}{% endif %}{% if x.kind == 'PLAY' and x.play and x.play.rule == 'True' %}<br>DraftKings now {{ '%+g'|format(x.play.spread|float) }} &middot; {{ x.play.units }}u &middot; take down to {{ '%+g'|format(x.play.take_down_to|float) }}{% if x.play.ny_book %}<br>Best NY: {{ x.play.ny_book }} {{ '%+g'|format(x.play.ny_spread|float) }} ({{ x.play.ny_price }}) &middot; {{ x.play.ny_units }}u{% endif %}{% endif %}{% if x.kind == 'PLAYED' and x.avail %}<br><span class="good">Still available: {{ x.avail }}</span>{% endif %}</div>{% elif x.kind == 'PLAY' %}<div class="pl play"><b>PLAY {{ x.play.team }} {{ '%+g'|format(x.play.spread|float) }}</b> at DraftKings &middot; {{ x.play.units }}u &middot; take down to {{ '%+g'|format(x.play.take_down_to|float) }} &middot; edge {{ x.play.edge }}{% if x.play.ny_book %}<br>Best NY: {{ x.play.ny_book }} {{ '%+g'|format(x.play.ny_spread|float) }} ({{ x.play.ny_price }}) &middot; {{ x.play.ny_units }}u{% endif %}</div>{% elif x.kind == 'CLOSE' %}<div class="pl close">Close: {{ x.play.team }} {{ '%+g'|format(x.play.spread|float) }} at DraftKings, edge {{ x.play.edge }}. 1u if another NY book has {{ '%+g'|format(x.play.take_down_to|float) }} or better.</div>{% endif %}
<a class="btn" href="/cbb/bets/new?{{ x.bet|urlencode }}">I bet this</a>
</div>{% endfor %}</div>{% endif %}"""
RAT = """<div class="bar"><b>Team ratings</b> &middot; {{ f }} &middot; <form style="display:inline" method="get"><input name="q" value="{{ q }}" placeholder="filter team"><input type="hidden" name="sort" value="{{ sort }}"></form></div>
<div class="scroll"><table><tr>{% for k, t in cols %}<th><a href="?sort={{ k }}&q={{ q }}">{{ t }}</a></th>{% endfor %}</tr>
{% for r in rs %}<tr><td>{{ r['rank'] }}</td><td>{{ r['team'] }}{% if r['ny'] %} <span class="tag ny">NY</span>{% endif %}</td><td>{{ r['off'] }}</td><td>{{ r['def'] }}</td><td>{{ r['net'] }}</td><td>{{ r['tempo'] }}</td><td>{{ r['games'] }}</td></tr>{% endfor %}</table></div>"""
def page(key, body):
    return render_template_string(BASE, dt=DT, title=key, nav=NAV, st=status(), body=Markup(body))
def slate(d, key, label):
    g = games(d); s = request.args.get("sort", "edge")
    if g:
        if s == "tip": g.sort(key=lambda x: x["start"])
        else: g.sort(key=lambda x: -abs(x["edge"] or 0))
    nplay = sum(1 for x in g or [] if x["kind"] == "PLAY")
    return page(key, render_template_string(SLATE, g=g, label=label + " " + d.strftime("%a %b %-d"), n=len(g or []), nplay=nplay))
@app.route("/cbb")
@app.route("/cbb/")
def r_today(): return slate(today(), "today", "Today")
@app.route("/cbb/tomorrow")
def r_tomorrow(): return slate(today() + timedelta(days=1), "tomorrow", "Tomorrow")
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
