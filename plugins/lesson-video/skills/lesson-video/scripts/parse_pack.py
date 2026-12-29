"""Parse one module of a course summary PDF made from lesson packs (sections A-F per module) into a lesson-pack content.py.
Usage: python3 -I parse_pack.py SRC.pdf MODULE OUT_content.py COURSE   (COURSE e.g. CS101; the module title line must read "COURSE · Module N: title")
Font sizes are calibrated per module (the body size is the most common one), so packs that scale fonts per module still parse.
Always compare the printed counts (bullets, cards, cloze, quiz) with the PDF before using the output.
"""
import pymupdf, re, sys, pprint

SUP = str.maketrans('0123456789-+n', '⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺ⁿ')
src, mod, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
COURSE = sys.argv[4]
doc = pymupdf.open(src)

# ---- module page range
starts = {}
for i, p in enumerate(doc):
    for b in p.get_text('dict')['blocks']:
        for l in b.get('lines', []):
            for s in l['spans']:
                m = re.match(re.escape(COURSE) + r' · Module (\d+):', s['text'])
                if m and s['size'] > 14: starts.setdefault(int(m.group(1)), i)
first = starts[mod]; last = starts.get(mod + 1, len(doc))
SAYMAP = {}

def span_text(spans):
    """spans -> text with ⟨B⟩..⟨/B⟩ bold markers, unicode superscripts, small (<9pt) text wrapped in ⟦ ⟧."""
    out = []
    for s in spans:
        t = s['text']
        if not t: continue
        if s['flags'] & 1:                                     # superscript
            sup = t.strip().translate(SUP)
            plain = re.sub(r'⟨/?B⟩', '', ''.join(out))
            base = re.search(r'([0-9A-Za-z.]+)$', plain)
            b = base.group(1) if base else ''
            if b:
                SAYMAP[b + sup] = f"{b} to the power {t.strip().replace('-', 'minus ')}"
            out.append(sup); continue
        if not t.strip(): out.append(t); continue
        if s['size'] < SMALL: out.append('⟦' + t + '⟧'); continue
        out.append('⟨B⟩' + t + '⟨/B⟩' if s['flags'] & 16 else t)
    return ''.join(out)

def norm(t):
    t = re.sub(r'⟧\s*⟦', ' ', t)
    for _ in range(3):
        t = re.sub(r'(?<!:)⟨/B⟩(\s*)⟨B⟩', r'\1', t)
        t = re.sub(r'⟨B⟩(\s+)', r'\1⟨B⟩', t); t = re.sub(r'(\s+)⟨/B⟩', r'⟨/B⟩\1', t)
        t = re.sub(r'⟨B⟩⟨/B⟩', '', t)
    return t

def join(parts):
    s = ''
    for p in parts:
        p = p.rstrip('\n')
        if not s: s = p; continue
        if re.search(r'[A-Za-z]-$', re.sub(r'⟨/?B⟩|\*\*', '', s).rstrip()) and not s.rstrip().endswith(' -'): s = s.rstrip() + p.lstrip()
        else: s = s.rstrip() + ' ' + p.lstrip()
    return s

# ---- per-module calibration (font sizes are scaled per module in the printed pack)
from collections import Counter
_cnt = Counter(); _xm = []
for pn in range(first, last):
    for b in doc[pn].get_text('dict')['blocks']:
        for l in b.get('lines', []):
            for sp in l['spans']:
                if sp['text'].strip(): _cnt[round(sp['size'], 1)] += len(sp['text'])
            t0 = ''.join(sp['text'] for sp in l['spans']).strip()
            if re.match(r'^§\d|^[A-F]\. ', t0): _xm.append(l['bbox'][0])
BODY = max(_cnt, key=_cnt.get); XM = min(_xm) if _xm else 52
SMALL = BODY * 0.9
print(f"[calibration] body {BODY} margin {XM:.0f}", file=sys.stderr)

GAP = 5.5
# ---- collect flow lines and tables (pages of this module)
items = []   # ('line', page, x, y, size, bold_first, text) or ('table', page, rows)
for pn in range(first, last):
    p = doc[pn]
    # ---- tables: header line gives column x positions; a row starts at each cite (B tables) or number (cards)
    plines = []
    for b in p.get_text('dict')['blocks']:
        for l in b.get('lines', []):
            sp = [x for x in l['spans'] if x['text'].strip()]
            if sp: plines.append(dict(x=l['bbox'][0], y=l['bbox'][1], y1=l['bbox'][3], spans=l['spans'], text=''.join(x['text'] for x in l['spans']).strip(), bold=bool(sp[0]['flags'] & 16), size=sp[0]['size']))
    drawings = p.get_drawings()
    hdr = [l for l in plines if l['bold'] and l['text'] in ('Term', '#') and l['y'] < 785]
    tboxes = []
    for h in hdr:
        same = sorted([l for l in plines if abs(l['y'] - h['y']) < 3 and l['bold']], key=lambda l: l['x'])
        colx = [l['x'] for l in same]; names = [l['text'] for l in same]
        if len(colx) < 4: continue
        kind = 'cards' if h['text'] == '#' else ('B2' if "book" in ' '.join(names).lower() else 'B1')
        body = []
        for l in sorted(plines, key=lambda l: (l['y'], l['x'])):
            if l['y'] <= h['y'] + 2: continue
            if l['y'] > 782: continue
            if l['bold'] and l['size'] >= BODY * 1.05 and l['x'] < colx[0] - 1: break
            if re.match(r'^(Fill in the blanks|Fill the gap|[A-F]\. |B[12]\. |Question cards|Question and answer cards|Self-check|Quiz answers|Quiz key|Extra book details)', l['text']) and l['x'] < colx[0] - 1: break
            if re.search(r'· p\. \d+ of \d+$', l['text']): continue
            if l['text'].startswith((COURSE + ' -', COURSE + ' Full', 'Prepared by', 'Made with Lesson Pack')): continue
            body.append(l)
        if not body: continue
        col_of = lambda x: max(k for k in range(len(colx)) if x >= colx[k] - 3)
        # rows = clusters of lines (all columns together) separated by a vertical gap larger than inline leading
        rows = []; cl = []; cmax = None
        for l in sorted(body, key=lambda l: (l['y'], l['x'])):
            if cl and l['y'] - cmax > GAP:
                rows.append(cl); cl = []
            cl.append(l); cmax = max(cmax if cl[:-1] else -1e9, l['y1'])
        if cl: rows.append(cl)
        rows = [[join([span_text(l['spans']) for l in sorted([l for l in grp if col_of(l['x']) == c], key=lambda l: (l['y'], l['x']))]) for c in range(len(colx))] for grp in rows]
        tboxes.append(pymupdf.Rect(0, h['y'] - 2, 600, (max(l['y'] for l in body) + 12)))
        items.append(('table', pn, h['y'], (kind, rows)))
    for b in p.get_text('dict')['blocks']:
        for l in b.get('lines', []):
            r = pymupdf.Rect(l['bbox'])
            if any(tb.contains(r) or tb.intersects(r) and (r & tb).get_area() > .5 * r.get_area() for tb in tboxes): continue
            sp = [s for s in l['spans'] if s['text'].strip() or s['text'] == ' ']
            if not sp: continue
            txt = ''.join(s['text'] for s in sp)
            if txt.startswith(('Prepared by', 'Made with Lesson Pack')) or re.search(r'· p\. \d+ of \d+$', txt.strip()) or re.match(re.escape(COURSE) + r' - Module \d+.* - page \d+', txt): continue
            first_sp = next(s for s in sp if s['text'].strip())
            items.append(('line', pn, l['bbox'][1], l['bbox'][0], first_sp['size'], bool(first_sp['flags'] & 16), span_text(sp), txt))
items.sort(key=lambda it: (it[1], it[2]))

def clean(t):
    t = norm(re.sub(r'\s+', ' ', t)).strip()
    return t.replace('⟨B⟩', '**').replace('⟨/B⟩', '**').strip()
def cite_split(t):
    """text with ⟦small⟧ -> (text, cite). The final [..] small text is the cite."""
    t = norm(t)
    m = re.search(r'⟦\s*\[([^⟧]*)\]\s*⟧\s*$', t.rstrip())
    cite = ''
    if m: cite = m.group(1); t = t[:m.start()]
    t = norm(re.sub(r'\s*⟦\s*\(?(slides only|book only)\)?\s*⟧', '', t))
    t = t.replace('⟦', '').replace('⟧', '')
    return clean(t), clean(cite)
# ---- state machine over sections
META = dict(course=COURSE, module=mod, title='')
A, KEYDEFS, B1, B2, C, CARDS, CLOZE_RAW, QUIZ_RAW = [], [], [], [], [], [], [], []
F_quiz, F_self, F_cloze = [], [], []
EXTRA, EXTRA_CARDS = [], []                # book details a coverage audit added after section F
sec = None; sub = None; cur = None; title_parts = []
def title_done(_): return False; fsub = None; bsub = None
keydef_lines = []

def flush():
    global cur
    if cur is None: return
    kind = cur[0]
    if kind in ('A', 'X'):
        txt = join(cur[2]); body, cite = cite_split(txt)
        m = re.match(r'\*\*([^*]+?):\s*\*\*\s*(.*)$', body) or re.match(r'\*\*([^*]+?)\*\*\s*:\s*(.*)$', body)
        two = re.match(r'\*\*([^*:]+?):\s+([^*]+)\*\*(.*)$', body)      # the text itself starts with a bold term
        if m: label, text = m.group(1).strip(), m.group(2).strip()
        elif two: label, text = two.group(1), f'**{two.group(2).strip()}**' + (' ' if two.group(2).endswith(' ') else '') + two.group(3)
        else: label, text = body.split(':', 1) if ':' in body else ('', body)
        label = label.replace('**', '').strip()
        if kind == 'X': EXTRA.append((label, text, cite))
        else: A[-1][1].append((label, text, cite, [f"m{mod}a{len(A)}.{len(A[-1][1]) + 1}"]))
    elif kind == 'Cfield':
        pass
    elif kind in ('clz', 'quiz', 'fq', 'fs', 'fc'):
        txt = join(cur[2]); body, cite = cite_split(txt)
        body = re.sub(r'^\d+\.\s*', '', body)
        {'clz': CLOZE_RAW, 'quiz': QUIZ_RAW, 'fq': F_quiz, 'fs': F_self, 'fc': F_cloze}[kind].append((body, cite))
    cur = None

cidea = None; cfield = None
def flush_c():
    global cfield
    if cidea is not None and cfield:
        txt = join(cfield[1]); body, cite = cite_split(txt)
        body = re.sub(r'^\*\*[^*]+?:\s*\*\*\s*', '', body)
        cidea[cfield[0]] = body
        if cite: cidea.setdefault('src', cite)
    cfield = None

for it in items:
    if it[0] == 'table':
        kind, rows = it[3]
        for r in rows:
            r = [clean(x.replace('⟦', '').replace('⟧', '')) for x in (r + ['', '', '', ''])[:4]]
            if sec == 'X': EXTRA_CARDS.append((r[1], r[2], r[3]))
            elif kind == 'cards': CARDS.append((r[1], r[2], r[3]))
            else: (B2 if kind == 'B2' else B1).append((r[0].replace('**', ''), r[1], r[2], r[3]))
        continue
    _, pn, y, x, size, bold, txt, raw = it
    rs = raw.strip()
    if sec is None and size >= BODY * 1.3 and bold:
        title_parts.append(re.sub(r'^' + re.escape(COURSE) + r' · Module \d+:\s*', '', rs)); continue
    if rs.startswith('Built from:'): META['built'] = rs; continue
    if sec and rs.startswith('Extra book details') and bold: flush(); flush_c(); sec = 'X'; continue
    if sec == 'X':
        if size < BODY * .95 and cur is None and not rs.startswith('•') or bold and rs.startswith(('Check yourself', 'Self-check')): flush(); continue
        t = re.sub(r'^•\s*', '', txt.strip())
        if (cur is None or re.search(r'\]\s*⟧?\s*$', cur[2][-1].strip())) and '⟨B⟩' in t[:8]: flush(); cur = ('X', None, [t])
        elif cur: cur[2].append(t)
        continue
    m = re.match(r'^([A-F])\. ', rs)
    if m and size >= BODY * 1.2 and bold:
        flush(); flush_c(); sec = m.group(1); continue
    if sec == 'A':
        if size >= BODY * 1.05 and bold and x < XM + 12:
            flush()
            if rs.startswith('Key definitions'): sub = 'kd'; continue
            sub = 'A'; A.append((rs, [])); continue
        if sub == 'kd':
            keydef_lines.append((pn, y, x, txt)); continue
        if rs.startswith('Slide note'):
            flush(); cur = ('note', None, []); continue
        if cur and cur[0] == 'note' and size < BODY * 0.95: continue
        ended = cur is None or cur[0] != 'A' or re.search(r'\]\s*⟧?\s*$', cur[2][-1].strip())
        if ended and bold and size >= BODY * 0.98 and txt.strip().startswith('⟨B⟩') and (':' in rs[:80]) and x < XM + 30:
            flush(); cur = ('A', None, [txt]); continue
        if cur and cur[0] == 'A': cur[2].append(txt)
        continue
    if sec == 'B':
        if rs.startswith('B1.'): bsub = 1
        elif rs.startswith('B2.'): bsub = 2
        continue
    if sec == 'C':
        mi = re.match(r'^Idea (\d+)\.\s*(.*)', rs)
        if mi and bold:
            flush_c(); cidea = dict(title=mi.group(2).strip()); C.append(cidea); continue
        lab = re.match(r'^(The material says|In plain words|Extra \(not in the slides or book\)|Self-check)\s*:', rs)
        if lab and bold:
            flush_c(); key = {'The material says': 'says', 'In plain words': 'plain', 'Self-check': 'q'}.get(lab.group(1), 'extra')
            cfield = (key, [txt]); continue
        if cfield: cfield[1].append(txt)
        else:  # continuation of idea title
            if cidea is not None and bold and size >= BODY * 1.05: cidea['title'] += ' ' + rs
        continue
    if sec == 'D':
        if rs.startswith(('Fill in the blanks', 'Fill the gap')): flush(); sub = 'clz'; continue
        if rs.startswith(('Question cards', 'Question and answer cards')): sub = 'cards'; continue
        if sub == 'clz':
            if re.match(r'^\d+\.\s', rs): flush(); cur = ('clz', None, [txt])
            elif cur: cur[2].append(txt)
        continue
    if sec == 'E':
        if re.match(r'^\d+\.\s', rs): flush(); cur = ('quiz', None, [txt])
        elif cur: cur[2].append(txt)
        continue
    if sec == 'F':
        if rs.startswith(('Quiz answers', 'Quiz key')): flush(); fsub = 'fq'; continue
        if rs.startswith(('Self-check answers', 'Self-check model answers')): flush(); fsub = 'fs'; continue
        if rs.startswith('Fill-in-the-blank answers'): flush(); fsub = 'fc'; continue
        if re.match(r'^\d+\.\s', rs): flush(); cur = (fsub, None, [txt])
        elif cur: cur[2].append(txt)
        continue
flush(); flush_c()

META['title'] = clean(' '.join(title_parts))
# key definitions: two columns, each item starts with a bold "Term:"
cols = {0: [], 1: []}
for pn, y, x, t in keydef_lines:
    # a line may hold both columns; split spans by the bold term start at the right column
    cols[0 if x < 290 else 1].append((pn, y, t))
kd = []
for c in (0, 1): pass
# rebuild from raw line texts: lines at left x hold left col; when PyMuPDF merges both columns in one line, split on 2+ spaces
entries = []
for pn, y, x, t in sorted(keydef_lines, key=lambda r: (r[0], r[1], r[2])):
    entries.append((pn, y, 0 if x < 290 else 1, t))
cur_kd = {0: None, 1: None}; kd_list = []
for pn, y, c, t in entries:
    if t.strip().startswith('⟨B⟩') and re.match(r'^\s*⟨B⟩[^⟨]+(:\s*⟨/B⟩|⟨/B⟩\s*:)', norm(t)):
        cur_kd[c] = [t]; kd_list.append((pn, y, c, cur_kd[c]))
    elif cur_kd[c] is not None: cur_kd[c].append(t)
kd_list.sort(key=lambda r: (r[0], r[1], r[2]))
for pn, y, c, parts in kd_list:
    body = clean(join(parts).replace('⟦', '').replace('⟧', ''))
    m = re.match(r'\*\*([^*]+?):?\s*\*\*:?\s*(.*)', body)
    KEYDEFS.append((m.group(1).rstrip(':').strip(), m.group(2).strip()))

# C: answers from F self-check list (in order)
for i, idea in enumerate(C):
    if i < len(F_self):
        a, s = F_self[i]
        a = re.sub(r'^\**' + re.escape(idea['title']) + r'\s*:\s*\**\s*', '', a)
        idea['a'] = a; idea['asrc'] = s
    idea.setdefault('extra', ''); idea.setdefault('src', '')
    for k in ('says', 'plain', 'extra', 'q'): idea.setdefault(k, '')

# cloze: replace [ ____ ] with [answer]
CLOZE = []
for i, (sent, s) in enumerate(CLOZE_RAW):
    blanks = re.findall(r'\[\s*_+\s*\]', sent)
    ans = F_cloze[i][0] if i < len(F_cloze) else ''
    parts = [] if not blanks else [ans] if len(blanks) == 1 else [p.strip() for p in ans.split(', ', len(blanks) - 1)]
    if len(parts) != len(blanks): parts = (parts + ['?'] * len(blanks))[:len(blanks)]
    for p in parts: sent = re.sub(r'\[\s*_+\s*\]', '[' + p + ']', sent, count=1)
    CLOZE.append((re.sub(r'\*\*(\[[^\]]*\])\*\*', r'\1', sent), s))

QUIZ = []
for i, (q, s) in enumerate(QUIZ_RAW):
    m = re.match(r'\**\((recall|understanding|application)(?:, (?:easy|medium|hard))?\)\**\s*(.*)', q, re.I)
    kind, qq = (m.group(1).lower(), m.group(2)) if m else ('', q)
    a, asrc = F_quiz[i] if i < len(F_quiz) else ('', '')
    QUIZ.append((kind, qq, a, asrc))

SAY = dict(sorted(SAYMAP.items(), key=lambda kv: -len(kv[0])))
with open(out, 'w') as f:
    f.write(f'# Built from the course summary PDF, Module {mod} (pages {first + 1}-{last}).\n')
    for name in ('META', 'A', 'KEYDEFS', 'B1', 'B2', 'C', 'CARDS', 'CLOZE', 'QUIZ', 'EXTRA', 'EXTRA_CARDS', 'SAY'):
        f.write(f'{name} = ' + pprint.pformat(globals()[name], width=140, sort_dicts=False) + '\n\n')
print(f"Module {mod}: pages {first + 1}-{last} | A sections {len(A)}, bullets {sum(len(b) for _, b in A)} | keydefs {len(KEYDEFS)} | "
      f"B1 {len(B1)} B2 {len(B2)} | C {len(C)} (answers {len(F_self)}) | cards {len(CARDS)} | cloze {len(CLOZE)} (ans {len(F_cloze)}) | "
      f"quiz {len(QUIZ)} (ans {len(F_quiz)}) | extra {len(EXTRA)} (cards {len(EXTRA_CARDS)}) | SAY {len(SAY)}")
print('TITLE:', META['title'])
