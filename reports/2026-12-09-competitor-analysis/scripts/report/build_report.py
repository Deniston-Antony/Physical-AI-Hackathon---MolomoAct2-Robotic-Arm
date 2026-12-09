"""Technical-report PDF template (reportlab + matplotlib mathtext).

Copy this file next to your project's results (for example <project>/report/build_report.py),
edit the CONFIG block, and replace the demo `build_story()` with the real content.
Run `python report_template.py` once as-is to see a demo PDF of every building block.

Needs: reportlab, matplotlib, pillow.  Fonts: DejaVu, shipped with matplotlib (Greek
letters, ±, ², → all render).

Building blocks (all return a list of flowables, so you write `s += H2('...')`):
  H1, H2, H3          numbered headings, H1/H2 go into the table of contents + PDF outline
  P(text)             paragraph (reportlab mini-HTML: <b>, <i>, <sub>, <super>, <font face="Mono">)
  bullets, numbered   lists
  fig(path, caption)  image scaled to the text width, kept together with its caption
  eq(tex, ...)        centred display formulas (matplotlib mathtext, no $...$ needed)
  matrix(rows)        bracketed matrix; combine with mat_eq(['F =', matrix(...)])
  table(rows, widths) zebra table, widths are fractions of the text width
  box(kind, items)    callout: 'why', 'alt' (other possibilities), 'key', 'note', 'warn'
  step(...)           What / How / Why / Other possibilities block for one method step
  code(text)          monospaced code excerpt
Mathtext limits: no \\begin{bmatrix} (use matrix()), no \\big / \\Big (use \\left( \\right),
\\left. ... \\right|_{x}), use \\dfrac for full-size fractions.
"""
import io
from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from PIL import Image as PILImage  # noqa: E402
from reportlab.lib import colors  # noqa: E402
from reportlab.lib.enums import TA_CENTER  # noqa: E402
from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.lib.styles import ParagraphStyle  # noqa: E402
from reportlab.lib.units import cm  # noqa: E402
from reportlab.pdfbase import pdfmetrics  # noqa: E402
from reportlab.pdfbase.ttfonts import TTFont  # noqa: E402
from reportlab.platypus import (BaseDocTemplate, CondPageBreak, Frame, Image, KeepTogether,  # noqa: E402
                                NextPageTemplate, PageBreak, PageTemplate, Paragraph,
                                Preformatted, Spacer, Table, TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents  # noqa: E402

# =============================== CONFIG (edit) ======================================
TITLE = 'Technical report title'
SUBTITLE = 'One line that says what was solved and how'
KICKER = 'COURSE · HOMEWORK N'
RUNNING_HEAD = 'Short title for the page header'
AUTHOR = 'Your name'
OUT = Path(__file__).resolve().parent / 'Technical_Report.pdf'
FIG_DIR = Path(__file__).resolve().parent / 'figures'
# ====================================================================================

_FONTS = Path(matplotlib.get_data_path()) / 'fonts' / 'ttf'
pdfmetrics.registerFont(TTFont('Sans', str(_FONTS / 'DejaVuSans.ttf')))
pdfmetrics.registerFont(TTFont('Sans-Bold', str(_FONTS / 'DejaVuSans-Bold.ttf')))
pdfmetrics.registerFont(TTFont('Sans-Italic', str(_FONTS / 'DejaVuSans-Oblique.ttf')))
pdfmetrics.registerFont(TTFont('Mono', str(_FONTS / 'DejaVuSansMono.ttf')))
pdfmetrics.registerFontFamily('Sans', normal='Sans', bold='Sans-Bold', italic='Sans-Italic',
                              boldItalic='Sans-Bold')

INK = colors.HexColor('#0b0b0b')
INK2 = colors.HexColor('#52514e')
MUTED = colors.HexColor('#898781')
BLUE = colors.HexColor('#2a78d6')
LINE = colors.HexColor('#c3c2b7')
GRID = colors.HexColor('#e1e0d9')
BG = colors.HexColor('#f0efec')
BOX = {'why': (colors.HexColor('#e8f1fc'), BLUE, 'Why'),
       'alt': (colors.HexColor('#fdf0ea'), colors.HexColor('#eb6834'), 'Other possibilities'),
       'key': (colors.HexColor('#e6f5ee'), colors.HexColor('#1baf7a'), 'Key point'),
       'note': (BG, MUTED, 'Note'),
       'warn': (colors.HexColor('#fdf6e3'), colors.HexColor('#eda100'), 'Watch out')}

PAGE_W, PAGE_H = A4
MARGIN = 2.0 * cm
TEXT_W = PAGE_W - 2 * MARGIN

ST = {
    'title': ParagraphStyle('title', fontName='Sans-Bold', fontSize=24, leading=30, textColor=INK),
    'subtitle': ParagraphStyle('subtitle', fontName='Sans', fontSize=13, leading=18, textColor=INK2),
    'h1': ParagraphStyle('h1', fontName='Sans-Bold', fontSize=16, leading=21, textColor=INK,
                         spaceBefore=6, spaceAfter=8),
    'h2': ParagraphStyle('h2', fontName='Sans-Bold', fontSize=12.5, leading=17, textColor=INK,
                         spaceBefore=10, spaceAfter=5),
    'h3': ParagraphStyle('h3', fontName='Sans-Bold', fontSize=10.5, leading=14, textColor=INK2,
                         spaceBefore=6, spaceAfter=3),
    'body': ParagraphStyle('body', fontName='Sans', fontSize=9.6, leading=14, textColor=INK,
                           spaceAfter=5),
    'bullet': ParagraphStyle('bullet', fontName='Sans', fontSize=9.6, leading=13.6, textColor=INK,
                             leftIndent=14, bulletIndent=3, spaceAfter=2.5),
    'caption': ParagraphStyle('caption', fontName='Sans', fontSize=8.3, leading=11, textColor=INK2,
                              spaceAfter=10, spaceBefore=2),
    'cell': ParagraphStyle('cell', fontName='Sans', fontSize=8.4, leading=10.8, textColor=INK),
    'cellb': ParagraphStyle('cellb', fontName='Sans-Bold', fontSize=8.4, leading=10.8, textColor=INK),
    'box': ParagraphStyle('box', fontName='Sans', fontSize=9.1, leading=13, textColor=INK, spaceAfter=2),
    'boxtitle': ParagraphStyle('boxtitle', fontName='Sans-Bold', fontSize=9.1, leading=13,
                               textColor=INK, spaceAfter=2),
    'code': ParagraphStyle('code', fontName='Mono', fontSize=7.6, leading=9.8, textColor=INK),
    'toc1': ParagraphStyle('toc1', fontName='Sans-Bold', fontSize=10, leading=15, textColor=INK),
    'toc2': ParagraphStyle('toc2', fontName='Sans', fontSize=9, leading=12.5, textColor=INK2,
                           leftIndent=14),
    'center': ParagraphStyle('center', fontName='Sans', fontSize=9.6, leading=14, alignment=TA_CENTER),
}


def f(x, n=2):
    """Format a number for the text (keep every number in the report coming from results)."""
    return f'{x:.{n}f}'


# ------------------------------------------------------------------ headings
_sec = [0, 0]


def H1(text):
    _sec[0] += 1
    _sec[1] = 0
    p = Paragraph(f'{_sec[0]}. {text}', ST['h1'])
    p._toc = (0, f'{_sec[0]}. {text}')
    return [CondPageBreak(5 * cm), p]


def H2(text):
    _sec[1] += 1
    p = Paragraph(f'{_sec[0]}.{_sec[1]} {text}', ST['h2'])
    p._toc = (1, f'{_sec[0]}.{_sec[1]} {text}')
    return [CondPageBreak(3.5 * cm), p]


def H3(text):
    return [Paragraph(text, ST['h3'])] if text else []


# ------------------------------------------------------------------ text
def P(text, style='body'):
    return [Paragraph(text, ST[style])]


def bullets(items):
    return [Paragraph(t, ST['bullet'], bulletText='•') for t in items]


def numbered(items):
    return [Paragraph(t, ST['bullet'], bulletText=f'{i}.') for i, t in enumerate(items, 1)]


# ------------------------------------------------------------------ figures
def fig(path, caption, width=1.0, max_h=None):
    """Image at `width` x text width. `path` may be a file name inside FIG_DIR."""
    path = Path(path)
    if not path.is_absolute() and not path.exists():
        path = FIG_DIR / (path.name if path.suffix else f'{path.name}.png')
    if not path.exists():
        return box('warn', [f'Missing figure: {path}'], title='Figure placeholder')
    w_px, h_px = PILImage.open(path).size
    w = TEXT_W * width
    h = w * h_px / w_px
    if max_h and h > max_h:
        h = max_h
        w = h * w_px / h_px
    return [KeepTogether([Image(str(path), width=w, height=h), Paragraph(caption, ST['caption'])])]


# ------------------------------------------------------------------ formulas
_eq_cache = {}


def _tex(tex, size):
    key = (tex, size)
    if key not in _eq_cache:
        fg = plt.figure(figsize=(0.01, 0.01))
        fg.text(0, 0, f'${tex}$', fontsize=size, color='#0b0b0b')
        buf = io.BytesIO()
        fg.savefig(buf, dpi=300, bbox_inches='tight', pad_inches=0.03, transparent=True)
        plt.close(fg)
        w_px, h_px = PILImage.open(io.BytesIO(buf.getvalue())).size
        _eq_cache[key] = (buf.getvalue(), w_px * 72 / 300, h_px * 72 / 300)
    data, w, h = _eq_cache[key]
    return Image(io.BytesIO(data), width=w, height=h)


def eq(*texs, size=11.5):
    t = Table([[_tex(x, size)] for x in texs], colWidths=[TEXT_W])
    t.setStyle(TableStyle([('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                           ('TOPPADDING', (0, 0), (-1, -1), 2), ('BOTTOMPADDING', (0, 0), (-1, -1), 2)]))
    return [t, Spacer(1, 4)]


def matrix(rows, size=10.5):
    """Bracketed matrix; rows is a list of lists of mathtext strings."""
    n_c = len(rows[0])
    data = [[''] + [_tex(c, size) for c in r] + [''] for r in rows]
    widths = [4] + [max(_tex(r[j], size).drawWidth for r in rows) + 10 for j in range(n_c)] + [4]
    t = Table(data, colWidths=widths)
    last = n_c + 1
    t.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 1.5), ('BOTTOMPADDING', (0, 0), (-1, -1), 1.5),
        ('LINEBEFORE', (0, 0), (0, -1), 0.9, INK), ('LINEABOVE', (0, 0), (0, 0), 0.9, INK),
        ('LINEBELOW', (0, -1), (0, -1), 0.9, INK),
        ('LINEAFTER', (last, 0), (last, -1), 0.9, INK), ('LINEABOVE', (last, 0), (last, 0), 0.9, INK),
        ('LINEBELOW', (last, -1), (last, -1), 0.9, INK)]))
    return t


def mat_eq(parts, size=10.5):
    """Centred row of formula strings and matrix() tables, e.g. ['F =', matrix(rows)]."""
    cells = [(_tex(p, size) if isinstance(p, str) else p) for p in parts]
    widths = [(c.drawWidth if isinstance(c, Image) else sum(c._colWidths)) + 7 for c in cells]
    t = Table([cells], colWidths=widths)
    t.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                           ('LEFTPADDING', (0, 0), (-1, -1), 3), ('RIGHTPADDING', (0, 0), (-1, -1), 3)]))
    t.hAlign = 'CENTER'
    return [t, Spacer(1, 6)]


# ------------------------------------------------------------------ tables, boxes, code
def table(rows, widths, header=True, zebra=True, bold_col0=False):
    data = []
    for i, r in enumerate(rows):
        st = ST['cellb'] if (header and i == 0) else ST['cell']
        data.append([Paragraph(str(c), ST['cellb'] if (bold_col0 and j == 0 and i > 0) else st)
                     for j, c in enumerate(r)])
    t = Table(data, colWidths=[w * TEXT_W for w in widths], repeatRows=1 if header else 0)
    style = [('VALIGN', (0, 0), (-1, -1), 'TOP'), ('LINEBELOW', (0, -1), (-1, -1), 0.6, LINE),
             ('TOPPADDING', (0, 0), (-1, -1), 3.2), ('BOTTOMPADDING', (0, 0), (-1, -1), 3.2),
             ('LEFTPADDING', (0, 0), (-1, -1), 4), ('RIGHTPADDING', (0, 0), (-1, -1), 4)]
    if header:
        style.append(('LINEBELOW', (0, 0), (-1, 0), 0.8, LINE))
    if zebra:
        style += [('BACKGROUND', (0, i), (-1, i), colors.HexColor('#f7f7f4'))
                  for i in range(1 if header else 0, len(rows)) if i % 2 == 0]
    t.setStyle(TableStyle(style))
    return [t, Spacer(1, 8)]


def box(kind, content, title=None):
    """Callout. content: strings (paragraphs) or lists of strings (bullets)."""
    bg, edge, default_title = BOX[kind]
    flow = [Paragraph(title or default_title, ST['boxtitle'])]
    for c in content:
        if isinstance(c, str):
            flow.append(Paragraph(c, ST['box']))
        elif isinstance(c, list):
            flow += [Paragraph(x, ST['box'], bulletText='•') for x in c]
        else:
            flow.append(c)
    t = Table([[flow]], colWidths=[TEXT_W])
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), bg), ('LINEBEFORE', (0, 0), (0, -1), 3, edge),
                           ('LEFTPADDING', (0, 0), (-1, -1), 9), ('RIGHTPADDING', (0, 0), (-1, -1), 8),
                           ('TOPPADDING', (0, 0), (-1, -1), 6), ('BOTTOMPADDING', (0, 0), (-1, -1), 6)]))
    return [t, Spacer(1, 8)]


def step(title, what, how, why, alternatives):
    """One method step: What / How (text or list of flowables) / Why box / Other possibilities box.

    why: str or list of str.  alternatives: list of str (shown as bullets).
    """
    out = H3(title) + [Paragraph(f'<b>What:</b> {what}', ST['body'])]
    if isinstance(how, str):
        out += [Paragraph(f'<b>How:</b> {how}', ST['body'])]
    else:
        out += [Paragraph('<b>How:</b>', ST['body'])] + how
    out += box('why', why if isinstance(why, list) else [why])
    out += box('alt', [alternatives])
    return out


def code(text):
    t = Table([[Preformatted(text.strip('\n'), ST['code'])]], colWidths=[TEXT_W])
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f5f5f2')),
                           ('LINEBEFORE', (0, 0), (0, -1), 2, LINE), ('LEFTPADDING', (0, 0), (-1, -1), 8),
                           ('TOPPADDING', (0, 0), (-1, -1), 5), ('BOTTOMPADDING', (0, 0), (-1, -1), 5)]))
    return [t, Spacer(1, 8)]


# ------------------------------------------------------------------ document
class Doc(BaseDocTemplate):
    def __init__(self, path):
        super().__init__(str(path), pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN,
                         topMargin=MARGIN, bottomMargin=MARGIN, title=TITLE, author=AUTHOR)
        frame = Frame(MARGIN, MARGIN, TEXT_W, PAGE_H - 2 * MARGIN, id='f')
        self.addPageTemplates([PageTemplate('cover', [frame], onPage=lambda c, d: None),
                               PageTemplate('page', [frame], onPage=self._decor)])

    def _decor(self, canv, doc):
        canv.saveState()
        canv.setFont('Sans', 7.5)
        canv.setFillColor(MUTED)
        canv.drawString(MARGIN, PAGE_H - MARGIN + 18, RUNNING_HEAD)
        canv.drawRightString(PAGE_W - MARGIN, MARGIN - 22, f'{doc.page}')
        canv.setStrokeColor(GRID)
        canv.line(MARGIN, PAGE_H - MARGIN + 12, PAGE_W - MARGIN, PAGE_H - MARGIN + 12)
        canv.restoreState()

    def afterFlowable(self, flowable):
        if hasattr(flowable, '_toc'):
            level, text = flowable._toc
            key = f'h{self.seq.nextf("heading")}'
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(text, key, level=level, closed=level > 0)
            self.notify('TOCEntry', (level, text, self.page, key))


def cover(hero_fig=None, info_rows=()):
    s = [Spacer(1, 3.2 * cm)] + P(KICKER, 'subtitle') + [Spacer(1, 6)]
    s += P(TITLE, 'title') + P(SUBTITLE, 'subtitle') + [Spacer(1, 1.2 * cm)]
    if hero_fig:
        s += fig(hero_fig, '', width=0.8)
    if info_rows:
        s += table(list(info_rows), [0.22, 0.78], header=False, zebra=False, bold_col0=True)
    return s


def build(sections, cover_flowables, out=OUT):
    """sections: list of functions that each return a list of flowables (one per chapter)."""
    toc = TableOfContents()
    toc.levelStyles = [ST['toc1'], ST['toc2']]
    story = list(cover_flowables) + [NextPageTemplate('page'), PageBreak()]
    story += P('Contents', 'h1') + [toc, PageBreak()]
    for i, sec in enumerate(sections):
        story += ([PageBreak()] if i else []) + sec()
    Doc(out).multiBuild(story)
    print('wrote', out)


# ===================================================== DEMO (replace with real content)
def _demo_glance():
    s = H1('Results at a glance')
    s += P('One paragraph: what was solved and how the report is organised.')
    s += table([['Quantity', 'Result'], ['Main metric', '1.19 m'], ['Second metric', '1.8 deg']],
               [0.45, 0.55])
    s += box('key', [['<b>Finding one.</b> Answer first, then the number that proves it.',
                      '<b>Finding two.</b> ...']], title='Things we learned')
    return s


def _demo_concepts():
    s = H1('Background: the concepts')
    s += H2('A formula with its symbols')
    s += eq(r'\hat{\mathbf{x}}^- = f(\hat{\mathbf{x}}) \qquad P^- = F\,P\,F^{\top} + Q',
            r'K = P^-H^{\top}\left(H P^- H^{\top} + R\right)^{-1}')
    s += table([['Symbol', 'Name', 'Meaning'], ['P', 'covariance', 'how unsure we are'],
                ['K', 'gain', 'how far to move toward the measurement']], [0.12, 0.25, 0.63])
    s += P('<b>Why this formula?</b> Explain in plain words.')
    s += mat_eq([r'F = \dfrac{\partial f}{\partial \mathbf{x}} =',
                 matrix([['1', r'\Delta t'], ['0', '1']])])
    return s


def _demo_steps():
    s = H1('Step by step')
    s += step('Load the data', 'read the inputs into arrays.', 'with library X.',
              'Offline analysis is fast and reproducible.',
              ['Option A and what it would mean.', 'Option B and its trade-off.'])
    s += code('def predict(self, dt):\n    ...')
    return s


if __name__ == '__main__':
    build([_demo_glance, _demo_concepts, _demo_steps],
          cover(info_rows=[['Course', 'Course name'], ['Prepared for', AUTHOR],
                           ['Date', date.today().strftime('%d %B %Y')]]))
