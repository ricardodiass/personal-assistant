import hashlib
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import delete

from app.core.database import SessionLocal
from app.models import DashboardAccessTokenModel
from app.services.dashboard_access import (
    consume_dashboard_access_token,
    create_dashboard_access_token,
)


@pytest.fixture
def created_token_hashes():
    hashes = []
    yield hashes

    # Remove somente os tokens criados por estes testes.
    with SessionLocal() as db:
        if hashes:
            db.execute(
                delete(DashboardAccessTokenModel).where(
                    DashboardAccessTokenModel.token_hash.in_(hashes)
                )
            )
            db.commit()


def create_test_token(created_token_hashes):
    raw_token = None

    with SessionLocal() as db:
        raw_token = create_dashboard_access_token(
            db,
            user_id="default",
        )

    token_hash = hashlib.sha256(
        raw_token.encode("utf-8")
    ).hexdigest()

    created_token_hashes.append(token_hash)
    return raw_token, token_hash


def test_dashboard_token_is_stored_as_hash_and_consumed_once(
    created_token_hashes,
):
    raw_token, token_hash = create_test_token(created_token_hashes)

    assert raw_token != token_hash

    with SessionLocal() as db:
        record = (
            db.query(DashboardAccessTokenModel)
            .filter(
                DashboardAccessTokenModel.token_hash == token_hash
            )
            .one()
        )
        assert record.used_at is None
        assert record.expires_at > datetime.now(timezone.utc)

    with SessionLocal() as db:
        user_id = consume_dashboard_access_token(db, raw_token)

    assert user_id == "default"

    with SessionLocal() as db:
        second_result = consume_dashboard_access_token(db, raw_token)

    assert second_result is None


def test_expired_dashboard_token_is_rejected(
    created_token_hashes,
):
    raw_token, token_hash = create_test_token(created_token_hashes)

    with SessionLocal() as db:
        record = (
            db.query(DashboardAccessTokenModel)
            .filter(
                DashboardAccessTokenModel.token_hash == token_hash
            )
            .one()
        )
        record.expires_at = datetime.now(timezone.utc) - timedelta(
            minutes=1
        )
        db.commit()

    with SessionLocal() as db:
        result = consume_dashboard_access_token(db, raw_token)

    assert result is None


def test_invalid_dashboard_token_is_rejected():
    with SessionLocal() as db:
        result = consume_dashboard_access_token(
            db,
            "token-aleatorio-invalido",
        )

    assert result is None


def test_access_link_requires_confirmation_and_cannot_be_reused(
    created_token_hashes,
):
    from fastapi.testclient import TestClient

    from app.main import app

    raw_token, _ = create_test_token(created_token_hashes)
    client = TestClient(app, follow_redirects=False)

    # Abrir o link não deve consumir o token.
    page_response = client.get(
        "/dashboard/access",
        params={"token": raw_token},
    )

    assert page_response.status_code == 200
    assert "Acessar meu dashboard" in page_response.text

    # A confirmação consome o token e cria a sessão.
    response = client.post(
        "/dashboard/access/consume",
        json={"token": raw_token},
    )

    assert response.status_code == 200
    assert response.json()["redirect_url"] == "/dashboard"

    cookie = response.headers.get("set-cookie", "")
    assert "dashboard_session=" in cookie
    assert "httponly" in cookie.lower()
    assert "samesite=lax" in cookie.lower()

    # O token não pode ser utilizado novamente.
    second_response = client.post(
        "/dashboard/access/consume",
        json={"token": raw_token},
    )

    assert second_response.status_code == 400
    assert "Link inválido ou expirado" in second_response.text


def test_access_page_escapes_script_in_token_parameter():
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)
    payload = "</script><script>alert('xss')</script>"

    response = client.get(
        "/dashboard/access",
        params={"token": payload},
    )

    assert response.status_code == 200
    assert payload not in response.text
    assert response.text.count("</script>") == 1
    assert r"\u003c/script\u003e" in response.text
