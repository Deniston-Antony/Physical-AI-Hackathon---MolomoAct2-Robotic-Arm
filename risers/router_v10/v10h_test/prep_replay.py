"""Replay data for the cloud check of v10h: one real-robot episode (4 Dec, v10g) at 5 Hz: the three camera frames as the
client sends them (640x360 JPEG, quality 90), robot_state.q / dq and grip at the same times, and the task.
Usage: python prep_replay.py <episode dir> <out.npz>"""
import io, sys
import av, numpy as np, pyarrow.parquet as pq
from PIL import Image
ep, out = sys.argv[1].rstrip('/') + '/', sys.argv[2]
RATE = 5.0
task = pq.read_table(ep + 'eval.instruction.parquet').to_pylist()[0]['value']
def ts(name): return np.array(pq.read_table(ep + name, columns=['ts.harness.world']).column(0).to_pylist(), dtype=np.int64)
t_frames = {cam: ts(cam + '.frames.parquet') for cam in ('image.exterior', 'image.exterior_2', 'image.wrist')}
t0 = max(v[0] for v in t_frames.values()); t1 = min(v[-1] for v in t_frames.values())
times = np.arange(t0, t1, int(1e9 / RATE))
blobs, sizes = {}, {}
for cam, tf in t_frames.items():
    want = {int(np.argmin(np.abs(tf - t))): k for k, t in enumerate(times)}
    got = [None] * len(times)
    with av.open(ep + cam + '.mp4') as c:
        for i, frame in enumerate(c.decode(video=0)):
            if i in want:
                b = io.BytesIO()
                frame.to_image().resize((640, 360), Image.BILINEAR).save(b, 'JPEG', quality=90)
                for k, t in enumerate(times):
                    pass
                got[want[i]] = b.getvalue()
    for k in range(len(got)):  # frames that two times share
        if got[k] is None: got[k] = got[k - 1]
    blobs[cam] = got
def states(name):
    t = pq.read_table(ep + name); tt = np.array(t.column('ts.harness.world').to_pylist(), dtype=np.int64)
    v = np.array(t.column('value').to_pylist(), dtype=np.float64).reshape(len(tt), -1)
    idx = np.clip(np.searchsorted(tt, times), 0, len(tt) - 1)
    return v[idx]
arrays = {'task': np.array(task), 'q': states('robot_state.q.parquet'), 'dq': states('robot_state.dq.parquet'),
          'grip': states('grip.parquet')[:, 0]}
for cam, got in blobs.items():
    arrays[cam + '.offsets'] = np.cumsum([0] + [len(b) for b in got])
    arrays[cam + '.bytes'] = np.frombuffer(b''.join(got), dtype=np.uint8)
np.savez(out, **arrays)
print(f'{task!r}: {len(times)} steps over {(t1 - t0) / 1e9:.0f} s; {sum(len(b) for g in blobs.values() for b in g) / 1e6:.1f} MB of JPEG; '
      f'q0 {np.round(arrays["q"][0], 2)}; max|dq| at start {np.abs(arrays["dq"][0]).max():.1e}')
