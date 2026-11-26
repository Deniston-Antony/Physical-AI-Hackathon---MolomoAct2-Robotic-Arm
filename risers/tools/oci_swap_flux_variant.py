"""Rewrite the HF-cache layer of an image in an OCI layout: drop the BF16 `variants/gd` weights, add `variants/gd-fp8r`.
Usage: python3 -I oci_swap_flux_variant.py <layout_dir> <base_tag> <new_tag> <fp8r_dir> [KEY=VALUE env ...]
The layer that holds /opt/hf-home is streamed (pigz -d | filter | pigz), so no full copy lands on disk.
The fp8r files go in as plain files in the snapshot folder; the image env gets the given KEY=VALUE pairs.
"""
import hashlib, json, os, subprocess, sys, tarfile, time

layout, base_tag, new_tag, fp8r_dir, *envs = sys.argv[1:]
blobs = os.path.join(layout, 'blobs', 'sha256')
index_path = os.path.join(layout, 'index.json')
index = json.load(open(index_path))
base = next(m for m in index['manifests'] if m['annotations']['org.opencontainers.image.ref.name'] == base_tag)
REPO = 'opt/hf-home/hub/models--black-forest-labs--flux-3-action-droid'
SNAP = f'{REPO}/snapshots/3d0887bdc7acee1686b19afac267125d519ff4f1'
GD_BLOB = f'{REPO}/blobs/3008582d8efde46d3722f254e680f91ca6aaaec26e2db96f2769e7f6e8464a56'
DROP = {GD_BLOB, f'{SNAP}/variants/gd/model.safetensors'}


def read(d):
    return open(os.path.join(blobs, d.split(':')[1]), 'rb').read()


def write(data):
    d = 'sha256:' + hashlib.sha256(data).hexdigest()
    with open(os.path.join(blobs, d.split(':')[1]), 'wb') as f:
        f.write(data)
    return d


class Hashing:
    """A write-only file that hashes what goes through it."""

    def __init__(self, out):
        self.out, self.h, self.n = out, hashlib.sha256(), 0

    def write(self, b):
        self.h.update(b); self.n += len(b); self.out.write(b)
        return len(b)

    def flush(self):
        self.out.flush()


manifest = json.loads(read(base['digest']))
config = json.loads(read(manifest['config']['digest']))
layer_i = 1
old = manifest['layers'][layer_i]
assert old['digest'].startswith('sha256:90d44a1a'), old
tmp = os.path.join(blobs, 'swap.tmp')
dec = subprocess.Popen(['pigz', '-dc', os.path.join(blobs, old['digest'][7:])], stdout=subprocess.PIPE, bufsize=1 << 20)
out = open(tmp, 'wb')
comp = subprocess.Popen(['pigz', '-6', '-n', '-c'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=1 << 20)
# pigz output is hashed by a reader thread while the tar stream goes into its stdin.
import threading
gz_hash = hashlib.sha256(); gz_size = [0]


def drain():
    while True:
        b = comp.stdout.read(1 << 20)
        if not b:
            break
        gz_hash.update(b); gz_size[0] += len(b); out.write(b)


t = threading.Thread(target=drain); t.start()
raw = Hashing(comp.stdin)
dropped, kept = [], 0
mtime = int(time.time())
with tarfile.open(fileobj=dec.stdout, mode='r|') as src, tarfile.open(fileobj=raw, mode='w|', format=tarfile.PAX_FORMAT) as dst:
    for m in src:
        if m.name.strip('/').lstrip('./') in DROP:
            dropped.append((m.name, m.size)); continue
        dst.addfile(m, src.extractfile(m) if m.isfile() else None); kept += 1
    ti = tarfile.TarInfo(f'{SNAP}/variants/gd-fp8r'); ti.type = tarfile.DIRTYPE; ti.mode = 0o755; ti.mtime = mtime
    dst.addfile(ti)
    for name in sorted(os.listdir(fp8r_dir)):
        p = os.path.join(fp8r_dir, name)
        ti = tarfile.TarInfo(f'{SNAP}/variants/gd-fp8r/{name}'); ti.size = os.path.getsize(p); ti.mode = 0o644; ti.mtime = mtime
        with open(p, 'rb') as f:
            dst.addfile(ti, f)
        print('added', name, ti.size, flush=True)
comp.stdin.close(); t.join(); comp.wait(); dec.wait(); out.close()
assert dec.returncode == 0 and comp.returncode == 0, (dec.returncode, comp.returncode)
assert len(dropped) == 2, dropped
print('dropped', dropped, 'kept', kept, flush=True)
layer_digest = 'sha256:' + gz_hash.hexdigest()
os.rename(tmp, os.path.join(blobs, layer_digest[7:]))
manifest['layers'][layer_i] = {**old, 'digest': layer_digest, 'size': gz_size[0]}
config['rootfs']['diff_ids'][layer_i] = 'sha256:' + raw.h.hexdigest()
env = config['config']['Env']
for kv in envs:
    k = kv.split('=', 1)[0]
    env[:] = [e for e in env if e.split('=', 1)[0] != k] + [kv]
config.setdefault('history', []).append({'created': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(mtime)), 'empty_layer': True,
                                         'created_by': 'oci_swap_flux_variant.py: gd -> gd-fp8r; env ' + ' '.join(envs)})
cfg = json.dumps(config, separators=(',', ':')).encode()
manifest['config'] = {**manifest['config'], 'digest': write(cfg), 'size': len(cfg)}
man = json.dumps(manifest, separators=(',', ':')).encode()
man_digest = write(man)
index['manifests'] = [m for m in index['manifests'] if m['annotations']['org.opencontainers.image.ref.name'] != new_tag]
index['manifests'].append({'mediaType': base['mediaType'], 'digest': man_digest, 'size': len(man),
                           'annotations': {'org.opencontainers.image.ref.name': new_tag}})
json.dump(index, open(index_path, 'w'))
print('layer', layer_digest, gz_size[0], 'bytes; tar', raw.n, 'bytes')
print('manifest', man_digest, '; tag', new_tag)
