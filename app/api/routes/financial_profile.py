from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.core.database import get_db
from app.models import FinancialProfileModel, TransactionModel, UserModel
from app.services.investment_recommendation import (
    calculate_investment_recommendation,
)


router = APIRouter(
    prefix="/financial-profile",
    tags=["Perfil financeiro"],
)

class FinancialProfileUpdate(BaseModel):
    emergency_reserve_balance: Decimal = Field(
        default=Decimal("0.00"),
        ge=0,
        max_digits=12,
        decimal_places=2,
    )
    high_interest_debt_balance: Decimal = Field(
        default=Decimal("0.00"),
        ge=0,
        max_digits=12,
        decimal_places=2,
    )
    upcoming_commitments: Decimal = Field(
        default=Decimal("0.00"),
        ge=0,
        max_digits=12,
        decimal_places=2,
    )
    reserve_months: int = Field(default=6, ge=3, le=12)
    investment_rate_percent: Decimal = Field(
        default=Decimal("20.00"),
        ge=0,
        le=100,
        max_digits=5,
        decimal_places=2,
    )


class FinancialProfileResponse(FinancialProfileUpdate):
    model_config = ConfigDict(from_attributes=True)

    id: str


class InvestmentRecommendationResponse(BaseModel):
    year: int
    month: int
    total_receitas_mes: Decimal
    total_despesas_mes: Decimal
    saldo_mes: Decimal
    compromissos_futuros: Decimal
    margem_apos_compromissos: Decimal
    meses_com_movimentacoes: int
    media_mensal_despesas: Decimal | None
    media_mensal_saldo: Decimal | None
    reserva_atual: Decimal
    meta_reserva: Decimal | None
    falta_para_meta_reserva: Decimal | None
    aporte_sugerido_para_reserva: Decimal
    dividas_com_juros_elevados: Decimal
    percentual_configurado: Decimal
    investimento_sugerido: Decimal
    status: Literal[
        "prioritize_debt",
        "insufficient_history",
        "build_reserve",
        "no_monthly_surplus",
        "no_sustainable_surplus",
        "potential_investment",
        "no_available_margin",
    ]
    recomendacao: str
    observacao: str


def get_or_create_profile(
    db: Session,
    user_id: str,
) -> FinancialProfileModel:
    profile = (
        db.query(FinancialProfileModel)
        .filter(FinancialProfileModel.user_id == user_id)
        .first()
    )

    if profile is None:
        profile = FinancialProfileModel(
            id=user_id,
            user_id=user_id,
            emergency_reserve_balance=Decimal("0.00"),
            high_interest_debt_balance=Decimal("0.00"),
            upcoming_commitments=Decimal("0.00"),
            reserve_months=6,
            investment_rate_percent=Decimal("20.00"),
        )
        db.add(profile)
        db.commit()
        db.refresh(profile)

    return profile


@router.get("", response_model=FinancialProfileResponse)
def read_financial_profile(
    current_user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_or_create_profile(db, current_user.id)


@router.put("", response_model=FinancialProfileResponse)
def update_financial_profile(
    data: FinancialProfileUpdate,
    current_user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = get_or_create_profile(db, current_user.id)

    for field, value in data.model_dump().items():
        setattr(profile, field, value)

    db.commit()
    db.refresh(profile)

    return profile


@router.get(
    "/recommendation",
    response_model=InvestmentRecommendationResponse,
)
def read_investment_recommendation(
    year: int = Query(..., ge=2000, le=2100),
    month: int = Query(..., ge=1, le=12),
    current_user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Inclui o mês selecionado e os cinco meses anteriores.
    end_date = (
        date(year + 1, 1, 1)
        if month == 12
        else date(year, month + 1, 1)
    )

    start_index = year * 12 + month - 1 - 5
    start_year = start_index // 12
    start_month = start_index % 12 + 1
    start_date = date(start_year, start_month, 1)

    totals_by_month = {}

    for offset in range(6):
        month_index = start_year * 12 + start_month - 1 + offset
        item_year = month_index // 12
        item_month = month_index % 12 + 1

        totals_by_month[(item_year, item_month)] = {
            "total_receitas": Decimal("0.00"),
            "total_despesas": Decimal("0.00"),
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

    history = []

    for (item_year, item_month), totals in totals_by_month.items():
        history.append(
            {
                "year": item_year,
                "month": item_month,
                "total_receitas": totals["total_receitas"],
                "total_despesas": totals["total_despesas"],
                "saldo": (
                    totals["total_receitas"]
                    - totals["total_despesas"]
                ),
            }
        )

    selected_month = totals_by_month[(year, month)]
    current_income = selected_month["total_receitas"]
    current_expenses = selected_month["total_despesas"]
    current_balance = current_income - current_expenses

    profile = get_or_create_profile(db, current_user.id)

    recommendation = calculate_investment_recommendation(
        current_income=current_income,
        current_expenses=current_expenses,
        current_balance=current_balance,
        history=history,
        emergency_reserve_balance=profile.emergency_reserve_balance,
        high_interest_debt_balance=profile.high_interest_debt_balance,
        upcoming_commitments=profile.upcoming_commitments,
        reserve_months=profile.reserve_months,
        investment_rate_percent=profile.investment_rate_percent,
    )

    return {
        "year": year,
        "month": month,
        **recommendation,
    }
