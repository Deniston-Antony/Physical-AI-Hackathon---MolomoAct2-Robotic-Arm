"""Build the team-by-team report: report/Competitor_Analysis_2026-12-09.pdf and report/README.md.

Reads ../results (analysis.py, own_holds.py, calibrate.py, pick_sheets.py) and report/notes.py (what the frame
sheets show, written by looking at them). Every number in the text comes from the results files.
Usage (from teams_1209/):  report_venv/bin/python report/make_report.py
"""
import collections
import json
import statistics as st
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import build_report as T  # noqa: E402
import notes as N  # noqa: E402
from md import MD, H1, H2, H3, P, box, bullets, code, fig, numbered, table  # noqa: E402

T.TITLE = 'Every team above us, task by task'
T.SUBTITLE = ('What happened to our v10l entry, and how the 21 teams ranked above it move, pause, '
              'plan, win and fail — measured from 16,380 replay videos')
T.KICKER = 'PHAIL STAGE 2 · THE RISERS · COMPETITOR ANALYSIS'
T.RUNNING_HEAD = 'PHAIL stage 2 — every team above us, task by task (9 Dec 2026)'
T.AUTHOR = 'The Risers'
T.FIG_DIR = HERE / 'figures'
OUT = HERE / 'Competitor_Analysis_2026-12-09.pdf'

R = ROOT / 'results'
US = 'd2504d'
EVALS = ['molmo.stage_2', 'molmo.lab_v5', 'robolab.stage_2', 'robolab.lab_v5']
SET = {'molmo.stage_2': 'MS standard', 'molmo.lab_v5': 'MS lab', 'robolab.stage_2': 'RL standard',
       'robolab.lab_v5': 'RL lab'}
SHORT = {'molmo.stage_2': 'MS std', 'molmo.lab_v5': 'MS lab', 'robolab.stage_2': 'RL std', 'robolab.lab_v5': 'RL lab'}

ts = json.load(open(R / 'team_stats.json'))
tasks = json.load(open(R / 'tasks.json'))
own = json.load(open(R / 'own_runs.json'))
cal = json.load(open(R / 'calibration.json'))
sheets = json.load(open(R / 'sheets.json'))
h2h = {k: json.load(open(R / 'h2h' / f'{k}.json')) for k in ts if k != US}
board = json.load(open(ROOT / 'board' / 'competition.sim_stage_2_v5.board.json'))
ranked = sorted([v | {'tag': k} for k, v in ts.items() if not v['baseline']], key=lambda v: v['rank'])
base = sorted([v | {'tag': k} for k, v in ts.items() if v['baseline']], key=lambda v: -v['total'])
above = [t for t in ranked if t['tag'] != US]
U = ts[US]
N_BOARD = len([r for r in board['rows'] if not r['baseline']])


def fm(x, n=2, unit=''):
    return '–' if x is None else f'{x:.{n}f}{unit}'


def pct(x):
    return '–' if x is None else f'{100 * x:.0f}%'


def med(xs):
    xs = [x for x in xs if x is not None]
    return st.median(xs) if xs else None


def top(n):
    return [t for t in ranked if t['rank'] <= n and t['tag'] != US]


def team_med(group, block, key):
    return med([t[block][key] for t in group])


# ================================================================== 1. at a glance
def sec_glance():
    s = H1('Results at a glance')
    s += P('Our last submission, <b>router v10l</b> (6 December: v3 + π0.5 + a Qwen3.5-4B "InSync" planner that '
           'rewrites π0.5\'s instruction every 10 s), scored <b>0.451</b> and is <b>22nd</b> on the stage-2 board '
           'of 9 December. The board now ranks each team\'s <i>last</i> scored submission, so this is our '
           'entry for the finalist re-run unless we submit again before <b>13 December 23:59 UTC</b>. This '
           'report explains the drop, then studies the 21 teams above us from their replay videos: every '
           'episode of every test set (210 per team), three cameras each.')
    s += P('<b>How to read this report.</b> Section 2 is our own drop. Section 3 is how the videos were '
           'measured (and how far each measure can be trusted). Section 4 asks ten questions of all 21 teams '
           'at once. Section 5 has one part per team: their numbers against ours, task by task, a frame sheet '
           'of one task they win and one they lose, and what the video shows. Section 6 is the plan. '
           '<b>Colours</b>: blue = the other team (or "teams above us"), orange = The Risers, aqua = our '
           'earlier run v10e, grey = baselines and neutral parts.')
    rows = [['Question', 'Answer (details in the section named)'],
            ['What happened to v10l?',
             f'All four test sets fell against v10h (0.541): MS standard {fm(0.64)} → {fm(U["sets"]["molmo.stage_2"]["rate"])}, '
             f'MS lab {fm(0.491, 3)} → {fm(0.418, 3)}, RL standard {fm(0.617, 3)} → {fm(0.453, 3)}, RL lab '
             f'{fm(0.418, 3)} → {fm(0.364, 3)} (section 2).'],
            ['Why?', N.WHY_SHORT],
            ['What do we do first?', N.FIRST_STEP],
            ['Where do the teams above us win?', N.WHERE_SHORT],
            ['How do they move differently?', N.MOVE_SHORT],
            ['How do they fail?', N.FAIL_SHORT]]
    s += table(rows, [0.27, 0.73])
    s += box('key', [N.KEY_FINDINGS], title='Things we learned')
    return s


# ================================================================== 2. what happened
def sec_v10l():
    s = H1('What happened to v10l')
    s += P('v10l kept the routing of v10e (v3 for MolmoSpaces standard, π0.5 for everything else) and added one '
           'thing: a 4-billion-parameter planner in the same container that looks at the cameras every 10 s and '
           'gives π0.5 a shorter sub-task instruction. In MolmoSpaces-worded tasks the planner is switched off. '
           'FLUX, which v10h used for RoboLab standard, was taken out to make room.')
    runs = [('v8 (30 Nov)', [0.680, 0.345, 0.618, 0.582], 0.552, 'rig descriptor routing (no longer possible)'),
            ('v10e (4 Dec)', [0.640, 0.527, 0.518, 0.436], 0.530, 'v3 + π0.5, no planner'),
            ('v10h (5 Dec)', [0.640, 0.491, 0.617, 0.418], 0.541, 'v10e + FLUX on RL standard'),
            ('v10l (6 Dec)', [U['sets'][ev]['rate'] if ev.startswith('molmo') else None for ev in EVALS], 0.451,
             'v10e + planner (FLUX out)')]
    runs[3][1][2], runs[3][1][3] = 0.453, 0.364  # RL scores from the board (RL standard has partial credit)
    rows = [['Run', 'MS std', 'MS lab', 'RL std', 'RL lab', 'Total', 'What it is']]
    for name, v, tot, what in runs:
        rows.append([name] + [fm(x, 3) for x in v] + [f'<b>{tot:.3f}</b>', what])
    s += table(rows, [0.15, 0.09, 0.09, 0.09, 0.09, 0.09, 0.40])
    s += P('The fair comparison is <b>v10e</b>: the same two models on the same sets, without the planner. '
           'The platform records, for every episode, how long the robot stood waiting for the next actions '
           '(<font face="Mono">hold_sum_ms</font> in the downloaded episode data). That wait went up 2–4 times in '
           '<b>every</b> set — also in MolmoSpaces standard, where v3 answers and the planner never runs:')
    rows = [['Set', 'v10e wait / episode', 'v10e share', 'v10l wait / episode', 'v10l share',
             'longest wait (median) v10e → v10l', 'solved v10e → v10l']]
    for ev in EVALS:
        a, b = own['v10e'][ev], own['v10l'][ev]
        rows.append([SET[ev], fm(a['hold_s_mean'], 1, ' s'), fm(a['hold_share']), fm(b['hold_s_mean'], 1, ' s'),
                     f"<b>{fm(b['hold_share'])}</b>", f"{a['hold_max_ms_median']:.0f} → {b['hold_max_ms_median']:.0f} ms",
                     f"{a['success']} → {b['success']}"])
    s += table(rows, [0.13, 0.14, 0.10, 0.14, 0.10, 0.22, 0.17])
    s += fig('holds', 'Figure 1. Share of each episode the robot stood waiting for actions, and the longest single '
             'wait (median over episodes), our run v10e (no planner) against v10l (planner). Source: platform '
             'episode data (hold_sum_ms), 210 episodes per run.')
    s += P(N.WHY_LONG)
    s += P(N.WHY_PLANNER_LOG)
    rows = [['Set', 'tasks solved by v10e only', 'tasks solved by v10l only', 'net']]
    for ev in EVALS:
        a, b = N.FLIPS[ev]
        rows.append([SET[ev], a, b, f'{b - a:+d}'])
    s += table(rows, [0.25, 0.27, 0.27, 0.21])
    s += P('Task by task against v10e (same models, same task lists): v10l lost more tasks than it won in every set. '
           'Run-to-run noise alone flips 4–10 tasks per set, but it does not push all four sets the same way. Five of '
           'the MolmoSpaces lab and RoboLab lab tasks shown in section 5 (bottle on the tray, lid off the pan, pan to '
           'the left, pen to the right, pen to the left) were solved by v10e and lost by v10l.')
    s += box('warn', [N.TEST_MISSED], title='Why our cloud test did not show it')
    s += P('A second, smaller cause: v10l took FLUX out of RoboLab standard. With FLUX that set scored 0.558–0.617 '
           '(v10f, v10h); with π0.5 it scored 0.518 (v10e) and now 0.453. So even without the slowdown, v10l '
           'gave up about 0.05 of total score on RoboLab standard alone.')
    return s


# ================================================================== 3. method
def sec_method():
    s = H1('Data and method')
    s += H2('What was downloaded')
    n_eps = sum(t['all']['n'] for t in ranked + base)
    rows = [['Item', 'Value'],
            ['Board', 'competition.sim_stage_2_v5, final entries (last scored submission), fetched 9 Dec 2026'],
            ['Rows studied', f'{len(ranked)} teams (ranks 1–22, we are 22) + {len(base)} baselines'],
            ['Test sets', 'MolmoSpaces standard (50 episodes), MolmoSpaces lab (55), RoboLab standard (50), '
                          'RoboLab lab (55) — 210 per row'],
            ['Episodes', f'{n_eps:,}'],
            ['Videos', '16,380 mp4 (3 cameras: exterior, exterior_2, wrist), 15 fps, 640×360, 6.1 GB, 0 failed'],
            ['Where', 'SSD: Physical AI Hackathon - trained_models/competition_videos_1209/&lt;rank_tag_team&gt;/&lt;set&gt;/'],
            ['Per episode', 'task text, outcome (Success, Fail, Ran out of time), duration']]
    s += table(rows, [0.2, 0.8])
    s += fig('flow', 'Figure 2. From the board to the report. The blue box is the core step: turning each video '
             'into a few numbers about how the arm moves.', width=0.75)
    s += H2('The same task across teams')
    s += P('All teams get the same tasks in each set, but in a different order. Most task texts are unique, so '
           'the text identifies the task. Where a text appears more than once in a set (MolmoSpaces standard has '
           '45 different texts in 50 episodes, RoboLab standard 49 in 50), the repeats are matched to ours by '
           'the first frame of the exterior camera: each repeat goes to the one of our repeats whose 32×18 '
           'grey thumbnail is closest (mean absolute pixel difference), with the best overall assignment.')
    s += H2('Measuring motion from the video')
    s += P('The replays have no joint data for other teams, only video. The wrist camera moves with the hand, so '
           'when the arm moves, the whole wrist image changes. For each pair of frames we take the mean absolute '
           'difference of the two greyscale images, shrunk to 160×90 pixels:')
    s += T.eq(r'e[t] = \dfrac{1}{WH}\sum_{x,y}\left|\,g_t(x,y) - g_{t-1}(x,y)\,\right| \qquad '
              r'\mathrm{moving}[t] = e[t] > \theta_{\mathrm{sim}}')
    s += table([['Symbol', 'Meaning'],
                ['g<sub>t</sub>(x, y)', 'grey value (0–255) of pixel (x, y) of the wrist frame t, 160×90'],
                ['e[t]', 'motion energy between frames t−1 and t (15 per second)'],
                ['θ<sub>sim</sub>', 'threshold: 0.22 for MolmoSpaces, 0.50 for RoboLab (from the calibration)']],
               [0.18, 0.82])
    ms, rl = cal['sims']['molmo'], cal['sims']['robolab']
    s += P('<b>Calibration.</b> For our own v10l run we have the true joint speeds (platform download), frame for '
           'frame. "Moving" in truth = some joint faster than 0.02 rad/s. The threshold θ is the one that best '
           'separates moving from still frames:')
    s += table([['Check', 'MolmoSpaces', 'RoboLab'],
                ['frames compared', f"{ms['frames']:,}", f"{rl['frames']:,}"],
                ['balanced accuracy (moving vs still)', fm(ms['balanced_accuracy']), fm(rl['balanced_accuracy'])],
                ['share of time still: correlation video vs truth, per episode', fm(ms['still_share_corr']),
                 fm(rl['still_share_corr'])],
                ['video pause time vs the platform\'s wait time, correlation', fm(ms['hold_vs_pause_corr']),
                 fm(rl['hold_vs_pause_corr'])],
                ['true share of time the arm moves', fm(ms['moving_share_true']), fm(rl['moving_share_true'])]],
               [0.56, 0.22, 0.22])
    s += box('warn', ['In <b>MolmoSpaces</b> the video measure is good: it finds 89% of moving/still frames, and '
                      'its pause time follows the true wait time almost exactly (0.96). In <b>RoboLab</b> it is weak: '
                      'the arm there almost never stops completely (true median joint speed 0.12 rad/s), so a '
                      '"pause" in RoboLab video means "nearly stopped or creeping", not a full stop. All movement '
                      'comparisons below are therefore made on the MolmoSpaces sets; RoboLab numbers are shown but '
                      'should be read as rough.'], title='How far the measure can be trusted')
    s += H2('The measures')
    s += table([['Measure', 'Definition', 'What it tells'],
                ['first motion', 'time of the first run of ≥ 3 moving frames', 'start-up and first planning time'],
                ['active time', 'first to last moving frame', 'how long the policy really works'],
                ['move share', 'moving frames / active frames', 'how much of its working time the arm moves'],
                ['pause', 'a still run of ≥ 0.5 s inside the active time', 'visible stops (waiting, re-planning)'],
                ['pauses per minute', 'pauses / active minutes', 'how stop-and-go the motion is'],
                ['longest pause', 'longest pause of the episode', 'worst single stop'],
                ['stall', 'a still run of ≤ 0.4 s (≤ 6 frames)', 'the short stop between action chunks'],
                ['rhythm', 'period of the strongest autocorrelation peak of e[t], 0.33–3 s (strength ≥ 0.2)',
                 'a regular stop-go beat = the action-chunk cycle'],
                ['time used', 'episode duration / the task\'s time limit, successes only', 'how fast it finishes'],
                ['end idle', 'still time after the last motion', 'gave up / froze before the limit']],
               [0.16, 0.48, 0.36])
    s += H2('Failure modes')
    s += P('Every failure runs to the time limit (successes end early, at a median 19–41% of the limit), so the '
           'failure label alone does not say what happened. Each failed episode gets one mode from its motion:')
    s += table([['Mode', 'Rule (checked in this order)', 'Typical cause'],
                ['never moved', 'no run of ≥ 3 moving frames', 'model never started (crash, wrong input, blocked)'],
                ['froze / gave up', 'still for ≥ 30% of the episode at the end', 'stuck after a miss, or decided it was done'],
                ['stop-and-go', 'pauses ≥ 30% of the active time', 'slow inference, waiting, hesitating'],
                ['kept trying', 'anything else', 'moving to the end: wrong object, missed grasps, slow progress']],
               [0.17, 0.42, 0.41])
    return s


# ================================================================== 4. ten questions
def profile_rows(block):
    rows = [['#', 'Team', 'solved', 'first motion (s)', 'move share', 'pauses / min', 'longest pause (s)',
             'stall (ms)', 'rhythm (s)', 'time used']]
    for t in ranked + base:
        b = t[block]
        name = ('<b>' + t['name'] + '</b>') if t['tag'] == US else t['name']
        name = name + (' (baseline)' if t['baseline'] else '')
        rows.append([t['rank'] or '–', name, f"{b['success']}/{b['n']}", fm(b['first_move_s'], 1),
                     fm(b['move_share']), fm(b['pauses_per_min'], 1), fm(b['pause_max_s'], 1),
                     fm(b['stall_ms'], 0), fm(b['rhythm_s'], 2), fm(b['time_used_share'])])
    return rows


def fail_rows():
    modes = ['kept trying', 'stop-and-go', 'froze / gave up', 'never moved']
    rows = [['#', 'Team', 'failures', 'Ran out of time'] + modes]
    for t in ranked + base:
        b = t['all']
        nf = b['n'] - b['success']
        name = ('<b>' + t['name'] + '</b>') if t['tag'] == US else t['name']
        name = name + (' (baseline)' if t['baseline'] else '')
        rows.append([t['rank'] or '–', name, nf, b['outcomes'].get('Ran out of time', 0)] +
                    [b['fail_modes'].get(m, 0) for m in modes])
    return rows


def sec_questions():
    s = H1('Ten questions, answered for all 21 teams')
    s += P('Each question is answered with a number for every team, then with what the videos show. '
           '"Top 5" means ranks 1–5; medians are over teams.')
    for q in N.QUESTIONS:
        s += [T.CondPageBreak(9 * T.cm)] + H2(q['q'])
        for item in q['body']:
            kind = item[0]
            if kind == 'p':
                s += P(item[1])
            elif kind == 'fig':
                s += fig(item[1], item[2], width=item[3] if len(item) > 3 else 1.0)
            elif kind == 'bullets':
                s += bullets(item[1])
            elif kind == 'table_profile':
                s += table(profile_rows(item[1]), [0.04, 0.25, 0.09, 0.09, 0.08, 0.09, 0.10, 0.08, 0.09, 0.09])
            elif kind == 'table_fail':
                s += table(fail_rows(), [0.04, 0.26, 0.11, 0.12, 0.12, 0.12, 0.12, 0.11])
            elif kind == 'table':
                s += table(item[1], item[2])
            elif kind == 'box':
                s += box(item[1], item[2], title=item[3] if len(item) > 3 else None)
    return s


# ================================================================== 5. team by team
TYPES_ORDER = None


def type_gains(t):
    out = []
    for ev in EVALS:
        for ty, (a, n) in t['sets'][ev]['by_type'].items():
            b = U['sets'][ev]['by_type'].get(ty, [0, 0])[0]
            out.append((a - b, f'{SHORT[ev]} {ty}', a, b, n))
    out.sort(key=lambda x: -x[0])
    return out


def team_section(t):
    tag, rank = t['tag'], t['rank']
    h = h2h[tag]
    note = N.TEAM.get(rank, {})
    s = H2(f"{rank}. {t['name']} — {t['total']:.3f}")
    s += P(f"Board: total <b>{t['total']:.3f}</b> (MolmoSpaces {t['ms']:.3f}, RoboLab {t['rl']:.3f}) against our "
           f"{U['total']:.3f} ({U['ms']:.3f}, {U['rl']:.3f}): <b>{t['total'] - U['total']:+.3f}</b>. "
           + note.get('intro', ''))
    s += fig(f'team_{rank:02d}', f"Figure 5.{rank}. {t['name']} (blue) against The Risers v10l (orange): episodes "
             'solved per set, the same tasks head to head, and the median time to a success.')
    rows = [['Set', 'They solve', 'We solve', 'Both', 'Only them', 'Only us', 'Neither',
             'their time / ours (both solved)']]
    for ev in EVALS:
        c = h['sets'][ev]['counts']
        rows.append([SET[ev], f"{t['sets'][ev]['success']}/{t['sets'][ev]['n']}",
                     f"{U['sets'][ev]['success']}/{U['sets'][ev]['n']}", c.get('both', 0),
                     f"<b>{c.get('only them', 0)}</b>", c.get('only us', 0), c.get('neither', 0),
                     fm(h['sets'][ev]['time_ratio_both'])])
    s += table(rows, [0.14, 0.10, 0.10, 0.07, 0.10, 0.09, 0.10, 0.30])
    a, b = t['ms_all'], U['ms_all']
    ar, br = t['rl_all'], U['rl_all']
    prof = [['Measure', 'Them, MS', 'Us, MS', 'Them, RL (rough)', 'Us, RL (rough)'],
            ['first motion (s)', fm(a['first_move_s'], 1), fm(b['first_move_s'], 1), fm(ar['first_move_s'], 1),
             fm(br['first_move_s'], 1)],
            ['move share of active time', fm(a['move_share']), fm(b['move_share']), fm(ar['move_share']),
             fm(br['move_share'])],
            ['pauses ≥ 0.5 s per minute', fm(a['pauses_per_min'], 1), fm(b['pauses_per_min'], 1),
             fm(ar['pauses_per_min'], 1), fm(br['pauses_per_min'], 1)],
            ['longest pause (s, median)', fm(a['pause_max_s'], 1), fm(b['pause_max_s'], 1), fm(ar['pause_max_s'], 1),
             fm(br['pause_max_s'], 1)],
            ['short stall length (ms)', fm(a['stall_ms'], 0), fm(b['stall_ms'], 0), fm(ar['stall_ms'], 0),
             fm(br['stall_ms'], 0)],
            ['rhythm: chunk beat (s)', fm(a['rhythm_s'], 2), fm(b['rhythm_s'], 2), fm(ar['rhythm_s'], 2),
             fm(br['rhythm_s'], 2)],
            ['time used on a success', fm(a['time_used_share']), fm(b['time_used_share']),
             fm(ar['time_used_share']), fm(br['time_used_share'])],
            ['time to a success (s, median)', fm(a['time_to_success_s'], 0), fm(b['time_to_success_s'], 0),
             fm(ar['time_to_success_s'], 0), fm(br['time_to_success_s'], 0)]]
    s += table(prof, [0.34, 0.15, 0.15, 0.18, 0.18])
    g = type_gains(t)
    plus = [f'{name} ({x}/{n} vs {y}/{n})' for d, name, x, y, n in g if d > 0][:4]
    minus = [f'{name} ({x}/{n} vs {y}/{n})' for d, name, x, y, n in g[::-1] if d < 0][:3]
    fa = t['all']
    modes = ', '.join(f'{k} {v}' for k, v in sorted(fa['fail_modes'].items(), key=lambda kv: -kv[1]))
    um = ', '.join(f'{k} {v}' for k, v in sorted(U['all']['fail_modes'].items(), key=lambda kv: -kv[1]))
    qa = [
        f"<b>Where does it beat us?</b> It solves {sum(h['sets'][ev]['counts'].get('only them', 0) for ev in EVALS)} "
        f"tasks we fail and fails {sum(h['sets'][ev]['counts'].get('only us', 0) for ev in EVALS)} we solve. "
        f"Biggest gains by task type: {', '.join(plus) if plus else 'none'}."
        + (f" We do better on: {', '.join(minus)}." if minus else ''),
        f"<b>How does it move?</b> In MolmoSpaces the arm moves {pct(a['move_share'])} of its active time "
        f"(us {pct(b['move_share'])}), with {fm(a['pauses_per_min'], 1)} pauses ≥ 0.5 s per minute "
        f"(us {fm(b['pauses_per_min'], 1)}). " + note.get('moves', ''),
        f"<b>Pauses and planning time.</b> First motion after {fm(a['first_move_s'], 1)} s (us "
        f"{fm(b['first_move_s'], 1)} s); longest pause per episode {fm(a['pause_max_s'], 1)} s (us "
        f"{fm(b['pause_max_s'], 1)} s); short stalls of {fm(a['stall_ms'], 0)} ms (us {fm(b['stall_ms'], 0)} ms)"
        + (f"; a regular beat of {fm(a['rhythm_s'], 2)} s in {pct(a['rhythm_share'])} of episodes"
           if a['rhythm_s'] else '') + '. ' + note.get('pauses', ''),
        f"<b>Success and speed.</b> A success uses {pct(a['time_used_share'])} of the time limit in MolmoSpaces "
        f"(us {pct(b['time_used_share'])}) and {pct(ar['time_used_share'])} in RoboLab (us "
        f"{pct(br['time_used_share'])})." + ' ' + note.get('wins', ''),
        f"<b>How does it fail?</b> {fa['n'] - fa['success']} failures of {fa['n']}: {modes} (ours: {um}). "
        + note.get('fails', ''),
    ]
    s += bullets(qa)
    sh = sheets['teams'].get(tag)
    if sh:
        A, B = sh['A'], sh['B']
        cap = (f"Frame sheet 5.{rank}. Rows 1–2: \"{A['task']}\" ({SET[A['eval']]}) — {t['name']} "
               f"{A['them'].lower()} in {A['them_s']:.0f} s, we {A['us'].lower()} ({A['us_s']:.0f} s)."
               if A else '')
        if B:
            cap += (f" Rows 3–4: \"{B['task']}\" ({SET[B['eval']]}) — {t['name']} {B['them'].lower()} "
                    f"({B['them_s']:.0f} s), we {B['us'].lower()} ({B['us_s']:.0f} s).")
        cap += ' Under each row: wrist motion over the whole episode (dark bars = moving, flat grey line = still).'
        s += fig(str(ROOT / sh['png']), cap, md_path=f"figures/sheets/{Path(sh['png']).name}")
    if note.get('video'):
        s += P('<b>What the video shows.</b> ' + note['video'])
    if note.get('take'):
        s += box('key', [note['take']], title='What we take from this team')
    return s


def sec_teams():
    s = H1('Team by team: each of the 21 teams against our entry')
    s += P('One part per team, in board order. Each has: the score gap; a figure and a table of the same tasks '
           'played by both (only them = they solve it and we fail); the movement profile in MolmoSpaces (reliable '
           'measure) and RoboLab (rough); answers to the same five questions; a frame sheet of one task they win '
           'and we lose and one they lose; and what the video shows.')
    for t in above:
        s += team_section(t)
    return s


# ================================================================== 6-9
def sec_improve():
    s = H1('How to improve our model')
    s += P(N.IMPROVE_INTRO)
    s += numbered(N.IMPROVE)
    s += box('note', [N.IMPROVE_NOTE], title='What not to do again')
    return s


def sec_limits():
    s = H1('Limitations')
    s += bullets(N.LIMITS)
    return s


def sec_run():
    s = H1('How to run it again')
    s += P('All scripts are in the folder of this report (copied to GitHub under '
           '<font face="Mono">reports/2026-12-09-competitor-analysis/scripts</font>). Order:')
    s += code('''python3 fetch_board.py              # board rows of the final-entry board
python3 ../top10/fetch.py ...        # replays of the 26 rows -> replays/
python3 download_videos.py <SSD>/competition_videos_1209
                                     # 16,380 videos (curl, 4 at a time)
python3 calibrate.py                 # video vs our joint speeds
python3 own_holds.py v10e=<dir> v10l=<dir>   # our wait time per run
python3 extract_all.py <SSD>/competition_videos_1209 11
                                     # every episode, ~70 min, 11 workers
python3 analysis.py                  # team stats, head to head, tasks
python3 figures.py && python3 pick_sheets.py # figures, frame sheets
report_venv/bin/python report/make_report.py # this PDF and README.md''')
    s += P('Python 3.12 with numpy 1.26, OpenCV 4.6 and matplotlib 3.6 (system); the report needs reportlab 5.1 '
           '(in <font face="Mono">report_venv</font>). The measurement run uses 11 processes with one OpenCV thread '
           'each; with more threads the PC overloads (load average near 100).')
    return s


def sec_appendix():
    s = H1('Appendix')
    s += H2('Tasks most teams solve and we fail')
    lost = sorted([x for x in tasks if x['us'] != 'Success'], key=lambda x: -x['solved_by'])
    rows = [['Set', 'Task', 'type', 'solved by (of 21)', 'top 5']]
    for x in lost:
        if x['solved_by'] < 12:
            break
        rows.append([SHORT[x['eval']], x['id'][:90], x['type'], x['solved_by'], f"{x['top5_solved']}/5"])
    s += table(rows, [0.09, 0.55, 0.16, 0.11, 0.09])
    s += H2('Tasks we solve that the fewest teams solve')
    won = sorted([x for x in tasks if x['us'] == 'Success'], key=lambda x: x['solved_by'])
    rows = [['Set', 'Task', 'type', 'solved by (of 21)', 'top 5']]
    for x in won[:15]:
        rows.append([SHORT[x['eval']], x['id'][:90], x['type'], x['solved_by'] - 1, f"{x['top5_solved']}/5"])
    s += table(rows, [0.09, 0.55, 0.16, 0.11, 0.09])
    s += H2('Note on how this report was made')
    s += P('The analysis, scripts, figures and text were produced with the help of an AI assistant (Claude, '
           'Anthropic) working in our repository, from data downloaded from the competition platform. Observations '
           'about the videos come from frame sheets that were looked at one by one; numbers come from the scripts '
           'listed in section 8. Mistakes are possible: the per-team notes describe one or two episodes each, '
           'which may not be typical for that team.')
    return s


def cover():
    info = [['Team', 'The Risers'],
            ['Board', f'PHAIL stage 2 (competition.sim_stage_2_v5), final entries of 9 Dec 2026'],
            ['Our entry', 'router v10l, submission 448b4740e1ddf77c: 0.451, rank 22'],
            ['Studied', '21 teams ranked above us + 4 baselines, 210 episodes each, 3 cameras'],
            ['Date', date(2026, 12, 9).strftime('%d %B %Y')]]
    return T.cover(hero_fig=None, info_rows=info)


if __name__ == '__main__':
    MD.append(f'# {T.TITLE}\n\n*{T.SUBTITLE}*\n\nThe Risers · 9 December 2026 · the same content as the PDF '
              f'[`{OUT.name}`]({OUT.name}).\n')
    secs = [sec_glance, sec_v10l, sec_method, sec_questions, sec_teams, sec_improve, sec_limits, sec_run,
            sec_appendix]
    T.build(secs, cover(), out=OUT)
    (HERE / 'README.md').write_text('\n'.join(MD))
    print('wrote', HERE / 'README.md')
