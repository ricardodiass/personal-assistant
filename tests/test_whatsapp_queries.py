import pytest
from datetime import date
from decimal import Decimal
from uuid import uuid4
from sqlalchemy import delete

from app.core.database import SessionLocal
from app.models import (
    FinancialContributionModel,
    FinancialGoalModel,
    TransactionModel,
)
from app.services.whatsapp_queries import (
    build_financial_query_reply,
    format_brl,
    get_month_totals,
)

from app.services.whatsapp_queries import parse_financial_query


@pytest.mark.parametrize(
    "message",
    [
        "saldo do mês",
        "Saldo do Mes",
        "resumo financeiro",
        "resumo do mês!",
        "resumo mensal",
        "resumo financeiro do mês",
    ],
)
def test_parse_financial_summary_commands(message):
    assert parse_financial_query(message) == "summary"


@pytest.mark.parametrize(
    "message",
    [
        "gastos do mês",
        "GASTOS",
        "despesas",
        "despesas do mês atual",
    ],
)
def test_parse_expense_query_commands(message):
    assert parse_financial_query(message) == "expenses"


@pytest.mark.parametrize(
    "message",
    [
        None,
        "",
        "   ",
        "Olá, tudo bem?",
        "Gastei 35,90 no almoço",
        "Recebi 200,00 de freelance",
    ],
)
def test_unrecognized_messages_are_not_queries(message):
    assert parse_financial_query(message) is None

def test_financial_replies_use_database_totals():
    reference_date = date(2096, 7, 15)
    transaction_ids = []
    contribution_ids = []
    goal_ids = []
    category = f"WhatsAppQuery-{uuid4().hex[:8]}"

    try:
        with SessionLocal() as db:
            before = get_month_totals(db, "default", reference_date)

            goal = FinancialGoalModel(
                name=f"Meta WhatsApp {uuid4().hex[:8]}",
                goal_type="outro",
                target_amount=Decimal("1000.00"),
            )
            db.add(goal)
            db.flush()
            goal_ids.append(goal.id)

            income = TransactionModel(
                type="receita",
                description="Receita de teste WhatsApp",
                amount=Decimal("500.00"),
                category=category,
                transaction_date=date(2096, 7, 5),
            )
            expense = TransactionModel(
                type="despesa",
                description="Despesa de teste WhatsApp",
                amount=Decimal("125.50"),
                category=category,
                transaction_date=date(2096, 7, 6),
            )
            contribution = FinancialContributionModel(
                goal_id=goal.id,
                amount=Decimal("70.00"),
                contribution_date=date(2096, 7, 7),
                notes="Teste de consulta WhatsApp",
            )

            db.add_all([income, expense, contribution])
            db.flush()

            transaction_ids.extend([income.id, expense.id])
            contribution_ids.append(contribution.id)
            db.commit()

            totals = get_month_totals(db, "default", reference_date)

            assert totals["income"] - before["income"] == Decimal("500.00")
            assert totals["expenses"] - before["expenses"] == Decimal("125.50")
            assert (
                totals["contributions"] - before["contributions"]
                == Decimal("70.00")
            )
            assert totals["balance"] - before["balance"] == Decimal("304.50")

            summary = build_financial_query_reply(
                db,
                "default",
                "summary",
                reference_date,
            )
            assert f"Receitas: {format_brl(totals['income'])}" in summary
            assert f"Despesas: {format_brl(totals['expenses'])}" in summary
            assert f"Aportes: {format_brl(totals['contributions'])}" in summary
            assert f"Saldo disponível: {format_brl(totals['balance'])}" in summary

            expenses_reply = build_financial_query_reply(
                db,
                "default",
                "expenses",
                reference_date,
            )
            assert category in expenses_reply
            assert f"{category}: R$ 125,50" in expenses_reply

    finally:
        with SessionLocal() as db:
            if contribution_ids:
                db.execute(
                    delete(FinancialContributionModel).where(
                        FinancialContributionModel.id.in_(contribution_ids)
                    )
                )
            if transaction_ids:
                db.execute(
                    delete(TransactionModel).where(
                        TransactionModel.id.in_(transaction_ids)
                    )
                )
            if goal_ids:
                db.execute(
                    delete(FinancialGoalModel).where(
                        FinancialGoalModel.id.in_(goal_ids)
                    )
                )
            db.commit()

