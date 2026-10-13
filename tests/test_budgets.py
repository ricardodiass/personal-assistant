from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete

from app.core.database import SessionLocal
from app.main import app
from app.models import BudgetModel, TransactionModel


client = TestClient(app)


@pytest.fixture
def created_records():
    budget_ids = []
    transaction_ids = []

    yield budget_ids, transaction_ids

    # Remove somente os registros criados pelo próprio teste.
    with SessionLocal() as db:
        if transaction_ids:
            db.execute(
                delete(TransactionModel).where(
                    TransactionModel.id.in_(transaction_ids)
                )
            )

        if budget_ids:
            db.execute(
                delete(BudgetModel).where(
                    BudgetModel.id.in_(budget_ids)
                )
            )

        db.commit()


def create_budget(data, created_records):
    response = client.post("/budgets/", json=data)

    if response.status_code == 201:
        created_records[0].append(response.json()["id"])

    return response


def create_transaction(data, created_records):
    response = client.post("/transactions/", json=data)

    if response.status_code == 201:
        created_records[1].append(response.json()["id"])

    return response


def test_create_budget(created_records):
    response = create_budget(
        {
            "category": "CategoriaOrcamentoTeste",
            "year": 2096,
            "month": 10,
            "monthly_limit": "600.00",
        },
        created_records,
    )

    assert response.status_code == 201

    data = response.json()
    assert data["category"] == "CategoriaOrcamentoTeste"
    assert data["year"] == 2096
    assert data["month"] == 10
    assert Decimal(data["monthly_limit"]) == Decimal("600.00")
    assert "id" in data


def test_list_budgets_calculates_spending(created_records):
    budget = create_budget(
        {
            "category": "CategoriaOrcamentoCalculo",
            "year": 2096,
            "month": 10,
            "monthly_limit": "500.00",
        },
        created_records,
    )

    assert budget.status_code == 201

    create_transaction(
        {
            "type": "despesa",
            "description": "Despesa teste 1",
            "amount": "100.00",
            "category": "CategoriaOrcamentoCalculo",
            "transaction_date": "2096-10-10",
        },
        created_records,
    )

    create_transaction(
        {
            "type": "despesa",
            "description": "Despesa teste 2",
            "amount": "30.00",
            "category": "CategoriaOrcamentoCalculo",
            "transaction_date": "2096-10-15",
        },
        created_records,
    )

    create_transaction(
        {
            "type": "receita",
            "description": "Receita que não deve contar",
            "amount": "900.00",
            "category": "CategoriaOrcamentoCalculo",
            "transaction_date": "2096-10-12",
        },
        created_records,
    )

    response = client.get(
        "/budgets/",
        params={"year": 2096, "month": 10},
    )

    assert response.status_code == 200

    item = next(
        entry
        for entry in response.json()
        if entry["id"] == budget.json()["id"]
    )

    assert Decimal(item["monthly_limit"]) == Decimal("500.00")
    assert Decimal(item["total_despesas"]) == Decimal("130.00")
    assert Decimal(item["valor_restante"]) == Decimal("370.00")


def test_reject_duplicate_budget(created_records):
    data = {
        "category": "CategoriaOrcamentoDuplicado",
        "year": 2096,
        "month": 11,
        "monthly_limit": "300.00",
    }

    first = create_budget(data, created_records)
    second = client.post("/budgets/", json=data)

    assert first.status_code == 201
    assert second.status_code == 409


def test_reject_zero_budget_limit():
    response = client.post(
        "/budgets/",
        json={
            "category": "CategoriaLimiteInvalido",
            "year": 2096,
            "month": 10,
            "monthly_limit": "0.00",
        },
    )

    assert response.status_code == 422


def test_list_budgets_rejects_invalid_month():
    response = client.get(
        "/budgets/",
        params={"year": 2096, "month": 13},
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    ("gastos", "percentual_esperado", "status_esperado", "restante_esperado"),
    [
        ("300.00", "50.00", "normal", "300.00"),
        ("480.00", "80.00", "alerta", "120.00"),
        ("600.00", "100.00", "limite_atingido", "0.00"),
        ("750.00", "125.00", "limite_ultrapassado", "-150.00"),
    ],
)
def test_calculate_budget_status(
    gastos,
    percentual_esperado,
    status_esperado,
    restante_esperado,
):
    from app.api.routes.budgets import calculate_budget_status

    resultado = calculate_budget_status(
        Decimal("600.00"),
        Decimal(gastos),
    )

    assert resultado["percentual_utilizado"] == Decimal(percentual_esperado)
    assert resultado["status"] == status_esperado
    assert resultado["valor_restante"] == Decimal(restante_esperado)
