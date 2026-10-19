import re
from datetime import date
from decimal import Decimal, InvalidOperation

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import TransactionModel, WhatsAppMessageModel

AMOUNT_PATTERN = r"(?:\d{1,3}(?:\.\d{3})+|\d+)(?:,\d{1,2}|\.\d{1,2})?"

MESSAGE_PATTERN = re.compile(
    rf"^\s*"
    rf"(?P<verb>gastei|paguei|comprei|despesa|recebi|ganhei|receita)"
    rf"\s+(?:r\$\s*)?"
    rf"(?P<amount>{AMOUNT_PATTERN})"
    rf"\s+(?P<description>.+?)\s*$",
    re.IGNORECASE,
)


EXPENSE_VERBS = {"gastei", "paguei", "comprei", "despesa"}
INCOME_VERBS = {"recebi", "ganhei", "receita"}


def _parse_amount(value: str) -> Decimal:
    if "," in value:
        normalized = value.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(?:\.\d{3})+", value):
        normalized = value.replace(".", "")
    else:
        normalized = value

    try:
        amount = Decimal(normalized)
    except InvalidOperation as exc:
        raise ValueError("Valor financeiro inválido.") from exc

    if not amount.is_finite() or amount <= 0:
        raise ValueError("O valor deve ser maior que zero.")

    if amount.as_tuple().exponent < -2:
        raise ValueError("O valor pode ter no máximo duas casas decimais.")

    if amount >= Decimal(10000000000):
        raise ValueError("O valor excede o limite permitido.")

    return amount


def _infer_category(description: str, transaction_type: str) -> str:
    normalized = description.casefold()

    if transaction_type == "receita":
        if any(word in normalized for word in ("salário", "salario")):
            return "Salário"
        if "freelance" in normalized:
            return "Freelance"
        return "Outros"

    categories = {
        "Alimentação": (
            "almoço",
            "almoco",
            "jantar",
            "lanche",
            "restaurante",
            "mercado",
            "supermercado",
            "comida",
            "café",
            "cafe",
        ),
        "Transporte": (
            "uber",
            "ônibus",
            "onibus",
            "gasolina",
            "combustível",
            "combustivel",
            "metrô",
            "metro",
            "transporte",
        ),
        "Saúde": (
            "farmácia",
            "farmacia",
            "remédio",
            "remedio",
            "médico",
            "medico",
            "consulta",
        ),
        "Moradia": (
            "aluguel",
            "energia",
            "água",
            "agua",
            "luz",
            "internet",
        ),
        "Lazer": ("cinema", "show", "viagem", "jogo"),
        "Educação": (
            "curso",
            "livro",
            "faculdade",
            "escola",
            "treinamento",
        ),
    }

    for category, keywords in categories.items():
        if any(word in normalized for word in keywords):
            return category

    return "Outros"


def parse_transaction_message(text: str) -> dict | None:
    """Interpreta uma mensagem financeira explícita, sem gravar no banco."""
    if not text or not text.strip():
        return None

    match = MESSAGE_PATTERN.fullmatch(text)
    if not match:
        return None

    verb = match.group("verb").casefold()
    description = match.group("description").strip()

    description = re.sub(
        r"^(?:no|na|nos|nas|em|com|de|do|da|dos|das|por|para)\s+",
        "",
        description,
        flags=re.IGNORECASE,
    ).strip(" .,!?:;-")

    if not description or len(description) > 200:
        return None

    try:
        amount = _parse_amount(match.group("amount"))
    except ValueError:
        return None

    if verb in EXPENSE_VERBS:
        transaction_type = "despesa"
    elif verb in INCOME_VERBS:
        transaction_type = "receita"
    else:
        return None

    return {
        "type": transaction_type,
        "description": description,
        "amount": amount,
        "category": _infer_category(description, transaction_type),
    }


def process_incoming_message(
    db: Session,
    *,
    user_id: str,
    message_id: str,
    sender: str,
    message_type: str,
    text: str | None,
) -> dict:
    """Registra uma mensagem recebida e cria uma transação se reconhecida."""
    if not message_id or not message_id.strip():
        raise ValueError("O identificador da mensagem é obrigatório.")

    if not sender or not sender.strip():
        raise ValueError("O remetente da mensagem é obrigatório.")

    if not user_id or not user_id.strip():
        raise ValueError("O usuário da mensagem é obrigatório.")

    # Evita processar novamente uma mensagem já registrada.
    existing = db.get(WhatsAppMessageModel, message_id)

    if existing is not None:
        if existing.user_id != user_id:
            return {
                "duplicate": True,
                "status": "ignored",
                "transaction": None,
            }

        transaction = (
            db.get(TransactionModel, existing.transaction_id)
            if existing.transaction_id
            else None
        )

        return {
            "duplicate": True,
            "status": existing.status,
            "transaction": transaction,
        }

    message_text = text if message_type == "text" else None

    parsed = parse_transaction_message(message_text) if message_text else None

    record = WhatsAppMessageModel(
        user_id=user_id,
        message_id=message_id,
        sender=sender,
        message_type=message_type,
        message_text=message_text,
        status="processed" if parsed else "ignored",
    )

    transaction = None

    if parsed:
        transaction = TransactionModel(
            user_id=user_id,
            type=parsed["type"],
            description=parsed["description"],
            amount=parsed["amount"],
            category=parsed["category"],
            transaction_date=date.today(),
        )

        db.add(transaction)
        db.flush()

        record.transaction_id = transaction.id

    db.add(record)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()

        # Uma entrega simultânea da mesma mensagem pode ter sido
        # registrada por outra requisição.
        existing = db.get(WhatsAppMessageModel, message_id)

        if existing is not None:
            if existing.user_id != user_id:
                return {
                    "duplicate": True,
                    "status": "ignored",
                    "transaction": None,
                }

            transaction = (
                db.get(TransactionModel, existing.transaction_id)
                if existing.transaction_id
                else None
            )

            return {
                "duplicate": True,
                "status": existing.status,
                "transaction": transaction,
            }

        raise

    db.refresh(record)

    return {
        "duplicate": False,
        "status": record.status,
        "transaction": transaction,
    }
