# CBB dashboard

Read-only web view of this repo's `data/live/` files, plus Kyle's bet log. Flask + gunicorn, runs on
Kyle's own server (not in GitHub Actions). Moved here Dec 18, 2026 so code changes go through the repo.

- `app.py`: the pages (Today / Tomorrow / Ratings / Grades / Bets). Reads only `CBB_REPO/data/live/*`.
  The Today page starts with the hot-shooting picks (`data/live/luck_log.csv`, made by `cbb.predict.luck`): not rule plays,
  purple, good to half a point worse than the morning's best NY number (`SLACK`, same as in `cbb/predict/luck.py`).
- `bets.py`: the bet log (SQLite at `CBB_BETS`, never in this repo), auto-grading from `results.csv`
  and the odds feed, CSV export, nightly backup (`python bets.py backup`). "By type" splits rule plays, hot-shooting
  bets (a note containing "hot shooting", filled in by the card's button) and the rest.
- `cbb-ui.service.reference`: the systemd unit, for reference.
- `remind.py`: one reminder push for a play alerted 4+ h ago that is still a play and not in the bet
  log (quiet 11 pm - 8 am ET; waits until 8 am). Run by the server's cron every 10 min; stdlib only;
  needs `CBB_NTFY_TOPIC` (same channel as the play alerts), optional `CBB_DASH_URL`, `CBB_REMIND_STATE`.
  `python remind.py --dry-run` shows what it would send.

Settings, from the environment (no values here):
- `CBB_REPO`: path of the synced copy of this repo (default `/root/cbb-data`).
- `CBB_BETS`: path of the bets database (default `/root/cbb-dash/bets.db`).
- `CBB_ORIGINS`: comma-separated origins allowed to save/delete bets (default localhost only); the
  server sets its public address here.

Pages: /cbb (today's cards), /cbb/tomorrow, /cbb/table (spreadsheet view, sortable), /cbb/ratings,
/cbb/leagues (all leagues), /cbb/league/<name> (standings and projected finish), /cbb/grades, /cbb/bets, /cbb/team/<ESPN team id> (team sheet; /cbb/team?q=name finds one), /cbb/game/<ESPN game id> (matchup). Add `?season=2026` (the year a season ends, 2014 on)
to a team sheet, /cbb/ratings or /cbb/league/<name> for a past season (`data/external/team_history/`). Team sheets and the Table's
'Last 3 vs model' read `data/live/teams/` (made by `cbb.predict.teams`) and `data/live/ratings/`. Cards and table take filters: `emin`, `emax` (|spread edge|), `dogs=1` (model's
side is DraftKings' underdog), `sort`, `dir`.

Deploying (live from Dec 18): every 10 minutes the server pulls this repo; if `app.py` or `bets.py`
changed it test-loads the new version as a limited user (`cbb`) against a throwaway copy of the bets
DB, checks the pages return 200, then switches and restarts, rolling back if the live check fails. A
version that fails is skipped until a newer commit. `requirements.txt` changes are NOT installed
automatically: tell Kyle if a package is added. Deploy log on the server: /srv/cbb/deploy.log. Bets,
backups, venv and secrets never go in this folder.
