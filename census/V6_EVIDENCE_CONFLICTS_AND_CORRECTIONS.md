# Conflicts and corrections, 15 December 2026

Nothing historical was changed. Original files stay as published; this page says what does not agree and what we recomputed.

## Errors that change a published result

### 1. V7: the "5/6 primary passed" result for bit vectors is 1/6
[V7](https://github.com/cainstudio/cain42-superorganism-v7-recursive-evolution) reports 9 of 18 primary tests passed (2 strings, 5 bit vectors, 2 graphs). Recomputed from its own raw rows under its frozen design, **4 of 18 pass** (2, 1, 1). There are two causes:

1. **Rounding.** The auditor runs its permutation test on solve rates rounded to six decimals, with a tolerance of 1e-12. Sign patterns that tie exactly with the observed result are then missed, and p comes out too small. With whole-number counts, bit-vector H3, H5 and H6 have Holm p = 0.078, not 0.049.
2. **An exemption that is not in the frozen design.** The auditor passes tests with a zero effect bar without significance (H2 and H6). The frozen file lists Holm correction for all six tests. The auditor is not among the frozen files, and it was last saved at 18:36:52, after the freeze at 18:31:51.

| Domain | Published | Exact, frozen rule | Tests that still pass |
|---|---|---|---|
| Strings | 2/6 | 2/6 | H1, H3 |
| Bit vectors | 5/6 | **1/6** | H1 |
| Graphs | 2/6 | **1/6** | H1 |

Check it: [`v7_audit/audit_v7.py`](../v7_audit/audit_v7.py). V7's raw rows, its 18,144 evaluations and its plain statement that G4 and G5 plateaued are all correct.

### 2. V7: G1→G2 is weaker than stated
"Established in 2 of 3 domains" rests on uncorrected secondary tests. Over all three domains the step is +0.016 (95% interval 0.003 to 0.030). Holm-corrected across the five generation steps, p = 0.051.

### 3. V7: two controls are not what their names say
- `V6_FROZEN_G3_HARDPRUNE` is rebuilt from V7's inverses, laws and solver. We ran V6's real code on the same tasks: V7's G3 beats it by +0.009 (strings, not significant), +0.056 (bit vectors) and +0.044 (graphs).
- `C_NO_INHERITANCE` changes several things at once. With *only* the inherited inverses removed, inheritance is worth −0.019 (strings), +0.030 (bit vectors) and 0.000 (graphs).
- The lineage file says G2 descends from G1. In the code, G2 starts from an empty set and does not use G1's inverses.

### 4. V6 and V7: the human baseline was given less compute
Handwritten inverses have no discovery cost, so they spent fewer operations than the arms they were compared with. Given a larger search budget:

| Comparison | Difference in solve rate | Operations used by the baseline |
|---|---|---|
| V6 strings: handwritten − V6 G3 | +0.044 | 0.73x |
| V6 bit vectors: handwritten − V6 G3 | +0.122 | 0.86x |
| V7 strings: handwritten − V7 G4 | +0.060 | 0.92x |
| V7 bit vectors: handwritten − V7 G4 | +0.063 | 1.11x |
| V7 graphs: handwritten − V7 G4 | +0.028 (not significant) | 1.05x |

### 5. V6: what inheritance actually does
"17/17 R2 inverses recursively built" comes to **one operator** (`bnib_add`) found in each of 16 seeds, plus one other in one seed. It adds +0.018 on bit vectors and exactly 0 on strings.

## Reproduction
- **V6:** we re-ran all 416 rows, not a sample. 384 are identical. All 32 `C_RANDOM_SEARCH` rows differ, because that arm is seeded with Python's `hash()` of a string, which changes in every process. No V6 conclusion depends on it. V6's p-values have the same rounding error, but no V6 verdict changes.
- **V6 and V7 replication guides do not work from a clone.** The scripts contain a private folder path (`/root/cain-work/...`). On another machine the step fails until the path is edited. An outside lab must be told this.
- V6's engine names commutativity laws, but no code ever looks for them.

## Conflicts between public pages
| Conflict | Status |
|---|---|
| Class D count: several pages say 1; `SIGNED_EVIDENCE.md` says 0. The project's own rule needs 11 items published together, and the [deposit](https://zenodo.org/records/25246277) has the signature and a hash list only | Open. The owner should decide. Details: [record](../verification/DARLA_BROWN_EXTERNAL_VERIFICATION_RECORD.md) |
| The hub said all eight gates are unpassed; DISCOP-2, V6 and V7 mark Gates A and C PASSED | Self-assessed. No outside review |
| Gate letters mean different things in V4, V5, V9 and DISCOP | Always name the gate list |
| "V6" to "V9" were already used on 12 December for the HO-7 to HO-10 engines | Two different series share these names |
| V9/HO-10 "beats compute-matched" holds only with its false-positive penalty; the matched arm solved more (0.4115 vs 0.3568) | Read with that condition |
| The hub listed E155's artifact as missing | It is [public](https://github.com/cainstudio/cain-42-study-e155-superorganism-test) |
| V4 and V5 report compounding; LINEAGE-1 to 3, KSR-143R, IGNITION-1, V7 and this release do not find it | The later tests have stronger controls |

## Already corrected before this census
KSR-81R's control ([KSR-143R](https://github.com/cainstudio/cain42-agi-rsi-superorganism-evidence-2026-12-14/tree/main/corrections-2026-12-15): +0.043, below its 0.05 bar) · EXTBENCH-RSI-1 H2 is inconclusive · HDA-1 passes 16 of 17 checks.

## Files
Of 453 checksum manifests, 323 are fully clean. 16 files do not match their listed hash and 205 listed files are not published; 8 of the 16 are in one seal folder of `cain-42-verifier-kits`. List: [manifest_problems.json](manifest_problems.json). We did not determine the reason for each one.
