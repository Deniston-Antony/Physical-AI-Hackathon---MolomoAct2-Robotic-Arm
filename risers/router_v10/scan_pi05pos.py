"""Dry run of the /positronic -> /pi05pos move: what in pi0.5's layers names /positronic. Usage: scan_pi05pos.py <blob>..."""
import re, sys, tarfile, collections
PAT = re.compile(rb'(?<![\w.-])/positronic(?=[/\s"\':;,)\]]|$)')
for path in sys.argv[1:]:
    names = collections.Counter(); text = []; binary = []; links = []
    with tarfile.open(path, 'r|gz') as tar:
        for m in tar:
            top = m.name.lstrip('./').split('/')[0]
            names[top] += 1
            if (m.issym() or m.islnk()) and PAT.search(m.linkname.encode()):
                links.append((m.name, m.linkname))
            if m.isfile() and m.size < 64 << 20:
                data = tar.extractfile(m).read()
                if PAT.search(data):
                    (binary if b'\0' in data[:8192] else text).append(m.name)
    print(f'== {path[-64:][:12]} tops {dict(names)}')
    print(f'   text {len(text)}: {[t for t in text if not t.endswith(".pyc")][:12]}')
    print(f'   binary {len(binary)}: {binary[:8]}'); print(f'   links {len(links)}: {links[:6]}')
