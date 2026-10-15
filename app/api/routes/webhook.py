import hashlib
import hmac
import logging
import re

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.settings import settings
from app.services.whatsapp import (
    WhatsAppAPIError,
    WhatsAppConfigurationError,
    send_text_message,
)
from app.services.whatsapp_transactions import process_incoming_message
from app.services.whatsapp_queries import (
    build_financial_query_reply,
    parse_financial_query,
)


logger = logging.getLogger(__name__)

router = APIRouter(prefix="/webhook", tags=["WhatsApp"])


def is_valid_signature(payload: bytes, signature: str | None) -> bool:
    app_secret = settings.whatsapp_app_secret

    if not app_secret or not signature:
        return False

    expected_signature = "sha256=" + hmac.new(
        app_secret.encode("utf-8"),
        payload,
        hashlib.sha256,
    ).hexdigest()

    return hmac.compare_digest(expected_signature, signature)


def is_authorized_sender(sender: str) -> bool:
    configured_senders = settings.whatsapp_allowed_senders.split(",")

    allowed = {
        re.sub(r"\\D", "", item)
        for item in configured_senders
        if re.sub(r"\\D", "", item)
    }

    normalized_sender = re.sub(r"\\D", "", sender)

    return bool(normalized_sender and normalized_sender in allowed)


def build_auto_reply(result: dict) -> str:
    transaction = result.get("transaction")

    if result["status"] == "processed" and transaction is not None:
        amount = f"{transaction.amount:,.2f}"
        amount = (
            amount.replace(",", "X")
            .replace(".", ",")
            .replace("X", ".")
        )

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

    return (
        "Não consegui identificar uma movimentação financeira.\n\n"
        "Experimente enviar uma mensagem neste formato:\n"
        "• Gastei 35,90 no almoço\n"
        "• Recebi 200,00 de freelance"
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
                        "Mensagem ignorada: remetente não autorizado "
                        "(message_id=%s)",
                        message_id,
                    )
                    continue

                result = process_incoming_message(
                    db,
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
                        reply = build_financial_query_reply(db, query_type)
                    else:
                        reply = build_auto_reply(result)

                    try:
                        await send_text_message(sender, reply)
                    except (
                        WhatsAppAPIError,
                        WhatsAppConfigurationError,
                    ):
                        # A mensagem recebida já foi registrada no banco.
                        # Não falhamos o webhook por erro no envio da resposta.
                        logger.exception(
                            "Falha ao enviar resposta automática "
                            "para a mensagem %s",
                            message_id,
                        )

    return {
        "status": "received",
        "messages_count": len(messages),
        "messages": messages,
    }
