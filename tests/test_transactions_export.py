import csv
import io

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


def create_transaction(data, created_ids):
    response = client.post("/transactions/", json=data)

    if response.status_code == 201:
        created_ids.append(response.json()["id"])

    return response


def parse_csv(response):
    text = response.content.decode("utf-8-sig")

    return list(
        csv.reader(
            io.StringIO(text, newline=""),
            delimiter=";",
        )
    )


def test_export_csv_returns_correct_content_and_applies_filters(
    created_transaction_ids,
):
    matching = create_transaction(
        {
            "type": "despesa",
            "description": 'Compra "especial"; café',
            "amount": "45.90",
            "category": "ExportCsvFiltroTeste",
            "transaction_date": "2095-03-15",
        },
        created_transaction_ids,
    )

    other_type = create_transaction(
        {
            "type": "receita",
            "description": "Receita que deve ficar fora",
            "amount": "500.00",
            "category": "ExportCsvFiltroTeste",
            "transaction_date": "2095-03-16",
        },
        created_transaction_ids,
    )

    other_period = create_transaction(
        {
            "type": "despesa",
            "description": "Despesa fora do período",
            "amount": "25.00",
            "category": "ExportCsvFiltroTeste",
            "transaction_date": "2095-04-01",
        },
        created_transaction_ids,
    )

    assert matching.status_code == 201
    assert other_type.status_code == 201
    assert other_period.status_code == 201

    response = client.get(
        "/transactions/export.csv",
        params={
            "tipo": "despesa",
            "categoria": "ExportCsvFiltroTeste",
            "data_inicio": "2095-03-01",
            "data_fim": "2095-03-31",
        },
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert "attachment" in response.headers["content-disposition"].lower()
    assert response.content.startswith(b"\xef\xbb\xbf")

    rows = parse_csv(response)

    assert rows[0] == [
        "Data",
        "Descrição",
        "Categoria",
        "Tipo",
        "Valor (R$)",
    ]

    assert rows[1:] == [[
        "15/03/2095",
        'Compra "especial"; café',
        "ExportCsvFiltroTeste",
        "Despesa",
        "45,90",
    ]]

    assert len(rows) == 2


def test_export_csv_includes_all_records_beyond_one_page(
    created_transaction_ids,
):
    category = "ExportCsvMaisDeCemTeste"

    for index in range(105):
        response = create_transaction(
            {
                "type": "despesa",
                "description": f"MovimentacaoExportCsv-{index:03d}",
                "amount": "10.00",
                "category": category,
                "transaction_date": "2094-04-15",
            },
            created_transaction_ids,
        )

        assert response.status_code == 201

    response = client.get(
        "/transactions/export.csv",
        params={
            "categoria": category,
            "data_inicio": "2094-04-01",
            "data_fim": "2094-04-30",
        },
    )

    assert response.status_code == 200

    rows = parse_csv(response)

    # Uma linha de cabeçalho mais todas as 105 movimentações.
    assert len(rows) == 106
    assert all(row[2] == category for row in rows[1:])
    assert all(row[4] == "10,00" for row in rows[1:])


def test_export_csv_rejects_invalid_date_range():
    response = client.get(
        "/transactions/export.csv",
        params={
            "data_inicio": "2095-03-31",
            "data_fim": "2095-03-01",
        },
    )

    assert response.status_code == 422
