import hashlib
import hmac
import logging
import re

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.settings import settings
from app.models import UserModel
from app.services.whatsapp import (
    WhatsAppAPIError,
    WhatsAppConfigurationError,
    send_text_message,
)
from app.services.whatsapp_queries import (
    build_financial_query_reply,
    parse_financial_query,
)
from app.services.whatsapp_transactions import process_incoming_message

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/webhook", tags=["WhatsApp"])


def is_valid_signature(payload: bytes, signature: str | None) -> bool:
    app_secret = settings.whatsapp_app_secret

    if not app_secret or not signature:
        return False

    expected_signature = (
        "sha256="
        + hmac.new(
            app_secret.encode("utf-8"),
            payload,
            hashlib.sha256,
        ).hexdigest()
    )

    return hmac.compare_digest(expected_signature, signature)


def normalize_phone(number: str) -> str:
    """Mantém somente os dígitos de um número telefônico."""
    return re.sub(r"\D", "", number)


def is_authorized_sender(sender: str) -> bool:
    configured_senders = settings.whatsapp_allowed_senders.split(",")

    allowed = {
        normalize_phone(item) for item in configured_senders if normalize_phone(item)
    }

    normalized_sender = normalize_phone(sender)
    return bool(normalized_sender and normalized_sender in allowed)


def resolve_user_for_sender(db: Session, sender: str) -> UserModel | None:
    """Localiza um único usuário ativo cadastrado para o telefone."""
    normalized_sender = normalize_phone(sender)

    if not normalized_sender:
        return None

    users = (
        db.query(UserModel)
        .filter(
            UserModel.is_active.is_(True),
            UserModel.whatsapp_number.is_not(None),
        )
        .all()
    )

    matches = [
        user
        for user in users
        if normalize_phone(user.whatsapp_number or "") == normalized_sender
    ]

    # Não escolher arbitrariamente caso existam números duplicados
    # com formatos diferentes no banco.
    return matches[0] if len(matches) == 1 else None


def build_auto_reply(
    result: dict,
    text: str | None = None,
) -> str:
    transaction = result.get("transaction")

    if result["status"] == "processed" and transaction is not None:
        amount = f"{transaction.amount:,.2f}"
        amount = amount.replace(",", "X").replace(".", ",").replace("X", ".")

        transaction_type = (
            "Receita" if transaction.type == "receita" else "Despesa"
        )

        return (
            "✅ Movimentação registrada!\n"
            f"Tipo: {transaction_type}\n"
            f"Descrição: {transaction.description}\n"
            f"Valor: R$ {amount}\n"
            f"Categoria: {transaction.category}"
        )

    normalized_text = re.sub(
        r"[^\w\s]",
        "",
        (text or "").casefold(),
    )
    normalized_text = re.sub(r"\s+", " ", normalized_text).strip()

    if normalized_text in {"oi", "olá", "ola", "oie", "opa"}:
        return (
            "Olá! 👋 Sou seu assistente financeiro. "
            "Posso ajudar a registrar receitas e despesas ou consultar "
            "suas finanças. Envie *ajuda* para ver os comandos."
        )

    if normalized_text in {"bom dia", "boa tarde", "boa noite"}:
        greeting = normalized_text.capitalize()
        return f"{greeting}! 😊 Como posso ajudar com suas finanças hoje?"

    if normalized_text in {
        "obrigado",
        "obrigada",
        "muito obrigado",
        "muito obrigada",
        "valeu",
    }:
        return "Por nada! 😊 Estou por aqui para ajudar com suas finanças."

    if normalized_text in {
        "ajuda",
        "menu",
        "comandos",
        "o que você faz",
        "o que voce faz",
    }:
        return (
            "Posso ajudar com suas finanças! 💰\n\n"
            "• Registrar despesa: Gastei 35,90 no almoço\n"
            "• Registrar receita: Recebi 200,00 de freelance\n"
            "• Consultar saldo: saldo\n"
            "• Ver gastos do mês: gastos do mês\n"
            "• Ver gastos de hoje: gastos de hoje\n"
            "• Consultar despesas por categoria: gastos com alimentação"
        )

    return (
        "Não consegui identificar sua mensagem. Posso ajudar com consultas "
        "financeiras ou registrar uma movimentação.\n\n"
        "Exemplos de lançamento:\n"
        "• Gastei 35,90 no almoço\n"
        "• Recebi 200,00 de freelance\n\n"
        "Envie *ajuda* para ver os comandos disponíveis."
    )


@router.get("", response_class=PlainTextResponse)
def verify_webhook(
    mode: str | None = Query(default=None, alias="hub.mode"),
    verify_token: str | None = Query(default=None, alias="hub.verify_token"),
    challenge: str | None = Query(default=None, alias="hub.challenge"),
):
    if (
        mode == "subscribe"
        and verify_token == settings.whatsapp_verify_token
        and challenge is not None
    ):
        return challenge

    return PlainTextResponse(
        content="Verificação do webhook recusada",
        status_code=403,
    )


@router.post("")
async def receive_webhook(
    request: Request,
    db: Session = Depends(get_db),
):
    signature = request.headers.get("X-Hub-Signature-256")
    raw_payload = await request.body()

    if not is_valid_signature(raw_payload, signature):
        return PlainTextResponse(
            content="Assinatura inválida",
            status_code=401,
        )

    try:
        payload = await request.json()
    except ValueError:
        return PlainTextResponse(
            content="JSON inválido",
            status_code=400,
        )

    messages = []

    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})

            for message in value.get("messages", []):
                extracted = {
                    "from": message.get("from"),
                    "id": message.get("id"),
                    "type": message.get("type"),
                    "text": message.get("text", {}).get("body"),
                }
                messages.append(extracted)

                message_id = extracted["id"]
                sender = extracted["from"]
                message_type = extracted["type"]

                if not (
                    isinstance(message_id, str)
                    and message_id.strip()
                    and isinstance(sender, str)
                    and sender.strip()
                    and isinstance(message_type, str)
                    and message_type.strip()
                ):
                    continue

                if not is_authorized_sender(sender):
                    logger.warning(
                        "Mensagem ignorada: remetente não autorizado (message_id=%s)",
                        message_id,
                    )
                    continue

                user = resolve_user_for_sender(db, sender)

                if user is None:
                    logger.warning(
                        "Mensagem ignorada: telefone sem usuário ativo "
                        "cadastrado (message_id=%s)",
                        message_id,
                    )
                    continue

                result = process_incoming_message(
                    db,
                    user_id=user.id,
                    message_id=message_id,
                    sender=sender,
                    message_type=message_type,
                    text=extracted["text"],
                )

                if (
                    settings.whatsapp_auto_reply_enabled
                    and not result["duplicate"]
                    and message_type == "text"
                ):
                    query_type = parse_financial_query(extracted["text"])

                    if query_type:
                        reply = build_financial_query_reply(db, user.id, query_type)
                    else:
                        reply = build_auto_reply(result, extracted['text'])
                    try:
                        await send_text_message(sender, reply)
                    except (
                        WhatsAppAPIError,
                        WhatsAppConfigurationError,
                    ):
                        # A mensagem recebida já foi registrada no banco.
                        # Não falhamos o webhook por erro no envio da resposta.
                        logger.exception(
                            "Falha ao enviar resposta automática para a mensagem %s",
                            message_id,
                        )

    return {
        "status": "received",
        "messages_count": len(messages),
        "messages": messages,
    }
