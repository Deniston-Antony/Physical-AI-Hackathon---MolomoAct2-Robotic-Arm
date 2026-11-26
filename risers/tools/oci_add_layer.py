"""Add one layer of files to an image in an OCI image layout folder, and tag the result. No Docker needed.
Usage: python3 -I oci_add_layer.py <layout_dir> <base_tag> <new_tag> <src_file>=<path in image> ...
The new image is the base image + one gzip layer holding the files (root:root, 0644; their folders 0755).
"""
import gzip, hashlib, io, json, os, sys, tarfile, time

layout, base_tag, new_tag, *pairs = sys.argv[1:]
blobs = os.path.join(layout, 'blobs', 'sha256')
index_path = os.path.join(layout, 'index.json')
index = json.load(open(index_path))
base = next(m for m in index['manifests'] if m['annotations']['org.opencontainers.image.ref.name'] == base_tag)


def read(d):
    return open(os.path.join(blobs, d.split(':')[1]), 'rb').read()


def write(data):
    d = 'sha256:' + hashlib.sha256(data).hexdigest()
    with open(os.path.join(blobs, d.split(':')[1]), 'wb') as f:
        f.write(data)
    return d


manifest = json.loads(read(base['digest']))
config = json.loads(read(manifest['config']['digest']))
mtime = int(time.time())
raw = io.BytesIO()
with tarfile.open(fileobj=raw, mode='w', format=tarfile.PAX_FORMAT) as tar:
    dirs = set()
    for pair in pairs:
        _, dest = pair.split('=', 1)
        parts = dest.strip('/').split('/')[:-1]
        for i in range(1, len(parts) + 1):
            dirs.add('/'.join(parts[:i]))
    for d in sorted(dirs):
        ti = tarfile.TarInfo(d); ti.type = tarfile.DIRTYPE; ti.mode = 0o755; ti.mtime = mtime
        tar.addfile(ti)
    for pair in pairs:
        src, dest = pair.split('=', 1)
        data = open(src, 'rb').read()
        ti = tarfile.TarInfo(dest.strip('/')); ti.size = len(data); ti.mode = 0o644; ti.mtime = mtime
        tar.addfile(ti, io.BytesIO(data))
tar_bytes = raw.getvalue()
diff_id = 'sha256:' + hashlib.sha256(tar_bytes).hexdigest()
gz = gzip.compress(tar_bytes, mtime=0)
layer_digest = write(gz)
base_layer_type = manifest['layers'][-1]['mediaType']
layer_type = base_layer_type if 'gzip' in base_layer_type else 'application/vnd.oci.image.layer.v1.tar+gzip'
manifest['layers'].append({'mediaType': layer_type, 'digest': layer_digest, 'size': len(gz)})
config['rootfs']['diff_ids'].append(diff_id)
config.setdefault('history', []).append({'created': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(mtime)),
                                         'created_by': 'oci_add_layer.py: ' + ' '.join(p.split('=', 1)[1] for p in pairs)})
cfg = json.dumps(config, separators=(',', ':')).encode()
manifest['config'] = {**manifest['config'], 'digest': write(cfg), 'size': len(cfg)}
man = json.dumps(manifest, separators=(',', ':')).encode()
man_digest = write(man)
index['manifests'] = [m for m in index['manifests'] if m['annotations']['org.opencontainers.image.ref.name'] != new_tag]
index['manifests'].append({'mediaType': base['mediaType'], 'digest': man_digest, 'size': len(man),
                           'annotations': {'org.opencontainers.image.ref.name': new_tag}})
json.dump(index, open(index_path, 'w'))
print('layer', layer_digest, len(gz), 'bytes; base layer type', base_layer_type)
print('manifest', man_digest, '; tag', new_tag)
