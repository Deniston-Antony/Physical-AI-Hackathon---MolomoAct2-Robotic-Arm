#!/usr/bin/env bash
# v7 front + real v3 + stand-in FLUX, then 2 real MolmoSpaces episodes in lab wording (RISERS_LAB_WORDING=1) with the
# size rule off: only the descriptor rule can send them to v3. Run: systemd-run --user --unit=risers-v7check
#   -p MemoryMax=20G --collect bash router_v7/test/real_v3_check.sh
set -uo pipefail
P=/home/antonlucy/Desktop/Deniston_projects/Competitions/Physical_AI_Competition
T=$P/router_v7/test
OUT=$HOME/evals/v7_real_check_1129
export PATH=$HOME/.local/bin:$PATH MLSPACES_ASSETS_DIR=$HOME/molmospaces/assets MLSPACES_CACHE_DIR=$HOME/molmospaces/cache
cd "$HOME/v6_v3src/v3/positronic"
ROUTER_SIZE_RULE=0 "$P/positronic/.venv/bin/python" "$T/run_front_real.py" > "$T/real_front.log" 2>&1 &
fp=$!
trap 'kill $fp 2>/dev/null; sleep 3; pkill -f "$T/fake_server.py"; pkill -f "molmobot.server droid_half_overlap"; wait' EXIT
for _ in $(seq 120); do grep -q "v3 ready after" "$T/real_front.log" 2>/dev/null && grep -q "flux ready after" "$T/real_front.log" && break; sleep 5; done
sleep 20
eps=$(python3 -I -c "import json,sys; e=json.load(open(sys.argv[1])); print(json.dumps([x['path'] for x in e[:2]]))" "$P/eval_local/v6_lab40.json")
cd "$HOME/lab_positronic" && RISERS_LAB_WORDING=1 uv run --locked positronic eval run --eval=.sim.molmo.benchmarks \
  "--eval.episode_paths=$eps" --policy=.remote --policy.address.host=localhost --policy.address.port=8000 \
  --output_dir="$OUT" > "$OUT.runner.log" 2>&1
echo "runner exit $?" >> "$T/real_front.log"
