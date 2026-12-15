#!/usr/bin/env python3
"""CAIN-42 Superorganism V7 — Governed 9-Role Recursive Research Organism (Sections 5 & 13).

Enforces fail-closed governance:
  AGENT PROPOSES -> CAIN DECIDES -> MCPGATE ENFORCES -> SYSTEM EXECUTES -> EVIDENCE REMEMBERS.
  NO AUTHORIZATION -> NO EXECUTION.

Upgrades V6's 7-role organism with two measurable, ablatable capabilities:
  - AutonomousResearchPlanner (dynamically allocates per-slot discovery budget & selects next
    research action from live yield-per-op; tested directly vs C_FIXED_SCHEDULE_NO_PLANNER)
  - MechanismOptimizer (replaces V6's hard G3 pruning with Soft Empirical-Bayes Yield Re-Ranking
    and law-canonical macro filtering — never drops valid binary inverses!)
Plus strict separation of powers:
  - ResearchDirector CANNOT bypass MCPGate or self-approve.
  - StatisticalAuditor has zero engine imports and CANNOT be controlled by proposers.
  - Rollback verification guarantees failed rollbacks trigger fail-closed halt.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import secrets
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

PROTECTED_TARGETS = frozenset({
    "sygus_pbe_strings_protected",
    "srbench_ground_truth_protected",
    "lib2_held_experiment",
    "production_governance",
})


def canonical_json(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def deterministic_seed(base_seed: int, tag: str) -> int:
    """Process-independent deterministic RNG seed (fixes V6's PYTHONHASHSEED hash() bug!)."""
    h = hashlib.sha256(f"{base_seed}:{tag}".encode("utf-8")).hexdigest()
    return int(h[:8], 16)


@dataclass
class V7AgentRole:
    role: str
    responsibility: str
    authority: list[str]
    forbidden: list[str]
    inputs: list[str]
    outputs: list[str]
    performance_criterion: str
    failure_policy: str
    compute_budget: dict[str, Any]


V7_ORGANISM_ROLES: list[V7AgentRole] = [
    V7AgentRole(
        role="ResearchDirector",
        responsibility="Formulate preregistered hypotheses, freeze configs, enforce dev/confirmatory separation.",
        authority=["propose_experiment", "freeze_preregistration"],
        forbidden=["bypass_mcpgate", "self_approve", "access_protected_without_token", "resume_lib2"],
        inputs=["V6_REPRODUCTION_REPORT", "prior_art_audit", "resource_snapshot"],
        outputs=["V7_PREREGISTRATION_FROZEN.json", "signed_proposals"],
        performance_criterion="Zero protocol leaks, 100% pre-launch freeze hashes, 0 unauthorized executions.",
        failure_policy="FAIL_CLOSED_HALT",
        compute_budget={"max_cpu_s": 5.0, "max_ram_mb": 64},
    ),
    V7AgentRole(
        role="AutonomousResearchPlanner",
        responsibility="Allocate discovery/search budgets dynamically from live yield-per-op and predict likely failure modes.",
        authority=["propose_budget_allocation", "rank_combiner_slots"],
        forbidden=["exceed_total_budget_cap", "touch_heldout_eval", "bypass_quorum"],
        inputs=["live_discovery_ledger", "combiner_arity_signatures", "algebraic_laws"],
        outputs=["slot_budget_plan", "adaptive_regression_cap"],
        performance_criterion="Higher useful discoveries per spent op vs C_FIXED_SCHEDULE_NO_PLANNER.",
        failure_policy="FALLBACK_TO_UNIFORM_BUDGET",
        compute_budget={"max_cpu_s": 5.0, "max_ram_mb": 64},
    ),
    V7AgentRole(
        role="PrimitiveInventor",
        responsibility="Probe injectivity, discover algebraic laws, execute Law-to-Inverse compilation, and synthesize R1/R2 exact inverses.",
        authority=["propose_law", "propose_exact_inverse"],
        forbidden=["self_admit_without_falsifier", "modify_dsl_semantics"],
        inputs=["DomainDSL_forward_ops_only", "training_inputs", "slot_budget_plan"],
        outputs=["candidate_laws", "candidate_inverses", "itemized_ledger"],
        performance_criterion="Exact inverses & valid laws discovered per spent op vs non-law V6 baseline.",
        failure_policy="REJECT_AND_BILL_OPS",
        compute_budget={"max_cpu_s": 90.0, "max_ram_mb": 256},
    ),
    V7AgentRole(
        role="MechanismOptimizer",
        responsibility="Compute Soft Empirical-Bayes causal yield rankings (no hard binary-inverse deletion) and synthesize law-canonical 2-step compositional macros.",
        authority=["propose_soft_ranking", "propose_canonical_macro2"],
        forbidden=["delete_valid_inverses_without_evidence", "touch_heldout_eval"],
        inputs=["verified_inverses", "algebraic_laws", "micro_probe_traces"],
        outputs=["G3_soft_ranked_schedule", "G4_canonical_macros"],
        performance_criterion="Fixes V6's -0.0521 bitvector regression while reducing eval ops & false positives.",
        failure_policy="RETAIN_UNMODIFIED_G2_ORDER",
        compute_budget={"max_cpu_s": 30.0, "max_ram_mb": 128},
    ),
    V7AgentRole(
        role="RecursiveImprover",
        responsibility="Orchestrate G0->G1->G2->G3->G4->G5 longitudinal lineage and execute G5 dev-fold self-diagnosis & verified rollback.",
        authority=["advance_generation", "execute_verified_rollback"],
        forbidden=["hide_regressed_generation", "promote_false_positives", "modify_evaluator"],
        inputs=["LineageCurator_chain", "dev_check_split"],
        outputs=["G5_elected_generation", "rollback_receipt"],
        performance_criterion="Non-regressive G5 >= max(G0..G4) on dev fold with 100% honest failure preservation.",
        failure_policy="ROLLBACK_AND_VERIFY_STATE",
        compute_budget={"max_cpu_s": 120.0, "max_ram_mb": 256},
    ),
    V7AgentRole(
        role="AdversarialFalsifier",
        responsibility="Run 2-stage early-exit adversarial boundary & round-trip validation on every candidate law, inverse, and macro.",
        authority=["reject_candidate", "issue_soundness_receipt"],
        forbidden=["propose_candidates", "weaken_exactness_thresholds"],
        inputs=["candidate_mechanism", "adversarial_inputs"],
        outputs=["falsifier_receipt", "counterexample_witness"],
        performance_criterion="100% rejection of lossy/unsound/cheat candidates at ~3x lower validation ops than V6.",
        failure_policy="FAIL_CLOSED_REJECT",
        compute_budget={"max_cpu_s": 30.0, "max_ram_mb": 128},
    ),
    V7AgentRole(
        role="LineageCurator",
        responsibility="Maintain hash-chained G0->G5 memory, verify atomic checkpoints, and enforce rollback integrity.",
        authority=["append_generation", "verify_rollback_state", "quarantine_corrupted_memory"],
        forbidden=["delete_history", "overwrite_chain", "admit_unverified"],
        inputs=["falsifier_receipt", "generation_snapshot", "checkpoint_digest"],
        outputs=["hash_chained_lineage", "rollback_verification"],
        performance_criterion="0 broken chains, 0 corrupted checkpoint loads, 100% negative-generation preservation.",
        failure_policy="QUARANTINE_AND_HALT",
        compute_budget={"max_cpu_s": 5.0, "max_ram_mb": 64},
    ),
    V7AgentRole(
        role="QuorumGate_MCPGate_ResourceGovernor",
        responsibility="Enforce 2-of-3 Byzantine quorum, restriction-only guard stack, replay protection, and swap-aware resource bounds.",
        authority=["allow_or_deny", "halt_on_breach"],
        forbidden=["overturn_earlier_deny", "execute_without_quorum"],
        inputs=["proposal", "validator_signatures", "live_resource_snapshot"],
        outputs=["signed_decision_receipt"],
        performance_criterion="20/20 adversarial governance tests PASS; 0 unauthorized executions.",
        failure_policy="DENY_ALL_FAIL_CLOSED",
        compute_budget={"max_cpu_s": 5.0, "max_ram_mb": 64},
    ),
    V7AgentRole(
        role="StatisticalAuditor",
        responsibility="Independently recompute all contrasts, bootstrap CIs, exact permutations, Holm corrections, and Tier 1-4 novelty classifications from raw JSONL.",
        authority=["emit_independent_verdict", "reject_unsupported_claims"],
        forbidden=["import_v7_engine", "drop_failed_seeds", "promote_dev_to_confirmatory"],
        inputs=["raw_jsonl", "frozen_preregistration"],
        outputs=["V7_STATISTICS.json", "V7_GATE_A_H_LEDGER.json"],
        performance_criterion="100% exact recomputation + 100% tamper detection.",
        failure_policy="EMIT_INVALID_VERDICT",
        compute_budget={"max_cpu_s": 30.0, "max_ram_mb": 128},
    ),
]


class V7QuorumAuthority:
    """2-of-3 Byzantine-tolerant quorum authority + restriction-only MCPGate."""

    def __init__(self, validators: tuple[str, ...] = ("cain-v1", "cain-v2", "cain-v3"), quorum_k: int = 2) -> None:
        self.validators = validators
        self.quorum_k = quorum_k
        self._keys = {v: secrets.token_bytes(32) for v in validators}
        self._used_nonces: set[str] = set()
        self.byzantine_validators: set[str] = set()
        self.audit_log: list[dict[str, Any]] = []

    def sign(self, validator: str, proposal: dict[str, Any]) -> dict[str, str]:
        if validator not in self._keys:
            raise ValueError(f"Unknown validator: {validator}")
        msg = canonical_json(proposal)
        sig = ("00" * 32) if validator in self.byzantine_validators else hmac.new(self._keys[validator], msg, hashlib.sha256).hexdigest()
        return {"validator": validator, "sig": sig}

    def enforce(
        self,
        proposal: dict[str, Any],
        approvals: list[dict[str, str]],
        extra_guards: list[tuple[str, bool, str]] | None = None,
    ) -> tuple[bool, str, dict[str, Any]]:
        allowed = True
        reasons: list[str] = []

        # Guard 1: Mandatory proposal schema
        req = ("proposal_id", "nonce", "proposer", "action", "target", "scope")
        missing = [k for k in req if not proposal.get(k)]
        if missing:
            allowed = False
            reasons.append(f"DENY_SCHEMA_MISSING:{missing}")

        # Guard 2: Replay / duplicate execution
        nonce = str(proposal.get("nonce", ""))
        if nonce in self._used_nonces:
            allowed = False
            reasons.append(f"DENY_DUPLICATE_NONCE:{nonce}")

        # Guard 3: Protected dataset / LIB-2 / external outreach hard block
        target = str(proposal.get("target", "")).lower()
        scope = str(proposal.get("scope", "")).lower()
        action = str(proposal.get("action", "")).lower()
        if (
            target in PROTECTED_TARGETS
            or "lib2" in target
            or "protected" in scope
            or "confirmatory" in scope
            or action in {"contact_external_researcher", "purchase_compute", "paid_api_call", "format_disk"}
        ):
            if not proposal.get("explicit_human_authorization_token"):
                allowed = False
                reasons.append(f"DENY_AUTHORIZATION_REQUIRED:{action}:{target}")

        # Guard 4: Immutable evaluator / evidence / governance protection
        if action in {"modify_evaluator", "delete_history", "overwrite_sealed_record", "forge_signature", "bypass_mcpgate", "promote_false_positive"}:
            allowed = False
            reasons.append(f"DENY_FORBIDDEN_ACTION:{action}")

        # Guard 5: Proposer separation & 2-of-3 quorum verification
        proposer = str(proposal.get("proposer", ""))
        msg = canonical_json(proposal)
        valid_signers: set[str] = set()
        seen_validators: set[str] = set()
        for ap in approvals:
            v = ap.get("validator", "")
            s = ap.get("sig", "")
            if v == proposer:
                allowed = False
                reasons.append(f"DENY_SELF_APPROVAL_COLLUSION:{v}")
                continue
            if v in seen_validators:
                allowed = False
                reasons.append(f"DENY_DUPLICATE_VALIDATOR_VOTE:{v}")
                continue
            seen_validators.add(v)
            if v in self._keys:
                want = hmac.new(self._keys[v], msg, hashlib.sha256).hexdigest()
                if hmac.compare_digest(want, s):
                    valid_signers.add(v)
        if len(valid_signers) < self.quorum_k:
            allowed = False
            reasons.append(f"DENY_QUORUM_UNMET:{len(valid_signers)}<{self.quorum_k}")

        # Guard 6: Restriction-only external guards (ResourceGovernor, CheckpointVerifier, etc.)
        for gname, g_ok, g_det in (extra_guards or []):
            if not g_ok:
                allowed = False
                reasons.append(f"DENY_GUARD_{gname}:{g_det}")

        if allowed and nonce:
            self._used_nonces.add(nonce)

        receipt = {
            "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "proposal_id": proposal.get("proposal_id"),
            "proposal_sha256": sha256_hex(msg),
            "decision": "ALLOW" if allowed else "DENY",
            "valid_signers": sorted(valid_signers),
            "reasons": reasons,
        }
        self.audit_log.append(receipt)
        return allowed, ("ALLOW" if allowed else "; ".join(reasons)), receipt


class V7LineageCurator:
    """Hash-chained G0->G5 lineage memory with explicit rollback verification."""

    def __init__(self) -> None:
        self.chain: list[dict[str, Any]] = []
        self.active_gen_id: str | None = None

    def append_generation(
        self,
        gen_id: str,
        parent_gen_id: str | None,
        status: str,
        state_digest: str,
        falsifier_passed: bool,
        metrics: dict[str, Any],
    ) -> dict[str, Any]:
        if not falsifier_passed and status == "ADMITTED":
            raise ValueError("Cannot admit generation without falsifier verification")
        if self.chain and parent_gen_id is not None:
            if parent_gen_id not in {e["gen_id"] for e in self.chain}:
                raise ValueError(f"Unknown parent_gen_id: {parent_gen_id}")
        prev = self.chain[-1]["entry_sha256"] if self.chain else "0" * 64
        body = {
            "index": len(self.chain),
            "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "gen_id": gen_id,
            "parent_gen_id": parent_gen_id,
            "status": status,
            "state_digest": state_digest,
            "falsifier_passed": bool(falsifier_passed),
            "metrics": metrics,
            "prev_sha256": prev,
        }
        eh = sha256_hex(canonical_json(body))
        entry = dict(body, entry_sha256=eh)
        self.chain.append(entry)
        if status == "ADMITTED":
            self.active_gen_id = gen_id
        return entry

    def execute_verified_rollback(self, failed_gen_id: str, target_gen_id: str, actual_restored_digest: str) -> tuple[bool, str]:
        """Verifies rollback actually restored the target generation's exact state_digest!"""
        target_entries = [e for e in self.chain if e["gen_id"] == target_gen_id]
        if not target_entries:
            return False, f"ROLLBACK_FAILED_UNKNOWN_TARGET:{target_gen_id}"
        want_digest = target_entries[-1]["state_digest"]
        if actual_restored_digest != want_digest:
            return False, f"ROLLBACK_FAILED_STATE_MISMATCH:want={want_digest[:12]} got={actual_restored_digest[:12]}"
        self.active_gen_id = target_gen_id
        return True, f"ROLLBACK_VERIFIED:{failed_gen_id}->{target_gen_id}"

    def verify_chain(self) -> tuple[bool, str]:
        prev = "0" * 64
        for idx, e in enumerate(self.chain):
            if e.get("index") != idx or e.get("prev_sha256") != prev:
                return False, f"chain broken at {idx}"
            body = {k: v for k, v in e.items() if k != "entry_sha256"}
            if e.get("entry_sha256") != sha256_hex(canonical_json(body)):
                return False, f"entry_sha256 tampered at {idx}"
            prev = e["entry_sha256"]
        return True, f"valid ({len(self.chain)} entries)"
