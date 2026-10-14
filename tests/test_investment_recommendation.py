from decimal import Decimal

import pytest

from app.services.investment_recommendation import (
    calculate_investment_recommendation,
)


def make_history():
    return [
        {
            "total_receitas": Decimal("2000.00"),
            "total_despesas": Decimal("1000.00"),
            "saldo": Decimal("1000.00"),
        }
        for _ in range(3)
    ]


def calculate(**overrides):
    data = {
        "current_income": Decimal("2000.00"),
        "current_expenses": Decimal("1000.00"),
        "current_balance": Decimal("1000.00"),
        "history": make_history(),
        "emergency_reserve_balance": Decimal("10000.00"),
        "high_interest_debt_balance": Decimal("0.00"),
        "upcoming_commitments": Decimal("0.00"),
        "reserve_months": 6,
        "investment_rate_percent": Decimal("20.00"),
    }
    data.update(overrides)
    return calculate_investment_recommendation(**data)


def test_prioritizes_high_interest_debt():
    result = calculate(
        high_interest_debt_balance=Decimal("1500.00"),
    )

    assert result["status"] == "prioritize_debt"
    assert result["investimento_sugerido"] == Decimal("0.00")


def test_requires_at_least_three_active_months():
    result = calculate(history=make_history()[:2])

    assert result["status"] == "insufficient_history"
    assert result["investimento_sugerido"] == Decimal("0.00")


def test_suggests_emergency_reserve_contribution_first():
    result = calculate(
        current_balance=Decimal("700.00"),
        emergency_reserve_balance=Decimal("1000.00"),
        upcoming_commitments=Decimal("200.00"),
    )

    assert result["status"] == "build_reserve"
    assert result["meta_reserva"] == Decimal("6000.00")
    assert result["falta_para_meta_reserva"] == Decimal("5000.00")
    assert result["aporte_sugerido_para_reserva"] == Decimal("500.00")
    assert result["investimento_sugerido"] == Decimal("0.00")


def test_caps_reserve_contribution_at_available_margin():
    result = calculate(
        current_balance=Decimal("100.00"),
        emergency_reserve_balance=Decimal("0.00"),
        upcoming_commitments=Decimal("75.00"),
    )

    assert result["status"] == "build_reserve"
    assert result["aporte_sugerido_para_reserva"] == Decimal("25.00")
    assert result["investimento_sugerido"] == Decimal("0.00")


def test_suggests_investment_from_sustainable_surplus():
    result = calculate(
        current_income=Decimal("3000.00"),
        current_expenses=Decimal("1000.00"),
        current_balance=Decimal("2000.00"),
        upcoming_commitments=Decimal("300.00"),
        emergency_reserve_balance=Decimal("8000.00"),
        investment_rate_percent=Decimal("20.00"),
    )

    assert result["status"] == "potential_investment"
    assert result["margem_apos_compromissos"] == Decimal("1700.00")
    assert result["media_mensal_saldo"] == Decimal("1000.00")
    assert result["investimento_sugerido"] == Decimal("200.00")


def test_does_not_suggest_investment_without_current_surplus():
    result = calculate(
        current_income=Decimal("1000.00"),
        current_expenses=Decimal("1000.00"),
        current_balance=Decimal("0.00"),
        emergency_reserve_balance=Decimal("10000.00"),
    )

    assert result["status"] == "no_monthly_surplus"
    assert result["investimento_sugerido"] == Decimal("0.00")


def test_commitments_can_reduce_investment_suggestion_to_zero():
    result = calculate(
        current_balance=Decimal("200.00"),
        upcoming_commitments=Decimal("250.00"),
    )

    assert result["margem_apos_compromissos"] == Decimal("0.00")
    assert result["investimento_sugerido"] == Decimal("0.00")


def test_returns_explanation_and_disclaimer():
    result = calculate()

    assert result["recomendacao"]
    assert result["observacao"]
    assert "saldo bancário disponível" in result["observacao"]


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("high_interest_debt_balance", Decimal("1.00")),
        ("investment_rate_percent", Decimal("0.00")),
        ("upcoming_commitments", Decimal("1500.00")),
    ],
)
def test_recommendation_does_not_exceed_configured_constraints(
    field,
    value,
):
    result = calculate(**{field: value})

    assert result["investimento_sugerido"] >= Decimal("0.00")

    if field == "high_interest_debt_balance":
        assert result["investimento_sugerido"] == Decimal("0.00")

    if field == "investment_rate_percent":
        assert result["investimento_sugerido"] == Decimal("0.00")

    if field == "upcoming_commitments":
        assert result["margem_apos_compromissos"] == Decimal("0.00")
        assert result["investimento_sugerido"] == Decimal("0.00")
