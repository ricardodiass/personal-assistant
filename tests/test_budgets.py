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


def test_notify_budget_rejects_invalid_token(monkeypatch):
    from app.core.settings import settings

    monkeypatch.setattr(
        settings, "whatsapp_alert_trigger_token", "token-de-teste"
    )

    response = client.post("/budgets/orcamento-inexistente/notify")

    assert response.status_code == 401


def test_notify_budget_requires_configured_authorization(monkeypatch):
    from app.core.settings import settings

    monkeypatch.setattr(settings, "whatsapp_alert_trigger_token", "")

    response = client.post("/budgets/orcamento-inexistente/notify")

    assert response.status_code == 503


def test_notify_budget_skips_normal_status(
    created_records,
    monkeypatch,
):
    from app.core.settings import settings

    budget_response = create_budget(
        {
            "category": "CategoriaNotificacaoNormal",
            "year": 2096,
            "month": 10,
            "monthly_limit": "600.00",
        },
        created_records,
    )

    assert budget_response.status_code == 201

    monkeypatch.setattr(
        settings, "whatsapp_alert_trigger_token", "token-de-teste"
    )
    monkeypatch.setattr(
        settings, "whatsapp_alert_recipient", "5511999999999"
    )
    monkeypatch.setattr(settings, "whatsapp_access_token", "token-simulado")
    monkeypatch.setattr(
        settings, "whatsapp_phone_number_id", "numero-simulado"
    )

    async def unexpected_send(to, body):
        raise AssertionError("Não deveria enviar alerta para orçamento normal")

    monkeypatch.setattr(
        "app.api.routes.budgets.send_text_message",
        unexpected_send,
    )

    response = client.post(
        f"/budgets/{budget_response.json()['id']}/notify",
        headers={"X-Alert-Token": "token-de-teste"},
    )

    assert response.status_code == 200
    assert response.json()["sent"] is False
    assert response.json()["status"] == "normal"


def test_notify_budget_simulates_alert_send(
    created_records,
    monkeypatch,
):
    from app.core.settings import settings

    budget_response = create_budget(
        {
            "category": "CategoriaNotificacaoAlerta",
            "year": 2096,
            "month": 10,
            "monthly_limit": "600.00",
        },
        created_records,
    )

    assert budget_response.status_code == 201

    transaction_response = create_transaction(
        {
            "type": "despesa",
            "description": "Despesa para alerta simulado",
            "amount": "480.00",
            "category": "CategoriaNotificacaoAlerta",
            "transaction_date": "2096-10-10",
        },
        created_records,
    )

    assert transaction_response.status_code == 201

    monkeypatch.setattr(
        settings, "whatsapp_alert_trigger_token", "token-de-teste"
    )
    monkeypatch.setattr(
        settings, "whatsapp_alert_recipient", "5511999999999"
    )
    monkeypatch.setattr(settings, "whatsapp_access_token", "token-simulado")
    monkeypatch.setattr(
        settings, "whatsapp_phone_number_id", "numero-simulado"
    )

    calls = []

    async def fake_send(to, body):
        calls.append({"to": to, "body": body})
        return {"messages": [{"id": "wamid.simulado"}]}

    monkeypatch.setattr(
        "app.api.routes.budgets.send_text_message",
        fake_send,
    )

    response = client.post(
        f"/budgets/{budget_response.json()['id']}/notify",
        headers={"X-Alert-Token": "token-de-teste"},
    )

    assert response.status_code == 200
    assert response.json()["sent"] is True
    assert response.json()["status"] == "alerta"
    assert Decimal(str(response.json()["percentual_utilizado"])) == Decimal("80.00")

    assert len(calls) == 1
    assert calls[0]["to"] == "5511999999999"
    assert "CategoriaNotificacaoAlerta" in calls[0]["body"]
    assert "80.00%" in calls[0]["body"]


def test_update_budget_monthly_limit(created_records):
    budget_response = create_budget(
        {
            "category": "CategoriaAtualizarLimite",
            "year": 2097,
            "month": 8,
            "monthly_limit": "500.00",
        },
        created_records,
    )

    assert budget_response.status_code == 201
    budget_id = budget_response.json()["id"]

    response = client.patch(
        f"/budgets/{budget_id}",
        json={"monthly_limit": "800.00"},
    )

    assert response.status_code == 200
    assert Decimal(response.json()["monthly_limit"]) == Decimal("800.00")

    # Confirma que o novo limite foi persistido no banco.
    with SessionLocal() as db:
        updated_budget = db.get(BudgetModel, budget_id)

        assert updated_budget is not None
        assert updated_budget.monthly_limit == Decimal("800.00")


def test_update_budget_rejects_zero_limit(created_records):
    budget_response = create_budget(
        {
            "category": "CategoriaLimiteZero",
            "year": 2097,
            "month": 9,
            "monthly_limit": "300.00",
        },
        created_records,
    )

    assert budget_response.status_code == 201

    budget_id = budget_response.json()["id"]

    response = client.patch(
        f"/budgets/{budget_id}",
        json={"monthly_limit": "0.00"},
    )

    assert response.status_code == 422


def test_delete_budget(created_records):
    budget_response = create_budget(
        {
            "category": "CategoriaExcluirTeste",
            "year": 2097,
            "month": 10,
            "monthly_limit": "450.00",
        },
        created_records,
    )

    assert budget_response.status_code == 201

    budget_id = budget_response.json()["id"]

    response = client.delete(f"/budgets/{budget_id}")

    assert response.status_code == 200
    assert response.json() == {
        "deleted": True,
        "id": budget_id,
    }

    with SessionLocal() as db:
        assert db.get(BudgetModel, budget_id) is None


def test_delete_budget_not_found():
    response = client.delete("/budgets/orcamento-inexistente")

    assert response.status_code == 404
    assert response.json()["detail"] == "Orçamento não encontrado."
