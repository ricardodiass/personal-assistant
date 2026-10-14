import hashlib
import hmac
import json

from fastapi.testclient import TestClient

from app.core.settings import settings
from app.main import app


client = TestClient(app)


def test_verify_webhook_returns_challenge(monkeypatch):
    monkeypatch.setattr(
        settings,
        "whatsapp_verify_token",
        "token-de-teste",
    )

    response = client.get(
        "/webhook",
        params={
            "hub.mode": "subscribe",
            "hub.verify_token": "token-de-teste",
            "hub.challenge": "desafio-123",
        },
    )

    assert response.status_code == 200
    assert response.text == "desafio-123"


def test_verify_webhook_rejects_invalid_token(monkeypatch):
    monkeypatch.setattr(
        settings,
        "whatsapp_verify_token",
        "token-correto",
    )

    response = client.get(
        "/webhook",
        params={
            "hub.mode": "subscribe",
            "hub.verify_token": "token-incorreto",
            "hub.challenge": "desafio-123",
        },
    )

    assert response.status_code == 403


def test_receive_webhook_rejects_invalid_signature(monkeypatch):
    monkeypatch.setattr(
        settings,
        "whatsapp_app_secret",
        "segredo-de-teste",
    )

    response = client.post(
        "/webhook",
        content=b'{"entry":[]}',
        headers={
            "Content-Type": "application/json",
            "X-Hub-Signature-256": "sha256=assinatura-invalida",
        },
    )

    assert response.status_code == 401
    assert response.text == "Assinatura inválida"


def test_receive_webhook_extracts_message_with_valid_signature(
    monkeypatch,
):
    app_secret = "segredo-de-teste"

    monkeypatch.setattr(
        "app.api.routes.webhook.process_incoming_message",
        lambda *args, **kwargs: {
            "duplicate": False,
            "status": "ignored",
            "transaction": None,
        },
    )

    monkeypatch.setattr(
        settings,
        "whatsapp_app_secret",
        app_secret,
    )

    payload = {
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "messages": [
                                {
                                    "from": "5511999999999",
                                    "id": "wamid.mensagem-teste",
                                    "type": "text",
                                    "text": {
                                        "body": "Gastei 35,90 no almoço"
                                    },
                                }
                            ]
                        }
                    }
                ]
            }
        ]
    }

    raw_payload = json.dumps(payload).encode("utf-8")

    signature = "sha256=" + hmac.new(
        app_secret.encode("utf-8"),
        raw_payload,
        hashlib.sha256,
    ).hexdigest()

    response = client.post(
        "/webhook",
        content=raw_payload,
        headers={
            "Content-Type": "application/json",
            "X-Hub-Signature-256": signature,
        },
    )

    assert response.status_code == 200

    data = response.json()
    assert data["status"] == "received"
    assert data["messages_count"] == 1
    assert data["messages"][0] == {
        "from": "5511999999999",
        "id": "wamid.mensagem-teste",
        "type": "text",
        "text": "Gastei 35,90 no almoço",
    }
