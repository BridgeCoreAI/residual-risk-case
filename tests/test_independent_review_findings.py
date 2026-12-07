"""Mandatory adversarial regression checks for remediated IR-01/02/03.

Each probe attempts to re-sign an inconsistent assessment. The independent
validation boundary must reject each manipulated record.
"""
import pytest

from src.decision_attestation import fingerprint, sign_claim
from src.assurance_validation import ValidationError, validate_and_record
from tests.test_assurance_validation import setup, PEOPLE


def resign_assessment(args):
    claim = args["approval_envelope"]["claim"]
    claim["assessment_hash"] = fingerprint(args["assessment"])
    args["approval_envelope"] = sign_claim(claim, PEOPLE["cpo"]["key"])


def test_review_ir01_overscored_assessment_must_be_rejected(tmp_path):
    args = setup(tmp_path)
    args["assessment"]["effective_residual"]["score"] = 1
    resign_assessment(args)
    with pytest.raises(ValidationError):
        validate_and_record(**args)


def test_review_ir02_positive_leak_count_with_review_eligible_must_be_rejected(tmp_path):
    args = setup(tmp_path)
    args["assessment"]["observed_synthetic_leaks"] = 13
    resign_assessment(args)
    with pytest.raises(ValidationError):
        validate_and_record(**args)


def test_review_ir03_excess_capacity_impact_must_be_rejected(tmp_path):
    args = setup(tmp_path)
    args["assessment"]["impact_model"]["total_usd"] = "400000.00"
    resign_assessment(args)
    with pytest.raises(ValidationError):
        validate_and_record(**args)
