"""Compose the v9 base image (tag v9base) in the router OCI layout. No Docker needed.

v9base = router v8 without FLUX's two layers (/opt/hf-home, /opt/flux-action)
       + one layer that deletes the old /positronic (FLUX's positronic tree and its python 3.12 venv)
       + the layers of positro/pi05-droid that hold uv, the openpi venv (/.venv, python 3.11), /openpi,
         /positronic 0.4.12 with its venv (python 3.13), the checkpoint and the tokenizer, byte for byte.
The Ubuntu, CUDA and apt layers of positro/pi05-droid stay out: JAX loads CUDA from its pip wheels.
The pi05 blobs are copied into the router layout, so the layout holds every blob of v9base.
Usage: python3 -I oci_compose_v9.py <router_layout> <pi05_layout>
"""
import gzip, hashlib, io, json, os, shutil, sys, tarfile, time

router, pi05 = sys.argv[1:3]
DROP = {1, 2}  # router v8: /opt/hf-home (FLUX weights), /opt/flux-action (FLUX venv)
# positro/pi05-droid: 12 uv, 14 python 3.11 + /.venv, 15-16 openpi lock and packages, 17 openpi deps, 18-20 /openpi,
# 22-23 /.venv sync and certifi, 24-46 /positronic and its venv, 47 checkpoint, 48 tokenizer.
# Out: 0-11 Ubuntu + CUDA, 13 build tools and ffmpeg, 21 apt (its NSS module comes in the router layer).
PI05_KEEP = [12, 14, 15, 16, 17, 18, 19, 20, 22, 23, *range(24, 47), 47, 48]


def blob(layout, digest):
    return os.path.join(layout, 'blobs', 'sha256', digest.split(':')[1])


def tagged(layout, tag):
    idx = json.load(open(os.path.join(layout, 'index.json')))
    return idx, next(m for m in idx['manifests'] if m['annotations']['org.opencontainers.image.ref.name'] == tag)


def write(data):
    d = 'sha256:' + hashlib.sha256(data).hexdigest()
    with open(blob(router, d), 'wb') as f:
        f.write(data)
    return d


def layer_history(cfg):
    return [i for i, h in enumerate(cfg['history']) if not h.get('empty_layer')]


idx, v8 = tagged(router, 'v8')
man = json.load(open(blob(router, v8['digest'])))
cfg = json.load(open(blob(router, man['config']['digest'])))
pidx, pm = tagged(pi05, 'main')
pman = json.load(open(blob(pi05, pm['digest'])))
pcfg = json.load(open(blob(pi05, pman['config']['digest'])))

hist_at = layer_history(cfg)
layers, diff_ids, history = [], [], []
for i, desc in enumerate(man['layers']):
    if i in DROP:
        continue
    layers.append(desc)
    diff_ids.append(cfg['rootfs']['diff_ids'][i])
# The history keeps the empty entries of v8 and drops the entries of the dropped layers.
drop_hist = {hist_at[i] for i in DROP}
history = [h for j, h in enumerate(cfg['history']) if j not in drop_hist]

# The whiteout layer: '.wh.positronic' deletes /positronic of the lower layers.
raw = io.BytesIO()
with tarfile.open(fileobj=raw, mode='w', format=tarfile.PAX_FORMAT) as tar:
    info = tarfile.TarInfo('.wh.positronic')
    info.mtime = int(time.time())
    tar.addfile(info, io.BytesIO(b''))
raw = raw.getvalue()
gz = gzip.compress(raw, mtime=0)
layers.append({'mediaType': 'application/vnd.oci.image.layer.v1.tar+gzip', 'digest': write(gz), 'size': len(gz)})
diff_ids.append('sha256:' + hashlib.sha256(raw).hexdigest())
history.append({'created': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'created_by': 'oci_compose_v9.py: whiteout /positronic (FLUX tree)'})

phist_at = layer_history(pcfg)
for i in PI05_KEEP:
    desc = dict(pman['layers'][i])
    src = blob(pi05, desc['digest'])
    dst = blob(router, desc['digest'])
    if not os.path.exists(dst) or os.path.getsize(dst) != desc['size']:
        shutil.copyfile(src, dst)
    if desc['mediaType'].endswith('docker.image.rootfs.diff.tar.gzip'):
        desc['mediaType'] = 'application/vnd.oci.image.layer.v1.tar+gzip'
    layers.append(desc)
    diff_ids.append(pcfg['rootfs']['diff_ids'][i])
    h = dict(pcfg['history'][phist_at[i]])
    h['comment'] = f'positro/pi05-droid@{pm["digest"]} layer {i}'
    history.append(h)

cfg['rootfs']['diff_ids'] = diff_ids
cfg['history'] = history
assert len(layers) == len(diff_ids) == len(layer_history(cfg)), (len(layers), len(diff_ids), len(layer_history(cfg)))
cfg_b = json.dumps(cfg, separators=(',', ':')).encode()
man['config'] = {**man['config'], 'digest': write(cfg_b), 'size': len(cfg_b)}
man['layers'] = layers
man_b = json.dumps(man, separators=(',', ':')).encode()
md = write(man_b)
idx['manifests'] = [m for m in idx['manifests'] if m['annotations']['org.opencontainers.image.ref.name'] != 'v9base']
idx['manifests'].append({'mediaType': v8['mediaType'], 'digest': md, 'size': len(man_b),
                         'annotations': {'org.opencontainers.image.ref.name': 'v9base'}})
json.dump(idx, open(os.path.join(router, 'index.json'), 'w'))
total = sum(l['size'] for l in layers) + len(cfg_b)
print(f'v9base {md}: {len(layers)} layers, {total / 1e9:.2f} GB compressed')
