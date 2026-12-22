"""content_mN.py -> content_mN_video.py with section A merged into at most MAXP map parts (the video's map works best with <= 8)."""
import importlib.util, pprint, re, sys
src, out = sys.argv[1], sys.argv[2]; MAXP = int(sys.argv[3]) if len(sys.argv) > 3 else 8
spec = importlib.util.spec_from_file_location('c', src); c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
def name(h): return re.sub(r'^§[\d.]+\s*', '', h).strip()
def num(h): m = re.match(r'^§([\d.]+)', h); return m.group(1) if m else ''
parts = [([h], list(b)) for h, b in c.A]
# a closing "summary/conclusion" part joins the one before it
if len(parts) > 1 and re.search(r'summary|conclusion', parts[-1][0][0], re.I):
    h, b = parts.pop(); parts[-1][1].extend(b)
while len(parts) > MAXP:
    i = min(range(len(parts) - 1), key=lambda k: len(parts[k][1]) + len(parts[k + 1][1]))
    parts[i:i + 2] = [(parts[i][0] + parts[i + 1][0], parts[i][1] + parts[i + 1][1])]
A = []
for hs, b in parts:
    nums = [num(h) for h in hs if num(h)]
    names = [name(h) for h in hs]
    title = names[0] if len(names) == 1 else (' & '.join(names) if len(names) == 2 else f"{names[0]} & more")
    A.append(((f"§{nums[0]} " if nums else "") + title, b))
txt = open(src).read()
with open(out, 'w') as f:
    f.write(txt + '\n# video: section A merged into map parts\nA = ' + pprint.pformat(A, width=140, sort_dicts=False) + '\n')
print([h for h, _ in A])
