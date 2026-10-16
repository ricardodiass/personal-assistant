from fastapi.testclient import TestClient

from app.core.auth import get_current_user
from app.main import app


def test_financial_routes_require_a_real_session():
    previous = app.dependency_overrides.pop(get_current_user, None)

    paths = [
        "/dashboard",
        "/dashboard/monthly?year=2097&month=6",
        "/transactions/",
        "/budgets/?year=2097&month=6",
        "/financial-profile",
        "/financial-goals",
        "/recurring-transactions/",
        "/tasks/",
    ]

    try:
        client = TestClient(app)

        for path in paths:
            response = client.get(path)
            assert response.status_code == 401, (
                f"{path}: esperado 401, recebido {response.status_code}"
            )
    finally:
        if previous is not None:
            app.dependency_overrides[get_current_user] = previous
