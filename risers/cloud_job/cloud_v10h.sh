#!/usr/bin/env bash
# Offline check of router v10h on one H100 (user 2026-12-05: "go ahead and build v10h, and check it in cloud computer
# only if the checking takes less than 5$, and submit it to the competition"). Makes ONE VM risers-v10h (H100 SXM,
# 16 vCPU, 200 GB RAM, ~$2.95/h; tries for up to 1 h, which costs nothing), copies cloud_v10h/ (job, client, replay
# data), runs cloud_v10h/vm_v10h.sh there, copies the results back every 2 min, and DELETES the VM when the job ends, on
# any error, and at the latest 90 min after the VM was made (at most 1.5 h = $4.43). The VM also powers itself off after
# 100 min. Run under systemd-run (unit risers-v10h). Log: cloud_job/cloud_v10h.log. Cost ledger: cloud_job/ledger.txt.
export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:$HOME/.local/bin:$HOME/.nebius/bin
set -uo pipefail
P=/home/antonlucy/Desktop/Deniston_projects/Competitions/Physical_AI_Competition
J=$P/cloud_job
LOG=$J/cloud_v10h.log
NB=$HOME/.nebius/bin/nebius
PROJECT=project-e00q19nppr00ffpv0qkagn
SUB=vpcsubnet-e00hcve3ffjg2eh6ts
OPTIONS=("gpu-h100-sxm 1gpu-16vcpu-200gb 2.95")
PLATFORM= PRESET= PRICE=
STAGE=$J/cloud_v10h_out
OUT="/media/antonlucy/Deniston2TB/Physical AI Hackathon - trained_models/cloud_tests_v10h_1205"
KEY=$(cut -d' ' -f1,2 ~/.ssh/id_ed25519.pub)
UD="#cloud-config
ssh_authorized_keys:
  - \"$KEY\"
runcmd:
  - [usermod, -aG, docker, ubuntu]
  - [su, -l, ubuntu, -c, 'curl -LsSf -o /tmp/uv-install.sh https://astral.sh/uv/install.sh && sh /tmp/uv-install.sh']
  - [shutdown, -P, '+100', 'budget guard: the VM powers off after 100 min']"
say() { echo "$(date '+%F %T') $*" >> "$LOG"; }
nb() { "$NB" --profile risers-sa "$@"; }
state() { nb compute instance get --id "$1" --format json 2>/dev/null | python3 -I -c "import json, sys; print(json.load(sys.stdin)['status'].get('state'))" 2>/dev/null; }
fetch() { rsync -rt --no-perms --no-owner --no-group "$@"; }

VM_ID= CREATED=
cost() { python3 -I -c "import sys; h = (int(sys.argv[1]) - int(sys.argv[2])) / 3600; print(f'{h:.2f} h = \${h * float(sys.argv[3]):.2f}')" "$(date +%s)" "$CREATED" "$PRICE"; }
delete_vm() {
  [ -n "$VM_ID" ] || return 0
  for attempt in 1 2 3 4 5; do
    if nb compute instance delete --id "$VM_ID" >> "$LOG" 2>&1; then
      say "DELETED risers-v10h after $(cost)"; echo "$(date '+%F %T') DELETED risers-v10h (ran $(cost))" >> "$J/ledger.txt"; VM_ID=; break
    fi
    say "delete attempt $attempt failed"; sleep 60
  done
  nb compute instance list --parent-id "$PROJECT" --format json 2>/dev/null | python3 -I -c "import json, sys
print('VMs left:', [(i['metadata']['name'], i['status']['state']) for i in json.load(sys.stdin).get('items', [])])" >> "$LOG" 2>&1
}
trap delete_vm EXIT
trap 'say "STOP: stopped by a signal"; exit 1' TERM INT

UNTIL=$(($(date +%s) + 3600))
say "CREATE: H100 (8-bit FLUX hangs on SM89 L40S), every ~5 min until $(date -d "@$UNTIL" +%T)"
while [ -z "$VM_ID" ] && [ "$(date +%s)" -lt "$UNTIL" ]; do
  for opt in "${OPTIONS[@]}"; do
    set -- $opt
    out=$(nb compute instance create --parent-id "$PROJECT" --name risers-v10h --labels "job=risers-v10h" \
      --resources-platform "$1" --resources-preset "$2" \
      --boot-disk-attach-mode read_write --boot-disk-managed-disk-name risers-v10h-boot \
      --boot-disk-managed-disk-source-image-family-image-family ubuntu24.04-cuda12 \
      --boot-disk-managed-disk-size-gibibytes 250 --boot-disk-managed-disk-type network_ssd \
      --network-interfaces "[{\"name\":\"eth0\",\"subnet_id\":\"$SUB\",\"ip_address\":{},\"public_ip_address\":{}}]" \
      --cloud-init-user-data "$UD" 2>&1 | sed 's/\x1b\[[0-9;]*m//g')
    id=$(echo "$out" | grep -m1 -oE 'computeinstance-[a-z0-9]+')
    st=$([ -n "$id" ] && state "$id")
    say "CREATE: $1 $2: ${id:-no id} state ${st:-unknown}"
    [ -n "$id" ] || say "CREATE: error: $(echo "$out" | grep -m1 -iE 'error' | cut -c1-200)"
    if [ "$st" = RUNNING ]; then
      VM_ID=$id CREATED=$(date +%s) PLATFORM=$1 PRESET=$2 PRICE=$3
      echo "$(date '+%F %T') CREATED risers-v10h $id $1 $2 ~\$$3/h (v10h prefetch offline check, guard +1h40, delete at 1h30, user cap \$5)" >> "$J/ledger.txt"
      break 2
    fi
    [ -z "$id" ] || nb compute instance delete --id "$id" > /dev/null 2>&1
    sleep 20
  done
  sleep 240
done
[ -n "$VM_ID" ] || { say "STOP: no capacity for 1 h"; exit 1; }
DEADLINE=$((CREATED + 90 * 60))
IP=$(nb compute instance get --id "$VM_ID" --format json | python3 -I -c "import json, sys
d = json.load(sys.stdin); print(d['status']['network_interfaces'][0]['public_ip_address']['address'].split('/')[0])")
SSH=(ssh -o BatchMode=yes -o StrictHostKeyChecking=accept-new -o ConnectTimeout=20 "ubuntu@$IP")
say "VM $VM_ID at $IP; wait for ssh, uv, docker and the GPU"
until "${SSH[@]}" 'test -x ~/.local/bin/uv && docker info >/dev/null 2>&1 && nvidia-smi >/dev/null' 2>/dev/null; do
  [ "$(date +%s)" -lt $((CREATED + 20 * 60)) ] || { say "STOP: the VM is not ready 20 min after it was made"; exit 1; }
  sleep 20
done
say "VM ready: $("${SSH[@]}" 'nproc; free -g | awk "/Mem/ {print \$2\" GB RAM\"}"; nvidia-smi --query-gpu=name,memory.total --format=csv,noheader' | tr '\n' ' ')"
"${SSH[@]}" 'mkdir -p ~/cloud_v10h' || { say "STOP: ssh failed"; exit 1; }
fetch "$J/cloud_v10h/" "ubuntu@$IP:cloud_v10h/" 2>> "$LOG" || { say "STOP: copy of the job files failed"; exit 1; }
"${SSH[@]}" 'cd ~/cloud_v10h || exit 1; nohup setsid bash vm_v10h.sh > vm_v10h.out 2>&1 < /dev/null & exit 0' || { say "STOP: the VM job did not start"; exit 1; }
say "VM job started"
mkdir -p "$STAGE"
LINES=0 FAILS=0
pull() {
  fetch --exclude .venv --exclude "replay_*.npz" "ubuntu@$IP:cloud_v10h/" "$STAGE/" 2>> "$LOG" || return 1
  local n; n=$(wc -l < "$STAGE/vm.log" 2>/dev/null || echo 0)
  if [ "$n" -gt "$LINES" ]; then sed -n "$((LINES + 1)),${n}p" "$STAGE/vm.log" | sed -E 's/^(.{19}) /\1 [vm] /' >> "$LOG"; LINES=$n; fi
}
while :; do
  sleep 120
  if pull; then FAILS=0; else FAILS=$((FAILS + 1)); say "copy from the VM failed ($FAILS in a row)"; fi
  [ "$FAILS" -lt 8 ] || { say "STOP: the VM does not answer"; break; }
  [ -f "$STAGE/ALL_DONE" ] && { "${SSH[@]}" 'docker logs v10h > ~/cloud_v10h/v10h.log 2>&1' ; pull; say "the VM job ended"; break; }
  [ "$(date +%s)" -lt "$DEADLINE" ] || { "${SSH[@]}" 'docker logs v10h > ~/cloud_v10h/v10h.log 2>&1'; pull; say "STOP: 90 min limit"; break; }
done
delete_vm
trap - EXIT
mkdir -p "$OUT" && fetch "$STAGE/" "$OUT/" 2>> "$LOG" && say "copied to the SSD" || say "copy to the SSD failed"
say "DONE"
