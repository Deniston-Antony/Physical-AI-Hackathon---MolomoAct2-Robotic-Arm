"""Successes per task type for our board runs (task-ID categorizer of github_repo/.../categorise_tasks.py).
Run from submit_log/results. Columns: v5 26 Nov, v5 29 Nov, v6, v7, v8, then the episode count."""
import collections, json
spec = '/home/antonlucy/Desktop/Deniston_projects/Competitions/Physical_AI_Competition/github_repo/risers/competition_runs/stage2_1124_1126/categorise_tasks.py'
ns = {}; exec(open(spec).read().split("# MolmoSpaces standard: the 50")[0], ns)
R = ['3075221bae52755', '4c7ecd42320e64b9', '532ead44f55097fd', '3596dabbbfd5a83c', '5130bcf58c89c42c', '7a2e6d59b12faca3']
pt = lambda s, p: json.load(open(f'{s}.{p}.json'))['scores']['per_task']
def cat(p, k):
    if p == 'molmo.stage_2': return ns['MOLMO_SETS'][k.split('/')[2]]
    if p == 'molmo.lab_v5': return ns['category'](k.split('/')[2].replace('DroidTask_', ''))
    return ns['category'](ns['snake'](k))
for p in ['molmo.stage_2', 'molmo.lab_v5', 'robolab.stage_2', 'robolab.lab_v5']:
    ts = [pt(r, p) for r in R]
    print('###', p)
    print('| type | v5 26Nov | v5 29Nov | v6 | v7 | v8 | v9 | n |')
    g = collections.defaultdict(lambda: [0] * (len(R) + 1))
    for k in ts[0]:
        if not all(k in t for t in ts): print('missing', k); continue
        c = cat(p, k)
        for i, t in enumerate(ts): g[c][i] += t[k]['successes']
        g[c][len(R)] += 1
    for c, v in sorted(g.items(), key=lambda t: -t[1][len(R)]):
        print('| ' + c + ' | ' + ' | '.join(str(round(x, 2)) for x in v[:len(R)]) + ' | ' + str(v[len(R)]) + ' |')
    tot = [round(sum(v[i] for v in g.values()), 2) for i in range(len(R))]
    print('| total | ' + ' | '.join(map(str, tot)) + f' | {sum(v[len(R)] for v in g.values())} |')
