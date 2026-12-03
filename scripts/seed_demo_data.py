from datetime import date, timedelta
from decimal import Decimal
from urllib.parse import urlsplit
from uuid import uuid4

from app.core.database import SessionLocal
from app.core.settings import settings
from app.models import (
    BudgetModel,
    DashboardAccessTokenModel,
    FinancialContributionModel,
    FinancialGoalModel,
    FinancialProfileModel,
    RecurringTransactionModel,
    TaskModel,
    TransactionModel,
    UserModel,
    WhatsAppMessageModel,
)

USER_ID = "default"


def money(value):
    return Decimal(str(value))


def month_start(reference, offset):
    index = reference.year * 12 + reference.month - 1 + offset
    return date(index // 12, index % 12 + 1, 1)


def add_transaction(db, description, kind, amount, category, day):
    db.add(
        TransactionModel(
            user_id=USER_ID,
            type=kind,
            description=f"DEMO | {description}",
            amount=money(amount),
            category=category,
            transaction_date=day,
        )
    )


def seed():
    if not settings.demo_mode:
        raise SystemExit("ERRO: DEMO_MODE precisa estar habilitado.")

    hostname = urlsplit(settings.database_url).hostname or ""
    if not hostname.endswith(".neon.tech"):
        raise SystemExit("ERRO: carga permitida somente em banco Neon.")

    with SessionLocal() as db:
        user = db.get(UserModel, USER_ID)
        if user is None or not user.is_active:
            raise SystemExit("ERRO: usuário padrão não encontrado ou inativo.")

        marker = (
            db.query(TransactionModel)
            .filter(
                TransactionModel.user_id == USER_ID,
                TransactionModel.description == "DEMO | Salário mensal",
            )
            .first()
        )
        if marker:
            print("Carga fictícia já existente. Nenhuma alteração realizada.")
            return

        models = (
            DashboardAccessTokenModel,
            WhatsAppMessageModel,
            TransactionModel,
            BudgetModel,
            FinancialProfileModel,
            FinancialGoalModel,
            TaskModel,
            RecurringTransactionModel,
        )
        if any(
            db.query(model).filter(model.user_id == USER_ID).first() for model in models
        ):
            raise SystemExit(
                "ERRO: banco já possui dados. Carga cancelada por segurança."
            )

        today = date.today()
        user.display_name = "Alex Ribeiro (Demonstração)"

        # Perfil financeiro fictício.
        db.add(
            FinancialProfileModel(
                id=USER_ID,
                user_id=USER_ID,
                emergency_reserve_balance=money("5200"),
                high_interest_debt_balance=money("850"),
                upcoming_commitments=money("1300"),
                reserve_months=6,
                investment_rate_percent=money("15"),
            )
        )

        # Cinco meses anteriores de histórico.
        for offset in range(5, 0, -1):
            start = month_start(today, -offset)

            add_transaction(
                db, "Salário mensal", "receita", 5900, "Salário", start.replace(day=5)
            )
            add_transaction(
                db,
                "Serviço freelancer",
                "receita",
                450,
                "Renda extra",
                start.replace(day=20),
            )

            expenses = [
                ("Aluguel", 1650, "Moradia", 6),
                ("Compras do mês", 700 + offset * 18, "Mercado", 9),
                ("Transporte", 230 + offset * 8, "Transporte", 12),
                ("Restaurantes", 290, "Alimentação", 14),
                ("Farmácia", 160, "Saúde", 16),
                ("Contas domésticas", 320, "Contas", 18),
                ("Serviços digitais", 89.90, "Assinaturas", 21),
                ("Passeios", 230 + offset * 12, "Lazer", 24),
                ("Curso online", 120, "Educação", 27),
            ]

            for description, amount, category, day in expenses:
                add_transaction(
                    db,
                    description,
                    "despesa",
                    amount,
                    category,
                    start.replace(day=day),
                )

        # Movimentações do mês atual, sem datas futuras.
        current = month_start(today, 0)
        add_transaction(
            db, "Salário mensal", "receita", 5900, "Salário", current.replace(day=1)
        )
        add_transaction(
            db, "Aluguel", "despesa", 1650, "Moradia", current.replace(day=1)
        )
        add_transaction(
            db,
            "Compras do mercado",
            "despesa",
            420,
            "Mercado",
            current.replace(day=min(2, today.day)),
        )
        add_transaction(db, "Transporte", "despesa", 95, "Transporte", today)
        add_transaction(db, "Alimentação", "despesa", 65, "Alimentação", today)

        # Orçamentos do mês atual.
        budgets = [
            ("Moradia", 1800),
            ("Mercado", 1000),
            ("Transporte", 350),
            ("Alimentação", 450),
            ("Contas", 400),
        ]
        for category, limit in budgets:
            db.add(
                BudgetModel(
                    user_id=USER_ID,
                    category=category,
                    year=today.year,
                    month=today.month,
                    monthly_limit=money(limit),
                )
            )

        # Metas e aportes fictícios.
        reserve_id = str(uuid4())
        travel_id = str(uuid4())

        db.add_all(
            [
                FinancialGoalModel(
                    id=reserve_id,
                    user_id=USER_ID,
                    name="Reserva de emergência",
                    goal_type="reserva_emergencia",
                    target_amount=money("12000"),
                    target_date=today + timedelta(days=365),
                ),
                FinancialGoalModel(
                    id=travel_id,
                    user_id=USER_ID,
                    name="Viagem de férias",
                    goal_type="viagem",
                    target_amount=money("6500"),
                    target_date=today + timedelta(days=240),
                ),
            ]
        )
        db.flush()

        for offset in range(5, 0, -1):
            contribution_date = month_start(today, -offset).replace(day=25)
            db.add_all(
                [
                    FinancialContributionModel(
                        goal_id=reserve_id,
                        amount=money("480"),
                        contribution_date=contribution_date,
                        notes="Aporte fictício mensal",
                    ),
                    FinancialContributionModel(
                        goal_id=travel_id,
                        amount=money("180"),
                        contribution_date=contribution_date,
                        notes="Aporte fictício mensal",
                    ),
                ]
            )

        db.add_all(
            [
                FinancialContributionModel(
                    goal_id=reserve_id,
                    amount=money("250"),
                    contribution_date=today,
                    notes="Aporte fictício do mês",
                ),
                FinancialContributionModel(
                    goal_id=travel_id,
                    amount=money("100"),
                    contribution_date=today,
                    notes="Aporte fictício do mês",
                ),
            ]
        )

        # Tarefas fictícias.
        db.add_all(
            [
                TaskModel(
                    id=str(uuid4()),
                    user_id=USER_ID,
                    title="Revisar orçamento mensal",
                    description="Conferir os limites de gastos da demonstração.",
                    completed=False,
                ),
                TaskModel(
                    id=str(uuid4()),
                    user_id=USER_ID,
                    title="Aportar na reserva de emergência",
                    description="Acompanhar a evolução da meta fictícia.",
                    completed=False,
                ),
                TaskModel(
                    id=str(uuid4()),
                    user_id=USER_ID,
                    title="Planejar viagem de férias",
                    description="Acompanhar o objetivo financeiro fictício.",
                    completed=True,
                ),
            ]
        )

        try:
            db.commit()
        except Exception:
            db.rollback()
            raise

        print("Carga fictícia criada com sucesso.")
        print("Período: seis meses | Usuário: default")


if __name__ == "__main__":
    seed()
