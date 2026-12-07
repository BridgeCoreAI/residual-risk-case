# GEO-001 Part 3 — Second-Model Review (SM): H3/H4 Engineering Remediation

**Scope:** Synthetic research demonstrator. This is an AI-assisted engineering record, not an independent human review or production authorization claim.

**Branch:** `feature/part-3-risk-boundaries`; `main` unchanged; no publication authorized.

## SM-H3: Decision validity at receipt recording

**Previous issue:** An approved assessment and receipt used a caller-provided evaluation clock. A caller could backdate an otherwise expired approval or control the recorded decision time.

**Changes:**
- Existing bound (caller evaluation timestamp must be within 60 seconds of verifier host UTC time) retained for compatibility with signed assessment fixtures.
- After the assessment and signers are verified, the verifier obtains its **own UTC recording timestamp inside the SQLite transaction**.
- The verifier checks policy and approval expiry and approval issue times against that recording instant; expired authorizations cannot be inserted.
- The stored `recorded_at` and returned receipt use the verifier's time, not the caller-supplied `now`.

**Adversarial tests:** `tests/test_h3_h4_continuity.py` checks the stored/returned receipt is at verifier host time and rejects an approval expired by recording time.

**Limitations:** Host-clock integrity is assumed (no independent time-attestation service). The historical assessment still uses a caller evaluation timestamp for fixture signing within the 60-second tolerance.

## SM-H4: Material change and incident triggers

**Previous issue:** A caller-controlled baseline could conceal a changed model, permission or tool configuration. Prior fixes pinned a single research baseline and contextual evidence hash but did not record change events.

**Changes:**
- The synthetic configured SQLite ledger now also contains an append-only-by-API `material_events` table with event identifier, event type, verifier timestamp, pinned baseline revision and a digest of event details.
- `record_material_event()` accepts nine enumerated event types: model, data source, permissions, integration, use case, control version, incident, failed test and vendor change.
- Existing synthetic receipts return `REVALIDATION_REQUIRED` after any recorded material event even if the caller continues supplying the original unchanged context.
- New risk-acceptance insertions are rejected inside `BEGIN IMMEDIATE` while material events remain. The check is in the same transaction as receipt creation to avoid a concurrent approval/event race in this **single-file** research database.
- The pinned baseline revision `geo001-context-v1` is stored in each receipt.

**Adversarial tests:** Existing approvals invalidate after event registration; all nine event classes block new acceptance, even when caller baseline/current context still match; unauthorized and unknown events fail closed.

**Limitations:** Event ingestion uses an explicit simulated fixture authority flag, **not authenticated IAM or real monitoring**. The lab deliberately fails closed after material events; a complete new-baseline approval/revalidation and unblock workflow is **not implemented**. The local SQLite file can be removed or modified by a filesystem-privileged actor. No enterprise-config inventory or external append-only audit service has been integrated.

## Evidence and release boundary

The exact CI run and test counts should be recorded only after the revised feature-branch workflow has completed successfully on Python 3.10 and 3.12. Test success proves controlled synthetic cases, not actual enterprise authorization continuity.

Keep SM-H3 and SM-H4 **qualified for production or end-to-end operational assurance**, even after their specified research attacks are rejected.

**No merge, publication, external integration or risk-owner approval is implied.**
