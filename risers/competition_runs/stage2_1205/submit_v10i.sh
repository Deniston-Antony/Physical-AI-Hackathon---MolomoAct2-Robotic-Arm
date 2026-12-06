#!/usr/bin/env bash
# Submits policy-router:v10i ONCE (user 2026-12-05: "go ahead and build v10i, and check it in cloud computer only if the
# checking takes less than 5$, and submit it to the competition").
# v10i = v10g (v10f's routing for every simulator session; the real robot, arm not at rest -> FLUX) + the real robot's
# FLUX requests answered at once from FLUX's last plan (no 0.33 s stop after every chunk). Simulator sessions as v10g.
# A retry only follows an answer that created no submission (network); the transaction key keeps it one.
export PATH=$HOME/.local/bin:$PATH
LOG=$HOME/Desktop/Deniston_projects/Competitions/Physical_AI_Competition/submit_log/submit_v10i.log
for i in 1 2 3 4; do
  out=$(positronic eval run --policy-image=docker.io/denistonantony/policy-router@sha256:4eabd1d75ae754571ab883fb767645098239339d95f6e34e61cfd2fdc8a143bb --transaction-key=risers-router-v10i 2>&1 | grep -vE 'https?://' | tail -8 | cut -c1-300)
  { echo "$(date '+%F %T %Z') v10i submit try $i:"; echo "$out"; } >> "$LOG"
  echo "$out" | grep -qE 'ConnectionError|Timeout|Could not resolve|Temporary failure in name resolution' || break
  sleep 60
done
