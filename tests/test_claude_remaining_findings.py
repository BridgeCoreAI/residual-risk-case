"""Claude review remediation cases: remaining Medium and Low findings.

Only tests demonstrator-level safeguards. Does not assert a production IAM,
asymmetric signing service, externally attested clock, or tamper-proof ledger.
"""
import copy
from datetime import datetime, timedelta, timezone
from pathlib import Path
import hashlib
import json
import sqlite3

import pytest

from src.assurance_validation import (
    ValidationError, receipt_status, revoke_receipt, validate_and_record,
    validate_research_policy
)
from src.decision_attestation import AttestationError, fingerprint, verify_decision
from src.evidence_provenance import EvidenceArtifactError, verify_artifact
from src.purpose_gate import Gate, LocationStore, PurposeViolation
from src.recovery import Recovery, RecoveryError
from src.defective_gate import DefectiveGate
from src.rating import rate, residual
from src.simulate import run_all, summary
from tests.test_assurance_validation import setup, POLICY, IMPACT

ROOT = Path(__file__).resolve().parent.parent


def test_m1_forged_impact_and_matching_caller_hash_rejected(tmp_path):
    args = setup(tmp_path)
    for item in args["registered_impact"]["components"]:
        item["amount_usd"] = "0.00"
    args["trusted_impact_hash"] = fingerprint(args["registered_impact"])
    with pytest.raises(ValidationError, match="registered impact"):
        validate_and_record(**args)


def test_m2_empty_database_filename_rejected(tmp_path):
    args = setup(tmp_path)
    args["db_path"] = ""
    with pytest.raises(ValidationError, match="persistent SQLite"):
        validate_and_record(**args)


def test_m2_trusted_configured_ledger_disallows_substitution(tmp_path, monkeypatch):
    args = setup(tmp_path)
    monkeypatch.setenv("GEO001_LEDGER_PATH", str(tmp_path / "authoritative.sqlite"))
    with pytest.raises(ValidationError, match="configured"):
        validate_and_record(**args)


def test_m2_receipt_lifecycle_and_context_expiry(tmp_path):
    args = setup(tmp_path)
    receipt = validate_and_record(**args)
    assert receipt_status(db_path=args["db_path"], decision_id=receipt["decision_id"],
                          current_context=args["current_context"]) == "CURRENT_SYNTHETIC_RECEIPT_ONLY"
    changed = copy.deepcopy(args["current_context"])
    changed["control_version"] = "v2"
    assert receipt_status(db_path=args["db_path"], decision_id=receipt["decision_id"],
                          current_context=changed) == "REVALIDATION_REQUIRED"
    with pytest.raises(ValidationError, match="authority"):
        revoke_receipt(db_path=args["db_path"], decision_id=receipt["decision_id"])
    assert revoke_receipt(db_path=args["db_path"], decision_id=receipt["decision_id"],
                          authorized_fixture=True) == "REVOKED_SYNTHETIC_RECEIPT"
    assert receipt_status(db_path=args["db_path"], decision_id=receipt["decision_id"],
                          current_context=args["current_context"]) == "REVOKED"


def test_m3_shared_policy_and_risk_owner_key_rejected(tmp_path):
    args = setup(tmp_path)
    actors = copy.deepcopy(args["trusted_people"])
    actors["cpo"]["key"] = actors["policy-admin"]["key"]
    args["trusted_people"] = actors
    with pytest.raises(ValidationError, match="key overlap"):
        validate_and_record(**args)


def test_m3_issuer_is_risk_owner_rejected(tmp_path):
    args = setup(tmp_path)
    args["issuer_envelope"]["claim"]["signed_by"] = "cpo"
    with pytest.raises(ValidationError, match="identity overlap"):
        validate_and_record(**args)


def test_m4_role_missing_in_policy_fail_closed():
    policy = copy.deepcopy(POLICY)
    del policy["risk_owner_role"]
    with pytest.raises(ValidationError, match="registry"):
        validate_research_policy(policy)


def test_m5_policy_appetite_tolerance_and_age_expansion_refused():
    for path, value in [
        (("appetite", "maximum_residual_score_for_review"), 25),
        (("tolerance", "maximum_unauthorized_disclosures_in_test_stream"), 13),
        (("evidence", "maximum_age_days"), 36500),
        (("capacity", "maximum_modeled_loss_usd"), "1000000000.00"),
    ]:
        policy = copy.deepcopy(POLICY)
        policy[path[0]][path[1]] = value
        with pytest.raises(ValidationError, match="registry"):
            validate_research_policy(policy)


@pytest.mark.parametrize("consent", [
    {"purposes": "navigation-and-marketing", "expires_at": "2027-01-01T00:00:00+00:00"},
    {"purposes": ["navigation"], "expires_at": "2027-01-01T00:00:00"},
    {"purposes": ["navigation"]},
    {"purposes": 123, "expires_at": "2027-01-01T00:00:00+00:00"},
    None,
])
def test_m6_malformed_consent_denied_and_logged(consent):
    gate = Gate()
    assert gate.decide("navigation", consent, datetime(2026, 11, 13, tzinfo=timezone.utc)) is False
    assert gate.log[-1]["allowed"] is False


def test_m6_store_returns_defensive_copy():
    store = LocationStore(Gate(), {"u1": {"lat": 38.9}})
    consent = {"purposes": ["navigation"], "expires_at": "2027-01-01T00:00:00+00:00"}
    copied = store.read("u1", "navigation", consent, datetime(2026, 11, 13, tzinfo=timezone.utc))
    copied["lat"] = 0
    assert store._records["u1"]["lat"] == 38.9


def test_m7_readme_not_accepted_as_corrected_gate_source():
    recovery = Recovery()
    recovery.invalidate("src/defective_gate.py", DefectiveGate())
    recovery.record_correction("README.md")
    with pytest.raises(RecoveryError, match="corrected source"):
        recovery.retest("README.md", Gate(), regression_passed=True)


def test_l1_fractional_age_90_days_12_hours_cannot_reduce():
    t = datetime(2026, 9, 1, tzinfo=timezone.utc)
    evidence = {"tested_at": t.isoformat(),
                "results": {"design": "pass", "implementation": "pass", "operation": "pass"}}
    result = residual(rate(4, 5), evidence, t + timedelta(days=90, hours=12))
    assert result["score"] == 20


def test_l1_naive_time_rejected():
    evidence = {"tested_at": "2026-09-01T00:00:00",
                "results": {"design": "pass", "implementation": "pass", "operation": "pass"}}
    with pytest.raises(ValueError, match="timezone"):
        residual(rate(4, 5), evidence, datetime(2026, 9, 2, tzinfo=timezone.utc))


def test_l2_non_ascii_mac_rejected_with_domain_error(tmp_path):
    from src.decision_attestation import _validate_signed
    args = setup(tmp_path)
    env = copy.deepcopy(args["approval_envelope"])
    env["mac"] = "é" * 64
    with pytest.raises(AttestationError):
        _validate_signed(env, args["trusted_people"]["cpo"]["key"])


def test_m8_manifest_matches_source_then_detects_modified_bytes(tmp_path):
    source = ROOT / "src" / "purpose_gate.py"
    sha = hashlib.sha256(source.read_bytes()).hexdigest()
    commit = "f" * 40
    record = {"scenario_id": "GEO-001", "conditions": {"commit": commit, "source_sha256": sha},
              "results": {x: "pass" for x in ("design", "implementation", "operation", "recovery")},
              "simulation": {"results": summary(run_all())}}
    file = tmp_path / "evidence-test.json"
    file.write_text(json.dumps(record, indent=2))
    manifest = tmp_path / "evidence-test.manifest.json"
    manifest.write_text(json.dumps({
        "file": file.name, "sha256": hashlib.sha256(file.read_bytes()).hexdigest(),
        "canonical_sha256": fingerprint(record), "control_sha256": sha, "commit": commit
    }))
    assert verify_artifact(file, manifest, expected_commit=commit,
                           control_source=source)["status"] == "LOCAL_ARTIFACT_CONSISTENT_ONLY"
    file.write_text(file.read_text() + " ")
    with pytest.raises(EvidenceArtifactError, match="raw digest"):
        verify_artifact(file, manifest, expected_commit=commit, control_source=source)


def test_m8_wrong_source_commit_is_rejected(tmp_path):
    source = ROOT / "src" / "purpose_gate.py"
    sha = hashlib.sha256(source.read_bytes()).hexdigest()
    commit = "f" * 40
    record = {"scenario_id": "GEO-001", "conditions": {"commit": commit, "source_sha256": sha},
              "results": {x: "pass" for x in ("design", "implementation", "operation", "recovery")},
              "simulation": {"results": summary(run_all())}}
    file = tmp_path / "evidence-test.json"
    file.write_text(json.dumps(record))
    manifest = tmp_path / "evidence-test.manifest.json"
    manifest.write_text(json.dumps({
        "file": file.name, "sha256": hashlib.sha256(file.read_bytes()).hexdigest(),
        "canonical_sha256": fingerprint(record), "control_sha256": sha, "commit": commit
    }))
    with pytest.raises(EvidenceArtifactError, match="commit"):
        verify_artifact(file, manifest, expected_commit="a" * 40, control_source=source)


def test_m7_retest_executes_recorded_source_not_preloaded_monkeypatch(monkeypatch):
    """Preloaded Gate object may be patched; retest must use hashed source bytes."""
    recovery = Recovery()
    recovery.invalidate("src/defective_gate.py", DefectiveGate())
    recovery.record_correction("src/purpose_gate.py")
    local = Gate()
    monkeypatch.setattr(Gate, "decide", lambda self, *args: True)
    # The supplied instance now behaves incorrectly, but recorded bytes
    # from src/purpose_gate.py are reloaded and retested instead.
    assert recovery.retest("src/purpose_gate.py", local, regression_passed=True) is True


def test_l3_rewritten_chain_cannot_match_reviewed_golden_head():
    from src.simulate import run, chain, verify_chain, EXPECTED_GATE_CHAIN_HEAD
    original = run(Gate())["log"]
    modified = [{k: v for k, v in e.items() if k not in ("prev", "hash")}
                for e in original]
    modified[0]["allowed"] = not modified[0]["allowed"]
    forged = chain(modified)
    assert verify_chain(forged)
    assert not verify_chain(forged, expected_head=EXPECTED_GATE_CHAIN_HEAD)


def test_m2_missing_authoritative_ledger_configuration_rejected(tmp_path, monkeypatch):
    args = setup(tmp_path)
    monkeypatch.delenv("GEO001_LEDGER_PATH")
    with pytest.raises(ValidationError, match="configured ledger"):
        validate_and_record(**args)
