#!/usr/bin/env python3
"""Check the skills and build the website zips. No packages needed.

  python3 scripts/release.py              check everything, build downloads/<skill>.zip
  python3 scripts/release.py --set 2.2.0 lesson-pack   write a new version number for one skill (or for all, with no name),
                                          then add its notes to CHANGELOG.md

Commit the zips with the change: the website
opens downloads/ on main, so a push to main updates its downloads.
"""
import io, json, re, subprocess, sys, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LINE = re.compile(r'\*\*Version (\d+\.\d+\.\d+)\*\*')
names = [p['name'] for p in json.loads((ROOT / '.claude-plugin/marketplace.json').read_text('utf-8'))['plugins']]
manifest = lambda n: ROOT / 'plugins' / n / '.claude-plugin/plugin.json'
skill = lambda n: ROOT / 'plugins' / n / 'skills' / n

if sys.argv[1:2] == ['--set']:
    only = sys.argv[3:] or names
    if len(sys.argv) < 3 or not re.fullmatch(r'\d+\.\d+\.\d+', sys.argv[2]) or set(only) - set(names): sys.exit('usage: --set 2.2.0 [skill name]')
    v = sys.argv[2]
    for n in only:
        m = manifest(n); m.write_text(re.sub(r'("version":\s*")[^"]+', rf'\g<1>{v}', m.read_text('utf-8')), 'utf-8')
        s = skill(n) / 'SKILL.md'; s.write_text(LINE.sub(f'**Version {v}**', s.read_text('utf-8')), 'utf-8')
    print(f'version set to {v}. Now add "## {v}" with what is new to CHANGELOG.md'); sys.exit()

errors, versions = [], set()
for n in names:
    v = json.loads(manifest(n).read_text('utf-8'))['version']; versions.add(v)
    text = (skill(n) / 'SKILL.md').read_text('utf-8')
    if LINE.findall(text) != [v]: errors.append(f'{n}: SKILL.md must say **Version {v}** once')
    for f in ('LICENSE', 'NOTICE'):
        if not list(skill(n).glob(f + '*')): errors.append(f'{n}: {f} is missing')
    for f in set(re.findall(r'(?:scripts|templates)/[\w]+\.\w+', text)):
        if not (skill(n) / f).exists(): errors.append(f'{n}: SKILL.md mentions {f}, which does not exist')
    for f in skill(n).rglob('*.py'):   # a script with a typing mistake never ships
        try: compile(f.read_text('utf-8'), str(f), 'exec')
        except SyntaxError as e: errors.append(f'{n}: {f.name} line {e.lineno} is broken: {e.msg}')
for v in sorted(versions):
    if not re.search(rf'^## {re.escape(v)}\b', (ROOT / 'CHANGELOG.md').read_text('utf-8'), re.M): errors.append(f'CHANGELOG.md has no "## {v}" part')

def files(n): return {f'{n}/{f.relative_to(skill(n)).as_posix()}': f.read_bytes() for f in sorted(skill(n).rglob('*')) if f.is_file() and '__pycache__' not in f.parts}
for n in names:   # people who already have this version only get a change when the number goes up
    old = subprocess.run(['git', 'show', f'HEAD:downloads/{n}.zip'], cwd=ROOT, capture_output=True).stdout
    if not old: continue
    z = zipfile.ZipFile(io.BytesIO(old)); had = {i: z.read(i) for i in z.namelist()}
    if LINE.findall(had[f'{n}/SKILL.md'].decode('utf-8')) == [json.loads(manifest(n).read_text('utf-8'))['version']] and had != files(n):
        errors.append(f'{n} changed but its version did not go up: run --set with a higher number')
if errors: sys.exit('NOT READY\n- ' + '\n- '.join(errors))

out = ROOT / 'downloads'; out.mkdir(exist_ok=True)
for n in names:
    with zipfile.ZipFile(out / f'{n}.zip', 'w') as z:
        for name, data in files(n).items():
            info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0)); info.compress_type = zipfile.ZIP_DEFLATED; info.external_attr = 0o644 << 16
            z.writestr(info, data)
print('OK ' + ', '.join(f"{n} {json.loads(manifest(n).read_text('utf-8'))['version']}" for n in names))
