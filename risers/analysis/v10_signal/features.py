"""Per board episode: what the policy sees at the start (joint state, gripper pose, timing, first camera frames).
Usage: python features.py <download dir> <set name> [<set name> ...] -> features.jsonl (appended)
Each <set name> is a folder under <download dir> written by `positronic eval download --eval=...`."""
import json, os, sys, glob
import numpy as np, pyarrow.parquet as pq

def first(path, n=1):
    t = pq.read_table(path)
    return t.slice(0, n).to_pylist()

def frame_stats(mp4):
    try:
        import av
        with av.open(mp4) as c:
            for fr in c.decode(video=0):
                a = fr.to_ndarray(format='rgb24').astype(np.float32)
                h, w = a.shape[:2]
                g = a.mean(axis=2)
                return {'w': w, 'h': h, 'mean': a.reshape(-1, 3).mean(0).round(1).tolist(),
                        'std': float(g.std().round(1)),
                        'sharp': float(np.abs(np.diff(g, axis=1)).mean().round(2)),
                        'top': a[: h // 8].reshape(-1, 3).mean(0).round(1).tolist()}
    except Exception as e:  # noqa: BLE001
        return {'error': repr(e)}

root, sets = sys.argv[1], sys.argv[2:]
out = open(os.path.join(os.path.dirname(__file__), 'features.jsonl'), 'a')
for s in sets:

    for ep in sorted(glob.glob(os.path.join(root, s, 'attempts/*/episodes/*/*'))):
        if not os.path.exists(os.path.join(ep, 'robot_state.q.parquet')):
            continue
        r = {'set': s, 'ep': os.path.relpath(ep, os.path.join(root, s))}
        try:
            r['task'] = first(os.path.join(ep, 'eval.instruction.parquet'))[0]['value']
        except Exception:  # noqa: BLE001
            r['task'] = None
        q = first(os.path.join(ep, 'robot_state.q.parquet'), 3)
        r['q0'] = [round(x, 4) for x in q[0]['value']]
        r['dt_ms'] = round((q[1]['ts.emitted.world'] - q[0]['ts.emitted.world']) / 1e6, 2)
        r['t0_ms'] = round(q[0]['ts.emitted.world'] / 1e6, 2)
        r['ee0'] = [round(x, 4) for x in first(os.path.join(ep, 'robot_state.ee_pose.parquet'))[0]['value']]
        r['grip0'] = first(os.path.join(ep, 'grip.parquet'))[0]['value']
        r['files'] = sorted(f for f in os.listdir(ep) if not f.startswith('gt_state'))
        r['station'] = json.load(open(os.path.join(ep, 'meta.json'))).get('path', '').split('/')[4:5]
        for cam in ('exterior', 'exterior_2', 'wrist'):
            m = os.path.join(ep, f'image.{cam}.mp4')
            if os.path.exists(m):
                r[cam] = frame_stats(m)
        out.write(json.dumps(r) + '\n')
    print(s, 'done')
