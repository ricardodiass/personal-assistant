import os
from pathlib import Path
from types import SimpleNamespace

import pytest
from alembic import command
from alembic.config import Config
from dotenv import dotenv_values
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[1]

test_config = dotenv_values(ROOT / ".env.test")
test_database_url = (
    os.environ.get("TEST_DATABASE_URL")
    or test_config.get("TEST_DATABASE_URL")
)

if not test_database_url:
    raise RuntimeError(
        "TEST_DATABASE_URL não configurada. "
        "Configure .env.test antes de executar os testes."
    )

test_url = make_url(test_database_url)

if (
    test_url.get_backend_name() != "postgresql"
    or test_url.database != "personal_assistant_test"
):
    raise RuntimeError(
        "Os testes só podem utilizar o banco "
        "PostgreSQL personal_assistant_test."
    )

current_database_url = os.environ.get("DATABASE_URL")

if current_database_url:
    current_url = make_url(current_database_url)

    if current_url.database != test_url.database:
        raise RuntimeError(
            "DATABASE_URL aponta para outro banco. "
            "Execução dos testes bloqueada."
        )

os.environ["DATABASE_URL"] = test_database_url

# Garante que o schema esteja atualizado antes de importar a aplicação.
command.upgrade(
    Config(str(ROOT / "alembic.ini")),
    "head",
)

from app.core.auth import get_current_user
from app.main import app


@pytest.fixture(autouse=True)
def authenticated_test_user():
    """
    Simula o usuário principal durante os testes da API.
    A autenticação real da aplicação não é alterada.
    """
    previous_override = app.dependency_overrides.get(get_current_user)

    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(
        id="default",
        is_active=True,
    )

    yield

    if previous_override is None:
        app.dependency_overrides.pop(get_current_user, None)
    else:
        app.dependency_overrides[get_current_user] = previous_override
