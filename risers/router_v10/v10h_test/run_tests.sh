#!/usr/bin/env bash
# Local test of router v10h's prefetch with stand-in models (no GPU, nothing paid). Each case starts the real
# router front with fake backends, runs one client session, and stops the router.
# Usage: run_tests.sh <router dir> <out dir>
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
ROUTER=$(cd "$1" && pwd)
OUT=$2
mkdir -p "$OUT"
PY=$HOME/.local/share/uv/tools/positronic/bin/python

case_run() {  # name, router env (space separated), client args...
  local name=$1 envs=$2
  shift 2
  env $envs FAKE_CWD="$OUT" "$PY" -I "$HERE/run_front.py" "$ROUTER/front.py" "$HERE/fake_policy.py" > "$OUT/$name.router.log" 2>&1 &
  local pid=$!
  for _ in $(seq 60); do grep -q '\[router\] open:' "$OUT/$name.router.log" && break; sleep 0.5; done
  "$PY" -I "$HERE/fake_client.py" --out "$OUT/$name.json" "$@" > "$OUT/$name.client.txt" 2>&1
  echo "$name: $(tail -1 "$OUT/$name.client.txt")"
  grep -h '\[router\] route\|\[router\] prefetch\|Traceback\|Error' "$OUT/$name.router.log" | cut -c1-330 | sed 's/^/    /'
  kill $pid 2>/dev/null
  wait $pid 2>/dev/null
  sleep 1
}

case_run robot_prefetch "" --seconds 20 --task 'Move the toy to the right' --dq 2e-3 --j4 -1.65
case_run robot_v10g ROUTER_PREFETCH=0 --seconds 20 --task 'Move the toy to the right' --dq 2e-3 --j4 -1.65
case_run robot_slow_flux "FAKE_FLUX_DELAY=0.95 FAKE_FLUX_JITTER=0.1" --seconds 15 --task 'Put the marker in the bag' --dq 1e-3 --j4 -1.6
case_run robot_pick_wording "" --seconds 10 --task 'Pick up the marker and put it in the bag' --dq 2e-3 --j4 -1.65
case_run robolab_std_sim "" --seconds 10 --task 'Put the orange block on top of the green block' --dq 0 --j4 -2.51
case_run molmo_lab_sim "" --seconds 10 --task 'Put the marker in the glass' --dq 1.6e-5 --j4 -1.65
case_run robot_abrupt_close "" --seconds 6 --task 'Move the bag to the left' --dq 2e-3 --j4 -1.65 --abrupt
