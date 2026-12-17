"""Transparent, illustrative insurance planning calculations."""

from __future__ import annotations


def estimate_life_cover(
    annual_income: float, replacement_years: int, debt: float, assets: float
) -> dict[str, str]:
    amount = max(0, annual_income * replacement_years + debt - assets)
    return {
        "value": f"₹{amount:,.0f}",
        "explanation": (
            "Illustrative income-replacement estimate: annual income × selected "
            "years + loans − assets. It is not a recommendation or insurer offer."
        ),
    }


def _range(value: float, lower_rate: float, upper_rate: float) -> str:
    return f"₹{value * lower_rate:,.0f}–₹{value * upper_rate:,.0f} / year"


def estimate_car_premium(vehicle_value: float, comprehensive: bool) -> dict[str, str]:
    if comprehensive:
        value = _range(vehicle_value, 0.02, 0.04)
        explanation = (
            "A deliberately broad example range based only on 2–4% of the entered "
            "vehicle value. It is not based on insurer rates and excludes vehicle-, "
            "driver-, location- and policy-specific pricing."
        )
    else:
        value = "Not estimated"
        explanation = (
            "Third-party premiums depend on vehicle class and applicable tariff; "
            "this simple tool does not estimate them."
        )
    return {"value": value, "explanation": explanation}


def estimate_bike_premium(vehicle_value: float, comprehensive: bool) -> dict[str, str]:
    if comprehensive:
        value = _range(vehicle_value, 0.015, 0.035)
        explanation = (
            "A deliberately broad example range based only on 1.5–3.5% of the "
            "entered vehicle value. It is not based on insurer rates or a quotation."
        )
    else:
        value = "Not estimated"
        explanation = (
            "Third-party premiums depend on vehicle class and applicable tariff; "
            "this simple tool does not estimate them."
        )
    return {"value": value, "explanation": explanation}


def estimate_health_cover(people: int, metro: bool) -> dict[str, str]:
    per_person = 750_000 if metro else 500_000
    amount = people * per_person
    return {
        "value": f"₹{amount:,.0f}",
        "explanation": (
            f"Illustrative planning assumption: ₹{per_person:,.0f} per person "
            "multiplied by the number entered. This is not a coverage recommendation."
        ),
    }


def estimate_travel_cover(
    travellers: int, days: int, international: bool
) -> dict[str, str]:
    per_traveller = 5_000_000 if international else 1_000_000
    amount = travellers * per_traveller
    return {
        "value": f"₹{amount:,.0f}",
        "explanation": (
            f"Illustrative medical-cover planning amount of ₹{per_traveller:,.0f} "
            f"per traveller for a {days}-day trip. Actual plans, limits and "
            "eligibility vary by destination and insurer."
        ),
    }
