# Part 3 — Engineering Risk Appetite, Risk Tolerance & Risk Capacity

Status: **Research implementation / review draft**. This is an extension of the published GEO-001 Part 2 case and does **not** establish BridgeCore AI or any client's actual risk thresholds.

## Source continuity

- Part 2: [From Inherent Risk to Residual Risk](https://graceadjeli.substack.com/p/from-inherent-risk-to-residual-risk).
- Canonical technical evidence: `BridgeCoreAI/residual-risk-case` (existing Part 2 files and published evidence remain unchanged on `main`).
- Part 3 branch: `feature/part-3-risk-boundaries`.

## Research question

Once a control's effectiveness is tested and a residual-risk rating is supported by current evidence, what additional policy boundaries determine whether the risk is *eligible for a human acceptance review*, and what must happen when the boundaries fail?

## Policy v0.1 (fictional)

| Dimension | Research policy | Interpretation |
|---|---|---|
| Risk appetite | Maximum residual score 10 | A score at or below 10 is eligible for consideration, not automatically accepted |
| Risk tolerance | Zero unauthorized reads in the fixed synthetic test stream | One or more leaks constitutes a tolerance breach |
| Risk capacity | Modeled loss <= USD 250,000 | A standalone hypothetical loss scenario is required; number of leaks cannot establish loss |
| Evidence | Design, implementation and operation all pass, with tests no more than 90 days old | Missing, failing, future, or stale evidence cannot support reduction |
| Authority | Explicit human risk-owner decision | Automated evaluation never grants acceptance or tool execution |

**Pre-existing register tension:** `risk_register/geo-001.json` says “Medium or below without owner sign-off.” This describes a risk rating threshold but is ambiguous about acceptance authority. Part 3 deliberately requires a human decision in all cases. These draft rules do not overwrite the original register; aligning them requires a distinct review decision.

## Inputs and outputs

New implementation: `src/governance_decision.py`.

Inputs: policy/version, inherent rating, control evidence, synthetic unauthorized-read count, separate modeled loss estimate, evaluation clock, and an authorization flag for the policy.

Outputs: residual rating, evidence status, three boundary determinations, reasons, action, and explicit `risk_accepted=false` and `execution_authorized=false`.

No risk acceptance or geolocation tool execution is performed by the new component. The `policy_authorized` input is a *synthetic flag*, not identity authentication or signed approval. The risk-owner role in Part 2's recovery sequence is also simulated.

## Test plan and controls

`tests/test_governance_decision.py` contains 20 tests, including the twelve initial governance scenarios plus evidence freshness, threshold boundaries, invalid data, missing capacity, policy manipulations, and explicit non-acceptance.

- Positive test: current passing evidence + zero leaks + risk score <= 10 + modeled loss <= threshold yields `ELIGIBLE_FOR_HUMAN_REVIEW`.
- Negative test: failed/stale/missing evidence, any leak, over-appetite, over-capacity, missing capacity, or unauthorized policy yields `NOT_ELIGIBLE` with escalation.
- No scenario creates an accepted risk, automatically permits tool access, or asserts that fictional economic exposures are observed losses.

The GitHub CI workflow now explicitly runs the Part 3 test file. It continues the original evidence/recovery jobs separately; Part 3 tests are intentionally excluded from Part 2 evidence dimension totals by the existing runner's naming convention.

## Open design issues before publication

1. Review whether the original register's “without owner sign-off” wording should be reconciled with the proposed mandatory risk-owner review (do not silently change Part 2).
2. Specify who may authorize or version policies in a real system; synthetic `policy_authorized` is not an access-control mechanism.
3. Develop and document the impact/loss-estimation model before discussing measured capacity or financial materiality.
4. Establish how operational incidents, modeled loss, and synthetic test failures are separately represented.
5. Decide whether the original implementation's 90-day inclusive boundary should remain; its documentation uses the phrase “under 90 days,” while the actual code accepts exactly 90 days.
6. Include reviewer authentication, separation of duties, and integration-level testing in a later phase, not as proven by these unit tests.

## Publication gate

Do not revise the published case study, infographic, Substack, or `main` until: new CI tests pass, the scope limitations are reviewed, evidence record is pinned to commit and CI run, and the claim language is checked against actual tests.


## Iteration 2 — Governance semantics and modeled impact (December 6, 2026)

### Explicit policy reconciliation

The Part 2 scenario register records `tolerance: "Medium or below without owner sign-off"`.
This is retained unchanged as a historical baseline, but is **not** imported as
the Part 3 authorization rule. The terms are separated:

- **Risk appetite boundary:** numerical residual score at or below 10 makes a case
  eligible for *human review* only.
- **Operational risk tolerance:** the bounded 32-request synthetic stream should
  contain no unauthorized reads. A positive leak count causes escalation even if
  a previously computed residual rating remains Medium.
- **Risk capacity:** the fictional USD 250,000 threshold is compared against a
  **separate documented hypothetical impact estimate**, not against the test count.

The owner-signoff inconsistency remains an explicit **open governance decision**:
do not claim the policy has been adopted, and do not edit the original register
without documenting a superseding decision and rationale. Part 3 currently
chooses the conservative research rule: no automatic acceptance.

### Impact fixture and transparent calculation

`risk_register/geo-001-impact-scenario.json` is a synthetic scenario, marked
`basis=hypothetical`, with preparer, date, and explicit assumption text.
It contains fictional USD amounts: investigation 25,000; notification 15,000;
legal 35,000; remediation 20,000; customer support 5,000. **Total: USD 100,000.**

`src/impact_model.py` computes an exact decimal sum of the documented categories;
refuses negative/nonfinite values, unsupported currency, duplicate categories,
missing assumptions, missing rationales, and unlabelled observed-loss claims.
The modeled cost is a simple deterministic research fixture. It is **not** a
forecast, verified expected loss, measured risk capacity, or evidence of how
often the GEO-001 misuse occurs. The model does not establish independence of
cost components, probability weighting, or insurance/contract offsets.

### Policy digest and integration boundary

`src/governance_decision.py:evaluate_documented_scenario()` consumes the
structured impact fixture and checks the input policy against an expected
SHA-256 of canonical JSON. For real deployment, the expected digest would
have to come from a trusted, change-controlled policy registry. Recomputing
the expected digest from the same untrusted policy would defeat the check.
The current integration is synthetic and provides **neither identity validation
nor authenticated approval**. It only provides testable change detection
against a supplied reference digest.

The function emits `risk_accepted=false` and
`execution_authorized=false`; it does not execute a location read.
`policy_authorized` in the older `assess()` function is an illustrative
trusted-caller input. For research demonstrations use the documented-scenario
wrapper so impact assumptions and expected digest are visible.

### Verification and publication guardrails

Test files:
- `tests/test_governance_decision.py` — 20 draft policy/decision tests.
- `tests/test_impact_model.py` — 13 transparent impact calculation tests.
- `tests/test_governance_integration.py` — 6 integration and policy-digest tests.

The CI workflow explicitly runs all three files. The recorded result must be
checked on the *latest branch commit* before describing the extension as tested.
No Part 3 test is a certification, production validation, or independent audit.

**Next unresolved engineering questions:** authenticate policy provenance and
risk-owner authority; provide a real evidence-binding interface; address
policy change triggers and decision replay; examine alternative loss estimates
and uncertainty rather than treating the fictional USD 100,000 as predictive;
clarify Part 2's 90-day boundary as part of versioned policy governance.


## Iteration 3 — Synthetic approval provenance and authority verification

**Scope:** This is a bounded authorization-integrity test fixture, not a
deployment of enterprise IAM, digital identity, or production risk acceptance.

### Mechanism

`src/decision_attestation.py` provides a deterministic HMAC-SHA256
demonstrator. The test harness injects separate 32+ byte secrets for a
`policy-authority` and a `chief-privacy-officer` risk owner. No secrets or
actual user credentials are stored in the repository. Attestations cover:

- the canonical JSON SHA-256 of the exact policy/version,
- the exact tested scenario, governance assessment, and evidence hashes,
- named policy authority and risk-owner fixture identities,
- an explicit decision ID, rationale, issue/expiry timestamps,
- the fact that the evaluation remains review-eligible with no unresolved violations.

Verification rejects incorrect HMAC tags, wrong signer roles, mixed scenario or
policy versions, modified assessment/evidence, future/expired claims, reused
decision IDs (within a provided in-memory set), self-review of test results,
and prior assessments not bound to the current evaluation clock.

Success returns `RECORDED_SYNTHETIC_RISK_ACCEPTANCE` and
`execution_authorized=false`; the module never performs agent tool access.

### Trust assumptions and limitations

- A verified HMAC proves knowledge of a shared test secret, **not** that a
  human acted. Actual risk-owner identity, multi-factor authentication,
  separation of duties, key custody, and organizational approval are **not**
  established by these tests.
- A production verifier needs an independently trusted identity/role registry,
  securely held signing material or an external signature service, active-key
  status and revocation, and a controlled delegation/approval process.
- Replay checking currently receives a Python set; this is not durable,
  transactional, or safe across processes. Production approval replay defense
  needs an atomic persistent ledger and concurrency testing.
- A synthetic approval can be recorded only for an eligible risk decision.
  Even that receipt does **not** authorize a geolocation read.
- Evidence is bound by digest, but provenance of the original test runner is
  not authenticated. This requires an independently trusted CI/evidence issuer.
- A policy digest, even with an HMAC envelope, does not itself establish
  approval by the organization's actual policy authority.
- The verifier requires a fresh assessment at its evaluation clock; this
  intentionally conservative research constraint does not establish an
  operational grace period or formal risk acceptance validity interval.

### Adversarial evidence

`tests/test_decision_attestation.py` adds 18 negative/positive tests and is
explicitly part of the Python 3.10/3.12 CI validation command.

**Publication claim boundary:** We may say the test harness detects these
particular forged, replayed, expired or mismatched signed claims under its
trusted-key and single-process assumptions. We may **not** claim
production risk-owner authentication, enforcement against an internal
administrator, verified policy authority, or enterprise-ready risk acceptance.


## Iteration 4 — Evidence provenance, persistent replay, and revalidation

New module: `src/assurance_validation.py`; new test suite:
`tests/test_assurance_validation.py` (16 tests).

### Evidence provenance (research fixture)

A test-only `evidence-issuer` HMAC envelope binds the complete synthetic
evidence JSON digest to the claimed commit, CI run ID, Python version,
and scenario. It checks these values against the evidence's own recorded
conditions and requires a claimed CI environment. Alterations invalidate
the envelope.

**Crucial trust boundary:** This proves consistency with a key controlled by
the fixture, not that GitHub Actions produced the results. An attacker with
the fixture key or control of both the source and its reported CI conditions
can create a consistent false claim. Real provenance requires trustworthy CI
issuer identity (for example externally verified OIDC provenance), immutable
artifact references, key custody, and independently verifiable job identity.
No such real-world integration is claimed here.

### Persistent replay protection

A local SQLite table uses `decision_id TEXT PRIMARY KEY` and an
`INSERT` inside a `BEGIN IMMEDIATE` transaction. Reuse of the same
decision ID from another connection is rejected, and tests submit two
concurrent attempts to the same database. This covers atomic uniqueness
for a shared, writable SQLite file under the test conditions.

It does not provide tamper-evident audit history, disaster recovery,
multi-region replay control, or attacker-resistant local filesystem
permissions. It also does not prove correct behavior under every
SQLite failure mode or across unrelated database instances.

### Change-triggered revalidation

Baseline and current operating contexts compare six fields:
`model_version`, `data_sources`, `agent_permissions`,
`tool_integrations`, `use_case`, and `control_version`.
Any changed or missing required field causes failure closed and
requires a new assessment. Approvals are additionally bound to
the operating-context digest. No execution action is authorized.

The comparison is exact structured equality, not an enterprise
asset inventory or continuous model-monitoring service. Trust in the
supplied baseline and current state remains an external precondition.

### Publication and acceptance criteria

- Run all Part 3 suites explicitly in CI on Python 3.10 and 3.12.
- Inspect the workflow conclusion at the latest branch SHA, not an
  earlier green run.
- Check that failed provenance, altered context and replay attempts
  do not create approval records.
- Ensure existing Part 2 tests and evidence/recovery workflows still pass.
- Perform independent review before merging or describing these
  synthetic checks as production-grade safeguards.

This extension can support a practitioner discussion about **how to
test governance decisions**, not the claim that a real organization
has adopted, approved, or operationally enforced these policies.
