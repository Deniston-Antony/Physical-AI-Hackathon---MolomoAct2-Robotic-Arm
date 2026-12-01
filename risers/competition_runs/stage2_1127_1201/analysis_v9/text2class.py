"""Map board task texts to task class names, using v8's replay (text, duration, outcome) and v8's result (class, sim_s, success).
Writes text2class.json: {part: {text: class}}."""
import json, re, itertools
def words(s):
    s = re.sub(r'([a-z])([A-Z])', r'\1 \2', s.replace('Task', '').replace('DroidTask_', '').replace('_', ' '))
    return {w.lower().rstrip('s') for w in re.findall(r'[A-Za-z]+', s) if len(w) > 2}
out = {}
for rp, p in [('replay_robolab_std', 'robolab.stage_2'), ('replay_robolab_lab', 'robolab.lab_v5'), ('replay_molmo_lab', 'molmo.lab_v5')]:
    eps = json.load(open(f'analysis/v8/{rp}.json'))['episodes']
    sc = json.load(open(f'results/5130bcf58c89c42c.{p}.json'))['scores']
    sts = sc['sim_time']
    pairs = []
    for i, e in enumerate(eps):
        for j, s in enumerate(sts):
            succ = sc['per_task'][s['task']]['successes'] > 0
            if abs(e['duration_s'] - s['sim_s']) < 1.0 and succ == (e['values']['outcome'] == 'Success'):
                pairs.append((len(words(e['values']['task']) & words(s['task'].split('/')[2] if '/' in s['task'] else s['task'])), i, j))
    pairs.sort(reverse=True)
    ui, uj, m = set(), set(), {}
    for sco, i, j in pairs:
        if i in ui or j in uj: continue
        ui.add(i); uj.add(j); m[eps[i]['values']['task']] = sts[j]['task']
    print(p, 'matched', len(m), 'of', len(eps), '; unmatched texts:', [eps[i]['values']['task'] for i in range(len(eps)) if i not in ui][:5])
    out[p] = m
json.dump(out, open('analysis/v9/text2class.json', 'w'), indent=1)
