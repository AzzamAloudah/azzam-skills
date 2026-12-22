#!/usr/bin/env python3
"""Validate item counts per module so a short module (e.g. one flashcard missing) is caught before delivery.
Usage: python3 check_counts.py content_m1.py content_m2.py ...   (or a glob)
Prints a table: A bullets, B1, B2, C ideas, cards, cloze, quiz, and flags a module when
  quiz != 6, cards not in 10-15, cloze not in 5-8, C not in 3-6, or cards or quiz below the median of the other modules (cloze: more than 1 below).
Counts are scaled-up legitimately for big chapters: read each flag, then confirm in the pack before 'fixing' it.
"""
import importlib.util, os, statistics, sys
rows = []
for f in sys.argv[1:]:
    spec = importlib.util.spec_from_file_location('c', f); c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
    g = lambda k: len(getattr(c, k, []) or [])
    a = sum(len(b) for _, b in getattr(c, 'A', []))
    rows.append((f, dict(A=a, B1=g('B1'), B2=g('B2'), C=g('C'), CARDS=g('CARDS'), CLOZE=g('CLOZE'), QUIZ=g('QUIZ'))))
keys = ['A', 'B1', 'B2', 'C', 'CARDS', 'CLOZE', 'QUIZ']
print(f"{'file':34}" + ''.join(f'{k:>7}' for k in keys))
bad = 0
for f, r in rows:
    flags = []
    if r['QUIZ'] != 6: flags.append('quiz!=6')
    if not 10 <= r['CARDS'] <= 15: flags.append('cards outside 10-15')
    if not 5 <= r['CLOZE'] <= 8: flags.append('cloze outside 5-8')
    if r['C'] and not 3 <= r['C'] <= 6: flags.append('C outside 3-6')
    for k, slack in (('CARDS', 0), ('QUIZ', 0), ('CLOZE', 1)):   # one card short of the others is already a flag
        med = statistics.median(x[k] for _, x in rows)
        if len(rows) > 2 and r[k] < med - slack: flags.append(f'{k} below median {med:g}')
    bad += bool(flags)
    print(f'{os.path.basename(f)[-34:]:34}' + ''.join(f'{r[k]:>7}' for k in keys) + ('   <- ' + ', '.join(sorted(set(flags))) if flags else ''))
print(f'{bad} module(s) flagged' if bad else 'all counts in range')
