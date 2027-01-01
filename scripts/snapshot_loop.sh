#!/usr/bin/env bash
# Take an odds snapshot and refresh predictions every INTERVAL_MIN minutes for
# LOOP_MINUTES, committing each one. Run by .github/workflows/snapshot-loop.yml,
# which starts a fresh copy of this loop when it ends.
#
# Env (all optional):
#   LOOP_MINUTES   how long to keep looping (default 330)
#   INTERVAL_MIN   minutes between full passes (default 30)
#   QUICK_MIN      minutes between passes from QUICK_FROM:00 to QUICK_TO:00 New York time (default 10,
#                  16 and 22). The passes in between are quick ones (CBB_QUICK=1: lines, model edges,
#                  plays and alerts only, see cbb.predict.daily); the rest keeps its 30 minutes.
#   SNAP_CMD       snapshot command (default: python -m cbb.fetch.espn_live)
#   PRED_CMD       prediction command (default: python -m cbb.predict.daily)
#   BRANCH         branch to push to (default: main)
#   LOOP_SECONDS / INTERVAL_SEC / QUICK_SEC override the minute settings (used in tests)
set -u

LOOP_MINUTES=${LOOP_MINUTES:-330}
INTERVAL_MIN=${INTERVAL_MIN:-30}
SNAP_CMD=${SNAP_CMD:-python -m cbb.fetch.espn_live}
PRED_CMD=${PRED_CMD:-python -m cbb.predict.daily}
BRANCH=${BRANCH:-main}

LOOP_SECONDS=${LOOP_SECONDS:-$(( LOOP_MINUTES * 60 ))}
INTERVAL_SEC=${INTERVAL_SEC:-$(( INTERVAL_MIN * 60 ))}
QUICK_SEC=${QUICK_SEC:-$(( ${QUICK_MIN:-10} * 60 ))}
QUICK_FROM=${QUICK_FROM:-16}
QUICK_TO=${QUICK_TO:-22}
end=$(( $(date +%s) + LOOP_SECONDS ))
ok=0
fail=0
full_due=0

busy() {   # is it evening in New York?
  local h
  h=$(TZ=America/New_York date +%H)
  [ "$((10#$h))" -ge "$QUICK_FROM" ] && [ "$((10#$h))" -lt "$QUICK_TO" ]
}

sync() {
  # Bring in anyone else's commits; on any conflict, take the remote state.
  if ! git pull -q --rebase origin "$BRANCH"; then
    git rebase --abort 2>/dev/null
    git fetch -q origin "$BRANCH" && git reset -q --hard "origin/$BRANCH"
  fi
}

while [ "$(date +%s)" -lt "$end" ]; do
  started=$(date +%s)
  # A full pass when one is due (30 s of slack for a quick pass that started a touch early).
  if [ "$started" -ge $(( full_due - 30 )) ]; then
    export CBB_QUICK=0; kind=full; full_due=$(( started + INTERVAL_SEC ))
  else
    export CBB_QUICK=1; kind=quick
  fi
  sync
  if bash -c "$SNAP_CMD"; then
    if bash -c "$PRED_CMD" 2> pred_err.txt; then pred="ok"; else
      pred="FAILED: $(tail -1 pred_err.txt | cut -c1-200)"; echo "prediction step $pred"; fi
    # Heartbeat: proves the loop is alive and surfaces failures in the repo itself.
    printf 'last_run_utc: %s\nsnapshot: ok\nprediction: %s\nloop_snapshots_ok: %s\nloop_failures: %s\npass: %s\n' \
      "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$pred" "$((ok + 1))" "$fail" "$kind" > data/live/loop_status.txt
    git add data/live
    if ! git diff --cached --quiet; then
      git commit -q -m "Odds snapshot $(date -u +%Y-%m-%dT%H:%MZ)"
      pushed=0
      for i in 1 2 3 4 5; do
        if git pull -q --rebase origin "$BRANCH" && git push -q origin "HEAD:$BRANCH"; then
          pushed=1; break
        fi
        git rebase --abort 2>/dev/null
        sleep $(( RANDOM % 15 + 5 ))
      done
      if [ "$pushed" != 1 ]; then
        echo "push failed after retries; dropping this snapshot"
        git fetch -q origin "$BRANCH" && git reset -q --hard "origin/$BRANCH"
      fi
    fi
    ok=$((ok + 1))
  else
    fail=$((fail + 1))
    echo "snapshot failed ($fail so far)"
  fi
  echo "$(date -u +%H:%MZ) snapshots ok: $ok, failed: $fail"

  next=$full_due
  if busy && [ $(( started + QUICK_SEC )) -lt "$next" ]; then next=$(( started + QUICK_SEC )); fi
  [ "$next" -ge "$end" ] && break
  now=$(date +%s)
  [ "$next" -gt "$now" ] && sleep $(( next - now ))
done

echo "ok=$ok" >> "${GITHUB_OUTPUT:-/dev/null}"
echo "loop finished: $ok snapshots ok, $fail failed"
