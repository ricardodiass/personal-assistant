import io
from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete

from app.core.database import SessionLocal
from app.main import app
from app.models import TransactionModel


client = TestClient(app)


@pytest.fixture
def created_transaction_ids():
    ids = []

    yield ids

    if ids:
        with SessionLocal() as db:
            db.execute(
                delete(TransactionModel).where(
                    TransactionModel.id.in_(ids)
                )
            )
            db.commit()


def test_import_csv_creates_transactions(created_transaction_ids):
    content = (
        "Data;Descrição;Categoria;Tipo;Valor (R$)\r\n"
        "15/03/2095;Salário;Trabalho;Receita;2500,00\r\n"
        "16/03/2095;Mercado;Alimentação;Despesa;125,50\r\n"
    )

    response = client.post(
        "/transactions/import.csv",
        files={
            "file": (
                "movimentacoes.csv",
                io.BytesIO(content.encode("utf-8-sig")),
                "text/csv",
            )
        },
    )

    assert response.status_code == 200
    data = response.json()

    assert data["importadas"] == 2
    assert data["duplicadas"] == 0
    assert data["invalidas"] == 0

    with SessionLocal() as db:
        transactions = (
            db.query(TransactionModel)
            .filter(
                TransactionModel.description.in_(
                    ["Salário", "Mercado"]
                ),
                TransactionModel.transaction_date.in_(
                    [date(2095, 3, 15), date(2095, 3, 16)]
                ),
            )
            .all()
        )

        created_transaction_ids.extend(
            transaction.id
            for transaction in transactions
            if transaction.id not in created_transaction_ids
        )

    assert len(transactions) == 2


def test_import_csv_counts_duplicate_rows(created_transaction_ids):
    content = (
        "Data;Descrição;Categoria;Tipo;Valor (R$)\r\n"
        "15/03/2095;CompraTesteImportacao;MercadoTesteImportacao;"
        "Despesa;50,00\r\n"
        "15/03/2095;CompraTesteImportacao;MercadoTesteImportacao;"
        "Despesa;50,00\r\n"
    )

    response = client.post(
        "/transactions/import.csv",
        files={
            "file": (
                "duplicadas.csv",
                io.BytesIO(content.encode("utf-8")),
                "text/csv",
            )
        },
    )

    assert response.status_code == 200
    data = response.json()

    assert data["importadas"] == 1
    assert data["duplicadas"] == 1
    assert data["invalidas"] == 0

    with SessionLocal() as db:
        transactions = (
            db.query(TransactionModel)
            .filter(
                TransactionModel.description
                == "CompraTesteImportacao",
                TransactionModel.transaction_date
                == date(2095, 3, 15),
            )
            .all()
        )

        created_transaction_ids.extend(
            transaction.id for transaction in transactions
        )


def test_import_csv_reports_invalid_rows():
    content = (
        "Data;Descrição;Categoria;Tipo;Valor (R$)\r\n"
        "data-inválida;Compra;Mercado;Despesa;50,00\r\n"
        "15/03/2095;Compra;Mercado;Transferência;50,00\r\n"
    )

    response = client.post(
        "/transactions/import.csv",
        files={
            "file": (
                "invalidas.csv",
                io.BytesIO(content.encode("utf-8")),
                "text/csv",
            )
        },
    )

    assert response.status_code == 200
    data = response.json()

    assert data["importadas"] == 0
    assert data["duplicadas"] == 0
    assert data["invalidas"] == 2
    assert len(data["detalhes_invalidos"]) == 2


def test_import_csv_rejects_missing_columns():
    content = (
        "Data;Descrição;Categoria\r\n"
        "15/03/2095;Compra;Mercado\r\n"
    )

    response = client.post(
        "/transactions/import.csv",
        files={
            "file": (
                "incompleto.csv",
                io.BytesIO(content.encode("utf-8")),
                "text/csv",
            )
        },
    )

    assert response.status_code == 422
