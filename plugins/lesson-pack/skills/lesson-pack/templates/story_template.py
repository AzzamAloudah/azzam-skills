# Template for the one-story guide + solved exam. Facts come ONLY from the user's material (pack/slides/book); no analogies.
# Same file also feeds lesson_video.py (as A/C/CARDS/CLOZE/QUIZ with 'Part N' cites) and story_exam_pdf.py (STORY/EXAM/FORMULAS).
META = dict(course='CS101', module='One story', title='The whole course connected, with solved exam questions',
            built='Built from the course summary of all modules')
STORY = [
    dict(title='Chapter title', modules='Modules 1 and 2',
         hook='One sentence: the problem this part solves.',
         points=['Point from the material with **key term** and its number.'],
         bridge='Why this leads to the next part (the connecting dot).'),
]
EXAM = [
    dict(q='Question text', marks=4, answer='42', steps=['Step 1: ...', 'Step 2: ...'],
         check=('6 * 7', 42), src='Part 1'),          # check=(python expression, value stated in the answer) is verified at build time
]
FORMULAS = [('Name', 'formula', 'when to use it')]
# Video side (optional): NO_ANALOGY = True, SPELL_BINARY = True, SAY = {...longest token first or let the script sort...}
