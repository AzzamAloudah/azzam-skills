<div dir="rtl">

# Lesson PDF من عزام

تحوّل سلايدات الدرس أو فصل الكتاب إلى ملف PDF قصير للمذاكرة، وكل معلومة بجانبها مصدرها
فيه ملخص وتعريفات بكلام بسيط وأصعب الأفكار وبطاقات واختبار قصير مع الإجابات
تعمل لدرس واحد أو ملف ميدتيرم أو مادة كاملة

</div>

---

# Lesson PDF by Azzam

Turns a lesson's slides or textbook chapter into a short study PDF, with the source beside every fact. It works for one module, a midterm range or a whole course.

## What you get

- A summary that follows your lesson's own order
- Definitions, in the material's words and in plain words
- The hardest ideas explained, each with a self-check question
- Flashcards, fill-in sentences and a short quiz, with answers
- For several modules: a cover, a contents table and page numbers
- On request: a coverage check, or a one-story guide with a solved practice exam

It uses only the material you share. Anything added is labelled "Extra (not in the slides or book)", and it never predicts exam questions.

## Examples to try

Attach your own slides, or the sample in `examples/sample-lesson.md`.

1. "Make a study PDF from these slides, single module, no textbook"
2. "Turn chapter 4 of this book into a study PDF for module 6, and skip the analogies"
3. "Make one midterm pack from modules 1 to 5, with a contents table"

## Install in Claude Code

```text
/plugin install azzam-lesson-pdf --marketplace AzzamAloudah/azzam-skills
```

## How it works

Claude reads your files, asks about anything unclear, writes the content, and builds the PDF in your workspace with Python and Chromium. It then checks that every point in your material is covered. The three scripts in `scripts/` count the items, add the cover and contents table, and build the practice exam PDF.

## Privacy

The plugin collects nothing and has no server. Your files stay in your Claude workspace. The only thing it may fetch is a missing Python package from PyPI (playwright, pypdf, reportlab, pymupdf or python-pptx).

## The credit line

The last page ends with one small line: "Made with Lesson PDF by Azzam Aloudah (azzamaloudah.com)". Your work is yours, so ask Claude to leave the line out and it will.

## If something goes wrong

- No PDF: turn on "Code execution and file creation" in Claude's settings
- A missing point: tell Claude which slide or page, and ask it to run the coverage check again
- A scanned file it can't read: share a clearer copy

## Contact

azzam.aloudah@gmail.com, or open an issue at https://github.com/AzzamAloudah/azzam-skills/issues

## Licence

Apache-2.0. Built on the ideas of Study Desk by Naji Kayal, see `NOTICE`. Not made or endorsed by Anthropic.
