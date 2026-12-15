#!/usr/bin/env python3
"""Each change below must make verify.py fail, even when the manifest is rebuilt to hide it."""
import os, shutil, subprocess, sys, tempfile, hashlib, json
D = os.path.dirname(os.path.abspath(__file__)); n = 0
def seal(t):
    fs = sorted(os.path.relpath(os.path.join(r, f), t) for r, d, x in os.walk(t) for f in x if f != 'MANIFEST.sha256'); open(t + '/MANIFEST.sha256', 'w').writelines(f"{hashlib.sha256(open(os.path.join(t, f), 'rb').read()).hexdigest()}  {f}\n" for f in fs)
def edit(f, g):
    def go(t): s = open(f'{t}/{f}').read(); z = g(s); assert z != s; open(f'{t}/{f}', 'w').write(z)
    return go
def row(f, i, **k):
    def g(s): l = s.splitlines(); l[i] = json.dumps(dict(json.loads(l[i]), **k)); return '\n'.join(l) + '\n'
    return edit(f, g)
T = [('unchanged copy', None, False, 0), ('one byte, manifest not rebuilt', edit('README.md', lambda s: s + ' '), False, 1), ('deleted file', lambda t: os.remove(t + '/v7_audit/summary.txt'), False, 1), ('extra file', lambda t: open(t + '/x', 'w').write('x'), False, 1),
     ('V7 row changed, resealed', row('data/v7/v7_multidomain_raw.jsonl', 3, solved=36), True, 1), ('V7 row deleted, resealed', edit('data/v7/v7_multidomain_raw.jsonl', lambda s: s.split('\n', 1)[1]), True, 1), ('V7 row duplicated, resealed', edit('data/v7/v7_multidomain_raw.jsonl', lambda s: s + s.split('\n')[0] + '\n'), True, 1), ('audit verdict flipped, resealed', edit('v7_audit/audit_v7.json', lambda s: s.replace('"passes_frozen_rule": false', '"passes_frozen_rule": true', 1)), True, 1),
     ('V6 re-run row changed, resealed', row('data/v6/rerun_raw.jsonl', 0, solved=1), True, 1), ('control row marked as not matching, resealed', row('v6_audit/controls.jsonl', 0, matches_published=False), True, 1)]
for name, f, reseal, want in T:
    with tempfile.TemporaryDirectory() as d:
        t = d + '/r'; shutil.copytree(D, t, ignore=shutil.ignore_patterns('.git', '__pycache__'))
        if f: f(t)
        if reseal: seal(t)
        got = subprocess.run([sys.executable, '-I', t + '/verify.py', t], capture_output=True).returncode; good = (got != 0) == bool(want); n += good; print('PASS' if good else 'FAIL', name)
print(f'{n} of {len(T)} as expected'); sys.exit(n != len(T))
