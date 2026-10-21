import csv
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from io import StringIO
from typing import Literal

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Query,
    Response,
    UploadFile,
)
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.core.database import get_db
from app.models import (
    BudgetModel,
    RecurringTransactionModel,
    TransactionModel,
    UserModel,
)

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
    description: str | None = Field(default=None, min_length=1, max_length=200)
    amount: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    category: str | None = Field(default=None, min_length=1, max_length=50)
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
    current_user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    transaction = TransactionModel(
        user_id=current_user.id,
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
    current_user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if data_inicio and data_fim and data_inicio > data_fim:
        raise HTTPException(
            status_code=422,
            detail="A data inicial não pode ser posterior à data final.",
        )

    query = db.query(TransactionModel).filter(
        TransactionModel.user_id == current_user.id
    )

    if tipo is not None:
        query = query.filter(TransactionModel.type == tipo)

    if categoria is not None:
        query = query.filter(TransactionModel.category == categoria)

    if data_inicio is not None:
        query = query.filter(TransactionModel.transaction_date >= data_inicio)

    if data_fim is not None:
        query = query.filter(TransactionModel.transaction_date <= data_fim)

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
    current_user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if data_inicio and data_fim and data_inicio > data_fim:
        raise HTTPException(
            status_code=422,
            detail="A data inicial não pode ser posterior à data final.",
        )

    query = db.query(TransactionModel).filter(
        TransactionModel.user_id == current_user.id
    )

    if tipo is not None:
        query = query.filter(TransactionModel.type == tipo)

    if categoria is not None:
        query = query.filter(TransactionModel.category == categoria)

    if data_inicio is not None:
        query = query.filter(TransactionModel.transaction_date >= data_inicio)

    if data_fim is not None:
        query = query.filter(TransactionModel.transaction_date <= data_fim)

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

    writer.writerow(
        [
            "Data",
            "Descrição",
            "Categoria",
            "Tipo",
            "Valor (R$)",
        ]
    )

    for transaction in transactions:
        writer.writerow(
            [
                transaction.transaction_date.strftime("%d/%m/%Y"),
                safe_text(transaction.description),
                safe_text(transaction.category),
                "Receita" if transaction.type == "receita" else "Despesa",
                f"{transaction.amount:.2f}".replace(".", ","),
            ]
        )

    content = "\ufeff" + buffer.getvalue()

    return Response(
        content=content,
        media_type="text/csv",
        headers={
            "Content-Disposition": 'attachment; filename="movimentacoes.csv"',
            "X-Exported-Records": str(len(transactions)),
        },
    )


@router.post("/import.csv")
def import_transactions_csv(
    file: UploadFile = File(...),
    current_user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=400,
            detail="Envie um arquivo com extensão .csv.",
        )

    try:
        content = file.file.read().decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=400,
            detail="O arquivo deve utilizar codificação UTF-8.",
        )

    if not content.strip():
        raise HTTPException(
            status_code=400,
            detail="O arquivo CSV está vazio.",
        )

    reader = csv.DictReader(
        StringIO(content, newline=""),
        delimiter=";",
    )

    required_columns = {
        "Data",
        "Descrição",
        "Categoria",
        "Tipo",
        "Valor (R$)",
    }

    if not reader.fieldnames or not required_columns.issubset(set(reader.fieldnames)):
        raise HTTPException(
            status_code=422,
            detail=(
                "Cabeçalhos inválidos. Utilize: Data;Descrição;"
                "Categoria;Tipo;Valor (R$)."
            ),
        )

    imported = 0
    duplicates = 0
    invalid = []

    seen = set()
    pending = []

    # Carrega as transações existentes para evitar reimportações.
    existing_transactions = (
        db.query(TransactionModel)
        .filter(TransactionModel.user_id == current_user.id)
        .all()
    )

    existing_keys = {
        (
            transaction.type,
            transaction.description.strip().casefold(),
            transaction.category.strip().casefold(),
            transaction.transaction_date,
            Decimal(str(transaction.amount)),
        )
        for transaction in existing_transactions
    }

    for line_number, row in enumerate(reader, start=2):
        try:
            transaction_date = datetime.strptime(
                (row.get("Data") or "").strip(),
                "%d/%m/%Y",
            ).date()

            description = (row.get("Descrição") or "").strip()
            category = (row.get("Categoria") or "").strip()
            transaction_type = (row.get("Tipo") or "").strip().lower()

            amount_text = (row.get("Valor (R$)") or "").strip()

            # Aceita valores brasileiros como 125,50 ou 1.250,50.
            if not amount_text:
                raise ValueError("O valor não pode estar vazio.")

            if "," in amount_text:
                if amount_text.count(",") != 1:
                    raise ValueError("Formato de valor inválido.")

                integer_part, decimal_part = amount_text.split(",")

                if (
                    not integer_part
                    or not integer_part.isdigit()
                    or (decimal_part and not decimal_part.isdigit())
                    or len(decimal_part) not in (1, 2)
                ):
                    raise ValueError("Formato de valor inválido.")

                amount_text = integer_part + "." + decimal_part
            elif not amount_text.isdigit():
                raise ValueError(
                    "Informe o valor no formato brasileiro, por exemplo 125,50."
                )

            if transaction_type not in ("receita", "despesa"):
                raise ValueError("Tipo deve ser Receita ou Despesa.")

            amount = Decimal(amount_text)

            if not description or len(description) > 200:
                raise ValueError("Descrição vazia ou maior que 200 caracteres.")

            if not category or len(category) > 50:
                raise ValueError("Categoria vazia ou maior que 50 caracteres.")

            if not amount.is_finite() or amount <= 0:
                raise ValueError("O valor deve ser maior que zero.")

            if amount.as_tuple().exponent < -2:
                raise ValueError("O valor pode ter no máximo duas casas decimais.")

            if amount >= Decimal(10000000000):
                raise ValueError("O valor excede o limite permitido.")

            key = (
                transaction_type,
                description.casefold(),
                category.casefold(),
                transaction_date,
                amount,
            )

            # Detecta duplicatas no banco ou repetidas no próprio arquivo.
            if key in existing_keys or key in seen:
                duplicates += 1
                continue

            seen.add(key)

            pending.append(
                TransactionModel(
                    user_id=current_user.id,
                    type=transaction_type,
                    description=description,
                    amount=amount,
                    category=category,
                    transaction_date=transaction_date,
                )
            )

        except (ValueError, InvalidOperation, TypeError) as exc:
            invalid.append(
                {
                    "linha": line_number,
                    "erro": str(exc) or "Dados inválidos.",
                }
            )

    if pending:
        db.add_all(pending)
        db.commit()
        imported = len(pending)

    return {
        "importadas": imported,
        "duplicadas": duplicates,
        "invalidas": len(invalid),
        "detalhes_invalidos": invalid,
    }


@router.get("/paginated", response_model=TransactionPageResponse)
def list_transactions_paginated(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    tipo: Literal["receita", "despesa"] | None = None,
    categoria: str | None = Query(default=None, min_length=1, max_length=50),
    data_inicio: date | None = None,
    data_fim: date | None = None,
    current_user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if data_inicio and data_fim and data_inicio > data_fim:
        raise HTTPException(
            status_code=422,
            detail="A data inicial não pode ser posterior à data final.",
        )

    query = db.query(TransactionModel).filter(
        TransactionModel.user_id == current_user.id
    )

    if tipo is not None:
        query = query.filter(TransactionModel.type == tipo)

    if categoria is not None:
        query = query.filter(TransactionModel.category == categoria)

    if data_inicio is not None:
        query = query.filter(TransactionModel.transaction_date >= data_inicio)

    if data_fim is not None:
        query = query.filter(TransactionModel.transaction_date <= data_fim)

    total = query.count()

    # Categorias disponíveis para o período e tipo selecionados.
    # A consulta não limita as opções às linhas da página atual.
    categories_query = (
        db.query(TransactionModel.category)
        .filter(TransactionModel.user_id == current_user.id)
        .distinct()
    )

    if tipo is not None:
        categories_query = categories_query.filter(TransactionModel.type == tipo)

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
        for row in categories_query.order_by(TransactionModel.category.asc()).all()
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
    current_user: UserModel = Depends(get_current_user),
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
            TransactionModel.user_id == current_user.id,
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
    current_user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    transaction = (
        db.query(TransactionModel)
        .filter(
            TransactionModel.id == transaction_id,
            TransactionModel.user_id == current_user.id,
        )
        .first()
    )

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
    current_user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    transaction = (
        db.query(TransactionModel)
        .filter(
            TransactionModel.id == transaction_id,
            TransactionModel.user_id == current_user.id,
        )
        .first()
    )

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
    current_user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    transaction = (
        db.query(TransactionModel)
        .filter(
            TransactionModel.id == transaction_id,
            TransactionModel.user_id == current_user.id,
        )
        .first()
    )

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
    current_user: UserModel = Depends(get_current_user),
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
            TransactionModel.user_id == current_user.id,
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

class CategoryRenameRequest(BaseModel):
    current_category: str = Field(min_length=1, max_length=50)
    new_category: str = Field(min_length=1, max_length=50)

    @model_validator(mode="after")
    def normalize_categories(self):
        self.current_category = self.current_category.strip()
        self.new_category = self.new_category.strip()

        if not self.current_category or not self.new_category:
            raise ValueError("Informe o nome atual e o novo nome da categoria.")

        if self.current_category.casefold() == self.new_category.casefold():
            raise ValueError("O novo nome deve ser diferente do nome atual.")

        return self


class CategoryRenameResponse(BaseModel):
    current_category: str
    new_category: str
    transactions_updated: int
    budgets_updated: int
    recurring_transactions_updated: int


@router.patch("/categories/rename", response_model=CategoryRenameResponse)
def rename_category(
    data: CategoryRenameRequest,
    current_user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    old_name = data.current_category
    new_name = data.new_category

    transactions_query = db.query(TransactionModel).filter(
        TransactionModel.user_id == current_user.id,
        TransactionModel.category == old_name,
    )
    budgets_query = db.query(BudgetModel).filter(
        BudgetModel.user_id == current_user.id,
        BudgetModel.category == old_name,
    )
    recurring_query = db.query(RecurringTransactionModel).filter(
        RecurringTransactionModel.user_id == current_user.id,
        RecurringTransactionModel.category == old_name,
    )

    transaction_count = transactions_query.count()
    source_budgets = budgets_query.all()
    recurring_count = recurring_query.count()

    if not transaction_count and not source_budgets and not recurring_count:
        raise HTTPException(
            status_code=404,
            detail="A categoria não foi encontrada nos seus dados financeiros.",
        )

    # Não permite violar a chave única de orçamento por categoria, ano e mês.
    source_periods = {
        (budget.year, budget.month)
        for budget in source_budgets
    }
    destination_periods = set(
        db.query(BudgetModel.year, BudgetModel.month)
        .filter(
            BudgetModel.user_id == current_user.id,
            BudgetModel.category == new_name,
        )
        .all()
    )
    conflicting_periods = sorted(source_periods & destination_periods)

    if conflicting_periods:
        year, month = conflicting_periods[0]
        raise HTTPException(
            status_code=409,
            detail=(
                f"Já existe um orçamento para '{new_name}' em "
                f"{month:02d}/{year}. Resolva esse conflito antes "
                "de renomear a categoria."
            ),
        )

    try:
        transactions_updated = transactions_query.update(
            {TransactionModel.category: new_name},
            synchronize_session=False,
        )
        budgets_updated = budgets_query.update(
            {BudgetModel.category: new_name},
            synchronize_session=False,
        )
        recurring_updated = recurring_query.update(
            {RecurringTransactionModel.category: new_name},
            synchronize_session=False,
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail=(
                "Não foi possível renomear a categoria por causa "
                "de um conflito com dados existentes."
            ),
        ) from exc

    return {
        "current_category": old_name,
        "new_category": new_name,
        "transactions_updated": transactions_updated,
        "budgets_updated": budgets_updated,
        "recurring_transactions_updated": recurring_updated,
    }
