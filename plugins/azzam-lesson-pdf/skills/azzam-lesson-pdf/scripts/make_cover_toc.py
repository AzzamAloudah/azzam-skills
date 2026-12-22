#!/usr/bin/env python3
"""Print-friendly course pack: add a cover with a contents table, "p. N of M" for the whole course (top right),
the page within its module as "k/N" (bottom right, e.g. 5/15) and a course/module footer to a merged pack PDF.
Keeps all colours (print-friendly does NOT mean greyscale). The stamps go in the page margins, so nothing is overlaid on content.

Usage: python3 make_cover_toc.py IN.pdf OUT.pdf --course "CS101" --title "Course title" [--subtitle "Modules 1-13 study summary"]
       [--entries entries.json]   JSON list of {"title": "Module 1: ...", "page": 1}  (page = 1-based page of IN.pdf)
       [--module-regex "CS101 . Module (\\d+): (.*)"]  used when --entries is not given: finds module title lines (size > 14 pt)
       [--signature "Prepared by ..."]  only when the user asked for a signature; default none
Needs: pypdf, reportlab, pymupdf (only for auto-detect).
"""
import argparse, io, json, re, sys
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import Color
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

NAVY, ORANGE, BEIGE, CREAM = Color(.122, .227, .408), Color(.816, .4, .11), Color(.788, .725, .561), Color(.984, .969, .925)
for n, f in [('LS', 'Regular'), ('LSB', 'Bold')]:
    try: pdfmetrics.registerFont(TTFont(n, f'/usr/share/fonts/truetype/liberation/LiberationSans-{f}.ttf'))
    except Exception: pass
FONT, BOLD = ('LS', 'LSB') if 'LS' in pdfmetrics.getRegisteredFontNames() else ('Helvetica', 'Helvetica-Bold')

ap = argparse.ArgumentParser()
ap.add_argument('src'); ap.add_argument('out'); ap.add_argument('--course', required=True); ap.add_argument('--title', default='')
ap.add_argument('--subtitle', default='Study summary'); ap.add_argument('--entries'); ap.add_argument('--module-regex'); ap.add_argument('--signature', default='')
A = ap.parse_args()

src = PdfReader(A.src); N = len(src.pages)
if A.entries: entries = json.load(open(A.entries))
else:
    import pymupdf
    rx = re.compile(A.module_regex or (re.escape(A.course) + r'\s*[·-]\s*Module (\d+):\s*(.*)')); doc = pymupdf.open(A.src); entries = []
    for i, p in enumerate(doc):
        for b in p.get_text('dict')['blocks']:
            big = [l for l in b.get('lines', []) if l['spans'] and max(s['size'] for s in l['spans']) > 14]
            if not big: continue
            t = ' '.join(''.join(s['text'] for s in l['spans']).strip() for l in big)   # a long title wraps onto 2+ lines
            t = re.sub(r'\s+', ' ', t).strip()
            if rx.match(t) and not any(e['page'] == i + 1 for e in entries):
                entries.append(dict(title=t.split(' · ', 1)[-1] if ' · ' in t else t, page=i + 1))
    if not entries: sys.exit('no module headings found: pass --entries')
per_toc = 28; ncover = 1 + max(0, (len(entries) - 1) // per_toc)        # cover + contents share page 1; long lists add pages
TOTAL = N + ncover
W, H = A4

def fit(text, font, size, width, lines=2, min_size=8):
    """Wrap text into at most `lines` lines that fit `width`, shrinking the font if needed; never cut words off."""
    while True:
        words, out, cur = text.split(), [], ''
        for wd in words:
            nxt = (cur + ' ' + wd).strip()
            if pdfmetrics.stringWidth(nxt, font, size) <= width or not cur: cur = nxt
            else: out.append(cur); cur = wd
        out.append(cur)
        if (len(out) <= lines and all(pdfmetrics.stringWidth(x, font, size) <= width for x in out)) or size <= min_size: return out, size
        size -= 0.5

def cover():
    out = []
    for k in range(ncover):
        b = io.BytesIO(); c = canvas.Canvas(b, pagesize=A4)
        if k == 0:
            tl, ts = fit(f'{A.course}' + (f' · {A.title}' if A.title else ''), BOLD, 28, W - 104, lines=2, min_size=18)
            band = 110 + len(tl) * ts * 1.2
            c.setFillColor(NAVY); c.rect(0, H - band, W, band, stroke=0, fill=1)
            c.setFillColor(CREAM); c.setFont(BOLD, ts); y = H - 70
            for x in tl: c.drawString(52, y, x); y -= ts * 1.2
            c.setFont(FONT, 14); c.drawString(52, y - 8, A.subtitle)
            c.setFillColor(ORANGE); c.rect(52, y - 24, 90, 3, stroke=0, fill=1)
            y = H - band - 40
        else: y = H - 70
        c.setFillColor(NAVY); c.setFont(BOLD, 15); c.drawString(52, y, 'Contents'); y -= 26
        for e in entries[k * per_toc:(k + 1) * per_toc]:
            et, es = fit(e['title'], FONT, 11, W - 104 - 50, lines=1, min_size=8.5)
            c.setFont(FONT, es); c.setFillColor(Color(.1, .1, .1)); c.drawString(52, y, et[0])
            c.setFillColor(ORANGE); c.setFont(BOLD, 11); c.drawRightString(W - 52, y, f"p. {e['page'] + ncover}")
            c.setStrokeColor(BEIGE); c.setLineWidth(.4); c.line(52, y - 5, W - 52, y - 5); y -= 22
        if A.signature: c.setFont(FONT, 9); c.setFillColor(Color(.35, .35, .35)); c.drawCentredString(W / 2, 30, A.signature)
        c.save(); out.append(PdfReader(io.BytesIO(b.getvalue())).pages[0])
    return out

def module_of(pg):                                                 # entry containing source page pg (1-based)
    cur = ''
    for e in entries:
        if e['page'] <= pg: cur = e['title']
    return cur

def module_page(pg):                                               # (k, n): page k of n inside the module holding source page pg
    starts = [e['page'] for e in entries] + [N + 1]
    for a, b in zip(starts, starts[1:]):
        if a <= pg < b: return pg - a + 1, b - a
    return None

def stamp(no, label, src_pg):
    b = io.BytesIO(); c = canvas.Canvas(b, pagesize=A4)
    c.setFont(FONT, 8); c.setFillColor(Color(.35, .35, .35))
    if src_pg not in busy_top: c.drawRightString(W - 40, H - 22, f'{A.course} · p. {no} of {TOTAL}')
    else: c.drawRightString(W - 22, 8, f'p. {no} of {TOTAL}')
    if src_pg not in busy_bot: c.drawString(40, 24, fit(f'{A.course} | {label}', FONT, 8, W - 130, lines=1, min_size=6)[0][0])
    mp = module_page(src_pg)
    if mp and src_pg not in busy_corner:                            # page k/N of this module, e.g. 5/15, bottom-right
        c.setFont(BOLD, 9); c.setFillColor(NAVY); c.drawRightString(W - 40, 24, f'{mp[0]}/{mp[1]}')
    if A.signature and src_pg not in busy_bot: c.drawCentredString(W / 2, 13, A.signature)   # a signed pack already has it in its own footer
    c.save(); return PdfReader(io.BytesIO(b.getvalue())).pages[0]

# stamps go in the margins and never over text: a lesson pack already has its own "<course> - <lesson> - page N"
# footer, so the course/module footer is added only on pages whose bottom margin is empty
busy_top, busy_bot, busy_corner = set(), set(), set()
try:
    import pymupdf
    d = pymupdf.open(A.src)
    for i, p in enumerate(d):
        ph, pw = p.rect.height, p.rect.width
        if p.get_textbox(pymupdf.Rect(pw - 220, 0, pw, 32)).strip(): busy_top.add(i + 1)
        if p.get_textbox(pymupdf.Rect(0, ph - 34, pw, ph)).strip(): busy_bot.add(i + 1)
        if p.get_textbox(pymupdf.Rect(pw - 90, ph - 34, pw, ph)).strip(): busy_corner.add(i + 1)
    if busy_top: print(f'WARNING: {len(busy_top)} page(s) already have text in the top-right margin (e.g. {sorted(busy_top)[:5]}); '
                       'the "p. N of M" stamp was moved to the bottom-right corner there. Is the input already stamped?')
    if busy_corner: print(f'WARNING: {len(busy_corner)} page(s) have text in the bottom-right corner: no module page k/N there (e.g. {sorted(busy_corner)[:5]})')
    if busy_bot: print(f'{len(busy_bot)} page(s) keep their own footer (no extra course/module footer added there)')
except ImportError: print('pymupdf not installed: margins not checked for existing text')

w = PdfWriter()
for p in cover(): w.add_page(p)
for i, p in enumerate(src.pages):
    p.merge_page(stamp(i + 1 + ncover, module_of(i + 1), i + 1)); w.add_page(p)
w.add_metadata({'/Title': f'{A.course} {A.subtitle}'})
w.write(A.out); print(f'{A.out}: {TOTAL} pages ({ncover} cover/contents + {N}), {len(entries)} contents rows')
