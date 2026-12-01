#!/usr/bin/env bash
# Submits policy-router:v5 (tested 2026-11-25: MolmoSpaces 27/40, RoboLab 9/15) once the daily quota resets.
export PATH=$HOME/.local/bin:$PATH
LOG=$HOME/Desktop/Deniston_projects/Competitions/Physical_AI_Competition/submit_log/submit_v5.log
for i in 1 2 3 4; do
  out=$(positronic eval run --policy-image=docker.io/denistonantony/policy-router@sha256:b63e2db96a03d8c68a3141d85fb34ed7c03c84ca866d1b3551d78b38666e3ea2 --transaction-key=risers-router-v5 2>&1 | grep -vE 'https?://' | tail -8 | cut -c1-300)
  { echo "$(date '+%F %T %Z') try $i:"; echo "$out"; } >> "$LOG"
  echo "$out" | grep -qE 'quota_exceeded|Connection|Timeout|resolve' || break
  sleep 300
done
