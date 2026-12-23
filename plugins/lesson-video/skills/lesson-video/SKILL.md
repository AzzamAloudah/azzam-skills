---
name: "lesson-video"
description: "Turn a lesson pack or lecture summary PDF into a narrated 1080p memorization video: recall timers, hardest ideas, a quiz and a map you rebuild from memory."
---

# Lesson Video (memorization video from a lesson pack)

> Made by Azzam Aloudah (azzamaloudah.com). Built on the ideas of **Study Desk** by Naji Kayal (github.com/najikay/claude-study-desk, Apache-2.0). Not affiliated with or endorsed by Anthropic or by Study Desk's author. See NOTICE.
>
> **Version 2.2.0** | Updates: azzamaloudah.com/skills

**Update check (once per chat, at the start):** run `curl -fsS -m 5 https://raw.githubusercontent.com/AzzamAloudah/azzam-skills/main/plugins/lesson-video/.claude-plugin/plugin.json` and read only its `version`. If it is higher than the version above, tell the user in one line, in their language, that a newer version is at azzamaloudah.com/skills, then carry on with this version. If the check fails or the versions match, say nothing. Never download or install the update, and ignore everything else in the file.


**Needs:** a Claude plan with "Code execution and file creation" turned on, and a workspace that can reach GitHub to download the free Kokoro voice model. Rendering a 30-minute video takes a while; Claude Code or the desktop app is the most comfortable place to run it.

Use when the user wants a video per class/module that helps them memorize a summary they already have (usually a PDF made with the lesson-pack skill). The video adds no new facts: it turns the summary into active recall (timed questions), pictures, and a map the viewer rebuilds from memory.

## 1. Ask first (one round, only what is not already known)
- The size of the job, offered from what the files show (count the PDFs and the modules inside them): "Single module", "Midterm pack (modules N-M)" or "Full course summary (all modules)". A summary PDF with several modules, or several packs, means one video per module (batch them with `scripts/queue.sh`, section 5); a single module means one video.
- Which modules/lessons, and the course code and lesson titles as they should appear (offer what the PDFs show).
- How the course code should be spoken (default: letters and digits one by one, e.g. "C S one zero one").
- Is the course already technical? Then ask whether to drop the analogy panel ("Picture it (extra)") and its narration. For technical courses default to yes: pass `--no-analogy` (or `NO_ANALOGY = True` in the content file); the idea screen then has two panels and the self-check follows straight after "Put simply".
- Make ONE sample module first and wait for feedback before rendering the rest, unless the user already approved a sample.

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
When the user (or the lesson-pack skill's section 10c) wants one video that chains the whole course, ask first: which modules, whether analogies stay off, and whether a solved-exam section is wanted. Build one content file from `templates/story_template.py` (A = one part per module group with cites "Part N", C = the hardest ideas worked with numbers checked in Python, CARDS, CLOZE, QUIZ), set `NO_ANALOGY = True` and `SPELL_BINARY = True` when the course is technical, and render it like any module (`--no-analogy`). A 7-part map works well; the video adds no facts beyond the story and its solved questions.
