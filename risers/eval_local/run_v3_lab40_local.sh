#!/usr/bin/env bash
# v3 alone, with the exact server flags and code it has inside router v6, on the 40 MolmoSpaces episodes of the
# cloud tests in lab-style wording (RISERS_LAB_WORDING=1, client tree ~/lab_positronic). Comparable with the cloud
# test of 29 Nov: arm A (v6, v3 by image size) 28/40, arm B (FLUX) 22/40.
# v3 code: ~/v6_v3src/v3/positronic (extracted from the v6 image); weights ~/molmobot_src/MolmoBot-Img-DROID.
# Run it with systemd-run (own cgroup, RAM cap), never from the VS Code shell:
#   systemd-run --user --unit=risers-v3lab -p MemoryMax=20G --collect bash eval_local/run_v3_lab40_local.sh
# Output: ~/evals/v3_lab40_local_1129 (on the SSD) and progress.log beside it.
set -uo pipefail
name=v3_lab40_local_1129
P=/home/antonlucy/Desktop/Deniston_projects/Competitions/Physical_AI_Competition
OUT=$HOME/evals/$name
LOG=$HOME/evals/$name.progress.log
SET=$P/eval_local/v6_lab40.json
PORT=8000
export PATH=$HOME/.local/bin:$PATH MLSPACES_ASSETS_DIR=$HOME/molmospaces/assets MLSPACES_CACHE_DIR=$HOME/molmospaces/cache
say() { echo "$(date '+%F %T') $*" >> "$LOG"; }
mkdir -p "$OUT"

cd "$HOME/v6_v3src/v3/positronic"
PYTHONPATH=$HOME/molmobot_src/repo/MolmoBot PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True HF_HUB_OFFLINE=1 \
  "$HOME/molmobot_src/venv/bin/python" -m positronic.vendors.molmobot.server droid_half_overlap \
  --model.checkpoint_dir="$HOME/molmobot_src/MolmoBot-Img-DROID" --model.camera=left \
  --pipeline.horizon_sec=0.7667 --model.num_flow_steps=3 --model.still_calls=3 \
  --model.reword_tasks=True --model.split_tasks=True --model.miss_deeper_m=0.02 --model.close_push_after=6 \
  --websocket.served_address.port=$PORT > "$HOME/evals/$name.server.log" 2>&1 &
server=$!
trap 'kill $server 2>/dev/null; wait $server 2>/dev/null' EXIT
say "v3 server starting (pid $server)"
for _ in $(seq 120); do
  curl -sf -m 5 -X POST http://localhost:$PORT/api/v1/keepalive > /dev/null && break
  kill -0 $server 2>/dev/null || { say "STOP: the v3 server exited; see $name.server.log"; exit 1; }
  sleep 5
done
curl -sf -m 5 -X POST http://localhost:$PORT/api/v1/keepalive > /dev/null || { say "STOP: v3 server not ready after 10 min"; exit 1; }
say "v3 server ready; GPU $(nvidia-smi --query-gpu=memory.used --format=csv,noheader)"

remaining() {
  python3 -I - "$SET" "$OUT" "$OUT.skip.txt" <<'PY'
import glob, json, os, sys
eps = json.load(open(sys.argv[1]))
keys = ('molmo.suite', 'molmo.scene_dataset', 'molmo.task_config', 'molmo.benchmark', 'molmo.episode_index')
done = set()
for f in glob.glob(sys.argv[2] + '_p*/*/*/static.json'):
    s = json.load(open(f)); done.add('/'.join(str(s[k]) for k in keys))
skip = set(open(sys.argv[3]).read().split()) if os.path.exists(sys.argv[3]) else set()
print(json.dumps([e['path'] for e in eps if e['path'] not in done and e['path'] not in skip]))
PY
}
declare -A tries=()
part=0
while :; do
  rem=$(remaining); n=$(python3 -I -c 'import json, sys; print(len(json.loads(sys.argv[1])))' "$rem")
  [ "$n" = 0 ] && break
  first=$(python3 -I -c 'import json, sys; print(json.loads(sys.argv[1])[0])' "$rem")
  tries[$first]=$(( ${tries[$first]:-0} + 1 ))
  if [ "${tries[$first]}" -gt 3 ]; then echo "$first" >> "$OUT.skip.txt"; say "SKIP $first"; continue; fi
  part=$((part + 1))
  (cd "$HOME/lab_positronic" && RISERS_LAB_WORDING=1 uv run --locked positronic eval run --eval=.sim.molmo.benchmarks \
    "--eval.episode_paths=$rem" --policy=.remote --policy.address.host=localhost --policy.address.port=$PORT \
    --output_dir="${OUT}_p$part") > "${OUT}_p$part.runner.log" 2>&1
  say "part $part ended (code $?); $n episodes were left"
done
done_n=$(ls "${OUT}"_p*/*/*/static.json 2>/dev/null | wc -l)
ok=$(grep -l '"eval.success": true' "${OUT}"_p*/*/*/static.json 2>/dev/null | wc -l)
say "DONE: $ok successes of $done_n episodes (cloud 29 Nov: v6/v3 28/40, FLUX 22/40)"
