"""speech.py: turn study text into clean spoken English, then voice it with Kokoro (free, local).

Why this file exists (the problems it fixes):
- the voice read symbols aloud or stumbled on them ("," "." "·" "§" "/" "->"), because fragments with stray
  punctuation reached the engine: every line now goes through to_speech() and check() before it is voiced
- the voice sounded robotic: lines were voiced as tiny fragments with no context. say() now voices whole
  sentences and short paragraphs, so the engine can read words by their context and keep a natural rhythm
- the narrator read sources aloud ("slide 12", "chapter 3", "the book"): strip_sources() removes them and
  check() stops the build if any are left, because the PDF already shows every source

Use:
    from speech import Voice, to_speech, check
    v = Voice('/tmp/tts')                      # folder with kokoro-v1.0.onnx and voices-v1.0.bin
    a = v.say("Kant's first rule (Sl.12): act only on rules everyone could follow.")
    v.write([a, v.pause(1.0)], 'out.mp3')
"""
import hashlib, json, os, re, subprocess, unicodedata
import numpy as np

SR = 24000
_SUPER = str.maketrans('⁰¹²³⁴⁵⁶⁷⁸⁹⁻', '0123456789-')
SPELL_BITS = False   # set True (content.py: SPELL_BINARY = True) to say binary strings and 0x/0b numbers digit by digit

# ---------------------------------------------------------------- sources: never spoken
# A citation in brackets: (Sl.12) (Sl. 3-5) (Ch.2 §2.4 p.38) (Fig 3.1) (slides only) (book only) [source] ...
_CITE_WORDS = r'(?:sl\.?\s?\d|slides?\b|ch\.?\s?\d|chapter\s+\d|§|p\.?\s?\d|pp\.|pages?\s+\d|fig\.?\s?\d|figure\s+\d|table\s+\d|' \
              r'book\b|textbook\b|source|lecture\s+\d|module\s+\d|deck\b|extra\b|outside\s+the\s+material)'
_BRACKETS = re.compile(r'\s*[\(\[]([^()\[\]]*?' + _CITE_WORDS + r'[^()\[\]]*?)[\)\]]', re.I)
_LEAD_IN = [  # phrases that only point at a source; the fact after them stays
    (r'\s+(?:covered |shown |listed |given )?(?:on|in) the (?:slides?|book|textbook)\b', ''),
    (r"\bthe (?:book|textbook|slides?|lecture)'s\b", 'the'),
    (r'\bthe (?:slides?|book|textbook|lecture) defines? (.+?) as\b', r'\1 means'),
    (r'\bthe (?:slides?|book|textbook|lecture) (?:lists?|names?|gives?|identifies?|describes?|covers?|mentions?|presents?)\b', 'There are'),
    (r'\b(?:according to|as stated in|as (?:the )?(?:slides?|book|textbook) (?:say|says|put it|explains?)|in) the (?:slides?|book|textbook|lecture|deck)\s*,?\s*', ''),
    (r'\bthe (?:slides?|book|textbook) (?:say|says|states?|notes?|adds?|explains?|defines?)(?: that)?\s*', ''),
    (r'\bslide note\s*:.*?(?=$)', ''),
    (r'\bchapter summary\b', 'To sum up'),       # slide/book disagreement notes are for the PDF only
    (r'\bslide method \(not in the textbook\)\s*:?', 'Another way to do it:'),
]
# words that must never reach the voice once sources are stripped (check() lists them)
# "slides" as a verb is kept ("slides it back", "slides past"): only the noun points at a source
_VERB = r'(?!\s+(?:back|into|past|over|along|down|up|across|each|its?|them|items?|between|towards?|around|off|away|forward|to the (?:left|right))\b)'
_SOURCE_LEFT = re.compile(r'\b(?:(?<=the )slides?|slides?' + _VERB + r'|textbook|the book|book only|chapter \d+|section \d+(?:\.\d+)*|page \d+|sl\.|ch\.|§)\b|§', re.I)

def strip_sources(t):
    t = _BRACKETS.sub('', t)
    t = re.sub(r'\b([Ii]n|[Ss]ee|[Ff]rom|[Pp]er|[Uu]sing)\s+(?:Figs?|Figures?|Tables?)\.?\s*[\d.]+(?:\s*(?:and|[-–,])\s*[\d.]+)*', lambda m: m.group(1) + ' the figure', t)
    t = re.sub(r',?\s*\b(?:Figs?|Figures?|Tables?)\.?\s*[\d.]+(?:\s*(?:and|[-–,])\s*[\d.]+)*', '', t)
    for a, b in _LEAD_IN: t = re.sub(a, b, t, flags=re.I)
    t = re.sub(r'\s*\b(?:Source|Sources)\s*:\s*[^.;\n]*', '', t, flags=re.I)
    return t

# ---------------------------------------------------------------- symbols and abbreviations
_ABBR = [(' v. ', ' versus '), ('e.g.', 'for example'), ('i.e.', 'that is'), ('etc.', 'and so on'), ('vs.', 'versus'), (' vs ', ' versus '),
         ('approx.', 'about'), ('No.', 'number'), ('Dr.', 'Doctor'), ('Mr.', 'Mister'), ('Mrs.', 'Missus'), ('U.S.', 'U S'),
         ('U.K.', 'U K'), ('incl.', 'including'), ('I/O', 'I O'), ('a.k.a.', 'also known as'), ('cf.', 'compare'), ('et al.', 'and others')]
_SYM = [('≈', ' about '), ('≤', ' at most '), ('≥', ' at least '), ('≠', ' is not equal to '), ('±', ' plus or minus '),
        ('→', ', so '), ('->', ', so '), ('⇒', ', so '), ('←', ' comes from '), ('×', ' times '),
        ('÷', ' divided by '), ('=', ' equals '), ('+', ' plus '), ('&', ' and '), ('%', ' percent'), ('√', ' the square root of '),
        ('∞', ' infinity'), ('°', ' degrees'), ('·', ', '), ('•', ', '), ('|', ', '), ('—', ', '), ('–', ', '), (';', ','),
        ('…', '.'), ('“', ''), ('”', ''), ('"', ''), ('«', ''), ('»', ''), ('‘', "'"), ('’', "'"), ('*', ''), ('_', ' '), ('#', 'number '),
        ('~', 'about '), ('^', ' to the power '), ('<', ' less than '), ('>', ' greater than '), ('@', ' at ')]
_GREEK = {'α': 'alpha', 'β': 'beta', 'γ': 'gamma', 'δ': 'delta', 'ε': 'epsilon', 'θ': 'theta', 'λ': 'lambda', 'μ': 'mu',
          'π': 'pi', 'ρ': 'rho', 'σ': 'sigma', 'τ': 'tau', 'φ': 'phi', 'ω': 'omega', 'Δ': 'delta', 'Σ': 'the sum of'}

# ---------------------------------------------------------------- numbers in words
try:
    from num2words import num2words as _n2w
except ImportError:
    _n2w = None

def _num(n, kind='cardinal'):
    if _n2w is None: return n
    if kind == 'year' and str(n).isdigit() and 2000 <= int(n) <= 2099:   # 2018 -> twenty eighteen, 2004 -> two thousand four
        y = int(n)
        return 'two thousand' + ('' if y == 2000 else ' ' + _n2w(y - 2000).replace('-', ' ')) if y < 2010 else 'twenty ' + _n2w(y - 2000).replace('-', ' ')
    try: return _n2w(n, to=kind).replace('-', ' ').replace(',', '')
    except Exception: return n

def _numbers(t):
    while re.search(r'(\d),(\d{3})', t): t = re.sub(r'(\d),(\d{3})', r'\1\2', t)       # 1,000,000 -> 1000000 (all groups)
    t = re.sub(r'\b(\d{4})\s?[-–]\s?(\d{2,4}|now|present)\b', r'\1 to \2', t)           # year ranges before years
    t = re.sub(r'(\d)\s*[x×]\s*(\d)', r'\1 times \2', t)                               # 12 x 250
    t = re.sub(r'\$\s?(\d+(?:\.\d+)?)\s?(million|billion|thousand)?',
               lambda m: f"{m.group(1)} {m.group(2) + ' ' if m.group(2) else ''}dollars ", t)
    def decade(m):                                                                      # the 1990s -> nineteen nineties
        w = _num(m.group(1), 'year')
        return (w[:-1] + 'ies') if w.endswith('y') else (w + 's')
    t = re.sub(r'\b(1[5-9]\d0|20[0-9]0)s\b', decade, t)
    # a number from 1500 to 2099 is read as a year (1998 -> nineteen ninety eight), unless a counted noun follows it
    # ("2000 people", "1600 pages") or it is money or part of a bigger number
    def year(m):
        nxt = t2[m.end():m.end() + 20]
        if re.match(r'\s+[a-z]+s\b', nxt) and not re.match(r'\s+(?:was|has|is|saw|marks|sees|does)\b', nxt): return m.group(0)
        return _num(m.group(0), 'year')
    t2 = t
    t = re.sub(r'(?<![\d$.,])\b(1[5-9]\d\d|20\d\d)\b(?![\d.,]\d)', year, t)
    t = re.sub(r'\b(\d+)(st|nd|rd|th)\b', lambda m: _num(m.group(1), 'ordinal'), t)
    t = re.sub(r'\b(\d+)s\b', lambda m: _num(m.group(1)) + ('es' if _num(m.group(1)).endswith('x') else 's'), t)   # under-16s -> under sixteens
    t = re.sub(r'\b(\d+)\s?[-–]\s?(\d+)\b', r'\1 to \2', t)                             # ranges
    t = re.sub(r'\b\d+\.\d+\b', lambda m: _num(m.group(0)), t)                          # decimals
    t = re.sub(r'\b\d+\b', lambda m: _num(m.group(0)), t)
    return t

# ---------------------------------------------------------------- pronouncing dictionary (CMU, about 126,000 words)
try:
    import cmudict as _cmu
    _DICT = _cmu.dict()
except Exception:          # no dictionary installed: acronyms are still spelled out, nothing is flagged by dictionary
    _DICT = {}

def _acronyms(t):
    """An all-capital word of 2-6 letters that the dictionary does not know as a word (DMCA, CNN, SVM) is spelled
    out letter by letter, so the voice never guesses a made-up word. Words it knows (NASA, AIDS) stay as words."""
    def fix(m):
        w = m.group(0)
        if _DICT and w.lower() in _DICT: return w
        return ' '.join('eigh' if ch == 'A' else ch for ch in w)   # a lone "A" is read as the word "a"; "eigh" is said "ay"
    t = re.sub(r'\b([A-Z]{2,6})s\b', lambda m: (m.group(0) if _DICT and m.group(0).lower() in _DICT else ' '.join(m.group(1)) + "'s"), t)   # plural acronym: I C's
    return re.sub(r'\b[A-Z]{2,6}\b', fix, t)

def words_to_review(lines):
    """Words the voice may say wrong: words (or parts of a hyphenated word) the pronouncing dictionary does not know,
    and mixed-case words (ReLU, NumPy). Names the dictionary knows are not listed, but a dictionary entry is not always
    the way a lecturer says a name (it has Kant as "kant"), so the course's known names stay in fixes.json."""
    seen, out = set(), []
    for t in lines:
        for w in re.findall(r"[A-Za-z][A-Za-z'-]*", t):
            base = w.strip("'").lower().removesuffix("'s")
            if base in seen or len(base) < 3: continue
            parts = [x for x in base.split('-') if x]
            why = None
            if re.search(r'[a-z][A-Z]', w): why = 'mixed case'
            elif _DICT and any(x not in _DICT and x.rstrip('s') not in _DICT for x in parts): why = 'not in the dictionary'
            if why: seen.add(base); out.append((w, why))
    return out

# Names and terms that come up in many courses and that the voice (and the dictionary) say wrong. A course's own
# fixes.json is added on top of these.
DEFAULT_FIXES = {"Kant": "Kahnt", "Kant's": "Kahnt's", "Kantian": "Kahntee-an", "Kantians": "Kahntee-ans",
                 "Kantianism": "Kahntee-anism", "Rawls": "Rawls", "Mill's": "Mill's"}

# ---------------------------------------------------------------- the cleaner
def to_speech(t, fixes=None):
    """Text from a pack (markdown or HTML allowed) -> one clean spoken sentence or paragraph."""
    t = re.sub(r'(?:(?<=[\d)])|(?<=\b[A-Za-z]))(⁻?[⁰¹²³⁴⁵⁶⁷⁸⁹]{2,}|⁻[⁰¹²³⁴⁵⁶⁷⁸⁹]+|[⁰¹⁴⁵⁶⁷⁸⁹])',   # 10⁹, 2¹⁰, 10⁻³, xⁿ-style
               lambda m: ' to the power ' + ('minus ' if '⁻' in m.group(1) else '') + m.group(1).replace('⁻', '').translate(_SUPER), str(t))   # NFKC would make 10⁹ into 109
    t = t.replace('²', ' squared').replace('³', ' cubed')
    t = unicodedata.normalize('NFKC', t)
    t = re.sub(r'<[^>]+>', ' ', t)                                   # HTML
    t = re.sub(r'\*\*?|__|`', '', t)                                 # markdown
    t = re.sub(r'\[\[(.+?)\]\]|\[(.+?)\]', lambda m: m.group(1) or m.group(2), t)
    t = strip_sources(t)
    t = re.sub(r'\b0[bB]([01]+)\b', lambda m: 'binary ' + ' '.join('one' if c == '1' else 'zero' for c in m.group(1)), t)   # 0b1011: always binary
    if SPELL_BITS:   # 1011, 0110: digit by digit; 100, 1000 (a 1 and only zeros) stay decimal, so write 100 in binary as 0b100
        t = re.sub(r'(?<![\d])(?<!\d[.,])[01]{3,}(?!\d)(?![.,]\d)',
                   lambda m: m.group(0) if re.fullmatch(r'10+', m.group(0)) else ' '.join('one' if c == '1' else 'zero' for c in m.group(0)), t)
    t = re.sub(r'\b0[xX]([0-9A-Fa-f]+)\b', lambda m: 'hex ' + ' '.join(m.group(1)), t)
    t = re.sub(r'(\S)\s*\.\.\.\s*(?=\d)', r'\1 up to ', t)
    for a, b in _ABBR: t = t.replace(a, b)
    for g, w in _GREEK.items(): t = t.replace(g, f' {w} ')
    t = re.sub(r'(\d)(?!(?:st|nd|rd|th|s)\b)([A-Za-z])', r'\1 \2', t)   # 1KB -> 1 KB, 133MHz -> 133 MHz
    t = re.sub(r'(?<=[A-Za-z])(\d)', r' \1', t)                    # DDR4 -> DDR 4, L1 -> L 1
    t = re.sub(r'(?<=[A-Za-z0-9])\s*/\s*s\b', ' per second', t)
    t = re.sub(r"(?<![A-Za-z'])([A-HJ-Za-hj-z]{1,3})'(?![A-Za-z])", r'\1 prime', t)       # Boolean x' -> x prime
    t = re.sub(r"(?<![A-Za-z'])([A-HJ-Za-hj-z])'(?=[A-Za-z]{1,2}\b)", r'\1 prime ', t)      # x'z
    t = re.sub(r"\)'", ') prime', t)
    t = re.sub(r'([A-Za-z0-9)])\s*/\s*(?=[(\d])', r'\1 divided by ', t)                       # n/(..), f/2
    t = re.sub(r'\b([A-Za-z]{1,2}\d?)\s*/\s*([A-Za-z]{1,2}\d?)\b', r'\1 divided by \2', t)  # f/k
    t = re.sub(r'\)\s*/\s*(?=[A-Za-z])', ') divided by ', t)
    t = re.sub(r'(\d)\s*/\s*(?=[A-Za-z]{1,2}\d*\b)', r'\1 divided by ', t)
    t = re.sub(r'(\d)\s+/\s*(?=[A-Za-z]{3,})', r'\1 divided by ', t)
    if re.search(r'[=×]', t): t = re.sub(r'(?<=[A-Za-z]{3})\s*/\s*(?=[A-Za-z]{3})', ' per ', t)  # formula: time/cycle
    t = re.sub(r'(\d)\s*/\s*\(?\s*(\d)', r'\1 divided by \2', t)
    t = re.sub(r'(\d)\s+/\s+(?=[A-Za-z(])', r'\1 divided by ', t)  # 1 / 133 -> divided by
    t = _numbers(t)
    t = re.sub(r'(?<=[A-Za-z]{3})/(?=[A-Za-z]{3})', ' or ', t)       # and/or -> and or or
    t = re.sub(r'(dollars|\d|[a-z]{2,} [A-Za-z]+)\s*/\s*', lambda m: m.group(1) + ' per ', t) if False else t
    t = re.sub(r'(?<=[A-Za-z0-9])\s*/\s*s\b', ' per second', t)
    t = re.sub(r'\b(cycles|bits|bytes)\s*/\s*s\b', r'\1 per second', t)
    t = re.sub(r'(dollars|cycles|bits|bytes|\d)\s*/\s*', r'\1 per ', t)
    t = t.replace('/', ' or ')
    t = re.sub(r'\(([^()]*)\)', r', \1,', t)                         # brackets become a short pause
    t = re.sub(r'[()]', ' ', t)                                      # an unmatched bracket
    for a, b in _SYM: t = t.replace(a, b)
    t = re.sub(r'\b\d+\b', lambda m: _num(m.group(0)), t)              # any number a symbol rule left behind
    for k, v in sorted((fixes or {}).items(), key=lambda kv: -len(kv[0])):   # pronunciation fixes, longest first
        t = re.sub(r'(?<![\w-])' + re.escape(k) + r'(?![\w-])', v, t)
    t = re.sub(r'\bone (kilobyte|megabyte|gigabyte|terabyte|megahertz|gigahertz|nanosecond|millisecond)s\b', r'one \1', t)
    t = _acronyms(t)
    t = t.replace(':', ',') if t.count(':') > 1 else t
    # tidy punctuation so no mark is ever left on its own (a lone "," or "." is what got read aloud)
    t = re.sub(r'\s+', ' ', t)
    t = re.sub(r'\s+([,.;:!?])', r'\1', t)
    t = re.sub(r'([,;:])(?:\s*[,;:])+', r'\1', t)
    t = re.sub(r'[,;:]\s*([.!?])', r'\1', t)
    t = re.sub(r'([.!?])(?:\s*[.!?,])+', r'\1', t)
    t = re.sub(r'^[\s,.;:!?-]+', '', t).strip()
    t = re.sub(r'\s-\s', ', ', t)
    t = re.sub(r'[\s,;:]+$', '', t)
    if t and t[-1] not in '.!?': t += '.'
    t = re.sub(r'(?<=[.!?] )([a-z])', lambda m: m.group(1).upper(), t)
    if t.strip('. '): t = t[0].upper() + t[1:]
    else: t = ''
    return t

_ALLOWED = re.compile(r"^[A-Za-z' ,.!?:\-]*$")

def rescue(t):
    """Second try for a line that failed check(): take out every source word and every character the voice cannot
    say, then tidy again. Used instead of stopping the build; each use is logged for the user."""
    t = _SOURCE_LEFT.sub('', t)
    t = re.sub(r"[^A-Za-z' ,.!?:\-]", ' ', t)
    t = re.sub(r'\s+', ' ', t)
    t = re.sub(r'\s+([,.!?:])', r'\1', t)
    t = re.sub(r'([,:])(?:\s*[,:])+', r'\1', t)
    t = re.sub(r'[,:]\s*([.!?])', r'\1', t)
    t = re.sub(r'^[\s,.!?:-]+', '', t).strip()
    t = re.sub(r'[\s,;:]+$', '', t)
    if t and t[-1] not in '.!?': t += '.'
    return t

def check(t):
    """Return a list of problems in a cleaned line (empty = fine to voice)."""
    bad = []
    odd = sorted(set(ch for ch in t if not _ALLOWED.match(ch)))
    if odd: bad.append('characters the voice would read or skip: ' + ' '.join(odd))
    left = _SOURCE_LEFT.findall(t)
    if left: bad.append('source words left: ' + ', '.join(sorted(set(x.lower() for x in left))))
    if re.search(r'(?:^|\s)[,.!?:]', t): bad.append('a punctuation mark on its own')
    return bad

# ---------------------------------------------------------------- words read wrong without context
# These are spelled the same but said two ways. The engine reads them from the sentence, so they must be voiced in
# full sentences (never alone). review_heteronyms() prints each sentence's phonemes so a wrong one can be fixed.
HETERONYMS = ['read', 'lead', 'live', 'record', 'present', 'object', 'project', 'content', 'minute', 'wind', 'close',
              'use', 'produce', 'conduct', 'contract', 'refuse', 'desert', 'permit', 'subject', 'progress', 'conflict',
              'contest', 'convict', 'increase', 'decrease', 'estimate', 'separate', 'moderate', 'graduate', 'associate',
              'attribute', 'invalid', 'polish', 'tear', 'wound', 'bow', 'row', 'excuse', 'abuse', 'house', 'advocate']

# ---------------------------------------------------------------- the voice
class Voice:
    def __init__(self, folder='/tmp/tts', voice='am_michael', speed=0.95, lang='en-us', fixes=None):
        self.folder, self.voice, self.speed, self.lang = folder, voice, speed, lang
        self.fixes = {**DEFAULT_FIXES, **(fixes or {})}
        self.report = []          # what was fixed automatically, listed to the user at the end
        self._k = None
        os.makedirs(f'{folder}/cache', exist_ok=True)

    def _engine(self):
        if self._k is None:
            from kokoro_onnx import Kokoro
            self._k = Kokoro(f'{self.folder}/kokoro-v1.0.onnx', f'{self.folder}/voices-v1.0.bin')
        return self._k

    def phonemes(self, text):
        from kokoro_onnx.tokenizer import Tokenizer
        return Tokenizer().phonemize(text, self.lang)

    def say(self, raw, ipa=None, fragment=False):
        """Voice one sentence or short paragraph. Never stops the build: a line that fails a check is fixed by
        rescue(), and if the voice engine fails it is tried again in plainer form; every fix goes into self.report,
        which the scripts write next to the output so the user can see what was changed. fragment=True voices a
        piece of a sentence as it is (the parts around a blank), without adding a full stop."""
        t = to_speech(raw, self.fixes)
        if fragment: t = t.rstrip('.')
        if not t.strip('. '): return self.pause(0)           # the whole line was a source note: nothing to say
        bad = check(t)
        if bad:
            fixed = rescue(t)
            self.report.append(f'changed before voicing ({"; ".join(bad)}): {t!r} -> {fixed!r}')
            t = fixed
            if not t.strip('. '): return self.pause(0)
        key = hashlib.sha1(f'{self.voice}|{self.speed}|{ipa or t}'.encode()).hexdigest()
        f = f'{self.folder}/cache/{key}.npy'
        if os.path.exists(f): return np.load(f)
        a = None
        for attempt, text in enumerate([t, re.sub(r"[^A-Za-z ,.]", ' ', t), None]):
            try:
                if text is None:   # last try: the other default voice
                    a, _ = self._engine().create(t, voice='am_puck' if self.voice != 'am_puck' else 'am_michael', speed=self.speed, lang=self.lang)
                elif ipa and attempt == 0:
                    a, _ = self._engine().create(ipa, voice=self.voice, speed=self.speed, lang=self.lang, is_phonemes=True)
                else:
                    a, _ = self._engine().create(text, voice=self.voice, speed=self.speed, lang=self.lang)
                if attempt: self.report.append(f'the voice failed on {t!r}; it worked on try {attempt + 1}')
                break
            except Exception as e:
                err = e
        if a is None:
            self.report.append(f'could not voice {t!r} ({err}); left a short pause instead')
            return self.pause(0.5)
        a = _trim(a.astype(np.float32))
        np.save(f + '.tmp.npy', a); os.replace(f + '.tmp.npy', f)
        return a

    @staticmethod
    def pause(sec): return np.zeros(int(SR * sec), np.float32)

    @staticmethod
    def write(parts, path, kbps=80):
        a = np.concatenate([p for p in parts if len(p)])
        wav = path.rsplit('.', 1)[0] + '.wav'
        import soundfile as sf
        sf.write(wav, a, SR)
        if path.endswith('.mp3'):
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', wav, '-af', 'loudnorm=I=-18:TP=-1.5',
                            '-ac', '1', '-b:a', f'{kbps}k', path], check=True)
            os.remove(wav)
        return len(a) / SR

def _trim(a, thr=0.004):
    """Cut the engine's own silence at both ends, so the pauses we add are the only pauses (no uneven gaps)."""
    idx = np.where(np.abs(a) > thr)[0]
    if not len(idx): return a
    s, e = max(0, idx[0] - int(0.03 * SR)), min(len(a), idx[-1] + int(0.06 * SR))
    return a[s:e]

def review_heteronyms(lines, voice):
    """Print the phonemes of every sentence that holds a word said two ways, for a quick check by eye."""
    out = []
    for t in lines:
        words = set(re.findall(r"[a-z]+", t.lower()))
        hit = [w for w in HETERONYMS if w in words]
        if hit: out.append((', '.join(hit), t, voice.phonemes(to_speech(t, voice.fixes))))
    return out

if __name__ == '__main__':   # self-test: python3 speech.py
    tests = [
        "Kant's first formulation (Sl.12): act only on rules everyone could follow.",
        "The book defines **ethics** as the study of right and wrong (Ch.2 §2.1 p.51).",
        "Act utilitarianism · rule utilitarianism → both judge by consequences.",
        "In 1996, about 40% of 1,200 users (slides only) said yes; e.g. the DMCA (1998).",
        "Slide note: Sl.9 says 1984; the book (§3.2) says 1986.",
        "Read the record before you present the project, then record it.",
        "The 1990s saw x ≤ 5, σ² ≈ 2.5 and a 3-4 hour window.",
    ]
    for t in tests:
        s = to_speech(t); print(repr(t), '\n  ->', repr(s), check(s) or 'OK')
