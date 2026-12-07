# GEO-001 Part 3 — Final claims-to-evidence reconciliation (research scope)

**Date:** December 7, 2026  
**Status:** Internal, AI-assisted claims review; **not** independent human audit, Claude re-review, enterprise authorization or publication approval.  
**Protected branch:** `feature/part-3-risk-boundaries`. **No merge or publication authorized.**

## Evidence baseline

- [17-finding review tracker](claude-review-all-findings-tracker.md) and [historical detailed closure assessment](claude-final-closure-assessment.md). Original Claude probes were translated into regressions; the original scripts were not rerun verbatim against the evolved API.
- [SM-H3/H4 remediation](sm-h3-h4-runtime-continuity-remediation.md): verifier-generated recording time, local recorded events and fail-closed acceptance.
- [Proposed Part 3 policy addendum](geo-001-part3-proposed-risk-decision-addendum-v0.1.md): separates the original Part 2 register's `Medium or below without owner sign-off` from a **proposed**, not adopted, explicit risk-owner review rule.
- [GitHub Actions run 47756336437](https://github.com/BridgeCoreAI/residual-risk-case/actions/runs/47756336437) at `836f51e5c1969f4f18ca15fda92c88fe2b9eb697`: source-test snapshot recorded as 160 tests on each Python version and skipped-test verification.
- [GitHub Actions run 47762607196](https://github.com/BridgeCoreAI/residual-risk-case/actions/runs/47762607196) at `7905e4dd98e5d89af3f5d9be800fdd2e22a270e6`: both Python 3.10 and 3.12 jobs **success** after the versioned policy documentation, register, readiness report and README updates. It does not verify any commits subsequent to `7905e4d`.
- `risk_register/geo-001.json` remains historical and unchanged. Local fixtures, fixed simulation, repository snapshot and configured SQLite ledger supply the limited research trust boundary.

## A. Claims permitted by present evidence (scope must remain explicit)

| Claim ID | Candidate wording for research | Supporting evidence | Boundary |
|---|---|---|---|
| C01 | A deterministic 32-request **synthetic** geolocation example distinguishes the tested purpose gate from defective and absent controls. | `README.md`; `src/simulate.py`; `tests/test_control.py`; 32-request simulation summary | Not measured real-world leakage, probability or universal security |
| C02 | Under the stated **illustrative** scoring rule, passing fresh design/implementation/operation evidence permits a modeled 20 Critical to 10 Medium reduction; failed/stale evidence retains 20. | `README.md`; `src/rating.py`; `scripts/run_evidence.py`; SM-H1/H2/L1 | No empirically calibrated likelihood; not an enterprise risk decision |
| C03 | The fixed-stream verifier rejects the evaluated skipped/missing-test and contradictory-simulation evidence cases. | SM-H1/H2 findings; mandatory regressions; CI run 47756336437 | Required manifest and golden stream are controlled checkout assumptions |
| C04 | The synthetic receipt uses verifier-side UTC recording time and refuses approvals expired by that recording instant. | SM-H3 engineering record; `tests/test_h3_h4_continuity.py`; CI | Host UTC clock remains an untrusted-by-external-attestation assumption |
| C05 | Explicitly registered material changes, incidents and failed tests make earlier receipts require revalidation and block new simulated acceptance, even with unchanged caller context. | SM-H4 engineering record; `tests/test_h3_h4_continuity.py`; CI | No authenticated external event ingestion, no automatic discovery and no complete reapproval/unblock workflow |
| C06 | A fixed research policy proposes human review for scores at or below 10; score eligibility is not acceptance. | Proposed policy v0.1; existing Part 3 verifier and README | Fixture approval is not a verified human signature; policy not organizationally adopted |
| C07 | The local evidence manifest and configured SQLite ledger support tested consistency, expiry/replay checks and local traceability. | SM-M2/M8; `scripts/run_evidence.py`; 17-finding register | Not tamper-evident across filesystem privilege or externally attested CI identity |
| C08 | AI-assisted review identified 17 findings that were assessed against bounded research corrections and explicitly retained external trust limitations. | Original user-supplied second-model report; tracker and historical disposition; H3/H4 update | Not an independent human audit or a new Claude sign-off |

## B. Detailed 17-finding claims / dispositions

Terms: **Synthetic corrected** means the recorded adversarial behavior is rejected within the defined lab; **Qualified** means material production/external guarantees remain unresolved. No item constitutes production certification.

| Finding | Evidence-based claim that is supportable | Disposition / prohibited inference |
|---|---|---|
| SM-H1 | Skipped or missing mandatory tests fail the local evidence gate | Synthetic corrected; does not prove real CI authenticity |
| SM-H2 | Golden 32-request replay rejects inconsistent counters / over-blocks | Synthetic corrected; not arbitrary workload integrity |
| SM-H3 | Receipt uses verifier recording time; expiry rechecked in transaction | Synthetic corrected **and operationally qualified**; no externally trusted time |
| SM-H4 | Recorded material events block further simulated approval | Synthetic corrected **and operationally qualified**; no real change ingestion or reapproval |
| SM-M1 | Checked-out register values are trusted over caller sibling hashes | Qualified; repository roots are not independently immutable |
| SM-M2 | Configured local ledger rejects tested alternate/replay paths | Qualified; no durable externally protected receipt history |
| SM-M3 | Role separation and differing fixture keys are enforced | Qualified; no actual IAM or signing-key nonrepudiation |
| SM-M4 | Blank missing risk-owner roles fail closed | Synthetic corrected; does not establish genuine owner identity |
| SM-M5 | Fixed research ceilings cannot be expanded by caller policy | Synthetic corrected; fictional USD bound is not organizational risk capacity |
| SM-M6 | Purpose oracle, policy copies and malformed consent cases are tested | Qualified; object-level Python bypass outside model |
| SM-M7 | Recovery retest binds checked source bytes to digest | Qualified; external sandbox/source origin and all caller result flags not independently attested |
| SM-M8 | Current local evidence/manifest checked against source and commit | Qualified; CI issuer and artifact custody not externally authenticated |
| SM-L1 | Exact timezone-aware 90-day age handling tested | Synthetic corrected for covered age cases |
| SM-L2 | Specified malformed input cases fail closed | Synthetic corrected for covered classes only; not comprehensive fuzzing |
| SM-L3 | Fixed stream head comparisons detect demonstrated rewriting | Qualified; arbitrary history lacks external chain anchor |
| SM-L4 | Obsolete test / disposition descriptions reconciled | Synthetic documentation corrected; not review independence |
| SM-L5 | Over-blocks checked and replay exceptions narrowed | Synthetic corrected for tested local paths |

The historical **8 corrected / 9 qualified** count describes the *earlier* assessment. H3/H4 received additional tested synthetic fixes afterward yet remain operationally qualified. Do not turn this into a new unsupported numerical count of “fully closed” production findings.

## C. Statements to reject or rewrite before any article

| Unsupported statement | Acceptable correction |
|---|---|
| “All 17 vulnerabilities are fully closed.” | “The 17 findings received documented dispositions; several retain explicit trust-boundary qualifications.” |
| “Human approvals are authenticated and independently audited.” | “Approval is simulated using fixture principals and checked against the synthetic policy.” |
| “The system detects every model, permission or tool change.” | “The lab invalidates receipts when a supported material event is **explicitly recorded**.” |
| “This provides continuous enterprise authorization.” | “The lab demonstrates fail-closed authorization continuity checks for tested, recorded conditions.” |
| “SQLite receipts are tamper-proof.” | “The local configured ledger supports tested receipt consistency; privileged modification is outside the guarantee.” |
| “CI evidence is cryptographically verified as issued by GitHub.” | “Evidence is locally checked against reviewed manifest/source/commit assumptions; issuer identity is not independently attested.” |
| “USD 250,000 demonstrates risk capacity.” | “USD 250,000 is an illustrative research policy ceiling, not organizational loss-bearing capacity.” |
| “Claude certified the fixes.” | “A separate AI model supplied a technical review; subsequent remediations and tests were assessed internally.” |
| “Part 3 risk-acceptance policy has been adopted.” | “Part 3 v0.1 is a documented, unapproved research policy proposal.” |
| “After change, the system automatically reapproves.” | “It fails closed and requires revalidation; complete restoration is not implemented.” |

## D. Governance at Execution™ publication-ready research thesis (bounded)

> An approval should not be treated as permanent evidence of authorization. In this synthetic GEO-001 case, the test conditions, recorded operating baseline, policy and decision time are part of the approval's continuing validity. When a supported material event is recorded, the demonstrator invalidates the existing receipt status and blocks a new acceptance decision. The experiment demonstrates specific fail-closed checks, not enterprise-grade identity, automatic change discovery or independent audit assurance.

**Research result:** Tested synthetic consistency/invalidation behavior.  
**Research limitation:** Assumed fixture identities, host clock, fixed baseline, event registration and local ledger.  
**Unbuilt future work:** Authenticated event monitoring, controlled configuration history, immutable external audit storage and a human-authorized revalidation-and-resumption workflow.

## E. Release gate and traceable decision

**Engineering gate:** the earlier tested code snapshot and documentation commit `7905e4d` have successful two-version CI. Any new commit needs its own exact-head CI check.  
**Governance gate:** Part 2/Part 3 wording reconciled as a *proposal*; enterprise adoption not claimed.  
**Evidence gate:** Candidate article claims must map to rows C01–C08, disclose limitations and avoid Table C overclaims.  
**Independent assurance:** Not performed or claimed.  
**Publication and merge:** **NO GO pending explicit user approval and final exact-head verification.** This review creates no authorization to modify main, the website, or public channels.

**Prepared through AI-assisted reconciliation, not signed off by a real risk owner, human reviewer or Claude.**
