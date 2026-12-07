"""Structured, hypothetical GEO-001 impact estimation.

This estimates an illustrative scenario total from named cost components.
It is NOT a probability model, quantitative risk distribution, actuarial model,
observed loss, or proof of an organization's risk-bearing capacity.
"""
from datetime import date
from decimal import Decimal, InvalidOperation


class ImpactModelError(ValueError):
    """Missing, contradictory, or invalid assumption-based exposure inputs."""


ALLOWED_CATEGORIES = (
    "investigation", "notification", "legal", "remediation",
    "operations", "customer_support", "other"
)


def money(value):
    if isinstance(value, bool) or value is None:
        raise ImpactModelError("monetary amount must be explicitly provided")
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ImpactModelError("invalid monetary amount") from exc
    if not amount.is_finite() or amount < 0 or amount.as_tuple().exponent < -2:
        raise ImpactModelError("amount must be finite, nonnegative and at most two decimal places")
    return amount


def estimate_impact(scenario):
    """Return transparent hypothetical total; reject missing evidence of assumptions.

    Component totals are input judgments, not inferred from unauthorized request counts.
    No double-count prevention beyond unique category keys is claimed.
    """
    if not isinstance(scenario, dict):
        raise ImpactModelError("scenario must be an object")
    if scenario.get("scenario_id") != "GEO-001":
        raise ImpactModelError("unexpected scenario identifier")
    if scenario.get("currency") != "USD":
        raise ImpactModelError("only USD is supported in this synthetic model")
    if scenario.get("basis") != "hypothetical":
        raise ImpactModelError("estimate must be identified as hypothetical")
    if not isinstance(scenario.get("assumptions"), str) or not scenario["assumptions"].strip():
        raise ImpactModelError("documented assumptions required")
    if not isinstance(scenario.get("prepared_by"), str) or not scenario["prepared_by"].strip():
        raise ImpactModelError("preparer attribution required")
    try:
        date.fromisoformat(scenario["as_of"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ImpactModelError("valid as_of date required") from exc
    components = scenario.get("components")
    if not isinstance(components, list) or not components:
        raise ImpactModelError("at least one component required")
    seen = set()
    details = []
    total = Decimal("0.00")
    for item in components:
        if not isinstance(item, dict):
            raise ImpactModelError("component must be an object")
        category = item.get("category")
        if category not in ALLOWED_CATEGORIES or category in seen:
            raise ImpactModelError("unsupported or duplicate category")
        seen.add(category)
        rationale = item.get("rationale")
        if not isinstance(rationale, str) or not rationale.strip():
            raise ImpactModelError("each component requires a rationale")
        amount = money(item.get("amount_usd"))
        total += amount
        details.append({"category": category, "amount_usd": f"{amount:.2f}",
                        "rationale": rationale})
    return {
        "scenario_id": "GEO-001",
        "basis": "hypothetical",
        "currency": "USD",
        "as_of": scenario["as_of"],
        "prepared_by": scenario["prepared_by"],
        "assumptions": scenario["assumptions"],
        "components": details,
        "total_usd": f"{total:.2f}",
        "limitations": (
            "Illustrative additive cost scenario only; no loss probability, financial "
            "resources, incident likelihood, insurance recoveries, or verified enterprise capacity."
        ),
    }
