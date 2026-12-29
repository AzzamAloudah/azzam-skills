from kit import *
CH('Module 1','Finding things fast','How does a computer find one name among a million?',['Linear search','Binary search'],
 "Module one. How does a computer find one name among a million?",
 "We'll start with the simple way, see why it is slow, and then fix it.",icon='search')
S('Linear search: check them all','Module 1 Sl.4 (example source; numbers made up)',
 svg(1740,240,*[g(1,bx(60+i*230,60,190,110,str(v),'#e8eef7',NAVY,44)) for i,v in enumerate([3,8,12,20,31,47,58])],g(2,ln(155,225,155,180,ORG,6),ln(385,225,385,180,ORG,6),ln(615,225,615,180,ORG,6)))
 +eq(3,'n items: up to n checks','Works on any list, sorted or not')+pic(4,'Looking for a friend by knocking on every door in the street.'),
 "Here is a list of numbers. We want to find forty seven.",
 "Linear search starts at the left and checks one after another.",
 "If there are n items, that can take n checks. A million names, a million checks.",
 "It's like knocking on every door in the street.")
S('Binary search: throw half away','Module 1 Sl.6 (example source)',
 flow((1,'Sort first','The list must be in order','arrow-down-narrow-wide'),(2,'Look in the middle','Too small? Too big?','scale',ORG),(3,'Drop half','Repeat on the other half','scissors',GRN))
 +tbl(['Items','Linear','Binary'],(4,['1,000','1,000','10']),(4,['1,000,000','1,000,000','20']),w=[34,33,33])+exam(5,'Binary search needs a sorted list and at most about log&#8322;(n) checks.'),
 "The fix is to use order. So first, the list must be sorted.",
 "Look at the middle item. Is it too small, or too big?",
 "Either way, half of the list is gone. Repeat with the other half.",
 "Now a million names need only about twenty checks.",
 "That's the sentence to remember. Sorted list, and about log two of n checks.")
R('Which search needs a sorted list?','<b>Binary search</b>.','Module 1 Sl.6')
SUM('Module 1 in one breath','Module 1',[(1,'Linear','Check them all'),(2,'Binary','Sort, look in the middle, drop half')],
 "In one breath. Linear search checks them all.","Binary search sorts first, looks in the middle, and drops half.")
END('The course in one line','Order your data once, and you find things fast for ever.',['Read the question twice','Definition, example, difference'],
 "That's the whole story. Order your data once, and you find things fast.","Read the question twice, and good luck.")
