#!/usr/bin/env bash
# Offline check of router v10h on one H100 (user 2026-12-05: "go ahead and build v10h, and check it in cloud computer
# only if the checking takes less than 5$, and submit it to the competition"). The image runs on a Docker network with
# no route out (--internal), as on the platform, with its own settings (no ROUTER_ overrides). Steps: pull, offline
# checks, start, wait for all three models, GPU memory, then client sessions from the host with robot_client.py:
#   1-2  the real robot replayed (4 Dec frames, joints, joint speeds): the prefetch path (120 s and 85 s episodes)
#   3    the same frames worded 'Pick up ...': FLUX without prefetch (v10g's path), for comparison
#   4-6  simulator-like sessions: RoboLab standard (home pose -> FLUX, as v10g), lab pose (-> pi0.5), MolmoSpaces
#        frames 624x352 (-> v3)
# Log: ~/cloud_v10h/vm.log. It writes ~/cloud_v10h/ALL_DONE at the end, also on an error.
set -uo pipefail
D=$HOME/cloud_v10h
export TZ=Europe/Berlin PATH=$HOME/.local/bin:$PATH UV_PYTHON_PREFERENCE=only-managed DEBIAN_FRONTEND=noninteractive
IMAGE=$(cat "$D/image")
say() { echo "$(date '+%F %T') $*" >> "$D/vm.log"; }
finish() { docker logs v10h > "$D/v10h.log" 2>&1; docker top v10h -eo pid,rss,args > "$D/v10h_top.txt" 2>&1; touch "$D/ALL_DONE"; }
trap finish EXIT
stop() { say "STOP: $*"; exit 1; }
(while :; do echo "$(date +%T) $(nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader) | $(free -g | awk '/Mem/ {print $3" GB RAM used"}')" >> "$D/gpu.log"
       nvidia-smi --query-compute-apps=pid,used_memory --format=csv,noheader | sed "s/^/$(date +%T) /" >> "$D/apps.log"; sleep 5; done) &

say "image pull and client setup start: $IMAGE"
t0=$(date +%s)
docker pull -q "$IMAGE" > "$D/pull.log" 2>&1 &
pull=$!
(cd "$D" && uv venv -q --python 3.12 .venv && uv pip install -q --python .venv/bin/python msgpack numpy pillow websockets) \
  >> "$D/setup.log" 2>&1 || stop "client setup failed (setup.log)"
say "client setup done in $(( $(date +%s) - t0 )) s"
wait "$pull" || stop "pull failed: $(tail -2 "$D/pull.log")"
say "pull done after $(( $(date +%s) - t0 )) s: $(tail -1 "$D/pull.log"); disk $(df -h --output=used,avail / | tail -1 | tr -s ' ')"

docker network create --internal risers-off > /dev/null
docker run --rm --network risers-off --entrypoint /usr/local/bin/python3.12 "$IMAGE" -c '
import socket, urllib.request
try:
    urllib.request.urlopen("https://huggingface.co", timeout=8); print("internet: ONLINE (bad)")
except Exception as e: print("internet: offline", type(e).__name__)
try: print("outside name:", socket.gethostbyname("huggingface.co"), "(bad)")
except Exception as e: print("outside name: no answer", type(e).__name__)
import hashlib; print("front.py sha256:", hashlib.sha256(open("/router/front.py", "rb").read()).hexdigest())
' > "$D/offline.txt" 2>&1
say "offline checks: $(tr '\n' ';' < "$D/offline.txt")"
t1=$(date +%s)
docker run -d --name v10h --gpus all --cpus=14 --network risers-off "$IMAGE" > /dev/null || stop "docker run failed"
IP=$(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' v10h)
for _ in $(seq 240); do
  docker logs v10h 2>&1 | grep -q '\[router\] open:' && break
  [ "$(docker inspect -f '{{.State.Running}}' v10h)" = true ] || stop "the container stopped: $(docker logs --tail 20 v10h 2>&1 | tr '\n' '|')"
  sleep 5
done
docker logs v10h > "$D/v10h_start.log" 2>&1
say "router after $(( $(date +%s) - t1 )) s: $(grep -E '\[router\] (v3|pi05|flux) (ready|exited|not ready|did not)|\[router\] open:' "$D/v10h_start.log" | cut -c1-120 | tr '\n' ' ')"
say "GPU after load: $(nvidia-smi --query-gpu=memory.used --format=csv,noheader); per process: $(nvidia-smi --query-compute-apps=pid,used_memory --format=csv,noheader | tr '\n' ';')"
grep -q 'open: v3 ready, pi05 ready, flux ready' "$D/v10h_start.log" || stop "not all three models ready"

client() {  # name, client args...
  local name=$1
  shift
  timeout 400 "$D/.venv/bin/python" "$D/robot_client.py" --host "$IP" --out "$D/$name.json" "$@" > "$D/$name.client.txt" 2>&1
  say "session $name (code $?): $(tail -1 "$D/$name.client.txt" | cut -c1-600)"
}
client s1_robot_toy --replay "$D/replay_2.npz" --seconds 120
client s2_robot_glass --replay "$D/replay_7.npz" --seconds 85
client s3_robot_glass_pick_wording --replay "$D/replay_7.npz" --seconds 40 --task 'Pick up the marker and put it in the glass'
client s4_robolab_std_like --dq 0 --j4 -2.51 --task 'Put the orange block on top of the green block' --seconds 15
client s5_lab_like --dq 0 --j4 -1.65 --task 'Put the marker in the glass' --seconds 15
client s6_molmo_std_like --dq 0 --size 624x352 --task 'pick up the mug.' --seconds 15
docker logs v10h > "$D/v10h.log" 2>&1
say "routes: $(grep '\[router\] route ' "$D/v10h.log" | sed -E 's/.*route (\S+) \(([^;]+);.*\): (.*)/\1 (\2) \3/' | tr '\n' ';')"
say "prefetch: $(grep '\[router\] prefetch' "$D/v10h.log" | cut -c19- | tr '\n' ';')"
say "errors in the image log: $(grep -ciE 'traceback|error' "$D/v10h.log")"
say "GPU peak per process (MiB): $(awk '{p[$2]=($3+0>p[$2]?$3+0:p[$2])} END {for (k in p) printf "%s %d; ", k, p[k]}' "$D/apps.log")"
say "GPU peak (whole card): $(awk '{print $2}' "$D/gpu.log" | sort -n | tail -1) MiB"
