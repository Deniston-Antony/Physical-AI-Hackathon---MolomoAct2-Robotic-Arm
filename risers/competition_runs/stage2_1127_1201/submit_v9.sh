#!/usr/bin/env bash
# Submits policy-router:v9 ONCE (user's go-ahead 2026-12-01: "yes submit v9 now"). v9 = v3 + pi0.5 DROID (FLUX out):
# v3 for MolmoSpaces standard and lab pick-and-place onto objects; pi0.5 for every other task, RoboLab and the real robot.
# Cloud check 1 Dec: offline, both models ready in 66 s, 19.5 GB GPU, routing correct.
# A retry only follows an answer that created no submission (network); the transaction key keeps it one.
export PATH=$HOME/.local/bin:$PATH
LOG=$HOME/Desktop/Deniston_projects/Competitions/Physical_AI_Competition/submit_log/submit_v9.log
for i in 1 2 3 4; do
  out=$(positronic eval run --policy-image=docker.io/denistonantony/policy-router@sha256:6a5937d04e43a899544dea282a0330913e27c15ae5eab0b9cc253a0b5061cc50 --transaction-key=risers-router-v9 2>&1 | grep -vE 'https?://' | tail -8 | cut -c1-300)
  { echo "$(date '+%F %T %Z') v9 submit try $i:"; echo "$out"; } >> "$LOG"
  echo "$out" | grep -qE 'ConnectionError|Timeout|Could not resolve|Temporary failure in name resolution' || break
  sleep 60
done
