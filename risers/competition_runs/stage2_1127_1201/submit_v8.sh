#!/usr/bin/env bash
# Submits policy-router:v8 ONCE (user's go-ahead 2026-11-30 23:2x CET: "dont test v8 create and submit to the
# competition"). v8 = v7 + the skill rule: MolmoSpaces -> v3 only for its skills (standard wordings, pick-and-place
# onto an object), every other MolmoSpaces task -> FLUX; RoboLab, the real robot ('') and other rigs -> FLUX.
# A retry only follows an answer that created no submission (network); the transaction key keeps it one.
export PATH=$HOME/.local/bin:$PATH
LOG=$HOME/Desktop/Deniston_projects/Competitions/Physical_AI_Competition/submit_log/submit_v8.log
for i in 1 2 3 4; do
  out=$(positronic eval run --policy-image=docker.io/denistonantony/policy-router@sha256:4d30c39da5a7338d320c7d19a7728863c2122f70d0d6feee468f738f259b622b --transaction-key=risers-router-v8 2>&1 | grep -vE 'https?://' | tail -8 | cut -c1-300)
  { echo "$(date '+%F %T %Z') v8 submit try $i:"; echo "$out"; } >> "$LOG"
  echo "$out" | grep -qE 'ConnectionError|Timeout|Could not resolve|Temporary failure in name resolution' || break
  sleep 60
done
