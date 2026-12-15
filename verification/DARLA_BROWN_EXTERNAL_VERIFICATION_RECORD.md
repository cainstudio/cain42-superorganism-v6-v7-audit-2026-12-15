# Darla Brown: what the public record supports

Checked 15 December 2026. AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · Independent external scientific replications: 0

## Finding
Darla Brown signed and published a statement that they ran the frozen KSR-81R engine on their own device and that it reproduced the sealed result. The signature is valid. **The run output itself is not public, so nobody else can check that claim yet.**

The project's own rule ([SIGNED_EVIDENCE.md](https://github.com/cainstudio/cain-43-independent-reproduction/blob/main/docs/SIGNED_EVIDENCE.md)) counts a live reproduction (Class D) only when eleven items are published together. Logs, raw per-seed output and the evaluation file are missing. **Under that rule the correct Class D count is 0 complete, 1 signed claim pending.** Several project pages currently say 1.

This is not a finding against Darla Brown. Nothing here suggests the statement is untrue.

## The ten questions
| # | Question | Answer from the public record |
|---|---|---|
| 1 | Identity | The name "Darla Brown" on [Zenodo 25246277](https://zenodo.org/records/25246277) and in the attestation. No ORCID, institution or contact. Identity not independently established |
| 2 | Unaffiliated? | Self-declared, and covered by the signature. Not independently confirmed |
| 3 | Artifacts inspected | `cain-43-independent-reproduction` at commit `a33ac0a`: the frozen KSR-81R engine (7 files) and its sealed record |
| 4 | Cryptographic integrity checked? | The attestation lists engine hashes and the sealed Merkle root, and the digest lists a `verify_frozen.log`. The log is not public |
| 5 | Ran a verifier? | Claimed: the attestation reports an evaluator verdict. Output not public |
| 6 | Ran the live engine? | Claimed and signed for the **frozen KSR-81R engine**: 775.1 s on Android/aarch64. The private CAIN-42 engine was not involved |
| 7 | Reproduced an experiment? | Claimed: `REPRODUCED`, 14 of 14 primary claims, 6 disclosed secondary deviations. Not checkable yet |
| 8 | Evaluated scientific conclusions? | No. The attestation says it "compares against the sealed record; it is not a new scientific replication" |
| 9 | Published a report or attestation? | Signed attestation and a hash list: yes. A `REPRODUCTION_REPORT.md` is listed in the digest but not deposited |
| 10 | Claims supported | See below |

## What we checked ourselves
| Check | Result |
|---|---|
| Ed25519 signature, with our own code | Valid |
| Attestation and evaluation hashes against the digest | Match |
| Do any of the 41 listed run-output hashes match a file already published by the project? | None do. No sign of copied output. This is weak evidence, because output files contain timings and differ on every run |
| Files listed in the digest but not deposited | 50 of 51 |
| Consistency | The digest lists `termux_patch.diff`, but the attestation declares no deviations. A patch is probably harmless on a phone; it should be published and declared |

## Supported and not supported
**Supported:** a person using that key signed this statement; the statement names the exact frozen engine; and the files on Zenodo are unaltered.

**Not supported:** that the engine run was independently confirmed; that KSR-81R's scientific claim holds (a [published correction](https://github.com/cainstudio/cain42-agi-rsi-superorganism-evidence-2026-12-14/blob/main/corrections-2026-12-15/README.md#3-ksr-81r) found a control problem, which any faithful re-run also reproduces); anything about CAIN-42 as a whole, AGI, Level E or recursive self-improvement; or any endorsement.

The Zenodo title calls the record an "independent external reproduction and audit". Those are the depositor's words.

## Details that are not in the deposit
Project pages also state a bundle hash, a tamper-check count and the content of a patch, credited to the researcher's own log. None of these can be found in the public deposit, so they are not repeated here. Whether the researcher agreed to their publication is not recorded.

## Clarification request: DRAFT, NOT SENT
> Thank you for running the KSR-81R kit and publishing a signed attestation. Would you be willing to add the rest of the files in your digest to the Zenodo record (the 40 seed files, run manifest, evaluation, logs, report and patch)? Others could then check the run. Could you also confirm whether the patch touched the engine or only the test tools, whether you have any past or present connection to the project, and how you would like to be credited? A result that disagrees with ours is just as welcome. There is no deadline and no payment.

Sending this needs the project owner's approval.
