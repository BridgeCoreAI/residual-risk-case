"""Required remediation regression checks beyond the three original review probes.

All tests exercise a synthetic evidence issuer; they do not establish external
identity or actual GitHub artifact provenance.
"""
import copy
import pytest

from src.assurance_validation import ValidationError, validate_and_record
from src.decision_attestation import fingerprint, sign_claim
from tests.test_assurance_validation import setup, ISSUERS, PEOPLE


def resign_assessment(args):
    claim = args["approval_envelope"]["claim"]
    claim["assessment_hash"] = fingerprint(args["assessment"])
    args["approval_envelope"] = sign_claim(claim, PEOPLE["cpo"]["key"])


def resign_evidence(args):
    claim = args["issuer_envelope"]["claim"]
    claim["evidence_hash"] = fingerprint(args["evidence"])
    args["issuer_envelope"] = sign_claim(claim, ISSUERS["ci-fixture"]["key"])
    approval = args["approval_envelope"]["claim"]
    approval["evidence_hash"] = fingerprint(args["evidence"])
    args["approval_envelope"] = sign_claim(approval, PEOPLE["cpo"]["key"])


def test_remediation_01_trusted_inherent_pin_rejects_substitution(tmp_path):
    args = setup(tmp_path)
    args["registered_inherent"]["likelihood"] = 1
    with pytest.raises(ValidationError, match="registered inherent"):
        validate_and_record(**args)


def test_remediation_02_trusted_impact_pin_rejects_cost_substitution(tmp_path):
    args = setup(tmp_path)
    args["registered_impact"]["components"][0]["amount_usd"] = "0.00"
    with pytest.raises(ValidationError, match="registered impact"):
        validate_and_record(**args)


def test_remediation_03_absent_simulation_cannot_establish_tolerance(tmp_path):
    args = setup(tmp_path)
    del args["evidence"]["simulation"]
    resign_evidence(args)
    with pytest.raises(ValidationError, match="simulation"):
        validate_and_record(**args)


def test_remediation_04_synthetic_leak_mismatch_rejected_even_when_signed(tmp_path):
    args = setup(tmp_path)
    args["evidence"]["simulation"]["results"]["gate_on"]["leaks"] = 13
    resign_evidence(args)
    with pytest.raises(ValidationError, match="recalculated"):
        validate_and_record(**args)


def test_remediation_05_incomplete_request_stream_rejected_even_when_signed(tmp_path):
    args = setup(tmp_path)
    args["evidence"]["simulation"]["results"]["gate_on"]["requests"] = 31
    args["evidence"]["simulation"]["results"]["gate_on"]["blocked"] = 28
    resign_evidence(args)
    with pytest.raises(ValidationError, match="simulation"):
        validate_and_record(**args)


def test_remediation_06_false_chain_verification_rejected(tmp_path):
    args = setup(tmp_path)
    args["evidence"]["simulation"]["results"]["gate_on"]["chain_verified"] = False
    resign_evidence(args)
    with pytest.raises(ValidationError, match="simulation"):
        validate_and_record(**args)


def test_remediation_07_capacity_flag_forgery_rejected_even_when_signed(tmp_path):
    args = setup(tmp_path)
    args["assessment"]["capacity_within_boundary"] = False
    resign_assessment(args)
    with pytest.raises(ValidationError, match="recalculated"):
        validate_and_record(**args)


def test_remediation_08_risk_appetite_flag_forgery_rejected_even_when_signed(tmp_path):
    args = setup(tmp_path)
    args["assessment"]["appetite_within_boundary"] = False
    resign_assessment(args)
    with pytest.raises(ValidationError, match="recalculated"):
        validate_and_record(**args)


def test_remediation_09_impact_component_forgery_rejected_even_when_signed(tmp_path):
    args = setup(tmp_path)
    args["assessment"]["impact_model"]["components"][0]["amount_usd"] = "1.00"
    resign_assessment(args)
    with pytest.raises(ValidationError, match="recalculated"):
        validate_and_record(**args)


def test_remediation_10_no_record_written_on_forged_assessment(tmp_path):
    args = setup(tmp_path)
    args["assessment"]["effective_residual"]["score"] = 1
    resign_assessment(args)
    with pytest.raises(ValidationError, match="recalculated"):
        validate_and_record(**args)
    assert not args["db_path"].exists()
