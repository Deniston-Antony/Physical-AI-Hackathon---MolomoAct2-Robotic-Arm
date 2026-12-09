"""Frame sheets: one row per team for the same task, N frames spread evenly over each episode (time stamped),
with the wrist-motion curve under each row (grey = arm still, i.e. below the motion threshold).
Used to look at how a policy moves, where it pauses, and how it wins or fails.

    make_sheet(rows, out_png, n=8, camera='image.exterior')
    rows = [(label, folder, eval, index, outcome), ...]
"""
import getpass
import os

import cv2
import numpy as np

cv2.setNumThreads(1)
ROOT = os.environ.get('RISERS_VIDEOS', f'/media/{getpass.getuser()}/Deniston2TB/Physical AI Hackathon - '
                           'trained_models/competition_videos_1209')
HERE = os.path.dirname(os.path.abspath(__file__))
TH = {'molmo': 0.22, 'robolab': 0.50}
W, H = 240, 135  # one tile


def first_thumb(path):
    cap = cv2.VideoCapture(path)
    ok, f = cap.read()
    cap.release()
    if not ok:
        return None
    return cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (32, 18), interpolation=cv2.INTER_AREA).astype(np.float32)


def frames_at(path, times):
    cap = cv2.VideoCapture(path)
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    out = []
    for t in times:
        cap.set(cv2.CAP_PROP_POS_FRAMES, min(int(t * 15), max(n - 1, 0)))
        ok, f = cap.read()
        out.append(cv2.resize(f, (W, H), interpolation=cv2.INTER_AREA) if ok else np.zeros((H, W, 3), np.uint8))
    cap.release()
    return out


def curve_strip(tag, ev, index, width, height=34):
    sim = 'robolab' if ev.startswith('robolab') else 'molmo'
    strip = np.full((height, width, 3), 255, np.uint8)
    f = os.path.join(HERE, 'results', 'energy', f'{tag}.{ev}.npz')
    if not os.path.exists(f):
        return strip
    w = np.load(f)[f'w{index}'].astype(np.float32)
    if len(w) == 0:
        return strip
    xs = np.linspace(0, len(w) - 1, width).astype(int)
    v = w[xs]
    top = max(float(np.percentile(w, 98)), TH[sim] * 3)
    for x in range(width):
        h = int(min(v[x] / top, 1.0) * (height - 4))
        col = (78, 81, 82)  # BGR of #52514e: moving (neutral grey, not a team colour)
        if v[x] <= TH[sim]:
            strip[height - 3:height - 1, x] = (170, 170, 170)  # still
        else:
            strip[height - 2 - h:height - 1, x] = col
    return strip


def label_bar(text, width, color):
    bar = np.full((22, width, 3), 255, np.uint8)
    cv2.putText(bar, text, (6, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1, cv2.LINE_AA)
    return bar


def make_sheet(rows, out_png, n=8, camera='image.exterior', title=None):
    blocks = []
    width = W * n
    if title:
        blocks.append(label_bar(title, width, (0, 0, 0)))
    ref = None
    for label, folder, ev, index, outcome in rows:
        path = os.path.join(ROOT, folder, ev, f'ep{index:03d}_{camera}.mp4')
        if camera == 'image.exterior':
            # "exterior" is the left or the right shoulder camera, varying per episode: show every row from the
            # side of the first row (the camera whose first frame is closer to the first row's)
            other = os.path.join(ROOT, folder, ev, f'ep{index:03d}_image.exterior_2.mp4')
            t1, t2 = first_thumb(path), first_thumb(other)
            if ref is None:
                ref = t1
            elif t2 is not None and np.abs(t2 - ref).mean() < np.abs(t1 - ref).mean():
                path = other
        cap = cv2.VideoCapture(path)
        dur = cap.get(cv2.CAP_PROP_FRAME_COUNT) / 15.0
        cap.release()
        times = np.linspace(0, max(dur - 0.2, 0), n)
        tiles = frames_at(path, times)
        for t, tile in zip(times, tiles):
            cv2.putText(tile, f'{t:5.1f}s', (4, H - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 2, cv2.LINE_AA)
            cv2.putText(tile, f'{t:5.1f}s', (4, H - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 1, cv2.LINE_AA)
        col = (0, 140, 0) if outcome == 'Success' else (0, 0, 200)
        blocks.append(label_bar(f'{label}  -  {outcome}  ({dur:.0f} s)', width, col))
        blocks.append(np.hstack(tiles))
        tag = folder.split('_')[1]
        blocks.append(curve_strip(tag, ev, index, width))
    img = np.vstack(blocks)
    if out_png.endswith('.jpg'):
        cv2.imwrite(out_png, img, [cv2.IMWRITE_JPEG_QUALITY, 88])
    else:
        cv2.imwrite(out_png, img)
    return out_png
