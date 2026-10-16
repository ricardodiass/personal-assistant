from types import SimpleNamespace

import pytest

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
