"""Review-only adversarial probes. Expected failures are OPEN, not passing controls.

These probes deliberately assemble internally inconsistent assessment records
then re-attest them with fixture keys. The verifier is expected to reject them,
but the current version checks envelope integrity rather than recomputation.
Each test is xfail(strict=True) so the CI remains usable while visibly tracking
the documented security gap. An unexpected pass becomes a CI failure until
the finding is reviewed and the test is converted to a normal regression.
"""
import pytest

from src.decision_attestation import fingerprint, sign_claim
from src.assurance_validation import ValidationError, validate_and_record
from tests.test_assurance_validation import setup, PEOPLE


def resign_assessment(args):
    claim = args["approval_envelope"]["claim"]
    claim["assessment_hash"] = fingerprint(args["assessment"])
    args["approval_envelope"] = sign_claim(claim, PEOPLE["cpo"]["key"])


@pytest.mark.xfail(strict=True, reason="IR-01: no independent risk-assessment recomputation")
def test_review_ir01_overscored_assessment_must_be_rejected(tmp_path):
    args = setup(tmp_path)
    args["assessment"]["effective_residual"]["score"] = 1
    resign_assessment(args)
    with pytest.raises(ValidationError):
        validate_and_record(**args)


@pytest.mark.xfail(strict=True, reason="IR-02: evidence/test leak count not independently cross-checked")
def test_review_ir02_positive_leak_count_with_review_eligible_must_be_rejected(tmp_path):
    args = setup(tmp_path)
    args["assessment"]["observed_synthetic_leaks"] = 13
    resign_assessment(args)
    with pytest.raises(ValidationError):
        validate_and_record(**args)


@pytest.mark.xfail(strict=True, reason="IR-03: modeled impact totals and capacity flag not recomputed")
def test_review_ir03_excess_capacity_impact_must_be_rejected(tmp_path):
    args = setup(tmp_path)
    args["assessment"]["impact_model"]["total_usd"] = "400000.00"
    resign_assessment(args)
    with pytest.raises(ValidationError):
        validate_and_record(**args)
