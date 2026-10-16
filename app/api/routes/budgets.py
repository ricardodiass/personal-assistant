import hmac
from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import (
    APIRouter,
    Depends,
    Header,
    HTTPException,
    Query,
)
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.core.database import get_db
from app.core.settings import settings
from app.models import BudgetModel, TransactionModel, UserModel
from app.services.whatsapp import (
    WhatsAppAPIError,
    WhatsAppConfigurationError,
    send_text_message,
)


router = APIRouter(
    prefix="/budgets",
    tags=["Orçamentos mensais"],
)


class BudgetCreate(BaseModel):
    category: str = Field(min_length=1, max_length=50)
    year: int = Field(ge=2000, le=2100)
    month: int = Field(ge=1, le=12)
    monthly_limit: Decimal = Field(
        gt=0,
        max_digits=12,
        decimal_places=2,
    )


class BudgetResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    category: str
    year: int
    month: int
    monthly_limit: Decimal


class BudgetStatusResponse(BudgetResponse):
    total_despesas: Decimal
    valor_restante: Decimal
    percentual_utilizado: Decimal
    status: Literal[
        "normal",
        "alerta",
        "limite_atingido",
        "limite_ultrapassado",
    ]


def calculate_budget_status(
    monthly_limit: Decimal,
    total_despesas: Decimal,
) -> dict:
    percentual = (
        total_despesas / monthly_limit * Decimal("100")
    ).quantize(Decimal("0.01"))

    if total_despesas > monthly_limit:
        status = "limite_ultrapassado"
    elif total_despesas == monthly_limit:
        status = "limite_atingido"
    elif percentual >= Decimal("80"):
        status = "alerta"
    else:
        status = "normal"

    return {
        "total_despesas": total_despesas,
        "valor_restante": monthly_limit - total_despesas,
        "percentual_utilizado": percentual,
        "status": status,
    }


def get_budget_spending(
    db: Session,
    user_id: str,
    category: str,
    year: int,
    month: int,
) -> Decimal:
    start_date = date(year, month, 1)

    if month == 12:
        end_date = date(year + 1, 1, 1)
    else:
        end_date = date(year, month + 1, 1)

    total = (
        db.query(func.sum(TransactionModel.amount))
        .filter(
            TransactionModel.user_id == user_id,
            TransactionModel.type == "despesa",
            TransactionModel.category == category,
            TransactionModel.transaction_date >= start_date,
            TransactionModel.transaction_date < end_date,
        )
        .scalar()
    )

    return total or Decimal("0.00")


def format_brl(value: Decimal) -> str:
    formatted = f"{value:,.2f}"
    formatted = (
        formatted.replace(",", "X")
        .replace(".", ",")
        .replace("X", ".")
    )
    return f"R$ {formatted}"


@router.post("/", response_model=BudgetResponse, status_code=201)
def create_budget(
    data: BudgetCreate,
    current_user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing = (
        db.query(BudgetModel)
        .filter(
            BudgetModel.user_id == current_user.id,
            BudgetModel.category == data.category,
            BudgetModel.year == data.year,
            BudgetModel.month == data.month,
        )
        .first()
    )

    if existing:
        raise HTTPException(
            status_code=409,
            detail="Já existe um orçamento para essa categoria nesse mês.",
        )

    budget = BudgetModel(
        user_id=current_user.id,
        **data.model_dump(),
    )

    db.add(budget)
    db.commit()
    db.refresh(budget)

    return budget


@router.get("/", response_model=list[BudgetStatusResponse])
def list_budgets(
    year: int = Query(..., ge=2000, le=2100),
    month: int = Query(..., ge=1, le=12),
    current_user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    budgets = (
        db.query(BudgetModel)
        .filter(
            BudgetModel.user_id == current_user.id,
            BudgetModel.year == year,
            BudgetModel.month == month,
        )
        .order_by(BudgetModel.category.asc())
        .all()
    )

    results = []

    for budget in budgets:
        total_despesas = get_budget_spending(
            db=db,
            user_id=current_user.id,
            category=budget.category,
            year=budget.year,
            month=budget.month,
        )

        status_data = calculate_budget_status(
            budget.monthly_limit,
            total_despesas,
        )

        results.append(
            {
                "id": budget.id,
                "category": budget.category,
                "year": budget.year,
                "month": budget.month,
                "monthly_limit": budget.monthly_limit,
                **status_data,
            }
        )

    return results


@router.post("/{budget_id}/notify")
async def notify_budget_alert(
    budget_id: str,
    x_alert_token: str | None = Header(
        default=None,
        alias="X-Alert-Token",
    ),
    db: Session = Depends(get_db),
):
    configured_token = settings.whatsapp_alert_trigger_token

    if not configured_token:
        raise HTTPException(
            status_code=503,
            detail="A autorização para alertas não está configurada.",
        )

    if (
        not x_alert_token
        or not hmac.compare_digest(x_alert_token, configured_token)
    ):
        raise HTTPException(
            status_code=401,
            detail="Chave de autorização inválida.",
        )

    if not settings.whatsapp_alert_recipient:
        raise HTTPException(
            status_code=503,
            detail="O destinatário dos alertas não está configurado.",
        )

    if (
        not settings.whatsapp_access_token
        or not settings.whatsapp_phone_number_id
    ):
        raise HTTPException(
            status_code=503,
            detail=(
                "As credenciais da WhatsApp Cloud API "
                "não estão configuradas."
            ),
        )

    budget = db.get(BudgetModel, budget_id)

    if budget is None:
        raise HTTPException(
            status_code=404,
            detail="Orçamento não encontrado.",
        )

    total_despesas = get_budget_spending(
        db=db,
        user_id=budget.user_id,
        category=budget.category,
        year=budget.year,
        month=budget.month,
    )

    status_data = calculate_budget_status(
        budget.monthly_limit,
        total_despesas,
    )

    status = status_data["status"]

    if status == "normal":
        return {
            "sent": False,
            "status": status,
            "detail": (
                "O orçamento ainda não atingiu "
                "o limite de alerta."
            ),
        }

    status_labels = {
        "alerta": "Próximo do limite",
        "limite_atingido": "Limite atingido",
        "limite_ultrapassado": "Limite ultrapassado",
    }

    message = (
        f"Alerta de orçamento\n\n"
        f"Categoria: {budget.category}\n"
        f"Período: {budget.month:02d}/{budget.year}\n"
        f"Limite: {format_brl(budget.monthly_limit)}\n"
        f"Gasto: {format_brl(total_despesas)}\n"
        f"Utilizado: {status_data['percentual_utilizado']}%\n"
        f"Restante: {format_brl(status_data['valor_restante'])}\n"
        f"Status: {status_labels[status]}"
    )

    try:
        await send_text_message(
            settings.whatsapp_alert_recipient,
            message,
        )
    except WhatsAppConfigurationError as exc:
        raise HTTPException(
            status_code=503,
            detail="O serviço de WhatsApp não está configurado.",
        ) from exc
    except WhatsAppAPIError as exc:
        raise HTTPException(
            status_code=502,
            detail="Não foi possível enviar o alerta pelo WhatsApp.",
        ) from exc

    return {
        "sent": True,
        "category": budget.category,
        "status": status,
        "percentual_utilizado": status_data["percentual_utilizado"],
    }


class BudgetUpdate(BaseModel):
    monthly_limit: Decimal = Field(
        gt=0,
        max_digits=12,
        decimal_places=2,
    )


@router.patch("/{budget_id}", response_model=BudgetResponse)
def update_budget(
    budget_id: str,
    data: BudgetUpdate,
    current_user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    budget = (
        db.query(BudgetModel)
        .filter(
            BudgetModel.id == budget_id,
            BudgetModel.user_id == current_user.id,
        )
        .first()
    )

    if budget is None:
        raise HTTPException(
            status_code=404,
            detail="Orçamento não encontrado.",
        )

    budget.monthly_limit = data.monthly_limit

    db.commit()
    db.refresh(budget)

    return budget


@router.delete("/{budget_id}")
def delete_budget(
    budget_id: str,
    current_user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    budget = (
        db.query(BudgetModel)
        .filter(
            BudgetModel.id == budget_id,
            BudgetModel.user_id == current_user.id,
        )
        .first()
    )

    if budget is None:
        raise HTTPException(
            status_code=404,
            detail="Orçamento não encontrado.",
        )

    db.delete(budget)
    db.commit()

    return {
        "deleted": True,
        "id": budget_id,
    }
