from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_dashboard_page_loads():
    response = client.get("/dashboard")

    assert response.status_code == 200
    assert "Painel Financeiro" in response.text
    assert 'id="total-income"' in response.text
    assert 'id="total-expenses"' in response.text
    assert 'id="monthly-balance"' in response.text


def test_dashboard_css_loads():
    response = client.get("/static/css/dashboard.css")

    assert response.status_code == 200
    assert "--primary: #6558e8" in response.text


def test_dashboard_javascript_loads():
    response = client.get("/static/js/dashboard.js")

    assert response.status_code == 200
    assert "loadDashboard" in response.text
    assert "/dashboard/monthly?" in response.text
