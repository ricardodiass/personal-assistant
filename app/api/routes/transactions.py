
from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import TransactionModel


router = APIRouter(
    prefix="/transactions",
    tags=["Transações financeiras"],
)


class TransactionCreate(BaseModel):
    type: Literal["receita", "despesa"]
    description: str = Field(min_length=1, max_length=200)
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    category: str = Field(min_length=1, max_length=50)
    transaction_date: date = Field(default_factory=date.today)


class TransactionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    type: Literal["receita", "despesa"]
    description: str
    amount: Decimal
    category: str
    transaction_date: date


@router.post("/", response_model=TransactionResponse, status_code=201)
def create_transaction(
    data: TransactionCreate,
    db: Session = Depends(get_db),
):
    transaction = TransactionModel(
        type=data.type,
        description=data.description,
        amount=data.amount,
        category=data.category,
        transaction_date=data.transaction_date,
    )

    db.add(transaction)
    db.commit()
    db.refresh(transaction)

    return transaction


@router.get("/", response_model=list[TransactionResponse])
def list_transactions(
    db: Session = Depends(get_db),
):
    return (
        db.query(TransactionModel)
        .order_by(
            TransactionModel.transaction_date.desc(),
            TransactionModel.id.desc(),
        )
        .all()
    )
