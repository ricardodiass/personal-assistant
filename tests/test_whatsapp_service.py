import asyncio

import httpx
import pytest

from app.core.settings import settings
from app.services.whatsapp import (
    WhatsAppAPIError,
    WhatsAppConfigurationError,
    send_text_message,
)


class FakeResponse:
    def __init__(self, status_code, payload):
        self.status_code = status_code
        self.is_success = 200 <= status_code < 300
        self._payload = payload

    def json(self):
        return self._payload


class FakeAsyncClient:
    def __init__(self, response=None, error=None, **kwargs):
        self.response = response
        self.error = error
        self.kwargs = kwargs
        self.request_data = None

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False

    async def post(self, url, headers, json):
        self.request_data = {
            "url": url,
            "headers": headers,
            "json": json,
        }

        if self.error:
            raise self.error

        return self.response


def test_send_text_message_success(monkeypatch):
    fake_client = FakeAsyncClient(
        response=FakeResponse(
            200,
            {"messages": [{"id": "wamid.test123"}]},
        )
    )

    monkeypatch.setattr(
        "app.services.whatsapp.httpx.AsyncClient",
        lambda **kwargs: fake_client,
    )
    monkeypatch.setattr(settings, "whatsapp_access_token", "test-token")
    monkeypatch.setattr(settings, "whatsapp_phone_number_id", "123456789")
    monkeypatch.setattr(settings, "whatsapp_api_version", "v26.0")

    result = asyncio.run(
        send_text_message("5511999999999", "Teste de mensagem")
    )

    assert result["messages"][0]["id"] == "wamid.test123"
    assert fake_client.request_data["url"].endswith(
        "/v26.0/123456789/messages"
    )
    assert fake_client.request_data["json"]["to"] == "5511999999999"
    assert (
        fake_client.request_data["json"]["text"]["body"]
        == "Teste de mensagem"
    )
    assert (
        fake_client.request_data["headers"]["Authorization"]
        == "Bearer test-token"
    )


def test_send_text_message_requires_access_token(monkeypatch):
    monkeypatch.setattr(settings, "whatsapp_access_token", "")
    monkeypatch.setattr(settings, "whatsapp_phone_number_id", "123456789")

    with pytest.raises(WhatsAppConfigurationError):
        asyncio.run(
            send_text_message("5511999999999", "Mensagem de teste")
        )


def test_send_text_message_handles_api_error(monkeypatch):
    fake_client = FakeAsyncClient(
        response=FakeResponse(
            400,
            {"error": {"message": "Token inválido"}},
        )
    )

    monkeypatch.setattr(
        "app.services.whatsapp.httpx.AsyncClient",
        lambda **kwargs: fake_client,
    )
    monkeypatch.setattr(settings, "whatsapp_access_token", "test-token")
    monkeypatch.setattr(settings, "whatsapp_phone_number_id", "123456789")

    with pytest.raises(WhatsAppAPIError, match="HTTP 400"):
        asyncio.run(
            send_text_message("5511999999999", "Mensagem de teste")
        )


def test_send_text_message_handles_connection_error(monkeypatch):
    fake_client = FakeAsyncClient(
        error=httpx.ConnectError("Falha simulada")
    )

    monkeypatch.setattr(
        "app.services.whatsapp.httpx.AsyncClient",
        lambda **kwargs: fake_client,
    )
    monkeypatch.setattr(settings, "whatsapp_access_token", "test-token")
    monkeypatch.setattr(settings, "whatsapp_phone_number_id", "123456789")

    with pytest.raises(
        WhatsAppAPIError,
        match="Não foi possível comunicar",
    ):
        asyncio.run(
            send_text_message("5511999999999", "Mensagem de teste")
        )


def test_send_text_message_rejects_empty_body(monkeypatch):
    monkeypatch.setattr(settings, "whatsapp_access_token", "test-token")
    monkeypatch.setattr(settings, "whatsapp_phone_number_id", "123456789")

    with pytest.raises(ValueError, match="conteúdo da mensagem"):
        asyncio.run(send_text_message("5511999999999", "   "))
