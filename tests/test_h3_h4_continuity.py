"""High-severity Second-Model Review (SM) H3/H4 continuity regressions.

Tests use fixture identities and an isolated SQLite ledger, not real
production identity, CI event ingestion, or a trusted external time service.
"""
import copy
from datetime import datetime, timedelta, timezone
import sqlite3

import pytest

from src.assurance_validation import (
    ValidationError, DEMO_BASELINE_REVISION, receipt_status,
    record_material_event, validate_and_record,
)
from src.decision_attestation import sign_claim
from tests.test_assurance_validation import setup, PEOPLE


def assert_no_accepted_receipts(db_path):
    # Fail-closed validation may refuse to create the receipt table at all.
    with sqlite3.connect(db_path) as conn:
        existing = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='decision_receipts'"
        ).fetchone()
        if existing:
            assert conn.execute("SELECT count(*) FROM decision_receipts").fetchone()[0] == 0


def test_h3_receipt_uses_verifier_recording_time(tmp_path):
    args = setup(tmp_path)
    # Test fixture assessment remains tied to its exact supplied instant.
    receipt = validate_and_record(**args)
    recorded = datetime.fromisoformat(receipt["recorded_at"])
    supplied = args["now"]
    assert abs((recorded - datetime.now(timezone.utc)).total_seconds()) < 20
    assert recorded != supplied
    assert receipt["baseline_revision"] == DEMO_BASELINE_REVISION
    with sqlite3.connect(args["db_path"]) as conn:
        stored, revision = conn.execute(
            "SELECT recorded_at, baseline_revision FROM decision_receipts"
        ).fetchone()
    assert stored == receipt["recorded_at"]
    assert revision == DEMO_BASELINE_REVISION


def test_h3_approval_expired_at_recording_cannot_be_inserted(tmp_path):
    args = setup(tmp_path)
    claim = args["approval_envelope"]["claim"]
    # Valid at the assessment timestamp, but expired before host-recording.
    claim["expires_at"] = (datetime.now(timezone.utc) -
                           timedelta(milliseconds=100)).isoformat()
    args["approval_envelope"] = sign_claim(claim, PEOPLE["cpo"]["key"])
    with pytest.raises(ValidationError, match="recording time|validity"):
        validate_and_record(**args)
    # No acceptance persisted.
    assert_no_accepted_receipts(args["db_path"])


def test_h4_material_event_invalidates_existing_receipt(tmp_path):
    args = setup(tmp_path)
    accepted = validate_and_record(**args)
    before = receipt_status(db_path=args["db_path"], decision_id=accepted["decision_id"],
                            current_context=args["current_context"])
    assert before == "CURRENT_SYNTHETIC_RECEIPT_ONLY"
    event = record_material_event(
        db_path=args["db_path"], event_type="permissions_changed",
        details={"permission": "read:location:marketing"}, authorized_fixture=True
    )
    assert event["status"] == "REVALIDATION_REQUIRED"
    assert receipt_status(db_path=args["db_path"], decision_id=accepted["decision_id"],
                          current_context=args["current_context"]) == "REVALIDATION_REQUIRED"


@pytest.mark.parametrize("trigger", [
    "model_version_changed", "data_source_changed", "permissions_changed",
    "tool_integration_changed", "use_case_changed", "control_version_changed",
    "incident_detected", "control_test_failed", "vendor_change",
])
def test_h4_any_material_event_blocks_new_approval_with_unchanged_context(tmp_path, trigger):
    args = setup(tmp_path)
    record_material_event(db_path=args["db_path"], event_type=trigger,
                          details={"reassessment": "required"}, authorized_fixture=True)
    with pytest.raises(ValidationError, match="material event"):
        validate_and_record(**args)
    with sqlite3.connect(args["db_path"]) as con:
        assert con.execute("SELECT count(*) FROM decision_receipts").fetchone()[0] == 0


def test_h4_caller_replaced_baseline_still_denied_with_existing_event(tmp_path):
    args = setup(tmp_path)
    record_material_event(db_path=args["db_path"], event_type="incident_detected",
                          details={"scenario": "GEO-001"}, authorized_fixture=True)
    # Even identical caller-supplied baseline/current context cannot hide an
    # event from the configured ledger.
    args["baseline_context"] = copy.deepcopy(args["current_context"])
    with pytest.raises(ValidationError, match="material event"):
        validate_and_record(**args)


def test_h4_unauthorized_or_unknown_material_event_rejected(tmp_path):
    args = setup(tmp_path)
    with pytest.raises(ValidationError, match="authority"):
        record_material_event(db_path=args["db_path"], event_type="incident_detected",
                              details={"case": "x"})
    with pytest.raises(ValidationError, match="unknown"):
        record_material_event(db_path=args["db_path"], event_type="arbitrary",
                              details={"case": "x"}, authorized_fixture=True)
    assert not args["db_path"].exists()
