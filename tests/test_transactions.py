from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete

from app.core.database import SessionLocal
from app.main import app
from app.models import TransactionModel


client = TestClient(app)


@pytest.fixture
def created_transaction_ids():
    ids = []

    yield ids

    # Remove somente as transações criadas pelo próprio teste.
    if ids:
        with SessionLocal() as db:
            db.execute(
                delete(TransactionModel).where(
                    TransactionModel.id.in_(ids)
                )
            )
            db.commit()


def create_transaction(data, created_ids):
    response = client.post("/transactions/", json=data)

    if response.status_code == 201:
        created_ids.append(response.json()["id"])

    return response


def test_create_transaction(created_transaction_ids):
    response = create_transaction(
        {
            "type": "despesa",
            "description": "Compra de teste",
            "amount": "125.50",
            "category": "Alimentação",
            "transaction_date": "2026-10-13",
        },
        created_transaction_ids,
    )

    assert response.status_code == 201

    data = response.json()
    assert data["type"] == "despesa"
    assert data["description"] == "Compra de teste"
    assert Decimal(data["amount"]) == Decimal("125.50")
    assert data["category"] == "Alimentação"
    assert data["transaction_date"] == "2026-10-13"
    assert "id" in data


def test_list_transactions(created_transaction_ids):
    first = create_transaction(
        {
            "type": "receita",
            "description": "Receita de teste",
            "amount": "200.00",
            "category": "Outros",
        },
        created_transaction_ids,
    )

    second = create_transaction(
        {
            "type": "despesa",
            "description": "Despesa de teste",
            "amount": "50.00",
            "category": "Transporte",
        },
        created_transaction_ids,
    )

    assert first.status_code == 201
    assert second.status_code == 201

    response = client.get("/transactions/")

    assert response.status_code == 200

    returned_ids = {item["id"] for item in response.json()}
    assert first.json()["id"] in returned_ids
    assert second.json()["id"] in returned_ids


def test_reject_zero_amount():
    response = client.post(
        "/transactions/",
        json={
            "type": "despesa",
            "description": "Valor inválido",
            "amount": "0.00",
            "category": "Outros",
        },
    )

    assert response.status_code == 422


def test_reject_invalid_transaction_type():
    response = client.post(
        "/transactions/",
        json={
            "type": "transferencia",
            "description": "Tipo inválido",
            "amount": "10.00",
            "category": "Outros",
        },
    )

    assert response.status_code == 422
