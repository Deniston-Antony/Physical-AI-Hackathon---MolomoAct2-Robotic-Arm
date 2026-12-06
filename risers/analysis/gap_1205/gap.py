"""Where the points go (5 Dec): successes per board part and task type, our v10 runs (known routing) vs the board's
top 5 and ranks 6-10 (their best runs, from top10/replays_1205). Usage: python3 -I gap.py"""
import collections, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.join(HERE, '..', 'top10')
sys.path.insert(0, TOP)
from classify import task_type  # noqa: E402

RESULTS = os.path.join(HERE, '..', '..', 'results')
PARTS = ['molmo.stage_2', 'molmo.lab_v5', 'robolab.stage_2', 'robolab.lab_v5']
t2c = json.load(open(os.path.join(HERE, '..', 'v9', 'text2class.json')))
cls2type = {p: {c: task_type(p, txt) for txt, c in t2c[p].items()} for p in t2c}
cls2type['robolab.stage_2']['FoodPacking3CansTask'] = 'several objects'
OURS = [('v10h', '2649c2c7feb9c1c8'), ('v10f', '5e9f19db397a81fb'), ('v10e pi05', 'b299e70b1725eab'),
        ('v10d flux', '1bfcf81a6a9c0f4f'), ('v10c pi05', '740bcf175a9f67ab'), ('v9.2', 'dbbeb625c50de8d'),
        ('v8 v3+flux', '5130bcf58c89c42c')]


def ms_std_type(key):
    b = key.split('/')[2]
    for k, v in [('NextTo', 'place next to'), ('Color', 'place (long description)'), ('PickandPlace', 'pick and place'),
                 ('Pick', 'pick up'), ('Open', 'open'), ('Close', 'close')]:
        if k in b:
            return v
    return '?'


def ours(sid):
    out = {}
    for p in PARTS:
        f = os.path.join(RESULTS, f'{sid}.{p}.json')
        if not os.path.exists(f):
            continue
        sc = json.load(open(f))['scores']
        ty = collections.defaultdict(lambda: [0.0, 0])
        for k, v in sc['per_task'].items():
            typ = ms_std_type(k) if p == 'molmo.stage_2' else cls2type[p].get(k, '?')
            ty[typ][0] += v.get('score', v['successes']) if p == 'robolab.stage_2' and 'score' in v else v['successes']
            ty[typ][1] += v['trials']
        out[p] = (round(sc['primary'], 3), dict(ty))
    return out


teams = json.load(open(os.path.join(TOP, 'replays_1205', 'teams.json')))


def board(t):
    out = {}
    for p in PARTS:
        f = os.path.join(TOP, 'replays_1205', f"{t['tag']}.{p}.json")
        eps = json.load(open(f))['episodes']
        ty = collections.defaultdict(lambda: [0.0, 0])
        for e in eps:
            k = task_type(p, e['values']['task'])
            ty[k][0] += e['values']['outcome'] == 'Success'
            ty[k][1] += 1
        out[p] = (None, dict(ty))
    return out


rows = [(n, ours(s)) for n, s in OURS]
have = lambda t: all(os.path.exists(os.path.join(TOP, 'replays_1205', f"{t['tag']}.{p}.json")) for p in PARTS)
ranked = sorted([t for t in teams if not t['baseline']], key=lambda t: t['rank'])
print('no replays yet:', [t['name'] for t in ranked if not have(t)])
ranked = [t for t in ranked if have(t)]
groups = {'top 1-5': [board(t) for t in ranked[:5]], 'rank 6-10': [board(t) for t in ranked[5:10]]}
base = {t['name'][:12]: board(t) for t in teams if t['baseline']}
print('board top 5:', ', '.join(f"{t['name']} {t['total']:.3f}" for t in ranked[:5]))
print('baselines:', ', '.join(base))
for p in PARTS:
    types = sorted({k for _, r in rows if p in r for k in r[p][1]} | {k for g in groups.values() for b in g for k in b[p][1]})
    print(f'\n== {p}  (successes per type; RoboLab standard counts full successes on the board side)')
    head = ['type'.ljust(26), 'n'.rjust(3)] + [n[:10].rjust(10) for n, _ in rows] + [g.rjust(9) for g in groups] + [b[:9].rjust(9) for b in base]
    print(' '.join(head))
    for k in types:
        n = next((r[p][1][k][1] for _, r in rows if p in r and k in r[p][1]), 0)
        cells = [f"{r[p][1].get(k, [0, 0])[0]:.0f}".rjust(10) if p in r else '-'.rjust(10) for _, r in rows]
        cells += [f"{sum(b[p][1].get(k, [0, 0])[0] for b in g) / len(g):.1f}".rjust(9) for g in groups.values()]
        cells += [f"{b[p][1].get(k, [0, 0])[0]:.0f}".rjust(9) for b in base.values()]
        print(k[:26].ljust(26), str(n).rjust(3), ' '.join(cells))
    tot = [f"{sum(v[0] for v in r[p][1].values()):.0f}".rjust(10) if p in r else '-'.rjust(10) for _, r in rows]
    tot += [f"{sum(sum(v[0] for v in b[p][1].values()) for b in g) / len(g):.1f}".rjust(9) for g in groups.values()]
    tot += [f"{sum(v[0] for v in b[p][1].values()):.0f}".rjust(9) for b in base.values()]
    print('TOTAL'.ljust(26), '   ', ' '.join(tot))
