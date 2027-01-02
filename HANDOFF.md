# Handoff (written Dec 18, 2026)

For a new Claude chat picking up this project. Read this first, then `CLAUDE.md` (conventions, every
finding with its numbers, and the rules for working in this repo). Kyle's to-do checklist is a Claude
Sheet: https://claude.ai/artifact/QEdYEwW1c5NNuLNeZBsMtw (keep it in step when items are done or added).

## What this is

Kyle's college basketball spread model, used to bet (play money for now, by hand: books bar automation)
on underdogs where the model disagrees with DraftKings' line. Kyle lives in NY: NY-licensed books can't
take bets on NY college teams (22 schools in `data/external/ny_teams.csv`); offshore books are the only
option for those.

## What runs, and where

| Piece | Where | Notes |
| --- | --- | --- |
| Snapshot loop | GitHub Actions (`snapshot-loop.yml` -> `scripts/snapshot_loop.sh`) | Every 30 min, every 10 min from 4 to 10 pm ET (since Jan 1; the in-between passes do lines, plays and alerts only): ESPN odds snapshot (DraftKings), The Odds API (10 books), model refresh, plays, alerts, grades, shadow models. Only writer to `data/live/`. Self-chaining ~5.5 h runs; a 3-hourly cron restarts a broken chain. `data/live/loop_status.txt` = health. |
| Model v1 (live) | `src/cbb/model/ratings.py` + `params.json` | Tempo-free ridge ratings with a roster-based preseason prior. Drives plays and alerts. |
| Shadow v2 | `params_v2.json`, `daily.shadow_v2` -> `data/live/predictions_v2/` | Half of 3-point shooting luck removed + back-to-back rest term; separate totals fit. Logged and graded, never alerted. Kyle decides when to switch (no fixed rule). |
| Shadow t30 | `params_t30.json`, `daily.shadow_t30` -> `data/live/predictions_t30/` | 30-day tempo window for totals only. Logged and graded only; judge after Jan-Feb. |
| Alerts | `cbb.predict.plays` via ntfy | Topic in repo secret `CBB_NTFY_TOPIC` (never print/commit it). Play alerts, "check other books" near-play alerts, sudden-move warnings. Manual "Test play alert" workflow. Since Jan 1 also one push a morning with the hot-shooting picks (`cbb.predict.luck.notify`; not rule plays). |
| Other books | `cbb.fetch.odds_api` | Key in secret `ODDS_API_KEY` (never print it). Exactly 10 books = 3 credits a pull (an 11th doubles it). $30 plan, 20,000 credits/month, resets on the 1st. Live use ~170 a day since Jan 1 (~5,300 a month). |
| Dashboard | `dashboard/` (Flask) on Kyle's own server | Today/Tomorrow cards (hot-shooting picks on top of Today), sortable Table, Ratings, Grades, Bets. Server pulls the repo every 10 min and deploys `dashboard/` changes after an 8-page test as a limited `cbb` user (rolls back on failure). Edit it here like any code. `requirements.txt` changes are NOT auto-installed. |
| Bet log | Server SQLite (never in this repo) | Kyle logs every bet on the dashboard's Bets tab; auto-graded from `data/live/results.csv`. CSV export for analysis. |
| Reminder | `dashboard/remind.py`, server cron every 10 min | One push for a play alerted 4+ h ago, still valid, not logged; overnight ones wait until 8 am ET. |

Kyle's server also runs his real-money Phemex trading bot. This project never gets access to that
server: changes reach it only through this repo. Kyle has a separate "server chat" for server-side
work (cron, services, secrets); hand it short paste-ready instructions when needed.

## The betting rule (fixed Dec 11; forward test from Dec 12)

First time the model is **5+ points off DraftKings' current line, on the underdog, both teams with 4+
games played**, no NY schools. Stakes: a flat 1 unit (since Dec 22; was 1 / 1.5 / 2 by edge). Bet at the best NY
book (best line = points + cents/20, i.e. a half point = 10 cents). DraftKings triggers plays; other
books only improve the price (and a 4.5-5 "near" play qualifies if another NY book has the number).
Favorites are tracked, not played. Don't change the model during the forward test.

Where it stands (Dec 18): in-sample Nov 6 - Dec 11: 83 plays 52-31, +1.8 pts line value. Forward test:
8 graded, 4-4, +0.6. Line value (how far the close moved our way) is the main yardstick, not the record.
Dec 22, three past seasons at lines you could bet (corrected for a home/away swap bug in the history): 74-65, +0.9 line value,
+1.8% return; 2023-24 alone 14-14, +0.4. A thin edge: judge the forward test against about +1, not +1.8. Dec 22: forward test 11 graded, 4-7, +0.09. League play (January on): expect ~20+ rule plays a season, not ~5 (that
counted openers only); see 'Conference-play rule options' in CLAUDE.md. Kyle decided Dec 22: same rule in league play, favorites tracked only.
**Jan 1, 2027, the number to use now: five past seasons, 112-106 (51.4%), +0.55 line value (+0.63 before a flip from -1.5 to +1.5 was counted at its real worth, Jan 2), -1.7% a bet: break-even at three looks a day** (two fake wins removed; the three
seasons above are really 73-65, +0.77). The two seasons nobody had looked at went 39-41, +0.39. Live alerts add ~0.2. Forward test that morning: 20 graded, 8-12, +0.65, -4.7 units.

## Recent work (Dec 11-18)

- Neutral-site home/away swap bug fixed (Dec 11); all grades corrected.
- Other books via The Odds API in plays, alerts and the dashboard (Dec 16); two seasons of every-book
  history bought and analyzed (shopping adds ~0.15 pts a bet; DraftKings trigger kept).
- v2 research and shadow run (Dec 17); every-game v1 vs v2 table on the grades page.
- News warning (Dec 18, narrowed Dec 19): flags a 2+ pt one-step DraftKings jump against our side, or a
  play created by a move within 3 h of tip. 1-pt steps are ordinary movement and get no warning.
  Warning only; stakes and the rule unchanged.
- Dashboard moved into this repo with auto-deploy (Dec 18); filters, Table page, v2 totals, reminders.
- Tested and rejected (details in CLAUDE.md): totals betting (no edge), moneylines, team-specific home
  court, other models as a filter, player availability, BetOnline as an early-warning signal.

- Dec 21-22: garbage-time cut (no gain), shot-zone luck (small gain, held for v2), star-out warning on plays and
  a fade watch in the grades, and player values (`cbb.model.players`): knowing who actually plays closes
  two-thirds of the gap to the closing line; guessing from missed games closes little.
- Dec 22: each play's edge with a missing regular back / out again, in alerts, plays.md and dashboard cards (display only).
  The loop also logs the official availability reports of six conferences (`cbb.fetch.availability`; league games only,
  resuming Dec 29 - Jan 2). ESPN's college injury list is empty.
- Dec 23: kinds of underdogs tested (bottom-100 teams with one big scorer, pace, bench, threes...): nothing to bet; that first kind has
  gone 4-19 on rule plays, watch only. Found switched favorites in the 2012-19 line history (and the tracker's 2020-22) and blanked them;
  the live record, the rule's three-season test and the ESPN 2024-26 numbers don't change. See CLAUDE.md.
- Dec 23: play score (`cbb.predict.score`) live as information: v2 agreement, time to tip and known absences on top of the edge. The top group of
  4-5 point underdogs (68-46 on seasons it hadn't seen, vs 163-166 for the rest) gets a silent push and its own table in grades.md from Dec 24.
  Rule and stakes unchanged; decide after ~50-100 graded games.
- Dec 26: first-half / team-total check (poor prices, game day only: not worth the $119 plan); book lag (BetRivers and Bally Bet are slowest to follow
  DraftKings); ratings audit ("v3" fixes built, off: roster-based reaction speed, conference shifts, margin weighting; small gain, for the next model).
- Dec 29: "should vs did" split into shooting luck and the rest: v1 and even the closing line overrate teams on hot three-point / free-throw shooting.
  Betting against the luckier team: 53% vs the close over 14 seasons, 55.5% at best NY lines 2023-26, 52.5% this season. Narrowed the
  same day to ~5 picks a day (gap 4+ and one of three plain signs: 55.6% vs the close over 14 seasons, 136-109 this season); logged live from Dec 29, watch
  only, on the Grades page. First live availability reports (ACC) checked; player names fixed.
- Dec 29: team sheets, first version (`/cbb/team/<id>`, data in `data/live/teams/`), 'Last 3 vs model' on the dashboard Table,
  and a matchup page per game (`/cbb/game/<id>`), which also shows the leagues' Out / Questionable reports. Display only.
- Dec 29: where a league injury report is up, the with / without edge on cards, alerts and plays.md uses it instead of guessing from missed games
  (`cbb.model.reports`). Display only; the play score and the luck watch keep the old guess until their tests are decided.

- Dec 29: Leagues pages (`/cbb/leagues`, `/cbb/league/<name>`): standings, projected league records and chances of finishing first
  (`cbb.predict.leagues`; checked against 2020-26). Display only.
- Dec 29: past seasons (2013-14 on) for team sheets, ratings and leagues, plus a season-by-season table (`cbb.build.team_history`, static files in
  `data/external/team_history/`). Display only. Next fall: add 2026-27 (see CLAUDE.md).
- Dec 29: shot zones on team sheets and matchup pages (`cbb.predict.zones`, from this season's play-by-play; needs pyarrow, in pyproject). Display only.

- Jan 1: evening passes every 10 min. Line history for 2021-22 and 2022-23 bought (8,780 credits) and the rule tested on five seasons: break-even (see above). At real NY
  prices over the same five seasons the hot-shooting picks went 1130-870, +7.9%, ahead in every season (DraftKings alone +5.1%); expect less, ~54%, and live they started 5-9.
  The play score's top group of 4-5s was not confirmed (10-13). Details: 'Five seasons of book lines' in CLAUDE.md.

## Open items (see the checklist for the live list)

- Hot-shooting picks: on the Today page with one push a morning since Jan 1 (Kyle's yes), 1 unit if he bets them, good to half a point worse than the morning number. Separate from
  the rule. Judge the live test after ~150-200 graded picks.
- Watching: v1 vs v2 (grades page), t30 totals, jump vs no-jump plays, play score / top group of 4-5s.
- Later: stake adjustments (line movement, timing, jumps), conference-tournament rest angle (March),
  bankroll simulation before sizing up, next season's preseason prior.

## Working style that has worked

- Kyle wants things to work without fuss; quality-of-life features only if low-risk.
- Test changes before pushing; never commit secrets; the public repo must not contain the dashboard's
  address, bets, or keys.
- Back findings with numbers from data, say plainly when something is noise, and record results in
  CLAUDE.md (it is the project's memory).
