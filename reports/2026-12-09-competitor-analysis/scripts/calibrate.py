"""Calibrate the video 'arm moving' threshold against real joint speeds, on our own v10l board episodes.

For each v10l episode we have both the public replay videos (the same files every team is measured on) and the
full platform download (robot_state.dq per frame, the schedule hold time in static.json). Truth per frame:
moving = max_j |dq_j| > DQ_MOVING rad/s. For each simulator we pick the wrist-energy threshold with the best
balanced accuracy, and report how well video pauses match the true still time, and how the platform's 'hold'
time (the robot waiting for the policy's next actions) compares with the video stall/pause time.

Usage: report_venv/bin/python calibrate.py <v10l download dir> <our replay video dir> <out json>
"""
import glob
import json
import os
import sys

import numpy as np
import pandas as pd

import video_metrics as vm

DQ_MOVING = 0.02
dl, vids, out = sys.argv[1], sys.argv[2], sys.argv[3]
rows = []
for ev in ('molmo.stage_2', 'molmo.lab_v5', 'robolab.stage_2', 'robolab.lab_v5'):
    sim = 'robolab' if ev.startswith('robolab') else 'molmo'
    rep = json.load(open(os.path.join(vids, f'{ev}.replay.json')))
    by_task = {}
    for e in rep['episodes']:
        by_task.setdefault(e['values']['task'], []).append(e)
    for st in glob.glob(os.path.join(dl, ev, '**', 'static.json'), recursive=True):
        ep = os.path.dirname(st)
        s = json.load(open(st))
        cands = by_task.get(s.get('task'), [])
        if not cands:
            continue
        dq = pd.read_parquet(os.path.join(ep, 'robot_state.dq.parquet'))['value']
        speed = np.array([np.abs(np.asarray(v, dtype=float)).max() for v in dq])
        n_true = len(speed)
        # the replay episode of the same task whose frame count is closest
        e = min(cands, key=lambda c: abs(c['duration_s'] * 15 - n_true))
        w = vm.energy(os.path.join(vids, ev, f"ep{e['index']:03d}_image.wrist.mp4"))
        n = min(len(w), n_true - 1)
        if n < 30:
            continue
        rows.append({'eval': ev, 'sim': sim, 'task': s.get('task'), 'index': e['index'], 'w': w[:n].tolist(),
                     'moving': (speed[1:n + 1] > DQ_MOVING).tolist(), 'frames_video': len(w) + 1,
                     'frames_true': n_true, 'hold_s': float(s.get('inference.policy.eval.schedule.hold_sum_ms', 0)) / 1000,
                     'outcome': s.get('eval.outcome')})
print('paired episodes', len(rows), {sim: sum(r['sim'] == sim for r in rows) for sim in ('molmo', 'robolab')})
res = {'dq_moving': DQ_MOVING, 'paired': len(rows), 'sims': {}}
for sim in ('molmo', 'robolab'):
    R = [r for r in rows if r['sim'] == sim]
    w = np.concatenate([np.asarray(r['w']) for r in R])
    m = np.concatenate([np.asarray(r['moving']) for r in R])
    best = None
    for th in np.round(np.arange(0.02, 2.0, 0.01), 2):
        pred = w > th
        tpr = (pred & m).sum() / max(m.sum(), 1)
        tnr = (~pred & ~m).sum() / max((~m).sum(), 1)
        ba = (tpr + tnr) / 2
        if best is None or ba > best[1]:
            best = (float(th), float(ba), float(tpr), float(tnr))
    th = best[0]
    # per episode: true still share vs video still share, and hold time vs video pause+stall time
    still_true, still_vid, hold, vid_pause = [], [], [], []
    for r in R:
        wv, mv = np.asarray(r['w']), np.asarray(r['moving'])
        still_true.append(1 - mv.mean())
        still_vid.append(1 - (wv > th).mean())
        met = vm.metrics(wv, None, sim, {sim: th})
        hold.append(r['hold_s'])
        vid_pause.append(met['pause_s'] + (1 - met['move_frac']) * 0 if not met['never_moved'] else met['dur_s'])
    corr = float(np.corrcoef(still_true, still_vid)[0, 1]) if len(R) > 2 else None
    res['sims'][sim] = {
        'episodes': len(R), 'frames': int(len(w)), 'moving_share_true': float(m.mean()), 'threshold': th,
        'balanced_accuracy': best[1], 'tpr': best[2], 'tnr': best[3],
        'still_share_corr': corr, 'still_share_true_mean': float(np.mean(still_true)),
        'still_share_video_mean': float(np.mean(still_vid)),
        'hold_s_mean': float(np.mean(hold)), 'video_pause_s_mean': float(np.mean(vid_pause)),
        'hold_vs_pause_corr': float(np.corrcoef(hold, vid_pause)[0, 1]) if len(R) > 2 else None,
        'frame_count_match': float(np.mean([r['frames_video'] == r['frames_true'] for r in R])),
    }
    print(sim, json.dumps(res['sims'][sim], indent=1))
json.dump(res, open(out, 'w'), indent=1)
