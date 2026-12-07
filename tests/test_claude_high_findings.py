"""Regression checks for Claude SM-H1/H2/H3/H4 and SM-M6.

These tests validate the synthetic lab boundary only; they do not demonstrate
external CI identity, trusted clock service, or a production configuration registry.
"""
import copy
import json
from datetime import timedelta
from pathlib import Path
import xml.etree.ElementTree as ET

import pytest

from scripts.run_evidence import verify_required_tests
from src.assurance_validation import ValidationError, validate_and_record
from src.decision_attestation import fingerprint, sign_claim
from src.purpose_gate import Gate, POLICY
from src.simulate import run, run_all, summary as sim_summary
from tests.test_assurance_validation import setup, PEOPLE, ISSUERS

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = json.loads((ROOT / "risk_register/geo-001-required-tests.json").read_text())


def fake_junit(*, skip=None, missing=None, extra=False):
    cases = []
    skip, missing = skip or set(), missing or set()
    for dim, required in MANIFEST["required"].items():
        for base, count in required.items():
            for i in range(count):
                if base in missing:
                    continue
                name = base + (f"[{i}]" if count > 1 else "")
                tc = ET.Element("testcase", name=name)
                if base in skip:
                    ET.SubElement(tc, "skipped")
                cases.append(tc)
    if extra:
        cases.append(ET.Element("testcase", name="test_operation_unlisted_new_test"))
    return cases


def signed_evidence(args):
    issuer = args["issuer_envelope"]["claim"]
    issuer["evidence_hash"] = fingerprint(args["evidence"])
    args["issuer_envelope"] = sign_claim(issuer, ISSUERS["ci-fixture"]["key"])
    approval = args["approval_envelope"]["claim"]
    approval["evidence_hash"] = fingerprint(args["evidence"])
    args["approval_envelope"] = sign_claim(approval, PEOPLE["cpo"]["key"])


def test_claude_h1_manifest_all_required_executed_pass():
    status, _ = verify_required_tests(fake_junit(), MANIFEST, 0)
    assert all(x == "pass" for x in status.values())


def test_claude_h1_skipped_operation_test_is_failure():
    status, detail = verify_required_tests(
        fake_junit(skip={"test_operation_every_decision_is_logged"}), MANIFEST, 0)
    assert status["operation"] == "fail"
    assert any(x["result"] == "fail" for x in detail)


def test_claude_h1_all_operation_tests_skipped_cannot_reduce_risk():
    names = set(MANIFEST["required"]["operation"])
    status, _ = verify_required_tests(fake_junit(skip=names), MANIFEST, 0)
    assert status["operation"] == "fail"


def test_claude_h1_missing_test_fails():
    status, _ = verify_required_tests(
        fake_junit(missing={"test_operation_sim_is_deterministic"}), MANIFEST, 0)
    assert status["operation"] == "fail"


def test_claude_h1_unlisted_test_does_not_replace_required_test():
    status, _ = verify_required_tests(
        fake_junit(missing={"test_operation_sim_is_deterministic"}, extra=True),
        MANIFEST, 0)
    assert status["operation"] == "fail"


def test_claude_h1_nonzero_pytest_exit_fails_all_dimensions():
    status, _ = verify_required_tests(fake_junit(), MANIFEST, 1)
    assert all(x == "fail" for x in status.values())


@pytest.mark.parametrize("field,value", [
    ("allowed", 20), ("blocked", 12), ("allowed", -5),
    ("over_blocks", 7), ("chain_head", "zz"),
])
def test_claude_h2_replay_rejects_forged_signed_counters(tmp_path, field, value):
    args = setup(tmp_path)
    args["evidence"]["simulation"]["results"]["gate_on"][field] = value
    signed_evidence(args)
    with pytest.raises(ValidationError, match="simulation"):
        validate_and_record(**args)


def test_claude_h2_local_reference_summary_has_expected_boundary():
    gate = sim_summary(run_all())["gate_on"]
    assert (gate["requests"], gate["allowed"], gate["blocked"],
            gate["leaks"], gate["over_blocks"]) == (32, 3, 29, 0, 0)


def test_claude_m6_mutating_gate_policy_does_not_change_oracle():
    before = tuple(POLICY["permitted_purposes"])
    gate = Gate()
    gate.policy["permitted_purposes"].append("marketing")
    result = run(gate)
    assert result["leaks"] > 0
    assert tuple(POLICY["permitted_purposes"]) == before


def test_claude_h3_backdated_evaluation_clock_rejected(tmp_path):
    args = setup(tmp_path)
    args["now"] -= timedelta(days=200)
    with pytest.raises(ValidationError, match="clock"):
        validate_and_record(**args)


def test_claude_h3_forward_dated_evaluation_clock_rejected(tmp_path):
    args = setup(tmp_path)
    args["now"] += timedelta(days=1)
    with pytest.raises(ValidationError, match="clock"):
        validate_and_record(**args)


def test_claude_h4_caller_replaces_baseline_with_current_rejected(tmp_path):
    args = setup(tmp_path)
    args["current_context"]["control_version"] = "purpose-gate-v2"
    args["baseline_context"] = copy.deepcopy(args["current_context"])
    with pytest.raises(ValidationError, match="baseline"):
        validate_and_record(**args)


def test_claude_h4_context_must_be_bound_to_signed_evidence(tmp_path):
    args = setup(tmp_path)
    args["current_context"]["control_version"] = "purpose-gate-v2"
    args["baseline_context"] = copy.deepcopy(args["baseline_context"])
    with pytest.raises(ValidationError, match="operating context"):
        validate_and_record(**args)


def test_claude_h4_reissued_evidence_with_wrong_context_fails(tmp_path):
    args = setup(tmp_path)
    args["evidence"]["operating_context_hash"] = "0" * 64
    signed_evidence(args)
    with pytest.raises(ValidationError, match="operating context"):
        validate_and_record(**args)
