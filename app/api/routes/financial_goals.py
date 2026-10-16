from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.core.database import get_db
from app.models import (
    FinancialContributionModel,
    FinancialGoalModel,
    UserModel,
)


router = APIRouter(
    prefix="/financial-goals",
    tags=["Metas financeiras"],
)

GoalType = Literal[
    "reserva_emergencia",
    "investimento",
    "compra",
    "viagem",
    "outro",
]


class FinancialGoalCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    goal_type: GoalType = "outro"
    target_amount: Decimal = Field(
        gt=0,
        max_digits=12,
        decimal_places=2,
    )
    target_date: date | None = None


class FinancialGoalUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    goal_type: GoalType = "outro"
    target_amount: Decimal = Field(
        gt=0,
        max_digits=12,
        decimal_places=2,
    )
    target_date: date | None = None


class FinancialContributionCreate(BaseModel):
    amount: Decimal = Field(
        gt=0,
        max_digits=12,
        decimal_places=2,
    )
    contribution_date: date = Field(default_factory=date.today)
    notes: str | None = Field(default=None, max_length=200)


class FinancialContributionUpdate(BaseModel):
    amount: Decimal = Field(
        gt=0,
        max_digits=12,
        decimal_places=2,
    )
    contribution_date: date
    notes: str | None = Field(default=None, max_length=200)


class FinancialContributionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    goal_id: str
    amount: Decimal
    contribution_date: date
    notes: str | None
    created_at: object


class FinancialGoalResponse(BaseModel):
    id: str
    name: str
    goal_type: GoalType
    target_amount: Decimal
    target_date: date | None
    total_contributed: Decimal
    amount_remaining: Decimal
    progress_percent: Decimal
    created_at: object


def get_total_contributed(db: Session, goal_id: str) -> Decimal:
    total = (
        db.query(func.sum(FinancialContributionModel.amount))
        .filter(FinancialContributionModel.goal_id == goal_id)
        .scalar()
    )
    return total or Decimal("0.00")


def serialize_goal(
    db: Session,
    goal: FinancialGoalModel,
) -> dict:
    total = get_total_contributed(db, goal.id)
    remaining = max(goal.target_amount - total, Decimal("0.00"))
    progress = min(
        (total / goal.target_amount * Decimal("100")).quantize(
            Decimal("0.01")
        ),
        Decimal("100.00"),
    )

    return {
        "id": goal.id,
        "name": goal.name,
        "goal_type": goal.goal_type,
        "target_amount": goal.target_amount,
        "target_date": goal.target_date,
        "total_contributed": total,
        "amount_remaining": remaining,
        "progress_percent": progress,
        "created_at": goal.created_at,
    }


@router.post("", response_model=FinancialGoalResponse, status_code=201)
def create_financial_goal(
    data: FinancialGoalCreate,
    current_user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    goal = FinancialGoalModel(
        user_id=current_user.id,
        **data.model_dump(),
    )
    db.add(goal)
    db.commit()
    db.refresh(goal)

    return serialize_goal(db, goal)


@router.get("", response_model=list[FinancialGoalResponse])
def list_financial_goals(
    current_user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    goals = (
        db.query(FinancialGoalModel)
        .filter(FinancialGoalModel.user_id == current_user.id)
        .order_by(FinancialGoalModel.created_at.desc())
        .all()
    )
    return [serialize_goal(db, goal) for goal in goals]


@router.get("/{goal_id}", response_model=FinancialGoalResponse)
def get_financial_goal(
    goal_id: str,
    current_user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    goal = (
        db.query(FinancialGoalModel)
        .filter(
            FinancialGoalModel.id == goal_id,
            FinancialGoalModel.user_id == current_user.id,
        )
        .first()
    )

    if goal is None:
        raise HTTPException(status_code=404, detail="Meta não encontrada.")

    return serialize_goal(db, goal)


@router.put("/{goal_id}", response_model=FinancialGoalResponse)
def update_financial_goal(
    goal_id: str,
    data: FinancialGoalUpdate,
    current_user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    goal = (
        db.query(FinancialGoalModel)
        .filter(
            FinancialGoalModel.id == goal_id,
            FinancialGoalModel.user_id == current_user.id,
        )
        .first()
    )

    if goal is None:
        raise HTTPException(status_code=404, detail="Meta não encontrada.")

    for field, value in data.model_dump().items():
        setattr(goal, field, value)

    db.commit()
    db.refresh(goal)

    return serialize_goal(db, goal)


@router.delete("/{goal_id}", status_code=204)
def delete_financial_goal(
    goal_id: str,
    current_user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    goal = (
        db.query(FinancialGoalModel)
        .filter(
            FinancialGoalModel.id == goal_id,
            FinancialGoalModel.user_id == current_user.id,
        )
        .first()
    )

    if goal is None:
        raise HTTPException(status_code=404, detail="Meta não encontrada.")

    db.delete(goal)
    db.commit()
    return Response(status_code=204)


@router.post(
    "/{goal_id}/contributions",
    response_model=FinancialContributionResponse,
    status_code=201,
)
def create_financial_contribution(
    goal_id: str,
    data: FinancialContributionCreate,
    current_user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    goal = (
        db.query(FinancialGoalModel)
        .filter(
            FinancialGoalModel.id == goal_id,
            FinancialGoalModel.user_id == current_user.id,
        )
        .first()
    )

    if goal is None:
        raise HTTPException(status_code=404, detail="Meta não encontrada.")

    contribution = FinancialContributionModel(
        goal_id=goal_id,
        **data.model_dump(),
    )
    db.add(contribution)
    db.commit()
    db.refresh(contribution)

    return contribution


@router.put(
    "/contributions/{contribution_id}",
    response_model=FinancialContributionResponse,
)
def update_financial_contribution(
    contribution_id: str,
    data: FinancialContributionUpdate,
    current_user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    contribution = (
        db.query(FinancialContributionModel)
        .join(
            FinancialGoalModel,
            FinancialContributionModel.goal_id == FinancialGoalModel.id,
        )
        .filter(
            FinancialContributionModel.id == contribution_id,
            FinancialGoalModel.user_id == current_user.id,
        )
        .first()
    )

    if contribution is None:
        raise HTTPException(status_code=404, detail="Aporte não encontrado.")

    for field, value in data.model_dump().items():
        setattr(contribution, field, value)

    db.commit()
    db.refresh(contribution)

    return contribution


@router.delete(
    "/contributions/{contribution_id}",
    status_code=204,
)
def delete_financial_contribution(
    contribution_id: str,
    current_user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    contribution = (
        db.query(FinancialContributionModel)
        .join(
            FinancialGoalModel,
            FinancialContributionModel.goal_id == FinancialGoalModel.id,
        )
        .filter(
            FinancialContributionModel.id == contribution_id,
            FinancialGoalModel.user_id == current_user.id,
        )
        .first()
    )

    if contribution is None:
        raise HTTPException(status_code=404, detail="Aporte não encontrado.")

    db.delete(contribution)
    db.commit()
    return Response(status_code=204)


@router.get(
    "/{goal_id}/contributions",
    response_model=list[FinancialContributionResponse],
)
def list_financial_contributions(
    goal_id: str,
    current_user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    goal = (
        db.query(FinancialGoalModel)
        .filter(
            FinancialGoalModel.id == goal_id,
            FinancialGoalModel.user_id == current_user.id,
        )
        .first()
    )

    if goal is None:
        raise HTTPException(status_code=404, detail="Meta não encontrada.")

    return (
        db.query(FinancialContributionModel)
        .filter(FinancialContributionModel.goal_id == goal_id)
        .order_by(
            FinancialContributionModel.contribution_date.desc(),
            FinancialContributionModel.created_at.desc(),
        )
        .all()
    )
