"""Recomputes every V6 contrast p-value from integer counts. Usage: exact_pvalues_v6.py <v6 checkout> <out.json>"""
import sys, json, collections
D, O = sys.argv[1:3]; S = json.load(open(D + '/experiments/V6_STATISTICS.json')); M = {(r['domain'], r['seed'], r['arm']): r for r in map(json.loads, open(D + '/experiments/v6_multidomain_raw.jsonl'))}; out = []
def p1(d):
    c = collections.Counter({0: 1})
    for x in d:
        n = collections.Counter()
        for s, k in c.items(): n[s + x] += k; n[s - x] += k
        c = n
    return sum(k for s, k in c.items() if s >= sum(d)) / 2 ** len(d)
for dom, x in S['domains'].items():
    new = [p1([M[dom, s, c['treatment']]['solved'] - M[dom, s, c['control']]['solved'] for s in x['seeds']]) for c in x['contrasts']]; pr = [i for i, c in enumerate(x['contrasts']) if c['primary']]; h = {}; m = 0
    for k, i in enumerate(sorted(pr, key=lambda i: new[i])): m = max(m, min(1, (len(pr) - k) * new[i])); h[i] = m
    for i, c in enumerate(x['contrasts']): out.append(dict(domain=dom, contrast=c['id'], diff=c['mean_diff'], published_p=c['perm_p1'], exact_p=new[i], published_holm=c['holm_p1'], exact_holm=h.get(i), published_pass=c['pass_effect_and_ops'], exact_pass=(c['mean_diff'] >= c['sesoi'] and h[i] < .05 and c['actual_spent_ops_ratio'] <= c['ops_ratio_cap']) if i in h else None))
json.dump(out, open(O, 'w'), indent=1)
for r in out: print(r['domain'][:6], r['contrast'], r['diff'], 'p', r['published_p'], '->', round(r['exact_p'], 5), 'holm', r['published_holm'], '->', r['exact_holm'] and round(r['exact_holm'], 4), r['published_pass'], r['exact_pass'])
