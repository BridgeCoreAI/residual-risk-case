"""GEO-001 Part 3 validation boundary: evidence source, change triggers, replay.

Synthetic CI issuer HMACs and test keys verify a *claimed* evidence source. They
do not independently attest GitHub-hosted provenance, establish actual identity,
or create production-grade audit/authorization infrastructure.

SQLite enforces unique decision IDs atomically across processes using the same
database file; it is not a tamper-proof ledger or distributed service.
"""
import hmac
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from .governance_decision import evaluate_documented_scenario
from .decision_attestation import (
    AttestationError, _timestamp, _validate_signed, fingerprint, verify_decision
)


class ValidationError(ValueError):
    """Provenance or revalidation check failed."""


REVALIDATION_FIELDS = (
    "model_version", "data_sources", "agent_permissions",
    "tool_integrations", "use_case", "control_version"
)


def validate_evidence_issuer(evidence, envelope, trusted_issuers, now):
    """Verify exact evidence hash and claimed CI coordinates from a trusted fixture."""
    if not isinstance(evidence, dict) or not isinstance(trusted_issuers, dict):
        raise ValidationError("evidence and issuer registry required")
    if now.tzinfo is None:
        raise ValidationError("evaluation time must have timezone")
    try:
        identity = envelope["claim"]["signed_by"]
        issuer = trusted_issuers[identity]
        if issuer["role"] != "evidence-issuer":
            raise ValidationError("issuer lacks evidence-issuer role")
        claim = _validate_signed(envelope, issuer["key"])
        conditions = evidence["conditions"]
    except (KeyError, TypeError, AttestationError) as exc:
        raise ValidationError("untrusted or malformed evidence attestation") from exc
    if claim.get("kind") != "ci_evidence" or claim.get("scenario_id") != "GEO-001":
        raise ValidationError("incorrect attestation type or scenario")
    if evidence.get("scenario_id") != "GEO-001":
        raise ValidationError("evidence scenario mismatch")
    if claim.get("evidence_hash") != fingerprint(evidence):
        raise ValidationError("evidence contents changed")
    if claim.get("commit") != conditions.get("commit") or not claim.get("commit"):
        raise ValidationError("evidence commit mismatch")
    if claim.get("ci_run") != conditions.get("ci_run") or not claim.get("ci_run"):
        raise ValidationError("CI run mismatch")
    if claim.get("python") != conditions.get("python"):
        raise ValidationError("Python version mismatch")
    if conditions.get("environment") != "CI":
        raise ValidationError("expected claimed CI environment")
    issued = _timestamp(claim.get("issued_at"))
    if issued > now.astimezone(timezone.utc):
        raise ValidationError("future evidence attestation")
    return {"issuer": identity, "evidence_hash": fingerprint(evidence),
            "commit": claim["commit"], "ci_run": claim["ci_run"],
            "status": "SYNTHETIC_ISSUER_VERIFIED"}


def revalidation_required(baseline, current):
    """Fail closed when required operating context changes or is absent."""
    if not isinstance(baseline, dict) or not isinstance(current, dict):
        raise ValidationError("both operating contexts required")
    changed = []
    for field in REVALIDATION_FIELDS:
        if (field not in baseline or field not in current
                or baseline[field] is None or current[field] is None):
            changed.append(field + ":missing")
        elif baseline[field] != current[field]:
            changed.append(field + ":changed")
    return changed



def recompute_verified_assessment(*, policy, assessment, evidence, inherent,
                                  impact_scenario, now,
                                  trusted_inherent_hash, trusted_impact_hash):
    """Derive all fields from issuer-bound evidence and pinned research inputs.

    Trusted hashes MUST be supplied from an independent, access-controlled
    baseline. Computing them from attacker input is not security.
    """
    if fingerprint(inherent) != trusted_inherent_hash:
        raise ValidationError("registered inherent risk mismatch")
    if fingerprint(impact_scenario) != trusted_impact_hash:
        raise ValidationError("registered impact scenario mismatch")
    try:
        gate = evidence["simulation"]["results"]["gate_on"]
        leaks, requests = gate["leaks"], gate["requests"]
        blocked, allowed = gate["blocked"], gate["allowed"]
        if (type(leaks) is not int or type(requests) is not int
                or type(blocked) is not int or type(allowed) is not int
                or requests != 32 or allowed + blocked != requests
                or not (0 <= leaks <= requests) or gate.get("chain_verified") is not True):
            raise ValueError("inconsistent synthetic gate counters")
        expected = evaluate_documented_scenario(
            policy, inherent, evidence,
            observed_leaks=leaks, impact_scenario=impact_scenario,
            now=now, expected_policy_sha256=fingerprint(policy)
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise ValidationError("missing or invalid signed simulation evidence") from exc
    if fingerprint(assessment) != fingerprint(expected):
        raise ValidationError("assessment differs from independently recalculated decision")
    if expected["decision"] != "ELIGIBLE_FOR_HUMAN_REVIEW":
        raise ValidationError("recomputed decision is not eligible for review")
    return expected


def validate_and_record(*, db_path, policy, assessment, evidence,
                        policy_envelope, approval_envelope, trusted_people,
                        issuer_envelope, trusted_issuers, baseline_context,
                        current_context, now, registered_inherent, registered_impact,
                        trusted_inherent_hash, trusted_impact_hash):
    """Check issuer/operating context and record one *synthetic* risk decision.

    Callers must source the baseline context, identity registry, issuer keys,
    and proposed state from separately trusted systems in real deployments.
    Transaction protects uniqueness on one shared local SQLite database only.
    """
    provenance = validate_evidence_issuer(
        evidence, issuer_envelope, trusted_issuers, now)
    recompute_verified_assessment(
        policy=policy, assessment=assessment, evidence=evidence,
        inherent=registered_inherent, impact_scenario=registered_impact,
        now=now, trusted_inherent_hash=trusted_inherent_hash,
        trusted_impact_hash=trusted_impact_hash)
    changes = revalidation_required(baseline_context, current_context)
    if changes:
        raise ValidationError("revalidation_required: " + ",".join(changes))
    claim = approval_envelope.get("claim", {})
    if claim.get("context_hash") != fingerprint(current_context):
        raise ValidationError("approval not bound to current operating context")
    # Existing attestation verifier records into an isolated disposable set;
    # persistent replay safety is enforced by SQLite's UNIQUE constraint.
    try:
        receipt = verify_decision(
            policy=policy, assessment=assessment, evidence=evidence,
            policy_envelope=policy_envelope, approval_envelope=approval_envelope,
            trusted_people=trusted_people, now=now, consumed_ids=set())
    except AttestationError as exc:
        raise ValidationError("decision verification failed: " + str(exc)) from exc

    if not isinstance(db_path, (str, Path)) or str(db_path) == ":memory:":
        raise ValidationError("persistent SQLite file path required")
    conn = sqlite3.connect(str(db_path), timeout=15)
    try:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute(
            "CREATE TABLE IF NOT EXISTS decision_receipts ("
            "decision_id TEXT PRIMARY KEY, recorded_at TEXT NOT NULL, "
            "policy_hash TEXT NOT NULL, evidence_hash TEXT NOT NULL, "
            "context_hash TEXT NOT NULL, issuer TEXT NOT NULL)"
        )
        conn.execute(
            "INSERT INTO decision_receipts "
            "(decision_id, recorded_at, policy_hash, evidence_hash, context_hash, issuer) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (receipt["decision_id"], receipt["recorded_at"],
             receipt["signed_policy_hash"], receipt["evidence_hash"],
             fingerprint(current_context), provenance["issuer"])
        )
        conn.commit()
    except sqlite3.IntegrityError as exc:
        conn.rollback()
        raise ValidationError("replayed decision identifier") from exc
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    receipt["evidence_provenance"] = provenance
    receipt["operating_context_hash"] = fingerprint(current_context)
    receipt["revalidation_triggers"] = []
    receipt["limitations"] += (
        " SQLite is not tamper-evident; HMAC issuer is simulated; "
        "not a real GitHub OIDC or authenticated identity integration."
    )
    return receipt
