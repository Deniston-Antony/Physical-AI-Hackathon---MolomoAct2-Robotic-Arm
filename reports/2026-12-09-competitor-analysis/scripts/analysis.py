"""Team-by-team analysis of the stage-2 board (final entries, 9 Dec 2026) against our entry (The Risers, v10l).

Inputs: replays/teams.json (board rows), results/episodes.jsonl (one line per episode: outcome, duration and the
video measurements of video_metrics.py), ../top10/classify.py (task type of a task text).
Outputs in results/:
  tasks.json            canonical tasks per set (text, occurrence, type, time limit, solved by how many teams)
  team_stats.json       per row and set: successes, outcomes, time use, movement, pauses, rhythm, failure modes
  h2h/<tag>.json        per team: head-to-head with us on every task, per set and per task type
  episodes_canon.csv    every episode with its canonical task id (for anyone who wants to dig further)
Usage: python3 analysis.py
"""
import collections
import csv
import itertools
import json
import getpass
import os
import statistics as st
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'top10'))
from classify import task_type  # noqa: E402

US = 'd2504d'
EVALS = ['molmo.stage_2', 'molmo.lab_v5', 'robolab.stage_2', 'robolab.lab_v5']
SET_NAME = {'molmo.stage_2': 'MS standard', 'molmo.lab_v5': 'MS lab', 'robolab.stage_2': 'RL standard',
            'robolab.lab_v5': 'RL lab'}
R = os.path.join(HERE, 'results')
os.makedirs(os.path.join(R, 'h2h'), exist_ok=True)

teams = json.load(open(os.path.join(HERE, 'replays', 'teams.json')))
eps = [json.loads(l) for l in open(os.path.join(R, 'episodes.jsonl'))]
# one line per (team, set, index); a re-run of a job may have written a set twice
seen, uniq = set(), []
for e in eps:
    k = (e['tag'], e['eval'], e['index'])
    if k not in seen:
        seen.add(k)
        uniq.append(e)
eps = uniq
by = collections.defaultdict(list)
for e in eps:
    by[(e['tag'], e['eval'])].append(e)


# ---- canonical task ids: same text -> same task; repeated texts are told apart by the first frame -----------------
def thumb_dist(a, b):
    return float(np.abs(np.asarray(a, float) - np.asarray(b, float)).mean()) if a and b else 0.0


# The replays' "exterior" video is the left or the right shoulder camera, varying per episode (about half of all
# episodes of a task show the other side). So repeated texts are matched on the closer of both cameras.
VIDEOS = os.environ.get('RISERS_VIDEOS', f'/media/{getpass.getuser()}/Deniston2TB/Physical AI Hackathon - '
                           'trained_models/competition_videos_1209')
_folder = {f.split('_')[1]: f for f in os.listdir(VIDEOS) if os.path.isdir(os.path.join(VIDEOS, f))}
_thumb2 = {}


def thumbs(e):
    k = (e['tag'], e['eval'], e['index'])
    if k not in _thumb2:
        import video_metrics as vm
        p = os.path.join(VIDEOS, _folder[e['tag']], e['eval'], f"ep{e['index']:03d}_image.exterior_2.mp4")
        _thumb2[k] = vm.first_frame_thumb(p)
    return [e['thumb'], _thumb2[k]]


def pair_dist(a, b):
    return min(thumb_dist(x, y) for x in thumbs(a) for y in thumbs(b))


canon = {}  # (tag, eval, index) -> task id
tasks = {}
for ev in EVALS:
    ref = sorted(by[(US, ev)], key=lambda e: e['index'])
    ref_by_text = collections.defaultdict(list)
    for e in ref:
        ref_by_text[e['task']].append(e)
    for text, rs in ref_by_text.items():
        for j, r in enumerate(rs):
            tid = f'{text} #{j + 1}' if len(rs) > 1 else text
            tasks[(ev, tid)] = {'eval': ev, 'id': tid, 'text': text, 'type': task_type(ev, text), 'limit_s': 0.0,
                                'solved_by': 0, 'teams': 0}
    for t in teams:
        mine = collections.defaultdict(list)
        for e in by[(t['tag'], ev)]:
            mine[e['task']].append(e)
        for text, es in mine.items():
            rs = ref_by_text.get(text, [])
            if len(rs) <= 1:
                for e in es:
                    canon[(t['tag'], ev, e['index'])] = text
                continue
            # the assignment of this team's repeats to ours with the smallest total first-frame distance
            best = min(itertools.permutations(range(len(rs)), len(es)),
                       key=lambda p: sum(pair_dist(es[i], rs[p[i]]) for i in range(len(es))))
            for i, e in enumerate(es):
                canon[(t['tag'], ev, e['index'])] = f'{text} #{best[i] + 1}'

for e in eps:
    e['tid'] = canon[(e['tag'], e['eval'], e['index'])]
    k = (e['eval'], e['tid'])
    tasks[k]['limit_s'] = max(tasks[k]['limit_s'], e['duration_s'])
ranked = [t for t in teams if not t['baseline']]
for e in eps:
    if any(t['tag'] == e['tag'] for t in ranked):
        tasks[(e['eval'], e['tid'])]['teams'] += 1
        tasks[(e['eval'], e['tid'])]['solved_by'] += e['outcome'] == 'Success'


# ---- per team and set ----------------------------------------------------------------------------------------------
def med(xs):
    xs = [x for x in xs if x is not None]
    return float(st.median(xs)) if xs else None


def fail_mode(e):
    if e['never_moved']:
        return 'never moved'
    if e['end_idle_s'] >= 0.3 * e['duration_s']:
        return 'froze / gave up'
    if e['active_s'] > 0 and e['pause_s'] >= 0.3 * e['active_s']:
        return 'stop-and-go'
    return 'kept trying'


def stats(es):
    succ = [e for e in es if e['outcome'] == 'Success']
    fail = [e for e in es if e['outcome'] != 'Success']
    lim = {e['tid']: tasks[(e['eval'], e['tid'])]['limit_s'] for e in es}
    rhythm = [round(e['period_s'], 2) for e in es if e['period_s'] and e['period_strength'] >= 0.2]
    modes = collections.Counter(fail_mode(e) for e in fail)
    oc = collections.Counter(e['outcome'] for e in es)
    return {
        'n': len(es), 'success': len(succ), 'rate': len(succ) / max(len(es), 1),
        'outcomes': dict(oc),
        'time_to_success_s': med([e['duration_s'] for e in succ]),
        'time_used_share': med([e['duration_s'] / lim[e['tid']] for e in succ]),
        'first_move_s': med([e['first_move_s'] for e in es]),
        'move_share': med([e['move_frac'] for e in es if not e['never_moved']]),
        'pauses_per_min': med([e['pauses_per_min'] for e in es if not e['never_moved']]),
        'pause_share': med([e['pause_s'] / e['active_s'] for e in es if e['active_s'] > 0]),
        'pause_max_s': med([e['pause_max_s'] for e in es if not e['never_moved']]),
        'stalls_per_min': med([e['stalls_per_min'] for e in es if not e['never_moved']]),
        'stall_ms': med([e['stall_med_ms'] for e in es]),
        'rhythm_share': len(rhythm) / max(len(es), 1),
        'rhythm_s': (collections.Counter(rhythm).most_common(1)[0][0] if rhythm else None),
        'speed': med([e['speed'] for e in es]),
        'end_idle_share_fail': med([e['end_idle_s'] / e['duration_s'] for e in fail]),
        'fail_modes': dict(modes),
        'never_moved': sum(e['never_moved'] for e in es),
        'succ_pauses_per_min': med([e['pauses_per_min'] for e in succ]),
        'succ_move_share': med([e['move_frac'] for e in succ]),
        'by_type': {ty: [sum(e['outcome'] == 'Success' for e in es if tasks[(e['eval'], e['tid'])]['type'] == ty),
                         sum(1 for e in es if tasks[(e['eval'], e['tid'])]['type'] == ty)]
                    for ty in sorted({tasks[(e['eval'], e['tid'])]['type'] for e in es})},
    }


team_stats = {}
for t in teams:
    team_stats[t['tag']] = {'name': t['name'], 'rank': t['rank'], 'baseline': t['baseline'], 'total': t['total'],
                            'ms': t['ms'], 'rl': t['rl'], 'sets': {}}
    for ev in EVALS:
        team_stats[t['tag']]['sets'][ev] = stats(by[(t['tag'], ev)])
    team_stats[t['tag']]['all'] = stats([e for ev in EVALS for e in by[(t['tag'], ev)]])
    # the video motion measure is well calibrated in MolmoSpaces only (see calibration.json), so keep the two apart
    team_stats[t['tag']]['ms_all'] = stats([e for ev in EVALS[:2] for e in by[(t['tag'], ev)]])
    team_stats[t['tag']]['rl_all'] = stats([e for ev in EVALS[2:] for e in by[(t['tag'], ev)]])
json.dump(team_stats, open(os.path.join(R, 'team_stats.json'), 'w'), indent=1)

# ---- head to head with us ------------------------------------------------------------------------------------------
idx = {(e['tag'], e['eval'], e['tid']): e for e in eps}


def paired_ratio(tag, ev, key):
    rs = []
    for (ev2, tid), tk in tasks.items():
        if ev2 != ev:
            continue
        a, b = idx.get((tag, ev, tid)), idx.get((US, ev, tid))
        if a and b and a.get(key) and b.get(key):
            rs.append(a[key] / b[key])
    return med(rs)


for t in teams:
    if t['tag'] == US:
        continue
    h = {'tag': t['tag'], 'name': t['name'], 'rank': t['rank'], 'sets': {}}
    for ev in EVALS:
        rows, cnt = [], collections.Counter()
        for (ev2, tid), tk in sorted(tasks.items()):
            if ev2 != ev:
                continue
            a, b = idx.get((t['tag'], ev, tid)), idx.get((US, ev, tid))
            if not a or not b:
                continue
            sa, sb = a['outcome'] == 'Success', b['outcome'] == 'Success'
            k = 'both' if sa and sb else 'only them' if sa else 'only us' if sb else 'neither'
            cnt[k] += 1
            rows.append({'task': tid, 'type': tk['type'], 'them': a['outcome'], 'us': b['outcome'], 'result': k,
                         'them_s': round(a['duration_s'], 1), 'us_s': round(b['duration_s'], 1),
                         'limit_s': round(tk['limit_s']), 'solved_by': tk['solved_by'],
                         'them_mode': None if sa else fail_mode(a), 'us_mode': None if sb else fail_mode(b),
                         'them_index': a['index'], 'us_index': b['index']})
        both = [r for r in rows if r['result'] == 'both']
        h['sets'][ev] = {
            'counts': dict(cnt), 'tasks': rows,
            # on tasks both solve: how much faster they are (ratio of times, < 1 = faster than us)
            'time_ratio_both': med([r['them_s'] / r['us_s'] for r in both]),
            'speed_ratio': paired_ratio(t['tag'], ev, 'speed'),
            'first_move_ratio': paired_ratio(t['tag'], ev, 'first_move_s'),
        }
    json.dump(h, open(os.path.join(R, 'h2h', f"{t['tag']}.json"), 'w'), indent=1)

# ---- tasks and episodes --------------------------------------------------------------------------------------------
tl = sorted(tasks.values(), key=lambda x: (EVALS.index(x['eval']), -x['solved_by'], x['id']))
for tk in tl:
    u = idx.get((US, tk['eval'], tk['id']))
    tk['us'] = u['outcome'] if u else None
    tk['top5_solved'] = sum(idx.get((t['tag'], tk['eval'], tk['id']), {}).get('outcome') == 'Success'
                            for t in ranked if t['rank'] <= 5)
json.dump(tl, open(os.path.join(R, 'tasks.json'), 'w'), indent=1)
with open(os.path.join(R, 'episodes_canon.csv'), 'w', newline='') as f:
    cols = ['tag', 'eval', 'index', 'tid', 'outcome', 'duration_s', 'first_move_s', 'move_frac', 'pauses',
            'pause_s', 'pause_max_s', 'end_idle_s', 'stalls_per_min', 'stall_med_ms', 'period_s',
            'period_strength', 'speed', 'ext_activity', 'never_moved']
    w = csv.writer(f)
    w.writerow(cols)
    for e in sorted(eps, key=lambda e: (e['tag'], e['eval'], e['index'])):
        w.writerow([e.get(c) if not isinstance(e.get(c), float) else round(e[c], 4) for c in cols])
print('teams', len(teams), 'episodes', len(eps), 'tasks', len(tasks))
for t in teams:
    s = team_stats[t['tag']]
    print(f"{str(t['rank']):>4} {t['name'][:22]:22s} " + ' '.join(
        f"{SET_NAME[ev][:5]} {s['sets'][ev]['success']:2d}/{s['sets'][ev]['n']}" for ev in EVALS) +
        f" | first {s['all']['first_move_s']}, move {s['all']['move_share'] and round(s['all']['move_share'], 2)},"
        f" pauses/min {s['all']['pauses_per_min'] and round(s['all']['pauses_per_min'], 1)}")
