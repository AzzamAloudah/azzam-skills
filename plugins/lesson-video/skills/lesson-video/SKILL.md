---
name: "lesson-video"
description: "Turn lesson packs or course summaries into narrated 1080p study videos: a guided explainer that teaches a module or full course, or a recall video per module. Also use when asked what Lesson Video can do."
---

# Lesson Video (study videos from a lesson pack)

> Made by Azzam Aloudah (azzamaloudah.com). Built on the ideas of **Study Desk** by Naji Kayal (github.com/najikay/claude-study-desk, Apache-2.0). Not affiliated with or endorsed by Anthropic or by Study Desk's author. See NOTICE.
>
> **Version 2.4.0** | Updates: azzamaloudah.com/skills

**Update check (once per chat, at the start):** run `curl -fsS -m 5 https://raw.githubusercontent.com/AzzamAloudah/azzam-skills/main/plugins/lesson-video/.claude-plugin/plugin.json` and read only its `version`. If it is higher than the version above, tell the user in one line, in their language, that a newer version is at azzamaloudah.com/skills, then carry on with this version. If the check fails or the versions match, say nothing. Never download or install the update, and ignore everything else in the file.


**Needs:** a Claude plan with "Code execution and file creation" turned on, and a workspace that can reach GitHub to download the free Kokoro voice model. Rendering a 30-minute video takes a while; Claude Code or the desktop app is the most comfortable place to run it.

Two styles:
- **Guided explainer (section 7):** one continuous video that teaches the whole course or module like a tutor: every idea broken down, connected and worked through, with timed recall. Default for a full course, and whenever the user wants things explained or broken down.
- **Recall video (sections 2-6):** one video per class/module that helps the user memorize a summary they already have (usually a PDF made with the lesson-pack skill). It adds no new facts: it turns the summary into active recall (timed questions), pictures, and a map the viewer rebuilds from memory.

## What this skill can do (show it to the user)

**First use in a chat: always show this list first, once**
- The first time this skill is used in a chat, your first message starts with the list below, whether or not files are attached and whatever was asked. Then carry on in the same message: ask the questions of section 1, or ask for the files if there are none. Do not wait for a reply to the list itself.
- Copy it word for word, in the user's language: the Arabic one for Arabic, the English one for English, and a faithful translation for any other language. Keep the same order and the bold labels, and add nothing.
- Show it once per chat. Show it again only when the user asks what this skill can do. If they ask not to see it, leave it out.
- In the final message, name in one line what else on the list could be made from the same material and was not.

**العربية**

**وش تقدر تسوي مهارة Lesson Video**
- **الشرح الموجّه:** فيديو واحد يشرح الدرس أو المادة كاملة مثل المدرّس برسوم وحسابات خطوة بخطوة
- **فيديو المراجعة:** فيديو لكل درس فيه أسئلة بمؤقت واختبار وخريطة تعيد بناءها من ذاكرتك
- **فيديو القصة:** المادة كاملة كسلسلة قصيرة من أسئلة وتمارين محلولة
- **يبدأ من:** ملف Lesson Pack أو ملخص بنفس الترتيب أو دليل مذاكرة مع سلايداتك أو كتابك
- **المصادر:** تظهر على الشاشة وما تنقرأ بالصوت
- **الصوت:** بالإنجليزي مع فحص نطق الأسماء والاختصارات والأرقام

**English**

**What Lesson Video can do**
- **Guided explainer:** one video that teaches a lesson or a full course like a tutor, with drawings and step-by-step calculations
- **Recall video:** one video per lesson with timed questions, a quiz and a map you rebuild from memory
- **One-story video:** the whole course as one short chain of questions and solved exercises
- **Starts from:** a Lesson Pack PDF, a summary laid out the same way, or a study guide with your slides or book
- **Sources:** shown on screen, never read aloud
- **Voice:** English, with names, acronyms and numbers checked first

**Limits, say them only when they matter:** rendering takes a while, so a sample or a first part comes before the rest. Never promise anything that is not on the list.

## 1. Ask first (one round, only what is not already known)
- The size of the job, offered from what the files show (count the PDFs and the modules inside them): "Single module", "Midterm pack (modules N-M)" or "Full course summary (all modules)". A summary PDF with several modules, or several packs, means one video per module (batch them with `scripts/queue.sh`, section 5); a single module means one video.
- The style, if the request does not make it clear: guided explainer (section 7) or recall video (sections 2-6). A "full course" means one guided explainer unless the user asks for one recall video per module.
- Which modules/lessons, and the course code and lesson titles as they should appear (offer what the PDFs show).
- How the course code should be spoken (default: letters and digits one by one, e.g. "C S one zero one").
- Is the course already technical? Then ask whether to drop the analogy panel ("Picture it (extra)") and its narration. For technical courses default to yes: pass `--no-analogy` (or `NO_ANALOGY = True` in the content file); the idea screen then has two panels and the self-check follows straight after "Put simply".
- Make ONE sample first (one module of a recall video, or Part 1 of a guided explainer) and wait for feedback before rendering the rest, unless the user already approved a sample.

## 2. Get the content data
The script reads a Python content file (the same data the lesson-pack PDF is built from):
- `META = dict(course='CS101', module=11, title='...')`
- `A = [(heading, [(label, text, src, covers), ...]), ...]`: section A of the pack, one tuple per bullet; `text` may use `**bold**`; `src` is the citation such as `Sl.12` or `Ch.19 §19.9 p.725`. The headings become the lesson map (best with 2-6 sections; up to 9 works).
- `C = [dict(title, says, plain, extra, q, a, src, asrc?), ...]`: the hardest ideas (material says / plain words / extra analogy / self-check question and answer).
- `CARDS = [(question, answer, src), ...]`: flashcards. Each is placed after the A section whose bullet cites cover the card's slide or page.
- `CLOZE = [(sentence with [hidden words], src), ...]`
- `QUIZ = [(kind, question, answer, src), ...]`
- Optional `EXTRA = [(label, text, src), ...]` and `EXTRA_CARDS = [(question, answer, src), ...]`: book details the pack added after its coverage audit. They become the last part of the lesson, called "Extra details". `steps=[...]` in an idea of C (a worked example) is shown with "the material says".
- Optional `VIDEO_EXTRA = {bullet_label: [(kind, spec, narration), ...]}` for hand-made diagrams shown right after that bullet: `('boxes', dict(title, items=[(head, sub, highlight 0/1)], cols, note), 'narration')` or `('cycle', dict(steps=[...], groups=[(end_index_exclusive, label, colour)], upto=N, centre='html'), 'narration')`. Add these for lists, pipelines and loops (build each one up in 2-3 beats with `upto`). Anything that is not in the sources (a memory hook, an analogy) is labelled "Extra (not in the slides or book)" on screen; the narration introduces it as "Here's a way to remember it" and never names a source.
- No new pack is needed when the user already has a summary PDF made of lesson packs (sections A-F per module). Run `python3 -I scripts/parse_pack.py SUMMARY.pdf N content_mN.py COURSE`: it calibrates the font sizes per module (printed packs often scale fonts per module, so never reuse another module's numbers) and prints counts of bullets, cards, cloze, quiz and extra details. It reads both PDF layouts (section F headed "Quiz answers" or "Quiz key"). Compare the counts with the PDF before rendering. Then `python3 -I scripts/video_content.py content_mN.py content_mN_video.py 7` merges section A into at most 7 map parts (a closing summary part joins the one before it), which is what the map screen handles best.
- If the content file is missing and parse_pack.py cannot read the layout, rebuild it from the summary PDF by hand: `pdftotext -raw` and `-layout`, parse the A bullets (label, text, the bracketed cite), the C idea blocks with their answers from section F, the flashcard table (read columns by x position from the layout text), cloze sentences and quiz questions. Fix superscripts that pdftotext flattens (10⁹, σ²). Print counts per section and compare them with the PDF before rendering.
- Every fact on screen keeps its source: the script shows "Source: <cite>" bottom-right on every content frame.
- Optional in content.py: `ICONS = {bullet_label_or_heading: 'lucide-icon-name'}` to set an icon by hand, and `SAY = {text: spoken_text}` for a line that reads badly aloud or still points at a source.

## 3. What the video contains (in order)
Every screen has a visual, never a wall of text. The script builds all of these by itself from the content data:
1. Title card with an icon, then the lesson map, built part by part (one box with an icon per A section) while the narration names each part.
2. For each A section: the map with that part highlighted; then each bullet on its own screen with its icon beside the title, its text appearing sentence by sentence as it is said (the current sentence marked, the earlier ones dimmed, the next ones hidden), and its bold terms as chips. A bullet that lists 3-6 short items ("A, B, C and D") also gets a numbered diagram that builds item by item. Hand-made diagrams (VIDEO_EXTRA) follow. Then "Recall check" flashcards for that section: question, 5 s ring timer, answer.
3. Hardest ideas: one screen with three panels, each with an icon. "On screen" is read silently (8 s); "In plain words" and "Picture it (extra)" are narrated; then a self-check with a 5 s timer and the model answer.
4. Fill the blank: each cloze sentence on screen with a short silence in the narration where each hidden word goes (never the word "blank"), a 4 s timer, then the missing words said one at a time with a short gap.
5. Quick quiz: each question, 8 s timer, answer.
6. Map rebuild: the empty map with an 8 s countdown, then the full map with up to 4 bold terms per part.
7. "What to do next" with icons: spaced review (re-watch the recall checks tomorrow, in 3 days, in a week).
- Top bar: course + module, current part, part pills (1..N, Ideas, Recall, Quiz) and a progress bar. Source of each fact bottom-right on screen ("Source: Sl.12"); citations are taken out of the text on screen and are never spoken. Palette navy #1f3a68, orange #d0661c, beige #c9b98f, cream #fbf7ec; Liberation Sans; icons from Lucide (`lucide-static`).
- Icons are picked from the words of each bullet; set any icon by hand in `ICONS` (content.py) when the automatic one does not fit. Look at the stills (section 6) and fix icons that mislead.
- Key-term/definition cards are left out on purpose (they repeat section A); the PDF keeps section B.
- Expected length: about 28-45 min per lecture. Tell the user if it runs past what you promised.

## 4. The narration (sounds like a friend explaining, never robotic)
- All narration goes through `scripts/speech.py`, the same cleaner as the audio summary: no sources are ever spoken (slide, slides, book, textbook, chapter, section, page, "slides only", Slide notes), no symbols are read, numbers and years are said in words, and any line that still holds one of these stops the build. Write a spoken version of that line in `SAY` (content.py).
- Course-specific pronunciation goes in a per-course `fixes.json` (start from `scripts/fixes_template.json`; `fixes_example.json` shows a full one): names (Leibniz, Mauchly, Hadamard), acronyms said as words or letters (SATA, SCADA, SCSI, ASCII), opcodes and mnemonics (LoadI, Skipcond, JnS) and units (KB, MHz, ns). Print the phonemes of each (section 5), fix, re-check, and reuse the same file for every module and for the audio summaries.
- `speech.py` already reads sizes like 1KB or 133MHz (digit and unit apart), long numbers such as 1,073,741,824 (all comma groups), year ranges (1990-1995 as "1990 to 1995"), powers written as superscripts (10⁹ as "ten to the power nine"), "I/O" (I O), "3 x 4" (times), hex like 0x1F, "x'" (x prime), "cycles/s" and "n/2" (per second, divided by) and plural acronyms (PCs). Spot-check these in the script file `<OUT>.txt` / the fixes log.
- `SAY` replacements are applied longest token first (the scripts sort them), so "1011" is never eaten by "1". Binary and hex values read best digit by digit: set `SPELL_BINARY = True` in content.py (every run of 3+ zeros and ones, is then spoken digit by digit, except a 1 followed only by zeros such as 100 or 1000, which stays a decimal number; write such a binary value as 0b100. 0b numbers are always spoken as binary). Anything else goes in `SAY`.
- Whole sentences are voiced together so the voice reads words by their context; short friendly lines join the parts ("Quick recall check", "Put simply", "Picture it like this", "Here's the answer").
- Voice `am_michael`, speed 0.95 by default (same voice as the course's audio summaries); the user may pick another Kokoro voice after a short preview.

## 5. Setup, pronunciation and render
- The work belongs to the person who made it: never pass `--signature` and never put "Prepared by" or anyone's name on the frames. The only credit is for the tool: the script puts one small grey line, "Made with Lesson Video by Azzam Aloudah (azzamaloudah.com)", on the closing screen only. It is never spoken. If the user asks to leave it out, pass `--no-credit` (with `queue.sh`: `NOCREDIT=1`). In the final message, say in one short line that it is there and can be removed.
- Setup (free, local): `pip install --break-system-packages --ignore-installed setuptools wheel` first when a build fails on docopt, then `pip install --break-system-packages kokoro-onnx soundfile num2words cmudict playwright numpy pymupdf && playwright install chromium` (add `--with-deps` if Chromium lacks libraries); ffmpeg must be installed. If Playwright then asks for a different Chromium headless-shell build than the one installed (for example it wants `chromium_headless_shell-1259` and only `-1243` exists under `/opt/pw-browsers`), symlink the installed folder to the expected name instead of downloading again. Download `kokoro-v1.0.onnx` and `voices-v1.0.bin` from the GitHub release `thewh1teagle/kokoro-onnx`, tag `model-files-v1.0`, into `/tmp/tts/`. Icons: `npm i lucide-static` in `/tmp/tts/icons` (or pass `--icons DIR`).
- Pronunciation: the same check as the audio summary. Print the phonemes of every acronym, mixed-case word, name and symbol (`from kokoro_onnx.tokenizer import Tokenizer; Tokenizer().phonemize(term, 'en-us')`), fix wrong ones as respellings in `fixes.json` (`{"Kant": "Kahnt", "FAISS": "face", "Keras": "KERR-as"}`), and reuse the course's `fixes.json` from the audio summary. Ask the user when a term has more than one common way to say it.
- Stills first: `python3 scripts/lesson_video.py content.py OUT.mp4 --stills-only` renders one frame of each kind of screen to `OUT_stills/`. Look at them (icons, text fit, nothing cut off) before the long render.
- Render: `python3 scripts/lesson_video.py content_m11.py "/out/Module 11/<COURSE>_Module11_Video_Explainer.mp4" --course-spoken "C S one zero one" --fix fixes.json`. Voice segments are cached by their text in `/tmp/tts/cache`, shared with the audio summary, so a re-render after a small fix only re-voices what changed.
- Two processors: start a second run with `--prewarm` beside the main run; it voices the lines from the end into the shared cache, so voicing takes about half the time.
- For several modules use `scripts/queue.sh`: `COURSE=CS101 SPOKEN="C S one zero one" OUTDIR=/out CONTENT=/dir/with/content_m*.py WORK=/tmp/work bash scripts/queue.sh 1 2 3` (add `NOANALOGY=1` for technical courses; `FIXES=` for a fixes.json elsewhere). If a `content_m<N>.py` is missing and `SUMMARY=/path/summary.pdf` is set, it parses that module first with parse_pack.py (check the counts in `out/m<N>/parse.log`); it then merges the map parts, makes the audio and the video per module with a `--prewarm` helper beside each, copies results to `OUTDIR/Module N/`, and skips modules with a `done` marker, so if the environment restarts just start it again. Run it with Bash `run_in_background`; one module takes about 27 minutes on two cores, so tell the user the total up front.

## 5b. Never stop on a problem
The scripts never stop on a problem and never wait for a decision: a line that still holds a source word or a symbol is cleaned a second way, a line the voice engine fails on is tried again in plainer form and then in a second voice, and a line that still cannot be voiced becomes a short pause. Every such change is written to `<OUT>_fixes.txt`. Do the same yourself for anything outside the scripts: take the best working route, carry on, and at the end list every automatic fix and every workaround to the user in the final message (what was changed, and why).

## 6. Check before sending
- `ffprobe` duration of each MP4; it must match the "minutes" the script printed.
- A/V sync: pick 3 beats from `beats.json` (early, middle, late), sum the durations before each, and grab that frame with `ffmpeg -ss <t+0.3> -frames:v 1`; it must show that beat's text.
- Contact sheet of 8-12 frames (map, bullet, list diagram, recall with timer, idea panels, cloze, quiz, rebuilt map): every screen has a visual, no text overflowing its box, no citation in the text on screen, source label present.
- Listen by transcript when a transcriber is available (Whisper through `sherpa-onnx`): transcribe the audio and search for "comma", "dot", "slide", "chapter", "page", "book", "source". Any hit is a bug.
- Send each video with a one-line summary (length, number of recall checks and quiz questions). Say plainly that the video adds no facts beyond the summary: it adds timed recall, pictures and the map rebuild, and every extra (analogy, memory hook) is labelled.

## The script
`scripts/lesson_video.py` (with `scripts/speech.py` beside it). Usage and the content names are at the top of the file. Treat it as the tool: change it only to fix a bug or add a screen type, then re-run the stills.

## One-story video (question-based)
For a full course that should be explained, use the guided explainer in section 7. This form is for a short video built only from questions and solved exercises.
When the user (or the lesson-pack skill's section 10c) wants one video that chains the whole course, ask first: which modules, whether analogies stay off, and whether a solved-exam section is wanted. Build one content file from `templates/story_template.py` (A = one part per module group with cites "Part N", C = the hardest ideas worked with numbers checked in Python, CARDS, CLOZE, QUIZ), set `NO_ANALOGY = True` and `SPELL_BINARY = True` when the course is technical, and render it like any module (`--no-analogy`). A 7-part map works well; the video adds no facts beyond the story and its solved questions.

## 7. Guided explainer video
One continuous video in which a teacher walks through the material and explains it. It is the **default when the user asks for a full-course video, a breakdown, an explanation, or "someone going through the file and explaining it"**. If a request fits both styles, ask: the recall video repeats the summary, the guided one teaches it.

Sections 2 and 3 (content file, screen order) do not apply here. Sections 1 (scope, course name), 4 (how narration sounds) and 5 (setup, voice, pronunciation, credit) do. Do not use `lesson_video.py` for this style: the toolkit below replaces it.

### 7a. What makes it work: keep all of this
1. **A new teaching script, never the summary read aloud.** For each idea: the problem it solves, the fix, a small example or worked numbers, then what people mix it up with. Give every idea its own turn.
2. **One story.** Each module opens with one question it answers, and each idea starts from the weakness of the one before ("that fixes the speed, but...").
3. **Pictures that build as the voice speaks.** One narration line = one step on screen. The current step is highlighted, the later ones are still hidden. Draw the thing itself (network, curve, map, timeline, table filling in), not a text box about it.
4. **Calculations by hand,** with tiny numbers, one step per line. Check every number in Python first.
5. **Green "Exam-ready sentence" boxes** (`exam`): one sentence that can be written in an answer. About one per screen at most.
6. **Dashed "Extra, not from the course" boxes** (`pic`): every comparison or example you add. If it has to sit in a card instead, say so in that screen's source line.
7. **Timed recall** (`R`): 2-4 questions after each group of ideas, 5 s timer (10-12 s for a calculation).
8. **"In one breath" card** (`SUM`) at the end of each module.
9. **Final recall:** 1-2 questions from every module, then a closing card with the whole course in one sentence.
10. **Short sentences, everyday words, "you".** Simple English unless the user asks for another level. Formulas are written on screen and said in words.

### 7b. Plan
- **Source:** the best base is a guide that explains every idea in plain words (definition, plain explanation, example, one line to remember). If only a summary exists, work from it plus the slides or book pages it cites. Starred or core ideas get a full screen or more; small ideas get one line. Follow the guide's order.
- **Never invent course content.** Every screen has its source in `src`; made-up numbers are named there ("numbers made up for this video"). If the material does not settle something, leave it out.
- **Merge duplicates:** modules that repeat each other are taught once ("Modules 4 and 5").
- **Length:** about 10-15 min per module. A 13-module course came to 2 h 12 min in 5 parts. Narration runs at about 800-850 characters a minute.
- **Parts:** 20-30 min each, 2-3 modules per part, one file `p1.py`, `p2.py`... Send Part 1 as soon as it passes the checks, so the user can start watching and correct the style; then make the rest and join them. If there is a deadline (exam today), shorten every module rather than dropping one.
- **Deliver:** the joined video, the separate parts, a table of start times, and for a user short on time: do the final recall first, then watch only the modules missed. Say how much of the narration was checked by transcript, and which ideas got only a line.

### 7c. Build
The toolkit is in `scripts/guided/`: `kit.py` (slide kit), `build.py` (all commands), `shot.js` (pictures), `conf.json` (settings) and `p0.py` (a small working example). Copy it to a work folder and never edit the originals:
```bash
export SKILL=/path/to/this/skill/folder      # the folder that holds this SKILL.md
mkdir -p /tmp/work/fc && cp -n "$SKILL"/scripts/guided/* /tmp/work/fc/ && cd /tmp/work/fc
```
1. Set up the voice, icons and Playwright as in section 5 (Playwright for **node** is needed here; `require('playwright')` must work). `speech.py` comes from this skill's `scripts/`.
2. Edit `conf.json`: `course` (top right of each screen), `credit` (`true` puts the small tool credit of section 5 on the closing card; `false` when the user asks to leave it out), `fixes` (path of the course's fixes.json, or empty), `say` (more respellings, `{"term": "spoken"}`).
3. Write `p1.py` like `p0.py`. Then:
```bash
mkdir -p out
python3 build.py text p1          # must print no BAD line; shows the expected minutes
python3 build.py voice p1 &       # 4 workers, about 3-10 min per 25 min of video, cached
python3 build.py frames p1        # pictures; FIT lines name screens that had to shrink a lot
python3 build.py sheet p1         # contact sheets: LOOK at every one
wait
python3 build.py mux "$PWD/out/COURSE_Part1.mp4" "Course, Part 1" p1
python3 build.py check out/COURSE_Part1.mp4 6      # decode, sync, transcript of every 6th line
```
4. After the last part, one joined file with chapters: `python3 build.py mux "$PWD/out/COURSE_Full_Course_Explainer.mp4" "Course Full Explainer" p1 p2 p3`, then `check` it too.
- `mux` needs voice **and** frames finished for that part, and takes about 3-8 min; run it in the background. Never write the same output twice at once.
- A changed line re-voices only that line; a changed screen redraws only that screen. After any change run `text`, `voice`, `frames` and `mux` again for that part.
- Transcript check (optional but do it): `pip install sherpa-onnx`, then unpack `sherpa-onnx-whisper-base.en.tar.bz2` (GitHub k2-fsa/sherpa-onnx, release `asr-models`) into `/tmp/tts/asr/`. Differences like "2" for "two" are fine; a wrong word is a pronunciation to fix.
- Copy the part files, `conf.json` and the videos to lasting storage; a cloud container is temporary.

### 7d. Check every contact sheet for
- text cut off or lying on a line, arrow or curve (move it in the `svg`; `FIT` does not catch overlaps);
- a screen shrunk below about 0.85 (split it, or limit the drawing with `st='max-height:400px'`);
- a comparison that is not marked as extra, a fact without a source, a number that does not match the narration;
- narration that says slide, chapter, page or book; `text` flags most of these;
- names and acronyms: write them as they should be heard ("P I D", "R N N"), or add them to `say`.

### 7e. The slide kit in short
Every helper takes the step number first: it appears with that narration line. In `S(title, src, body, line1, line2, ...)` the number of lines is the number of steps.
- `CH(tag, name, question, [topics], line1, line2, icon=)` opening card and chapter mark (exactly 2 lines). `END(title, one_sentence, [tips], line1, line2)` closing card.
- `cards((step, head, text, icon, colour), ..., n=columns)`, `flow(...)` the same with arrows, `tbl([heads], (step,[cells]), ..., w=[widths %], fs=font size)`, `ul((step, html), ...)`, `bars((step, label, percent, text, colour), ...)`, `eq(step, formula, note)`, `call(step, html)` navy box, `exam(step, html)`, `pic(step, html)`, `row(left, right, cols='1.3fr 1fr')` side by side.
- Drawings: `svg(width, height, g(step, ...), ...)` with `tx` text, `ln` line or arrow, `pa` path, `ci` circle, `bx` box (`|` breaks the line), `curve(function, x0, x1, X, Y)`.
- `R(question, answer, src, spoken_question, spoken_answer, sec=5)`; give the spoken versions when the screen text has symbols. `SUM(title, src, [(step, head, text)...], lines...)`.
- Colours: NAVY ORG GRN RED GRY BLU. Icons: any Lucide name. Wrap a dense card grid in `<div class="small">`.
