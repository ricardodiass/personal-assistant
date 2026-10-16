from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import delete

from app.core.database import SessionLocal
from app.models import TransactionModel, WhatsAppMessageModel
from app.services.whatsapp_transactions import process_incoming_message

from app.services.whatsapp_transactions import parse_transaction_message


@pytest.mark.parametrize(
    ("message", "expected_type", "expected_amount", "expected_category"),
    [
        (
            "Gastei 35,90 no almoço",
            "despesa",
            Decimal("35.90"),
            "Alimentação",
        ),
        (
            "Paguei 1.250,50 no mercado",
            "despesa",
            Decimal("1250.50"),
            "Alimentação",
        ),
        (
            "Recebi 200,00 de freelance",
            "receita",
            Decimal("200.00"),
            "Freelance",
        ),
        (
            "Gastei R$ 25,50 no Uber",
            "despesa",
            Decimal("25.50"),
            "Transporte",
        ),
    ],
)
def test_parse_valid_transaction_message(
    message,
    expected_type,
    expected_amount,
    expected_category,
):
    result = parse_transaction_message(message)

    assert result is not None
    assert result["type"] == expected_type
    assert result["amount"] == expected_amount
    assert result["category"] == expected_category
    assert result["description"]


@pytest.mark.parametrize(
    "message",
    [
        "",
        "   ",
        "Olá, tudo bem?",
        "Gastei abc no almoço",
        "Gastei 0,00 no almoço",
        "Gastei -10,00 no almoço",
        "Gastei 10,999 no almoço",
        "Gastei 35,90",
    ],
)
def test_parse_rejects_unrecognized_or_invalid_message(message):
    assert parse_transaction_message(message) is None


def test_parse_expense_with_unrecognized_category():
    result = parse_transaction_message("Gastei 80,00 em um presente")

    assert result is not None
    assert result["type"] == "despesa"
    assert result["amount"] == Decimal("80.00")
    assert result["category"] == "Outros"



@pytest.fixture
def created_whatsapp_message_ids():
    message_ids = []

    yield message_ids

    if message_ids:
        with SessionLocal() as db:
            messages = (
                db.query(WhatsAppMessageModel)
                .filter(
                    WhatsAppMessageModel.message_id.in_(message_ids)
                )
                .all()
            )
            transaction_ids = [
                message.transaction_id
                for message in messages
                if message.transaction_id
            ]

            db.execute(
                delete(WhatsAppMessageModel).where(
                    WhatsAppMessageModel.message_id.in_(message_ids)
                )
            )
            db.commit()

            if transaction_ids:
                db.execute(
                    delete(TransactionModel).where(
                        TransactionModel.id.in_(transaction_ids)
                    )
                )
                db.commit()


def test_process_incoming_message_creates_transaction(
    created_whatsapp_message_ids,
):
    message_id = f"wamid.test-{uuid4()}"
    created_whatsapp_message_ids.append(message_id)

    with SessionLocal() as db:
        result = process_incoming_message(
            db,
            user_id="default",
            message_id=message_id,
            sender="5511999999999",
            message_type="text",
            text="Gastei 35,90 no almoço",
        )

        assert result["duplicate"] is False
        assert result["status"] == "processed"
        assert result["transaction"] is not None
        assert result["transaction"].type == "despesa"
        assert result["transaction"].description == "almoço"
        assert result["transaction"].amount == Decimal("35.90")
        assert result["transaction"].category == "Alimentação"


def test_process_incoming_message_ignores_regular_text(
    created_whatsapp_message_ids,
):
    message_id = f"wamid.test-{uuid4()}"
    created_whatsapp_message_ids.append(message_id)

    with SessionLocal() as db:
        result = process_incoming_message(
            db,
            user_id="default",
            message_id=message_id,
            sender="5511999999999",
            message_type="text",
            text="Olá, assistente!",
        )

        assert result["duplicate"] is False
        assert result["status"] == "ignored"
        assert result["transaction"] is None

        saved_message = db.get(WhatsAppMessageModel, message_id)
        assert saved_message is not None
        assert saved_message.status == "ignored"


def test_process_incoming_message_does_not_duplicate_transaction(
    created_whatsapp_message_ids,
):
    message_id = f"wamid.test-{uuid4()}"
    created_whatsapp_message_ids.append(message_id)

    with SessionLocal() as db:
        first_result = process_incoming_message(
            db,
            user_id="default",
            message_id=message_id,
            sender="5511999999999",
            message_type="text",
            text="Gastei 42,00 no cinema",
        )

        second_result = process_incoming_message(
            db,
            user_id="default",
            message_id=message_id,
            sender="5511999999999",
            message_type="text",
            text="Gastei 42,00 no cinema",
        )

        assert first_result["duplicate"] is False
        assert second_result["duplicate"] is True
        assert second_result["status"] == "processed"
        assert second_result["transaction"] is not None
        assert (
            second_result["transaction"].id
            == first_result["transaction"].id
        )

        count = (
            db.query(TransactionModel)
            .filter(
                TransactionModel.id
                == first_result["transaction"].id
            )
            .count()
        )
        assert count == 1
