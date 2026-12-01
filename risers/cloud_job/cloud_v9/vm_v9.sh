#!/usr/bin/env bash
# Option B check of router v9 (v3 + pi0.5) on one L40S VM. The image runs on a Docker network with no route out
# (--internal: no egress, no outside name lookup), as on the platform. Steps: pull, offline checks, start, wait for
# both models, then 6 MolmoSpaces episodes in lab wording (RISERS_LAB_WORDING=1): 1 alone (it fills the asset
# cache), then 5 in 2 streams at once. Lab-worded pick and open/close tasks go to pi0.5, put-on tasks to v3.
# Log: ~/cloud_v9/vm.log. It writes ~/cloud_v9/ALL_DONE at the end, also on an error.
set -uo pipefail
D=$HOME/cloud_v9
export TZ=Europe/Berlin PATH=$HOME/.local/bin:$PATH UV_PYTHON_PREFERENCE=only-managed
export MLSPACES_ASSETS_DIR=$HOME/molmospaces/assets MLSPACES_CACHE_DIR=$HOME/molmospaces/cache
IMAGE=docker.io/denistonantony/policy-router@sha256:6a5937d04e43a899544dea282a0330913e27c15ae5eab0b9cc253a0b5061cc50
say() { echo "$(date '+%F %T') $*" >> "$D/vm.log"; }
finish() { docker logs v9 > "$D/v9.log" 2>&1; touch "$D/ALL_DONE"; }
trap finish EXIT
(while :; do echo "$(date +%T) $(nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader) | $(free -g | awk '/Mem/ {print $3" GB RAM used"}')" >> "$D/gpu.log"; sleep 5; done) &

say "client sync and image pull start"
(cd "$HOME/positronic" && uv sync --locked > "$D/uv_sync.log" 2>&1; echo "uv sync code $?" >> "$D/uv_sync.log") &
sync_pid=$!
t0=$(date +%s)
docker pull -q "$IMAGE" > "$D/pull.log" 2>&1 || { say "STOP: pull failed: $(tail -2 "$D/pull.log")"; exit 1; }
say "pull done in $(( $(date +%s) - t0 )) s"
docker network create --internal risers-off > /dev/null
docker run --rm --network risers-off --entrypoint /usr/local/bin/python3.12 "$IMAGE" -c '
import socket, urllib.request
try:
    urllib.request.urlopen("https://huggingface.co", timeout=8); print("internet: ONLINE (bad)")
except Exception as e: print("internet: offline", type(e).__name__)
try: print("own hostname:", socket.gethostbyname(socket.gethostname()))
except Exception as e: print("own hostname: FAILS", e)
try: print("outside name:", socket.gethostbyname("huggingface.co"), "(bad)")
except Exception as e: print("outside name: no answer", type(e).__name__)
' > "$D/offline.txt" 2>&1
say "offline checks: $(tr '\n' ';' < "$D/offline.txt")"
t1=$(date +%s)
docker run -d --name v9 --gpus all --cpus=14 --network risers-off "$IMAGE" > /dev/null || { say "STOP: docker run failed"; exit 1; }
IP=$(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' v9)
for _ in $(seq 360); do
  docker logs v9 2>&1 | grep -q '\[router\] open:' && break
  [ "$(docker inspect -f '{{.State.Running}}' v9)" = true ] || { say "STOP: the container stopped"; exit 1; }
  sleep 5
done
say "router after $(( $(date +%s) - t1 )) s: $(docker logs v9 2>&1 | grep -E '\[router\] (v3|flux) (ready|exited|not ready|did not)|\[router\] open:' | tr '\n' ' ')"
docker logs v9 2>&1 | grep -q 'open: v3 ready, FLUX ready' || { say "STOP: not both models ready"; exit 1; }
wait "$sync_pid"; say "client: $(tail -1 "$D/uv_sync.log")"
mkdir -p "$HOME/evals"
run() {
  local name=$1 idx=$2
  (cd "$HOME/positronic" && RISERS_LAB_WORDING=1 timeout 1800 uv run --locked positronic eval run --eval=.sim.molmo.benchmarks \
    "--eval.episode_paths=$(python3 -I -c 'import json, sys; e = json.load(open(sys.argv[1])); print(json.dumps([e[int(i)]["path"] for i in sys.argv[2].split(",")]))' "$D/v6_lab40.json" "$idx")" \
    --policy=.remote "--policy.address.host=$IP" --policy.address.port=8000 --output_dir="$HOME/evals/v9_$name") \
    > "$HOME/evals/v9_$name.runner.log" 2>&1
  say "stream $name (episodes $idx) ended with code $?"
}
run warm 0
run A 6,10 &
a=$!
run B 1,7,11 &
wait $a $!  # not a bare wait: the GPU log loop never ends
say "episodes: $(ls "$HOME"/evals/v9_*/*/*/static.json 2>/dev/null | wc -l); successes: $(grep -l '"eval.success": true' "$HOME"/evals/v9_*/*/*/static.json 2>/dev/null | wc -l)"
say "routes: $(docker logs v9 2>&1 | grep '\[router\] route ' | sed -E 's/.*route (\S+) \(([^;]+);.*\): (.*)/\1 \3/' | tr '\n' ';')"
say "GPU peak: $(awk '{print $2}' "$D/gpu.log" | sort -n | tail -1) MiB"
