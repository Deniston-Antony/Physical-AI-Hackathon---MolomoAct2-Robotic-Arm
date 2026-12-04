"""v10f rule on the first-request joint states of the board (v10e) and the real robot (2 Dec), packed as the client does."""
import json, glob, collections, importlib.util, sys
import msgpack, numpy as np, pyarrow.parquet as pq
sys.path.insert(0, 'router_v10f')
spec = importlib.util.spec_from_file_location('front', 'router_v10f/front.py'); f = importlib.util.module_from_spec(spec); spec.loader.exec_module(f)

def request(q, task, w, h, dtype='<f4'):
    arr = np.asarray(q, dtype=dtype)
    obs = {'call_id': 0, 'robot_state.q': {'__ndarray__': True, 'data': arr.tobytes(), 'dtype': dtype, 'shape': [len(q)]},
           'grip': 0, 'task': task, 'descriptor': ''}
    return msgpack.packb({'session_id': 'x', 'observation': obs}, use_bin_type=True)

def route(payload, sizes):
    msg = f.safe_unpack(payload); task = f.find_task(msg)
    if f.rig_choice(f.find_descriptor(msg), task): return 'rig'
    if f.molmo_frames(sizes) or f.is_molmospaces(task): return 'v3' if f.v3_skill(task) else 'pi05'
    q = f.find_joints(msg)
    return f.HOME_MODEL if (q is not None and q[3] < f.HOME_J4) else f.WIDE_MODEL

rows = [json.loads(l) for l in open('features.jsonl')]
real = sorted(glob.glob('<download dir>/real_v92/attempts/*/episodes/*/*'))
for ep in real:
    rows.append({'set': 'real_robot', 'q0': pq.read_table(ep + '/robot_state.q.parquet').slice(0, 1).to_pylist()[0]['value'],
                 'task': pq.read_table(ep + '/eval.instruction.parquet').to_pylist()[0]['value']})
c = collections.Counter()
for r in rows:
    size = (624, 352) if r['set'].endswith('ms_std') else (640, 360)
    for dt in ('<f4', '<f8'):
        c[(r['set'], dt, route(request(r['q0'], r['task'], *size, dt), [size]))] += 1
for k, v in sorted(c.items()): print(k, v)
# no joints at all -> must fall back to WIDE_MODEL
print('no joints:', route(msgpack.packb({'observation': {'task': 'Put the cube in the bowl', 'descriptor': ''}}), [(640, 360)]))
