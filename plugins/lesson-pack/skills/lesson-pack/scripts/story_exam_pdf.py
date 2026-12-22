#!/usr/bin/env python3
"""One-story guide + solved exam PDF (colour, A4) from a story content file.
Usage: python3 story_exam_pdf.py story_content.py OUT.pdf [--exam-only] [--no-story] [--signature "Prepared by ..."]
Content names (see templates/story_template.py):
  META    = dict(course, title, built)
  STORY   = [dict(title, modules, hook, points=[...], bridge), ...]     one chapter per module/group, in course order
  EXAM    = [dict(q, marks, answer, steps=[...], check=(python_expression, expected_value) or None, src), ...]
  FORMULAS= [(name, formula, note), ...]
Every EXAM item with a `check` is evaluated in Python and the build STOPS on a mismatch: numbers are never trusted from memory.
Marks are summed per exam and printed. Text may use **bold**. No analogies are added by this script.
"""
import argparse, importlib.util, math, re, sys
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.colors import Color, white
from reportlab.lib.units import mm
from reportlab.platypus import BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table, TableStyle, KeepTogether, PageBreak
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

ap = argparse.ArgumentParser(); ap.add_argument('content'); ap.add_argument('out')
ap.add_argument('--exam-only', action='store_true'); ap.add_argument('--no-story', action='store_true')
ap.add_argument('--no-credit', action='store_true', help='leave the small "Made with" line off the end')
ap.add_argument('--signature', default='', help='footer line on every page; only when the user asked for a signed copy')
A = ap.parse_args()
spec = importlib.util.spec_from_file_location('c', A.content); C = importlib.util.module_from_spec(spec); spec.loader.exec_module(C)
M, STORY, EXAM, FORM = C.META, getattr(C, 'STORY', []), getattr(C, 'EXAM', []), getattr(C, 'FORMULAS', [])

# ---- verify every number that has a check
env = {k: getattr(math, k) for k in dir(math) if not k.startswith('_')}; env.update(abs=abs, round=round, min=min, max=max, sum=sum, pow=pow)
bad = 0
for i, e in enumerate(EXAM, 1):
    if e.get('check'):
        expr, want = e['check']
        got = eval(expr, {'__builtins__': {}}, env)
        if isinstance(want, bool) or not isinstance(want, (int, float)): ok = got == want
        elif isinstance(want, int): ok = isinstance(got, int) and got == want or (isinstance(got, float) and got.is_integer() and int(got) == want)
        else:   # a float is checked to the decimals it is written with: 3.33 or 3.3 pass for 10/3, 3.4 does not
            dec = len(repr(want).split('.')[1]) if '.' in repr(want) and 'e' not in repr(want) else 9
            ok = abs(got - want) <= 0.5 * 10 ** -dec + 1e-12
        if not ok: bad += 1; print(f'Q{i}: CHECK FAILED  {expr} = {got!r}, text says {want!r}')
if bad: sys.exit(f'{bad} number check(s) failed; fix the content, nothing was built')
print(f'{len(EXAM)} questions, {sum(e.get("marks", 0) for e in EXAM)} marks, {sum(1 for e in EXAM if e.get("check"))} numbers verified in Python')

NAVY, ORANGE, BEIGE, CREAM = Color(.122, .227, .408), Color(.816, .4, .11), Color(.788, .725, .561), Color(.984, .969, .925)
for n, f in [('LS', 'Regular'), ('LSB', 'Bold'), ('LSI', 'Italic')]:
    try: pdfmetrics.registerFont(TTFont(n, f'/usr/share/fonts/truetype/liberation/LiberationSans-{f}.ttf'))
    except Exception: pass
ok_font = 'LS' in pdfmetrics.getRegisteredFontNames()
F, FB = ('LS', 'LSB') if ok_font else ('Helvetica', 'Helvetica-Bold')
if ok_font: pdfmetrics.registerFontFamily('LS', normal='LS', bold='LSB', italic='LSI', boldItalic='LSB')
st = lambda n, **k: ParagraphStyle(n, **{'fontName': F, 'fontSize': k.pop('size', 10.5), 'leading': k.pop('lead', 14.5), **k})
BODY, SMALL = st('b', spaceAfter=3), st('s', size=8.5, lead=11, textColor=Color(.4, .4, .4))
H1, H2 = st('h1', size=22, lead=26, textColor=NAVY, fontName=FB, spaceAfter=6), st('h2', size=14, lead=17, textColor=NAVY, fontName=FB, spaceBefore=10, spaceAfter=4)
H3 = st('h3', size=11.5, lead=14, textColor=ORANGE, fontName=FB, spaceBefore=6, spaceAfter=2)
BUL = st('bl', leftIndent=12, bulletIndent=2, spaceAfter=2)
def md(t): return re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', str(t).replace('&', '&amp;').replace('<', '&lt;'))

def chapter(i, ch):
    f = [Paragraph(f"Part {i} · {md(ch['title'])}" + (f"  <font size=9 color='#888888'>({md(ch['modules'])})</font>" if ch.get('modules') else ''), H2)]
    if ch.get('hook'): f.append(Paragraph(f"<i>{md(ch['hook'])}</i>", BODY))
    f += [Paragraph(md(p), BUL, bulletText='•') for p in ch.get('points', [])]
    if ch.get('bridge'):
        t = Table([[Paragraph(f"<b>Next:</b> {md(ch['bridge'])}", BODY)]], colWidths=[170 * mm])
        t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), CREAM), ('BOX', (0, 0), (-1, -1), .6, BEIGE), ('LEFTPADDING', (0, 0), (-1, -1), 8), ('TOPPADDING', (0, 0), (-1, -1), 5), ('BOTTOMPADDING', (0, 0), (-1, -1), 5)]))
        f += [Spacer(1, 3), t]
    return f

def question(i, e):
    f = [Paragraph(f"Q{i}. {md(e['q'])}  <font color='#d0661c'>[{e.get('marks', '')} marks]</font>", H3), Paragraph(f"<b>Answer:</b> {md(e['answer'])}", BODY)]
    f += [Paragraph(md(s), BUL, bulletText='–') for s in e.get('steps', [])]
    if e.get('src'): f.append(Paragraph(md(e['src']), SMALL))
    return KeepTogether(f)

def page(c, d):
    c.saveState(); c.setFont(F, 8); c.setFillColor(Color(.4, .4, .4))
    c.drawString(18 * mm, 10 * mm, f"{M['course']} | {M['title']}"[:100]); c.drawRightString(A4[0] - 18 * mm, 10 * mm, f'Page {d.page}')
    if A.signature: c.setFont(F, 7); c.drawCentredString(A4[0] / 2, 6 * mm, A.signature)
    c.restoreState()

doc = BaseDocTemplate(A.out, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=18 * mm, title=f"{M['course']} {M['title']}")
doc.addPageTemplates([PageTemplate(frames=[Frame(18 * mm, 18 * mm, A4[0] - 36 * mm, A4[1] - 34 * mm, id='f')], onPage=page)])
S = [Paragraph(f"{M['course']} · {md(M['title'])}", H1)]
if M.get('built'): S.append(Paragraph(md(M['built']), SMALL))
if STORY and not (A.exam_only or A.no_story):
    S += [Paragraph('The one story', H2)] + [x for i, ch in enumerate(STORY, 1) for x in chapter(i, ch)]
if EXAM: S += [Paragraph(f"Solved exam ({sum(e.get('marks', 0) for e in EXAM)} marks)", H2)] + [question(i, e) for i, e in enumerate(EXAM, 1)]
if FORM and not A.exam_only: S += [PageBreak(), Paragraph('Formula sheet', H2), Table([[Paragraph(f'<b>{md(n)}</b>', BODY), Paragraph(md(f), BODY), Paragraph(md(nt), SMALL)] for n, f, nt in FORM], colWidths=[40 * mm, 70 * mm, 60 * mm], style=TableStyle([('GRID', (0, 0), (-1, -1), .4, BEIGE), ('VALIGN', (0, 0), (-1, -1), 'TOP'), ('ROWBACKGROUNDS', (0, 0), (-1, -1), [white, CREAM])]))]
if not A.no_credit: S += [Spacer(1, 14), Paragraph('Made with Lesson Pack by Azzam Aloudah (azzamaloudah.com)', st('cr', size=7.5, lead=10, textColor=Color(.55, .55, .55), alignment=1))]
doc.build(S); print('wrote', A.out)
