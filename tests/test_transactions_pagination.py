from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete

from app.core.database import SessionLocal
from app.main import app
from app.models import TransactionModel


client = TestClient(app)


@pytest.fixture
def created_transactions():
    transaction_ids = []

    yield transaction_ids

    with SessionLocal() as db:
        if transaction_ids:
            db.execute(
                delete(TransactionModel).where(
                    TransactionModel.id.in_(transaction_ids)
                )
            )
            db.commit()


def create_transaction(data, created_transactions):
    response = client.post("/transactions/", json=data)

    if response.status_code == 201:
        created_transactions.append(response.json()["id"])

    return response


def test_paginated_transactions_returns_correct_pages(created_transactions):
    records = [
        {
            "type": "despesa",
            "description": "PaginaTesteAntiga",
            "amount": "10.00",
            "category": "PaginaTeste",
            "transaction_date": "2099-05-01",
        },
        {
            "type": "receita",
            "description": "PaginaTesteIntermediaria",
            "amount": "20.00",
            "category": "PaginaTeste",
            "transaction_date": "2099-05-10",
        },
        {
            "type": "despesa",
            "description": "PaginaTesteRecente",
            "amount": "30.00",
            "category": "PaginaTeste",
            "transaction_date": "2099-05-20",
        },
    ]

    for record in records:
        response = create_transaction(record, created_transactions)
        assert response.status_code == 201

    params = {
        "data_inicio": "2099-05-01",
        "data_fim": "2099-05-31",
        "categoria": "PaginaTeste",
        "page_size": 2,
    }

    first_response = client.get(
        "/transactions/paginated",
        params={**params, "page": 1},
    )

    assert first_response.status_code == 200
    first_page = first_response.json()

    assert first_page["total"] == 3
    assert first_page["page"] == 1
    assert first_page["page_size"] == 2
    assert first_page["total_pages"] == 2
    assert len(first_page["items"]) == 2
    assert first_page["items"][0]["description"] == "PaginaTesteRecente"
    assert first_page["items"][1]["description"] == "PaginaTesteIntermediaria"

    second_response = client.get(
        "/transactions/paginated",
        params={**params, "page": 2},
    )

    assert second_response.status_code == 200
    second_page = second_response.json()

    assert second_page["total"] == 3
    assert second_page["page"] == 2
    assert second_page["total_pages"] == 2
    assert len(second_page["items"]) == 1
    assert second_page["items"][0]["description"] == "PaginaTesteAntiga"

    first_ids = {item["id"] for item in first_page["items"]}
    second_ids = {item["id"] for item in second_page["items"]}

    assert first_ids.isdisjoint(second_ids)


def test_paginated_transactions_filters_by_type_and_category(
    created_transactions,
):
    records = [
        {
            "type": "despesa",
            "description": "FiltroPaginaDespesa",
            "amount": "45.00",
            "category": "FiltroPaginaCategoria",
            "transaction_date": "2099-06-10",
        },
        {
            "type": "receita",
            "description": "FiltroPaginaReceita",
            "amount": "900.00",
            "category": "FiltroPaginaCategoria",
            "transaction_date": "2099-06-12",
        },
        {
            "type": "despesa",
            "description": "FiltroPaginaOutraCategoria",
            "amount": "25.00",
            "category": "OutraCategoriaPagina",
            "transaction_date": "2099-06-15",
        },
    ]

    for record in records:
        response = create_transaction(record, created_transactions)
        assert response.status_code == 201

    response = client.get(
        "/transactions/paginated",
        params={
            "tipo": "despesa",
            "categoria": "FiltroPaginaCategoria",
            "data_inicio": "2099-06-01",
            "data_fim": "2099-06-30",
        },
    )

    assert response.status_code == 200
    data = response.json()

    assert data["total"] == 1
    assert len(data["items"]) == 1
    assert data["items"][0]["description"] == "FiltroPaginaDespesa"
    assert data["items"][0]["type"] == "despesa"
    assert Decimal(data["items"][0]["amount"]) == Decimal("45.00")


@pytest.mark.parametrize(
    ("params", "expected_status"),
    [
        ({"page": 0}, 422),
        ({"page": -1}, 422),
        ({"page_size": 0}, 422),
        ({"page_size": 101}, 422),
    ],
)
def test_paginated_transactions_rejects_invalid_pagination(
    params,
    expected_status,
):
    response = client.get("/transactions/paginated", params=params)

    assert response.status_code == expected_status


def test_paginated_transactions_rejects_invalid_date_range():
    response = client.get(
        "/transactions/paginated",
        params={
            "data_inicio": "2099-06-30",
            "data_fim": "2099-06-01",
        },
    )

    assert response.status_code == 422
