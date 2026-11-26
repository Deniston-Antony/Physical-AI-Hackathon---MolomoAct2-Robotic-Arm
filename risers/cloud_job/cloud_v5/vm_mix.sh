#!/usr/bin/env bash
# Mixed check of router v5 (v3 + 8-bit FLUX both loaded, routing per episode, FLUX client stack for all), as the platform runs it: the pure
# image runs offline on its own policy VM ($POLICY_IP:8000; firewall: the container reaches only 10.0.0.0/8).
# This sim VM sends both benchmarks to that one container at the same time:
#   RoboLab: the tasks of tasks.json x 5 clones (one task at a time), the first sessions of the container.
#   MolmoSpaces: the 40 test episodes of s1-s4.json, 4 streams, started 60 s after the first RoboLab task.
# Log: ~/cloud_flux/vm.log (Central European Time). It writes ~/cloud_flux/ALL_DONE at the end, also on an error.
set -uo pipefail
D=$HOME/cloud_flux
export TZ=Europe/Berlin PATH=$HOME/.local/bin:$PATH UV_PYTHON_PREFERENCE=only-managed DEBIAN_FRONTEND=noninteractive
export MLSPACES_ASSETS_DIR=$HOME/molmospaces/assets MLSPACES_CACHE_DIR=$HOME/molmospaces/cache
CACHE=$HOME/molmospaces/cache/objects/objaverse/20260131
ASSET_URL=https://pub-3555e9bb2d304fab9c6c79819e48aa40.r2.dev/objects/objaverse/20260131
ENV_PORT=7001 CLONES=5 TASK_LIMIT_S=1800
POLICY_IP=$(cat "$D/policy_ip.txt")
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

wait_router() {
  local t0; t0=$(date +%s)
  for _ in $(seq 400); do
    curl -sf -m 5 -X POST "http://$POLICY_IP:8000/api/v1/keepalive" > /dev/null \
      && { say "router on the policy VM answers ($(( $(date +%s) - t0 )) s of waiting)"; return 0; }
    sleep 5
  done
  return 1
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
      --policy=.remote "--policy.address.host=$POLICY_IP" --policy.address.port=8000 \
      --output_dir="$HOME/evals/t8_${run}_p$part") > "$HOME/evals/t8_${run}_p$part.runner.log" 2>&1
    local rc=$?
    fix_assets "$HOME/evals/t8_${run}_p$part.runner.log"
    [ "$rc" = 0 ] || say "[$run] part $part stopped with code $rc ($n episodes were left)"
    sleep 10
  done
}

robolab() {
  local task k pids
  for task in $(python3 -I -c 'import json, sys; print(" ".join(json.load(open(sys.argv[1]))))' "$D/tasks.json"); do
    pids=()
    for k in $(seq "$CLONES"); do
      (cd "$HOME/positronic_main" && timeout "$TASK_LIMIT_S" uv run --locked positronic eval run --eval=.sim.robolab.benchmark \
        "--eval.task=$task" "--eval.env_server=localhost:$ENV_PORT" "--eval.batch_size=$CLONES" \
        --policy=.remote "--policy.address.host=$POLICY_IP" --policy.address.port=8000 \
        --output_dir="$HOME/evals/crl_v4_${task}_$k") > "$HOME/evals/crl_v4_${task}_$k.runner.log" 2>&1 &
      pids+=($!)
      sleep 2
    done
    wait "${pids[@]}"
    say "[robolab] $task: $(grep -l '"eval.success": true' "$HOME"/evals/crl_v4_"${task}"_*/*/*/static.json 2>/dev/null | wc -l) successes; $(find "$HOME"/evals/crl_v4_"${task}"_* -name static.json | wc -l) episodes; errors: $(grep -l -i -E 'latency_budget|Traceback' "$HOME"/evals/crl_v4_"${task}"_*.runner.log 2>/dev/null | wc -l) runner logs"
  done
}

mkdir -p "$HOME/evals"
(while :; do
  echo "$(date +%T) $(nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader)" >> "$D/gpu.log"; sleep 5
done) &
gpu_watch=$!

say "SETUP: Isaac Sim libraries, uv sync of both clients, MolmoSpaces environment"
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
say "SETUP: done; disk $(df -h --output=used,avail / | tail -1 | tr -s ' ')"

(cd "$HOME/positronic_main" && CUDA_VISIBLE_DEVICES=0 nohup uv run --locked python -m positronic.simulator.robolab.launcher \
  --max-envs "$CLONES" --port "$ENV_PORT" > "$HOME/evals/robolab_env.log" 2>&1 &)
for _ in $(seq 540); do (echo > "/dev/tcp/127.0.0.1/$ENV_PORT") 2>/dev/null && break; sleep 5; done
(echo > "/dev/tcp/127.0.0.1/$ENV_PORT") 2>/dev/null || { tail -n 30 "$HOME/evals/robolab_env.log" >> "$D/vm.log"; stop "the RoboLab env server did not open its port"; }
wait_router || stop "the router on the policy VM does not answer"

say "MIX: RoboLab first ($CLONES clones per task), MolmoSpaces 40 episodes (4 streams) 60 s later, all into one container"
robolab & rl=$!
sleep 60
pids=()
for k in 1 2 3 4; do stream "mix_v4_s$k" "$D/s$k.json" & pids+=($!); sleep 20; done
wait "${pids[@]}"
say "MolmoSpaces DONE: $(grep -l '"eval.success": true' "$HOME"/evals/t8_mix_v4_s*_p*/*/*/static.json 2>/dev/null | wc -l) successes of $(ls "$HOME"/evals/t8_mix_v4_s*_p*/*/*/static.json 2>/dev/null | wc -l) episodes"
wait "$rl"
say "RoboLab DONE: $(grep -l '"eval.success": true' "$HOME"/evals/crl_v4_*/*/*/static.json 2>/dev/null | wc -l) successes of $(find "$HOME"/evals/crl_v4_* -name static.json | wc -l) episodes"
kill "$gpu_watch" 2>/dev/null
say "ALL DONE"
touch "$D/ALL_DONE"
