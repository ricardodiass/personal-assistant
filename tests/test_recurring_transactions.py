from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, select

from app.core.database import SessionLocal
from app.main import app
from app.models import RecurringTransactionModel, TransactionModel
from app.api.routes.recurring_transactions import next_occurrence


client = TestClient(app)


@pytest.fixture
def recurring_ids():
    ids = []
    yield ids

    # Apaga somente os lançamentos e as recorrências criados pelo teste.
    with SessionLocal() as db:
        for recurrence_id in ids:
            db.execute(
                delete(TransactionModel).where(
                    TransactionModel.recurring_transaction_id
                    == recurrence_id
                )
            )
            db.execute(
                delete(RecurringTransactionModel).where(
                    RecurringTransactionModel.id == recurrence_id
                )
            )
        db.commit()


@pytest.fixture
def transaction_ids():
    ids = []
    yield ids

    with SessionLocal() as db:
        if ids:
            db.execute(
                delete(TransactionModel).where(
                    TransactionModel.id.in_(ids)
                )
            )
        db.commit()


def create_recurrence(recurring_ids, **overrides):
    data = {
        "type": "despesa",
        "description": f"Recorrência de teste {uuid4().hex[:8]}",
        "amount": "125.50",
        "category": "Testes recorrentes",
        "frequency": "mensal",
        "start_date": "2099-10-01",
        "end_date": None,
    }
    data.update(overrides)

    response = client.post("/recurring-transactions/", json=data)

    if response.status_code == 201:
        recurring_ids.append(response.json()["id"])

    return response


def test_create_recurring_transaction(recurring_ids):
    response = create_recurrence(
        recurring_ids,
        type="receita",
        frequency="mensal",
    )

    assert response.status_code == 201

    data = response.json()
    assert data["type"] == "receita"
    assert Decimal(data["amount"]) == Decimal("125.50")
    assert data["frequency"] == "mensal"
    assert data["start_date"] == "2099-10-01"
    assert data["next_run_date"] == "2099-10-01"
    assert data["active"] is True


def test_reject_end_date_before_start_date():
    response = client.post(
        "/recurring-transactions/",
        json={
            "type": "despesa",
            "description": "Datas inválidas",
            "amount": "100.00",
            "category": "Testes recorrentes",
            "frequency": "mensal",
            "start_date": "2099-10-10",
            "end_date": "2099-10-01",
        },
    )

    assert response.status_code == 422


def test_process_due_recurrences_without_duplicates(recurring_ids):
    created = create_recurrence(
        recurring_ids,
        frequency="diaria",
        start_date="2099-10-01",
        end_date="2099-10-05",
    )
    assert created.status_code == 201

    recurrence_id = created.json()["id"]

    params = {
        "as_of": "2099-10-03",
        "recurrence_id": recurrence_id,
    }

    first = client.post(
        "/recurring-transactions/process-due",
        params=params,
    )
    assert first.status_code == 200
    assert first.json()["recurrences_processed"] == 1
    assert first.json()["transactions_created"] == 3

    second = client.post(
        "/recurring-transactions/process-due",
        params=params,
    )
    assert second.status_code == 200
    assert second.json()["transactions_created"] == 0

    with SessionLocal() as db:
        transactions = db.scalars(
            select(TransactionModel).where(
                TransactionModel.recurring_transaction_id
                == recurrence_id
            )
        ).all()

    assert len(transactions) == 3
    assert {
        transaction.recurrence_date for transaction in transactions
    } == {
        date(2099, 10, 1),
        date(2099, 10, 2),
        date(2099, 10, 3),
    }


def test_monthly_recurrence_preserves_end_of_month():
    following = next_occurrence(
        date(2099, 2, 28),
        "mensal",
        date(2099, 1, 31),
    )

    assert following == date(2099, 3, 31)


def test_update_and_deactivate_recurrence(recurring_ids):
    created = create_recurrence(recurring_ids)
    assert created.status_code == 201

    recurrence_id = created.json()["id"]

    updated = client.patch(
        f"/recurring-transactions/{recurrence_id}",
        json={
            "description": "Assinatura atualizada",
            "active": False,
        },
    )

    assert updated.status_code == 200
    assert updated.json()["description"] == "Assinatura atualizada"
    assert updated.json()["active"] is False

    listed = client.get(
        "/recurring-transactions/",
        params={"active": False},
    )

    assert listed.status_code == 200
    assert any(
        item["id"] == recurrence_id for item in listed.json()
    )

def test_delete_recurring_transaction_preserves_history(
    recurring_ids,
    transaction_ids,
):
    created = create_recurrence(
        recurring_ids,
        start_date="2099-10-01",
        end_date="2099-10-01",
    )
    assert created.status_code == 201

    recurrence_id = created.json()["id"]

    processed = client.post(
        "/recurring-transactions/process-due",
        params={
            "as_of": "2099-10-01",
            "recurrence_id": recurrence_id,
        },
    )
    assert processed.status_code == 200
    assert processed.json()["transactions_created"] == 1

    with SessionLocal() as db:
        original = db.scalars(
            select(TransactionModel).where(
                TransactionModel.recurring_transaction_id == recurrence_id
            )
        ).one()

        original_id = original.id
        original_amount = original.amount
        original_date = original.transaction_date
        original_description = original.description
        transaction_ids.append(original_id)

    deleted = client.delete(f"/recurring-transactions/{recurrence_id}")
    assert deleted.status_code == 204

    missing = client.get(f"/recurring-transactions/{recurrence_id}")
    assert missing.status_code == 404

    with SessionLocal() as db:
        preserved = db.get(TransactionModel, original_id)

        assert preserved is not None
        assert preserved.amount == original_amount
        assert preserved.transaction_date == original_date
        assert preserved.description == original_description
        assert preserved.recurring_transaction_id is None
        assert preserved.recurrence_date is None
