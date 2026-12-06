#!/usr/bin/env bash
# Offline check of router v10 (v3 + pi0.5 + FLUX, int8 weights) on one L40S VM (user's go-ahead 2026-12-03: "go ahead
# with building the three-model image"). The image runs on a Docker network with no route out (--internal), as on the
# platform. Runs on an H100 (8-bit FLUX hangs in Triton autotuning on SM89 GPUs such as the L40S; Isaac Sim needs RT
# cores, so no RoboLab here; user's choice 2026-12-03). Steps: pull, offline checks, start, wait for all three models,
# GPU memory per model, then 11 MolmoSpaces sessions: 1 alone (fills the asset cache), then 3 streams at once: A and B
# as the platform sends them (v3 skills -> v3, open/close -> pi0.5) and R, whose client names the RoboLab rig
# ('remote.robolab.droid'), so the router sends its episodes to FLUX: all three models serve at the same time.
# Log: ~/cloud_v10/vm.log. It writes ~/cloud_v10/ALL_DONE at the end, also on an error.
set -uo pipefail
D=$HOME/cloud_v10
export TZ=Europe/Berlin PATH=$HOME/.local/bin:$PATH UV_PYTHON_PREFERENCE=only-managed DEBIAN_FRONTEND=noninteractive
export MLSPACES_ASSETS_DIR=$HOME/molmospaces/assets MLSPACES_CACHE_DIR=$HOME/molmospaces/cache
IMAGE=$(cat "$D/image")
say() { echo "$(date '+%F %T') $*" >> "$D/vm.log"; }
finish() { docker logs v10 > "$D/v10.log" 2>&1; docker top v10 -eo pid,rss,args > "$D/v10_top.txt" 2>&1; touch "$D/ALL_DONE"; }
trap finish EXIT
stop() { say "STOP: $*"; exit 1; }
(while :; do echo "$(date +%T) $(nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader) | $(free -g | awk '/Mem/ {print $3" GB RAM used"}') | $(docker stats --no-stream --format '{{.MemUsage}}' v10 2>/dev/null)" >> "$D/gpu.log"
       nvidia-smi --query-compute-apps=pid,used_memory --format=csv,noheader | sed "s/^/$(date +%T) /" >> "$D/apps.log"; sleep 5; done) &

say "image pull, client sync and RoboLab setup start"
t0=$(date +%s)
docker pull -q "$IMAGE" > "$D/pull.log" 2>&1 &
pull=$!
(cd "$HOME/positronic" && UV_PYTHON=3.13 uv sync --locked) >> "$D/setup.log" 2>&1 || stop "uv sync failed (setup.log)"
# Stream R: the same client with the RoboLab descriptor, from a copy of the package put first on the path.
mkdir -p "$HOME/positronic_rl" && cp -r "$HOME/positronic/positronic" "$HOME/positronic_rl/"
sed -i "s/descriptor='remote.molmo_spaces.droid'/descriptor='remote.robolab.droid'/" "$HOME/positronic_rl/positronic/cfg/eval/sim/molmo.py"
grep -c "remote.robolab.droid" "$HOME/positronic_rl/positronic/cfg/eval/sim/molmo.py" >> "$D/setup.log"
say "client setup done in $(( $(date +%s) - t0 )) s"
wait "$pull" || stop "pull failed: $(tail -2 "$D/pull.log")"
say "pull done after $(( $(date +%s) - t0 )) s; disk $(df -h --output=used,avail / | tail -1 | tr -s ' ')"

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
docker run -d --name v10 --gpus all --cpus=14 --network risers-off "$IMAGE" > /dev/null || stop "docker run failed"
IP=$(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' v10)
for _ in $(seq 240); do
  docker logs v10 2>&1 | grep -q '\[router\] open:' && break
  [ "$(docker inspect -f '{{.State.Running}}' v10)" = true ] || stop "the container stopped: $(docker logs --tail 20 v10 2>&1 | tr '\n' '|')"
  sleep 5
done
docker logs v10 > "$D/v10_start.log" 2>&1
say "router after $(( $(date +%s) - t1 )) s: $(grep -E '\[router\] (v3|pi05|flux) (ready|exited|not ready|did not)|\[router\] open:|risers' "$D/v10_start.log" | cut -c1-200 | tr '\n' ' ')"
say "GPU after load: $(nvidia-smi --query-gpu=memory.used --format=csv,noheader); per process: $(nvidia-smi --query-compute-apps=pid,used_memory --format=csv,noheader | tr '\n' ';'); container: $(docker top v10 -eo pid,args | awk 'NR>1 {print $1, $2, $3, $4}' | tr '\n' ';' | cut -c1-600)"
grep -q 'open: v3 ready, pi05 ready, flux ready' "$D/v10_start.log" || stop "not all three models ready"

mkdir -p "$HOME/evals"
ms() {
  local name=$1 idx=$2 pp=${3:-}
  (cd "$HOME/positronic" && PYTHONPATH=$pp timeout 2400 uv run --locked positronic eval run --eval=.sim.molmo.benchmarks \
    "--eval.episode_paths=$(python3 -I -c 'import json, sys; e = json.load(open(sys.argv[1])); print(json.dumps([e[int(i)]["path"] for i in sys.argv[2].split(",")]))' "$D/v6_lab40.json" "$idx")" \
    --policy=.remote "--policy.address.host=$IP" --policy.address.port=8000 --output_dir="$HOME/evals/v10_ms_$name") \
    > "$HOME/evals/v10_ms_$name.runner.log" 2>&1
  say "MolmoSpaces $name (episodes $idx) ended with code $?"
}
ms warm 0
pids=()
ms A 6,10,17 & pids+=($!)
ms B 1,7,11,13 & pids+=($!)
ms R 2,20,15 "$HOME/positronic_rl" & pids+=($!)
wait "${pids[@]}"  # not a bare wait: the GPU log loop never ends
say "episodes: $(ls "$HOME"/evals/v10_*/*/*/static.json "$HOME"/evals/v10_*/**/static.json 2>/dev/null | sort -u | wc -l); successes: $(grep -rl '"eval.success": true' "$HOME"/evals/v10_* --include=static.json 2>/dev/null | wc -l)"
say "routes: $(docker logs v10 2>&1 | grep '\[router\] route ' | sed -E 's/.*route (\S+) \(([^;]+);.*\): (.*)/\1 \3/' | tr '\n' ';')"
say "GPU peak per process (MiB): $(awk '{p[$2]=($3+0>p[$2]?$3+0:p[$2])} END {for (k in p) printf "%s %d; ", k, p[k]}' "$D/apps.log")"
say "GPU peak (whole card, sims too): $(awk '{print $2}' "$D/gpu.log" | sort -n | tail -1) MiB"
