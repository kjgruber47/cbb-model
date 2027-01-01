# bets.py - CBB bet log. SQLite at /root/cbb-dash/bets.db (outside the public repo copy). Units = amount risked.
import csv, io, os, sqlite3, sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from flask import request, redirect, abort, Response, render_template_string
DB = os.environ.get("CBB_BETS", "/root/cbb-dash/bets.db"); ET = ZoneInfo("America/New_York")
BOOKS = ["DraftKings", "FanDuel", "BetMGM", "Caesars", "Fanatics", "BetRivers", "theScore Bet", "Bally Bet", "MyBookie", "BetOnline", "Other"]
# Allowed Origin/Referer prefixes for writes, from CBB_ORIGINS (comma-separated; the server sets its own
# domain there, so it stays out of this public repo). Default: local only.
OK_ORIGINS = tuple(o.strip() for o in os.environ.get("CBB_ORIGINS", "http://127.0.0.1:8060,http://localhost").split(",") if o.strip())
COLS = ["placed_et", "game_id", "game_date", "matchup", "team", "side", "kind", "line", "price", "units", "book", "live", "notes",
        "rule_at_bet", "edge_at_bet", "dk_at_bet", "result"]
def db():
    c = sqlite3.connect(DB, timeout=10); c.row_factory = sqlite3.Row
    c.execute("pragma journal_mode=wal")
    c.execute("""create table if not exists bets(id integer primary key, created_utc text, placed_et text, game_id text, game_date text,
        matchup text, team text, side text, kind text, line real, price real, units real, book text, live integer, notes text,
        rule_at_bet integer, edge_at_bet real, dk_at_bet real, result text, result_auto text, final text, close_line real)""")
    return c
def num(x):
    try: return float(x)
    except (TypeError, ValueError): return None
def profit(units, price, res):
    if res == "W": return units * (100 / abs(price) if price < 0 else price / 100) if price else units * 100 / 110
    if res == "L": return -units
    return 0.0
def ut(t):
    try: return datetime.fromisoformat((t or "").replace("Z", "+00:00")).timestamp()
    except ValueError: return None
def finals(L, gids, months):   # final scores + DraftKings pregame close from the odds history and the current slate
    out = {}
    files = [f"{L}/odds/{m}.csv" for m in sorted(months)] + [L + "/slate_latest.csv"]
    for fn in files:
        try: f = open(fn, newline="")
        except FileNotFoundError: continue
        for r in csv.DictReader(f):
            g = r.get("game_id")
            if g not in gids: continue
            o = out.setdefault(g, {})
            if r.get("status") == "STATUS_FINAL" and r.get("home_score"):
                o["fin"] = (int(float(r["home_score"])), int(float(r["away_score"])))
            ph, hv = r.get("phase"), num(r.get("home_spread"))
            if ph in ("close", "current") and hv is not None and "Live" not in (r.get("provider") or ""):
                ts, st = ut(r.get("snapshot_utc")), ut(r.get("start_utc"))
                if ts and st:
                    k = "cc" if ph == "close" and ts <= st + 600 else "cu" if ph == "current" and ts <= st else None
                    if k and ts >= o.get(k + "_ts", 0): o[k] = hv; o[k + "_ts"] = ts
        f.close()
    for o in out.values():
        if "cc" in o or "cu" in o: o["close"] = o["cc"] if "cc" in o else o["cu"]
    try:   # ESPN full results win over the live feed, which misses some late/overtime finals
        with open(L + "/results.csv", newline="") as f:
            for r in csv.DictReader(f):
                if r.get("game_id") in gids and r.get("home_score") not in (None, "") and r.get("away_score") not in (None, ""):
                    out.setdefault(r["game_id"], {})["fin"] = (int(float(r["home_score"])), int(float(r["away_score"])))
    except FileNotFoundError:
        pass
    return out
def grade(L):
    c = db(); pend = c.execute("select * from bets where game_id <> '' and (result_auto is null or (close_line is null and kind = 'spread'))").fetchall()
    if not pend: return
    gids = {b["game_id"] for b in pend}; months = {b["game_date"][:7] for b in pend if b["game_date"]}
    months |= {datetime.now(ET).strftime("%Y-%m")}
    info = finals(L, gids, months)
    for b in pend:
        o = info.get(b["game_id"], {}); upd = {}
        if "close" in o and "fin" in o and b["kind"] == "spread" and b["side"] in ("home", "away") and b["close_line"] is None:   # feed writes a running close pregame: lock it only once final
            upd["close_line"] = o["close"] if b["side"] == "home" else -o["close"]
        if "fin" in o and b["side"] in ("home", "away") and b["result_auto"] is None:
            hs, as_ = o["fin"]; mine, opp = (hs, as_) if b["side"] == "home" else (as_, hs)
            upd["final"] = f"{as_}-{hs}"
            if b["kind"] == "ml": upd["result_auto"] = "W" if mine > opp else "L"
            elif b["kind"] == "spread" and b["line"] is not None:
                m = mine - opp + b["line"]; upd["result_auto"] = "W" if m > 0 else "P" if m == 0 else "L"
        if upd:
            c.execute("update bets set " + ", ".join(k + "=?" for k in upd) + " where id=?", list(upd.values()) + [b["id"]])
    c.commit(); c.close()
FORM = """<div class="bar"><b>{{ 'Edit bet #' ~ b.id if b.id else 'New bet' }}</b></div>
<form method="post" action="/cbb/bets/save" class="card" style="max-width:520px"><input type="hidden" name="id" value="{{ b.id or '' }}">
{% for k in ('game_id', 'game_date', 'rule_at_bet', 'edge_at_bet', 'dk_at_bet') %}<input type="hidden" name="{{ k }}" value="{{ b[k] if b[k] is not none else '' }}">{% endfor %}
<div class="kv" style="gap:8px 10px"><span>Game</span><input name="matchup" value="{{ b.matchup or '' }}" placeholder="Away @ Home">
<span>Bet on</span><input name="team" value="{{ b.team or '' }}">
<span>Side</span><select name="side">{% for v, t in (('away', 'away team'), ('home', 'home team'), ('', 'n/a')) %}<option value="{{ v }}" {{ 'selected' if b.side == v else '' }}>{{ t }}</option>{% endfor %}</select>
<span>Type</span><select name="kind">{% for v, t in (('spread', 'spread'), ('ml', 'moneyline'), ('other', 'other')) %}<option value="{{ v }}" {{ 'selected' if b.kind == v else '' }}>{{ t }}</option>{% endfor %}</select>
<span>Line</span><input name="line" inputmode="decimal" value="{{ '%+g'|format(b.line) if b.line is not none else '' }}">
<span>Price</span><input name="price" inputmode="numeric" value="{{ '%+g'|format(b.price) if b.price is not none else '' }}">
<span>Units risked</span><input name="units" inputmode="decimal" value="{{ '%g'|format(b.units) if b.units is not none else '1' }}">
<span>Book</span><select name="book">{% for k in books %}<option {{ 'selected' if b.book == k else '' }}>{{ k }}</option>{% endfor %}</select>
<span>Placed (ET)</span><input type="datetime-local" name="placed_et" value="{{ b.placed_et or now }}">
<span>Live bet</span><span><input type="checkbox" name="live" {{ 'checked' if b.live else '' }}></span>
<span>Result</span><select name="result">{% for v, t in (('', 'auto'), ('W', 'win'), ('L', 'loss'), ('P', 'push')) %}<option value="{{ v }}" {{ 'selected' if (b.result or '') == v else '' }}>{{ t }}</option>{% endfor %}</select>
<span>Notes</span><input name="notes" value="{{ b.notes or '' }}"></div>
<p style="font-size:12px;color:#9aa3b2">{% if b.game_id %}Game {{ b.game_id }} &middot; {{ 'rule play' if b.rule_at_bet else 'not a rule play' }}{% if b.edge_at_bet is not none %} &middot; model edge {{ '%+.1f'|format(b.edge_at_bet) }}{% endif %}{% if b.dk_at_bet is not none %} &middot; DraftKings then {{ '%+g'|format(b.dk_at_bet) }}{% endif %}{% else %}Not linked to a game: set the result by hand.{% endif %}</p>
<button type="submit" style="padding:8px 14px">Save</button> <a href="/cbb/bets" style="color:#cfd6e4">Cancel</a></form>
{% if b.id %}<form method="post" action="/cbb/bets/{{ b.id }}/delete" onsubmit="return confirm('Delete this bet?')" style="margin-top:10px"><button type="submit">Delete</button></form>{% endif %}"""
LIST = """<div class="bar"><b>Bets</b> &middot; <a href="/cbb/bets/new">+ new bet</a> &middot; <a href="/cbb/bets.csv">export CSV</a></div>
<div class="card" style="margin-bottom:10px"><div class="kv"><span>Record</span><span>{{ t.rec }}</span><span>Units won</span><span class="{{ 'good' if t.won > 0 else 'bad' if t.won < 0 else '' }}">{{ '%+.2f'|format(t.won) }}u on {{ '%g'|format(t.risk) }}u risked ({{ '%+.1f'|format(t.roi) }}%)</span>
<span>Beat the close</span><span>{% if t.nb %}{{ '%+.2f'|format(t.beat) }} pts avg ({{ t.nb }} pregame spread bets){% else %}-{% endif %}</span><span>Pending</span><span>{{ pend|length }} bet{{ '' if pend|length == 1 else 's' }}, {{ '%g'|format(t.prisk) }}u</span></div></div>
{% for title, rs in (('Pending', pend), ('Settled', done)) %}{% if rs %}<h3 style="font-size:15px;margin:12px 0 6px">{{ title }}</h3><div class="scroll"><table><tr><th>Placed</th><th>Bet</th><th>Price</th><th>U</th><th>Book</th><th>Res</th><th>P/L</th><th>Close</th><th></th></tr>
{% for b in rs %}<tr><td>{{ b.placed }}</td><td>{{ b.team }} {{ b.what }}{% if b.live %} <span class="tag">live</span>{% endif %}{% if b.rule_at_bet %} <span class="tag p">rule</span>{% endif %}{% if 'hot shooting' in (b.notes or '')|lower %} <span class="tag h">hot shooting</span>{% endif %}<br><small class="dim">{{ b.matchup }}{% if b.final %} &middot; final {{ b.final }}{% endif %}</small></td>
<td>{{ '%+g'|format(b.price) if b.price is not none else '?' }}</td><td>{{ '%g'|format(b.units) }}</td><td>{{ b.book }}</td><td>{{ b.res or '-' }}{% if b.result %}*{% endif %}</td>
<td class="{{ 'good' if b.pl > 0 else 'bad' if b.pl < 0 else '' }}">{{ '%+.2f'|format(b.pl) if b.res else '' }}</td><td>{% if b.close_line is not none %}{{ '%+g'|format(b.close_line) }}{% if b.beat is not none %} <small class="{{ 'good' if b.beat > 0 else 'bad' if b.beat < 0 else '' }}">({{ '%+g'|format(b.beat) }})</small>{% endif %}{% endif %}</td>
<td><a href="/cbb/bets/{{ b.id }}/edit" style="color:#cfd6e4">edit</a></td></tr>{% endfor %}</table></div>{% endif %}{% endfor %}
{% for title, rows in groups %}<h3 style="font-size:15px;margin:14px 0 6px">By {{ title }}</h3><div class="scroll"><table><tr><th>{{ title }}</th><th>Record</th><th>Units</th><th>ROI</th></tr>
{% for k, g in rows %}<tr><td>{{ k }}</td><td>{{ g.rec }}</td><td class="{{ 'good' if g.won > 0 else 'bad' if g.won < 0 else '' }}">{{ '%+.2f'|format(g.won) }}</td><td>{{ '%+.1f'|format(g.roi) }}%</td></tr>{% endfor %}</table></div>{% endfor %}
<p style="font-size:12px;color:#9aa3b2">Units = amount risked. * = result set by hand. Close = DraftKings pregame close for your side; (+) = you beat it. Live bets are left out of the close average.</p>"""
def chk():   # writes only from the dashboard's own pages
    o = request.headers.get("Origin") or request.headers.get("Referer") or ""
    if not o.startswith(OK_ORIGINS): abort(403)
def view(b):
    d = dict(b); d["res"] = d["result"] or d["result_auto"] or ""
    d["pl"] = profit(d["units"] or 0, d["price"], d["res"]) if d["res"] else 0.0
    d["what"] = "ML" if d["kind"] == "ml" else ("%+g" % d["line"] if d["line"] is not None else "")
    d["beat"] = round(d["line"] - d["close_line"], 1) if d["kind"] == "spread" and not d["live"] and d["line"] is not None and d["close_line"] is not None else None
    d["placed"] = (d["placed_et"] or "")[5:16].replace("T", " ")
    return d
def tot(rs):
    w = sum(1 for b in rs if b["res"] == "W"); l = sum(1 for b in rs if b["res"] == "L"); p = sum(1 for b in rs if b["res"] == "P")
    risk = sum(b["units"] or 0 for b in rs); won = sum(b["pl"] for b in rs); bs = [b["beat"] for b in rs if b["beat"] is not None]
    return {"rec": f"{w}-{l}" + (f"-{p}" if p else ""), "won": won, "risk": risk, "roi": 100 * won / risk if risk else 0.0,
            "beat": sum(bs) / len(bs) if bs else 0.0, "nb": len(bs)}
def register(app, page, L):
    @app.route("/cbb/bets")
    def b_list():
        grade(L); c = db(); rs = [view(b) for b in c.execute("select * from bets order by placed_et desc, id desc")]; c.close()
        pend = [b for b in rs if not b["res"]]; done = [b for b in rs if b["res"]]
        t = tot(done); t["prisk"] = sum(b["units"] or 0 for b in pend)
        groups = []
        for title, key in (("book", lambda b: b["book"] or "?"), ("type", lambda b: "rule play" if b["rule_at_bet"] else "hot shooting" if "hot shooting" in (b["notes"] or "").lower() else "other"), ("month", lambda b: (b["placed_et"] or "")[:7])):
            g = {}
            for b in done: g.setdefault(key(b), []).append(b)
            groups.append((title, sorted(((k, tot(v)) for k, v in g.items()), key=lambda x: x[0])))
        return page("bets", render_template_string(LIST, t=t, pend=pend, done=done, groups=groups))
    @app.route("/cbb/bets/new")
    def b_new():
        b = {k: request.args.get(k) for k in COLS}; b["id"] = None
        for k in ("line", "price", "units", "edge_at_bet", "dk_at_bet"): b[k] = num(b[k])
        b["kind"] = b["kind"] or "spread"; b["live"] = 0; b["rule_at_bet"] = 1 if b["rule_at_bet"] in ("1", "True") else 0
        return page("bets", render_template_string(FORM, b=b, books=BOOKS, now=datetime.now(ET).strftime("%Y-%m-%dT%H:%M")))
    @app.route("/cbb/bets/<int:i>/edit")
    def b_edit(i):
        c = db(); b = c.execute("select * from bets where id=?", (i,)).fetchone(); c.close()
        if b is None: abort(404)
        return page("bets", render_template_string(FORM, b=dict(b), books=BOOKS, now=""))
    @app.route("/cbb/bets/save", methods=["POST"])
    def b_save():
        chk(); f = request.form; v = {k: (f.get(k) or "").strip() for k in COLS}
        for k in ("line", "price", "units", "edge_at_bet", "dk_at_bet"): v[k] = num(v[k])
        v["units"] = v["units"] if v["units"] is not None else 1.0
        v["live"] = 1 if f.get("live") else 0; v["rule_at_bet"] = 1 if v["rule_at_bet"] in ("1", "True") else 0
        if v["result"] not in ("W", "L", "P"): v["result"] = ""
        if v["kind"] not in ("spread", "ml", "other"): v["kind"] = "spread"
        c = db(); i = (f.get("id") or "").strip()
        if i.isdigit():
            c.execute("update bets set " + ", ".join(k + "=?" for k in COLS) + ", result_auto=null, close_line=null, final=null where id=?", [v[k] for k in COLS] + [int(i)])
        else:
            c.execute("insert into bets(created_utc, " + ", ".join(COLS) + ") values (?" + ", ?" * len(COLS) + ")",
                      [datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")] + [v[k] for k in COLS])
        c.commit(); c.close(); return redirect("/cbb/bets")
    @app.route("/cbb/bets/<int:i>/delete", methods=["POST"])
    def b_del(i):
        chk(); c = db(); c.execute("delete from bets where id=?", (i,)); c.commit(); c.close(); return redirect("/cbb/bets")
    @app.route("/cbb/bets.csv")
    def b_csv():
        grade(L); c = db(); rs = [view(b) for b in c.execute("select * from bets order by placed_et, id")]; c.close()
        out = io.StringIO(); w = csv.writer(out); ks = ["id", "created_utc"] + COLS + ["result_auto", "res", "pl", "final", "close_line", "beat"]
        w.writerow(ks); [w.writerow([b.get(k) for k in ks]) for b in rs]
        return Response(out.getvalue(), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=cbb_bets.csv"})
if __name__ == "__main__" and sys.argv[1:] == ["backup"]:   # nightly copy to backups/, keep 30
    d = os.path.join(os.path.dirname(DB), "backups"); os.makedirs(d, exist_ok=True)
    s = db(); t = sqlite3.connect(os.path.join(d, "bets-%s.db" % datetime.now(ET).strftime("%Y%m%d"))); s.backup(t); t.close(); s.close()
    for f in sorted(x for x in os.listdir(d) if x.startswith("bets-"))[:-30]: os.remove(os.path.join(d, f))
    print("backup ok")
