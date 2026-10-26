import re
import unicodedata
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import (
    FinancialContributionModel,
    FinancialGoalModel,
    TransactionModel,
)

MONTH_NAMES = (
    "janeiro",
    "fevereiro",
    "março",
    "abril",
    "maio",
    "junho",
    "julho",
    "agosto",
    "setembro",
    "outubro",
    "novembro",
    "dezembro",
)

SUMMARY_COMMANDS = {
    "saldo",
    "saldo do mes",
    "resumo financeiro",
    "resumo do mes",
    "resumo mensal",
    "resumo financeiro do mes",
    "qual e meu saldo",
}

EXPENSE_COMMANDS = {
    "gastos",
    "gastos do mes",
    "despesas",
    "despesas do mes",
    "despesas do mes atual",
    "quanto gastei este mes",
    "quanto gastei neste mes",
    "me mostra minhas despesas",
}

PREVIOUS_MONTH_EXPENSE_COMMANDS = {
    "gastos do mes passado",
    "despesas do mes passado",
}

TODAY_EXPENSE_COMMANDS = {
    "gastos de hoje",
    "gastos hoje",
    "despesas de hoje",
    "despesas hoje",
    "quanto gastei hoje",
}

YESTERDAY_EXPENSE_COMMANDS = {
    "gastos de ontem",
    "gastos ontem",
    "despesas de ontem",
    "despesas ontem",
    "quanto gastei ontem",
}

THIS_WEEK_EXPENSE_COMMANDS = {
    "gastos desta semana",
    "despesas desta semana",
    "gastos da semana",
    "despesas da semana",
}

CATEGORY_EXPENSE_QUERY_PATTERNS = (
    re.compile(r"^quanto gastei com (.+)$"),
    re.compile(r"^gastos com (.+)$"),
    re.compile(r"^despesas com (.+)$"),
)


CATEGORY_DATE_RANGE_PATTERN = re.compile(
    r"^(?:quanto gastei com|gastos com|despesas com) "
    r"(.+?) (?:entre(?: os dias)?|do dia) "
    r"(\d{1,2})\s*(?:e|ao)\s*(?:dia\s*)?(\d{1,2})"
    r"(?: deste mes)?$"
)

CATEGORY_NAMED_DATE_RANGE_PATTERN = re.compile(
    r"^(?:quanto gastei com|gastos com|despesas com) "
    r"(.+?) de (\d{1,2}) de "
    r"(janeiro|fevereiro|marco|abril|maio|junho|julho|agosto|"
    r"setembro|outubro|novembro|dezembro) "
    r"a (\d{1,2}) de "
    r"(janeiro|fevereiro|marco|abril|maio|junho|julho|agosto|"
    r"setembro|outubro|novembro|dezembro)$"
)


def normalize_command(text: str) -> str:
    """Normaliza acentos, maiúsculas e pontuação de um comando."""
    normalized = unicodedata.normalize("NFKD", text)
    normalized = normalized.encode("ascii", "ignore").decode("ascii")
    normalized = normalized.casefold()
    return re.sub(r"[^a-z0-9]+", " ", normalized).strip()


def parse_financial_query(text: str | None) -> str | None:
    """Identifica comandos de consulta sem confundi-los com lançamentos."""
    if not text or not text.strip():
        return None

    command = normalize_command(text)

    if command in SUMMARY_COMMANDS:
        return "summary"

    if command in PREVIOUS_MONTH_EXPENSE_COMMANDS:
        return "expenses_previous_month"

    if command in TODAY_EXPENSE_COMMANDS:
        return "expenses_today"

    if command in YESTERDAY_EXPENSE_COMMANDS:
        return "expenses_yesterday"

    if command in THIS_WEEK_EXPENSE_COMMANDS:
        return "expenses_this_week"

    named_range_match = CATEGORY_NAMED_DATE_RANGE_PATTERN.fullmatch(command)
    if named_range_match:
        category = named_range_match.group(1).strip()
        start_day = int(named_range_match.group(2))
        start_month = named_range_match.group(3)
        end_day = int(named_range_match.group(4))
        end_month = named_range_match.group(5)

        if not category or not (1 <= start_day <= 31) or not (1 <= end_day <= 31):
            return None

        return (
            f"expenses_category_named_date_range:"
            f"{start_day}:{start_month}:{end_day}:{end_month}:{category}"
        )

    date_range_match = CATEGORY_DATE_RANGE_PATTERN.fullmatch(command)
    if date_range_match:
        category = date_range_match.group(1).strip()
        start_day = int(date_range_match.group(2))
        end_day = int(date_range_match.group(3))

        if not category or not (1 <= start_day <= end_day <= 31):
            return None

        return f"expenses_category_date_range:{start_day}:{end_day}:{category}"

    category_period = None
    category_command = command

    for suffix, period in (
        (" na semana passada", "previous_week"),
        (" no mes passado", "previous_month"),
        (" nesta semana", "this_week"),
        (" nessa semana", "this_week"),
        (" esta semana", "this_week"),
        (" essa semana", "this_week"),
        (" hoje", "today"),
        (" ontem", "yesterday"),
    ):
        if command.endswith(suffix):
            category_period = period
            category_command = command.removesuffix(suffix)
            break

    for pattern in CATEGORY_EXPENSE_QUERY_PATTERNS:
        match = pattern.fullmatch(category_command)
        if match:
            category = match.group(1).strip()
            if category:
                if category_period == "previous_week":
                    return f"expenses_category_previous_week:{category}"
                if category_period == "previous_month":
                    return f"expenses_category_previous_month:{category}"
                if category_period == "today":
                    return f"expenses_category_today:{category}"
                if category_period == "yesterday":
                    return f"expenses_category_yesterday:{category}"
                if category_period == "this_week":
                    return f"expenses_category_this_week:{category}"
                return f"expenses_category:{category}"

    if command in EXPENSE_COMMANDS:
        return "expenses"

    return None


def resolve_named_date_range(
    start_day: int,
    start_month: str,
    end_day: int,
    end_month: str,
    reference_date: date,
) -> tuple[date, date] | None:
    """Resolve o intervalo mais recente já encerrado com meses por extenso."""
    month_numbers = {
        normalize_command(name): number
        for number, name in enumerate(MONTH_NAMES, start=1)
    }

    start_month_number = month_numbers.get(normalize_command(start_month))
    end_month_number = month_numbers.get(normalize_command(end_month))

    if start_month_number is None or end_month_number is None:
        return None

    for end_year in range(reference_date.year, reference_date.year - 10, -1):
        start_year = end_year - 1 if start_month_number > end_month_number else end_year

        try:
            start_date = date(start_year, start_month_number, start_day)
            end_date = date(end_year, end_month_number, end_day)
        except ValueError:
            continue

        if start_date <= end_date <= reference_date:
            return start_date, end_date

    return None


def format_brl(value: Decimal | float | None) -> str:
    """Formata um valor monetário em reais brasileiros."""
    amount = Decimal(str(value or 0))
    formatted = f"{amount:,.2f}"
    formatted = formatted.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {formatted}"


def get_month_totals(
    db: Session,
    user_id: str,
    reference_date: date | None = None,
) -> dict:
    """Obtém receitas, despesas, aportes e saldo do mês de referência."""
    reference_date = reference_date or date.today()
    start_date = reference_date.replace(day=1)

    if reference_date.month == 12:
        end_date = date(reference_date.year + 1, 1, 1)
    else:
        end_date = date(
            reference_date.year,
            reference_date.month + 1,
            1,
        )

    totals = (
        db.query(
            TransactionModel.type,
            func.sum(TransactionModel.amount),
        )
        .filter(
            TransactionModel.user_id == user_id,
            TransactionModel.transaction_date >= start_date,
            TransactionModel.transaction_date < end_date,
        )
        .group_by(TransactionModel.type)
        .all()
    )

    income = Decimal("0.00")
    expenses = Decimal("0.00")

    for transaction_type, total in totals:
        if transaction_type == "receita":
            income = total or Decimal("0.00")
        elif transaction_type == "despesa":
            expenses = total or Decimal("0.00")

    contributions = db.query(func.sum(FinancialContributionModel.amount)).join(
        FinancialGoalModel,
        FinancialContributionModel.goal_id == FinancialGoalModel.id,
    ).filter(
        FinancialGoalModel.user_id == user_id,
        FinancialContributionModel.contribution_date >= start_date,
        FinancialContributionModel.contribution_date < end_date,
    ).scalar() or Decimal("0.00")

    return {
        "year": reference_date.year,
        "month": reference_date.month,
        "income": income,
        "expenses": expenses,
        "contributions": contributions,
        "balance": income - expenses - contributions,
        "start_date": start_date,
        "end_date": end_date,
    }


def get_previous_month_date(reference_date: date) -> date:
    """Retorna o primeiro dia do mês anterior."""
    if reference_date.month == 1:
        return date(reference_date.year - 1, 12, 1)

    return date(reference_date.year, reference_date.month - 1, 1)


def build_financial_query_reply(
    db: Session,
    user_id: str,
    query_type: str,
    reference_date: date | None = None,
) -> str:
    """Monta a resposta textual para um comando financeiro reconhecido."""
    reference_date = reference_date or date.today()
    requested_category = None
    category_previous_month = False
    category_previous_week = False
    is_yesterday = query_type == "expenses_yesterday"

    if query_type.startswith("expenses_category_this_week:"):
        requested_category = query_type.partition(":")[2]
        query_type = "expenses_category_this_week"
    elif query_type.startswith("expenses_category_yesterday:"):
        requested_category = query_type.partition(":")[2]
        query_type = "expenses_category_today"
        is_yesterday = True
    elif query_type.startswith("expenses_category_today:"):
        requested_category = query_type.partition(":")[2]
        query_type = "expenses_category_today"
    elif query_type.startswith("expenses_category_previous_week:"):
        requested_category = query_type.partition(":")[2]
        query_type = "expenses_category_this_week"
        category_previous_week = True
    elif query_type.startswith("expenses_category_previous_month:"):
        requested_category = query_type.partition(":")[2]
        query_type = "expenses_category"
        category_previous_month = True
    elif query_type.startswith("expenses_category:"):
        requested_category = query_type.partition(":")[2]
        query_type = "expenses_category"

    if is_yesterday:
        reference_date -= timedelta(days=1)
        if query_type == "expenses_yesterday":
            query_type = "expenses_today"

    if query_type == "expenses_previous_month" or category_previous_month:
        reference_date = get_previous_month_date(reference_date)
        if query_type == "expenses_previous_month":
            query_type = "expenses"

    if query_type in {"expenses_today", "expenses_category_today"}:
        day_label = reference_date.strftime("%d/%m/%Y")
        period_label = "ontem" if is_yesterday else "hoje"

        rows = (
            db.query(
                TransactionModel.category,
                func.sum(TransactionModel.amount).label("total"),
            )
            .filter(
                TransactionModel.user_id == user_id,
                TransactionModel.type == "despesa",
                TransactionModel.transaction_date == reference_date,
            )
            .group_by(TransactionModel.category)
            .order_by(
                func.sum(TransactionModel.amount).desc(),
                TransactionModel.category.asc(),
            )
            .all()
        )

        if query_type == "expenses_category_today":
            matching_category = next(
                (
                    (category, total)
                    for category, total in rows
                    if normalize_command(category) == requested_category
                ),
                None,
            )

            if matching_category is None:
                return (
                    f"Não encontrei despesas da categoria "
                    f"'{requested_category}' em {period_label} ({day_label})."
                )

            category, total = matching_category
            return (
                f"💸 Gastos com {category} {period_label} ({day_label})\n\n"
                f"Total: {format_brl(total)}"
            )

        total_expenses = sum(
            (total or Decimal("0.00") for _, total in rows),
            Decimal("0.00"),
        )

        lines = [
            f"💸 Gastos de {period_label} ({day_label})",
            "",
            f"Total de despesas: {format_brl(total_expenses)}",
        ]

        if rows:
            lines.extend(["", "Por categoria:"])
            for category, total in rows[:10]:
                lines.append(f"• {category}: {format_brl(total)}")

            if len(rows) > 10:
                lines.append("• Demais categorias: consulte o painel.")
        else:
            lines.extend(["", f"Nenhuma despesa registrada {period_label}."])

        return "\n".join(lines)

    if query_type in {
        "expenses_this_week",
        "expenses_category_this_week",
    }:
        start_date = reference_date - timedelta(days=reference_date.weekday())
        if category_previous_week:
            start_date -= timedelta(days=7)
        end_date = start_date + timedelta(days=7)

        rows = (
            db.query(
                TransactionModel.category,
                func.sum(TransactionModel.amount).label("total"),
            )
            .filter(
                TransactionModel.user_id == user_id,
                TransactionModel.type == "despesa",
                TransactionModel.transaction_date >= start_date,
                TransactionModel.transaction_date < end_date,
            )
            .group_by(TransactionModel.category)
            .order_by(
                func.sum(TransactionModel.amount).desc(),
                TransactionModel.category.asc(),
            )
            .all()
        )

        total_expenses = sum(
            (total or Decimal("0.00") for _, total in rows),
            Decimal("0.00"),
        )
        last_day = end_date - timedelta(days=1)
        week_label = (
            f"{start_date.strftime('%d/%m/%Y')} a {last_day.strftime('%d/%m/%Y')}"
        )
        category_week_label = (
            "na semana passada" if category_previous_week else "nesta semana"
        )

        if query_type == "expenses_category_this_week":
            matching_category = next(
                (
                    (category, total)
                    for category, total in rows
                    if normalize_command(category) == requested_category
                ),
                None,
            )

            if matching_category is None:
                return (
                    f"Não encontrei despesas da categoria "
                    f"'{requested_category}' {category_week_label} "
                    f"({week_label})."
                )

            category, total = matching_category
            return "\n".join(
                [
                    (f"💸 Gastos com {category} {category_week_label} ({week_label})"),
                    "",
                    f"Total: {format_brl(total)}",
                ]
            )

        lines = [
            f"💸 Gastos da semana ({week_label})",
            "",
            f"Total de despesas: {format_brl(total_expenses)}",
        ]

        if rows:
            lines.extend(["", "Por categoria:"])
            for category, total in rows[:10]:
                lines.append(f"• {category}: {format_brl(total)}")

            if len(rows) > 10:
                lines.append("• Demais categorias: consulte o painel.")
        else:
            lines.extend(["", "Nenhuma despesa registrada nesta semana."])

        return "\n".join(lines)

    if query_type.startswith("expenses_category_named_date_range:"):
        try:
            (
                _,
                start_text,
                start_month,
                end_text,
                end_month,
                requested_category,
            ) = query_type.split(":", 5)
            start_day = int(start_text)
            end_day = int(end_text)
        except (ValueError, TypeError):
            return "Não consegui interpretar o intervalo de datas solicitado."

        if not requested_category.strip():
            return "Informe uma categoria para consultar as despesas."

        resolved_dates = resolve_named_date_range(
            start_day,
            start_month,
            end_day,
            end_month,
            reference_date,
        )

        if resolved_dates is None:
            return (
                "Não consegui interpretar as datas informadas. "
                "Confira os dias e os meses e tente novamente."
            )

        start_date, end_date = resolved_dates

        rows = (
            db.query(
                TransactionModel.category,
                func.sum(TransactionModel.amount).label("total"),
            )
            .filter(
                TransactionModel.user_id == user_id,
                TransactionModel.type == "despesa",
                TransactionModel.transaction_date >= start_date,
                TransactionModel.transaction_date <= end_date,
            )
            .group_by(TransactionModel.category)
            .order_by(
                func.sum(TransactionModel.amount).desc(),
                TransactionModel.category.asc(),
            )
            .all()
        )

        matching_category = next(
            (
                (category, total)
                for category, total in rows
                if normalize_command(category) == requested_category
            ),
            None,
        )

        date_label = (
            f"{start_date.strftime('%d/%m/%Y')} a {end_date.strftime('%d/%m/%Y')}"
        )

        if matching_category is None:
            return (
                f"Não encontrei despesas da categoria "
                f"'{requested_category}' entre {date_label}."
            )

        category, total = matching_category
        return (
            f"💸 Gastos com {category} entre {date_label}\n\nTotal: {format_brl(total)}"
        )

    if query_type.startswith("expenses_category_date_range:"):
        try:
            _, start_text, end_text, requested_category = query_type.split(":", 3)
            start_day = int(start_text)
            end_day = int(end_text)
        except (ValueError, TypeError):
            return "Não consegui interpretar o intervalo de datas solicitado."

        if not requested_category.strip():
            return "Informe uma categoria para consultar as despesas."

        month_label = (
            f"{MONTH_NAMES[reference_date.month - 1].capitalize()} "
            f"de {reference_date.year}"
        )

        try:
            start_date = date(
                reference_date.year,
                reference_date.month,
                start_day,
            )
            end_date = date(
                reference_date.year,
                reference_date.month,
                end_day,
            )
        except ValueError:
            return (
                f"Os dias informados não existem em {month_label}. "
                "Confira o intervalo e tente novamente."
            )

        if start_date > end_date:
            return "O dia inicial deve ser anterior ou igual ao dia final."

        rows = (
            db.query(
                TransactionModel.category,
                func.sum(TransactionModel.amount).label("total"),
            )
            .filter(
                TransactionModel.user_id == user_id,
                TransactionModel.type == "despesa",
                TransactionModel.transaction_date >= start_date,
                TransactionModel.transaction_date <= end_date,
            )
            .group_by(TransactionModel.category)
            .order_by(
                func.sum(TransactionModel.amount).desc(),
                TransactionModel.category.asc(),
            )
            .all()
        )

        matching_category = next(
            (
                (category, total)
                for category, total in rows
                if normalize_command(category) == requested_category
            ),
            None,
        )

        date_label = (
            f"{start_date.strftime('%d/%m/%Y')} a {end_date.strftime('%d/%m/%Y')}"
        )

        if matching_category is None:
            return (
                f"Não encontrei despesas da categoria "
                f"'{requested_category}' entre {date_label}."
            )

        category, total = matching_category
        return (
            f"💸 Gastos com {category} entre {date_label}\n\nTotal: {format_brl(total)}"
        )

    totals = get_month_totals(db, user_id, reference_date)

    month_label = (
        f"{MONTH_NAMES[reference_date.month - 1].capitalize()} de {reference_date.year}"
    )

    if query_type == "expenses_category":
        rows = (
            db.query(
                TransactionModel.category,
                func.sum(TransactionModel.amount).label("total"),
            )
            .filter(
                TransactionModel.user_id == user_id,
                TransactionModel.type == "despesa",
                TransactionModel.transaction_date >= totals["start_date"],
                TransactionModel.transaction_date < totals["end_date"],
            )
            .group_by(TransactionModel.category)
            .all()
        )

        matching_category = next(
            (
                (category, total)
                for category, total in rows
                if normalize_command(category) == requested_category
            ),
            None,
        )

        if matching_category is None:
            return (
                f"Não encontrei despesas da categoria "
                f"'{requested_category}' em {month_label}."
            )

        category, total = matching_category
        return f"💸 Gastos com {category} — {month_label}\n\nTotal: {format_brl(total)}"

    if query_type == "summary":
        return (
            f"📊 Resumo financeiro — {month_label}\n\n"
            f"Receitas: {format_brl(totals['income'])}\n"
            f"Despesas: {format_brl(totals['expenses'])}\n"
            f"Aportes: {format_brl(totals['contributions'])}\n"
            f"Saldo disponível: {format_brl(totals['balance'])}"
        )

    if query_type == "expenses":
        rows = (
            db.query(
                TransactionModel.category,
                func.sum(TransactionModel.amount).label("total"),
            )
            .filter(
                TransactionModel.user_id == user_id,
                TransactionModel.type == "despesa",
                TransactionModel.transaction_date >= totals["start_date"],
                TransactionModel.transaction_date < totals["end_date"],
            )
            .group_by(TransactionModel.category)
            .order_by(
                func.sum(TransactionModel.amount).desc(),
                TransactionModel.category.asc(),
            )
            .all()
        )

        lines = [
            f"💸 Gastos de {month_label}",
            "",
            f"Total de despesas: {format_brl(totals['expenses'])}",
        ]

        if rows:
            lines.extend(["", "Por categoria:"])

            for category, total in rows[:10]:
                lines.append(f"• {category}: {format_brl(total)}")

            if len(rows) > 10:
                lines.append("• Demais categorias: consulte o painel.")
        else:
            lines.extend(["", "Nenhuma despesa registrada neste mês."])

        return "\n".join(lines)

    raise ValueError("Tipo de consulta financeira não reconhecido.")
