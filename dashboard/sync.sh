# read-only sync of the cbb-model repo: shallow fetch, never push. "gc" arg = prune old objects.
cd /root/cbb-data || exit 1
git fetch -q --depth 1 origin HEAD && git reset -q --hard FETCH_HEAD
if [ "$1" = gc ]; then git reflog expire --expire=now --all; git gc -q --prune=now; fi
date -u +%FT%TZ > /root/cbb-dash/last_sync.txt
