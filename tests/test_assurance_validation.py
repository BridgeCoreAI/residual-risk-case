"""Part 3 controlled validation: evidence provenance, revalidation, persistence."""
import copy
from datetime import datetime, timedelta, timezone
import json
import sqlite3
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

import pytest

from src.assurance_validation import (
    ValidationError, REVALIDATION_FIELDS, revalidation_required,
    validate_and_record, validate_evidence_issuer
)
from src.decision_attestation import fingerprint, sign_claim
from src.governance_decision import evaluate_documented_scenario
from src.simulate import run_all, summary as simulation_summary

ROOT = Path(__file__).resolve().parent.parent
POLICY = json.loads((ROOT / "risk_register/geo-001-governance-policy-draft.json").read_text())
IMPACT = json.loads((ROOT / "risk_register/geo-001-impact-scenario.json").read_text())
NOW = datetime.now(timezone.utc).replace(microsecond=0)
PEOPLE = {
    "policy-admin": {"role": "policy-authority", "key": b"fixture-policy-admin-not-secret-ABC123456789"},
    "cpo": {"role": "chief-privacy-officer", "key": b"fixture-cpo-signing-not-secret-ABC123456789"},
    "analyst": {"role": "evidence-producer", "key": b"fixture-analyst-not-secret-ABC123456789"}
}
ISSUERS = {
    "ci-fixture": {"role": "evidence-issuer", "key": b"fixture-ci-issuer-not-secret-ABC123456789"},
    "untrusted": {"role": "other", "key": b"fixture-rogue-issuer-not-secret-ABC123456789"}
}
CONTEXT = {
    "model_version": "demo-model-v1", "data_sources": ["synthetic-location"],
    "agent_permissions": ["read:location:navigation"],
    "tool_integrations": ["purpose-gate"],
    "use_case": "navigation", "control_version": "purpose-gate-v1"
}


def signed(claim, actor, registry=PEOPLE):
    return sign_claim(claim, registry[actor]["key"])


def setup(tmp_path):
    evidence = {
        "scenario_id": "GEO-001", "tested_at": NOW.isoformat(), "tested_by": "analyst",
        "results": {"design": "pass", "implementation": "pass", "operation": "pass"},
        "conditions": {"commit": "a" * 40, "ci_run": "123456", "python": "3.12.3",
                       "environment": "CI"}
    }
    evidence["simulation"] = {"results": {"gate_on": simulation_summary(run_all())["gate_on"]}}
    evidence["operating_context_hash"] = fingerprint(CONTEXT)
    assessment = evaluate_documented_scenario(
        POLICY, {"likelihood": 4, "impact": 5}, evidence,
        observed_leaks=0, impact_scenario=IMPACT, now=NOW,
        expected_policy_sha256=fingerprint(POLICY))
    policy_claim = {
        "kind": "policy_approval", "signed_by": "policy-admin",
        "policy_hash": fingerprint(POLICY), "policy_version": POLICY["version"],
        "issued_at": (NOW - timedelta(days=1)).isoformat(),
        "expires_at": (NOW + timedelta(days=1)).isoformat()
    }
    approval_claim = {
        "kind": "risk_acceptance", "signed_by": "cpo",
        "decision_id": "GEO-001-DECISION-ONE", "policy_hash": fingerprint(POLICY),
        "policy_version": POLICY["version"], "scenario_id": "GEO-001",
        "assessment_hash": fingerprint(assessment), "evidence_hash": fingerprint(evidence),
        "context_hash": fingerprint(CONTEXT), "decision": "accept",
        "rationale": "Explicit fictional risk-owner acceptance for recorded evidence.",
        "issued_at": (NOW - timedelta(days=1)).isoformat(),
        "expires_at": (NOW + timedelta(days=1)).isoformat()
    }
    issuer_claim = {
        "kind": "ci_evidence", "scenario_id": "GEO-001", "signed_by": "ci-fixture",
        "evidence_hash": fingerprint(evidence), "commit": "a" * 40,
        "ci_run": "123456", "python": "3.12.3",
        "issued_at": NOW.isoformat()
    }
    return dict(
        db_path=tmp_path / "receipts.sqlite", policy=copy.deepcopy(POLICY),
        assessment=assessment, evidence=evidence,
        policy_envelope=signed(policy_claim, "policy-admin"),
        approval_envelope=signed(approval_claim, "cpo"),
        issuer_envelope=signed(issuer_claim, "ci-fixture", ISSUERS),
        trusted_people=PEOPLE, trusted_issuers=ISSUERS,
        baseline_context=copy.deepcopy(CONTEXT),
        current_context=copy.deepcopy(CONTEXT), now=NOW,
        registered_inherent={"likelihood": 4, "impact": 5},
        registered_impact=copy.deepcopy(IMPACT),
        trusted_inherent_hash=fingerprint({"likelihood": 4, "impact": 5}),
        trusted_impact_hash=fingerprint(IMPACT)
    )


def test_validation_01_valid_fixture_recorded_without_execution(tmp_path):
    result = validate_and_record(**setup(tmp_path))
    assert result["status"] == "RECORDED_SYNTHETIC_RISK_ACCEPTANCE"
    assert result["execution_authorized"] is False
    assert result["evidence_provenance"]["status"] == "SYNTHETIC_ISSUER_VERIFIED"


def test_validation_02_replay_after_new_connection_rejected(tmp_path):
    args = setup(tmp_path)
    validate_and_record(**args)
    with pytest.raises(ValidationError, match="replayed"):
        validate_and_record(**args)


def test_validation_03_store_has_persistent_record(tmp_path):
    args = setup(tmp_path)
    validate_and_record(**args)
    with sqlite3.connect(args["db_path"]) as con:
        rows = con.execute("SELECT decision_id FROM decision_receipts").fetchall()
    assert rows == [("GEO-001-DECISION-ONE",)]


def test_validation_04_concurrent_same_decision_only_one_wins(tmp_path):
    args = setup(tmp_path)
    def attempt(_):
        try:
            validate_and_record(**args)
            return True
        except ValidationError as exc:
            assert "replayed" in str(exc)
            return False
    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(attempt, range(2)))
    assert sorted(outcomes) == [False, True]


def test_validation_05_modified_evidence_rejected(tmp_path):
    args = setup(tmp_path)
    args["evidence"]["results"]["operation"] = "fail"
    with pytest.raises(ValidationError, match="evidence contents changed"):
        validate_and_record(**args)


def test_validation_06_fake_issuer_role_rejected(tmp_path):
    args = setup(tmp_path)
    claim = args["issuer_envelope"]["claim"]
    claim["signed_by"] = "untrusted"
    args["issuer_envelope"] = signed(claim, "untrusted", ISSUERS)
    with pytest.raises(ValidationError, match="lacks evidence-issuer role"):
        validate_and_record(**args)


def test_validation_07_wrong_ci_commit_rejected(tmp_path):
    args = setup(tmp_path)
    claim = args["issuer_envelope"]["claim"]
    claim["commit"] = "b" * 40
    args["issuer_envelope"] = signed(claim, "ci-fixture", ISSUERS)
    with pytest.raises(ValidationError, match="commit mismatch"):
        validate_and_record(**args)


def test_validation_08_changed_operating_context_requires_review(tmp_path):
    args = setup(tmp_path)
    args["current_context"]["agent_permissions"].append("read:location:marketing")
    with pytest.raises(ValidationError, match="operating context|revalidation_required"):
        validate_and_record(**args)


def test_validation_09_all_six_trigger_dimensions_detected():
    for field in REVALIDATION_FIELDS:
        current = copy.deepcopy(CONTEXT)
        current[field] = "changed-value"
        assert field + ":changed" in revalidation_required(CONTEXT, current)


def test_validation_10_missing_context_field_fails_closed():
    current = copy.deepcopy(CONTEXT)
    del current["model_version"]
    assert "model_version:missing" in revalidation_required(CONTEXT, current)


def test_validation_11_unchanged_context_can_proceed():
    assert revalidation_required(CONTEXT, copy.deepcopy(CONTEXT)) == []


def test_validation_12_context_hash_binds_human_approval(tmp_path):
    args = setup(tmp_path)
    args["approval_envelope"]["claim"]["context_hash"] = "0" * 64
    args["approval_envelope"] = signed(args["approval_envelope"]["claim"], "cpo")
    with pytest.raises(ValidationError, match="not bound"):
        validate_and_record(**args)


def test_validation_13_forged_issuer_signature_rejected(tmp_path):
    args = setup(tmp_path)
    args["issuer_envelope"]["mac"] = "0" * 64
    with pytest.raises(ValidationError, match="untrusted"):
        validate_and_record(**args)


def test_validation_14_no_db_record_if_validation_fails(tmp_path):
    args = setup(tmp_path)
    args["current_context"]["model_version"] = "v2"
    with pytest.raises(ValidationError):
        validate_and_record(**args)
    assert not args["db_path"].exists()


def test_validation_15_approval_does_not_survive_evidence_reissue(tmp_path):
    args = setup(tmp_path)
    args["evidence"]["conditions"]["ci_run"] = "new-run"
    args["issuer_envelope"]["claim"]["ci_run"] = "new-run"
    args["issuer_envelope"]["claim"]["evidence_hash"] = fingerprint(args["evidence"])
    args["issuer_envelope"] = signed(args["issuer_envelope"]["claim"], "ci-fixture", ISSUERS)
    with pytest.raises(ValidationError, match="evidence changed since review"):
        validate_and_record(**args)


def test_validation_16_untrusted_claim_not_proof_of_external_ci(tmp_path):
    args = setup(tmp_path)
    args["evidence"]["conditions"]["environment"] = "local"
    args["issuer_envelope"]["claim"]["evidence_hash"] = fingerprint(args["evidence"])
    args["issuer_envelope"] = signed(args["issuer_envelope"]["claim"], "ci-fixture", ISSUERS)
    with pytest.raises(ValidationError, match="claimed CI environment"):
        validate_and_record(**args)
