import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.core.settings import settings
from app.models import DashboardAccessTokenModel


def create_dashboard_access_token(
    db: Session,
    user_id: str,
) -> str:
    """Cria um token temporário e armazena somente seu hash."""
    ttl_minutes = settings.dashboard_access_token_ttl_minutes

    if ttl_minutes <= 0:
        raise ValueError(
            "O tempo de validade do token deve ser maior que zero."
        )

    raw_token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    now = datetime.now(timezone.utc)

    record = DashboardAccessTokenModel(
        id=str(uuid4()),
        user_id=user_id,
        token_hash=token_hash,
        expires_at=now + timedelta(minutes=ttl_minutes),
    )

    try:
        db.add(record)
        db.commit()
    except Exception:
        db.rollback()
        raise

    return raw_token


def consume_dashboard_access_token(
    db: Session,
    raw_token: str,
) -> str | None:
    """
    Consome um token válido uma única vez e retorna o user_id.
    Tokens expirados, inválidos ou já utilizados são rejeitados.
    """
    if not raw_token:
        return None

    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    now = datetime.now(timezone.utc)

    statement = (
        update(DashboardAccessTokenModel)
        .where(
            DashboardAccessTokenModel.token_hash == token_hash,
            DashboardAccessTokenModel.used_at.is_(None),
            DashboardAccessTokenModel.expires_at > now,
        )
        .values(used_at=now)
        .returning(DashboardAccessTokenModel.user_id)
    )

    try:
        user_id = db.execute(statement).scalar_one_or_none()
        db.commit()
    except Exception:
        db.rollback()
        raise

    return user_id
