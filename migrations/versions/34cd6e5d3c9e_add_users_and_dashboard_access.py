"""add users and dashboard access

Revision ID: 34cd6e5d3c9e
Revises: 3277c2e7c67e
Create Date: 2026-10-15
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "34cd6e5d3c9e"
down_revision: Union[str, Sequence[str], None] = "3277c2e7c67e"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


USER_OWNED_TABLES = (
    "tasks",
    "transactions",
    "recurring_transactions",
    "budgets",
    "whatsapp_messages",
    "financial_profile",
    "financial_goals",
)


def upgrade() -> None:
    # Usuários. O telefone é opcional nesta migração para que
    # o proprietário inicial possa ser associado com segurança
    # à configuração do WhatsApp em uma etapa posterior.
    op.create_table(
        "users",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("display_name", sa.String(length=100), nullable=False),
        sa.Column("whatsapp_number", sa.String(length=30), nullable=True),
        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.true(),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "whatsapp_number",
            name="uq_users_whatsapp_number",
        ),
    )

    # Preserva os registros existentes sob um proprietário inicial.
    op.bulk_insert(
        sa.table(
            "users",
            sa.column("id", sa.String(length=36)),
            sa.column("display_name", sa.String(length=100)),
            sa.column("whatsapp_number", sa.String(length=30)),
            sa.column("is_active", sa.Boolean()),
        ),
        [
            {
                "id": "default",
                "display_name": "Usuário principal",
                "whatsapp_number": None,
                "is_active": True,
            }
        ],
    )

    # Tokens de acesso ao dashboard: somente o hash será armazenado.
    op.create_table(
        "dashboard_access_tokens",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_dashboard_access_tokens_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "token_hash",
            name="uq_dashboard_access_tokens_token_hash",
        ),
    )
    op.create_index(
        "ix_dashboard_access_tokens_user_id",
        "dashboard_access_tokens",
        ["user_id"],
    )
    op.create_index(
        "ix_dashboard_access_tokens_expires_at",
        "dashboard_access_tokens",
        ["expires_at"],
    )

    # Adiciona user_id às tabelas existentes, preenchendo todos os
    # registros atuais antes de tornar a coluna obrigatória.
    for table_name in USER_OWNED_TABLES:
        op.add_column(
            table_name,
            sa.Column("user_id", sa.String(length=36), nullable=True),
        )

        op.execute(
            sa.text(
                f'UPDATE "{table_name}" '
                'SET user_id = :initial_user_id '
                "WHERE user_id IS NULL"
            ).bindparams(initial_user_id="default")
        )

        op.alter_column(
            table_name,
            "user_id",
            existing_type=sa.String(length=36),
            nullable=False,
        )

        op.create_foreign_key(
            f"fk_{table_name}_user_id_users",
            table_name,
            "users",
            ["user_id"],
            ["id"],
            ondelete="CASCADE",
        )

        op.create_index(
            f"ix_{table_name}_user_id",
            table_name,
            ["user_id"],
        )

    op.create_unique_constraint(
        "uq_financial_profile_user_id",
        "financial_profile",
        ["user_id"],
    )

    # A restrição anterior impedia usuários distintos de usarem
    # a mesma categoria de orçamento no mesmo mês.
    op.drop_constraint(
        "uq_budget_category_year_month",
        "budgets",
        type_="unique",
    )
    op.create_unique_constraint(
        "uq_budget_user_category_year_month",
        "budgets",
        ["user_id", "category", "year", "month"],
    )


def downgrade() -> None:
    # A reversão é apropriada para um ambiente em que ainda não
    # existam dados de múltiplos usuários.
    op.drop_constraint(
        "uq_budget_user_category_year_month",
        "budgets",
        type_="unique",
    )

    op.drop_constraint(
        "uq_financial_profile_user_id",
        "financial_profile",
        type_="unique",
    )

    for table_name in reversed(USER_OWNED_TABLES):
        op.drop_index(
            f"ix_{table_name}_user_id",
            table_name=table_name,
        )
        op.drop_constraint(
            f"fk_{table_name}_user_id_users",
            table_name,
            type_="foreignkey",
        )
        op.drop_column(table_name, "user_id")

    op.create_unique_constraint(
        "uq_budget_category_year_month",
        "budgets",
        ["category", "year", "month"],
    )

    op.drop_index(
        "ix_dashboard_access_tokens_expires_at",
        table_name="dashboard_access_tokens",
    )
    op.drop_index(
        "ix_dashboard_access_tokens_user_id",
        table_name="dashboard_access_tokens",
    )
    op.drop_table("dashboard_access_tokens")
    op.drop_table("users")
