"""GEO-001 Part 3 validation boundary: evidence source, change triggers, replay.

Synthetic CI issuer HMACs and test keys verify a *claimed* evidence source. They
do not independently attest GitHub-hosted provenance, establish actual identity,
or create production-grade audit/authorization infrastructure.

SQLite enforces unique decision IDs atomically across processes using the same
database file; it is not a tamper-proof ledger or distributed service.
"""
import hmac
import json
import os
import sqlite3
from functools import wraps
from datetime import datetime, timezone
from pathlib import Path

from .governance_decision import evaluate_documented_scenario
from .decision_attestation import (
    AttestationError, _timestamp, _validate_signed, fingerprint, verify_decision
)


class ValidationError(ValueError):
    """Provenance or revalidation check failed."""


def _validation_boundary(function):
    """Normalize untrusted input errors without masking explicit denials."""
    @wraps(function)
    def bounded(*args, **kwargs):
        try:
            return function(*args, **kwargs)
        except ValidationError:
            raise
        except (AttestationError, ValueError, TypeError, AttributeError, KeyError,
                OverflowError, UnicodeError) as exc:
            raise ValidationError("malformed governance validation input") from exc
    return bounded


DEMO_BASELINE_CONTEXT = {
    "model_version": "demo-model-v1",
    "data_sources": ["synthetic-location"],
    "agent_permissions": ["read:location:navigation"],
    "tool_integrations": ["purpose-gate"],
    "use_case": "navigation",
    "control_version": "purpose-gate-v1",
}

DEMO_BASELINE_REVISION = "geo001-context-v1"
MATERIAL_EVENT_TYPES = frozenset({
    "model_version_changed", "data_source_changed", "permissions_changed",
    "tool_integration_changed", "use_case_changed", "control_version_changed",
    "incident_detected", "control_test_failed", "vendor_change",
})


def _create_event_table(conn):
    conn.execute(
        "CREATE TABLE IF NOT EXISTS material_events ("
        "event_id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "event_type TEXT NOT NULL, occurred_at TEXT NOT NULL, "
        "baseline_revision TEXT NOT NULL, details_hash TEXT NOT NULL)"
    )


def _configured_ledger(db_path):
    if not isinstance(db_path, (str, Path)) or not str(db_path).strip():
        raise ValidationError("persistent SQLite file path required")
    configured = os.environ.get("GEO001_LEDGER_PATH")
    if not configured or Path(configured).resolve() != Path(db_path).resolve():
        raise ValidationError("trusted configured ledger path required")
    return Path(db_path)


def _has_material_event(conn):
    _create_event_table(conn)
    return conn.execute("SELECT 1 FROM material_events LIMIT 1").fetchone() is not None


@_validation_boundary
def record_material_event(*, db_path, event_type, details, authorized_fixture=False):
    """Record an explicit synthetic change or failure, invalidating prior review.

    Requires fixture authorization. This is NOT event ingestion from a real
    model registry, SIEM, IAM or CI provider.
    """
    if authorized_fixture is not True:
        raise ValidationError("event recorder fixture authority required")
    if event_type not in MATERIAL_EVENT_TYPES:
        raise ValidationError("unknown material event type")
    if not isinstance(details, dict) or not details:
        raise ValidationError("material event details required")
    path = _configured_ledger(db_path)
    if path.suffix != ".sqlite" or not path.parent.is_dir():
        raise ValidationError("invalid configured event ledger")
    with sqlite3.connect(str(path), timeout=15) as conn:
        conn.execute("BEGIN IMMEDIATE")
        _create_event_table(conn)
        at = datetime.now(timezone.utc).isoformat()
        cursor = conn.execute(
            "INSERT INTO material_events (event_type, occurred_at, baseline_revision, details_hash) "
            "VALUES (?, ?, ?, ?)",
            (event_type, at, DEMO_BASELINE_REVISION, fingerprint(details)),
        )
        event_id = cursor.lastrowid
        conn.commit()
    return {"event_id": event_id, "event_type": event_type,
            "status": "REVALIDATION_REQUIRED", "recorded_at": at,
            "baseline_revision": DEMO_BASELINE_REVISION}


REVALIDATION_FIELDS = (
    "model_version", "data_sources", "agent_permissions",
    "tool_integrations", "use_case", "control_version"
)



def reviewed_research_references():
    """Pin demonstrator reference inputs to controlled repo files, not caller hashes."""
    root = Path(__file__).resolve().parent.parent / "risk_register"
    register = json.loads((root / "geo-001.json").read_text())
    policy = json.loads((root / "geo-001-governance-policy-draft.json").read_text())
    impact = json.loads((root / "geo-001-impact-scenario.json").read_text())
    inherent = {key: register["inherent"][key] for key in ("likelihood", "impact")}
    return policy, inherent, impact


def validate_research_policy(policy):
    """Enforce strict synthetic boundary; signed policy cannot widen the lab."""
    from decimal import Decimal, InvalidOperation
    reference, _, _ = reviewed_research_references()
    if fingerprint(policy) != fingerprint(reference):
        raise ValidationError("policy differs from reviewed research registry")
    try:
        score = policy["appetite"]["maximum_residual_score_for_review"]
        leaks = policy["tolerance"]["maximum_unauthorized_disclosures_in_test_stream"]
        days = policy["evidence"]["maximum_age_days"]
        capacity = Decimal(str(policy["capacity"]["maximum_modeled_loss_usd"]))
        role = policy["risk_owner_role"]
        if (type(score) is not int or not 1 <= score <= 10
                or type(leaks) is not int or leaks != 0
                or type(days) is not int or not 0 <= days <= 90
                or not capacity.is_finite() or not 0 <= capacity <= 250000
                or not isinstance(role, str) or not role.strip()):
            raise ValueError("out of policy boundary")
    except (KeyError, TypeError, ValueError, InvalidOperation) as exc:
        raise ValidationError("research policy exceeds approved demonstration ceilings") from exc


def validate_research_role_separation(evidence, issuer_envelope,
                                      approval_envelope, policy_envelope,
                                      trusted_people, trusted_issuers):
    """Fixture keys and identities must be pairwise distinct across four duties."""
    try:
        ids = [policy_envelope["claim"]["signed_by"],
               approval_envelope["claim"]["signed_by"],
               evidence["tested_by"], issuer_envelope["claim"]["signed_by"]]
        normalized = [principal.strip().casefold() for principal in ids]
        if any(not name for name in normalized) or len(set(normalized)) != 4:
            raise ValidationError("role separation identity overlap")
        actors = [trusted_people[ids[0]], trusted_people[ids[1]],
                  trusted_people[ids[2]], trusted_issuers[ids[3]]]
        if actors[2].get("role") != "evidence-producer":
            raise ValidationError("evidence producer role required")
        keys = [actor["key"] for actor in actors]
        if any(not isinstance(key, bytes) or len(key) < 32 for key in keys):
            raise ValidationError("invalid fixture role key")
        if len(set(keys)) != 4:
            raise ValidationError("role separation key overlap")
    except (KeyError, TypeError, AttributeError) as exc:
        raise ValidationError("unrecognized principal in fixture registry") from exc


@_validation_boundary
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
    _, baseline_inherent, baseline_impact = reviewed_research_references()
    if (fingerprint(inherent) != fingerprint(baseline_inherent)
            or trusted_inherent_hash != fingerprint(baseline_inherent)):
        raise ValidationError("registered inherent risk mismatch")
    if (fingerprint(impact_scenario) != fingerprint(baseline_impact)
            or trusted_impact_hash != fingerprint(baseline_impact)):
        raise ValidationError("registered impact scenario mismatch")
    try:
        # Re-execute the deterministic stream with the current checked-out
        # control implementation and an oracle independent of Gate.policy.
        from .simulate import (run_all, summary as summarize_simulation,
                               EXPECTED_GATE_CHAIN_HEAD)
        gate = evidence["simulation"]["results"]["gate_on"]
        actual = summarize_simulation(run_all())["gate_on"]
        if gate != actual:
            raise ValueError("signed simulation differs from independently replayed stream")
        if (actual["requests"] != 32 or actual["chain_verified"] is not True
                or actual["chain_head"] != EXPECTED_GATE_CHAIN_HEAD
                or actual["allowed"] != 3 or actual["blocked"] != 29
                or actual["leaks"] != 0 or actual["over_blocks"] != 0):
            raise ValueError("invalid local simulation replay")
        leaks = actual["leaks"]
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


@_validation_boundary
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
    validate_research_policy(policy)
    validate_research_role_separation(evidence, issuer_envelope,
                                      approval_envelope, policy_envelope,
                                      trusted_people, trusted_issuers)
    # In the synthetic case the baseline is pinned in reviewed code rather
    # than taken from the caller's own current context. Production would
    # require an independently trusted historical configuration registry.
    if (not isinstance(baseline_context, dict)
            or fingerprint(baseline_context) != fingerprint(DEMO_BASELINE_CONTEXT)):
        raise ValidationError("caller baseline does not match pinned research baseline")
    if evidence.get("operating_context_hash") != fingerprint(current_context):
        raise ValidationError("test evidence not bound to current operating context")
    if revalidation_required(DEMO_BASELINE_CONTEXT, current_context):
        raise ValidationError("revalidation_required: operating context changed")
    # Reject backdated clocks before any calculation or record writes.
    if now.tzinfo is None or abs((datetime.now(timezone.utc) - now.astimezone(timezone.utc)).total_seconds()) > 60:
        raise ValidationError("caller supplied evaluation clock differs from trusted system time")
    # A caller timestamp is used for existing assessment signatures only;
    # the verifier independently determines recording and expiry validity.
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

    if (not isinstance(db_path, (str, Path)) or not str(db_path).strip()
            or str(db_path) == ":memory:" or Path(db_path).is_dir()
            or Path(db_path).suffix != ".sqlite"):
        raise ValidationError("persistent SQLite file path required")
    configured_ledger = os.environ.get("GEO001_LEDGER_PATH")
    if not configured_ledger:
        raise ValidationError("trusted configured ledger path required")
    if Path(configured_ledger).resolve() != Path(db_path).resolve():
        raise ValidationError("ledger path differs from trusted configured repository")
    if not Path(db_path).parent.is_dir():
        raise ValidationError("ledger directory must already exist")
    conn = sqlite3.connect(str(db_path), timeout=15)
    try:
        conn.execute("BEGIN IMMEDIATE")
        if _has_material_event(conn):
            raise ValidationError("revalidation_required: material event in baseline history")
        recording_time = datetime.now(timezone.utc)
        if abs((recording_time - now.astimezone(timezone.utc)).total_seconds()) > 60:
            raise ValidationError("evaluation expired before receipt recording")
        if (_timestamp(approval_envelope["claim"]["expires_at"]) <= recording_time
                or _timestamp(policy_envelope["claim"]["expires_at"]) <= recording_time
                or _timestamp(approval_envelope["claim"]["issued_at"]) > recording_time):
            raise ValidationError("approval or policy invalid at receipt recording time")
        conn.execute(
            "CREATE TABLE IF NOT EXISTS decision_receipts ("
            "decision_id TEXT PRIMARY KEY, recorded_at TEXT NOT NULL, "
            "policy_hash TEXT NOT NULL, evidence_hash TEXT NOT NULL, "
            "context_hash TEXT NOT NULL, issuer TEXT NOT NULL, "
            "expires_at TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'active', "
            "baseline_revision TEXT NOT NULL)"
        )
        conn.execute(
            "INSERT INTO decision_receipts "
            "(decision_id, recorded_at, policy_hash, evidence_hash, context_hash, issuer, "
            "expires_at, status, baseline_revision) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (receipt["decision_id"], recording_time.isoformat(),
             receipt["signed_policy_hash"], receipt["evidence_hash"],
             fingerprint(current_context), provenance["issuer"],
             approval_envelope["claim"]["expires_at"], "active",
             DEMO_BASELINE_REVISION)
        )
        conn.commit()
    except sqlite3.IntegrityError as exc:
        conn.rollback()
        if "UNIQUE constraint failed: decision_receipts.decision_id" in str(exc):
            raise ValidationError("replayed decision identifier") from exc
        raise ValidationError("receipt storage integrity failure") from exc
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    receipt["recorded_at"] = recording_time.isoformat()
    receipt["baseline_revision"] = DEMO_BASELINE_REVISION
    receipt["evidence_provenance"] = provenance
    receipt["operating_context_hash"] = fingerprint(current_context)
    receipt["revalidation_triggers"] = []
    receipt["limitations"] += (
        " SQLite is not tamper-evident; HMAC issuer is simulated; "
        "not a real GitHub OIDC or authenticated identity integration."
    )
    return receipt


@_validation_boundary
def receipt_status(*, db_path, decision_id, current_context):
    """Inspect existing synthetic receipt; never authorize agent execution."""
    if not isinstance(decision_id, str) or not decision_id.strip():
        raise ValidationError("decision identifier required")
    if (not isinstance(db_path, (str, Path)) or not str(db_path).strip()
            or str(db_path) == ":memory:" or not Path(db_path).is_file()):
        raise ValidationError("existing ledger file required")
    configured = os.environ.get("GEO001_LEDGER_PATH")
    if not configured or Path(configured).resolve() != Path(db_path).resolve():
        raise ValidationError("ledger path differs from configured repository")
    with sqlite3.connect(f"file:{Path(db_path).resolve()}?mode=ro", uri=True) as con:
        found = con.execute(
            "SELECT expires_at, context_hash, status, baseline_revision FROM decision_receipts "
            "WHERE decision_id=?", (decision_id,)
        ).fetchone()
        if found and _has_material_event(con):
            return "REVALIDATION_REQUIRED"
    if not found:
        return "NOT_FOUND"
    expiry, stored_context, state, revision = found
    if revision != DEMO_BASELINE_REVISION:
        return "REVALIDATION_REQUIRED"
    if state != "active":
        return "REVOKED"
    if _timestamp(expiry) <= datetime.now(timezone.utc):
        return "EXPIRED"
    if (fingerprint(current_context) != stored_context
            or revalidation_required(DEMO_BASELINE_CONTEXT, current_context)):
        return "REVALIDATION_REQUIRED"
    return "CURRENT_SYNTHETIC_RECEIPT_ONLY"


def revoke_receipt(*, db_path, decision_id, authorized_fixture=False):
    """Test-only revocation; real caller identity is not authenticated."""
    if authorized_fixture is not True:
        raise ValidationError("authenticated revocation authority required")
    configured = os.environ.get("GEO001_LEDGER_PATH")
    if configured and Path(configured).resolve() != Path(db_path).resolve():
        raise ValidationError("ledger path differs from configured repository")
    if not Path(db_path).is_file():
        raise ValidationError("existing ledger file required")
    with sqlite3.connect(str(db_path), timeout=15) as con:
        updated = con.execute(
            "UPDATE decision_receipts SET status='revoked' WHERE decision_id=?",
            (decision_id,)
        )
        if updated.rowcount != 1:
            raise ValidationError("decision does not exist")
    return "REVOKED_SYNTHETIC_RECEIPT"
