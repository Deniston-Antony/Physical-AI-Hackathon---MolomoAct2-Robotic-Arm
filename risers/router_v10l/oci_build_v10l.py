"""Build router v10l in an OCI layout: base tag minus some layers, plus a folder layer and a file layer, plus env.
Usage: python3 -I oci_build_v10l.py <layout> <base_tag> <new_tag> --drop <digest prefix>[,...]
         --dir <src dir>=<image dir> --file <src>=<image path> [--file ...] --env K=V [--env ...]
Dropped layers: their diff_ids and their (non-empty) history entries go too. The folder layer is streamed
(tar -> pigz) to a temporary blob, so the 9 GB planner never sits in memory. Files are root:root 0644.
"""
import argparse, gzip, hashlib, io, json, os, subprocess, tarfile, time

ap = argparse.ArgumentParser()
ap.add_argument('layout'); ap.add_argument('base'); ap.add_argument('new')
ap.add_argument('--drop', default=''); ap.add_argument('--dir', action='append', default=[])
ap.add_argument('--file', action='append', default=[]); ap.add_argument('--env', action='append', default=[])
a = ap.parse_args()
blobs = os.path.join(a.layout, 'blobs', 'sha256')
index_path = os.path.join(a.layout, 'index.json')
index = json.load(open(index_path))
base = next(m for m in index['manifests'] if m['annotations']['org.opencontainers.image.ref.name'] == a.base)
read = lambda d: open(os.path.join(blobs, d.split(':')[1]), 'rb').read()


def write(data):
    d = 'sha256:' + hashlib.sha256(data).hexdigest()
    open(os.path.join(blobs, d.split(':')[1]), 'wb').write(data)
    return d


manifest = json.loads(read(base['digest']))
config = json.loads(read(manifest['config']['digest']))
mtime = int(time.time())
now = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(mtime))
layer_type = manifest['layers'][-1]['mediaType']

# --- drop layers ---------------------------------------------------------------------------------------------------
drops = [p for p in a.drop.split(',') if p]
hist = config.get('history', [])
real = [i for i, h in enumerate(hist) if not h.get('empty_layer')]
assert len(real) == len(manifest['layers']) == len(config['rootfs']['diff_ids']), 'history/layers mismatch'
keep_layers, keep_ids, drop_hist = [], [], set()
for k, (layer, did) in enumerate(zip(manifest['layers'], config['rootfs']['diff_ids'])):
    if any(layer['digest'][7:].startswith(p) for p in drops):
        drop_hist.add(real[k]); print('drop', layer['digest'][7:19], f'{layer["size"] / 1e9:.2f} GB gz')
    else:
        keep_layers.append(layer); keep_ids.append(did)
assert len(drop_hist) == len(drops), f'found {len(drop_hist)} of {len(drops)} layers to drop'
manifest['layers'], config['rootfs']['diff_ids'] = keep_layers, keep_ids
config['history'] = [h for i, h in enumerate(hist) if i not in drop_hist]


class Tee:
    """Hashes the uncompressed tar (diff_id) on its way into pigz."""
    def __init__(self, out):
        self.out, self.h = out, hashlib.sha256()

    def write(self, b):
        self.h.update(b); self.out.write(b); return len(b)

    def flush(self):
        self.out.flush()


def add_dirs(tar, paths):
    dirs = set()
    for p in paths:
        parts = p.strip('/').split('/')[:-1]
        dirs.update('/'.join(parts[:i]) for i in range(1, len(parts) + 1))
    for d in sorted(dirs):
        ti = tarfile.TarInfo(d); ti.type = tarfile.DIRTYPE; ti.mode = 0o755; ti.mtime = mtime; tar.addfile(ti)


def add_layer(fill, label):
    tmp = os.path.join(blobs, f'tmp_{os.getpid()}')
    with open(tmp, 'wb') as out:
        pz = subprocess.Popen(['pigz', '-1', '-n', '-c'], stdin=subprocess.PIPE, stdout=out)
        tee = Tee(pz.stdin)
        with tarfile.open(fileobj=tee, mode='w|', format=tarfile.PAX_FORMAT) as tar:
            fill(tar)
        pz.stdin.close(); assert pz.wait() == 0
    h = hashlib.sha256()
    with open(tmp, 'rb') as f:
        for b in iter(lambda: f.read(1 << 24), b''):
            h.update(b)
    digest = 'sha256:' + h.hexdigest()
    os.replace(tmp, os.path.join(blobs, digest[7:]))
    size = os.path.getsize(os.path.join(blobs, digest[7:]))
    manifest['layers'].append({'mediaType': layer_type, 'digest': digest, 'size': size})
    config['rootfs']['diff_ids'].append('sha256:' + tee.h.hexdigest())
    config['history'].append({'created': now, 'created_by': f'oci_build_v10l.py: {label}'})
    print('layer', digest[7:19], f'{size / 1e9:.2f} GB gz', label)


for spec in a.dir:
    src, dst = spec.split('=', 1)
    def fill(tar, src=src, dst=dst.strip('/')):
        names = sorted(n for n in os.listdir(src) if not n.startswith('.') and n != 'DL_DONE')
        add_dirs(tar, [f'{dst}/x'])
        for n in names:
            p = os.path.join(src, n)
            if not os.path.isfile(p):
                continue
            ti = tarfile.TarInfo(f'{dst}/{n}'); ti.size = os.path.getsize(p); ti.mode = 0o644; ti.mtime = mtime
            with open(p, 'rb') as f:
                tar.addfile(ti, f)
    add_layer(fill, f'{dst} ({src})')

if a.file:
    def fill(tar):
        add_dirs(tar, [s.split('=', 1)[1] for s in a.file])
        for spec in a.file:
            src, dst = spec.split('=', 1)
            data = open(src, 'rb').read()
            ti = tarfile.TarInfo(dst.strip('/')); ti.size = len(data); ti.mode = 0o644; ti.mtime = mtime
            tar.addfile(ti, io.BytesIO(data))
    add_layer(fill, ' '.join(s.split('=', 1)[1] for s in a.file))

if a.env:
    env = config['config'].get('Env') or []
    for kv in a.env:
        k = kv.split('=', 1)[0]
        env = [e for e in env if not e.startswith(k + '=')] + [kv]
    config['config']['Env'] = env

cfg = json.dumps(config, separators=(',', ':')).encode()
manifest['config'] = {**manifest['config'], 'digest': write(cfg), 'size': len(cfg)}
man = json.dumps(manifest, separators=(',', ':')).encode()
man_digest = write(man)
index['manifests'] = [m for m in index['manifests'] if m['annotations']['org.opencontainers.image.ref.name'] != a.new]
index['manifests'].append({'mediaType': base['mediaType'], 'digest': man_digest, 'size': len(man),
                           'annotations': {'org.opencontainers.image.ref.name': a.new}})
json.dump(index, open(index_path, 'w'))
print('manifest', man_digest, 'tag', a.new, f'total {sum(l["size"] for l in manifest["layers"]) / 1e9:.2f} GB gz')
