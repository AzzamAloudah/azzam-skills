---
name: "azzam-lesson-pdf"
description: "Turns a lesson's slides and/or textbook chapter into a short study PDF with a source beside every fact: summary, definitions, hardest ideas, flashcards, quiz and answers. Use when the user shares lesson material and asks for a study summary PDF, for one module, a midterm range or a whole course."
---

# Lesson PDF

> Made by Azzam Aloudah (azzamaloudah.com). Built on the ideas of **Study Desk** by Naji Kayal (github.com/najikay/claude-study-desk, Apache-2.0). Not affiliated with or endorsed by Anthropic or by Study Desk's author. See NOTICE.md.
>
> **Version 2.4.0**

**Needs:** "Code execution and file creation" turned on. The bundled Python scripts build the PDF with the tools already in the workspace. If one of those tools is missing, say so plainly. Nothing the user shares is sent anywhere.

Use right after one class or lecture, when the user wants to master that lesson and share the pack as is. The source can be the lesson's slides, the textbook chapter(s) the class covered, or both. It works at three sizes: a single module, a midterm pack (a range of modules), or a full course summary (all modules); section 1 asks which. This skill is self-contained: it does not depend on any other skill.

## What this skill can do (show it to the user)

**First use in a chat: always show this list first, once**
- The first time this skill is used in a chat, your first message starts with the list below, whether or not files are attached and whatever was asked. Then carry on in the same message: ask the questions of section 1, or ask for the files if there are none. Do not wait for a reply to the list itself.
- Copy it word for word, in the user's language: the Arabic one for Arabic, the English one for English, and a faithful translation for any other language. Keep the same order and the bold labels, and add nothing.
- Show it once per chat. Show it again only when the user asks what this skill can do. If they ask not to see it, leave it out.
- In the final message, name in one line what else on the list could be made from the same material and was not.

**العربية**

**وش تقدر تسوي مهارة Lesson PDF**
- **ملف المذاكرة:** ملخص وتعريفات وأصعب الأفكار وبطاقات مراجعة واختبار مع إجاباته
- **أي حجم:** درس واحد أو ميدتيرم أو مادة كاملة في ملف واحد بفهرس
- **المصادر:** رقم السلايد أو قسم الكتاب بجانب كل معلومة وتنبيه إذا اختلفوا
- **المواد التقنية:** إعادة حساب الأمثلة وبدون تشبيهات إذا حبيت
- **عند الطلب لأكثر من درس:** نسخة طباعة وفحص تغطية ودليل قصة واحدة مع امتحان تدريبي محلول

**English**

**What Lesson PDF can do**
- **Study PDF:** summary, definitions, the hardest ideas, flashcards and a quiz with answers
- **Any size:** one lesson, a midterm or a full course in one file with a contents page
- **Sources:** the slide number or book section beside every fact, and a note where they disagree
- **Technical courses:** worked examples recalculated, and no analogies if you prefer
- **On request, for several lessons:** a print-friendly pack, a coverage check, and a one-story guide with a solved practice exam

**Limits, say them only when they matter:** the layout is made for English material. It never predicts exam questions, and it needs the user's own slides or book. Never promise anything that is not on the list.

## 1. Before building: ask, never guess
- Never guess anything the pack depends on. Read the attached files first (section 2's reading step), then ask about everything that is not stated outright, all in one AskUserQuestion round (up to 4 questions per call; use more calls if needed), before writing any content. Wait for the answers.
- Always confirm these unless the user already said them in this chat:
  - the size of the job, offered from what the files show (count the decks, chapters and modules attached): "Single module", "Midterm pack (modules N-M)" or "Full course summary (all modules)". Several decks or chapters point to a midterm pack or a full course; one deck or chapter to a single module. A midterm pack or full course is one lesson pack per module (sections A-F each), merged in course order into one PDF with a cover and contents table (section 9a), page numbers for the whole PDF and for each module;
  - course code, module number and lesson title, exactly as they should appear on the PDF, and file names (offer what the files show as the first option);
  - which source(s) the pack is built from, and which chapter(s) of a textbook the class covered;
  - that the course's required textbook (the one named on the slides' reading list or by the user) is attached. If it is not, ask the user to upload it or point to an official or open-access copy; never build from slides alone without telling the user, and never download an unauthorized copy.
  - the date of the class, or that there is none;
  - whether the course is already technical (then ask: drop the analogy lines, "Extra" analogies, from the pack? Default for technical courses: yes, `--no-analogy`);
  - whether, once the lessons exist, they also want any of the course-level extras in section 9 (print-friendly course pack, coverage check, one-story guide + solved exam).
- Also ask whenever any of these come up: two attached decks are the same (split the chapter, one pack for both, or one pack each); a slide or page is unreadable or cut off; something could belong to more than one lesson; a figure, number or formula in the source looks wrong; anything else where you would otherwise have to pick an option yourself.
- If a question comes up later (while writing or building), stop and ask it then; don't fill the gap with a guess.

## 2. Read everything and build a coverage inventory (before writing any content)
- Text: extract it with the page layout kept. For a .pptx, also read the speaker notes.
- Look at EVERY page as an image (about 80 dpi), not only image-only pages: text extraction misses diagrams, tables drawn as images, equations, callout boxes and highlighted text.
- Write `inventory.json`: one entry per item, each with id, type, short text and source cite. Types: heading, definition, key term, list (keep every item), example or worked example, formula/procedure/algorithm, figure, table, comparison, warning or note, chapter summary or review box, end-of-chapter question.
  - Slides: at least one entry per content slide.
  - Chapters: at least one entry per subsection, plus every bold or italic term, every numbered or bulleted list, every figure and every table.
  - Mark items that are not lesson content (title slide, agenda, admin, reference list) as type `skip` with the reason.

## 3. Writing rules
- Build only from what the user gave. Anything added is labelled "Extra (not in the slides or book)". Never predict exam content or results.
- Language: academic terms in bold, explained in simpler words around them ("In plain words" style). Concise, but coverage wins over length.
- Every fact carries a source:
  - Slides only: follow the slide order; cite "Sl.12" (slide or PDF page number) or deck + slide title.
  - Chapter(s) only: follow the book's section order and headings; cite "Ch.3 §3.2" or "Ch.3 p.38" (printed page) and "Fig 3.1" for figures.
  - E-book PDFs often have no printed page numbers. Then cite the PDF page as "book PDF p.N" (the page counter of the file, not a guess at the print edition) next to the section, and say once in the header line that N is the PDF page. Never mix printed and PDF page numbers in one pack.
  - Both: the textbook is ALWAYS the backbone, because slides can contain mistakes and gaps. Follow the book's section order, headings, facts, numbers, notation and methods. Fold in slide-only points under the book section they belong to, marked "(slides only)", and cite both.
  - When the slides and the book disagree (a fact, a number, a method, a notation or a worked example), write the book's version in the text and add one short flagged line right after it: "Slide note: Sl.N says X; the book (§N.N) says Y." Do not ask the user which version to use. Also check slide numbers and worked examples against the book and in Python, and flag slide errors the same way.
  - If a deck teaches a method the book does not cover at all (for example a different textbook's notation), keep the book's method as the main explanation and give the slide method as a clearly labelled "Slide method (not in the textbook)" note.
- Lists: give every item the source lists, not a sample.
- Formulas, procedures and worked examples: keep them with their steps. Check every number by running it in Python.
- Figures and tables: one line in plain words on what each key figure or table shows, with its citation.
- A term the source names but never defines does not get a B row; explain it where it appears in A or C using the source's own wording.
- Length: at most 20 pages, and it must still cover every inventory item. Fit it by writing tighter, never by dropping points or shrinking text and spacing: cut repeated wording, say each fact once in the section it belongs to (A maps, B defines, C explains), keep B definitions to the defining sentence, and keep examples to their essential steps. If it still runs past 20 pages with full coverage, stop and ask the user (keep all of it past 20 pages, or which parts to trim).

## 3b. The questions (flashcards, self-checks and quiz)
Before writing a question, finish this sentence: "A learner who gets this right can ...". If the ending is not something the lesson set out to teach, do not ask it.
- **Rank first:** give every inventory entry a `rank`. `core`: in the learning goals or the summary, has its own section, is in both slides and book, or is asked in the review questions (two signs are enough). `useful`: explained properly, with one sign. `detail`: a side box, a date, a name, a passing example. The rank describes the material and never predicts an exam.
- **Relevant:** at least 60% of the quiz and of the cards test core points, at most 10% test only a detail. Say what each one tests in `QUIZ_IDS` and `CARD_IDS`. Never ask for a date, a name or the exact wording of a slide unless it is a core point itself.
- **Fair:** the answer is in the pack, said clearly.
- **Clear:** one question asks one thing, in words simpler than the source, with one defensible answer.
- **Levels:** `LEVELS` gives each quiz question easy, medium or hard, easy first: usually 2 easy, 3 medium, 1 hard. Hard means more thinking (a new small case, or two ideas together), never a smaller detail or longer text.
- Read every question once as a learner who studied only this pack. Rewrite any that is unclear, could have two answers, or makes you ask "why would anyone need this?".

## 4. Layout (A4, made for printing)
`scripts/build_pack.py` draws all of this the same way every time. Your part is the content: what goes in each section, and the limits below. Never write HTML or CSS for a pack, never edit the script for one lesson, and never build the PDF another way.
1. Compact header (about 3 lines, no more than ~3 cm of the page, no box or banner):
   - Line 1: the lesson title, 15-16 pt bold navy, with the course code in front ("CS101 · Module 6: <title>").
   - Line 2, one line in 8.5 pt grey: "Built from: <slides / Ch.N> · Cited as Sl.N / Ch.N §N.N · <date if known>".
   - Section A starts straight under it on page 1.
2. A. Lesson summary: one bullet per source section or slide group (no fixed cap), each with a bold topic label, one to three short sentences, and its source in small grey brackets.
   - When a textbook chapter is a source, group the bullets under the chapter's OWN section headings ("§4.2 CPU Basics and Organization"), in the book's order. Slide-only points go under the book section they belong to, marked "(slides only)". With several chapters, one block per chapter headed "Chapter N - <title>", with its sections inside.
   - Only for a slides-only pack: group the bullets under the deck's OWN numbered Contents (or Outline / Agenda) slide, one heading per deck section, in the same order. Never emit a flat list.
   - Aim for 40-50 words and at most 3 sentences per bullet (the script warns above that and stops at 70 words), with at most 5 or 6 bold terms in it. A is a map of the lesson, not a retelling of it. If a bullet runs past that, the extra belongs in B (as definitions) or C (as an explanation). Move it; never keep it in both places.
   - Then a boxed "Key definitions" list: every key term in bold with a one-line plain-words definition. Never a bare list of term names. The script sets it in two columns and lets it run on to the next page.
3. B. Definitions you need, in two tables (Term, Definition in the material's words, In plain words, Source):
   - B1. Terms the slides define. Where the book also defines the term, use the book's definition and cite both; flag a differing slide definition with a Slide note.
   - B2. Terms the book defines that are not on the slides. Include this whenever there are both slides and a chapter. Every row carries a real definition.
   - One row per term. Never put several terms in one row, and never make a row out of a topic or a question ("Why X is hard", "The three levels of Y"); those belong in A or C.
   - Keep the definition to the sentence or two that actually defines the term, about 40 words. Trailing background goes in A or C.
4. C. Explanations: the 3-4 hardest ideas (up to 6 for several chapters). Each has The material says / In plain words / Extra (not in the slides or book) (one short analogy) / Self-check (one question).
5. D. Flashcards inside the PDF: 10-15 question-and-answer cards (#, Question, Answer, Source) and 5-8 fill-the-gap sentences with the hidden words in [brackets]. They print in orange, so the reader covers them; there is no separate answer list. Scale up for more content.
6. E. Quick quiz: 6 questions (2 recall, 2 understanding, 2 application), from easy to hard, no answers here. Rules in section 3b.
7. F. Answers: the quiz key and model answers for every Self-check question, each with its source.
8. Extra book details (optional, only after a coverage audit found something missing): `EXTRA` and `EXTRA_CARDS` in `content.py`. The script prints them after F.
9. There is NO "Questions to ask the lecturer" section, and no other section after that (only the small credit line of section 5).

## 5. Credit line, file name
- The work belongs to the person who made it. Never write "Prepared by" or "Author" with anyone's name on it, and leave the PDF Author field empty.
- The only credit is for the tool: one small line, centred, 7.5 pt light grey, once, straight after the last answer in section F: "Made with Lesson PDF by Azzam Aloudah (azzamaloudah.com)". Word for word and nowhere else in the PDF. In a merged midterm or course PDF it appears once, at the very end, not after each module.
- `build_pack.py` and `story_exam_pdf.py` add this line by themselves. If the user asks to leave it out, pass `--no-credit`. In the final message, say in one short line that it is there and can be removed.
- File name: `<COURSE>_Module<N>&MainSourceCh<M>Summary.pdf` (e.g. `CS101_Module6&MainSourceCh27Summary.pdf`); for slides only, `<COURSE>_Module<N>&MainSourceSlidesSummary.pdf`.

## 6. Build the PDF
1. Write the content as data in `content.py`, using the names listed at the top of `scripts/build_pack.py` (META, A, KEYDEFS, B1, B2, C, CARDS, CLOZE, QUIZ, LEVELS, QUIZ_IDS, CARD_IDS, and the optional NOTES for Slide notes, COVERS, EXTRA and EXTRA_CARDS). Every bullet of A carries `covers=[inventory ids]`; ideas in C take `covers=[...]`; rows of B and key definitions go in `COVERS`. A worked example goes in `steps=[...]` of its idea.
2. Check the content: `python3 scripts/build_pack.py content.py -o OUT.pdf --inventory inventory.json --check-only`. It lists everything to fix. Fix the content and repeat until it prints "content OK".
3. Build it:
```
python3 scripts/build_pack.py content.py -o OUT.pdf --inventory inventory.json
```
   For a technical course add `--no-analogy` (or `NO_ANALOGY = True`). For a midterm or full course give all the content files in order, with `--course-title "<course title>" --subtitle "Full Course Summary: Modules 1-13"` (or "Midterm Summary: Modules 1-6"), and `main_source` in every META plus `course_built` in the first one: one run builds every module and adds the contents page, "p. N of M" at the top right of every page, and PDF bookmarks. The footer counts each module on its own, out of its total ("page 5/20").
4. If it prints "FIX", change the content it names and run it again.

The same content always gives the same PDF: fonts, colours, tables, page breaks, footers and page numbers are all decided by the script.

## 7. Checks (before sending)
`build_pack.py` already checks these and stops on a problem, so don't repeat them by hand: every inventory item covered, a source on every item, an answer for every question, at most 20 pages, no page left too empty. Pass on its page count and emptiest page in the chat. What is left for you:
1. Slide/book disagreements: every one found while reading is in `NOTES`, with the book's version in the main text.
2. Second reading: go back to the source and re-read it page by page against the finished PDF, listing anything missing, wrong or mis-cited. Fix it in `content.py` and build again, and say in the chat what it was.
3. Count check (for a course of several lessons): run `python3 scripts/check_counts.py content_m*.py` and confirm each flag against the source (one module coming out a single card short is a typical slip).
4. Look at page 1 and one later page, then send the PDF with SendUserFile.

## 8. Finish
Coverage audit in the chat: number of inventory items and how many are covered, items marked skip with their reasons, what the second reading found and fixed (or that nothing was missed), and the page count with the worst page's fullness.

Then one or two sentences on what is inside, and "Next:" read A, test yourself with D, do E, and paste any Self-check answer to be graded.

## 9. Course-level extras (ask first, one question each; never start them unasked)
For a midterm pack or a full course summary, section 9a's cover and contents table are always made (no need to ask). Then offer the rest with AskUserQuestion (multi-select): "Print-friendly reflow", "Coverage check", "One-story guide + solved exam". Do only what was ticked.

### 9a. Course pack: contents table and page numbers (default for midterm and full course)
- Section 6 step 3 makes all of this in one run: the contents table with each module's pages, "p. N of M" at the top right, and each module's own page count in the footer. A single module has no contents table unless asked.
- The pack is made for printing and keeps its colours. "Print-friendly reflow" (only when ticked) means shortening the blocks that leave a page short, then building again.

### 9b. Coverage check (is anything in the book missing from the pack?)
1. For each chapter, list its review questions, chapter summary, tables, sidebars/boxes and index terms (from the book's own index when it has one).
2. Search the pack text (extracted from the PDF) for each item and record where it is covered (pack page) or that it is missing. Items that need material the book does not contain (for example review questions about a topic the edition does not teach) are noted as "not in this edition", not as gaps.
3. For a pack built with this skill, put the gaps in `EXTRA` and `EXTRA_CARDS` of that module's `content.py` and build again. For any other PDF, output a short supplement PDF (same colours and footer as the pack) with only the missing concepts, each keyed to the pack page where it belongs ("Add to p. 16") and cited as in section 3. Write the gaps to `coverage_notes.md` first (see `templates/coverage_notes_template.md`) and build the supplement from it. Never add content the book does not contain.

### 9c. One-story guide + solved exam (question-based)
Ask first (AskUserQuestion, one round): which parts the story should chain (all modules, or a range), whether they want the solved exam, how many questions, and whether analogies stay off (default off for technical courses).
- The story: all lessons as one chain of chapters. Each chapter has a one-line hook (the problem it solves), the key points with their numbers, and a "Next" bridge saying why it leads to the following chapter. Facts come only from the packs; cite as "Part N".
- The solved exam: questions of the types the user names (or the pack's quiz, card and self-check types), with full worked answers. Every number is checked in Python: give each question `check=(expression, stated_value)` and the build stops on a mismatch. Marks are summed and printed.
- A one-page formula sheet at the end.
- Build: copy `templates/story_template.py` to the course folder, fill in STORY, EXAM and FORMULAS, then `python3 scripts/story_exam_pdf.py story_content.py OUT.pdf` (add `--exam-only` for a second solved exam without the story; make a second exam with different questions, not a reshuffle). Colour A4, with the small credit line at the end and no signature. The build stops if a checked number does not match (integers exactly, decimals to the places they are written with).
- State plainly in the final message that nothing was predicted about the real exam and that the solved questions are practice, not leaked questions.
