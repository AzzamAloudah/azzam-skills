"""lesson_video.py: lesson-pack content data -> narrated 1080p memorization video with visuals on every point.

Usage:
  python3 lesson_video.py CONTENT.py OUT.mp4 [--course-spoken "C S one zero one"] [--signature "Prepared by ..."  (shown only at key moments: title, map, part openings, final map, end)]
         [--voice am_michael] [--speed 0.95] [--fix fixes.json] [--tts /tmp/tts] [--icons DIR] [--work /tmp/vidwork]
         [--stills-only]

CONTENT.py: META, A, C, CARDS, CLOZE, QUIZ (see SKILL.md), plus optional:
  VIDEO_EXTRA = {bullet_label: [(kind, spec, narration), ...]}   hand-made diagrams ('boxes' or 'cycle')
  ICONS       = {bullet_label_or_section_heading: 'lucide-icon-name'}   override the automatic icon
  NO_ANALOGY  = True                                        optional: drop the analogy panel (same as --no-analogy)
  SPELL_BINARY = True                                       optional: say binary strings and 0x/0b numbers digit by digit
  SAY         = {original_words: spoken_words}                   replaces those words wherever they are spoken
What is new in this version:
- visuals on every point: an icon per bullet and per map part, the text appears sentence by sentence while it is
  said (one highlighted, the rest dimmed), key terms become chips, and lists of 3-6 short items become a diagram
- the narration goes through speech.py: no symbols, no sources (slide, chapter, book, page) ever spoken, numbers in
  words, whole sentences so the voice reads by context
--stills-only renders one frame per kind of screen to OUT_stills/ and stops (for a quick look before the full render)
"""
import argparse, hashlib, html, importlib.util, json, math, os, re, subprocess, sys
import numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from speech import Voice, to_speech, check, rescue, words_to_review, SR

ap = argparse.ArgumentParser()
ap.add_argument('content'); ap.add_argument('out')
ap.add_argument('--course-spoken'); ap.add_argument('--signature', default='')
ap.add_argument('--no-credit', action='store_true', help='leave the small "Made with" line off the closing screen')
ap.add_argument('--voice', default='am_michael'); ap.add_argument('--speed', type=float, default=0.95)
ap.add_argument('--fix'); ap.add_argument('--tts', default='/tmp/tts'); ap.add_argument('--icons', default='/tmp/tts/icons/node_modules/lucide-static/icons')
ap.add_argument('--work', default='/tmp/vidwork'); ap.add_argument('--stills-only', action='store_true')
ap.add_argument('--no-analogy', action='store_true', help='drop the "Picture it (extra)" panel and its narration (technical courses)')
ap.add_argument('--prewarm', action='store_true', help='second worker: voice the lines from the end into the shared cache, then stop')
ARG = ap.parse_args()

spec = importlib.util.spec_from_file_location('content', ARG.content); C = importlib.util.module_from_spec(spec); spec.loader.exec_module(C)
if getattr(C, 'EXTRA', None):                          # book details added after the coverage audit: the last part of the lesson
    C.A = list(C.A) + [('Extra details', [(b[0], b[1], b[2], []) for b in C.EXTRA])]; C.CARDS = list(C.CARDS) + list(getattr(C, 'EXTRA_CARDS', []) or [])
for k in ('A', 'C', 'CARDS', 'CLOZE', 'QUIZ'):
    if not hasattr(C, k): setattr(C, k, [])
for x in C.C:                                          # a worked example is part of what the material says
    if x.get('steps'): x['says'] = x['says'].rstrip(' .') + '. ' + ' '.join(f'Step {j}: {t.rstrip(" .")}.' for j, t in enumerate(x['steps'], 1))
M = C.META; EXTRA = getattr(C, 'VIDEO_EXTRA', {}) or {}; ICONS = getattr(C, 'ICONS', {}) or {}; SAY = getattr(C, 'SAY', {}) or {}
FIX = json.load(open(ARG.fix)) if ARG.fix else {}
import speech as _speech; _speech.SPELL_BITS = bool(getattr(C, 'SPELL_BINARY', False))
NO_ANALOGY = ARG.no_analogy or bool(getattr(C, 'NO_ANALOGY', False))
W = os.path.join(ARG.work, re.sub(r'\W+', '_', f"{M['course']}_{M['module']}")); os.makedirs(f'{W}/f', exist_ok=True)
NAVY, ORANGE, BEIGE, CREAM, GREEN, INK = '#1f3a68', '#d0661c', '#c9b98f', '#fbf7ec', '#4a7a3a', '#1a1a1a'
SPOKEN_COURSE = ARG.course_spoken or (' '.join(re.sub(r'([A-Za-z]{2,4})(?=\d)', lambda m: ' '.join(m.group(1)), M['course']).replace('', ' ').split()) if re.match(r'^[A-Za-z]{2,4}\d+$', M['course']) else M['course'])
ORD = ['one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve']
def n(i): return ORD[i] if i < len(ORD) else str(i + 1)

# ---------------------------------------------------------------- icons (Lucide, drawn inline as SVG)
ICON_RULES = [  # first match wins; words are matched in the bullet's label and text
    (r'addict|compuls|gaming|\bgames?\b', 'gamepad-2'),
    (r'\bchild|children|parent|minor|teen', 'baby'),
    (r'trust|fraud|theft|scam|fake|phish|predator|sting', 'shield-alert'),
    (r'law|legal|court|act\b|regulat|copyright|patent|trademark|license|licen[cs]e', 'scale'),
    (r'privacy|surveil|track|cookie|personal (data|information)', 'eye'),
    (r'secur|hack|attack|virus|worm|malware|password|encrypt', 'lock'),
    (r'data|database|record|dataset', 'database'),
    (r'network|internet|web|online|email|e-mail', 'globe'),
    (r'comput|software|program|code|algorithm|machine', 'cpu'),
    (r'artificial intelligence|\bai\b|learning|neural|robot', 'brain'),
    (r'money|cost|price|pay|econom|market|profit|tax', 'coins'),
    (r'history|year|century|era|origin|invent', 'history'),
    (r'right|duty|obligat|ethic|moral|virtue|good|wrong', 'heart-handshake'),
    (r'theory|kant|utilitar|contract|philosoph|argument|principle', 'book-open'),
    (r'people|society|social|public|citizen|community|user', 'users'),
    (r'work|job|employ|profession|career|company', 'briefcase'),
    (r'govern|state|policy|politic|vote|election', 'landmark'),
    (r'risk|danger|harm|fail|error|bug|warning|problem', 'triangle-alert'),
    (r'phone|mobile|device', 'smartphone'),
    (r'speech|censor|expression|message|communicat', 'message-circle'),
    (r'student|school|education|universit|teach', 'graduation-cap'),
    (r'identity|biometric|fingerprint', 'fingerprint'),
]
_icon_cache = {}
def icon_svg(name, color, size):
    p = os.path.join(ARG.icons, f'{name}.svg')
    if not os.path.exists(p): p = os.path.join(ARG.icons, 'circle-dot.svg')
    if not os.path.exists(p): return ''
    s = _icon_cache.get(p) or open(p).read(); _icon_cache[p] = s
    s = re.sub(r'<!--.*?-->', '', s, flags=re.S)
    s = re.sub(r'\swidth="\d+"', f' width="{size}"', s, count=1); s = re.sub(r'\sheight="\d+"', f' height="{size}"', s, count=1)
    return s.replace('stroke="currentColor"', f'stroke="{color}"').replace('stroke-width="2"', 'stroke-width="1.8"')
def pick_icon(*texts):
    for t in texts:
        if t in ICONS: return ICONS[t]
    blob = ' '.join(texts).lower()
    for pat, name in ICON_RULES:
        if re.search(pat, blob): return name
    return 'lightbulb'

# ---------------------------------------------------------------- text helpers
def md(s):
    s = html.escape(s, quote=False)
    s = re.sub(r'\*\*(.+?)\*\*', rf'<b style="color:{NAVY}">\1</b>', s)
    return re.sub(r'(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)', r'<i>\1</i>', s)
def plain(s): return re.sub(r'\*\*?', '', s)
def short_head(h): return re.sub(r'^[0-9.§ ]+', '', h)
def sentences(t):
    """Split a bullet into sentences (kept with their **bold**), never inside e.g. / i.e. / a number."""
    t = strip_cites(t)
    t = t.replace('e.g.', 'e~g~').replace('i.e.', 'i~e~').replace('vs.', 'vs~').replace(' v. ', ' v~ ').replace('A.M.', 'A~M~').replace('P.M.', 'P~M~')
    parts = re.split(r'(?<=[.!?])\s+(?=[A-Z"“(*])', t.strip())
    return [p.replace('e~g~', 'e.g.').replace('i~e~', 'i.e.').replace('vs~', 'vs.').replace(' v~ ', ' v. ').replace('A~M~', 'A.M.').replace('P~M~', 'P.M.') for p in parts if p.strip()]
def terms_of(t): return [x for x in re.findall(r'\*\*(.+?)\*\*', t)][:5]
def list_items(t):
    """'A, B, C and D' with 3-6 short items -> the items (used for an automatic diagram)."""
    t = strip_cites(plain(t))
    for m in re.finditer(r'(?:^|:\s*|\binclude[s]?\s+|\bare\s+|such as\s+)([^.;:()]*,[^.;:()]*\s(?:and|or)\s[^.;:()]+)', t):
        seg = m.group(1)
        parts = [x.strip() for x in seg.split(',') if x.strip()]
        if len(parts) >= 2 and re.match(r'(?:and|or)\s', parts[-1]):       # Oxford comma: ", and licensing and registration" is one item
            parts[-1] = re.sub(r'^(?:and|or)\s+', '', parts[-1])
        elif parts:                                                         # no Oxford comma: "B, C and D" splits on the last and/or
            last = re.split(r'\s+(?:and|or)\s+(?!.*\s(?:and|or)\s)', parts[-1])
            parts = parts[:-1] + last
        items = [x.strip(' ,') for x in parts if x.strip(' ,')]
        if len(items) >= 3:   # "Rights can be negative, positive ..." -> the first item keeps only as many words as the others
            k = max(len(x.split()) for x in items[1:])
            if len(items[0].split()) > k + 1: items[0] = ' '.join(items[0].split()[-k:])
        if 3 <= len(items) <= 6 and all(1 <= len(x.split()) <= 5 for x in items): return items
    return None
def strip_cites(t):
    """Citations are shown once in the corner (Source: ...), so they are taken out of the text on screen."""
    return re.sub(r'\s*\((?:[^()]*?(?:Sl\.|Ch\.|§|\bp\.\s?\d|Fig|slides only|book only|\bbook\b|\bslides\b)[^()]*?)\)', '', t)
SECS = [short_head(h) for h, _ in C.A]
PARTS = [f'{i+1}' for i in range(len(SECS))] + ['Ideas', 'Recall', 'Quiz']
def spoken(t):
    for k, v in sorted(SAY.items(), key=lambda kv: -len(kv[0])): t = t.replace(k, v)   # longest token first, so '1011' is not eaten by '1'
    return t

# ---------------------------------------------------------------- screens
def tile(name, size=150, bg=NAVY, fg=CREAM):
    return (f'<div style="width:{size}px;height:{size}px;border-radius:{size//4}px;background:{bg};display:flex;align-items:center;'
            f'justify-content:center;flex:none">{icon_svg(name, fg, int(size*0.55))}</div>')

def body_title():
    return (f'<div style="position:absolute;left:140px;top:280px;right:140px;display:flex;gap:60px;align-items:center">{tile("graduation-cap", 220)}'
            f'<div><div style="font-size:34px;color:{ORANGE};font-weight:bold;letter-spacing:3px">{html.escape(M["course"])} · MODULE {M["module"]}</div>'
            f'<div style="font-size:84px;color:{NAVY};font-weight:bold;line-height:1.1;margin-top:20px">{html.escape(M["title"])}</div>'
            f'<div style="font-size:34px;color:#555;margin-top:36px">Watch, pause when the timer shows, and answer out loud</div></div></div>')

def body_map(active=None, empty=False, fill=None, upto=None):
    k = len(SECS); cols = 2 if k <= 4 else 3; rows = math.ceil(k / cols)
    bw = 800 if cols == 2 else 540; bh = 210 if rows <= 2 else 200
    out = (f'<div style="position:absolute;left:0;right:0;top:110px;text-align:center;font-size:40px;font-weight:bold;color:{NAVY}">'
           f'Module {M["module"]} map</div>')
    for i, s in enumerate(SECS):
        if upto is not None and i >= upto: continue
        x = 140 + (i % cols) * (bw + 40); y = 200 + (i // cols) * (bh + 40)
        bd = ORANGE if i == active else BEIGE
        ic = pick_icon(C.A[i][0], s)
        sub = f'<div style="font-size:26px;color:#555;margin-top:8px">{html.escape(fill[i])}</div>' if fill and fill.get(i) else ''
        label = '<span style="color:#bbb">. . .</span>' if empty else html.escape(s)
        out += (f'<div style="position:absolute;left:{x}px;top:{y}px;width:{bw}px;min-height:{bh-50}px;background:#fff;border:5px solid {bd};'
                f'border-radius:22px;padding:22px 26px;display:flex;gap:24px;align-items:center">'
                f'{tile(ic, 96, ORANGE if i == active else NAVY)}<div><div style="font-size:{32 if cols == 2 else 28}px;font-weight:bold;color:{NAVY}">'
                f'{i+1}. {label}</div>{sub}</div></div>')
    return out

def body_bullet(label, sents, shown, sec, icon, terms):
    ps = ''
    for j, t in enumerate(sents):
        if j > shown: op, bd = 0, 'transparent'
        elif j == shown: op, bd = 1, ORANGE
        else: op, bd = .55, 'transparent'
        ps += (f'<div style="opacity:{op};border-inline-start:8px solid {bd};padding:6px 0 6px 26px;margin-top:18px;'
               f'font-size:{44 if len(sents) <= 2 else 40}px;line-height:1.4">{md(t)}</div>')
    chips = ''.join(f'<span style="display:inline-block;margin:0 14px 12px 0;padding:10px 24px;border-radius:999px;background:#fff;'
                    f'border:3px solid {NAVY};font-size:28px;font-weight:bold;color:{NAVY}">{html.escape(x)}</span>' for x in terms)
    return (f'<div style="position:absolute;left:140px;top:110px;right:140px;bottom:80px;display:flex;flex-direction:column;justify-content:center">'
            f'<div style="display:flex;gap:40px;align-items:center">{tile(icon, 140)}<div>'
            f'<div style="font-size:28px;color:{ORANGE};font-weight:bold;letter-spacing:2px">PART {sec+1} · {html.escape(SECS[sec].upper())}</div>'
            f'<div style="font-size:68px;color:{NAVY};font-weight:bold;margin-top:8px;line-height:1.1">{html.escape(strip_cites(label))}</div></div></div>'
            f'<div style="margin-top:26px">{ps}</div><div style="margin-top:30px">{chips}</div></div>')

def body_list(label, items, upto, icon):
    cols = 3 if len(items) in (3, 5, 6) else 2; w = (1640 - (cols - 1) * 30) // cols
    out = (f'<div style="position:absolute;left:140px;top:120px;display:flex;gap:30px;align-items:center">{tile(icon, 110)}'
           f'<div style="font-size:56px;color:{NAVY};font-weight:bold">{html.escape(strip_cites(label))}</div></div>')
    for i, it in enumerate(items):
        x = 140 + (i % cols) * (w + 30); y = 320 + (i // cols) * 230
        on = i < upto
        out += (f'<div style="position:absolute;left:{x}px;top:{y}px;width:{w}px;height:190px;border-radius:20px;opacity:{1 if on else .15};'
                f'background:{"#fff" if on else "transparent"};border:4px solid {ORANGE if i == upto - 1 else BEIGE};display:flex;align-items:center;gap:22px;padding:0 28px">'
                f'<div style="width:64px;height:64px;border-radius:50%;background:{NAVY};color:#fff;font-size:34px;font-weight:bold;'
                f'display:flex;align-items:center;justify-content:center;flex:none">{i+1}</div>'
                f'<div style="font-size:36px;font-weight:bold;color:{INK}">{html.escape(it)}</div></div>')
    return out

def body_q(kind, q, answer=None, timer=None, total=None, icon='circle-help'):
    q = strip_cites(q); answer = strip_cites(answer) if answer else answer
    a = (f'<div style="font-size:42px;line-height:1.4;margin-top:50px;background:#fff;border:4px solid {GREEN};border-radius:18px;padding:26px 36px;'
         f'display:flex;gap:24px;align-items:center">{icon_svg("circle-check", GREEN, 60)}<div>{md(answer)}</div></div>' if answer else
         f'<div style="font-size:38px;color:#999;margin-top:50px;border:3px dashed {BEIGE};border-radius:18px;padding:26px 36px">Say your answer out loud…</div>')
    t = ''
    if timer:
        frac = timer / (total or timer); r = 80; circ = 2 * math.pi * r
        t = (f'<svg style="position:absolute;right:120px;top:170px" width="200" height="200" viewBox="0 0 200 200">'
             f'<circle cx="100" cy="100" r="{r}" fill="none" stroke="#eadfc6" stroke-width="16"/>'
             f'<circle cx="100" cy="100" r="{r}" fill="none" stroke="{ORANGE}" stroke-width="16" stroke-linecap="round" '
             f'stroke-dasharray="{circ:.1f}" stroke-dashoffset="{circ * (1 - frac):.1f}" transform="rotate(-90 100 100)"/>'
             f'<text x="100" y="125" text-anchor="middle" font-size="72" font-weight="bold" fill="{ORANGE}" font-family="Liberation Sans">{timer}</text></svg>')
    return (f'<div style="position:absolute;left:140px;top:80px;bottom:60px;right:380px;display:flex;flex-direction:column;justify-content:center">'
            f'<div style="display:flex;gap:20px;align-items:center">{tile(icon, 80, ORANGE)}'
            f'<div style="font-size:30px;color:{ORANGE};font-weight:bold;letter-spacing:2px">{html.escape(kind.upper())}</div></div>'
            f'<div style="font-size:54px;color:{NAVY};font-weight:bold;line-height:1.25;margin-top:28px">{md(q)}</div>{a}</div>{t}')

def body_idea(i, title, panels, show):
    p = ''
    for k, (lab, txt, ic) in enumerate(panels):
        col = [NAVY, ORANGE, GREEN][k]
        p += (f'<div style="opacity:{1 if k <= show else 0.12};background:#fff;border-radius:16px;padding:20px 28px;margin-top:22px;display:flex;gap:24px;'
              f'border-inline-start:10px solid {col}">{tile(ic, 76, col)}<div><div style="font-size:24px;color:{col};font-weight:bold;letter-spacing:2px">{lab}</div>'
              f'<div style="font-size:31px;line-height:1.36;margin-top:6px">{md(txt)}</div></div></div>')
    return (f'<div style="position:absolute;left:140px;top:110px;right:140px">'
            f'<div style="font-size:28px;color:{ORANGE};font-weight:bold;letter-spacing:2px">HARDEST IDEA {i}</div>'
            f'<div style="font-size:54px;color:{NAVY};font-weight:bold;margin-top:8px;line-height:1.15">{html.escape(title)}</div>{p}</div>')

def body_end(lines):
    li = ''.join(f'<div style="display:flex;gap:26px;align-items:center;margin-top:30px">{tile(ic, 84)}<div style="font-size:42px">{md(l)}</div></div>'
                 for l, ic in lines)
    return f'<div style="position:absolute;left:160px;top:170px;right:160px"><div style="font-size:72px;color:{NAVY};font-weight:bold">What to do next</div>{li}</div>'

def diag_boxes(title, items, cols, note=''):
    w = (1640 - (cols - 1) * 30) // cols; out = f'<div style="position:absolute;left:140px;top:130px;font-size:56px;color:{NAVY};font-weight:bold">{html.escape(title)}</div>'
    for i, (a, b, hi) in enumerate(items):
        x = 140 + (i % cols) * (w + 30); y = 260 + (i // cols) * 200
        out += (f'<div style="position:absolute;left:{x}px;top:{y}px;width:{w-40}px;height:150px;background:{ORANGE if hi else "#fff"};'
                f'color:{"#fff" if hi else INK};border:4px solid {ORANGE if hi else BEIGE};border-radius:14px;padding:14px 20px">'
                f'<div style="font-size:32px;font-weight:bold;color:{"#fff" if hi else NAVY}">{html.escape(a)}</div><div style="font-size:26px;margin-top:8px">{html.escape(b)}</div></div>')
    return out + (f'<div style="position:absolute;left:140px;bottom:90px;font-size:34px;color:#444">{html.escape(note)}</div>' if note else '')

def diag_cycle(steps, groups, upto, centre=''):
    cx, cy, r, k = 960, 555, 400, len(steps); out = ''
    for i, s in enumerate(steps):
        a = -math.pi / 2 + 2 * math.pi * i / k; x = cx + r * 1.95 * math.cos(a) - 105; y = cy + r * math.sin(a) - 34
        col = next(c for e, _, c in groups if i < e)
        out += (f'<div style="position:absolute;left:{x:.0f}px;top:{y:.0f}px;width:210px;height:64px;background:{col};opacity:{1 if i < upto else 0.18};color:#fff;'
                f'border-radius:12px;font-size:21px;display:flex;align-items:center;justify-content:center;text-align:center"><b style="margin-right:6px">{i+1}</b>{html.escape(s)}</div>')
    return out + f'<div style="position:absolute;left:760px;top:470px;width:400px;text-align:center;font-size:32px;line-height:1.5">{centre}</div>'

# ---------------------------------------------------------------- beats (screen + what is said)
B = []
def beat(part, body, say=None, pause=0.8, src='', key=False):   # key=True: a key moment, the only frames that carry --signature
    B.append(dict(part=part, body=body, say=(spoken(say) if isinstance(say, str) else say) if say else None, pause=pause, src=src or '', key=key))
def countdown(part, mk, secs, src=''):
    for t in range(secs, 0, -1): beat(part, mk(t), None, 1.0, src)

beat(None, body_title(), f"{SPOKEN_COURSE}, Module {M['module']}. {M['title']}.", 1.0, key=True)
for i in range(1, len(SECS) + 1):   # the map builds part by part while its parts are named
    beat(None, body_map(upto=i), (f"This lesson has {n(len(SECS)-1) if len(SECS) > 1 else 'one'} parts. " if i == 1 else '') + f"Part {n(i-1)}, {SECS[i-1]}.", 0.5, key=True)

cards_by = {}
def sec_of_cite(cite):
    sl = re.search(r'Sl\.(\d+)', cite or ''); pg = re.search(r'p\.(\d+)', cite or ''); best = None
    for i, (h, bl) in enumerate(C.A):
        for b in bl:
            for pat, m in ((r'Sl\.(\d+)(?:-(\d+))?', sl), (r'p\.(\d+)(?:-(\d+))?', pg)):
                if m:
                    for a, z in re.findall(pat, b[2]):
                        if int(a) <= int(m.group(1)) <= int(z or a): best = i
    return 0 if best is None else best
for c in C.CARDS: cards_by.setdefault(sec_of_cite(c[2]), []).append(c)

for si, (head, bl) in enumerate(C.A):
    part = str(si + 1)
    beat(part, body_map(active=si), f'Part {n(si)}. {short_head(head)}.', 1.0, key=True)
    for b in bl:
        label, text, src = b[0], b[1], b[2]
        ic = pick_icon(label, text, head); sents = sentences(spoken(text)); terms = terms_of(text)
        for j, st in enumerate(sents):
            beat(part, body_bullet(label, sents, j, si, ic, terms), (f'{label}. ' if j == 0 else '') + plain(st), 0.35 if j < len(sents) - 1 else 0.8, src)
        items = list_items(text)
        if items and label not in EXTRA:
            for u in range(1, len(items) + 1):
                beat(part, body_list(label, items, u, ic), ('In short: ' if u == 1 else '') + items[u - 1] + '.', 0.25 if u < len(items) else 0.8, src)
        for kind, spec, say in EXTRA.get(label, []):
            body = diag_boxes(**spec) if kind == 'boxes' else diag_cycle(**spec) if kind == 'cycle' else spec
            beat(part, body, say, 1.0, src)
    cs = cards_by.get(si, [])
    if cs: beat(part, body_q('Recall check', 'Answer each question out loud before the timer ends', icon='timer'), "Quick recall check. Answer out loud before the timer runs out.", 0.5)
    for q, a, s in cs:
        beat(part, body_q('Recall check', q, icon='timer'), q, 0.3, s)
        countdown(part, lambda t, q=q: body_q('Recall check', q, timer=t, total=5, icon='timer'), 5, s)
        beat(part, body_q('Recall check', q, answer=a, icon='timer'), a, 1.0, s)

if C.C:
    beat('Ideas', body_q('Hardest ideas', (f'The {len(C.C)} hardest ideas' if len(C.C) > 1 else 'The hardest idea') + (', each said two ways' if NO_ANALOGY else ', each said three ways'), icon='mountain'),
         "Now the ideas people find hardest. Read each one on screen first, then I'll put it simply.", 1.0, key=True)
for i, x in enumerate(C.C, 1):
    panels = [('ON SCREEN', strip_cites(x['says']), 'book-open'), ('IN PLAIN WORDS', strip_cites(x['plain']), 'message-circle')]
    if not NO_ANALOGY: panels.append(('PICTURE IT (EXTRA)', strip_cites(x['extra']), 'lightbulb'))
    beat('Ideas', body_idea(i, x['title'], panels, 0), f"Idea {n(i-1)}. {x['title']}. Take a moment to read it.", 8.0, x['src'])
    beat('Ideas', body_idea(i, x['title'], panels, 1), f"Put simply, {plain(x['plain'])}", 0.8, x['src'])
    if not NO_ANALOGY: beat('Ideas', body_idea(i, x['title'], panels, 2), f"Picture it like this. {plain(x['extra'])}", 1.0, 'Extra, not in the sources')
    beat('Ideas', body_q('Self-check', x['q'], icon='circle-help'), f"Quick check. {plain(x['q'])}", 0.3, x['src'])
    countdown('Ideas', lambda t, q=x['q']: body_q('Self-check', q, timer=t, total=5), 5, x['src'])
    beat('Ideas', body_q('Self-check', x['q'], answer=x['a']), f"Here's the answer. {plain(x['a'])}", 1.2, x.get('asrc', x['src']))

if C.CLOZE: beat('Recall', body_q('Fill the blank', 'Say the missing words before they appear', icon='pencil'), 'Now finish each sentence. When you hear a short silence, say the missing word.', 0.8, key=True)
for t, s in C.CLOZE:
    blank = re.sub(r'\[(.+?)\]', lambda m: '_' * max(6, len(m.group(1))), t); full = re.sub(r'\[(.+?)\]', r'**\1**', t)
    pieces = re.split(r'\[.+?\]', t); frag = []
    for k, piece in enumerate(pieces):          # a short silence where each hidden word goes, never the word "blank"
        if piece.strip(' .,'): frag.append((piece, 0.0))
        if k < len(pieces) - 1: frag.append(('', 0.9))
    beat('Recall', body_q('Fill the blank', blank, icon='pencil'), frag, 0.2, s)
    countdown('Recall', lambda k, b=blank: body_q('Fill the blank', b, timer=k, total=4, icon='pencil'), 4, s)
    words = re.findall(r'\[(.+?)\]', t)
    beat('Recall', body_q('Fill the blank', full, icon='pencil'), [('The missing word.' if len(words) == 1 else 'The missing words.', 0.35)] + [(w, 0.6) for w in words], 1.0, s)

if C.QUIZ: beat('Quiz', body_q('Quick quiz', f'{len(C.QUIZ)} questions, 8 seconds each', icon='list-checks'), f'Last, a short quiz. Eight seconds for each question.', 0.8, key=True)
for i, (kind, q, a, s) in enumerate(C.QUIZ, 1):
    beat('Quiz', body_q(f'Question {i} · {kind}', q, icon='list-checks'), f'Question {n(i-1)}. {plain(q)}', 0.2, s)
    countdown('Quiz', lambda t, q=q, k=kind, i=i: body_q(f'Question {i} · {k}', q, timer=t, total=8, icon='list-checks'), 8, s)
    beat('Quiz', body_q(f'Question {i} · {kind}', q, answer=a, icon='list-checks'), f'Answer. {plain(a)}', 1.2, s)

fill = {}
for si, (h, bl) in enumerate(C.A):
    terms = []
    for b in bl:
        for t in re.findall(r'\*\*(.+?)\*\*', b[1]) or [b[0]]:
            if t not in terms: terms.append(t)
    fill[si] = ' · '.join(terms[:4])
beat('Quiz', body_map(empty=True), f'Last step. Rebuild the map from memory. Name the {n(len(SECS)-1)} parts and two key terms for each.', 0.3)
countdown('Quiz', lambda t: body_map(empty=True) + f'<div style="position:absolute;right:120px;bottom:70px;font-size:110px;font-weight:bold;color:{ORANGE}">{t}</div>', 8)
beat('Quiz', body_map(fill=fill), 'Here is the full map. ' + ' '.join(f'Part {n(i)}, {s}: {plain(fill[i]).replace(" · ", ", ")}.' for i, s in enumerate(SECS)), 1.5, key=True)
beat('Quiz', body_end([('Read the summary once more today', 'book-open'), ('Re-watch only the recall checks tomorrow, in 3 days and in a week', 'calendar-days'),
                       ('Go back to every question you missed', 'rotate-ccw')]),
     'What to do next. Read the summary once more today. Re-watch only the recall checks tomorrow, then in three days, then in a week. And go back to every question you missed.', 2.0, key='end')   # 'end': the closing screen, the only one with the credit line

# ---------------------------------------------------------------- never stop: failing lines are fixed and logged by speech.py
CSS = f"body{{margin:0;width:1920px;height:1080px;font-family:'Liberation Sans',Arial,sans-serif;background:{CREAM};color:{INK};position:relative;overflow:hidden}} *{{box-sizing:border-box}}"
CREDIT = 'Made with Lesson Video by Azzam Aloudah (azzamaloudah.com)'
def chrome(part, t0, total, src='', key=False):
    pills = ''.join(f'<span style="padding:6px 16px;border-radius:16px;background:{ORANGE if p == part else "#2f4f86"};margin-left:10px;font-size:22px">{p}</span>' for p in PARTS)
    cur = SECS[int(part) - 1] if part and part.isdigit() else {'Ideas': 'Hardest ideas', 'Recall': 'Fill the blank', 'Quiz': 'Quiz and map rebuild'}.get(part, 'Introduction')
    return (f'<div style="position:absolute;top:0;left:0;right:0;height:70px;background:{NAVY};color:#fff;display:flex;align-items:center;padding:0 50px;font-size:26px">'
            f'<b>{html.escape(M["course"])} · Module {M["module"]}</b><span style="margin-left:24px;opacity:.85">{html.escape(cur)}</span><span style="margin-left:auto">{pills}</span></div>'
            f'<div style="position:absolute;top:70px;left:0;height:10px;width:{100*t0/max(total,1):.2f}%;background:{ORANGE}"></div>'
            + (f'<div style="position:absolute;bottom:22px;left:50px;font-size:20px;color:#888">{html.escape(ARG.signature)}</div>' if ARG.signature and key else '')
            + (f'<div style="position:absolute;bottom:22px;left:0;right:0;text-align:center;font-size:20px;color:#888">{CREDIT}</div>' if key == 'end' and not ARG.no_credit else '')
            + (f'<div style="position:absolute;bottom:22px;right:50px;font-size:22px;color:#888">Source: {html.escape(src)}</div>' if src else ''))
def page(b, t0, total): return f'<html><head><meta charset="utf-8"><style>{CSS}</style></head><body>{chrome(b["part"], t0, total, b["src"], b.get("key"))}{b["body"]}</body></html>'

from playwright.sync_api import sync_playwright
if ARG.stills_only:   # one frame of each kind, to look at before the long render
    d = ARG.out.rsplit('.', 1)[0] + '_stills'; os.makedirs(d, exist_ok=True); seen = set()
    with sync_playwright() as p:
        br = p.chromium.launch(); pg = br.new_page(viewport={'width': 1920, 'height': 1080})
        for k, b in enumerate(B):
            kind = re.search(r'font-size:(\d+)px', b['body']).group(1) + (b['part'] or '-')[:1]
            key = (b['body'][:60], b['part'] in ('Ideas', 'Recall', 'Quiz'))
            if len(seen) > 14 or key in seen: continue
            seen.add(key); pg.set_content(page(b, 0, 1)); pg.screenshot(path=f'{d}/{k:04d}.png')
        br.close()
    print('stills in', d); sys.exit(0)

v = Voice(ARG.tts, ARG.voice, ARG.speed, fixes=FIX); auds = []
if ARG.prewarm:   # a second process on another core fills the cache from the end; the main run then finds them ready
    for b in reversed(B):
        if isinstance(b['say'], list): [v.say(t, fragment=True) for t, g in b['say'] if t]
        elif b['say']: v.say(b['say'])
    sys.exit(0)
print('beats', len(B), flush=True)
for k, b in enumerate(B):
    if isinstance(b['say'], list):   # pieces with silences (fill the blank, the missing words)
        a = np.concatenate([np.concatenate([v.say(t, fragment=True) if t else np.zeros(0, np.float32), v.pause(g)]) for t, g in b['say']])
    else:
        a = v.say(b['say']) if b['say'] else np.zeros(0, np.float32)
    seg = np.concatenate([a, v.pause(b['pause'])]); b['dur'] = len(seg) / SR; auds.append(seg)
    if k % 40 == 0: print('voiced', k, flush=True)
sf.write(f'{W}/audio.wav', np.concatenate(auds), SR)
total = sum(b['dur'] for b in B); print('minutes', round(total / 60, 1), flush=True)

lines = []; t0 = 0
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_page(viewport={'width': 1920, 'height': 1080})
    for k, b in enumerate(B):
        f = f'{W}/f/{k:04d}.png'
        pg.set_content(page(b, t0, total)); pg.screenshot(path=f); lines.append(f"file '{f}'\nduration {b['dur']:.4f}"); t0 += b['dur']
    br.close()
lines.append(f"file '{W}/f/{len(B)-1:04d}.png'")
open(f'{W}/list.txt', 'w').write('\n'.join(lines) + '\n')
tmp = ARG.out + '.part.mp4'
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', f'{W}/list.txt', '-i', f'{W}/audio.wav',
                '-af', 'loudnorm=I=-18:TP=-1.5', '-vsync', 'cfr', '-r', '30', '-c:v', 'libx264', '-preset', 'veryfast', '-tune', 'stillimage', '-crf', '20',
                '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '128k', '-ac', '1', '-shortest', '-movflags', '+faststart', tmp], check=True)
os.replace(tmp, ARG.out)
json.dump([dict(part=b['part'], say=b['say'], src=b['src'], dur=b['dur']) for b in B], open(f'{W}/beats.json', 'w'), indent=0)
rep = ARG.out.rsplit('.', 1)[0] + '_fixes.txt'
open(rep, 'w').write('\n'.join(v.report) + '\n' if v.report else 'Nothing needed fixing.\n')
print('DONE', ARG.out, round(total / 60, 1), 'min; automatic fixes:', len(v.report), '(listed in', rep + '; tell the user)', flush=True)
