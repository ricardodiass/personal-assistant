import hashlib
import hmac
import json
from decimal import Decimal
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.core.settings import settings
from app.main import app

client = TestClient(app)
APP_SECRET = "segredo-auto-reply-teste"


def send_signed_message(
    monkeypatch,
    message_id="wamid.auto-reply-test",
    sender="5511999999999",
    allowed_senders="5511999999999",
    text="Gastei 35,90 no almoço",
):
    monkeypatch.setattr(
        settings,
        "whatsapp_allowed_senders",
        allowed_senders,
    )

    # Simula um telefone autorizado associado a um usuário ativo.
    monkeypatch.setattr(
        "app.api.routes.webhook.resolve_user_for_sender",
        lambda db, sender: SimpleNamespace(id="default", is_active=True),
    )

    payload = {
        "object": "whatsapp_business_account",
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "messages": [
                                {
                                    "from": sender,
                                    "id": message_id,
                                    "type": "text",
                                    "text": {"body": text},
                                }
                            ]
                        }
                    }
                ]
            }
        ],
    }

    body = json.dumps(payload).encode("utf-8")
    signature = (
        "sha256="
        + hmac.new(
            APP_SECRET.encode("utf-8"),
            body,
            hashlib.sha256,
        ).hexdigest()
    )

    return client.post(
        "/webhook",
        content=body,
        headers={
            "Content-Type": "application/json",
            "X-Hub-Signature-256": signature,
        },
    )


def test_auto_reply_confirms_registered_transaction(monkeypatch):
    monkeypatch.setattr(settings, "whatsapp_app_secret", APP_SECRET)
    monkeypatch.setattr(settings, "whatsapp_auto_reply_enabled", True)

    transaction = SimpleNamespace(
        type="despesa",
        description="almoço",
        amount=Decimal("35.90"),
        category="Alimentação",
    )

    monkeypatch.setattr(
        "app.api.routes.webhook.process_incoming_message",
        lambda *args, **kwargs: {
            "duplicate": False,
            "status": "processed",
            "transaction": transaction,
        },
    )

    sent_messages = []

    async def fake_send_text_message(to, body):
        sent_messages.append({"to": to, "body": body})
        return {"messages": [{"id": "wamid.resposta-teste"}]}

    monkeypatch.setattr(
        "app.api.routes.webhook.send_text_message",
        fake_send_text_message,
    )

    response = send_signed_message(monkeypatch)

    assert response.status_code == 200
    assert len(sent_messages) == 1
    assert sent_messages[0]["to"] == "5511999999999"
    assert "Movimentação registrada!" in sent_messages[0]["body"]
    assert "R$ 35,90" in sent_messages[0]["body"]
    assert "Alimentação" in sent_messages[0]["body"]


def test_auto_reply_guides_unrecognized_message(monkeypatch):
    monkeypatch.setattr(settings, "whatsapp_app_secret", APP_SECRET)
    monkeypatch.setattr(settings, "whatsapp_auto_reply_enabled", True)

    monkeypatch.setattr(
        "app.api.routes.webhook.process_incoming_message",
        lambda *args, **kwargs: {
            "duplicate": False,
            "status": "ignored",
            "transaction": None,
        },
    )

    sent_messages = []

    async def fake_send_text_message(to, body):
        sent_messages.append({"to": to, "body": body})
        return {}

    monkeypatch.setattr(
        "app.api.routes.webhook.send_text_message",
        fake_send_text_message,
    )

    response = send_signed_message(
        monkeypatch,
        message_id="wamid.auto-reply-unknown",
    )

    assert response.status_code == 200
    assert len(sent_messages) == 1
    assert "não consegui identificar" in sent_messages[0]["body"].lower()
    assert "Gastei 35,90 no almoço" in sent_messages[0]["body"]


def test_auto_reply_is_disabled_by_default_setting(monkeypatch):
    monkeypatch.setattr(settings, "whatsapp_app_secret", APP_SECRET)
    monkeypatch.setattr(settings, "whatsapp_auto_reply_enabled", False)

    transaction = SimpleNamespace(
        type="despesa",
        description="almoço",
        amount=Decimal("35.90"),
        category="Alimentação",
    )

    monkeypatch.setattr(
        "app.api.routes.webhook.process_incoming_message",
        lambda *args, **kwargs: {
            "duplicate": False,
            "status": "processed",
            "transaction": transaction,
        },
    )

    async def unexpected_send(*args, **kwargs):
        raise AssertionError("Não deveria enviar uma mensagem.")

    monkeypatch.setattr(
        "app.api.routes.webhook.send_text_message",
        unexpected_send,
    )

    response = send_signed_message(
        monkeypatch,
        message_id="wamid.auto-reply-disabled",
    )

    assert response.status_code == 200


def test_auto_reply_does_not_repeat_for_duplicate_message(monkeypatch):
    monkeypatch.setattr(settings, "whatsapp_app_secret", APP_SECRET)
    monkeypatch.setattr(settings, "whatsapp_auto_reply_enabled", True)

    monkeypatch.setattr(
        "app.api.routes.webhook.process_incoming_message",
        lambda *args, **kwargs: {
            "duplicate": True,
            "status": "processed",
            "transaction": None,
        },
    )

    async def unexpected_send(*args, **kwargs):
        raise AssertionError("Mensagem duplicada não deve gerar resposta.")

    monkeypatch.setattr(
        "app.api.routes.webhook.send_text_message",
        unexpected_send,
    )

    response = send_signed_message(
        monkeypatch,
        message_id="wamid.auto-reply-duplicate",
    )

    assert response.status_code == 200


def test_unauthorized_sender_is_not_processed(monkeypatch):
    monkeypatch.setattr(settings, "whatsapp_app_secret", APP_SECRET)
    monkeypatch.setattr(settings, "whatsapp_auto_reply_enabled", True)

    def unexpected_processing(*args, **kwargs):
        raise AssertionError("Remetente não autorizado não deve ser processado.")

    async def unexpected_send(*args, **kwargs):
        raise AssertionError("Remetente não autorizado não deve receber resposta.")

    monkeypatch.setattr(
        "app.api.routes.webhook.process_incoming_message",
        unexpected_processing,
    )
    monkeypatch.setattr(
        "app.api.routes.webhook.send_text_message",
        unexpected_send,
    )

    response = send_signed_message(
        monkeypatch,
        message_id="wamid.unauthorized-test",
        sender="5511888888888",
        allowed_senders="5511999999999",
    )

    assert response.status_code == 200
    assert response.json()["messages_count"] == 1


def test_auto_reply_financial_summary_command(monkeypatch):
    monkeypatch.setattr(settings, "whatsapp_app_secret", APP_SECRET)
    monkeypatch.setattr(settings, "whatsapp_auto_reply_enabled", True)

    monkeypatch.setattr(
        "app.api.routes.webhook.process_incoming_message",
        lambda *args, **kwargs: {
            "duplicate": False,
            "status": "ignored",
            "transaction": None,
        },
    )

    queries = []

    def fake_build_reply(db, user_id, query_type):
        queries.append(query_type)
        return "Resumo financeiro — Outubro de 2026"

    monkeypatch.setattr(
        "app.api.routes.webhook.build_financial_query_reply",
        fake_build_reply,
    )

    sent_messages = []

    async def fake_send_text_message(to, body):
        sent_messages.append({"to": to, "body": body})
        return {}

    monkeypatch.setattr(
        "app.api.routes.webhook.send_text_message",
        fake_send_text_message,
    )

    response = send_signed_message(
        monkeypatch,
        message_id="wamid.query-summary-test",
        text="saldo do mês",
    )

    assert response.status_code == 200
    assert queries == ["summary"]
    assert len(sent_messages) == 1
    assert sent_messages[0]["to"] == "5511999999999"
    assert "Resumo financeiro" in sent_messages[0]["body"]


def test_auto_reply_expense_query_command(monkeypatch):
    monkeypatch.setattr(settings, "whatsapp_app_secret", APP_SECRET)
    monkeypatch.setattr(settings, "whatsapp_auto_reply_enabled", True)

    monkeypatch.setattr(
        "app.api.routes.webhook.process_incoming_message",
        lambda *args, **kwargs: {
            "duplicate": False,
            "status": "ignored",
            "transaction": None,
        },
    )

    queries = []

    def fake_build_reply(db, user_id, query_type):
        queries.append(query_type)
        return "Gastos do mês — Total de despesas: R$ 150,00"

    monkeypatch.setattr(
        "app.api.routes.webhook.build_financial_query_reply",
        fake_build_reply,
    )

    sent_messages = []

    async def fake_send_text_message(to, body):
        sent_messages.append({"to": to, "body": body})
        return {}

    monkeypatch.setattr(
        "app.api.routes.webhook.send_text_message",
        fake_send_text_message,
    )

    response = send_signed_message(
        monkeypatch,
        message_id="wamid.query-expenses-test",
        text="gastos do mês",
    )

    assert response.status_code == 200
    assert queries == ["expenses"]
    assert len(sent_messages) == 1
    assert sent_messages[0]["to"] == "5511999999999"
    assert "Gastos do mês" in sent_messages[0]["body"]


def test_auto_reply_handles_greetings_thanks_and_help(monkeypatch):
    monkeypatch.setattr(settings, "whatsapp_app_secret", APP_SECRET)
    monkeypatch.setattr(settings, "whatsapp_auto_reply_enabled", True)

    monkeypatch.setattr(
        "app.api.routes.webhook.process_incoming_message",
        lambda *args, **kwargs: {
            "duplicate": False,
            "status": "ignored",
            "transaction": None,
        },
    )

    sent_messages = []

    async def fake_send_text_message(to, body):
        sent_messages.append({"to": to, "body": body})
        return {}

    monkeypatch.setattr(
        "app.api.routes.webhook.send_text_message",
        fake_send_text_message,
    )

    scenarios = [
        ("Oi", "Olá"),
        ("Bom dia!", "Bom dia"),
        ("Obrigado", "Por nada"),
        ("ajuda", "Posso ajudar"),
    ]

    for index, (message, expected_reply) in enumerate(scenarios):
        response = send_signed_message(
            monkeypatch,
            message_id=f"wamid.conversation-test-{index}",
            text=message,
        )

        assert response.status_code == 200
        assert expected_reply.lower() in sent_messages[-1]["body"].lower()
