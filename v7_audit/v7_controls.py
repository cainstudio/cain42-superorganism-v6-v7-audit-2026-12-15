#!/usr/bin/env python3
"""Controls missing from V7, on V7's own seeds and tasks with its unmodified engine. Development only.
Usage: v7_controls.py <engine dir> <V6 core dir> <published raw jsonl> <out jsonl>"""
import sys, json, random, collections, importlib.util
E, V6D, PUB, OUT = sys.argv[1:5]; sys.path.insert(0, E)
import run_v7_evolution as M
from v7_discovery_core import *
from v7_domains import *
from v7_organism import deterministic_seed as ds
sp = importlib.util.spec_from_file_location('v6core', V6D + '/v6_discovery_core.py'); V6 = importlib.util.module_from_spec(sp); sys.modules['v6core'] = V6; sp.loader.exec_module(V6)
pub = {(r['domain'], r['seed'], r['arm']): r for r in map(json.loads, open(PUB))}; B = M.CONFIG['budgets']; N = M.CONFIG['tasks_per_seed']; out = open(OUT, 'w'); bad = tot = 0
for dom in (StringCipherDSL(), BitvectorAlgebraDSL(), GraphStateDSL()):
    for seed in M.CONFIG['seeds_per_domain'][dom.name]:
        S = generate_domain_tasks(dom, seed=seed, n_train=N['train'], n_dev=N['dev_check'], n_eval=N['heldout_eval']); tv = [x[0] for t in S['train'] for x, _ in t['train']]; T = (dom.primary_type,)
        def ev(arm, regs, laws, order, disc, cap=45, budget=1700):
            e = M.eval_split(dom, S['eval'], regs, laws, order, budget, 5, cap, random.Random(0)); return dict(domain=dom.name, seed=seed, arm=arm, budget=budget, solved=e['solved'], n_eval=36, false_positives=e['false_positives'], mean_eval_ops=e['mean_eval_ops'], disc_ops=disc, ops_per_task=round(disc / 36 + e['mean_eval_ops'], 2))
        rg = random.Random(ds(seed, 'G2')); l2 = V7Ledger(); have = set(); laws, comp = discover_laws_and_compile_inverses(dom, tv, rg, l2, have, compile_inverses=True); st = rg.getstate(); h0 = set(have); mid = l2.clone()
        r2, _ = discover_single_inverses_v7(dom, tv, rg, l2, comp, laws, have, budget_per_slot=B['r2_slot_budget'], stage='R2', use_planner=True); g2 = comp + r2
        q = random.Random(); q.setstate(st); ln = mid.clone(); rn, _ = discover_single_inverses_v7(dom, tv, q, ln, [], laws, set(h0), budget_per_slot=B['r2_slot_budget'], stage='R2', use_planner=True)   # only the inherited inverses are removed
        l3 = l2.clone(); use = {}; of = collections.Counter(); pf = collections.Counter(); rs = ts = 0
        for t in S['train'][:B['g3_micro_probe_tasks']]:
            s, i = solve_v7(dom, t['train'], T, regs=g2, laws=laws, budget=B['g3_micro_probe_budget'], max_cost=5, reg_usage_out=use); l3.g3_profile_ops += i['ops']
            if s is not None: ts += 1; rs += bool(i['reg']); of.update(extract_ast_ops(s)); pf.update(extract_ast_pairs(s))
        g3 = soft_eb_rank_regs(g2, use, alpha=.5, beta=50.); order = [o for o, _ in of.most_common()] or None
        l4 = l3.clone(); mac = synthesize_canonical_macros_v7(dom, g2, laws, tv, random.Random(ds(seed, 'G4')), l4, preferred_pairs=[p for p, _ in pf.most_common(6)], max_macros=3); ra = rs / ts if ts else .5; cap = 52 if ra >= .7 else 45 if ra >= .4 else 35
        rows = [ev('G0_FROZEN_PLAIN', [], None, None, 0), ev('G2_LAW_COMPILE_R2', g2, laws, None, l2.total_discovery_ops), ev('G3_SOFT_EB_YIELD', g3, laws, order, l3.total_discovery_ops), ev('G4_META_CANON_MACROS', g3 + mac, laws, order, l4.total_discovery_ops, cap), ev('C_HANDWRITTEN', dom.handwritten_inverses(), None, None, 0)]
        for r in rows: p = pub[dom.name, seed, r['arm']]; r['matches_published'] = (p['solved'], p['mean_eval_ops'], p['total_discovery_ops']) == (r['solved'], r['mean_eval_ops'], r['disc_ops']); bad += not r['matches_published']; tot += 1
        # V6's real G3: V6's own discovery, laws, solver, hard pruning and macros
        vr = random.Random(seed * 13 + 7); vl = V6.V6Ledger(); vh = set(); a1, _ = V6.discover_single_inverses(dom, tv, vr, vl, [], None, vh, budget_per_slot=380); vw = V6.discover_algebraic_laws(dom, tv, vr, vl); a2, _ = V6.discover_single_inverses(dom, tv, vr, vl, a1, vw, vh, budget_per_slot=380, stage='R2'); a = a1 + a2; vg2 = vl.total_discovery_ops
        vu = {}; vo = collections.Counter(); vp = collections.Counter()
        for t in S['train'][:8]:
            s, i = V6.solve_v6(dom, t['train'], T, regs=a, laws=vw, budget=850, max_cost=5, reg_usage_out=vu); vl.g3_profile_ops += i['ops']
            if s is not None: vo.update(extract_ast_ops(s)); vp.update(extract_ast_pairs(s))
        vm = V6.synthesize_compositional_macros(dom, a, tv, vr, vl, max_macros=3, preferred_pairs=[p for p, _ in vp.most_common(6)]); z = {'hits': 0, 'ops': 0}; yk = lambda r: ((vu.get(r['id'], z)['hits'] + .1) / (vu.get(r['id'], z)['ops'] + 10.), vu.get(r['id'], z)['hits'])
        k = sorted([r for r in a if vu.get(r['id'], z)['hits'] or r['vtype'] is None or r['round'] == 'R2'] or a, key=yk, reverse=True)
        def ev6(arm, regs, laws, order, disc):
            m = {o.name: o for o in dom.ops()}; n = o = 0
            for t in S['eval']: s, i = V6.solve_v6(dom, t['train'], T, regs=regs, laws=laws, op_order=order, budget=1700, max_cost=5); o += i['ops']; n += s is not None and all(dom.eq(V6.eval_ast(s, x, m, dom)[0], y) for x, y in t['test'])
            return dict(domain=dom.name, seed=seed, arm=arm, budget=1700, solved=n, n_eval=36, mean_eval_ops=round(o / 36, 2), disc_ops=disc, ops_per_task=round((o + disc) / 36, 2))
        rows += [ev6('V6_REAL_G2', a, vw, None, vg2), ev6('V6_REAL_G3', k + vm, vw, [o for o, _ in vo.most_common()] or None, vl.total_discovery_ops)]
        # every exact inverse, supplied and switched on from the start, uncharged
        hv = set(); l = V7Ledger(); wl, cf = discover_laws_and_compile_inverses(dom, tv, random.Random(1), l, hv, compile_inverses=True); cf2, _ = discover_single_inverses_v7(dom, tv, random.Random(1), l, cf, wl, hv, budget_per_slot=4000, stage='R2', use_planner=False); full = cf + cf2
        rows += [ev('G2_WITHOUT_INHERITED_INVERSES', comp + rn, laws, None, ln.total_discovery_ops), ev('G4_WITHOUT_MACROS', g3, laws, order, l3.total_discovery_ops, cap), ev('SUPPLIED_ALL', full, wl, None, 0), ev('SUPPLIED_ALL_ORDER', full, wl, order, l3.g3_profile_ops), ev('HAND_LAWS', dom.handwritten_inverses(), laws, None, 0)]
        for b in (2300, 3000): rows += [ev('C_HANDWRITTEN', dom.handwritten_inverses(), None, None, 0, budget=b), ev('G2_LAW_COMPILE_R2', g2, laws, None, l2.total_discovery_ops, budget=b), ev('G3_SOFT_EB_YIELD', g3, laws, order, l3.total_discovery_ops, budget=b)]
        rows.append(dict(domain=dom.name, seed=seed, arm='_META', r2=[r['h_name'] + ' = ' + r['inv_repr'] for r in r2], r2_used_inherited=sum(r['used_reg_in_synthesis'] for r in r2), r2_without=[r['h_name'] for r in rn], n_law_compiled=len(comp), n_g2=len(g2), one_operator_inverses=sum(ast_size(r['inv_ast']) == 1 for r in g2), n_full=len(full), macros=[m['id'] for m in mac], cap=cap))
        for r in rows: out.write(json.dumps(r) + '\n')
        out.flush()
print('rebuilt arms that differ from the published rows:', bad, 'of', tot)
