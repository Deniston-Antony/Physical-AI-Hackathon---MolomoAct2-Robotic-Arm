"""Compose router v10 (tag v10) in the router OCI layout from v9.2's layers, v8's FLUX layers and the int8 weights.
No Docker needed. The user's go-ahead (2026-12-03): "go ahead with building the three-model image".

v10 layers, in order:
  v9.2 0          base: Ubuntu, python 3.12, FLUX's /positronic tree and its venv (as v8)
  v8 hf-home*     FLUX weights without the two bf16 text encoder shards (8.9 GB); + text_encoder/risers_q8.safetensors
  v8 flux venv    /opt/flux-action, byte for byte
  v9.2 1*         /opt/molmobot with model_q8.pt (int8 LLM blocks, 6.4 GB) in place of model.pt (10.0 GB)
  v9.2 2-10       /v3, v3 code, FLUX code (flux3_v3rules), old router files
  (v9.2 11, the whiteout of FLUX's /positronic, is left out: FLUX's tree is /positronic again)
  v9.2 12-21      uv, /.venv (openpi, python 3.11), /openpi
  v9.2 22-44*     pi0.5's positronic tree and venv, moved from /positronic to /pi05pos (paths in its text files too)
  v9.2 45*        pi0.5 checkpoint: params_q8.safetensors (int8 Gemma layers, 4.3 GB) in place of params/ (12.4 GB)
  v9.2 46-47      paligemma tokenizer; router files of v9.1 and the NSS module
  v10 code        /router (front.py v10, ...), /router/risers, FLUX's backend_fit.py + risers_flux_te_q8.py,
                  /openpi/scripts/serve_policy.py (imports risers_pi05q8 first)
(* = rewritten here, gzip level 1.)
Usage: python3 -I compose_v10.py <router layout> <v9.2 manifest> <v9.2 config> <v8 config> <v8 manifest> <v10_build dir> <router_v10 dir>
"""
import gzip, hashlib, io, json, os, re, sys, tarfile, time

layout, man92_p, cfg92_p, cfg8_p, man8_p, build, code = sys.argv[1:8]
BLOBS = os.path.join(layout, 'blobs', 'sha256')
GZ = 'application/vnd.oci.image.layer.v1.tar+gzip'
NOW = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
MTIME = int(time.time())
man92, cfg92 = json.load(open(man92_p)), json.load(open(cfg92_p))
cfg8, man8 = json.load(open(cfg8_p)), json.load(open(man8_p))


def blob(d):
    return os.path.join(BLOBS, d.split(':')[1])


def log(msg):
    print(time.strftime('%H:%M:%S'), msg, flush=True)


class Hash:
    def __init__(self, f=None):
        self.f, self.h, self.n = f, hashlib.sha256(), 0

    def write(self, b):
        self.h.update(b)
        self.n += len(b)
        return self.f.write(b) if self.f is not None else len(b)

    def flush(self):
        pass


def write_layer(fill, what):
    """Writes a gzip layer blob; fill(tar) adds the entries. Returns (descriptor, diff_id)."""
    t0 = time.monotonic()
    tmp = os.path.join(BLOBS, f'tmp-v10-{os.getpid()}')
    with open(tmp, 'wb') as out:
        comp = Hash(out)
        gz = gzip.GzipFile(fileobj=comp, mode='wb', compresslevel=1, mtime=0)
        raw = Hash(gz)
        with tarfile.open(fileobj=raw, mode='w|', format=tarfile.PAX_FORMAT) as tar:
            fill(tar)
        gz.close()
    digest = 'sha256:' + comp.h.hexdigest()
    os.replace(tmp, blob(digest))
    log(f'{what}: {raw.n / 1e9:.2f} GB tar -> {comp.n / 1e9:.2f} GB gz, {time.monotonic() - t0:.0f} s, {digest[7:19]}')
    return {'mediaType': GZ, 'digest': digest, 'size': comp.n}, 'sha256:' + raw.h.hexdigest()


def add_file(tar, src, name):
    ti = tarfile.TarInfo(name)
    ti.size = os.path.getsize(src)
    ti.mode, ti.mtime = 0o644, MTIME
    with open(src, 'rb') as f:
        tar.addfile(ti, f)


def add_dir(tar, name):
    ti = tarfile.TarInfo(name)
    ti.type, ti.mode, ti.mtime = tarfile.DIRTYPE, 0o755, MTIME
    tar.addfile(ti)


def norm(name):
    return name[2:] if name.startswith('./') else name


def copy_layer(src_digest, keep, extra=(), rewrite=None):
    """fill() for a layer copied from src_digest: entries for which keep(name) is true, rewrite(member, data) applied,
    then extra [(src file, name in image)]."""
    def fill(tar):
        dropped = 0
        with tarfile.open(blob(src_digest), 'r|gz') as src:
            for m in src:
                if not keep(norm(m.name)):
                    dropped += 1
                    continue
                data = src.extractfile(m) if m.isfile() else None
                if rewrite is not None:
                    m, data = rewrite(m, data)
                tar.addfile(m, data)
        for path, name in extra:
            add_file(tar, path, name)
        log(f'  {src_digest[7:19]}: {dropped} entries left out, {len(extra)} added')
    return fill


# /positronic -> /pi05pos (pi0.5's tree). '/opt/positronic' (checkpoints) is not matched: 't' comes before it.
PAT = re.compile(rb'(?<![\w.-])/positronic(?=[/\s"\':;,)\]]|$)')
moved = {'files': 0, 'texts': 0}


def to_pi05pos(m, data):
    def rename(n):
        n = norm(n)
        return 'pi05pos' + n[len('positronic'):] if n == 'positronic' or n.startswith('positronic/') else n
    new = rename(m.name)
    if new != norm(m.name):
        moved['files'] += 1
    m.name = new
    m.pax_headers.pop('path', None)
    if m.islnk():
        m.linkname = rename(m.linkname)
        m.pax_headers.pop('linkpath', None)
    elif m.issym() and PAT.search(m.linkname.encode()):
        m.linkname = PAT.sub(b'/pi05pos', m.linkname.encode()).decode()
        m.pax_headers.pop('linkpath', None)
    if data is not None and m.size < 64 << 20:
        body = data.read()
        if PAT.search(body) and b'\0' not in body[:8192]:
            body = PAT.sub(b'/pi05pos', body)
            moved['texts'] += 1
        m.size = len(body)
        m.pax_headers.pop('size', None)
        data = io.BytesIO(body)
    return m, data


def code_layer(tar):
    for d in ('router', 'router/risers', 'positronic', 'positronic/positronic', 'positronic/positronic/vendors',
              'positronic/positronic/vendors/flux3_v3rules', 'openpi', 'openpi/scripts'):
        add_dir(tar, d)
    for f in ('front.py', 'route_rule.py', 'v3_steps.py', 'pi05_server.py'):
        add_file(tar, os.path.join(code, f), f'router/{f}')
    for f in ('risers_v3q8.py', 'risers_pi05q8.py', 'v3_q8_server.py'):
        add_file(tar, os.path.join(code, 'risers', f), f'router/risers/{f}')
    for f in ('backend_fit.py', 'risers_flux_te_q8.py'):
        add_file(tar, os.path.join(code, f), f'positronic/positronic/vendors/flux3_v3rules/{f}')
    add_file(tar, os.path.join(code, 'openpi_scripts', 'serve_policy.py'), 'openpi/scripts/serve_policy.py')


def hist(cfg):
    return [h for h in cfg['history'] if not h.get('empty_layer')]


h92, h8 = hist(cfg92), hist(cfg8)
L92, D92 = man92['layers'], cfg92['rootfs']['diff_ids']
assert len(L92) == len(D92) == len(h92) == 49, (len(L92), len(D92), len(h92))
assert L92[11]['size'] < 1000 and L92[45]['size'] > 1e10 and L92[1]['size'] > 7e9

layers, diffs, history = [], [], []


def take(desc, diff, h):
    assert os.path.exists(blob(desc['digest'])) and os.path.getsize(blob(desc['digest'])) == desc['size'], desc
    layers.append(dict(desc, mediaType=GZ) if desc['mediaType'].endswith('tar.gzip') else desc)
    diffs.append(diff)
    history.append(h)


def made(res, created_by):
    take(res[0], res[1], {'created': NOW, 'created_by': f'compose_v10.py: {created_by}'})


TE = 'opt/hf-home/hub/models--black-forest-labs--flux-3-action-base/'
TE_SNAP = TE + 'snapshots/62878e2925e59b7a89ec14463ce89932624c490d/text_encoder/'
TE_DROP = {TE + 'blobs/30a01a0556622645a3cce87b655bbbbbc1f170c196099f1b666c93202c3339a9',
           TE + 'blobs/046296a2a387efb43b0c997d5833c789604d168834f6e0d3064bf7bb13d002a6',
           TE_SNAP + 'model-00001-of-00002.safetensors', TE_SNAP + 'model-00002-of-00002.safetensors',
           TE_SNAP + 'model.safetensors.index.json'}
CK = 'opt/positronic/checkpoints/pi05_droid_jointpos/0/'
V3 = 'opt/molmobot/MolmoBot-Img-DROID/'

take(L92[0], D92[0], h92[0])
assert man8['layers'][1]['digest'].startswith('sha256:8c703884') and man8['layers'][2]['digest'].startswith('sha256:2f2322ff')
made(write_layer(copy_layer(man8['layers'][1]['digest'], lambda n: n not in TE_DROP,
                            [(os.path.join(build, 'flux/base/snapshot/text_encoder/risers_q8.safetensors'),
                              TE_SNAP + 'risers_q8.safetensors')]), 'hf-home'),
     'FLUX weights (v8 /opt/hf-home), text encoder as int8 risers_q8.safetensors')
take(man8['layers'][2], cfg8['rootfs']['diff_ids'][2], h8[2])
made(write_layer(copy_layer(L92[1]['digest'], lambda n: n != V3 + 'model.pt',
                            [(os.path.join(build, 'v3', V3, 'model_q8.pt'), V3 + 'model_q8.pt')]), 'molmobot'),
     'v3 /opt/molmobot with model_q8.pt (int8) in place of model.pt')
for i in range(2, 11):
    take(L92[i], D92[i], h92[i])
for i in range(12, 22):
    take(L92[i], D92[i], h92[i])
for i in range(22, 45):
    made(write_layer(copy_layer(L92[i]['digest'], lambda n: True, rewrite=to_pi05pos), f'v9.2 layer {i} -> /pi05pos'),
         f'v9.2 layer {i} ({h92[i].get("created_by", "")[:60]}) moved from /positronic to /pi05pos')
log(f'/pi05pos: {moved}')
made(write_layer(copy_layer(L92[45]['digest'], lambda n: not n.startswith(CK + 'params/') or n.rstrip('/') == CK + 'params',
                            [(os.path.join(build, 'pi05', CK, 'params_q8.safetensors'), CK + 'params_q8.safetensors')]),
                 'pi0.5 checkpoint'), 'pi0.5 checkpoint with params_q8.safetensors (int8) in place of params/')
for i in (46, 47):
    take(L92[i], D92[i], h92[i])
made(write_layer(code_layer, 'v10 code'), 'router v10 code, risers int8 loaders, FLUX backend_fit, openpi serve_policy')

cfg = dict(cfg92)
cfg['created'] = NOW
cfg['rootfs'] = {'type': 'layers', 'diff_ids': diffs}
cfg['history'] = history
cfg_b = json.dumps(cfg, separators=(',', ':')).encode()


def put(data):
    d = 'sha256:' + hashlib.sha256(data).hexdigest()
    with open(blob(d), 'wb') as f:
        f.write(data)
    return d


man = {'schemaVersion': 2, 'mediaType': man92['mediaType'],
       'config': {'mediaType': man92['config']['mediaType'], 'digest': put(cfg_b), 'size': len(cfg_b)},
       'layers': layers}
man_b = json.dumps(man, separators=(',', ':')).encode()
md = put(man_b)
idx_p = os.path.join(layout, 'index.json')
idx = json.load(open(idx_p))
open(os.path.join(layout, 'index.before_v10.json'), 'w').write(json.dumps(idx))
idx['manifests'] = [m for m in idx['manifests'] if m['annotations']['org.opencontainers.image.ref.name'] != 'v10']
idx['manifests'].append({'mediaType': man['mediaType'], 'digest': md, 'size': len(man_b),
                         'annotations': {'org.opencontainers.image.ref.name': 'v10'}})
json.dump(idx, open(idx_p, 'w'))
log(f'v10 {md}: {len(layers)} layers, {sum(l["size"] for l in layers) / 1e9:.2f} GB compressed')
