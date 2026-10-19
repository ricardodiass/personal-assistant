from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4

from fastapi.testclient import TestClient

from app.core.auth import get_current_user
from app.core.database import SessionLocal
from app.main import app
from app.models import TransactionModel, UserModel


def test_transactions_and_dashboard_are_isolated_by_user(monkeypatch):
    user_a = str(uuid4())
    user_b = str(uuid4())
    income_id = str(uuid4())
    expense_id = str(uuid4())
    other_income_id = str(uuid4())

    try:
        with SessionLocal() as db:
            db.add_all(
                [
                    UserModel(
                        id=user_a,
                        display_name="Teste isolamento A",
                        whatsapp_number=None,
                        is_active=True,
                    ),
                    UserModel(
                        id=user_b,
                        display_name="Teste isolamento B",
                        whatsapp_number=None,
                        is_active=True,
                    ),
                ]
            )
            db.flush()

            db.add_all(
                [
                    TransactionModel(
                        id=income_id,
                        user_id=user_a,
                        type="receita",
                        description="Receita isolamento A",
                        amount=Decimal("1000.00"),
                        category="TesteIsolamento",
                        transaction_date=date(2099, 7, 5),
                    ),
                    TransactionModel(
                        id=expense_id,
                        user_id=user_a,
                        type="despesa",
                        description="Despesa isolamento A",
                        amount=Decimal("100.00"),
                        category="TesteIsolamento",
                        transaction_date=date(2099, 7, 10),
                    ),
                    TransactionModel(
                        id=other_income_id,
                        user_id=user_b,
                        type="receita",
                        description="Receita privada B",
                        amount=Decimal("9000.00"),
                        category="TesteIsolamento",
                        transaction_date=date(2099, 7, 12),
                    ),
                ]
            )
            db.commit()

        monkeypatch.setitem(
            app.dependency_overrides,
            get_current_user,
            lambda: SimpleNamespace(id=user_a, is_active=True),
        )

        client = TestClient(app)

        response = client.get("/transactions/")
        assert response.status_code == 200

        visible_ids = {item["id"] for item in response.json()}
        assert visible_ids == {income_id, expense_id}

        private_response = client.get(f"/transactions/{other_income_id}")
        assert private_response.status_code == 404

        dashboard = client.get(
            "/dashboard/monthly",
            params={"year": 2099, "month": 7},
        )
        assert dashboard.status_code == 200

        data = dashboard.json()
        assert Decimal(data["total_receitas"]) == Decimal("1000.00")
        assert Decimal(data["total_despesas"]) == Decimal("100.00")
        assert Decimal(data["saldo"]) == Decimal("900.00")

    finally:
        with SessionLocal() as db:
            db.query(TransactionModel).filter(
                TransactionModel.id.in_([income_id, expense_id, other_income_id])
            ).delete(synchronize_session=False)

            db.query(UserModel).filter(UserModel.id.in_([user_a, user_b])).delete(
                synchronize_session=False
            )

            db.commit()
