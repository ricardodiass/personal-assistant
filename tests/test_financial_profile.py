from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from app.core.database import SessionLocal
from app.main import app
from app.models import FinancialProfileModel

client = TestClient(app)

PROFILE_FIELDS = (
    "emergency_reserve_balance",
    "high_interest_debt_balance",
    "upcoming_commitments",
    "reserve_months",
    "investment_rate_percent",
)


@pytest.fixture
def preserve_financial_profile():
    with SessionLocal() as db:
        profile = db.get(FinancialProfileModel, "default")
        original = (
            {field: getattr(profile, field) for field in PROFILE_FIELDS}
            if profile is not None
            else None
        )

        if profile is not None:
            profile.emergency_reserve_balance = Decimal("0.00")
            profile.high_interest_debt_balance = Decimal("0.00")
            profile.upcoming_commitments = Decimal("0.00")
            profile.reserve_months = 6
            profile.investment_rate_percent = Decimal("20.00")
            db.commit()

    yield

    with SessionLocal() as db:
        profile = db.get(FinancialProfileModel, "default")

        if original is None:
            if profile is not None:
                db.delete(profile)
                db.commit()
        elif profile is not None:
            for field, value in original.items():
                setattr(profile, field, value)
            db.commit()


def test_read_financial_profile_returns_defaults(
    preserve_financial_profile,
):
    response = client.get("/financial-profile")

    assert response.status_code == 200

    data = response.json()
    assert data["id"] == "default"
    assert Decimal(data["emergency_reserve_balance"]) == Decimal("0.00")
    assert Decimal(data["high_interest_debt_balance"]) == Decimal("0.00")
    assert Decimal(data["upcoming_commitments"]) == Decimal("0.00")
    assert data["reserve_months"] == 6
    assert Decimal(data["investment_rate_percent"]) == Decimal("20.00")


def test_update_financial_profile(
    preserve_financial_profile,
):
    response = client.put(
        "/financial-profile",
        json={
            "emergency_reserve_balance": "12000.00",
            "high_interest_debt_balance": "1500.00",
            "upcoming_commitments": "800.00",
            "reserve_months": 6,
            "investment_rate_percent": "20.00",
        },
    )

    assert response.status_code == 200

    data = response.json()
    assert Decimal(data["emergency_reserve_balance"]) == Decimal("12000.00")
    assert Decimal(data["high_interest_debt_balance"]) == Decimal("1500.00")
    assert Decimal(data["upcoming_commitments"]) == Decimal("800.00")

    saved = client.get("/financial-profile")
    assert saved.status_code == 200
    assert Decimal(saved.json()["emergency_reserve_balance"]) == Decimal("12000.00")


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("emergency_reserve_balance", "-1.00"),
        ("high_interest_debt_balance", "-1.00"),
        ("upcoming_commitments", "-1.00"),
        ("reserve_months", 2),
        ("reserve_months", 13),
        ("investment_rate_percent", "-1.00"),
        ("investment_rate_percent", "100.01"),
    ],
)
def test_update_financial_profile_rejects_invalid_values(
    preserve_financial_profile,
    field,
    value,
):
    data = {
        "emergency_reserve_balance": "0.00",
        "high_interest_debt_balance": "0.00",
        "upcoming_commitments": "0.00",
        "reserve_months": 6,
        "investment_rate_percent": "20.00",
    }
    data[field] = value

    response = client.put("/financial-profile", json=data)

    assert response.status_code == 422


def test_investment_recommendation_endpoint_requires_more_history_when_empty(
    preserve_financial_profile,
):
    response = client.get(
        "/financial-profile/recommendation",
        params={"year": 2099, "month": 10},
    )

    assert response.status_code == 200

    data = response.json()
    assert data["year"] == 2099
    assert data["month"] == 10
    assert data["status"] == "insufficient_history"
    assert data["investimento_sugerido"] == "0.00"
    assert data["recomendacao"]
    assert data["observacao"]


def test_investment_recommendation_endpoint_rejects_invalid_month():
    response = client.get(
        "/financial-profile/recommendation",
        params={"year": 2099, "month": 13},
    )

    assert response.status_code == 422
