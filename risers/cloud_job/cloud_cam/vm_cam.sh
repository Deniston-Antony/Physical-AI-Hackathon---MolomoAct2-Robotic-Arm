#!/usr/bin/env bash
# Camera test of pi0.5 on RoboLab (1 Dec), one cloud VM. Router image v9.1 with router_camtest's pi05_server.py
# mounted (CameraSwap; PI05_CAMERA picks the outside camera pi0.5 gets), on a Docker network with no route out.
# Variant A: image.exterior (RoboLab's over-shoulder LEFT camera, as on the board). Variant B: image.exterior_2 (RIGHT).
# 19 RoboLab standard tasks (s1-s3.json), 2 trials each, 3 eval processes at a time, client ~/positronic
# (lab_positronic 0.4.5). A runs first, then B. Log: ~/cloud_cam/vm.log. Writes ~/cloud_cam/ALL_DONE at the end.
set -uo pipefail
D=$HOME/cloud_cam
export TZ=Europe/Berlin PATH=$HOME/.local/bin:$PATH UV_PYTHON_PREFERENCE=only-managed DEBIAN_FRONTEND=noninteractive
IMAGE=docker.io/denistonantony/policy-router@sha256:f6d1e37f78681d898d83a0a4246de8faa47146157f38e06573dac80fabd5ab34
say() { echo "$(date '+%F %T') $*" >> "$D/vm.log"; }
finish() { docker logs cam > "$D/cam_last.log" 2>&1; touch "$D/ALL_DONE"; }
stop() { say "STOP: $*"; exit 1; }
trap finish EXIT
episodes() { find "$HOME"/evals/"$1"_* -name static.json 2>/dev/null | wc -l; }

say "SETUP: system libraries for Isaac Sim"
{ sudo apt-get update -q && sudo -E apt-get install -y -q git-lfs build-essential libatomic1 libegl1 libfontconfig1 \
    libgl1 libglib2.0-0t64 libglu1-mesa libsm6 libvulkan1 libx11-6 libxcursor1 libxext6 libxi6 libxinerama1 \
    libxrandr2 libxt6 vulkan-tools; } >> "$D/setup.log" 2>&1 || stop "apt install failed (setup.log)"
ver=$(nvidia-smi --query-gpu=driver_version --format=csv,noheader | head -1)
comp=$(dpkg-query -W -f='${Package}\n' 2>/dev/null | grep -E "^libnvidia-compute-${ver%%.*}(-server)?$" | head -1)
[ -n "$comp" ] || stop "driver $ver has no libnvidia-compute package"
gl=${comp/compute/gl}; glv=$(dpkg-query -W -f='${Version}' "$comp")
sudo -E apt-get install -y -q "$gl=$glv" >> "$D/setup.log" 2>&1 || stop "install of $gl=$glv failed (setup.log)"
say "SETUP: driver $ver, $gl; Vulkan: $(vulkaninfo --summary 2>&1 | grep -m1 deviceName | tr -s ' ')"
(while :; do echo "$(date +%T) $(nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader) | $(free -g | awk '/Mem/ {print $3" GB RAM used"}')" >> "$D/gpu.log"; sleep 15; done) &
gpu_watch=$!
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

start_router() {  # $1 = camera
  docker rm -f cam > /dev/null 2>&1
  local t1; t1=$(date +%s)
  docker run -d --name cam --gpus all --cpus=14 --network risers-off -e PI05_CAMERA="$1" \
    -v "$D/pi05_server.py:/router/pi05_server.py:ro" "$IMAGE" > /dev/null || stop "docker run failed"
  for _ in $(seq 240); do
    docker logs cam 2>&1 | grep -q '\[router\] open:' && break
    [ "$(docker inspect -f '{{.State.Running}}' cam)" = true ] || stop "the container stopped"
    sleep 5
  done
  docker logs cam 2>&1 | grep -q 'open: v3 ready, FLUX ready' || { docker logs --tail 40 cam >> "$D/vm.log" 2>&1; stop "not both models ready"; }
  say "router ($1) ready after $(( $(date +%s) - t1 )) s; $(docker logs cam 2>&1 | grep -m1 'CAMTEST pi0.5 outside camera')"
  IP=$(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' cam)
}

stream() {  # $1 = run name, $2 = task list; a task with no episode gets one more try
  local run=$1 set=$2 part rem
  for part in 1 2; do
    rem=$(python3 -I - "$set" "$run" <<'PY'
import glob, json, os, sys
done = {json.load(open(f)).get('eval.task') for f in glob.glob(os.path.expanduser(f'~/evals/{sys.argv[2]}_p*/**/static.json'), recursive=True)}
print(json.dumps([t for t in json.load(open(sys.argv[1])) if t not in done]))
PY
)
    [ "$rem" = "[]" ] && break
    say "[$run] part $part: $rem"
    (cd "$HOME/positronic" && timeout 2400 uv run --locked positronic eval run --eval=.sim.robolab.benchmark "--eval.task=$rem" \
      --eval.trial_count=2 --policy=.remote "--policy.address.host=$IP" --policy.address.port=8000 \
      --output_dir="$HOME/evals/${run}_p$part") > "$HOME/evals/${run}_p$part.runner.log" 2>&1
    say "[$run] part $part ended with code $?; episodes so far $(episodes "$run")"
  done
}

variant() {  # $1 = name, $2 = camera
  start_router "$2"
  local pids=() k
  for k in 1 2 3; do
    stream "$1_s$k" "$D/s$k.json" &
    pids+=($!)
    [ "$k" = 3 ] || sleep 90
  done
  wait "${pids[@]}"
  docker logs cam > "$D/router_$1.log" 2>&1
  say "VARIANT $1 ($2) DONE: $(find "$HOME"/evals/"$1"_* -name static.json | wc -l) episodes, $(grep -l '"eval.success": true' $(find "$HOME"/evals/"$1"_* -name static.json) 2>/dev/null | wc -l) successes; $(grep 'CAMTEST camera' "$D/router_$1.log" | tail -1 | sed 's/.*CAMTEST/CAMTEST/')"
  say "routes $1: $(grep -c 'route FLUX (RoboLab' "$D/router_$1.log") to pi0.5, $(grep -c 'route v3' "$D/router_$1.log") to v3"
}

mkdir -p "$HOME/evals"
variant A image.exterior
variant B image.exterior_2
kill "$gpu_watch" 2>/dev/null
say "ALL DONE; GPU peak $(awk '{print $2}' "$D/gpu.log" | sort -n | tail -1) MiB"
