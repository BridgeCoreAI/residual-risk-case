"""Part 3 independent governance tests. Do not mislabel as Part 2 control tests."""
import json
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
import pytest
from src.governance_decision import assess, GovernanceInputError

ROOT = Path(__file__).resolve().parent.parent
POLICY = json.loads((ROOT / "risk_register" / "geo-001-governance-policy-draft.json").read_text())
NOW = datetime(2026, 12, 6, tzinfo=timezone.utc)
INHERENT = {"likelihood": 4, "impact": 5}

def evidence(*, age=0, operation="pass"):
    return {"tested_at": (NOW - timedelta(days=age)).isoformat(),
            "results": {"design": "pass", "implementation": "pass", "operation": operation}}

def check(**overrides):
    inputs = dict(policy=POLICY, inherent=INHERENT, evidence=evidence(),
                  observed_leaks=0, modeled_loss_usd="100000", now=NOW)
    inputs.update(overrides)
    return assess(**inputs)

def test_governance_01_passing_evidence_requires_human_review():
    r = check()
    assert r["decision"] == "ELIGIBLE_FOR_HUMAN_REVIEW"
    assert r["required_action"] == "RISK_OWNER_REVIEW_REQUIRED"
    assert not r["risk_accepted"] and not r["execution_authorized"]

def test_governance_02_defective_gate_breaches_tolerance():
    r = check(evidence=evidence(operation="fail"), observed_leaks=13)
    assert "tolerance_breached" in r["reasons"]
    assert r["effective_residual"]["score"] == 20

def test_governance_03_removed_gate_is_never_accepted():
    r = check(evidence=None, observed_leaks=29)
    assert r["required_action"] == "RESTRICT_AND_ESCALATE"
    assert not r["risk_accepted"]

def test_governance_04_stale_evidence_invalidates_reduction():
    r = check(evidence=evidence(age=91))
    assert "stale_evidence" in r["reasons"]
    assert r["effective_residual"]["score"] == 20

def test_governance_05_appetite_breach_requires_escalation():
    p = json.loads(json.dumps(POLICY))
    p["appetite"]["maximum_residual_score_for_review"] = 5
    r = check(policy=p)
    assert "outside_risk_appetite" in r["reasons"]

def test_governance_06_capacity_breach_requires_escalation():
    r = check(modeled_loss_usd="250000.01")
    assert "capacity_exceeded" in r["reasons"]

def test_governance_07_unauthorized_policy_cannot_enable_review():
    r = check(policy_authorized=False)
    assert "policy_not_authorized" in r["reasons"]
    assert r["decision"] == "NOT_ELIGIBLE"

def test_governance_08_no_evidence_cannot_authorize_acceptance():
    r = check(evidence=None)
    assert not r["risk_accepted"] and r["decision"] == "NOT_ELIGIBLE"

def test_governance_09_pending_review_is_not_acceptance():
    assert check()["risk_accepted"] is False

def test_governance_10_tolerance_takes_precedence_over_score():
    r = check(observed_leaks=1)
    assert r["effective_residual"]["score"] == 10
    assert r["decision"] == "NOT_ELIGIBLE"

def test_governance_11_unknown_capacity_never_counts_as_pass():
    r = check(modeled_loss_usd=None)
    assert r["capacity_within_boundary"] is None
    assert "capacity_not_assessed" in r["reasons"]

def test_governance_12_changed_policy_boundary_rechecks_decision():
    changed = json.loads(json.dumps(POLICY))
    changed["version"] = "0.1.1-draft"
    changed["appetite"]["maximum_residual_score_for_review"] = 9
    old, new = check(), check(policy=changed)
    assert old["decision"] == "ELIGIBLE_FOR_HUMAN_REVIEW"
    assert new["decision"] == "NOT_ELIGIBLE"

def test_governance_13_future_evidence_never_validates():
    assert check(evidence=evidence(age=-1))["evidence_status"] == "future_evidence"

def test_governance_14_exact_capacity_boundary_allowed_for_review():
    assert check(modeled_loss_usd="250000.00")["decision"] == "ELIGIBLE_FOR_HUMAN_REVIEW"

def test_governance_15_negative_or_nan_loss_rejected():
    for value in ["-1", "NaN", "Infinity"]:
        with pytest.raises(GovernanceInputError):
            check(modeled_loss_usd=value)

def test_governance_16_bad_or_naive_timestamp_rejected():
    with pytest.raises(GovernanceInputError):
        check(evidence={"tested_at": "2026-12-06T00:00:00", "results": evidence()["results"]})

def test_governance_17_policy_cannot_remove_explicit_owner_decision():
    changed = json.loads(json.dumps(POLICY))
    changed["approval"]["requires_explicit_human_risk_owner_decision"] = False
    with pytest.raises(GovernanceInputError):
        check(policy=changed)

def test_governance_18_unauthorized_policy_must_not_be_overridden_by_good_scores():
    r = check(policy_authorized=False, observed_leaks=0, modeled_loss_usd="1")
    assert r["decision"] == "NOT_ELIGIBLE"

def test_governance_19_tolerance_ignores_boolean_as_leak_count():
    with pytest.raises(GovernanceInputError):
        check(observed_leaks=False)

def test_governance_20_evidence_90_day_boundary_matching_part_2():
    assert check(evidence=evidence(age=90))["decision"] == "ELIGIBLE_FOR_HUMAN_REVIEW"
