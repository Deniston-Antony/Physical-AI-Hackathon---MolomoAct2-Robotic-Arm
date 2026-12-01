"""Unpacked size and entry count of an image in an OCI layout, counted as the platform counts them: every entry of
every layer, its size rounded up to whole 4096-byte blocks, at least one block. Usage: <layout> <tag>"""
import json, os, sys, tarfile
from concurrent.futures import ProcessPoolExecutor
layout, tag = sys.argv[1:3]
blob = lambda d: os.path.join(layout, 'blobs', 'sha256', d.split(':')[1])
def count(d):
    size = n = 0
    with tarfile.open(blob(d), 'r|gz') as t:
        for m in t:
            n += 1; size += max(1, -(-m.size // 4096)) * 4096
    return d, size, n
idx = json.load(open(os.path.join(layout, 'index.json')))
m = next(x for x in idx['manifests'] if x['annotations']['org.opencontainers.image.ref.name'] == tag)
layers = json.load(open(blob(m['digest'])))['layers']
with ProcessPoolExecutor(6) as ex:
    res = list(ex.map(count, [l['digest'] for l in layers]))
for (d, s, n), l in zip(res, layers):
    if s > 5e8: print(f'{d[7:19]} {l["size"]/1e9:6.2f} GB gz -> {s/1e9:6.2f} GB unpacked, {n} entries')
print(f'TOTAL unpacked {sum(r[1] for r in res)/1e9:.2f} GB (limit 55), entries {sum(r[2] for r in res)} (limit 3300000)')
