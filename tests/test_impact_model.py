"""Part 3: Verify source transparency and calculation integrity for modeled impact."""
import copy
import json
from pathlib import Path

import pytest
from src.impact_model import ImpactModelError, estimate_impact

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = json.loads((ROOT / "risk_register" / "geo-001-impact-scenario.json").read_text())


def changed(**updates):
    model = copy.deepcopy(SAMPLE)
    model.update(updates)
    return model


def test_impact_01_fixture_total_is_reproducible():
    result = estimate_impact(SAMPLE)
    assert result["total_usd"] == "100000.00"
    assert len(result["components"]) == 5


def test_impact_02_fictional_origin_retained():
    result = estimate_impact(SAMPLE)
    assert result["basis"] == "hypothetical"
    assert "Illustrative" in result["assumptions"]
    assert "no loss probability" in result["limitations"]


def test_impact_03_missing_documentation_refused():
    with pytest.raises(ImpactModelError):
        estimate_impact(changed(assumptions=""))


def test_impact_04_no_attribution_refused():
    with pytest.raises(ImpactModelError):
        estimate_impact(changed(prepared_by=""))


def test_impact_05_observed_loss_claim_not_allowed():
    with pytest.raises(ImpactModelError):
        estimate_impact(changed(basis="observed"))


def test_impact_06_only_explicit_usd_supported():
    with pytest.raises(ImpactModelError):
        estimate_impact(changed(currency="EUR"))


def test_impact_07_double_counted_category_refused():
    parts = copy.deepcopy(SAMPLE["components"])
    parts.append(copy.deepcopy(parts[0]))
    with pytest.raises(ImpactModelError):
        estimate_impact(changed(components=parts))


def test_impact_08_negative_nan_and_infinite_refused():
    for value in ("-10.00", "NaN", "Infinity", "1.234"):
        parts = copy.deepcopy(SAMPLE["components"])
        parts[0]["amount_usd"] = value
        with pytest.raises(ImpactModelError):
            estimate_impact(changed(components=parts))


def test_impact_09_missing_component_rationale_refused():
    parts = copy.deepcopy(SAMPLE["components"])
    parts[0]["rationale"] = ""
    with pytest.raises(ImpactModelError):
        estimate_impact(changed(components=parts))


def test_impact_10_unauthorized_category_refused():
    parts = copy.deepcopy(SAMPLE["components"])
    parts[0]["category"] = "guaranteed_fines"
    with pytest.raises(ImpactModelError):
        estimate_impact(changed(components=parts))


def test_impact_11_missing_cost_component_refused():
    with pytest.raises(ImpactModelError):
        estimate_impact(changed(components=[]))


def test_impact_12_total_changes_when_assumption_changes():
    parts = copy.deepcopy(SAMPLE["components"])
    parts[0]["amount_usd"] = "25000.01"
    assert estimate_impact(changed(components=parts))["total_usd"] == "100000.01"


def test_impact_13_exact_boundary_is_not_automatically_approval():
    result = estimate_impact(SAMPLE)
    assert "risk_accepted" not in result and "execution_authorized" not in result
