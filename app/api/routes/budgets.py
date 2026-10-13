from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import BudgetModel, TransactionModel


router = APIRouter(
    prefix="/budgets",
    tags=["Orçamentos mensais"],
)


class BudgetCreate(BaseModel):
    category: str = Field(min_length=1, max_length=50)
    year: int = Field(ge=2000, le=2100)
    month: int = Field(ge=1, le=12)
    monthly_limit: Decimal = Field(
        gt=0,
        max_digits=12,
        decimal_places=2,
    )


class BudgetResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    category: str
    year: int
    month: int
    monthly_limit: Decimal


class BudgetStatusResponse(BudgetResponse):
    total_despesas: Decimal
    valor_restante: Decimal
    percentual_utilizado: Decimal
    status: Literal[
        "normal",
        "alerta",
        "limite_atingido",
        "limite_ultrapassado",
    ]


def calculate_budget_status(
    monthly_limit: Decimal,
    total_despesas: Decimal,
) -> dict:
    percentual = (
        total_despesas / monthly_limit * Decimal("100")
    ).quantize(Decimal("0.01"))

    if total_despesas > monthly_limit:
        status = "limite_ultrapassado"
    elif total_despesas == monthly_limit:
        status = "limite_atingido"
    elif percentual >= Decimal("80"):
        status = "alerta"
    else:
        status = "normal"

    return {
        "total_despesas": total_despesas,
        "valor_restante": monthly_limit - total_despesas,
        "percentual_utilizado": percentual,
        "status": status,
    }


@router.post("/", response_model=BudgetResponse, status_code=201)
def create_budget(
    data: BudgetCreate,
    db: Session = Depends(get_db),
):
    existing = (
        db.query(BudgetModel)
        .filter(
            BudgetModel.category == data.category,
            BudgetModel.year == data.year,
            BudgetModel.month == data.month,
        )
        .first()
    )

    if existing:
        raise HTTPException(
            status_code=409,
            detail="Já existe um orçamento para essa categoria nesse mês.",
        )

    budget = BudgetModel(**data.model_dump())

    db.add(budget)
    db.commit()
    db.refresh(budget)

    return budget


@router.get("/", response_model=list[BudgetStatusResponse])
def list_budgets(
    year: int = Query(..., ge=2000, le=2100),
    month: int = Query(..., ge=1, le=12),
    db: Session = Depends(get_db),
):
    start_date = date(year, month, 1)

    if month == 12:
        end_date = date(year + 1, 1, 1)
    else:
        end_date = date(year, month + 1, 1)

    budgets = (
        db.query(BudgetModel)
        .filter(
            BudgetModel.year == year,
            BudgetModel.month == month,
        )
        .order_by(BudgetModel.category.asc())
        .all()
    )

    results = []

    for budget in budgets:
        total_despesas = (
            db.query(func.sum(TransactionModel.amount))
            .filter(
                TransactionModel.type == "despesa",
                TransactionModel.category == budget.category,
                TransactionModel.transaction_date >= start_date,
                TransactionModel.transaction_date < end_date,
            )
            .scalar()
        )

        total_despesas = total_despesas or Decimal("0.00")

        status_data = calculate_budget_status(
            budget.monthly_limit,
            total_despesas,
        )

        results.append(
            {
                "id": budget.id,
                "category": budget.category,
                "year": budget.year,
                "month": budget.month,
                "monthly_limit": budget.monthly_limit,
                **status_data,
            }
        )

    return results
