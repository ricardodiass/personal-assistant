import httpx

from app.core.settings import settings


class WhatsAppConfigurationError(RuntimeError):
    """Configuração necessária para o WhatsApp ausente."""


class WhatsAppAPIError(RuntimeError):
    """Erro ao comunicar com a API do WhatsApp."""


async def send_text_message(to: str, body: str) -> dict:
    if not settings.whatsapp_access_token:
        raise WhatsAppConfigurationError(
            "Configure WHATSAPP_ACCESS_TOKEN no arquivo .env."
        )

    if not settings.whatsapp_phone_number_id:
        raise WhatsAppConfigurationError(
            "Configure WHATSAPP_PHONE_NUMBER_ID no arquivo .env."
        )

    if not to.strip():
        raise ValueError("O destinatário não pode ser vazio.")

    if not body.strip():
        raise ValueError("O conteúdo da mensagem não pode ser vazio.")

    url = (
        f"https://graph.facebook.com/"
        f"{settings.whatsapp_api_version}/"
        f"{settings.whatsapp_phone_number_id}/messages"
    )

    headers = {
        "Authorization": f"Bearer {settings.whatsapp_access_token}",
        "Content-Type": "application/json",
    }

    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": to,
        "type": "text",
        "text": {
            "preview_url": False,
            "body": body,
        },
    }

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.post(
                url,
                headers=headers,
                json=payload,
            )
    except httpx.HTTPError as exc:
        raise WhatsAppAPIError(
            "Não foi possível comunicar com a API do WhatsApp."
        ) from exc

    if not response.is_success:
        raise WhatsAppAPIError(
            f"A API do WhatsApp retornou HTTP {response.status_code}."
        )

    try:
        return response.json()
    except ValueError as exc:
        raise WhatsAppAPIError(
            "A API do WhatsApp retornou uma resposta inválida."
        ) from exc
