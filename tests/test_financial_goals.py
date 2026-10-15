from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


@pytest.fixture
def cleanup_goals():
    goal_ids = []
    yield goal_ids

    for goal_id in reversed(goal_ids):
        client.delete(f"/financial-goals/{goal_id}")


def create_goal(cleanup_goals, target_amount="1000.00"):
    response = client.post(
        "/financial-goals",
        json={
            "name": f"Meta de teste {uuid4().hex[:8]}",
            "goal_type": "outro",
            "target_amount": target_amount,
            "target_date": "2030-12-31",
        },
    )

    assert response.status_code == 201
    data = response.json()
    cleanup_goals.append(data["id"])
    return data


def test_create_financial_goal(cleanup_goals):
    goal = create_goal(cleanup_goals)

    assert goal["name"].startswith("Meta de teste")
    assert goal["goal_type"] == "outro"
    assert Decimal(goal["target_amount"]) == Decimal("1000.00")
    assert Decimal(goal["total_contributed"]) == Decimal("0.00")
    assert Decimal(goal["amount_remaining"]) == Decimal("1000.00")
    assert Decimal(goal["progress_percent"]) == Decimal("0.00")


def test_contributions_update_goal_progress(cleanup_goals):
    goal = create_goal(cleanup_goals, target_amount="1000.00")
    goal_id = goal["id"]

    first = client.post(
        f"/financial-goals/{goal_id}/contributions",
        json={
            "amount": "250.00",
            "contribution_date": "2026-10-01",
            "notes": "Primeiro aporte de teste",
        },
    )
    assert first.status_code == 201

    second = client.post(
        f"/financial-goals/{goal_id}/contributions",
        json={
            "amount": "300.00",
            "contribution_date": "2026-10-14",
            "notes": "Segundo aporte de teste",
        },
    )
    assert second.status_code == 201

    response = client.get(f"/financial-goals/{goal_id}")
    assert response.status_code == 200

    data = response.json()
    assert Decimal(data["total_contributed"]) == Decimal("550.00")
    assert Decimal(data["amount_remaining"]) == Decimal("450.00")
    assert Decimal(data["progress_percent"]) == Decimal("55.00")


def test_progress_is_capped_at_one_hundred_percent(cleanup_goals):
    goal = create_goal(cleanup_goals, target_amount="100.00")

    response = client.post(
        f"/financial-goals/{goal['id']}/contributions",
        json={
            "amount": "150.00",
            "contribution_date": "2026-10-14",
        },
    )
    assert response.status_code == 201

    result = client.get(f"/financial-goals/{goal['id']}").json()

    assert Decimal(result["total_contributed"]) == Decimal("150.00")
    assert Decimal(result["amount_remaining"]) == Decimal("0.00")
    assert Decimal(result["progress_percent"]) == Decimal("100.00")


def test_list_financial_goals(cleanup_goals):
    goal = create_goal(cleanup_goals)

    response = client.get("/financial-goals")

    assert response.status_code == 200
    assert any(item["id"] == goal["id"] for item in response.json())


def test_list_contributions_for_goal(cleanup_goals):
    goal = create_goal(cleanup_goals)

    created = client.post(
        f"/financial-goals/{goal['id']}/contributions",
        json={
            "amount": "75.50",
            "contribution_date": "2026-10-14",
            "notes": "Aporte de teste",
        },
    )
    assert created.status_code == 201

    response = client.get(
        f"/financial-goals/{goal['id']}/contributions"
    )

    assert response.status_code == 200
    contributions = response.json()
    assert len(contributions) == 1
    assert Decimal(contributions[0]["amount"]) == Decimal("75.50")
    assert contributions[0]["notes"] == "Aporte de teste"


def test_reject_invalid_goal_amount():
    response = client.post(
        "/financial-goals",
        json={
            "name": "Meta inválida",
            "goal_type": "outro",
            "target_amount": "0.00",
        },
    )

    assert response.status_code == 422


def test_reject_invalid_contribution_amount(cleanup_goals):
    goal = create_goal(cleanup_goals)

    response = client.post(
        f"/financial-goals/{goal['id']}/contributions",
        json={
            "amount": "-10.00",
            "contribution_date": "2026-10-14",
        },
    )

    assert response.status_code == 422


def test_contribution_to_missing_goal_returns_404():
    missing_id = str(uuid4())

    response = client.post(
        f"/financial-goals/{missing_id}/contributions",
        json={
            "amount": "50.00",
            "contribution_date": "2026-10-14",
        },
    )

    assert response.status_code == 404


def test_delete_goal(cleanup_goals):
    goal = create_goal(cleanup_goals)

    response = client.delete(f"/financial-goals/{goal['id']}")

    assert response.status_code == 204

    detail = client.get(f"/financial-goals/{goal['id']}")
    assert detail.status_code == 404


def test_update_financial_goal(cleanup_goals):
    goal = create_goal(cleanup_goals, target_amount="1000.00")

    response = client.put(
        f"/financial-goals/{goal['id']}",
        json={
            "name": "Meta atualizada",
            "goal_type": "viagem",
            "target_amount": "2000.00",
            "target_date": "2031-06-30",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Meta atualizada"
    assert data["goal_type"] == "viagem"
    assert Decimal(data["target_amount"]) == Decimal("2000.00")
    assert data["target_date"] == "2031-06-30"


def test_update_contribution_recalculates_goal_progress(cleanup_goals):
    goal = create_goal(cleanup_goals, target_amount="1000.00")

    created = client.post(
        f"/financial-goals/{goal['id']}/contributions",
        json={
            "amount": "250.00",
            "contribution_date": "2026-10-01",
            "notes": "Aporte original",
        },
    )
    assert created.status_code == 201
    contribution_id = created.json()["id"]

    response = client.put(
        f"/financial-goals/contributions/{contribution_id}",
        json={
            "amount": "400.00",
            "contribution_date": "2026-10-10",
            "notes": "Aporte corrigido",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert Decimal(data["amount"]) == Decimal("400.00")
    assert data["contribution_date"] == "2026-10-10"
    assert data["notes"] == "Aporte corrigido"

    updated_goal = client.get(f"/financial-goals/{goal['id']}").json()
    assert Decimal(updated_goal["total_contributed"]) == Decimal("400.00")
    assert Decimal(updated_goal["progress_percent"]) == Decimal("40.00")


def test_delete_contribution_recalculates_goal_progress(cleanup_goals):
    goal = create_goal(cleanup_goals, target_amount="1000.00")

    created = client.post(
        f"/financial-goals/{goal['id']}/contributions",
        json={
            "amount": "300.00",
            "contribution_date": "2026-10-14",
        },
    )
    assert created.status_code == 201
    contribution_id = created.json()["id"]

    response = client.delete(
        f"/financial-goals/contributions/{contribution_id}"
    )
    assert response.status_code == 204

    updated_goal = client.get(f"/financial-goals/{goal['id']}").json()
    assert Decimal(updated_goal["total_contributed"]) == Decimal("0.00")
    assert Decimal(updated_goal["amount_remaining"]) == Decimal("1000.00")
    assert Decimal(updated_goal["progress_percent"]) == Decimal("0.00")


def test_update_missing_contribution_returns_404():
    missing_id = str(uuid4())

    response = client.put(
        f"/financial-goals/contributions/{missing_id}",
        json={
            "amount": "100.00",
            "contribution_date": "2026-10-15",
            "notes": None,
        },
    )

    assert response.status_code == 404


def test_delete_missing_contribution_returns_404():
    missing_id = str(uuid4())

    response = client.delete(
        f"/financial-goals/contributions/{missing_id}"
    )

    assert response.status_code == 404

def test_contribution_reduces_monthly_available_balance(cleanup_goals):
    goal = create_goal(cleanup_goals, target_amount="1000.00")

    contribution = client.post(
        f"/financial-goals/{goal['id']}/contributions",
        json={
            "amount": "75.50",
            "contribution_date": "2099-04-14",
            "notes": "Teste de impacto no saldo",
        },
    )
    assert contribution.status_code == 201

    response = client.get(
        "/dashboard/monthly",
        params={"year": 2099, "month": 4},
    )

    assert response.status_code == 200
    data = response.json()
    assert Decimal(data["total_receitas"]) == Decimal("0.00")
    assert Decimal(data["total_despesas"]) == Decimal("0.00")
    assert Decimal(data["total_aportes"]) == Decimal("75.50")
    assert Decimal(data["saldo"]) == Decimal("-75.50")

    history_response = client.get(
        "/dashboard/history",
        params={"year": 2099, "month": 4},
    )
    assert history_response.status_code == 200

    april = next(
        item
        for item in history_response.json()
        if item["year"] == 2099 and item["month"] == 4
    )
    assert Decimal(april["total_aportes"]) == Decimal("75.50")
    assert Decimal(april["saldo"]) == Decimal("-75.50")
