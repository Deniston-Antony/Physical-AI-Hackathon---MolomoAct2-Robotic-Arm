"""Measure every episode video of every board row with video_metrics (thresholds from calibration).
Writes results/episodes.jsonl (one line per episode: team, eval, index, task, outcome, duration, metrics,
first-frame thumbnail of the exterior camera) and results/energy/<tag>.<eval>.npz (wrist and exterior energy
curves, float16, for timeline plots). Usage: python3 extract_all.py <videos root> [workers]"""
import glob, json, os, sys
from multiprocessing import Pool
import numpy as np
import video_metrics as vm

root = sys.argv[1]
workers = int(sys.argv[2]) if len(sys.argv) > 2 else 10
cal = json.load(open('results/calibration.json'))
TH = {'molmo': 0.22, 'robolab': 0.50}  # molmo: calibration optimum; robolab: balanced-accuracy optimum (0.51)
os.makedirs('results/energy', exist_ok=True)
EVALS = ('molmo.stage_2', 'molmo.lab_v5', 'robolab.stage_2', 'robolab.lab_v5')


def one(job):
    folder, ev = job
    tag = os.path.basename(folder).split('_')[1]
    sim = 'robolab' if ev.startswith('robolab') else 'molmo'
    rep = json.load(open(os.path.join(folder, f'{ev}.replay.json')))
    lines, curves = [], {}
    for e in rep['episodes']:
        i = e['index']
        w = vm.energy(os.path.join(folder, ev, f'ep{i:03d}_image.wrist.mp4'))
        x = vm.energy(os.path.join(folder, ev, f'ep{i:03d}_image.exterior.mp4'))
        m = vm.metrics(w, x, sim, TH)
        lines.append({'folder': os.path.basename(folder), 'tag': tag, 'eval': ev, 'index': i,
                      'task': e['values']['task'], 'outcome': e['values']['outcome'], 'duration_s': e['duration_s'],
                      'thumb': vm.first_frame_thumb(os.path.join(folder, ev, f'ep{i:03d}_image.exterior.mp4')), **m})
        curves[f'w{i}'] = w.astype(np.float16)
        curves[f'x{i}'] = x.astype(np.float16)
    np.savez_compressed(f'results/energy/{tag}.{ev}.npz', **curves)
    return lines


if __name__ == '__main__':
    jobs = [(f, ev) for f in sorted(glob.glob(os.path.join(root, '*_*_*'))) if os.path.isdir(f) for ev in EVALS]
    done = set()
    if os.path.exists('results/episodes.jsonl'):
        for l in open('results/episodes.jsonl'):
            r = json.loads(l); done.add((r['folder'], r['eval']))
    jobs = [j for j in jobs if (os.path.basename(j[0]), j[1]) not in done]
    print(len(jobs), 'jobs', flush=True)
    with Pool(workers) as p, open('results/episodes.jsonl', 'a') as out:
        for k, lines in enumerate(p.imap_unordered(one, jobs)):
            for l in lines:
                out.write(json.dumps(l) + '\n')
            out.flush()
            print(f'{k + 1}/{len(jobs)} {lines[0]["folder"]} {lines[0]["eval"]}', flush=True)
