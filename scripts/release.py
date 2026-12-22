#!/usr/bin/env python3
"""Check the skills and build the website zips. No packages needed.

  python3 scripts/release.py              check everything, build dist/<skill>.zip
  python3 scripts/release.py --set 2.1.0  write a new version number everywhere, then add its notes to CHANGELOG.md

All skills share one version number. A push to main with a new number publishes the zips by itself.
"""
import json, re, subprocess, sys, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LINE = re.compile(r'\*\*Version (\d+\.\d+\.\d+)\*\*')
names = [p['name'] for p in json.loads((ROOT / '.claude-plugin/marketplace.json').read_text('utf-8'))['plugins']]
manifest = lambda n: ROOT / 'plugins' / n / '.claude-plugin/plugin.json'
skill = lambda n: ROOT / 'plugins' / n / 'skills' / n

if sys.argv[1:2] == ['--set']:
    if len(sys.argv) != 3 or not re.fullmatch(r'\d+\.\d+\.\d+', sys.argv[2]): sys.exit('usage: --set 2.1.0')
    v = sys.argv[2]
    for n in names:
        m = manifest(n); m.write_text(re.sub(r'("version":\s*")[^"]+', rf'\g<1>{v}', m.read_text('utf-8')), 'utf-8')
        s = skill(n) / 'SKILL.md'; s.write_text(LINE.sub(f'**Version {v}**', s.read_text('utf-8')), 'utf-8')
    print(f'version set to {v}. Now add "## {v}" with what is new to CHANGELOG.md'); sys.exit()

errors, versions = [], set()
for n in names:
    v = json.loads(manifest(n).read_text('utf-8'))['version']; versions.add(v)
    text = (skill(n) / 'SKILL.md').read_text('utf-8')
    if LINE.findall(text) != [v]: errors.append(f'{n}: SKILL.md must say **Version {v}** once')
    for f in ('LICENSE', 'NOTICE'):
        if not (skill(n) / f).exists(): errors.append(f'{n}: {f} is missing')
    for f in set(re.findall(r'(?:scripts|templates)/[\w]+\.\w+', text)):
        if not (skill(n) / f).exists(): errors.append(f'{n}: SKILL.md mentions {f}, which does not exist')
if len(versions) != 1: errors.append(f'versions differ: {sorted(versions)}')
version = versions.pop()
notes = re.search(rf'^## {re.escape(version)}\b.*?\n(.*?)(?=^## |\Z)', (ROOT / 'CHANGELOG.md').read_text('utf-8'), re.S | re.M)
if not notes: errors.append(f'CHANGELOG.md has no "## {version}" part')
git = lambda *a: subprocess.run(['git', *a], cwd=ROOT, capture_output=True).returncode
if git('rev-parse', '-q', '--verify', f'refs/tags/v{version}') == 0 and git('diff', '--quiet', f'v{version}', '--', 'plugins') != 0:
    errors.append(f'the skills changed but the version is still {version}: run --set with a higher number')
if errors: sys.exit('NOT READY\n- ' + '\n- '.join(errors))

dist = ROOT / 'dist'; dist.mkdir(exist_ok=True)
for n in names:
    with zipfile.ZipFile(dist / f'{n}.zip', 'w', zipfile.ZIP_DEFLATED) as z:
        for f in sorted(skill(n).rglob('*')):
            if f.is_file() and '__pycache__' not in f.parts: z.write(f, Path(n) / f.relative_to(skill(n)))
(dist / 'VERSION').write_text(version); (dist / 'NOTES.md').write_text(notes.group(1).strip() + '\n', 'utf-8')
print(f'OK {version}: ' + ', '.join(f'dist/{n}.zip' for n in names))
