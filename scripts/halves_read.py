"""Read the first-half / team-total check (Dec 26, 2026): coverage by book and time, prices, and how loosely the lines are set
compared with the full game.   python scripts/halves_read.py"""
import numpy as np
import pandas as pd

NY = {"draftkings": "DraftKings", "fanduel": "FanDuel", "betmgm": "BetMGM", "williamhill_us": "Caesars", "fanatics": "Fanatics", "betrivers": "BetRivers", "espnbet": "theScore Bet", "ballybet": "Bally Bet"}
D = "data/external/oddsapi_halves/"
s, l = pd.read_csv(D + "status.csv"), pd.read_csv(D + "lines.csv"); plan = pd.read_csv(D + "plan.csv")
looks = s.groupby("hours_before").size(); print("looks", looks.to_dict())
c = l.drop_duplicates(["n", "book_key", "market"]).groupby(["market", "book_key", "hours_before"]).size().unstack(fill_value=0)
c.columns = [f"{h}h of {looks[h]}" for h in c.columns]; print(c.to_string())
ny = l[l.book_key.isin(NY)]
print("games with at least one NY book:", {(m, h): f"{x.n.nunique()}/{looks[h]}" for (m, h), x in ny.groupby(["market", "hours_before"])})
imp = lambda p: np.where(p < 0, -p / (100 - p), 100 / (p + 100))
l["imp"] = imp(l.price); l["d"] = l.description.fillna("")
two = l.groupby(["n", "hours_before", "book_key", "market", "d"]).agg(k=("imp", "size"), hold=("imp", "sum")).reset_index(); two = two[two.k == 2]
print("sum of both sides (1.048 = -110/-110), by market:", two.groupby("market").hold.median().round(3).to_dict()); print(two[two.book_key.isin(NY)].groupby(["book_key", "market"]).hold.median().unstack().round(3).to_string())
# full-game lines just before each look, from the every-book history
f = pd.read_csv("/home/claude/work/oa_hist_matched.csv.gz", low_memory=False); f = f[f.game_id.isin(plan.game_id)]; f["snap"] = pd.to_datetime(f.snap, utc=True)
f = f[(f.home_price.between(-135, 115)) | f.home_price.isna()]
g = pd.read_csv("data/processed/games.csv.gz", usecols=["game_id", "home_id", "margin"]); el = pd.read_csv("data/processed/espn_lines.csv.gz", usecols=["game_id", "close_margin", "close_total"])
pl = plan.set_index("n"); rows = []
for (n, bk), z in l[l.market == "spreads_h1"].groupby(["n", "book_key"]):
    h = z[z.name == pl.home[n]]
    if not len(h): continue
    q = f[(f.game_id == pl.game_id[n]) & (f.snap <= pd.Timestamp(pl.date_req[n])) & (f.snap >= pd.Timestamp(pl.date_req[n]) - pd.Timedelta(hours=8))]; q = q[q.snap == q.snap.max()]
    own = q[q.book_key == bk].home_spread
    sw = q.home_team.iloc[0] != pl.home[n] if len(q) else False
    rows.append({"n": n, "game_id": pl.game_id[n], "hours": pl.hours_before[n], "book": bk, "h1": -h.point.iloc[0], "full": (-1 if sw else 1) * -q.home_spread.median() if len(q) else np.nan, "own": -own.iloc[0] if len(own) else np.nan})
r = pd.DataFrame(rows).merge(el, on="game_id", how="left"); k = r.dropna(subset=["full"])
b = np.polyfit(k.full, k.h1, 1); k = k.assign(miss=k.h1 - np.polyval(b, k.full)); print(f"1H spread = {b[0]:.2f} x full-game line {b[1]:+.2f}; spread of books around that: {k.miss.std():.2f} pts (n {len(k)})")
sd = lambda x: x.max() - x.min()
nyr = r[r.book.isin(NY)]; a = nyr.groupby("n").h1.agg([sd, "size"]); a = a[a["size"] >= 2]; print("NY books' 1H spreads, best minus worst per look: mean", round(a.iloc[:, 0].mean(), 2), "| share of looks 1+ apart", round((a.iloc[:, 0] >= 1).mean(), 2), "n", len(a))
fr = []
for n in pl.index[: len(s)]:
    q = f[(f.game_id == pl.game_id[n]) & (f.snap <= pd.Timestamp(pl.date_req[n])) & f.book_key.isin(NY)]; q = q[q.snap == q.snap.max()]
    if len(q) >= 2: fr.append(sd(q.home_spread))
print("same for full-game spreads: mean", round(np.mean(fr), 2), "| 1+ apart", round(np.mean(np.array(fr) >= 1), 2), "n", len(fr))
t = l[(l.market == "team_totals") & (l.name == "Over") & l.book_key.isin(NY)].groupby(["n", "description"]).point.agg([sd, "size"]); t = t[t["size"] >= 2]; print("team totals, NY books best minus worst: mean", round(t.iloc[:, 0].mean(), 2), "| 1+ apart", round((t.iloc[:, 0] >= 1).mean(), 2), "n", len(t))
mv = r[r.book.isin(NY)].pivot_table(index=["game_id", "book"], columns="hours", values="h1"); 
if {1, 8} <= set(mv.columns): m = (mv[1] - mv[8]).dropna(); print("1H line move from 8 h to 1 h before:", len(m), "book-games, average size", round(m.abs().mean(), 2), "moved 1+", round((m.abs() >= 1).mean(), 2))
