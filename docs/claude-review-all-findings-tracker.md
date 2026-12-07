# Claude second-model review — Remediation register (17 findings)

**Original reviewer evidence:** User-supplied `GEO-001_Part3_Second_Model_Technical_Review.md` and accompanying `common.py`, `p1.py`, `p2.py`, `mut.py`, `p3_skipped_tests_and_recovery.sh`. Preserve the original artifacts without editing or attributing subsequent remediation to Claude.

**Identifier convention:** **Second-Model Review (SM)** is our internal prefix for findings originating from Claude's review. H = High, M = Medium, and L = Low; e.g., SM-H1 is the first High-severity finding. It is not a standardized severity scheme or terminology assigned by Claude.

**Review classification:** Separate AI-model technical assessment, not a human audit.

**Working branch:** `feature/part-3-risk-boundaries`. Publication and merge: **ON HOLD**.

**Evidence snapshot:** GitHub Actions run https://github.com/BridgeCoreAI/residual-risk-case/actions/runs/47756336437 at commit `836f51e5c1969f4f18ca15fda92c88fe2b9eb697`. Python 3.10 and 3.12 both passed **160 Part 3 tests**; the skipped-operation end-to-end probe succeeded in proving a rejection; fresh CI evidence passed local artifact verification. The older 2026-11-16 evidence is labelled `HISTORICAL_UNVERIFIED`, not accepted as newly verified evidence.

**Previous closure snapshot:** See [Final 17-finding closure assessment](claude-final-closure-assessment.md). At that assessment **8 synthetic-scope corrections were closed and 9 findings were qualified** by remaining trust-boundary assumptions. Source tests were translated into regressions; original P01–P17 scripts were not re-executed verbatim against this changed API. No independent human approval or merge authorization is implied.

## Finding-by-finding status

| ID | Risk | Research-level correction / remaining limitation | Status |
|---|---|---|---|
| SM-H1 | Skipped tests recognized as pass | Required test manifest and execution counting; skipped/missing tests fail; isolated CI attack verifies residual stays 20 | Remediated / tested |
| SM-H2 | Signed but fictitious counters | Deterministic simulation rerun; compare full gate summary including chain head and over-blocks | Remediated / tested in fixed stream |
| SM-H3 | Caller controls freshness clock | Host UTC recording time now stored independently from caller assessment timestamp; re-check approval and policy validity inside SQLite recording transaction; reject backdating and expired authority | Corrected for local synthetic clock; externally attested clock remains open |
| SM-H4 | Caller supplies baseline and tests for different context | Pinned baseline revision and evidence-context digest; explicit change/incident/test-failure events invalidate prior receipts and transactionally block new acceptance even if supplied contexts remain unchanged | Corrected fail-closed for explicitly recorded fixture events; authenticated event ingestion and reapproval workflow remain open |
| SM-M1 | Trust hashes supplied beside data | Compare registered objects and hashes against repository controlled register and impact file; do not treat sibling supplied SHA as sole root of trust | Remediated for checked-out repo; immutable externally protected registry open |
| SM-M2 | Replay ledger is caller path, no post-record checking | Reject empty/invalid paths; optional `GEO001_LEDGER_PATH` for fixed store; receipt expiry, state inspection and test-only revocation | Remediated for configured single-file synthetic ledger (missing configuration fails closed); store remains not tamper-proof |
| SM-M3 | Identity string separation / same HMAC key across roles | Require different named policy authority, risk owner, tester and issuer; distinct fixture key values; normalized risk-owner/tester name match | Remediated for synthetic identity registry; real IAM, asymmetric signing open |
| SM-M4 | Missing risk-owner role fails open | Enforce non-empty role in policy and attestation verifier | Remediated / tested |
| SM-M5 | Signed policy can widen all ceilings | Policy must match repository draft; score ≤10, leak tolerance 0, age ≤90 days, USD modeled ceiling ≤250000 | Remediated for research register; enterprise adoption is not implied |
| SM-M6 | Oracle shares mutable gate policy; malformed consent; mutable location records | Deep-copy control policy, fixed immutable expected purposes, stricter consent/expiry validation, defensive read copies | Remediated for tested paths; direct access to Python object attributes remains outside threat model |
| SM-M7 | Recovery source hashed but gate object unrelated | Retest requires source path equal to gate class source path and matching digest | Remediated for local source: rerun exact SHA-256-checked corrected source bytes in isolated module; external source attestations and sandboxing remain out of scope |
| SM-M8 | Artifact / manifest not bound to verifier | Generate manifest with raw and canonical digests, source digest, commit; verify current CI artifact against local replay | Remediated for local generated CI; no external identity attestation |
| SM-L1 | Partial-day freshness mismatch | Use timezone-aware timedelta, reject 90d12h evidence and naive datetime | Remediated / tested |
| SM-L2 | Non-domain exceptions on malformed inputs | Public validation boundaries normalize malformed envelopes, non-JSON values, NaN, timestamps and invalid MACs; 19 new domain-error regressions; general fuzzing remains out of scope | Closed for covered malformed input classes |
| SM-L3 | Rewriteable unanchored hash chain | Current verifier compares against independent golden fixed-stream head and locally rerun simulation; external immutable anchor for arbitrary chains not provided | Partially addressed |
| SM-L4 | Stale `xfail` docstring and disposition | Adversarial test docstring corrected; historical documents now carry explicit snapshot warnings and links to current disposition; README updated | Closed for documentation coherence |
| SM-L5 | Ignored over-blocks and over-broad integrity exception | Gate summary comparison covers over-blocks; replay classification narrowed to unique decision ID | Remediated / tested in local simulation |

## Additional validation and release criteria

Passing CI means testable local research invariants hold; it **does not** close the external operational controls above. Do not call any remaining partial result certified or independent human assurance.

Required before releasing an article with broad assurance language:

1. If the article claims real identity, provenance or immutable historical approval, integrate authenticated external identity, issuer/artifact validation and a durable controlled ledger. Otherwise explicitly limit the publication to a synthetic demonstrator.
2. Review and document which remaining medium/low findings require further code corrections vs justified exclusions in a documented threat model. In particular SM-M2 and SM-M7 remain qualified for any claim beyond this fixed research lab.
3. Review the [proposed Part 3 decision-policy addendum v0.1](geo-001-part3-proposed-risk-decision-addendum-v0.1.md). The historical Part 2 rule is preserved; explicit owner review is a proposed Part 3 rule, not adopted enterprise policy.
4. Distinguish what the source records prove from what the test fixture assumes. Retain original Claude report and attach actual CI job evidence to final assessment.
5. Obtain the user's explicit merge/publication approval. No merge or publication has occurred.

**Current disposition: NO GO for merge and unqualified assurance publication.**

## Subsequent validation addendum

The authoritative synthetic ledger is now required through `GEO001_LEDGER_PATH`, including in read and revocation functions; an alternate caller-selected SQLite file or missing configuration is rejected. The tests install isolated ledgers through pytest fixtures. The recovery retest executes source bytes matching the recorded SHA-256, not the caller-provided preloaded gate object. The fixed-stream simulation result is also checked against its reviewed golden chain head. These are research-level consistency controls; external identity, an attested run, and filesystem-independent audit immutability remain outside the project.


## SM-H3/H4 follow-up engineering verification (December 7, 2026)

The earlier closure assessment is a historical snapshot. Subsequent corrective engineering is recorded in [SM-H3/H4 continuity remediation](sm-h3-h4-runtime-continuity-remediation.md). The newer executable CI snapshot, run [47756336437](https://github.com/BridgeCoreAI/residual-risk-case/actions/runs/47756336437), passed 160 tests on both Python 3.10 and 3.12 with isolated skip-test attack checks and local artifact verification.

- **SM-H3:** The synthetic receipt now uses a verifier-side recording time and checks approval and policy validity at that time. Host clock trust and fixture keys remain assumptions.
- **SM-H4:** All nine explicitly recorded material-event types trigger `REVALIDATION_REQUIRED`; prior receipts are not treated as current, and new receipts cannot be recorded while the fixed baseline has unresolved material events. This intentionally blocks further acceptance pending a new approved baseline; it **does not yet implement the complete revalidation/reapproval workflow**.
- Neither update establishes authentication of real monitoring, real risk owners, a trusted external configuration registry, or tamper-evident durable receipts. Their **operational assurance status remains qualified**.

The previous assessment's 8/9 classification is retained as a dated finding snapshot; it must not be interpreted as a current production certification or a fresh independent Claude assessment.


## Governance-policy reconciliation — December 7, 2026

**Documentation milestone complete (proposal only):** [GEO-001 Part 3 proposed risk-decision addendum v0.1](geo-001-part3-proposed-risk-decision-addendum-v0.1.md) records the direct conflict with Part 2 and separates the two versions without rewriting the Part 2 register or modifying executable policy. A residual score at or below 10 means eligibility for explicit risk-owner review, **not** auto-acceptance. The proposed continuity rule requires current evidence, an unexpired decision and unchanged recorded authorization conditions. Full baseline reapproval/unblocking remains unimplemented after SM-H4 events.

**Disposition gate:** Policy reconciliation is documented, not organizationally approved. This documentary change adds no new adversarial tests and does not resolve qualified external trust assumptions. Previous CI run 47756336437 applies to the earlier code snapshot; documentation-only changes require a new head-commit check before any claim about current-head CI. Keep merge/publication **ON HOLD**.
