"""Frame sheets for the report: per team, (A) a task it solves and we fail, and (B) a task it fails
(preferably one we solve), each shown for both runs. Plus overview sheets of the tasks that most teams solve
and we fail. Writes report/figures/sheets/*.png and results/sheets.json (what each sheet shows).
Usage: python3 pick_sheets.py
"""
import collections
import csv
import json
import os

import sheets

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, 'results')
OUT = os.path.join(HERE, 'report', 'figures', 'sheets')
os.makedirs(OUT, exist_ok=True)
US = 'd2504d'
EVALS = ['molmo.stage_2', 'molmo.lab_v5', 'robolab.stage_2', 'robolab.lab_v5']
SET = {'molmo.stage_2': 'MS std', 'molmo.lab_v5': 'MS lab', 'robolab.stage_2': 'RL std', 'robolab.lab_v5': 'RL lab'}
teams = json.load(open(os.path.join(HERE, 'replays', 'teams.json')))
folder = {}
for f in os.listdir(sheets.ROOT):
    if '_' in f and os.path.isdir(os.path.join(sheets.ROOT, f)):
        folder[f.split('_')[1]] = f
above = sorted([t for t in teams if not t['baseline'] and t['tag'] != US], key=lambda t: t['rank'])
used = collections.Counter()
plan = {}
for t in above:
    h = json.load(open(os.path.join(R, 'h2h', f"{t['tag']}.json")))
    # the set where this team gains most on us
    gain = {ev: h['sets'][ev]['counts'].get('only them', 0) - h['sets'][ev]['counts'].get('only us', 0) for ev in EVALS}
    order = sorted(EVALS, key=lambda ev: -gain[ev])
    a = None
    for ev in order:
        cand = [r for r in h['sets'][ev]['tasks'] if r['result'] == 'only them']
        if cand:
            # a task that many teams solve (so our failure matters), not yet shown for another team
            a = max(cand, key=lambda r: (r['solved_by'] - 6 * used[(ev, r['task'])], -r['them_s']))
            a['eval'] = ev
            break
    b = None
    for ev in EVALS[::-1]:
        cand = [r for r in h['sets'][ev]['tasks'] if r['result'] == 'only us']
        if cand:
            b = max(cand, key=lambda r: (r['solved_by'] - 6 * used[(ev, r['task'])]))
            b['eval'] = ev
            break
    if b is None:
        cand = [(ev, r) for ev in EVALS for r in h['sets'][ev]['tasks'] if r['result'] == 'neither']
        ev, b = max(cand, key=lambda x: x[1]['solved_by'])
        b['eval'] = ev
    rows = []
    for r in (a, b):
        if r is None:
            continue
        used[(r['eval'], r['task'])] += 1
        rows.append((f"{t['name']}  [{SET[r['eval']]}] {r['task'][:70]}", folder[t['tag']], r['eval'],
                     r['them_index'], r['them']))
        rows.append((f"The Risers  [{SET[r['eval']]}] same task", folder[US], r['eval'], r['us_index'], r['us']))
    png = os.path.join(OUT, f"team_{t['rank']:02d}.jpg")
    sheets.make_sheet(rows, png, n=7)
    plan[t['tag']] = {'rank': t['rank'], 'name': t['name'], 'png': os.path.relpath(png, HERE),
                      'A': a, 'B': b}
    print(t['rank'], t['name'], '| A', a and (SET[a['eval']], a['task'], a['them_s'], a['us_mode']),
          '| B', b and (SET[b['eval']], b['task'], b['result'], b['them_mode']))

# overview: the tasks most teams solve and we fail (three, from different sets where possible)
tl = json.load(open(os.path.join(R, 'tasks.json')))
lost = sorted([x for x in tl if x['us'] != 'Success'], key=lambda x: -x['solved_by'])
pick, seen = [], set()
for x in lost:
    if x['eval'] not in seen:
        pick.append(x)
        seen.add(x['eval'])
    if len(pick) == 3:
        break
ep = collections.defaultdict(dict)
for c in list(csv.reader(open(os.path.join(R, 'episodes_canon.csv'))))[1:]:
    ep[(c[1], c[3])][c[0]] = (int(c[2]), c[4])
overview = []
for k, x in enumerate(pick):
    runs = ep[(x['eval'], x['id'])]
    rows = []
    for t in above[:3]:
        if t['tag'] in runs:
            i, oc = runs[t['tag']]
            rows.append((f"{t['rank']}. {t['name']}", folder[t['tag']], x['eval'], i, oc))
    i, oc = runs[US]
    rows.append(('The Risers (v10l)', folder[US], x['eval'], i, oc))
    png = os.path.join(OUT, f'overview_{k + 1}.jpg')
    sheets.make_sheet(rows, png, n=7, title=f"[{SET[x['eval']]}] {x['id']}  - solved by {x['solved_by']} of 22 ranked rows")
    overview.append({'png': os.path.relpath(png, HERE), 'task': x})
    print('overview', x['eval'], x['id'], x['solved_by'])
json.dump({'teams': plan, 'overview': overview}, open(os.path.join(R, 'sheets.json'), 'w'), indent=1)
