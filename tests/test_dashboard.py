from decimal import Decimal
from itertools import pairwise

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

    with SessionLocal() as db:
        if transaction_ids:
            db.execute(
                delete(TransactionModel).where(TransactionModel.id.in_(transaction_ids))
            )

        if budget_ids:
            db.execute(delete(BudgetModel).where(BudgetModel.id.in_(budget_ids)))

        db.commit()


def create_transaction(data, created_records):
    response = client.post("/transactions/", json=data)

    if response.status_code == 201:
        created_records[1].append(response.json()["id"])

    return response


def create_budget(data, created_records):
    response = client.post("/budgets/", json=data)

    if response.status_code == 201:
        created_records[0].append(response.json()["id"])

    return response


def test_monthly_dashboard(created_records):
    year = 2097
    month = 6

    # Registra uma receita e duas despesas.
    income = create_transaction(
        {
            "type": "receita",
            "description": "Salário teste painel",
            "amount": "3000.00",
            "category": "SalarioPainelTeste",
            "transaction_date": "2097-06-05",
        },
        created_records,
    )

    food = create_transaction(
        {
            "type": "despesa",
            "description": "Compras de mercado",
            "amount": "250.00",
            "category": "AlimentacaoPainelTeste",
            "transaction_date": "2097-06-10",
        },
        created_records,
    )

    transport = create_transaction(
        {
            "type": "despesa",
            "description": "Transporte",
            "amount": "100.00",
            "category": "TransportePainelTeste",
            "transaction_date": "2097-06-12",
        },
        created_records,
    )

    assert income.status_code == 201
    assert food.status_code == 201
    assert transport.status_code == 201

    # Registra movimentações no mês anterior para testar a comparação.
    previous_income = create_transaction(
        {
            "type": "receita",
            "description": "Salário mês anterior teste painel",
            "amount": "2800.00",
            "category": "SalarioAnteriorPainelTeste",
            "transaction_date": "2097-05-05",
        },
        created_records,
    )

    previous_expense = create_transaction(
        {
            "type": "despesa",
            "description": "Aluguel mês anterior teste painel",
            "amount": "400.00",
            "category": "AluguelAnteriorPainelTeste",
            "transaction_date": "2097-05-10",
        },
        created_records,
    )

    assert previous_income.status_code == 201
    assert previous_expense.status_code == 201

    # Define os limites das duas categorias.
    food_budget = create_budget(
        {
            "category": "AlimentacaoPainelTeste",
            "year": year,
            "month": month,
            "monthly_limit": "300.00",
        },
        created_records,
    )

    transport_budget = create_budget(
        {
            "category": "TransportePainelTeste",
            "year": year,
            "month": month,
            "monthly_limit": "100.00",
        },
        created_records,
    )

    assert food_budget.status_code == 201
    assert transport_budget.status_code == 201

    response = client.get(
        "/dashboard/monthly",
        params={"year": year, "month": month},
    )

    assert response.status_code == 200
    data = response.json()

    # Resumo financeiro.
    assert data["year"] == year
    assert data["month"] == month
    assert Decimal(data["total_receitas"]) == Decimal("3000.00")
    assert Decimal(data["total_despesas"]) == Decimal("350.00")
    assert Decimal(data["saldo"]) == Decimal("2650.00")

    comparison = data["comparativo_mes_anterior"]
    assert comparison["year"] == 2097
    assert comparison["month"] == 5
    assert Decimal(comparison["total_receitas"]) == Decimal("2800.00")
    assert Decimal(comparison["total_despesas"]) == Decimal("400.00")
    assert Decimal(comparison["saldo"]) == Decimal("2400.00")

    # Gastos por categoria, do maior para o menor.
    categories = data["gastos_por_categoria"]

    assert len(categories) == 2
    assert categories[0]["category"] == "AlimentacaoPainelTeste"
    assert Decimal(categories[0]["total_despesas"]) == Decimal("250.00")
    assert categories[0]["quantidade"] == 1

    assert categories[1]["category"] == "TransportePainelTeste"
    assert Decimal(categories[1]["total_despesas"]) == Decimal("100.00")

    # Status de cada orçamento.
    budgets = {item["category"]: item for item in data["orcamentos"]}

    food_status = budgets["AlimentacaoPainelTeste"]
    assert Decimal(food_status["percentual_utilizado"]) == Decimal("83.33")
    assert food_status["status"] == "alerta"
    assert Decimal(food_status["valor_restante"]) == Decimal("50.00")

    transport_status = budgets["TransportePainelTeste"]
    assert transport_status["status"] == "limite_atingido"
    assert Decimal(transport_status["valor_restante"]) == Decimal("0.00")


def test_monthly_dashboard_comparison_handles_year_boundary(created_records):
    previous_income = create_transaction(
        {
            "type": "receita",
            "description": "Receita comparação dezembro",
            "amount": "1200.00",
            "category": "ComparacaoReceitaDezembro",
            "transaction_date": "2096-12-05",
        },
        created_records,
    )

    previous_expense = create_transaction(
        {
            "type": "despesa",
            "description": "Despesa comparação dezembro",
            "amount": "300.00",
            "category": "ComparacaoDespesaDezembro",
            "transaction_date": "2096-12-10",
        },
        created_records,
    )

    assert previous_income.status_code == 201
    assert previous_expense.status_code == 201

    response = client.get(
        "/dashboard/monthly",
        params={"year": 2097, "month": 1},
    )

    assert response.status_code == 200

    comparison = response.json()["comparativo_mes_anterior"]

    assert comparison["year"] == 2096
    assert comparison["month"] == 12
    assert Decimal(comparison["total_receitas"]) == Decimal("1200.00")
    assert Decimal(comparison["total_despesas"]) == Decimal("300.00")
    assert Decimal(comparison["saldo"]) == Decimal("900.00")


def test_monthly_dashboard_without_transactions():
    response = client.get(
        "/dashboard/monthly",
        params={"year": 2098, "month": 3},
    )

    assert response.status_code == 200

    data = response.json()

    assert Decimal(data["total_receitas"]) == Decimal("0.00")
    assert Decimal(data["total_despesas"]) == Decimal("0.00")
    assert Decimal(data["saldo"]) == Decimal("0.00")
    assert data["gastos_por_categoria"] == []
    assert data["orcamentos"] == []


@pytest.mark.parametrize("month", [0, 13])
def test_monthly_dashboard_rejects_invalid_month(month):
    response = client.get(
        "/dashboard/monthly",
        params={"year": 2098, "month": month},
    )

    assert response.status_code == 422


def test_monthly_history_calculates_six_months_across_year_boundary(
    created_records,
):
    # Janeiro de 2097 deve retornar agosto de 2096 até janeiro de 2097.
    november_income = create_transaction(
        {
            "type": "receita",
            "description": "Receita histórico novembro",
            "amount": "1000.00",
            "category": "HistoricoReceitaNovembro",
            "transaction_date": "2096-11-10",
        },
        created_records,
    )

    november_expense = create_transaction(
        {
            "type": "despesa",
            "description": "Despesa histórico novembro",
            "amount": "200.00",
            "category": "HistoricoDespesaNovembro",
            "transaction_date": "2096-11-15",
        },
        created_records,
    )

    january_income = create_transaction(
        {
            "type": "receita",
            "description": "Receita histórico janeiro",
            "amount": "500.00",
            "category": "HistoricoReceitaJaneiro",
            "transaction_date": "2097-01-05",
        },
        created_records,
    )

    january_expense = create_transaction(
        {
            "type": "despesa",
            "description": "Despesa histórico janeiro",
            "amount": "100.00",
            "category": "HistoricoDespesaJaneiro",
            "transaction_date": "2097-01-08",
        },
        created_records,
    )

    assert november_income.status_code == 201
    assert november_expense.status_code == 201
    assert january_income.status_code == 201
    assert january_expense.status_code == 201

    response = client.get(
        "/dashboard/history",
        params={"year": 2097, "month": 1},
    )

    assert response.status_code == 200

    history = response.json()

    assert len(history) == 6
    assert [item["label"] for item in history] == [
        "Ago/96",
        "Set/96",
        "Out/96",
        "Nov/96",
        "Dez/96",
        "Jan/97",
    ]

    # Meses sem movimentações devem permanecer no histórico com zeros.
    for item in history[:3]:
        assert Decimal(item["total_receitas"]) == Decimal("0.00")
        assert Decimal(item["total_despesas"]) == Decimal("0.00")
        assert Decimal(item["saldo"]) == Decimal("0.00")

    november = history[3]
    assert Decimal(november["total_receitas"]) == Decimal("1000.00")
    assert Decimal(november["total_despesas"]) == Decimal("200.00")
    assert Decimal(november["saldo"]) == Decimal("800.00")

    january = history[5]
    assert Decimal(january["total_receitas"]) == Decimal("500.00")
    assert Decimal(january["total_despesas"]) == Decimal("100.00")
    assert Decimal(january["saldo"]) == Decimal("400.00")


def test_monthly_history_rejects_invalid_month():
    for month in (0, 13):
        response = client.get(
            "/dashboard/history",
            params={"year": 2097, "month": month},
        )

        assert response.status_code == 422

@pytest.mark.parametrize(
    ("period", "expected_labels"),
    [
        ("3", ["Nov/96", "Dez/96", "Jan/97"]),
        (
            "12",
            [
                "Fev/96", "Mar/96", "Abr/96", "Mai/96",
                "Jun/96", "Jul/96", "Ago/96", "Set/96",
                "Out/96", "Nov/96", "Dez/96", "Jan/97",
            ],
        ),
    ],
)
def test_monthly_history_supports_configurable_periods(
    created_records,
    period,
    expected_labels,
):
    response = client.get(
        "/dashboard/history",
        params={"year": 2097, "month": 1, "period": period},
    )

    assert response.status_code == 200
    history = response.json()
    assert [item["label"] for item in history] == expected_labels


def test_monthly_history_supports_all_available_history(created_records):
    response = create_transaction(
        {
            "type": "receita",
            "description": "Receita histórica para gráfico completo",
            "amount": "100.00",
            "category": "HistoricoCompletoTeste",
            "transaction_date": "2090-01-10",
        },
        created_records,
    )

    assert response.status_code == 201

    history_response = client.get(
        "/dashboard/history",
        params={"year": 2097, "month": 1, "period": "all"},
    )

    assert history_response.status_code == 200
    history = history_response.json()

    assert history[-1]["label"] == "Jan/97"

    # A base pode conter movimentações anteriores à criada neste teste.
    # "Todo o histórico" deve incluí-las.
    first = history[0]
    assert (first["year"], first["month"]) <= (2090, 1)

    expected_length = (
        (history[-1]["year"] - first["year"]) * 12
        + history[-1]["month"] - first["month"]
        + 1
    )
    assert len(history) == expected_length

    # Confirma que nenhum mês foi omitido no período.
    for previous, current in pairwise(history):
        next_month = 1 if previous["month"] == 12 else previous["month"] + 1
        next_year = (
            previous["year"] + 1
            if previous["month"] == 12
            else previous["year"]
        )
        assert (current["year"], current["month"]) == (
            next_year,
            next_month,
        )

    january_2090 = next(
        item
        for item in history
        if item["year"] == 2090 and item["month"] == 1
    )
    assert Decimal(january_2090["total_receitas"]) >= Decimal("100.00")


def test_monthly_history_rejects_invalid_period():
    response = client.get(
        "/dashboard/history",
        params={"year": 2097, "month": 1, "period": "24"},
    )

    assert response.status_code == 422
