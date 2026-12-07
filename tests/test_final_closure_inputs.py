"""SM-L2 public-boundary negative input regression tests.

All malformed external records must fail closed with the documented
AttestationError or ValidationError, not raw Python implementation errors.
"""
import copy
import pytest

from src.assurance_validation import ValidationError, validate_and_record, validate_evidence_issuer
from src.decision_attestation import AttestationError, sign_claim, verify_decision, _timestamp
from tests.test_assurance_validation import setup
from tests.test_decision_attestation import fixture


@pytest.mark.parametrize("field,value", [
    ("approval_envelope", None),
    ("policy_envelope", None),
    ("issuer_envelope", None),
    ("trusted_people", None),
    ("current_context", None),
    ("now", None),
    ("evidence", None),
    ("assessment", None),
])
def test_l2_malformed_validation_parameter_returns_domain_error(tmp_path, field, value):
    args = setup(tmp_path)
    args[field] = value
    with pytest.raises(ValidationError):
        validate_and_record(**args)
    assert not args["db_path"].exists()


def test_l2_nan_in_signed_evidence_returns_validation_error(tmp_path):
    args = setup(tmp_path)
    args["evidence"]["results"]["unexpected"] = float("nan")
    with pytest.raises(ValidationError):
        validate_and_record(**args)
    assert not args["db_path"].exists()


@pytest.mark.parametrize("field", ["approval_envelope", "policy_envelope", "trusted_people", "now"])
def test_l2_malformed_direct_attestation_returns_domain_error(field):
    args = fixture()
    args[field] = None
    with pytest.raises(AttestationError):
        verify_decision(**args)


def test_l2_nan_claim_cannot_be_signed():
    with pytest.raises(AttestationError, match="invalid JSON claim"):
        sign_claim({"bad": float("nan")}, b"test-fixture-key-material-long-enough-123456")


@pytest.mark.parametrize("time", [None, 123, "not-a-date", "2026-12-06T12:00:00"])
def test_l2_invalid_timestamps_are_domain_errors(time):
    with pytest.raises(AttestationError):
        _timestamp(time)


def test_l2_malformed_direct_issuer_returns_domain_error():
    args = fixture()
    with pytest.raises(ValidationError):
        validate_evidence_issuer(None, None, None, None)
