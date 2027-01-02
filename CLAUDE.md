# cbb-model: notes for working in this repo

New chat? Start with `HANDOFF.md` (what runs where, the rule, open items), then this file.

College basketball model for betting markets (spreads, totals, moneylines). Python, `src/` layout.
Run modules with `PYTHONPATH=src python -m cbb.<module>` or after `pip install -e .`.

## Conventions
- **Season label = the year the season ends.** 2026-27 is season 2027.
- **Margins are from the home team's view** everywhere (positive = home wins by that much).
  A sportsbook spread of -4.5 on the home team is a market home margin of +4.5
  (`market_margin = -home_spread`). ThePredictionTracker's `line` is already a home margin.
- At neutral sites ESPN still names a "home" team; `neutral=True` turns off home court.
- Division I is inferred: a team with 10+ box-scored games in a season. Live, that count is
  zero for weeks, so `predict.daily` uses last season's D-I teams plus teams with 10+
  *scheduled* games (until Nov 5, 2026 it used the box-score flag and dropped every game).
- Possessions = FGA - OREB + TOV + 0.475 x FTA, averaged over both teams.

## Data
| Path | Source | In git |
| --- | --- | --- |
| `data/raw/espn/` | sportsdataverse GitHub releases: schedules, team box scores (2006 on) | no |
| `data/processed/games.csv.gz` | `cbb.build.games`: one row per game | no |
| `data/processed/lines.csv.gz` | `cbb.build.lines`: tracker lines matched to ESPN game ids | no |
| `data/processed/espn_lines.csv.gz` | `cbb.build.espn_lines`: per-game median of real sportsbooks (close/open spread, total, moneyline) from the ESPN history; projection sites and live odds excluded | no |
| `data/external/prediction_tracker/` | ThePredictionTracker season files: market line, opening line, other systems | yes |
| `data/external/espn_odds/` | ESPN per-game odds history (2012-13 on, many books); hourly chunked backfill, progress in `status.csv` / `progress.log` | yes |
| `data/live/odds/YYYY-MM.csv` | scheduled job: DraftKings open / current / close for today + 2 days | yes |
| `data/live/raw/` | scheduled job: raw ESPN JSON, gzipped | yes |
| `data/live/predictions/` | scheduled job: model vs market per game, plus `latest.md` | yes |
| `data/live/ratings/` | scheduled job: team ratings as of each day | yes |
| `data/live/results.csv` | scheduled job (`paper.write_results`, Dec 17): every completed game this season with final score, from ESPN's schedule file (the live odds feed misses ~1 in 5 finals, mostly late tips); for the dashboard's bet grading | yes |
| `data/live/grades.md` | scheduled job: paper-trading grades vs DraftKings (`cbb.evaluate.paper`) | yes |
| `data/live/plays.md`, `plays.csv` | scheduled job: current rule plays, stakes, line to take it down to (`cbb.predict.plays`) | yes |
| `data/live/plays_alerted.csv` | scheduled job: plays already posted to the alert issue | yes |
| `data/live/predictions_v2/` | scheduled job (`daily.shadow_v2`, Dec 17): shadow model v2's numbers per game (v1's alongside) + append-only log; never alerted | yes |
| `data/live/predictions_t30/` | scheduled job (`daily.shadow_t30`, Dec 18): 30-day tempo totals per game + append-only log; margins there are v1's; never alerted | yes |
| `data/live/player_edges.csv` | scheduled job (`cbb.model.players.refresh`, Dec 22): the model's edge with each side's missing regulars in and out | yes |
| `data/live/play_scores.csv`, `score_log.csv`, `score_alerted.csv`, `player_adj.csv` | scheduled job (`cbb.predict.score`, Dec 23): play score of every upcoming underdog 4+ off; first time each game was 4-5 off / top group / a rule play; silent pushes sent; known absences as a home-margin number per game | yes |
| `data/live/luck_log.csv`, `luck_today.csv`, `luck_alerted.csv` | scheduled job (`cbb.predict.luck`, Dec 29; "hot-shooting picks" on the dashboard's Today page, with one notification a morning since Jan 1): every game with a 4+ shooting-luck gap, once, first pass after 9 am ET on game day, with its signs, DraftKings and best NY line; today's picks for grades.md | yes |
| `data/live/teams/` | scheduled job (`cbb.predict.teams`, Dec 29), display only: `games.csv` (team-games: should / did / luck split), `schedule.csv` (projections), `stats.csv` (opponent-adjusted team stats, shot zones, ranks, last 3), `leagues.csv` (standings, projected finish), `players.csv`; rebuilt only when the day, results or box scores change (`meta.txt`) | yes |
| `data/live/availability/`, `injuries*` | scheduled job (`cbb.fetch.availability`, `cbb.fetch.injuries`, Dec 22): conference availability reports, ESPN's injury list | yes |
| `data/live/flagged.csv` | scheduled job (`plays.write_flagged`): every slate game that qualified as a rule play at ANY point, with flag time, line/edge/units then, alerted, DraftKings now, move since (for the dashboard) | yes |
| `data/live/books/YYYY-MM.csv`, `books_latest.csv` | scheduled job (`cbb.fetch.odds_api`): every NY book + offshore books from The Odds API, ESPN home view, matched to ESPN game ids | yes |
| `data/live/oddsapi_status.txt` | The Odds API: last pull, credits left, unmatched games | yes |
| `data/external/oddsapi_hist/` | manual "Odds API history backfill" (`cbb.fetch.odds_api_hist`, Dec 16): the same 10 books' spreads at 11:00/17:00/21:00/00:30 ET for 2025-26 and 2024-25, and 2023-24 without 00:30 (`plan.csv`, ~16,500 credits; `status.csv`, `progress.txt`). 2022-23 and 2021-22 added Jan 1, 2027 (same three times as 2023-24, 878 snapshots, 8,780 credits). Those two cover the whole `us` region, same price, because three of our books start later in the archive (theScore / ESPN Bet Nov 2023, Bally Bet Nov 2024, Fanatics Dec 2024): other book keys there (pointsbetus and wynnbet were NY books then, see `NY_BOOKS_EVER`). The pull stops itself if the first 6 looks of a season have DraftKings on under 30% of games. Their archive has college basketball from Nov 16, 2020 (the-odds-api.com/historical-odds-data, checked Jan 1), so 2020-21 could follow. API team names; home/away can swap between snapshots of one event, so orient every row by its own home_team | yes |
| `data/external/team_history/` | `cbb.build.team_history` (Dec 29), made once: past seasons for the dashboard, `seasons.csv.gz` + `{season}_{stats,games,players,ranks}.csv.gz` (8 MB) | yes |
| `data/external/ny_teams.csv` | 22 D-I schools with NY home venues (NY law bars betting games with a NY college team) | yes |

## What runs where
- GitHub Actions has open internet; it fetches ESPN live odds, ThePredictionTracker, and the
  odds backfill. `snapshot-loop.yml` runs `scripts/snapshot_loop.sh`: an odds snapshot plus
  prediction refresh every 30 minutes, ~5.5 h per run, each run starting its successor (GitHub's
  cron dropped most scheduled runs; a 3-hourly cron only restarts a broken chain). Since Jan 1, 2027, 4-10 pm ET has two QUICK passes between
  the full ones (every 10 min; `CBB_QUICK=1`, ~3 s of model time vs ~55): lines, every book, v1's edges, plays, alerts, play score, v2 and t30 logs. Box scores, injury
  and availability reports, luck watch, team sheets and grades stay at 30 min. `loop_status.txt` says which kind the last pass was. +24 pulls a day = 72 credits,
  ~2,200 a month. FORWARD TEST: from that evening plays are caught sooner, and some short-lived 5+ moments that a 30-min look missed will now count, so compare
  line value before / after Jan 1 when judging it. `dk.biggest_jump` measures moves within STEP_MIN = 29 min, so 'jump' still means 2+ pts in one old pass
  (checked on all 531 flags of 4+ this season: one changed, Nov 6, not a rule play). It is the only
  writer to `data/live/`. This relies on the repo being public (free Actions minutes); a private
  repo would need an external trigger instead. `daily-snapshot.yml` is manual-only.
- Odds rows are appended only when a number changes; `data/live/predictions/log_YYYY-MM.csv`
  is the append-only paper-trading record (model and market numbers with timestamps).
- Play alerts: `cbb.predict.plays` pushes each new rule play once via ntfy (Kyle already uses
  ntfy). Channel = repo secret `CBB_NTFY_TOPIC` (never print or commit it; unset = no alerts);
  optional var `CBB_NTFY_SERVER`, secret `CBB_NTFY_TOKEN`. Manual "Test play alert" workflow.
  Near plays (Dec 12): DraftKings 4.5-5 off the model (NEAR_PTS) get a "check other books" push
  with the line needed elsewhere, since the live feed has only DraftKings. Kyle's bet log counts
  every bet he makes together (live, any book, off-rule): no separate grading there.
  Alerts and plays.md carry context (Dec 12): DraftKings opener and the move since, hours to tip.
  In-sample (rule plays, Nov 6 - Dec 11): at the opener +2.54 pts line value (n=41) vs ~+1.1 once
  moved against the model (n=42); flagged 18+ h before tip +2.25 vs ~+1.0 later. With edge held
  fixed: movement t~0.9, hours t~2.0. Stake adjustment for these is a FUTURE idea (Kyle, Dec 12).
  Other systems (Dec 12): the loop fetches ThePredictionTracker's current file every 3 h into
  data/live/tracker/ (`fetch_current`); names map to ESPN ids via data/external/tracker_crosswalk.csv.
  Alerts note when the systems' average sits on the other side of the line (2020-26 and 2024-26:
  line value ~-0.4 at 4-5 pts, ~0 at 5+; ~4 plays a season). Context only.
  BUT (checked Dec 12): the tracker's season file only lists games already played (through the
  day before), so the live check almost never has data at bet time. Usable after the fact only.
- The Odds API (Dec 16; Kyle's $30 plan, 20,000 credits/month; key in secret `ODDS_API_KEY`, never
  print it, not even inside a URL): `cbb.fetch.odds_api` runs in the loop right after the ESPN
  snapshot (SNAP_CMD in snapshot-loop.yml). `bookmakers=` exactly 10 books (each group of 10 = 1
  region) x spreads/h2h/totals = 3 credits a pull; an 11th book doubles it. Skipped 1-8 am ET, when
  nothing is scheduled, and below 3,000 credits left (~3-3.5k/month).
  NY books kept: DraftKings, FanDuel, BetMGM, Caesars (williamhill_us), Fanatics, BetRivers,
  theScore Bet (espnbet), Bally Bet (Resorts World Bet isn't in the API). Offshore (Kyle's pick,
  Dec 16): MyBookie, BetOnline. Matched by team-name similarity + tip time; misses listed in
  oddsapi_status.txt. `plays.best_lines` adds the best NY and offshore spread to plays.md and alerts,
  with edge/units at the best NY line; a near play gets a "CBB play at <book>" alert when a NY book
  already has the qualifying line. The rule still triggers on DraftKings only (forward test).
  Manual "Check Odds API key" workflow: free /sports call, writes the same status file.
  Ideas Kyle chose to hold (Dec 16): (1) faster pulls 4-10 pm ET (Kyle asleep ~10 pm): LIVE since Jan 1, 2027 (see the loop above).
  (2) 2023-24 history as a third season for the rule at best NY line: moved up to Dec 22 (Kyle), since December's unused
  credits expire at the reset (1st, 00:00 UTC = 7 pm ET the day before) and the live loop needs only ~110 a day. Added to
  plan.csv at 11:00/17:00/21:00 ET (458 snapshots, 4,580 credits). For December only the live reserve is 200 (else 3,000) and
  the history floor 1,500 (else 5,000), both date-switched in code. Fixed the same day: the reserve check read last month's
  credit count, so a pull it had stopped would have stayed off after the reset (`odds_api._previous_remaining`).
  Credits reset on the 1st of every month whatever the billing day (Kyle is billed ~the 17th; the-odds-api.com FAQ, checked Dec 23).
  Dec 23: under the reserve, each pass now re-checks the count with the free /sports call (`_free_check`), in case the reset runs late.
  Plans checked Dec 23: stay on $30. January's 20,000 covers live (~3,400), evening pulls (~2,200) and 2021-22 + 2022-23 at 3 lines a
  day (~8,800); $59/100K only makes sense for one month of 30-minute history (~57,000 a season); $119/5M is for constant polling.
  First-half lines / team totals (Kyle asked Dec 23; costs only, nothing pulled): history is per game, 10 credits x market returned x region
  (`/historical/.../events/{id}/odds`, empty answers free, from May 2023, so 2023-24 on; our stored event_ids work). ~5,790 games a season: one
  look at 1H spread + 1H total + team totals = ~174,000 a season, ~521,000 for three. So $119/5M for one month is the tier for a full study;
  $59/100K doesn't cover one season. Live: 3 credits a game (~4,600/month at one look a day). Their docs don't list college basketball for
  these markets: check coverage on a few dozen games first. 1H scores are free (schedule files' home/away_linescores, 2022-23 on).
  If books just scale the full-game line, our edge is worth less there (2023-26, 22,925 games): 1H margin = 0.56 x close, sd 9.1 (full 11.2);
  team points sd 10.0. A true 1-pt spread edge = 53.6% full game, 52.4% 1H, 52.0% team total. Only worth it if those lines are softer.
  Coverage check ready Dec 26 (Kyle starts it: workflow "First-half and team-total check", first-half-check.yml -> cbb.fetch.odds_api_halves; plan from
  scripts/halves_plan.py): 24 games from 2025-26 (14 of our 4+ dogs, 10 top-60 matchups), looks 1 h before tip, then 8 h and 20 h until 1,200 credits
  are spent (floor 1,000 on the account). Results land in data/external/oddsapi_halves/ (lines.csv, status.csv, progress.txt). Their docs do mention
  halftime markets for college basketball (sports/ncaab-odds.html), history from May 2023.
  RESULT (Dec 26, 52 looks, 1,180 credits; scripts/halves_read.py): the lines exist for college games but look like a poor place to bet. 1H spread / total: NY
  books DraftKings, FanDuel, BetMGM only (23 of 24 games 1 h before tip, 13 of 14 at 8 h, 0 of 14 at 20 h, i.e. nothing the night before, when most
  plays appear). Team totals: DraftKings, FanDuel, Caesars (24/24, 14/14; at 20 h 8 of 14, mostly DraftKings). None at Fanatics, theScore Bet, Bally.
  Prices: both sides add to 1.069 at DraftKings / BetMGM and 1.056 at FanDuel (full game 1.048), so 53.5% / 52.8% to break even. Lines are the
  full-game line scaled (1H = 0.53 x) and NY books sit 0.3 pts apart (full game 0.7): no sign of loose lines. A true 1-pt edge wins 52.5% (1H) or 52.0%
  (team total): below break-even. NOT buying the $119 month for this; better use of January's credits: 2021-22 + 2022-23 full-game lines (~8,800).
  Kyle's to-do checklist (Claude Sheet, Dec 18): https://claude.ai/artifact/QEdYEwW1c5NNuLNeZBsMtw
  (keep it in step when queued items are done or added).
- News warning, narrowed Dec 19 (Kyle: 1 pt was too drastic; the warning is for a lot of movement at
  once, or a play created by movement right before tip). `cbb.fetch.dk.news_warning`: 'jump' = one
  DraftKings step of 2+ pts against our side in the 6 h before the flag; 'late' = flagged within 3 h of
  tip and created by a 0.5+ move against us in the 45 min before the flag. 1-pt steps (ordinary
  movement, often the move that creates the play) get no warning. Columns: plays.csv `warn`,
  flagged.csv `warn_before_flag` (dashboard falls back to jump >= 2). Live Nov 6 - Dec 18 rule plays:
  none 67, 41-26, +1.91; jump 12, 6-6, +0.75; late 3, 3-0, +0.33. By step size: none 24-19 +2.35;
  1 pt 20-7 +1.04; 2+ 6-6 +0.75. grades.md splits rule plays by step size (none / 1 pt / 2+).
  History of the first version below.
- Sudden-move warning (built Dec 18; `cbb.fetch.dk.biggest_jump`, JUMP_PTS 1.0 until Dec 19, JUMP_HOURS 6): the
  biggest single DraftKings step against our side in the 6 h before the flag. 1+ pt = likely news the
  model can't see (Troy Dec 16, best player ruled out). Live Nov 6 - Dec 17 rule plays: jump 39 plays
  25-14, line value +0.97; no jump 44, 25-19, +2.30. Shown as a warning only (alerts: title "- check
  news first" + ntfy warning tag; plays.md; plays.csv `jump`; flagged.csv `jump_before_flag`;
  dashboard cards/table); stakes and the rule unchanged. grades.md splits rule plays jump / no jump.
  flagged.csv uses pregame log rows only (Dec 19 fix: in-game DraftKings lines had put Syracuse and Seton
  Hall on the dashboard as PLAY 26 min after tip; alerts and grades were already pregame-only).
  A news feed was judged low value (thin CBB injury data; lines react faster). ntfy titles now go as a
  URL parameter (headers can't carry non-ASCII names).
- Dashboard (`dashboard/`, Flask, on Kyle's own server; in this repo since Dec 18): pages Today /
  Tomorrow (cards) / Table (sortable spreadsheet view) / Ratings / Grades / Bets; filters emin, emax,
  dogs=1. Reads only data/live (+ ny_teams.csv). Bets live in SQLite on the server, never here; the
  Bets tab replaced the old Claude Sheet bet log. The server pulls this repo every 10 min and deploys
  dashboard/ changes after a test load as a limited user (rolls back on failure); requirements.txt
  changes are not installed automatically. Edit it here like any code; see dashboard/README.md.
  Optional later: a private bets repo synced hourly so Claude can read the bet log.
  Reminders (Dec 18, `dashboard/remind.py`, server cron every 10 min): one second push for a play
  alerted 4+ h ago, game not started, still a play (plays.csv rule, or ny_edge 5+), and no bet with
  that game_id in the log; due 11 pm - 8 am ET waits until 8 am. Its own state file; stdlib only.
- Team sheets (Dec 29; Kyle: long-term, something like Haslametrics' and Torvik's team pages; costs no Odds API credits). `/cbb/team/<id>` in dashboard/app.py
  (the server only redeploys on app.py / bets.py changes, so page code stays there), data from `cbb.predict.teams`. V1 has: tiles, rank by day, adjusted
  shooting / turnovers / boards / FT, every game should vs did (split into hot shooting and the rest), projections, players with our rating. 'Should' = that day's
  own prediction file (no hindsight); Haslametrics uses today's ratings. Table column 'Last 3 vs model' (bracket = without threes / FT luck): the raw number says
  nothing about the next game vs v1 (+0.007 / +0.014 per pt, 2012-19 / 2020-26), the bracket a little (+0.06 / +0.07, t 7.8), and nothing steady vs the close:
  context, not a signal.
  Past seasons (Dec 29; 2013-14 to 2025-26): `cbb.build.team_history` -> data/external/team_history/ (made once, ~100 s, not in the loop; needs data/processed, backtests/v1.csv.gz, player
  boxes and each season's play-by-play in --pbp-dir as pYYYY.parquet). `?season=2026` on team sheets, `/cbb/ratings`, `/cbb/league/<name>`; 'Season by season' table on every team sheet.
  'Should' = the v1 backtest's number that morning (no hindsight, but today's settings). Close = ESPN books' median, else the tracker; ~70% of games before 2018-19, ~99% after. Checked: all 12
  champions, 68 NCAA teams a year, 31-32 league tournament winners (12 in 2020), known records. ESPN's 2016-17 file lacks two First Four games (added by hand, MISSING); VCU 2021 went out
  without playing (POST). Not rated: Eastern Washington 2016-17, Maine 2020-21 (too few box scores). Players' rim / mid-range only from 2023-24 on (97%+ of games have play-by-play).
  NEXT FALL: run it for 2027 (`--seasons 2014-2027`, after rebuilding games.csv.gz and the v1 backtest) before the new season's files replace data/live/teams.
  Shot zones (Dec 29; `cbb.predict.zones`, needs pyarrow; this season's play-by-play, ~45 MB, refreshed daily ~7:20 am ET, fetched at most every 3 h): share of shots and FG% at the
  rim / mid-range / three, for and against, shot quality (eFG% an average team would get from the same spots), players' rim and mid-range shooting; on team sheets and
  matchup pages. ESPN's SHOT DISTANCE DEPENDS ON THE ARENA'S SCORER: a team's share of shots inside 4 ft correlates 0.24 between home and road (inside 3 ft 0.13), by
  shot type (layup / dunk / tip) 0.44, threes 0.69. So zones use the shot type, plus one number per arena shared by both teams for the rim / mid-range split (held-out variation explained
  0.40 -> 0.44; threes need none: 0.316 either way). FG% on held-out games: rim 0.19 explained (skill), mid-range and threes 0.05 (mostly noise). scripts/zone_check.py.
  Matchup page (Dec 29): `/cbb/game/<ESPN game id>` (links on cards, Table, team schedules): the card, DraftKings' moves, side by side, every book, each offense vs the
  other defense (expected = off + def - average), who's playing (box-score absences + the league's own report, matched by name), last five, common opponents. Display only.
  Leagues (Dec 29): `/cbb/leagues`, `/cbb/league/<name>` (standings, projected league record, chance of at least a share of first, schedule left, next games), from
  data/live/teams/leagues.csv (`cbb.predict.leagues`: rest of the league schedule played out 20,000 times at today's v1 ratings). Each run also shifts every team by
  N(0, 2.5 pts) for the whole rest of the season; without that the favorites look too safe. TAU 2.5 / SD 10.5 fitted on 2014-19 (scripts/standings_check.py), checked on
  2020-26 as of Jan 1 (2,506 teams): final league wins off by 1.9 on average; 'share of first' said 5 / 16 / 35 / 61% -> happened 6 / 15 / 32 / 57%; 75%+ said 85%,
  happened 76% (n 34), so big favorites still read a little high. `league_games`: ESPN flags any game between league mates; conference tournaments (tournament id or
  title from Feb 20) and Nov-Dec neutral-site meetings (e.g. Players Era) are taken out, which also fixed conf_w / conf_l on the team sheets for nine teams.
  ESPN's schedule has Jackson State - Mississippi Valley State three times (SWAC teams at 17-19 games): left as is.
  RATINGS ARE NOT CENTERED: zero is not the average D-I team (mean net -5.75 on Dec 29, off -1.8, def -3.9; comes with the prior, cancels in every game). For display
  they are centered (`teams.team_rows`, dashboard Ratings page and rank chart); data/live/ratings/ keeps the raw numbers. Centered values match Haslametrics (Kentucky
  121.1 / 99.2 vs 120.1 / 99.1).
- Totals as a filter (Dec 12): no. Underdog cover rate vs the close by third of the total, all
  games 2014-26: 50.3 / 50.7 / 49.6% (low/mid/high). Our 5+ dog plays: 2024-26 line value
  +1.90 / +1.64 / +1.24 (low/mid/high opening total); live this season +2.04 / +1.89 / +2.89.
  Watch row in grades (not played): home underdog first flagged at 4.5-5 pts (better than road dogs
  in 2020-26 and 2024-26, not this season; small samples).
  Kyle bets by hand (Dec 11, play money): books bar automated betting. His bets go in the
  dashboard's Bets tab (server SQLite, CSV export); the old Claude Sheet bet log is retired.
- Claude's cloud workspace can only reach GitHub (sportsdataverse releases and this repo), so
  analysis and backtests run there on data the Actions jobs commit. Actions logs are not
  readable from the workspace: jobs write summaries into committed files instead.
- Torvik's site blocks automated downloads behind a browser check; do not work around it.

## Model (baseline)
`cbb.model.ratings`: weighted ridge regression for offense, defense (points per 100
possessions) and tempo, pulled toward a prior (last season's season-end ratings, regressed).
Home court is fixed (it inflates early in the season if fitted). Tuned settings live in
`src/cbb/model/params.json`; tune only on training seasons (`cbb.evaluate.tune`), report on
held-out seasons (`cbb.evaluate.backtest`). Judge everything against the market line on the
same games, and by month: November is where the market is weakest and the model too.
- Day-of-season drift (`cbb.model.drift`, `drift.json`, `season_drift`): opening-week games run
  ~3.8 poss/40 faster and ~2.9 pts/100 less efficient than full-season levels (team-adjusted,
  fit on 2012-19), fading by mid-season and reversing slightly in conference play. Fit removes
  it, predict adds it back; games need a `dos` column (days since the opener).
- `total_offset` (0.82): pred_total = regulation + offset, the training-season median gap, so
  totals target the typical game.
- Non-conference home calibration (`nc_home_*`, backtest `--nc-home`): built and tested, OFF.
- ESPN lists DraftKings as both "DraftKings" and "Draft Kings" (alternating by snapshot) and adds
  in-game "... - Live Odds" entries: merge the spellings and drop live rows when reading odds.
- At neutral sites ESPN sometimes swaps which team is "home" partway through, not everywhere at
  once (current line can flip hours before team names; 'open' keeps the pre-swap orientation;
  rows at the swap mix both). Always read DraftKings rows through `cbb.fetch.dk.orient` (each row
  by its own home_id; wrong-side rows dropped; opener = first recording). Bracket placeholders
  (TBD, ids -1/-2) are not priced. Until Dec 11, 2026 this caused false 10-20 pt live edges and
  mis-graded results (some losses counted as wins).
- ESPN gives two DraftKings readings per snapshot ('scoreboard' and 'core'); they differ in ~3% (605 of 18,612). Live lines and
  alerts use core only; the grader broke the tie at random until Dec 22, so a play could drop in and out between passes (Milwaukee
  +5.5, Dec 15) and records moved by a game. `dk.orient` now keeps core. After the fix: in-sample rule plays 75, 46-29, +1.75;
  forward test 11, 4-7, +0.09.

## Known results and caveats (updated Dec 11, 2026, evening; held-out seasons 2020-26)
- Roster prior: 0.15 pts/game behind the market line overall, 0.25 in November.
- No edge vs the closing line (ATS ~50-51% at any disagreement size).
- Vs the opening line, after cleaning the tracker's broken openers: ~56% ATS when the model
  differs by 4+ points (n ~1,800), 53.6% at 3+; seasons range 52-61%. Before cleaning it read
  58.5% (bad openers inflated it). The closing line moves toward the model ~2/3 of the time.
- Same test on ESPN's own openers (ESPN BET / DraftKings, 2023-24 to 2025-26), after dropping
  ~135 suspect openers (moves > 6 pts, zero openers): 53.5% at 4+ (n=807), 54.6% at 5+ (n=313);
  by season 55.5 / 54.3 / 51.4%; November 49.9%. Thin: barely above break-even (52.4%).
- Totals (Oct 24): no edge. Vs close ~49% at any edge size; vs open ~51% at 4+ (n~2,200).
  Model trails closing totals by ~0.25 pts/game (0.45 in Nov). Totals lines price the typical
  (regulation) game; closing totals run ~0.8 below average actual totals because overtime
  (5.8% of games, ~19 extra pts) skews the mean. `pred_total` is the regulation number;
  `pred_total_with_ot` is the mean, for reference only.
- Totals errors vs spreads (Dec 16): no meaningful leak. Rule-type dog plays by model total minus market
  total: line value flat (live 90 plays slope -0.04/pt, t -0.8; 2023-26 ESPN openers 74 plays +0.01/pt).
  All games 2020-26: model margin / close margin ratio 0.964 when the model's total is 6+ under the
  close, 1.017 when 6+ over (pace errors scale margins a little: ~0.2-0.4 pts on a 10-pt spread);
  extra spread error vs close +0.33 in the 6+ under group vs +0.16 elsewhere. Live 6+ total flags:
  179-174 (50.7%), 10+ off 13-21.
- Suspect openers recur in every source; always filter them before testing against openers.
- Nov 5, 2026 (held-out 2020-26, roster prior): drift on vs off, spread MAE gap to the line
  0.153 -> 0.147 (Nov 0.246 -> 0.243); vs ESPN openers 4+ 53.3% -> 54.0% (n=787), tracker
  openers 4+ 56.4% -> 56.8%; totals gap to close 0.249 -> 0.242, bias vs close +0.57 -> -0.06.
- With last season's ratings as the prior (no roster model), November non-conference home
  games run ~1.10x the model's margin (buy-game favorites win bigger; 20+ pt lines: model
  5.4 pts less extreme than the line, line unbiased). The roster prior removes the slope
  (~0.99); a leftover ~+0.5 home intercept did not help held-out MAE.
- Live 2026-27, Nov 1-4 (150 games, preseason ratings only because of the D-I bug): spread
  MAE 10.69 vs DraftKings close 9.67; 4+ disagreement 22-29 vs close, 19-22 vs open; totals
  ran ~5 pts under the market before the drift fix (~+0.3 after).
- Live Nov 6 - Dec 10, CORRECTED for the swap bug (Dec 11): 4+ flags bet at DraftKings' line on
  offer 190-172 (+0.78 pts line value). Underdog side 128-110 (+1.06, fair ~53.5%); favorite
  side 62-62 (+0.24). Lines drift ~0.35 pts toward dogs first-line -> close this season (none in
  2020-26); each point of model edge adds +0.16 pts of movement toward the model (t~10). (The
  earlier 214-182 / +0.89 / 155-117 figures were inflated by the bug.)
- Underdog subsets (Dec 11): line value rises ~0.35 pts per point of edge (live t~5.7; ESPN
  BET/DK openers 2024-26 dog side +0.38/pt, t~4.3; tracker openers show no slope). Dog flags at
  4-5 pts are ~break-even (fair 52.1%). Flags while a team has 0-3 games are weak (live and
  2024-26). Site, conference, rank, day, hours-before add nothing once edge and games are in.
- Candidate rule (fixed Dec 11, forward test from Dec 12, `cbb.evaluate.paper` RULE_*): first time
  the model is 5+ off DraftKings' line on offer, on the underdog, both teams 4+ games played.
  In-sample Nov 6 - Dec 10: 83 bets, 52-31, +1.83 pts line value, fair ~56% (~17 bets/week).
  2024-26 vs ESPN openers: 62, 36-26, +1.05 (74, 44-30, +1.52 before home/away swaps were removed, Dec 22). Underdog-only is this season's evidence: favorite
  5+ flags lost live (16-22, -0.21) but were positive in 2020-26 (+1.1 to +1.3); tracked too.
  Line value per bet has sd ~2 pts, so ~50 forward bets separate this from break-even.
- Staking: FLAT 1 unit since Dec 22 (`plays.STAKES`; Kyle was already betting 1u on nearly everything). Three corrected seasons:
  flat +1.8%, old tiers about +2.1% (140 plays, 7 at 8+), i.e. no real difference. Alerts still show the edge. Before (Dec 11): 1u at
  5-6 pts, 1.5u at 6-8, 2u at 8+. A Kelly sizer fit on 2024-26 did worse
  live (it backed favorites, which flipped this season). Timing: plays mostly appear 6 pm -
  midnight ET; line value left if bet 0/1/3/6/12 h after the flag: +1.8/+1.5/+1.3/+1.1/+0.8.
- Improvement checks (Dec 12, live Nov 6 - Dec 11 unless noted):
  - Player availability is NOT the gap now: with a 24+ mpg player out (box scores), the model's
    extra error vs the DraftKings close is +0.05 pts/game vs +0.40 with nobody out; plays whose
    line moved against the model had our side missing a regular 20% vs 18% otherwise; the close
    moves only ~0.4 pts per 30 min of home absence. (24+ mpg, 3+ prior games, from player box.)
  - Big lines: on 16+ pt closes the model is ~1.0 pt less extreme than the close and the close is
    right, but rule plays on +16 or bigger dogs have the best line value (n=28, 18-10, +3.07):
    DraftKings opens big lines too far and they come back. Don't 'fix' compression blindly.
  - Model's extra error vs the close: Nov +0.41, Dec +0.13 pts/game.
  - Conference play (Jan-Mar): at the opener only, few rule plays (2024-26 ESPN openers ~5/season; tracker
    2020-26 ~9/season; ~21/season on DraftKings through the day, see Dec 22 below) but line value holds or improves (+2.48, n=15; +1.59, n=62).
  - Don't change the model during the forward test: it would invalidate the test.
- Other models as a filter (Dec 16; tracker systems BPI, Massey, Dokter Entropy, TeamRankings, Sagarin,
  Moore, Pugh, Talisman, Donchess, Dunkel; "agree" = system on our side of the line we bet):
  "2+ agree" filters nothing (169 of 173 historical rule plays). 2020-21..2025-26 vs tracker openers:
  75-100% agree 131 plays 83-42, line value +0.89 vs under 75% 42 plays 23-19, +0.20; all big 4 agree
  112, 71-36, +1.02 vs fewer 61, 35-25, +0.15 (share slope +2.06 per 100%, t 3.1, edge fixed). Live
  this season (86 plays, after the fact): no difference (all 4 agree 58, 33-25, +1.78 vs 28, 20-8,
  +1.57). Systems publish on game day, after most flags. Not adopted; could be a staking tilt later.
- v2 research (Dec 17; scripts/compare_versions.py, scripts/replay_season.py; backtests 2012-26, roster
  prior; "gap" = model's extra error vs the ESPN close, pts/game, test 2020-26 / train 2012-19):
  - Data audit: clean. Box points mismatch 0.06%, no duplicates, 2 bad-possession games. 60 games marked
    neutral at the home team's own arena, 12 home/away reversed: negligible. Teams that skipped
    2020-21 (Ivies, Bethune-Cookman, Howard, ...) got the new-team prior in 2021-22: affects that
    season only (not fixed).
  - 3-point luck (Params.luck_3p): remove that share of each side's 3P makes above/below its own
    shrunk season-to-date rate (luck_shrink_3=250 attempts; league home/away 3P% split kept, else
    home edge leaks out). 0.5 picked on train: gap test 0.176 -> 0.132, train 0.042 -> 0.007, Nov
    0.323 -> 0.281; totals 0.242 -> 0.197. 0.25/0.4/0.6/0.75/1.0 all worse on train. FT luck
    (luck_ft): small, not kept.
  - Rest (Params.rest_b2b, home_rest/away_rest = days since previous game): one-sided back-to-back
    costs 1.19 pts (train fit, t 3.1; test 2.22, t 5.7). 1.2 kept: tiny overall (gap -0.002).
  - Totals model (separate fit): lam_tempo 3 + recency_floor 0.5 on top: totals gap train 0.094 ->
    0.054, test 0.197 -> 0.156 (v1 0.242). Spreads unaffected by lam_tempo; recency 0.5 hurts spreads
    slightly, so totals get their own fit.
  - Rule plays vs ESPN openers 2024-26: v1 74, 44-30, +1.52 -> v2 91, 56-35, +1.63; tracker openers
    2021-26: 173, +0.72 -> 227, +1.02. Totals 6+ vs ESPN openers 2024-26: 54.1%, +1.67 -> 57.2%, +2.47.
  - This season replayed (Nov 6 - Dec 16 vs our DraftKings snapshots, out of sample): gap 0.331 ->
    0.235; rule-type plays vs DK opener 40, 26-14, +2.73 -> 43, 29-14, +3.00; totals gap 0.394 ->
    0.254; totals 6+ vs DK opener 123, 70-53, +0.59 -> 61, 32-29, +2.21.
  - Shadow v2 live from Dec 17 (`daily.shadow_v2`, `model/params_v2.json`): writes
    data/live/predictions_v2/ (day file with v1 columns alongside + append-only log), no alerts.
    grades.md "Shadow model v2" section compares rule plays and 6+ totals on the same DK numbers
    (`paper.shadow_report`, V2_START), plus an every-game paired table (`paper.every_game`): each
    model's last pregame number vs the DK close and vs the final. Replay sizing: ~100 games to see a
    0.2-pt edge in distance to the close, ~550 for error vs results. Kyle (Dec 17): no fixed switch
    rule; he decides from the numbers.
- Tempo window (Dec 18; `--tempo-half-life`, Params.tempo_half_life, tempo fit only; efficiency side = v2's
  totals fit; picked on 2012-19, then tested once on 2020-26): weight halving every 30 days with
  lam_tempo 2.5. Totals gap vs ESPN close: train 0.055 -> 0.038, test 0.156 -> 0.130 (better in all 7
  seasons; gain 0.026 pts/game, 95% 0.017-0.035); possessions MAE 3.250 -> 3.228. By month: Nov 0, Dec
  +0.02, Jan-Mar +0.03-0.04. 15-20 day half-lives no better; linear fades to zero worse than v2. Spreads:
  no change (+0.000). Totals 6+ vs ESPN openers 2024-26: 247-197 -> 282-198 (within noise). This season
  replayed (Nov 6 - Dec 17): no gain (gap 0.246 -> 0.261; 6+ 32-29 -> 30-27).
  - Logged only from Dec 18 (`daily.shadow_t30`, `model/params_t30.json`); grades.md section from
    T30_START (`paper.t30_report`). v1 and v2 untouched. Plan: judge it after January-February.
- Offense vs defense (Dec 19; Kyle: losing dogs often look defense-first). v1 weighs O and D equally (same
  lam_eff). Live rule plays by our dog's def - off (pts/100, that morning's ratings): defense-first 5+ 10
  plays 4-6, -4.7 vs line; balanced 51, 31-20, +2.4; offense-first 5+ 22, 15-7, +5.1. Line value the same in
  all three (+1.65 to +1.73): the gap is in results, not the market. Result vs line -0.40/pt of lean (t -1.9,
  edge fixed). All 1,119 games Nov 20 - Dec 18: model error vs (home lean - away lean) -0.03/pt, t -0.7, so
  no broad overrating of defense-first teams.
  - Separate prior pull for D (Dec 22; Params.lam_def, backtest --lam-def; None = lam_eff; scripts/defense_pull.py): NO GAIN, off.
    If ever used live, set lam_def=None in the lam_final fits (daily.py, preseason.py, drift.py), as backtest.run does.
    On v2 spread settings, train 2012-19 change in gap vs 6/6 (minus = better): D pulled harder 6/8 +0.0055, 6/10 +0.0134,
    6/14 +0.0315 (all worse, 2-7 se); O harder 8/6 +0.0091; best 4/5 (O 4, D 5) -0.0044 (+-0.0024). 4/5 tested once on 2020-26:
    0.129 -> 0.131 (+0.0020 +-0.0023, better in 3 of 7 seasons), totals worse, rule plays the same.
  - Defense-first teams over 65,922 games (scripts/defense_lean_fit.py, _eval.py; v2 settings): model miss per pt of defensive lean
    +0.004 (t 0.4) in 2013-19, +0.008 (t 0.8) in 2020-26: no bias. Dogs 4+ off the opener, defense-first by 5+: 28-18 and 18-12
    (46-30), no worse than balanced or offense-first. The 4-6 live start was noise.
- Garbage-time cut (Dec 21; Kyle's pick from Haslametrics' sheet): TESTED, NO GAIN, off. `cbb.build.garbage`
  reads sportsdataverse play-by-play (play_by_play_YYYY.parquet; coverage 60% in 2012, 92-99% from 2016;
  the files' own *_seconds_remaining assume 4 x 10-min quarters before 2022-23, so time left comes from
  period + clock) and writes data/processed/garbage_k{k}.csv.gz: per game, box stats up to the play where
  the lead first reaches max(10, k x 11.5 x sqrt(share of game left)). Params.garbage_w: fit uses
  pre + w x (full - pre); backtest --garbage-k/--garbage-w. Train 2012-19 on v2 spread settings, gap vs
  ESPN close (v2 0.005): full cut k3/k4/k5 0.045/0.034/0.020 (worse); half weight 0.006/0.006/0.002;
  totals worse every way. k5 w0.5 tested once on 2020-26: spread gap 0.129 -> 0.128, Nov 0.280 -> 0.274,
  totals 0.197 -> 0.212; rule plays vs ESPN openers 2024-26 91, 56-35, +1.63 -> 65, 41-24, +1.77. A wash:
  blowout minutes carry real information for this model. No shadow model.
- Shot-zone luck (Dec 21): `cbb.build.zones` -> data/processed/zones.csv.gz ({side}_rimm/rima/midm/mida per game
  from play-by-play; rim = layup/dunk/tip, mid = other twos; 2PA match the box 92%, ESPN's labels shift
  toward 'rim' in 2025-26+ but luck is measured within a season). Params.luck_rim / luck_mid (+ shrink 250),
  same method as luck_3p (makes vs own shrunk season rate, 2 pts each); backtest --luck-rim/--luck-mid.
  Train 2012-19 on v2 spread settings (v2 gap 0.005): rim 0.5 0.050 (much worse: finishing at the rim is
  skill), rim+mid 0.059, mid 0.75 0.017, mid 0.5 0.006, mid 0.25 0.002 (best), mid 0.5 shrink 600 0.008.
  mid 0.25 tested once on 2020-26: spread gap 0.129 -> 0.123 (paired change -0.006 pts/game, 95% CI -0.009
  to -0.003; better in 6 of 7 seasons, 2024 tied), Nov 0.280 -> 0.272, totals 0.197 -> 0.195; rule plays vs
  ESPN openers 2024-26 91, 56-35, +1.63 -> 115, 69-46, +1.45; tracker openers 227, +1.02 -> 251, +1.06.
  Real but small (v2's 3P luck was ~0.044). Not live: a candidate to fold into v2 if/when v2 is promoted
  (live use needs the current season's play-by-play file daily; check sportsdataverse's update cadence).
- Queued from Haslametrics' team sheet (Dec 21): (1) garbage-time cut: done, see above; (2) shot-location luck: done, see above; was: (rim /
  mid / three; mix is skill, make % mostly luck), extending v2's luck_3p. Play-by-play: same sportsdataverse
  releases (espn_mens_college_basketball_pbp, play_by_play_YYYY.parquet; download checked). Not worth it from
  that sheet: away-from-home split (= team home court, rejected Dec 13), momentum, points off steals /
  second chances, consistency (maybe for moneylines/staking only).
- Totals by tip time (Dec 21): nothing. Over rate vs consensus close, D-I games 2014-26, by venue-local tip:
  before noon 50.3% (n=949), 12-2 pm 50.8% (6,328), 2-4 51.1% (9,132), 4-6 49.5%, 6-8 49.8% (30,301), 8-10
  48.7% (7,379). Local before 2 pm by season 47.4-54.7%, no steady lean. Live this season vs DK close: before
  2 pm ET 77-80, 2-6 pm 237-229, 6 pm+ 578-582.
  Model unders 4+ in early games (Kyle, Dec 21; under when model total 4+ below the line; early = local tip
  before 2 pm, live/replay = before 2 pm ET): backtest 2020-26 v1 vs close early 182-184 (49.7%) vs other
  1366-1399; v2 totals fit (t_lt3r) early 116-98 (54.2%) vs other 907-841 (51.9%); vs ESPN openers 2024-26
  v2 early 51-45, line value +3.06 vs other 339-294, +1.72. Replay this season vs DK open: v2 early 6-3, other
  83-67. Live v1 first 4+ under flag: early 20-13 (+0.42 line value) vs other 273-242 (+0.08); v2 live (from
  Dec 17) early 4-1, other 5-6. Leans the right way for v2 but within noise (215 games ~1 sd); watch only.
- Star absences (Dec 22; Kyle's player-ratings question, part 2; scripts/stars.py + scripts/star_eval.py, player box
  2014-26). Star = top player by season-to-date minutes, 4+ games, 28+ mpg, 18%+ of team points. States: new_out
  (out, played last game), cont_out (out again), returns, normal. Team-view errors (actual - prediction):
  normal model +0.10 / close +0.02; new_out model -1.56 / close -0.64 (line moves -0.77); cont_out -2.22 / -0.91
  (2nd-5th game out -2.3 to -3.0 / -1.0 to -1.5); returns -0.97 / -0.63. Bigger with scoring share (cont_out 27%+:
  model -3.55, close -1.28). The MARKET UNDER-ADJUSTS TOO. Known at bet time: 'star missed last game' (out again
  67% of the time). Betting against those teams: all shares 52.5% vs close (n 3,576) / 54.7% vs open (1,861);
  22-27% share 53.2 / 55.3; 27%+ share 58.8% vs close (248-174) / 64.5% vs open (131-72). By season vs close
  45.6-57.1% (11 of 13 above 50). When v2 is 4+ above the close on such a team, the team went 99-149 (39.9%).
  Rule-type plays vs ESPN openers (2014-17, 2024-26): our star missed last game 19 plays 7-11, +1.20 vs played
  255, 176-75, +3.34. Live this season: only 3 rule plays (2-1), our star played last game 50, 34-16, +2.08; no
  qualifying star 29, 14-15, +1.17. Player box for the current season updates daily on sportsdataverse.
  LIVE (Dec 22): `cbb.model.stars` (same definitions as the study; matches it 2,033/2,033 team-games). daily.py runs
  stars.refresh(season) each loop (player box re-downloaded at most every 3 h) -> data/live/stars.csv (each team's
  current star, missed_last, box_through) + data/live/star_games.csv (per team-game missed_prev). Warning only
  (rule and stakes unchanged): plays.csv star_out/star_share (and `warn`, now written too), flagged.csv
  star_out_before_flag, alert line + "- check news first" title + warning tag (via jump_note), plays.md tag,
  dashboard card bar for our side + amber line for any team whose star missed its last game + Table tags.
  Player box lags ~a day (box_through), so a game played last night may not count yet.
  grades.md: rule-play row "our side's star missed its last game", and a WATCH section (paper.star_report,
  STAR_START 2026-12-23): fade the team whose star missed its last game, vs DK open and close, 27%+ stars and all.
  Watch-only notification (Dec 22, `cbb.predict.watch`, run at the end of the play step in daily.py): one silent (low-priority) ntfy
  push per game when a 27%+ star missed the last game; waits if the team has played since the last box score. Remembered in
  data/live/watch_alerted.csv, NOT plays_alerted.csv (dashboard/remind.py reads that one and would nag about unlogged bets).
  Look back this season (before Dec 23): all stars 62 fades 27-35 vs open, 32-30 vs close; 27%+ only 3 (1-2).
- Player values (Dec 22; Kyle's player-ratings project, step 1; `cbb.model.players` + players.json, study in
  scripts/player_values/): value = points per 40 min on the floor from shrunk per-40 box rates (K 150 min, last
  season's minutes count half up to 600) + minutes. Weights learned on 2012-19 from games whose lineup differed from
  the one the rating reflects: v2's miss ~ 5 x sum(share expected - share in the rating) x value (ridge 2000; L=16
  games of prior weight; settings barely matter). Learned weights beat points, minutes or game score alone.
  - Held-out 2020-26, 32,742 games, gap to close: v2 0.098; + the lineup that ACTUALLY played 0.034 (gain 0.064,
    t 10.3, slope 1.03); + only what's known before the game (who missed recent games, scale 0.69) 0.091 (gain 0.007,
    t 2.1, better in 6 of 7 seasons). So knowing who plays is worth ~9x guessing from missed games: availability
    TIMING (part 3) is the big lever. Bet-time |adj| 2+ (n 247): model missed by 3.4, close by 1.3.
  - Return rates, stable 2012-19 vs 2020-26: a 20+ mpg regular who missed 1 game plays the next 48-50%, 2 games ~33%,
    3 games ~23%, 4-5 ~15%, 6-9 ~9%; back at 85-90% of his minutes after one miss.
  - Rule plays: no real change. ESPN openers 2024-26 v1 74, +1.52 -> 85, +1.35; v2 91, 56-35, +1.63 -> 109, 68-41,
    +1.46; tracker 2021-26 v2 227, +1.02 -> 231, +0.97. Betting the adjustment alone vs close: |adj| 1.5+ 2012-19
    343-267 (56.2%), 2020-26 476-430 (52.5%); 2+ 102-81, 138-107 (56.3%). Watch-sized, not a bet.
  - Season ratings (season_ratings: value + team constant so 5 x share x rating sums to the team's net per 40):
    comparable across teams. 2024 Edey, 2025 Flagg, 2026 Fears / Boozer on top. Some non-D-I box scores list one
    player (minutes share 1.0): capped.
  - Next-season test (walk-forward, net rating, teams with a prior season): current roster prior mean abs error 2020-26
    5.160 -> 5.096 adding returning / incoming / lost rating (t 3.1), 5.064 adding top-5 and depth too (t 3.8; better
    in 5 of 7 seasons). Real but small (1-2%); the current prior already had most of it. Teams with no prior season
    (new_d1) are badly missed in 2021, 2022, 2025: worth a look before next fall.
  - LIVE, display only (Dec 22): `players.refresh(out, season)` runs in daily.py after the star refresh and writes
    data/live/player_edges.csv: per priced game with a missing regular (20+ mpg, missed the last 1-9 games) worth 0.75+
    pts on either side, the model's edge if he's back / sits again. Shown in alerts and plays.md (`plays.player_note`)
    and on dashboard cards; plays.csv gets ours_out, edge_ours_in/out, theirs_*. Rule and stakes don't use it. Last
    season's totals: data/external/player_totals_2026.csv.gz (make the next one with players.totals(load(season))).
  - Lineups: play-by-play has substitutions in 0% of games through 2023-24, 26% in 2024-25, 100% from 2025-26, so
    lineup-based ratings (step 2, EvanMiya style: box value as each player's prior) only have ~1.5 seasons.
  - Star-fade note: 'above 50% in 11 of 13 seasons' vs the close is right, but only 7 of 13 beat the 52.4% break-even.
- Availability sources (Dec 22; part 3 of the player project):
  - ESPN's league injury list (`cbb.fetch.injuries` -> injuries_latest.csv, injuries/log_*, injuries_status.txt): answers
    but holds 0 college players in mid-season. Kept (one call a loop); drop it if still empty in February.
  - Conference availability reports (`cbb.fetch.availability` -> data/live/availability/): SEC, ACC, Big 12, Big Ten, MAC,
    American via the public viewer their sites embed (app.hdintelligence.com, two JSON calls, no login; robots.txt is
    checked every run, 404 = none). Conference games only. First report the night before (Big Ten: morning of), game-day
    update ~90 min - 2 h before tip. log_YYYY-MM.csv has the time WE first saw each version; archive_ORG_SEASON.csv the
    vendor's own season archive (no 2025-26 there). ACC/Big Ten/MAC/American resume Dec 29-30, SEC/Big 12 Jan 2. The
    Mountain West posts its own on themw.com (not read). Checked live Dec 29: ACC initial reports in 27 min after the 8 pm posting, game-day update 5 min after 10 am (noon game); parses right
    except '#13 ' stuck to ACC names, fixed the same day (`clean_names` repairs old rows).
  - How good (Big Ten, 36 team-games Dec 1-13): final 'Out' 46, played 0; 'Questionable' 14, 6 played; 'Available' 6, 5
    played. Of 28 absences by 10+ mpg players 22 were listed; of the 13 who had played the game before (invisible to box
    scores) 8 were.
  - Reach: only 3 of 74 rule plays (ESPN openers 2024-26) were SEC/ACC/Big 12/Big Ten conference games, so for our plays
    the box-score in/out numbers matter more.
  - USED in the shown edges since Dec 29 (Kyle's yes; `cbb.model.reports`, `players.with_report`; display only). now.csv = everyone on the reports up right now,
    Available ones too; `resolve` matches them to games and box-score players -> availability/current.csv (also read by the matchup page). For a game with a
    report, player_edges.csv gets report / ours_rep / theirs_rep / edge_rep (Out = 0, Available = plays, 88% of his minutes if he missed games) and edge_rep_lo / _hi
    when someone is Doubtful / Questionable / Probable, instead of the back / out-again pair. Chances he plays (PLAYS): 0 / .1 / .5 / .9 / .9, the .1 and Probable's .9 are guesses.
    player_adj.csv (play score, luck watch) still uses the missed-games guess ON PURPOSE: both are mid-test. Revisit when those tests are decided.
- Conference-play rule options (Dec 22; scripts/conference_rule.py + _detail.py; league games Dec 26 - early March, no neutral
  sites, both teams 4+ games, v1). CORRECTS the Dec 12 note that rule plays drop to ~5-9 a season: that counted openers
  only. On DraftKings at 4 snapshots a day (2024-25, 2025-26) dog 5+ came up 43 times (~21 a season; only 10 of 43 at the
  first line), vs ~50 a season non-league. The 30-min loop should see somewhat more.
  With 2023-24 added and home/away swaps fixed (Dec 22): dog 5+ 55, 33-22, +1.25, return +14.7% (+-13); fav 5+ 30, 11-19, +0.94,
  -30.2%; dog 4-5 177, 90-86, +0.63, -2.7%. Same conclusion. (These exclude neutral sites, so the swap bug hardly touched them.)
  - DraftKings trigger, best NY line, no NY schools: dog 5+ 38, 23-15, +1.68 (+-0.39), return +15.6% (+-15; 2025 6-7
    +0.35, 2026 17-8 +2.38); fav 5+ 25, 9-16, +1.08, -31.5%; either side 5+ 63, 32-31, +1.45, -3.2%; dog 4-5 126, 67-57,
    +0.69, +3.0% (+-8); fav 4-5 81, 42-39, +0.43, -1.1%.
  - Unique games 2020-26 across DK snapshots / ESPN openers / tracker openers: dog 5+ 109, 68-36, +1.75 (fair 56.0%; 25-11
    of it is the 2020-21 COVID season); fav 5+ 76, 38-37, +1.42 (fair 54.9%); dog 4-5 239, 129-106, +0.92 (fair 53.2%).
    ESPN openers 2014-17: dog 5+ 21, 10-11, +0.68; fav 5+ 25, 10-14, +1.39.
  - v2, same games: dog 5+ 153, 99-50, +1.89; but at DK 2025-26 27-27 (+1.60).
  - Conference tournaments: 0-6 rule plays per source, too few to say anything.
  - Read: keep dog 5+; favorites have line value but have not won anywhere but the tracker, so keep tracking them; 4-5 pt dogs
    are about break-even. DECIDED (Kyle, Dec 22): no separate conference rule; dog 5+ stays.
- Switched favorites in the history (found Dec 23): at neutral sites ESPN's history has the two teams swapped for the whole game in 2012-13 to
  2018-19 (~350 games), and the tracker does in 2020-21 and 2021-22 (~85). A 'line' on the wrong side makes a fake 10-25 pt edge that wins
  (61-8 in 2013-19). `cbb.build.espn_lines` now blanks the 633 games where the two sources differ by 3+ pts (listed in
  data/processed/line_conflicts.csv; drop them from tracker tests too) and 172 neutral games through 2018-19 the tracker can't confirm.
  What changed: TRAIN gaps (2012-19) were flattered: v1 0.042 -> 0.120, v2 0.005 -> 0.083 (now in line with test: 0.177, 0.129, unchanged).
  Every past pick on train still ranks the same (3P luck 0.5 best, rim luck worst, mid-range 0.25 best, harder D pull worse). Rule plays vs
  tracker openers 2021-26: v1 167, 102-59 -> 136, 75-55, +0.85; v2 221, 150-67 -> 190, 123-63, +1.16. ESPN openers 2024-26 unchanged (62,
  36-26). Star fade barely moved (27%+: 246-173 vs close, 125-69 vs open). VOID: any 'rule plays vs ESPN openers 2014-17' record (e.g. 176-75).
  Not rerun: 'Other models as a filter' (tracker openers), so treat its 83-42 as too high. Conference numbers exclude neutral sites: fine.
- Kinds of underdogs (Dec 23; Kyle: do bottom-100 teams with one big scorer cover more as dogs?; scripts/team_types_fit.py -> _eval.py, _plays.py;
  our own v1 rank each day, top scorer = 25%+ of the team's points in games he played, 4+ games in): NO.
  - All dogs vs the close 2013-26: bottom 100 with a big scorer 1967-1910 (50.7%), bottom 100 without 7724-7499 (50.7%).
  - Our plays go the other way: rule plays on such dogs 4-19 (live 2-9, five of them Maryland Eastern Shore; book lines 2023-26 2-10) vs 117-84 for
    all other rule plays; at 4+ 17-33. Not his absence (he played in 20 of 23) and the line still moved our way (+1.24). Holds for cuts 23-27% and
    bottom 75-125, but NOT in 2013-23 vs openers: 3+ 38-30, 5+ 7-5. WATCH ONLY: no change to the rule or stakes.
  - 12 other traits (two scorers, best player's rating, standout vs teammates, short bench, threes, pace, rank, the favorite's versions), top vs bottom
    fifth, both halves: only pace repeats (slow dogs 50.7% / 51.2% vs fast 49.0% / 49.7% vs the close, t 2.0 / 2.6): too small to bet, and not in our
    plays (live slow 8-15, book lines 25-19).
- Which plays are best (Dec 23; Kyle: use the data fully; scripts/play_quality_rows.py -> play_quality_eval.py). Every moment the model liked a dog by 2+
  at DraftKings, 2023-24 to 2025-26 book lines + this season's 30-min log (to Dec 16, v2 replay), target = line value, scores fitted without the
  season they are judged on. LIVE as information since Dec 23 (Kyle's yes): see the last bullet. The rule and stakes are unchanged.
  - HINDSIGHT TRAP: backtest ratings use all games before the game's DATE, so a line seen the night before is judged with that night's results.
    First pass looked twice as good (5+: +1.13 -> +1.51). Use game-day lines only, or ratings as of the snapshot. It touches the Dec 22 three-season
    rule test too: game-day lines only (12:30 am slot in) it is 75-68, about +0.8, so still thin.
  - score = -0.557 + 0.158 x edge + 0.154 x (v2 edge - v1 edge) + 0.304 x ln(1 + hours to tip) + 0.152 x known absences (dog's view, pts; 0 if unknown).
    All four hold up on game-day lines (t 4.5 / 5.7 / 11.8 / 4.5); v2 - v1 also predicts results (+0.82 pts per pt, t 3.4) and holds live with no
    leak (t 6.7). Movement, spread size, site, conference, games played, rank: nothing steady. DraftKings off the other books predicts line value but not
    results (return goes negative): left out, same as the outlier test.
  - Same number of plays as the rule (228): line value +1.10 -> +1.27 (95% of the change -0.02 to +0.37), 124-103 -> 125-103. At v1 4+ size (615): +0.71 ->
    +0.93 (+0.12 to +0.32), 315-296 -> 332-278 (win-rate change -1.0 to +6.9). At 4+ size line value is better in 3 seasons, equal in 1; at 5+ size better in 2 (2025-26, this one), slightly worse in 2.
  - 4-5 pt plays (first moment at 4+, still under 5; 446, 231-212, +0.53): score 0.9+ 114, 68-46, +1.05 (seasons 9-8, 24-9, 13-13, 22-16) vs the rest 332,
    163-166, +0.35. So about a quarter of them look like rule plays: e.g. 4.5 off with v2 equal needs ~11+ h to tip, with v2 a point higher ~6 h.
    The 0.9 cut was read off this table, so it needs a live test.
  - Rule plays by score: 1.2+ 45, 26-19, +2.11; 0.9-1.2 87, 45-41, +1.02; 0.6-0.9 61, 31-30, +0.95; under 0.6 35, 22-13, +0.24. Orders line value, not
    wins: don't skip low ones. By time to tip: 12+ h +1.61, 4-12 h +0.80, under 4 h +0.37.
  - LIVE: `cbb.predict.score` (weights above; v2x from the last pass's predictions_v2 file, v2 minus v1 on equal data; absences = players 'expected',
    matches the study's adj_b). Score on play and near alerts, plays.md, plays.csv, dashboard cards ("Play score") and Table; "TOP 4-5" tag; one silent
    push per top-group game (4-5 off, score 0.9+, not already a rule play, no NY school), skipped if the near alert already said so. grades.md section
    `paper.score_report` from SCORE_START 2026-12-24: top group vs other 4-5s, rule plays by score. Expect ~13 top-group games a week at the Nov-Dec
    pace, over half of the 4-5s, not a quarter: live sees lines the night before, and early counts for a lot. Decide after ~50-100 graded.
- Book lag (Dec 26; scripts/book_lag.py; live every-book lines Dec 16-26, a pull every ~30 min; 718 DraftKings moves in 271 games, nearly all 1 pt).
  When a DK move shows up, some other NY book still has the old number (or better) 75% of the time; 69% 30 min later, 64% at 1 h, 60% at 2 h. Share of
  books level with DK before the move that still show the old number then / 1 h / 4 h later: BetRivers 73/60/48%, Bally 73/62/50, FanDuel 62/49/43,
  BetMGM 32/30/32, theScore 39/33/32, Fanatics 39/20/16, Caesars 12/16/17 (moves with or before DK). BetOnline leads everyone (closes only 6% of its gap
  to the others per pull). Taking the stale number blindly: 131-109, line value +1.06 (+-0.29), price 0.2 pts worse, return +2.6%: not a bet by itself
  (and the three-season outlier test lost 2%). Use: if a play's number is gone at DK, look at BetRivers / Bally first, then FanDuel. Nothing to build:
  alerts and cards already show the best NY line.
- Ratings audit (Dec 26; Kyle: audit offense, defense, tempo; scripts/ratings_audit_fit.py, ratings_audit.py, ratings_v3.py). The math and inputs are right:
  possessions agree between the two teams' counts (best FTA weight 0.486 vs our 0.475), offense and defense deserve their weights, adding vs multiplying
  them makes no steady difference. What v2's misses still show, same sign in 2012-19 and 2020-26:
  - Reaction speed depends on the roster: miss vs (rating change since preseason) x (returning minutes, per sd) -0.080 (t -6) / -0.130 (t -9). Average
    returning minutes fell from 57% (2012-19) to 45% (2024), 38%, 27% (2026), so preseason ratings deserve less trust every year.
  - Whole leagues are mis-rated together (conference mates' non-league misses predict a team's: 0.40 / 0.38, t 7 / 6).
  - The two teams' scoring misses in a game are correlated (0.24 / 0.21), so the margin deserves more weight than each side's points.
  - Small, not used: home court 3.3 pts is ~0.1-0.3 high in recent seasons; the slower team sets the pace a bit more; mismatches run a touch faster.
  - Fixes, all OFF by default (v1, v2 bit-identical): Params.lam_ret (prior strength x exp(lam_ret x z of returning minutes), needs Prior.ret), lam_conf
    (conference O / D shifts, needs Prior.conf = backtest.conferences), rho_game (margin weight), hca_learn. Picked on train: lam_ret 0.25, lam_conf 80,
    rho_game 0.2 on v2's spread settings = "v3" (flat optimum; data/backtests/v3.csv.gz).
  - v3 vs v2, tested once on 2020-26: miss vs results -0.021 pts/game (+-0.009), better in 7 of 7 seasons, but most of it is 2020-21 (-0.089) and 2021-22
    (-0.053: teams back from a skipped season). Normal seasons (2020, 2023-26) -0.005 (+-0.010); gap to close 0.109 -> 0.108. For scale, v2 vs v1 in the
    same seasons: -0.047 (+-0.012). Game-day book lines, dogs 5+: v1 75-68 +0.82, v2 90-90 +0.84, v3 73-64 +0.98; ESPN openers v3 42-39 +1.16. No real
    change in the plays.
  - READ: ratings are near their ceiling; who actually plays is worth ~10x more (see Player values). No shadow for v3 (too small to see live): use these
    fixes in whatever replaces v1, and in next season's preseason setup, where trusting rebuilt rosters less matters most.
- Should vs did (Dec 29; Kyle, from Haslametrics' team page: who is playing well vs just shooting well?; scripts/should_vs_did.py, _eval.py, _bets.py).
  The ratings already are 'did minus should'; what's new is splitting it. Each game's miss vs v2's pregame number = threes / twos / free throws made above
  the shooter's own rate before that game (own minus opponents'), and the rest (turnovers, boards, shot mix, fouls drawn).
  - Next game's miss per 1 pt/game of season-to-date surplus, 2012-19 / 2020-26: v1 threes -0.19 / -0.21 (t -12 / -11), FT -0.16 / -0.22, twos +0.14 / +0.15,
    rest +0.11 / +0.13 (t 7-9). So v1 overrates teams that won with threes and FTs and underrates teams that won any other way. v2 fixes the threes (+0.05 /
    +0.04), not FT (-0.17 / -0.23) or slow reaction (twos, rest: see Ratings audit). For whatever replaces v1.
  - THE CLOSE OVERRATES HOT SHOOTING TOO: threes -0.09 / -0.09 (t -4.4 / -4.9), FT -0.14 / -0.16 (t -2.4 / -2.9). Own hot threes and opponents' FT misses are
    mispriced; opponents' cold threes barely are.
  - LUCK FADE (scripts/luck_fade.py = strictly pregame version, luck_fade_books.py): luck = season-to-date average of threes + FT surplus, own minus
    opponents', pts per 69 poss, 3+ games; bet against the luckier team when the gap is 4+. Vs the close: 2012-19 3434-3185 (51.9%), 2020-26 4949-4348
    (53.2%); gap 6+ 51.9 / 53.7%, at or above 50% in all 14 seasons (above 52.4% in 9). Gaps under 2: 50%. Best NY line at 11 am on game day, no NY schools, 2023-24 to
    2025-26: 2107-1692 (55.5%), return +5.9% (+-1.5 clustered by team or day), line value +0.46, every season up; gaps under 4 -1.2%. Same for home / away,
    dog / favorite, each month. v2 4+ or 2-4 on the OTHER side: loses (-11% / -8%, n ~250).
  - This season (nothing here was picked on it; through Dec 28): DraftKings' first game-day line, gap 4+ 377-341 (52.5%, +0.34), but gaps under 2 went
    201-166 the same way, so it proves nothing yet. 2023-26 were also its best years: expect ~53-54% at best NY lines, +1 to +3%, not +5.9%.
    ~1,280 bets a season (~9 a day). NOT a bet and not in the rule: forward test live, next bullet.
  - NARROWED (Dec 29; Kyle: 9 a day, filter it down; scripts/luck_filter_rows.py -> _train.py -> _test.py -> _loso.py -> _2027.py, absences_season.py).
    Pick = gap 4+ AND at least one plain sign: v2 3+ off the line on the unlucky side; known absences cost the lucky team 0.5+ more; the lucky team's OWN
    threes 6+ pts a game better. Vs the close 2013-19 973-758 (56.2%), 2020-26 1526-1234 (55.3%), above 50% in 14 of 14 seasons (above 52.4% in 12); no sign 50.3 /
    52.3%; the same signs with a luck gap under 2: 51.4 / 51.2%, so the luck gap matters. Best NY line 11 am 2023-26 690-520 (57.0%), +8.8% (+-2.7), by season +8.6
    / +1.0 / +16.5; no sign +4.5%. This season, DK's first line after 9 am: 136-109 (55.5%), +0.41; vs the close 124-114. ~5 a day now, ~2-3 in league play (~400 a season).
    By sign (2013-19 / 2020-26 / NY / this season): v2 57.6 / 54.6 / 57.6 / 57.8%; absences 54.9 / 55.9 / 55.8 / 53.5; own threes 56.2 / 55.0 / 56.3 / 56.4.
    Every spread size holds, 20+ dogs too. CAVEAT: the three signs were kept because they held in both halves, so these are partly picked on the test: expect ~54%.
  - What did NOT work: stacking. Win rates of 33 filter pairs on 2013-19 vs 2020-26 correlate -0.01; two or more signs are no better than one. One fitted number (nine
    inputs, fitted without the season judged) looked good at 1+ (1802-1431, 55.7%; NY +8.1%) and then went 92-90 this season. Don't add filters from the history.
  - LIVE since Dec 29 (`cbb.model.luck`, `cbb.predict.luck`, `paper.luck_report`, LUCK_START): table and today's list in grades.md. Live luck matches the study exactly
    (2026) apart from teams new to D-I. Since Jan 1 (Kyle's yes) Kyle can bet them, 1 unit: see 'Betting the hot-shooting picks' below. What is logged and graded hasn't
    changed; judge it after ~150-200 graded picks.
  - Our plays (dogs 4+, game-day lines, 3 seasons): dog unluckier by 2+ 54-37, others 179-182; line value the same. The play score's v2 term already carries most
    of it (v2x +0.075, luck -0.023, neither clear with both in).
- Moneylines (Dec 13): no improvement on spreads. Win prob = Phi(pred_margin / 11.51), sigma fit
  2020-23. Same rule-type plays (5+ dog, 4+ games) as moneylines vs spreads, close-implied return:
  2024-26 ESPN BET/DK openers +4.3% vs +4.6% (n=48); live DraftKings at the flag +1.8% vs +3.6%
  (n=44). Small dogs (+0.5 to +4.5) are worse on the moneyline (live +0.6% vs +4.9%; 2024-26
  +1.4% vs +2.8%); big dogs similar in expectation with far more variance. Moneyline-only picks by
  probability edge (3-10%+ over no-vig opener, any price band): close-implied about -4% to +2%,
  i.e. the vig; only 10%+ on +400 or longer was positive (+24%, n=21: noise-sized).
- Team-specific home court (Dec 13): not worth it. Per-team deviations from the league value,
  ridge-estimated on the 5 prior seasons (sd 0.9-1.7 pts depending on shrinkage), carry into the
  next season at only ~0.2-0.45x; the close prices ~half of that. Applied out of sample (k fit
  2020-23, tested 2024-26): MAE 9.049 -> 9.047, gap to close +0.165 -> +0.163, rule plays vs ESPN
  openers +1.52 -> +1.49 line value. Keep the single home-court value.
- Schedule spots (Dec 13; schedules 2014-26, D-I vs D-I; script logic: rest = days since last
  game, back-to-back = 1 day, travel = away team's home-state centroid to venue state):
  - Back-to-backs are under-priced. Result minus close, per one-sided back-to-back: -1.3/+1.4 pts
    (t~3.5-4, n=62k); the model misses ~2.5-2.8 (it has no rest term); the close moves ~1.06.
  - As a bet (exactly one team played the day before, take the rested team): 730-653 vs close
    (52.8%), 2014-26. Almost all of it is conference tournaments (97% neutral, Jan-Mar 'conference'
    rows): 570-493 (53.6%), ~83/season; vs openers 55.4% (n=789) with the line moving +0.67 toward
    the rested team. Nov-Dec tournaments: 50.5% (n=310). By season 44-64%: noisy, marginal.
  - Travel under-priced ~0.4 pts per 1,000 miles (t~4); altitude +0.5 (t~1.8): small.
  - Candidates for after the forward test: a rest/back-to-back term in the model (matters most in
    March), and a conference-tournament rest angle tracked live in March 2027.
- FIVE SEASONS OF BOOK LINES (Jan 1, 2027; replaces the three-season numbers below where they differ). 2021-22 and 2022-23 bought (878 looks, 8,780 credits).
  scripts/rule_five_seasons.py (its plan was committed before the new lines were read), other_bets_five_seasons.py, looks_vs_live.py.
  - Data: 22 US books, 96% / 99.5% of D-I games (DraftKings 85% / 94%); the books' last look sits 0.22 pts from the ESPN close. DraftKings' first line came later then:
    median 9 h before tip in 2021-22, 19 h in 2022-23, 21-23 h since.
  - No hindsight: `evaluate.backtest --lag N` = the number N days before the game, from games before THAT day, as live. Night-before looks use lag 1. Made no real difference.
  - TWO FAKE PLAYS, both counted as wins: an in-game line (Iowa State - Kentucky, March 22, 2026; the API's tip time was hours late) and a first DraftKings line with the
    wrong team favored (Montana State, Jan 13, 2023). analysis_oddsapi_hist.py now uses the earlier of the API's and ESPN's tip (44 games had looks in between) and drops
    mirrored quotes on lines of 5+ (4 quotes). The three seasons become 73-65, +0.77, +1.2% (were 74-65, +0.89, +1.8%).
  - THE RULE at 11 am / 5 pm / 9 pm ET, best NY line, no NY schools: 221 plays, 112-106 (51.4%), line value +0.63 (t 8.4), return -1.7% (+-6.4). Needs about +0.67 (52.4%) to pay
    the vig; the close says 52.2%. New seasons 82 plays, 39-41, +0.39 (t 3.9), -6.6%. Line value by season +0.28 / +0.60 / +0.37 / +0.73 / +0.96. At DraftKings' own line 110-110, +0.45.
  - Cuts after the fact: gap 5-6 65-67, +0.55; 6-7 32-26, +0.86; 7-8 8-4, +0.48; 8+ 7-9, +0.59; first look at 6+ 50-45, +0.72: no size is clearly better. Favorites 5+ 82-61, +0.60 (new
    seasons 40-19, +0.33): same line value as underdogs, so 'underdogs only' rests on this season alone; either side 194-167, +0.62, +2.5% (+-5). v2's rule plays 136-126, +0.75.
    Waiting one look costs 0.16.
  - Live vs three looks, this season's own log: 97 plays, +1.52 vs 62 plays, +1.29; same plays +1.47 vs +1.29; the 35 that only the live log sees +1.60. So add ~0.2 for live alerts.
  - Play score: the top group of 4-5s is NOT confirmed: new seasons 10-13, +0.16 vs 46-49, +0.32 for the rest (five seasons 67-47, +0.63 vs 178-177, +0.42).
  - 'Our dog has been unluckier by 2+' (54-37 on Dec 29): new seasons 15-20. Noise: don't filter the rule by luck.
  - HOT-SHOOTING PICKS (luck gap 4+ and a sign) at the best NY line, 11 am on game day: new seasons 441-353 (55.5%), +6.2%; five seasons 1130-870 (56.5%), +7.9% (+-2.3, by day); by season
    +6.3 / +6.0 / +8.5 / +1.4 / +16.9%. DraftKings alone 1022-833, +5.1%; FanDuel +5.4%; BetMGM +4.3%. Gap 4+ without a sign 2290-1904 (54.6%), +4.3%; gap under 2 -1.7%; random sides 50.0%.
    Each sign holds in the new seasons (56.4 / 57.3 / 55.1%). A price test, not new proof that they win (these seasons were in the study, and the signs were kept with them in view):
    expect ~54%. Live 5-9 after three days.
  - BETTING THE HOT-SHOOTING PICKS (Jan 1): a section at the top of the dashboard's Today page (`hot_picks` in dashboard/app.py, purple cards: best NY now, the morning number,
    why, result) and ONE ntfy push a day (`cbb.predict.luck.notify`, default priority, first full pass after 9 am ET with a pick; remembered in luck_alerted.csv, never in
    plays_alerted.csv, so remind.py doesn't nag). 'I bet this' fills the note 'hot shooting', which gives these bets their own line in the Bets tab's 'By type'.
    Good to half a point worse than the morning's best NY number (SLACK, in luck.py and app.py): the same five-season picks at -110 and 0.5 / 1 / 2 points worse win 54.6 / 52.4 / 49.1%
    (+4.1 / 0.0 / -6.2%). Our models leaning the other way is no reason to skip: v1 5+ against 22-19, 3-5 against 89-54. Two signs 107-73, one 1022-794: not used.
    Worst losing stretch in each season 9-18 units; 19 months up, 6 down. Jan-Feb: about 7 on a Saturday, 1-4 on other days.
    First live morning Jan 2: 10 picks, sent 9:17 am ET, every number checked against the books. The absence sign is the box-score guess (who missed the last games), so it can look at odds with the
    league report printed under it (Clemson - NC State that day); cards now say 'recent absences hurt it more', not 'is missing more players'.
  - Star fade, 27%+ stars, first look: new seasons 48-36, +8.9%; five seasons 102-66 (60.7%), +15.6% (+-7.0). 18-27% stars -0.4%.
  - READ: the rule finds lines that move, by about the size of the vig: break-even, perhaps +1% with fast alerts and the best book. Don't raise stakes on it. The hot-shooting picks have
    the better record at real prices; their live test decides.
- THE GAP ACROSS ZERO (Jan 2, 2027). DraftKings, FanDuel, BetMGM, BetRivers, Bally and theScore post (next to) nothing between -1.5 and +1.5 (Caesars, Fanatics, BetOnline and MyBookie do),
  so a near pick'em flips between the two: 3 points on paper, but only wins and losses by 1 lie in between (6.2% of games with a close within 1.5 in 2013-19, 5.8% in 2020-26, against 3.6%
  for an ordinary point), so it is worth about 1.6. `dk.even_scale` (ZERO_GAP 1.5) now measures moves in the jump warning (23 of this season's 465 flags of 4+ had carried a false 'check news
  first', the last one Chicago State +1.5 on Jan 2) and line value in paper.py. Forward test +0.65 -> +0.57, in-sample +1.75 -> +1.59, five seasons +0.63 -> +0.55 (DraftKings' own line
  +0.45 -> +0.38, new seasons +0.39 -> +0.30). Older line-value figures in this file are on the raw scale, about 0.1 too high. THE RULE STILL USES RAW POINTS (fixed for the test): a +1.5 dog that
  is 5.0-5.7 off is really under 5 (five seasons 2-7, this season 3-2). Whatever replaces the rule should measure the edge on even_scale.
- Multi-book history (Dec 16, corrected Dec 22; Odds API snapshots 4x/day for 2024-25 + 2025-26, 3x/day for 2023-24; script scripts/analysis_oddsapi_hist.py). Coarse timing: flags only at 11/17/21/00:30 ET and
  the "close" = median of books at the last pregame snapshot, so line value here understates live.
  - CORRECTED Dec 22 (2023-24 added; 17,204 of 17,374 events matched). BUG until then: The Odds API swaps home/away between
    snapshots for some neutral-site events (45), and the script used one orientation per event, so ~18 of the rule's "plays" were
    lines that never existed (many graded as wins). The Dec 16 figures (156 plays, 90-65, +10.2%) are void. Live is not affected:
    `odds_api.match` runs on team names every pull (checked: 338 December games; 2 disagreements, both ESPN mid-swap, which
    dk.orient handles). ESPN/tracker openers had the same thing: 12 of 74 ESPN rule plays; compare_versions.py now drops them.
  - The rule, all slots, NY schools included, best NY line: 169 plays, 94-73, +0.77 vs our last-snapshot close, return +7.3%; by
    season 2023-24 15-14 +0.22, 2024-25 23-24 +0.41, 2025-26 56-35 +1.14.
  - On equal terms (scripts/rule_three_seasons.py: 11 am / 5 pm / 9 pm ET each season, no NY schools, best NY line, vs the ESPN
    close): 140 plays, 74-65 (53.2%), line value +0.89 (+-0.16), return +1.8% (+-8); close-implied 53.0% vs 52.3% needed.
    2023-24 (never looked at before) 14-14, +0.38 (+-0.18); 2024-25 22-21, +0.71; 2025-26 38-30, +1.21.
    By edge 5-6: 84, 43-40, +0.65 (about break-even); 6-8: 49, 28-21, +0.99; 8+: 7, 3-4 (too few to support 2u).
    Home dog 31, 13-18, +1.12; road 86, 49-37, +0.60; neutral 23, 12-10, +1.65. +16 or more 51, 30-21, +0.87; smaller 89, 44-44,
    +0.90. <6 h to tip 52, 31-21, +0.97; earlier 88, 43-44, +0.84. None of these splits is solid.
    Dogs at 4-5: 355, 188-165, +0.53, return +1.6% (close-implied 51.9%: just under break-even). Favorites 5+: 87, 44-43, +0.93.
    v2: rule 177, 92-84, +1.00, return 0.0%; dogs 4-5 377, 208-169, +0.72, +5.3%.
  - READ: the rule's edge is real in line value but thin: expect ~53%, not the 60%+ of this season's in-sample run. Snapshots 4-8 h
    apart catch plays late (value left after 3/6 h: +1.3/+1.1 vs +1.8 at once), so live bets made at the alert should do somewhat
    better than this. Compare the forward test with about +1, not +1.8.
  - Triggering on the best NY line instead of DK: 263 plays; the 95 extra went 49-46 (-3.2%), line value +2.34 (stale lone quotes).
    Kept as is: DK triggers; near-play alert at 1u when another NY book has it; no alerts off a lone book when DK is far away.
  - Other tests on the three seasons (Dec 22; scripts/book_lines_tests.py; NY schools out, line value vs the ESPN close):
    - One NY book off the others' median, no model: 1.5+ pts better 1,384 games, 726-651, about -2% return (better numbers come
      with worse prices). The other books then move 0.5 pt TOWARD the odd one: it's often first, not asleep. No bet, no alert.
    - Near plays (DK 4.5-5, another NY book 5+): 52, 25-27, +0.97 (+-0.17), close-implied 53.3% vs 52.9% needed: break-even. Kept.
    - Star fade (star missed last game) at the first best-NY line: 27%+ stars 86, 55-30, +0.81, return +23% (+-10); by season 29-16,
      18-11, 8-3. 22-27% 182-176, 18-22% 249-213: nothing. NOT an independent test: these games are part of the 2014-26 study that
      picked the 27% cut (the rest of it: ~193-143 vs the close). The line hardly moves, so it needs the CLOSE to be wrong. ~12-45 a
      season. Stays on watch in grades.md (live from Dec 23); worth betting only if live results agree.
  - Who posts first: BetOnline first (or tied) in 84% of games, ~22 h before tip; FanDuel 64%,
    DraftKings 51%, BetRivers/Bally 18% (~15 h). First lines' distance from the close: BetOnline 0.92,
    FanDuel/DK 0.88, Caesars/BetRivers/Bally ~0.70 (later = closer). BetOnline as an early warning:
    only 10% of DK rule plays had a BetOnline 5+ flag at an earlier snapshot: not worth an alert.
- Caveats: backtest roster membership comes from that season's box scores (worth <= ~1 pt);
  model-refit timing vs when openers post (<= ~1 pt); the roster design and the 4-point
  threshold were chosen with test seasons visible. The tracker's opening-line book and time
  are unknown. Validate on our own timestamped DraftKings snapshots before staking money.
