from calendar import monthrange
from datetime import date, timedelta
from typing import Literal

from sqlalchemy.orm import Session

from app.models import RecurringTransactionModel, TransactionModel


Frequency = Literal["diaria", "semanal", "mensal", "anual"]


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


def process_due_recurrences(
    *,
    as_of: date | None = None,
    recurrence_id: str | None = None,
    db: Session,
    user_id: str | None = None,
) -> dict:
    """
    Processa ocorrências vencidas.

    Quando user_id é informado, limita o processamento àquela conta.
    Sem user_id, destina-se exclusivamente ao serviço interno agendado.
    """
    reference_date = as_of or date.today()

    query = db.query(RecurringTransactionModel).filter(
        RecurringTransactionModel.active.is_(True),
        RecurringTransactionModel.next_run_date <= reference_date,
    )

    if user_id is not None:
        query = query.filter(RecurringTransactionModel.user_id == user_id)

    if recurrence_id is not None:
        query = query.filter(RecurringTransactionModel.id == recurrence_id)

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
                        TransactionModel.recurring_transaction_id == recurrence.id,
                        TransactionModel.recurrence_date == occurrence_date,
                    )
                    .first()
                )

                if existing is None:
                    transaction = TransactionModel(
                        user_id=recurrence.user_id,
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
