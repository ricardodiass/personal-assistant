from datetime import datetime, timezone
from pathlib import Path
import sys
import webbrowser

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app.core.auth import get_session_serializer
from app.core.database import SessionLocal
from app.core.settings import settings
from app.models import DashboardAccessTokenModel, UserModel
from app.services.dashboard_access import create_dashboard_access_token


def main() -> None:
    # Confirma que a autenticação está configurada.
    get_session_serializer()

    now = datetime.now(timezone.utc)

    with SessionLocal() as db:
        user = db.get(UserModel, "default")

        if user is None or not user.is_active:
            raise SystemExit("Usuário principal inexistente ou inativo.")

        # Invalida links ainda não utilizados do usuário principal.
        db.query(DashboardAccessTokenModel).filter(
            DashboardAccessTokenModel.user_id == user.id,
            DashboardAccessTokenModel.used_at.is_(None),
        ).update(
            {"used_at": now},
            synchronize_session=False,
        )
        db.commit()

        token = create_dashboard_access_token(db, user.id)

    base_url = (
        settings.dashboard_public_url.rstrip("/")
        if settings.dashboard_public_url
        else "http://127.0.0.1:8000"
    )
    url = f"{base_url}/dashboard/access?token={token}"

    if webbrowser.open(url, new=2):
        print("Link temporário aberto no navegador.")
    else:
        raise SystemExit(
            "Não foi possível abrir o navegador. "
            "Verifique se o ambiente gráfico está disponível."
        )

    print(
        f"Validade: {settings.dashboard_access_token_ttl_minutes} minutos."
    )
    print("O token não foi exibido no terminal.")


if __name__ == "__main__":
    main()
