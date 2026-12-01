#!/usr/bin/env bash
# Router v4 mixed check (cloud_v4/vm_mix.sh) on the sim VM risers-flux; the image runs on risers-policy.
# Every 3 min it copies ~/evals of the VM to ~/evals_v4 here. At the end it DELETES the VM (also on an error, and at
# the latest 2 h 20 min after the VM was made) and copies the runs to the SSD.
# Run under systemd-run (unit risers-v4). Log: cloud_job/cloud_v4.log. Cost ledger: cloud_job/ledger.txt.
export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:$HOME/.local/bin:$HOME/.nebius/bin
set -uo pipefail
P=/home/antonlucy/Desktop/Deniston_projects/Competitions/Physical_AI_Competition
J=$P/cloud_job
C=$J/cloud_v4
LOG=$J/cloud_v4.log
NB=/home/antonlucy/.nebius/bin/nebius
read -r VM_ID CREATED PRICE < "$J/flux_vm"
DEADLINE=$((CREATED + 140 * 60))
IP=$(cat "$J/flux_ip")
STAGE=$HOME/evals_v4
OUT="/media/antonlucy/Deniston2TB/Physical AI Hackathon - trained_models/cloud_tests_v4_mix_1125"
SRC=$HOME/main_stage/positronic
SRC2=$HOME/crl_positronic
SSH=(ssh -o BatchMode=yes -o StrictHostKeyChecking=accept-new -o ConnectTimeout=20 "ubuntu@$IP")
say() { echo "$(date '+%F %T') $*" >> "$LOG"; }
cost() { python3 -I -c "import sys; h = (int(sys.argv[1]) - int(sys.argv[2])) / 3600; print(f'{h:.2f} h = \${h * float(sys.argv[3]):.2f}')" "$(date +%s)" "$CREATED" "$PRICE"; }
fetch() { rsync -rt --no-perms --no-owner --no-group "$@"; }

DELETED=false
delete_vm() {
  [ "$DELETED" = true ] && return
  for attempt in 1 2 3 4 5; do
    if "$NB" --profile risers-sa compute instance delete --id "$VM_ID" >> "$LOG" 2>&1; then
      DELETED=true
      say "DELETED risers-flux after $(cost)"
      echo "$(date '+%F %T') DELETED risers-flux (ran $(cost))" >> "$J/ledger.txt"
      break
    fi
    say "delete attempt $attempt failed"
    sleep 60
  done
  "$NB" --profile risers-sa compute instance list --parent-id project-e00q19nppr00ffpv0qkagn >> "$LOG" 2>&1
}
read -r PVM_ID PCREATED PPRICE < "$J/policy_vm"
read -r PPRIV PPUB < "$J/policy_ips"
PSSH=(ssh -o BatchMode=yes -o StrictHostKeyChecking=accept-new -o ConnectTimeout=20 "ubuntu@$PPUB")
delete_both() {
  "${PSSH[@]}" 'cat net.txt flags.txt; grep -E "\[router\]|FIT:|Traceback|Error|OOM|out of memory" srv.log | tail -n 120; echo GPU; sort -t" " -k2 -n gpu.log | tail -3' > "$J/cloud_v4_policy.log" 2>&1
  scp -o BatchMode=yes "ubuntu@$PPUB:srv.log" "ubuntu@$PPUB:gpu.log" "$C/" >> "$LOG" 2>&1 || true
  delete_vm
  for attempt in 1 2 3 4 5; do
    "$NB" --profile risers-sa compute instance delete --id "$PVM_ID" >> "$LOG" 2>&1 && {
      h=$(python3 -I -c "import sys; h=($(date +%s)-$PCREATED)/3600; print(f'{h:.2f} h = \${h*$PPRICE:.2f}')")
      say "DELETED risers-policy after $h"; echo "$(date '+%F %T') DELETED risers-policy (ran $h)" >> "$J/ledger.txt"; break; }
    sleep 60
  done
}
trap delete_both EXIT
trap 'say "STOP: stopped by a signal"; exit 1' TERM INT

VM_LINES=0
pull() {
  mkdir -p "$STAGE"
  fetch --exclude '*.parquet.tmp' "ubuntu@$IP:evals/" "$STAGE/" 2>> "$LOG"
  fetch "ubuntu@$IP:cloud_flux/vm.log" "$J/cloud_v4_vm.log" 2>/dev/null || return 1
  fetch "ubuntu@$IP:cloud_flux/gpu.log" "$J/cloud_v4_gpu.log" 2>/dev/null
  local n; n=$(wc -l < "$J/cloud_v4_vm.log")
  if [ "$n" -gt "$VM_LINES" ]; then
    sed -n "$((VM_LINES + 1)),${n}p" "$J/cloud_v4_vm.log" | sed -E 's/^(.{19}) /\1 [vm] /' >> "$LOG"
    VM_LINES=$n
  fi
}

say "START: VM made $(date -d "@$CREATED" +%T) (\$$PRICE/h); wait for ssh, uv and docker"
until "${SSH[@]}" 'test -x ~/.local/bin/uv && docker info >/dev/null 2>&1 && nvidia-smi >/dev/null' 2>/dev/null; do
  [ "$(date +%s)" -lt $((CREATED + 20 * 60)) ] || { say "STOP: the VM is not ready 20 min after it was made"; exit 1; }
  sleep 20
done
say "VM ready: $("${SSH[@]}" 'nproc; free -g | awk "/Mem/ {print \$2\" GB RAM\"}"; nvidia-smi --query-gpu=name,memory.total --format=csv,noheader' | tr '\n' ' ')"
"${SSH[@]}" 'mkdir -p ~/positronic ~/positronic_main ~/cloud_flux ~/evals' || { say "STOP: ssh failed"; exit 1; }
fetch --delete --exclude .venv --exclude .git --exclude __pycache__ "$SRC/" "ubuntu@$IP:positronic/" 2>> "$LOG" \
  || { say "STOP: copy of positronic failed"; exit 1; }
fetch --delete --exclude .venv --exclude .git --exclude __pycache__ "$SRC2/" "ubuntu@$IP:positronic_main/" 2>> "$LOG" \
  || { say "STOP: copy of positronic main failed"; exit 1; }
fetch "$C/" "ubuntu@$IP:cloud_flux/" 2>> "$LOG" || { say "STOP: copy of the job files failed"; exit 1; }
"${SSH[@]}" 'cd ~/cloud_flux || exit 1; nohup setsid bash vm_mix.sh > vm_mix.out 2>&1 < /dev/null & exit 0' \
  || { say "STOP: the VM job did not start"; exit 1; }
say "VM job started"

FAILS=0
while :; do
  sleep 180
  if pull; then FAILS=0; else FAILS=$((FAILS + 1)); say "copy from the VM failed ($FAILS in a row)"; fi
  [ "$FAILS" -lt 10 ] || { say "STOP: the VM does not answer"; break; }
  "${SSH[@]}" "test -f ~/cloud_flux/ALL_DONE" 2>/dev/null && { pull; say "the VM job ended"; break; }
  [ "$(date +%s)" -lt "$DEADLINE" ] || { pull; say "STOP: 140 min limit; the VM is deleted with the episodes copied so far"; break; }
done
fetch --exclude '*.json' "ubuntu@$IP:cloud_flux/" "$J/cloud_v4_vmfiles/" 2>> "$LOG" || true
delete_both
trap - EXIT
say "policy VM: $(head -2 "$J/cloud_v4_policy.log" | tr '\n' ' ')"
say "RESULT: MolmoSpaces $(find "$STAGE" -path '*t8_mix_v4*' -name static.json | wc -l) episodes, RoboLab $(find "$STAGE" -path '*crl_v4_*' -name static.json | wc -l) episodes"
mkdir -p "$OUT"
fetch "$STAGE/" "$C/srv.log" "$C/gpu.log" "$J/cloud_v4_vm.log" "$J/cloud_v4_gpu.log" "$J/cloud_v4_policy.log" "$OUT/" 2>> "$LOG" && say "copied to the SSD" || say "copy to the SSD failed"
say "DONE"
