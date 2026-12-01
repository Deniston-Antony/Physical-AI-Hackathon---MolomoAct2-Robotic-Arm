"""Expected board total and run-to-run spread of router setups, from per-task success rates of our board runs and the
stock pi0.5 run (Monte Carlo, each episode an independent draw with the task's rate). Run from submit_log."""
import json, re, random, statistics as st
m = json.load(open('analysis/v9/text2class.json'))
R5 = ['3075221bae52755', '4c7ecd42320e64b9', '532ead44f55097fd', '3596dabbbfd5a83c', '5130bcf58c89c42c']; V9 = '7a2e6d59b12faca3'
pt = lambda s, p: json.load(open(f'results/{s}.{p}.json'))['scores']['per_task']
stock = {f: {m.get(p, {}).get(e['values']['task'], e['values']['task']): float(e['values']['outcome'] == 'Success')
             for e in json.load(open(f'analysis/v9/stock_pi05_{f}.json'))['episodes']}
         for f, p in [('rl_std', 'robolab.stage_2'), ('rl_lab', 'robolab.lab_v5'), ('ms_lab', 'molmo.lab_v5'), ('ms_std', 'molmo.stage_2')]}
mean = lambda xs: sum(xs) / len(xs)
# MolmoSpaces standard on v3: 6 runs
ms_std = {k: mean([pt(r, 'molmo.stage_2')[k]['successes'] for r in R5 + [V9]]) for k in pt(V9, 'molmo.stage_2')}
# stock pi0.5 on MS std open tasks, by text
st_open = [v for k, v in stock['ms_std'].items() if k.startswith('open ')]
log = open(f'results/{V9}.molmo.lab_v5.policy.log').read()
v3t = {m['molmo.lab_v5'][t] for t in re.findall(r"route v3 \(MolmoSpaces[^)]*\): '(.*)'", log)}
lab = pt(V9, 'molmo.lab_v5')
ms_lab_v3 = {k: mean([pt(r, 'molmo.lab_v5')[k]['successes'] for r in ['3596dabbbfd5a83c', '5130bcf58c89c42c', V9]]) for k in lab if k in v3t}
ms_lab_pi = {k: mean([lab[k]['successes'], stock['ms_lab'][k]]) for k in lab if k not in v3t}
ms_lab_fx = {k: mean([pt(r, 'molmo.lab_v5')[k]['successes'] for r in ['3075221bae52755', '4c7ecd42320e64b9', '532ead44f55097fd', '5130bcf58c89c42c']]) for k in lab if k not in v3t}
rs, rl = pt(V9, 'robolab.stage_2'), pt(V9, 'robolab.lab_v5')
# stock pi0.5's replay has only pass/fail, while RoboLab scores partial credit (stock 0.508, v9 0.468): use v9's scores
rl_std_pi = {k: rs[k]['mean_subtask_score'] for k in rs}
rl_std_fx = {k: mean([pt(r, 'robolab.stage_2')[k]['mean_subtask_score'] for r in R5]) for k in rs}
rl_lab_pi = {k: mean([rl[k]['successes'], stock['rl_lab'][k]]) for k in rl}
rl_lab_fx = {k: mean([pt(r, 'robolab.lab_v5')[k]['successes'] for r in R5]) for k in rl}
ms_std_open = dict(ms_std); opens = [k for k in ms_std if 'FrankaOpen' in k]
for k in opens: ms_std_open[k] = mean(st_open)
setups = {
    'v8 (v3 + FLUX)': [ms_std, ms_lab_v3 | ms_lab_fx, rl_std_fx, rl_lab_fx],
    'v9 (v3 + pi0.5)': [ms_std, ms_lab_v3 | ms_lab_pi, rl_std_pi, rl_lab_pi],
    'v9 + "open" -> pi0.5': [ms_std_open, ms_lab_v3 | ms_lab_pi, rl_std_pi, rl_lab_pi],
    '3 models, RoboLab -> FLUX': [ms_std, ms_lab_v3 | ms_lab_pi, rl_std_fx, rl_lab_fx],
    '3 models, RoboLab lab -> pi0.5': [ms_std, ms_lab_v3 | ms_lab_pi, rl_std_fx, rl_lab_pi],
}
def total(parts, draw):
    a, b, c, d = [sum(draw(p) for p in part.values()) for part in parts]
    return 0.5 * (a + b) / 105 + 0.5 * (c + d) / 105
random.seed(1)
for name, parts in setups.items():
    exp = total(parts, lambda p: p)
    sims = [total(parts, lambda p: float(random.random() < p)) for _ in range(4000)]
    sd = st.pstdev(sims)
    best = lambda n: mean([max(random.sample(sims, n)) for _ in range(2000)])
    print(f'{name:32s} expected {exp:.3f}  sd {sd:.3f}  P(>0.552) {mean([s > 0.552 for s in sims]):.2f}  '
          f'expected best of 5 {best(5):.3f}, of 10 {best(10):.3f}')
print('MS std open tasks: v3 mean', round(sum(ms_std[k] for k in opens), 2), 'of', len(opens), '| stock pi0.5', st_open)
