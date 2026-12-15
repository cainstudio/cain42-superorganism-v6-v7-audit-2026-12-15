#!/usr/bin/env python3
"""Controls missing from V6, on V6's own seeds, tasks and unmodified engine. Development only.
Usage: v6_controls.py <v6 checkout> <published raw jsonl> <out jsonl>
Rebuilds G1, G2 and G3 exactly as V6 does and requires them to match the published rows before adding controls."""
import sys, json, random, collections
R, PUB, OUT = sys.argv[1:4]; sys.path[:0] = [R + '/v6_engine', R + '/governor', R + '/experiments']
import run_v6_multidomain as M
from v6_discovery_core import *
from v6_domains import *
pub = {(r['domain'], r['seed'], r['arm']): r for r in map(json.loads, open(PUB))}
B = M.CONFIG['budgets']; out = open(OUT, 'w'); bad = 0
cp = lambda l: V6Ledger(**{k: getattr(l, k) for k in l.__dataclass_fields__})
for dom in (StringCipherDSL(), BitvectorAlgebraDSL()):
    for seed in M.CONFIG['seeds_per_domain'][dom.name]:
        S = generate_domain_tasks(dom, seed=seed, n_train=10, n_dev=6, n_eval=24); tv = [x[0] for t in S['train'] for x, _ in t['train']]
        rg = random.Random(seed * 13 + 7); l1 = V6Ledger(); have = set()
        r1, _ = discover_single_inverses(dom, tv, rg, l1, [], None, have, budget_per_slot=380, stage='R1')
        l2 = cp(l1); laws = discover_algebraic_laws(dom, tv, rg, l2); st = rg.getstate(); h1 = set(have)
        r2, _ = discover_single_inverses(dom, tv, rg, l2, r1, laws, set(h1), budget_per_slot=380, stage='R2'); g2 = r1 + r2
        # same random draws, same laws, only the inherited inverses removed; then the same with twice the slot budget
        def noinh(b, inherit=False):
            q = random.Random(); q.setstate(st); l = cp(l2); l.invent_r2_ops = l.validate_r2_ops = 0; l.probe_ops = 0
            r, _ = discover_single_inverses(dom, tv, q, l, r1 if inherit else [], laws, set(h1), budget_per_slot=b, stage='R2'); return r, l.invent_r2_ops + l.validate_r2_ops
        ni, nio = noinh(380); ni2, ni2o = noinh(760); inh, io = noinh(380, True)
        l3 = cp(l2); use = {}; of = collections.Counter(); pf = collections.Counter()
        for tk in S['train'][:8]:
            sol, s = solve_v6(dom, tk['train'], (dom.primary_type,), regs=g2, laws=laws, budget=850, max_cost=5, reg_usage_out=use); l3.g3_profile_ops += s['ops']
            if sol is not None: of.update(extract_ast_ops(sol)); pf.update(extract_ast_pairs(sol))
        mac = synthesize_compositional_macros(dom, g2, tv, rg, l3, max_macros=3, preferred_pairs=[p for p, _ in pf.most_common(6)])
        yk = lambda r: ((use.get(r['id'], {'hits': 0})['hits'] + .1) / (use.get(r['id'], {'ops': 0})['ops'] + 10.), use.get(r['id'], {'hits': 0})['hits'])
        keep = [r for r in g2 if use.get(r['id'], {}).get('hits', 0) > 0 or r['vtype'] is None or r['round'] == 'R2'] or list(g2); keep.sort(key=yk, reverse=True)
        order = [o for o, _ in of.most_common()] or None; soft = sorted(g2, key=yk, reverse=True)
        hand = dom.handwritten_inverses(); names = {h['h_name'] for h in hand}
        # every exact inverse that any 4,000-op search finds, uncharged: what a careful author would supply
        hv = set(); full, _ = discover_single_inverses(dom, tv, random.Random(1), V6Ledger(), hand, laws, hv, budget_per_slot=4000, stage='R1')
        if dom.name.startswith('string'):
            ex = {r['h_name'] for r in full}
            for h, a in (('caesar', ('app', 'caesar', ('var', 0), ('app', 'neg_i', ('var', 1)))), ('enc_swap', ('app', 'swapcase', ('app', 'caesar', ('var', 0), ('app', 'neg_i', ('var', 1)))))):
                if h not in ex: full.append(dict(id='full:' + h, kind='single', h_name=h, slot=0, vtype='I', inv_ast=a))
        def ev(arm, regs, lw, od, disc, budget=1800, rnd=None):
            e = M.eval_split(dom, S['eval'], regs, lw, od, budget, 5, random.Random(rnd if rnd is not None else 0), rnd is not None)
            return dict(domain=dom.name, seed=seed, arm=arm, budget=budget, solved=e['solved'], n_eval=24, false_positives=e['false_positives'], mean_eval_ops=e['mean_eval_ops'], disc_ops=disc, total_ops_per_task=round(disc / 24 + e['mean_eval_ops'], 2))
        rows = [ev('G0_FROZEN_PLAIN', [], None, None, 0), ev('G1_EXACT_INV', r1, None, None, l1.total_discovery_ops), ev('G2_REC_LAWS', g2, laws, None, l2.total_discovery_ops), ev('G3_META_YIELD_PRUNED', keep + mac, laws, order, l3.total_discovery_ops), ev('C_HANDWRITTEN', hand, None, None, 0)]
        for r in rows:
            p = pub[(dom.name, seed, r['arm'])]; r['matches_published'] = (p['solved'], p['mean_eval_ops'], p['total_discovery_ops']) == (r['solved'], r['mean_eval_ops'], r['disc_ops']); bad += not r['matches_published']
        d3, d2 = l3.total_discovery_ops, l2.total_discovery_ops
        rows += [ev('HAND_LAWS', hand, laws, None, 0), ev('SUPPLIED_ALL', full, laws, None, 0), ev('SUPPLIED_ALL_ORDER', full, laws, order, 0),
                 ev('G2_LAWS_OFF', g2, None, None, d2), ev('G3_NO_PRUNE', soft + mac, laws, order, d3), ev('G3_NO_MACRO', keep, laws, order, d3), ev('G3_NO_ORDER', keep + mac, laws, None, d3), ev('G2_PLUS_ORDER', g2, laws, order, d3), ev('G2_SOFT_REGS', soft, laws, None, d3),
                 ev('NOINH_SAME_DRAWS', r1 + ni, laws, None, d2 - io + nio), ev('NOINH_2X_SLOT', r1 + ni2, laws, None, d2 - io + ni2o)]
        for b in (2400, 3200, 4800, 7200): rows += [ev('G0_FROZEN_PLAIN', [], None, None, 0, b), ev('C_HANDWRITTEN', hand, None, None, 0, b), ev('G1_EXACT_INV', r1, None, None, l1.total_discovery_ops, b), ev('G2_REC_LAWS', g2, laws, None, d2, b)]
        for q in range(5): rows.append(dict(ev('RANDOM_ORDER', [], None, None, 0, 1800, 1000 * seed + q), rep=q))
        meta = dict(domain=dom.name, seed=seed, arm='_META', r1=len(r1), r2=[r['h_name'] + ' = ' + r['inv_repr'] for r in r2], r2_used_inherited=sum(r['used_reg_in_synthesis'] for r in r2), r2_without_inheritance=[r['h_name'] for r in ni], r2_without_inheritance_2x=[r['h_name'] for r in ni2], ops_with=io, ops_without=nio, ops_without_2x=ni2o, n_full=len(full), one_primitive_inverses=sum(ast_size(r['inv_ast']) == 1 for r in g2), n_g2=len(g2), commutative_laws=len(laws.commutatives), replay_matches=[r['inv_repr'] for r in inh] == [r['inv_repr'] for r in r2])
        for r in rows + [meta]: out.write(json.dumps(r) + '\n')
        out.flush()
print('rebuilt arms that differ from the published rows:', bad, 'of 160')
