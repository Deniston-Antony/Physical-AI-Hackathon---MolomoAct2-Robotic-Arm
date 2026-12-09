"""Motion measurements of one board episode from its public replay videos (same method for every team).

The replay videos are 15 fps, 640x360 H.264. Each frame is turned to gray and shrunk to 160x90; the motion
energy of frame t is the mean absolute difference to frame t-1 (gray levels 0-255):

    e[t] = mean over pixels of | I_t - I_(t-1) |

The wrist camera rides on the arm, so its energy is high whenever the arm moves and near zero when the arm
holds still. A frame counts as "moving" when the wrist energy is above THRESH[sim] (calibrated against the real
joint speeds of our own episodes, see calibrate.py). From the moving/still sequence this module derives:

  first_move_s    time to the first motion (3 moving frames in a row): first inference and any start-up planning
  move_frac       share of the active part (first move .. last move) in which the arm moves
  pauses          still runs >= PAUSE_S inside the active part: count, total seconds, longest, per minute
  end_idle_s      still time from the last motion to the end of the episode (gave up / froze / success hold)
  stalls          still runs of 1..STALL_MAX frames between moving frames (67-400 ms): count per minute of motion
                  and median length. A policy that waits for each new action chunk shows these regularly; a
                  policy that streams actions without gaps shows few.
  period_s        dominant repeat period of the wrist energy in the active part (autocorrelation peak between
                  0.33 and 3 s) and its strength: the action-chunk / replanning rhythm when there is one
  speed           mean wrist energy over moving frames (a relative speed of the camera on the arm)
  ext_activity    mean exterior energy over the active part (how much the scene changes: arm + objects)

Usage as a script: python3 video_metrics.py <wrist.mp4> [<exterior.mp4>] [sim]
"""
import json
import sys

import cv2
import numpy as np

cv2.setNumThreads(1)  # one decoding thread per worker process
FPS = 15.0
SIZE = (160, 90)
THRESH = {'molmo': 0.25, 'robolab': 0.35}  # wrist energy (gray levels); calibrate.py gives the values used
PAUSE_S = 0.5
STALL_MAX = 6  # frames (400 ms)


def energy(path: str) -> np.ndarray:
    cap = cv2.VideoCapture(path)
    prev, out = None, []
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        g = cv2.resize(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), SIZE, interpolation=cv2.INTER_AREA).astype(np.float32)
        if prev is not None:
            out.append(float(np.abs(g - prev).mean()))
        prev = g
    cap.release()
    return np.asarray(out, dtype=np.float32)


def first_frame_thumb(path: str, size=(32, 18)) -> list:
    """A tiny gray thumbnail of the first frame, to tell apart episodes whose task texts are the same."""
    cap = cv2.VideoCapture(path)
    ok, frame = cap.read()
    cap.release()
    if not ok:
        return []
    g = cv2.resize(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), size, interpolation=cv2.INTER_AREA)
    return g.flatten().tolist()


def runs(mask: np.ndarray):
    """(start, length) of each run of True in a boolean array."""
    if mask.size == 0:
        return []
    d = np.diff(np.concatenate([[0], mask.astype(np.int8), [0]]))
    starts, ends = np.flatnonzero(d == 1), np.flatnonzero(d == -1)
    return list(zip(starts.tolist(), (ends - starts).tolist()))


def metrics(e_w: np.ndarray, e_x, sim: str, thresh: dict | None = None) -> dict:
    n = len(e_w)
    dur = (n + 1) / FPS
    th = (thresh or THRESH)[sim]
    mov = e_w > th
    out = {'frames': n + 1, 'dur_s': dur, 'thresh': th}
    first = None
    for s, l in runs(mov):
        if l >= 3:
            first = s
            break
    if first is None:
        out.update(never_moved=True, first_move_s=None, move_frac=0.0, active_s=0.0, pauses=0, pause_s=0.0,
                   pause_max_s=0.0, pauses_per_min=0.0, end_idle_s=dur, stalls_per_min=0.0, stall_med_ms=None,
                   period_s=None, period_strength=0.0, speed=None, ext_activity=None)
        return out
    last = int(np.flatnonzero(mov)[-1])
    act = mov[first:last + 1]
    active_s = len(act) / FPS
    still_runs = runs(~act)
    pauses = [l for s, l in still_runs if l >= PAUSE_S * FPS]
    stalls = [l for s, l in still_runs if l <= STALL_MAX]
    seg = e_w[first:last + 1].astype(np.float64)
    period, strength = None, 0.0
    if len(seg) > 6 * FPS:
        z = seg - seg.mean()
        ac = np.correlate(z, z, mode='full')[len(z) - 1:]
        if ac[0] > 0:
            ac = ac / ac[0]
            lo, hi = int(0.33 * FPS), min(int(3.0 * FPS), len(ac) - 2)
            if hi > lo + 2:
                k = lo + int(np.argmax(ac[lo:hi]))
                if ac[k] >= ac[k - 1] and ac[k] >= ac[k + 1]:  # a real peak, not the edge of the window
                    period, strength = k / FPS, float(ac[k])
    out.update(
        never_moved=False,
        first_move_s=first / FPS,
        active_s=active_s,
        move_frac=float(act.mean()),
        pauses=len(pauses),
        pause_s=sum(pauses) / FPS,
        pause_max_s=(max(pauses) / FPS) if pauses else 0.0,
        pauses_per_min=len(pauses) / max(active_s / 60, 1e-6),
        end_idle_s=(n - 1 - last) / FPS,
        stalls_per_min=len(stalls) / max(act.sum() / FPS / 60, 1e-6),
        stall_med_ms=(float(np.median(stalls)) * 1000 / FPS) if stalls else None,
        period_s=period,
        period_strength=strength,
        speed=float(e_w[first:last + 1][act].mean()),
        ext_activity=(float(e_x[first:last + 1].mean()) if e_x is not None and len(e_x) > last else None),
    )
    return out


if __name__ == '__main__':
    w = energy(sys.argv[1])
    x = energy(sys.argv[2]) if len(sys.argv) > 2 else None
    sim = sys.argv[3] if len(sys.argv) > 3 else ('robolab' if 'robolab' in sys.argv[1] else 'molmo')
    print(json.dumps(metrics(w, x, sim), indent=1))
