"""Download a public Docker Hub image by digest into an OCI image layout folder, with no Docker. Each blob is
checked against its sha256. Resumes: a blob already on disk with the right hash is kept.
Usage: python3 -I save_image_oci.py <repo> <sha256:digest> <out_dir> <tag>
Load later: tar -cf - -C <out_dir> . | docker load
"""
import hashlib, json, os, sys, urllib.request

repo, digest, out, tag = sys.argv[1:5]
REG = 'https://registry-1.docker.io/v2/' + repo
ACCEPT = ', '.join(['application/vnd.oci.image.manifest.v1+json', 'application/vnd.docker.distribution.manifest.v2+json',
                    'application/vnd.oci.image.index.v1+json', 'application/vnd.docker.distribution.manifest.list.v2+json'])


def token():
    u = f'https://auth.docker.io/token?service=registry.docker.io&scope=repository:{repo}:pull'
    return json.load(urllib.request.urlopen(u))['token']


def get(path, accept=None):
    req = urllib.request.Request(REG + path, headers={'Authorization': 'Bearer ' + token(), **({'Accept': accept} if accept else {})})
    return urllib.request.urlopen(req, timeout=120)


blobs = os.path.join(out, 'blobs', 'sha256')
os.makedirs(blobs, exist_ok=True)


def save_blob(d, size):
    p = os.path.join(blobs, d.split(':')[1])
    if os.path.exists(p) and os.path.getsize(p) == size:
        h = hashlib.sha256()
        with open(p, 'rb') as f:
            for c in iter(lambda: f.read(1 << 24), b''):
                h.update(c)
        if 'sha256:' + h.hexdigest() == d:
            print('have', d[:19], f'{size / 1e9:.2f} GB', flush=True)
            return
    h, n = hashlib.sha256(), 0
    with get('/blobs/' + d) as r, open(p + '.part', 'wb') as f:
        for c in iter(lambda: r.read(1 << 22), b''):
            f.write(c); h.update(c); n += len(c)
    assert 'sha256:' + h.hexdigest() == d and n == size, f'hash or size mismatch for {d}'
    os.replace(p + '.part', p)
    print('got ', d[:19], f'{size / 1e9:.2f} GB', flush=True)


with get('/manifests/' + digest, ACCEPT) as r:
    mt, raw = r.headers['Content-Type'], r.read()
assert 'sha256:' + hashlib.sha256(raw).hexdigest() == digest
m = json.loads(raw)
open(os.path.join(blobs, digest.split(':')[1]), 'wb').write(raw)
assert 'layers' in m, 'an index: pick the platform manifest first'
total = m['config']['size'] + sum(l['size'] for l in m['layers'])
print(f'{len(m["layers"])} layers, {total / 1e9:.2f} GB to download', flush=True)
save_blob(m['config']['digest'], m['config']['size'])
for l in m['layers']:
    save_blob(l['digest'], l['size'])
json.dump({'imageLayoutVersion': '1.0.0'}, open(os.path.join(out, 'oci-layout'), 'w'))
json.dump({'schemaVersion': 2, 'manifests': [{'mediaType': mt, 'digest': digest, 'size': len(raw),
          'annotations': {'org.opencontainers.image.ref.name': tag, 'io.containerd.image.name': f'docker.io/{repo}:{tag}'}}]},
          open(os.path.join(out, 'index.json'), 'w'))
print('DONE', out, flush=True)
