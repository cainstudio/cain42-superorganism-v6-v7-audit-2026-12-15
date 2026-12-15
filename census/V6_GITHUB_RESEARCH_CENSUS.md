# GitHub research census, 15 December 2026

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · Independent external scientific replications: 0

We cloned **every public repository** of [github.com/cainstudio](https://github.com/cainstudio) on 15 December at about 17:20 UTC and read the files. Nothing from them was executed in this step. The account is a user account, not an organisation.

| What | Count |
|---|---|
| Public repositories | 911 |
| Files read | 145,240 (6.0 GB) |
| Repositories with a verifier | 881 |
| with a preregistration file | 517 |
| with raw result rows | 242 |
| with RFC-3161 timestamp tokens | 26 (467 tokens, all with status "granted") |
| with a correction or errata file | 75 |
| Checksum manifests re-hashed | 453: 323 fully clean |
| Files whose hash matches its manifest | 11,979 |
| Files whose hash does not match | 16, in 7 manifests |
| Files listed but not published | 205 |
| Studies in the canonical registry | 271 (264 from the HQ registry, 7 added here) |
| Independent external replications found | **0** |

## What the levels mean
| Level | Meaning | Where we stand |
|---|---|---|
| Source inspection | Someone read the files | All 911 repositories, by script; the main ones also by reading |
| Offline verification | A verifier re-checks stored results | 95 studies pass on their own; 93 cannot run stand-alone; 11 fail; 51 have none (the project's earlier internal audit) |
| Internal execution | The project ran it | All studies |
| External review | An outsider examined the record | Offline reviews only |
| Independent live reproduction | An outsider ran the frozen engine | One signed claim, KSR-81R. The deposit holds only the signature and a list of hashes ([record](../verification/DARLA_BROWN_EXTERNAL_VERIFICATION_RECORD.md)) |
| Independent replication | An outsider repeated the science | **0** |

A passing verifier shows that stored numbers are intact and add up. It does not show that the experiment was sound.

## Studies by outcome
| Classification | Studies |
|---|---|
| internal, preregistered, supported by its own rule | 119 |
| internal, not supported | 60 |
| internal, partial | 35 |
| development only | 23 |
| unverified | 20 |
| internal, null | 7 |
| internal, re-run by the project | 3 |
| internal, positive | 3 |
| integrity checked only | 1 |

Full rows: [V6_CANONICAL_RESEARCH_REGISTRY.json](V6_CANONICAL_RESEARCH_REGISTRY.json). Fields come from each study's own files. `null` means we found no value in a structured form; for example, 153 of 271 studies have a machine-readable research question.

## Problems
See [V6_EVIDENCE_CONFLICTS_AND_CORRECTIONS.md](V6_EVIDENCE_CONFLICTS_AND_CORRECTIONS.md). File-level lists: [manifest_problems.json](manifest_problems.json), [same_study_in_several_repos.json](same_study_in_several_repos.json).

## Method limits
- The scan recognises files by name and pattern, so a study with unusual file names can be missed or misfiled.
- Timestamps: we checked that each token is granted, not its certificate chain.
- Repositories created after 17:20 UTC are not counted, including the V6 and V7 releases.
- Automated search for leaked credentials gave 12 hits. All are test fixtures or ordinary text.
