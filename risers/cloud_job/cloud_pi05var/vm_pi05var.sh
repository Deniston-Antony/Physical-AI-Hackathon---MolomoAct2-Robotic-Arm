#!/usr/bin/env bash
# pi0.5 adjustment test (user 2026-12-05: free local work, then ONE cloud check, at most $15 for all changes).
# Image v10h (submitted 2649c2c7) with router_v10i's pi05_server.py mounted; ROUTER_HOME=pi05 sends RoboLab to pi0.5.
# FLUX is switched off (ROUTER_FLUX_PRESET=none): 8-bit FLUX hangs at start on the L40S (SM89), and no task here uses it.
# Configs: A stock (v10h), B PI05_KEEP=8 (replan more often), C PI05_SPEED=1.5 (play hesitating chunks faster).
# 12 RoboLab tasks (s1-s3.json, 3 streams), 1 trial per round; rounds A,B,C,A,B,C,... so a stop at the time limit
# leaves the configs equal. Log ~/cloud_pi05var/vm.log; ~/cloud_pi05var/ALL_DONE at the end.
set -uo pipefail
D=$HOME/cloud_pi05var
export TZ=Europe/Berlin PATH=$HOME/.local/bin:$PATH UV_PYTHON_PREFERENCE=only-managed DEBIAN_FRONTEND=noninteractive
IMAGE=docker.io/denistonantony/policy-router@sha256:d3cfbd3678ad8cb1f6274f94027570efb8e84d6cfe5053234572e729c5de108a
ROUNDS=${ROUNDS:-3}
say() { echo "$(date '+%F %T') $*" >> "$D/vm.log"; }
finish() { docker logs pv > "$D/pv_last.log" 2>&1; touch "$D/ALL_DONE"; }
stop() { say "STOP: $*"; exit 1; }
trap finish EXIT

say "SETUP: system libraries for Isaac Sim"
{ sudo apt-get update -q && sudo -E apt-get install -y -q git-lfs build-essential libatomic1 libegl1 libfontconfig1 \
    libgl1 libglib2.0-0t64 libglu1-mesa libsm6 libvulkan1 libx11-6 libxcursor1 libxext6 libxi6 libxinerama1 \
    libxrandr2 libxt6 vulkan-tools; } >> "$D/setup.log" 2>&1 || stop "apt install failed (setup.log)"
ver=$(nvidia-smi --query-gpu=driver_version --format=csv,noheader | head -1)
comp=$(dpkg-query -W -f='${Package}\n' 2>/dev/null | grep -E "^libnvidia-compute-${ver%%.*}(-server)?$" | head -1)
[ -n "$comp" ] || stop "driver $ver has no libnvidia-compute package"
gl=${comp/compute/gl}; glv=$(dpkg-query -W -f='${Version}' "$comp")
sudo -E apt-get install -y -q "$gl=$glv" >> "$D/setup.log" 2>&1 || stop "install of $gl=$glv failed (setup.log)"
(while :; do echo "$(date +%T) $(nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader) | $(free -g | awk '/Mem/ {print $3" GB RAM used"}')" >> "$D/gpu.log"; sleep 15; done) &
say "SETUP: image pull; client and RoboLab/Isaac Sim environments"
t0=$(date +%s)
docker pull -q "$IMAGE" > "$D/pull.log" 2>&1 &
pull=$!
(cd "$HOME/positronic" && uv sync --locked) >> "$D/setup.log" 2>&1 || stop "client uv sync failed (setup.log)"
(cd "$HOME/positronic" && uv run --locked python - <<'PY'
import subprocess
from positronic.simulator.robolab import launcher
src = launcher._ensure_robolab_src()
subprocess.run(['uv', 'sync', '--project', str(src), '--python', launcher._ROBOLAB_PYTHON,
                '--extra', launcher._ROBOLAB_ISAAC_EXTRA], check=True)
PY
) >> "$D/setup.log" 2>&1 || stop "the RoboLab environment failed (setup.log)"
wait "$pull" || stop "pull failed (pull.log)"
say "SETUP: done in $(( $(date +%s) - t0 )) s; disk $(df -h --output=used,avail / | tail -1 | tr -s ' ')"
docker network create --internal risers-off > /dev/null 2>&1

start_router() {  # $1 = config name, $2.. = env settings
  local name=$1; shift
  docker rm -f pv > /dev/null 2>&1
  local t1 envs=() e; t1=$(date +%s)
  for e in "$@"; do envs+=(-e "$e"); done
  docker run -d --name pv --gpus all --cpus=14 --network risers-off -e ROUTER_HOME=pi05 -e ROUTER_FLUX_PRESET=none "${envs[@]}" \
    -v "$D/pi05_server.py:/router/pi05_server.py:ro" "$IMAGE" > /dev/null || stop "docker run failed"
  for _ in $(seq 240); do
    docker logs pv 2>&1 | grep -q '\[router\] open:' && break
    [ "$(docker inspect -f '{{.State.Running}}' pv)" = true ] || stop "the container stopped"
    sleep 5
  done
  docker logs pv 2>&1 | grep -q 'open: v3 ready, pi05 ready' || { docker logs --tail 40 pv >> "$D/vm.log" 2>&1; stop "pi0.5 not ready"; }
  say "router $name ready after $(( $(date +%s) - t1 )) s: $(docker logs pv 2>&1 | grep -m1 'PI05V10I' | sed 's/.*PI05V10I/PI05V10I/')"
  IP=$(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' pv)
}

stream() {  # $1 = run dir name, $2 = task list
  (cd "$HOME/positronic" && timeout 3000 uv run --locked positronic eval run --eval=.sim.robolab.benchmark \
    "--eval.task=$(cat "$2")" --eval.trial_count=1 --policy=.remote "--policy.address.host=$IP" \
    --policy.address.port=8000 --output_dir="$HOME/evals/$1") > "$HOME/evals/$1.runner.log" 2>&1
  say "[$1] ended with code $?"
}

run() {  # $1 = config, $2 = round
  local pids=() k
  for k in 1 2 3; do stream "$1_r$2_s$k" "$D/s$k.json" & pids+=($!); [ "$k" = 3 ] || sleep 60; done
  wait "${pids[@]}"
  docker logs pv > "$D/router_$1_r$2.log" 2>&1
  say "ROUND $2 $1 DONE: $(find "$HOME"/evals/"$1"_r"$2"_* -name static.json | wc -l) episodes, $(grep -l '"eval.success": true' $(find "$HOME"/evals/"$1"_r"$2"_* -name static.json) /dev/null 2>/dev/null | wc -l) successes; routes $(grep -c 'route pi05' "$D/router_$1_r$2.log") pi05"
}

mkdir -p "$HOME/evals"
for r in $(seq "$ROUNDS"); do
  start_router A PI05_KEEP=12 PI05_SPEED=1; run A "$r"
  start_router B PI05_KEEP=8 PI05_SPEED=1; run B "$r"
  start_router C PI05_KEEP=12 PI05_SPEED=1.5; run C "$r"
done
say "ALL DONE; GPU peak $(awk '{print $2}' "$D/gpu.log" | sort -n | tail -1) MiB"
