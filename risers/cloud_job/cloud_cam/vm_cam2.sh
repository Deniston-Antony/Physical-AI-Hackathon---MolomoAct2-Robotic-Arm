#!/usr/bin/env bash
# Reduced camera test (1 Dec, 22:40): the full test ran at about 1/12 of real time (three Isaac Sims and two models on
# one L40S), so vm_cam.sh was stopped. The router of variant A (container cam) keeps running. 8 tasks (g1-g3.json: the 7
# that FLUX solves and pi0.5 never did, and bowl stacking), 1 trial each, with A (image.exterior, the left camera),
# then B (image.exterior_2, the right one). Writes ~/cloud_cam/ALL_DONE at the end.
set -uo pipefail
D=$HOME/cloud_cam
export TZ=Europe/Berlin PATH=$HOME/.local/bin:$PATH UV_PYTHON_PREFERENCE=only-managed
IMAGE=docker.io/denistonantony/policy-router@sha256:f6d1e37f78681d898d83a0a4246de8faa47146157f38e06573dac80fabd5ab34
say() { echo "$(date '+%F %T') $*" >> "$D/vm.log"; }
finish() { docker logs cam > "$D/cam_last.log" 2>&1; touch "$D/ALL_DONE"; }
stop() { say "STOP: $*"; exit 1; }
trap finish EXIT
episodes() { find "$HOME"/evals/"$1"_* -name static.json 2>/dev/null | wc -l; }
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
      --eval.trial_count=1 --policy=.remote "--policy.address.host=$IP" --policy.address.port=8000 \
      --output_dir="$HOME/evals/${run}_p$part") > "$HOME/evals/${run}_p$part.runner.log" 2>&1
    say "[$run] part $part ended with code $?; episodes so far $(episodes "$run")"
  done
}

variant() {  # $1 = name, $2 = camera, $3 = 1 to keep the running router
  [ "${3:-0}" = 1 ] || start_router "$2"
  local pids=() k
  for k in 1 2 3; do
    stream "$1_s$k" "$D/g$k.json" &
    pids+=($!)
    [ "$k" = 3 ] || sleep 30
  done
  wait "${pids[@]}"
  docker logs cam > "$D/router_$1.log" 2>&1
  say "VARIANT $1 ($2) DONE: $(find "$HOME"/evals/"$1"_* -name static.json | wc -l) episodes, $(grep -l '"eval.success": true' $(find "$HOME"/evals/"$1"_* -name static.json) 2>/dev/null | wc -l) successes; $(grep 'CAMTEST camera' "$D/router_$1.log" | tail -1 | sed 's/.*CAMTEST/CAMTEST/')"
  say "routes $1: $(grep -c 'route FLUX (RoboLab' "$D/router_$1.log") to pi0.5, $(grep -c 'route v3' "$D/router_$1.log") to v3"
}

(while :; do echo "$(date +%T) $(nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader) | $(free -g | awk '/Mem/ {print $3" GB RAM used"}')" >> "$D/gpu.log"; sleep 15; done) &
gpu_watch=$!
IP=$(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' cam)
say "REDUCED TEST: router A kept at $IP; $(docker logs cam 2>&1 | grep -m1 'CAMTEST pi0.5 outside camera' | sed 's/.*CAMTEST/CAMTEST/')"
variant A2 image.exterior 1
variant B image.exterior_2
kill "$gpu_watch" 2>/dev/null
say "ALL DONE; GPU peak $(awk '{print $2}' "$D/gpu.log" | sort -n | tail -1) MiB"
