from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete

from app.core.database import SessionLocal
from app.main import app
from app.models import (
    BudgetModel,
    RecurringTransactionModel,
    TransactionModel,
)

client = TestClient(app)


@pytest.fixture
def created_transaction_ids():
    ids = []

    yield ids

    # Remove somente as transações criadas pelo próprio teste.
    if ids:
        with SessionLocal() as db:
            db.execute(delete(TransactionModel).where(TransactionModel.id.in_(ids)))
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


def test_monthly_summary(created_transaction_ids):
    year = 2099
    month = 10

    # Obtém os totais existentes antes do teste.
    baseline = client.get(
        "/transactions/summary",
        params={"year": year, "month": month},
    )
    assert baseline.status_code == 200
    initial = baseline.json()

    # Cria uma receita e uma despesa no mês testado.
    income = create_transaction(
        {
            "type": "receita",
            "description": "Receita para teste do resumo",
            "amount": "1000.00",
            "category": "Outros",
            "transaction_date": "2099-10-10",
        },
        created_transaction_ids,
    )

    expense = create_transaction(
        {
            "type": "despesa",
            "description": "Despesa para teste do resumo",
            "amount": "250.00",
            "category": "Outros",
            "transaction_date": "2099-10-15",
        },
        created_transaction_ids,
    )

    assert income.status_code == 201
    assert expense.status_code == 201

    response = client.get(
        "/transactions/summary",
        params={"year": year, "month": month},
    )

    assert response.status_code == 200

    data = response.json()
    assert Decimal(data["total_receitas"]) == (
        Decimal(initial["total_receitas"]) + Decimal("1000.00")
    )
    assert Decimal(data["total_despesas"]) == (
        Decimal(initial["total_despesas"]) + Decimal("250.00")
    )
    assert Decimal(data["saldo"]) == (Decimal(initial["saldo"]) + Decimal("750.00"))


def test_monthly_summary_rejects_invalid_month():
    response = client.get(
        "/transactions/summary",
        params={"year": 2026, "month": 13},
    )

    assert response.status_code == 422


def test_filter_transactions_by_type_category_and_date(
    created_transaction_ids,
):
    matching = create_transaction(
        {
            "type": "despesa",
            "description": "Compra filtrada de teste",
            "amount": "45.90",
            "category": "CategoriaFiltroTeste",
            "transaction_date": "2098-10-15",
        },
        created_transaction_ids,
    )

    create_transaction(
        {
            "type": "receita",
            "description": "Receita fora do filtro",
            "amount": "500.00",
            "category": "CategoriaFiltroTeste",
            "transaction_date": "2098-10-15",
        },
        created_transaction_ids,
    )

    create_transaction(
        {
            "type": "despesa",
            "description": "Despesa fora do período",
            "amount": "30.00",
            "category": "OutraCategoria",
            "transaction_date": "2098-11-15",
        },
        created_transaction_ids,
    )

    response = client.get(
        "/transactions/",
        params={
            "tipo": "despesa",
            "categoria": "CategoriaFiltroTeste",
            "data_inicio": "2098-10-01",
            "data_fim": "2098-10-31",
        },
    )

    assert response.status_code == 200

    data = response.json()
    returned_ids = {transaction["id"] for transaction in data}

    assert matching.status_code == 201
    assert matching.json()["id"] in returned_ids
    assert len(data) == 1
    assert data[0]["type"] == "despesa"
    assert data[0]["category"] == "CategoriaFiltroTeste"


def test_filter_transactions_rejects_invalid_date_range():
    response = client.get(
        "/transactions/",
        params={
            "data_inicio": "2026-10-31",
            "data_fim": "2026-10-01",
        },
    )

    assert response.status_code == 422


def test_get_transaction(created_transaction_ids):
    created = create_transaction(
        {
            "type": "despesa",
            "description": "Consulta individual",
            "amount": "75.00",
            "category": "Transporte",
            "transaction_date": "2098-10-10",
        },
        created_transaction_ids,
    )

    assert created.status_code == 201

    transaction_id = created.json()["id"]
    response = client.get(f"/transactions/{transaction_id}")

    assert response.status_code == 200
    assert response.json()["id"] == transaction_id
    assert response.json()["description"] == "Consulta individual"


def test_update_transaction(created_transaction_ids):
    created = create_transaction(
        {
            "type": "despesa",
            "description": "Descrição original",
            "amount": "50.00",
            "category": "Outros",
            "transaction_date": "2098-10-10",
        },
        created_transaction_ids,
    )

    assert created.status_code == 201
    transaction_id = created.json()["id"]

    response = client.patch(
        f"/transactions/{transaction_id}",
        json={
            "description": "Descrição corrigida",
            "amount": "65.50",
        },
    )

    assert response.status_code == 200
    assert response.json()["description"] == "Descrição corrigida"
    assert Decimal(response.json()["amount"]) == Decimal("65.50")
    assert response.json()["category"] == "Outros"


def test_delete_transaction(created_transaction_ids):
    created = create_transaction(
        {
            "type": "despesa",
            "description": "Transação para excluir",
            "amount": "20.00",
            "category": "Outros",
            "transaction_date": "2098-10-10",
        },
        created_transaction_ids,
    )

    assert created.status_code == 201
    transaction_id = created.json()["id"]

    response = client.delete(f"/transactions/{transaction_id}")

    assert response.status_code == 204

    # Confirma que a transação foi removida.
    lookup = client.get(f"/transactions/{transaction_id}")
    assert lookup.status_code == 404


def test_transaction_not_found():
    transaction_id = "id-inexistente"

    get_response = client.get(f"/transactions/{transaction_id}")
    patch_response = client.patch(
        f"/transactions/{transaction_id}",
        json={"description": "Nova descrição"},
    )
    delete_response = client.delete(f"/transactions/{transaction_id}")

    assert get_response.status_code == 404
    assert patch_response.status_code == 404
    assert delete_response.status_code == 404


def test_update_transaction_rejects_empty_body(
    created_transaction_ids,
):
    created = create_transaction(
        {
            "type": "despesa",
            "description": "Teste de atualização vazia",
            "amount": "30.00",
            "category": "Outros",
            "transaction_date": "2098-10-10",
        },
        created_transaction_ids,
    )

    assert created.status_code == 201

    response = client.patch(
        f"/transactions/{created.json()['id']}",
        json={},
    )

    assert response.status_code == 422


def test_category_spending_summary(created_transaction_ids):
    year = 2097
    month = 10

    params = {"year": year, "month": month}

    # Guardamos o resultado anterior para não depender de o mês estar vazio.
    baseline_response = client.get(
        "/transactions/summary/categories",
        params=params,
    )
    assert baseline_response.status_code == 200

    baseline = {
        item["category"]: {
            "total": Decimal(item["total_despesas"]),
            "quantidade": item["quantidade"],
        }
        for item in baseline_response.json()
    }

    # Duas despesas na mesma categoria.
    first = create_transaction(
        {
            "type": "despesa",
            "description": "Alimentação teste 1",
            "amount": "120.00",
            "category": "CategoriaTesteA",
            "transaction_date": "2097-10-10",
        },
        created_transaction_ids,
    )

    second = create_transaction(
        {
            "type": "despesa",
            "description": "Alimentação teste 2",
            "amount": "80.00",
            "category": "CategoriaTesteA",
            "transaction_date": "2097-10-15",
        },
        created_transaction_ids,
    )

    # Uma despesa em outra categoria.
    third = create_transaction(
        {
            "type": "despesa",
            "description": "Transporte teste",
            "amount": "50.00",
            "category": "CategoriaTesteB",
            "transaction_date": "2097-10-20",
        },
        created_transaction_ids,
    )

    # Uma receita não deve entrar no resumo de despesas.
    fourth = create_transaction(
        {
            "type": "receita",
            "description": "Receita teste",
            "amount": "900.00",
            "category": "CategoriaTesteA",
            "transaction_date": "2097-10-12",
        },
        created_transaction_ids,
    )

    assert all(
        response.status_code == 201 for response in (first, second, third, fourth)
    )

    response = client.get(
        "/transactions/summary/categories",
        params=params,
    )

    assert response.status_code == 200
    data = response.json()

    results = {item["category"]: item for item in data}

    # Categoria A: duas despesas, totalizando R$ 200,00 adicionais.
    previous_a = baseline.get(
        "CategoriaTesteA",
        {"total": Decimal("0.00"), "quantidade": 0},
    )
    category_a = results["CategoriaTesteA"]

    assert Decimal(category_a["total_despesas"]) == (
        previous_a["total"] + Decimal("200.00")
    )
    assert category_a["quantidade"] == previous_a["quantidade"] + 2

    # Categoria B: uma despesa de R$ 50,00.
    previous_b = baseline.get(
        "CategoriaTesteB",
        {"total": Decimal("0.00"), "quantidade": 0},
    )
    category_b = results["CategoriaTesteB"]

    assert Decimal(category_b["total_despesas"]) == (
        previous_b["total"] + Decimal("50.00")
    )
    assert category_b["quantidade"] == previous_b["quantidade"] + 1

    # Os resultados devem estar ordenados do maior para o menor gasto.
    totals = [Decimal(item["total_despesas"]) for item in data]
    assert totals == sorted(totals, reverse=True)

def test_rename_category_updates_all_related_records(created_transaction_ids):
    suffix = uuid4().hex[:8]
    old_name = f"Origem{suffix}"
    new_name = f"Destino{suffix}"

    created = create_transaction(
        {
            "type": "despesa",
            "description": "Movimentação para renomear categoria",
            "amount": "80.00",
            "category": old_name,
            "transaction_date": "2098-10-10",
        },
        created_transaction_ids,
    )
    assert created.status_code == 201
    transaction_id = created.json()["id"]

    budget_id = None
    recurrence_id = None

    try:
        with SessionLocal() as db:
            transaction = db.query(TransactionModel).filter(
                TransactionModel.id == transaction_id
            ).one()

            budget = BudgetModel(
                user_id=transaction.user_id,
                category=old_name,
                year=2098,
                month=10,
                monthly_limit=Decimal("500.00"),
            )
            recurrence = RecurringTransactionModel(
                user_id=transaction.user_id,
                type="despesa",
                description="Recorrência para renomear categoria",
                amount=Decimal("25.00"),
                category=old_name,
                frequency="monthly",
                start_date=date(2098, 10, 1),
                next_run_date=date(2098, 10, 1),
                active=True,
            )
            db.add_all([budget, recurrence])
            db.commit()
            budget_id = budget.id
            recurrence_id = recurrence.id

        response = client.patch(
            "/transactions/categories/rename",
            json={
                "current_category": old_name,
                "new_category": new_name,
            },
        )

        assert response.status_code == 200
        result = response.json()
        assert result["transactions_updated"] == 1
        assert result["budgets_updated"] == 1
        assert result["recurring_transactions_updated"] == 1

        with SessionLocal() as db:
            assert db.query(TransactionModel).filter(
                TransactionModel.id == transaction_id,
                TransactionModel.category == new_name,
            ).count() == 1

            assert db.query(BudgetModel).filter(
                BudgetModel.id == budget_id,
                BudgetModel.category == new_name,
            ).count() == 1

            assert db.query(RecurringTransactionModel).filter(
                RecurringTransactionModel.id == recurrence_id,
                RecurringTransactionModel.category == new_name,
            ).count() == 1

    finally:
        with SessionLocal() as db:
            if budget_id:
                db.query(BudgetModel).filter(
                    BudgetModel.id == budget_id
                ).delete(synchronize_session=False)

            if recurrence_id:
                db.query(RecurringTransactionModel).filter(
                    RecurringTransactionModel.id == recurrence_id
                ).delete(synchronize_session=False)

            db.commit()


def test_rename_category_rejects_budget_period_conflict(created_transaction_ids):
    suffix = uuid4().hex[:8]
    old_name = f"Origem{suffix}"
    new_name = f"Destino{suffix}"

    created = create_transaction(
        {
            "type": "despesa",
            "description": "Movimentação com conflito de orçamento",
            "amount": "40.00",
            "category": old_name,
            "transaction_date": "2097-11-10",
        },
        created_transaction_ids,
    )
    assert created.status_code == 201
    transaction_id = created.json()["id"]

    budget_ids = []

    try:
        with SessionLocal() as db:
            transaction = db.query(TransactionModel).filter(
                TransactionModel.id == transaction_id
            ).one()

            budgets = [
                BudgetModel(
                    user_id=transaction.user_id,
                    category=name,
                    year=2097,
                    month=11,
                    monthly_limit=Decimal("300.00"),
                )
                for name in (old_name, new_name)
            ]
            db.add_all(budgets)
            db.commit()
            budget_ids = [budget.id for budget in budgets]

        response = client.patch(
            "/transactions/categories/rename",
            json={
                "current_category": old_name,
                "new_category": new_name,
            },
        )

        assert response.status_code == 409

        with SessionLocal() as db:
            transaction = db.query(TransactionModel).filter(
                TransactionModel.id == transaction_id
            ).one()
            assert transaction.category == old_name

            old_budget = db.query(BudgetModel).filter(
                BudgetModel.id == budget_ids[0]
            ).one()
            assert old_budget.category == old_name

    finally:
        with SessionLocal() as db:
            if budget_ids:
                db.query(BudgetModel).filter(
                    BudgetModel.id.in_(budget_ids)
                ).delete(synchronize_session=False)
            db.commit()
