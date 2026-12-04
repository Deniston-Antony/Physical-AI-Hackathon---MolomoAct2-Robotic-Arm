#!/usr/bin/env bash
# Submits policy-router:v10c ONCE (user's go-ahead 2026-12-03: "go ahead and submit v10c").
# v10c = three models in one image (v3 + pi0.5 + 8-bit FLUX, int8 weights): MolmoSpaces v3 skills -> v3, other
# MolmoSpaces -> pi0.5, RoboLab -> FLUX, real robot -> pi0.5. H100 offline test passed 3 Dec (GPU 23,470 of 24,192 MiB).
# A retry only follows an answer that created no submission (network); the transaction key keeps it one.
export PATH=$HOME/.local/bin:$PATH
LOG=$HOME/Desktop/Deniston_projects/Competitions/Physical_AI_Competition/submit_log/submit_v10d.log
for i in 1 2 3 4; do
  out=$(positronic eval run --policy-image=docker.io/denistonantony/policy-router@sha256:e77656d2580ae9f56b3b27d5f7c23715ad2b56c2aadcca6f90ca5265ccf2199b --transaction-key=risers-router-v10d 2>&1 | grep -vE 'https?://' | tail -8 | cut -c1-300)
  { echo "$(date '+%F %T %Z') v10c submit try $i:"; echo "$out"; } >> "$LOG"
  echo "$out" | grep -qE 'ConnectionError|Timeout|Could not resolve|Temporary failure in name resolution' || break
  sleep 60
done
