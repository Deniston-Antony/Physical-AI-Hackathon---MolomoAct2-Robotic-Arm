"""Takes exterior + wrist frames at 3 s and 12 s (or the last frame) from 4 real-robot episodes (2 Dec) as test inputs for v3."""
import sys, numpy as np, av
vdir = sys.argv[1]
eps = {'2_marker-in-bag_SUCCESS': 'put the marker in the bag.', '3_orange-on-green': 'pick up the orange block and place it on the green block.',
       '6_marker-in-glass_FAIL': 'pick up the marker and place it in or on the glass.', '1_toy-right': 'pick up the toy.'}
def frame(path, t):
    with av.open(path) as c:
        s = c.streams.video[0]
        last = None
        for f in c.decode(s):
            last = f
            if f.time >= t: break
        return last.to_ndarray(format='rgb24')
out = {}
for i, (ep, task) in enumerate(eps.items()):
    for j, t in enumerate((3.0, 12.0)):
        ext = frame(f'{vdir}/{ep}__image.exterior.mp4', t); wr = frame(f'{vdir}/{ep}__image.wrist.mp4', t)
        out[f'ext_{i}_{j}'] = ext; out[f'wrist_{i}_{j}'] = wr; out[f'task_{i}_{j}'] = np.array(task)
        print(ep, t, ext.shape, wr.shape)
np.savez_compressed('frames.npz', **out)
