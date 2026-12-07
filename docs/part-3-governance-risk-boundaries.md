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
