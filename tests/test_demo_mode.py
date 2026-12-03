import pytest
from fastapi.testclient import TestClient

from app.core.auth import get_current_user
from app.core.settings import settings
from app.main import app


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("POST", "/tasks/"),
        ("PUT", "/financial-profile"),
        ("PATCH", "/transactions/test-id"),
        ("DELETE", "/tasks/test-id"),
    ],
)
def test_demo_mode_blocks_write_requests(method, path, monkeypatch):
    monkeypatch.setattr(settings, "demo_mode", True)

    response = TestClient(app).request(method, path, json={})

    assert response.status_code == 403
    assert response.json()["detail"] == (
        "A demonstração está disponível somente para leitura."
    )


def test_demo_mode_allows_dashboard_without_session(monkeypatch):
    monkeypatch.setattr(settings, "demo_mode", True)

    previous_override = app.dependency_overrides.pop(
        get_current_user,
        None,
    )

    try:
        response = TestClient(app).get("/dashboard")
    finally:
        if previous_override is not None:
            app.dependency_overrides[get_current_user] = previous_override

    assert response.status_code == 200
    assert "Painel financeiro" in response.text


def test_demo_mode_returns_default_profile_without_persisting(monkeypatch):
    from app.api.routes.financial_profile import get_or_create_profile
    from app.core.database import SessionLocal
    from app.models import FinancialProfileModel

    monkeypatch.setattr(settings, "demo_mode", True)

    user_id = "demo-readonly-profile-test"

    with SessionLocal() as db:
        profile = get_or_create_profile(db, user_id)

        assert profile.id == user_id
        assert profile.reserve_months == 6
        assert profile.investment_rate_percent == 20

        persisted = (
            db.query(FinancialProfileModel)
            .filter(FinancialProfileModel.user_id == user_id)
            .one_or_none()
        )

        assert persisted is None
