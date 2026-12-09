"""Download every episode video (3 cameras) of the board replays in <replays dir> to <out dir> on the SSD.
Layout: <out>/<rank>_<tag>_<name>/<eval>/ep<index:03d>_<camera>.mp4, plus each replay JSON and teams.json.
Skips files already there with the right size > 0. 4 curl downloads at a time, 3 tries each.
Usage: python3 -I download_videos.py <replays dir> <out dir>"""
import json, os, re, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

src, out = sys.argv[1], sys.argv[2]
teams = json.load(open(os.path.join(src, 'teams.json')))
os.makedirs(out, exist_ok=True)
shutil.copy(os.path.join(src, 'teams.json'), os.path.join(out, 'teams.json'))
clean = lambda s: re.sub(r'[^A-Za-z0-9_-]+', '_', s).strip('_')[:30] or 'team'
jobs = []
for t in teams:
    folder = f"{t['rank'] if t['rank'] is not None else 'base'}_{t['tag']}_{clean(t['name'])}"
    if t['rank'] is not None:
        folder = f"{t['rank']:02d}_{t['tag']}_{clean(t['name'])}"
    for ev in ('molmo.stage_2', 'molmo.lab_v5', 'robolab.stage_2', 'robolab.lab_v5'):
        f = os.path.join(src, f"{t['tag']}.{ev}.json")
        if not os.path.exists(f):
            print('missing replay', f); continue
        d = os.path.join(out, folder, ev); os.makedirs(d, exist_ok=True)
        shutil.copy(f, os.path.join(out, folder, f'{ev}.replay.json'))
        for e in json.load(open(f))['episodes']:
            for v in e['videos']:
                jobs.append((v['url'], os.path.join(d, f"ep{e['index']:03d}_{v['camera']}.mp4")))

def priority(job):
    """Analysis cameras of the ranked teams first, then their second outside camera, then the baselines."""
    url, dst = job
    base = '/base_' in dst
    cam2 = 'exterior_2' in dst
    return (base, cam2)


jobs.sort(key=priority)


def get(job):
    """One file with curl (the server refuses Python's urllib client; curl is accepted)."""
    url, dst = job
    if os.path.exists(dst) and os.path.getsize(dst) > 0:
        return 0
    tmp = dst + '.part'
    r = subprocess.run(['curl', '-sS', '--fail', '--retry', '3', '--retry-delay', '5', '--max-time', '180',
                        '-o', tmp, url], capture_output=True, text=True)
    if r.returncode == 0 and os.path.exists(tmp) and os.path.getsize(tmp) > 0:
        os.replace(tmp, dst)
        return os.path.getsize(dst)
    print('FAILED', url, r.stderr.strip()[:120], flush=True)
    return -1


t0 = time.time(); done = 0; total = 0; fails = 0
with ThreadPoolExecutor(4) as ex:
    for b in ex.map(get, jobs):
        done += 1; total += max(b, 0); fails += b < 0
        if done % 500 == 0:
            print(f'{done}/{len(jobs)} files, {total / 2**20:.0f} MiB new, {fails} failed, {time.time() - t0:.0f} s', flush=True)
print(f'DONE {done}/{len(jobs)} files, {total / 2**20:.0f} MiB new, {fails} failed, {time.time() - t0:.0f} s', flush=True)
