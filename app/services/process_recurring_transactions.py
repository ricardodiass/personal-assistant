import argparse
from datetime import date

from app.api.routes.recurring_transactions import process_due_recurrences
from app.core.database import SessionLocal
from app.models import RecurringTransactionModel


def main():
    parser = argparse.ArgumentParser(
        description="Processa movimentações financeiras recorrentes."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Apenas consulta recorrências vencidas, sem gerar movimentações.",
    )
    args = parser.parse_args()

    today = date.today()

    with SessionLocal() as db:
        if args.dry_run:
            due_count = (
                db.query(RecurringTransactionModel)
                .filter(
                    RecurringTransactionModel.active.is_(True),
                    RecurringTransactionModel.next_run_date <= today,
                )
                .count()
            )

            print(f"Data de referência: {today}")
            print(f"Recorrências vencidas: {due_count}")
            print("Modo de teste: nenhuma movimentação foi criada.")
            return

        result = process_due_recurrences(
            as_of=today,
            recurrence_id=None,
            db=db,
        )

    print(f"Data de processamento: {result['processed_date']}")
    print(
        "Recorrências processadas: "
        f"{result['recurrences_processed']}"
    )
    print(
        "Movimentações criadas: "
        f"{result['transactions_created']}"
    )


if __name__ == "__main__":
    main()
