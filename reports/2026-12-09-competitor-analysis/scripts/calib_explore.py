"""Explore RoboLab motion-detection variants against joint-speed truth (v10l episodes). Caches raw energies."""
import glob, json, os, sys
import cv2, numpy as np, pandas as pd
dl, vids = sys.argv[1], sys.argv[2]
cache = 'results/calib_robolab_cache.npz'
SIZE = (160, 90)
def energies(path):
    cap = cv2.VideoCapture(path); fr = []
    while True:
        ok, f = cap.read()
        if not ok: break
        fr.append(cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), SIZE, interpolation=cv2.INTER_AREA).astype(np.float32))
    fr = np.stack(fr)
    e1 = np.abs(fr[1:] - fr[:-1]).mean(axis=(1, 2))
    e2 = np.r_[e1[0], np.abs(fr[2:] - fr[:-2]).mean(axis=(1, 2))]
    return e1, e2
if not os.path.exists(cache):
    E1, E2, SP, EPI = [], [], [], []
    for k, ev in enumerate(('robolab.stage_2', 'robolab.lab_v5')):
        rep = json.load(open(os.path.join(vids, f'{ev}.replay.json')))
        by = {}
        for e in rep['episodes']: by.setdefault(e['values']['task'], []).append(e)
        for st in glob.glob(os.path.join(dl, ev, '**', 'static.json'), recursive=True):
            s = json.load(open(st)); c = by.get(s.get('task'), [])
            if not c: continue
            dq = pd.read_parquet(os.path.join(os.path.dirname(st), 'robot_state.dq.parquet'))['value']
            sp = np.array([np.abs(np.asarray(v, float)).max() for v in dq])
            e = min(c, key=lambda x: abs(x['duration_s'] * 15 - len(sp)))
            e1, e2 = energies(os.path.join(vids, ev, f"ep{e['index']:03d}_image.wrist.mp4"))
            n = min(len(e1), len(sp) - 1)
            E1.append(e1[:n]); E2.append(e2[:n]); SP.append(sp[1:n + 1]); EPI.append(np.full(n, len(EPI)))
    np.savez(cache, e1=np.concatenate(E1), e2=np.concatenate(E2), sp=np.concatenate(SP), epi=np.concatenate(EPI))
d = np.load(cache); e1, e2, sp, epi = d['e1'], d['e2'], d['sp'], d['epi']
print('frames', len(e1), 'episodes', epi.max() + 1)
print('joint speed pct 10/25/50/75/90', np.round(np.percentile(sp, [10, 25, 50, 75, 90]), 3))
def medfilt(x, k=3):
    p = np.pad(x, k // 2, mode='edge'); return np.median(np.lib.stride_tricks.sliding_window_view(p, k), axis=1)
def floor_sub(x):
    out = np.empty_like(x)
    for i in np.unique(epi):
        m = epi == i; out[m] = x[m] - np.percentile(x[m], 5)
    return out
variants = {'e1': e1, 'e2': e2, 'e1_med3': np.concatenate([medfilt(e1[epi == i]) for i in np.unique(epi)]),
            'e2_med3': np.concatenate([medfilt(e2[epi == i]) for i in np.unique(epi)]),
            'e1_floor': floor_sub(e1), 'e2_med3_floor': floor_sub(np.concatenate([medfilt(e2[epi == i]) for i in np.unique(epi)]))}
for dqt in (0.02, 0.05, 0.1):
    m = sp > dqt
    for name, x in variants.items():
        best = max(((((x > th) & m).sum() / m.sum() + ((x <= th) & ~m).sum() / (~m).sum()) / 2, th) for th in np.arange(0.02, 3, 0.02))
        th = best[1]
        st_true = [1 - m[epi == i].mean() for i in np.unique(epi)]; st_vid = [1 - (x[epi == i] > th).mean() for i in np.unique(epi)]
        print(f'dq>{dqt:4.2f} {name:14s} th {th:4.2f} BA {best[0]:.3f} still corr {np.corrcoef(st_true, st_vid)[0,1]:.2f} true still {np.mean(st_true):.2f} video still {np.mean(st_vid):.2f}')
