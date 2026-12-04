"""Compare start features across sets: which feature separates RoboLab standard from the lab sets?"""
import json, collections, sys
rows = [json.loads(l) for l in open('features.jsonl')]
by = collections.defaultdict(list)
for r in rows: by[r['set']].append(r)
for s, rs in by.items():
    print(f'\n== {s}: {len(rs)} episodes')
    print('  q0      ', collections.Counter(tuple(r['q0']) for r in rs).most_common(3))
    print('  ee0     ', collections.Counter(tuple(r['ee0'][:3]) for r in rs).most_common(3))
    print('  dt_ms   ', collections.Counter(r['dt_ms'] for r in rs).most_common(3), ' t0', collections.Counter(r['t0_ms'] for r in rs).most_common(2))
    print('  grip0   ', collections.Counter(r['grip0'] for r in rs).most_common(3))
    print('  station ', collections.Counter(tuple(r['station']) for r in rs).most_common(4))
    print('  files   ', collections.Counter(len(r['files']) for r in rs).most_common(3))
    for cam in ('exterior', 'exterior_2', 'wrist'):
        v = [r[cam] for r in rs if cam in r and 'w' in r[cam]]
        if not v: continue
        import statistics as st
        f = lambda k: (round(min(x[k] for x in v), 1), round(st.median(x[k] for x in v), 1), round(max(x[k] for x in v), 1))
        print(f'  {cam:10s} size', collections.Counter((x["w"], x["h"]) for x in v).most_common(2), 'std', f('std'), 'sharp', f('sharp'))
