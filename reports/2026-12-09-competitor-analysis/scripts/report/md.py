"""Write the same content to the PDF (reportlab flowables, via build_report.py) and to a Markdown README.

Every helper returns the PDF flowables (like build_report's helpers) and appends the Markdown version to MD.
"""
import html
import re

import build_report as T

MD = []
FIG_MD_DIR = 'figures'   # figure path as seen from the README


def md_text(s):
    s = re.sub(r'<b>(.*?)</b>', r'**\1**', s, flags=re.S)
    s = re.sub(r'<i>(.*?)</i>', r'*\1*', s, flags=re.S)
    s = re.sub(r'<font face="Mono">(.*?)</font>', r'`\1`', s, flags=re.S)
    s = re.sub(r'<super>(.*?)</super>', r'^\1', s, flags=re.S)
    s = re.sub(r'<sub>(.*?)</sub>', r'_\1', s, flags=re.S)
    s = s.replace('<br/>', '  \n')
    s = re.sub(r'<[^>]+>', '', s)
    return html.unescape(s)


def H1(t):
    out = T.H1(t)
    MD.append(f'\n## {T._sec[0]}. {t}\n')
    return out


def H2(t):
    out = T.H2(t)
    MD.append(f'\n### {T._sec[0]}.{T._sec[1]} {t}\n')
    return out


def H3(t):
    MD.append(f'\n**{md_text(t)}**\n')
    return T.H3(t)


def P(t):
    MD.append(md_text(t) + '\n')
    return T.P(t)


def bullets(items):
    MD.append('\n'.join(f'- {md_text(x)}' for x in items) + '\n')
    return T.bullets(items)


def numbered(items):
    MD.append('\n'.join(f'{i}. {md_text(x)}' for i, x in enumerate(items, 1)) + '\n')
    return T.numbered(items)


def table(rows, widths, **kw):
    r0 = [md_text(str(c)).replace('|', '/').replace('\n', ' ') for c in rows[0]]
    lines = ['| ' + ' | '.join(r0) + ' |', '|' + '---|' * len(r0)]
    for r in rows[1:]:
        lines.append('| ' + ' | '.join(md_text(str(c)).replace('|', '/').replace('\n', ' ') for c in r) + ' |')
    MD.append('\n'.join(lines) + '\n')
    return T.table(rows, widths, **kw)


def fig(name, caption, width=1.0, max_h=None, md_path=None):
    from pathlib import Path as _Pth
    if md_path is None and _Pth(name).is_absolute():
        md_path = f'{FIG_MD_DIR}/' + str(_Pth(name).relative_to(_Pth(T.FIG_DIR)))
    p = md_path or f'{FIG_MD_DIR}/{name if name.endswith(".png") else name + ".png"}'
    MD.append(f'![{md_text(caption)[:80]}]({p})\n\n*{md_text(caption)}*\n')
    from pathlib import Path
    path = Path(name)
    if not path.is_absolute():  # a bare name is a figure in FIG_DIR (never a folder of the working directory)
        path = Path(T.FIG_DIR) / (name if name.endswith('.png') else name + '.png')
    return T.fig(str(path), caption, width=width, max_h=max_h)


def box(kind, content, title=None):
    t = title or T.BOX[kind][2]
    lines = [f'> **{t}**', '>']
    for c in content:
        if isinstance(c, str):
            lines.append('> ' + md_text(c))
            lines.append('>')
        else:
            lines += [f'> - {md_text(x)}' for x in c]
    MD.append('\n'.join(lines) + '\n')
    return T.box(kind, content, title=title)


def code(text):
    MD.append('```\n' + text.strip('\n') + '\n```\n')
    return T.code(text)


def raw_md(text):
    MD.append(text)
    return []
