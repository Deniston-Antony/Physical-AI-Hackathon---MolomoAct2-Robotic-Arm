"""Camera side per RoboLab task (FLUX's left/right check in v8's log) against pi0.5 and FLUX success. Run from submit_log."""
import json, re, glob, collections
lines = set()
for f in glob.glob('results/5130bcf58c89c42c.*.policy.log'): lines |= set(open(f).read().splitlines())
def ts(l):
    m = re.match(r'(\d\d:\d\d:\d\d) \[router\]', l) or re.match(r'\[flux\] (\d\d:\d\d:\d\d\.\d+)', l)
    return m.group(1) if m else None
ev = sorted([(ts(l), 'route' in l, l) for l in lines if ts(l) and ('route FLUX' in l or 'shoulder camera' in l)], key=lambda e: (e[0][:8], not e[1], e[0]))
side = collections.defaultdict(list); pend = []
for _, _, l in ev:
    if 'route FLUX' in l:
        mm = re.search(r"route FLUX \((\w+)[^)]*\): (['\"])(.*)\2$", l); pend.append((mm.group(1), mm.group(3)))
    elif pend:
        sim, t = pend.pop(0); side[(sim, t)].append(re.search(r'is the (\w+) shoulder', l).group(1))
m = json.load(open('analysis/v9/text2class.json'))
R5 = ['3075221bae52755', '4c7ecd42320e64b9', '532ead44f55097fd', '3596dabbbfd5a83c', '5130bcf58c89c42c']
out = {}
for p, f in [('robolab.stage_2', 'rl_std'), ('robolab.lab_v5', 'rl_lab')]:
    v9 = json.load(open(f'results/7a2e6d59b12faca3.{p}.json'))['scores']['per_task']
    stock = {m[p].get(e['values']['task']): e['values']['outcome'] == 'Success' for e in json.load(open(f'analysis/v9/stock_pi05_{f}.json'))['episodes']}
    fx = {k: sum(json.load(open(f'results/{r}.{p}.json'))['scores']['per_task'][k]['successes'] for r in R5) / 5 for k in v9}
    agg = collections.defaultdict(lambda: [0, 0, 0, 0.0]); mixed = 0
    for t, c in m[p].items():
        ss = side.get(('RoboLab', t), [])
        if len(set(ss)) > 1: mixed += 1
        sd = collections.Counter(ss).most_common(1)[0][0] if ss else '?'
        out[c] = sd
        a = agg[sd]; a[0] += 1; a[1] += v9[c]['successes']; a[2] += stock.get(c, 0); a[3] += fx[c]
    print(p, f'(tasks with mixed answers: {mixed})')
    for k, v in sorted(agg.items()):
        print(f'  image.exterior = {k:5s} shoulder: {v[0]:2d} tasks | pi0.5 v9 {v[1]:2d} ({v[1]/v[0]:.0%}) | stock pi0.5 {v[2]:2d} ({v[2]/v[0]:.0%}) | FLUX mean {v[3]:4.1f} ({v[3]/v[0]:.0%})')
json.dump(out, open('analysis/v9/camera_side.json', 'w'), indent=1)
