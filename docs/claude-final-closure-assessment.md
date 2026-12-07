# GEO-001 Part 3 — Final adversarial finding-disposition review

**Finding identifier convention:** **Second-Model Review (SM)** identifies findings originating from Claude's second-model assessment; H = High, M = Medium, L = Low. For example, SM-H1 is the first High-severity finding. SM is an internal tracking prefix, not an industry standard or a designation supplied by Claude.  
**Review type:** AI-assisted internal closure assessment, **not** Claude sign-off and **not** independent human assurance  
**Basis:** Original user-provided Claude report dated December 6, 2026 (17 findings; P01–P17 and mutation probes), corrected feature branch, source inspection and GitHub Actions evidence  
**Research scope:** Deterministic synthetic GEO-001 purpose-gate simulation, fictional loss assumptions, fixture identities, single trusted checkout and configured SQLite ledger  
**Source branch:** `feature/part-3-risk-boundaries`  
**Publication/merge decision:** **NO GO** for unconditional assurance claims, external compliance claims, production-readiness claims, or merging without user authorization

## Evidence and testing method

- Reconciled all 17 findings against actual corrected code and associated tests.
- Inspected the original Claude review and its P01–P17 probe descriptions. Most attack conditions were translated into committed mandatory pytest regressions. **Claude's supplied probe scripts were not rerun byte-for-byte**, because they target an earlier clone and fixture API, including absolute `/tmp/rr` paths. Do not represent regression translation as verbatim reproduction or Claude's endorsement.
- Evidence-based validation: GitHub Actions run https://github.com/BridgeCoreAI/residual-risk-case/actions/runs/47753058890, commit `afb527d1e786e6b28e796800e4e38664f953c2e0`. **146 Part 3 tests passed on Python 3.10 and 146 on Python 3.12**. Each run also passed original evidence/recovery steps, current-checkout artifact verification and an isolated skipped-operation attack (correctly keeping residual risk at 20).
- The new malformed-input suite covers null envelopes, null outer arguments, NaN evidence, invalid MACs, malformed JSON and timestamps. This specifically addresses the earlier SM-L2 exception-hygiene deficit.
- `main` remained at `0bf9162e9b2a3fb78dd1f6084a5fe2d917514ab6` when checked. All corrections remain in the feature branch.

## Finding-by-finding disposition

**Status terminology:** *Closed — synthetic scope* means the specific demonstrated bypass is rejected by the reviewed demo/tests. *Qualified / open external dependency* means a partial correction exists but one or more requirements or independent trust guarantees from Claude's original finding are not fully supplied. These statuses are **not** auditor closure.

| Finding | Corrected behavior and evidence | Closure |
|---|---|---|
| **SM-H1** | Required test manifest; failed, missing, skipped and xfail JUnit tests cannot support passing evidence. CI attack skips all operation tests; risk stays 20 Critical | **Closed — synthetic scope** |
| **SM-H2** | Independently reruns fixed 32-request simulation, checks full summary and reviewed golden `chain_head`; re-signed contradictory counters fail | **Closed — fixed stream only** |
| **SM-H3** | Supplied evaluation time must be within 60 seconds of verifier host clock; backdated approval replay attacks fail. However, `recorded_at` still derives from the accepted evaluation-time argument, and approval/evaluation/recording are not fully separated | **Qualified; further design work** |
| **SM-H4** | Evidence includes operating-context digest and cannot be reused against a changed fixed baseline; caller cannot override pinned research baseline. The production event/incident triggers and versioned trusted configuration history are not implemented | **Qualified; fixed baseline only** |
| **SM-M1** | Inherent risk, impact scenario and policy cross-checked against checked-out `risk_register` reference files, so matched attacker-supplied SHA alone fails. Caller hash arguments remain for compatibility and repo files are not externally immutable | **Qualified; local repo trust** |
| **SM-M2** | Configured `GEO001_LEDGER_PATH` required; empty/other paths rejected, records have status/expiry and can be inspected/revoked in fixture tests. SQLite replacement/deletion and external authorization are not prevented by a tamper-evident store | **Qualified; local ledger only** |
| **SM-M3** | Different principals, normalized names, distinct fixture keys, producer and issuer roles. Symmetric HMAC does not authenticate actual people or provide non-repudiation | **Qualified; fixture identities only** |
| **SM-M4** | Missing or blank risk-owner policy role is rejected rather than matching a missing principal role | **Closed — synthetic scope** |
| **SM-M5** | Policy pinned to versioned research file and fixed ceilings (review score <=10, leak tolerance 0, evidence <=90 days, fictional modeled loss <=USD 250,000) | **Closed — research policy only** |
| **SM-M6** | Independent immutable oracle, copied gate policy, malformed consent denied and logged, defensive record copies. Direct Python access to `_gate`/`_records` remains outside the simulation's security boundary | **Qualified; defined access path only** |
| **SM-M7** | Recovery checks corrected source SHA/path and executes exact checked source bytes for local retest rather than the caller's preloaded Gate instance. This does not sandbox arbitrary corrected code or independently verify the caller-supplied `regression_passed` flag | **Qualified; residual trust in local source and flag** |
| **SM-M8** | Generated manifest contains raw/canonical evidence digests, checked source hash and Git commit; current checkout evidence validated against local rerun. Historic artifact remains `HISTORICAL_UNVERIFIED`; CI identity is not externally attested | **Qualified; local provenance only** |
| **SM-L1** | Exact timezone-aware timedelta comparison resolves 90 days plus 12 hours discrepancy and rejects naive timestamps | **Closed — synthetic scope** |
| **SM-L2** | Domain-boundary normalization and mandatory malformed-input regression suite: null envelopes/fields, bad timestamp/MAC, NaN signed claim and evidence fail closed | **Closed for covered classes; broader fuzzing not performed** |
| **SM-L3** | Independent golden chain head catches rewrites of the fixed 32-request summary. Arbitrary audit chain histories have no external immutable anchor | **Qualified; fixed-stream only** |
| **SM-L4** | Adversarial tests no longer claim current `xfail`; historical reports labeled as snapshots and linked to current tracker; README reconciled with tested scope | **Closed — documentation consistency** |
| **SM-L5** | Verifier checks over-blocks as part of complete simulation match; SQLite IntegrityError distinguishes unique decision replay from other constraint failures | **Closed — tested local paths** |

**Bounded disposition summary:** 8 findings have specific test-supported fixes sufficiently closed **for the synthetic research scenario** (H1, H2, M4, M5, L1, L2, L4, L5); 9 findings retain qualified or incomplete trust-boundary requirements (H3, H4, M1, M2, M3, M6, M7, M8, L3). None is declared closed for a production enterprise environment.

## Material remaining engineering and governance decisions

1. **Time and approval separation (H3):** Use actual verifier-side recording time and bounded evaluation-to-decision drift; do not rely on caller-controlled `recorded_at`.
2. **Event-driven reapproval (H4):** Add recorded incident/failed-test events and a versioned baseline source, with a case of changed permissions and unchanged caller-provided baseline still rejected.
3. **Independent roots of trust (M1/M3/M8):** External registry custody, actual issuer identities and authenticated signing are outside the current lab. Do not describe fixture HMAC as human authentication or provenance of real GitHub Actions jobs.
4. **Authorization continuity (M2):** A controlled, tamper-evident ledger would be necessary for enterprise replay and revocation claims. Local SQLite status/expiry does not give this guarantee.
5. **Test environment and recovery trust (M6/M7/L3):** Python object-level bypass, execution of untrusted corrected code and full external chain anchoring are not solved by the deterministic unit simulation.
6. **Risk policy:** The original Part 2 statement `Medium or below without owner sign-off` remains historical; Part 3's explicit risk-owner decision rule is an unapproved proposed addendum. Risk capacity is **not** demonstrated by a fictional monetary threshold.

## Permissible research conclusion

Under controlled synthetic inputs, required tests, a fixed deterministic request stream and reviewed local reference values, the demonstrator detects the specific evaluated evidence and decision inconsistencies. It does **not** prove production-grade CI authenticity, human authority, enterprise risk appetite/tolerance/capacity, tamper-proof receipts or independent assurance.

A narrowly described **research findings article** could discuss both corrected bypasses and residual trust boundaries once the user approves the claims. A publication stating that all 17 issues are fully resolved, or advertising independent assurance, would not be supported.

## Release decision

**NO GO for merge and unqualified assurance publication.** No `main` updates, website edits, posts, or external releases were part of this closure review. Further remediation of qualified findings is recommended before an implementation-complete claim. A separate human review remains optional for clearly attributed synthetic research, but mandatory if a later release claims an independently reviewed or certified system.
