# GEO-001 — Proposed Part 3 Risk-Decision Policy Addendum v0.1

**Status:** PROPOSED / NOT ADOPTED. Research governance reconciliation, December 7, 2026.  
**Applies to:** GEO-001 Part 3 synthetic research extension only; no enterprise authority or operational deployment.  
**Historical baseline:** `risk_register/geo-001.json`, Part 2, with `"tolerance": "Medium or below without owner sign-off"`.  
**Document owner:** BridgeCore AI research project (proposed text; no authenticated risk-owner acceptance).  
**Supersession:** NONE. This document does not modify or retrospectively approve the Part 2 register.

## Conflict and proposed resolution

Part 2's phrase “Medium or below without owner sign-off” makes a *risk-rating threshold* appear sufficient for acceptance. Part 3 instead models an explicit human risk-owner decision even if the calculated residual score meets the review threshold. The two statements cannot both describe the same approval rule without scope/version separation.

**Proposed Part 3 rule:** A residual score of **10 (Medium) or below** is only eligibility for *risk-owner review*, never automatic acceptance. A recorded risk-owner approval is necessary but not sufficient: the test evidence must pass, remain current and match the approved operating context; the policy and approval must remain valid at verifier-side receipt recording time; and no unresolved recorded material-change, failed-test, or incident event may exist. An approval loses effect upon expiry, revocation, material change or invalidated evidence. Resumption requires reassessment, fresh supporting evidence, and a newly authorized decision. The demonstrator currently **blocks** following recorded events; it does **not** implement the full reapproval/unblock procedure.

An untested, failing or stale control must retain the inherent illustrative risk score **20 (Critical)** under the research scoring rule. A score above 10 is **not eligible for the modeled acceptance path**. Illustrative loss modeling up to USD 250,000 is a *draft assessment ceiling*, not a statement of actual organizational risk capacity.

## Proposed decision workflow (normative only within the research proposal)

1. **Classify:** identify scenario, purpose, control version, owner role and material dependencies (agent permissions, model, tools, data sources, use case, control configuration, vendor functionality).
2. **Verify:** run required control tests and fixed replay; validate manifests, evidence time, context digest and pinned baseline. Missing, skipped, failed or stale evidence must fail closed.
3. **Evaluate:** apply the fixed illustrative likelihood/impact rule and score threshold; do not infer risk tolerance from a score alone.
4. **Review:** require an explicitly recorded risk-owner decision for eligible cases. Fixture principal strings are not real authenticated identities.
5. **Record:** use verifier-side UTC receipt time and enforce approval/policy validity within the local SQLite transaction.
6. **Continuously check:** unresolved recorded material change, incident or failed test invalidates current receipt status and blocks new acceptance even if the caller supplies the old context.
7. **Reassess before restoring:** obtain refreshed evidence, revised baseline and fresh risk-owner approval. This workflow is **future-state** beyond the current synthetic fail-closed demonstration.

## Reassessment triggers and ownership

| Trigger | Proposed handling | Scope of implemented enforcement |
|---|---|---|
| Agent permissions or identity scope changes | Hold previous approval; reassess least privilege and use-case fit | Explicit recorded permissions event blocks acceptance; no real IAM event ingestion |
| Model version or behavior changes | Revalidate behavioral and control assumptions | Explicit recorded model event |
| Agent-to-tool integration or vendor functionality changes | Revalidate authorization path and tool capabilities | Explicit integration/vendor events |
| New or changed data source | Reassess consent, sensitivity, purpose and impact | Explicit data-source event |
| New use case or purpose | Reassess scope and legal/control assumptions | Explicit use-case event |
| Control version/configuration changes | Retest and update approval basis | Explicit control-version event |
| Failed mandatory test or material incident | Invalidate claim; investigate, remediate and retest | Explicit failed-test/incident events |
| Elapsed evidence age, expiry or revocation | Deny acceptance under the relevant rule | Tested local verification/receipt checks |

Proposed accountability: risk owner makes the acceptance decision; designated control/test owner supplies evidence; system/security owner verifies changed technical conditions; policy authority maintains policy version. These are **proposed role assignments**, not verified appointments or signatures.

## Relationship to existing artifacts

- **Part 2:** `risk_register/geo-001.json` remains the historical input and is not silently rewritten.
- **Part 3 executable rules:** the checked-in synthetic policy and verifier are the evidence of what the demo actually enforces. This proposed addendum cannot itself change runtime behavior.
- **SM-H3 / SM-H4:** see `docs/sm-h3-h4-runtime-continuity-remediation.md`. Host clock, event origin, identities, local ledger durability and end-to-end reapproval remain qualified.
- **Adoption gate:** any real enterprise policy requires identified approving authority, risk acceptance, effective date, version control and deployment validation. No such adoption is asserted here.

## Publication-safe wording

“In this synthetic GEO-001 extension, a Medium residual score permits review but does not grant acceptance. A recorded approval is treated as valid only while its tested evidence, time validity and recorded operating assumptions remain valid. The local demonstration fails closed after explicitly registered material events; it does not authenticate enterprise principals or automatically discover configuration changes.”

**Disposition:** Draft reconciliation prepared; no enterprise approval, merge or publication authorization.