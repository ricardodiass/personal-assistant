from fastapi import Depends, HTTPException, Request, status
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.settings import settings
from app.models import UserModel

SESSION_COOKIE_NAME = "dashboard_session"
SESSION_SALT = "personal-assistant-dashboard-session-v1"


def get_session_serializer() -> URLSafeTimedSerializer:
    if not settings.session_secret_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="A autenticação do dashboard não está configurada.",
        )

    return URLSafeTimedSerializer(
        settings.session_secret_key,
        salt=SESSION_SALT,
    )


def set_dashboard_session(response, user_id: str) -> None:
    serializer = get_session_serializer()
    signed_session = serializer.dumps({"user_id": user_id})

    secure_cookie = (
        settings.app_env.lower() == "production"
        or settings.dashboard_public_url.lower().startswith("https://")
    )

    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=signed_session,
        max_age=settings.dashboard_session_max_age_seconds,
        httponly=True,
        secure=secure_cookie,
        samesite="lax",
        path="/",
    )


def clear_dashboard_session(response) -> None:
    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        path="/",
        httponly=True,
        secure=(
            settings.app_env.lower() == "production"
            or settings.dashboard_public_url.lower().startswith("https://")
        ),
        samesite="lax",
    )


def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
) -> UserModel:
    if settings.demo_mode:
        demo_user = db.get(UserModel, "default")

        if demo_user is None or not demo_user.is_active:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="A demonstração ainda não está disponível.",
            )

        return demo_user

    cookie = request.cookies.get(SESSION_COOKIE_NAME)

    if not cookie:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Faça login para acessar este recurso.",
        )

    serializer = get_session_serializer()

    try:
        payload = serializer.loads(
            cookie,
            max_age=settings.dashboard_session_max_age_seconds,
        )
    except (BadSignature, SignatureExpired):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sessão inválida ou expirada. Acesse novamente.",
        )

    user_id = payload.get("user_id") if isinstance(payload, dict) else None

    if not isinstance(user_id, str) or not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sessão inválida. Acesse novamente.",
        )

    user = db.get(UserModel, user_id)

    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuário inexistente ou inativo.",
        )

    return user
