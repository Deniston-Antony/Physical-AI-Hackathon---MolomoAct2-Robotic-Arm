#!/usr/bin/env bash
# Waits for a board submission to end, then saves its status, the 4 part results and the 4 policy logs in results/.
# Usage: watch_result.sh <submission id>   (checks every 5 min, gives up after 4 h)
export PATH=$HOME/.local/bin:$PATH
id=$1; cd "$(dirname "$0")/results" || exit 1
for i in $(seq 48); do
  timeout 120 positronic eval status --id="$id" --json > "$id.status.json" 2>/dev/null
  s=$(python3 -I -c 'import json,sys; print(json.load(open(sys.argv[1])).get("status"))' "$id.status.json" 2>/dev/null)
  echo "$(date '+%F %T %Z') $id: $s"
  case "$s" in pending|queued|running|starting|in_progress|None|'') sleep 300 ;; *) break ;; esac
done
python3 -I - "$id" <<'PY'
import json, sys, urllib.request
id = sys.argv[1]
d = json.load(open(f'{id}.status.json'))
print('status', d.get('status'), '| outcome', d.get('outcome'))
for e in d.get('evals', []):
    for key, suffix in (('result', 'json'), ('policy_log', 'policy.log')):
        url = (e.get('artifacts') or {}).get(key)
        if url:
            try:
                open(f"{id}.{e['eval']}.{suffix}", 'wb').write(urllib.request.urlopen(url, timeout=120).read())
            except Exception as err:
                print('could not fetch', e['eval'], key, type(err).__name__)
    print(e['eval'], e.get('status'), (e.get('scores') or {}).get('primary'), e.get('episodes'))
PY
