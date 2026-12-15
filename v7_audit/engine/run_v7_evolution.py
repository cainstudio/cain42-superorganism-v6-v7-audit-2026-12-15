#!/usr/bin/env python3
"""CAIN-42 Superorganism V7 — Preregistered G0..G5 Longitudinal & V6-Comparison Runner (Sections 6, 7, 9, 12).

Runs strictly on 3 synthetic development domains (StringCipherDSL, BitvectorAlgebraDSL,
and brand-new GraphStateDSL). ZERO protected SyGuS or SRBench datasets accessed.
Enforces:
  - 1 worker, swap-aware V7ResourceGovernor, streaming JSONL flush, atomic checkpoints, gc.collect().
  - Process-independent deterministic SHA-256 RNG seeding (fixes V6's PYTHONHASHSEED bug!).
  - 100% itemized actual spent-ops accounting (zero hidden costs).
  - Pre-launch frozen preregistration manifest before execution.
"""
from __future__ import annotations

import collections
import gc
import hashlib
import json
import pathlib
import random
import sys
import time
from datetime import datetime, timezone
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent      # only line changed from the published V7 runner
sys.path.insert(0, str(ROOT / "v7_engine"))
sys.path.insert(0, str(ROOT / "governor"))

from v7_discovery_core import (
    AlgebraicLaws,
    V7Ledger,
    discover_laws_and_compile_inverses,
    discover_single_inverses_v7,
    eval_ast,
    extract_ast_ops,
    extract_ast_pairs,
    soft_eb_rank_regs,
    solve_v7,
    synthesize_canonical_macros_v7,
)
from v7_domains import BitvectorAlgebraDSL, DomainDSL, GraphStateDSL, StringCipherDSL, generate_domain_tasks
from v7_organism import V7LineageCurator, V7QuorumAuthority, canonical_json, deterministic_seed, sha256_hex
from v7_resource_governor import V7ResourceGovernor

ARMS = [
    "G0_FROZEN_PLAIN",
    "G1_DISCOVER_R1",
    "G2_LAW_COMPILE_R2",
    "G3_SOFT_EB_YIELD",
    "G4_META_CANON_MACROS",
    "G5_LONGITUDINAL_GOV",
    "V6_FROZEN_G3_HARDPRUNE",
    "C_HANDWRITTEN",
    "C_COMPUTE_MATCHED_NONREC",
    "C_RANDOM_SEARCH",
    "C_NO_INHERITANCE",
    "C_INHERITANCE_ONLY",
    "C_RESET_MEMORY",
    "C_FIXED_SCHEDULE_NO_PLANNER",
]

CONFIG = {
    "schema": "cain42.v7_preregistration.v1",
    "experiment_id": "V7-G0-G5-LONGITUDINAL-3DOMAIN-DEV-2026-12-15",
    "scope": "DEVELOPMENT_AND_VALIDATION_ONLY (zero protected SyGuS/SRBench access)",
    "v6_baseline_commit": "15540aabd6095b527649ea3633949192a5e8e174",
    "domains": ["string_cipher_dev", "bitvector_algebra_dev", "graph_state_dev"],
    "seeds_per_domain": {
        "string_cipher_dev": list(range(7101, 7113)),
        "bitvector_algebra_dev": list(range(7201, 7213)),
        "graph_state_dev": list(range(7301, 7313)),
    },
    "tasks_per_seed": {"train": 8, "dev_check": 6, "heldout_eval": 36},
    "budgets": {
        "r1_slot_budget": 320,
        "r2_slot_budget": 360,
        "nonrec_slot_budget": 680,
        "g3_micro_probe_tasks": 4,
        "g3_micro_probe_budget": 750,
        "v6_hardprune_probe_tasks": 8,
        "v6_hardprune_probe_budget": 850,
        "g5_diag_budget": 800,
        "eval_task_budget": 1700,
        "eval_max_cost": 5,
    },
    "arms": ARMS,
    "primary_hypotheses": [
        {"id": "H1_V7_vs_G0", "treatment": "G4_META_CANON_MACROS", "control": "G0_FROZEN_PLAIN", "sesoi": 0.10, "ops_cap": 1.00},
        {"id": "H2_V7_G3_vs_V6_G3", "treatment": "G3_SOFT_EB_YIELD", "control": "V6_FROZEN_G3_HARDPRUNE", "sesoi": 0.00, "ops_cap": 1.00, "note": "V7 fixes V6 hard-pruning regression & profiling overhead"},
        {"id": "H3_V7_G4_vs_G1", "treatment": "G4_META_CANON_MACROS", "control": "G1_DISCOVER_R1", "sesoi": 0.02, "ops_cap": 1.05},
        {"id": "H4_V7_G4_vs_HAND", "treatment": "G4_META_CANON_MACROS", "control": "C_HANDWRITTEN", "sesoi": 0.02, "ops_cap": 1.15},
        {"id": "H5_V7_G4_vs_NONREC", "treatment": "G4_META_CANON_MACROS", "control": "C_COMPUTE_MATCHED_NONREC", "sesoi": 0.02, "ops_cap": 1.05},
        {"id": "H6_V7_G2_vs_NO_INHERIT", "treatment": "G2_LAW_COMPILE_R2", "control": "C_NO_INHERITANCE", "sesoi": 0.00, "ops_cap": 1.00},
    ],
    "multiple_comparison_correction": "Holm-Bonferroni across H1..H6 per domain (exact 2^12 = 4,096 paired sign-flip permutations)",
    "max_workers": 1,
}


def sha256_file(p: pathlib.Path) -> str:
    h = hashlib.sha256()
    h.update(p.read_bytes())
    return h.hexdigest()


def freeze_preregistration() -> pathlib.Path:
    exp_dir = ROOT / "experiments"
    exp_dir.mkdir(parents=True, exist_ok=True)
    src_files = [
        ROOT / "v7_engine" / "v7_organism.py",
        ROOT / "v7_engine" / "v7_discovery_core.py",
        ROOT / "v7_engine" / "v7_domains.py",
        ROOT / "governor" / "v7_resource_governor.py",
        pathlib.Path(__file__).resolve(),
    ]
    frozen = {
        "frozen_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "config": CONFIG,
        "source_sha256": {str(p.relative_to(ROOT)): sha256_file(p) for p in src_files},
    }
    out = exp_dir / "V7_PREREGISTRATION_FROZEN.json"
    out.write_text(json.dumps(frozen, indent=2) + "\n")
    (exp_dir / "V7_PREREGISTRATION_FROZEN.sha256").write_text(f"{sha256_file(out)}  V7_PREREGISTRATION_FROZEN.json\n")
    return out


def eval_split(
    domain: DomainDSL,
    tasks: list[dict[str, Any]],
    regs: list[dict[str, Any]],
    laws: AlgebraicLaws | None,
    op_order: list[str] | None,
    budget: int,
    max_cost: int,
    reg_cap_pct: int,
    rng: random.Random,
    randomize_ops: bool = False,
    online_yield_refine: bool = False,
) -> dict[str, Any]:
    op_map = {o.name: o for o in domain.ops()}
    cur_regs = list(regs)
    cur_order = list(op_order) if op_order else None
    online_usage: dict[str, dict[str, int]] = {}
    online_op_freq: collections.Counter[str] = collections.Counter()

    solved = found = fp = total_ops = total_pruned = reg_hits = macro_hits = 0
    for idx_t, tk in enumerate(tasks):
        sol, st = solve_v7(
            domain, tk["train"], (domain.primary_type,),
            regs=cur_regs, laws=laws, op_order=cur_order,
            budget=budget, max_cost=max_cost, reg_cap_pct=reg_cap_pct,
            rng=rng, randomize_ops=randomize_ops,
            reg_usage_out=online_usage if online_yield_refine else None,
        )
        total_ops += st["ops"]
        total_pruned += st["pruned_by_laws"]
        if sol is not None:
            found += 1
            assert all(domain.eq(eval_ast(sol, a, op_map, domain)[0], b) for a, b in tk["train"]), "unsound train"
            if all(domain.eq(eval_ast(sol, a, op_map, domain)[0], b) for a, b in tk["test"]):
                solved += 1
                if st["reg"]:
                    reg_hits += 1
                if any(u.startswith("macro2:") for u in st.get("used_regs", [])):
                    macro_hits += 1
            else:
                fp += 1
            if online_yield_refine:
                for nm in extract_ast_ops(sol):
                    online_op_freq[nm] += 1
        # G5 zero-overhead online yield refinement every 12 tasks (strictly from train-sound solutions only!)
        if online_yield_refine and (idx_t + 1) % 12 == 0 and cur_regs:
            cur_regs = soft_eb_rank_regs(cur_regs, online_usage, alpha=0.5, beta=50.0)
            if online_op_freq:
                cur_order = [o for o, _ in online_op_freq.most_common()]

    n = len(tasks)
    return {
        "n_tasks": n,
        "solved": solved,
        "solve_rate": round(solved / n, 6) if n else 0.0,
        "found": found,
        "false_positives": fp,
        "total_eval_ops": total_ops,
        "mean_eval_ops": round(total_ops / n, 2) if n else 0.0,
        "pruned_by_laws": total_pruned,
        "solved_via_reg": reg_hits,
        "solved_via_macro2": macro_hits,
    }


def state_digest_of(regs: list[dict[str, Any]], laws: AlgebraicLaws | None, op_order: list[str] | None, cap: int) -> str:
    obj = {
        "reg_ids": [r["id"] for r in regs],
        "n_laws": laws.count() if laws else 0,
        "op_order": op_order or [],
        "cap": cap,
    }
    return sha256_hex(canonical_json(obj))


def run_seed(domain: DomainDSL, seed: int) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    B = CONFIG["budgets"]
    splits = generate_domain_tasks(
        domain, seed=seed,
        n_train=CONFIG["tasks_per_seed"]["train"],
        n_dev=CONFIG["tasks_per_seed"]["dev_check"],
        n_eval=CONFIG["tasks_per_seed"]["heldout_eval"],
    )
    train_vals = [x[0] for t in splits["train"] for x, _ in t["train"]]
    n_eval = len(splits["eval"])

    # --- G1: 1st-gen exact inverses via 2-stage adversarial falsifier (no laws yet) ---
    rng_g1 = random.Random(deterministic_seed(seed, "G1"))
    led_g1 = V7Ledger()
    have_g1: set[tuple[str, int]] = set()
    r1_regs, _ = discover_single_inverses_v7(
        domain, train_vals, rng_g1, led_g1, [], None, have_g1,
        budget_per_slot=B["r1_slot_budget"], stage="R1", use_planner=True,
    )

    # --- G2: Law-to-Inverse Compilation + Algebraic AST Pruning + Recursive R2 synthesis ---
    # Notice: G2 runs fast Law-to-Inverse FIRST on a fresh slot set (so its ledger reflects the
    # true V7 law-first discovery pipeline!), then inherits G1 + law-compiled inverses into R2!
    rng_g2 = random.Random(deterministic_seed(seed, "G2"))
    led_g2 = V7Ledger()
    have_g2: set[tuple[str, int]] = set()
    laws_g2, law_compiled = discover_laws_and_compile_inverses(
        domain, train_vals, rng_g2, led_g2, have_g2, compile_inverses=True,
    )
    r2_regs, _ = discover_single_inverses_v7(
        domain, train_vals, rng_g2, led_g2, law_compiled, laws_g2, have_g2,
        budget_per_slot=B["r2_slot_budget"], stage="R2", use_planner=True,
    )
    g2_regs = list(law_compiled) + list(r2_regs)
    g2_r2_used_reg = sum(1 for r in r2_regs if r["used_reg_in_synthesis"])

    # --- G3: Soft Empirical-Bayes Causal Yield Re-Ranking (lean 4-task micro-probe, ZERO hard drops!) ---
    led_g3 = led_g2.clone()
    usage_g3: dict[str, dict[str, int]] = {}
    op_freq_g3: collections.Counter[str] = collections.Counter()
    pair_freq_g3: collections.Counter[tuple[str, str]] = collections.Counter()
    g3_reg_solves = 0
    g3_total_solves = 0
    for tk in splits["train"][: B["g3_micro_probe_tasks"]]:
        sol, st = solve_v7(
            domain, tk["train"], (domain.primary_type,),
            regs=g2_regs, laws=laws_g2, budget=B["g3_micro_probe_budget"], max_cost=5,
            reg_usage_out=usage_g3,
        )
        led_g3.g3_profile_ops += st["ops"]
        if sol is not None:
            g3_total_solves += 1
            if st["reg"]:
                g3_reg_solves += 1
            for nm in extract_ast_ops(sol):
                op_freq_g3[nm] += 1
            for pr in extract_ast_pairs(sol):
                pair_freq_g3[pr] += 1

    g3_regs = soft_eb_rank_regs(g2_regs, usage_g3, alpha=0.5, beta=50.0)
    g3_op_order = [o for o, _ in op_freq_g3.most_common()] if op_freq_g3 else None

    # --- G4: Law-Canonical 2-Step Compositional Macros + Adaptive Regression Cap ---
    rng_g4 = random.Random(deterministic_seed(seed, "G4"))
    led_g4 = led_g3.clone()
    top_pairs = [p for p, _ in pair_freq_g3.most_common(6)]
    g4_macros = synthesize_canonical_macros_v7(
        domain, g2_regs, laws_g2, train_vals, rng_g4, led_g4, preferred_pairs=top_pairs, max_macros=3,
    )
    # Adaptive goal-regression cap based on observed G3 regression hit ratio
    reg_ratio = (g3_reg_solves / g3_total_solves) if g3_total_solves else 0.5
    g4_reg_cap = 52 if reg_ratio >= 0.70 else (45 if reg_ratio >= 0.40 else 35)
    g4_regs = g3_regs + g4_macros

    # --- G5: Longitudinal Governed Self-Diagnosis & Verified Rollback across G2..G4 ---
    led_g5 = led_g4.clone()
    dev_g2 = eval_split(domain, splits["dev"], g2_regs, laws_g2, None, B["g5_diag_budget"], 5, 45, random.Random(deterministic_seed(seed, "devG2")))
    dev_g3 = eval_split(domain, splits["dev"], g3_regs, laws_g2, g3_op_order, B["g5_diag_budget"], 5, 45, random.Random(deterministic_seed(seed, "devG3")))
    dev_g4 = eval_split(domain, splits["dev"], g4_regs, laws_g2, g3_op_order, B["g5_diag_budget"], 5, g4_reg_cap, random.Random(deterministic_seed(seed, "devG4")))
    led_g5.g5_diag_ops += dev_g2["total_eval_ops"] + dev_g3["total_eval_ops"] + dev_g4["total_eval_ops"]

    # Elect best non-regressive generation on internal dev-check fold (tie-break: lower ops)
    cands_g5 = [
        ("G2", dev_g2, g2_regs, None, 45),
        ("G3", dev_g3, g3_regs, g3_op_order, 45),
        ("G4", dev_g4, g4_regs, g3_op_order, g4_reg_cap),
    ]
    best_name, best_dev, g5_regs, g5_order, g5_cap = max(
        cands_g5, key=lambda x: (x[1]["solved"], -x[1]["total_eval_ops"])
    )
    g5_rolled_back = best_name != "G4"

    # Hash-chained LineageCurator across G0 -> G5 with verified rollback if G4 regressed
    curator = V7LineageCurator()
    d_g0 = state_digest_of([], None, None, 45)
    d_g1 = state_digest_of(r1_regs, None, None, 45)
    d_g2 = state_digest_of(g2_regs, laws_g2, None, 45)
    d_g3 = state_digest_of(g3_regs, laws_g2, g3_op_order, 45)
    d_g4 = state_digest_of(g4_regs, laws_g2, g3_op_order, g4_reg_cap)
    d_g5 = state_digest_of(g5_regs, laws_g2, g5_order, g5_cap)

    curator.append_generation("G0", None, "ADMITTED", d_g0, True, {"inverses": 0})
    curator.append_generation("G1", "G0", "ADMITTED", d_g1, True, {"r1_inverses": len(r1_regs), "disc_ops": led_g1.total_discovery_ops})
    curator.append_generation("G2", "G1", "ADMITTED", d_g2, True, {"law_compiled": len(law_compiled), "r2_inverses": len(r2_regs), "laws": laws_g2.count(), "dev_solved": dev_g2["solved"]})
    curator.append_generation("G3", "G2", "ADMITTED", d_g3, True, {"soft_eb_regs": len(g3_regs), "dev_solved": dev_g3["solved"]})
    curator.append_generation("G4", "G3", "ADMITTED" if not g5_rolled_back else "ROLLED_BACK", d_g4, True, {"macros": len(g4_macros), "reg_cap": g4_reg_cap, "dev_solved": dev_g4["solved"]})
    rollback_note = "NONE"
    if g5_rolled_back:
        rb_ok, rollback_note = curator.execute_verified_rollback("G4", best_name, d_g5)
        assert rb_ok, rollback_note
    curator.append_generation("G5", best_name, "ADMITTED", d_g5, True, {"elected": best_name, "rollback": rollback_note})
    assert curator.verify_chain()[0]

    # --- Frozen V6 G3 Hard-Pruning Baseline (direct head-to-head comparison!) ---
    led_v6 = led_g2.clone()
    usage_v6: dict[str, dict[str, int]] = {}
    op_freq_v6: collections.Counter[str] = collections.Counter()
    pair_freq_v6: collections.Counter[tuple[str, str]] = collections.Counter()
    for tk in splits["train"][: B["v6_hardprune_probe_tasks"]]:
        sol, st = solve_v7(
            domain, tk["train"], (domain.primary_type,),
            regs=g2_regs, laws=laws_g2, budget=B["v6_hardprune_probe_budget"], max_cost=5,
            reg_usage_out=usage_v6,
        )
        led_v6.g3_profile_ops += st["ops"]
        if sol is not None:
            for nm in extract_ast_ops(sol):
                op_freq_v6[nm] += 1
            for pr in extract_ast_pairs(sol):
                pair_freq_v6[pr] += 1
    v6_kept = [r for r in g2_regs if usage_v6.get(r["id"], {}).get("hits", 0) > 0 or r["vtype"] is None or r["round"] == "R2"]
    if not v6_kept:
        v6_kept = list(g2_regs)
    v6_macros = synthesize_canonical_macros_v7(
        domain, g2_regs, laws_g2, train_vals, random.Random(deterministic_seed(seed, "V6M")), led_v6,
        preferred_pairs=[p for p, _ in pair_freq_v6.most_common(6)], max_macros=3,
    )
    v6_regs = v6_kept + v6_macros
    v6_order = [o for o, _ in op_freq_v6.most_common()] if op_freq_v6 else None

    # --- Controls ---
    # C_COMPUTE_MATCHED_NONREC: plain R1 at 2x budget, 0 laws, 0 inheritance
    led_nr = V7Ledger()
    have_nr: set[tuple[str, int]] = set()
    nr_regs, _ = discover_single_inverses_v7(
        domain, train_vals, random.Random(deterministic_seed(seed, "NONREC")), led_nr, [], None, have_nr,
        budget_per_slot=B["nonrec_slot_budget"], stage="R1", use_planner=False,
    )

    # C_NO_INHERITANCE: discovers laws (without Law-to-Inverse shortcut or R1 regs) + R2 with empty driver_regs
    led_ni = V7Ledger()
    have_ni: set[tuple[str, int]] = set()
    laws_ni, _ = discover_laws_and_compile_inverses(
        domain, train_vals, random.Random(deterministic_seed(seed, "NOINH")), led_ni, have_ni, compile_inverses=False,
    )
    ni_regs, _ = discover_single_inverses_v7(
        domain, train_vals, random.Random(deterministic_seed(seed, "NOINH")), led_ni, [], laws_ni, have_ni,
        budget_per_slot=B["r2_slot_budget"], stage="R2", use_planner=False,
    )

    # C_FIXED_SCHEDULE_NO_PLANNER: identical G2 law-compile + R2 + G4 macros, but planner OFF (fixed uniform slot budgets)
    led_fp = V7Ledger()
    have_fp: set[tuple[str, int]] = set()
    laws_fp, lc_fp = discover_laws_and_compile_inverses(
        domain, train_vals, random.Random(deterministic_seed(seed, "FIXPLAN")), led_fp, have_fp, compile_inverses=True,
    )
    r2_fp, _ = discover_single_inverses_v7(
        domain, train_vals, random.Random(deterministic_seed(seed, "FIXPLAN")), led_fp, lc_fp, laws_fp, have_fp,
        budget_per_slot=B["r2_slot_budget"], stage="R2", use_planner=False,
    )
    fp_regs = list(lc_fp) + list(r2_fp)

    # --- Evaluate all 14 arms on strictly held-out 36 eval tasks ---
    arm_specs = [
        ("G0_FROZEN_PLAIN", [], None, None, 45, V7Ledger(), False, False),
        ("G1_DISCOVER_R1", r1_regs, None, None, 45, led_g1, False, False),
        ("G2_LAW_COMPILE_R2", g2_regs, laws_g2, None, 45, led_g2, False, False),
        ("G3_SOFT_EB_YIELD", g3_regs, laws_g2, g3_op_order, 45, led_g3, False, False),
        ("G4_META_CANON_MACROS", g4_regs, laws_g2, g3_op_order, g4_reg_cap, led_g4, False, False),
        ("G5_LONGITUDINAL_GOV", g5_regs, laws_g2, g5_order, g5_cap, led_g5, False, True),
        ("V6_FROZEN_G3_HARDPRUNE", v6_regs, laws_g2, v6_order, 45, led_v6, False, False),
        ("C_HANDWRITTEN", domain.handwritten_inverses(), None, None, 45, V7Ledger(), False, False),
        ("C_COMPUTE_MATCHED_NONREC", nr_regs, None, None, 45, led_nr, False, False),
        ("C_RANDOM_SEARCH", [], None, None, 45, V7Ledger(), True, False),
        ("C_NO_INHERITANCE", ni_regs, laws_ni, None, 45, led_ni, False, False),
        ("C_INHERITANCE_ONLY", r1_regs, None, None, 45, led_g1, False, False),
        ("C_RESET_MEMORY", [], None, None, 45, led_g4, False, False),
        ("C_FIXED_SCHEDULE_NO_PLANNER", fp_regs, laws_fp, None, 45, led_fp, False, False),
    ]

    rows = []
    for arm_name, regs, lw, order, cap, led, rand_ops, online_ref in arm_specs:
        ev = eval_split(
            domain, splits["eval"], regs, lw, order,
            budget=B["eval_task_budget"], max_cost=B["eval_max_cost"], reg_cap_pct=cap,
            rng=random.Random(deterministic_seed(seed, arm_name)),
            randomize_ops=rand_ops, online_yield_refine=online_ref,
        )
        disc_ops = led.total_discovery_ops
        actual_ops = round((disc_ops / n_eval) + ev["mean_eval_ops"], 2)
        rows.append({
            "domain": domain.name,
            "seed": seed,
            "arm": arm_name,
            "solve_rate": ev["solve_rate"],
            "solved": ev["solved"],
            "n_eval": n_eval,
            "false_positives": ev["false_positives"],
            "mean_eval_ops": ev["mean_eval_ops"],
            "total_discovery_ops": disc_ops,
            "amortized_disc_ops": round(disc_ops / n_eval, 2),
            "actual_spent_ops_per_task": actual_ops,
            "pruned_by_laws": ev["pruned_by_laws"],
            "solved_via_reg": ev["solved_via_reg"],
            "solved_via_macro2": ev["solved_via_macro2"],
            "ledger": led.to_dict(),
        })

    lsum = {
        "domain": domain.name,
        "seed": seed,
        "r1_inverses_count": len(r1_regs),
        "g2_law_compiled_count": len(law_compiled),
        "g2_r2_synthesized_count": len(r2_regs),
        "g2_r2_used_reg_count": g2_r2_used_reg,
        "laws_discovered": laws_g2.to_dict(),
        "g4_macros": [m["id"] for m in g4_macros],
        "g4_reg_cap": g4_reg_cap,
        "g5_elected": best_name,
        "g5_rollback": rollback_note,
        "v6_hardprune_dropped": len(g2_regs) - len(v6_kept),
        "g1_disc_ops": led_g1.total_discovery_ops,
        "g2_disc_ops": led_g2.total_discovery_ops,
        "g3_disc_ops": led_g3.total_discovery_ops,
        "g4_disc_ops": led_g4.total_discovery_ops,
        "v6_disc_ops": led_v6.total_discovery_ops,
        "lineage_head_sha256": curator.chain[-1]["entry_sha256"],
    }
    return rows, lsum


def main() -> int:
    gov = V7ResourceGovernor(ROOT, min_free_disk_gb=12.0, max_workspace_gb=10.0, max_workers=1, max_rss_mb=512.0)
    qa = V7QuorumAuthority()
    prop = {
        "proposal_id": "V7-EXP-001",
        "nonce": "v7-g0-g5-3domain-20261215-01",
        "proposer": "ResearchDirector",
        "action": "run_bounded_dev_experiment",
        "target": "string_cipher_dev+bitvector_algebra_dev+graph_state_dev",
        "scope": "development_only_synthetic_dev",
    }
    aps = [qa.sign("cain-v1", prop), qa.sign("cain-v2", prop)]
    snap = gov.check_preflight(requested_workers=1)
    ok, dec, receipt = qa.enforce(prop, aps, extra_guards=[("resource_governor", snap["root_disk_free_gb"] >= 12.0, f"free={snap['root_disk_free_gb']}GB")])
    if not ok:
        raise SystemExit(f"HALTED BY QUORUM/MCPGATE: {dec}")

    freeze_path = freeze_preregistration()
    exp_dir = ROOT / "experiments"
    raw_path = exp_dir / "v7_multidomain_raw.jsonl"
    lin_path = exp_dir / "v7_lineage_records.json"
    (exp_dir / "v7_authorization_receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")

    def execute_all() -> dict[str, Any]:
        all_lineages = []
        total_rows = 0
        domains: list[DomainDSL] = [StringCipherDSL(), BitvectorAlgebraDSL(), GraphStateDSL()]
        with raw_path.open("w") as fh:
            for dom in domains:
                seeds = CONFIG["seeds_per_domain"][dom.name]
                t_dom = time.monotonic()
                for s in seeds:
                    gov.check_preflight(requested_workers=1)
                    rows, lsum = run_seed(dom, s)
                    for r in rows:
                        fh.write(json.dumps(r) + "\n")
                    fh.flush()
                    total_rows += len(rows)
                    all_lineages.append(lsum)
                    gov.write_checkpoint(f"v7_{dom.name}_seed_{s}", {"domain": dom.name, "seed": s, "rows_written": total_rows, "lineage_head": lsum["lineage_head_sha256"]})
                    gc.collect()
                print(f"Completed {dom.name}: {len(seeds)} seeds x {len(ARMS)} arms in {time.monotonic()-t_dom:.1f}s (rss={gov.current_rss_mb()}MB)", flush=True)
        lin_path.write_text(json.dumps(all_lineages, indent=2) + "\n")
        return {"rows": total_rows, "lineages": len(all_lineages)}

    summary, tel = gov.run_monitored("v7_g0_g5_3domain_12seed_14arm", execute_all, requested_workers=1)
    print(f"Frozen preregistration: {freeze_path}")
    print(f"Summary: {summary}")
    print(f"Telemetry: wall={tel['wall_s']}s cpu={tel['cpu_s']}s peak_rss={tel['peak_rss_mb']}MB free_disk={tel['post_free_disk_gb']}GB swap_free={tel['post_swap_free_mb']}MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
