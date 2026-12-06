"""Which downloaded episodes would v10h answer from FLUX's plans (the real-robot route, a task not worded 'pick')?
Worst cases as in test_v10g.py: the simulator state with the largest |dq| before the first command, the real-robot
state with the smallest."""
import glob, collections, importlib.util, sys
import msgpack, numpy as np, pyarrow.parquet as pq
ROOT = '/media/antonlucy/Deniston2TB/Physical AI Hackathon - trained_models/board_downloads_1204'
spec = importlib.util.spec_from_file_location('front', 'router_v10h/front.py'); g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
def arr(v): a = np.asarray(v, dtype='<f4'); return {'__ndarray__': True, 'data': a.tobytes(), 'dtype': '<f4', 'shape': [len(v)]}
c = collections.Counter()
for s in ['v10e_rl_std', 'v10e_rl_lab', 'v10e_ms_lab', 'v10e_ms_std', 'real_v92', 'real_v10g']:
    size = (624, 352) if s.endswith('ms_std') else (640, 360)
    for e in sorted(glob.glob(f'{ROOT}/{s}/attempts/*/episodes/*/*')):
        if not glob.glob(e + '/robot_state.dq.parquet'): continue
        task = pq.read_table(e + '/eval.instruction.parquet').to_pylist()[0]['value']
        q = pq.read_table(e + '/robot_state.q.parquet').to_pylist(); dq = pq.read_table(e + '/robot_state.dq.parquet').to_pylist()
        cmd = pq.read_table(e + '/robot_command.joints.parquet').slice(0, 1).to_pylist()
        t = cmd[0]['ts.harness.world'] if cmd else 10**18
        pre = [i for i, r in enumerate(dq) if r['ts.harness.world'] <= t]
        k = (min if s.startswith('real') else max)(pre, key=lambda i: float(np.abs(dq[i]['value']).max()))
        obs = {'robot_state.q': arr(q[k]['value']), 'robot_state.dq': arr(dq[k]['value']), 'grip': 0, 'task': task, 'descriptor': ''}
        msg = g.safe_unpack(msgpack.packb({'session_id': 'x', 'observation': obs}, use_bin_type=True))
        model, why = g.choose_route(msg, g.find_task(msg), [size])
        prefetch = g.PREFETCH and model == 'flux' and why.startswith(g.REAL_REASON) and not task.strip().lower().startswith('pick')
        c[(s, model, 'PREFETCH' if prefetch else 'as v10g')] += 1
for k, v in sorted(c.items()): print(k, v)
