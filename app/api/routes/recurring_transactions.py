from calendar import monthrange
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import RecurringTransactionModel, TransactionModel


router = APIRouter(
    prefix="/recurring-transactions",
    tags=["Movimentações recorrentes"],
)

TransactionType = Literal["receita", "despesa"]
Frequency = Literal["diaria", "semanal", "mensal", "anual"]


class RecurringTransactionCreate(BaseModel):
    type: TransactionType
    description: str = Field(min_length=1, max_length=200)
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    category: str = Field(min_length=1, max_length=50)
    frequency: Frequency
    start_date: date
    end_date: date | None = None

    @model_validator(mode="after")
    def validate_dates(self):
        if self.end_date is not None and self.end_date < self.start_date:
            raise ValueError(
                "A data final não pode ser anterior à data inicial."
            )
        return self


class RecurringTransactionUpdate(BaseModel):
    type: TransactionType | None = None
    description: str | None = Field(
        default=None, min_length=1, max_length=200
    )
    amount: Decimal | None = Field(
        default=None, gt=0, max_digits=12, decimal_places=2
    )
    category: str | None = Field(
        default=None, min_length=1, max_length=50
    )
    frequency: Frequency | None = None
    end_date: date | None = None
    active: bool | None = None

    @model_validator(mode="after")
    def validate_update(self):
        if not self.model_fields_set:
            raise ValueError("Informe pelo menos um campo para atualizar.")

        for field in self.model_fields_set:
            if field != "end_date" and getattr(self, field) is None:
                raise ValueError("Os campos enviados não podem ser nulos.")

        return self


class RecurringTransactionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    type: TransactionType
    description: str
    amount: Decimal
    category: str
    frequency: Frequency
    start_date: date
    next_run_date: date
    end_date: date | None
    active: bool
    created_at: datetime


class ProcessDueResponse(BaseModel):
    processed_date: date
    recurrences_processed: int
    transactions_created: int


def next_occurrence(
    current_date: date,
    frequency: Frequency,
    anchor_date: date,
) -> date:
    """Calcula a próxima ocorrência sem perder o dia original do mês."""
    if frequency == "diaria":
        return current_date + timedelta(days=1)

    if frequency == "semanal":
        return current_date + timedelta(weeks=1)

    if frequency == "mensal":
        if current_date.month == 12:
            year = current_date.year + 1
            month = 1
        else:
            year = current_date.year
            month = current_date.month + 1

        day = min(anchor_date.day, monthrange(year, month)[1])
        return date(year, month, day)

    year = current_date.year + 1
    day = min(
        anchor_date.day,
        monthrange(year, anchor_date.month)[1],
    )
    return date(year, anchor_date.month, day)


@router.post(
    "/",
    response_model=RecurringTransactionResponse,
    status_code=201,
)
def create_recurring_transaction(
    data: RecurringTransactionCreate,
    db: Session = Depends(get_db),
):
    recurrence = RecurringTransactionModel(
        type=data.type,
        description=data.description.strip(),
        amount=data.amount,
        category=data.category.strip(),
        frequency=data.frequency,
        start_date=data.start_date,
        next_run_date=data.start_date,
        end_date=data.end_date,
    )

    db.add(recurrence)
    db.commit()
    db.refresh(recurrence)

    return recurrence


@router.get("/", response_model=list[RecurringTransactionResponse])
def list_recurring_transactions(
    active: bool | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(RecurringTransactionModel)

    if active is not None:
        query = query.filter(RecurringTransactionModel.active == active)

    return query.order_by(
        RecurringTransactionModel.next_run_date.asc(),
        RecurringTransactionModel.id.asc(),
    ).all()


@router.get(
    "/{recurrence_id}",
    response_model=RecurringTransactionResponse,
)
def get_recurring_transaction(
    recurrence_id: str,
    db: Session = Depends(get_db),
):
    recurrence = db.get(RecurringTransactionModel, recurrence_id)

    if recurrence is None:
        raise HTTPException(
            status_code=404,
            detail="Movimentação recorrente não encontrada.",
        )

    return recurrence


@router.patch(
    "/{recurrence_id}",
    response_model=RecurringTransactionResponse,
)
def update_recurring_transaction(
    recurrence_id: str,
    data: RecurringTransactionUpdate,
    db: Session = Depends(get_db),
):
    recurrence = db.get(RecurringTransactionModel, recurrence_id)

    if recurrence is None:
        raise HTTPException(
            status_code=404,
            detail="Movimentação recorrente não encontrada.",
        )

    changes = data.model_dump(exclude_unset=True)
    new_end_date = changes.get("end_date", recurrence.end_date)
    new_active = changes.get("active", recurrence.active)

    if (
        new_end_date is not None
        and new_end_date < recurrence.start_date
    ):
        raise HTTPException(
            status_code=422,
            detail="A data final não pode ser anterior à data inicial.",
        )

    if (
        new_active
        and new_end_date is not None
        and new_end_date < recurrence.next_run_date
    ):
        raise HTTPException(
            status_code=422,
            detail=(
                "A data final não pode ser anterior à próxima execução "
                "de uma recorrência ativa."
            ),
        )

    for field, value in changes.items():
        setattr(recurrence, field, value)

    db.commit()
    db.refresh(recurrence)

    return recurrence


@router.delete("/{recurrence_id}", status_code=204)
def delete_recurring_transaction(
    recurrence_id: str,
    db: Session = Depends(get_db),
):
    recurrence = db.get(RecurringTransactionModel, recurrence_id)

    if recurrence is None:
        raise HTTPException(
            status_code=404,
            detail="Movimentação recorrente não encontrada.",
        )

    # Mantém os lançamentos históricos e remove apenas o vínculo
    # com a programação que será excluída.
    db.query(TransactionModel).filter(
        TransactionModel.recurring_transaction_id == recurrence_id
    ).update(
        {
            "recurring_transaction_id": None,
            "recurrence_date": None,
        },
        synchronize_session=False,
    )

    db.delete(recurrence)
    db.commit()

    return Response(status_code=204)


@router.post(
    "/process-due",
    response_model=ProcessDueResponse,
)
def process_due_recurrences(
    as_of: date | None = None,
    recurrence_id: str | None = None,
    db: Session = Depends(get_db),
):
    """
    Processa todas as ocorrências vencidas até a data informada.
    A data pode ser fornecida para testes e processamento retroativo.
    """
    reference_date = as_of or date.today()

    query = db.query(RecurringTransactionModel).filter(
        RecurringTransactionModel.active.is_(True),
        RecurringTransactionModel.next_run_date <= reference_date,
    )

    if recurrence_id is not None:
        query = query.filter(
            RecurringTransactionModel.id == recurrence_id
        )

    recurrences = (
        query
        .order_by(RecurringTransactionModel.next_run_date.asc())
        .with_for_update()
        .all()
    )

    transactions_created = 0
    recurrences_processed = 0

    try:
        for recurrence in recurrences:
            recurrences_processed += 1

            while (
                recurrence.active
                and recurrence.next_run_date <= reference_date
            ):
                occurrence_date = recurrence.next_run_date

                if (
                    recurrence.end_date is not None
                    and occurrence_date > recurrence.end_date
                ):
                    recurrence.active = False
                    break

                existing = (
                    db.query(TransactionModel.id)
                    .filter(
                        TransactionModel.recurring_transaction_id
                        == recurrence.id,
                        TransactionModel.recurrence_date
                        == occurrence_date,
                    )
                    .first()
                )

                if existing is None:
                    transaction = TransactionModel(
                        type=recurrence.type,
                        description=recurrence.description,
                        amount=recurrence.amount,
                        category=recurrence.category,
                        transaction_date=occurrence_date,
                        recurring_transaction_id=recurrence.id,
                        recurrence_date=occurrence_date,
                    )
                    db.add(transaction)
                    transactions_created += 1

                following_date = next_occurrence(
                    occurrence_date,
                    recurrence.frequency,
                    recurrence.start_date,
                )
                recurrence.next_run_date = following_date

                if (
                    recurrence.end_date is not None
                    and following_date > recurrence.end_date
                ):
                    recurrence.active = False

        db.commit()

    except Exception:
        db.rollback()
        raise

    return {
        "processed_date": reference_date,
        "recurrences_processed": recurrences_processed,
        "transactions_created": transactions_created,
    }
