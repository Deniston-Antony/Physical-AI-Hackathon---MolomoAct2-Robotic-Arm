#!/usr/bin/env bash
# Offline check of router v6 (image-size routing) on two 1-GPU VMs. The policy VM runs TWO copies of the pure
# v6 image: srv (port 8000, the size rule on) and srvb (port 8100, ROUTER_SIZE_RULE=0, v5's routing by wording).
# Mixed offline check: risers-policy (H100: 8-bit FLUX is validated there, not on L40S) runs the pure image (container cut off from the
# internet by a firewall rule; only the private network 10.0.0.0/8), risers-flux runs the RoboLab simulator
# (create_v6_vm.sh -> cloud_v6.sh, which also deletes risers-policy at the end). Log: cloud_job/cloud_v6.log.
export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:$HOME/.local/bin:$HOME/.nebius/bin
set -uo pipefail
J=/home/antonlucy/Desktop/Deniston_projects/Competitions/Physical_AI_Competition/cloud_job
LOG=$J/cloud_v6.log
NB=/home/antonlucy/.nebius/bin/nebius
PROJECT=project-e00q19nppr00ffpv0qkagn
SUB=vpcsubnet-e00hcve3ffjg2eh6ts
IMAGE=docker.io/denistonantony/policy-router@sha256:ef67f948486d9168d5da4672706eeed642a8f45eaf8be2b8350165efd51054a2
KEY=$(cut -d' ' -f1,2 ~/.ssh/id_ed25519.pub)
say() { echo "$(date '+%F %T') $*" >> "$LOG"; }
nb() { "$NB" --profile risers-sa "$@"; }
UD="#cloud-config
ssh_authorized_keys:
  - \"$KEY\"
write_files:
  - path: /root/policy.sh
    content: |
      set -x
      docker pull -q $IMAGE > /home/ubuntu/pull.log 2>&1
      iptables -I DOCKER-USER -i docker0 ! -d 10.0.0.0/8 -j DROP
      docker run --rm --entrypoint python3 $IMAGE -c 'import urllib.request as u; u.urlopen(\"https://huggingface.co\", timeout=8); print(\"ONLINE\")' > /home/ubuntu/net.txt 2>&1 || echo OFFLINE >> /home/ubuntu/net.txt
      docker run --rm --entrypoint cat $IMAGE /router/front.py | grep -c -E 'close_push_after=6|SLICE_MIB., .12800|ROUTER_SIZE_RULE' > /home/ubuntu/flags.txt
      docker run -d --name srv --gpus all --cpus=7 -e ROUTER_DESCRIBE=1 -p 8000:8000 $IMAGE
      docker run -d --name srvb --gpus all --cpus=7 -e ROUTER_SIZE_RULE=0 -p 8100:8000 $IMAGE
      (while :; do echo \"\$(date +%T) \$(nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader) | \$(nvidia-smi --query-compute-apps=pid,used_memory --format=csv,noheader | tr '\\n' ' ')\" >> /home/ubuntu/gpu.log; sleep 5; done) &
      docker logs -f srv > /home/ubuntu/srv.log 2>&1 &
      docker logs -f srvb > /home/ubuntu/srvb.log 2>&1 &
      touch /home/ubuntu/POLICY_STARTED
runcmd:
  - [shutdown, -P, '+165', 'budget guard: policy VM powers off after 2 h 45 min']
  - [bash, /root/policy.sh]"
UNTIL=$(($(date +%s) + 30 * 60))
say "PAIR: make risers-policy (1 GPU), then risers-flux (1 GPU)"
while :; do
  out=$(nb compute instance create --parent-id "$PROJECT" --name risers-policy --labels "job=risers-flux" \
    --resources-platform gpu-h100-sxm --resources-preset 1gpu-16vcpu-200gb \
    --boot-disk-attach-mode read_write --boot-disk-managed-disk-name risers-policy-boot \
    --boot-disk-managed-disk-source-image-family-image-family ubuntu24.04-cuda12 \
    --boot-disk-managed-disk-size-gibibytes 150 --boot-disk-managed-disk-type network_ssd \
    --network-interfaces "[{\"name\":\"eth0\",\"subnet_id\":\"$SUB\",\"ip_address\":{},\"public_ip_address\":{}}]" \
    --cloud-init-user-data "$UD" 2>&1 | sed 's/\x1b\[[0-9;]*m//g')
  id=$(echo "$out" | grep -m1 -oE 'computeinstance-[a-z0-9]+')
  st=$([ -n "$id" ] && nb compute instance get --id "$id" --format json | python3 -I -c "import json,sys;print(json.load(sys.stdin)['status'].get('state'))")
  say "PAIR: risers-policy ${id:-no id} state ${st:-unknown}"
  [ "$st" = RUNNING ] && break
  [ -z "$id" ] || nb compute instance delete --id "$id" >> "$LOG" 2>&1
  [ "$(date +%s)" -lt "$UNTIL" ] || { say "PAIR: STOP: no capacity for risers-policy"; exit 1; }
  sleep 120
done
nb compute instance get --id "$id" --format json | python3 -I -c "import json,sys
n=json.load(sys.stdin)['status']['network_interfaces'][0]; print(n['ip_address']['address'].split('/')[0], n['public_ip_address']['address'].split('/')[0])" > "$J/policy_ips"
read -r PRIV PUB < "$J/policy_ips"
echo "$PRIV" > "$J/cloud_v6/policy_ip.txt"
echo "$id $(date +%s) 2.95" > "$J/policy_vm"
echo "$(date '+%F %T') CREATED risers-policy $id gpu-h100-sxm 1gpu-16vcpu-200gb ~\$2.95/h (router v6 lab-wording check, policy VM, guard +2h45)" >> "$J/ledger.txt"
say "PAIR: risers-policy running, private $PRIV; now risers-flux"
UNTIL=$(($(date +%s) + 30 * 60)) bash "$J/create_v6_vm.sh"
systemctl --user -q is-active risers-v6 || { say "PAIR: risers-flux not made; delete risers-policy"; nb compute instance delete --id "$id" >> "$LOG" 2>&1; echo "$(date '+%F %T') DELETED risers-policy (no partner VM)" >> "$J/ledger.txt"; }
