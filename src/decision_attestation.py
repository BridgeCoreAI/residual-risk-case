"""Synthetic governance decision attestation and approval verifier for GEO-001 Part 3.

A deterministic HMAC-SHA256 demonstration using *injected* secrets from a trusted
test harness. No signing key, actual identity, or organizational approval is
stored in this repository. This is NOT enterprise authentication, PKI, IAM,
durable audit storage, or permission to execute an agent tool.
"""
from datetime import datetime, timezone
import hashlib
import hmac
import json
from functools import wraps


class AttestationError(ValueError):
    """The submitted governance attestation is not verifiable."""


def _attestation_boundary(function):
    """Normalize malformed input at public verification boundaries."""
    @wraps(function)
    def bounded(*args, **kwargs):
        try:
            return function(*args, **kwargs)
        except AttestationError:
            raise
        except (ValueError, TypeError, AttributeError, KeyError, OverflowError, UnicodeError) as exc:
            raise AttestationError("malformed governance attestation input") from exc
    return bounded


def fingerprint(document):
    """Stable digest of JSON-compatible documents; reject invalid JSON values."""
    return hashlib.sha256(json.dumps(
        document, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")).hexdigest()


def sign_claim(claim, secret):
    """Fixture helper: the trusted caller holds secret outside Git."""
    if not isinstance(secret, bytes) or len(secret) < 32:
        raise AttestationError("signing secret must have at least 32 bytes")
    try:
        claim_hash = fingerprint(claim)
    except (ValueError, TypeError, OverflowError) as exc:
        raise AttestationError("invalid JSON claim") from exc
    mac = hmac.new(secret, claim_hash.encode("ascii"), hashlib.sha256)
    return {"claim": claim, "mac": mac.hexdigest()}


def _validate_signed(envelope, secret):
    if not isinstance(envelope, dict) or set(envelope) != {"claim", "mac"}:
        raise AttestationError("invalid signed envelope")
    claim, tag = envelope["claim"], envelope["mac"]
    if not isinstance(claim, dict) or not isinstance(tag, str):
        raise AttestationError("invalid claim or authentication tag")
    if len(tag) != 64 or any(ch not in "0123456789abcdef" for ch in tag):
        raise AttestationError("malformed authentication tag")
    expected = sign_claim(claim, secret)["mac"]
    if not hmac.compare_digest(tag, expected):
        raise AttestationError("signature mismatch")
    return claim


def _timestamp(value):
    if not isinstance(value, str):
        raise AttestationError("timestamp required")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (ValueError, OverflowError) as exc:
        raise AttestationError("invalid timestamp") from exc
    if parsed.tzinfo is None:
        raise AttestationError("timezone required")
    return parsed.astimezone(timezone.utc)


@_attestation_boundary
def verify_decision(*, policy, assessment, evidence, policy_envelope,
                    approval_envelope, trusted_people, now, consumed_ids):
    """Verify policy provenance + human acceptance of exactly one decision.

    trusted_people maps opaque fixture principals to {"role": str, "key": bytes}.
    It MUST be independently trusted; a caller supplying attacker-controlled
    people/keys defeats the verification.

    consumed_ids must be a shared, durable, atomic store in a real system.
    The supplied set is suitable only for serial unit tests. This function
    does not mutate the risk engine or grant any execution permission.
    """
    if now.tzinfo is None:
        raise AttestationError("timezone-aware evaluation clock required")
    if not isinstance(consumed_ids, set):
        raise AttestationError("consumed_ids must be a replay tracking set")
    if not isinstance(assessment, dict) or not isinstance(evidence, dict):
        raise AttestationError("assessment and evidence must be present")

    try:
        p = policy_envelope["claim"]
        a = approval_envelope["claim"]
        policy_signer = p["signed_by"]
        risk_signer = a["signed_by"]
        p_actor = trusted_people[policy_signer]
        r_actor = trusted_people[risk_signer]
    except (KeyError, TypeError) as exc:
        raise AttestationError("unrecognized signer") from exc

    role = policy.get("risk_owner_role")
    if not isinstance(role, str) or not role.strip():
        raise AttestationError("designated risk owner role required")
    if p_actor.get("role") != "policy-authority":
        raise AttestationError("policy attestation requires policy authority")
    if r_actor.get("role") != role:
        raise AttestationError("acceptance requires designated risk owner")
    if p_actor.get("key") == r_actor.get("key"):
        raise AttestationError("policy authority and risk owner cannot share fixture key")
    if policy_signer == risk_signer:
        raise AttestationError("policy signer and risk owner must differ")
    tester = evidence.get("tested_by")
    if not isinstance(tester, str) or not tester.strip():
        raise AttestationError("authenticated evidence producer identifier required")
    if risk_signer.strip().casefold() == tester.strip().casefold():
        raise AttestationError("risk owner cannot approve own test evidence")

    p = _validate_signed(policy_envelope, p_actor["key"])
    a = _validate_signed(approval_envelope, r_actor["key"])

    if p.get("kind") != "policy_approval" or a.get("kind") != "risk_acceptance":
        raise AttestationError("attestation types are incorrect")
    if p.get("policy_hash") != fingerprint(policy) or a.get("policy_hash") != fingerprint(policy):
        raise AttestationError("policy changed since approval")
    if a.get("assessment_hash") != fingerprint(assessment):
        raise AttestationError("assessment changed since review")
    if a.get("evidence_hash") != fingerprint(evidence):
        raise AttestationError("evidence changed since review")
    if p.get("policy_version") != policy.get("version") or a.get("policy_version") != policy.get("version"):
        raise AttestationError("policy version mismatch")
    if a.get("scenario_id") != "GEO-001" or assessment.get("scenario_id") != "GEO-001":
        raise AttestationError("wrong scenario")
    if assessment.get("policy_sha256") != fingerprint(policy):
        raise AttestationError("assessment is not bound to evaluated policy")
    if assessment.get("decision") != "ELIGIBLE_FOR_HUMAN_REVIEW" or assessment.get("reasons"):
        raise AttestationError("unresolved risk-policy violations")
    if assessment.get("risk_accepted") is not False or assessment.get("execution_authorized") is not False:
        raise AttestationError("unexpected implicit authority")
    if a.get("decision") != "accept":
        raise AttestationError("no explicit acceptance")
    if not isinstance(a.get("rationale"), str) or not a["rationale"].strip():
        raise AttestationError("decision rationale required")
    approval_id = a.get("decision_id")
    if not isinstance(approval_id, str) or not approval_id.strip():
        raise AttestationError("unique decision identifier required")
    if approval_id in consumed_ids:
        raise AttestationError("replayed decision")
    t = now.astimezone(timezone.utc)
    for label, claim in (("policy", p), ("approval", a)):
        issued, expires = _timestamp(claim.get("issued_at")), _timestamp(claim.get("expires_at"))
        if issued > t or expires <= t or issued >= expires:
            raise AttestationError(label + " attestation outside validity window")
    # A previously reviewed assessment cannot remain valid beyond its
    # evaluation instant without rerunning the current policy/evidence checks.
    if _timestamp(assessment.get("evaluated_at")) != t:
        raise AttestationError("current risk assessment required")
    consumed_ids.add(approval_id)
    return {
        "scenario_id": "GEO-001",
        "decision_id": approval_id,
        "status": "RECORDED_SYNTHETIC_RISK_ACCEPTANCE",
        "signed_policy_hash": fingerprint(policy),
        "assessment_hash": fingerprint(assessment),
        "evidence_hash": fingerprint(evidence),
        "policy_signer": policy_signer,
        "risk_owner": risk_signer,
        "recorded_at": t.isoformat(),
        "execution_authorized": False,
        "limitations": (
            "Fixture HMAC and trusted in-memory key mapping only. "
            "No real-world IAM, authenticated human, durable replay store, "
            "or agent execution authorization."
        ),
    }
