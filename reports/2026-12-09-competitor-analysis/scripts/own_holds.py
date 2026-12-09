"""Our own board runs from the full platform downloads: per set, successes, outcome mix, episode seconds and the
platform's hold time (seconds the robot waited for the next actions) and late/dropped actions.
Usage: python3 own_holds.py <label=download dir> ... -> results/own_runs.json"""
import glob, json, os, sys
import numpy as np
import pyarrow.parquet as pq
out = {}
SETS = {'molmo.stage_2': 'v10e_ms_std', 'molmo.lab_v5': 'v10e_ms_lab', 'robolab.stage_2': 'v10e_rl_std', 'robolab.lab_v5': 'v10e_rl_lab'}
for arg in sys.argv[1:]:
    label, d = arg.split('=', 1)
    out[label] = {}
    for ev, old in SETS.items():
        sub = os.path.join(d, ev) if os.path.isdir(os.path.join(d, ev)) else os.path.join(d, old)
        rows = [json.load(open(f)) for f in glob.glob(os.path.join(sub, '**', 'static.json'), recursive=True)]
        if not rows:
            continue
        g = lambda k: np.array([float(r.get(k) or 0) for r in rows])
        hold = g('inference.policy.eval.schedule.hold_sum_ms') / 1000
        files = glob.glob(os.path.join(sub, '**', 'static.json'), recursive=True)
        sched = np.array([pq.read_metadata(os.path.join(os.path.dirname(f), 'robot_state.q.parquet')).num_rows / 15
                          for f in files])  # true episode seconds (15 frames per second)
        rows = [json.load(open(f)) for f in files]
        hold = g('inference.policy.eval.schedule.hold_sum_ms') / 1000
        oc = {}
        for r in rows:
            oc[r.get('eval.outcome')] = oc.get(r.get('eval.outcome'), 0) + 1
        out[label][ev] = {'episodes': len(rows), 'success': int(sum(bool(r.get('eval.success')) for r in rows)),
                          'outcomes': oc, 'episode_s_mean': float(sched.mean()), 'hold_s_mean': float(hold.mean()),
                          'hold_share': float(hold.sum() / max(sched.sum(), 1e-9)),
                          'hold_per_min': float(hold.sum() / max(sched.sum(), 1e-9) * 60), 'hold_max_ms_median': float(np.median(g('inference.policy.eval.schedule.hold_max_ms'))),
                          'dropped_mean': float(g('inference.policy.eval.schedule.dropped').mean())}
        print(label, ev, json.dumps(out[label][ev]))
json.dump(out, open('results/own_runs.json', 'w'), indent=1)
