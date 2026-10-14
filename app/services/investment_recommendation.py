from decimal import Decimal, ROUND_HALF_UP


ZERO = Decimal("0.00")
CENT = Decimal("0.01")


def money(value: Decimal) -> Decimal:
    return Decimal(value).quantize(CENT, rounding=ROUND_HALF_UP)


def calculate_investment_recommendation(
    *,
    current_income: Decimal,
    current_expenses: Decimal,
    current_balance: Decimal,
    history: list[dict],
    emergency_reserve_balance: Decimal,
    high_interest_debt_balance: Decimal,
    upcoming_commitments: Decimal,
    reserve_months: int,
    investment_rate_percent: Decimal,
) -> dict:
    """Calcula uma estimativa conservadora a partir do histórico registrado."""
    observed_months = [
        item
        for item in history
        if (
            Decimal(str(item["total_receitas"])) > ZERO
            or Decimal(str(item["total_despesas"])) > ZERO
        )
    ]

    months_count = len(observed_months)

    total_historical_expenses = sum(
        (Decimal(str(item["total_despesas"])) for item in observed_months),
        Decimal("0.00"),
    )
    total_historical_balance = sum(
        (Decimal(str(item["saldo"])) for item in observed_months),
        Decimal("0.00"),
    )

    average_expenses = (
        money(total_historical_expenses / months_count)
        if months_count
        else None
    )
    average_surplus = (
        money(total_historical_balance / months_count)
        if months_count
        else None
    )

    current_income = Decimal(str(current_income))
    current_expenses = Decimal(str(current_expenses))
    current_balance = Decimal(str(current_balance))
    emergency_reserve_balance = Decimal(str(emergency_reserve_balance))
    high_interest_debt_balance = Decimal(str(high_interest_debt_balance))
    upcoming_commitments = Decimal(str(upcoming_commitments))
    investment_rate_percent = Decimal(str(investment_rate_percent))

    usable_balance = money(
        max(current_balance - upcoming_commitments, ZERO)
    )

    reserve_target = (
        money(average_expenses * reserve_months)
        if average_expenses is not None and months_count >= 3
        else None
    )

    reserve_gap = (
        money(max(reserve_target - emergency_reserve_balance, ZERO))
        if reserve_target is not None
        else None
    )

    suggested_reserve_contribution = ZERO
    suggested_investment = ZERO

    if high_interest_debt_balance > ZERO:
        status = "prioritize_debt"
        recommendation = (
            "Priorize avaliar a quitação das dívidas com juros elevados "
            "antes de iniciar novos investimentos."
        )
    elif months_count < 3:
        status = "insufficient_history"
        recommendation = (
            "Registre movimentações em pelo menos três meses distintos "
            "para obter uma estimativa mais confiável."
        )
    elif reserve_gap and reserve_gap > ZERO:
        status = "build_reserve"
        suggested_reserve_contribution = money(
            min(usable_balance, reserve_gap)
        )
        recommendation = (
            "Priorize formar sua reserva de emergência. O valor sugerido "
            "é uma possibilidade mensal, não uma obrigação."
        )
    elif current_balance <= ZERO:
        status = "no_monthly_surplus"
        recommendation = (
            "Não há margem positiva neste período após as movimentações "
            "registradas. Revise o fluxo de caixa antes de investir."
        )
    elif average_surplus is None or average_surplus <= ZERO:
        status = "no_sustainable_surplus"
        recommendation = (
            "O histórico ainda não demonstra uma sobra mensal sustentável. "
            "Evite assumir um aporte recorrente com base apenas neste mês."
        )
    else:
        sustainable_base = min(usable_balance, average_surplus)
        suggested_investment = money(
            sustainable_base * investment_rate_percent / Decimal("100")
        )

        if suggested_investment > ZERO:
            status = "potential_investment"
            recommendation = (
                "Há uma margem potencial para investir, considerando o "
                "saldo do período, os compromissos informados e o histórico. "
                "Confirme o dinheiro disponível e suas contas antes de aportar."
            )
        else:
            status = "no_available_margin"
            recommendation = (
                "Após considerar os compromissos informados, não há margem "
                "suficiente para sugerir um aporte neste período."
            )

    return {
        "total_receitas_mes": money(current_income),
        "total_despesas_mes": money(current_expenses),
        "saldo_mes": money(current_balance),
        "compromissos_futuros": money(upcoming_commitments),
        "margem_apos_compromissos": usable_balance,
        "meses_com_movimentacoes": months_count,
        "media_mensal_despesas": average_expenses,
        "media_mensal_saldo": average_surplus,
        "reserva_atual": money(emergency_reserve_balance),
        "meta_reserva": reserve_target,
        "falta_para_meta_reserva": reserve_gap,
        "aporte_sugerido_para_reserva": suggested_reserve_contribution,
        "dividas_com_juros_elevados": money(high_interest_debt_balance),
        "percentual_configurado": investment_rate_percent,
        "investimento_sugerido": suggested_investment,
        "status": status,
        "recomendacao": recommendation,
        "observacao": (
            "Estimativa baseada nas movimentações registradas e nos dados "
            "informados no perfil. Não confirma saldo bancário disponível "
            "nem substitui uma avaliação financeira individual."
        ),
    }
