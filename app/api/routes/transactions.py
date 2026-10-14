import csv
from datetime import date
from io import StringIO
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import TransactionModel


router = APIRouter(
    prefix="/transactions",
    tags=["Transações financeiras"],
)


class TransactionCreate(BaseModel):
    type: Literal["receita", "despesa"]
    description: str = Field(min_length=1, max_length=200)
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    category: str = Field(min_length=1, max_length=50)
    transaction_date: date = Field(default_factory=date.today)


class TransactionUpdate(BaseModel):
    type: Literal["receita", "despesa"] | None = None
    description: str | None = Field(
        default=None, min_length=1, max_length=200
    )
    amount: Decimal | None = Field(
        default=None, gt=0, max_digits=12, decimal_places=2
    )
    category: str | None = Field(
        default=None, min_length=1, max_length=50
    )
    transaction_date: date | None = None

    @model_validator(mode="after")
    def validate_update(self):
        if not self.model_fields_set:
            raise ValueError("Informe pelo menos um campo para atualizar.")

        for field in self.model_fields_set:
            if getattr(self, field) is None:
                raise ValueError("Os campos enviados não podem ser nulos.")

        return self


class TransactionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    type: Literal["receita", "despesa"]
    description: str
    amount: Decimal
    category: str
    transaction_date: date


class MonthlySummaryResponse(BaseModel):
    year: int
    month: int
    total_receitas: Decimal
    total_despesas: Decimal
    saldo: Decimal


class TransactionPageResponse(BaseModel):
    items: list[TransactionResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
    categories: list[str]


@router.post("/", response_model=TransactionResponse, status_code=201)
def create_transaction(
    data: TransactionCreate,
    db: Session = Depends(get_db),
):
    transaction = TransactionModel(
        type=data.type,
        description=data.description,
        amount=data.amount,
        category=data.category,
        transaction_date=data.transaction_date,
    )

    db.add(transaction)
    db.commit()
    db.refresh(transaction)

    return transaction


@router.get("/", response_model=list[TransactionResponse])
def list_transactions(
    tipo: Literal["receita", "despesa"] | None = None,
    categoria: str | None = Query(default=None, min_length=1, max_length=50),
    data_inicio: date | None = None,
    data_fim: date | None = None,
    db: Session = Depends(get_db),
):
    if data_inicio and data_fim and data_inicio > data_fim:
        raise HTTPException(
            status_code=422,
            detail="A data inicial não pode ser posterior à data final.",
        )

    query = db.query(TransactionModel)

    if tipo is not None:
        query = query.filter(TransactionModel.type == tipo)

    if categoria is not None:
        query = query.filter(TransactionModel.category == categoria)

    if data_inicio is not None:
        query = query.filter(
            TransactionModel.transaction_date >= data_inicio
        )

    if data_fim is not None:
        query = query.filter(
            TransactionModel.transaction_date <= data_fim
        )

    return query.order_by(
        TransactionModel.transaction_date.desc(),
        TransactionModel.id.desc(),
    ).all()


@router.get("/export.csv", response_class=Response)
def export_transactions_csv(
    tipo: Literal["receita", "despesa"] | None = None,
    categoria: str | None = Query(default=None, min_length=1, max_length=50),
    data_inicio: date | None = None,
    data_fim: date | None = None,
    db: Session = Depends(get_db),
):
    if data_inicio and data_fim and data_inicio > data_fim:
        raise HTTPException(
            status_code=422,
            detail="A data inicial não pode ser posterior à data final.",
        )

    query = db.query(TransactionModel)

    if tipo is not None:
        query = query.filter(TransactionModel.type == tipo)

    if categoria is not None:
        query = query.filter(TransactionModel.category == categoria)

    if data_inicio is not None:
        query = query.filter(
            TransactionModel.transaction_date >= data_inicio
        )

    if data_fim is not None:
        query = query.filter(
            TransactionModel.transaction_date <= data_fim
        )

    transactions = query.order_by(
        TransactionModel.transaction_date.desc(),
        TransactionModel.id.desc(),
    ).all()

    def safe_text(value):
        text = str(value or "")
        if text.lstrip().startswith(("=", "+", "-", "@")):
            return "'" + text
        if text.startswith(("\\t", "\\r", "\\n")):
            return "'" + text
        return text

    buffer = StringIO(newline="")
    writer = csv.writer(
        buffer,
        delimiter=";",
        lineterminator="\r\n",
    )

    writer.writerow([
        "Data",
        "Descrição",
        "Categoria",
        "Tipo",
        "Valor (R$)",
    ])

    for transaction in transactions:
        writer.writerow([
            transaction.transaction_date.strftime("%d/%m/%Y"),
            safe_text(transaction.description),
            safe_text(transaction.category),
            "Receita" if transaction.type == "receita" else "Despesa",
            f"{transaction.amount:.2f}".replace(".", ","),
        ])

    content = "\ufeff" + buffer.getvalue()

    return Response(
        content=content,
        media_type="text/csv",
        headers={
            "Content-Disposition": 'attachment; filename="movimentacoes.csv"',
            "X-Exported-Records": str(len(transactions)),
        },
    )


@router.get("/paginated", response_model=TransactionPageResponse)
def list_transactions_paginated(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    tipo: Literal["receita", "despesa"] | None = None,
    categoria: str | None = Query(default=None, min_length=1, max_length=50),
    data_inicio: date | None = None,
    data_fim: date | None = None,
    db: Session = Depends(get_db),
):
    if data_inicio and data_fim and data_inicio > data_fim:
        raise HTTPException(
            status_code=422,
            detail="A data inicial não pode ser posterior à data final.",
        )

    query = db.query(TransactionModel)

    if tipo is not None:
        query = query.filter(TransactionModel.type == tipo)

    if categoria is not None:
        query = query.filter(TransactionModel.category == categoria)

    if data_inicio is not None:
        query = query.filter(
            TransactionModel.transaction_date >= data_inicio
        )

    if data_fim is not None:
        query = query.filter(
            TransactionModel.transaction_date <= data_fim
        )

    total = query.count()

    # Categorias disponíveis para o período e tipo selecionados.
    # A consulta não limita as opções às linhas da página atual.
    categories_query = db.query(
        TransactionModel.category
    ).distinct()

    if tipo is not None:
        categories_query = categories_query.filter(
            TransactionModel.type == tipo
        )

    if data_inicio is not None:
        categories_query = categories_query.filter(
            TransactionModel.transaction_date >= data_inicio
        )

    if data_fim is not None:
        categories_query = categories_query.filter(
            TransactionModel.transaction_date <= data_fim
        )

    categories = [
        row[0]
        for row in categories_query.order_by(
            TransactionModel.category.asc()
        ).all()
    ]

    transactions = (
        query.order_by(
            TransactionModel.transaction_date.desc(),
            TransactionModel.id.desc(),
        )
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    total_pages = max(1, (total + page_size - 1) // page_size)

    return {
        "items": transactions,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "categories": categories,
    }


@router.get("/summary", response_model=MonthlySummaryResponse)
def monthly_summary(
    year: int = Query(..., ge=2000, le=2100),
    month: int = Query(..., ge=1, le=12),
    db: Session = Depends(get_db),
):
    start_date = date(year, month, 1)

    if month == 12:
        end_date = date(year + 1, 1, 1)
    else:
        end_date = date(year, month + 1, 1)

    results = (
        db.query(
            TransactionModel.type,
            func.sum(TransactionModel.amount),
        )
        .filter(
            TransactionModel.transaction_date >= start_date,
            TransactionModel.transaction_date < end_date,
        )
        .group_by(TransactionModel.type)
        .all()
    )

    total_receitas = Decimal("0.00")
    total_despesas = Decimal("0.00")

    for transaction_type, total in results:
        if transaction_type == "receita":
            total_receitas = total
        elif transaction_type == "despesa":
            total_despesas = total

    return {
        "year": year,
        "month": month,
        "total_receitas": total_receitas,
        "total_despesas": total_despesas,
        "saldo": total_receitas - total_despesas,
    }


@router.get("/{transaction_id}", response_model=TransactionResponse)
def get_transaction(
    transaction_id: str,
    db: Session = Depends(get_db),
):
    transaction = db.get(TransactionModel, transaction_id)

    if transaction is None:
        raise HTTPException(
            status_code=404,
            detail="Transação não encontrada.",
        )

    return transaction


@router.patch("/{transaction_id}", response_model=TransactionResponse)
def update_transaction(
    transaction_id: str,
    data: TransactionUpdate,
    db: Session = Depends(get_db),
):
    transaction = db.get(TransactionModel, transaction_id)

    if transaction is None:
        raise HTTPException(
            status_code=404,
            detail="Transação não encontrada.",
        )

    changes = data.model_dump(exclude_unset=True)

    for field, value in changes.items():
        setattr(transaction, field, value)

    db.commit()
    db.refresh(transaction)

    return transaction


@router.delete("/{transaction_id}", status_code=204)
def delete_transaction(
    transaction_id: str,
    db: Session = Depends(get_db),
):
    transaction = db.get(TransactionModel, transaction_id)

    if transaction is None:
        raise HTTPException(
            status_code=404,
            detail="Transação não encontrada.",
        )

    db.delete(transaction)
    db.commit()

    return Response(status_code=204)


class CategorySummaryItem(BaseModel):
    category: str
    total_despesas: Decimal
    quantidade: int


@router.get(
    "/summary/categories",
    response_model=list[CategorySummaryItem],
)
def category_spending_summary(
    year: int = Query(..., ge=2000, le=2100),
    month: int = Query(..., ge=1, le=12),
    db: Session = Depends(get_db),
):
    start_date = date(year, month, 1)

    if month == 12:
        end_date = date(year + 1, 1, 1)
    else:
        end_date = date(year, month + 1, 1)

    results = (
        db.query(
            TransactionModel.category,
            func.sum(TransactionModel.amount).label("total_despesas"),
            func.count(TransactionModel.id).label("quantidade"),
        )
        .filter(
            TransactionModel.type == "despesa",
            TransactionModel.transaction_date >= start_date,
            TransactionModel.transaction_date < end_date,
        )
        .group_by(TransactionModel.category)
        .order_by(func.sum(TransactionModel.amount).desc())
        .all()
    )

    return [
        {
            "category": category,
            "total_despesas": total_despesas,
            "quantidade": quantidade,
        }
        for category, total_despesas, quantidade in results
    ]
