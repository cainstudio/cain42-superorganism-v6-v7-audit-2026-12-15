# CAIN-42: audit of Superorganism V6 and V7, with a census of all public research

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · External verification of this repository: open

**This is an internal audit.** It uses separate code from the experiments, but it was done by an AI agent (Claude) working for the same project on the same machine. It is not an outside review or a replication.

## Main findings
1. **V7's published test count is too high.** It reports 9 of 18 primary tests passed. Its own rows give **4 of 18** under its frozen design. The bit-vector result "5/6" becomes 1/6. Causes: p-values computed from rounded rates, and an exemption added after the freeze.
2. **V7's data is sound.** All 504 rows and 18,144 evaluations are present, with none missing, duplicated or impossible.
3. **V7's own conclusion that G4 and G5 plateaued is right.** G4 adds +0.005 over G3 (not significant). G5 adds −0.002 over G4 and uses 21% more operations.
4. **V6 reproduces.** We re-ran all 416 rows and 384 are identical. The other 32 are the random-search arm, which nobody can reproduce because of how it was seeded. No V6 verdict changes.
5. **The human baseline was held back.** Given about the same operations, handwritten inverses beat V6's G3 (by 0.04 and 0.12) and V7's G4 on strings and bit vectors (by 0.06 each). On graphs the gap is 0.03, not significant.
6. **What recursion contributed is small.** V6's inheritance effect comes down to one operator in one domain.

| V7 generation step (36 seeds, 3 domains) | Change in solve rate | 95% interval | Holm p | Operations |
|---|---|---|---|---|
| G0 → G1: finds exact inverses | **+0.333** | 0.311 to 0.356 | < 0.0001 | 0.79x |
| G1 → G2: laws, second round | +0.016 | 0.003 to 0.030 | 0.051 | 0.97x |
| G2 → G3: reordering by yield | **+0.022** | 0.012 to 0.033 | 0.0009 | 1.03x |
| G3 → G4: macros, adaptive cap | +0.005 | −0.002 to 0.013 | 0.23 | 1.04x |
| G4 → G5: self-check, online tuning | −0.002 | −0.016 to 0.013 | 0.62 | 1.21x |

The first step works, the third is small but real, and the rest is not shown.

## Contents
- [Conflicts and corrections](census/V6_EVIDENCE_CONFLICTS_AND_CORRECTIONS.md): every problem found, with the evidence
- [Census of 911 public repositories](census/V6_GITHUB_RESEARCH_CENSUS.md) and the [271-study registry](census/V6_CANONICAL_RESEARCH_REGISTRY.json)
- [V7 audit](v7_audit/audit_v7.json) and [extra controls for V7](v7_audit/summary.txt)
- [Exact p-values for V6](v6_audit/exact_pvalues_v6.json) and [extra controls for V6](v6_audit/summary.txt)
- [What the Darla Brown deposit does and does not show](verification/DARLA_BROWN_EXTERNAL_VERIFICATION_RECORD.md)

## Check it yourself
Needs only Python 3.10 or newer.
```
python3 -I verify.py          # recomputes the audit from the raw rows
python3 -I tamper_test.py     # one unchanged copy and nine deliberate changes
```
To run the extra controls again (about 15 minutes each), from this folder:
```
git clone https://github.com/cainstudio/cain42-superorganism-v6-maximum-evolution-2026-12-15 v6
python3 v6_audit/v6_controls.py v6 data/v6/v6_multidomain_raw.jsonl my_v6_controls.jsonl
python3 v7_audit/v7_controls.py v7_audit/engine v6/v6_engine data/v7/v7_multidomain_raw.jsonl my_v7_controls.jsonl
```

## Limits
- The extra controls are development evidence on the same seeds as V6 and V7. They were not preregistered.
- The equal-compute comparisons give the baseline a larger search budget and match total operations approximately. The exact ratios are in the tables.
- The audited repositories are unchanged: [V6 at `15540aab`](https://github.com/cainstudio/cain42-superorganism-v6-maximum-evolution-2026-12-15/tree/15540aabd6095b527649ea3633949192a5e8e174), [V7 at `43917e74`](https://github.com/cainstudio/cain42-superorganism-v7-recursive-evolution/tree/43917e74e9b19324658a56cd8811360d27253a24).

## External verification of CAIN-42
[Amanda](https://github.com/cainstudio/cain-42-external-review-ledger) signed a paid offline review of 100 public repositories (165 checks, 8 December 2026). [Darla Brown](https://zenodo.org/records/25246277) signed a reproduction of the frozen KSR-81R engine (15 December 2026; raw output not public yet). Neither covered this repository.
