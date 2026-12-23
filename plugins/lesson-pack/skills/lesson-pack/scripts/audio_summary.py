"""audio_summary.py: a lesson pack's content data -> one MP3 that sounds like a friend reading the PDF to you.

Usage:
  python3 audio_summary.py content.py OUT.mp3 [--course-spoken "C S one zero one"] [--voice am_michael]
         [--speed 0.95] [--fix fixes.json] [--tts /tmp/tts] [--script-only]

content.py defines (the same data the PDF is built from):
  META   = dict(course='CS101', module=6, title='...')
  A      = [(heading, [(label, text, src, covers), ...]), ...]          section A bullets
  KEYDEFS= [(term, one_line_definition), ...]                          the boxed key definitions (optional)
  B1, B2 = [(term, definition_in_material, plain_words, src), ...]      section B tables (B2 optional)
  C      = [dict(title, says, plain, extra, q, a, src), ...]           hardest ideas (steps=[...] optional: a worked example)
  CARDS  = [(question, answer, src), ...]                              flashcards
  CLOZE  = [(sentence with [hidden words], src), ...]
  QUIZ   = [(kind, question, answer, src), ...]
  EXTRA  = [(label, text, src), ...], EXTRA_CARDS = [(question, answer, src), ...]   optional: details added after a coverage audit
  NO_ANALOGY = True        optional: drop the analogy lines (same as --no-analogy)
  SPELL_BINARY = True      optional: say binary strings and 0x/0b numbers digit by digit
  SAY    = {original_words: spoken_words}  optional: replaces those words wherever they appear, for a line that still points at a source
           ("as the slides show"), or that reads badly aloud (a table, a long formula)

What is never spoken: sources and citations, the words slides / book / chapter / page, Slide notes, the header
except course, module and title, the signature. The PDF shows all of those.
--script-only writes the spoken script to OUT.txt, lists the words to check for pronunciation, and stops.
The build never stops on a problem: a line that fails a check is fixed automatically, and every fix is written to
OUT_fixes.txt, which is listed to the user at the end.
"""
import argparse, importlib.util, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from speech import Voice, to_speech, check, rescue, review_heteronyms, words_to_review

ap = argparse.ArgumentParser()
ap.add_argument('content'); ap.add_argument('out')
ap.add_argument('--course-spoken'); ap.add_argument('--voice', default='am_michael'); ap.add_argument('--speed', type=float, default=0.95)
ap.add_argument('--fix'); ap.add_argument('--tts', default='/tmp/tts'); ap.add_argument('--script-only', action='store_true')
ap.add_argument('--no-analogy', action='store_true', help='skip the "Picture it like this" analogy lines (for courses that are already technical)')
ap.add_argument('--prewarm', action='store_true', help='second worker: voice the lines from the end into the shared cache, then stop')
A_ = ap.parse_args()

spec = importlib.util.spec_from_file_location('content', A_.content); C = importlib.util.module_from_spec(spec); spec.loader.exec_module(C)
if getattr(C, 'EXTRA', None):                          # book details added after the coverage audit: the last part of the lesson
    C.A = list(C.A) + [('Extra details', list(C.EXTRA))]; C.CARDS = list(C.CARDS) + list(getattr(C, 'EXTRA_CARDS', []) or [])
g = lambda k: getattr(C, k, []) or []
M, SAY = C.META, getattr(C, 'SAY', {}) or {}
import speech as _speech; _speech.SPELL_BITS = bool(getattr(C, 'SPELL_BINARY', False))
NO_ANALOGY = A_.no_analogy or bool(getattr(C, 'NO_ANALOGY', False))
fixes = json.load(open(A_.fix)) if A_.fix else {}
course = A_.course_spoken or (' '.join(re.sub(r'([A-Za-z]{2,4})(?=\d)', lambda m: ' '.join(m.group(1)), M['course']).replace('', ' ').split()) if re.match(r'^[A-Za-z]{2,4}\d+$', M['course']) else M['course'])

ORD = ['one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve', 'thirteen', 'fourteen',
       'fifteen', 'sixteen', 'seventeen', 'eighteen', 'nineteen', 'twenty']
def n(i): return ORD[i] if i < len(ORD) else str(i + 1)
def s(t):                                              # the spoken version: SAY replaces any part of a line
    for k, v in sorted(SAY.items(), key=lambda kv: -len(kv[0])): t = t.replace(k, v)   # longest token first, so '1011' is not eaten by '1'
    return t

# The script is a list of (text, pause after in seconds). Pauses: within a point 0.35, between points 0.8,
# before a new part 1.4, answer waits 4 to 8 (the listener answers out loud).
S = []
def say(t, p=0.8): S.append((s(t), p))
def gap(p): S.append(('', p))

say(f"{course}, Module {M['module']}. {M['title']}.", 1.2)

# ---- A: the lesson, part by part
say("Let's start with the big picture of this lesson.", 1.0)
for i, (head, bullets) in enumerate(g('A')):
    say(f"Part {n(i)}: {re.sub(r'^[0-9.§ ]+', '', head)}.", 0.9)
    for label, text, *_ in bullets:
        say(f"{label}. {text}", 0.9)
    gap(0.5)
if g('KEYDEFS'):
    say("Now the key words, one line each.", 0.9)
    for term, d in g('KEYDEFS'): say(f"{term}: {d}", 0.7)
    gap(0.6)

# ---- B: definitions (both tables run as one list: where a term came from is in the PDF)
rows = list(g('B1')) + list(g('B2'))
if rows:
    say("Next, the definitions you need. I'll say each one, then put it simply.", 1.0)
    for term, mat, plain, *_ in rows:
        say(f"{term}. {mat}", 0.35)
        say(f"Put simply, {plain[0].lower() + plain[1:] if plain else plain}", 0.9)
    gap(0.6)

# ---- C: the hardest ideas, then a self-check with time to answer
if g('C'):
    say("Now the ideas people find hardest.", 1.0)
    for i, x in enumerate(g('C')):
        say(f"Idea {n(i)}: {x['title']}.", 0.6)
        say(x['says'], 0.6)
        for j, st in enumerate(x.get('steps') or []): say(f"Step {n(j)}. {st}", 0.5)
        say(f"Put simply, {x['plain'][0].lower() + x['plain'][1:]}", 0.6)
        if x.get('extra') and not NO_ANALOGY: say(f"Picture it like this. {x['extra']}", 0.8)
        say(f"Quick check. {x['q']}", 5.0)
        say(f"Here's the answer. {x['a']}", 1.2)

# ---- D: flashcards and fill the blank
if g('CARDS'):
    say("Let's test you with some flashcards. Try to answer out loud before I do.", 1.0)
    for i, (q, a, *_) in enumerate(g('CARDS')):
        say(f"Card {n(i)}. {q}", 4.0)
        say(a, 1.0)
if g('CLOZE'):
    say("Now finish each sentence. When you hear a short silence, say the missing word.", 1.0)
    for i, (t, *_) in enumerate(g('CLOZE')):
        say(f"Sentence {n(i)}.", 0.4)
        # the sentence is said in pieces with a short silence where each hidden word goes, so the listener hears the gap
        pieces = re.split(r'\[.+?\]', t)
        for k, piece in enumerate(pieces):
            if piece.strip(' .,'): S.append((('FRAG', piece), 0.0))
            if k < len(pieces) - 1: gap(0.9)
        gap(4.0)
        words = re.findall(r'\[(.+?)\]', t)
        say("The missing word." if len(words) == 1 else "The missing words.", 0.35)
        for k, w in enumerate(words): S.append((('FRAG', w), 0.6 if k < len(words) - 1 else 1.0))

# ---- E: quiz (answers come right after each question, so F is not read again)
if g('QUIZ'):
    say("Last, a short quiz. Take a moment to answer each one.", 1.0)
    for i, (kind, q, a, *_) in enumerate(g('QUIZ')):
        say(f"Question {n(i)}. {q}", 8.0)
        say(f"Answer. {a}", 1.2)

say("That's the whole lesson. Read the summary once more today, then try the flashcards again tomorrow.", 0.5)

# ---------------------------------------------------------------- check everything, fix what fails, never stop
v = Voice(A_.tts, A_.voice, A_.speed, fixes=fixes)
lines = []
for t, p in S:
    if not t: continue
    raw = t[1] if isinstance(t, tuple) else t
    c = to_speech(raw, fixes)
    if not c: continue
    if check(c) and not isinstance(t, tuple): c = rescue(c)
    lines.append(c)
txt = A_.out.rsplit('.', 1)[0] + '.txt'
open(txt, 'w').write('\n'.join(lines) + '\n')
print(f'script: {len(lines)} lines, {sum(len(x.split()) for x in lines)} words -> {txt}')
review = words_to_review(lines)
if A_.script_only:
    print('WORDS TO CHECK (pronunciation):')
    for w, why in review: print(f'  {w} ({why}): {v.phonemes(w)}')
    for w, t, ph in review_heteronyms(lines, v): print(f'check [{w}]: {t}\n   {ph}')
    sys.exit(0)

if A_.prewarm:   # a second process on another core fills the cache from the end; the main run then finds them ready
    for t, p in reversed(S):
        if isinstance(t, tuple): v.say(t[1], fragment=True)
        elif t: v.say(t)
    sys.exit(0)
parts = []
for k, (t, p) in enumerate(S):
    if isinstance(t, tuple): parts.append(v.say(t[1], fragment=True))
    elif t: parts.append(v.say(t))
    parts.append(v.pause(p))
    if k % 25 == 0: print('voiced', k, 'of', len(S), flush=True)
sec = v.write(parts, A_.out)
rep = A_.out.rsplit('.', 1)[0] + '_fixes.txt'
open(rep, 'w').write('\n'.join(v.report) + '\n' if v.report else 'Nothing needed fixing.\n')
print(f'DONE {A_.out}: {sec / 60:.1f} min; automatic fixes: {len(v.report)} (listed in {rep}; tell the user)')
