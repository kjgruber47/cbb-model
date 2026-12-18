# CBB dashboard

Read-only web view of this repo's `data/live/` files, plus Kyle's bet log. Flask + gunicorn, runs on
Kyle's own server (not in GitHub Actions). Moved here Dec 18, 2026 so code changes go through the repo.

- `app.py`: the pages (Today / Tomorrow / Ratings / Grades / Bets). Reads only `CBB_REPO/data/live/*`.
- `bets.py`: the bet log (SQLite at `CBB_BETS`, never in this repo), auto-grading from `results.csv`
  and the odds feed, CSV export, nightly backup (`python bets.py backup`).
- `sync.sh`: the server's shallow, read-only pull of this repo (never pushes).
- `cbb-ui.service.reference`: the systemd unit, for reference.

Settings, from the environment (no values here):
- `CBB_REPO`: path of the synced copy of this repo (default `/root/cbb-data`).
- `CBB_BETS`: path of the bets database (default `/root/cbb-dash/bets.db`).
- `CBB_ORIGINS`: comma-separated origins allowed to save/delete bets (default localhost only); the
  server sets its public address here.

Deploying: the server tests each new version of this folder before switching to it, and keeps the
old one if the test fails (set up by Kyle's server chat). Bets, backups, venv and secrets never go in
this folder.
