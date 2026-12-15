#!/usr/bin/env python3
"""Independent audit of the published V7 rows. Shares no code with the experiment or its auditor.
Usage: audit_v7.py <raw jsonl> <frozen preregistration json> <out json>"""
import sys, json, random, collections, hashlib, os
raw, pre, out = sys.argv[1:4]; P = json.load(open(pre)); cfg = P['config']; R = [json.loads(l) for l in open(raw) if l.strip()]
want = {(d, s, a) for d in cfg['domains'] for s in cfg['seeds_per_domain'][d] for a in cfg['arms']}; got = collections.Counter((r['domain'], r['seed'], r['arm']) for r in R); n_ev = cfg['tasks_per_seed']['heldout_eval']
acc = dict(planned_rows=len(want), rows=len(R), missing=len(want - set(got)), unexpected=len(set(got) - want), duplicated=sum(v > 1 for v in got.values()), planned_evaluations=len(want) * n_ev, evaluations=sum(r['n_eval'] for r in R),
           impossible=sum(not (0 <= r['solved'] <= r['solved'] + r['false_positives'] <= r['n_eval']) or abs(r['solved'] / r['n_eval'] - r['solve_rate']) > 1e-5 or abs(r['total_discovery_ops'] / r['n_eval'] + r['mean_eval_ops'] - r['actual_spent_ops_per_task']) > .02 for r in R), raw_sha256=hashlib.sha256(open(raw, 'rb').read()).hexdigest())
here = os.path.dirname(os.path.abspath(pre)); acc['frozen_source_matches'] = {k: (hashlib.sha256(open(f'{here}/{os.path.basename(k)}', 'rb').read()).hexdigest() == v if os.path.exists(f'{here}/{os.path.basename(k)}') else None) for k, v in P['source_sha256'].items()}
acc['analysis_code_in_frozen_list'] = any('auditor' in k for k in P['source_sha256'])
M = {(r['domain'], r['seed'], r['arm']): r for r in R}
def signflip(d):
    """Exact one-sided p over all sign patterns, by counting sums (integers, no rounding)."""
    c = collections.Counter({0: 1})
    for x in d:
        n = collections.Counter()
        for s, k in c.items(): n[s + x] += k; n[s - x] += k
        c = n
    return sum(k for s, k in c.items() if s >= sum(d)) / 2 ** len(d)
def boot(d, n=20000):
    q = random.Random(42); m = sorted(sum(q.choices(d, k=len(d))) / len(d) / n_ev for _ in range(n)); return [round(m[int(.025 * n)], 4), round(m[int(.975 * n)], 4)]
def con(doms, a, b):
    d = [M[x, s, a]['solved'] - M[x, s, b]['solved'] for x in doms for s in cfg['seeds_per_domain'][x]]; o = lambda a: sum(M[x, s, a]['actual_spent_ops_per_task'] for x in doms for s in cfg['seeds_per_domain'][x]); e = lambda a: sum(M[x, s, a]['mean_eval_ops'] for x in doms for s in cfg['seeds_per_domain'][x])
    return dict(diff=round(sum(d) / len(d) / n_ev, 4), ci95=boot(d), p=signflip(d), p_opposite=signflip([-x for x in d]), better_same_worse=[sum(x > 0 for x in d), sum(x == 0 for x in d), sum(x < 0 for x in d)], total_ops_ratio=round(o(a) / o(b), 4), eval_ops_ratio=round(e(a) / e(b), 4))
def holm(ps):
    o = sorted(range(len(ps)), key=lambda i: ps[i]); r = [0] * len(ps); m = 0
    for k, i in enumerate(o): m = max(m, min(1, (len(ps) - k) * ps[i])); r[i] = m
    return r
STEPS = [('G1_DISCOVER_R1', 'G0_FROZEN_PLAIN'), ('G2_LAW_COMPILE_R2', 'G1_DISCOVER_R1'), ('G3_SOFT_EB_YIELD', 'G2_LAW_COMPILE_R2'), ('G4_META_CANON_MACROS', 'G3_SOFT_EB_YIELD'), ('G5_LONGITUDINAL_GOV', 'G4_META_CANON_MACROS'), ('G5_LONGITUDINAL_GOV', 'G2_LAW_COMPILE_R2'), ('G5_LONGITUDINAL_GOV', 'C_HANDWRITTEN'), ('G4_META_CANON_MACROS', 'C_HANDWRITTEN')]
res = dict(accounting=acc, domains={}, pooled_steps={})
for d in cfg['domains']:
    A = {a: dict(solve_rate=round(sum(M[d, s, a]['solved'] for s in cfg['seeds_per_domain'][d]) / 12 / n_ev, 4), false_positives=sum(M[d, s, a]['false_positives'] for s in cfg['seeds_per_domain'][d]), ops_per_task=round(sum(M[d, s, a]['actual_spent_ops_per_task'] for s in cfg['seeds_per_domain'][d]) / 12, 1), per_seed=[M[d, s, a]['solved'] for s in cfg['seeds_per_domain'][d]]) for a in cfg['arms']}
    H = []
    for h in cfg['primary_hypotheses']: H.append(dict(id=h['id'], sesoi=h['sesoi'], ops_cap=h['ops_cap'], **con([d], h['treatment'], h['control'])))
    for h, p in zip(H, holm([h['p'] for h in H])):
        h['p_holm'] = p; h['passes_frozen_rule'] = h['diff'] >= h['sesoi'] and p < .05 and h['total_ops_ratio'] <= h['ops_cap']
        h['passes_rule_in_their_auditor'] = h['diff'] >= h['sesoi'] and (p < .05 or (h['sesoi'] == 0 and h['diff'] >= 0)) and h['total_ops_ratio'] <= h['ops_cap']
    res['domains'][d] = dict(arms=A, primary=H, steps={f'{a} - {b}': con([d], a, b) for a, b in STEPS})
for a, b in STEPS: res['pooled_steps'][f'{a} - {b}'] = con(cfg['domains'], a, b)
for (k, v), p in zip(list(res['pooled_steps'].items())[:5], holm([v['p'] for v in list(res['pooled_steps'].values())[:5]])): v['p_holm_5_steps'] = p
json.dump(res, open(out, 'w'), indent=1)
if __name__ == '__main__':
    print(json.dumps(acc, indent=0)); 
    for d, x in res['domains'].items():
        print('\n' + d); [print(f'  {a:30s}{v["solve_rate"]:.4f} fp {v["false_positives"]:3d} ops {v["ops_per_task"]}') for a, v in x['arms'].items()]
        for h in x['primary']: print('  ', h['id'], h['diff'], h['ci95'], 'p', round(h['p'], 4), 'holm', round(h['p_holm'], 4), 'ops', h['total_ops_ratio'], h['better_same_worse'], 'FROZEN RULE', h['passes_frozen_rule'], '| their code', h['passes_rule_in_their_auditor'])
        for k, v in x['steps'].items(): print('     ', k, v['diff'], v['ci95'], 'p', round(v['p'], 4), 'ops', v['total_ops_ratio'])
    print('\nall three domains'); [print('  ', k, v['diff'], v['ci95'], 'p', round(v['p'], 5), v.get('p_holm_5_steps'), v['better_same_worse'], 'ops', v['total_ops_ratio']) for k, v in res['pooled_steps'].items()]
