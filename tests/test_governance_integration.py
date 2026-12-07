"""Integration tests for the Part 3 documented scenario path."""
import copy
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from src.governance_decision import evaluate_documented_scenario

ROOT = Path(__file__).resolve().parent.parent
POLICY = json.loads((ROOT / "risk_register" / "geo-001-governance-policy-draft.json").read_text())
IMPACT = json.loads((ROOT / "risk_register" / "geo-001-impact-scenario.json").read_text())
NOW = datetime(2026, 12, 6, tzinfo=timezone.utc)


def fingerprint(p):
    return hashlib.sha256(json.dumps(p, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def evaluate(policy=None, approved=None, impact=None, leaks=0):
    policy = policy if policy is not None else POLICY
    ev = {"tested_at": NOW.isoformat(),
          "results": {"design": "pass", "implementation": "pass", "operation": "pass"}}
    return evaluate_documented_scenario(
        policy, {"likelihood": 4, "impact": 5}, ev, observed_leaks=leaks,
        impact_scenario=impact if impact is not None else IMPACT,
        now=NOW, expected_policy_sha256=approved or fingerprint(POLICY)
    )


def test_integrated_01_documented_hypothetical_impact_eligible_for_review():
    result = evaluate()
    assert result["impact_model"]["total_usd"] == "100000.00"
    assert result["decision"] == "ELIGIBLE_FOR_HUMAN_REVIEW"
    assert result["risk_accepted"] is False


def test_integrated_02_tampered_policy_detected_against_expected_digest():
    changed = copy.deepcopy(POLICY)
    changed["appetite"]["maximum_residual_score_for_review"] = 25
    result = evaluate(policy=changed)
    assert result["decision"] == "NOT_ELIGIBLE"
    assert "policy_not_authorized" in result["reasons"]


def test_integrated_03_unverified_policy_digest_is_not_authorization():
    result = evaluate(approved="0" * 64)
    assert result["decision"] == "NOT_ELIGIBLE"


def test_integrated_04_impact_category_change_recomputes_total_and_capacity():
    changed = copy.deepcopy(IMPACT)
    changed["components"][0]["amount_usd"] = "200000.00"
    result = evaluate(impact=changed)
    assert result["impact_model"]["total_usd"] == "275000.00"
    assert "capacity_exceeded" in result["reasons"]


def test_integrated_05_tolerance_breach_overrides_good_appetite():
    result = evaluate(leaks=1)
    assert result["effective_residual"]["score"] == 10
    assert result["decision"] == "NOT_ELIGIBLE"
    assert "tolerance_breached" in result["reasons"]


def test_integrated_06_policy_digest_cannot_accept_risk():
    result = evaluate()
    assert not result["risk_accepted"] and not result["execution_authorized"]
