"""Markdown tables for the README: stage-2 board results split by test set, and tasks solved per task type in each
set (our runs against the top teams of 5 December). Usage: python3 -I readme_tables.py > tables.md"""
import collections, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.join(HERE, '..', 'top10')
sys.path.insert(0, TOP)
from classify import task_type  # noqa: E402

RES = os.path.join(HERE, '..', '..', 'results')
t2c = json.load(open(os.path.join(HERE, '..', 'v9', 'text2class.json')))
cls2type = {p: {c: task_type(p, txt) for txt, c in t2c[p].items()} for p in t2c}
cls2type['robolab.stage_2']['FoodPacking3CansTask'] = 'several objects'
SETS = [('molmo.stage_2', 'MolmoSpaces standard', 50), ('molmo.lab_v5', 'MolmoSpaces lab', 55),
        ('robolab.stage_2', 'RoboLab standard (partial credit)', 50), ('robolab.lab_v5', 'RoboLab lab', 55)]
F, P, V, V3, C = 'FLUX', 'π0.5', 'v3', 'v3 + FLUX', 'Cosmos3'
RUNS = [  # date, name, submission, model per set
    ('26 Nov', 'v5', '3075221bae52755', (V, F, F, F)),
    ('29 Nov', 'v5 again', '4c7ecd42320e64b9', (V, F, F, F)),
    ('29 Nov', 'v6', '532ead44f55097fd', (V, F, F, F)),
    ('30 Nov', 'v7', '3596dabbbfd5a83c', (V, V, F, F)),
    ('30 Nov', '**v8** (best total)', '5130bcf58c89c42c', (V, V3, F, F)),
    ('1 Dec', 'v9', '7a2e6d59b12faca3', (V, 'v3 + π0.5', P, P)),
    ('1 Dec', 'v9.1', '1634a60cdb3c9f0a', (V, 'v3 + π0.5', P, P)),
    ('2 Dec', 'Cosmos3 int8', '554ad97f02222640', (C, C, C, C)),
    ('2 Dec', 'v9.2', 'dbbeb625c50de8d', (V, 'v3 + π0.5', P, P)),
    ('3 Dec', 'v10c', '740bcf175a9f67ab', (P, P, P, P)),
    ('3 Dec', 'v10d', '1bfcf81a6a9c0f4f', (V, F, F, F)),
    ('4 Dec', 'v10e', 'b299e70b1725eab', (V, P, P, P)),
    ('4 Dec', 'v10f', '5e9f19db397a81fb', (V, P, F, P)),
    ('5 Dec', 'v10h', '2649c2c7feb9c1c8', (V, P, F, P)),
    ('5 Dec', '**v10i** (last)', '12eccdc8bd4287be', (V, 'π0.5 faster', F, 'π0.5 faster')),
]


def ms_std_type(key):
    b = key.split('/')[2]
    for k, v in [('NextTo', 'place next to'), ('Color', 'place (long description)'), ('PickandPlace', 'pick and place'),
                 ('Pick', 'pick up'), ('Open', 'open'), ('Close', 'close')]:
        if k in b:
            return v
    return '?'


def load(sid, p):
    sc = json.load(open(os.path.join(RES, f'{sid}.{p}.json')))['scores']
    ty = collections.defaultdict(lambda: [0, 0])
    for k, v in sc['per_task'].items():
        t = ms_std_type(k) if p == 'molmo.stage_2' else cls2type[p].get(k, '?')
        ty[t][0] += v['successes']
        ty[t][1] += v['trials']
    return sc['primary'], sum(v['successes'] for v in sc['per_task'].values()), dict(ty)


data = {r[2]: {p: load(r[2], p) for p, _, _ in SETS} for r in RUNS}
print('### Stage-2 results split by test set\n')
print('Board `competition.sim_stage_2_v5` (from 26 November). One table per test set, newest first. "vs previous" compares'
      ' with the run above it in time; "vs best" with the best score on this set before that run. The total is the mean of'
      ' MolmoSpaces (standard and lab) and RoboLab (standard and lab).\n')
for i, (p, title, n) in enumerate(SETS):
    print(f'#### {title} ({n} episodes)\n')
    print('| Date | Router | Model on this set | Solved | Score | vs previous | vs best before |')
    print('|---|---|---|---|---|---|---|')
    rows, prev, best = [], None, None
    for date, name, sid, models in RUNS:
        sc, succ, _ = data[sid][p]
        dp = '–' if prev is None else f'{sc - prev:+.3f}'
        db = '–' if best is None else f'{sc - best:+.3f}'
        mark = f'**{sc:.3f}**' if best is not None and sc > best else f'{sc:.3f}'
        rows.append(f'| {date} | {name} | {models[i]} | {succ}/{n} | {mark} | {dp} | {db} |')
        prev, best = sc, sc if best is None else max(best, sc)
    print('\n'.join(reversed(rows)) + '\n')

# task types per set: our main runs against the top teams
teams = json.load(open(os.path.join(TOP, 'replays_1205', 'teams.json')))
have = lambda t: all(os.path.exists(os.path.join(TOP, 'replays_1205', f"{t['tag']}.{p}.json")) for p, _, _ in SETS)
ranked = [t for t in sorted([t for t in teams if not t['baseline']], key=lambda t: t['rank']) if have(t)][:5]
stock = [t for t in teams if t['baseline'] and t['name'].startswith('pi0.5')][0]


def board(t, p):
    ty = collections.Counter()
    for e in json.load(open(os.path.join(TOP, 'replays_1205', f"{t['tag']}.{p}.json")))['episodes']:
        ty[task_type(p, e['values']['task'])] += e['values']['outcome'] == 'Success'
    return ty


COLS = [('v8', '5130bcf58c89c42c'), ('v9.2', 'dbbeb625c50de8d'), ('v10d (FLUX)', '1bfcf81a6a9c0f4f'),
        ('v10e (π0.5)', 'b299e70b1725eab'), ('v10h', '2649c2c7feb9c1c8'), ('v10i', '12eccdc8bd4287be')]
print('### Tasks solved per task type in each test set\n')
print('Our main runs against the mean of the five best teams with published episodes on 5 December ('
      + ', '.join(t['name'] for t in ranked) + ') and the stock π0.5 baseline. RoboLab standard counts full successes only.'
      ' The model that ran each set is in the tables above.\n')
for p, title, n in SETS:
    tops = [board(t, p) for t in ranked]
    st = board(stock, p)
    types = sorted({k for _, s in COLS for k in data[s][p][2]} | {k for b in tops for k in b})
    print(f'#### {title}\n')
    print('| Task type | Tasks | ' + ' | '.join(c for c, _ in COLS) + ' | Top 5 mean | Stock π0.5 | v10i vs top 5 |')
    print('|---|---|' + '---|' * (len(COLS) + 3))
    for k in types:
        nn = next((data[s][p][2][k][1] for _, s in COLS if k in data[s][p][2]), 0)
        ours = [data[s][p][2].get(k, [0, 0])[0] for _, s in COLS]
        tm = sum(b[k] for b in tops) / len(tops)
        print(f'| {k} | {nn} | ' + ' | '.join(str(x) for x in ours) + f' | {tm:.1f} | {st[k]} | {ours[-1] - tm:+.1f} |')
    tot = [data[s][p][1] for _, s in COLS]
    tm = sum(sum(b.values()) for b in tops) / len(tops)
    print(f'| **All** | {n} | ' + ' | '.join(f'**{x}**' for x in tot) + f' | **{tm:.1f}** | **{sum(st.values())}** | **{tot[-1] - tm:+.1f}** |\n')
