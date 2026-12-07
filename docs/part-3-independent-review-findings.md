> **Historical findings snapshot — not current control status.** This document records the initial internal review and expected-failure (`xfail`) tests *as they existed at that time*. Those three probes were later converted into required passing regressions. The current 17-finding remediation and outstanding assurance limitations are tracked in [Claude findings tracker](claude-review-all-findings-tracker.md). Do not interpret this historical NO-GO and xfail narrative as the latest CI result. The reviewer was an AI assistant, not an independent human auditor.

# Part 3 — Independent-style technical review (internal, draft)

**Review date:** 2026-12-06 (America/New_York)  
**Scope:** GEO-001 Part 3 feature branch, through commit `6fbc9671`; review probes in `tests/test_independent_review_findings.py`.  
**Reviewer status:** Assistant-led source review and automated adversarial probes, **not** an independent external audit.  
**Disposition:** **NO GO for merge or assurance publication** until high-severity findings are remediated, retested, and separately reviewed. Part 2 `main` remains unchanged.

## Method

Read the actual implementation of `src/governance_decision.py`, `src/impact_model.py`,
`src/decision_attestation.py`, `src/assurance_validation.py`, and the
corresponding tests. Trace data dependencies across evidence generation, policy
provenance, eligibility evaluation, approval verification, and receipt insertion.
Introduce intentionally contradictory, *resigned* assessment records. A
cryptographic hash authenticates the exact bytes, but a signed invalid decision
must still be refused.

Each of the first three findings has an expected-failing regression probe
(`pytest.mark.xfail(strict=True)`). In CI, an `xfailed` test means the
security assertion **failed** under the current implementation; it must not
be counted as assurance that the control works.

## Findings

### IR-01 — HIGH — Accepted assessment is not independently recalculated

**Path:** `validate_and_record() -> verify_decision()`  
**Observation:** The verifier checks the assessment hash and
`decision == ELIGIBLE_FOR_HUMAN_REVIEW` and lack of reasons, but does not
re-evaluate residual score and boundary booleans from trusted policy,
registered inherent risk, evidence, and impact inputs. A self-consistently
re-signed favorable assessment can change `effective_residual.score`
without automatic rejection.  
**Probe:** `test_review_ir01_overscored_assessment_must_be_rejected`.  
**Remediation:** Derive the assessment inside the trusted validation boundary
using a pinned, trusted inherent-risk register, the endorsed impact scenario,
actual test results, and the pinned policy; compare all derived decision
fields or entirely reject caller-supplied decision status. Maintain fixture
signing to verify chain of custody, not risk truth.  
**Release gate:** Normal (non-xfail) test must pass, including mutated scores,
boundary booleans and policy data.

### IR-02 — HIGH — Unauthorized read count lacks a trusted evidence derivation

**Path:** `assess(...observed_leaks=...)` and `validate_and_record()`  
**Observation:** An unsigned caller-supplied leak count is incorporated into
the risk decision. Issuer attestation on independent evidence is verified, but
the model does not require `observed_synthetic_leaks` to match a signed,
reproducible 32-request simulation outcome. A resigned favorable assessment
can report 13 leaks and still be considered eligible.  
**Probe:** `test_review_ir02_positive_leak_count_with_review_eligible_must_be_rejected`.  
**Remediation:** Require stable simulation configuration, expected request count,
source hash / CI evidence identity and verified aggregate counters; derive
tolerance directly from verified test evidence, not a separate caller input.
Represent no-simulation and unparseable evidence as unknown / fail closed.  
**Release gate:** Normal regression tests reject mismatched, missing and
tampered counts, including compromised-test claims and absent records.

### IR-03 — HIGH — Capacity test can accept contradictory impact totals

**Path:** `assessment.impact_model` -> `verify_decision()`  
**Observation:** The verifier does not recalculate the sum of cost components or
compare the computed impact with the decision's capacity flag and threshold.
A signed record can claim a USD 400,000 modeled total with a favorable capacity
decision under the USD 250,000 fictional boundary.  
**Probe:** `test_review_ir03_excess_capacity_impact_must_be_rejected`.  
**Remediation:** Recompute `estimate_impact()` from a versioned impact source,
bind its exact digest to the approval, and derive the capacity determination
inside the trusted decision boundary. Do not treat the fictional threshold as
actual enterprise capacity.  
**Release gate:** Normal regression tests enforce recomputed sum, thresholds,
scenario identity, assumptions, and no unsupported overrides.

### IR-04 — MEDIUM — Synthetic issuer key does not prove external CI provenance

**Path:** `validate_evidence_issuer()`.  
**Observation:** An injected HMAC issuer can sign a fabricated but internally
consistent record (including a claimed CI ID). This is expressly documented by
the project.  
**Remediation:** If production assurance is desired, verify provenance through
a separately trusted CI issuer with run identity, artifact digest, repository
and commit identity, key custody/rotation, and authenticated evidence retrieval.
For the research publication, retain the explicit synthetic-only boundary.

### IR-05 — MEDIUM — SQLite uniqueness is not a tamper-evident decision history

**Path:** `validate_and_record()` SQLite receipt table.  
**Observation:** Atomic uniqueness for a shared SQLite file was tested, but a
filesystem administrator can alter or delete rows; separate databases do not
share replay state.  
**Remediation:** Define the threat model for ledger manipulation, durability,
recoverability, and key custody. For this demonstrator, describe only
single-file atomic uniqueness and no execution permission.

### IR-06 — GOVERNANCE — Prior owner-signoff wording remains unreconciled

**Path:** `risk_register/geo-001.json` vs Part 3 draft policy.  
**Observation:** Part 2 states "Medium or below without owner sign-off";
Part 3 requires explicit review in every case.  
**Remediation:** Document an explicit superseding policy decision, responsible
role, effective date, and rationale before claiming consistency. Do not silently
rewrite published Part 2 records.

### IR-07 — LOW — Evidence freshness boundary wording

**Path:** `src/rating.py` and Part 3 tests.  
**Observation:** The current implementation accepts an age of exactly 90
days, while some descriptions say evidence is "under 90 days."  
**Remediation:** Standardize on "no more than 90 days" (inclusive), or version
a strictly-less-than change and regression-test it.

## Review outcome and next steps

1. Treat IR-01, IR-02 and IR-03 as **release blockers**; do not interpret
   the expected-failing review probes as passing tests.
2. Implement trusted recomputation and evidence-bound leak counts, with
   positive, negative and mutation tests. Convert all three expected failures
   to normal passing regression tests before changing the review status.
3. Pin the remedial commit and both Python 3.10 / 3.12 CI runs. Inspect for
   `xfailed` / `xpassed` outcomes, not just green overall workflow status.
4. Request review by a distinct human/code reviewer before merge/publication.
5. Keep `main`, the BridgeCore AI site, infographic, and Substack publication
   unchanged until the release blockers are closed.

**Scope limitation:** These findings are based on code inspection and synthetic
fixtures. No exploitation of a production AI system, external CI provider,
or real organization has been performed.


## Remediation update — December 6, 2026 (Eastern Time)

**Engineering remediation of IR-01, IR-02, and IR-03: provisionally complete.**
The original three `xfail` probes were converted to ordinary mandatory
regression assertions. Ten additional mutation tests were added in
`tests/test_remediation_regressions.py`.

Implementation: `src/assurance_validation.py` now calls
`recompute_verified_assessment()` before approving or storing a decision.
The function independently re-evaluates the submitted assessment using:

- a registered inherent-risk rating matched against an externally supplied
  expected reference digest;
- a registered hypothetical impact input matched against an expected digest,
  with cost components recalculated by `estimate_impact()`;
- zero-or-positive unauthorized reads derived from the
  `evidence.simulation.results.gate_on` record, requiring 32 requests,
  consistent allowed/blocked counts, and `chain_verified=true`;
- the tested policy, evidence freshness and existing GEO-001 residual-risk
  reduction logic. Every field in the resulting assessment is compared to
  the submitted record before the signed approval can be recorded.

**Validation:** CI run
https://github.com/BridgeCoreAI/residual-risk-case/actions/runs/47739105347
at executable commit `a95c983bc0c3db799865b98dec9f9026c3e2504c`
recorded **86 passed on Python 3.10 and 86 passed on Python 3.12**,
with zero `xfail` or `xpass` results in the explicit Part 3 suite.
This includes the original 3 review tests and 10 additional remediation
regressions, plus the prior 73 tests. Existing evidence/recovery jobs passed.

**Remaining review gates — not closed by these tests:**
- The input digests must truly originate from an independently trusted,
  access-controlled registry. Re-deriving the digests from attacker-controlled
  content would nullify this safeguard.
- A signed synthetic summary may still be fabricated by an attacker with the
  fixture issuer secret. These tests cannot establish that a real GitHub Actions
  run produced the supplied 32 requests; external provenance is still required
  for a production claim.
- `chain_verified=true` is itself a signed summary field; the validation
  layer does not independently replay the complete 32-entry chain.
- Actual IAM, key custody, revocation and risk-owner authentication remain
  absent; SQLite is not a tamper-evident enterprise audit log.
- The Part 2 owner-signoff terminology still requires an explicit governance
  decision and human reviewer attestation.

**Disposition:** High-severity code-path consistency bypasses IR-01/02/03
are remediated within the synthetic demonstrator, subject to an independent
reviewer confirming the fix. **Still NO GO for merge or public assurance
claims** until separate review and remaining scope/wording decisions are resolved.
