"""v10h's own choose_route on first requests built from downloaded board episodes (v10e) and the real-robot run
(2 Dec), packed as the client packs them. Worst cases: for each simulator episode the state with the largest |dq|
before its first command; for each real-robot episode the state with the smallest. Compared with v10f's rule."""
import glob, collections, importlib.util, sys
import msgpack, numpy as np, pyarrow.parquet as pq
ROOT = sys.argv[1] if len(sys.argv) > 1 else '/media/antonlucy/Deniston2TB/Physical AI Hackathon - trained_models/board_downloads_1204'
sys.path.insert(0, 'router_v10h')
spec = importlib.util.spec_from_file_location('front', 'router_v10h/front.py'); g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)

def request(q, dq, task, dtype='<f4', with_dq=True):
    def arr(v): a = np.asarray(v, dtype=dtype); return {'__ndarray__': True, 'data': a.tobytes(), 'dtype': dtype, 'shape': [len(v)]}
    obs = {'call_id': 0, 'call_timings': [], 'robot_state.status': 0, 'robot_state.q': arr(q), 'grip': 0, 'task': task, 'descriptor': ''}
    if with_dq: obs['robot_state.dq'] = arr(dq)
    return msgpack.packb({'session_id': 'x', 'observation': obs}, use_bin_type=True)

def v10f_route(q, task, size):  # v10f's rule, for comparison
    if g.molmo_frames([size]) or g.is_molmospaces(task): return 'v3' if g.v3_skill(task) else 'pi05'
    return 'flux' if q[3] < -2.1 else 'pi05'

c = collections.Counter(); changed = []
for s in ['v10e_rl_std', 'v10e_rl_lab', 'v10e_ms_lab', 'v10e_ms_std', 'real_v92']:
    size = (624, 352) if s.endswith('ms_std') else (640, 360)
    for e in sorted(glob.glob(f'{ROOT}/{s}/attempts/*/episodes/*/*')):
        if not glob.glob(e + '/robot_state.dq.parquet'): continue
        task = pq.read_table(e + '/eval.instruction.parquet').to_pylist()[0]['value']
        q = pq.read_table(e + '/robot_state.q.parquet').to_pylist()
        dq = pq.read_table(e + '/robot_state.dq.parquet').to_pylist()
        cmd = pq.read_table(e + '/robot_command.joints.parquet').slice(0, 1).to_pylist()
        t = cmd[0]['ts.harness.world'] if cmd else 10**18
        pre = [i for i, r in enumerate(dq) if r['ts.harness.world'] <= t]
        pick = (min if s == 'real_v92' else max)(pre, key=lambda i: float(np.abs(dq[i]['value']).max()))
        for dtype in ('<f4', '<f8'):
            msg = g.safe_unpack(request(q[pick]['value'], dq[pick]['value'], task, dtype))
            new = g.choose_route(msg, g.find_task(msg), [size])[0]
            old = v10f_route(q[pick]['value'], task, size)
            c[(s, dtype, old, new)] += 1
            if old != new and dtype == '<f4': changed.append((s, task, old, new))
print('(set, dtype, v10f route, v10g route): episodes')
for k, v in sorted(c.items()): print('  ', k, v)
print('changed routes:', len(changed)); [print('  ', x) for x in changed]
# guards
big = [3e-3] * 7
for name, size, task, dq, with_dq in [('MolmoSpaces standard frames, arm moving', (624, 352), 'pick up the mug.', big, True),
                                      ('no dq in the request', (640, 360), 'Put the marker in the bag', None, False),
                                      ('real robot, MolmoSpaces-like wording', (640, 360), 'pick up the cup.', big, True)]:
    msg = g.safe_unpack(request([-0.03, -0.3, 0, -1.65, 0, 1.5, 0], dq or [0] * 7, task, with_dq=with_dq))
    print(f'guard: {name}: {g.choose_route(msg, g.find_task(msg), [size])}')
