#!/usr/bin/env bash
# Copy the competitor report (PDF, README, figures), its scripts and the small result files into the GitHub repo.
# Videos, energy curves and the per-episode thumbnails stay on the SSD (too big for git).
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$HERE/../../../github_repo"
DST="$REPO/reports/2026-12-09-competitor-analysis"
mkdir -p "$DST/figures/sheets" "$DST/scripts/report" "$DST/results/h2h"
cp "$HERE/report/Competitor_Analysis_2026-12-09.pdf" "$HERE/report/README.md" "$DST/"
cp "$HERE"/report/figures/*.png "$DST/figures/"
cp "$HERE"/report/figures/sheets/*.jpg "$DST/figures/sheets/"
cp "$HERE"/{fetch_board.py,download_videos.py,video_metrics.py,calibrate.py,calib_explore.py,own_holds.py,extract_all.py,analysis.py,figures.py,sheets.py,pick_sheets.py,publish_to_repo.sh} "$DST/scripts/"
cp "$HERE/../top10/classify.py" "$DST/scripts/"
cp "$HERE"/report/{make_report.py,md.py,notes.py,build_report.py,plot_style.py} "$HERE/report/figures/flow.dot" "$DST/scripts/report/"
cp "$HERE"/results/{team_stats.json,tasks.json,own_runs.json,calibration.json,episodes_canon.csv,sheets.json} "$DST/results/"
cp "$HERE"/results/h2h/*.json "$DST/results/h2h/"
cp "$HERE/replays/teams.json" "$DST/results/board_rows.json"
du -sh "$DST"
