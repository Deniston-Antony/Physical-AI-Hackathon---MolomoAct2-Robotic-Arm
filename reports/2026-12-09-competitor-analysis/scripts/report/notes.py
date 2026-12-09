"""Report text that is not a plain number: explanations, and what the frame sheets show (looked at one by one).
Numbers quoted here were read from results/*.json when the text was written (9 Dec 2026)."""

WHY_SHORT = ('The robot waited 2–4 times longer for each next action in all four sets (share of the episode spent '
             'waiting: 0.15–0.18 for v10e → 0.31–0.54 for v10l). The planner, a 4B model on the same quarter-of-a-GPU '
             'slice, takes compute from π0.5 and v3. FLUX was also taken off RoboLab standard (section 2).')

FIRST_STEP = ('Make <b>v10h</b> (0.541, 5 Dec) the final entry again before 13 Dec 23:59 UTC: today it would rank '
              'about 11th (10th is 0.547). v8 (0.552) cannot be resubmitted as it is, because it routes on the rig '
              'descriptor that the board stopped sending on 2 Dec. Not submitted yet: it is the team\'s decision (4 submissions per day).')

WHY_LONG = ('Why would a planner that is switched off for MolmoSpaces standard slow MolmoSpaces standard down? '
            'Because the board runs the MolmoSpaces and RoboLab sessions <b>at the same time</b> against our one '
            'container on one GPU slice. While v3 drives a MolmoSpaces standard episode, π0.5 and the planner '
            'are serving RoboLab and MolmoSpaces lab episodes in parallel. Each planner decision is a 4-billion-'
            'parameter model reading two camera images and writing text: several seconds of GPU work on a whole '
            'L40S (4.4 s measured), more on a quarter of an RTX PRO 6000. During that time the GPU is busy, the '
            'next action chunk of π0.5 or v3 is late, and the robot stands still. The wait grew most in MolmoSpaces '
            'lab (0.18 → 0.54 of the episode), where the planner is on and the tasks are long. In total v10l solved '
            '16 fewer episodes than v10e (101 → 85 of 210).')

TEST_MISSED = ('Our 4×10 cloud test ran on a whole NVIDIA L40S. The board gives each submission a <b>1g.24gb MIG '
               'slice</b> of an RTX PRO 6000: the same 24 GB of memory, but only about a quarter of the compute, '
               'and both simulators at once. On a whole GPU the planner ran beside π0.5 without slowing it. '
               'Lesson: test any change that adds GPU work under the board\'s compute, not just its memory — for '
               'example by limiting the test GPU with CUDA MPS (CUDA_MPS_ACTIVE_THREAD_PERCENTAGE=25) or renting a '
               'MIG slice — and run two sessions at once, as the board does.')


# ---- numbers used in the text below, read from the results ------------------------------------------------------
import json as _json  # noqa: E402
import statistics as _st  # noqa: E402
from pathlib import Path as _P  # noqa: E402

_R = _P(__file__).resolve().parent.parent / 'results'
_ts = _json.load(open(_R / 'team_stats.json'))
_tasks = _json.load(open(_R / 'tasks.json'))
_US = 'd2504d'
_EV = ['molmo.stage_2', 'molmo.lab_v5', 'robolab.stage_2', 'robolab.lab_v5']
_rk = sorted([v | {'tag': k} for k, v in _ts.items() if not v['baseline']], key=lambda v: v['rank'])
_top5 = [t for t in _rk if t['rank'] <= 5]
_above = [t for t in _rk if t['tag'] != _US]
_u = _ts[_US]


def _med(xs):
    xs = [x for x in xs if x is not None]
    return _st.median(xs)


def _t5(ev):
    return sum(t['sets'][ev]['success'] for t in _top5) / 5


def _spear(a, b):
    ra = {i: r for r, i in enumerate(sorted(range(len(a)), key=lambda i: a[i]))}
    rb = {i: r for r, i in enumerate(sorted(range(len(b)), key=lambda i: b[i]))}
    n = len(a)
    ma, mb = (n - 1) / 2, (n - 1) / 2
    num = sum((ra[i] - ma) * (rb[i] - mb) for i in range(n))
    den = (sum((ra[i] - ma) ** 2 for i in range(n)) * sum((rb[i] - mb) ** 2 for i in range(n))) ** 0.5
    return num / den


_lost = [x for x in _tasks if x['us'] != 'Success']
N_EASY_LOST = sum(1 for x in _lost if x['solved_by'] >= 15)
N_VERY_EASY_LOST = sum(1 for x in _lost if x['solved_by'] >= 18)
MS = {k: (_med([t['ms_all'][k] for t in _top5]), _med([t['ms_all'][k] for t in _above]), _u['ms_all'][k])
      for k in ['move_share', 'pauses_per_min', 'pause_max_s', 'time_used_share', 'time_to_success_s', 'first_move_s']}
RL = {k: (_med([t['rl_all'][k] for t in _top5]), _med([t['rl_all'][k] for t in _above]), _u['rl_all'][k])
      for k in ['time_used_share', 'time_to_success_s', 'first_move_s']}
_pi = [v for v in _ts.values() if v['name'] == 'pi0.5'][0]
_fm = {}
for t in _above:
    for k, v in t['all']['fail_modes'].items():
        _fm[k] = _fm.get(k, 0) + v
_nf = sum(_fm.values())
SET_CORR = {ev: _spear([t['sets'][ev]['success'] for t in _rk], [t['total'] for t in _rk]) for ev in _EV}
GAP = {ev: (_t5(ev), _u['sets'][ev]['success']) for ev in _EV}

# planner log of our v10l board run (board_downloads_1209/v10l/*/policy.log, 1,465 decisions)
PLANNER = {'decisions': 1465, 'tasks': 136, 'median_s': 6.14, 'p10_s': 5.18, 'p90_s': 8.64, 'max_s': 14.58,
           'test_s': 4.4, 'away_tasks': 12}
FLIPS = {'molmo.stage_2': (6, 4), 'molmo.lab_v5': (11, 5), 'robolab.stage_2': (7, 4), 'robolab.lab_v5': (8, 4)}

# ---- short answers (section 1) --------------------------------------------------------------------------------------
WHERE_SHORT = (f'In every set, most in the two lab sets and RoboLab standard. The top 5 solve on average '
               f'{GAP["molmo.lab_v5"][0]:.1f} vs our {GAP["molmo.lab_v5"][1]} (MS lab), {GAP["robolab.lab_v5"][0]:.1f} '
               f'vs {GAP["robolab.lab_v5"][1]} (RL lab), {GAP["robolab.stage_2"][0]:.1f} vs {GAP["robolab.stage_2"][1]} '
               f'(RL standard) and {GAP["molmo.stage_2"][0]:.1f} vs {GAP["molmo.stage_2"][1]} (MS standard). '
               f'{N_EASY_LOST} tasks we fail are solved by 15 or more of the 21 teams (section 4.4).')
MOVE_SHORT = (f'In MolmoSpaces the top 5 keep the arm moving {MS["move_share"][0]:.0%} of their working time with '
              f'{MS["pauses_per_min"][0]:.1f} pauses (≥ 0.5 s) per minute; we move {MS["move_share"][2]:.0%} with '
              f'{MS["pauses_per_min"][2]:.1f} (stock π0.5 alone: {_pi["ms_all"]["move_share"]:.0%} and '
              f'{_pi["ms_all"]["pauses_per_min"]:.1f}). A success takes them {MS["time_used_share"][0]:.0%} of the time '
              f'limit, us {MS["time_used_share"][2]:.0%}. Start-up is not the difference: every team moves within 2 s.')
FAIL_SHORT = (f'Nobody gives up: {_fm.get("kept trying", 0) / _nf:.0%} of the 21 teams\' failures keep moving to the time '
              f'limit (wrong grasp, object knocked over, wrong order). {_u["all"]["fail_modes"].get("stop-and-go", 0)} '
              f'of our {sum(_u["all"]["fail_modes"].values())} failures are stop-and-go (MS lab: '
              f'{_u["sets"]["molmo.lab_v5"]["fail_modes"].get("stop-and-go", 0)} of '
              f'{sum(_u["sets"]["molmo.lab_v5"]["fail_modes"].values())}), and v10l often lifts the arm away from the '
              f'object and hovers there.')

KEY_FINDINGS = [
    '<b>The planner cost us about 0.08</b> (v10e 0.530 → v10l 0.451). With the same two models, v10l solved 16 fewer episodes than v10e '
    '(101 → 85). On the board each planner decision took a median 6.1 s (4.4 s in our test), decisions queued '
    'behind each other, and the robot\'s waiting time rose from 15–18% to 31–54% of every episode.',
    '<b>v10h would be about 11th today</b> (0.541; 10th is 0.547). That is within run-to-run noise of the cut, so '
    'resubmitting it is necessary but not enough to be safe in the hidden re-run.',
    f'<b>The teams above us are not faster to start; they are faster to finish.</b> They keep the arm moving '
    f'({MS["move_share"][0]:.0%} vs {MS["move_share"][2]:.0%}), finish a success in a quarter of the limit, and solve '
    f'the common tasks reliably: {N_VERY_EASY_LOST} tasks that 18 or more of the 21 teams solve, we fail.',
    '<b>The skill gap is in the lab sets and multi-object RoboLab tasks</b>: take-outs (both labs), lab pick-and-place '
    'and slides, RoboLab "several objects" and "then/or". Stock π0.5 scores what we score on the labs, so routing '
    'cannot close this; a stronger lab policy can.',
    '<b>The teams above us fail in the same ways we do, only less often</b>: objects knocked over, re-grasping '
    'without letting go, sitting on thin objects (pens, spoons), two-step tasks in the wrong order.',
    '<b>Our own strengths are real</b>: we solve 6 tasks that at most 5 other teams solve (e.g. "put the Lego in '
    'the open drawer and then close the drawer": 1 other team).',
]

WHY_PLANNER_LOG = (
    'The policy log of the board run confirms it. Both simulators really share one container: the MolmoSpaces lab log '
    f'also has RoboLab tasks in it. The planner made {PLANNER["decisions"]:,} decisions for {PLANNER["tasks"]} '
    f'tasks; one decision took a median {PLANNER["median_s"]:.1f} s (10–90%: {PLANNER["p10_s"]:.1f}–'
    f'{PLANNER["p90_s"]:.1f} s, longest {PLANNER["max_s"]:.1f} s) against {PLANNER["test_s"]:.1f} s on the L40S. The '
    'planner answers one session at a time, so with up to 12 sessions running, each episode got a new instruction '
    'only every 60–80 s of wall time — far from the intended 10 s. Some instructions were wrong for the moment: for '
    '"Put the banana in the basket" the second instruction was "drop the banana into the basket" while the banana was '
    f'still on the table; in {PLANNER["away_tasks"]} tasks it said "task complete" or "move away from the table". '
    'In the video (figure 4.9 and the frame sheet of team 2) our arm then goes to the basket and hovers there.')

# ---- ten questions (section 4) --------------------------------------------------------------------------------------
_lim = {}
for x in _tasks:
    _lim.setdefault(x['eval'], []).append(x['limit_s'])
_easy = sorted([x for x in _lost if x['solved_by'] >= 18], key=lambda x: -x['solved_by'])

QUESTIONS = [
    {'q': 'Q1. Who solves what, and where is our gap?', 'body': [
        ('fig', 'board', 'Figure 4.1. The board of final entries (9 Dec 2026). The dashed line is 10th place (0.547), '
                         'the finalist cut if the hidden re-run ranks like the board.', 0.9),
        ('fig', 'heatmap', 'Figure 4.2. Episodes solved per test set for every team above us, us and the four '
                           'baselines (from the replays: full successes).', 0.85),
        ('p', 'Every one of the 21 teams above us beats our MolmoSpaces lab (23/55) except RoboPerst (18), Joki '
              '(19) and Sleem (23, equal), and every one beats our RoboLab standard (13/50, the lowest of the 22). Our MolmoSpaces standard '
              '(29/50, v3) is mid-table. The top 5 are strong almost everywhere; teams 6–21 usually have one weak set. '
              'jlamperez (10th) has the board\'s best RL lab and third-best MS lab but only 12/50 in MS standard — one '
              'lab-strong model everywhere.'),
    ]},
    {'q': 'Q2. Which test sets decide the ranking?', 'body': [
        ('p', 'Rank correlation between each set\'s successes and the total, over the 22 ranked teams: '
              + ', '.join(f'{k} {SET_CORR[e]:+.2f}' for k, e in [('MS standard', 'molmo.stage_2'),
                                                                   ('MS lab', 'molmo.lab_v5'),
                                                                   ('RL standard', 'robolab.stage_2'),
                                                                   ('RL lab', 'robolab.lab_v5')])
              + '. One lab episode is worth 1/105 of a simulator score, i.e. about 0.0048 of the total; the 10th '
                'place (0.547) is 0.096 above us, about 20 more successes.'),
        ('table', [['Set', 'Top 5 (mean solved)', 'The Risers v10l', 'Gap', 'Time limits (s)']] +
         [[n, f'{GAP[e][0]:.1f}', GAP[e][1], f'{GAP[e][0] - GAP[e][1]:.1f}',
           f'{min(_lim[e]):.0f}–{max(_lim[e]):.0f} (median {_st.median(_lim[e]):.0f})']
          for n, e in [('MS standard', 'molmo.stage_2'), ('MS lab', 'molmo.lab_v5'),
                       ('RL standard', 'robolab.stage_2'), ('RL lab', 'robolab.lab_v5')]],
         [0.2, 0.2, 0.18, 0.12, 0.3]),
    ]},
    {'q': 'Q3. Which task types make the difference?', 'body': [
        ('fig', 'types', 'Figure 4.3. Share solved by task type, ranks 1–5, ranks 6–21 and us. Per set, the type '
                         'with the biggest gap to the top 5 is on top.'),
        ('bullets', [
            '<b>Take-outs</b> ("remove / take X out of Y") are the largest gap in both lab sets: the top 5 solve '
            '11.4 of 15 in MS lab (we 6) and 11.0 of 16 in RL lab (we 7).',
            '<b>Lab pick-and-place</b>: 10.8 of 17 (MS lab, we 7) and 10.6 of 15 (RL lab, we 7).',
            '<b>Slides</b> ("move X to the left/right"): 9.4 of 10 in MS lab (we 7); in RoboLab lab our arm sits on '
            'thin objects (pens, spoons) without moving them.',
            '<b>RoboLab standard</b>: "several objects" (7.2 of 20, we 4), "then / or" (3.8 of 5, we 1) and stacks '
            '(3.8 of 7, we 2) — multi-step tasks with 60–240 s limits where speed decides.',
            '<b>Not a gap</b>: MolmoSpaces open/close and long descriptions (we match the top 5), RoboLab lab '
            'two-step tasks (we solve 2 of 3, the top 5 average 1.0).']),
    ]},
    {'q': 'Q4. Are the tasks we lose hard ones?', 'body': [
        ('fig', 'difficulty', 'Figure 4.4. Tasks grouped by how many of the 21 teams solve them; orange = we solved '
                              'it, grey = we failed. The number above a bar counts our failures in that group.'),
        ('p', f'No: {N_EASY_LOST} tasks we fail are solved by 15 or more of the 21 teams, {N_VERY_EASY_LOST} by 18 or '
              f'more, and "Take the pen out of the bowl and put it on the table" (RL lab) by all 21. Winning back only '
              f'these {N_EASY_LOST} would add about 0.1 and put us in the top 10. The {N_VERY_EASY_LOST} most common '
              'ones:'),
        ('table', [['Set', 'Task', 'Solved by (of 21)']] +
         [[{'molmo.stage_2': 'MS std', 'molmo.lab_v5': 'MS lab', 'robolab.stage_2': 'RL std',
            'robolab.lab_v5': 'RL lab'}[x['eval']], x['id'], x['solved_by']] for x in _easy],
         [0.12, 0.70, 0.18]),
    ]},
    {'q': 'Q5. How fast does a winner finish?', 'body': [
        ('table', [['Measure (median over teams)', 'Top 5', 'All 21 above us', 'The Risers'],
                   ['MolmoSpaces: time to a success', f'{MS["time_to_success_s"][0]:.0f} s',
                    f'{MS["time_to_success_s"][1]:.0f} s', f'{MS["time_to_success_s"][2]:.0f} s'],
                   ['MolmoSpaces: share of the time limit used', f'{MS["time_used_share"][0]:.0%}',
                    f'{MS["time_used_share"][1]:.0%}', f'{MS["time_used_share"][2]:.0%}'],
                   ['RoboLab: time to a success', f'{RL["time_to_success_s"][0]:.0f} s',
                    f'{RL["time_to_success_s"][1]:.0f} s', f'{RL["time_to_success_s"][2]:.0f} s'],
                   ['RoboLab: share of the time limit used', f'{RL["time_used_share"][0]:.0%}',
                    f'{RL["time_used_share"][1]:.0%}', f'{RL["time_used_share"][2]:.0%}']],
         [0.46, 0.16, 0.2, 0.18]),
        ('p', 'Winners finish a success in about a quarter of the time limit; we use over a third in MolmoSpaces and '
              '41% in RoboLab. That matters most where limits are short: MolmoSpaces standard (20–45 s) and RoboLab '
              'standard (most 60 s; some 20–40 s). Several frame sheets in section 5 show our arm carrying the '
              'object toward the goal when the limit hits (candle onto the bowl, lemon out of the bowl, mug to the '
              'centre). Running out of time in RoboLab lab: us 21 of 55, the top 5 on average 12.8.'),
    ]},
    {'q': 'Q6. Planning time: how long until the arm moves, and how long are the waits?', 'body': [
        ('p', f'<b>Start-up</b> is short for everyone: the first arm motion comes after a median '
              f'{MS["first_move_s"][0]:.1f} s for the top 5 and {MS["first_move_s"][2]:.1f} s for us (MolmoSpaces), '
              'under 2 s for every team. (Some videos start with the arm settling, so this is an upper bound on the '
              'policy\'s first decision.)'),
        ('p', f'<b>Waits during the episode</b> are where we lose. Our longest pause per episode is '
              f'{MS["pause_max_s"][2]:.1f} s (median, MolmoSpaces) against {MS["pause_max_s"][0]:.1f} s for the top 5; '
              'the platform measured our robot waiting 31–54% of each episode in v10l (section 2). The rhythm '
              'measure finds a regular stop-go beat of 0.5–1.1 s in the top 5 (one action chunk), 1.2 s for us.'),
        ('p', '<b>The planner\'s own time</b>: a median 6.1 s per decision on the board, one session at a time, so '
              'each episode\'s instruction was renewed only every 60–80 s. A planner that slow can only help with '
              'tasks that take minutes, and it slows everything else down.'),
    ]},
    {'q': 'Q7. Smooth or stop-and-go?', 'body': [
        ('fig', 'measures', 'Figure 4.5. Each team\'s MolmoSpaces success against four movement measures (one dot per '
                            'team). Rank correlations are over the 22 ranked teams.'),
        ('p', 'All of the top 5 are smooth (90–95% of the active time moving, at most 2 pauses per minute). But '
              'smoothness alone does not make a team good: NovaFox, t and busy beavers are as smooth and rank 16–21, '
              'while Mario Gemoll (8th) and Sim XR (13th) are as stop-and-go as we are. Smooth motion is necessary for '
              'the short time limits, not sufficient: the right grasp matters more.'),
        ('table_profile', 'ms_all'),
        ('p', 'Table: MolmoSpaces movement profile of every row (both MolmoSpaces sets, 105 episodes each). '
              '"Stall" = median length of the short stops (≤ 0.4 s) between action chunks; "rhythm" = the strongest '
              'stop-go period.'),
    ]},
    {'q': 'Q8. How do they fail?', 'body': [
        ('table_fail', ),
        ('p', f'{_fm.get("kept trying", 0) / _nf:.0%} of the failures of the 21 teams "keep trying": the arm moves '
              'until the limit. Only one failure of all 21 teams is a freeze. From the frame sheets, the typical '
              'ways the teams above us fail are: knocking the object over and not recovering (Natural Intelligence, '
              'RoboPerst, Lev Kozlov), grasping the container instead of the object (Mario Gemoll), placing on the '
              'rim and re-adjusting forever (Chans, Loop, JL_W), holding the object in the air without putting it '
              'down (Sim XR), sitting on a thin object (Joki), and doing a two-step task in the wrong order '
              '(jlamperez and IComeForFood both closed the drawer before putting the Lego in).'),
    ]},
    {'q': 'Q9. How do they win?', 'body': [
        ('fig', str(_P(__file__).resolve().parent / 'figures' / 'sheets' / 'overview_1.jpg'),
         'Figure 4.6. "Take the pen out of the bowl and put it on the table" (RL lab), solved by all 21 teams above '
         'us. Ranks 1–3 grasp the pen within 5–10 s, lift it out and drop it: 13–37 s. We had it out of the bowl only '
         'after about 85 s; the planner then said "Retract the arm from the table" and "move away from the table", '
         'the arm hovered above the scene, and the episode was not counted as solved.'),
        ('fig', str(_P(__file__).resolve().parent / 'figures' / 'sheets' / 'overview_2.jpg'),
         'Figure 4.7. "pick up the candle and place it on the gray bowl." (MS standard, 40 s limit, v3), solved by 19 '
         'of 21. The top 3 finish in 15–31 s. Our v3 does the right thing but slowly, in short stop-go bursts, and is '
         'still carrying the candle over the bowl when the limit hits.'),
        ('fig', str(_P(__file__).resolve().parent / 'figures' / 'sheets' / 'overview_3.jpg'),
         'Figure 4.8. "Put the bottle on the tray" (MS lab), solved by 19 of 21 (and by our v10e). The leader takes '
         '154 s but never stops working on the bottle; ratec does it in 21 s. Our v10l misses the first grasp at '
         '40 s, then lifts the arm high and hovers there until the limit.'),
        ('fig', 'timeline_banana', 'Figure 4.9. Wrist motion over time on "Put the banana in the basket" (MS lab): the '
                                   'leader in 24 s of continuous motion; our v10l in 242 s of short spikes with '
                                   'still gaps between them.'),
        ('p', 'The winning pattern is the same in almost every sheet: go straight to the object (3–8 s), grasp on the '
              'first try, carry and release in one continuous motion, done in 11–40 s. When the first grasp fails '
              '(the leader on the bottle), the good policies stay at the object and try again at once.'),
    ]},
    {'q': 'Q10. What can we copy?', 'body': [
        ('bullets', [
            '<b>No waiting</b>: the next actions must be ready when the current ones run out (all top-5 teams move '
            '≥ 90% of the time on the same quarter-GPU slice).',
            '<b>Stay at the object after a miss</b>: our v10l lifts away and hovers; the good policies re-grasp at once.',
            '<b>Lift-and-place for "move" tasks</b> (Chans) instead of pushing thin objects.',
            '<b>A lab-trained policy</b>: the lab sets are where the top 5 gain 14 (MS lab) and 11 (RL lab) episodes '
            'on us; stock π0.5 scores what we score there.',
            '<b>Speed on RoboLab standard</b>: short limits; FLUX (v10h) scored 0.56–0.62 there against π0.5\'s '
            '0.45–0.52.']),
    ]},
]

# ---- per team (section 5): what the two frame-sheet tasks show -------------------------------------------------------
TEAM = {
    1: {'intro': 'The leader, with the best MolmoSpaces lab of the board (45/55) — beyond any public model we tested, '
                 'so probably a policy trained for MolmoSpaces.',
        'video': 'On "Put the bottle on the tray" it is not fast (154 s), but it never leaves the bottle: it grasps it '
                 'by 25 s, the bottle tips over at the tray edge, and it re-grasps and pushes until the bottle lies on '
                 'the tray. Our v10l reached the bottle at 40 s, closed the gripper beside it, then lifted the arm high '
                 'and hovered for the remaining 160 s (v10e solved this task). Its failure, "Remove the bottle from the '
                 'bowl and put it on the table" (RL lab): bowl and bottle tipped together and it nudged them for the '
                 'whole 150 s; we pulled the bottle out and set it down in 99 s.',
        'take': 'Persistence at the object: after a bad grasp it tries again at once, close to the object. Our arm '
                'drifts away after a miss.'},
    2: {'intro': 'Second, with the best RoboLab standard of the board (29/50) and 44/55 in MS lab: strong in all four '
                 'sets.',
        'video': '"Put the banana in the basket" (MS lab): straight to the banana, grasp at 8 s, over the basket at '
                 '12 s, done in 23 s in one smooth motion. Ours went to the basket first (the planner\'s second '
                 'instruction was "drop the banana into the basket" while the banana was still on the table) and then '
                 'hovered above the basket until 242 s. Its failure, "Move the box to the left" (RL lab): it grabbed '
                 'the box wall, tipped the box over and pushed it out of view; we slid the box left in 73 s.',
        'take': 'One clean reach–grasp–carry with no detours. An instruction for the next step, given before the '
                'current step is done, costs more than it helps.'},
    3: {'intro': 'Third and even across the sets (35, 30, 28, 30), with the second-best RoboLab standard.',
        'video': '"put the bowl in the grey bin" (RL standard, 60 s limit): rim grasp at 4 s, lift, drop into the bin: '
                 '11 s. We hovered over the bowl and nudged it for the whole 60 s without lifting it. Its failure, '
                 '"Put the bottle on the table" (RL lab, the bottle lies on a plate): it lifted the bottle and put it '
                 'back on the plate several times until the limit; we did it in 88 s.',
        'take': 'Decisive, fast grasps on RoboLab standard, where limits are short. Our 13/50 there is the lowest of the '
                '22 ranked teams.'},
    4: {'intro': 'Fourth: strong MolmoSpaces (34 and 35) and RL lab 29.',
        'video': '"Move the pan to the left" (MS lab): reaches the pan at 7 s, lifts it by the rim at 14 s and puts it '
                 'down to the left: 22 s. Our arm hovered over the pan for 200 s, touching it but never moving it (v10e '
                 'solved this task). Its failure, "Pick up the cup and put it on the plate" (RL lab): the cup ended on '
                 'the plate rim at 50 s and it kept adjusting until the limit; we placed it in 28 s.',
        'take': 'Lifting and placing for a "move" task instead of pushing it.'},
    5: {'intro': 'Fifth, with the best MolmoSpaces standard of the board (38/50, with Mario Gemoll) and the smoothest '
                 'motion of the top 5 (95% moving, no pauses ≥ 0.5 s per minute in median).',
        'video': '"Take the pen out of the bowl and put it on the table" (RL lab, solved by all 21 teams): grasps the '
                 'pen at 7.5 s, pulls it out at 10 s and drops it on the table: 15 s. We had the pen out only after '
                 'about 85 s; then the planner said "Retract the arm from the table" and the arm hovered until the 170 s '
                 'limit without the episode being counted as solved. Its failure, "Put the mug on the plate" (RL lab): '
                 'it knocked the mug over onto the plate rim at 10 s and never recovered; we placed it in 25 s.',
        'take': 'Continuous motion with no visible stops is possible on the same quarter-GPU slice.'},
    6: {'intro': 'Sixth, with RL lab 33/55 (fourth best). It pauses more than the top 5 (8.2 per minute in '
                 'MolmoSpaces) and is still well above us.',
        'video': '"Put the cube in the bowl" (RL lab): grasp at 9 s, carry, drop into the bowl: 26 s. We brought the '
                 'cube to the bowl at 30 s, but it ended on the rim, outside, and the arm hovered until the 60 s limit. '
                 'Its failure, "Place the green block onto the tray" (RL lab): it pressed the block at the tray, lost it '
                 'at about 100 s and wandered; we got it onto the tray at 220 s.',
        'take': 'Pauses alone do not sink a team: LSD stops often, but its grasps are reliable.'},
    7: {'intro': 'Seventh: strong RoboLab standard (27/50), weak RL lab (22).',
        'video': '"Stack the yellow block on the red block" (RL standard, cluttered table): picks the yellow block at '
                 '9 s and stacks it at 22 s: 27 s. We hovered in the clutter with small jerks for the whole 60 s. Its '
                 'failure, "Put the screwdriver on the tray" (RL lab): it pushed the screwdriver to the tray edge by '
                 '70 s and kept pressing it there; we grasped it and placed it in 29 s.',
        'take': 'It picks the right object in clutter at once.'},
    8: {'intro': 'Eighth, with 38/50 on MolmoSpaces standard (joint best) although its motion is as stop-and-go as ours '
                 '(10.3 pauses per minute).',
        'video': '"pick up the candle and place it on the gray bowl." (MS standard, 40 s limit, solved by 19 of 21): '
                 'grasp at 8 s, over the bowl at 13 s: 16 s. Our v3 reached the candle only at 20 s and was carrying it '
                 'over the bowl when the 40 s limit hit. Its failure, "Take the Rubik\'s cube out of the bowl and put it '
                 'on the table" (RL lab): it grasped the bowl instead of the cube and dragged it around for 120 s; we did '
                 'it in 20 s.',
        'take': 'On MolmoSpaces standard (v3) we lose on speed more than on skill: the limits there are 20–45 s.'},
    9: {'intro': 'Ninth: MS lab 36 and RL lab 30, but a weak MolmoSpaces standard (21/50).',
        'video': '"Remove the red cup from the box" (MS lab): a slow, careful approach over the transparent box (about '
                 '40 s), then grasp, lift out and set down: 62 s. We reached into the box and then swung the arm up and '
                 'away at about 160 s. Its failure, "Pick up the pen from the cup and put it on the table, then move the '
                 'cup" (RL lab): the pen was out only at about 150 s and the cup move ran out of time; we did both in '
                 '106 s.',
        'take': 'Slow is fine as long as the arm keeps working at the object; our failures come when it leaves.'},
    10: {'intro': 'Tenth — the finalist line. Best RL lab of the board (38/55) and MS lab 38, but MolmoSpaces standard '
                  'only 12/50: it seems to run one lab-strong model everywhere.',
         'video': '"Remove the lemon from the bowl and put it on the table" (RL lab, 60 s limit): grasp at 9 s, lemon on '
                  'the table at 14 s: 28 s. We hovered over the bowl for about 40 s and got the lemon out at 50–60 s, '
                  'just past the limit. Its failure, "Put the Lego in the open drawer and then close the drawer" (RL '
                  'lab): it closed the drawer first, with the Lego still on the table; we did it in the right order in '
                  '73 s (only one of the 21 teams solves this task).',
         'take': 'The finalist line can be reached with a lab-strong policy alone; jlamperez wins the lab sets, not '
                 'MolmoSpaces standard.'},
    11: {'intro': 'Eleventh, just below the line, with a profile close to ours (5.2 pauses per minute; 28 stop-and-go '
                  'failures).',
         'video': '"Move the pen to the right" (RL lab): grasps the pen at 13 s, slides it right, lets go: 40 s. We sat '
                  'on the pen with tiny movements from 28 s to the 170 s limit (v10e solved this task). Its failure: the '
                  'same Lego-and-drawer task as jlamperez, closing the drawer first.',
         'take': 'Thin objects need a firm grasp before the slide; sitting on them wastes the episode.'},
    12: {'intro': 'Twelfth: MS standard 32 and MS lab 30; RoboLab standard weak (15/50) like ours; stop-and-go '
                  '(6 pauses per minute).',
         'video': '"Move the box to the left" (MS lab): grips the box wall and drags it to the left: 71 s. Our arm rose '
                  'above the box at 40 s and stayed there, with a regular stop-go beat, until 242 s, never touching '
                  'it. Its failure, "Take the spoon from the plate and put it on the table" (RL lab): the spoon ended '
                  'half on the plate rim and it kept pushing; we lifted it off in 28 s.',
         'take': 'Hovering above the object is our most common MolmoSpaces lab failure in v10l.'},
    13: {'intro': 'Thirteenth, with the second-best RL lab (37/55) although its arm moves least of the 21 (55% of the '
                  'active time, 12.2 pauses per minute): slow, but each move is right.',
         'video': '"Move the pen to the left" (RL lab): grasps the pen at 8 s and drags it left with long still gaps: '
                  '25 s. We sat on the pen for 170 s (v10e solved this task). Its failure, "Put the bottle on the table" '
                  '(RL lab): it lifted the bottle upright and held it in the air from 76 s to the 230 s limit without '
                  'putting it down; we did it in 88 s.',
         'take': 'A stop-and-go policy still scores if the moves are right; ours is stop-and-go and often wrong.'},
    14: {'intro': 'Fourteenth: MS standard 37, but MS lab only 19.',
         'video': '"Put the cube then the banana in the bowl" (RL standard, 60 s limit): cube in at 10 s, banana at '
                  '16 s: 20 s, smooth. We hovered between the bowl and the banana for 60 s. Its failure, "Move the spoon '
                  'to the right" (RL lab): it sat on the spoon with tiny movements for 220 s — exactly our pen failure; '
                  'we slid the spoon in 56 s.',
         'take': 'Two-object RoboLab tasks with 60 s limits need speed.'},
    15: {'intro': 'Fifteenth, with MS standard 33.',
         'video': '"Stack the left bowl on the right bowl" (RL standard, 20 s limit): done in 15 s. We reached the bowls '
                  'by 6 s and were still nudging at the 20 s limit. Its failure, "Put the marker on the tray" (RL lab): '
                  'it pushed the tray around instead of picking up the marker; we did it in 20 s.',
         'take': 'Some RoboLab standard limits are 20–40 s; with a third of every episode spent waiting, we cannot '
                 'make them.'},
    16: {'intro': 'Sixteenth: smooth (95% moving, no pauses) but MS standard only 22.',
         'video': '"Take the pen out of the bowl and put it on the table" (RL lab): 21 s, smooth; ours: see team 5. Its '
                  'failure, "Put the green block in the box" (RL lab): it hovered on the block for 130 s without lifting '
                  'it; we did it in 71 s.',
         'take': 'Smooth motion alone is not enough: NovaFox, t and busy beavers are as smooth as the top 5 and rank '
                 '16–21.'},
    17: {'intro': 'Seventeenth: the smoothest arm of the board (99% moving) but MS standard only 18.',
         'video': '"Put the rubiks cube to the left of the bowl" (RL standard, 30 s limit): 14 s. We were still '
                  'hovering at the 30 s limit. Its failure, "Put the screwdriver on the table" (RL lab, the screwdriver '
                  'lies on a tray): it picked it up and put it back on the tray again and again until 200 s; we did it '
                  'in 90 s.',
         'take': 'Short RoboLab standard limits again.'},
    18: {'intro': 'Eighteenth: even MolmoSpaces (27 and 28), weak RoboLab standard (16).',
         'video': '"Remove the lid from the pan" (MS lab): grasps the knob at 12 s, lifts the lid off and sets it down: '
                  '36 s. Our arm went up after 40 s and hovered high for 200 s (v10e solved this task). Its failure, '
                  '"Remove the marker from the glass and put it on the table" (RL lab): it pushed the glass around with '
                  'the marker still in it until 110 s; we did it in 44 s.',
         'take': 'Another MolmoSpaces lab task that v10e solved and v10l lost to hovering.'},
    19: {'intro': 'Nineteenth: MS standard 31, MS lab only 18.',
         'video': '"Put three (3) fruits on the plate" (RL standard, 200 s limit): one fruit about every 20 s: 58 s. We '
                  'worked around the fruit bowl for the full 200 s in short stop-go moves and did not finish. Its '
                  'failure, "Move the mug to the left" (RL lab): it knocked the mug over and pushed it the wrong way; '
                  'we slid it in 21 s.',
         'take': 'Multi-object tasks reward a steady pace: one object every 20 s.'},
    20: {'intro': 'Twentieth: very stop-and-go (15.3 pauses per minute, 66% moving), yet MS standard 30.',
         'video': '"Put the white mug in the center of the table." (RL standard, 30 s limit): quick bursts with short '
                  'stops between them: 12 s. We grasped the mug at about 15 s and ran out the 30 s limit. Its failure, '
                  '"Place the cube on the table" (RL lab, the cube lies on a plate): the arm stayed almost still above '
                  'the plate for 220 s; we did it in 19 s.',
         'take': 'Short stops between fast moves cost little; long waits for the next actions cost a lot.'},
    21: {'intro': 'Twenty-first, 0.004 above us; smooth (94% moving).',
         'video': '"put the bowl in the grey bin" (RL standard): 13 s, like ratec. Its failure, "Pick up the toy and '
                  'put it on the plate" (RL lab): it hovered on the toy for 40 s without a firm grasp; we did it in 40 s.',
         'take': 'The team just above us is not better on the lab sets; it beats us on RoboLab standard (21 vs 13).'},
}

# ---- improve (section 6) ----------------------------------------------------------------------------------------
IMPROVE_INTRO = ('In order of value for the hidden re-run (top 10 qualify) and the finale (real robot only). Items 1–3 '
                 'can be done before the 13 December close; item 4 is the only route to the top 5 and needs '
                 'training time we may not have.')
IMPROVE = [
    '<b>Make v10h the final entry again</b> (not done yet; 4 submissions per day). It has no planner, FLUX on '
    'RoboLab standard (0.56–0.62 there) and FLUX with prefetch for the real robot. Expected about 0.53–0.54 — near '
    'the 0.547 line, so a coin flip for the top 10.',
    '<b>Measure waiting in every test.</b> Our own number to beat is the robot\'s wait share (hold_sum_ms / episode): '
    '0.15–0.18 for v10e, 0.31–0.54 for v10l. Test any change on a board-like slice (CUDA MPS at 25% of the GPU, two '
    'simulators at once), not on a whole L40S.',
    '<b>Remove the remaining waits for π0.5</b> (v10e still waited 15–18% of every episode; the top 5 move 90% of '
    'the time): compute the next action chunk while the current one plays — as v10h already does for FLUX on the '
    'real robot — and drop the first stale actions of each new chunk. This is the change that the frame sheets '
    'argue for most: on 20–60 s limits our arm is often seconds short.',
    '<b>A stronger lab policy</b> (the largest gap: 14 episodes in MS lab, 11 in RL lab against the top 5): '
    'fine-tune π0.5 on take-outs, lab pick-and-place and slides in MolmoSpaces-lab-like scenes. Stock π0.5 scores what '
    'we score, so routing between our models cannot close it. With four days left this is a stretch.',
    '<b>Stay at the object after a miss.</b> v10l\'s commonest MolmoSpaces lab failure is the arm lifting away and '
    'hovering. Without the planner this happened less (v10e solved 5 of the tasks shown in section 5); keep the '
    'original task text in the prompt and re-check this in the next test.',
    '<b>Keep what we are good at</b>: two-step drawer tasks, RL lab take-outs with tipping bowls, MolmoSpaces open and '
    'close. We solve 6 tasks that at most 5 others solve.',
]
IMPROVE_NOTE = ('Do not add GPU work (a second large model, a planner) without a board-like compute test; do not '
                'trust a whole-GPU cloud test for timing; do not read a 2-of-20 difference in a small test as a gain '
                '(our identical code flips 4–10 tasks per set between board runs).')

LIMITS = [
    'The RoboLab motion measure is rough (balanced accuracy 0.78, still-share correlation 0.17): the RoboLab arm '
    'rarely stops completely. Movement comparisons rely on MolmoSpaces.',
    'RoboLab standard gives part credit on the board; the replays show only full successes, so task-level RoboLab '
    'standard comparisons count full successes only.',
    'One run per team. Board runs are noisy: our identical code flips 4–10 tasks per set between runs, so a head-to-head '
    'difference of a few tasks for one team is within noise. Patterns over 21 teams are much more robust.',
    '"First motion" includes the arm settling at the start of some videos (several baselines show 0.0 s), so it is '
    'only an upper bound on the first decision time.',
    'The "exterior" video is the left or the right shoulder camera, varying per episode. Task matching and the frame '
    'sheets use both cameras; the exterior activity measure was not used for conclusions.',
    'The per-team video notes describe two episodes per team, picked by a fixed rule (a common task they win and we '
    'lose; a task they lose, preferably one we win). They may not be typical for that team.',
    'Failure modes are rules on the motion curve, not labels by a person.',
    'We cannot see other teams\' models; statements about what a team runs are guesses from its scores.',
]
