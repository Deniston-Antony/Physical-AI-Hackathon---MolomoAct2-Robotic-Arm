# Every team above us, task by task

*What happened to our v10l entry, and how the 21 teams ranked above it move, pause, plan, win and fail — measured from 16,380 replay videos*

The Risers · 9 December 2026 · the same content as the PDF [`Competitor_Analysis_2026-12-09.pdf`](Competitor_Analysis_2026-12-09.pdf).


## 1. Results at a glance

Our last submission, **router v10l** (6 December: v3 + π0.5 + a Qwen3.5-4B "InSync" planner that rewrites π0.5's instruction every 10 s), scored **0.451** and is **22nd** on the stage-2 board of 9 December. The board now ranks each team's *last* scored submission, so this is our entry for the finalist re-run unless we submit again before **13 December 23:59 UTC**. This report explains the drop, then studies the 21 teams above us from their replay videos: every episode of every test set (210 per team), three cameras each.

**How to read this report.** Section 2 is our own drop. Section 3 is how the videos were measured (and how far each measure can be trusted). Section 4 asks ten questions of all 21 teams at once. Section 5 has one part per team: their numbers against ours, task by task, a frame sheet of one task they win and one they lose, and what the video shows. Section 6 is the plan. **Colours**: blue = the other team (or "teams above us"), orange = The Risers, aqua = our earlier run v10e, grey = baselines and neutral parts.

| Question | Answer (details in the section named) |
|---|---|
| What happened to v10l? | All four test sets fell against v10h (0.541): MS standard 0.64 → 0.58, MS lab 0.491 → 0.418, RL standard 0.617 → 0.453, RL lab 0.418 → 0.364 (section 2). |
| Why? | The robot waited 2–4 times longer for each next action in all four sets (share of the episode spent waiting: 0.15–0.18 for v10e → 0.31–0.54 for v10l). The planner, a 4B model on the same quarter-of-a-GPU slice, takes compute from π0.5 and v3. FLUX was also taken off RoboLab standard (section 2). |
| What do we do first? | Make **v10h** (0.541, 5 Dec) the final entry again before 13 Dec 23:59 UTC: today it would rank about 11th (10th is 0.547). v8 (0.552) cannot be resubmitted as it is, because it routes on the rig descriptor that the board stopped sending on 2 Dec. Not submitted yet: it is the team's decision (4 submissions per day). |
| Where do the teams above us win? | In every set, most in the two lab sets and RoboLab standard. The top 5 solve on average 36.8 vs our 23 (MS lab), 30.8 vs 20 (RL lab), 24.4 vs 13 (RL standard) and 35.2 vs 29 (MS standard). 22 tasks we fail are solved by 15 or more of the 21 teams (section 4.4). |
| How do they move differently? | In MolmoSpaces the top 5 keep the arm moving 90% of their working time with 1.7 pauses (≥ 0.5 s) per minute; we move 74% with 11.2 (stock π0.5 alone: 88% and 1.7). A success takes them 25% of the time limit, us 35%. Start-up is not the difference: every team moves within 2 s. |
| How do they fail? | Nobody gives up: 85% of the 21 teams' failures keep moving to the time limit (wrong grasp, object knocked over, wrong order). 44 of our 125 failures are stop-and-go (MS lab: 24 of 32), and v10l often lifts the arm away from the object and hovers there. |

> **Things we learned**
>
> - **The planner cost us about 0.08** (v10e 0.530 → v10l 0.451). With the same two models, v10l solved 16 fewer episodes than v10e (101 → 85). On the board each planner decision took a median 6.1 s (4.4 s in our test), decisions queued behind each other, and the robot's waiting time rose from 15–18% to 31–54% of every episode.
> - **v10h would be about 11th today** (0.541; 10th is 0.547). That is within run-to-run noise of the cut, so resubmitting it is necessary but not enough to be safe in the hidden re-run.
> - **The teams above us are not faster to start; they are faster to finish.** They keep the arm moving (90% vs 74%), finish a success in a quarter of the limit, and solve the common tasks reliably: 8 tasks that 18 or more of the 21 teams solve, we fail.
> - **The skill gap is in the lab sets and multi-object RoboLab tasks**: take-outs (both labs), lab pick-and-place and slides, RoboLab "several objects" and "then/or". Stock π0.5 scores what we score on the labs, so routing cannot close this; a stronger lab policy can.
> - **The teams above us fail in the same ways we do, only less often**: objects knocked over, re-grasping without letting go, sitting on thin objects (pens, spoons), two-step tasks in the wrong order.
> - **Our own strengths are real**: we solve 6 tasks that at most 5 other teams solve (e.g. "put the Lego in the open drawer and then close the drawer": 1 other team).


## 2. What happened to v10l

v10l kept the routing of v10e (v3 for MolmoSpaces standard, π0.5 for everything else) and added one thing: a 4-billion-parameter planner in the same container that looks at the cameras every 10 s and gives π0.5 a shorter sub-task instruction. In MolmoSpaces-worded tasks the planner is switched off. FLUX, which v10h used for RoboLab standard, was taken out to make room.

| Run | MS std | MS lab | RL std | RL lab | Total | What it is |
|---|---|---|---|---|---|---|
| v8 (30 Nov) | 0.680 | 0.345 | 0.618 | 0.582 | **0.552** | rig descriptor routing (no longer possible) |
| v10e (4 Dec) | 0.640 | 0.527 | 0.518 | 0.436 | **0.530** | v3 + π0.5, no planner |
| v10h (5 Dec) | 0.640 | 0.491 | 0.617 | 0.418 | **0.541** | v10e + FLUX on RL standard |
| v10l (6 Dec) | 0.580 | 0.418 | 0.453 | 0.364 | **0.451** | v10e + planner (FLUX out) |

The fair comparison is **v10e**: the same two models on the same sets, without the planner. The platform records, for every episode, how long the robot stood waiting for the next actions (`hold_sum_ms` in the downloaded episode data). That wait went up 2–4 times in **every** set — also in MolmoSpaces standard, where v3 answers and the planner never runs:

| Set | v10e wait / episode | v10e share | v10l wait / episode | v10l share | longest wait (median) v10e → v10l | solved v10e → v10l |
|---|---|---|---|---|---|---|
| MS standard | 3.6 s | 0.18 | 8.9 s | **0.37** | 289 → 949 ms | 32 → 29 |
| MS lab | 24.3 s | 0.18 | 89.9 s | **0.54** | 619 → 2137 ms | 29 → 23 |
| RL standard | 13.0 s | 0.17 | 34.7 s | **0.43** | 567 → 1267 ms | 16 → 13 |
| RL lab | 18.3 s | 0.15 | 42.3 s | **0.31** | 433 → 1100 ms | 24 → 20 |

![Figure 1. Share of each episode the robot stood waiting for actions, and the lon](figures/holds.png)

*Figure 1. Share of each episode the robot stood waiting for actions, and the longest single wait (median over episodes), our run v10e (no planner) against v10l (planner). Source: platform episode data (hold_sum_ms), 210 episodes per run.*

Why would a planner that is switched off for MolmoSpaces standard slow MolmoSpaces standard down? Because the board runs the MolmoSpaces and RoboLab sessions **at the same time** against our one container on one GPU slice. While v3 drives a MolmoSpaces standard episode, π0.5 and the planner are serving RoboLab and MolmoSpaces lab episodes in parallel. Each planner decision is a 4-billion-parameter model reading two camera images and writing text: several seconds of GPU work on a whole L40S (4.4 s measured), more on a quarter of an RTX PRO 6000. During that time the GPU is busy, the next action chunk of π0.5 or v3 is late, and the robot stands still. The wait grew most in MolmoSpaces lab (0.18 → 0.54 of the episode), where the planner is on and the tasks are long. In total v10l solved 16 fewer episodes than v10e (101 → 85 of 210).

The policy log of the board run confirms it. Both simulators really share one container: the MolmoSpaces lab log also has RoboLab tasks in it. The planner made 1,465 decisions for 136 tasks; one decision took a median 6.1 s (10–90%: 5.2–8.6 s, longest 14.6 s) against 4.4 s on the L40S. The planner answers one session at a time, so with up to 12 sessions running, each episode got a new instruction only every 60–80 s of wall time — far from the intended 10 s. Some instructions were wrong for the moment: for "Put the banana in the basket" the second instruction was "drop the banana into the basket" while the banana was still on the table; in 12 tasks it said "task complete" or "move away from the table". In the video (figure 4.9 and the frame sheet of team 2) our arm then goes to the basket and hovers there.

| Set | tasks solved by v10e only | tasks solved by v10l only | net |
|---|---|---|---|
| MS standard | 6 | 4 | -2 |
| MS lab | 11 | 5 | -6 |
| RL standard | 7 | 4 | -3 |
| RL lab | 8 | 4 | -4 |

Task by task against v10e (same models, same task lists): v10l lost more tasks than it won in every set. Run-to-run noise alone flips 4–10 tasks per set, but it does not push all four sets the same way. Five of the MolmoSpaces lab and RoboLab lab tasks shown in section 5 (bottle on the tray, lid off the pan, pan to the left, pen to the right, pen to the left) were solved by v10e and lost by v10l.

> **Why our cloud test did not show it**
>
> Our 4×10 cloud test ran on a whole NVIDIA L40S. The board gives each submission a **1g.24gb MIG slice** of an RTX PRO 6000: the same 24 GB of memory, but only about a quarter of the compute, and both simulators at once. On a whole GPU the planner ran beside π0.5 without slowing it. Lesson: test any change that adds GPU work under the board's compute, not just its memory — for example by limiting the test GPU with CUDA MPS (CUDA_MPS_ACTIVE_THREAD_PERCENTAGE=25) or renting a MIG slice — and run two sessions at once, as the board does.
>

A second, smaller cause: v10l took FLUX out of RoboLab standard. With FLUX that set scored 0.558–0.617 (v10f, v10h); with π0.5 it scored 0.518 (v10e) and now 0.453. So even without the slowdown, v10l gave up about 0.05 of total score on RoboLab standard alone.


## 3. Data and method


### 3.1 What was downloaded

| Item | Value |
|---|---|
| Board | competition.sim_stage_2_v5, final entries (last scored submission), fetched 9 Dec 2026 |
| Rows studied | 22 teams (ranks 1–22, we are 22) + 4 baselines |
| Test sets | MolmoSpaces standard (50 episodes), MolmoSpaces lab (55), RoboLab standard (50), RoboLab lab (55) — 210 per row |
| Episodes | 5,460 |
| Videos | 16,380 mp4 (3 cameras: exterior, exterior_2, wrist), 15 fps, 640×360, 6.1 GB, 0 failed |
| Where | SSD: Physical AI Hackathon - trained_models/competition_videos_1209/<rank_tag_team>/<set>/ |
| Per episode | task text, outcome (Success, Fail, Ran out of time), duration |

![Figure 2. From the board to the report. The blue box is the core step: turning e](figures/flow.png)

*Figure 2. From the board to the report. The blue box is the core step: turning each video into a few numbers about how the arm moves.*


### 3.2 The same task across teams

All teams get the same tasks in each set, but in a different order. Most task texts are unique, so the text identifies the task. Where a text appears more than once in a set (MolmoSpaces standard has 45 different texts in 50 episodes, RoboLab standard 49 in 50), the repeats are matched to ours by the first frame of the exterior camera: each repeat goes to the one of our repeats whose 32×18 grey thumbnail is closest (mean absolute pixel difference), with the best overall assignment.


### 3.3 Measuring motion from the video

The replays have no joint data for other teams, only video. The wrist camera moves with the hand, so when the arm moves, the whole wrist image changes. For each pair of frames we take the mean absolute difference of the two greyscale images, shrunk to 160×90 pixels:

| Symbol | Meaning |
|---|---|
| g_t(x, y) | grey value (0–255) of pixel (x, y) of the wrist frame t, 160×90 |
| e[t] | motion energy between frames t−1 and t (15 per second) |
| θ_sim | threshold: 0.22 for MolmoSpaces, 0.50 for RoboLab (from the calibration) |

**Calibration.** For our own v10l run we have the true joint speeds (platform download), frame for frame. "Moving" in truth = some joint faster than 0.02 rad/s. The threshold θ is the one that best separates moving from still frames:

| Check | MolmoSpaces | RoboLab |
|---|---|---|
| frames compared | 154,895 | 172,658 |
| balanced accuracy (moving vs still) | 0.89 | 0.78 |
| share of time still: correlation video vs truth, per episode | 0.94 | 0.17 |
| video pause time vs the platform's wait time, correlation | 0.96 | 0.65 |
| true share of time the arm moves | 0.59 | 0.85 |

> **How far the measure can be trusted**
>
> In **MolmoSpaces** the video measure is good: it finds 89% of moving/still frames, and its pause time follows the true wait time almost exactly (0.96). In **RoboLab** it is weak: the arm there almost never stops completely (true median joint speed 0.12 rad/s), so a "pause" in RoboLab video means "nearly stopped or creeping", not a full stop. All movement comparisons below are therefore made on the MolmoSpaces sets; RoboLab numbers are shown but should be read as rough.
>


### 3.4 The measures

| Measure | Definition | What it tells |
|---|---|---|
| first motion | time of the first run of ≥ 3 moving frames | start-up and first planning time |
| active time | first to last moving frame | how long the policy really works |
| move share | moving frames / active frames | how much of its working time the arm moves |
| pause | a still run of ≥ 0.5 s inside the active time | visible stops (waiting, re-planning) |
| pauses per minute | pauses / active minutes | how stop-and-go the motion is |
| longest pause | longest pause of the episode | worst single stop |
| stall | a still run of ≤ 0.4 s (≤ 6 frames) | the short stop between action chunks |
| rhythm | period of the strongest autocorrelation peak of e[t], 0.33–3 s (strength ≥ 0.2) | a regular stop-go beat = the action-chunk cycle |
| time used | episode duration / the task's time limit, successes only | how fast it finishes |
| end idle | still time after the last motion | gave up / froze before the limit |


### 3.5 Failure modes

Every failure runs to the time limit (successes end early, at a median 19–41% of the limit), so the failure label alone does not say what happened. Each failed episode gets one mode from its motion:

| Mode | Rule (checked in this order) | Typical cause |
|---|---|---|
| never moved | no run of ≥ 3 moving frames | model never started (crash, wrong input, blocked) |
| froze / gave up | still for ≥ 30% of the episode at the end | stuck after a miss, or decided it was done |
| stop-and-go | pauses ≥ 30% of the active time | slow inference, waiting, hesitating |
| kept trying | anything else | moving to the end: wrong object, missed grasps, slow progress |


## 4. Ten questions, answered for all 21 teams

Each question is answered with a number for every team, then with what the videos show. "Top 5" means ranks 1–5; medians are over teams.


### 4.1 Q1. Who solves what, and where is our gap?

![Figure 4.1. The board of final entries (9 Dec 2026). The dashed line is 10th pla](figures/board.png)

*Figure 4.1. The board of final entries (9 Dec 2026). The dashed line is 10th place (0.547), the finalist cut if the hidden re-run ranks like the board.*

![Figure 4.2. Episodes solved per test set for every team above us, us and the fou](figures/heatmap.png)

*Figure 4.2. Episodes solved per test set for every team above us, us and the four baselines (from the replays: full successes).*

Every one of the 21 teams above us beats our MolmoSpaces lab (23/55) except RoboPerst (18), Joki (19) and Sleem (23, equal), and every one beats our RoboLab standard (13/50, the lowest of the 22). Our MolmoSpaces standard (29/50, v3) is mid-table. The top 5 are strong almost everywhere; teams 6–21 usually have one weak set. jlamperez (10th) has the board's best RL lab and third-best MS lab but only 12/50 in MS standard — one lab-strong model everywhere.


### 4.2 Q2. Which test sets decide the ranking?

Rank correlation between each set's successes and the total, over the 22 ranked teams: MS standard +0.54, MS lab +0.79, RL standard +0.49, RL lab +0.61. One lab episode is worth 1/105 of a simulator score, i.e. about 0.0048 of the total; the 10th place (0.547) is 0.096 above us, about 20 more successes.

| Set | Top 5 (mean solved) | The Risers v10l | Gap | Time limits (s) |
|---|---|---|---|---|
| MS standard | 35.2 | 29 | 6.2 | 20–45 (median 30) |
| MS lab | 36.8 | 23 | 13.8 | 120–240 (median 240) |
| RL standard | 24.4 | 13 | 11.4 | 20–240 (median 60) |
| RL lab | 30.8 | 20 | 10.8 | 60–240 (median 170) |


### 4.3 Q3. Which task types make the difference?

![Figure 4.3. Share solved by task type, ranks 1–5, ranks 6–21 and us. Per set, th](figures/types.png)

*Figure 4.3. Share solved by task type, ranks 1–5, ranks 6–21 and us. Per set, the type with the biggest gap to the top 5 is on top.*

- **Take-outs** ("remove / take X out of Y") are the largest gap in both lab sets: the top 5 solve 11.4 of 15 in MS lab (we 6) and 11.0 of 16 in RL lab (we 7).
- **Lab pick-and-place**: 10.8 of 17 (MS lab, we 7) and 10.6 of 15 (RL lab, we 7).
- **Slides** ("move X to the left/right"): 9.4 of 10 in MS lab (we 7); in RoboLab lab our arm sits on thin objects (pens, spoons) without moving them.
- **RoboLab standard**: "several objects" (7.2 of 20, we 4), "then / or" (3.8 of 5, we 1) and stacks (3.8 of 7, we 2) — multi-step tasks with 60–240 s limits where speed decides.
- **Not a gap**: MolmoSpaces open/close and long descriptions (we match the top 5), RoboLab lab two-step tasks (we solve 2 of 3, the top 5 average 1.0).


### 4.4 Q4. Are the tasks we lose hard ones?

![Figure 4.4. Tasks grouped by how many of the 21 teams solve them; orange = we so](figures/difficulty.png)

*Figure 4.4. Tasks grouped by how many of the 21 teams solve them; orange = we solved it, grey = we failed. The number above a bar counts our failures in that group.*

No: 22 tasks we fail are solved by 15 or more of the 21 teams, 8 by 18 or more, and "Take the pen out of the bowl and put it on the table" (RL lab) by all 21. Winning back only these 22 would add about 0.1 and put us in the top 10. The 8 most common ones:

| Set | Task | Solved by (of 21) |
|---|---|---|
| RL lab | Take the pen out of the bowl and put it on the table | 21 |
| RL lab | Put the cube in the bowl | 20 |
| MS std | pick up the candle and place it on the gray bowl. | 19 |
| MS lab | Put the bottle on the tray | 19 |
| RL std | put the bowl in the grey bin | 19 |
| MS std | pick up the smooth light blue dolphin. | 18 |
| RL std | Stack the yellow block on the red block | 18 |
| RL lab | Remove the lemon from the bowl and put it on the table | 18 |


### 4.5 Q5. How fast does a winner finish?

| Measure (median over teams) | Top 5 | All 21 above us | The Risers |
|---|---|---|---|
| MolmoSpaces: time to a success | 20 s | 23 s | 30 s |
| MolmoSpaces: share of the time limit used | 25% | 29% | 35% |
| RoboLab: time to a success | 23 s | 26 s | 34 s |
| RoboLab: share of the time limit used | 27% | 32% | 41% |

Winners finish a success in about a quarter of the time limit; we use over a third in MolmoSpaces and 41% in RoboLab. That matters most where limits are short: MolmoSpaces standard (20–45 s) and RoboLab standard (most 60 s; some 20–40 s). Several frame sheets in section 5 show our arm carrying the object toward the goal when the limit hits (candle onto the bowl, lemon out of the bowl, mug to the centre). Running out of time in RoboLab lab: us 21 of 55, the top 5 on average 12.8.


### 4.6 Q6. Planning time: how long until the arm moves, and how long are the waits?

**Start-up** is short for everyone: the first arm motion comes after a median 0.3 s for the top 5 and 0.7 s for us (MolmoSpaces), under 2 s for every team. (Some videos start with the arm settling, so this is an upper bound on the policy's first decision.)

**Waits during the episode** are where we lose. Our longest pause per episode is 1.2 s (median, MolmoSpaces) against 0.5 s for the top 5; the platform measured our robot waiting 31–54% of each episode in v10l (section 2). The rhythm measure finds a regular stop-go beat of 0.5–1.1 s in the top 5 (one action chunk), 1.2 s for us.

**The planner's own time**: a median 6.1 s per decision on the board, one session at a time, so each episode's instruction was renewed only every 60–80 s. A planner that slow can only help with tasks that take minutes, and it slows everything else down.


### 4.7 Q7. Smooth or stop-and-go?

![Figure 4.5. Each team's MolmoSpaces success against four movement measures (one ](figures/measures.png)

*Figure 4.5. Each team's MolmoSpaces success against four movement measures (one dot per team). Rank correlations are over the 22 ranked teams.*

All of the top 5 are smooth (90–95% of the active time moving, at most 2 pauses per minute). But smoothness alone does not make a team good: NovaFox, t and busy beavers are as smooth and rank 16–21, while Mario Gemoll (8th) and Sim XR (13th) are as stop-and-go as we are. Smooth motion is necessary for the short time limits, not sufficient: the right grasp matters more.

| # | Team | solved | first motion (s) | move share | pauses / min | longest pause (s) | stall (ms) | rhythm (s) | time used |
|---|---|---|---|---|---|---|---|---|---|
| 1 | syouya_tobita | 82/105 | 0.4 | 0.90 | 2.0 | 0.5 | 133 | 0.53 | 0.21 |
| 2 | Lev Kozlov | 76/105 | 0.3 | 0.90 | 1.7 | 0.7 | 133 | 0.73 | 0.25 |
| 3 | ratec | 65/105 | 0.4 | 0.90 | 2.0 | 0.8 | 100 | 0.73 | 0.31 |
| 4 | Chans | 69/105 | 0.3 | 0.91 | 1.2 | 0.5 | 133 | 1.13 | 0.19 |
| 5 | Natural Intelligence | 68/105 | 0.3 | 0.95 | 0.0 | 0.0 | 133 | 0.60 | 0.25 |
| 6 | LSD | 63/105 | 0.5 | 0.78 | 8.2 | 1.1 | 133 | 1.20 | 0.45 |
| 7 | JL_W | 66/105 | 0.5 | 0.84 | 4.5 | 0.7 | 133 | 1.07 | 0.26 |
| 8 | Mario Gemoll | 68/105 | 0.9 | 0.73 | 10.3 | 1.5 | 133 | 0.93 | 0.29 |
| 9 | FRN | 57/105 | 0.3 | 0.88 | 0.6 | 0.5 | 133 | 1.40 | 0.30 |
| 10 | jlamperez | 50/105 | 1.3 | 0.78 | 9.0 | 1.9 | 133 | 1.07 | 0.22 |
| 11 | IComeForFood | 61/105 | 0.4 | 0.80 | 5.2 | 0.7 | 133 | 1.33 | 0.29 |
| 12 | Loop | 62/105 | 0.4 | 0.79 | 6.0 | 0.8 | 133 | 0.80 | 0.23 |
| 13 | Sim XR | 48/105 | 1.7 | 0.55 | 12.2 | 4.1 | 100 | 0.27 | 0.40 |
| 14 | Joki | 56/105 | 0.6 | 0.86 | 6.0 | 1.1 | 83 | 0.60 | 0.29 |
| 15 | frost444 | 59/105 | 0.7 | 0.81 | 5.7 | 0.9 | 133 | 1.60 | 0.33 |
| 16 | NovaFox | 50/105 | 0.2 | 0.95 | 0.0 | 0.0 | 67 | 1.27 | 0.29 |
| 17 | t | 46/105 | 0.3 | 0.99 | 0.0 | 0.0 | 67 | 0.27 | 0.25 |
| 18 | Metric AI Lab | 55/105 | 0.3 | 0.80 | 5.2 | 0.7 | 133 | 1.07 | 0.27 |
| 19 | RoboPerst | 49/105 | 0.5 | 0.83 | 4.2 | 0.9 | 133 | 1.13 | 0.40 |
| 20 | Sleem | 53/105 | 0.0 | 0.66 | 15.3 | 2.2 | 133 | 1.60 | 0.36 |
| 21 | busy beavers | 46/105 | 0.6 | 0.94 | 0.5 | 0.5 | 133 | 2.60 | 0.38 |
| 22 | **The Risers** | 52/105 | 0.7 | 0.74 | 11.2 | 1.2 | 133 | 1.20 | 0.35 |
| – | pi0.5 (baseline) | 34/105 | 0.0 | 0.88 | 1.7 | 0.6 | 133 | 1.33 | 0.14 |
| – | MolmoAct2 (baseline) | 35/105 | 0.0 | 0.46 | 17.4 | 3.2 | 133 | – | 0.34 |
| – | GR00T N1.7 (baseline) | 31/105 | 0.0 | 0.98 | 0.0 | 0.0 | 67 | 0.53 | 0.25 |
| – | Galaxea G0.5 (baseline) | 15/105 | 0.0 | 0.39 | 17.4 | 3.7 | 133 | 2.00 | 0.54 |

Table: MolmoSpaces movement profile of every row (both MolmoSpaces sets, 105 episodes each). "Stall" = median length of the short stops (≤ 0.4 s) between action chunks; "rhythm" = the strongest stop-go period.


### 4.8 Q8. How do they fail?

| # | Team | failures | Ran out of time | kept trying | stop-and-go | froze / gave up | never moved |
|---|---|---|---|---|---|---|---|
| 1 | syouya_tobita | 69 | 11 | 67 | 2 | 0 | 0 |
| 2 | Lev Kozlov | 75 | 17 | 73 | 2 | 0 | 0 |
| 3 | ratec | 87 | 17 | 86 | 1 | 0 | 0 |
| 4 | Chans | 91 | 18 | 86 | 5 | 0 | 0 |
| 5 | Natural Intelligence | 92 | 20 | 89 | 3 | 0 | 0 |
| 6 | LSD | 94 | 13 | 87 | 7 | 0 | 0 |
| 7 | JL_W | 95 | 24 | 90 | 5 | 0 | 0 |
| 8 | Mario Gemoll | 99 | 20 | 69 | 30 | 0 | 0 |
| 9 | FRN | 101 | 16 | 90 | 11 | 0 | 0 |
| 10 | jlamperez | 100 | 10 | 77 | 23 | 0 | 0 |
| 11 | IComeForFood | 104 | 20 | 76 | 28 | 0 | 0 |
| 12 | Loop | 106 | 23 | 81 | 25 | 0 | 0 |
| 13 | Sim XR | 106 | 14 | 53 | 53 | 0 | 0 |
| 14 | Joki | 109 | 30 | 106 | 3 | 0 | 0 |
| 15 | frost444 | 111 | 24 | 90 | 21 | 0 | 0 |
| 16 | NovaFox | 113 | 21 | 100 | 12 | 1 | 0 |
| 17 | t | 114 | 20 | 111 | 3 | 0 | 0 |
| 18 | Metric AI Lab | 115 | 22 | 99 | 16 | 0 | 0 |
| 19 | RoboPerst | 116 | 27 | 104 | 12 | 0 | 0 |
| 20 | Sleem | 120 | 33 | 63 | 57 | 0 | 0 |
| 21 | busy beavers | 120 | 28 | 117 | 3 | 0 | 0 |
| 22 | **The Risers** | 125 | 27 | 81 | 44 | 0 | 0 |
| – | pi0.5 (baseline) | 137 | 23 | 124 | 13 | 0 | 0 |
| – | MolmoAct2 (baseline) | 144 | 22 | 59 | 85 | 0 | 0 |
| – | GR00T N1.7 (baseline) | 155 | 38 | 142 | 13 | 0 | 0 |
| – | Galaxea G0.5 (baseline) | 177 | 39 | 47 | 130 | 0 | 0 |

85% of the failures of the 21 teams "keep trying": the arm moves until the limit. Only one failure of all 21 teams is a freeze. From the frame sheets, the typical ways the teams above us fail are: knocking the object over and not recovering (Natural Intelligence, RoboPerst, Lev Kozlov), grasping the container instead of the object (Mario Gemoll), placing on the rim and re-adjusting forever (Chans, Loop, JL_W), holding the object in the air without putting it down (Sim XR), sitting on a thin object (Joki), and doing a two-step task in the wrong order (jlamperez and IComeForFood both closed the drawer before putting the Lego in).


### 4.9 Q9. How do they win?

![Figure 4.6. "Take the pen out of the bowl and put it on the table" (RL lab), sol](figures/sheets/overview_1.jpg)

*Figure 4.6. "Take the pen out of the bowl and put it on the table" (RL lab), solved by all 21 teams above us. Ranks 1–3 grasp the pen within 5–10 s, lift it out and drop it: 13–37 s. We had it out of the bowl only after about 85 s; the planner then said "Retract the arm from the table" and "move away from the table", the arm hovered above the scene, and the episode was not counted as solved.*

![Figure 4.7. "pick up the candle and place it on the gray bowl." (MS standard, 40](figures/sheets/overview_2.jpg)

*Figure 4.7. "pick up the candle and place it on the gray bowl." (MS standard, 40 s limit, v3), solved by 19 of 21. The top 3 finish in 15–31 s. Our v3 does the right thing but slowly, in short stop-go bursts, and is still carrying the candle over the bowl when the limit hits.*

![Figure 4.8. "Put the bottle on the tray" (MS lab), solved by 19 of 21 (and by ou](figures/sheets/overview_3.jpg)

*Figure 4.8. "Put the bottle on the tray" (MS lab), solved by 19 of 21 (and by our v10e). The leader takes 154 s but never stops working on the bottle; ratec does it in 21 s. Our v10l misses the first grasp at 40 s, then lifts the arm high and hovers there until the limit.*

![Figure 4.9. Wrist motion over time on "Put the banana in the basket" (MS lab): t](figures/timeline_banana.png)

*Figure 4.9. Wrist motion over time on "Put the banana in the basket" (MS lab): the leader in 24 s of continuous motion; our v10l in 242 s of short spikes with still gaps between them.*

The winning pattern is the same in almost every sheet: go straight to the object (3–8 s), grasp on the first try, carry and release in one continuous motion, done in 11–40 s. When the first grasp fails (the leader on the bottle), the good policies stay at the object and try again at once.


### 4.10 Q10. What can we copy?

- **No waiting**: the next actions must be ready when the current ones run out (all top-5 teams move ≥ 90% of the time on the same quarter-GPU slice).
- **Stay at the object after a miss**: our v10l lifts away and hovers; the good policies re-grasp at once.
- **Lift-and-place for "move" tasks** (Chans) instead of pushing thin objects.
- **A lab-trained policy**: the lab sets are where the top 5 gain 14 (MS lab) and 11 (RL lab) episodes on us; stock π0.5 scores what we score there.
- **Speed on RoboLab standard**: short limits; FLUX (v10h) scored 0.56–0.62 there against π0.5's 0.45–0.52.


## 5. Team by team: each of the 21 teams against our entry

One part per team, in board order. Each has: the score gap; a figure and a table of the same tasks played by both (only them = they solve it and we fail); the movement profile in MolmoSpaces (reliable measure) and RoboLab (rough); answers to the same five questions; a frame sheet of one task they win and we lose and one they lose; and what the video shows.


### 5.1 1. syouya_tobita — 0.710

Board: total **0.710** (MolmoSpaces 0.781, RoboLab 0.638) against our 0.451 (0.495, 0.406): **+0.259**. The leader, with the best MolmoSpaces lab of the board (45/55) — beyond any public model we tested, so probably a policy trained for MolmoSpaces.

![Figure 5.1. syouya_tobita (blue) against The Risers v10l (orange): episodes solv](figures/team_01.png)

*Figure 5.1. syouya_tobita (blue) against The Risers v10l (orange): episodes solved per set, the same tasks head to head, and the median time to a success.*

| Set | They solve | We solve | Both | Only them | Only us | Neither | their time / ours (both solved) |
|---|---|---|---|---|---|---|---|
| MS standard | 37/50 | 29/50 | 26 | **11** | 3 | 10 | 0.73 |
| MS lab | 45/55 | 23/55 | 23 | **22** | 0 | 10 | 0.52 |
| RL standard | 25/50 | 13/50 | 10 | **15** | 3 | 22 | 0.48 |
| RL lab | 34/55 | 20/55 | 17 | **17** | 3 | 18 | 0.65 |

| Measure | Them, MS | Us, MS | Them, RL (rough) | Us, RL (rough) |
|---|---|---|---|---|
| first motion (s) | 0.4 | 0.7 | 0.3 | 0.5 |
| move share of active time | 0.90 | 0.74 | 0.93 | 0.75 |
| pauses ≥ 0.5 s per minute | 2.0 | 11.2 | 0.0 | 10.1 |
| longest pause (s, median) | 0.5 | 1.2 | 0.0 | 1.3 |
| short stall length (ms) | 133 | 133 | 67 | 133 |
| rhythm: chunk beat (s) | 0.53 | 1.20 | 0.53 | 1.00 |
| time used on a success | 0.21 | 0.35 | 0.26 | 0.41 |
| time to a success (s, median) | 17 | 30 | 23 | 34 |

- **Where does it beat us?** It solves 65 tasks we fail and fails 9 we solve. Biggest gains by task type: MS lab take out (14/15 vs 6/15), MS lab pick and place (13/17 vs 7/17), RL lab drawer (5/6 vs 0/6), RL lab take out (12/16 vs 7/16). We do better on: RL lab two steps (0/3 vs 2/3).
- **How does it move?** In MolmoSpaces the arm moves 90% of its active time (us 74%), with 2.0 pauses ≥ 0.5 s per minute (us 11.2). 
- **Pauses and planning time.** First motion after 0.4 s (us 0.7 s); longest pause per episode 0.5 s (us 1.2 s); short stalls of 133 ms (us 133 ms); a regular beat of 0.53 s in 37% of episodes. 
- **Success and speed.** A success uses 21% of the time limit in MolmoSpaces (us 35%) and 26% in RoboLab (us 41%). 
- **How does it fail?** 69 failures of 210: kept trying 67, stop-and-go 2 (ours: kept trying 81, stop-and-go 44). 

![Frame sheet 5.1. Rows 1–2: "Put the bottle on the tray" (MS lab) — syouya_tobita](figures/sheets/team_01.jpg)

*Frame sheet 5.1. Rows 1–2: "Put the bottle on the tray" (MS lab) — syouya_tobita success in 153 s, we fail (240 s). Rows 3–4: "Remove the bottle from the bowl and put it on the table" (RL lab) — syouya_tobita ran out of time (150 s), we success (99 s). Under each row: wrist motion over the whole episode (dark bars = moving, flat grey line = still).*

**What the video shows.** On "Put the bottle on the tray" it is not fast (154 s), but it never leaves the bottle: it grasps it by 25 s, the bottle tips over at the tray edge, and it re-grasps and pushes until the bottle lies on the tray. Our v10l reached the bottle at 40 s, closed the gripper beside it, then lifted the arm high and hovered for the remaining 160 s (v10e solved this task). Its failure, "Remove the bottle from the bowl and put it on the table" (RL lab): bowl and bottle tipped together and it nudged them for the whole 150 s; we pulled the bottle out and set it down in 99 s.

> **What we take from this team**
>
> Persistence at the object: after a bad grasp it tries again at once, close to the object. Our arm drifts away after a miss.
>


### 5.2 2. Lev Kozlov — 0.671

Board: total **0.671** (MolmoSpaces 0.724, RoboLab 0.619) against our 0.451 (0.495, 0.406): **+0.221**. Second, with the best RoboLab standard of the board (29/50) and 44/55 in MS lab: strong in all four sets.

![Figure 5.2. Lev Kozlov (blue) against The Risers v10l (orange): episodes solved ](figures/team_02.png)

*Figure 5.2. Lev Kozlov (blue) against The Risers v10l (orange): episodes solved per set, the same tasks head to head, and the median time to a success.*

| Set | They solve | We solve | Both | Only them | Only us | Neither | their time / ours (both solved) |
|---|---|---|---|---|---|---|---|
| MS standard | 32/50 | 29/50 | 23 | **9** | 6 | 12 | 0.81 |
| MS lab | 44/55 | 23/55 | 21 | **23** | 2 | 9 | 0.49 |
| RL standard | 29/50 | 13/50 | 8 | **21** | 5 | 16 | 0.50 |
| RL lab | 30/55 | 20/55 | 17 | **13** | 3 | 22 | 0.77 |

| Measure | Them, MS | Us, MS | Them, RL (rough) | Us, RL (rough) |
|---|---|---|---|---|
| first motion (s) | 0.3 | 0.7 | 0.2 | 0.5 |
| move share of active time | 0.90 | 0.74 | 0.93 | 0.75 |
| pauses ≥ 0.5 s per minute | 1.7 | 11.2 | 0.0 | 10.1 |
| longest pause (s, median) | 0.7 | 1.2 | 0.0 | 1.3 |
| short stall length (ms) | 133 | 133 | 133 | 133 |
| rhythm: chunk beat (s) | 0.73 | 1.20 | 0.67 | 1.00 |
| time used on a success | 0.25 | 0.35 | 0.29 | 0.41 |
| time to a success (s, median) | 20 | 30 | 23 | 34 |

- **Where does it beat us?** It solves 66 tasks we fail and fails 16 we solve. Biggest gains by task type: MS lab take out (13/15 vs 6/15), MS lab pick and place (13/17 vs 7/17), RL std several objects (9/20 vs 4/20), MS lab drawer (6/7 vs 2/7). We do better on: RL lab two steps (1/3 vs 2/3), RL std pick up (0/2 vs 1/2), MS std place (long description) (1/3 vs 2/3).
- **How does it move?** In MolmoSpaces the arm moves 90% of its active time (us 74%), with 1.7 pauses ≥ 0.5 s per minute (us 11.2). 
- **Pauses and planning time.** First motion after 0.3 s (us 0.7 s); longest pause per episode 0.7 s (us 1.2 s); short stalls of 133 ms (us 133 ms); a regular beat of 0.73 s in 56% of episodes. 
- **Success and speed.** A success uses 25% of the time limit in MolmoSpaces (us 35%) and 29% in RoboLab (us 41%). 
- **How does it fail?** 75 failures of 210: kept trying 73, stop-and-go 2 (ours: kept trying 81, stop-and-go 44). 

![Frame sheet 5.2. Rows 1–2: "Put the banana in the basket" (MS lab) — Lev Kozlov ](figures/sheets/team_02.jpg)

*Frame sheet 5.2. Rows 1–2: "Put the banana in the basket" (MS lab) — Lev Kozlov success in 23 s, we fail (240 s). Rows 3–4: "Move the box to the left" (RL lab) — Lev Kozlov ran out of time (180 s), we success (73 s). Under each row: wrist motion over the whole episode (dark bars = moving, flat grey line = still).*

**What the video shows.** "Put the banana in the basket" (MS lab): straight to the banana, grasp at 8 s, over the basket at 12 s, done in 23 s in one smooth motion. Ours went to the basket first (the planner's second instruction was "drop the banana into the basket" while the banana was still on the table) and then hovered above the basket until 242 s. Its failure, "Move the box to the left" (RL lab): it grabbed the box wall, tipped the box over and pushed it out of view; we slid the box left in 73 s.

> **What we take from this team**
>
> One clean reach–grasp–carry with no detours. An instruction for the next step, given before the current step is done, costs more than it helps.
>


### 5.3 3. ratec — 0.625

Board: total **0.625** (MolmoSpaces 0.619, RoboLab 0.632) against our 0.451 (0.495, 0.406): **+0.175**. Third and even across the sets (35, 30, 28, 30), with the second-best RoboLab standard.

![Figure 5.3. ratec (blue) against The Risers v10l (orange): episodes solved per s](figures/team_03.png)

*Figure 5.3. ratec (blue) against The Risers v10l (orange): episodes solved per set, the same tasks head to head, and the median time to a success.*

| Set | They solve | We solve | Both | Only them | Only us | Neither | their time / ours (both solved) |
|---|---|---|---|---|---|---|---|
| MS standard | 35/50 | 29/50 | 26 | **9** | 3 | 12 | 0.85 |
| MS lab | 30/55 | 23/55 | 18 | **12** | 5 | 20 | 0.85 |
| RL standard | 28/50 | 13/50 | 9 | **19** | 4 | 18 | 0.63 |
| RL lab | 30/55 | 20/55 | 18 | **12** | 2 | 23 | 0.82 |

| Measure | Them, MS | Us, MS | Them, RL (rough) | Us, RL (rough) |
|---|---|---|---|---|
| first motion (s) | 0.4 | 0.7 | 0.4 | 0.5 |
| move share of active time | 0.90 | 0.74 | 0.92 | 0.75 |
| pauses ≥ 0.5 s per minute | 2.0 | 11.2 | 1.0 | 10.1 |
| longest pause (s, median) | 0.8 | 1.2 | 0.8 | 1.3 |
| short stall length (ms) | 100 | 133 | 67 | 133 |
| rhythm: chunk beat (s) | 0.73 | 1.20 | 0.33 | 1.00 |
| time used on a success | 0.31 | 0.35 | 0.29 | 0.41 |
| time to a success (s, median) | 20 | 30 | 26 | 34 |

- **Where does it beat us?** It solves 52 tasks we fail and fails 14 we solve. Biggest gains by task type: MS lab take out (12/15 vs 6/15), RL std several objects (9/20 vs 4/20), RL std then / or (5/5 vs 1/5), RL lab pick and place (11/15 vs 7/15). We do better on: RL lab two steps (1/3 vs 2/3), MS lab drawer (1/7 vs 2/7).
- **How does it move?** In MolmoSpaces the arm moves 90% of its active time (us 74%), with 2.0 pauses ≥ 0.5 s per minute (us 11.2). 
- **Pauses and planning time.** First motion after 0.4 s (us 0.7 s); longest pause per episode 0.8 s (us 1.2 s); short stalls of 100 ms (us 133 ms); a regular beat of 0.73 s in 17% of episodes. 
- **Success and speed.** A success uses 31% of the time limit in MolmoSpaces (us 35%) and 29% in RoboLab (us 41%). 
- **How does it fail?** 87 failures of 210: kept trying 86, stop-and-go 1 (ours: kept trying 81, stop-and-go 44). 

![Frame sheet 5.3. Rows 1–2: "put the bowl in the grey bin" (RL standard) — ratec ](figures/sheets/team_03.jpg)

*Frame sheet 5.3. Rows 1–2: "put the bowl in the grey bin" (RL standard) — ratec success in 11 s, we fail (60 s). Rows 3–4: "Put the bottle on the table" (RL lab) — ratec ran out of time (230 s), we success (88 s). Under each row: wrist motion over the whole episode (dark bars = moving, flat grey line = still).*

**What the video shows.** "put the bowl in the grey bin" (RL standard, 60 s limit): rim grasp at 4 s, lift, drop into the bin: 11 s. We hovered over the bowl and nudged it for the whole 60 s without lifting it. Its failure, "Put the bottle on the table" (RL lab, the bottle lies on a plate): it lifted the bottle and put it back on the plate several times until the limit; we did it in 88 s.

> **What we take from this team**
>
> Decisive, fast grasps on RoboLab standard, where limits are short. Our 13/50 there is the lowest of the 22 ranked teams.
>


### 5.4 4. Chans — 0.617

Board: total **0.617** (MolmoSpaces 0.657, RoboLab 0.577) against our 0.451 (0.495, 0.406): **+0.166**. Fourth: strong MolmoSpaces (34 and 35) and RL lab 29.

![Figure 5.4. Chans (blue) against The Risers v10l (orange): episodes solved per s](figures/team_04.png)

*Figure 5.4. Chans (blue) against The Risers v10l (orange): episodes solved per set, the same tasks head to head, and the median time to a success.*

| Set | They solve | We solve | Both | Only them | Only us | Neither | their time / ours (both solved) |
|---|---|---|---|---|---|---|---|
| MS standard | 34/50 | 29/50 | 25 | **9** | 4 | 12 | 0.84 |
| MS lab | 35/55 | 23/55 | 22 | **13** | 1 | 19 | 0.36 |
| RL standard | 21/50 | 13/50 | 9 | **12** | 4 | 25 | 0.84 |
| RL lab | 29/55 | 20/55 | 17 | **12** | 3 | 23 | 0.50 |

| Measure | Them, MS | Us, MS | Them, RL (rough) | Us, RL (rough) |
|---|---|---|---|---|
| first motion (s) | 0.3 | 0.7 | 0.3 | 0.5 |
| move share of active time | 0.91 | 0.74 | 0.96 | 0.75 |
| pauses ≥ 0.5 s per minute | 1.2 | 11.2 | 0.0 | 10.1 |
| longest pause (s, median) | 0.5 | 1.2 | 0.0 | 1.3 |
| short stall length (ms) | 133 | 133 | 67 | 133 |
| rhythm: chunk beat (s) | 1.13 | 1.20 | 1.27 | 1.00 |
| time used on a success | 0.19 | 0.35 | 0.21 | 0.41 |
| time to a success (s, median) | 20 | 30 | 20 | 34 |

- **Where does it beat us?** It solves 46 tasks we fail and fails 12 we solve. Biggest gains by task type: MS lab pick and place (12/17 vs 7/17), MS lab take out (10/15 vs 6/15), RL lab take out (11/16 vs 7/16), MS std pick and place (14/18 vs 11/18). We do better on: RL lab two steps (1/3 vs 2/3), RL std pick up (0/2 vs 1/2), MS lab flip / stack (0/5 vs 1/5).
- **How does it move?** In MolmoSpaces the arm moves 91% of its active time (us 74%), with 1.2 pauses ≥ 0.5 s per minute (us 11.2). 
- **Pauses and planning time.** First motion after 0.3 s (us 0.7 s); longest pause per episode 0.5 s (us 1.2 s); short stalls of 133 ms (us 133 ms); a regular beat of 1.13 s in 48% of episodes. 
- **Success and speed.** A success uses 19% of the time limit in MolmoSpaces (us 35%) and 21% in RoboLab (us 41%). 
- **How does it fail?** 91 failures of 210: kept trying 86, stop-and-go 5 (ours: kept trying 81, stop-and-go 44). 

![Frame sheet 5.4. Rows 1–2: "Move the pan to the left" (MS lab) — Chans success i](figures/sheets/team_04.jpg)

*Frame sheet 5.4. Rows 1–2: "Move the pan to the left" (MS lab) — Chans success in 22 s, we fail (240 s). Rows 3–4: "Pick up the cup and put it on the plate" (RL lab) — Chans ran out of time (150 s), we success (28 s). Under each row: wrist motion over the whole episode (dark bars = moving, flat grey line = still).*

**What the video shows.** "Move the pan to the left" (MS lab): reaches the pan at 7 s, lifts it by the rim at 14 s and puts it down to the left: 22 s. Our arm hovered over the pan for 200 s, touching it but never moving it (v10e solved this task). Its failure, "Pick up the cup and put it on the plate" (RL lab): the cup ended on the plate rim at 50 s and it kept adjusting until the limit; we placed it in 28 s.

> **What we take from this team**
>
> Lifting and placing for a "move" task instead of pushing it.
>


### 5.5 5. Natural Intelligence — 0.601

Board: total **0.601** (MolmoSpaces 0.648, RoboLab 0.554) against our 0.451 (0.495, 0.406): **+0.150**. Fifth, with the best MolmoSpaces standard of the board (38/50, with Mario Gemoll) and the smoothest motion of the top 5 (95% moving, no pauses ≥ 0.5 s per minute in median).

![Figure 5.5. Natural Intelligence (blue) against The Risers v10l (orange): episod](figures/team_05.png)

*Figure 5.5. Natural Intelligence (blue) against The Risers v10l (orange): episodes solved per set, the same tasks head to head, and the median time to a success.*

| Set | They solve | We solve | Both | Only them | Only us | Neither | their time / ours (both solved) |
|---|---|---|---|---|---|---|---|
| MS standard | 38/50 | 29/50 | 27 | **11** | 2 | 10 | 0.66 |
| MS lab | 30/55 | 23/55 | 17 | **13** | 6 | 19 | 0.67 |
| RL standard | 19/50 | 13/50 | 7 | **12** | 6 | 25 | 0.72 |
| RL lab | 31/55 | 20/55 | 17 | **14** | 3 | 21 | 0.58 |

| Measure | Them, MS | Us, MS | Them, RL (rough) | Us, RL (rough) |
|---|---|---|---|---|
| first motion (s) | 0.3 | 0.7 | 0.2 | 0.5 |
| move share of active time | 0.95 | 0.74 | 0.95 | 0.75 |
| pauses ≥ 0.5 s per minute | 0.0 | 11.2 | 0.0 | 10.1 |
| longest pause (s, median) | 0.0 | 1.2 | 0.0 | 1.3 |
| short stall length (ms) | 133 | 133 | 67 | 133 |
| rhythm: chunk beat (s) | 0.60 | 1.20 | 0.87 | 1.00 |
| time used on a success | 0.25 | 0.35 | 0.27 | 0.41 |
| time to a success (s, median) | 15 | 30 | 27 | 34 |

- **Where does it beat us?** It solves 50 tasks we fail and fails 17 we solve. Biggest gains by task type: MS std pick up (18/18 vs 12/18), MS lab slide (10/10 vs 7/10), RL lab pick and place (10/15 vs 7/15), RL lab take out (10/16 vs 7/16).
- **How does it move?** In MolmoSpaces the arm moves 95% of its active time (us 74%), with 0.0 pauses ≥ 0.5 s per minute (us 11.2). 
- **Pauses and planning time.** First motion after 0.3 s (us 0.7 s); longest pause per episode 0.0 s (us 1.2 s); short stalls of 133 ms (us 133 ms); a regular beat of 0.60 s in 25% of episodes. 
- **Success and speed.** A success uses 25% of the time limit in MolmoSpaces (us 35%) and 27% in RoboLab (us 41%). 
- **How does it fail?** 92 failures of 210: kept trying 89, stop-and-go 3 (ours: kept trying 81, stop-and-go 44). 

![Frame sheet 5.5. Rows 1–2: "Take the pen out of the bowl and put it on the table](figures/sheets/team_05.jpg)

*Frame sheet 5.5. Rows 1–2: "Take the pen out of the bowl and put it on the table" (RL lab) — Natural Intelligence success in 15 s, we ran out of time (170 s). Rows 3–4: "Put the mug on the plate" (RL lab) — Natural Intelligence ran out of time (60 s), we success (25 s). Under each row: wrist motion over the whole episode (dark bars = moving, flat grey line = still).*

**What the video shows.** "Take the pen out of the bowl and put it on the table" (RL lab, solved by all 21 teams): grasps the pen at 7.5 s, pulls it out at 10 s and drops it on the table: 15 s. We had the pen out only after about 85 s; then the planner said "Retract the arm from the table" and the arm hovered until the 170 s limit without the episode being counted as solved. Its failure, "Put the mug on the plate" (RL lab): it knocked the mug over onto the plate rim at 10 s and never recovered; we placed it in 25 s.

> **What we take from this team**
>
> Continuous motion with no visible stops is possible on the same quarter-GPU slice.
>


### 5.6 6. LSD — 0.593

Board: total **0.593** (MolmoSpaces 0.600, RoboLab 0.587) against our 0.451 (0.495, 0.406): **+0.142**. Sixth, with RL lab 33/55 (fourth best). It pauses more than the top 5 (8.2 per minute in MolmoSpaces) and is still well above us.

![Figure 5.6. LSD (blue) against The Risers v10l (orange): episodes solved per set](figures/team_06.png)

*Figure 5.6. LSD (blue) against The Risers v10l (orange): episodes solved per set, the same tasks head to head, and the median time to a success.*

| Set | They solve | We solve | Both | Only them | Only us | Neither | their time / ours (both solved) |
|---|---|---|---|---|---|---|---|
| MS standard | 33/50 | 29/50 | 22 | **11** | 7 | 10 | 1.21 |
| MS lab | 30/55 | 23/55 | 18 | **12** | 5 | 20 | 1.21 |
| RL standard | 20/50 | 13/50 | 7 | **13** | 6 | 24 | 0.52 |
| RL lab | 33/55 | 20/55 | 17 | **16** | 3 | 19 | 1.05 |

| Measure | Them, MS | Us, MS | Them, RL (rough) | Us, RL (rough) |
|---|---|---|---|---|
| first motion (s) | 0.5 | 0.7 | 0.5 | 0.5 |
| move share of active time | 0.78 | 0.74 | 0.90 | 0.75 |
| pauses ≥ 0.5 s per minute | 8.2 | 11.2 | 2.4 | 10.1 |
| longest pause (s, median) | 1.1 | 1.2 | 0.9 | 1.3 |
| short stall length (ms) | 133 | 133 | 133 | 133 |
| rhythm: chunk beat (s) | 1.20 | 1.20 | 1.00 | 1.00 |
| time used on a success | 0.45 | 0.35 | 0.36 | 0.41 |
| time to a success (s, median) | 28 | 30 | 29 | 34 |

- **Where does it beat us?** It solves 52 tasks we fail and fails 21 we solve. Biggest gains by task type: RL lab take out (13/16 vs 7/16), MS lab pick and place (10/17 vs 7/17), MS lab take out (9/15 vs 6/15), RL std stack / reorient (5/7 vs 2/7). We do better on: MS lab drawer (1/7 vs 2/7).
- **How does it move?** In MolmoSpaces the arm moves 78% of its active time (us 74%), with 8.2 pauses ≥ 0.5 s per minute (us 11.2). 
- **Pauses and planning time.** First motion after 0.5 s (us 0.7 s); longest pause per episode 1.1 s (us 1.2 s); short stalls of 133 ms (us 133 ms); a regular beat of 1.20 s in 28% of episodes. 
- **Success and speed.** A success uses 45% of the time limit in MolmoSpaces (us 35%) and 36% in RoboLab (us 41%). 
- **How does it fail?** 94 failures of 210: kept trying 87, stop-and-go 7 (ours: kept trying 81, stop-and-go 44). 

![Frame sheet 5.6. Rows 1–2: "Put the cube in the bowl" (RL lab) — LSD success in ](figures/sheets/team_06.jpg)

*Frame sheet 5.6. Rows 1–2: "Put the cube in the bowl" (RL lab) — LSD success in 26 s, we ran out of time (60 s). Rows 3–4: "Place the green block onto the tray" (RL lab) — LSD fail (240 s), we success (220 s). Under each row: wrist motion over the whole episode (dark bars = moving, flat grey line = still).*

**What the video shows.** "Put the cube in the bowl" (RL lab): grasp at 9 s, carry, drop into the bowl: 26 s. We brought the cube to the bowl at 30 s, but it ended on the rim, outside, and the arm hovered until the 60 s limit. Its failure, "Place the green block onto the tray" (RL lab): it pressed the block at the tray, lost it at about 100 s and wandered; we got it onto the tray at 220 s.

> **What we take from this team**
>
> Pauses alone do not sink a team: LSD stops often, but its grasps are reliable.
>


### 5.7 7. JL_W — 0.584

Board: total **0.584** (MolmoSpaces 0.629, RoboLab 0.539) against our 0.451 (0.495, 0.406): **+0.133**. Seventh: strong RoboLab standard (27/50), weak RL lab (22).

![Figure 5.7. JL_W (blue) against The Risers v10l (orange): episodes solved per se](figures/team_07.png)

*Figure 5.7. JL_W (blue) against The Risers v10l (orange): episodes solved per set, the same tasks head to head, and the median time to a success.*

| Set | They solve | We solve | Both | Only them | Only us | Neither | their time / ours (both solved) |
|---|---|---|---|---|---|---|---|
| MS standard | 35/50 | 29/50 | 27 | **8** | 2 | 13 | 0.77 |
| MS lab | 31/55 | 23/55 | 17 | **14** | 6 | 18 | 0.64 |
| RL standard | 27/50 | 13/50 | 9 | **18** | 4 | 19 | 0.54 |
| RL lab | 22/55 | 20/55 | 11 | **11** | 9 | 24 | 0.67 |

| Measure | Them, MS | Us, MS | Them, RL (rough) | Us, RL (rough) |
|---|---|---|---|---|
| first motion (s) | 0.5 | 0.7 | 0.6 | 0.5 |
| move share of active time | 0.84 | 0.74 | 0.93 | 0.75 |
| pauses ≥ 0.5 s per minute | 4.5 | 11.2 | 1.0 | 10.1 |
| longest pause (s, median) | 0.7 | 1.2 | 0.7 | 1.3 |
| short stall length (ms) | 133 | 133 | 133 | 133 |
| rhythm: chunk beat (s) | 1.07 | 1.20 | 1.47 | 1.00 |
| time used on a success | 0.26 | 0.35 | 0.25 | 0.41 |
| time to a success (s, median) | 23 | 30 | 21 | 34 |

- **Where does it beat us?** It solves 51 tasks we fail and fails 21 we solve. Biggest gains by task type: MS lab take out (10/15 vs 6/15), RL std pick and place (9/12 vs 5/12), RL std stack / reorient (6/7 vs 2/7), MS std pick and place (14/18 vs 11/18). We do better on: RL lab two steps (0/3 vs 2/3), RL lab slide (3/9 vs 4/9), MS lab drawer (1/7 vs 2/7).
- **How does it move?** In MolmoSpaces the arm moves 84% of its active time (us 74%), with 4.5 pauses ≥ 0.5 s per minute (us 11.2). 
- **Pauses and planning time.** First motion after 0.5 s (us 0.7 s); longest pause per episode 0.7 s (us 1.2 s); short stalls of 133 ms (us 133 ms); a regular beat of 1.07 s in 32% of episodes. 
- **Success and speed.** A success uses 26% of the time limit in MolmoSpaces (us 35%) and 25% in RoboLab (us 41%). 
- **How does it fail?** 95 failures of 210: kept trying 90, stop-and-go 5 (ours: kept trying 81, stop-and-go 44). 

![Frame sheet 5.7. Rows 1–2: "Stack the yellow block on the red block" (RL standar](figures/sheets/team_07.jpg)

*Frame sheet 5.7. Rows 1–2: "Stack the yellow block on the red block" (RL standard) — JL_W success in 26 s, we fail (60 s). Rows 3–4: "Put the screwdriver on the tray" (RL lab) — JL_W ran out of time (140 s), we success (29 s). Under each row: wrist motion over the whole episode (dark bars = moving, flat grey line = still).*

**What the video shows.** "Stack the yellow block on the red block" (RL standard, cluttered table): picks the yellow block at 9 s and stacks it at 22 s: 27 s. We hovered in the clutter with small jerks for the whole 60 s. Its failure, "Put the screwdriver on the tray" (RL lab): it pushed the screwdriver to the tray edge by 70 s and kept pressing it there; we grasped it and placed it in 29 s.

> **What we take from this team**
>
> It picks the right object in clutter at once.
>


### 5.8 8. Mario Gemoll — 0.568

Board: total **0.568** (MolmoSpaces 0.648, RoboLab 0.489) against our 0.451 (0.495, 0.406): **+0.117**. Eighth, with 38/50 on MolmoSpaces standard (joint best) although its motion is as stop-and-go as ours (10.3 pauses per minute).

![Figure 5.8. Mario Gemoll (blue) against The Risers v10l (orange): episodes solve](figures/team_08.png)

*Figure 5.8. Mario Gemoll (blue) against The Risers v10l (orange): episodes solved per set, the same tasks head to head, and the median time to a success.*

| Set | They solve | We solve | Both | Only them | Only us | Neither | their time / ours (both solved) |
|---|---|---|---|---|---|---|---|
| MS standard | 38/50 | 29/50 | 28 | **10** | 1 | 11 | 0.67 |
| MS lab | 30/55 | 23/55 | 20 | **10** | 3 | 22 | 0.71 |
| RL standard | 19/50 | 13/50 | 6 | **13** | 7 | 24 | 0.74 |
| RL lab | 24/55 | 20/55 | 12 | **12** | 8 | 23 | 1.05 |

| Measure | Them, MS | Us, MS | Them, RL (rough) | Us, RL (rough) |
|---|---|---|---|---|
| first motion (s) | 0.9 | 0.7 | 1.1 | 0.5 |
| move share of active time | 0.73 | 0.74 | 0.80 | 0.75 |
| pauses ≥ 0.5 s per minute | 10.3 | 11.2 | 8.6 | 10.1 |
| longest pause (s, median) | 1.5 | 1.2 | 1.5 | 1.3 |
| short stall length (ms) | 133 | 133 | 100 | 133 |
| rhythm: chunk beat (s) | 0.93 | 1.20 | 2.87 | 1.00 |
| time used on a success | 0.29 | 0.35 | 0.36 | 0.41 |
| time to a success (s, median) | 23 | 30 | 27 | 34 |

- **Where does it beat us?** It solves 45 tasks we fail and fails 19 we solve. Biggest gains by task type: MS std pick and place (16/18 vs 11/18), MS std pick up (15/18 vs 12/18), MS lab pick and place (10/17 vs 7/17), MS lab take out (9/15 vs 6/15). We do better on: RL lab slide (3/9 vs 4/9), MS std open (0/4 vs 1/4).
- **How does it move?** In MolmoSpaces the arm moves 73% of its active time (us 74%), with 10.3 pauses ≥ 0.5 s per minute (us 11.2). 
- **Pauses and planning time.** First motion after 0.9 s (us 0.7 s); longest pause per episode 1.5 s (us 1.2 s); short stalls of 133 ms (us 133 ms); a regular beat of 0.93 s in 28% of episodes. 
- **Success and speed.** A success uses 29% of the time limit in MolmoSpaces (us 35%) and 36% in RoboLab (us 41%). 
- **How does it fail?** 99 failures of 210: kept trying 69, stop-and-go 30 (ours: kept trying 81, stop-and-go 44). 

![Frame sheet 5.8. Rows 1–2: "pick up the candle and place it on the gray bowl." (](figures/sheets/team_08.jpg)

*Frame sheet 5.8. Rows 1–2: "pick up the candle and place it on the gray bowl." (MS standard) — Mario Gemoll success in 16 s, we fail (40 s). Rows 3–4: "Take the Rubik's cube out of the bowl and put it on the table" (RL lab) — Mario Gemoll ran out of time (120 s), we success (20 s). Under each row: wrist motion over the whole episode (dark bars = moving, flat grey line = still).*

**What the video shows.** "pick up the candle and place it on the gray bowl." (MS standard, 40 s limit, solved by 19 of 21): grasp at 8 s, over the bowl at 13 s: 16 s. Our v3 reached the candle only at 20 s and was carrying it over the bowl when the 40 s limit hit. Its failure, "Take the Rubik's cube out of the bowl and put it on the table" (RL lab): it grasped the bowl instead of the cube and dragged it around for 120 s; we did it in 20 s.

> **What we take from this team**
>
> On MolmoSpaces standard (v3) we lose on speed more than on skill: the limits there are 20–45 s.
>


### 5.9 9. FRN — 0.556

Board: total **0.556** (MolmoSpaces 0.543, RoboLab 0.569) against our 0.451 (0.495, 0.406): **+0.105**. Ninth: MS lab 36 and RL lab 30, but a weak MolmoSpaces standard (21/50).

![Figure 5.9. FRN (blue) against The Risers v10l (orange): episodes solved per set](figures/team_09.png)

*Figure 5.9. FRN (blue) against The Risers v10l (orange): episodes solved per set, the same tasks head to head, and the median time to a success.*

| Set | They solve | We solve | Both | Only them | Only us | Neither | their time / ours (both solved) |
|---|---|---|---|---|---|---|---|
| MS standard | 21/50 | 29/50 | 17 | **4** | 12 | 17 | 0.90 |
| MS lab | 36/55 | 23/55 | 19 | **17** | 4 | 15 | 0.62 |
| RL standard | 22/50 | 13/50 | 9 | **13** | 4 | 24 | 0.80 |
| RL lab | 30/55 | 20/55 | 17 | **13** | 3 | 22 | 0.70 |

| Measure | Them, MS | Us, MS | Them, RL (rough) | Us, RL (rough) |
|---|---|---|---|---|
| first motion (s) | 0.3 | 0.7 | 0.3 | 0.5 |
| move share of active time | 0.88 | 0.74 | 0.93 | 0.75 |
| pauses ≥ 0.5 s per minute | 0.6 | 11.2 | 0.0 | 10.1 |
| longest pause (s, median) | 0.5 | 1.2 | 0.0 | 1.3 |
| short stall length (ms) | 133 | 133 | 67 | 133 |
| rhythm: chunk beat (s) | 1.40 | 1.20 | 1.27 | 1.00 |
| time used on a success | 0.30 | 0.35 | 0.33 | 0.41 |
| time to a success (s, median) | 26 | 30 | 26 | 34 |

- **Where does it beat us?** It solves 47 tasks we fail and fails 23 we solve. Biggest gains by task type: MS lab take out (13/15 vs 6/15), MS lab pick and place (12/17 vs 7/17), RL lab pick and place (12/15 vs 7/15), RL std stack / reorient (5/7 vs 2/7). We do better on: MS std pick and place (6/18 vs 11/18), RL lab two steps (0/3 vs 2/3), MS std pick up (10/18 vs 12/18).
- **How does it move?** In MolmoSpaces the arm moves 88% of its active time (us 74%), with 0.6 pauses ≥ 0.5 s per minute (us 11.2). 
- **Pauses and planning time.** First motion after 0.3 s (us 0.7 s); longest pause per episode 0.5 s (us 1.2 s); short stalls of 133 ms (us 133 ms); a regular beat of 1.40 s in 17% of episodes. 
- **Success and speed.** A success uses 30% of the time limit in MolmoSpaces (us 35%) and 33% in RoboLab (us 41%). 
- **How does it fail?** 101 failures of 210: kept trying 90, stop-and-go 11 (ours: kept trying 81, stop-and-go 44). 

![Frame sheet 5.9. Rows 1–2: "Remove the red cup from the box" (MS lab) — FRN succ](figures/sheets/team_09.jpg)

*Frame sheet 5.9. Rows 1–2: "Remove the red cup from the box" (MS lab) — FRN success in 61 s, we fail (240 s). Rows 3–4: "Pick up the pen from the cup and put it on the table, then move the cup" (RL lab) — FRN fail (240 s), we success (106 s). Under each row: wrist motion over the whole episode (dark bars = moving, flat grey line = still).*

**What the video shows.** "Remove the red cup from the box" (MS lab): a slow, careful approach over the transparent box (about 40 s), then grasp, lift out and set down: 62 s. We reached into the box and then swung the arm up and away at about 160 s. Its failure, "Pick up the pen from the cup and put it on the table, then move the cup" (RL lab): the pen was out only at about 150 s and the cup move ran out of time; we did both in 106 s.

> **What we take from this team**
>
> Slow is fine as long as the arm keeps working at the object; our failures come when it leaves.
>


### 5.10 10. jlamperez — 0.547

Board: total **0.547** (MolmoSpaces 0.476, RoboLab 0.618) against our 0.451 (0.495, 0.406): **+0.096**. Tenth — the finalist line. Best RL lab of the board (38/55) and MS lab 38, but MolmoSpaces standard only 12/50: it seems to run one lab-strong model everywhere.

![Figure 5.10. jlamperez (blue) against The Risers v10l (orange): episodes solved ](figures/team_10.png)

*Figure 5.10. jlamperez (blue) against The Risers v10l (orange): episodes solved per set, the same tasks head to head, and the median time to a success.*

| Set | They solve | We solve | Both | Only them | Only us | Neither | their time / ours (both solved) |
|---|---|---|---|---|---|---|---|
| MS standard | 12/50 | 29/50 | 12 | **0** | 17 | 21 | 1.28 |
| MS lab | 38/55 | 23/55 | 19 | **19** | 4 | 13 | 0.67 |
| RL standard | 22/50 | 13/50 | 10 | **12** | 3 | 25 | 0.77 |
| RL lab | 38/55 | 20/55 | 19 | **19** | 1 | 16 | 0.66 |

| Measure | Them, MS | Us, MS | Them, RL (rough) | Us, RL (rough) |
|---|---|---|---|---|
| first motion (s) | 1.3 | 0.7 | 0.4 | 0.5 |
| move share of active time | 0.78 | 0.74 | 0.96 | 0.75 |
| pauses ≥ 0.5 s per minute | 9.0 | 11.2 | 0.0 | 10.1 |
| longest pause (s, median) | 1.9 | 1.2 | 0.0 | 1.3 |
| short stall length (ms) | 133 | 133 | 67 | 133 |
| rhythm: chunk beat (s) | 1.07 | 1.20 | 1.00 | 1.00 |
| time used on a success | 0.22 | 0.35 | 0.29 | 0.41 |
| time to a success (s, median) | 31 | 30 | 26 | 34 |

- **Where does it beat us?** It solves 50 tasks we fail and fails 25 we solve. Biggest gains by task type: RL lab take out (15/16 vs 7/16), MS lab pick and place (14/17 vs 7/17), MS lab take out (11/15 vs 6/15), RL lab pick and place (12/15 vs 7/15). We do better on: MS std pick and place (4/18 vs 11/18), MS std pick up (6/18 vs 12/18), MS std place (long description) (0/3 vs 2/3).
- **How does it move?** In MolmoSpaces the arm moves 78% of its active time (us 74%), with 9.0 pauses ≥ 0.5 s per minute (us 11.2). 
- **Pauses and planning time.** First motion after 1.3 s (us 0.7 s); longest pause per episode 1.9 s (us 1.2 s); short stalls of 133 ms (us 133 ms); a regular beat of 1.07 s in 61% of episodes. 
- **Success and speed.** A success uses 22% of the time limit in MolmoSpaces (us 35%) and 29% in RoboLab (us 41%). 
- **How does it fail?** 100 failures of 210: kept trying 77, stop-and-go 23 (ours: kept trying 81, stop-and-go 44). 

![Frame sheet 5.10. Rows 1–2: "Remove the lemon from the bowl and put it on the ta](figures/sheets/team_10.jpg)

*Frame sheet 5.10. Rows 1–2: "Remove the lemon from the bowl and put it on the table" (RL lab) — jlamperez success in 28 s, we ran out of time (60 s). Rows 3–4: "Put the Lego in the open drawer and then close the drawer" (RL lab) — jlamperez ran out of time (120 s), we success (73 s). Under each row: wrist motion over the whole episode (dark bars = moving, flat grey line = still).*

**What the video shows.** "Remove the lemon from the bowl and put it on the table" (RL lab, 60 s limit): grasp at 9 s, lemon on the table at 14 s: 28 s. We hovered over the bowl for about 40 s and got the lemon out at 50–60 s, just past the limit. Its failure, "Put the Lego in the open drawer and then close the drawer" (RL lab): it closed the drawer first, with the Lego still on the table; we did it in the right order in 73 s (only one of the 21 teams solves this task).

> **What we take from this team**
>
> The finalist line can be reached with a lab-strong policy alone; jlamperez wins the lab sets, not MolmoSpaces standard.
>


### 5.11 11. IComeForFood — 0.540

Board: total **0.540** (MolmoSpaces 0.581, RoboLab 0.499) against our 0.451 (0.495, 0.406): **+0.089**. Eleventh, just below the line, with a profile close to ours (5.2 pauses per minute; 28 stop-and-go failures).

![Figure 5.11. IComeForFood (blue) against The Risers v10l (orange): episodes solv](figures/team_11.png)

*Figure 5.11. IComeForFood (blue) against The Risers v10l (orange): episodes solved per set, the same tasks head to head, and the median time to a success.*

| Set | They solve | We solve | Both | Only them | Only us | Neither | their time / ours (both solved) |
|---|---|---|---|---|---|---|---|
| MS standard | 33/50 | 29/50 | 22 | **11** | 7 | 10 | 0.78 |
| MS lab | 28/55 | 23/55 | 19 | **9** | 4 | 23 | 0.92 |
| RL standard | 18/50 | 13/50 | 7 | **11** | 6 | 26 | 1.11 |
| RL lab | 27/55 | 20/55 | 19 | **8** | 1 | 27 | 0.82 |

| Measure | Them, MS | Us, MS | Them, RL (rough) | Us, RL (rough) |
|---|---|---|---|---|
| first motion (s) | 0.4 | 0.7 | 0.3 | 0.5 |
| move share of active time | 0.80 | 0.74 | 0.76 | 0.75 |
| pauses ≥ 0.5 s per minute | 5.2 | 11.2 | 6.5 | 10.1 |
| longest pause (s, median) | 0.7 | 1.2 | 1.3 | 1.3 |
| short stall length (ms) | 133 | 133 | 133 | 133 |
| rhythm: chunk beat (s) | 1.33 | 1.20 | 0.53 | 1.00 |
| time used on a success | 0.29 | 0.35 | 0.35 | 0.41 |
| time to a success (s, median) | 24 | 30 | 29 | 34 |

- **Where does it beat us?** It solves 39 tasks we fail and fails 18 we solve. Biggest gains by task type: MS std pick up (15/18 vs 12/18), RL lab pick and place (10/15 vs 7/15), RL lab take out (10/16 vs 7/16), MS std place next to (2/3 vs 0/3). We do better on: RL lab two steps (1/3 vs 2/3), MS std open (0/4 vs 1/4).
- **How does it move?** In MolmoSpaces the arm moves 80% of its active time (us 74%), with 5.2 pauses ≥ 0.5 s per minute (us 11.2). 
- **Pauses and planning time.** First motion after 0.4 s (us 0.7 s); longest pause per episode 0.7 s (us 1.2 s); short stalls of 133 ms (us 133 ms); a regular beat of 1.33 s in 30% of episodes. 
- **Success and speed.** A success uses 29% of the time limit in MolmoSpaces (us 35%) and 35% in RoboLab (us 41%). 
- **How does it fail?** 104 failures of 210: kept trying 76, stop-and-go 28 (ours: kept trying 81, stop-and-go 44). 

![Frame sheet 5.11. Rows 1–2: "Move the pen to the right" (RL lab) — IComeForFood ](figures/sheets/team_11.jpg)

*Frame sheet 5.11. Rows 1–2: "Move the pen to the right" (RL lab) — IComeForFood success in 40 s, we ran out of time (170 s). Rows 3–4: "Put the Lego in the open drawer and then close the drawer" (RL lab) — IComeForFood ran out of time (120 s), we success (73 s). Under each row: wrist motion over the whole episode (dark bars = moving, flat grey line = still).*

**What the video shows.** "Move the pen to the right" (RL lab): grasps the pen at 13 s, slides it right, lets go: 40 s. We sat on the pen with tiny movements from 28 s to the 170 s limit (v10e solved this task). Its failure: the same Lego-and-drawer task as jlamperez, closing the drawer first.

> **What we take from this team**
>
> Thin objects need a firm grasp before the slide; sitting on them wastes the episode.
>


### 5.12 12. Loop — 0.538

Board: total **0.538** (MolmoSpaces 0.590, RoboLab 0.485) against our 0.451 (0.495, 0.406): **+0.087**. Twelfth: MS standard 32 and MS lab 30; RoboLab standard weak (15/50) like ours; stop-and-go (6 pauses per minute).

![Figure 5.12. Loop (blue) against The Risers v10l (orange): episodes solved per s](figures/team_12.png)

*Figure 5.12. Loop (blue) against The Risers v10l (orange): episodes solved per set, the same tasks head to head, and the median time to a success.*

| Set | They solve | We solve | Both | Only them | Only us | Neither | their time / ours (both solved) |
|---|---|---|---|---|---|---|---|
| MS standard | 32/50 | 29/50 | 23 | **9** | 6 | 12 | 0.81 |
| MS lab | 30/55 | 23/55 | 19 | **11** | 4 | 21 | 0.54 |
| RL standard | 15/50 | 13/50 | 10 | **5** | 3 | 32 | 0.75 |
| RL lab | 27/55 | 20/55 | 14 | **13** | 6 | 22 | 1.11 |

| Measure | Them, MS | Us, MS | Them, RL (rough) | Us, RL (rough) |
|---|---|---|---|---|
| first motion (s) | 0.4 | 0.7 | 1.3 | 0.5 |
| move share of active time | 0.79 | 0.74 | 0.68 | 0.75 |
| pauses ≥ 0.5 s per minute | 6.0 | 11.2 | 14.6 | 10.1 |
| longest pause (s, median) | 0.8 | 1.2 | 2.4 | 1.3 |
| short stall length (ms) | 133 | 133 | 100 | 133 |
| rhythm: chunk beat (s) | 0.80 | 1.20 | 0.93 | 1.00 |
| time used on a success | 0.23 | 0.35 | 0.38 | 0.41 |
| time to a success (s, median) | 22 | 30 | 30 | 34 |

- **Where does it beat us?** It solves 38 tasks we fail and fails 19 we solve. Biggest gains by task type: MS lab take out (11/15 vs 6/15), MS std pick and place (15/18 vs 11/18), RL lab pick and place (11/15 vs 7/15), MS lab slide (10/10 vs 7/10). We do better on: RL std several objects (2/20 vs 4/20), MS lab drawer (0/7 vs 2/7), RL lab two steps (1/3 vs 2/3).
- **How does it move?** In MolmoSpaces the arm moves 79% of its active time (us 74%), with 6.0 pauses ≥ 0.5 s per minute (us 11.2). 
- **Pauses and planning time.** First motion after 0.4 s (us 0.7 s); longest pause per episode 0.8 s (us 1.2 s); short stalls of 133 ms (us 133 ms); a regular beat of 0.80 s in 32% of episodes. 
- **Success and speed.** A success uses 23% of the time limit in MolmoSpaces (us 35%) and 38% in RoboLab (us 41%). 
- **How does it fail?** 106 failures of 210: kept trying 81, stop-and-go 25 (ours: kept trying 81, stop-and-go 44). 

![Frame sheet 5.12. Rows 1–2: "Move the box to the left" (MS lab) — Loop success i](figures/sheets/team_12.jpg)

*Frame sheet 5.12. Rows 1–2: "Move the box to the left" (MS lab) — Loop success in 70 s, we fail (240 s). Rows 3–4: "Take the spoon from the plate and put it on the table" (RL lab) — Loop ran out of time (70 s), we success (28 s). Under each row: wrist motion over the whole episode (dark bars = moving, flat grey line = still).*

**What the video shows.** "Move the box to the left" (MS lab): grips the box wall and drags it to the left: 71 s. Our arm rose above the box at 40 s and stayed there, with a regular stop-go beat, until 242 s, never touching it. Its failure, "Take the spoon from the plate and put it on the table" (RL lab): the spoon ended half on the plate rim and it kept pushing; we lifted it off in 28 s.

> **What we take from this team**
>
> Hovering above the object is our most common MolmoSpaces lab failure in v10l.
>


### 5.13 13. Sim XR — 0.533

Board: total **0.533** (MolmoSpaces 0.457, RoboLab 0.608) against our 0.451 (0.495, 0.406): **+0.082**. Thirteenth, with the second-best RL lab (37/55) although its arm moves least of the 21 (55% of the active time, 12.2 pauses per minute): slow, but each move is right.

![Figure 5.13. Sim XR (blue) against The Risers v10l (orange): episodes solved per](figures/team_13.png)

*Figure 5.13. Sim XR (blue) against The Risers v10l (orange): episodes solved per set, the same tasks head to head, and the median time to a success.*

| Set | They solve | We solve | Both | Only them | Only us | Neither | their time / ours (both solved) |
|---|---|---|---|---|---|---|---|
| MS standard | 22/50 | 29/50 | 19 | **3** | 10 | 18 | 1.32 |
| MS lab | 26/55 | 23/55 | 17 | **9** | 6 | 23 | 1.12 |
| RL standard | 19/50 | 13/50 | 9 | **10** | 4 | 27 | 0.95 |
| RL lab | 37/55 | 20/55 | 18 | **19** | 2 | 16 | 0.89 |

| Measure | Them, MS | Us, MS | Them, RL (rough) | Us, RL (rough) |
|---|---|---|---|---|
| first motion (s) | 1.7 | 0.7 | 0.9 | 0.5 |
| move share of active time | 0.55 | 0.74 | 0.74 | 0.75 |
| pauses ≥ 0.5 s per minute | 12.2 | 11.2 | 12.1 | 10.1 |
| longest pause (s, median) | 4.1 | 1.2 | 1.9 | 1.3 |
| short stall length (ms) | 100 | 133 | 100 | 133 |
| rhythm: chunk beat (s) | 0.27 | 1.20 | 2.80 | 1.00 |
| time used on a success | 0.40 | 0.35 | 0.36 | 0.41 |
| time to a success (s, median) | 35 | 30 | 30 | 34 |

- **Where does it beat us?** It solves 41 tasks we fail and fails 22 we solve. Biggest gains by task type: RL lab pick and place (14/15 vs 7/15), RL lab take out (13/16 vs 7/16), RL std then / or (5/5 vs 1/5), MS lab pick and place (10/17 vs 7/17). We do better on: MS std pick up (7/18 vs 12/18), RL lab two steps (1/3 vs 2/3), RL std several objects (3/20 vs 4/20).
- **How does it move?** In MolmoSpaces the arm moves 55% of its active time (us 74%), with 12.2 pauses ≥ 0.5 s per minute (us 11.2). 
- **Pauses and planning time.** First motion after 1.7 s (us 0.7 s); longest pause per episode 4.1 s (us 1.2 s); short stalls of 100 ms (us 133 ms); a regular beat of 0.27 s in 2% of episodes. 
- **Success and speed.** A success uses 40% of the time limit in MolmoSpaces (us 35%) and 36% in RoboLab (us 41%). 
- **How does it fail?** 106 failures of 210: stop-and-go 53, kept trying 53 (ours: kept trying 81, stop-and-go 44). 

![Frame sheet 5.13. Rows 1–2: "Move the pen to the left" (RL lab) — Sim XR success](figures/sheets/team_13.jpg)

*Frame sheet 5.13. Rows 1–2: "Move the pen to the left" (RL lab) — Sim XR success in 25 s, we ran out of time (170 s). Rows 3–4: "Put the bottle on the table" (RL lab) — Sim XR ran out of time (230 s), we success (88 s). Under each row: wrist motion over the whole episode (dark bars = moving, flat grey line = still).*

**What the video shows.** "Move the pen to the left" (RL lab): grasps the pen at 8 s and drags it left with long still gaps: 25 s. We sat on the pen for 170 s (v10e solved this task). Its failure, "Put the bottle on the table" (RL lab): it lifted the bottle upright and held it in the air from 76 s to the 230 s limit without putting it down; we did it in 88 s.

> **What we take from this team**
>
> A stop-and-go policy still scores if the moves are right; ours is stop-and-go and often wrong.
>


### 5.14 14. Joki — 0.517

Board: total **0.517** (MolmoSpaces 0.533, RoboLab 0.500) against our 0.451 (0.495, 0.406): **+0.066**. Fourteenth: MS standard 37, but MS lab only 19.

![Figure 5.14. Joki (blue) against The Risers v10l (orange): episodes solved per s](figures/team_14.png)

*Figure 5.14. Joki (blue) against The Risers v10l (orange): episodes solved per set, the same tasks head to head, and the median time to a success.*

| Set | They solve | We solve | Both | Only them | Only us | Neither | their time / ours (both solved) |
|---|---|---|---|---|---|---|---|
| MS standard | 37/50 | 29/50 | 24 | **13** | 5 | 8 | 0.64 |
| MS lab | 19/55 | 23/55 | 11 | **8** | 12 | 24 | 0.90 |
| RL standard | 22/50 | 13/50 | 9 | **13** | 4 | 24 | 0.49 |
| RL lab | 23/55 | 20/55 | 14 | **9** | 6 | 26 | 0.95 |

| Measure | Them, MS | Us, MS | Them, RL (rough) | Us, RL (rough) |
|---|---|---|---|---|
| first motion (s) | 0.6 | 0.7 | 0.6 | 0.5 |
| move share of active time | 0.86 | 0.74 | 0.92 | 0.75 |
| pauses ≥ 0.5 s per minute | 6.0 | 11.2 | 1.0 | 10.1 |
| longest pause (s, median) | 1.1 | 1.2 | 0.7 | 1.3 |
| short stall length (ms) | 83 | 133 | 67 | 133 |
| rhythm: chunk beat (s) | 0.60 | 1.20 | 2.13 | 1.00 |
| time used on a success | 0.29 | 0.35 | 0.33 | 0.41 |
| time to a success (s, median) | 14 | 30 | 23 | 34 |

- **Where does it beat us?** It solves 43 tasks we fail and fails 27 we solve. Biggest gains by task type: MS std pick up (17/18 vs 12/18), RL lab pick and place (11/15 vs 7/15), MS std place next to (3/3 vs 0/3), RL std stack / reorient (5/7 vs 2/7). We do better on: MS lab slide (4/10 vs 7/10), MS lab pick and place (5/17 vs 7/17), RL lab two steps (1/3 vs 2/3).
- **How does it move?** In MolmoSpaces the arm moves 86% of its active time (us 74%), with 6.0 pauses ≥ 0.5 s per minute (us 11.2). 
- **Pauses and planning time.** First motion after 0.6 s (us 0.7 s); longest pause per episode 1.1 s (us 1.2 s); short stalls of 83 ms (us 133 ms); a regular beat of 0.60 s in 33% of episodes. 
- **Success and speed.** A success uses 29% of the time limit in MolmoSpaces (us 35%) and 33% in RoboLab (us 41%). 
- **How does it fail?** 109 failures of 210: kept trying 106, stop-and-go 3 (ours: kept trying 81, stop-and-go 44). 

![Frame sheet 5.14. Rows 1–2: "Put the cube then the banana in the bowl" (RL stand](figures/sheets/team_14.jpg)

*Frame sheet 5.14. Rows 1–2: "Put the cube then the banana in the bowl" (RL standard) — Joki success in 20 s, we fail (60 s). Rows 3–4: "Move the spoon to the right" (RL lab) — Joki ran out of time (220 s), we success (56 s). Under each row: wrist motion over the whole episode (dark bars = moving, flat grey line = still).*

**What the video shows.** "Put the cube then the banana in the bowl" (RL standard, 60 s limit): cube in at 10 s, banana at 16 s: 20 s, smooth. We hovered between the bowl and the banana for 60 s. Its failure, "Move the spoon to the right" (RL lab): it sat on the spoon with tiny movements for 220 s — exactly our pen failure; we slid the spoon in 56 s.

> **What we take from this team**
>
> Two-object RoboLab tasks with 60 s limits need speed.
>


### 5.15 15. frost444 — 0.514

Board: total **0.514** (MolmoSpaces 0.562, RoboLab 0.466) against our 0.451 (0.495, 0.406): **+0.063**. Fifteenth, with MS standard 33.

![Figure 5.15. frost444 (blue) against The Risers v10l (orange): episodes solved p](figures/team_15.png)

*Figure 5.15. frost444 (blue) against The Risers v10l (orange): episodes solved per set, the same tasks head to head, and the median time to a success.*

| Set | They solve | We solve | Both | Only them | Only us | Neither | their time / ours (both solved) |
|---|---|---|---|---|---|---|---|
| MS standard | 33/50 | 29/50 | 27 | **6** | 2 | 15 | 0.88 |
| MS lab | 26/55 | 23/55 | 16 | **10** | 7 | 22 | 1.03 |
| RL standard | 18/50 | 13/50 | 8 | **10** | 5 | 27 | 0.59 |
| RL lab | 22/55 | 20/55 | 14 | **8** | 6 | 27 | 0.81 |

| Measure | Them, MS | Us, MS | Them, RL (rough) | Us, RL (rough) |
|---|---|---|---|---|
| first motion (s) | 0.7 | 0.7 | 0.5 | 0.5 |
| move share of active time | 0.81 | 0.74 | 0.90 | 0.75 |
| pauses ≥ 0.5 s per minute | 5.7 | 11.2 | 2.3 | 10.1 |
| longest pause (s, median) | 0.9 | 1.2 | 0.7 | 1.3 |
| short stall length (ms) | 133 | 133 | 133 | 133 |
| rhythm: chunk beat (s) | 1.60 | 1.20 | 0.60 | 1.00 |
| time used on a success | 0.33 | 0.35 | 0.36 | 0.41 |
| time to a success (s, median) | 24 | 30 | 24 | 34 |

- **Where does it beat us?** It solves 34 tasks we fail and fails 20 we solve. Biggest gains by task type: MS std pick and place (14/18 vs 11/18), MS lab drawer (4/7 vs 2/7), MS lab pick and place (9/17 vs 7/17), RL std then / or (3/5 vs 1/5). We do better on: RL lab two steps (1/3 vs 2/3), MS lab slide (6/10 vs 7/10).
- **How does it move?** In MolmoSpaces the arm moves 81% of its active time (us 74%), with 5.7 pauses ≥ 0.5 s per minute (us 11.2). 
- **Pauses and planning time.** First motion after 0.7 s (us 0.7 s); longest pause per episode 0.9 s (us 1.2 s); short stalls of 133 ms (us 133 ms); a regular beat of 1.60 s in 45% of episodes. 
- **Success and speed.** A success uses 33% of the time limit in MolmoSpaces (us 35%) and 36% in RoboLab (us 41%). 
- **How does it fail?** 111 failures of 210: kept trying 90, stop-and-go 21 (ours: kept trying 81, stop-and-go 44). 

![Frame sheet 5.15. Rows 1–2: "Stack the left bowl on the right bowl" (RL standard](figures/sheets/team_15.jpg)

*Frame sheet 5.15. Rows 1–2: "Stack the left bowl on the right bowl" (RL standard) — frost444 success in 15 s, we fail (20 s). Rows 3–4: "Put the marker on the tray" (RL lab) — frost444 ran out of time (180 s), we success (20 s). Under each row: wrist motion over the whole episode (dark bars = moving, flat grey line = still).*

**What the video shows.** "Stack the left bowl on the right bowl" (RL standard, 20 s limit): done in 15 s. We reached the bowls by 6 s and were still nudging at the 20 s limit. Its failure, "Put the marker on the tray" (RL lab): it pushed the tray around instead of picking up the marker; we did it in 20 s.

> **What we take from this team**
>
> Some RoboLab standard limits are 20–40 s; with a third of every episode spent waiting, we cannot make them.
>


### 5.16 16. NovaFox — 0.503

Board: total **0.503** (MolmoSpaces 0.476, RoboLab 0.530) against our 0.451 (0.495, 0.406): **+0.053**. Sixteenth: smooth (95% moving, no pauses) but MS standard only 22.

![Figure 5.16. NovaFox (blue) against The Risers v10l (orange): episodes solved pe](figures/team_16.png)

*Figure 5.16. NovaFox (blue) against The Risers v10l (orange): episodes solved per set, the same tasks head to head, and the median time to a success.*

| Set | They solve | We solve | Both | Only them | Only us | Neither | their time / ours (both solved) |
|---|---|---|---|---|---|---|---|
| MS standard | 22/50 | 29/50 | 15 | **7** | 14 | 14 | 0.92 |
| MS lab | 28/55 | 23/55 | 18 | **10** | 5 | 22 | 0.69 |
| RL standard | 19/50 | 13/50 | 9 | **10** | 4 | 27 | 0.41 |
| RL lab | 28/55 | 20/55 | 15 | **13** | 5 | 22 | 0.90 |

| Measure | Them, MS | Us, MS | Them, RL (rough) | Us, RL (rough) |
|---|---|---|---|---|
| first motion (s) | 0.2 | 0.7 | 0.2 | 0.5 |
| move share of active time | 0.95 | 0.74 | 0.93 | 0.75 |
| pauses ≥ 0.5 s per minute | 0.0 | 11.2 | 0.0 | 10.1 |
| longest pause (s, median) | 0.0 | 1.2 | 0.0 | 1.3 |
| short stall length (ms) | 67 | 133 | 67 | 133 |
| rhythm: chunk beat (s) | 1.27 | 1.20 | 0.33 | 1.00 |
| time used on a success | 0.29 | 0.35 | 0.32 | 0.41 |
| time to a success (s, median) | 23 | 30 | 25 | 34 |

- **Where does it beat us?** It solves 40 tasks we fail and fails 28 we solve. Biggest gains by task type: MS lab pick and place (11/17 vs 7/17), RL lab take out (11/16 vs 7/16), RL std pick and place (8/12 vs 5/12), RL lab slide (7/9 vs 4/9). We do better on: MS std pick and place (7/18 vs 11/18), RL lab two steps (0/3 vs 2/3), MS std place (long description) (0/3 vs 2/3).
- **How does it move?** In MolmoSpaces the arm moves 95% of its active time (us 74%), with 0.0 pauses ≥ 0.5 s per minute (us 11.2). 
- **Pauses and planning time.** First motion after 0.2 s (us 0.7 s); longest pause per episode 0.0 s (us 1.2 s); short stalls of 67 ms (us 133 ms); a regular beat of 1.27 s in 21% of episodes. 
- **Success and speed.** A success uses 29% of the time limit in MolmoSpaces (us 35%) and 32% in RoboLab (us 41%). 
- **How does it fail?** 113 failures of 210: kept trying 100, stop-and-go 12, froze / gave up 1 (ours: kept trying 81, stop-and-go 44). 

![Frame sheet 5.16. Rows 1–2: "Take the pen out of the bowl and put it on the tabl](figures/sheets/team_16.jpg)

*Frame sheet 5.16. Rows 1–2: "Take the pen out of the bowl and put it on the table" (RL lab) — NovaFox success in 21 s, we ran out of time (170 s). Rows 3–4: "Put the green block in the box" (RL lab) — NovaFox ran out of time (190 s), we success (71 s). Under each row: wrist motion over the whole episode (dark bars = moving, flat grey line = still).*

**What the video shows.** "Take the pen out of the bowl and put it on the table" (RL lab): 21 s, smooth; ours: see team 5. Its failure, "Put the green block in the box" (RL lab): it hovered on the block for 130 s without lifting it; we did it in 71 s.

> **What we take from this team**
>
> Smooth motion alone is not enough: NovaFox, t and busy beavers are as smooth as the top 5 and rank 16–21.
>


### 5.17 17. t — 0.491

Board: total **0.491** (MolmoSpaces 0.438, RoboLab 0.544) against our 0.451 (0.495, 0.406): **+0.040**. Seventeenth: the smoothest arm of the board (99% moving) but MS standard only 18.

![Figure 5.17. t (blue) against The Risers v10l (orange): episodes solved per set,](figures/team_17.png)

*Figure 5.17. t (blue) against The Risers v10l (orange): episodes solved per set, the same tasks head to head, and the median time to a success.*

| Set | They solve | We solve | Both | Only them | Only us | Neither | their time / ours (both solved) |
|---|---|---|---|---|---|---|---|
| MS standard | 18/50 | 29/50 | 16 | **2** | 13 | 19 | 0.98 |
| MS lab | 28/55 | 23/55 | 16 | **12** | 7 | 20 | 0.83 |
| RL standard | 22/50 | 13/50 | 7 | **15** | 6 | 22 | 0.62 |
| RL lab | 28/55 | 20/55 | 14 | **14** | 6 | 21 | 0.78 |

| Measure | Them, MS | Us, MS | Them, RL (rough) | Us, RL (rough) |
|---|---|---|---|---|
| first motion (s) | 0.3 | 0.7 | 0.3 | 0.5 |
| move share of active time | 0.99 | 0.74 | 0.98 | 0.75 |
| pauses ≥ 0.5 s per minute | 0.0 | 11.2 | 0.0 | 10.1 |
| longest pause (s, median) | 0.0 | 1.2 | 0.0 | 1.3 |
| short stall length (ms) | 67 | 133 | 67 | 133 |
| rhythm: chunk beat (s) | 0.27 | 1.20 | 1.93 | 1.00 |
| time used on a success | 0.25 | 0.35 | 0.31 | 0.41 |
| time to a success (s, median) | 23 | 30 | 24 | 34 |

- **Where does it beat us?** It solves 43 tasks we fail and fails 32 we solve. Biggest gains by task type: MS lab pick and place (10/17 vs 7/17), RL std spatial (3/4 vs 0/4), RL lab pick and place (10/15 vs 7/15), RL lab take out (10/16 vs 7/16). We do better on: MS std pick up (8/18 vs 12/18), MS std pick and place (7/18 vs 11/18), MS lab slide (6/10 vs 7/10).
- **How does it move?** In MolmoSpaces the arm moves 99% of its active time (us 74%), with 0.0 pauses ≥ 0.5 s per minute (us 11.2). 
- **Pauses and planning time.** First motion after 0.3 s (us 0.7 s); longest pause per episode 0.0 s (us 1.2 s); short stalls of 67 ms (us 133 ms); a regular beat of 0.27 s in 42% of episodes. 
- **Success and speed.** A success uses 25% of the time limit in MolmoSpaces (us 35%) and 31% in RoboLab (us 41%). 
- **How does it fail?** 114 failures of 210: kept trying 111, stop-and-go 3 (ours: kept trying 81, stop-and-go 44). 

![Frame sheet 5.17. Rows 1–2: "Put the rubiks cube to the left of the bowl" (RL st](figures/sheets/team_17.jpg)

*Frame sheet 5.17. Rows 1–2: "Put the rubiks cube to the left of the bowl" (RL standard) — t success in 14 s, we fail (30 s). Rows 3–4: "Put the screwdriver on the table" (RL lab) — t ran out of time (200 s), we success (90 s). Under each row: wrist motion over the whole episode (dark bars = moving, flat grey line = still).*

**What the video shows.** "Put the rubiks cube to the left of the bowl" (RL standard, 30 s limit): 14 s. We were still hovering at the 30 s limit. Its failure, "Put the screwdriver on the table" (RL lab, the screwdriver lies on a tray): it picked it up and put it back on the tray again and again until 200 s; we did it in 90 s.

> **What we take from this team**
>
> Short RoboLab standard limits again.
>


### 5.18 18. Metric AI Lab — 0.489

Board: total **0.489** (MolmoSpaces 0.524, RoboLab 0.454) against our 0.451 (0.495, 0.406): **+0.038**. Eighteenth: even MolmoSpaces (27 and 28), weak RoboLab standard (16).

![Figure 5.18. Metric AI Lab (blue) against The Risers v10l (orange): episodes sol](figures/team_18.png)

*Figure 5.18. Metric AI Lab (blue) against The Risers v10l (orange): episodes solved per set, the same tasks head to head, and the median time to a success.*

| Set | They solve | We solve | Both | Only them | Only us | Neither | their time / ours (both solved) |
|---|---|---|---|---|---|---|---|
| MS standard | 27/50 | 29/50 | 21 | **6** | 8 | 15 | 1.06 |
| MS lab | 28/55 | 23/55 | 20 | **8** | 3 | 24 | 0.44 |
| RL standard | 16/50 | 13/50 | 9 | **7** | 4 | 30 | 0.72 |
| RL lab | 24/55 | 20/55 | 17 | **7** | 3 | 28 | 0.93 |

| Measure | Them, MS | Us, MS | Them, RL (rough) | Us, RL (rough) |
|---|---|---|---|---|
| first motion (s) | 0.3 | 0.7 | 0.3 | 0.5 |
| move share of active time | 0.80 | 0.74 | 0.83 | 0.75 |
| pauses ≥ 0.5 s per minute | 5.2 | 11.2 | 2.5 | 10.1 |
| longest pause (s, median) | 0.7 | 1.2 | 0.8 | 1.3 |
| short stall length (ms) | 133 | 133 | 133 | 133 |
| rhythm: chunk beat (s) | 1.07 | 1.20 | 1.27 | 1.00 |
| time used on a success | 0.27 | 0.35 | 0.31 | 0.41 |
| time to a success (s, median) | 21 | 30 | 39 | 34 |

- **Where does it beat us?** It solves 28 tasks we fail and fails 18 we solve. Biggest gains by task type: MS lab pick and place (9/17 vs 7/17), RL lab pick and place (9/15 vs 7/15), RL lab take out (9/16 vs 7/16), MS lab drawer (3/7 vs 2/7). We do better on: RL lab two steps (0/3 vs 2/3), RL std pick up (0/2 vs 1/2), MS std place (long description) (1/3 vs 2/3).
- **How does it move?** In MolmoSpaces the arm moves 80% of its active time (us 74%), with 5.2 pauses ≥ 0.5 s per minute (us 11.2). 
- **Pauses and planning time.** First motion after 0.3 s (us 0.7 s); longest pause per episode 0.7 s (us 1.2 s); short stalls of 133 ms (us 133 ms); a regular beat of 1.07 s in 50% of episodes. 
- **Success and speed.** A success uses 27% of the time limit in MolmoSpaces (us 35%) and 31% in RoboLab (us 41%). 
- **How does it fail?** 115 failures of 210: kept trying 99, stop-and-go 16 (ours: kept trying 81, stop-and-go 44). 

![Frame sheet 5.18. Rows 1–2: "Remove the lid from the pan" (MS lab) — Metric AI L](figures/sheets/team_18.jpg)

*Frame sheet 5.18. Rows 1–2: "Remove the lid from the pan" (MS lab) — Metric AI Lab success in 36 s, we fail (240 s). Rows 3–4: "Remove the marker from the glass and put it on the table" (RL lab) — Metric AI Lab ran out of time (110 s), we success (44 s). Under each row: wrist motion over the whole episode (dark bars = moving, flat grey line = still).*

**What the video shows.** "Remove the lid from the pan" (MS lab): grasps the knob at 12 s, lifts the lid off and sets it down: 36 s. Our arm went up after 40 s and hovered high for 200 s (v10e solved this task). Its failure, "Remove the marker from the glass and put it on the table" (RL lab): it pushed the glass around with the marker still in it until 110 s; we did it in 44 s.

> **What we take from this team**
>
> Another MolmoSpaces lab task that v10e solved and v10l lost to hovering.
>


### 5.19 19. RoboPerst — 0.485

Board: total **0.485** (MolmoSpaces 0.467, RoboLab 0.504) against our 0.451 (0.495, 0.406): **+0.034**. Nineteenth: MS standard 31, MS lab only 18.

![Figure 5.19. RoboPerst (blue) against The Risers v10l (orange): episodes solved ](figures/team_19.png)

*Figure 5.19. RoboPerst (blue) against The Risers v10l (orange): episodes solved per set, the same tasks head to head, and the median time to a success.*

| Set | They solve | We solve | Both | Only them | Only us | Neither | their time / ours (both solved) |
|---|---|---|---|---|---|---|---|
| MS standard | 31/50 | 29/50 | 22 | **9** | 7 | 12 | 0.89 |
| MS lab | 18/55 | 23/55 | 10 | **8** | 13 | 24 | 0.83 |
| RL standard | 21/50 | 13/50 | 7 | **14** | 6 | 23 | 0.80 |
| RL lab | 24/55 | 20/55 | 13 | **11** | 7 | 24 | 0.86 |

| Measure | Them, MS | Us, MS | Them, RL (rough) | Us, RL (rough) |
|---|---|---|---|---|
| first motion (s) | 0.5 | 0.7 | 0.7 | 0.5 |
| move share of active time | 0.83 | 0.74 | 0.92 | 0.75 |
| pauses ≥ 0.5 s per minute | 4.2 | 11.2 | 1.7 | 10.1 |
| longest pause (s, median) | 0.9 | 1.2 | 0.7 | 1.3 |
| short stall length (ms) | 133 | 133 | 67 | 133 |
| rhythm: chunk beat (s) | 1.13 | 1.20 | 2.53 | 1.00 |
| time used on a success | 0.40 | 0.35 | 0.31 | 0.41 |
| time to a success (s, median) | 20 | 30 | 25 | 34 |

- **Where does it beat us?** It solves 42 tasks we fail and fails 33 we solve. Biggest gains by task type: RL lab pick and place (10/15 vs 7/15), RL std pick and place (7/12 vs 5/12), RL std spatial (2/4 vs 0/4), RL std then / or (3/5 vs 1/5). We do better on: MS lab slide (3/10 vs 7/10), RL lab two steps (0/3 vs 2/3), MS lab drawer (0/7 vs 2/7).
- **How does it move?** In MolmoSpaces the arm moves 83% of its active time (us 74%), with 4.2 pauses ≥ 0.5 s per minute (us 11.2). 
- **Pauses and planning time.** First motion after 0.5 s (us 0.7 s); longest pause per episode 0.9 s (us 1.2 s); short stalls of 133 ms (us 133 ms); a regular beat of 1.13 s in 36% of episodes. 
- **Success and speed.** A success uses 40% of the time limit in MolmoSpaces (us 35%) and 31% in RoboLab (us 41%). 
- **How does it fail?** 116 failures of 210: kept trying 104, stop-and-go 12 (ours: kept trying 81, stop-and-go 44). 

![Frame sheet 5.19. Rows 1–2: "Put three (3) fruits on the plate" (RL standard) — ](figures/sheets/team_19.jpg)

*Frame sheet 5.19. Rows 1–2: "Put three (3) fruits on the plate" (RL standard) — RoboPerst success in 58 s, we fail (200 s). Rows 3–4: "Move the mug to the left" (RL lab) — RoboPerst ran out of time (120 s), we success (21 s). Under each row: wrist motion over the whole episode (dark bars = moving, flat grey line = still).*

**What the video shows.** "Put three (3) fruits on the plate" (RL standard, 200 s limit): one fruit about every 20 s: 58 s. We worked around the fruit bowl for the full 200 s in short stop-go moves and did not finish. Its failure, "Move the mug to the left" (RL lab): it knocked the mug over and pushed it the wrong way; we slid it in 21 s.

> **What we take from this team**
>
> Multi-object tasks reward a steady pace: one object every 20 s.
>


### 5.20 20. Sleem — 0.470

Board: total **0.470** (MolmoSpaces 0.505, RoboLab 0.435) against our 0.451 (0.495, 0.406): **+0.019**. Twentieth: very stop-and-go (15.3 pauses per minute, 66% moving), yet MS standard 30.

![Figure 5.20. Sleem (blue) against The Risers v10l (orange): episodes solved per ](figures/team_20.png)

*Figure 5.20. Sleem (blue) against The Risers v10l (orange): episodes solved per set, the same tasks head to head, and the median time to a success.*

| Set | They solve | We solve | Both | Only them | Only us | Neither | their time / ours (both solved) |
|---|---|---|---|---|---|---|---|
| MS standard | 30/50 | 29/50 | 23 | **7** | 6 | 14 | 0.91 |
| MS lab | 23/55 | 23/55 | 14 | **9** | 9 | 23 | 1.11 |
| RL standard | 18/50 | 13/50 | 7 | **11** | 6 | 26 | 0.79 |
| RL lab | 19/55 | 20/55 | 11 | **8** | 9 | 27 | 0.88 |

| Measure | Them, MS | Us, MS | Them, RL (rough) | Us, RL (rough) |
|---|---|---|---|---|
| first motion (s) | 0.0 | 0.7 | 1.4 | 0.5 |
| move share of active time | 0.66 | 0.74 | 0.70 | 0.75 |
| pauses ≥ 0.5 s per minute | 15.3 | 11.2 | 12.1 | 10.1 |
| longest pause (s, median) | 2.2 | 1.2 | 1.7 | 1.3 |
| short stall length (ms) | 133 | 133 | 133 | 133 |
| rhythm: chunk beat (s) | 1.60 | 1.20 | 0.33 | 1.00 |
| time used on a success | 0.36 | 0.35 | 0.36 | 0.41 |
| time to a success (s, median) | 23 | 30 | 25 | 34 |

- **Where does it beat us?** It solves 35 tasks we fail and fails 30 we solve. Biggest gains by task type: RL lab pick and place (11/15 vs 7/15), MS lab pick and place (9/17 vs 7/17), MS lab take out (8/15 vs 6/15), RL std several objects (6/20 vs 4/20). We do better on: RL lab take out (4/16 vs 7/16), RL lab two steps (0/3 vs 2/3), MS lab drawer (0/7 vs 2/7).
- **How does it move?** In MolmoSpaces the arm moves 66% of its active time (us 74%), with 15.3 pauses ≥ 0.5 s per minute (us 11.2). 
- **Pauses and planning time.** First motion after 0.0 s (us 0.7 s); longest pause per episode 2.2 s (us 1.2 s); short stalls of 133 ms (us 133 ms); a regular beat of 1.60 s in 6% of episodes. 
- **Success and speed.** A success uses 36% of the time limit in MolmoSpaces (us 35%) and 36% in RoboLab (us 41%). 
- **How does it fail?** 120 failures of 210: kept trying 63, stop-and-go 57 (ours: kept trying 81, stop-and-go 44). 

![Frame sheet 5.20. Rows 1–2: "Put the white mug in the center of the table." (RL ](figures/sheets/team_20.jpg)

*Frame sheet 5.20. Rows 1–2: "Put the white mug in the center of the table." (RL standard) — Sleem success in 12 s, we fail (30 s). Rows 3–4: "Place the cube on the table" (RL lab) — Sleem ran out of time (220 s), we success (19 s). Under each row: wrist motion over the whole episode (dark bars = moving, flat grey line = still).*

**What the video shows.** "Put the white mug in the center of the table." (RL standard, 30 s limit): quick bursts with short stops between them: 12 s. We grasped the mug at about 15 s and ran out the 30 s limit. Its failure, "Place the cube on the table" (RL lab, the cube lies on a plate): the arm stayed almost still above the plate for 220 s; we did it in 19 s.

> **What we take from this team**
>
> Short stops between fast moves cost little; long waits for the next actions cost a lot.
>


### 5.21 21. busy beavers — 0.455

Board: total **0.455** (MolmoSpaces 0.438, RoboLab 0.472) against our 0.451 (0.495, 0.406): **+0.004**. Twenty-first, 0.004 above us; smooth (94% moving).

![Figure 5.21. busy beavers (blue) against The Risers v10l (orange): episodes solv](figures/team_21.png)

*Figure 5.21. busy beavers (blue) against The Risers v10l (orange): episodes solved per set, the same tasks head to head, and the median time to a success.*

| Set | They solve | We solve | Both | Only them | Only us | Neither | their time / ours (both solved) |
|---|---|---|---|---|---|---|---|
| MS standard | 21/50 | 29/50 | 15 | **6** | 14 | 15 | 1.05 |
| MS lab | 25/55 | 23/55 | 11 | **14** | 12 | 18 | 1.10 |
| RL standard | 21/50 | 13/50 | 8 | **13** | 5 | 24 | 0.65 |
| RL lab | 23/55 | 20/55 | 12 | **11** | 8 | 24 | 0.97 |

| Measure | Them, MS | Us, MS | Them, RL (rough) | Us, RL (rough) |
|---|---|---|---|---|
| first motion (s) | 0.6 | 0.7 | 0.6 | 0.5 |
| move share of active time | 0.94 | 0.74 | 0.93 | 0.75 |
| pauses ≥ 0.5 s per minute | 0.5 | 11.2 | 1.3 | 10.1 |
| longest pause (s, median) | 0.5 | 1.2 | 0.6 | 1.3 |
| short stall length (ms) | 133 | 133 | 67 | 133 |
| rhythm: chunk beat (s) | 2.60 | 1.20 | 2.53 | 1.00 |
| time used on a success | 0.38 | 0.35 | 0.33 | 0.41 |
| time to a success (s, median) | 27 | 30 | 26 | 34 |

- **Where does it beat us?** It solves 44 tasks we fail and fails 39 we solve. Biggest gains by task type: MS lab take out (10/15 vs 6/15), RL std stack / reorient (5/7 vs 2/7), RL std spatial (2/4 vs 0/4), RL lab drawer (2/6 vs 0/6). We do better on: MS std pick up (8/18 vs 12/18), RL lab two steps (0/3 vs 2/3), MS lab drawer (0/7 vs 2/7).
- **How does it move?** In MolmoSpaces the arm moves 94% of its active time (us 74%), with 0.5 pauses ≥ 0.5 s per minute (us 11.2). 
- **Pauses and planning time.** First motion after 0.6 s (us 0.7 s); longest pause per episode 0.5 s (us 1.2 s); short stalls of 133 ms (us 133 ms); a regular beat of 2.60 s in 20% of episodes. 
- **Success and speed.** A success uses 38% of the time limit in MolmoSpaces (us 35%) and 33% in RoboLab (us 41%). 
- **How does it fail?** 120 failures of 210: kept trying 117, stop-and-go 3 (ours: kept trying 81, stop-and-go 44). 

![Frame sheet 5.21. Rows 1–2: "put the bowl in the grey bin" (RL standard) — busy ](figures/sheets/team_21.jpg)

*Frame sheet 5.21. Rows 1–2: "put the bowl in the grey bin" (RL standard) — busy beavers success in 13 s, we fail (60 s). Rows 3–4: "Pick up the toy and put it on the plate" (RL lab) — busy beavers ran out of time (60 s), we success (40 s). Under each row: wrist motion over the whole episode (dark bars = moving, flat grey line = still).*

**What the video shows.** "put the bowl in the grey bin" (RL standard): 13 s, like ratec. Its failure, "Pick up the toy and put it on the plate" (RL lab): it hovered on the toy for 40 s without a firm grasp; we did it in 40 s.

> **What we take from this team**
>
> The team just above us is not better on the lab sets; it beats us on RoboLab standard (21 vs 13).
>


## 6. How to improve our model

In order of value for the hidden re-run (top 10 qualify) and the finale (real robot only). Items 1–3 can be done before the 13 December close; item 4 is the only route to the top 5 and needs training time we may not have.

1. **Make v10h the final entry again** (not done yet; 4 submissions per day). It has no planner, FLUX on RoboLab standard (0.56–0.62 there) and FLUX with prefetch for the real robot. Expected about 0.53–0.54 — near the 0.547 line, so a coin flip for the top 10.
2. **Measure waiting in every test.** Our own number to beat is the robot's wait share (hold_sum_ms / episode): 0.15–0.18 for v10e, 0.31–0.54 for v10l. Test any change on a board-like slice (CUDA MPS at 25% of the GPU, two simulators at once), not on a whole L40S.
3. **Remove the remaining waits for π0.5** (v10e still waited 15–18% of every episode; the top 5 move 90% of the time): compute the next action chunk while the current one plays — as v10h already does for FLUX on the real robot — and drop the first stale actions of each new chunk. This is the change that the frame sheets argue for most: on 20–60 s limits our arm is often seconds short.
4. **A stronger lab policy** (the largest gap: 14 episodes in MS lab, 11 in RL lab against the top 5): fine-tune π0.5 on take-outs, lab pick-and-place and slides in MolmoSpaces-lab-like scenes. Stock π0.5 scores what we score, so routing between our models cannot close it. With four days left this is a stretch.
5. **Stay at the object after a miss.** v10l's commonest MolmoSpaces lab failure is the arm lifting away and hovering. Without the planner this happened less (v10e solved 5 of the tasks shown in section 5); keep the original task text in the prompt and re-check this in the next test.
6. **Keep what we are good at**: two-step drawer tasks, RL lab take-outs with tipping bowls, MolmoSpaces open and close. We solve 6 tasks that at most 5 others solve.

> **What not to do again**
>
> Do not add GPU work (a second large model, a planner) without a board-like compute test; do not trust a whole-GPU cloud test for timing; do not read a 2-of-20 difference in a small test as a gain (our identical code flips 4–10 tasks per set between board runs).
>


## 7. Limitations

- The RoboLab motion measure is rough (balanced accuracy 0.78, still-share correlation 0.17): the RoboLab arm rarely stops completely. Movement comparisons rely on MolmoSpaces.
- RoboLab standard gives part credit on the board; the replays show only full successes, so task-level RoboLab standard comparisons count full successes only.
- One run per team. Board runs are noisy: our identical code flips 4–10 tasks per set between runs, so a head-to-head difference of a few tasks for one team is within noise. Patterns over 21 teams are much more robust.
- "First motion" includes the arm settling at the start of some videos (several baselines show 0.0 s), so it is only an upper bound on the first decision time.
- The "exterior" video is the left or the right shoulder camera, varying per episode. Task matching and the frame sheets use both cameras; the exterior activity measure was not used for conclusions.
- The per-team video notes describe two episodes per team, picked by a fixed rule (a common task they win and we lose; a task they lose, preferably one we win). They may not be typical for that team.
- Failure modes are rules on the motion curve, not labels by a person.
- We cannot see other teams' models; statements about what a team runs are guesses from its scores.


## 8. How to run it again

All scripts are in the folder of this report (copied to GitHub under `reports/2026-12-09-competitor-analysis/scripts`). Order:

```
python3 fetch_board.py              # board rows of the final-entry board
python3 ../top10/fetch.py ...        # replays of the 26 rows -> replays/
python3 download_videos.py <SSD>/competition_videos_1209
                                     # 16,380 videos (curl, 4 at a time)
python3 calibrate.py                 # video vs our joint speeds
python3 own_holds.py v10e=<dir> v10l=<dir>   # our wait time per run
python3 extract_all.py <SSD>/competition_videos_1209 11
                                     # every episode, ~70 min, 11 workers
python3 analysis.py                  # team stats, head to head, tasks
python3 figures.py && python3 pick_sheets.py # figures, frame sheets
report_venv/bin/python report/make_report.py # this PDF and README.md
```

Python 3.12 with numpy 1.26, OpenCV 4.6 and matplotlib 3.6 (system); the report needs reportlab 5.1 (in `report_venv`). The measurement run uses 11 processes with one OpenCV thread each; with more threads the PC overloads (load average near 100).


## 9. Appendix


### 9.1 Tasks most teams solve and we fail

| Set | Task | type | solved by (of 21) | top 5 |
|---|---|---|---|---|
| RL lab | Take the pen out of the bowl and put it on the table | take out | 21 | 5/5 |
| RL lab | Put the cube in the bowl | pick and place | 20 | 5/5 |
| MS std | pick up the candle and place it on the gray bowl. | pick and place | 19 | 5/5 |
| MS lab | Put the bottle on the tray | pick and place | 19 | 4/5 |
| RL std | put the bowl in the grey bin | pick and place | 19 | 4/5 |
| MS std | pick up the smooth light blue dolphin. | pick up | 18 | 5/5 |
| RL std | Stack the yellow block on the red block | stack / reorient | 18 | 4/5 |
| RL lab | Remove the lemon from the bowl and put it on the table | take out | 18 | 5/5 |
| RL std | Put the cube then the banana in the bowl | then / or | 17 | 4/5 |
| RL lab | Move the pen to the right | slide | 17 | 4/5 |
| MS std | pick up the metallic sleek blade. | pick up | 16 | 5/5 |
| MS lab | Move the pan to the left | slide | 16 | 4/5 |
| MS lab | Put the banana in the basket | pick and place | 16 | 4/5 |
| MS lab | Remove the red cup from the box | take out | 16 | 5/5 |
| RL std | Put three (3) fruits on the plate | several objects | 16 | 5/5 |
| RL lab | Move the pen to the left | slide | 16 | 5/5 |
| RL lab | Put the green block in the bowl | pick and place | 16 | 5/5 |
| MS std | pick up the bottle and place it on the bowl. #1 | pick and place | 15 | 2/5 |
| MS lab | Move the box to the left | slide | 15 | 5/5 |
| MS lab | Take the pen out of the glass and put it on the table | take out | 15 | 5/5 |
| RL std | Stack the left bowl on the right bowl | stack / reorient | 15 | 3/5 |
| RL lab | Remove the marker from the box and place it on the table | take out | 15 | 3/5 |
| MS lab | Move the basket to the right | slide | 14 | 4/5 |
| MS lab | Place the cup on the notebook | pick and place | 14 | 5/5 |
| MS lab | Remove the lid from the pan | take out | 14 | 3/5 |
| RL std | Put the rubiks cube to the left of the bowl | spatial | 14 | 3/5 |
| RL lab | Put the yellow block in the blue cup | pick and place | 14 | 3/5 |
| MS std | pick up the tissue and place it on the bowl. | pick and place | 13 | 4/5 |
| RL std | Put the canned food in the grey bin | several objects | 13 | 3/5 |
| RL std | Put the white mug in the center of the table. | spatial | 13 | 2/5 |
| MS lab | Put the marker beside the mug | pick and place | 12 | 4/5 |
| MS lab | Put the yellow block in the blue cup | pick and place | 12 | 3/5 |
| MS lab | Remove the mug from the box and put it on the table | take out | 12 | 4/5 |
| RL std | Pick up the orange measuring cup | pick up | 12 | 3/5 |
| RL std | Put the red dishware in the grey bin | several objects | 12 | 3/5 |
| RL std | put the banana then the cube in the bowl | then / or | 12 | 4/5 |
| RL lab | Pick a block from the box and place it on the table | take out | 12 | 2/5 |
| RL lab | Pick up the cup and put it on the left side of the table | pick and place | 12 | 4/5 |
| RL lab | Put the marker inside the drawer | drawer | 12 | 2/5 |
| RL lab | Remove the lid from the pan | take out | 12 | 3/5 |


### 9.2 Tasks we solve that the fewest teams solve

| Set | Task | type | solved by (of 21) | top 5 |
|---|---|---|---|---|
| RL lab | Put the Lego in the open drawer and then close the drawer | two steps | 1 | 1/5 |
| MS std | pick up the colorful mosaic and place it on the bowl. | pick and place | 2 | 0/5 |
| RL std | Put all the red things in the grey bin | several objects | 3 | 0/5 |
| RL std | Stack the rubiks cubes in a tower | stack / reorient | 3 | 1/5 |
| MS lab | Remove the sponge from the drawer | drawer | 5 | 2/5 |
| RL std | Pack canned foods into the bin #1 | several objects | 5 | 4/5 |
| RL std | Put all the small plastic bottles in the square pail | several objects | 6 | 2/5 |
| MS std | pick up the micrometer. | pick up | 7 | 3/5 |
| MS std | pick up the red apple. | pick up | 7 | 2/5 |
| RL lab | Put the bottle on the table | take out | 8 | 2/5 |
| MS std | open the wooden table. | open | 9 | 4/5 |
| RL std | Pick up a fruit | pick up | 9 | 1/5 |
| RL std | Put the lizard away in the bin | pick and place | 10 | 3/5 |
| MS lab | Move the toy to the left | slide | 11 | 5/5 |
| RL lab | Pick up the pen from the cup and put it on the table, then move the cup | two steps | 11 | 3/5 |


### 9.3 Note on how this report was made

The analysis, scripts, figures and text were produced with the help of an AI assistant (Claude, Anthropic) working in our repository, from data downloaded from the competition platform. Observations about the videos come from frame sheets that were looked at one by one; numbers come from the scripts listed in section 8. Mistakes are possible: the per-team notes describe one or two episodes each, which may not be typical for that team.
