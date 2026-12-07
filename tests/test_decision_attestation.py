"""Negative tests for synthetic policy provenance and risk-owner approval."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path

import pytest

from src.decision_attestation import (
    AttestationError, fingerprint, sign_claim, verify_decision
)
from src.governance_decision import evaluate_documented_scenario

ROOT = Path(__file__).resolve().parent.parent
POLICY = json.loads((ROOT / "risk_register/geo-001-governance-policy-draft.json").read_text())
IMPACT = json.loads((ROOT / "risk_register/geo-001-impact-scenario.json").read_text())
NOW = datetime(2026, 12, 6, 20, tzinfo=timezone.utc)
PEOPLE = {
    "policy-admin": {"role": "policy-authority", "key": b"fixture-policy-admin-not-a-real-secret-12345"},
    "cpo": {"role": "chief-privacy-officer", "key": b"fixture-cpo-approval-not-a-real-secret-12345"},
    "analyst": {"role": "evidence-producer", "key": b"fixture-analyst-key-not-a-real-secret-12345"},
    "imposter": {"role": "other", "key": b"fixture-imposter-key-not-a-real-secret-12345"},
}


def timestamp(offset):
    return (NOW + timedelta(days=offset)).isoformat()


def fixture(*, evidence_status="pass", leaks=0):
    evidence = {
        "tested_at": NOW.isoformat(),
        "tested_by": "analyst",
        "results": {"design": "pass", "implementation": "pass", "operation": evidence_status}
    }
    assessment = evaluate_documented_scenario(
        POLICY, {"likelihood": 4, "impact": 5}, evidence,
        observed_leaks=leaks, impact_scenario=IMPACT, now=NOW,
        expected_policy_sha256=fingerprint(POLICY)
    )
    p = {"kind": "policy_approval", "signed_by": "policy-admin",
         "policy_hash": fingerprint(POLICY), "policy_version": POLICY["version"],
         "issued_at": timestamp(-1), "expires_at": timestamp(1)}
    a = {"kind": "risk_acceptance", "signed_by": "cpo",
         "decision_id": "GEO-001-DECISION-001",
         "policy_hash": fingerprint(POLICY), "policy_version": POLICY["version"],
         "scenario_id": "GEO-001", "assessment_hash": fingerprint(assessment),
         "evidence_hash": fingerprint(evidence), "decision": "accept",
         "rationale": "Synthetic bounded review of documented controls and impact.",
         "issued_at": timestamp(-1), "expires_at": timestamp(1)}
    return {"policy": deepcopy(POLICY), "assessment": assessment, "evidence": evidence,
            "policy_envelope": sign_claim(p, PEOPLE["policy-admin"]["key"]),
            "approval_envelope": sign_claim(a, PEOPLE["cpo"]["key"]),
            "trusted_people": PEOPLE, "now": NOW, "consumed_ids": set()}


def resigned(obj, whose):
    obj[whose] = sign_claim(obj[whose]["claim"], PEOPLE[obj[whose]["claim"]["signed_by"]]["key"])


def test_authority_01_valid_two_role_approval_is_recorded_only():
    r = verify_decision(**fixture())
    assert r["status"] == "RECORDED_SYNTHETIC_RISK_ACCEPTANCE"
    assert r["execution_authorized"] is False


def test_authority_02_replay_rejected():
    data = fixture()
    verify_decision(**data)
    with pytest.raises(AttestationError, match="replayed"):
        verify_decision(**data)


def test_authority_03_modified_approval_claim_rejected():
    data = fixture()
    data["approval_envelope"]["claim"]["decision"] = "accept_changed"
    with pytest.raises(AttestationError, match="signature"):
        verify_decision(**data)


def test_authority_04_policy_change_after_signing_rejected():
    data = fixture()
    data["policy"]["appetite"]["maximum_residual_score_for_review"] = 11
    with pytest.raises(AttestationError, match="policy changed"):
        verify_decision(**data)


def test_authority_05_evidence_change_rejected():
    data = fixture()
    data["evidence"]["results"]["operation"] = "fail"
    with pytest.raises(AttestationError, match="evidence changed"):
        verify_decision(**data)


def test_authority_06_assessment_change_rejected():
    data = fixture()
    data["assessment"]["effective_residual"]["score"] = 1
    with pytest.raises(AttestationError, match="assessment changed"):
        verify_decision(**data)


def test_authority_07_failed_control_cannot_be_accepted():
    with pytest.raises(AttestationError, match="unresolved"):
        verify_decision(**fixture(evidence_status="fail"))


def test_authority_08_tolerance_breach_cannot_be_accepted():
    with pytest.raises(AttestationError, match="unresolved"):
        verify_decision(**fixture(leaks=13))


def test_authority_09_expired_approval_rejected():
    data = fixture()
    data["approval_envelope"]["claim"]["expires_at"] = timestamp(0)
    resigned(data, "approval_envelope")
    with pytest.raises(AttestationError, match="validity"):
        verify_decision(**data)


def test_authority_10_future_approval_rejected():
    data = fixture()
    data["approval_envelope"]["claim"]["issued_at"] = timestamp(1)
    data["approval_envelope"]["claim"]["expires_at"] = timestamp(2)
    resigned(data, "approval_envelope")
    with pytest.raises(AttestationError, match="validity"):
        verify_decision(**data)


def test_authority_11_wrong_policy_signer_role_rejected():
    data = fixture()
    data["policy_envelope"]["claim"]["signed_by"] = "imposter"
    resigned(data, "policy_envelope")
    with pytest.raises(AttestationError, match="policy authority"):
        verify_decision(**data)


def test_authority_12_wrong_risk_owner_role_rejected():
    data = fixture()
    data["approval_envelope"]["claim"]["signed_by"] = "imposter"
    resigned(data, "approval_envelope")
    with pytest.raises(AttestationError, match="risk owner"):
        verify_decision(**data)


def test_authority_13_risk_owner_cannot_sign_own_test_results():
    data = fixture()
    data["evidence"]["tested_by"] = "cpo"
    data["approval_envelope"]["claim"]["evidence_hash"] = fingerprint(data["evidence"])
    resigned(data, "approval_envelope")
    with pytest.raises(AttestationError, match="own test evidence"):
        verify_decision(**data)


def test_authority_14_no_implicit_approval_on_eligibility():
    data = fixture()
    data["assessment"]["risk_accepted"] = True
    data["approval_envelope"]["claim"]["assessment_hash"] = fingerprint(data["assessment"])
    resigned(data, "approval_envelope")
    with pytest.raises(AttestationError, match="implicit authority"):
        verify_decision(**data)


def test_authority_15_stale_assessment_rejected():
    data = fixture()
    data["now"] = NOW + timedelta(seconds=1)
    with pytest.raises(AttestationError, match="current risk assessment"):
        verify_decision(**data)


def test_authority_16_missing_rationale_rejected():
    data = fixture()
    data["approval_envelope"]["claim"]["rationale"] = ""
    resigned(data, "approval_envelope")
    with pytest.raises(AttestationError, match="rationale"):
        verify_decision(**data)


def test_authority_17_approval_cannot_transfer_to_other_scenario():
    data = fixture()
    data["approval_envelope"]["claim"]["scenario_id"] = "GEO-002"
    resigned(data, "approval_envelope")
    with pytest.raises(AttestationError, match="wrong scenario"):
        verify_decision(**data)


def test_authority_18_incorrect_approval_key_rejected():
    data = fixture()
    data["approval_envelope"]["mac"] = sign_claim(
        data["approval_envelope"]["claim"], PEOPLE["imposter"]["key"]
    )["mac"]
    with pytest.raises(AttestationError, match="signature"):
        verify_decision(**data)
