"""Local check of the v10l planner hook: PlannerCodec + Planner against a running planner_server.py.
A fake inner codec turns the raw obs into {'prompt': task}; a fake model records the prompt it gets and how long
each call took. Frames come from a board RoboLab lab episode at 15 Hz for DUR seconds.
Usage: python hook_check.py <episode dir> [DUR]"""
import os, sys, time
import av, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('PLANNER_SOCK', '/tmp/claude-1000/risers_planner.sock')
import types
for m in ('openpi_client', 'openpi_client.msgpack_numpy', 'openpi_client.websocket_client_policy'):
    sys.modules[m] = types.ModuleType(m)
sys.modules['openpi_client.websocket_client_policy'].WebsocketClientPolicy = object
import pi05_server as p
import json
ep, DUR = sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 35
goal = json.load(open(os.path.join(ep, 'static.json')))['task']
def frames(path):
    with av.open(path) as c:
        for f in c.decode(c.streams.video[0]):
            yield f.to_ndarray(format='rgb24')
class Inner:
    def wrap(self, fn, **kw):
        return lambda obs: fn({'prompt': obs['task'], 'observation/exterior_image_1_left': np.zeros((224, 224, 3))})
p._planner = p.Planner()
codec = p.PlannerCodec(Inner())
seen = []
call = codec.wrap(lambda enc: seen.append((time.monotonic(), enc['prompt'])) or [])
t0 = time.monotonic(); slow = 0
for i, (e, w) in enumerate(zip(frames(os.path.join(ep, 'image.exterior.mp4')), frames(os.path.join(ep, 'image.wrist.mp4')))):
    if i == 0: print('frame', e.shape, flush=True)
    a = time.monotonic(); call({'task': goal, 'image.exterior': e, 'image.wrist': w}); dt = time.monotonic() - a
    slow += dt > 0.05
    if time.monotonic() - t0 > DUR: break
    time.sleep(max(0, t0 + (i + 1) / 15 - time.monotonic()))
print('goal', repr(goal)); print('calls', len(seen), 'calls slower than 50 ms', slow)
last = None
for t, pr in seen:
    if pr != last: print(f'  t={t - t0:5.1f}s prompt -> {pr!r}'); last = pr
print('stats', p.Planner.stats)
