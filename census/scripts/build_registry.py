#!/usr/bin/env python3
"""Canonical registry. Every field is copied from a named public file or left null; nothing is inferred silently."""
import json, os, re, sys
C, OUT = sys.argv[1], sys.argv[2]; HQ = 'cain42-agi-rsi-superorganism-evidence-2026-12-14'
repos = {r['repo']: r for r in json.load(open('census/repo_census.json'))}
rows = json.load(open(f'{C}/{HQ}/EXPERIMENT_REGISTRY.json'))['rows']
def short(v, n=600):
    if v is None or v == '' or v == {} or v == []: return None
    s = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False); return s if len(s) <= n else s[:n] + ' [cut]'
def first(d, *ks):
    for k in ks:
        if d.get(k) not in (None, '', [], {}): return d[k]
def nseeds(v):
    if isinstance(v, int): return v if v < 5000 else None
    if isinstance(v, list): return len(v) if all(isinstance(x, (int, str)) for x in v) else None
    if isinstance(v, dict): return {k: nseeds(x) for k, x in v.items() if nseeds(x) is not None} or None
NUM = r'[+\-−]?\d*\.\d+'
CI = re.compile(r'[^\n|]{0,110}(?:95\s?%[^\n\[(]{0,18})?[\[(]\s*' + NUM + r'\s*(?:,|to|–|\.\.)\s*' + NUM + r'\s*[\])][^\n|]{0,40}'); P = re.compile(r'\bp(?:_?holm|1)?\s*(?:=|<|≤)\s*[\d.eE\-]+', re.I)
KLASS = {'PREREGISTERED RESULT': 'internal, preregistered, supported by its own rule', 'POSITIVE RESULT': 'internal, positive', 'PARTIAL RESULT': 'internal, partial', 'NOT SUPPORTED': 'internal, not supported', 'INFORMATIVE NULL': 'internal, null', 'DEVELOPMENT ONLY': 'development only', 'INTERNALLY REPRODUCED': 'internal, re-run by the project', 'VERIFIED INTEGRITY': 'integrity checked only', 'UNVERIFIED': 'unverified'}
NEXT = {'Recursive self-improvement (higher-order)': 'Repeat with an arm that has every supplied option switched on and a deeper-search arm at equal compute', 'Algorithm & primitive invention': 'Test on third-party tasks against hand-written equivalents at equal compute', 'Generational evolution': 'Compare with starting from the human default at equal compute', 'Cross-domain transfer': 'Test on families chosen by someone outside the project', 'Multi-agent intelligence': 'One process with the same total compute as the control'}
out = []
for r in rows:
    a, d, pj, pf = r['artifact'], None, {}, None
    if a.startswith('vault/'): repo, sub = HQ, a.rstrip('/')
    else:
        m = re.search(r'github\.com/cainstudio/([^/#?]+)(?:/(?:tree|blob)/[^/]+/(.+))?', a); repo, sub = (m.group(1), (m.group(2) or '').rstrip('/')) if m else (None, '')
    base = f'{C}/{repo}/{sub}' if repo else ''; txt = ''; src = None
    if os.path.isdir(base):
        fs = [os.path.relpath(os.path.join(x, f), base) for x, ds, ff in os.walk(base) if '.git' not in x for f in ff if os.path.relpath(x, base).count('/') < 2]
        ps = sorted((f for f in fs if 'PREREG' in os.path.basename(f).upper() and f.endswith('.json') and not re.search('TSA|SUPERS|timestamp', f)), key=lambda f: (f.count('/'), f))
        if repo == HQ or len(ps) == 1:
            for f in ps:
                try: j = json.load(open(f'{base}/{f}'))
                except Exception: continue
                if isinstance(j, dict) and (first(j, 'question', 'hypotheses', 'arms', 'endpoints', 'primary_endpoint')): pj, pf = j, f; break
        rp = [f for f in fs if f == r.get('verdict_source')] or sorted(f for f in fs if f.upper().endswith('REPORT.MD'))[:1] or [f for f in fs if f == 'README.md']
        if rp: src = rp[0]; txt = open(f'{base}/{src}', errors='replace').read()
    smp = pj.get('sample') if isinstance(pj.get('sample'), dict) else {}
    sd = first(pj, 'test_seeds', 'held_seeds', 'seeds', 'n_seeds') or smp.get('seeds')
    out.append(dict(experiment_id=r['id'], title=r['title'], repository=f'https://github.com/cainstudio/{repo}' if repo else a, path=sub or None, commit=repos.get(repo, {}).get('commit'), date=r['date'], category=r['category'],
        research_question=short(first(pj, 'question', 'motivation')), hypothesis=short(first(pj, 'hypotheses', 'prediction')), experimental_design=short(first(pj, 'design', 'mechanism', 'decision', 'decision_rule')), baselines_and_arms=short(first(pj, 'arms')), seeds=nseeds(sd), dataset=short(first(pj, 'tasks', 'protected', 'family', 'families', 'domains', 'sample'), 300),
        compute=short(first(pj, 'compute_accounting', 'compute_policy', 'compute_limit', 'compute_limits', 'budgets', 'compute_ceiling'), 300), primary_endpoint=short(first(pj, 'primary_endpoint', 'primary_endpoints', 'primary', 'endpoints'), 400), primary_outcome=r['verdict'], outcome_detail=r['verdict_detail'],
        confidence_intervals_quoted=[x.strip() for x in dict.fromkeys(m.group(0) for m in CI.finditer(txt))][:4] or None, p_values_quoted=list(dict.fromkeys(P.findall(txt)))[:4] or None,
        verification_status=dict(own_offline_verifier=r['offline_verifier'] or None, result_in_internal_audit=r['audit_verifier_result'], preregistration_files=r['preregistration_files'], rfc3161_timestamps=r['rfc3161_timestamps'], external=0),
        limitations='Internal study by one project; not independently replicated.' + ('' if r['audit_verifier_result'].startswith('PASS') else ' Its verifier did not give a stand-alone pass in the internal audit.'), negative=r['direction'] in ('negative', 'null') or r['audit_status'] in ('NOT SUPPORTED', 'INFORMATIVE NULL'), direction=r['direction'],
        current_classification=KLASS.get(r['audit_status'], r['audit_status']), next_unresolved_experiment=NEXT.get(r['category']), sources=dict(preregistration=pf, report=src, registry='EXPERIMENT_REGISTRY.json')))
G = 'https://github.com/cainstudio/'
def man(i, t, repo, path, date, cat, q, hyp, des, arms, seeds, data, comp, end, res, ci, p, ver, lim, neg, cls, nxt):
    out.append(dict(experiment_id=i, title=t, repository=G + repo, path=path, commit=repos.get(repo, {}).get('commit'), date=date, category=cat, research_question=q, hypothesis=hyp, experimental_design=des, baselines_and_arms=arms, seeds=seeds, dataset=data, compute=comp, primary_endpoint=end, primary_outcome=res, outcome_detail=None, confidence_intervals_quoted=ci, p_values_quoted=p, verification_status=ver, limitations=lim, negative=neg, direction='negative' if neg else 'mixed', current_classification=cls, next_unresolved_experiment=nxt, sources=dict(preregistration=None, report='read in full for this census', registry=None)))
S = 'Recursive self-improvement (higher-order)'
man('KSR-143R', 'Corrected equal-compute control for KSR-81R', HQ, 'corrections-2026-12-15', '2026-12-15', S, 'Does KSR-81R beat a frozen improver when the library is kept?', 'Recursive beats frozen by 0.05 at equal compute', 'Paired fresh seeds', 'recursive; frozen improver; frozen improver with 1.162x compute', 40, 'KSR-81R constructed tasks', '1.001x and 1.162x', 'Difference in solve rate', 'NO_SECOND_ORDER_GAIN_AT_EQUAL_COMPUTE: +0.0433', ['[+0.0208, +0.0659] at 1.001x', '[-0.0325, +0.0191] at 1.162x'], None, dict(external=0), 'Internal; constructed tasks', True, 'internal, not supported', 'Third-party tasks with measured headroom (done: ASCENT-1)')
man('IGNITION-1-v1', 'Does a self-improved improver improve better? First pilot', HQ, 'leadership-2026-12-15/ignition1', '2026-12-15', S, 'Does the last improver beat the first?', None, 'Pilot', 'self-improved; original; random; human', 24, 'Constructed optimisation families', 'Equal-cost check failed', 'Score 0 to 1', '+0.161 over a weak start; loses to the human design by 0.048', ['[0.109, 0.213]', '[-0.079, -0.022]'], None, dict(external=0), 'Pilot; its own cost check failed', False, 'development only', 'See v2')
man('IGNITION-1-v2', 'Second pilot with corrected controls', HQ, 'leadership-2026-12-15/ignition1/v2', '2026-12-15', S, 'Do improvements of the improver compound?', None, 'Pilot', 'as v1 plus undo-one-edit control', 40, 'Constructed optimisation families', 'Spread 1.75%', 'Score 0 to 1', 'One step +0.217; compounding +0.001', ['[+0.190, +0.243]', '[-0.021, +0.029]'], None, dict(external=0), 'Almost no headroom left after the first step', True, 'development only', 'A task with headroom shown first (done: ASCENT-1)')
man('DISCOP-1', 'Autonomous operator discovery pilot', 'cain42-discop1-qualification', None, '2026-12-15', 'Algorithm & primitive invention', 'Can the system invent useful search operators?', None, '20-arm matrix', 'plain; hand-written; random; library learning', 24, 'BIG-bench list functions, 1D-ARC', 'Failed equal compute', 'Solve rate', 'Gates: A, B, C, H partial; D, F failed; E, G not started', None, None, dict(external=0), 'Inexact operators admitted', False, 'development only', 'See DISCOP-2')
man('DISCOP-2', 'Exactness-screened inverse synthesis with one recursive round', 'cain42-discop2-successor-qualification', None, '2026-12-15', 'Algorithm & primitive invention', 'Does screening and one recursive round help?', None, 'Frozen 14-arm validation', 'plain; hand-written; random operators; no-inheritance; nonrecursive', 12, 'BIG-bench list functions, 1D-ARC', '0.923x plain; 0.997x hand-written', 'Solve rate and exact inverses found', '+0.096 over plain; +0.005 over hand-written; +1.9 inverses from recursion with no task gain', ['[+0.0637, +0.1328] vs plain', '[-0.0174, +0.0274] vs hand-written'], ['p=0.0004', 'p=0.94'], dict(external=0), 'Same tasks used in development; compute-matched control searched 12 inventories, not deeper task search', False, 'internal, partial', 'Equal-compute test against deeper search (done: ASCENT-1)')
if os.path.exists('census/ascent_rows.json'): out += json.load(open('census/ascent_rows.json'))
F = ['research_question', 'hypothesis', 'experimental_design', 'baselines_and_arms', 'seeds', 'dataset', 'compute', 'primary_endpoint', 'confidence_intervals_quoted', 'p_values_quoted']
cov = {f: sum(x[f] is not None for x in out) for f in F}
json.dump(dict(schema='cain42.v6.canonical_registry.v1', as_of='2026-12-15', status='AGI: NOT ESTABLISHED; RSI: EXPERIMENTAL; LEVEL E: NOT ESTABLISHED; independent external scientific replications: 0',
    how_to_read='Fields come from each study\'s own public files. null means no value was found in a structured form, not that none exists. Quoted intervals and p-values were extracted automatically from report text and may include secondary results. next_unresolved_experiment is this census\'s suggestion by category.', studies=len(out), field_coverage=cov, rows=out,
    repositories=[dict(repo=r['repo'], url=r['url'], commit=r['commit'], commit_date=r['commit_date'], files=r['files'], study_ids=r['study_ids'], verdict_tokens=r['verdict_tokens'][:6], evidence=r['kinds'], manifests=r['manifest_check'], status_line=r['status_line']) for r in repos.values()]), open(OUT, 'w'), ensure_ascii=False, indent=0)
print(len(out), cov)
