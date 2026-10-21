from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.routes.budgets import calculate_budget_status
from app.core.auth import get_current_user
from app.core.database import get_db
from app.models import (
    BudgetModel,
    FinancialContributionModel,
    FinancialGoalModel,
    TransactionModel,
    UserModel,
)

router = APIRouter(
    prefix="/dashboard",
    tags=["Painel financeiro"],
)


class CategorySummary(BaseModel):
    category: str
    total_despesas: Decimal
    quantidade: int


class DashboardBudget(BaseModel):
    id: str
    category: str
    year: int
    month: int
    monthly_limit: Decimal
    total_despesas: Decimal
    valor_restante: Decimal
    percentual_utilizado: Decimal
    status: Literal[
        "normal",
        "alerta",
        "limite_atingido",
        "limite_ultrapassado",
    ]


class MonthlyComparison(BaseModel):
    year: int
    month: int
    total_receitas: Decimal
    total_despesas: Decimal
    total_aportes: Decimal
    saldo: Decimal


class MonthlyDashboardResponse(BaseModel):
    year: int
    month: int
    total_receitas: Decimal
    total_despesas: Decimal
    total_aportes: Decimal
    saldo: Decimal
    comparativo_mes_anterior: MonthlyComparison
    gastos_por_categoria: list[CategorySummary]
    orcamentos: list[DashboardBudget]


@router.get("/monthly", response_model=MonthlyDashboardResponse)
def monthly_dashboard(
    year: int = Query(..., ge=2000, le=2100),
    month: int = Query(..., ge=1, le=12),
    current_user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    start_date = date(year, month, 1)

    if month == 12:
        end_date = date(year + 1, 1, 1)
    else:
        end_date = date(year, month + 1, 1)

    # Resumo das receitas e despesas do mês.
    totals = (
        db.query(
            TransactionModel.type,
            func.sum(TransactionModel.amount),
        )
        .filter(
            TransactionModel.user_id == current_user.id,
            TransactionModel.transaction_date >= start_date,
            TransactionModel.transaction_date < end_date,
        )
        .group_by(TransactionModel.type)
        .all()
    )

    total_receitas = Decimal("0.00")
    total_despesas = Decimal("0.00")

    for transaction_type, total in totals:
        if transaction_type == "receita":
            total_receitas = total or Decimal("0.00")
        elif transaction_type == "despesa":
            total_despesas = total or Decimal("0.00")

    total_aportes = db.query(func.sum(FinancialContributionModel.amount)).join(
        FinancialGoalModel,
        FinancialContributionModel.goal_id == FinancialGoalModel.id,
    ).filter(
        FinancialGoalModel.user_id == current_user.id,
        FinancialContributionModel.contribution_date >= start_date,
        FinancialContributionModel.contribution_date < end_date,
    ).scalar() or Decimal("0.00")

    # Calcula os indicadores do mês anterior, incluindo a virada do ano.
    if month == 1:
        previous_year = year - 1
        previous_month = 12
    else:
        previous_year = year
        previous_month = month - 1

    previous_start_date = date(previous_year, previous_month, 1)
    previous_end_date = start_date

    previous_totals = (
        db.query(
            TransactionModel.type,
            func.sum(TransactionModel.amount),
        )
        .filter(
            TransactionModel.user_id == current_user.id,
            TransactionModel.transaction_date >= previous_start_date,
            TransactionModel.transaction_date < previous_end_date,
        )
        .group_by(TransactionModel.type)
        .all()
    )

    previous_total_receitas = Decimal("0.00")
    previous_total_despesas = Decimal("0.00")

    for transaction_type, total in previous_totals:
        if transaction_type == "receita":
            previous_total_receitas = total or Decimal("0.00")
        elif transaction_type == "despesa":
            previous_total_despesas = total or Decimal("0.00")

    previous_total_aportes = db.query(func.sum(FinancialContributionModel.amount)).join(
        FinancialGoalModel,
        FinancialContributionModel.goal_id == FinancialGoalModel.id,
    ).filter(
        FinancialGoalModel.user_id == current_user.id,
        FinancialContributionModel.contribution_date >= previous_start_date,
        FinancialContributionModel.contribution_date < previous_end_date,
    ).scalar() or Decimal("0.00")

    previous_saldo = (
        previous_total_receitas - previous_total_despesas - previous_total_aportes
    )

    # Gastos agrupados por categoria.
    category_rows = (
        db.query(
            TransactionModel.category,
            func.sum(TransactionModel.amount).label("total_despesas"),
            func.count(TransactionModel.id).label("quantidade"),
        )
        .filter(
            TransactionModel.type == "despesa",
            TransactionModel.user_id == current_user.id,
            TransactionModel.transaction_date >= start_date,
            TransactionModel.transaction_date < end_date,
        )
        .group_by(TransactionModel.category)
        .order_by(
            func.sum(TransactionModel.amount).desc(),
            TransactionModel.category.asc(),
        )
        .all()
    )

    gastos_por_categoria = [
        {
            "category": row.category,
            "total_despesas": row.total_despesas,
            "quantidade": row.quantidade,
        }
        for row in category_rows
    ]

    # Mapa dos gastos para calcular os orçamentos sem novas consultas
    # individuais para cada categoria.
    spending_by_category = {
        row.category: row.total_despesas or Decimal("0.00") for row in category_rows
    }

    budgets = (
        db.query(BudgetModel)
        .filter(
            BudgetModel.user_id == current_user.id,
            BudgetModel.year == year,
            BudgetModel.month == month,
        )
        .order_by(BudgetModel.category.asc())
        .all()
    )

    orcamentos = []

    for budget in budgets:
        category_spending = spending_by_category.get(
            budget.category,
            Decimal("0.00"),
        )

        status_data = calculate_budget_status(
            budget.monthly_limit,
            category_spending,
        )

        orcamentos.append(
            {
                "id": budget.id,
                "category": budget.category,
                "year": budget.year,
                "month": budget.month,
                "monthly_limit": budget.monthly_limit,
                **status_data,
            }
        )

    return {
        "year": year,
        "month": month,
        "total_receitas": total_receitas,
        "total_despesas": total_despesas,
        "total_aportes": total_aportes,
        "saldo": total_receitas - total_despesas - total_aportes,
        "comparativo_mes_anterior": {
            "year": previous_year,
            "month": previous_month,
            "total_receitas": previous_total_receitas,
            "total_despesas": previous_total_despesas,
            "total_aportes": previous_total_aportes,
            "saldo": previous_saldo,
        },
        "gastos_por_categoria": gastos_por_categoria,
        "orcamentos": orcamentos,
    }


class MonthlyTrendItem(BaseModel):
    year: int
    month: int
    label: str
    total_receitas: Decimal
    total_despesas: Decimal
    total_aportes: Decimal
    saldo: Decimal


@router.get("/history", response_model=list[MonthlyTrendItem])
def monthly_history(
    year: int = Query(..., ge=2000, le=2100),
    month: int = Query(..., ge=1, le=12),
    period: Literal["3", "6", "12", "all"] = Query("6"),
    current_user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # O mês selecionado é sempre o último mês incluído no gráfico.
    end_date = (
        date(year + 1, 1, 1)
        if month == 12
        else date(year, month + 1, 1)
    )
    end_index = year * 12 + month - 1

    if period == "all":
        # Considera apenas registros anteriores ao fim do mês selecionado.
        earliest_transaction = (
            db.query(func.min(TransactionModel.transaction_date))
            .filter(
                TransactionModel.user_id == current_user.id,
                TransactionModel.transaction_date < end_date,
            )
            .scalar()
        )

        earliest_contribution = (
            db.query(func.min(FinancialContributionModel.contribution_date))
            .join(
                FinancialGoalModel,
                FinancialContributionModel.goal_id == FinancialGoalModel.id,
            )
            .filter(
                FinancialGoalModel.user_id == current_user.id,
                FinancialContributionModel.contribution_date < end_date,
            )
            .scalar()
        )

        available_dates = [
            item
            for item in (earliest_transaction, earliest_contribution)
            if item is not None
        ]

        if available_dates:
            earliest = min(available_dates)
            start_index = earliest.year * 12 + earliest.month - 1
        else:
            # Sem histórico, mantém uma janela inicial útil de seis meses.
            start_index = end_index - 5
    else:
        number_of_months = int(period)
        start_index = end_index - number_of_months + 1

    start_year = start_index // 12
    start_month = start_index % 12 + 1
    start_date = date(start_year, start_month, 1)

    month_names = (
        "Jan", "Fev", "Mar", "Abr", "Mai", "Jun",
        "Jul", "Ago", "Set", "Out", "Nov", "Dez",
    )

    # Inicializa cada mês com zero para preservar os intervalos sem registros.
    totals_by_month = {}

    for month_index in range(start_index, end_index + 1):
        item_year = month_index // 12
        item_month = month_index % 12 + 1

        totals_by_month[(item_year, item_month)] = {
            "year": item_year,
            "month": item_month,
            "label": f"{month_names[item_month - 1]}/{str(item_year)[-2:]}",
            "total_receitas": Decimal("0.00"),
            "total_despesas": Decimal("0.00"),
            "total_aportes": Decimal("0.00"),
        }

    transactions = (
        db.query(
            TransactionModel.type,
            TransactionModel.transaction_date,
            TransactionModel.amount,
        )
        .filter(
            TransactionModel.user_id == current_user.id,
            TransactionModel.transaction_date >= start_date,
            TransactionModel.transaction_date < end_date,
        )
        .all()
    )

    for transaction_type, transaction_date, amount in transactions:
        month_data = totals_by_month[
            (transaction_date.year, transaction_date.month)
        ]

        if transaction_type == "receita":
            month_data["total_receitas"] += amount
        elif transaction_type == "despesa":
            month_data["total_despesas"] += amount

    contributions = (
        db.query(
            FinancialContributionModel.contribution_date,
            FinancialContributionModel.amount,
        )
        .join(
            FinancialGoalModel,
            FinancialContributionModel.goal_id == FinancialGoalModel.id,
        )
        .filter(
            FinancialGoalModel.user_id == current_user.id,
            FinancialContributionModel.contribution_date >= start_date,
            FinancialContributionModel.contribution_date < end_date,
        )
        .all()
    )

    for contribution_date, amount in contributions:
        month_data = totals_by_month[
            (contribution_date.year, contribution_date.month)
        ]
        month_data["total_aportes"] += amount

    result = []

    for item in totals_by_month.values():
        item["saldo"] = (
            item["total_receitas"]
            - item["total_despesas"]
            - item["total_aportes"]
        )
        result.append(item)

    return result
