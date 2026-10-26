from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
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
    get_previous_month_date,
    parse_financial_query,
    resolve_named_date_range,
)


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
        "gastos do mês passado",
        "GASTOS DO MES PASSADO",
        "despesas do mês passado",
    ],
)
def test_parse_previous_month_expense_commands(message):
    assert parse_financial_query(message) == "expenses_previous_month"


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ("Quanto gastei com alimentação?", "expenses_category:alimentacao"),
        ("Gastos com Transporte", "expenses_category:transporte"),
        ("despesas com MORADIA", "expenses_category:moradia"),
    ],
)
def test_parse_category_expense_commands(message, expected):
    assert parse_financial_query(message) == expected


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
            assert totals["contributions"] - before["contributions"] == Decimal("70.00")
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


@pytest.mark.parametrize(
    ("reference_date", "expected"),
    [
        (date(2096, 7, 15), date(2096, 6, 1)),
        (date(2096, 1, 15), date(2095, 12, 1)),
    ],
)
def test_get_previous_month_date(reference_date, expected):
    assert get_previous_month_date(reference_date) == expected


def test_previous_month_expenses_reply_uses_previous_month():
    reference_date = date(2096, 7, 15)
    transaction_ids = []
    category = f"WhatsAppPreviousMonth-{uuid4().hex[:8]}"

    try:
        with SessionLocal() as db:
            previous_month_expense = TransactionModel(
                type="despesa",
                description="Despesa do mês anterior",
                amount=Decimal("80.00"),
                category=category,
                transaction_date=date(2096, 6, 10),
            )
            current_month_expense = TransactionModel(
                type="despesa",
                description="Despesa do mês atual",
                amount=Decimal("35.00"),
                category=category,
                transaction_date=date(2096, 7, 10),
            )

            db.add_all([previous_month_expense, current_month_expense])
            db.flush()
            transaction_ids.extend(
                [previous_month_expense.id, current_month_expense.id]
            )
            db.commit()

            reply = build_financial_query_reply(
                db,
                "default",
                "expenses_previous_month",
                reference_date,
            )

            assert "Junho de 2096" in reply
            assert f"{category}: R$ 80,00" in reply
            assert f"{category}: R$ 35,00" not in reply

    finally:
        with SessionLocal() as db:
            if transaction_ids:
                db.execute(
                    delete(TransactionModel).where(
                        TransactionModel.id.in_(transaction_ids)
                    )
                )
            db.commit()


def test_category_expense_reply_only_sums_requested_category():
    reference_date = date(2096, 7, 15)
    transaction_ids = []
    other_category = f"Transporte-{uuid4().hex[:8]}"

    try:
        with SessionLocal() as db:
            transactions = [
                TransactionModel(
                    user_id="default",
                    type="despesa",
                    description="Mercado de teste",
                    amount=Decimal("40.00"),
                    category="Alimentação",
                    transaction_date=date(2096, 7, 5),
                ),
                TransactionModel(
                    user_id="default",
                    type="despesa",
                    description="Restaurante de teste",
                    amount=Decimal("22.00"),
                    category="Alimentação",
                    transaction_date=date(2096, 7, 10),
                ),
                TransactionModel(
                    user_id="default",
                    type="despesa",
                    description="Transporte de teste",
                    amount=Decimal("30.00"),
                    category=other_category,
                    transaction_date=date(2096, 7, 11),
                ),
                TransactionModel(
                    user_id="default",
                    type="receita",
                    description="Receita de teste",
                    amount=Decimal("200.00"),
                    category="Alimentação",
                    transaction_date=date(2096, 7, 12),
                ),
            ]

            db.add_all(transactions)
            db.flush()
            transaction_ids.extend(transaction.id for transaction in transactions)
            db.commit()

            query_type = parse_financial_query("Quanto gastei com alimentação?")
            assert query_type == "expenses_category:alimentacao"

            reply = build_financial_query_reply(
                db,
                "default",
                query_type,
                reference_date,
            )

            assert "Gastos com Alimentação — Julho de 2096" in reply
            assert "Total: R$ 62,00" in reply
            assert other_category not in reply
            assert "R$ 200,00" not in reply

    finally:
        with SessionLocal() as db:
            if transaction_ids:
                db.execute(
                    delete(TransactionModel).where(
                        TransactionModel.id.in_(transaction_ids)
                    )
                )
            db.commit()


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        (
            "Quanto gastei com alimentação no mês passado?",
            "expenses_category_previous_month:alimentacao",
        ),
        (
            "Gastos com Transporte no mês passado",
            "expenses_category_previous_month:transporte",
        ),
        (
            "despesas com MORADIA no mes passado!",
            "expenses_category_previous_month:moradia",
        ),
    ],
)
def test_parse_previous_month_category_expense_commands(message, expected):
    assert parse_financial_query(message) == expected


def test_previous_month_category_expenses_reply_uses_previous_month():
    reference_date = date(2096, 7, 15)
    transaction_ids = []

    try:
        with SessionLocal() as db:
            previous_expense = TransactionModel(
                type="despesa",
                description="Alimentação do mês anterior",
                amount=Decimal("80.00"),
                category="Alimentação",
                transaction_date=date(2096, 6, 10),
            )
            current_expense = TransactionModel(
                type="despesa",
                description="Alimentação do mês atual",
                amount=Decimal("35.00"),
                category="Alimentação",
                transaction_date=date(2096, 7, 10),
            )
            db.add_all([previous_expense, current_expense])
            db.flush()
            transaction_ids.extend([previous_expense.id, current_expense.id])
            db.commit()

            query_type = parse_financial_query(
                "Quanto gastei com alimentação no mês passado?"
            )
            reply = build_financial_query_reply(
                db, "default", query_type, reference_date
            )

            assert "Gastos com Alimentação — Junho de 2096" in reply
            assert "Total: R$ 80,00" in reply
            assert "R$ 35,00" not in reply
    finally:
        with SessionLocal() as db:
            if transaction_ids:
                db.execute(
                    delete(TransactionModel).where(
                        TransactionModel.id.in_(transaction_ids)
                    )
                )
            db.commit()


def test_previous_month_category_expenses_handles_january_year_rollover():
    reference_date = date(2096, 1, 15)
    transaction_ids = []

    try:
        with SessionLocal() as db:
            december_expense = TransactionModel(
                type="despesa",
                description="Alimentação de dezembro",
                amount=Decimal("95.00"),
                category="Alimentação",
                transaction_date=date(2095, 12, 10),
            )
            january_expense = TransactionModel(
                type="despesa",
                description="Alimentação de janeiro",
                amount=Decimal("18.00"),
                category="Alimentação",
                transaction_date=date(2096, 1, 10),
            )
            db.add_all([december_expense, january_expense])
            db.flush()
            transaction_ids.extend([december_expense.id, january_expense.id])
            db.commit()

            query_type = parse_financial_query(
                "Quanto gastei com alimentação no mês passado?"
            )
            reply = build_financial_query_reply(
                db, "default", query_type, reference_date
            )

            assert "Gastos com Alimentação — Dezembro de 2095" in reply
            assert "Total: R$ 95,00" in reply
            assert "R$ 18,00" not in reply
    finally:
        with SessionLocal() as db:
            if transaction_ids:
                db.execute(
                    delete(TransactionModel).where(
                        TransactionModel.id.in_(transaction_ids)
                    )
                )
            db.commit()


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ("gastos desta semana", "expenses_this_week"),
        ("Despesas desta semana!", "expenses_this_week"),
        ("gastos da semana", "expenses_this_week"),
        ("despesas da semana", "expenses_this_week"),
    ],
)
def test_parse_this_week_expense_commands(message, expected):
    assert parse_financial_query(message) == expected


def test_this_week_expenses_reply_only_includes_expenses_in_week():
    reference_date = date(2096, 7, 15)
    start_date = reference_date - timedelta(days=reference_date.weekday())
    end_date = start_date + timedelta(days=7)
    transaction_ids = []

    try:
        with SessionLocal() as db:
            transactions = [
                TransactionModel(
                    type="despesa",
                    description="Mercado no início da semana",
                    amount=Decimal("40.00"),
                    category="Alimentação",
                    transaction_date=start_date,
                ),
                TransactionModel(
                    type="despesa",
                    description="Almoço durante a semana",
                    amount=Decimal("12.00"),
                    category="Alimentação",
                    transaction_date=reference_date,
                ),
                TransactionModel(
                    type="despesa",
                    description="Transporte durante a semana",
                    amount=Decimal("30.00"),
                    category="Transporte",
                    transaction_date=end_date - timedelta(days=1),
                ),
                TransactionModel(
                    type="despesa",
                    description="Despesa anterior à semana",
                    amount=Decimal("90.00"),
                    category="Fora do período",
                    transaction_date=start_date - timedelta(days=1),
                ),
                TransactionModel(
                    type="despesa",
                    description="Despesa após a semana",
                    amount=Decimal("70.00"),
                    category="Fora do período",
                    transaction_date=end_date,
                ),
                TransactionModel(
                    type="receita",
                    description="Receita durante a semana",
                    amount=Decimal("100.00"),
                    category="Receita de teste",
                    transaction_date=reference_date,
                ),
            ]

            db.add_all(transactions)
            db.flush()
            transaction_ids.extend(transaction.id for transaction in transactions)
            db.commit()

            query_type = parse_financial_query("gastos desta semana")
            reply = build_financial_query_reply(
                db,
                "default",
                query_type,
                reference_date,
            )

            assert "Gastos da semana" in reply
            assert "Total de despesas: R$ 82,00" in reply
            assert "Alimentação: R$ 52,00" in reply
            assert "Transporte: R$ 30,00" in reply
            assert "Fora do período" not in reply
            assert "R$ 90,00" not in reply
            assert "R$ 70,00" not in reply
            assert "R$ 100,00" not in reply
            assert "\n" in reply

    finally:
        with SessionLocal() as db:
            if transaction_ids:
                db.execute(
                    delete(TransactionModel).where(
                        TransactionModel.id.in_(transaction_ids)
                    )
                )
            db.commit()


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ("gastos de hoje", "expenses_today"),
        ("GASTOS HOJE", "expenses_today"),
        ("despesas de hoje", "expenses_today"),
        ("quanto gastei hoje?", "expenses_today"),
    ],
)
def test_parse_today_expense_commands(message, expected):
    assert parse_financial_query(message) == expected


def test_today_expenses_reply_excludes_other_dates_and_income():
    reference_date = date(2096, 7, 15)
    transaction_ids = []

    try:
        with SessionLocal() as db:
            transactions = [
                TransactionModel(
                    type="despesa",
                    description="Compra de hoje",
                    amount=Decimal("40.00"),
                    category="Alimentação",
                    transaction_date=reference_date,
                ),
                TransactionModel(
                    type="despesa",
                    description="Outra compra de hoje",
                    amount=Decimal("12.00"),
                    category="Alimentação",
                    transaction_date=reference_date,
                ),
                TransactionModel(
                    type="despesa",
                    description="Compra de ontem",
                    amount=Decimal("90.00"),
                    category="Ontem",
                    transaction_date=reference_date - timedelta(days=1),
                ),
                TransactionModel(
                    type="despesa",
                    description="Compra de amanhã",
                    amount=Decimal("70.00"),
                    category="Amanhã",
                    transaction_date=reference_date + timedelta(days=1),
                ),
                TransactionModel(
                    type="receita",
                    description="Receita de hoje",
                    amount=Decimal("100.00"),
                    category="Receita de teste",
                    transaction_date=reference_date,
                ),
            ]

            db.add_all(transactions)
            db.flush()
            transaction_ids.extend(transaction.id for transaction in transactions)
            db.commit()

            query_type = parse_financial_query("quanto gastei hoje?")
            reply = build_financial_query_reply(
                db,
                "default",
                query_type,
                reference_date,
            )

            assert "Gastos de hoje (15/07/2096)" in reply
            assert "Total de despesas: R$ 52,00" in reply
            assert "Alimentação: R$ 52,00" in reply
            assert "Ontem" not in reply
            assert "Amanhã" not in reply
            assert "R$ 90,00" not in reply
            assert "R$ 70,00" not in reply
            assert "R$ 100,00" not in reply
            assert "\n" in reply

    finally:
        with SessionLocal() as db:
            if transaction_ids:
                db.execute(
                    delete(TransactionModel).where(
                        TransactionModel.id.in_(transaction_ids)
                    )
                )
            db.commit()


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ("gastos de ontem", "expenses_yesterday"),
        ("GASTOS ONTEM", "expenses_yesterday"),
        ("despesas de ontem", "expenses_yesterday"),
        ("quanto gastei ontem?", "expenses_yesterday"),
    ],
)
def test_parse_yesterday_expense_commands(message, expected):
    assert parse_financial_query(message) == expected


def test_yesterday_expenses_reply_handles_year_boundary():
    reference_date = date(2096, 1, 1)
    transaction_ids = []

    try:
        with SessionLocal() as db:
            transactions = [
                TransactionModel(
                    type="despesa",
                    description="Despesa de ontem",
                    amount=Decimal("25.00"),
                    category="Alimentação",
                    transaction_date=date(2095, 12, 31),
                ),
                TransactionModel(
                    type="despesa",
                    description="Despesa de hoje",
                    amount=Decimal("60.00"),
                    category="Transporte",
                    transaction_date=reference_date,
                ),
                TransactionModel(
                    type="receita",
                    description="Receita de ontem",
                    amount=Decimal("100.00"),
                    category="Receita de teste",
                    transaction_date=date(2095, 12, 31),
                ),
            ]

            db.add_all(transactions)
            db.flush()
            transaction_ids.extend(transaction.id for transaction in transactions)
            db.commit()

            query_type = parse_financial_query("quanto gastei ontem?")
            reply = build_financial_query_reply(
                db,
                "default",
                query_type,
                reference_date,
            )

            assert "Gastos de ontem (31/12/2095)" in reply
            assert "Total de despesas: R$ 25,00" in reply
            assert "Alimentação: R$ 25,00" in reply
            assert "R$ 60,00" not in reply
            assert "R$ 100,00" not in reply
            assert "Transporte" not in reply

    finally:
        with SessionLocal() as db:
            if transaction_ids:
                db.execute(
                    delete(TransactionModel).where(
                        TransactionModel.id.in_(transaction_ids)
                    )
                )
            db.commit()


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        (
            "Quanto gastei com alimentação hoje?",
            "expenses_category_today:alimentacao",
        ),
        (
            "Gastos com Transporte ontem",
            "expenses_category_yesterday:transporte",
        ),
    ],
)
def test_parse_category_today_and_yesterday_commands(message, expected):
    assert parse_financial_query(message) == expected


def test_category_expense_replies_use_requested_day():
    reference_date = date(2096, 7, 15)
    transaction_ids = []

    try:
        with SessionLocal() as db:
            transactions = [
                TransactionModel(
                    user_id="default",
                    type="despesa",
                    description="Alimentação hoje",
                    amount=Decimal("40.00"),
                    category="Alimentação",
                    transaction_date=reference_date,
                ),
                TransactionModel(
                    user_id="default",
                    type="despesa",
                    description="Alimentação ontem",
                    amount=Decimal("12.00"),
                    category="Alimentação",
                    transaction_date=reference_date - timedelta(days=1),
                ),
                TransactionModel(
                    user_id="default",
                    type="despesa",
                    description="Alimentação amanhã",
                    amount=Decimal("99.00"),
                    category="Alimentação",
                    transaction_date=reference_date + timedelta(days=1),
                ),
            ]

            db.add_all(transactions)
            db.flush()
            transaction_ids.extend(transaction.id for transaction in transactions)
            db.commit()

            today_query = parse_financial_query("Quanto gastei com alimentação hoje?")
            today_reply = build_financial_query_reply(
                db, "default", today_query, reference_date
            )

            yesterday_query = parse_financial_query(
                "Quanto gastei com alimentação ontem?"
            )
            yesterday_reply = build_financial_query_reply(
                db, "default", yesterday_query, reference_date
            )

            assert "Gastos com Alimentação hoje (15/07/2096)" in today_reply
            assert "Total: R$ 40,00" in today_reply
            assert "R$ 12,00" not in today_reply
            assert "R$ 99,00" not in today_reply

            assert "Gastos com Alimentação ontem (14/07/2096)" in yesterday_reply
            assert "Total: R$ 12,00" in yesterday_reply
            assert "R$ 40,00" not in yesterday_reply
            assert "R$ 99,00" not in yesterday_reply

    finally:
        with SessionLocal() as db:
            if transaction_ids:
                db.execute(
                    delete(TransactionModel).where(
                        TransactionModel.id.in_(transaction_ids)
                    )
                )
            db.commit()


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        (
            "Quanto gastei com alimentação nesta semana?",
            "expenses_category_this_week:alimentacao",
        ),
        (
            "Gastos com Transporte esta semana",
            "expenses_category_this_week:transporte",
        ),
        (
            "despesas com MORADIA nessa semana",
            "expenses_category_this_week:moradia",
        ),
    ],
)
def test_parse_this_week_category_expense_commands(message, expected):
    assert parse_financial_query(message) == expected


def test_this_week_category_expenses_reply_only_sums_requested_category():
    reference_date = date(2096, 7, 15)
    start_date = reference_date - timedelta(days=reference_date.weekday())
    transaction_ids = []

    category = f"Alimentacao{uuid4().hex[:8]}"
    other_category = f"Transporte{uuid4().hex[:8]}"

    try:
        with SessionLocal() as db:
            transactions = [
                TransactionModel(
                    user_id="default",
                    type="despesa",
                    description="Compra no início da semana",
                    amount=Decimal("40.00"),
                    category=category,
                    transaction_date=start_date,
                ),
                TransactionModel(
                    user_id="default",
                    type="despesa",
                    description="Compra durante a semana",
                    amount=Decimal("22.00"),
                    category=category,
                    transaction_date=reference_date,
                ),
                TransactionModel(
                    user_id="default",
                    type="despesa",
                    description="Transporte durante a semana",
                    amount=Decimal("30.00"),
                    category=other_category,
                    transaction_date=reference_date,
                ),
                TransactionModel(
                    user_id="default",
                    type="despesa",
                    description="Despesa anterior à semana",
                    amount=Decimal("90.00"),
                    category=category,
                    transaction_date=start_date - timedelta(days=1),
                ),
                TransactionModel(
                    user_id="default",
                    type="receita",
                    description="Receita durante a semana",
                    amount=Decimal("100.00"),
                    category=category,
                    transaction_date=reference_date,
                ),
            ]

            db.add_all(transactions)
            db.flush()
            transaction_ids.extend(transaction.id for transaction in transactions)
            db.commit()

            query_type = parse_financial_query(
                f"Quanto gastei com {category} nesta semana?"
            )

            reply = build_financial_query_reply(
                db,
                "default",
                query_type,
                reference_date,
            )

            assert "Gastos com" in reply
            assert "Total: R$ 62,00" in reply
            assert "R$ 30,00" not in reply
            assert "R$ 90,00" not in reply
            assert "R$ 100,00" not in reply

    finally:
        with SessionLocal() as db:
            if transaction_ids:
                db.execute(
                    delete(TransactionModel).where(
                        TransactionModel.id.in_(transaction_ids)
                    )
                )
            db.commit()


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ("Quanto gastei este mês?", "expenses"),
        ("Qual é meu saldo?", "summary"),
        ("Me mostra minhas despesas", "expenses"),
    ],
)
def test_parse_natural_language_financial_queries(message, expected):
    assert parse_financial_query(message) == expected


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        (
            "Quanto gastei com alimentação na semana passada?",
            "expenses_category_previous_week:alimentacao",
        ),
        (
            "Gastos com Transporte na semana passada",
            "expenses_category_previous_week:transporte",
        ),
        (
            "despesas com MORADIA na semana passada",
            "expenses_category_previous_week:moradia",
        ),
    ],
)
def test_parse_previous_week_category_expense_commands(message, expected):
    assert parse_financial_query(message) == expected


def test_previous_week_category_expenses_reply_only_sums_requested_category():
    reference_date = date(2096, 7, 15)
    current_week_start = reference_date - timedelta(days=reference_date.weekday())
    previous_week_start = current_week_start - timedelta(days=7)
    transaction_ids = []

    category = f"Alimentacao{uuid4().hex[:8]}"
    other_category = f"Transporte{uuid4().hex[:8]}"

    try:
        with SessionLocal() as db:
            transactions = [
                TransactionModel(
                    user_id="default",
                    type="despesa",
                    description="Despesa no início da semana anterior",
                    amount=Decimal("40.00"),
                    category=category,
                    transaction_date=previous_week_start,
                ),
                TransactionModel(
                    user_id="default",
                    type="despesa",
                    description="Despesa durante a semana anterior",
                    amount=Decimal("22.00"),
                    category=category,
                    transaction_date=previous_week_start + timedelta(days=2),
                ),
                TransactionModel(
                    user_id="default",
                    type="despesa",
                    description="Outra categoria na semana anterior",
                    amount=Decimal("30.00"),
                    category=other_category,
                    transaction_date=previous_week_start + timedelta(days=1),
                ),
                TransactionModel(
                    user_id="default",
                    type="despesa",
                    description="Despesa antes da semana anterior",
                    amount=Decimal("90.00"),
                    category=category,
                    transaction_date=previous_week_start - timedelta(days=1),
                ),
                TransactionModel(
                    user_id="default",
                    type="despesa",
                    description="Despesa da semana atual",
                    amount=Decimal("10.00"),
                    category=category,
                    transaction_date=current_week_start,
                ),
                TransactionModel(
                    user_id="default",
                    type="receita",
                    description="Receita na semana anterior",
                    amount=Decimal("100.00"),
                    category=category,
                    transaction_date=previous_week_start + timedelta(days=3),
                ),
            ]

            db.add_all(transactions)
            db.flush()
            transaction_ids.extend(transaction.id for transaction in transactions)
            db.commit()

            query_type = parse_financial_query(
                f"Quanto gastei com {category} na semana passada?"
            )
            assert (
                query_type == f"expenses_category_previous_week:{category.casefold()}"
            )

            reply = build_financial_query_reply(
                db,
                "default",
                query_type,
                reference_date,
            )

            assert "Gastos com" in reply
            assert "na semana passada" in reply
            assert "Total: R$ 62,00" in reply
            assert "R$ 30,00" not in reply
            assert "R$ 90,00" not in reply
            assert "R$ 10,00" not in reply
            assert "R$ 100,00" not in reply
    finally:
        with SessionLocal() as db:
            if transaction_ids:
                db.execute(
                    delete(TransactionModel).where(
                        TransactionModel.id.in_(transaction_ids)
                    )
                )
            db.commit()


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        (
            "Quanto gastei com alimentação entre os dias 5 e 15?",
            "expenses_category_date_range:5:15:alimentacao",
        ),
        (
            "Gastos com transporte do dia 3 ao dia 12.",
            "expenses_category_date_range:3:12:transporte",
        ),
        (
            "Despesas com moradia entre 10 e 20 deste mês.",
            "expenses_category_date_range:10:20:moradia",
        ),
    ],
)
def test_parse_category_expenses_custom_date_range(message, expected):
    assert parse_financial_query(message) == expected


def test_custom_date_range_reply_filters_category_and_dates():
    reference_date = date(2096, 7, 15)
    transaction_ids = []

    try:
        with SessionLocal() as db:
            transactions = [
                TransactionModel(
                    user_id="default",
                    type="despesa",
                    description="Compra no primeiro dia",
                    amount=Decimal("40.00"),
                    category="Alimentação",
                    transaction_date=date(2096, 7, 5),
                ),
                TransactionModel(
                    user_id="default",
                    type="despesa",
                    description="Compra no último dia",
                    amount=Decimal("22.00"),
                    category="Alimentação",
                    transaction_date=date(2096, 7, 15),
                ),
                TransactionModel(
                    user_id="default",
                    type="despesa",
                    description="Antes do intervalo",
                    amount=Decimal("90.00"),
                    category="Alimentação",
                    transaction_date=date(2096, 7, 4),
                ),
                TransactionModel(
                    user_id="default",
                    type="despesa",
                    description="Depois do intervalo",
                    amount=Decimal("12.00"),
                    category="Alimentação",
                    transaction_date=date(2096, 7, 16),
                ),
                TransactionModel(
                    user_id="default",
                    type="despesa",
                    description="Outra categoria no intervalo",
                    amount=Decimal("30.00"),
                    category="Transporte",
                    transaction_date=date(2096, 7, 10),
                ),
                TransactionModel(
                    user_id="default",
                    type="receita",
                    description="Receita no intervalo",
                    amount=Decimal("100.00"),
                    category="Alimentação",
                    transaction_date=date(2096, 7, 9),
                ),
            ]

            db.add_all(transactions)
            db.flush()
            transaction_ids.extend(item.id for item in transactions)
            db.commit()

            query_type = parse_financial_query(
                "Quanto gastei com alimentação entre os dias 5 e 15?"
            )
            assert query_type == "expenses_category_date_range:5:15:alimentacao"

            reply = build_financial_query_reply(
                db,
                "default",
                query_type,
                reference_date,
            )

            assert "Alimentação" in reply
            assert "05/07/2096 a 15/07/2096" in reply
            assert "Total: R$ 62,00" in reply
            assert "R$ 90,00" not in reply
            assert "R$ 12,00" not in reply
            assert "R$ 30,00" not in reply
            assert "R$ 100,00" not in reply
    finally:
        with SessionLocal() as db:
            if transaction_ids:
                db.execute(
                    delete(TransactionModel).where(
                        TransactionModel.id.in_(transaction_ids)
                    )
                )
            db.commit()


def test_custom_date_range_rejects_invalid_calendar_dates():
    with SessionLocal() as db:
        reply = build_financial_query_reply(
            db,
            "default",
            "expenses_category_date_range:5:31:alimentacao",
            date(2096, 2, 15),
        )

    assert "não existem em Fevereiro de 2096" in reply


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        (
            "Quanto gastei com alimentação de 20 de setembro a 5 de outubro?",
            "expenses_category_named_date_range:20:setembro:5:outubro:alimentacao",
        ),
        (
            "Gastos com transporte de 20 de dezembro a 5 de janeiro",
            "expenses_category_named_date_range:20:dezembro:5:janeiro:transporte",
        ),
        (
            "Despesas com moradia de 1 de janeiro a 31 de janeiro",
            "expenses_category_named_date_range:1:janeiro:31:janeiro:moradia",
        ),
    ],
)
def test_parse_category_expenses_named_month_range(message, expected):
    assert parse_financial_query(message) == expected


@pytest.mark.parametrize(
    ("start_day", "start_month", "end_day", "end_month", "reference_date", "expected"),
    [
        (
            20,
            "setembro",
            5,
            "outubro",
            date(2026, 10, 26),
            (date(2026, 9, 20), date(2026, 10, 5)),
        ),
        (
            20,
            "dezembro",
            5,
            "janeiro",
            date(2026, 10, 26),
            (date(2025, 12, 20), date(2026, 1, 5)),
        ),
        (
            1,
            "janeiro",
            31,
            "janeiro",
            date(2026, 10, 26),
            (date(2026, 1, 1), date(2026, 1, 31)),
        ),
    ],
)
def test_resolve_named_date_range_returns_expected_dates(
    start_day,
    start_month,
    end_day,
    end_month,
    reference_date,
    expected,
):
    assert (
        resolve_named_date_range(
            start_day,
            start_month,
            end_day,
            end_month,
            reference_date,
        )
        == expected
    )


@pytest.mark.parametrize(
    ("start_day", "start_month", "end_day", "end_month"),
    [
        (30, "fevereiro", 1, "março"),
        (1, "mes_inexistente", 5, "janeiro"),
    ],
)
def test_resolve_named_date_range_rejects_invalid_dates(
    start_day,
    start_month,
    end_day,
    end_month,
):
    assert (
        resolve_named_date_range(
            start_day,
            start_month,
            end_day,
            end_month,
            date(2026, 10, 26),
        )
        is None
    )


def test_named_date_range_reply_filters_category_and_dates():
    reference_date = date(2096, 3, 1)
    transaction_ids = []

    try:
        with SessionLocal() as db:
            transactions = [
                TransactionModel(
                    user_id="default",
                    type="despesa",
                    description="Despesa no início do intervalo",
                    amount=Decimal("40.00"),
                    category="Transporte",
                    transaction_date=date(2095, 12, 20),
                ),
                TransactionModel(
                    user_id="default",
                    type="despesa",
                    description="Despesa no fim do intervalo",
                    amount=Decimal("22.00"),
                    category="Transporte",
                    transaction_date=date(2096, 1, 5),
                ),
                TransactionModel(
                    user_id="default",
                    type="despesa",
                    description="Despesa antes do intervalo",
                    amount=Decimal("90.00"),
                    category="Transporte",
                    transaction_date=date(2095, 12, 19),
                ),
                TransactionModel(
                    user_id="default",
                    type="despesa",
                    description="Despesa depois do intervalo",
                    amount=Decimal("12.00"),
                    category="Transporte",
                    transaction_date=date(2096, 1, 6),
                ),
                TransactionModel(
                    user_id="default",
                    type="despesa",
                    description="Outra categoria no intervalo",
                    amount=Decimal("30.00"),
                    category="Moradia",
                    transaction_date=date(2096, 1, 2),
                ),
                TransactionModel(
                    user_id="default",
                    type="receita",
                    description="Receita no intervalo",
                    amount=Decimal("100.00"),
                    category="Transporte",
                    transaction_date=date(2096, 1, 3),
                ),
            ]

            db.add_all(transactions)
            db.flush()
            transaction_ids.extend(item.id for item in transactions)
            db.commit()

            query_type = parse_financial_query(
                "Gastos com transporte de 20 de dezembro a 5 de janeiro"
            )
            assert query_type == (
                "expenses_category_named_date_range:20:dezembro:5:janeiro:transporte"
            )

            reply = build_financial_query_reply(
                db,
                "default",
                query_type,
                reference_date,
            )

            assert "Transporte" in reply
            assert "20/12/2095 a 05/01/2096" in reply
            assert "Total: R$ 62,00" in reply
            assert "R$ 90,00" not in reply
            assert "R$ 12,00" not in reply
            assert "R$ 30,00" not in reply
            assert "R$ 100,00" not in reply
    finally:
        with SessionLocal() as db:
            if transaction_ids:
                db.execute(
                    delete(TransactionModel).where(
                        TransactionModel.id.in_(transaction_ids)
                    )
                )
                db.commit()
