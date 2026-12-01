#!/usr/bin/env bash
# The pushed image router v2 (policy-router:v2, a14b12cf), as the platform runs it: no mounted files, no extra settings.
#   A  the 40 MolmoSpaces test episodes of s1-s4.json, 4 streams (v3 with close push; 27/40 in the mounted test).
#   B  1 RoboLab task x 5 clones: the switch to FLUX without the speed-up (BBQ sauce 4/5 in the mounted test).
# Log: ~/cloud_flux/vm.log (Central European Time). It writes ~/cloud_flux/ALL_DONE at the end, also on an error.
set -uo pipefail
D=$HOME/cloud_flux
export TZ=Europe/Berlin PATH=$HOME/.local/bin:$PATH UV_PYTHON_PREFERENCE=only-managed DEBIAN_FRONTEND=noninteractive
export MLSPACES_ASSETS_DIR=$HOME/molmospaces/assets MLSPACES_CACHE_DIR=$HOME/molmospaces/cache
CACHE=$HOME/molmospaces/cache/objects/objaverse/20260131
ASSET_URL=https://pub-3555e9bb2d304fab9c6c79819e48aa40.r2.dev/objects/objaverse/20260131
IMAGE=docker.io/denistonantony/policy-router@sha256:a14b12cffd56492d119df723563838fd6e7115f9b71596f91e6574afa95240ec
MB=/v3/positronic/positronic/vendors/molmobot
PORT=8001 ENV_PORT=7001 CLONES=5 TASK_LIMIT_S=1800
say() { echo "$(date '+%F %T') $*" >> "$D/vm.log"; }
stop() { say "STOP: $*"; touch "$D/ALL_DONE"; exit 1; }

remaining() {
  python3 -I - "$1" "$2" "$D/skip_$2.txt" <<'PY'
import glob, json, os, sys
eps = json.load(open(sys.argv[1]))
keys = ('molmo.suite', 'molmo.scene_dataset', 'molmo.task_config', 'molmo.benchmark', 'molmo.episode_index')
done = set()
for f in glob.glob(os.path.expanduser(f'~/evals/t8_{sys.argv[2]}_p*/*/*/static.json')):
    s = json.load(open(f))
    done.add('/'.join(str(s[k]) for k in keys))
skip = set(open(sys.argv[3]).read().split()) if os.path.exists(sys.argv[3]) else set()
print(json.dumps([e for e in eps if e['path'] not in done and e['path'] not in skip]))
PY
}

fix_assets() {
  [ -d "$CACHE" ] || return 0
  for h in $(grep -ohE "objaverse_[0-9a-f]{32}\.tar\.zst|objects/objaverse/[0-9a-f]{32}/" "$1" 2>/dev/null | grep -oE "[0-9a-f]{32}" | sort -u); do
    tmp=$(mktemp -d)
    if curl -sf --max-time 300 -o "$tmp/p.tar.zst" "$ASSET_URL/objaverse_$h.tar.zst" \
      && [ "$(tar --zstd -tf "$tmp/p.tar.zst" | grep -cvE "^$h/[^/]+$")" = 0 ]; then
      tar --zstd -xf "$tmp/p.tar.zst" -C "$CACHE" --no-same-owner && say "fixed object $h"
    fi
    rm -rf "$tmp"
  done
}

server() {  # the image as the platform runs it; $1 name, $2.. extra docker options
  local name=$1; shift
  docker rm -f srv > /dev/null 2>&1
  docker run -d --name srv --gpus all --cpus=14 -p "$PORT:8000" "$@" \
    "$IMAGE" > /dev/null || return 1
  (docker logs -f srv > "$HOME/evals/$name.server.log" 2>&1 &)
  local t0; t0=$(date +%s)
  for _ in $(seq 360); do
    curl -sf -X POST "http://localhost:$PORT/api/v1/keepalive" > /dev/null \
      && { say "[$name] router ready after $(( $(date +%s) - t0 )) s"; return 0; }
    [ -n "$(docker ps -q -f name=srv)" ] || break
    sleep 5
  done
  tail -n 40 "$HOME/evals/$name.server.log" >> "$D/vm.log"; return 1
}

stream() {
  local run=$1 set=$2 part=0 rem n first
  declare -A tries=()
  while :; do
    rem=$(remaining "$set" "$run")
    n=$(python3 -I -c 'import json, sys; print(len(json.loads(sys.argv[1])))' "$rem")
    [ "$n" = 0 ] && break
    first=$(python3 -I -c 'import json, sys; print(json.loads(sys.argv[1])[0]["path"])' "$rem")
    tries[$first]=$(( ${tries[$first]:-0} + 1 ))
    if [ "${tries[$first]}" -gt 3 ]; then
      echo "$first" >> "$D/skip_$run.txt"; say "[$run] SKIP $first"; continue
    fi
    part=$((part + 1))
    while [ -e "$HOME/evals/t8_${run}_p$part" ]; do part=$((part + 1)); done
    (cd "$HOME/positronic" && uv run --locked positronic eval run --eval=.sim.molmo.benchmarks \
      "--eval.episode_paths=$(python3 -I -c 'import json, sys; print(json.dumps([e["path"] for e in json.loads(sys.argv[1])]))' "$rem")" \
      --policy=.remote --policy.address.host=localhost "--policy.address.port=$PORT" \
      --output_dir="$HOME/evals/t8_${run}_p$part") > "$HOME/evals/t8_${run}_p$part.runner.log" 2>&1
    local rc=$?
    fix_assets "$HOME/evals/t8_${run}_p$part.runner.log"
    [ "$rc" = 0 ] || say "[$run] part $part stopped with code $rc ($n episodes were left)"
    sleep 10
  done
}

mkdir -p "$HOME/evals"
(while :; do
  echo "$(date +%T) $(nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader)" >> "$D/gpu.log"; sleep 5
done) &
gpu_watch=$!

say "SETUP: image pull (37 GB), Isaac Sim libraries, uv sync of both clients, MolmoSpaces environment"
docker pull -q "$IMAGE" > "$D/pull.log" 2>&1 &
pull=$!
{ sudo apt-get update -q && sudo -E apt-get install -y -q git-lfs build-essential libatomic1 libegl1 libfontconfig1 \
    libgl1 libglib2.0-0t64 libglu1-mesa libsm6 libvulkan1 libx11-6 libxcursor1 libxext6 libxi6 libxinerama1 \
    libxrandr2 libxt6 vulkan-tools; } >> "$D/setup.log" 2>&1 || stop "apt install failed (setup.log)"
ver=$(nvidia-smi --query-gpu=driver_version --format=csv,noheader | head -1)
comp=$(dpkg-query -W -f='${Package}\n' 2>/dev/null | grep -E "^libnvidia-compute-${ver%%.*}(-server)?$" | head -1)
[ -n "$comp" ] || stop "driver $ver has no libnvidia-compute package"
gl=${comp/compute/gl}
sudo -E apt-get install -y -q "$gl=$(dpkg-query -W -f='${Version}' "$comp")" >> "$D/setup.log" 2>&1 || stop "install of $gl failed"
for tree in positronic positronic_main; do
  (cd "$HOME/$tree" && { UV_PYTHON=3.13 uv sync --locked || UV_PYTHON=3.13 uv sync --locked \
    || UV_PYTHON=3.13 uv sync --locked --no-install-package pyzed; }) >> "$D/setup.log" 2>&1 || stop "uv sync of $tree failed"
done
(cd "$HOME/positronic" && uv run --locked python -c \
  'from positronic.simulator.molmo_spaces.launcher import ensure_molmo_venv; ensure_molmo_venv()') >> "$D/setup.log" 2>&1 \
  || stop "the MolmoSpaces environment failed (setup.log)"
wait "$pull" || stop "the image pull failed (pull.log)"
docker run --rm --entrypoint cat "$IMAGE" /router/front.py | grep -c -E "close_push_after=6|approach_speed=1.0" > "$D/flags.txt"
[ "$(cat "$D/flags.txt")" = 2 ] || stop "the image's front.py does not hold both v2 settings"
say "SETUP: done; the image holds both v2 settings; disk $(df -h --output=used,avail / | tail -1 | tr -s ' ')"

say "A: router v2 on the 40 MolmoSpaces test episodes (4 streams)"
if server v2ms; then
  pids=()
  for k in 1 2 3 4; do stream "conc_v2_s$k" "$D/s$k.json" & pids+=($!); sleep 20; done
  wait "${pids[@]}"
  say "A DONE: $(ls "$HOME"/evals/t8_conc_v2_s*_p*/*/*/static.json 2>/dev/null | wc -l) episodes; close pushes: $(grep -c 'close push starts' "$HOME/evals/v2ms.server.log")"
  grep -E '\[router\]' "$HOME/evals/v2ms.server.log" | head -4 >> "$D/vm.log"
else
  say "A: STOP: the router did not start"
fi
docker rm -f srv > /dev/null 2>&1

say "B: router v2 on RoboLab ($CLONES clones per task)"
(cd "$HOME/positronic_main" && nohup uv run --locked python -m positronic.simulator.robolab.launcher --max-envs "$CLONES" \
  --port "$ENV_PORT" > "$HOME/evals/robolab_env.log" 2>&1 &)
for _ in $(seq 540); do (echo > "/dev/tcp/127.0.0.1/$ENV_PORT") 2>/dev/null && break; sleep 5; done
if ! (echo > "/dev/tcp/127.0.0.1/$ENV_PORT") 2>/dev/null; then
  tail -n 30 "$HOME/evals/robolab_env.log" >> "$D/vm.log"; say "B: STOP: the RoboLab env server did not open its port"
elif server safeflux -v "$D/front_b.py:/router/front.py:ro"; then
  for task in $(python3 -I -c 'import json, sys; print(" ".join(json.load(open(sys.argv[1]))))' "$D/tasks.json"); do
    pids=()
    for k in $(seq "$CLONES"); do
      (cd "$HOME/positronic_main" && timeout "$TASK_LIMIT_S" uv run --locked positronic eval run --eval=.sim.robolab.benchmark \
        "--eval.task=$task" "--eval.env_server=localhost:$ENV_PORT" "--eval.batch_size=$CLONES" \
        --policy=.remote --policy.address.host=localhost "--policy.address.port=$PORT" \
        --output_dir="$HOME/evals/crl_safeflux_${task}_$k") > "$HOME/evals/crl_safeflux_${task}_$k.runner.log" 2>&1 &
      pids+=($!)
      sleep 2
    done
    wait "${pids[@]}"
    say "[safeflux] $task: $(find "$HOME"/evals/crl_safeflux_"${task}"_* -name static.json | wc -l) episodes"
  done
  grep -E '\[router\]' "$HOME/evals/safeflux.server.log" | head -8 >> "$D/vm.log"
  grep -E "approach_speed|fast chunks|FIT: slice|FLUX serves" "$HOME/evals/safeflux.server.log" | tail -2 >> "$D/vm.log"
else
  say "B: STOP: the router did not start"
fi
docker rm -f srv > /dev/null 2>&1
kill "$gpu_watch" 2>/dev/null
say "ALL DONE"
touch "$D/ALL_DONE"
