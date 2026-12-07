"""Part 3: Evaluate hypothetical enterprise risk boundaries against GEO-001 evidence.

This module determines review eligibility and required actions; it DOES NOT approve
risk, execute the geolocation tool, or estimate loss. Inputs are supplied by a
trusted caller in this synthetic research setting.
"""
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Any

from .rating import rate, residual


class GovernanceInputError(ValueError):
    """Malformed or untrusted governance inputs."""


def _utc_date(value: str) -> datetime:
    try:
        date = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (ValueError, TypeError, AttributeError) as exc:
        raise GovernanceInputError("invalid tested_at timestamp") from exc
    if date.tzinfo is None:
        raise GovernanceInputError("timestamp must include timezone")
    return date.astimezone(timezone.utc)


def assess(policy: dict[str, Any], inherent: dict[str, Any], evidence: dict | None,
           *, observed_leaks: int | None, modeled_loss_usd: str | None,
           now: datetime, policy_authorized: bool = True) -> dict:
    """Evaluate risk boundaries without authorizing a read or accepting risk.

    Missing information is never treated as proof that a boundary is satisfied.
    An observed leak in the fixed stream is a test result, not a production loss.
    """
    if now.tzinfo is None:
        raise GovernanceInputError("now must be timezone-aware")
    now = now.astimezone(timezone.utc)
    if policy.get("scope") != "Synthetic GEO-001 research only; not approved enterprise policy":
        raise GovernanceInputError("unexpected policy scope")
    if not policy.get("approval", {}).get("requires_explicit_human_risk_owner_decision"):
        raise GovernanceInputError("risk owner decision must remain explicit")
    if not isinstance(observed_leaks, int) or isinstance(observed_leaks, bool) or observed_leaks < 0:
        raise GovernanceInputError("observed_leaks must be a nonnegative integer")

    try:
        max_score = int(policy["appetite"]["maximum_residual_score_for_review"])
        max_leaks = int(policy["tolerance"]["maximum_unauthorized_disclosures_in_test_stream"])
        max_loss = Decimal(str(policy["capacity"]["maximum_modeled_loss_usd"]))
        max_age = int(policy["evidence"]["maximum_age_days"])
        required_dims = policy["evidence"]["required_dimensions"]
        if max_score < 1 or max_score > 25 or max_leaks < 0 or max_age < 0:
            raise ValueError("invalid threshold")
        if not max_loss.is_finite() or max_loss < 0:
            raise ValueError("invalid capacity limit")
        if set(required_dims) != {"design", "implementation", "operation"}:
            raise ValueError("unexpected evidence dimensions")
        base = rate(int(inherent["likelihood"]), int(inherent["impact"]))
    except (KeyError, TypeError, ValueError, InvalidOperation) as exc:
        raise GovernanceInputError("invalid policy or inherent risk") from exc

    loss = None
    if modeled_loss_usd is not None:
        try:
            loss = Decimal(str(modeled_loss_usd))
            if not loss.is_finite() or loss < 0:
                raise ValueError("nonfinite or negative loss")
        except (ValueError, InvalidOperation) as exc:
            raise GovernanceInputError("invalid modeled loss exposure") from exc

    verified = False
    evidence_reason = "missing_evidence"
    if evidence is not None:
        if not isinstance(evidence, dict) or not isinstance(evidence.get("results"), dict):
            raise GovernanceInputError("invalid evidence")
        when = _utc_date(evidence.get("tested_at"))
        age = (now - when).total_seconds() / 86400
        if age < 0:
            evidence_reason = "future_evidence"
        elif age > max_age:
            evidence_reason = "stale_evidence"
        elif any(evidence["results"].get(d) != "pass" for d in required_dims):
            evidence_reason = "failed_or_incomplete_tests"
        else:
            verified = True
            evidence_reason = "current_passing_tests"

    # Part 2's residual function already enforces the original reduction rule.
    # Pass no evidence when future/failed/stale, so reduction cannot be claimed.
    effective = residual(base, evidence if verified else None, now)
    appetite_ok = effective["score"] <= max_score
    tolerance_ok = observed_leaks <= max_leaks and verified
    capacity_ok = loss is not None and loss <= max_loss

    reasons = []
    if not policy_authorized:
        reasons.append("policy_not_authorized")
    if not verified:
        reasons.append(evidence_reason)
    if not appetite_ok:
        reasons.append("outside_risk_appetite")
    if not tolerance_ok:
        reasons.append("tolerance_not_demonstrated" if not verified and observed_leaks <= max_leaks else "tolerance_breached")
    if loss is None:
        reasons.append("capacity_not_assessed")
    elif not capacity_ok:
        reasons.append("capacity_exceeded")

    eligible = not reasons
    action = "RISK_OWNER_REVIEW_REQUIRED" if eligible else "RESTRICT_AND_ESCALATE"
    return {
        "scenario_id": "GEO-001",
        "policy_id": policy.get("policy_id"),
        "policy_version": policy.get("version"),
        "evaluated_at": now.isoformat(),
        "effective_residual": effective,
        "appetite_within_boundary": appetite_ok,
        "tolerance_within_boundary": tolerance_ok,
        "capacity_within_boundary": capacity_ok if loss is not None else None,
        "evidence_status": evidence_reason,
        "observed_synthetic_leaks": observed_leaks,
        "modeled_loss_usd": str(loss) if loss is not None else None,
        "decision": "ELIGIBLE_FOR_HUMAN_REVIEW" if eligible else "NOT_ELIGIBLE",
        "required_action": action,
        "reasons": reasons,
        "risk_accepted": False,
        "execution_authorized": False,
        "limitations": "Synthetic test evidence and fictional thresholds; not actual enterprise appetite or capacity."
    }


def evaluate_documented_scenario(policy: dict[str, Any], inherent: dict[str, Any],
                                 evidence: dict | None, *, observed_leaks: int,
                                 impact_scenario: dict, now: datetime,
                                 expected_policy_sha256: str) -> dict:
    """Part 3 end-to-end research path: bind policy and modeled impact.

    expected_policy_sha256 MUST come from a trusted policy registry in any real
    integration. Passing the digest from the same untrusted policy is insecure.
    No authentication, policy approval, or risk acceptance is implemented here.
    """
    import hashlib
    import json
    from .impact_model import estimate_impact
    if not isinstance(expected_policy_sha256, str) or len(expected_policy_sha256) != 64:
        raise GovernanceInputError("expected policy digest required")
    policy_bytes = json.dumps(policy, sort_keys=True, separators=(",", ":")).encode("utf-8")
    actual_sha = hashlib.sha256(policy_bytes).hexdigest()
    policy_authorized = (actual_sha == expected_policy_sha256)
    modeled = estimate_impact(impact_scenario)
    result = assess(policy, inherent, evidence, observed_leaks=observed_leaks,
                    modeled_loss_usd=modeled["total_usd"], now=now,
                    policy_authorized=policy_authorized)
    result["policy_sha256"] = actual_sha
    result["expected_policy_sha256"] = expected_policy_sha256
    result["impact_model"] = modeled
    result["limitations"] += (
        " Digest equality does not authenticate the policy registry or a human risk owner."
    )
    return result
