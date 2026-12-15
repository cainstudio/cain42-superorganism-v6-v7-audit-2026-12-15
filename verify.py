#!/usr/bin/env python3
"""Offline check. Standard library only: python3 -I verify.py
1. every file matches MANIFEST.sha256, none missing or extra  2. the V7 audit recomputes from V7's raw rows  3. V6's p-values recompute
4. the V6 re-run comparison  5. control summaries recompute and the rebuilt arms match the published rows"""
import sys, os, json, hashlib, subprocess, tempfile, collections
D = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__)); bad = 0
def ok(c, m):
    global bad; bad += not c; print('PASS' if c else 'FAIL', m)
h = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); run = lambda *a: subprocess.run([sys.executable, '-I', *a], capture_output=True, text=True, cwd=D)
M = dict(reversed(l.rstrip('\n').split('  ', 1)) for l in open(D + '/MANIFEST.sha256')); F = {os.path.relpath(os.path.join(r, f), D) for r, d, fs in os.walk(D) if '.git' not in r.split(os.sep) and '__pycache__' not in r for f in fs} - {'MANIFEST.sha256'}
ok(F == set(M) and all(h(f'{D}/{f}') == M[f] for f in F & set(M)), f'manifest: {len(M)} files')
L = lambda p: [json.loads(l) for l in open(f'{D}/{p}')]; J = lambda p: json.load(open(f'{D}/{p}'))
with tempfile.TemporaryDirectory() as t:
    run('v7_audit/audit_v7.py', 'data/v7/v7_multidomain_raw.jsonl', 'data/v7/V7_PREREGISTRATION_FROZEN.json', t + '/a.json'); a = json.load(open(t + '/a.json')); b = J('v7_audit/audit_v7.json'); a['accounting'].pop('frozen_source_matches'); b['accounting'].pop('frozen_source_matches'); ok(a == b, 'V7 audit recomputes exactly')
    ok([a['accounting'][k] for k in ('rows', 'evaluations', 'missing', 'duplicated', 'impossible')] == [504, 18144, 0, 0, 0], 'V7: 504 rows, 18,144 evaluations, none missing, duplicated or impossible'); n = {d: sum(x['passes_frozen_rule'] for x in v['primary']) for d, v in a['domains'].items()}; ok(sorted(n.values()) == [1, 1, 2], f'V7 primary tests passed under the frozen rule: {n}')
    ok({d: v['primary_passed'] for d, v in J('data/v7/V7_STATISTICS.json')['domains'].items()} == dict(bitvector_algebra_dev=5, graph_state_dev=2, string_cipher_dev=2), 'V7 published 5, 2 and 2')
    os.makedirs(t + '/v/experiments'); [open(f'{t}/v/experiments/{f}', 'w').write(open(f'{D}/data/v6/{f}').read()) for f in ('V6_STATISTICS.json', 'v6_multidomain_raw.jsonl')]; run('v6_audit/exact_pvalues_v6.py', t + '/v', t + '/p.json'); p = json.load(open(t + '/p.json')); ok(p == J('v6_audit/exact_pvalues_v6.json') and all(x['exact_pass'] == x['published_pass'] for x in p if x['exact_pass'] is not None), 'V6 p-values recompute; no V6 verdict changes')
k = lambda r: (r['domain'], r['seed'], r['arm']); x, y = ({k(r): r for r in L(f)} for f in ('data/v6/v6_multidomain_raw.jsonl', 'data/v6/rerun_raw.jsonl')); d = collections.Counter(q[2] for q in x if x[q] != y[q]); ok(len(x) == len(y) == 416 and d == {'C_RANDOM_SEARCH': 32}, 'V6 re-run: 384 of 416 rows identical, 32 random-search rows differ')
for v, n in (('v6', 160), ('v7', 180)):
    r = [q for q in L(f'{v}_audit/controls.jsonl') if 'matches_published' in q]; ok(len(r) == n and all(q['matches_published'] for q in r), f'{v} controls: {n} of {n} rebuilt rows match the published ones')
print('RESULT:', 'FAILED' if bad else 'PASSED'); sys.exit(bad > 0)
