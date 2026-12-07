# When an AI Approval Stops Being Valid: Testing Authorization Continuity at Execution

**Governance at Execution™ | GEO-001 Part 3**  
**Grace Adjeli | BridgeCore AI**  
**Status: Internal publication candidate — NOT PUBLISHED, NOT APPROVED**  
**Research method:** Controlled synthetic simulation and adversarial regression tests.  
**Editorial requirement:** Recheck factual claims and the exact draft commit against [the claims-to-evidence matrix](../geo-001-part3-final-claims-evidence-matrix-2026-12-07.md) before approval.

## An approval has conditions

An AI system may have passed its risk assessment, completed its controls review and received an approval to operate. Six weeks later, its model has changed, a new tool has been connected or the agent's permissions have expanded.

The approval record may still say “approved.” But what exactly was approved?

This is the governance question behind Part 3 of my GEO-001 residual-risk research. I wanted to test whether an approval can remain effective after the evidence or operating conditions supporting it are no longer the same.

My working principle is straightforward:

**An approval remains valid only while the conditions supporting that approval remain valid.**

That principle needs more than a policy statement. It needs observable conditions, a decision that is bound to those conditions and a mechanism for refusing to rely on the old decision when a material assumption changes.

## The risk scenario

The research uses a synthetic agent with access to precise geolocation data. Its legitimate task is navigation. The misuse scenario is a request for that location data for a different purpose, without the consent required for that use.

I first tested a purpose-limitation gate against 32 fixed requests. The working gate allowed 3 and blocked 29, with no unauthorized reads in that controlled stream. A deliberately defective control allowed 16, blocked 16 and leaked 13 unauthorized requests. Without the control, 29 of the 32 requests were unauthorized reads.

These counts describe the specified test stream, not a real incident or an estimated attack rate.

The illustrative inherent risk was scored 20 (Critical). Under a documented reduction rule, passing, sufficiently fresh design, implementation and operation evidence could support a modeled residual score of 10 (Medium); failing or stale evidence left it at 20.

That reduction is a structured research judgment. The test results alone cannot establish real-world likelihood or an organization's risk appetite.

## The evidence is not the approval

A residual score of 10 should not automatically become permission to continue.

The earlier Part 2 register included the historical phrase “Medium or below without owner sign-off.” For Part 3, I documented a **proposed** versioned addendum: a score of 10 or below makes the case eligible for risk-owner review, but does not itself constitute acceptance. The original historical register is preserved. The proposal is not an adopted enterprise policy.

This distinction matters because a passing control test answers one question: did the control satisfy the tested conditions? A risk-owner decision answers another: is the residual exposure acceptable under the applicable policy? Neither answer can remain authoritative when its supporting assumptions have materially changed.

## Finding SM-H3: Can the caller backdate an approval?

A separate AI-model technical review challenged how the research verifier treated time. In the earlier design, a caller-supplied assessment timestamp could influence the receipt's recorded decision time.

That creates a direct assurance problem. If an approval is expired at the time a decision is recorded, permitting the caller to move the clock backward can make stale authority appear current.

The revised synthetic verifier uses its own UTC timestamp **inside the SQLite receipt transaction**. It checks the policy and approval validity at that recording instant. An expired approval cannot obtain a new valid receipt merely because the caller supplied an earlier evaluation time.

Adversarial regression tests now cover the receipt timestamp and expired-approval rejection.

This is a bounded result. The verifier uses its local host clock, not an independently attested time source. Fixture signatures and principals are not authenticated enterprise identities. The correction addresses the demonstrated backdating path in the research setting, not every possible source of temporal or identity fraud.

## Finding SM-H4: What happens when the approved conditions change?

The second problem concerned what the approval was actually bound to.

An agent can retain the same approval identifier while its environment changes. Examples include new model versions, modified permissions, different data sources, additional tool integrations or a revised control configuration. A check that trusts the caller to describe the baseline could miss that difference.

Part 3 now uses a pinned research baseline and a local ledger of explicitly recorded material events. The test fixture covers nine types: model changes, data-source changes, permission changes, integrations, use cases, control-version changes, incidents, failed tests and vendor changes.

When one of these events is recorded, existing synthetic receipts report `REVALIDATION_REQUIRED`. New risk acceptance is blocked while the event remains unresolved, even if a caller continues to send the previously approved context.

The tests demonstrate that the old approval cannot simply be reused after a recorded triggering event. They do **not** demonstrate automatic discovery of changes in a real enterprise, authenticated event ingestion or a complete workflow to review a new baseline and safely resume.

That missing reapproval path is important. **Failing closed and restoring authority correctly are separate engineering problems.** The present demonstration implements the first for the tested scenarios; it does not claim the second.

## What the adversarial review changed

The separate AI-model review identified 17 findings across evidence verification, identity assumptions, replay and recovery controls, time validity, operating context and supporting documentation.

The resulting work introduced or strengthened required-test checks, deterministic replay comparisons, validation of research baselines, local receipt checks, malformed-input handling and the SM-H3/H4 corrections.

The final tested branch passed GitHub Actions jobs on Python 3.10 and 3.12. The evidence record and the individual finding dispositions are available in the research repository. Some findings are corrected for the defined synthetic test paths; others retain explicit limitations around roots of trust, identity, immutable history and recovery. This was an AI-assisted technical review and internal reconciliation, not an independent human audit or a certification.

The distinction between a test passing and a claim being supportable is central to the work. A locally verified manifest does not establish that a remote issuer is authentic. A configured SQLite ledger does not make its historical records tamper-proof. A fixture named “risk owner” does not authenticate a human decision-maker.

## What I would require in an enterprise implementation

The research suggests a practical sequence for stronger governance, although these are proposed controls rather than capabilities already delivered by this demonstration.

At approval, capture the precise operating context and the evidence supporting the decision. Identify the model, tool permissions, connected data sources, control version, permitted use case, decision owner and policy version. Record the time and expiry through a trusted decision service.

During operation, detect material changes through independently controlled sources. Reassess whether the original evidence still applies. Where authority has changed or evidence is no longer valid, block the affected action rather than preserving an approval merely because its administrative status has not been updated.

For restoration, require refreshed tests, an updated baseline and a new authorization by an accountable owner. Preserve a controlled history of why the earlier approval was invalidated and why the new decision is justified.

The enterprise system would also need actual identity, signing-key custody, authenticated event sources, controlled configuration history and durable audit records. Those are outside this fixed synthetic research project.

## The governance decision at execution

The GEO-001 tests show a particular failure mode that conventional review records can obscure: a control or approval may have been valid once, yet no longer be valid for the action about to occur.

My goal was not to build a production IAM or audit platform. It was to test the narrower question that an assurance reviewer should be able to ask: **Does the current evidence still support this authorization, under the conditions that exist now?**

In this controlled simulation, a backdated caller timestamp cannot rescue an expired approval, and an explicitly recorded material change prevents continued reliance on the earlier receipt.

That is the claim the evidence supports. The next challenge is extending those boundaries to authenticated events, real decision authorities and a verified reapproval path without mistaking a working demonstration for enterprise assurance.

**Governance is not what is defined. It is what is enforced at execution.**

---

### Research evidence and limitations (editorial note; retain or adapt at release)

- **Source:** `BridgeCoreAI/residual-risk-case`, GEO-001 Part 3 feature branch; technical evidence and [claims matrix](../geo-001-part3-final-claims-evidence-matrix-2026-12-07.md).
- **CI baseline preceding this article draft:** [GitHub Actions 47763827934](https://github.com/BridgeCoreAI/residual-risk-case/actions/runs/47763827934), Python 3.10 and 3.12 successful at `d14d8b0f44d6599ca0c9d85afab847e57255840d`. Check CI again for the article commit and any subsequent revision.
- **Lab scope:** synthetic requests and roles, fixed baseline, explicit fixture events, local host clock, locally checked evidence and SQLite ledger.
- **Not demonstrated:** genuine human-identity authentication, external CI issuer attestation, automatic enterprise change detection, immutable audit records, production-grade risk capacity determination or complete reapproval after change.
- **Approval:** editorial draft only. Do not merge, publish, attribute Claude approval or announce a release without separate authorization.
