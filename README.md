# Physical-AI-Hackathon---MolomoAct2-Robotic-Arm
This Repository is related to the Physical AI Hackathon which I Participated in Oct-2026.

Team: **The Risers**. Competition: PHAIL (Positronic platform, board `molmo.competition_v2`). In stage 1 (to 15
November) a Franka robot arm in the MolmoSpaces simulator does 320 episodes: pick, pick and place, place next to, open
and close. The score is the share of episodes that the robot completes in the time limit. Stage 2 (16 November to 13
December) adds RoboLab, a second simulator with 120 table-top tasks: the total is the mean of the two scores. Up to 10
teams then run their last stage-2 image on a real Franka robot in the finale (15–17 December).

This README is a log of the work, **newest first**. The first steps (31 October) are at the bottom.
A full report of the work from image v3 to 10 November, with more pictures, is in
[`reports/2026-11-10-changes-since-v3.pdf`](reports/2026-11-10-changes-since-v3.pdf).

## Current status (9 December 2026)

| | |
|---|---|
| Board (since 8 December) | The board ranks each team's **last** scored submission (its final entry), not its best. On 9 December we are **22nd of 63** with v10l (**0.451**). 10th place 0.547, 5th 0.601, 1st 0.710 |
| Last submission (the final entry) | **Router v10l** (6 December): v3 + π0.5 + a Qwen3.5-4B planner (InSync) that rewrites π0.5's instruction every 10 s; FLUX out. Total **0.451** (MolmoSpaces standard 0.58, lab 0.418; RoboLab standard 0.453, lab 0.364) |
| Why v10l dropped | The robot waited 2–4× longer for its next actions in every set: the planner shares the board's quarter-GPU slice with π0.5 and v3 (details below and in the [competitor report](reports/2026-12-09-competitor-analysis/README.md)) |
| Best image that still works | **Router v10h** (5 December, `2649c2c7feb9c1c8`): total **0.541**, about 11th on today's board. v8 (0.552) routes on the rig descriptor, which the board stopped sending on 2 December |
| Final-entry image | `docker.io/denistonantony/policy-router@sha256:1cef9bbe680cb2ae4d1d5c71f1a7df3c2b92b5da999957b1528d0d0a5bfe5ee3` (v10l) |
| Model per session (v10l) | MolmoSpaces standard (624×352) → v3; every other session (MolmoSpaces lab, RoboLab, the real robot) → π0.5, with the planner on unless the task is in MolmoSpaces standard wording |
| Finalists | The top 10 of a hidden re-run of each team's **last** scored stage-2 submission; final entries close **13 December 23:59 UTC**; the winners come from the real robot only (15–17 December, 120 s per task) |
| Real robot | 3 of 8 with π0.5 (v9.2, 2 December) and 3 of 8 with FLUX (v10g, 4 December), on different tasks |
| Best stage-1 board score | **68.4% (219/320)**, image v3 (7 November) |
| Start (31 October) | 19.4% (62/320) |
| Limit | 4 submissions per day from 8 December (reset 00:00 UTC); failed submissions count |

## Score progress (newest first)

Every board submission. "Change" compares the score with our best score before that submission.

| Date (UTC) | Submission | Model and setting | Solved | Score | Change | Board rank |
|---|---|---|---|---|---|---|
| 6 Dec | `448b4740e1ddf77c` | **Router v10l**: v10k without FLUX, plus a Qwen3.5-4B planner (InSync) that gives π0.5 a shorter sub-task every 10 s (off for MolmoSpaces standard wording). MolmoSpaces 0.495 (standard 0.580, lab 0.418), RoboLab 0.406 (standard 0.453, lab 0.364), total **0.451**. The robot waited 31–54% of every episode (v10e: 15–18%) | – | – | −0.101 | **22 of 63** (9 Dec, final entries) |
| 6 Dec | `3d3c6306194c3802` | Router v10k: v10h + π0.5 plays 8 of each answer's actions (normal speed). MolmoSpaces standard 0.660, lab 0.491 (27); RoboLab standard 0.572, lab 0.364 (20); total 0.522 | – | – | −0.030 | – |
| 6 Dec | `350cd6473b514fd8` | Router v10j: v10h + π0.5 plays slow chunks 1.5× faster (keeps 12). MolmoSpaces standard 0.640, lab 0.509 (28); RoboLab standard 0.533, lab 0.436 (24); total 0.530 | – | – | −0.022 | – |
| 5 Dec | `12eccdc8bd4287be` | **Router v10i**: v10h + π0.5 plays 8 of each answer's actions (looks again every 0.53 s instead of 0.8 s) and plays a chunk 1.5× faster when no joint moves more than 0.08 rad in it (this fired on about 60% of π0.5's answers). MolmoSpaces 0.587 (standard 0.700, lab 0.473), RoboLab 0.488 (standard 0.485, lab **0.491**), total **0.537**. Only the lab sets use π0.5: 26 + 27 = 53 solved against 27 + 23 = 50 for v10h | – | – | −0.015 | (best stays v8: 14 of 59) |
| 5 Dec | `2649c2c7feb9c1c8` | **Router v10h**: v10g + the real robot's FLUX sessions are answered at once from FLUX's last plan while FLUX plans the next one (no pause after each chunk). The simulator sessions route as v10f. MolmoSpaces 0.566 (standard 0.640, lab 0.491), RoboLab 0.518 (standard 0.617, lab 0.418), total **0.541** | – | – | −0.011 | (best stays v8) |
| 4 Dec | `5e9f19db397a81fb` | **Router v10f**: v10e + a 640×360 session whose arm starts at the DROID home pose (joint 4 below −2.1: RoboLab standard) → FLUX. MolmoSpaces 0.555 (standard 0.620, lab 0.491), RoboLab 0.506 (standard **0.558**, lab 0.455), total **0.531**. Routing exact: FLUX got all 131 sessions at joint 4 = −2.51, π0.5 all 264 at −1.64 | – | – | −0.021 | (best stays v8) |
| 4 Dec | `b299e70b1725eab` | **Router v10e**: v10d, but every 640×360 session with no rig (MolmoSpaces lab, RoboLab, the real robot) → π0.5; FLUX loaded but unused. MolmoSpaces 0.584 (standard 0.640, lab 0.527), RoboLab 0.477 (standard 0.518, lab 0.436), total **0.530** | – | – | −0.022 | (best stays v8) |
| 3 Dec | `1bfcf81a6a9c0f4f` | Router v10d: no rig → MolmoSpaces frame size (624×352) or wording to v3/π0.5, every 640×360 session to FLUX. MolmoSpaces standard **0.680**, lab **0.109**; RoboLab standard 0.593, lab 0.291; total 0.418 | – | – | −0.134 | (best stays v8) |
| 3 Dec | `740bcf175a9f67ab` | Router v10c: three models in one image (int8 v3, int8 π0.5, 8-bit FLUX). The board sent an empty descriptor, so every session went to π0.5: MolmoSpaces standard **0.06**, lab 0.509; RoboLab standard 0.457, lab 0.455; total 0.370 | – | – | −0.182 | (best stays v8) |
| 2 Dec | `dbbeb625c50de8d` | Router v9.2: v9.1 + every MolmoSpaces single-object pick-up → v3 in any wording. MolmoSpaces standard 0.62, lab 0.491; RoboLab standard 0.597, lab 0.382; total 0.523 | – | – | −0.029 | (best stays v8) |
| 2 Dec | `554ad97f02222640` | Cosmos3 Nano, int8 and 1 denoising step (to fit 24 GB). MolmoSpaces standard 0.08, lab 0.255; RoboLab standard 0.217, lab 0.527; total 0.270 | – | – | −0.282 | – |
| 1 Dec | `1634a60cdb3c9f0a` | Router v9.1: v9 + MolmoSpaces "open the X." → π0.5. MolmoSpaces 0.552 (standard 0.620, lab 0.491), RoboLab 0.463 (standard 0.532, lab 0.400), total 0.508. Opens 0/4; the drop is run-to-run variance (same routing elsewhere, 10 lab tasks newly failed, 4–5 newly solved) | – | – | −0.044 | (best stays v8: 9 of 60) |
| 1 Dec | `7a2e6d59b12faca3` | **Router v9**: v3 + π0.5 DROID (FLUX out); π0.5 for every task outside v3's skills, all RoboLab and the real robot. MolmoSpaces 0.610 (standard 0.640, lab **0.582**), RoboLab 0.490 (standard 0.468, lab 0.509), total **0.550** | – | – | −0.002 | (best stays v8: 9 of 60) |
| **30 Nov** | `5130bcf58c89c42c` | **Router v8**: rig descriptor + skill rule (v3 only for MolmoSpaces standard and lab pick and place onto objects). MolmoSpaces 0.505 (standard 0.680, lab 0.345), RoboLab 0.599 (standard 0.618, lab 0.582), total **0.552** | – | – | **+0.045** | **8 of 56** |
| 30 Nov | `3596dabbbfd5a83c` | Router v7: rig descriptor, every MolmoSpaces task → v3. MolmoSpaces lab 0.218 (slides and take-outs 0/25), total 0.472 | – | – | −0.035 | 11 of 59 |
| 29 Nov | `532ead44f55097fd` | Router v6: frame-size rule (never fired: the lab set also sends 640×360). Total 0.506 | – | – | −0.001 | – |
| 29 Nov | `4c7ecd42320e64b9` | Router v5 again (the same image). RoboLab lab 0.309, total 0.459 | – | – | −0.048 | – |
| **26 Nov** | `3075221bae52755` | **Router v5 on the new board** (`sim_stage_2_v5`): v3 + 8-bit FLUX both loaded, model per episode, FLUX client timing for all. MolmoSpaces 0.486 (standard 0.720, lab 0.273), RoboLab 0.528 (standard 0.608, lab 0.455), total **0.507** | – | – | new board | **3 of 26** |
| 25 Nov | `1dd3f83e683c502` | New board, not in our submit logs: `latency_budget_exceeded` on both MolmoSpaces parts before any episode scored | – | error | – | – |
| 25 Nov | `54b53f6160020c28` | The router of 19 Nov again. RoboLab ran on v3 in the shared container: RoboLab **0.300**, total 0.481 | 212 | 66.3% | −0.153 total | – |
| 24 Nov | `58c2a3f0c8ca5419` | Router v2 (close push, FLUX without speed-up). MolmoSpaces ran mostly on FLUX in the shared container (247 of 320); RoboLab errored | 128 | 40.0% | no total | – |
| **19 Nov** | `7ccfcc0950bd4651` | **Stage 2: router image** (v3 on MolmoSpaces wordings, FLUX on all others). RoboLab **0.609**, total **0.634** (+0.144 on 0.490) | **211** | 65.9% | −2.5 | **2 of 48** |
| 19 Nov | `1ffc8542b968db30` | Router image, first try: ended `internal_error` (6 MolmoSpaces episodes hit the platform's queue limit, "none on a fault of your policy"). Not counted | – | error | – | – |
| 18 Nov | `72d011cb7ae9650a` | **Stage 2**: FLUX 3 Action, 1 denoising step, fast timing + retry after a miss. RoboLab **0.568**, total 0.434 | 96 | 30.0% | −38.4 | – |
| 17 Nov | `55bf0a88ba309931` | **Stage 2** (`competition.sim_stage_2`): v3-jpeg-rl2 again. RoboLab 0.325, total **0.490** | 210 | 65.6% | −2.8 | 7 of 47 |
| 14 Nov | `4bfca4de3f5020f4` | v3-jpeg-rl2: v3-jpeg-rl + training wording, steps of a task, deeper grasp after a miss | 214 | 66.9% | −1.6 | – |
| 13 Nov | `59db633efae52708` | v3-jpeg-rl: v3-jpeg + still-arm rule for RoboLab wordings | 212 | 66.3% | −2.2 | – |
| 11 Nov | `19a5da2d361187f1` | v3-jpeg: v3 with JPEG camera frames | 210 | 65.6% | −2.8 | – |
| 10 Nov | `49e41d2fad85b761` | v6: v5-touch with both action experts on the GPU | 208 | 65.0% | −3.4 | – |
| 9 Nov | `fdf9b9845e06f7c` | v5-touch: v5 + touch grasp for open tasks | 197 | 61.6% | −6.8 | – |
| 9 Nov | `3f52961f7f2dcab4` | v5: v4 + open pull + our open/close action expert | 215 | 67.2% | −1.2 | – |
| 8 Nov | `2e6db64841627b1e` | v3 again (the same image) | 218 | 68.1% | −0.3 | – |
| 7 Nov | `2e63188780383ff` | v4: v3 + close push + camera switch | 215 | 67.2% | −1.2 | – |
| 7 Nov | `2518efd8af2927f6` | v4-push: v3 + close push | 217 | 67.8% | −0.6 | – |
| **7 Nov** | `2a74d6b52a67c4be` | **MolmoBot-Img, 3 flow steps, still-arm rule (image v3)** | **219** | **68.4%** | **+8.4** | **2 of 33** |
| 6 Nov | `58f19b77fa0acea3` | MolmoBot-Img, 12 actions per call, 5 flow steps (image v2) | 192 | 60.0% | +12.8 | 12 of 33 |
| 5 Nov | `30b01a00181a225` | MolmoBot-Img-DROID, half overlap, left camera (image v1) | 151 | 47.2% | +6.6 | 13 of 33 |
| 5 Nov | `6571687c389055ca` | MolmoBot-DROID, half-overlap timing | 130 | 40.6% | +4.0 | 14 of 33 |
| 5 Nov | `783e6095782a813c` | MolmoBot-DROID, normal timing | 117 | 36.6% | +8.5 | 14 of 32 |
| 2 Nov | 5 runs | MolmoAct2-DROID again, the same image 5 times | 82–89 | 25.6–27.8% | −0.3 to −2.5 | 11 of 20 |
| 1 Nov | `28462ec4cc7fb2b5` | GR00T N1.7, our fine-tune (step 10000) | 66 | 20.6% | −7.5 | – |
| 31 Oct | `2d30ed2cf955a93` | MolmoAct2-DROID with the GPU fix | 90 | 28.1% | +8.7 | 10 of 15 |
| 31 Oct | `3208ed8ba648246a` | MolmoAct2-DROID, first image | – | error | – | – |
| 31 Oct | `1dd6e85f68e0c3ab` | π0.5-DROID (baseline model) | 62 | 19.4% | first | – |

The board shows the best score of each team, so a worse submission does not lower it. The rank of the team stayed 6
(of 39 and 40) after v6 and v3-jpeg.

![Board submissions since image v3](reports/images_1116/chart_board_scores.png)

The ten submissions from v3 on are between 197 and 219. Six of them are within ±6 of v3, the noise of one board run
(see "Run-to-run noise" below).

### Stage-2 results split by test set

Board `competition.sim_stage_2_v5` (from 26 November). One table per test set, newest first. "vs previous" compares with the run above it in time; "vs best" with the best score on this set before that run. The total is the mean of MolmoSpaces (standard and lab) and RoboLab (standard and lab).

#### MolmoSpaces standard (50 episodes)

| Date | Router | Model on this set | Solved | Score | vs previous | vs best before |
|---|---|---|---|---|---|---|
| 5 Dec | **v10i** (last) | v3 | 35/50 | 0.700 | +0.060 | −0.020 |
| 5 Dec | v10h | v3 | 32/50 | 0.640 | +0.020 | −0.080 |
| 4 Dec | v10f | v3 | 31/50 | 0.620 | −0.020 | −0.100 |
| 4 Dec | v10e | v3 | 32/50 | 0.640 | −0.040 | −0.080 |
| 3 Dec | v10d | v3 | 34/50 | 0.680 | +0.620 | −0.040 |
| 3 Dec | v10c | π0.5 | 3/50 | 0.060 | −0.560 | −0.660 |
| 2 Dec | v9.2 | v3 | 31/50 | 0.620 | +0.540 | −0.100 |
| 2 Dec | Cosmos3 int8 | Cosmos3 | 4/50 | 0.080 | −0.540 | −0.640 |
| 1 Dec | v9.1 | v3 | 31/50 | 0.620 | −0.020 | −0.100 |
| 1 Dec | v9 | v3 | 32/50 | 0.640 | −0.040 | −0.080 |
| 30 Nov | **v8** (best total) | v3 | 34/50 | 0.680 | +0.020 | −0.040 |
| 30 Nov | v7 | v3 | 33/50 | 0.660 | −0.040 | −0.060 |
| 29 Nov | v6 | v3 | 35/50 | 0.700 | +0.060 | −0.020 |
| 29 Nov | v5 again | v3 | 32/50 | 0.640 | −0.080 | −0.080 |
| 26 Nov | v5 | v3 | 36/50 | 0.720 | – | – |

#### MolmoSpaces lab (55 episodes)

| Date | Router | Model on this set | Solved | Score | vs previous | vs best before |
|---|---|---|---|---|---|---|
| 5 Dec | **v10i** (last) | π0.5 faster | 26/55 | 0.473 | −0.018 | −0.109 |
| 5 Dec | v10h | π0.5 | 27/55 | 0.491 | +0.000 | −0.091 |
| 4 Dec | v10f | π0.5 | 27/55 | 0.491 | −0.036 | −0.091 |
| 4 Dec | v10e | π0.5 | 29/55 | 0.527 | +0.418 | −0.055 |
| 3 Dec | v10d | FLUX | 6/55 | 0.109 | −0.400 | −0.473 |
| 3 Dec | v10c | π0.5 | 28/55 | 0.509 | +0.018 | −0.073 |
| 2 Dec | v9.2 | v3 + π0.5 | 27/55 | 0.491 | +0.236 | −0.091 |
| 2 Dec | Cosmos3 int8 | Cosmos3 | 14/55 | 0.255 | −0.236 | −0.327 |
| 1 Dec | v9.1 | v3 + π0.5 | 27/55 | 0.491 | −0.091 | −0.091 |
| 1 Dec | v9 | v3 + π0.5 | 32/55 | **0.582** | +0.236 | +0.236 |
| 30 Nov | **v8** (best total) | v3 + FLUX | 19/55 | **0.345** | +0.127 | +0.055 |
| 30 Nov | v7 | v3 | 12/55 | 0.218 | −0.073 | −0.073 |
| 29 Nov | v6 | FLUX | 16/55 | **0.291** | +0.018 | +0.018 |
| 29 Nov | v5 again | FLUX | 15/55 | 0.273 | +0.000 | +0.000 |
| 26 Nov | v5 | FLUX | 15/55 | 0.273 | – | – |

#### RoboLab standard (partial credit) (50 episodes)

| Date | Router | Model on this set | Solved | Score | vs previous | vs best before |
|---|---|---|---|---|---|---|
| 5 Dec | **v10i** (last) | FLUX | 14/50 | 0.485 | −0.132 | −0.164 |
| 5 Dec | v10h | FLUX | 22/50 | 0.617 | +0.058 | −0.032 |
| 4 Dec | v10f | FLUX | 20/50 | 0.558 | +0.040 | −0.091 |
| 4 Dec | v10e | π0.5 | 16/50 | 0.518 | −0.075 | −0.131 |
| 3 Dec | v10d | FLUX | 21/50 | 0.593 | +0.137 | −0.056 |
| 3 Dec | v10c | π0.5 | 14/50 | 0.457 | −0.140 | −0.192 |
| 2 Dec | v9.2 | π0.5 | 21/50 | 0.597 | +0.380 | −0.052 |
| 2 Dec | Cosmos3 int8 | Cosmos3 | 4/50 | 0.217 | −0.315 | −0.432 |
| 1 Dec | v9.1 | π0.5 | 16/50 | 0.532 | +0.063 | −0.117 |
| 1 Dec | v9 | π0.5 | 16/50 | 0.468 | −0.150 | −0.181 |
| 30 Nov | **v8** (best total) | FLUX | 23/50 | 0.618 | −0.025 | −0.031 |
| 30 Nov | v7 | FLUX | 26/50 | 0.643 | −0.000 | −0.006 |
| 29 Nov | v6 | FLUX | 27/50 | 0.643 | −0.006 | −0.006 |
| 29 Nov | v5 again | FLUX | 25/50 | **0.649** | +0.041 | +0.041 |
| 26 Nov | v5 | FLUX | 24/50 | 0.608 | – | – |

#### RoboLab lab (55 episodes)

| Date | Router | Model on this set | Solved | Score | vs previous | vs best before |
|---|---|---|---|---|---|---|
| 5 Dec | **v10i** (last) | π0.5 faster | 27/55 | 0.491 | +0.073 | −0.091 |
| 5 Dec | v10h | π0.5 | 23/55 | 0.418 | −0.036 | −0.164 |
| 4 Dec | v10f | π0.5 | 25/55 | 0.455 | +0.018 | −0.127 |
| 4 Dec | v10e | π0.5 | 24/55 | 0.436 | +0.145 | −0.145 |
| 3 Dec | v10d | FLUX | 16/55 | 0.291 | −0.164 | −0.291 |
| 3 Dec | v10c | π0.5 | 25/55 | 0.455 | +0.073 | −0.127 |
| 2 Dec | v9.2 | π0.5 | 21/55 | 0.382 | −0.145 | −0.200 |
| 2 Dec | Cosmos3 int8 | Cosmos3 | 29/55 | 0.527 | +0.127 | −0.055 |
| 1 Dec | v9.1 | π0.5 | 22/55 | 0.400 | −0.109 | −0.182 |
| 1 Dec | v9 | π0.5 | 28/55 | 0.509 | −0.073 | −0.073 |
| 30 Nov | **v8** (best total) | FLUX | 32/55 | **0.582** | +0.182 | +0.127 |
| 30 Nov | v7 | FLUX | 22/55 | 0.400 | −0.018 | −0.055 |
| 29 Nov | v6 | FLUX | 23/55 | 0.418 | +0.109 | −0.036 |
| 29 Nov | v5 again | FLUX | 17/55 | 0.309 | −0.145 | −0.145 |
| 26 Nov | v5 | FLUX | 25/55 | 0.455 | – | – |

### Tasks solved per task type in each test set

Our main runs against the mean of the five best teams with published episodes on 5 December (syouya_tobita, Chans, Lev Kozlov, IComeForFood, Mario Gemoll) and the stock π0.5 baseline. RoboLab standard counts full successes only. The model that ran each set is in the tables above.

#### MolmoSpaces standard

| Task type | Tasks | v8 | v9.2 | v10d (FLUX) | v10e (π0.5) | v10h | v10i | Top 5 mean | Stock π0.5 | v10i vs top 5 |
|---|---|---|---|---|---|---|---|---|---|---|
| close | 4 | 3 | 4 | 3 | 3 | 4 | 4 | 2.4 | 2 | +1.6 |
| open | 4 | 0 | 0 | 1 | 0 | 0 | 0 | 0.4 | 2 | −0.4 |
| pick and place | 18 | 14 | 12 | 14 | 13 | 13 | 14 | 13.2 | 1 | +0.8 |
| pick up | 18 | 14 | 13 | 14 | 13 | 13 | 14 | 13.8 | 0 | +0.2 |
| place (long description) | 3 | 3 | 2 | 2 | 3 | 2 | 3 | 2.2 | 0 | +0.8 |
| place next to | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0.8 | 0 | −0.8 |
| **All** | 50 | **34** | **31** | **34** | **32** | **32** | **35** | **32.8** | **5** | **+2.2** |

#### MolmoSpaces lab

| Task type | Tasks | v8 | v9.2 | v10d (FLUX) | v10e (π0.5) | v10h | v10i | Top 5 mean | Stock π0.5 | v10i vs top 5 |
|---|---|---|---|---|---|---|---|---|---|---|
| drawer | 7 | 0 | 2 | 0 | 2 | 2 | 2 | 3.4 | 3 | −1.4 |
| flip / stack | 5 | 1 | 1 | 0 | 1 | 0 | 0 | 0.8 | 0 | −0.8 |
| pick and place | 17 | 10 | 9 | 2 | 10 | 7 | 10 | 10.6 | 9 | −0.6 |
| slide | 10 | 1 | 7 | 2 | 7 | 9 | 6 | 8.4 | 8 | −2.4 |
| take out | 15 | 7 | 8 | 2 | 9 | 9 | 8 | 10.6 | 9 | −2.6 |
| two steps | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0.0 | 0 | +0.0 |
| **All** | 55 | **19** | **27** | **6** | **29** | **27** | **26** | **33.8** | **29** | **-7.8** |

#### RoboLab standard (partial credit)

| Task type | Tasks | v8 | v9.2 | v10d (FLUX) | v10e (π0.5) | v10h | v10i | Top 5 mean | Stock π0.5 | v10i vs top 5 |
|---|---|---|---|---|---|---|---|---|---|---|
| pick and place | 12 | 6 | 7 | 9 | 7 | 7 | 6 | 7.6 | 6 | −1.6 |
| pick up | 2 | 2 | 0 | 0 | 0 | 1 | 1 | 1.2 | 0 | −0.2 |
| several objects | 20 | 8 | 5 | 4 | 4 | 4 | 2 | 7.6 | 7 | −5.6 |
| spatial | 4 | 1 | 2 | 1 | 1 | 1 | 1 | 0.6 | 0 | +0.4 |
| stack / reorient | 7 | 3 | 5 | 3 | 2 | 4 | 1 | 3.2 | 1 | −2.2 |
| then / or | 5 | 3 | 2 | 4 | 2 | 5 | 3 | 2.8 | 2 | +0.2 |
| **All** | 50 | **23** | **21** | **21** | **16** | **22** | **14** | **23.0** | **16** | **-9.0** |

#### RoboLab lab

| Task type | Tasks | v8 | v9.2 | v10d (FLUX) | v10e (π0.5) | v10h | v10i | Top 5 mean | Stock π0.5 | v10i vs top 5 |
|---|---|---|---|---|---|---|---|---|---|---|
| drawer | 6 | 2 | 0 | 0 | 1 | 0 | 1 | 2.6 | 1 | −1.6 |
| flip / stack | 6 | 0 | 0 | 0 | 0 | 0 | 0 | 0.4 | 0 | −0.4 |
| pick and place | 15 | 13 | 9 | 7 | 9 | 6 | 11 | 11.0 | 6 | +0.0 |
| slide | 9 | 5 | 3 | 2 | 5 | 7 | 6 | 6.0 | 5 | +0.0 |
| take out | 16 | 11 | 9 | 7 | 9 | 9 | 9 | 10.2 | 10 | −1.2 |
| two steps | 3 | 1 | 0 | 0 | 0 | 1 | 0 | 1.0 | 1 | −1.0 |
| **All** | 55 | **32** | **21** | **16** | **24** | **23** | **27** | **31.2** | **23** | **-4.2** |


### Successes by task type

| Task type | Episodes | v3-jpeg-rl2 (14 Nov) | v3-jpeg-rl (13 Nov) | v3-jpeg (11 Nov) | v6 (10 Nov) | v5-touch (9 Nov) | v5 (9 Nov) | v4 (7 Nov) | v4-push (7 Nov) | v3 (7 Nov) | v2 (6 Nov) | Img v1 (5 Nov) | MolmoBot (5 Nov) | MolmoAct2 (31 Oct) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Pick | 116 | 87 | 91 | 86 | 89 | 80 | 89 | **96** | 91 | 94 | 85 | 70 | 55 | 28 |
| Pick and place (with color) | 128 | **103** | 97 | 100 | 95 | 92 | 97 | 97 | 98 | 99 | 84 | 65 | 48 | 32 |
| Place next to | 16 | 3 | 5 | 3 | 2 | 3 | **8** | 2 | 6 | 6 | 4 | 0 | 0 | 3 |
| Open | 30 | 2 | 1 | 2 | 4 | 4 | 1 | 1 | 3 | 3 | 2 | 4 | 2 | **6** |
| Close | 30 | 19 | 18 | 19 | 18 | 18 | 20 | 19 | 19 | 17 | 17 | 12 | 12 | **21** |
| **Total** | 320 | 214 | 212 | 210 | 208 | 197 | 215 | 215 | 217 | **219** | 192 | 151 | 117 | 90 |

### Successes by task set (MolmoBot submissions)

| Set | Episodes | Time limit | v3-jpeg-rl2 | v3-jpeg-rl | v3-jpeg | v6 | v5-touch | v5 | v4 | v4-push | v3 | v2 | Img v1 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Pick, normal rooms | 59 | 31 s | 53 | **58** | 55 | 55 | 51 | 53 | 56 | 54 | 55 | 56 | 56 |
| Pick, hard | 57 | 21 s | 34 | 33 | 31 | 34 | 29 | 36 | **40** | 37 | 39 | 29 | 14 |
| Pick and place, normal rooms | 54 | 46 s | 49 | 49 | 49 | 46 | 43 | 49 | **50** | 45 | 48 | 39 | 37 |
| Pick and place, hard | 58 | 41 s | **41** | 37 | 39 | 37 | 39 | 37 | 38 | **41** | 39 | 34 | 19 |
| Pick and place, color | 16 | 41 s | **13** | 11 | 12 | 12 | 10 | 11 | 9 | 12 | 12 | 11 | 9 |
| Place next to | 16 | 31 s | 3 | 5 | 3 | 2 | 3 | **8** | 2 | 6 | 6 | 4 | 0 |
| Open, data generation | 15 | 31 s | 2 | 1 | 0 | **4** | 1 | 0 | 0 | 2 | 2 | 1 | 3 |
| Open, hard | 15 | 31 s | 0 | 0 | 2 | 0 | **3** | 1 | 1 | 1 | 1 | 1 | 1 |
| Close, data generation | 15 | 31 s | 13 | 13 | **14** | 13 | 11 | 12 | 10 | 13 | 13 | 11 | 9 |
| Close, hard | 15 | 31 s | 6 | 5 | 5 | 5 | 7 | 8 | **9** | 6 | 4 | 6 | 3 |
| **Total** | 320 | | 214 | 212 | 210 | 208 | 197 | 215 | 215 | 217 | **219** | 192 | 151 |

`risers/competition_runs/board_by_set.py` makes these counts from the `result.json` file of each submission.

![Board successes per task set](reports/images_1110/chart_board_sets.png)

## What helped and what did not

### Changes that helped

| Date | Change | Evidence | Board gain |
|---|---|---|---|
| 31 Oct | MolmoAct2-DROID instead of π0.5 | Board: 90 against 62 | +8.7 points |
| 5 Nov | MolmoBot-DROID instead of MolmoAct2 | Local pick test 17/20 against 8/20 | +8.5 points |
| 5 Nov | Half-overlap timing (ask for the next actions while the robot moves) | Robot waits 69% instead of 73% | +4.0 points |
| 5 Nov | MolmoBot-Img-DROID (1 frame, faster) and the left shoulder camera | Local pick test 18/20 against 16/20 | +6.6 points |
| 6 Nov | Play 12 of 16 actions per call, and 5 flow steps instead of 10 | Local hard test 16/28 against 3/28 | **+12.8 points** |
| 7 Nov | Still-arm rule, and 3 flow steps instead of 5 | Local frozen test 10/19 against 4/19 | +8.4 points |
| 7 Nov | Close push rule (close tasks) | Local hard close 7/15 against 4/15. Board hard close 6 and 9 against 4 | Hard close +2 to +5. Total in the noise |
| 7 Nov | Camera switch when the left camera is blocked | Local hard close 6/15 against 4/15 (#79 solved) | About +1 |
| 9 Nov | Touch grasp (open tasks) | Local open 6/30 against 4/30. Board open 4/30, our best | Open +1 to +3. Total fell (see 9 November) |
| 10 Nov | Both action experts stay on the GPU (v6) | Model call 245 ms against 485 ms for v5-touch on a board-load test | Total 208 against 197 for v5-touch (+11). Still below v3 |
| 19 Nov | **Router image: v3 for MolmoSpaces, FLUX for RoboLab** (the first task wording picks the model) | 40-episode cloud test 27/40 against 26/40 for v3 (no MolmoSpaces loss); switch test: FLUX ready 170 s after the first RoboLab task | **Stage-2 total 0.490 → 0.634** (+0.144), rank 7 → 2 |
| 25 Nov | **Router v4/v5: both models loaded, the model chosen per episode** (8-bit FLUX to fit 24 GB) | Mixed cloud test (both benchmarks in one container): 0 episodes on the wrong model, 22.1 GB peak; v2's board run put 247 of 320 on the wrong model | Removes the shared-container failure of 24–25 Nov |
| 25 Nov | **FLUX's client timing for every session** (router v5) | Mixed cloud test RoboLab 9/15 against 1/15 (v4), MolmoSpaces 27/40 against 29/40 (noise) | Final entry 0.481 → **0.507**, rank 3 of 26 (new board) |
| 30 Nov | **Route by skill (router v8)**: the rig descriptor tells the simulator; in MolmoSpaces v3 gets only pick and place onto an object and the standard wordings, FLUX the rest | Board MolmoSpaces lab 19/55 against 12 (v7) and 15–16 (v5/v6): v3 pick and place 10/14, FLUX take-outs 7/15 | Total **0.552**, rank 11 → **8 of 56** |
| 1 Dec | π0.5 DROID beside v3 (router v9), built from the official image's layers | Cloud check offline: both models ready in 66 s, 19.5 GB GPU, no errors | **Yes, for the finale**: board 0.550 (v8 0.552), MolmoSpaces lab 19 → 32/55, RoboLab standard 0.618 → 0.468 |
| 3 Dec | **Three models in one 24 GB slice** (int8 v3 LLM blocks, int8 π0.5 Gemma weights with a fixed JAX allocator, 8-bit FLUX with an int8 text encoder on the CPU) | H100 cloud test offline: all three ready, GPU 23,470 of 24,192 MiB, routing right; actions vs bf16 0.002 rad (seed spread 0.03) | Makes v10 possible; image 53.0 of 55 GB |
| 4 Dec | **No rig → frame size for MolmoSpaces standard, π0.5 for every 640×360 session** (v10e) | Board 3 Dec on the 640×360 pool: π0.5 67 successes (v10c) vs FLUX 43 (v10d) | Total 0.418 → **0.530** |
| 4 Dec | **Start pose picks RoboLab standard → FLUX** (v10f) | Downloaded episodes: RoboLab standard always starts at the DROID home pose (joint 4 −2.51), the lab sets and the real robot near −1.65; board routing exact (131 / 264 sessions) | RoboLab standard 0.518 → 0.558; total 0.531 (MolmoSpaces noise) |
| 5 Dec | **FLUX answered from its last plan on the real robot** (v10h) | Cloud replay of two 4 December robot episodes through the real image (H100, offline): 15.0 actions per second and 0 pauses, against about 112 pauses (≈37 s of 120 s) for v10g on the robot; 149 of 150 answers from a plan | Real robot only: not yet run on the robot |
| 5 Dec | π0.5 replans more often and plays slow chunks faster (v10i) | Board lab sets 53 solved against 50 (v10h); RoboLab lab pick and place 11 against 6. Within the run-to-run noise (±3 per set) | Lab sets +3 tasks; total 0.537 (FLUX's RoboLab standard, unchanged code, fell by chance) |
| 13 Nov | Still-arm rule for the wordings of RoboLab ("Put the X in the Y") | The rule matched 0 of 120 RoboLab tasks before, 54 after. RoboLab cloud test 0.49 → 0.51, no task worse | RoboLab only (from stage 2) |

### Changes that did not help

| Date | Change | Result |
|---|---|---|
| 31 Oct | MolmoAct2 with a shorter action horizon (0.5 s) | Practice 5/20 against 8/20 with the default. Dropped |
| 1 Nov | GR00T N1.7 fine-tuned on 1,577 of our own demos | 20.6% on the board, below MolmoAct2 (28.1%) and below untrained GR00T (25.0%) |
| 2 Nov | Submit the same MolmoAct2 image again | 5 more runs: 25.6% to 27.8%. The best stayed 28.1% |
| 5 Nov | Full-overlap timing (drop 8 of 16 actions) | Local 14/20 against 17/20 with normal timing |
| 6 Nov | Gripper rule: a closed gripper opens only when the model value is below 40 | Local 16/28, the same as without the rule |
| 7 Nov | Give the model the wording of its training data | Frozen episodes 3/19 against 2/19: no effect |
| 7 Nov | Ask the model again, use the other camera, or use 10 flow steps on a frozen arm | Probe: the arm moves at 0, 4 and 0 of 16 frozen moments |
| 7 Nov | MolmoAct2 for close tasks beside MolmoBot | Not possible: 15 GB + 10.5 GB does not fit the 24 GB board GPU |
| 8 Nov | Reword "open the X" to "pick up the X handle" | Local open 0/30 against 3/30. It removes all wins |
| 8 Nov | Open pull (pull back when the gripper holds a handle) | Local open 4/30 against 3/30: +1, in the noise. The model almost never holds a handle |
| 9 Nov | Our own open/close action expert (1,955 new demos, H100 training) | Local open 4/30 (= original expert). Board open 1/30, normal close slower |
| 9 Nov | Regrasp rule (grasp again after a close on nothing) | Local open 4/30: no gain. 72 regrasps, 1 caught something |
| 9 Nov | 10 flow steps for open and close tasks | Local open 2/30 |
| 9 Nov | Two action experts that change places on the GPU | Each change costs about 290 ms of robot time on the board. Pick tasks fell in v5 and v5-touch |
| 11 Nov | JPEG camera frames instead of raw frames | Board 210 against 219 (in the noise). Kept: a raw frame makes each call slow on a network (820 ms against 322 ms in our cloud test), and the real robot and RoboLab send three cameras |
| 12–13 Nov | FLUX 3 Action (a new public model) in the 24 GB of a board run, five settings | Best 20/40 against 26–27/40 for v3 on the same episodes. Dropped |
| 13 Nov | Late-close rule (keep the gripper open when a chunk closes it only in its last 4 actions) | 24/40 against 26–27/40. The rule acted on 2% of the calls; the gripper closed on nothing as often as before |
| 14 Nov | Training wording ("Pick up the X and place it in or on the Y") and one step at a time for tasks of several objects | RoboLab 0.36 against 0.36 (control). No failed task became a success |
| 14 Nov | Vote before a close (close only when 2 of 3 chunks close) | The other chunks agreed 215 of 223 times (board tasks) and 134 of 135 (RoboLab); the slowest calls took 510 ms instead of 200 ms. Dropped |
| 14 Nov | Deeper grasp after a miss (2 cm lower near a close on nothing) | Cloud 28/40 against 22/40 (control), but on the full board 214 against 212 without it. Kept for stage 2: it did not harm |
| 17 Nov | FLUX 3 Action with fewer denoising steps (4 → 2 → 1) | Faster calls (755 → 398 → 225 ms) but fewer successes: 20 → 18 → 16 of 40, against 26 for v3. Dropped |
| 18 Nov | FLUX 1 step + fast timing + retry after a miss, on the stage-2 board | MolmoSpaces 96/320 against 214 for v3 (pick far worse). But RoboLab 0.568 against 0.325: see 18 November |
| 24 Nov | Router v2 (close push for v3, FLUX without the 1.25× approach speed-up), one model per container | Board MolmoSpaces 0.40 and RoboLab errored: the first task picked FLUX for the shared container |
| 25 Nov | The 19 November router again | Board RoboLab 0.300: the first task picked v3 for the shared container. Total 0.481 |
| 25 Nov | Router v4 with v3's client timing for FLUX sessions | Mixed cloud test RoboLab 1/15: FLUX made about 3× more calls per episode. Not submitted |
| 29 Nov | Submit v5 again | 0.459 against 0.507: the same image, RoboLab lab 0.309 against 0.455 |
| 29 Nov | Router v6: route by frame size (MolmoSpaces 624×352) | Cloud test lab wording 28/40 against 22/40, but board 0.506: the lab set of MolmoSpaces sends 640×360, so the rule never fired |
| 30 Nov | Router v7: every MolmoSpaces task to v3 (rig descriptor) | Board 0.472: v3 solved 0 of 25 slides and take-outs. Our tests had no such tasks |
| 3 Dec | Route on the rig descriptor (v7 to v10c) after the board stopped sending it | v10c: every session read as the real robot → π0.5; MolmoSpaces standard 0.06. Fixed in v10d/v10e (frame size and wording) |
| 3 Dec | 8-bit FLUX for every 640×360 session (v10d) | MolmoSpaces lab 6/55 (FLUX 15–16 in late November, before the lab gripper change of 27 November), RoboLab lab 16/55. Total 0.418 |
| 3 Dec | 8-bit FLUX on SM89 GPUs (L40S, RTX 4070) | Triton autotuning hangs at the first call; it works on H100 and on the board's GPU. Cloud tests of 8-bit FLUX must use an H100 |

| 4 Dec | FLUX instead of π0.5 on the real robot (v10g, 8 tasks, 120 s) | 3 of 8, the same as π0.5 (v9.2), on different tasks. FLUX's wins were slow (85 s and 114 s); it fixed none of π0.5's time-outs. Cause found: a pause of about 0.33 s after every 12-action chunk (FLUX takes about 0.53 s per call on the competition GPU) |
| 5 Dec | Public models trained on MolmoSpaces or RoboLab as a drop-in | None found that beats π0.5 on the lab sets: the RoboLab π0.5 checkpoint of RLinf is the stock model in PyTorch (27–28% on RoboLab-120, the same); MolmoBot-π0 is trained on the same data as v3; the InSync planner (a 4B model over π0.5, RoboLab-120 17.8% → 30.3% with vague wording) would replace FLUX in the 24 GB slice |
| 5 Dec | Cloud test of the two π0.5 changes on 12 RoboLab tasks | No result: the first VM hung because 8-bit FLUX does not start on an L40S (known, our mistake), the second stopped when the local PC was shut down (the launcher deletes the VM when it stops). $3.12 spent; the changes went to the board untested |

### Run-to-run noise

The same behaviour gives different results in two board runs. v4-push and v3 act the same on 290 of the 320 episodes
(all but the close tasks). On those episodes v4-push solved 27 that v3 did not and lost 31 that v3 solved. A second
run of v3 gave 218 against 219. So one board run varies by about ±6 episodes (±2 points). A change must give more than
that, or we cannot see it in one run.

The cloud tests of 40 episodes vary more. On 14 November the control (the same behaviour as v3) solved 22 of 40,
where v3 solved 26 and 27 of the same 40 episodes on 10 and 11 November: ±4–5 episodes in 40. On RoboLab, one
episode per task, one task moves the mean score by 0.08.

---

## 6–9 December: π0.5 settings one at a time (v10j, v10k), the InSync planner (v10l 0.451) and a study of every team above us

### Summary

- **v10j and v10k** test v10i's two π0.5 changes one at a time: playing slow chunks 1.5× faster (v10j, 0.530) and
  playing 8 of 12 actions (v10k, 0.522). Over seven runs with π0.5 on the lab sets, MolmoSpaces lab stays at 26–29
  and RoboLab lab at 20–27 solved, whatever the setting.
- **v10l** adds a planner: Qwen3.5-4B (bf16, on the /v3 Python environment) looks at the cameras every 10 s and gives
  π0.5 a shorter sub-task instruction (InSync prompts). FLUX was taken out to make room. Our 4×10 cloud test on one
  L40S ($7.59) showed +2 of 20 RoboLab episodes for the planner — noise level.
- **On the board v10l scored 0.451 (22nd of 63).** The robot waited 2–4× longer for its next actions in every set,
  also in MolmoSpaces standard, where the planner never runs. The board runs both simulators at once on one
  quarter-of-a-GPU MIG slice; each planner decision took a median 6.1 s there (4.4 s on the L40S), one at a time, and
  π0.5 and v3 waited for the GPU. With the same two models and no planner, v10e had solved 16 more episodes.
- **Board change (8 December):** the board ranks each team's last scored submission; 4 submissions per day; final
  entries close 13 December 23:59 UTC.
- **Competitor study:** all 16,380 replay videos of the 21 teams above us and the 4 baselines (6.1 GB, on the SSD),
  measured frame by frame, compared task by task with our run, with frame sheets of every team. Full report:
  [`reports/2026-12-09-competitor-analysis/README.md`](reports/2026-12-09-competitor-analysis/README.md) and the PDF
  [`Competitor_Analysis_2026-12-09.pdf`](reports/2026-12-09-competitor-analysis/Competitor_Analysis_2026-12-09.pdf) (60 pages).

### Board results against v10h

| Run | What changed | MS standard | MS lab | RL standard | RL lab | Total |
|---|---|---|---|---|---|---|
| v10h (5 Dec) | reference | 0.640 | 0.491 | 0.617 | 0.418 | **0.541** |
| v10i (5 Dec) | π0.5 keeps 8 + speed 1.5 | 0.700 | 0.473 | 0.485 | 0.491 | 0.537 |
| v10j (6 Dec) | speed 1.5 only | 0.640 | 0.509 | 0.533 | 0.436 | 0.530 |
| v10k (6 Dec) | keep 8 only | 0.660 | 0.491 | 0.572 | 0.364 | 0.522 |
| v10l (6 Dec) | v10k − FLUX + planner | 0.580 | 0.418 | 0.453 | 0.364 | **0.451** |

### Why v10l dropped: the robot waited

The platform records how long the robot stood waiting for actions in every episode (`hold_sum_ms`). v10e has the
same two models as v10l and no planner:

| Set | v10e: share of episode waiting | v10l: share of episode waiting | Longest wait (median) v10e → v10l | Solved v10e → v10l |
|---|---|---|---|---|
| MolmoSpaces standard | 0.18 | **0.37** | 289 → 949 ms | 32 → 29 |
| MolmoSpaces lab | 0.18 | **0.54** | 619 → 2137 ms | 29 → 23 |
| RoboLab standard | 0.17 | **0.43** | 567 → 1267 ms | 16 → 13 |
| RoboLab lab | 0.15 | **0.31** | 433 → 1100 ms | 24 → 20 |

![Robot waiting time, v10e against v10l](reports/2026-12-09-competitor-analysis/figures/holds.png)

The board's policy log shows 1,465 planner decisions (median 6.1 s, longest 14.6 s), served one at a time, so each
episode got a new instruction only every 60–80 s. Some were wrong for the moment ("drop the banana into the basket"
before the banana was picked up). Lesson: test any change that adds GPU work under the board's compute (for example
CUDA MPS at 25%, two simulators at once), not on a whole GPU.

### What the 21 teams above us do differently

| Set | Top 5 (mean solved) | The Risers v10l | Gap |
|---|---|---|---|
| MolmoSpaces standard | 35.2 / 50 | 29 | 6.2 |
| MolmoSpaces lab | 36.8 / 55 | 23 | 13.8 |
| RoboLab standard | 24.4 / 50 | 13 | 11.4 |
| RoboLab lab | 30.8 / 55 | 20 | 10.8 |

- They keep the arm moving: in MolmoSpaces the top 5 move 90% of their working time with 1.7 pauses (≥ 0.5 s) per
  minute; v10l moves 74% with 11.2 (stock π0.5: 88%, 1.7). They finish a success in a quarter of the time limit.
- They solve the common tasks: 22 tasks we fail are solved by 15 or more of the 21 teams; "Take the pen out of the bowl
  and put it on the table" by all 21.
- The largest skill gaps are take-outs and pick-and-place in both lab sets, and multi-object RoboLab tasks.
- They fail like us, only less often: objects knocked over, re-grasps without letting go, sitting on thin objects,
  two-step tasks in the wrong order. We solve 6 tasks that at most 5 other teams solve.

![The board of final entries, 9 December](reports/2026-12-09-competitor-analysis/figures/board.png)

### Next

1. Decide whether to make v10h (0.541) the final entry again before 13 December 23:59 UTC (about 11th on today's
   board; 10th is 0.547).
2. Measure the robot's waiting time in every test, on a board-like GPU share.
3. Remove π0.5's remaining waits (compute the next chunk while the current one plays), then a stronger lab policy.

## 5–6 December: the real robot with FLUX, no pauses for FLUX (v10h), the gap to the top 5 and a faster π0.5 (v10h 0.541 → v10i 0.537)

### Summary

- **Real robot with FLUX (v10g, 4 December):** 3 of 8, the same as π0.5 two days earlier. FLUX's moves look good but
  the arm stops for about 0.33 s after every 12-action chunk.
- **v10h** removes those pauses on the real robot: the router answers each request from FLUX's previous plan, at the
  action that is due, and sends the new observation to FLUX for the next plan. Simulator sessions are untouched.
- **Gap analysis:** we were 14th; the top teams beat us on the two **lab** sets (about −7 and −8 tasks), where π0.5
  runs, not on the standard sets.
- **v10i:** π0.5 replans more often and plays slow chunks faster. Lab sets 53 solved against 50; total 0.537.

### The real robot with FLUX (v10g, 4 December)

Platform plan `128bc7b6a08f896d`: the same 8 tasks as v9.2's run, 1 episode each, 120 s cap. Each run gets random
clutter and a left or right outside camera, so the comparison is per task but not on identical scenes.

| Task | π0.5 (v9.2, 2 Dec) | FLUX (v10g, 4 Dec) |
|---|---|---|
| Yellow block out of the bowl | Success | **Success (15 s)** |
| Move the paper bag left | Success | Success (114 s) |
| Marker in the bag | Success | Fail (32 s) |
| Marker in the glass | Fail (marker fell off) | **Success (85 s)** |
| Marker from the cup onto the box | Ran out of time | Fail (9 s) |
| Toy to the right | Ran out of time | Ran out of time |
| Orange on green | Ran out of time | Ran out of time |
| Pen from the cup to the book | Ran out of time | Ran out of time |
| **Total** | **3 / 8** | **3 / 8** |

All 8 robot sessions routed to FLUX (joint speeds 1.3–2.6e-3 at the first request). Cost 26.67 credits.

Why FLUX was slow: every session gets v3's client stack (15 fps; each answer plays at most 12 actions = 0.8 s; the
next request goes 0.2 s before the chunk ends). FLUX takes about 0.53 s per call on the competition GPU, so the arm
waits about 0.33 s after every chunk: about 112 pauses, ≈37 s of every 120 s episode.

### v10h: answer the robot from FLUX's last plan

FLUX's preset plans 32 actions at 15 Hz. In v10h, for a session routed as the real robot to FLUX (and not worded
"pick ..."), the first request goes to FLUX as before. Every later request is answered at once from the last plan,
starting at the action that is due when the answer starts to play (plan time + 5/15 s; typically action 10), while
the observation goes to FLUX for the next plan. A plan that arrives late is waited for (at most 5 s); a missing plan
falls back to the v10g relay. `ROUTER_PREFETCH=0` gives v10g.

Local test with a stand-in FLUX of 0.53 s per call (`risers/router_v10/v10h_test/`):

| 20 s session | Actions per second | Pauses | Timing error |
|---|---|---|---|
| v10g relay | 10.79 | 17 (5.63 s) | 0.19 s late |
| **v10h** | **15.0** | **0** | ±2 ms |

Cloud check on the real image (H100, no route out, $1.98 with one failed run of my test client): front hash right,
all three models ready (v3 20 s, π0.5 40 s, FLUX 200 s), GPU peak 23,470 of 24,192 MiB. Two real-robot episodes of
4 December replayed at 5 Hz (frames, joints, joint speeds):

| Session | Requests | From a plan | Actions per second | Pauses | Joint jump at a hand-over (median / max) |
|---|---|---|---|---|---|
| Move the toy to the right (120 s) | 150 | 149 | 15.0 | 0 | 0.10 / 0.67 rad |
| Put the marker in the glass (85 s) | 106 | 105 | 15.0 | 0 | 0.06 / 0.54 rad |
| (real robot, v10g FLUX, 4 Dec) | – | – | – | ≈112 | 0.046 / 0.33 rad |
| (real robot, π0.5, 2 Dec) | – | – | – | 0 | 0.077 / 0.73 rad |

The simulator-like sessions in the same check routed as v10f (home pose → FLUX, lab pose → π0.5, 624×352 → v3), and
0 of 210 downloaded simulator episodes would take the new path. Board: **0.541** (v10f 0.531), the difference is noise.
v10h has not run on the real robot yet (12.63 credits left: at most 3 episodes).

### Where the points are: we against the top teams (5 December)

Board on 5 December: we are 14th (v8 0.552); 10th 0.573, 5th 0.595. Tasks solved per set, v10h against the mean of
the best runs of ranks 1–6 (without rank 4, whose episodes were not published yet), from `risers/analysis/gap_1205/gap.py`:

| Set | v10h | Top teams | Gap | Where |
|---|---|---|---|---|
| MolmoSpaces standard (v3) | 32/50 | 32.8 | level | – |
| MolmoSpaces lab (π0.5) | 27/55 | 33.8 | −7 | pick and place −3.6, take-out −1.6, drawers −1.4 |
| RoboLab standard (FLUX) | 22/50 | 23.0 | −1 | several objects 4 vs 7.6 |
| RoboLab lab (π0.5) | 23/55 | 31.2 | −8 | pick and place −5, drawers −2.6 |

The stock π0.5 baseline on the board solves 29 and 23 of the two lab sets, the same as ours, and neither v3 (0 of 25
slides and take-outs) nor FLUX (6 and 16 since the lab change of 27 November) does better there, so routing alone
cannot close the gap. In RoboLab lab, stock π0.5 runs out of time in 18 of 55 tasks, the top teams in 10–14.

### v10i: π0.5 replans more often and plays slow chunks faster

`risers/router_v10/pi05_server.py` (the earlier one is `pi05_server_v10h.py`):

- `PI05_KEEP=8`: after the 3 lead actions are dropped, 8 actions (0.53 s) are returned instead of 12, so π0.5 sees the
  scene again sooner.
- `PI05_SPEED=1.5`: when no joint moves more than 0.08 rad from the first to the last action of a chunk, the chunk is
  resampled every 1.5 actions (linear in the joints, nearest action for the gripper): the same path in less time.
- `PI05_KEEP=12 PI05_SPEED=1` give v10h exactly (unit tests).

Board (5 December, submission `12eccdc8bd4287be`):

| Set (model) | v10h | v10i | Change |
|---|---|---|---|
| MolmoSpaces standard (v3, unchanged) | 0.640 | 0.700 | +3 tasks (noise) |
| MolmoSpaces lab (π0.5) | 27/55 | 26/55 | −1 |
| RoboLab standard (FLUX, unchanged) | 0.617 | 0.485 | −0.13 (noise: all 50 sessions on FLUX as before) |
| RoboLab lab (π0.5) | 23/55 | **27/55** | **+4** |
| **Total** | **0.541** | **0.537** | −0.004 |

Lab sets by task type (tasks solved, v10h → v10i):

| Type | MolmoSpaces lab | RoboLab lab |
|---|---|---|
| Pick and place | 7 → 10 | 6 → **11** |
| Take out | 9 → 8 | 9 → 9 |
| Slide | 9 → 6 | 7 → 6 |
| Drawer | 2 → 2 | 0 → 1 |
| Two steps | 0 → 0 | 1 → 0 |

The slow-chunk rule fired on about 60% of π0.5's answers, not only on hesitation, so in effect π0.5 moved 1.5×
faster most of the time. One run: the +3 on the lab sets is within the noise; the direction (more pick and place,
fewer time-outs) is the one we aimed at.

---

## 3–4 December: three models in one image, and the board drops the rig descriptor (v10c 0.370 → v10d 0.418 → v10e 0.530 → v10f 0.531)

### Summary

| Date (UTC) | What happened | Result |
|---|---|---|
| 3 Dec | Fit v3, π0.5 DROID and FLUX 3 Action into one image and one 24 GB GPU slice (int8 weights, see below) | Image **v10c**: 53.0 GB unpacked (limit 55), H100 cloud test offline passed, GPU 23,470 of 24,192 MiB |
| 3 Dec | v10c on the board | **0.370**: every session went to π0.5. MolmoSpaces standard **0.06** |
| 3 Dec | Cause: since about 17:34 UTC on 2 December both simulators send the rig descriptor of the real robot (`''`). The router read `''` as the real robot | Organisers' e-mail of 3 December: the simulators now send the descriptor of the real DROID robot, on purpose |
| 3 Dec | **v10d**: with no rig, frame size and wording decide; MolmoSpaces standard (624×352) → v3 / π0.5, every 640×360 session → FLUX | **0.418**: MolmoSpaces standard back to **0.68**, but FLUX scored only 6/55 on MolmoSpaces lab |
| 4 Dec | **v10e**: every 640×360 session → π0.5 instead of FLUX | **0.530**, our best since v9 |
| 4 Dec | Downloaded the stored episodes of v10e and of our real-robot run (`positronic eval download`): RoboLab standard always starts at the DROID home pose, the lab sets and the real robot near a different "lab" pose | A new signal in the first request: the arm's joint state |
| 4 Dec | **v10f**: RoboLab standard (start at the home pose) → FLUX, the rest as v10e | **0.531**; RoboLab standard 0.518 → 0.558, both MolmoSpaces parts a little lower on the same routing (noise); the finale entry |

### Fitting three models into 24 GB and 55 GB

v8 (v3 + FLUX) and v9 (v3 + π0.5) each held two models. The top teams score well on MolmoSpaces lab and RoboLab
standard at once; we had one or the other. Three models needed about 29.7 GB of GPU against the 24.2 GB slice, and
about 70 GB of image against the 55 GB limit. Each model was shrunk without a rebuild of its server:

| Model | Change | GPU before → after | Check against bf16 |
|---|---|---|---|
| v3 (MolmoBot-Img) | int8 per row for the 144 linear layers of the language model (3.63 of 5.0 B weights), stored as `model_q8.pt` (6.37 GB, the fp32 checkpoint was 20 GB) | weights 9.31 → 5.93 GiB, peak 10.05 → 6.67 GiB | joint actions differ by 0.0020 rad; two bf16 seeds differ by 0.032 (16× more). Call 0.227 → 0.264 s |
| π0.5 DROID | int8 for the 12 Gemma weight tensors (2.41 B weights) in the JAX parameter tree; openpi casts each weight right before use, so XLA dequantises layer by layer | in use 6.41 → 4.11 GiB | 0.0015 rad (call-to-call spread 0.046). Reply 0.075 → 0.065 s |
| π0.5 DROID | JAX's default allocator grows in doubling steps (2.5 → 4.5 → 8.6 GB), so π0.5 took 8.6 GB on the card whatever its size: `XLA_PYTHON_CLIENT_ALLOCATOR=platform` | 8,660 → 4,898 MiB (board-like test) | – |
| FLUX 3 Action | already 8-bit (v5 on); its text encoder (language part only) stored int8, `risers_q8.safetensors` 4.03 GB, run on the CPU in bf16 | – (CPU) | text embeddings 1.5% off bf16; loads in 38 s |

Code: `risers/int8/` (converters and measurement scripts) and `risers/router_v10/` (`risers/risers_v3q8.py`,
`risers/risers_pi05q8.py`, `risers_flux_te_q8.py` load the int8 files at server start). The image is put together
from the layers of v9.2 and v8 with no Docker (`router_v10/compose_v10.py`); π0.5's Positronic tree moves to
`/pi05pos` so it does not clash with FLUX's `/positronic`. Size: 53.02 GB unpacked, 34.94 GB gzip.

Routing in v10c (as v9.2 plus FLUX): MolmoSpaces descriptor → v3 for its skills, π0.5 for the rest; RoboLab
descriptor → FLUX; the real robot (descriptor `''`) → π0.5. Every session uses v3's client stack.

### Cloud tests of v10 (3 December, $5.19 in all)

| Run | GPU | Result |
|---|---|---|
| 1 | L40S | FLUX's text-encoder loader asked the Hugging Face cache for the full snapshot, whose bf16 files we had removed: `IncompleteSnapshotError`. Fixed by reading the int8 file by path (v10b) |
| 2, 3 | L40S | FLUX hung at its first call. Cause: 8-bit FLUX hangs in Triton autotuning on SM89 GPUs (L40S, RTX 4070), as seen on 25 November. A larger FLUX memory cap (v10c) did not change it |
| 4 | **H100** | **Passed**: offline network, all three ready (FLUX after 196 s), 11 MolmoSpaces sessions in 3 streams at once, routing right. GPU peak per process: v3 7,588 + π0.5 4,898 + FLUX 10,984 = **23,470 of 24,192 MiB**. Episodes (function check only): v3 4/6, π0.5 1/2, FLUX 0/3 |

### Board results

| Part (episodes) | v9.2, 2 Dec | v10c, 3 Dec | v10d, 3 Dec | v10e, 4 Dec | **v10f, 4 Dec** |
|---|---|---|---|---|---|
| MolmoSpaces standard (50) | 0.620 | 0.060 | **0.680** | 0.640 | 0.620 |
| MolmoSpaces lab (55) | 0.491 | 0.509 | 0.109 | **0.527** | 0.491 |
| RoboLab standard (50) | **0.597** | 0.457 | 0.593 | 0.518 | 0.558 |
| RoboLab lab (55) | 0.382 | **0.455** | 0.291 | 0.436 | **0.455** |
| **Total** | 0.523 | 0.370 | 0.418 | 0.530 | **0.531** |
| Sessions per model (policy logs) | – | π0.5 all | v3 / π0.5 on 624×352, FLUX on 640×360 | v3 / π0.5 on 624×352, π0.5 on 640×360 | as v10e, but FLUX for 640×360 at the home pose |

No errors or late answers in any of the four runs. The policy logs also show that the platform ran each image in at
least two copies at once, as the organisers' e-mail of 3 December says.

**Why v10c failed.** Every request of v10c carried `descriptor: ''`. In the earlier board logs it was
`remote.molmo_spaces.droid` (1,491 sessions) or `remote.robolab.droid` (1,101); the first `''` sessions appear at
17:34 UTC on 2 December. v10c sent them all to π0.5, which solves 3 of 50 MolmoSpaces standard tasks.

**What is left to tell the simulators apart.** MolmoSpaces standard renders 624×352 and uses its own wordings
("pick up the X."). MolmoSpaces lab, RoboLab and the real robot all arrive at 640×360, and the MolmoSpaces lab tasks
use the same texts as RoboLab tasks. Replaying 2,570 earlier board sessions with the descriptor blanked: all 1,095
RoboLab sessions and 750 of 1,475 MolmoSpaces sessions route as before; the other 725 (MolmoSpaces lab) look the same
as RoboLab. So one model must take the whole 640×360 pool.

**Which model for the 640×360 pool.** v10c (π0.5) and v10d (FLUX) measured both on the same board:

| 640×360 part | π0.5 (v10c) | FLUX (v10d) |
|---|---|---|
| MolmoSpaces lab | **28/55** | 6/55 |
| RoboLab standard | 14 solved (0.457) | **21 solved (0.593)** |
| RoboLab lab | **25/55** | 16/55 |
| **Successes** | **67** | 43 |

FLUX solved 15–16 of 55 MolmoSpaces lab tasks in late November. Its fall to 6 is likely the organisers' change of
27 November to the lab tasks (the gripper closes further for the same command, and the arm lost its joint torque
bias). v10e sends the pool to π0.5 and kept v10d's MolmoSpaces standard routing: 0.530.

### A new signal: the arm's start pose (v10f)

positronic 0.4.13 can download every file a board run stored (`positronic eval download`). We downloaded the four
parts of v10e (about 9.5 GB) and the 8 episodes of our real-robot run of 2 December, and compared what the policy
sees in its first request: the joint state, the gripper, the timing and the camera frames
(`risers/analysis/v10_signal/features.py`, `compare.py`).

| Source (episodes) | Frames to the policy | Start joint state (rad) | Joint 4 |
|---|---|---|---|
| RoboLab standard (50) | 640×360 | `[0, −0.628, 0, −2.513, 0, 1.885, 0]`, the DROID home pose, the same in every episode | **−2.51** |
| RoboLab lab (55) | 640×360 | `[−0.029, −0.267, −0.052, −1.645, −0.054, 1.579, 0.089]`, the same in every episode | −1.65 |
| MolmoSpaces lab (55) | 640×360 | the same "lab" pose as RoboLab lab | −1.65 |
| Real robot (8, 2 Dec) | 640×360 | near the lab pose, ±0.03–0.09 per joint | −1.58 to −1.71 |
| MolmoSpaces standard (50) | 624×352 | random, near the home pose | −2.37 to −2.54 |

The router already reads the first request, and `robot_state.q` is in it. Rule of v10f: a 640×360 session (not
MolmoSpaces by size or wording) whose start joint 4 is below **−2.1** goes to FLUX; the rest to π0.5 as in v10e.
The margin is about 0.4 rad on each side. If the hidden re-run moves RoboLab standard's start pose far from home,
those sessions fall back to π0.5, which is v10e. The real robot is left on π0.5: telling it apart from the lab
simulators would rely on the lab pose staying exact, and the re-run may change it.

Test before the submission (`test_v10f.py`): requests packed as the client packs them, with the start joint states of
the 268 downloaded episodes, through v10f's own parser: RoboLab standard 50/50 → FLUX, every lab and real-robot
episode → π0.5, MolmoSpaces standard unchanged, a request with no joint state → π0.5.

On the board the rule was exact: FLUX got all 131 sessions that started at joint 4 = −2.51, π0.5 all 264 at −1.64.
RoboLab standard rose from 0.518 (π0.5, v10e) to 0.558 (FLUX); FLUX scored 0.593 on it in v10d. Both MolmoSpaces parts
fell a little on the same routing as v10e (0.64 → 0.62, 0.527 → 0.491), which is the noise of one run. So v10f is
expected about 0.01–0.02 above v10e; one run cannot show a gain that small.

### What we learnt

- **A routing signal can disappear.** The descriptor was the documented way to tell the simulators apart, and it
  went away between two submissions. A fallback must be tested, not assumed.
- **Check the routes of a board run, not only the score.** The policy log of v10c showed the cause in its first line
  (`route pi05 (real robot; rig '')`).
- **Download the episodes of a run.** The stored episodes showed a signal (the start pose) that the policy log and
  the score never showed.
- **8-bit FLUX must be tested on the board's GPU class.** It hangs on SM89 cloud GPUs and works on H100.
- **Trade-off for the finale:** the real robot also sends 640×360 and starts near the lab pose, so v10e and v10f give it π0.5. On the real-robot board
  data (2 December) π0.5 solves 49% of the tasks and FLUX 55%. But only a team that qualifies in the hidden re-run
  reaches the robot.

---

## 27 November – 1 December: rig descriptor, skill routing and π0.5 (final entry 0.507 → 0.552, rank 8 of 56)

### Summary

| Date (UTC) | What happened | Result |
|---|---|---|
| 29 Nov | v5 submitted again (the same image) | **0.459**: RoboLab lab fell from 0.455 to 0.309. The same image varies by ±0.05 per part |
| 29 Nov | Router **v6**: frame size decides (MolmoSpaces renders 624×352, RoboLab 640×360) | Cloud test: lab-worded MolmoSpaces **28/40** against 22/40 for v5's routing. Board **0.506**: the size rule never fired, because the MolmoSpaces *lab* set also sends 640×360 |
| 29 Nov | Found the **rig descriptor**: every observation carries `descriptor` (`remote.molmo_spaces.droid` or `remote.robolab.droid`) | The platform's own way to tell the simulators apart (docs: "lets a multi-embodiment policy adapt to the current robot") |
| 30 Nov | Router **v7**: descriptor decides, all MolmoSpaces → v3 | Board **0.472**. Routing was right, but v3 failed every slide and take-out of the lab set (0/25) |
| 30 Nov | Router **v8**: descriptor + skill. v3 only for the skills it learnt | Board **0.552** (MolmoSpaces 0.505, RoboLab 0.599). **New best, rank 8 of 56** |
| 1 Dec | Router **v9**: v3 + **π0.5 DROID** in place of FLUX | Built and checked offline in the cloud ($1.23). Board **0.550**: MolmoSpaces lab 32/55 (best part ever), RoboLab standard down to 0.468. Same total as v8, better image for the real robot |

### All runs on the stage-2 board

| Part (episodes) | v5, 26 Nov | v5, 29 Nov | v6, 29 Nov | v7, 30 Nov | **v8, 30 Nov** |
|---|---|---|---|---|---|
| MolmoSpaces standard (50) | 0.720 | 0.640 | 0.700 | 0.660 | **0.680** |
| MolmoSpaces lab (55) | 0.273 | 0.273 | 0.291 | 0.218 | **0.345** |
| RoboLab standard (50) | 0.608 | 0.649 | 0.643 | 0.643 | **0.618** |
| RoboLab lab (55) | 0.455 | 0.309 | 0.418 | 0.400 | **0.582** |
| **Total** | 0.507 | 0.459 | 0.506 | 0.472 | **0.552** |

Results: `risers/competition_runs/stage2_1127_1201/` (`<id>.<part>.json`, `<id>.status.json`). Task types:
`cmp5.py`, from the task IDs, with `stage2_1124_1126/categorise_tasks.py`.

### v6: route by frame size (did not help)

v5 routed by wording. The MolmoSpaces lab set uses the same wording as RoboLab ("Put the banana in the basket"), so v5
sent it to FLUX, a model that is poor in MolmoSpaces. v6 added a rule: MolmoSpaces renders its cameras at 624×352,
below FLUX's 640×360 bound, so a session with all frames below the bound goes to v3.

| Cloud test, 29 Nov (40 MolmoSpaces episodes, 15 RoboLab) | Result |
|---|---|
| Standard wording, v6 | 26/40 (v5 test of 25 Nov: 27/40) |
| **Lab wording, v6 (size rule → v3)** | **28/40** |
| Lab wording, v5 routing (→ FLUX) | 22/40 |
| RoboLab, v6 | 10/15 (v5: 9/15) |
| Local, v3 alone, lab wording (`eval_local/run_v3_lab40_local.sh`) | 25/40 |

On the board v6 scored 0.506, the same as v5. **The lab set of MolmoSpaces sends 640×360 frames**, the same as
RoboLab, so the size rule never fired on the board. Our test used the standard MolmoSpaces scenes with lab wording,
and those render at 624×352.

### The rig descriptor and v7 (routing right, model wrong)

positronic's harness puts `descriptor` into every observation (`inputs[keys.DESCRIPTOR] = self._embodiment.descriptor`):
`remote.molmo_spaces.droid` for MolmoSpaces and `remote.robolab.droid` for RoboLab. The real robot sends `''`. v7
sent every MolmoSpaces session to v3 and every RoboLab session to FLUX. The board log showed every session on the
intended model, with no errors. But the total fell to 0.472:

| MolmoSpaces lab task type (episodes) | FLUX (v5, v5, v6) | v3 (v7) |
|---|---|---|
| Pick and place into or onto (14) | 2, 2, 3 | **11** |
| Take out, or onto the table (15) | 4, 7, 8 | **0** |
| Slide left, right or forward (10) | 7, 4, 3 | **0** |
| Drawers (7) | 0, 1, 1 | 0 |
| Flip, stack, other (9) | 2, 1, 1 | 1 |
| **Total (55)** | 15, 15, 16 | 12 |

**Why:** v3 (MolmoBot) learnt four skills in MolmoSpaces houses: pick, pick and place onto an object, open, close.
Its rewording (`steps.py`) turns "Put the X in the Y" into its training wording ("Pick up the X and place it in or on
the Y"), so pick and place went up to 11/14. A slide ("Move the basket to the right") stays as it is, and a take-out
becomes "place it in or on **the table**": the table is not a target that v3 learnt. **Why our test missed it:** the
standard MolmoSpaces scenes have only pick, pick and place, open and close tasks. The lab set (not public) is about
60% slides, take-outs, drawers and flips.

### v8: route by skill (helped: 0.552, rank 8)

`risers/router_v8/route_rule.py`, `v3_skill()`: a MolmoSpaces session goes to v3 only for a skill that v3 learnt:

- the MolmoSpaces standard wordings, or
- a pick and place of one object into, onto or next to another object, read by v3's own rewording
  (`v3_steps.py`, a copy of v3's `steps.py`), with a target that is not a surface or a drawer
  (table, counter, floor, desk, drawer).

Every other MolmoSpaces task, all of RoboLab, and the real robot (descriptor `''`) go to FLUX. A fake-model test
(`router_v8/test/run_test.py`, 13 cases at once) passed. The image is v7 + one 12 KB layer.

| MolmoSpaces lab task type (episodes) | v5/v6 (FLUX) | v7 (v3) | **v8** |
|---|---|---|---|
| Pick and place (14) | 2–3 | 11 | **10** (v3) |
| Take out (15) | 4–8 | 0 | **7** (FLUX) |
| Slide (10) | 3–7 | 0 | **1** (FLUX) |
| Drawers (7) | 0–1 | 0 | 0 |
| Flip, stack, other (9) | 1–2 | 1 | 1 |
| **Total** | 15–16 | 12 | **19** |

The board log: 65 MolmoSpaces sessions on v3 (50 standard, 15 lab pick and place), 38 lab sessions on FLUX, all
RoboLab on FLUX, 0 failed FLUX sessions, 21.2 GB of GPU memory.

**What was luck:** RoboLab lab went to 32/55, but RoboLab did not change from v7. The same FLUX setup scored 25, 17,
23, 22 and 32 on that part in five runs. Slides on FLUX (1/10) were below their usual 3–7. With these averages, v8's
expected total is about **0.535**. The board keeps the best run, so 0.552 stays.

### Where the points are: the stock baselines on the same board

The organisers ran stock models on this board. Per part (successes):

| Model | MolmoSpaces standard (50) | MolmoSpaces lab (55) | RoboLab standard | RoboLab lab (55) | Total |
|---|---|---|---|---|---|
| π0.5 DROID | 5 | **29** | 0.51 | 23 | 0.392 |
| MolmoAct2 DROID | 8 | 27 | 0.25 | 24 | 0.341 |
| GR00T N1.7 DROID | 7 | 24 | 0.43 | 10 | 0.297 |
| **Our v8** | **34** | 19 | **0.62** | **32** | **0.552** |

| MolmoSpaces lab task type | π0.5 | FLUX (our runs) | v3 |
|---|---|---|---|
| Pick and place (~14) | 9 | 2–3 | **10–11** |
| Take out (~14) | 8 | 4–8 | 0 |
| Slide (10) | **8** | 1–7 | 0 |
| Drawers (7) | **3** | 0–1 | 0 |

No model does every part well. Models trained on real DROID robot data (π0.5, MolmoAct2) are good on the lab sets
(simulated copies of a real lab) and poor in the MolmoSpaces houses. v3 is the reverse. The top-10 teams average
29/55 on MolmoSpaces lab; the leader (0.694) has 44/55.

### v9: v3 + π0.5 DROID (board 0.550, the same as v8; MolmoSpaces lab 19 → 32/55)

**Why π0.5:** it uses 10 GB of GPU memory (`positro/pi05-droid`, the organisers' example image), so it fits beside
v3. It is the best stock model on slides and drawers. And the **finale runs the last scored image on the real robot**,
while the board rank uses the best score. The MolmoSpaces lab set copies the real lab's tasks (the same tasks as the
platform's real-robot check of 10 November), and there π0.5 solves 29/55 against about 15 for FLUX. v3 solved 0 of 27
on the real robot.

**Why not three models:** v3 (11 GB) + FLUX (11 GB) + π0.5 (10 GB) = 32 GB. A competition run gets 24,192 MiB, and
MolmoSpaces and RoboLab sessions reach the container at the same time (v7 log), so the router cannot swap models.

| Pair (each fits 24 GB) | Expected total (board averages) |
|---|---|
| v3 + FLUX (v8) | about 0.535 |
| π0.5 + FLUX (v3 out) | about 0.53: π0.5 adds lab episodes, but MolmoSpaces standard falls without v3 |
| **v3 + π0.5 (v9)** | **about 0.54**: MolmoSpaces lab up, RoboLab standard down (FLUX 0.63 against π0.5 0.51) |

So on the board v9 is about the same as v8. The gain is for the real robot.

**How v9 is built** (no Docker build; `risers/tools/oci_compose_v9.py`):

1. Router v8 without FLUX's two layers (weights, venv).
2. One layer that deletes the old `/positronic` (FLUX's tree).
3. The layers of `positro/pi05-droid` that hold uv, the openpi venv (Python 3.11, JAX with its own CUDA wheels),
   `/openpi`, positronic 0.4.12 and its venv, the checkpoint (12.4 GB) and the tokenizer, **byte for byte**. The
   Ubuntu and CUDA base layers stay out.
4. The router layer: `front.py`, `route_rule.py`, `v3_steps.py`, `pi05_server.py`, and `libnss-myhostname` with
   `nsswitch.conf` (openpi looks up the container's own name, which fails with no network).

Because the π0.5 layers are byte for byte the official ones, Docker Hub mounted them from `positro/pi05-droid`: the push
took 23 s. Size: 30.0 GB compressed, 43.1 GB unpacked, 150,068 entries (limits 50 GB, 55 GB, 3.3 M;
`tools/oci_unpacked_size.py`).

**Two details of the router** (`risers/router_v9/`):

- Every session gets **v3's own ready message**, so every session runs v3's client stack (15 fps, 0.7667 s chunks,
  0.2 s lead, 640×640 bound). FLUX's stack had a `TrajectoryPlayer` for FLUX's timed trajectories; v3 and openpi
  answer plain chunks. All three servers use protocol V2.
- The client asks for the next chunk 0.2 s early, so the first 3 actions of a π0.5 chunk (15 actions) are in the past
  when it starts. `pi05_server.py` drops them, as v3 drops 4.

**Cloud check, 1 December** (one L40S, the image on a Docker network with no route out; `cloud_job/cloud_v9.sh`,
`cloud_v9/`):

| Check | Result |
|---|---|
| Internet and outside names inside the container | None (as on the platform). Own host name: resolves |
| Both models ready | **66 s** (v3 20 s, π0.5 42 s) |
| Routing | Lab-worded pick, open and close → π0.5; "put the X on the Y" → v3 |
| GPU memory of the two models | **19.5 GB** of 24.2 GB (v8: 21.2 GB) |
| Errors | No failed session, no out-of-memory |
| Episodes (standard scenes, lab wording) | v3 2/2, π0.5 1/4 (π0.5 is weak in the houses; on the board v3 keeps those) |

The check cost $1.23. Submitted on 1 December, 11:00 UTC (`7a2e6d59b12faca3`).

**Board result, 1 December 13:45 UTC:** total **0.550** against 0.552 for v8. No errors in the four policy logs.

| Part | v8 (v3 + FLUX) | **v9 (v3 + π0.5)** | Change |
|---|---|---|---|
| MolmoSpaces standard (50) | 0.680 (34) | 0.640 (32) | −2 episodes (both send these to v3; this part varied 32–36 over our last six runs) |
| MolmoSpaces lab (55) | 0.345 (19) | **0.582 (32)** | **+13**: slides 1 → 9/10, drawers 0 → 4/7 |
| RoboLab standard (50) | 0.618 (23 solved) | 0.468 (16 solved) | −7: "several objects into a bin" 13 → 9 of 27 |
| RoboLab lab (55) | 0.582 (32) | 0.509 (28) | −4 (FLUX varied 17–32 over five runs; 28 is above its mean of 24) |
| **Total** | **0.552** | **0.550** | −0.002 |

Successes by task type, our last six board runs (FLUX runs: v5, v5, v6; v7 = all MolmoSpaces on v3):

| MolmoSpaces lab | v5 26 Nov | v5 29 Nov | v6 | v7 | v8 | **v9** | n |
|---|---|---|---|---|---|---|---|
| Take out, or onto the table | 4 | 7 | 8 | 0 | 7 | 7 | 15 |
| Pick and place into or onto | 2 | 2 | 3 | 11 | 10 | 8 | 14 |
| Slide left, right or forward | 7 | 4 | 3 | 0 | 1 | **9** | 10 |
| Drawers | 0 | 1 | 1 | 0 | 0 | **4** | 7 |
| Flip, spatial, lid, stack, two steps | 2 | 1 | 1 | 1 | 1 | 4 | 9 |
| **Total** | 15 | 15 | 16 | 12 | 19 | **32** | 55 |

| RoboLab standard | v5 26 Nov | v5 29 Nov | v6 | v7 | v8 | **v9** | n |
|---|---|---|---|---|---|---|---|
| Several objects into a bin or box | 11 | 12 | 13 | 11 | 13 | 9 | 27 |
| Pick and place into or onto | 7 | 5 | 6 | 6 | 5 | 5 | 10 |
| Stack or unstack | 2 | 3 | 3 | 3 | 2 | 2 | 5 |
| Spatial, two steps, flip | 4 | 5 | 5 | 6 | 3 | 0 | 8 |
| **Total** | 24 | 25 | 27 | 26 | 23 | **16** | 50 |

**What it shows:**

- **π0.5 behind v3's client stack works.** MolmoSpaces lab 32/55 is our best part ever, above stock π0.5 alone
  (29/55) and the top-10 mean (29/55), because v3 still takes the object pick-and-place tasks.
- **π0.5 is weaker than FLUX on RoboLab standard**, as the stock run showed (stock π0.5 16/50 solved, v9 16/50).
  The loss is mostly in the multi-object bin tasks, which need long, steady sequences.
- **The two trade almost exactly**, so the board total is unchanged. The expected level of each is about 0.53–0.54;
  v8's 0.552 and v9's 0.550 both had a good RoboLab lab draw.
- **For the finale v9 is better:** the MolmoSpaces lab set copies the real lab rig, and there v9 solves 32/55 against
  v8's 19/55. The rank uses v8's 0.552 either way, so v9 stays the last scored image.

### What we learnt

- **A test must hold the task types of the board.** v7 passed every test we had, because our test scenes had no
  slides or take-outs.
- **Route by skill, not by benchmark.** One model per simulator lost points in both directions.
- **One board run is noisy:** ±0.05 per part, ±0.03 total. RoboLab lab spread 17–32 of 55 with no change.
- **The finale and the board reward different things.** The rank keeps the best score; the real robot gets the last
  image.

---

## 24–26 November: why the router failed on the board, and how router v5 recovered (final entry 0.481 → 0.507, rank 3 of 26)

### Summary

| Date (UTC) | What happened | Result |
|---|---|---|
| 24 Nov | Router v2 (close push for v3, FLUX without its 1.25× approach speed-up) submitted | **MolmoSpaces 0.40, RoboLab errored**: the router put the wrong model on most episodes |
| 24 Nov | Study of the platform logs | Cause found: the platform runs MolmoSpaces and RoboLab **in one shared container**, and the router chose its model once, from the first task |
| 25 Nov | The 19 November router submitted again (its 0.659 + 0.609 run was the best we had) | 0.6625 + **0.300** = **0.481**: the same flaw the other way round (RoboLab ran on v3) |
| 25 Nov | Router v4: both models loaded at once, the model chosen per episode, FLUX in 8-bit to fit 24 GB | Cloud test with both benchmarks mixed: MolmoSpaces 29/40, **RoboLab 1/15**. Not submitted |
| 25 Nov | Router v5: v4 + every session gets FLUX's client timing | Cloud test: MolmoSpaces **27/40**, RoboLab **9/15**. Submitted |
| 26 Nov | Board result of v5 (`3075221bae52755`) on the new stage-2 board | **0.507, rank 3 of 26**. Both models served at once with no errors |

### Why router v2 failed: the "shared seat"

The router of 19 November (and v2, built the same way) started v3 and **switched the whole container to FLUX** when
the first non-MolmoSpaces task arrived. It never switched back. We built it so because we read that the platform runs
each part of a submission in its own container. That was true on 19 November only by chance.

The platform's logs of the v2 run showed the real set-up: **one running container serves every evaluation of the
image, MolmoSpaces and RoboLab together** (the platform calls it a shared seat). Both parts started at 12:14 UTC:

1. A RoboLab task ("Take the bananas out…") reached the container first, so the router switched everything to FLUX.
2. The MolmoSpaces episodes then went to the same container: **247 of 320 ran on FLUX**, a model that is poor at
   MolmoSpaces. Only 73 ran on v3, after the container was restarted. MolmoSpaces fell to **0.40**.
3. RoboLab **errored** (`latency_budget_exceeded`): while v3 stopped and FLUX loaded, 3 waiting episodes missed the
   platform's reply deadline.

| Submission | RoboLab ran (UTC) | MolmoSpaces ran (UTC) | Overlap | MolmoSpaces | RoboLab |
|---|---|---|---|---|---|
| Router, 19 Nov (`7ccfcc0950bd4651`) | 11:18–11:58 | 13:38–14:37 | **none** (1 h 40 min apart, after a platform fault on the first try) | 0.659 | 0.609 |
| Router v2, 24 Nov (`58c2a3f0c8ca5419`) | 12:14–12:40 | 12:14–13:40 | **both at 12:14** | **0.40** | **errored** |
| Router, 25 Nov (`54b53f6160020c28`) | from 00:41 | from 00:21 | **yes** | 0.6625 | **0.300** |

On 25 November MolmoSpaces came first, so the container stayed on v3 and **every RoboLab episode ran on v3** (the
logs show no FLUX session). RoboLab fell from 0.609 to 0.300.

**Why our cloud tests did not catch it:** every cloud test sent only one benchmark to the container, so the first task
always chose the right model. The board mixes both.

**What we got wrong first:** v2's image had been relabelled from Docker to OCI media types so that `skopeo` could push
it, and we first blamed that. An offline test of the pure v2 image (its own VM, internet blocked) ran RoboLab on FLUX
with no error (2/5 episodes on FLUX), and the platform logs then showed the shared container. The format was not the
cause.

**Why it matters for the final:** the rules keep each team's **best** total on the public board, but the final
entry is the **last scored** stage-2 submission. The organisers run it again with more episodes, where both benchmarks
will again share a container. So the 0.634 on the board was not repeatable, and our final entry was the 0.481 of
25 November.

A third submission on the new board (`1dd3f83e683c502`, 25 Nov 13:44 UTC) ended with `latency_budget_exceeded` on both
MolmoSpaces parts before any episode scored. It is not in our submit logs. It used the day's one submission.

### The fix: both models loaded, the model chosen per episode (router v4)

The router must choose **per episode, from that episode's task**, and never stop or start a model during a run. That
means both models on the GPU at once. In bfloat16 they need about 40 GB; the board's GPU is a **24 GB** slice of an
RTX PRO 6000 (checked on the platform's pages).

| Part | Memory |
|---|---|
| v3 (MolmoBot-Img-DROID, bfloat16) | 10.97 GB |
| FLUX 3 Action, **8-bit weights** (`variants/gd-fp8r`, 7.1 GB file, from the model's own repository) | 10.98 GB |
| **Peak, both serving at once** (cloud test) | **22.1 GB** of 24.2 GB |

How v4 works (`risers/router_v4/front.py`):

1. At boot it starts v3 (port 8001) and 8-bit FLUX (port 8002) side by side. Both stay loaded.
2. Every session opens on v3, and the front passes the client's handshake through.
3. The front reads the task of the first request. A MolmoSpaces wording stays on v3, byte for byte. Any other
   wording (RoboLab, the real robot) gets a FLUX session with the same handshake: the front closes the v3 session and
   relays the rest of the episode to FLUX, swapping the two session IDs in each message.
4. Sessions of both kinds run at the same time. No model ever waits for another to start.

Building the image:

| Step | How |
|---|---|
| Swap FLUX's bf16 weights for the 8-bit ones | `risers/tools/oci_swap_flux_variant.py`: streams the 15 GB FLUX layer, drops the bf16 file, adds the 8-bit files, sets `FLUX_POLICY_SUBFOLDER=variants/gd-fp8r`. No rebuild, no internet in the image |
| Add the router code as one small layer | `risers/tools/oci_add_layer.py` |
| Push | `skopeo copy --preserve-digests` from the OCI folder to Docker Hub |

Bugs the cloud tests found before any submission:

| Problem | Fix |
|---|---|
| The 8-bit FLUX hung for 2 h 47 min in Triton autotuning on our local RTX 4070 (SM89, which its code marks "not validated") | Tested on an H100 in the cloud instead: ready in about 200 s |
| v3 crashed with `TypeError: close_push_after` (v4 was built on the image of 19 November, whose v3 code is older than v2's flags) | Added v2's v3 code layer before the router layer (image v4b) |
| FLUX ran out of memory at start: it measured the GPU's used memory, counted v3's 11 GB as its own context and gave itself 630 MiB | `backend_fit.py`: if the measured context is above 1.5 GB, assume 768 MiB (the GPU is shared with v3). FLUX's cap became 11.5 GB (image v4c) |

### Cloud test of v4: both benchmarks mixed into one container

This test copies the board's set-up: the **pure image** runs on its own H100 VM with `--cpus=14`, and a firewall lets
the container reach only the private network (no internet). A second VM (L40S) runs both simulators. RoboLab starts
first (3 tasks × 5 copies), and the 40 MolmoSpaces test episodes (4 streams) start 60 s later, all into the same
container.

| | v4 | Reference |
|---|---|---|
| MolmoSpaces, 40 episodes (v3) | **29/40** | v3 alone: 25–27/40 |
| RoboLab, 3 tasks × 5 (8-bit FLUX) | **1/15** | bf16 FLUX on the same tasks: 5/11 and 4/10 |
| Episodes on the wrong model | **0** | v2 on the board: 247 of 320 |
| Errors (latency, out of memory, crashes) | **0** | |
| Peak GPU memory | 22.1 GB | limit 24.2 GB |

Routing was right, but RoboLab was far too low. The cause is the protocol: the server sends a session's **client
settings** (its "ready" message) **before** the client sends the task. So v4 had to give every session v3's settings,
including the RoboLab sessions served by FLUX:

| Client setting | v3 | FLUX (`droid_retry_1step`) |
|---|---|---|
| Action chunk played per call | 0.77 s | **2.2 s** |
| Next call starts ahead by | 0.2 s | 0.35 s |
| Camera frame | 640×640 | 640×360 |
| Retry after a miss | no | **yes** |

With v3's short chunks FLUX made about **3× more calls per episode**. RoboLab counts thinking time against the
episode, so the arm spent much of each episode waiting. v4 was not submitted.

### Router v5: every session gets FLUX's client settings

v5 (`risers/router_v5/front.py`) opens one FLUX session at boot, captures its ready message, and sends it to every
client in place of v3's (with v3's session ID put in). So **every session runs FLUX's client settings**, whichever
model serves it. The open question was whether v3 still works with 2.2 s chunks on MolmoSpaces.

Local test with fake models (`risers/router_v5/test/`): 4 commands per session for both models, all pass. Cloud test,
the same mixed set-up as v4:

| | **v5** | v4 | Earlier reference |
|---|---|---|---|
| **MolmoSpaces total (v3)** | **27/40** | 29/40 | v3 alone: 25–27/40 |
| Close (DataGen) | 4/5 | | |
| Close (HardBench) | 5/5 | | |
| Open (DataGen) | 1/5 | | |
| Open (HardBench) | 1/5 | | |
| Pick (HardBench) | 11/14 | | |
| Pick and place (DROID) | 5/6 | | |
| **RoboLab total (8-bit FLUX)** | **9/15** | 1/15 | bf16 FLUX, best runs |
| BBQ sauce in bin | **4/5** | 0/5 | 0/5 and 4/5 |
| Stack bowls right on left | 4/5 | | 4/5 and 0/5 |
| Condiments in bin | 1/5 | | 1/1 |
| Errors | 0 | 0 | |
| Peak GPU memory | 22.0 GB | 22.1 GB | |

- RoboLab went from 1/15 to **9/15**, the level of the full-size FLUX: the client timing was the cause, not the
  8-bit weights.
- MolmoSpaces held at the top of v3's usual range: v3 works with FLUX's longer chunks.
- Cost of the two mixed tests: $5.43 (v4) and $5.23 (v5), one hour of an H100 and an L40S each.

### Board result of v5 (submission `3075221bae52755`, 26 November)

The board changed before this submission: **`competition.sim_stage_2_v5`** replaced `competition.sim_stage_2`. It has
four parts instead of two, 210 episodes, one try per task. The total is the mean of MolmoSpaces and RoboLab, each the
episode-weighted mean of its standard and lab parts.

| Part | Episodes | New to us | **v5** | Model |
|---|---|---|---|---|
| MolmoSpaces standard (`molmo.stage_2`) | 50 | no: all 50 are in the old 320 | **0.720** (36/50) | v3 |
| MolmoSpaces lab (`molmo.lab_v5`) | 55 | yes | **0.273** (15/55) | see below |
| **MolmoSpaces** | 105 | | **0.486** | |
| RoboLab standard (`robolab.stage_2`, partial credit) | 50 | 17 old tasks, 33 new | **0.608** (24 done) | FLUX |
| RoboLab lab (`robolab.lab_v5`) | 55 | yes | **0.455** (25/55) | FLUX |
| **RoboLab** | 105 | | **0.528** | |
| **Total** | | | **0.507** | |

| Rank | Team | Total | MolmoSpaces | RoboLab |
|---|---|---|---|---|
| 1 | JL_W | **0.571** | 0.543 | **0.600** |
| 2 | Joki | 0.527 | **0.571** | 0.482 |
| **3** | **The Risers** | 0.507 | 0.486 | 0.528 |
| 4 | Chans | 0.504 | 0.552 | 0.456 |
| – | π0.5 (baseline) | 0.392 | | |

**Did the switch work? Yes.** The platform keeps excerpts of our container's log for each part:

- RoboLab: FLUX served every episode (about 1,900 inference lines). v3 only took part in the handshake (35 connect and
  disconnect pairs, no policy calls), as designed.
- MolmoSpaces standard: v3 served the episodes. FLUX only opened its one set-up session.
- No out-of-memory, crash or timeout lines. GPU memory stayed at 20.7–21.5 GB.
- The logs are excerpts, so they do not show every episode's route; every route they do show is right.

The same episodes as the earlier submissions, compared:

| MolmoSpaces standard, same 50 episodes | v5 | 25 Nov (0.481) | 19 Nov (0.634) |
|---|---|---|---|
| Close (HardBench) | 2/2 | 1/2 | 2/2 |
| Open (HardBench) | 0/2 | 1/2 | 1/2 |
| Pick (HardBench) | 5/9 | 4/9 | 3/9 |
| Pick and place (HardBench) | 9/9 | 8/9 | 8/9 |
| Close (DataGen) | 2/2 | 2/2 | 2/2 |
| Open (DataGen) | 0/2 | 0/2 | 0/2 |
| Pick (DROID) | 9/9 | 9/9 | 9/9 |
| Pick and place (DROID) | 6/9 | 8/9 | 9/9 |
| Pick and place, colour | 3/3 | 3/3 | 2/3 |
| Place next to | 0/3 | 1/3 | 0/3 |
| **Total** | **36/50** | 37/50 | 36/50 |

All three played v3 here, so they match within the noise.

| RoboLab standard, same 17 tasks | v5 (8-bit FLUX) | 25 Nov (v3) | 19 Nov (bf16 FLUX) |
|---|---|---|---|
| BBQ sauce in bin | 0.5 | 0 | **done** |
| Keyboard out of bin | 0 | 0 | **done** |
| Pick the orange object | **done** | 0 | **done** |
| Red dishes in bin | 0.5 | 0 | **done** |
| Red items in bin | **done** | 0 | **done** |
| White mug in table centre | **done** | 0.33 | **done** |
| 5 tasks done by all three | done | done | done |
| 6 tasks done by none | | | |
| **Done** | **7/17** | 4/17 | 10/17 |
| **Mean score** | **0.58** | 0.31 | 0.75 |

FLUX on RoboLab is clearly better than v3 (0.58 against 0.31). The gap to 19 November (0.75) is partly one-try luck and
possibly the 8-bit weights.

### Tasks, task types and how the score improved

The new board has four parts. The two **standard** parts carry on the earlier boards: all 50 MolmoSpaces episodes
were in the old 320, and 17 of the 50 RoboLab tasks were in the old 40. The two **lab** parts are new: the same 55
DROID-style household tasks ("lid off the pan", "move the mug left", "close the top drawer") in both simulators.

| Part | Tasks | New to us | Task types in it |
|---|---|---|---|
| MolmoSpaces standard | 50 episodes, 10 sets | none | pick up, pick and place (incl. by colour), place next to, open, close |
| MolmoSpaces lab | 55 tasks | all | take out, put in or on, slide, drawers, flip or turn, stack, lid, two steps |
| RoboLab standard | 50 tasks | 33 | several objects into a bin or box, pick and place, stack, spatial placement, two steps, reorient |
| RoboLab lab | 55 tasks | all | the lab tasks of MolmoSpaces above, in RoboLab's scenes |

The categories are ours, from the task names (`categorise_tasks.py`, which also writes the tables below; three
RoboLab tasks are placed by hand). A few tasks could sit in a different one.

#### How it improved

| | 19 Nov router (old board best) | 25 Nov router (final entry before v5) | **26 Nov v5** |
|---|---|---|---|
| How the model is chosen | once per container, from the first task | once per container, from the first task | **per episode, both models loaded** |
| Which model ran RoboLab | FLUX (the two parts ran apart, by luck) | **v3** (MolmoSpaces came first) | **FLUX** |
| MolmoSpaces standard, same 50 episodes | 36/50 | 37/50 | **36/50** (no loss) |
| RoboLab, same 17 tasks: done | 10/17 | 4/17 | **7/17** |
| RoboLab, same 17 tasks: mean score | 0.75 | 0.31 | **0.58** (+0.27 on the final entry) |
| RoboLab "several objects into a bin", same 9 tasks | 6/9 | 2/9 | 3/9 |
| Total on its board | 0.634 (old board) | 0.481 (old board) | **0.507** (new board, rank 3 of 26) |

- **Against the final entry it replaced (25 Nov), v5 gains on RoboLab and loses nothing on MolmoSpaces.** RoboLab is
  served by FLUX again, so on the same 17 tasks the mean score rose from 0.31 to 0.58. MolmoSpaces stays on v3: 36
  against 37 of the same 50 episodes, within the noise.
- **Against the 19 November run, RoboLab is a little lower** (0.58 against 0.75 on the same 17 tasks). One try per task
  makes single tasks luck, and v5 runs FLUX in 8-bit to fit both models in 24 GB. But the 19 November score came from
  the two parts running apart by chance. The platform runs the final entry again with both parts in one container,
  where that router gets one part wrong (0.40 or 0.300 on 24–25 Nov). v5 does not depend on the order.
- The old board's totals cannot be set beside 0.507: the new board has other tasks and two new lab parts, which are
  harder for both models (0.273 and 0.455).

##### MolmoSpaces standard: by task type, the same 50 episodes

| Category | 19 Nov router (v3) | 25 Nov router (v3) | **26 Nov v5 (v3)** |
|---|---|---|---|
| Pick and place into or onto | 19/21 | 19/21 | 18/21 |
| Pick up one object | 12/18 | 13/18 | 14/18 |
| Close | 4/4 | 3/4 | 4/4 |
| Open | 1/4 | 1/4 | 0/4 |
| Spatial placement | 0/3 | 1/3 | 0/3 |
| **Total** | **36/50** | **37/50** | **36/50** |

Full 320 episodes of the old board, by task type (for the earlier submissions only):

| Category | 19 Nov router | 25 Nov router |
|---|---|---|
| Pick and place into or onto | 102/128 | 102/128 |
| Pick up one object | 87/116 | 89/116 |
| Close | 18/30 | 14/30 |
| Open | 4/30 | 2/30 |
| Spatial placement | 0/16 | 5/16 |
| **Total** | **211/320** | **212/320** |

##### RoboLab standard: by task type, the 17 tasks that were also on the old board

| Category | 19 Nov router (bf16 FLUX) | 25 Nov router (v3) | **26 Nov v5 (8-bit FLUX)** |
|---|---|---|---|
| Several objects into a bin or box | 6/9 | 2/9 | 3/9 |
| Pick and place into or onto | 2/3 | 1/3 | 2/3 |
| Spatial placement | 1/2 | 0/2 | 1/2 |
| Stack or unstack | 1/2 | 1/2 | 1/2 |
| Flip, turn or reorient | 0/1 | 0/1 | 0/1 |
| **Total** | **10/17** | **4/17** | **7/17** |

Full old 40-task board, by task type (earlier submissions only):

| Category | 19 Nov router (bf16 FLUX) | 25 Nov router (v3) |
|---|---|---|
| Several objects into a bin or box | 11/20 | 4/20 |
| Pick and place into or onto | 3/12 | 2/12 |
| Stack or unstack | 1/4 | 1/4 |
| Spatial placement | 1/2 | 0/2 |
| Flip, turn or reorient | 0/1 | 0/1 |
| Take out, or onto the table | 0/1 | 0/1 |
| **Total** | **16/40** | **7/40** |

##### v5 on every part of the new board, by task type

| Category | MolmoSpaces standard | MolmoSpaces lab | RoboLab standard | RoboLab lab |
|---|---|---|---|---|
| Pick and place into or onto | 18/21 | 2/14 | 7/10 | 7/14 |
| Pick up one object | 14/18 | – | – | – |
| Close | 4/4 | – | – | – |
| Open | 0/4 | – | – | – |
| Spatial placement | 0/3 | 0/2 | 2/4 | 1/1 |
| Take out, or onto the table | – | 4/15 | – | 11/14 |
| Drawers | – | 0/7 | – | 2/6 |
| Flip, turn or reorient | – | 2/3 | 0/2 | 0/2 |
| Lid off, open a book | – | 0/1 | – | 1/3 |
| Slide left, right or forward | – | 7/10 | – | 3/9 |
| Two steps ("A, then B") | – | 0/1 | 2/2 | 0/3 |
| Stack or unstack | – | 0/2 | 2/5 | 0/3 |
| Several objects into a bin or box | – | – | 11/27 | – |
| **Total** | **36/50** | **15/55** | **24/50** | **25/55** |

##### Every task of the new board

✓ done; ✗ failed; a number is RoboLab's partial credit (share of the task done); – not on that board.

**RoboLab standard (50 tasks; 17 were also on the old board)**

| Task | Type | New? | 19 Nov | 25 Nov | **v5** |
|---|---|---|---|---|---|
| ReorientJug | Flip, turn or reorient | new | – | – | **0.50** |
| ReorientRedMug | Flip, turn or reorient |  | 0.50 | ✗ | **0.50** |
| BananaOnPlate | Pick and place into or onto | new | – | – | **✓** |
| GrabAFruit | Pick and place into or onto | new | – | – | **✓** |
| MarkerInMug | Pick and place into or onto | new | – | – | **✗** |
| MouseOnKeyboard | Pick and place into or onto | new | – | – | **✓** |
| MoveBananaToBagelPlate | Pick and place into or onto | new | – | – | **✓** |
| PickOrangeObject | Pick and place into or onto |  | ✓ | ✗ | **✓** |
| RubiksCubeOrBanana | Pick and place into or onto |  | ✓ | ✓ | **✓** |
| RubiksCube | Pick and place into or onto | new | – | – | **✓** |
| SpoonInMug | Pick and place into or onto | new | – | – | **✗** |
| WoodSpatulaToBowl | Pick and place into or onto |  | ✗ | ✗ | **✗** |
| BBQSauceInBin | Several objects into a bin or box |  | ✓ | ✗ | **0.50** |
| BananasInBinOneMore | Several objects into a bin or box |  | ✓ | ✓ | **✓** |
| BowlInBin | Several objects into a bin or box | new | – | – | **✓** |
| CannedFoodInBin | Several objects into a bin or box |  | ✓ | ✓ | **✓** |
| CondimentsInBin | Several objects into a bin or box |  | 0.50 | ✗ | **0.50** |
| CubesAndBlocksInBin | Several objects into a bin or box | new | – | – | **✓** |
| ElectronicsInBin | Several objects into a bin or box |  | 0.25 | 0.25 | **0.25** |
| FoodPacking2Boxes | Several objects into a bin or box | new | – | – | **0.50** |
| FoodPacking2Cans | Several objects into a bin or box | new | – | – | **✓** |
| FoodPacking3Cans | Several objects into a bin or box | new | – | – | **✗** |
| FruitsGreenLimesOnPlate | Several objects into a bin or box | new | – | – | **✓** |
| FruitsMovingOrangeOrLime | Several objects into a bin or box | new | – | – | **✗** |
| FruitsOnPlate3 | Several objects into a bin or box | new | – | – | **0.67** |
| KeyboardOutOfBin | Several objects into a bin or box |  | ✓ | ✗ | **✗** |
| OneBottleInSquarePail | Several objects into a bin or box | new | – | – | **✓** |
| PhoneOrRemoteInBin | Several objects into a bin or box | new | – | – | **✓** |
| PlasticBottlesInSquarePail | Several objects into a bin or box | new | – | – | **✓** |
| PutTwoMugsOnShelf | Several objects into a bin or box | new | – | – | **✗** |
| RecycleCarton | Several objects into a bin or box | new | – | – | **0.50** |
| RedDishesInBin | Several objects into a bin or box |  | ✓ | ✗ | **0.50** |
| RedItemsInBin | Several objects into a bin or box |  | ✓ | ✗ | **✓** |
| SauceBottlesCrate | Several objects into a bin or box | new | – | – | **✓** |
| ThrowAwaySnacks | Several objects into a bin or box | new | – | – | **✗** |
| ToolsPickingAllHammers | Several objects into a bin or box |  | 0.25 | ✗ | **✗** |
| ToyInBin | Several objects into a bin or box | new | – | – | **✗** |
| UtensilsInMug | Several objects into a bin or box | new | – | – | **✗** |
| YellowAndWhiteObjectsInBin | Several objects into a bin or box | new | – | – | **✗** |
| RubiksCubeBehindBowl | Spatial placement |  | 0.67 | 0.67 | **0.67** |
| RubiksCubeInFrontOfBowl | Spatial placement | new | – | – | **0.67** |
| RubiksCubeLeftOfBowl | Spatial placement | new | – | – | **✓** |
| WhiteMugInCenterOfTable | Spatial placement |  | ✓ | 0.33 | **✓** |
| BlockStackingOrderAgnostic | Stack or unstack | new | – | – | **0.66** |
| BowlStackingLeftOnRight | Stack or unstack | new | – | – | **✓** |
| Stack3RubiksCube | Stack or unstack |  | 0.50 | ✗ | **✗** |
| StackYellowOnRed | Stack or unstack | new | – | – | **✗** |
| UnstackRubiksCube | Stack or unstack |  | ✓ | ✓ | **✓** |
| BananaThenRubiksCube | Two steps ("A, then B") | new | – | – | **✓** |
| RubiksCubeThenBanana | Two steps ("A, then B") | new | – | – | **✓** |

**RoboLab lab (55 tasks, all new)** and **MolmoSpaces lab (55 tasks, all new)**: the same DROID-style tasks in two simulators; – means the task is in only one of them.

| Task | Type | RoboLab lab | MolmoSpaces lab |
|---|---|---|---|
| bottle into drawer | Drawers | ✗ | – |
| close drawer | Drawers | ✗ | – |
| close top drawer | Drawers | ✗ | ✗ |
| cube in drawer close | Drawers | ✗ | ✗ |
| cup in drawer | Drawers | – | ✗ |
| fork inside open drawer | Drawers | ✓ | ✗ |
| knife in drawer | Drawers | – | ✗ |
| marker inside drawer | Drawers | ✓ | – |
| screwdriver in drawer close | Drawers | – | ✗ |
| sponge out of drawer | Drawers | – | ✗ |
| flip cup over | Flip, turn or reorient | ✗ | ✗ |
| flip over plate | Flip, turn or reorient | ✗ | ✓ |
| turn marker right | Flip, turn or reorient | – | ✓ |
| lid off box | Lid off, open a book | ✗ | – |
| lid off pan | Lid off, open a book | ✓ | ✗ |
| open book | Lid off, open a book | ✗ | – |
| banana in basket | Pick and place into or onto | – | ✗ |
| block in box | Pick and place into or onto | ✓ | – |
| blocks in bowl | Pick and place into or onto | – | ✗ |
| blue cup on tray | Pick and place into or onto | – | ✓ |
| bottle on top of book | Pick and place into or onto | ✗ | ✗ |
| bottle on tray | Pick and place into or onto | – | ✗ |
| cup on notebook | Pick and place into or onto | – | ✗ |
| green block in bowl | Pick and place into or onto | ✓ | – |
| green block onto tray | Pick and place into or onto | ✗ | – |
| knife in cup | Pick and place into or onto | – | ✗ |
| marker in bowl | Pick and place into or onto | – | ✗ |
| marker in glass | Pick and place into or onto | ✗ | – |
| marker on tray | Pick and place into or onto | ✗ | – |
| mug on plate | Pick and place into or onto | ✓ | – |
| orange block on green block | Pick and place into or onto | ✗ | ✗ |
| pen in bowl | Pick and place into or onto | – | ✗ |
| pen in mug | Pick and place into or onto | ✗ | – |
| pick cup onto plate | Pick and place into or onto | ✓ | – |
| put cube in bowl | Pick and place into or onto | ✓ | ✓ |
| screwdriver on tray | Pick and place into or onto | ✓ | – |
| toy onto plate | Pick and place into or onto | ✓ | ✗ |
| yellow block in blue cup | Pick and place into or onto | ✗ | ✗ |
| yellow block in cup | Pick and place into or onto | – | ✗ |
| move basket right | Slide left, right or forward | – | ✓ |
| move blue cup forward | Slide left, right or forward | ✗ | – |
| move bowl right | Slide left, right or forward | – | ✓ |
| move box left | Slide left, right or forward | ✓ | ✓ |
| move marker forward | Slide left, right or forward | ✗ | – |
| move marker left | Slide left, right or forward | – | ✓ |
| move mug left | Slide left, right or forward | ✓ | ✓ |
| move mug right | Slide left, right or forward | – | ✓ |
| move pan left | Slide left, right or forward | ✗ | ✗ |
| move pen left | Slide left, right or forward | ✗ | – |
| move pen right | Slide left, right or forward | ✓ | – |
| move spoon left | Slide left, right or forward | – | ✓ |
| move spoon right | Slide left, right or forward | ✗ | ✗ |
| move toy left | Slide left, right or forward | – | ✗ |
| move yellow block forward | Slide left, right or forward | ✗ | – |
| cup to left of table | Spatial placement | ✓ | – |
| marker beside mug | Spatial placement | – | ✗ |
| marker to right of table | Spatial placement | – | ✗ |
| stack cups | Stack or unstack | – | ✗ |
| stack cups in bowl | Stack or unstack | ✗ | – |
| unstack boxes | Stack or unstack | ✗ | ✗ |
| unstack cups | Stack or unstack | ✗ | – |
| banana onto table | Take out, or onto the table | – | ✓ |
| banana out of bowl | Take out, or onto the table | – | ✓ |
| block from box to table | Take out, or onto the table | ✓ | – |
| blocks out of bowl | Take out, or onto the table | ✗ | ✗ |
| book from box to table | Take out, or onto the table | ✗ | – |
| bottle from bowl to table | Take out, or onto the table | ✓ | – |
| bottle from box to table | Take out, or onto the table | – | ✗ |
| bottle onto table | Take out, or onto the table | ✓ | – |
| cube from box to table | Take out, or onto the table | – | ✗ |
| cube out of basket | Take out, or onto the table | – | ✗ |
| cube out of bowl | Take out, or onto the table | ✓ | ✗ |
| cup out of box | Take out, or onto the table | – | ✓ |
| lemon from bowl to table | Take out, or onto the table | ✓ | – |
| marker from glass to table | Take out, or onto the table | ✓ | – |
| marker out of box | Take out, or onto the table | ✓ | – |
| marker out of mug | Take out, or onto the table | – | ✓ |
| mug out of box | Take out, or onto the table | – | ✗ |
| pen from cup to book | Take out, or onto the table | – | ✗ |
| pen out of bowl | Take out, or onto the table | ✓ | – |
| pen out of glass | Take out, or onto the table | – | ✗ |
| pick pen onto table | Take out, or onto the table | ✗ | – |
| place cube on table | Take out, or onto the table | ✓ | ✗ |
| place mug on table | Take out, or onto the table | – | ✗ |
| screwdriver from cup to table | Take out, or onto the table | – | ✗ |
| screwdriver on table | Take out, or onto the table | ✓ | – |
| spoon off plate | Take out, or onto the table | ✓ | – |
| lego in drawer then close | Two steps ("A, then B") | ✗ | – |
| move cup right add marker | Two steps ("A, then B") | ✗ | – |
| pen out then move cup | Two steps ("A, then B") | ✗ | – |
| spoon in cup then table | Two steps ("A, then B") | – | ✗ |

**MolmoSpaces standard (50 episodes, all also on the old board)**: by task set

| Set | Type | Episodes | 19 Nov | 25 Nov | **v5** |
|---|---|---|---|---|---|
| CloseDataGenConfig | Close | 2 | 2/2 | 2/2 | **2/2** |
| CloseHardBench | Close | 2 | 2/2 | 1/2 | **2/2** |
| OpenDataGenConfig | Open | 2 | 0/2 | 0/2 | **0/2** |
| OpenHardBench | Open | 2 | 1/2 | 1/2 | **0/2** |
| PickandPlaceColorHardBench | Pick and place into or onto | 3 | 2/3 | 3/3 | **3/3** |
| PickandPlaceDroidMiniBench | Pick and place into or onto | 9 | 9/9 | 8/9 | **6/9** |
| PickandPlaceHardBench | Pick and place into or onto | 9 | 8/9 | 8/9 | **9/9** |
| PickDroidMiniBench | Pick up one object | 9 | 9/9 | 9/9 | **9/9** |
| PickHardBench | Pick up one object | 9 | 3/9 | 4/9 | **5/9** |
| PickandPlaceNextToHardBench | Spatial placement | 3 | 0/3 | 1/3 | **0/3** |

#### What the task types show

- **Strong on both models:** slides, taking objects out onto the table, simple pick and place.
- **Weak on both:** drawers (2/13 in the lab parts), stacking and unstacking (2/10 overall), flipping and
  reorienting, opening, and placing beside something.
- **The weakest part is MolmoSpaces lab (0.273).** On the 19 lab tasks found in both simulators, FLUX finished 8 in
  RoboLab and MolmoSpaces finished 4. Only FLUX: cube out of the bowl, cube onto the table, toy onto the plate, lid off
  the pan, fork into the open drawer. Only MolmoSpaces: flip the plate. The scenes differ, so this is a hint, not proof.
- **Which model served MolmoSpaces lab is not known.** The router sends only the four fixed MolmoSpaces sentence forms
  to v3 (`route_rule.py`); every other wording already goes to FLUX. The lab task texts are not public (not in the
  Positronic code, the MolmoSpaces package or the replay page), and the platform kept no log for that part. So we
  cannot yet tell whether these episodes ran on v3 or FLUX, nor test a different route for them in the cloud.

Board files: `risers/competition_runs/stage2_1124_1126/` (the `result.json` of every part, the policy log excerpts,
the board of 26 November, the task categoriser).

---

## 19 November: the router image, v3 for MolmoSpaces and FLUX for RoboLab (stage 2: 0.490 → 0.634, rank 2)

### The idea

On 17–18 November each model was strong in one half of stage 2 and weak in the other:

| Part | v3-jpeg-rl2 | FLUX 1 step, fast + retry |
|---|---|---|
| MolmoSpaces | **0.656** | 0.300 |
| RoboLab | 0.325 | **0.568** |
| Total | 0.490 | 0.434 |

The platform runs each part of a submission in its own container from the same image. So one image that serves v3
when the task is a MolmoSpaces task and FLUX otherwise should get the better half of both: about
(0.656 + 0.568) / 2 = 0.61.

### How the router works

Both models do not fit the 24 GB board GPU together (about 40 GB), so only one is on the GPU at a time:

1. `front.py` listens on the platform's port 8000 and starts v3 (port 8001). Every connection is passed to v3.
2. v3 writes the task text of each new session to its log (one added line in `policy.py`).
3. The **first real task** decides the whole run, once (the empty warm-up task at start-up is skipped):
   - a MolmoSpaces wording → v3 stays for the whole run;
   - any other wording (RoboLab, the real robot) → new sessions get 503 (the platform client retries for up to
     900 s), the router waits until the open sessions end, stops v3, starts FLUX (port 8002) and passes everything
     to FLUX from then on. During the switch the keepalive answers 200, so the platform waits.
4. If FLUX does not start, v3 comes back so the run goes on.

The MolmoSpaces wordings are 4 fixed sentence patterns (`route_rule.py`), for example `pick up the X.`,
`open the X.` and `Pick up the X and place it in or on the Y`. Checked on all task texts we have: 320 of 320
MolmoSpaces episodes go to v3 and 40 of 40 RoboLab tasks go to FLUX.

### Fitting the image in the platform's size limit

| Step | Size (as the platform counts it) |
|---|---|
| v3 image + FLUX image as layers | 62.3 GB (limit 55 GB) |
| v3 checkpoint stored in bfloat16 (v3 already runs in bfloat16, so the weights are the same) | 20 GB → 10 GB for that file |
| One flat layer, without the build cache (`Dockerfile.flat`) | **54.3 GB** |

### Bugs found by the cloud tests before the submission

| Problem | Fix |
|---|---|
| v3 started inside FLUX's code folder and imported FLUX's `positronic` | v3 is started in its own folder |
| The image had an old v3 `policy.py` | Replaced by the exact file of v3-jpeg-rl2 + the one log line |
| The empty warm-up task at start-up decided the route (to FLUX) | Empty tasks are skipped |

### Cloud tests (L40S)

| Test | Result |
|---|---|
| Organisers' start test | Server up after 20–25 s |
| A: MolmoSpaces tasks only | Stays on v3, 6 of 8 episodes done |
| B: forced switch | FLUX ready 170 s after the first non-MolmoSpaces task, the run went on |
| 40 test episodes (4 streams, as on the board) | **27/40**, against 26/40 for v3 alone on the same episodes. All sessions on v3, 0 out-of-memory lines. Cost $1.35 |

### Board result (submission `7ccfcc0950bd4651`)

The first try (`1ffc8542b968db30`) ended with `internal_error` on the platform side; the organisers confirmed it was
not a fault of the policy and gave the attempt back. The second try:

| Part | **Router (19 Nov)** | v3-jpeg-rl2 (17 Nov) | FLUX fast + retry (18 Nov) |
|---|---|---|---|
| MolmoSpaces (320) | **65.9%** (211) | 65.6% (210) | 30.0% (96) |
| RoboLab (40 tasks) | **0.609** (16 done) | 0.325 (7 done) | 0.568 (15 done) |
| **Total (mean)** | **0.634** | 0.490 | 0.434 |
| Board rank | **2** | 7 | – |

MolmoSpaces by set (successes) — the router plays v3, so it matches v3 within the run noise (±6):

| Set | Episodes | Router | v3 (17 Nov) | Change |
|---|---|---|---|---|
| Pick, normal | 59 | **55** | 53 | +2 |
| Pick, hard | 57 | **32** | 30 | +2 |
| Pick and place, normal | 54 | **49** | 47 | +2 |
| Pick and place, hard | 58 | 40 | **43** | −3 |
| Pick and place, colour | 16 | 13 | 13 | 0 |
| Place next to | 16 | 0 | **1** | −1 |
| Close, normal | 15 | 13 | 13 | 0 |
| Close, hard | 15 | 5 | **7** | −2 |
| Open, normal | 15 | 2 | 2 | 0 |
| Open, hard | 15 | **2** | 1 | +1 |
| **Total** | 320 | **211** | 210 | +1 |

RoboLab: the router plays FLUX, so it matches FLUX of 18 November within the run noise (0.609 against 0.568; one
RoboLab episode per task, so luck moves single tasks). The tasks that changed:

| Task | Router | FLUX (18 Nov) | v3 (17 Nov) |
|---|---|---|---|
| BBQ sauce in bin | **done** | 0.5 | 0 |
| Oranges on plate | **done** | 0.5 | 0.5 |
| Red dishes in bin | **done** | 0 | 0.5 |
| Rubik's cubes in bin | **done** | 0.67 | 0.33 |
| Throw away apple | **done** | 0 | 0 |
| Stack bowls right on left | 0 | **done** | 0 |
| Reorient red mug | 0.5 | **done** | **done** |
| Stack 3 Rubik's cubes | 0.5 | **done** | 0 |
| Take mugs off the shelf | 0.5 | **done** | 0 |

The top 3 of the board on 19 November:

| Rank | Team | Total | MolmoSpaces | RoboLab |
|---|---|---|---|---|
| 1 | Mario Gemoll | **0.659** | **0.713** | 0.606 |
| **2** | **The Risers** | 0.634 | 0.659 | **0.609** |
| 3 | Sleem | 0.617 | 0.697 | 0.537 |

- Our RoboLab half is now the best of the top 3; the gap to #1 is in MolmoSpaces (0.659 against 0.713).
- Code: [`risers/router_image/`](risers/router_image/) (`front.py`, `route_rule.py`, `Dockerfile`, `Dockerfile.flat`,
  `v3_patch/policy.py`); the FLUX server code is the one in [`risers/flux_submit/code_flux3v3/`](risers/flux_submit/code_flux3v3/).
  Cloud tests: [`risers/cloud_job/cloud_router.sh`](risers/cloud_job/cloud_router.sh) and
  [`risers/cloud_job/cloud_router40/`](risers/cloud_job/cloud_router40/).

---

## 18 November: FLUX 3 Action with fast timing and a retry, and its stage-2 score (0.434, but RoboLab 0.568)

### Two changes for FLUX at 1 denoising step

FLUX at 1 step was the fastest FLUX setting (225 ms a call) but the weakest on pick and place (0/6): in our videos it
closed late (first close after 11–13 s; v3 after 3–8 s) and kept a gripper closed on nothing without a new try.

- **Fast timing**: the next request goes 0.35 s before the end of a chunk (was 0.9 s); after a pick chunk the arm
  holds 6 actions (was 14); a pick chunk that keeps the gripper open plays 1.25x faster.
- **Retry after a miss**: when the gripper closes on nothing, it opens and lifts 5 cm; the next close near the miss
  goes 2 cm deeper (the 2nd retry also turns the gripper 30°); at most 2 retries per episode.

Code: [`risers/flux_submit/code_flux3v3/server.py`](risers/flux_submit/code_flux3v3/server.py) (commands
`droid_fast_1step` and `droid_retry_1step`).

### Cloud test (40 episodes, L40S)

| Group (episodes) | Fast timing | **Fast + retry** | FLUX 1 step (17 Nov) | FLUX 4 steps (17 Nov) | v3 |
|---|---|---|---|---|---|
| Pick, hard (14) | 3 | 5 | 4 | 3 | **10** |
| Pick and place (6) | 0 | 2 | 0 | 1 | **5** |
| Open, normal (5) | 1 | 1 | 1 | **3** | 2 |
| Open, hard (5) | 2 | 0 | 1 | **3** | 1 |
| Close, normal (5) | **5** | **5** | **5** | **5** | **5** |
| Close, hard (5) | **5** | **5** | **5** | **5** | 3 |
| **All (40)** | 16 | 18 | 16 | 20 | **26** |
| Median time of a success | **4.0 s** | 5.1 s | 7.4 s | 9.6 s | 10.8 s |

- Fast timing makes successes about twice as fast, but it did not add successes.
- The retry acted: 14 lifts after a miss, 8 changed closes. It won 4 new episodes (kettle, red skull key, and the
  first FLUX pick-and-place wins: bottle and shaker).
- Cost: $4.29 (1.9 h on one L40S). Full table:
  [`risers/tests_1118/results_cloud_flux_fast.md`](risers/tests_1118/results_cloud_flux_fast.md).

### Stage-2 submission of FLUX (fast + retry)

Image `docker.io/denistonantony/flux3-retry-droid:v1` (the public `positro/flux3-action` image + our code), checked
before the push on an L40S with the organizers' start test (server up after 173 s, 18 GB of GPU memory) and 4
episodes (3 done). Submission `72d011cb7ae9650a`.

| Part | FLUX 1 step + fast + retry | v3-jpeg-rl2 (17 Nov) |
|---|---|---|
| MolmoSpaces (320) | 30.0% (96) | **65.6%** (210) |
| RoboLab (40 tasks) | **0.568** (15/40 done) | 0.325 (7/40 done) |
| **Total (mean)** | 0.434 | **0.490** |

MolmoSpaces by set (successes):

| Set | Episodes | v3 | FLUX |
|---|---|---|---|
| Pick, normal | 59 | **53** | 28 |
| Pick, hard | 57 | **30** | 12 |
| Pick and place, normal | 54 | **47** | 11 |
| Pick and place, hard | 58 | **43** | 9 |
| Pick and place, colour | 16 | **13** | 4 |
| Place next to | 16 | 1 | **2** |
| Close, normal | 15 | 13 | **15** |
| Close, hard | 15 | 7 | **11** |
| Open, normal | 15 | 2 | **3** |
| Open, hard | 15 | **1** | **1** |

RoboLab: FLUX did 8 tasks that v3 did not (stack 3 Rubik's cubes, stack bowls, take mugs off the shelf, keyboard out
of the bin, red items in the bin, pick the orange object, Rubik's cube or banana, white mug in the centre); v3 did no
task that FLUX did not. All 40 tasks:
[`risers/tests_1118/robolab_stage2_flux_vs_v3.md`](risers/tests_1118/robolab_stage2_flux_vs_v3.md).

- v3 stays the best stage-2 entry (0.490 against 0.434): FLUX picks far worse in MolmoSpaces (66 of 260 pick
  episodes against 187).
- FLUX is much better in RoboLab (tasks of several objects, stacking, shelves) and on close tasks.
- Idea: v3 for MolmoSpaces and FLUX for RoboLab would give about (0.656 + 0.568) / 2 = 0.61 (done on 19 November: 0.634). Open questions: both
  models in the 24 GB board GPU (about 40 GB together, see 17 November) and how the policy tells the two simulators
  apart.
- Build and submit files: [`risers/flux_submit/`](risers/flux_submit/); cloud test job:
  [`risers/cloud_job/cloud_flux_fast/`](risers/cloud_job/cloud_flux_fast/).

---

## 17 November: first stage-2 score (0.490) and FLUX 3 Action with fewer denoising steps (no gain)

### Stage-2 submission: v3-jpeg-rl2

Stage 2 is one submission (`competition.sim_stage_2`) that runs both simulators; the score is the mean of the two.

| Part | Episodes | Score | Before |
|---|---|---|---|
| MolmoSpaces (`molmo.competition_v2`) | 320 | **65.6%** (210) | 66.9% (214) for the same image on 14 Nov: run-to-run noise |
| RoboLab (`robolab.competition_40`) | 40 tasks, 1 try each | **0.325** mean subtask score, 7/40 fully done | Our cloud test 0.46; platform check of v3 0.40 |
| **Total** | | **0.490** | – |

RoboLab per task (all 40 in
[`risers/tests_1117/robolab_stage2_per_task.md`](risers/tests_1117/robolab_stage2_per_task.md)):

| Kind of task | Examples | Done | Note |
|---|---|---|---|
| One object to one place | mustard in right bin, canned food in bin, butter in bin, one can packed, one more banana, reorient mug, unstack cube | **7/7 listed** | All done in 14–23 s |
| Nearly done | bananas out of bin, grab a bagel (subtask 1.0), cube behind bowl (0.67) | 0 | Last step missing |
| Several objects | all hammers, condiments, electronics, black items, red items | 0 | Some moved, then the time limit |
| Stacking or an order | stack 3 cubes, bowl on bowl, blocks in order | 0 | |
| Shelf and tools | mugs on/off shelf, pasta tool, spatula to bowl, spoons in pot | 0 | |
| Choose by description | larger object, orange object, cube or banana | 0 | |

- The model learned single pick-and-place moves; RoboLab asks for many objects, stacking and reasoning.
- The still-arm rule cut the task to its pick part 23 times in RoboLab (for example "put the black items in the bin"
  → "pick up the black items"). On tasks of several objects this may stop the robot after the first object. Not yet
  tested.

### FLUX 3 Action with fewer denoising steps

The FLUX model we run (the GD variant) does 4 denoising steps per call. We set it to 2 and 1 steps (`backend_fit.py
--num-inference-steps`) and kept the best FLUX setting of 13 November: both shoulder cameras, firm gripper, hybrid
timing, 24192 MiB GPU cap, text encoder on the CPU. Cloud test on an L40S, the same 40 episodes as before, 4 at a time
(1.6 h, $3.75). Peak GPU memory about 21 GB, no out-of-memory error.

| Group (episodes) | FLUX 4 steps | FLUX 2 steps | FLUX 1 step | FLUX best, 13 Nov | **v3 (our model)** | v3 on the board, same episodes |
|---|---|---|---|---|---|---|
| Pick, hard (14) | 3 | 3 | 4 | 4 | **10** | 14 |
| Pick and place (6) | 1 | 2 | 0 | 2 | **5** | 6 |
| Open, normal (5) | **3** | 2 | 1 | **3** | 2 | 2 |
| Open, hard (5) | **3** | 1 | 1 | 1 | 1 | 1 |
| Close, normal (5) | **5** | **5** | **5** | **5** | **5** | 4 |
| Close, hard (5) | **5** | **5** | **5** | **5** | 3 | 3 |
| **All (40)** | 20 | 18 | 16 | 20 | **26** | 30 |
| Model call, median | 755 ms | 398 ms | **225 ms** | 911 ms | 322 ms | – |

- Each step less makes a call about twice as fast, but costs successes, mostly on open tasks (6 → 3 → 2 of 10).
  Close tasks stay 10/10 at every step count.
- FLUX is better than v3 on open and close (16/20 against 11/20); v3 is far better on pick (15/20 against 4/20).
- Both models together need about 40 GB, the board gives 24 GB, so we cannot use FLUX for open/close beside v3.
- Decision: no FLUX setting beats v3; FLUX stays dropped. Full per-episode table:
  [`risers/tests_1117/results_cloud_flux_steps.md`](risers/tests_1117/results_cloud_flux_steps.md). Job:
  [`risers/cloud_job/cloud_flux_steps/`](risers/cloud_job/cloud_flux_steps/).

---

## 14 November: platform check on the real robot, rules for RoboLab and image v3-jpeg-rl2 (66.9%)

### The platform's check of v3 on a real robot and in RoboLab

On 10 November the organisers ran our best submission (v3, `2a74d6b52a67c4be`) on a real Franka arm with a Robotiq
gripper (10 tasks, 3 episodes each, 4 minutes per episode) and on 12 RoboLab tasks. This check does not change the
score or the rank, but the finale is on the real robot.

| Real robot, 9 tasks | v3 (27 episodes) | Public models (FLUX 3 Action, Cosmos 3 Nano, GR00T N1.7, Galaxea G0.5, MolmoAct2; 50 episodes) |
|---|---|---|
| Success | **0%** (0) | 42% (21) |
| Failure | 56% (15) | 30% (15) |
| Ran out of time | 44% (12) | 26% (13) |
| Safety stop | 0% | 2% (1) |

On the 10th task, "Put the marker in the bag" (no public model ran it), v3 succeeded in 1 of 3 episodes. The operator
notes: "wrong item – flat screwdriver" (marker task), "moved marker instead of toy", "moved padlock" (toy task).

![Real robot: v3 against the public models](reports/images_1116/chart_real_robot.png)

We downloaded the 30 real-robot episodes (camera videos and robot signals) and measured them:

| Measure | Real robot | RoboLab (our cloud test) | MolmoSpaces board tasks (our cloud test) |
|---|---|---|---|
| Seconds in which the commands of the model go less than 0.02 rad (the model "hesitates") | **40%** | 42% | 3% |
| Commands late (median / longest gap) | 2 ms / 0.15 s | | |
| Episodes in which the gripper never closed | 6 of 30 | | |

- **The stops are the model, not the computer.** The commands come on time, but in 40% of the seconds the model asks
  for (almost) no motion. MolmoBot learned only from simulated MolmoSpaces houses; in a scene unlike them (the real
  lab, RoboLab) it hesitates.
- **The camera choice of v3 fails on the real robot.** v3 gives the model the left shoulder camera and finds it by the
  white robot base at the lower right of the image. In the real lab the walls and the table are white, so the choice is
  near random: the same task got a different camera in different takes.

![The three cameras of the real robot (first frame of 6 episodes)](reports/images_1116/real_robot_cameras.jpg)

| RoboLab, 12 tasks of the platform | v3 | Public models |
|---|---|---|
| Success | 4 of 12 (33%) | 74 of 216 (34%) |
| Mean subtask score | 0.403 | 0.556 (π0.5, the baseline) |

### The study of the failures of v3

We studied all 80 episodes of the two cloud runs of v3 (10 and 11 November, the same 40 episodes) and their videos.

| Task group | Episodes | Failed | What happened in the failures |
|---|---|---|---|
| Open | 20 | 13 | 7 never held the handle, 5 held it but did not pull, 1 pulled too little |
| Pick and pick-and-place | 40 | 10 | 3 closed only on air, 3 gripped but could not lift, 4 lifted and then lost the object |
| Close | 20 | 4 | The hand stayed beside the handle and closed on nothing |

- 9 tasks failed in both runs (18 of the 27 failures): most failures repeat, they are not bad luck.
- **"Pecking":** in a failed open task the gripper closes on nothing about 14 times (every 2 s), against about 4 times
  in a success. Every failure runs to the time limit: the model never tries another way.
- Half of the closes on nothing before a grasp are more than 5 cm above the place where the gripper holds the object
  at last; the grasp that held the object was 2 cm lower than the miss before it in 19 of 24 cases.

![v3 on "open the dresser" (#422): the fingers close beside the bar again and again](reports/images_1116/v3_open_miss_dresser422.jpg)

### The rules of 14 November

We added four rules to the MolmoBot server, each with its own server flag (all off by default; code in
`positronic_changes/molmobot_v3_jpeg_rl2/`):

| Flag | Rule |
|---|---|
| `--model.reword_tasks=True` | A task in another wording gets the wording of MolmoBot's training data: "Stack the yellow block on the red block" → "Pick up the yellow block and place it in or on the red block", "Grab a bagel" → "pick up the bagel." The 320 board tasks keep their text (checked: 0 of 320 change); 64 of the 120 RoboLab tasks change (`steps.py`) |
| `--model.split_tasks=True` | A task of several objects is given one step at a time, in the order of the task: "Put the cube and the banana in the bowl" → first the cube, then the banana. The next step starts when the gripper lets go of an object that it held for 2 calls |
| `--model.miss_deeper_m=0.02` | After a close on nothing (the gripper reads ≥ 0.95), a close within 6 cm of that place first moves the open gripper 2 cm lower (at most 3 times per episode, not in open and close tasks; `arm.py` gives the straight move) |
| `--model.close_votes=3` | A chunk that closes an open gripper is made 2 more times from the same observation; the gripper closes only when 2 of the 3 chunks close it |

Before the cloud tests, each rule was checked inside the image with a stand-in model that returns scripted chunks.

**Cloud test, board tasks** (40 episodes, 2 servers on one L40S, 4 episodes at a time each):

| Task group | Control (no new rule) | All rules | Deeper grasp | Vote | v3 (10–11 Nov) |
|---|---|---|---|---|---|
| Pick, hard (14) | 8 | 10 | **12** | 11 | 10 |
| Pick and place (6) | 5 | 5 | 5 | 5 | 5 |
| Open (10) | 1 | 2 | 2 | 2 | 3–4 |
| Close (10) | 8 | 8 | 9 | 9 | 8 |
| **All (40)** | **22** | **25** | **28** | **27** | **26–27** |

![New rules on 40 board episodes](reports/images_1116/chart_rules_board.png)

The deeper grasp acted in 12 episodes: the white stopwatch and the egg, which failed in all three runs without it,
succeeded; one task that usually succeeds failed. The vote changed only 8 of 223 closes.

![v3 on "pick up the white stopwatch" (#555): the fingers close above the flat object](reports/images_1116/v3_pick_stopwatch555.jpg)

**Cloud test, RoboLab** (the 12 tasks of the platform's `robolab.subset_12`, one episode each, the variants one after
the other on one L40S):

| Category | Tasks | Control (v3-jpeg-rl) | Training wording + steps | All rules | Platform run of v3 (10 Nov) |
|---|---|---|---|---|---|
| Visual | 4 | 2 / 0.88 | 3 / 0.88 | 3 / 0.88 | 3 / 0.88 |
| Relational | 4 | 0 / 0.12 | 0 / 0.12 | 1 / 0.38 | 1 / 0.25 |
| Procedural | 4 | 0 / 0.08 | 0 / 0.08 | 0 / 0.13 | 0 / 0.08 |
| **All (successes / mean score)** | 12 | 2 / 0.36 | 3 / 0.36 | **4 / 0.46** | 4 / 0.40 |

![RoboLab: control, wording + steps, all rules](reports/images_1116/chart_rules_robolab.png)

- The training wording changed 8 tasks; no failed task became a success (the stacking tasks stayed at 0). The steps
  rule went to the second step of "Put the cube and the banana in the bowl" once; the second object was not placed.
- The gain of "all rules" is mostly one task, "Put 2 bananas in the crate", whose wording the rules do not change.

**Decision:** image **v3-jpeg-rl2** = v3-jpeg-rl + training wording + steps + deeper grasp (no vote).

| | v3-jpeg-rl2 (14 Nov) | v3-jpeg-rl (13 Nov) | v3 (7 Nov) |
|---|---|---|---|
| Board total | 214 | 212 | 219 |
| Pick, hard | 34 | 33 | 39 |
| Pick and place, all four sets | 106 | 102 | 105 |
| Deeper grasps in the board run | 260 | – | – |

On the full board the deeper grasp gives no gain beyond the noise (it acted 260 times; pick hard 34 against 33). It did
not harm, and the image is the best of ours in the RoboLab cloud test, so it is our planned stage-2 image.

---

## 13 November: why v3 fails, the late-close rule, the first RoboLab test and image v3-jpeg-rl (66.3%)

### Late-close rule (no gain)

An offline replay of 6 recorded episodes through the model said that 21% of the chunks for an open gripper close it
only in their last 4 actions, and that most of these closes are chance (1 or 2 of 6 chunks of the same observation).
The rule kept the gripper open in such a chunk (`--model.close_before=12`).

| Run (40 episodes, cloud) | All | Pick (20) | Open (10) | Close (10) | Closes on nothing per pick episode |
|---|---|---|---|---|---|
| Late-close rule, 1 deferral | 24 | 14 | 3 | 7 | 3.5 |
| Late-close rule, each time | 24 | 14 | 2 | 8 | 3.0 |
| v3 (10–11 Nov) | 26–27 | 15 | 3–4 | 8 | 3.5–3.6 |

The rule acted on only 2% of the live calls: the replay did not predict the live server. On the 25–27 episodes that ran
with normal call times, the score equalled v3 (17 = 17, 15 = 15); the other episodes ran while 3 servers shared the GPU
(calls of 1.7–2 s), which we do not do again.

### First RoboLab test (12 tasks, 4 per category)

RoboLab needs an RTX GPU (Isaac Sim with Vulkan), so it ran on a cloud L40S. v3-jpeg runs in RoboLab with no change and
no error (model call 0.16 s).

| Category | Tasks | Successes | Mean score |
|---|---|---|---|
| Visual | 4 | 3 | 0.88 |
| Relational | 4 | 1 | 0.33 |
| Procedural | 4 | 1 | 0.25 |
| **All** | 12 | 5 | 0.49 |

In 3 of the 7 failed tasks the arm froze with an open gripper from about 4 s to the end; no success froze. The still-arm
rule of v3 (7 November) is for this case, but its wording ("pick up the X and place it on the Y") matched none of the
120 RoboLab tasks ("Put the X in the Y").

![RoboLab "put the butter box on the raisin box": the arm stays up for the whole episode](reports/images_1116/robolab_frozen_butter.jpg)

### Image v3-jpeg-rl

The still-arm rule now also reads "put / place / move / stack the X …" and "pick up the X and place / put it …" (54 of
the 120 RoboLab tasks; the 320 board tasks get the same pick part as before).

| RoboLab, same 12 tasks | v3-jpeg | v3-jpeg-rl |
|---|---|---|
| Successes | 5 | 5 |
| Mean score | 0.49 | **0.51** |
| "Put the rubiks cube to the left of the bowl" | 0.33 | **0.67** |

The rule acted in 5 of 12 tasks; no task got worse. Board run: 212/320 (the rule does not act on board tasks).

![RoboLab "stack the yellow block on the red block": the robot puts a blue block in the bin](reports/images_1116/robolab_wrong_block.jpg)

---

## 12–13 November: FLUX 3 Action (a new public model) in the 24 GB of a board run (no gain)

FLUX 3 Action DROID (Black Forest Labs, public image `positro/flux3-action`) is one of the public models of the real
robot board. Published, it needs about 33 GB of GPU memory; a board run gives 24 GB. We made it fit: text encoder
on the CPU, the DiT packed in place, memory capped at 24192 MiB (peak of the process 19,084 MiB, no out-of-memory error).
Then five cloud tests on the 40 episodes of our board-load test:

| Run (40 episodes) | All | Pick + pick-and-place (20) | Open (10) | Close (10) |
|---|---|---|---|---|
| FLUX as published (24 GB) | 15 | 3 | 3 | 9 |
| FLUX + v3 rules (left camera, still-arm rule, v3 timing) | 13 | 4 | 0 | 9 |
| Try 3: request the next plan 0.9 s earlier (no waiting) | 14 | 0 | 5 | 9 |
| Try 4: both shoulder cameras, whole plan | 18 | 7 | 2 | 9 |
| Try 4: both shoulder cameras, 1.03 s of each plan | 19 | 8 | 1 | 10 |
| Try 5: firm gripper (closed from 0.35 until 0.1) | 14 | 4 | 0 | 10 |
| Try 5: firm gripper + hybrid timing | **20** | 6 | 4 | 10 |
| **v3 (MolmoBot), same episodes** | **26–27** | **15** | 3–4 | 8 |

![FLUX 3 Action against v3](reports/images_1116/chart_flux.png)

- A FLUX call takes about 0.85 s (MolmoBot: 0.23 s). With the v3 timing the robot stood still 9.9 s per episode.
- Requesting earlier removed the waiting, but the plans were older: command jumps 3 times bigger, and pick fell to 0.
- FLUX learned from both shoulder cameras: giving it both (as published, one view twice) helped pick most (+4 to +5).
- A firm gripper made it close too early ("closed on nothing" 1 → 7 of 20 pick episodes).
- Continuous motion helped open tasks (5/10 and 4/10 against 0–2/10 with stop-and-think).
- Decision: FLUX stays below v3 by 6 or more episodes; we stopped the FLUX work. (FLUX also has a non-commercial
  licence.)

---

## 11 November: JPEG camera frames, image v3-jpeg (65.6%)

The model server can ask the client for JPEG frames (quality 90) in place of raw frames
(`positronic_changes/patches_v3_line/0007-Ask-for-JPEG-camera-frames-in-the-MolmoBot-server.patch`). A raw frame makes
each call slow on a network, and the real robot and RoboLab send three cameras.

| Cloud board-load test (H100, 40 episodes) | v3 + JPEG | v3, raw frames | v3 (10 Nov, L40S) |
|---|---|---|---|
| Solved | 26/40 | (stopped after 6) | 27/40 |
| Model call, median (charged to the robot) | 322 ms | 820 ms | 232 ms |

Board: 210/320 against 219 for v3 (pick hard 31 against 39; the other sets within ±3): in the noise. We kept JPEG for
stage 2.

---

## 10 November: image v6, both action experts on the GPU (65.0%)

v5-touch swapped two action experts on the GPU at each task change (about 290 ms of robot time each). v6 keeps both on
the GPU (1.07 GB more memory). Board-load test in the cloud (2 servers, 4 episodes at a time each, as the board runs):

| 40 episodes | v6 | v5-touch | v3 | v4 |
|---|---|---|---|---|
| Solved | 27 | 25 | 27 | 29 |
| Model call, median | 245 ms | 485 ms | 232 ms | 231 ms |

Board: 208/320 (v5-touch 197): the fix works, but pick and pick-and-place stay below v3 (186 against 199). From here on we
built on v3.

---

## 9 November (evening): top-5 study, cloud test and image v5-touch (61.6%)

### Study of the top 5 teams

The board shows a public replay (videos) of the best run of each team. The rules say: "Do not train on data from our
evaluation runs, other than the results of your own team". We used the replays only to compare and to choose test
episodes. We did not train on them.

`risers/competition_runs/board_videos/download_board.py` reads the board without a key and downloads the replays of
the top 5 and our own. `compare_top.py` compares the successes per set:

| Set | Episodes | #1 | #2 | #3 | #4 | #5 | Our v3 | Top-5 mean − v3 |
|---|---|---|---|---|---|---|---|---|
| Pick, normal | 59 | 56 | 57 | 55 | 56 | 55 | 55 | +0.8 |
| Pick and place, hard | 58 | 41 | 42 | 35 | 40 | 39 | 39 | +0.4 |
| Pick, hard | 57 | 44 | 39 | 37 | 33 | 41 | 39 | −0.2 |
| Pick and place, normal | 54 | 49 | 45 | 44 | 47 | 43 | 48 | −2.4 |
| Pick and place, color | 16 | 15 | 15 | 15 | 11 | 13 | 12 | +1.8 |
| Place next to | 16 | 8 | 4 | 0 | 5 | 4 | 6 | −1.8 |
| Close, normal | 15 | 13 | 13 | 15 | 14 | 11 | 13 | +0.2 |
| Open, normal | 15 | 4 | 6 | 6 | 5 | 5 | 2 | +3.2 |
| Open, hard | 15 | 4 | 5 | 6 | 4 | 4 | 1 | +3.6 |
| Close, hard | 15 | 4 | 12 | 12 | 9 | 7 | 4 | +4.8 |
| **All** | 320 | 238 | 238 | 225 | 224 | 222 | 219 | **+10.4** |

The gap to the top 5 is in the open tasks (+6.8 episodes) and the hard close tasks (+4.8). On pick tasks we are
level with them. 8 of the 30 open episodes are solved by no top-5 team.

**How their arms move.** The replays have only videos, no gripper data. `grip_from_video.py` reads the gripper
closure from the wrist video. It is a linear model of the finger area of the image, trained on our own local runs,
where the true gripper signal is known. On local runs it did not see, it finds the first close within 1 s in 74% of
the episodes. On the hard pick sets the wrist camera sits differently in each episode, and the reading is wrong in 29%
to 50% of them. So we use only the 6 sets where it is right.

| Set | Top-5 successes: first close, closes | Our v3 successes: first close, closes | Our v3 failures: first close, closes |
|---|---|---|---|
| Pick, normal | 2.9 s, 1 | 3.4 s, 1 | 3.4 s, 10 |
| Pick and place, normal | 3.7 s, 1 | 3.8 s, 1 | 3.6 s, 11 |
| Open, normal | 8.8 s, 1 | 11.7 s, 1 | 4.9 s, 9 |
| Close, normal | 3.0 s, 0 (push) | 2.8 s, 0 | 5.3 s, 10 |

- When we succeed, we move like the top teams: one grasp at about the same time.
- When we fail, the gripper closes 9 to 11 times: the first grasp misses and every retry misses too.
- In open tasks the top teams close the gripper at about 8.8 s, after they reach the handle. Our failures close at
  about 4.9 s, before the handle. This supports the touch grasp (below).
- In close tasks the top teams push the door shut and do not close the gripper. v3 grasps again and again. The close
  push rule of v4 does the same as the top teams.

### Test set of 34 "reliable" episodes, run in the cloud

`tests_1108/reliable34.json` holds the 34 board episodes that 3 or more of the top 5 solve and that 2 or more of our 3
board runs (v3, v4, v5) failed. We ran v3 and v5-touch on them on a Nebius cloud VM (L40S GPU, 32 CPUs). Three test
streams ran side by side, each with its own policy server (a fourth server did not fit in the 48 GB GPU). Time 1.1 h,
cost $2.53 (plus $0.28 for a first start that stopped at the setup).

![34 reliable episodes](reports/images_1110/chart_reliable34.png)

| Group | Episodes | Board v3 | Cloud v3 | Cloud v5-touch | Top-5 mean |
|---|---|---|---|---|---|
| Open and close | 11 | 4 | 3 | 5 | 7.8 |
| Pick and pick and place | 23 | 6 | 12 | 13 | 16.6 |
| **All** | 34 | 10 | 15 | **18** | 24.4 |

v3 gets 15 in the second run because the set holds episodes that we failed before; the second v3 run agrees with the
board run on only 21 of the 34 episodes. So the fair comparison is v5-touch against v3 in the same cloud run: 18
against 15. In open and close tasks v5-touch gains: hard close 0 → 2, normal open 2 → 3. It lost one normal close
episode (#86), where v5 is slow.

### Board result of v5-touch: 61.6%

We submitted v5-touch (v5 + touch grasp) on 9 November, while 5 submissions per day were still allowed.

| | v3 | v4 | v5 | v5-touch |
|---|---|---|---|---|
| Open (30) | 3 | 1 | 1 | **4** |
| Close (30) | 17 | 19 | **20** | 18 |
| Pick and pick and place (260) | **199** | 195 | 194 | 175 |
| **Total** | **219** | 215 | 215 | 197 |

Open tasks gave our best board result (4/30). But pick tasks fell by about 20 episodes. In the 4 earlier runs with
per-set data the pick tasks were always 194 to 199, so this is not noise. The pick code is the same in v5 and v5-touch (we compared the code
inside the two images).

**Cause (most likely): the action expert swap.** Images v5 and v5-touch hold two action experts. Only the one in use
stays on the GPU; the other waits on the CPU. The board runs about 4 episodes at a time on one policy server, so pick
and open/close calls alternate. v5 changed the expert 1,814 times and v5-touch 1,509 times. A change moves 2 × 1.07 GB
between the CPU and the GPU: **290 ms** on our PC (measured in the image), more than a model call (180 ms). The
platform charges the robot the wall time of each model call (`eval.charge_inference_time = True`, also in the
simulator), and the server does one call at a time. So each change also stops the other episodes. The hard pick set
has the shortest time limit (21 s), and it lost the most: v3 39, v4 40, v5 36, v5-touch 29. Our local and cloud tests
run one episode per server, so they did not show this.

**Fix:** keep both action experts on the GPU (1.07 GB more GPU memory). The next image will have this fix.

---

## 9 November: grasp rules for open tasks (local tests)

All tests on the 30 open episodes of the board (`tests_1108/open30.json`), on the local PC, one episode at a time.

![Local open tests](reports/images_1110/chart_open_local.png)

| Run | Action expert | Rules | Open, normal | Open, hard | Solved |
|---|---|---|---|---|---|
| op_base | original | v4 rules | 2/15 | 1/15 | 3 |
| op_word | original | v4 + reword to "pick up the X handle" | 0/15 | 0/15 | 0 |
| op_both2 | original | v4 + reword + open pull | 3/15 | 0/15 | 3 |
| op_pull | original | v4 + open pull | 3/15 | 1/15 | 4 |
| op_step1000 | ours, step 1000 | v4 + open pull | 1/15 | 1/15 | 2 |
| op_step2400 | ours, step 2400 | v4 + open pull | 3/15 | 1/15 | 4 |
| op_regrasp | ours, final | v4 + open pull + regrasp | 3/15 | 1/15 | 4 |
| op_flow10 | ours, final | v4 + open pull + 10 flow steps | 1/15 | 1/15 | 2 |
| **op_touch** | ours, final | v4 + open pull + touch grasp | **5/15** | 1/15 | **6** |

### Why the model does not open: it does not hold the handle

The gripper data of the local runs shows that neither expert holds a handle. The longest hold in an episode is 0.5 to
0.7 s (median), and the hand moves about 1 cm while closed. Our demos close once at about 5 s, hold about 5 s and pull
16 to 21 cm. Most open wins of both experts came from a bump of the arm, not from a grasp and a pull.

![Original expert vs step-1000 expert on episode #107](reports/images_1110/step1000_vs_v4_ep107.jpg)

*Episode #107 "open the dresser.": the original expert with the open pull (top two rows) opens the drawer. The step-1000
expert (bottom two rows) moves to the side of the drawer and stays there.*

### Regrasp rule: no gain

Option `--model.open_regrasp`: when a level gripper closes on nothing, it backs off 3 cm, moves 6 cm in with an offset
of 0, +3 or −3 cm along the finger axis, and closes again. Result 4/30, the same as without it. The rule fired 72
times in 20 episodes, and only 1 try closed on something. Each try costs about 2.3 s of the 31 s. The wrist pictures
show why: the handle is 5 to 15 cm away or not in view. The misses are aim errors, not small offsets.

![Wrist camera at the closes of failed episodes](reports/images_1110/regrasp_misses.jpg)

*Wrist camera at the first 4 closes of 4 failed open episodes: each close is on nothing.*

### 10 flow steps for open and close tasks: worse

Option `--model.open_close_flow_steps=10` (the model default; we use 3). Result 2/30.

### Touch grasp: the best open result (6/30)

Option `--model.open_touch`. When the model closes a level, open gripper in an open task, a script takes over:

1. On a drawer-like task (drawer, dresser, desk, table, nightstand, chest), turn the fingers so they close vertically
   (a drawer handle is mostly a horizontal bar).
2. Move the open gripper in along its axis, 3 cm per call, until a call moves it less than 1 cm (it touches
   something) or after 3 calls.
3. Close. When two readings in a row show the fingers stopped on something, pull (the open pull, chained).

At most 2 touch grasps per episode. Result: 6/30 (normal 5/15, hard 1/15). 56 touch grasps, and 13 pulls in 12
episodes; the earlier runs had 0 to 8 pulls.

---

## 9 November: open/close data, cloud training and image v5 (67.2%)

### Why train: the model never saw open or close tasks

The MolmoBot training data has 8 task kinds on 2 robots. For the Franka arm there are only pick, pick and place, color
and next-to tasks. Open and door data exists only for the RB-Y1 robot. So the DROID model never saw open or close
tasks.

### Data generation

`risers/datagen/risers_datagen.py` adds MolmoSpaces data configs that make open and close demos with the scripted
planner of MolmoSpaces:

- `RisersOpenMore`, `RisersCloseMore`: normal rooms (iTHOR train rooms; the board uses the validation rooms).
- `RisersOpenHard*`, `RisersCloseHard*` (iTHOR, ProcTHOR, Holodeck): copies of the board's hard benchmark settings
  (start pose noise 0.26 rad, height ±0.25 m, base turn ±0.52 rad) with the board's hard cameras.

The local PC made the normal demos (3 workers). A Nebius cloud VM (L40S, 16 workers) made the hard demos in 2.7 hours
($6.07).

![Board scenes and our generated demos](reports/images_1110/datagen_board_vs_ours.jpg)

*Left: board episodes. Right: our generated demos of the same task kinds.*

| Demos | Normal rooms | Hard settings | All |
|---|---|---|---|
| Open | 668 | 574 | 1,242 |
| Close | 229 | 484 | 713 |
| **All** | 897 | 1,058 | **1,955** |

Each demo is used twice in training, once with the left and once with the right shoulder camera (3,910 trajectories).

### Training on the H100

| | |
|---|---|
| Model | MolmoBot-Img-DROID. Only the action expert trains (536 M parameters); the rest is frozen |
| Steps | 2,500 steps × 128 trajectories, about 3.5 s per step (2 h 25 min) |
| Machine | Nebius H100 80 GB VM, 4.1 h with setup, $18.62 |
| Saves | Every 200 steps, copied to the local disk (the first run stopped at step 1,160 to add the saves; the restart gave the same loss at every step) |
| Loss | Action flow loss 0.067 (step 20) → 0.022 (step 2,500) |

![Training loss](reports/images_1110/chart_training_loss.png)

### Image v5: two action experts

New server options `--model.open_close_expert=<file>` and `--model.open_close_expert_tasks=both|open|close`. Tasks
that start with "open the" or "close the" use our action expert; all other tasks use the original one. Image v5 = v4
flags + `--model.open_pull=True` + our expert (patch `0010`).

Board result (submission `3f52961f7f2dcab4`): **215/320 = 67.2%**. Open 1/30, hard close 8/15 (v3: 4), normal close
12/15 with a median time of 7.8 s (v3: 1.9 s). Our expert levels the gripper only after a median of 6.4 to 7.0 s; the
demos do it in 2.8 s.

### Local tests of the saved experts

Step 1,000: 2/30 open. Step 2,400: 4/30, the same as the original expert with the open pull. We stopped the tests of
steps 2,000, 1,400 and 800 because the later steps gave no gain.

---

## 8 November: open tasks, the open pull and v3 again (68.1%)

### v3 again: 218

The same v3 image gave 218 (first run 219). This measures the noise (see "Run-to-run noise" above).

### Why open tasks fail

- All 30 open episodes start closed. Success: the joint opens to 15% of its range or more. 47 of the 60 open and
  close objects slide (drawers), 13 turn on a hinge (doors).
- In failed open episodes of v4 the gripper travels a median of 2.0 m in 30 s, but never more than 39 cm from its
  start. It wanders back and forth. The fingers are closed 35% to 40% of the time, and 90% of those closed readings are
  fully shut: the gripper grasps air.
- Gap to the 1st team: all in the normal sets (open normal 1.3 against 5, close normal 12 against 15). On the hard sets
  our mean is equal to theirs.

### Open matrix

Two new options (patch `0010`): `--model.open_as_pick` (the open task becomes "pick up the X handle.") and
`--model.open_pull` (when the gripper holds something, pull it straight out 6 mm per action for 2 calls, at most 3
times). Results: see the open test table above (op_base 3, op_word 0, op_both2 3, op_pull 4). Reword hurts; the pull
gives +1.

### Hard pick failures (v4 board, 37 failures)

| Cause | Episodes |
|---|---|
| The object slipped after the grasp | 12 |
| Never near the target object | 7 |
| Held another object | 7 |
| Closed at the target, but every try missed | 8 |
| Object too large (toilet, pan, pot) | 3 |

Of the 115 hard pick episodes, 59 were solved in all 3 runs (v3, v4-push, v4), 37 in some and 19 in none.

---

## 7 November (evening): close push and camera switch, images v4-push and v4 (67.8%, 67.2%)

### Blocked left camera

`competition_runs/video_tools/camera_check.py` measures the detail (mean grey gradient) of each shoulder camera. In
about 7 board episodes of v3 the left camera sees only furniture or a wall. Almost all are open or close tasks.

![Blocked left camera](reports/images_1110/blocked_left_camera.jpg)

*Left image of each pair: the left shoulder camera (blocked). Right image: the other shoulder camera.*

Option `--model.camera_fallback=True`: when the detail of the left camera is below 0.6 and the other camera has 1.5
times more, the model uses the other camera.

### Close push

The v3 videos show that in close tasks the robot reaches the door and then waits near it, or grasps it again and
again. Option `--model.close_push_after=6` (patches `0007`, `0008`, with a numpy forward kinematics of the FR3 in
`arm.py`): after 6 model calls, when the gripper stays within 8 cm for 4 readings, a script pushes. A gripper that
points down drops 6 or 10 cm and then pushes 3 × 12.8 cm away from the robot base. A level gripper pushes along its
axis. At most 3 pushes, with 4 model calls between them.

### Local tests: 15 hard close episodes

![Local close tests](reports/images_1110/chart_close_local.png)

| Run | Hard close | Notes |
|---|---|---|
| v3 settings | 4/15 | The same 4 as the board |
| + close push | 7/15 | Push solved #109 and #129 (and #149); faster #19 (27 → 11 s) and #49 (14.5 → 8.4 s). No losses |
| + camera switch | 6/15 | Switch solved #79 |
| image v4 (both) | 7/15 | The wins of both, no losses |

### Board results

| Submission | Close, hard | Total |
|---|---|---|
| v3 | 4 | 219 |
| v4-push (`2518efd8af2927f6`) | 6 | 217 (67.8%) |
| v4: push + camera (`2e63188780383ff`) | 9 | 215 (67.2%) |

The fix works on the board: hard close went from 4 to 9. But the other 290 episodes vary by about ±6 per run, so the
total did not go up.

We also checked MolmoAct2 for close tasks (it solved 8 or 9 hard close episodes on the board). MolmoAct2 (15 GB) and
MolmoBot (10.5 GB) do not fit the 24 GB board GPU together, so we dropped it.

---

## 7 November: the frozen arm, still-arm rule and image v3 (60.0% → 68.4%)

### The problem

The replay videos of image v2 show 26 failures where the arm makes a small move in the first 1 to 3 s and then
stays still until the time limit. We call these episodes "frozen". The object is often right below the gripper.

| Set | Frozen failures | All failures |
|---|---|---|
| Pick and place, normal rooms | 11 | 15 |
| Pick and place, hard | 8 | 24 |
| Place next to | 5 | 12 |
| Open, hard | 2 | 14 |
| Pick, both sets | 0 | 31 |

On the local PC, a frozen arm moves about 0.004 rad in 3 s (median of the largest joint change). Other failed
episodes move 0.17 to 0.47 rad in 3 s.

Test set: `risers/tests_1107/frozen19.json` holds 19 board episodes that froze with image v2 (11 pick and place in
normal rooms, 8 hard pick and place).

### Test 1: task wording and 3 flow steps — did not stop the freeze

The board pick-and-place tasks say "pick up the X and place it on the Y.". The MolmoBot training data says "Pick up
the X and place it in or on the Y". The new server option `--model.training_wording=True` (patch `0005`) gives the
model the training wording.

| Setting | 19 frozen episodes: solved | Frozen | 28 hard episodes: solved |
|---|---|---|---|
| 5 flow steps, board wording (image v2) | 2 | 14 | 16 |
| 5 flow steps, training wording | 3 | 15 | – |
| 3 flow steps, board wording | 4 | 14 | 17 |
| 3 flow steps, training wording | 2 | 13 | 18 |

- The arm also freezes on the local PC. The wording and the flow steps do not stop it. 10 of the 19 episodes froze
  in all 4 runs.
- With 3 flow steps the robot waits 42% of the time, against 47% with 5. A gain of 1 or 2 episodes of 28 is inside
  the run-to-run noise (about 4 episodes).

### Test 2: what makes a frozen arm move

The model starts each call from new random noise. So a second call with the same input does not help. In a frozen
episode, the commands of the model are small too: the arm is not blocked.

`risers/tests_1107/probe_freeze.py` loads the model and takes the recorded camera frames and joints at 8 s and 20 s
of the frozen local episodes. It asks the model 3 times for each changed input, and measures the largest joint
change of the 12 actions that the robot plays. At 16 of the 28 moments the probe gives the frozen answer again. At
the other 12 moments the arm moves with no change, probably because the recorded video is compressed.

| Change of the input | Moments where the arm moves (of 16) | Answers that move (of 48) |
|---|---|---|
| No change | 0 | 1 |
| The other shoulder camera | 4 | 12 |
| The training wording | 1 | 3 |
| 10 flow steps | 0 | 1 |
| **Only the pick part of the task: "pick up the X."** | **16** | **48** |

The pick sets never froze on the board, and the pick part of the task moves the frozen arm every time.

### The still-arm rule

New server option `--model.still_calls=N` (patch `0006`):

- The server keeps the arm joints of the last N + 1 calls of each episode.
- When the joints stay within 0.02 rad and the gripper is open, the model gets only the pick part of a
  pick-and-place task: "pick up the X.".
- When the gripper closes, the model gets the full task again.
- The rule reads the 3 board wordings: "place it on", "place it in or on" and "place it next to". That is 144 of the
  320 board tasks. Pick, open and close tasks do not change.
- The server logs each switch: "the arm is still and the gripper is open".

With N = 3, the switch comes after about 2.5 s of a still arm on the competition machine.

### Test 3: the rule on the local PC — helped

| Run (3 flow steps) | 19 frozen episodes: solved | Frozen | Rule switches |
|---|---|---|---|
| Without the rule | 4 | 14 | – |
| **With the rule** | **10** | **0** | 15 |

- Pick and place in normal rooms: 8 of 11, against 2 of 11 without the rule.
- Hard pick and place: 2 of 8. The arm moves, but the grasp fails.
- 8 of the 10 episodes that froze in all 4 runs of test 1 were solved.

Check on the 28 hard episodes (`hard28.json`), 3 flow steps:

| Run | Solved | Hard pick | Hard pick and place | Frozen | Rule switches |
|---|---|---|---|---|---|
| Without the rule | 17/28 | 10/16 | 7/12 | 1 | – |
| With the rule | 17/28 | 9/16 | 8/12 | 0 | 0 |

The arm did not freeze in these 28 episodes, so the rule did not switch. The result is the same as without the rule,
inside the noise. So the rule does not harm episodes where the arm moves.

The full tables: [risers/tests_1107/results.md](risers/tests_1107/results.md) and
[risers/tests_1107/probe_freeze.md](risers/tests_1107/probe_freeze.md).

### Image v3

Image `docker.io/denistonantony/molmobot-img-droid@sha256:0a62b44de814b613a048914e8b4b892ba8973dede2a3e9c9db007477f49185fa`
(tag `v3`, public). It is image v1 with one more layer (`risers/molmobot_image/Dockerfile.settings`). The layer holds
the current MolmoBot server code and these server flags:

```
--model.camera=left --pipeline.horizon_sec=0.7667 --model.num_flow_steps=3 --model.still_calls=3
```

Platform start test (`docker/test_policy_image.sh --gpu`, no network): pass, the server answered after 65 s.

### Board result of image v3: 68.4%, rank 2

Submission `2a74d6b52a67c4be`: **219/320 = 68.4%**, rank 2 of 33. Image v2: 192/320 = 60.0%.

| Set | Episodes | v3 | v2 | Change | v3 median s | v2 median s |
|---|---|---|---|---|---|---|
| Pick, normal rooms | 59 | 55 | 56 | −1 | 4.8 | 5.1 |
| **Pick, hard** | 57 | **39** | 29 | **+10** | 10.5 | 13.1 |
| **Pick and place, normal rooms** | 54 | **48** | 39 | **+9** | 11.2 | 13.1 |
| **Pick and place, hard** | 58 | **39** | 34 | **+5** | 19.6 | 20.7 |
| Pick and place, color | 16 | 12 | 11 | +1 | 18.3 | 22.6 |
| Place next to | 16 | 6 | 4 | +2 | 24.5 | 20.7 |
| Open, data generation | 15 | 2 | 1 | +1 | 19.2 | 19.5 |
| Open, hard | 15 | 1 | 1 | 0 | 5.6 | 7.6 |
| Close, data generation | 15 | 13 | 11 | +2 | 1.9 | 2.3 |
| Close, hard | 15 | 4 | 6 | −2 | 5.0 | 5.0 |

The median columns use the episodes that both images solved in that set.

- Pick and place in normal rooms gained 9. This set had the most frozen failures (11 of 15). The rule switched the
  task 42 times in the 320 episodes (board log `risers/competition_runs/molmobot_img_v3/policy_log.txt`).
- Frozen failures on the board fell from 26 (v2) to 2 (v3; we checked 97 of the 101 failures).
- Hard pick gained 10. The rule does not act on pick tasks, so this gain comes from 3 flow steps and from chance.
  The model time on the competition machine fell to p50 190 ms per call (v2: 245 ms).
- v3 solved 45 episodes that v2 did not solve. v2 solved 18 episodes that v3 did not solve.
- On the 174 episodes that both images solved, the median time fell from 11.4 s to 10.5 s.
- The two changes are in one image, so the board does not separate their gains exactly.
- Our test sets are board episodes. We tuned settings by running them again on the local PC. We did not train
  on them.

### Where the points are now (analysis after v3)

Comparison with the 7 best teams, from their public board replays:

| Set | Episodes | v3 | Best of the top 8 | Gap |
|---|---|---|---|---|
| Pick, normal rooms | 59 | 55 | 57 | 2 |
| Pick, hard | 57 | 39 | 45 | 6 |
| Pick and place, normal rooms | 54 | 48 | 49 | 1 |
| Pick and place, hard | 58 | **39** | 39 | 0 (best) |
| Pick and place, color | 16 | 12 | 14 | 2 |
| Place next to | 16 | **6** | 6 | 0 (best) |
| Open, data generation | 15 | 2 | 8 | 6 |
| Open, hard | 15 | 1 | 5 | 4 |
| Close, data generation | 15 | 13 | 15 | 2 |
| Close, hard | 15 | 4 | 10 | 6 |

- Speed is no longer the main problem: on the episodes that both solved, our robot takes 1.1 times as long as the
  top teams (it was 1.6 to 1.9 times with the 47.2% image).
- Open and close: in the replay videos, the robot goes to the handle and stays there. It does not pull (open) or
  push (close). MolmoBot has no open or close training data. Open is hard for all teams: 14 of our 27 open
  failures are solved by none of the top 7 teams.
- Our MolmoAct2 runs solved 8, 8 and 9 hard close episodes (v3: 4). But MolmoAct2 (about 15 GB) and MolmoBot
  (about 10.5 GB) do not fit together on the 24 GB competition GPU. An 8-bit MolmoAct2 (about 6 GB) could fit.
  This is not tested.
- In 7 episodes the left shoulder camera faces a wall or furniture and sees almost nothing. 6 of them are open or
  close tasks. The other camera sees the scene. `risers/competition_runs/video_tools/camera_check.py` finds them.

---

## 6 November: 12 actions per call and 5 flow steps, image v2 (47.2% → 60.0%)

### Image v2

Image `docker.io/denistonantony/molmobot-img-droid@sha256:d0bdd083425e397046c6e4536000b4aa3b10a4445a0faf46ec6c6f85a7fb1e23`
(tag `v2`, public). It is image v1 with one more layer (`risers/molmobot_image/Dockerfile.settings`). The layer holds
the current MolmoBot server code and these server flags:

```
--model.camera=left --pipeline.horizon_sec=0.7667 --model.num_flow_steps=5
```

| Check | Result |
|---|---|
| Platform start test (`docker/test_policy_image.sh --gpu`, no network) | Pass: the server answered after about 95 s |
| 4 hard episodes that `play12_flow5` solved and `base` failed | 3/4 solved. The robot waits 41% (`play12_flow5`: 39%, `base`: 59%) |

The new code logs the model time once per 100 calls: "MolmoBot inference over 100 calls". The board log then
shows the model time on the competition machine.

### Board result of image v2: 60.0%

Submission `58f19b77fa0acea3`: **192/320 = 60.0%**, against 151/320 = 47.2% for image v1 (`30b01a00181a225`).

| Set | Episodes | v2 | v1 | Change | v2 median s | v1 median s |
|---|---|---|---|---|---|---|
| Pick, normal rooms | 59 | 56 | 56 | 0 | 5.0 | 7.5 |
| **Pick, hard** | 57 | **29** | 14 | **+15** | 9.2 | 16.0 |
| Pick and place, normal rooms | 54 | 39 | 37 | +2 | 12.9 | 21.3 |
| **Pick and place, hard** | 58 | **34** | 19 | **+15** | 19.2 | 33.3 |
| Pick and place, color | 16 | 11 | 9 | +2 | 22.6 | 25.5 |
| Place next to | 16 | 4 | 0 | +4 | – | – |
| Open, data generation | 15 | 1 | 3 | −2 | 19.5 | 21.3 |
| Open, hard | 15 | 1 | 1 | 0 | – | – |
| Close, data generation | 15 | 11 | 9 | +2 | 2.3 | 3.8 |
| Close, hard | 15 | 6 | 3 | +3 | 3.7 | 11.6 |

- The two hard sets give 30 of the 41 more successes. The top 6 teams solved 25 to 40 hard pick episodes and 32 to
  39 hard pick and place episodes. Image v2 solved 29 and 34, so it was then in their range.
- On the 130 episodes that both images solved, the median time fell from 16.0 s to 9.9 s.
- v2 solved 62 episodes that v1 did not solve. v1 solved 21 episodes that v2 did not solve.
- The board log (`risers/competition_runs/molmobot_img_v2/policy_log.txt`) gives the model time on the competition
  machine: p50 245 ms per call (67 logs of 100 calls, 242 to 266 ms).
- Open was the weakest task: 2 of 30. Place next to was 4 of 16.

---

## 5–6 November (night): speed tests on 28 hard episodes

### Why speed

The public board replays of the 47.2% image showed that the two hard sets hold the largest gap:

| Set | Episodes | Time limit | The Risers (47.2% image) | Top 6 teams |
|---|---|---|---|---|
| Hard pick | 57 | 21 s | 14 (25%) | 25–40 (44–70%) |
| Hard pick and place | 58 | 41 s | 19 (33%) | 32–39 (55–67%) |
| Pick, normal rooms | 59 | 31 s | 56 (95%) | 51–56 (86–95%) |

On the episodes that both we and a top-6 team solved, our robot took 1.6 to 1.9 times as long, in every set. The
robot waited for the model for about 63% of each episode, and the hard sets have short time limits.

### Test set

`risers/eval_local/hard28.json`: 28 board episodes from the two hard sets.

| Group | Hard pick | Hard pick and place |
|---|---|---|
| Our board run failed, and 6 or more of the 11 best teams solved | 12 | 9 |
| Our board run solved | 4 | 3 |

### Model time per call (model alone on the GPU)

| Flow-matching steps | Time per call |
|---|---|
| 10 (default) | 439 ms |
| 5 | 282 ms |
| 3 | 218 ms |

Each flow-matching step takes about 32 ms. The rest of the call takes about 120 ms.

### Step 1: more actions per call and fewer flow steps — helped a lot

All runs use MolmoBot-Img-DROID, half-overlap timing and the left camera.

| Run | Actions played per call | Flow steps | Solved | Hard pick | Hard pick and place | Robot waits | Time per call (with the simulator) |
|---|---|---|---|---|---|---|---|
| base (the 47.2% image) | 8 | 10 | 3/28 | 1/16 | 2/12 | 65% | 1062 ms |
| play12 | 12 | 10 | 6/28 | 3/16 | 3/12 | 56% | 1165 ms |
| flow5 | 8 | 5 | 7/28 | 2/16 | 5/12 | 56% | 790 ms |
| **play12_flow5** | **12** | **5** | **16/28** | **9/16** | **7/12** | **47%** | 790 ms |

| Run | Episodes that top teams solve and we failed (21) | Episodes we solved on the board (7) |
|---|---|---|
| base | 2 | 1 |
| play12 | 3 | 3 |
| flow5 | 5 | 2 |
| **play12_flow5** | **12** | **4** |

- Each change alone helps a little (+3 and +4). Together they help much more (+13).
- Fewer flow steps cut the time per call by about 25% when the simulator runs on the same GPU.
- Playing 12 actions per call means fewer stops to wait for the model. The model predicts 16 actions and the
  half-overlap timing drops 4, so 12 is the most it can play.

### Step 2: gripper rule — did not help

| Run | Solved | Hard pick | Hard pick and place | Failures where the gripper closed, then opened again |
|---|---|---|---|---|
| play12_flow5 | 16/28 | 9/16 | 7/12 | 11 |
| grip40 (play12_flow5 and the rule) | 16/28 | 9/16 | 7/12 | 11 |

- The rule changes nothing. When the robot opens the gripper, the model value is clearly low. The model decides to
  open, so a second threshold does not stop it.
- The two runs solved 12 of the same episodes and 4 different episodes each. So a difference of up to about 4
  episodes on this set can be chance.

### Step 3: top-team replay videos

We compared our board run with the runs of 3 top teams on 8 hard-pick episodes that they solve and we fail.

- In most episodes our robot moves along about the same path as the top teams' robots. It arrives late and runs out
  of time. The top teams finish in 6 to 19 s. The limit is 21 s.
- In some episodes our robot goes to the wrong place first, then turns back.
- We saw no grasp method of the top teams that differs from ours.

Full results: [reports/2026-11-06-overnight-results.md](reports/2026-11-06-overnight-results.md).

---

## 5 November: change to MolmoBot (28.1% → 36.6% → 40.6% → 47.2%)

On 2 November we found MolmoBot, a robot model from Ai2 that is trained in the same simulator. Positronic had no
server for it, so we wrote one (`positronic_changes/`, patch `0001`).

### Local tests before the first MolmoBot submission

| Test | Result |
|---|---|
| Molmo2-8B (a vision-language model) as a robot policy | No: it has no robot action output |
| MolmoBot-DROID offline check against expert demos | Joint error 0.011 rad, gripper agreement 99%, 0.55 s per call, 10.1 GB GPU memory |
| 20 pick episodes (`molmo.franka_pick_mini`) | **MolmoBot 17/20**, GR00T fine-tune 12–13/20, MolmoAct2 8/20, untrained GR00T 6/20 |
| 6 open and close episodes | MolmoBot 2/6, MolmoAct2 4/6 |

### Submission 1: MolmoBot-DROID, normal timing — 36.6% (+8.5)

| Task type | Episodes | MolmoBot-DROID | MolmoAct2 (28.1%) | GR00T (20.6%) |
|---|---|---|---|---|
| Pick | 116 | **55 (47%)** | 28 (24%) | 28 |
| Pick and place (with color) | 128 | **48 (38%)** | 32 (25%) | 16 |
| Place next to | 16 | 0 | **3** | 0 |
| Open | 30 | 2 | **6** | 4 |
| Close | 30 | 12 (40%) | **21 (70%)** | 18 |
| **Total** | 320 | **117 (36.6%)** | 90 (28.1%) | 66 (20.6%) |

- MolmoBot doubled pick and pick-and-place in normal rooms (pick and place: 60% against 32%).
- MolmoBot was worse at open and close. It has no open or close training data.
- In rooms with unusual objects (Objaverse), both models stayed at 12–13%.

### Timing test: ask for the next actions while the robot moves (local, 20 pick episodes)

| Mode | Server command | Next request | Actions dropped | Solved | Robot waits | Time to success |
|---|---|---|---|---|---|---|
| Normal | `droid` | at the chunk end | 0 | **17/20** | 73% | 13.0 s |
| Full overlap | `droid_overlap` | at the chunk start | 8 | 14/20 | 64% | **8.4 s** |
| **Half overlap** | `droid_half_overlap` | 0.2 s before the end | 4 | 16/20 | 69% | 10.8 s |

Full overlap was fastest but solved fewer. Half overlap was 17% faster and nearly as good, so we submitted it.

### Submission 2: MolmoBot-DROID, half overlap — 40.6% (+4.0)

| Task type | Episodes | Half overlap | Normal | Change |
|---|---|---|---|---|
| Pick | 116 | **63 (54%)** | 55 (47%) | +8 |
| Pick and place | 128 | 47 (37%) | 48 (38%) | −1 |
| Place next to | 16 | 0 | 0 | 0 |
| Open | 30 | 2 | 2 | 0 |
| Close | 30 | **18 (60%)** | 12 (40%) | +6 |
| **Total** | 320 | **130 (40.6%)** | 117 (36.6%) | **+13** |

The median time of a success fell from 17.4 s to 15.3 s.

### Findings that led to submission 3

- **Place next to (0 of 16):** locally, 11 of 16 episodes closed the gripper on the object and then lost it in
  1–4 s (unusual objects: hose nozzle, figurine, grenade, egg). None ran out of time while it carried the object.
- **Camera side:** on the board, the left shoulder camera arrives as `image.exterior` in about half of the episodes.
  In the replay of submission 2, episodes with the left camera solved 45% (73/164) and with the right camera 37%
  (57/156). The server now picks the left camera in each episode, from the first frames.
- **Two models in one image:** MolmoAct2 for open and close, MolmoBot for the rest. Rejected: the two models need
  about 25.5 GB, and the competition GPU has 24 GB.
- **MolmoBot-Img-DROID** uses 1 frame per camera instead of 2, so it is faster:

| Model (half overlap, local, 20 pick episodes) | Solved | Time per call | Robot waits | Time to success |
|---|---|---|---|---|
| MolmoBot-DROID | 16/20 | 1.33 s | 69% | 10.8 s |
| **MolmoBot-Img-DROID** | **18/20** | **1.02 s** | **63%** | **9.5 s** |

### Submission 3: MolmoBot-Img-DROID, half overlap, left camera — 47.2% (+6.6)

| Set | Episodes | Img v1 | MolmoBot half | Change |
|---|---|---|---|---|
| Pick, normal rooms | 59 | 56 | 50 | +6 |
| Pick, hard | 57 | 14 | 13 | +1 |
| Pick and place, normal rooms | 54 | 37 | 26 | +11 |
| Pick and place, hard | 58 | 19 | 13 | +6 |
| Pick and place, color | 16 | 9 | 8 | +1 |
| Place next to | 16 | 0 | 0 | 0 |
| Open | 30 | 4 | 2 | +2 |
| Close | 30 | 12 | 18 | −6 |
| **Total** | 320 | **151** | 130 | **+21** |

The full report of 5 November: [reports/2026-11-05-molmobot-report.md](reports/2026-11-05-molmobot-report.md).

---

## 2 November: MolmoAct2 again, and the search for a better model (no gain)

### Five more MolmoAct2 runs

We submitted the same MolmoAct2 image 5 more times, to see if one run scores above 30%.

| Run | Solved | Score |
|---|---|---|
| 31 Oct (first) | 90 | 28.1% |
| 2 Nov, rerun | 89 | 27.8% |
| 2 Nov, try 1 | 85 | 26.6% |
| 2 Nov, try 2 | 83 | 25.9% |
| 2 Nov, try 3 | 82 | 25.6% |
| 2 Nov, try 4 | 85 | 26.6% |

- No gain: the board keeps the best run (28.1%). The mean of our 6 runs is 27.1%. One run varies by about ±2 points
  by chance.
- Our image scored below the official MolmoAct2 baseline (30.6%).
- Our robot moves for about 1 s and then waits a median 0.92 s for the next actions, so it waits about 50% of each
  episode. The top teams' robots almost never stop.

### Top-team analysis

| Set | 2nd place (Chans) | Our MolmoAct2 |
|---|---|---|
| Pick, normal rooms | 86% | 39% |
| Pick, hard | 33% | 9% |
| Pick and place, normal rooms | 83% | 33% |
| Pick and place, hard | 52% | 21% |
| Open | 60% | 13–27% |

- The top teams grasp in about 4 s and move straight to the target. Our robot hovers over the object, takes the
  wrong object, or holds the object over the bowl and does not release it.
- We found MolmoBot (Ai2, paper arXiv 2603.16861): models trained on about 1.5 million Franka episodes from the
  same simulator. Its paper reports 64.1% in simulation for MolmoBot-DROID and 10.0% for π0.5. This led to the change
  on 5 November.

---

## 1 November: GR00T N1.7 fine-tuned on our own demos (28.1% → 20.6%, worse)

### Data and training

| Step | Result |
|---|---|
| Demos made with the MolmoSpaces data generator (local PC, 2 nights) | 1,577 good demos: pick 715, pick and place 654, open 119, close 70, next to 19 |
| Training (GR00T N1.7 DROID, one H100, 10,000 steps, 3 h 33 min) | Loss 0.108 → 0.0033 |
| 20 pick episodes, local | Fine-tune 12–13/20, untrained GR00T 6/20, MolmoAct2 8/20 |

### Board result: 20.6%

| Task type | Episodes | GR00T fine-tune | MolmoAct2 (28.1%) |
|---|---|---|---|
| Pick | 116 | 28 | 28 |
| Pick and place (with next to) | 144 | 16 | 35 |
| Open | 30 | 4 | 6 |
| Close | 30 | 18 | 21 |
| **Total** | 320 | **66 (20.6%)** | 90 (28.1%) |

- The practice set had only pick episodes, so it did not show the drop in pick and place.
- The fine-tune also scored below the untrained GR00T baseline on the board (25.0%).
- An offline test on 100 MolmoBot demos showed why: the fine-tune learned to hold the object and not release it.
  It released after the grasp in 60% of the cases where the expert did, against 79% for the untrained model (pick
  and place: 56% against 74%). GR00T also kept its own data statistics instead of ours.

---

## 31 October: first submissions (π0.5 19.4%, MolmoAct2 28.1%)

| Submission | Model | Result |
|---|---|---|
| `1dd6e85f68e0c3ab` | π0.5-DROID (Positronic baseline image, built on the local PC) | 62/320 = 19.4% |
| `3208ed8ba648246a` | MolmoAct2-DROID, first image | Error: the image did not see the GPU (it did not set the NVIDIA variables) |
| `2d30ed2cf955a93` | MolmoAct2-DROID with the NVIDIA variables (patch `0003`) | **90/320 = 28.1%**, rank 10 of 15 |

The official baselines on the board were π0.5 17.5% and MolmoAct2 30.6%. 1st place was 59.1%.

### MolmoAct2 failure analysis (320 episodes)

| Task type | Success |
|---|---|
| Close | 70% |
| Pick | 24% |
| Pick and place | 24% |
| Open | 20% |

- Every failure ran to the time limit.
- Pick failures: 36% never closed the gripper, 36% closed and let go, 24% ended while holding something, 4% closed
  on nothing.
- Rooms with unusual objects (Objaverse) scored 8–15%, normal rooms 32%. The hard sets scored 9–21%.
- A shorter action horizon (0.5 s) in practice runs scored 5/20 against 8/20 with the default, so we kept the
  default.
- To do better we needed training data, so we started the data generation for 1 November.

**v9.1 (1 December, 15:47 UTC, `1634a60cdb3c9f0a`): total 0.508.** One change from v9: MolmoSpaces "open the X." goes
to π0.5 (v3 opened 2 of 24 over six runs; stock π0.5 2 of 4). On the board π0.5 opened **0 of 4**, so the change gave
nothing this time (π0.5 is now 2 of 8 on these tasks, v3 2 of 24). The rest of the drop is variance: routing is the same as v9
everywhere else, yet MolmoSpaces lab fell 32 → 27 and RoboLab lab 28 → 22, while RoboLab standard rose 0.468 → 0.532.
Per part, 4–10 tasks flip each way between two runs of the same setup. The board keeps v8's 0.552 (rank 9 of 60 on
1 December, 17:03 UTC); v9.1 is now the last scored image (the finale image).

**Analysis of v9 (1 December; `competition_runs/stage2_1127_1201/analysis_v9/`):** our π0.5 matched or beat the
organisers' stock π0.5 on every part (RoboLab standard 17 vs 16, lab 28 vs 23, MolmoSpaces lab 24 vs 21 of 40).
Expected totals from per-task success rates of all our runs: v8 0.527, v9 0.546, v9.1 0.554; v8's 0.552 was a lucky draw.
No public model replaces v3 on MolmoSpaces standard (v3 about 34/50; MolmoAct2 8, GR00T 7, π0.5 5, Galaxea 2). Three
models (v3 + FLUX + π0.5) would need about 70 GB unpacked (limit 55) and 29.7 GB GPU (limit 24). Open question: in
RoboLab standard `image.exterior` is the left shoulder camera in 48 of 49 tasks (π0.5 31%), in RoboLab lab the right
one in 47 of 55 (π0.5 about 50%).

**Camera test, 1 December evening (cloud, one L40S, $2.95; `cloud_job/cloud_cam*`, `router_camtest/`):** does π0.5 do
better on RoboLab standard with the right shoulder camera? Router v9.1 with a codec in front of π0.5's that swaps
`image.exterior` (RoboLab's over-shoulder left camera, as on the board) and `image.exterior_2` (the right one), on a
network with no route out. Planned: 19 tasks × 2 trials per camera. The simulation ran at about 1/11 of real time (three
Isaac Sims and two models on one GPU, 45 of 46 GB), so the test was cut to the tasks FLUX solves and π0.5 never did, one
trial each (two of them do not load in this client: "Quaternion must be non-zero").

| Task | A: left camera (board) | B: right camera | π0.5 on the board (3 runs) |
|---|---|---|---|
| Mug upright | ✅ | ❌ | 0/3 |
| Cube left of the bowl | ✅ | ❌ | 0/3 |
| Orange or lime to the bowl | ✅ | ✅ | 0/3 |
| Red dishes in the bin | ❌ | ❌ | 0/3 |
| Cube then banana | ❌ | ❌ | 0/3 |
| Bowl stacking | ❌ | ❌ | 1/3 |
| **Total** | **3/6** | **1/6** | |

**Did not help:** the right camera is not better (if anything worse), so the camera side does not explain π0.5's weak
RoboLab standard score. Single runs are very noisy: with the board's own camera, π0.5 solved 3 tasks here that it failed
in all three board runs.

---

## Next

1. **Last image before 13 December:** v10i (0.537) or v10h (0.541) are level within the noise; v10i's lab sets point
   up. A second board run of v10i would tell more. The finalists come from a hidden re-run of the last scored
   submission, so a lucky board run is worth nothing.
2. **Top 10 needs about +7 tasks, top 5 about +11, mostly on the lab sets.** Options: a stronger lab policy
   (fine-tuning π0.5 on simulator data: uncertain, days of work), or more π0.5 run settings tested on the board.
3. **Real robot:** v10h's FLUX with no pauses has not run on the robot; 12.63 credits allow at most 3 episodes.

## Repository layout

| Path | Content |
|---|---|
| `positronic_changes/` | The MolmoBot server and its options, the image recipe and the MolmoAct2 GPU fix. `patches/` holds them as `git am` patches for Positronic commit `e6c45ba`: `0007`–`0009` close push and camera switch, `0010` open-task rules (open pull, reword, regrasp, touch grasp) and the second action expert |
| `positronic_changes/patches_v3_line/` | The line of v3 (patches `0001`–`0006`) goes on with `0007`: JPEG camera frames (image v3-jpeg) |
| `positronic_changes/molmobot_v3_jpeg_rl2/` | The MolmoBot server folder of image v3-jpeg-rl2: the still-arm rule for RoboLab wordings, training wording (`steps.py`), steps of a task, deeper grasp after a miss (`arm.py`), vote before a close |
| `risers/eval_local/` | Local test tools, episode sets (`hard28.json`, `make_hard_set.py`) |
| `risers/overnight/` | Overnight test runner, results summary, progress timer, top-team video tool |
| `risers/tests_1107/` | 7 November tests: runners, results summary (`results.md`), progress timer, freeze probe, `frozen19.json` |
| `risers/tests_1108/` | 8–14 November tests: close and open test runners, episode sets (`close15.json`, `open30.json`, `reliable34.json`), result tables (`results*.md`), the cloud test results of FLUX (`results_cloud_flux*.md`), JPEG (`results_cloud_jpeg.md`), the late-close rule (`results_cloud_peck.md`) and the rules of 14 November (`results_cloud_v3x_ms.md`) |
| `risers/tests_robolab/` | RoboLab cloud test results: v3-jpeg (`results_cloud_robolab.md`), v3-jpeg-rl (`results_cloud_rlfix.md`), the rules of 14 November (`results_cloud_v3x_rl.md`) |
| `risers/cloud_job/` | Cloud data generation, training data preparation, H100 training and expert extraction, local checkpoint and grasp test queues, and the cloud tests: each test has `create_<name>_vm.sh` (makes the VM, L40S first), `cloud_<name>.sh` (runs the test, copies the episodes home, deletes the VM at the end or at a time limit) and a folder with the VM job and the report script: `cloud_eval` (34 reliable episodes), `cloud_jpeg`, `cloud_flux` (FLUX server code in `code_flux3v3/`), `cloud_peck` (late-close rule), `cloud_robolab` and `cloud_rlfix` (RoboLab), `cloud_v3x_ms` and `cloud_v3x_rl` (rules of 14 November, board tasks and RoboLab) |
| `risers/datagen/` | MolmoSpaces data configs for open and close demos (normal and hard), runners, demo counter |
| `risers/molmobot_image/` | Image build scripts: `build.sh`, `Dockerfile.settings`, and `build_open_close.sh` with `Dockerfile.open_close` (an image with a second action expert) |
| `risers/competition_runs/` | Submit scripts, board results of every submission (`result.json`, policy logs), `board_by_set.py`, video tools, `board_videos/` (board download, top-5 comparison, wrist-video grip reader) |
| `risers/router_image/` | The router image of 19 November: `front.py` (port 8000, starts v3, switches to FLUX), `route_rule.py` (the MolmoSpaces wordings), `Dockerfile` and `Dockerfile.flat` (one flat layer, 54.3 GB), `v3_patch/policy.py` (v3 policy + task log line), the cloud build/test and auto-submit scripts |
| `risers/router_v2/` | Router v2 of 24 November (one model per container; close push for v3, FLUX without speed-up) |
| `risers/router_v4/` | Router v4 of 25 November: `front.py` (both models loaded, model per session, session ID swap), `route_rule.py`, `flux_server.py`, `code/backend_fit.py` (FLUX memory cap on a shared GPU), `test/` (fake models) |
| `risers/router_v5/` | Router v5, the final entry of 26 November: v4 + FLUX's ready message (client timing) for every session. Test: `cd positronic; python ../router_v5/test/run_test.py` |
| `risers/tools/` | Image tools without a rebuild: `oci_swap_flux_variant.py` (bf16 → 8-bit FLUX weights in the image layer), `oci_add_layer.py` (add a code layer), `save_image_oci.py` |
| `risers/cloud_job/` (v2, v4, v5) | Offline two-VM tests: `create_pair*.sh` (policy VM, H100, internet blocked except the private network; sim VM, L40S), `cloud_v4.sh` / `cloud_v5.sh` and `cloud_v4/`, `cloud_v5/` (`vm_mix.sh`: RoboLab and MolmoSpaces mixed into one container, the server and GPU logs) |
| `risers/competition_runs/stage2_1124_1126/` | Board results of 24–26 November (`result.json` per part), the v5 policy log excerpts, the board of 26 November, `categorise_tasks.py` (task types; writes `tables.md`, the task tables of this README) |
| `risers/router_v6/` | Router v6 (29 November): v5 + frame-size rule (MolmoSpaces frames below 640×360 → v3) |
| `risers/router_v7/` | Router v7 (30 November): the rig descriptor decides (`find_descriptor`, `rig_choice`) |
| `risers/router_v8/` | Router v8, best score (30 November): descriptor + skill rule (`route_rule.v3_skill`, `v3_steps.py`). Test: `cd positronic; python ../router_v8/test/run_test.py` |
| `risers/router_v9/` | Router v9 (1 December): v3 + π0.5 DROID; `pi05_server.py` (drops 3 lead actions, openpi on port 8003), `sys/` (`libnss-myhostname`, `nsswitch.conf`), `test/` |
| `risers/tools/oci_compose_v9.py`, `oci_unpacked_size.py` | Build v9 from router v8 and `positro/pi05-droid` layers with no Docker; count the unpacked size as the platform does |
| `risers/cloud_job/` (v6, v9) | `create_v6_vm.sh`, `create_pair6.sh`, `cloud_v6.sh`, `cloud_v6/vm_mix.sh` (v6 test: lab wording and RoboLab); `cloud_v9.sh`, `cloud_v9/vm_v9.sh` (one L40S, image with no route out, 6 episodes) and its logs |
| `risers/competition_runs/stage2_1127_1201/` | Board results of v5 (29 Nov), v6, v7, v8 (`result.json` per part, status), submit scripts, `cmp5.py` (task-type tables), `v8_replays/` (task text and outcome per episode) |
| `risers/router_v10/` | Router v10i, the finale entry (5 December): `front.py` (v10h: three backends; no rig → frame size and wording; 640×360 at the home pose (`ROUTER_HOME_J4`, −2.1) → FLUX, other 640×360 → π0.5; the real robot (`ROUTER_MOVING_DQ`) → FLUX answered from its last plan, `ROUTER_PREFETCH=0` gives v10g), `pi05_server.py` (v10i: `PI05_KEEP`, `PI05_SPEED`, `PI05_SLOW_RAD`), `front_v10c.py` … `front_v10g.py` and `pi05_server_v10h.py` (the earlier versions), `v10h_test/` (stand-in models and client, wire and route checks), `risers/` (int8 loaders for v3 and π0.5, `v3_q8_server.py`), `risers_flux_te_q8.py` and `backend_fit.py` (FLUX int8 text encoder), `openpi_scripts/serve_policy.py`, `compose_v10.py` (builds the image from v9.2 and v8 layers with no Docker) |
| `risers/cloud_job/cloud_v10h*`, `cloud_pi05var*` | v10h cloud check (real-robot replay client `robot_client.py`, offline image) and the π0.5 settings test on RoboLab |
| `risers/analysis/gap_1205/` | `gap.py`: tasks solved per set and task type, our runs against the top teams |
| `risers/competition_runs/stage2_1205/` | Submit scripts and board results (`result.json` per part) of v10h and v10i |
| `risers/int8/` | int8 converters and checks: `v3_q8/` (v3 language-model linears, bf16 comparison), `pi05_q8/` (π0.5 Gemma weights in JAX), `flux_te_q8/` (FLUX text encoder) |
| `risers/cloud_job/cloud_v10.sh`, `cloud_v10/` | v10 cloud test on one H100 with no route out: 11 MolmoSpaces sessions in 3 streams, GPU per process; the log of the passing run |
| `risers/analysis/v10_signal/` | Start-pose analysis of 4 December: `features.py` (per downloaded episode: start joints, gripper, timing, camera frames), `compare.py`, `test_v10f.py`, `features.jsonl` |
| `risers/competition_runs/stage2_1203_1204/` | Board results of v10c, v10d, v10e and v10f (`<image>.<part>.json`) and their submit scripts |
| `risers/router_v10l/` | Router v10l (6 December): `pi05_server.py` (π0.5 server with the planner hook; `PLANNER_PERIOD_S`, off flag `/tmp/risers_planner_off`), `planner_server.py` (Qwen3.5-4B planner on a Unix socket), `insync_prompts.py`, `planner_check.py`, `hook_check.py`, `oci_build_v10l.py` (builds the image from v10k layers with no Docker) |
| `reports/2026-12-09-competitor-analysis/` | Competitor study of 9 December: report (`README.md`, PDF), figures and frame sheets, scripts (`scripts/`: download, video measure, calibration, analysis, figures, report builder) and result files (`results/`: team stats, head to head per team, task list, per-episode measures) |
| `risers/nebius_train/` | GR00T training scripts (1 November) |
| `reports/` | Test reports, the report of 10 November (`2026-11-10-changes-since-v3.pdf`, pictures in `images_1110/`), and the charts and pictures of this README for 10–14 November (`images_1116/`, made by `scripts_1116/`) |

To use the code: clone Positronic, check out commit `e6c45ba`, apply the patches with
`git am positronic_changes/patches/*.patch`, and put the `risers/` folders beside the `positronic` folder.

To run the settings of image v3 on a local PC, start in the folder that holds `positronic/` and `eval_local/`:

```bash
SERVER_COMMAND=droid_half_overlap CHECKPOINT_DIR=~/molmobot_src/MolmoBot-Img-DROID \
SERVER_ARGS="--model.camera=left --pipeline.horizon_sec=0.7667 --model.num_flow_steps=3 --model.still_calls=3" \
  bash eval_local/run_local_eval_molmobot.sh my_run eval_local/hard28.json
```

The server flags of image v5-touch are the v3 flags plus:

```text
--model.close_push_after=6 --model.camera_fallback=True --model.open_pull=True --model.open_touch=True
--model.open_close_expert=/opt/molmobot/action_expert_open_close.pt
```

Image v3-jpeg-rl2 is image v3-jpeg with the folder `positronic_changes/molmobot_v3_jpeg_rl2/` in place of
`/positronic/positronic/vendors/molmobot/` (built with `risers/molmobot_image/Dockerfile.settings`), and these flags:

```text
--model.camera=left --pipeline.horizon_sec=0.7667 --model.num_flow_steps=3 --model.still_calls=3
--model.reword_tasks=True --model.split_tasks=True --model.miss_deeper_m=0.02
```

To test an image as the platform runs it (its own entrypoint and flags, on the local GPU):

```bash
bash tests_1108/run_image.sh <run name> tests_1108/open30.json docker.io/denistonantony/molmobot-img-droid:v5-touch
```
