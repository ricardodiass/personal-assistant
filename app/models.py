from datetime import date, datetime
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Integer,
    ForeignKey,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class UserModel(Base):
    __tablename__ = "users"

    __table_args__ = (
        UniqueConstraint(
            "whatsapp_number",
            name="uq_users_whatsapp_number",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    display_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    whatsapp_number: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )


class DashboardAccessTokenModel(Base):
    __tablename__ = "dashboard_access_tokens"

    __table_args__ = (
        UniqueConstraint(
            "token_hash",
            name="uq_dashboard_access_tokens_token_hash",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey(
            "users.id",
            ondelete="CASCADE",
            name="fk_dashboard_access_tokens_user_id_users",
        ),
        nullable=False,
    )
    token_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    used_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )


class TaskModel(Base):
    __tablename__ = "tasks"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
    )
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey(
            "users.id",
            ondelete="CASCADE",
            name="fk_tasks_user_id_users",
        ),
        nullable=False,
        default="default",
    )
    title: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )
    description: Mapped[str] = mapped_column(
        Text,
        default="",
        nullable=False,
    )
    completed: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )


class TransactionModel(Base):
    __tablename__ = "transactions"

    __table_args__ = (
        UniqueConstraint(
            "recurring_transaction_id",
            "recurrence_date",
            name="uq_transaction_recurring_occurrence",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey(
            "users.id",
            ondelete="CASCADE",
            name="fk_transactions_user_id_users",
        ),
        nullable=False,
        default="default",
    )
    type: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
    )
    description: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )
    amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )
    category: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )
    transaction_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        default=date.today,
    )
    recurring_transaction_id: Mapped[str | None] = mapped_column(
        ForeignKey("recurring_transactions.id"),
        nullable=True,
    )
    recurrence_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )


class RecurringTransactionModel(Base):
    __tablename__ = "recurring_transactions"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey(
            "users.id",
            ondelete="CASCADE",
            name="fk_recurring_transactions_user_id_users",
        ),
        nullable=False,
        default="default",
    )
    type: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
    )
    description: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )
    amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )
    category: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )
    frequency: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
    )
    start_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )
    next_run_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )
    end_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )
    active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )


class BudgetModel(Base):
    __tablename__ = "budgets"

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "category",
            "year",
            "month",
            name="uq_budget_user_category_year_month",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey(
            "users.id",
            ondelete="CASCADE",
            name="fk_budgets_user_id_users",
        ),
        nullable=False,
        default="default",
    )
    category: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )
    year: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    month: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    monthly_limit: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )


class WhatsAppMessageModel(Base):
    __tablename__ = "whatsapp_messages"

    message_id: Mapped[str] = mapped_column(
        String(255),
        primary_key=True,
    )
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey(
            "users.id",
            ondelete="CASCADE",
            name="fk_whatsapp_messages_user_id_users",
        ),
        nullable=False,
        default="default",
    )
    sender: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )
    message_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )
    message_text: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        String(20),
        default="received",
        nullable=False,
    )
    transaction_id: Mapped[str | None] = mapped_column(
        ForeignKey("transactions.id"),
        nullable=True,
    )



class FinancialProfileModel(Base):
    __tablename__ = "financial_profile"

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            name="uq_financial_profile_user_id",
        ),
    )

    # Registro único do perfil padrão do usuário.
    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
    )
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey(
            "users.id",
            ondelete="CASCADE",
            name="fk_financial_profile_user_id_users",
        ),
        nullable=False,
        default="default",
    )
    emergency_reserve_balance: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        default=Decimal("0.00"),
    )
    high_interest_debt_balance: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        default=Decimal("0.00"),
    )
    upcoming_commitments: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        default=Decimal("0.00"),
    )
    reserve_months: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=6,
    )
    investment_rate_percent: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        nullable=False,
        default=Decimal("20.00"),
    )



class FinancialGoalModel(Base):
    __tablename__ = "financial_goals"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey(
            "users.id",
            ondelete="CASCADE",
            name="fk_financial_goals_user_id_users",
        ),
        nullable=False,
        default="default",
    )
    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    goal_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="other",
    )
    target_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )
    target_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )


class FinancialContributionModel(Base):
    __tablename__ = "financial_contributions"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    goal_id: Mapped[str] = mapped_column(
        ForeignKey("financial_goals.id", ondelete="CASCADE"),
        nullable=False,
    )
    amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )
    contribution_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )
    notes: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
