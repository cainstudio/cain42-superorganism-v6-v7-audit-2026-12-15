"""Summaries of v6_controls.py / v7_controls.py output. Paired by seed; exact sign-flip p (two-sided)."""
import sys, json, collections, random
F, pairs = sys.argv[1], [p.split('-') for p in sys.argv[2:]]; R = [json.loads(l) for l in open(F)]; meta = [r for r in R if r['arm'] == '_META']; R = [r for r in R if r['arm'] != '_META']
key = lambda r: r['arm'] if r['budget'] in (1800, 1700) else f"{r['arm']}@{r['budget']}"; ops = lambda r: r.get('total_ops_per_task', r.get('ops_per_task'))
doms = list(dict.fromkeys(r['domain'] for r in R)); T = collections.defaultdict(list)
for r in R: T[r['domain'], key(r), r['seed']].append(r)
m = lambda d, a, s, f: sum(map(f, T[d, a, s])) / len(T[d, a, s])
def p2(d):
    d = [round(x * 100) for x in d]; c = collections.Counter({0: 1})
    for x in d:
        n = collections.Counter()
        for s, k in c.items(): n[s + x] += k; n[s - x] += k
        c = n
    return sum(k for s, k in c.items() if abs(s) >= abs(sum(d))) / 2 ** len(d)
def boot(d): q = random.Random(1); x = sorted(sum(q.choices(d, k=len(d))) / len(d) for _ in range(10000)); return x[250], x[9749]
for d in doms:
    S = sorted({r['seed'] for r in R if r['domain'] == d}); print('\n' + d, len(S), 'seeds')
    for a in dict.fromkeys(key(r) for r in R if r['domain'] == d): n = R[0]['n_eval']; print(f"  {a:32s}{sum(m(d, a, s, lambda r: r['solved']) for s in S) / len(S) / n:.4f}  ops {sum(m(d, a, s, ops) for s in S) / len(S):7.0f}")
    for a, b in pairs:
        if (d, a, S[0]) not in T or (d, b, S[0]) not in T: continue
        x = [(m(d, a, s, lambda r: r['solved']) - m(d, b, s, lambda r: r['solved'])) / n for s in S]; lo, hi = boot(x); print(f"    {a} - {b}: {sum(x) / len(x):+.4f} [{lo:+.4f}, {hi:+.4f}] p={p2([y * n for y in x]):.4f} ops x{sum(m(d, a, s, ops) for s in S) / sum(m(d, b, s, ops) for s in S):.3f}")
print('\nrebuilt rows matching the published ones:', sum(r.get('matches_published') is True for r in R), 'of', sum('matches_published' in r for r in R))
c = lambda k: sum(x[k] if isinstance(x[k], int) else len(x[k]) for x in meta)
for d in doms:
    q = [x for x in meta if x['domain'] == d]; f = lambda k: round(sum(x[k] if isinstance(x[k], (int, float)) else len(x[k]) for x in q) / len(q), 2); print(d, {k: f(k) for k in q[0] if k not in ('domain', 'seed', 'arm')})
    print('   inverses found in the second step:', collections.Counter(y.split(' = ')[0] for x in q for y in x['r2']).most_common(6), '| without inheritance:', collections.Counter(y for x in q for y in x.get('r2_without_inheritance', x.get('r2_without', []))).most_common(6))
