#!/usr/bin/env bash
# Submits policy-router:v7 ONCE (user's go-ahead 2026-11-29: "submit v7 at 1pm once"), started by the one-shot timer
# risers-submit-v7 at 2026-11-30 13:00 CET. v7 = v6 + the descriptor rule (MolmoSpaces -> v3, RoboLab -> FLUX).
# A retry only follows an answer that created no submission (quota, network); the transaction key keeps it one.
export PATH=$HOME/.local/bin:$PATH
LOG=$HOME/Desktop/Deniston_projects/Competitions/Physical_AI_Competition/submit_log/submit_v7.log
for i in 1 2 3 4; do
  out=$(positronic eval run --policy-image=docker.io/denistonantony/policy-router@sha256:be137bbb6d5e55e9f8da1c5374c5126b6fbe73bb78bc486801d3ace51194dcd0 --transaction-key=risers-router-v7 2>&1 | grep -vE 'https?://' | tail -8 | cut -c1-300)
  { echo "$(date '+%F %T %Z') v7 submit try $i:"; echo "$out"; } >> "$LOG"
  echo "$out" | grep -qE 'quota_exceeded|ConnectionError|Timeout|Could not resolve|Temporary failure in name resolution' || break
  sleep 300
done
