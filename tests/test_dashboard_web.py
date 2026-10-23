from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_dashboard_page_loads():
    response = client.get("/dashboard")

    assert response.status_code == 200
    assert "Painel Financeiro" in response.text
    assert 'id="total-income"' in response.text
    assert 'id="total-expenses"' in response.text
    assert 'id="monthly-balance"' in response.text


def test_dashboard_css_loads():
    response = client.get("/static/css/dashboard.css")

    assert response.status_code == 200
    assert "--primary: #5145cd" in response.text


def test_dashboard_javascript_loads():
    response = client.get("/static/js/dashboard.js")

    assert response.status_code == 200
    assert "loadDashboard" in response.text
    assert "/dashboard/monthly?" in response.text


def test_dashboard_page_includes_transaction_form():
    response = client.get("/dashboard")

    assert response.status_code == 200

    for element_id in [
        "transaction-form",
        "transaction-type",
        "transaction-amount",
        "transaction-description",
        "transaction-category",
        "transaction-date",
        "save-transaction-button",
        "transaction-form-message",
    ]:
        assert f'id="{element_id}"' in response.text



def test_dashboard_includes_integrated_transaction_edit_form():
    response = client.get("/dashboard")

    assert response.status_code == 200

    for element_id in [
        "transaction-edit-form",
        "edit-transaction-id",
        "edit-transaction-type",
        "edit-transaction-description",
        "edit-transaction-amount",
        "edit-transaction-category",
        "edit-transaction-date",
        "transaction-edit-form-message",
        "save-transaction-edit-button",
        "cancel-transaction-edit-button",
    ]:
        assert f'id="{element_id}"' in response.text

    javascript_response = client.get("/static/js/dashboard.js")
    assert javascript_response.status_code == 200
    javascript = javascript_response.text

    assert "function editTransaction(transaction)" in javascript
    assert "async function submitTransactionEdit(event)" in javascript
    assert 'transactionEditForm.addEventListener("submit", submitTransactionEdit)' in javascript
    assert 'method: "PATCH"' in javascript

    edit_function = javascript.split(
        "function editTransaction(transaction) {", 1
    )[1].split("\nfunction cancelTransactionEditing()", 1)[0]

    assert "window.prompt" not in edit_function
    assert "transactionEditForm.hidden = false" in edit_function


def test_dashboard_includes_integrated_budget_edit_form():
    response = client.get("/dashboard")

    assert response.status_code == 200

    for element_id in [
        "budget-edit-form",
        "budget-edit-id",
        "budget-edit-category-name",
        "budget-edit-limit",
        "budget-edit-form-message",
        "save-budget-edit-button",
        "cancel-budget-edit-button",
    ]:
        assert f'id="{element_id}"' in response.text

    assert 'id="budget-form" class="budget-form edit-only"' in response.text

    javascript_response = client.get("/static/js/dashboard.js")
    assert javascript_response.status_code == 200
    javascript = javascript_response.text

    assert "function updateBudgetLimit(budget)" in javascript
    assert "async function submitBudgetEdit(event)" in javascript
    assert "function cancelBudgetEditing()" in javascript
    assert 'budgetEditForm.addEventListener("submit", submitBudgetEdit)' in javascript
    assert 'cancelBudgetEditButton.addEventListener("click", cancelBudgetEditing)' in javascript
    assert 'method: "PATCH"' in javascript

def test_dashboard_javascript_handles_transaction_submission():
    response = client.get("/static/js/dashboard.js")

    assert response.status_code == 200

    javascript = response.text

    assert 'fetch("/transactions/"' in javascript
    assert 'method: "POST"' in javascript
    assert "transactionForm.addEventListener" in javascript
    assert "response.ok" in javascript
    assert "Movimentação salva com sucesso!" in javascript
    assert "Não foi possível salvar a movimentação." in javascript


def test_dashboard_includes_period_filters_and_pagination():
    response = client.get("/dashboard")

    assert response.status_code == 200

    for element_id in [
        "transaction-start-date-filter",
        "transaction-end-date-filter",
        "transaction-page-size",
        "transaction-pagination",
        "transactions-previous",
        "transactions-next",
        "transactions-page-info",
    ]:
        assert f'id="{element_id}"' in response.text


def test_dashboard_javascript_uses_paginated_transactions_api():
    response = client.get("/static/js/dashboard.js")

    assert response.status_code == 200
    javascript = response.text

    assert "/transactions/paginated?" in javascript
    assert "data.total_pages" in javascript
    assert "transactionsPreviousButton" in javascript
    assert "transactionsNextButton" in javascript
    assert "transactionStartDateFilter" in javascript
    assert "transactionEndDateFilter" in javascript


def test_dashboard_includes_financial_insights():
    response = client.get("/dashboard")

    assert response.status_code == 200

    for element_id in [
        "financial-insights",
        "financial-income-usage",
        "financial-income-usage-detail",
        "financial-monthly-margin",
        "financial-monthly-margin-detail",
        "financial-diagnosis-status",
        "financial-diagnosis",
    ]:
        assert f'id="{element_id}"' in response.text

    javascript_response = client.get("/static/js/dashboard.js")
    assert javascript_response.status_code == 200
    assert "renderFinancialInsights" in javascript_response.text

    css_response = client.get("/static/css/dashboard.css")
    assert css_response.status_code == 200
    assert ".financial-insights-grid" in css_response.text


def test_dashboard_includes_financial_goals_and_contributions():
    response = client.get("/dashboard")

    assert response.status_code == 200
    assert 'id="investment-recommendation-panel"' not in response.text

    for element_id in [
        "financial-profile-panel",
        "financial-profile-form",
        "financial-goals-panel",
        "goals-count",
        "goals-total-saved",
        "goals-total-target",
        "financial-goal-form",
        "goal-name",
        "goal-type",
        "goal-target-amount",
        "goal-target-date",
        "financial-contribution-form",
        "contribution-goal-select",
        "contribution-amount",
        "contribution-date",
        "contribution-notes",
        "financial-goals-list",
        "financial-contributions-list",
    ]:
        assert f'id="{element_id}"' in response.text

    javascript_response = client.get("/static/js/dashboard.js")
    assert javascript_response.status_code == 200

    javascript = javascript_response.text
    assert 'fetch("/financial-goals"' in javascript
    assert "submitFinancialGoal" in javascript
    assert "submitFinancialContribution" in javascript
    assert "loadFinancialGoals" in javascript
    assert "loadGoalContributions" in javascript
    assert "loadInvestmentRecommendation" in javascript
    assert '"Aguardando histórico"' in javascript
    assert "recommendation.meses_com_movimentacoes" in javascript
    assert "meses necessários para definir a meta." in javascript

    css_response = client.get("/static/css/dashboard.css")
    assert css_response.status_code == 200
    assert ".financial-goals-panel" in css_response.text
    assert ".financial-goal-card" in css_response.text
    assert ".goal-progress-track" in css_response.text
    assert ".recommendation-result" not in css_response.text


def test_dashboard_javascript_supports_editing_goals_and_contributions():
    response = client.get("/static/js/dashboard.js")

    assert response.status_code == 200
    javascript = response.text

    for expected in [
        "Editar meta",
        "Editar aporte",
        "Excluir aporte",
        "startGoalEditing",
        "cancelGoalEditing",
        "startContributionEditing",
        "cancelContributionEditing",
        "deleteFinancialContribution",
        'method: isEditing ? "PUT" : "POST"',
        'method: "DELETE"',
        "Aporte corrigido; progresso recalculado.",
    ]:
        assert expected in javascript


def test_dashboard_includes_integrated_confirmation_dialog():
    response = client.get("/dashboard")

    assert response.status_code == 200

    for element_id in [
        "confirmation-dialog",
        "confirmation-dialog-title",
        "confirmation-dialog-message",
        "cancel-confirmation-button",
        "accept-confirmation-button",
    ]:
        assert f'id="{element_id}"' in response.text

    assert 'role="alertdialog"' in response.text
    assert 'aria-modal="true"' in response.text
    assert 'class="confirmation-dialog-overlay"' in response.text


def test_dashboard_javascript_uses_custom_confirmation_dialog():
    response = client.get("/static/js/dashboard.js")

    assert response.status_code == 200
    javascript = response.text

    assert "function requestConfirmation(" in javascript
    assert "window.confirm(" not in javascript
    assert javascript.count("await requestConfirmation(") == 6
    assert 'event.key === "Escape"' in javascript
    assert "cancelButton.addEventListener" in javascript
    assert "confirmButton.addEventListener" in javascript


def test_dashboard_confirmation_dialog_has_responsive_styles():
    response = client.get("/static/css/dashboard-redesign.css")

    assert response.status_code == 200
    css = response.text

    assert ".confirmation-dialog-overlay" in css
    assert ".confirmation-dialog-overlay[hidden]" in css
    assert ".confirmation-dialog" in css
    assert ".confirmation-dialog-actions" in css
    assert ".button-danger" in css
    assert "@media (max-width: 520px)" in css
    assert "@media (prefers-reduced-motion: reduce)" in css


def test_dashboard_shows_pending_state_for_insufficient_investment_history():
    response = client.get("/static/js/dashboard.js")

    assert response.status_code == 200
    javascript = response.text

    assert 'recommendation.status === "insufficient_history"' in javascript
    assert 'const hasInsufficientHistory =' in javascript
    assert 'investmentSuggestedAmount.textContent = hasInsufficientHistory' in javascript
    assert 'investmentReserveContribution.textContent = hasInsufficientHistory' in javascript
    assert javascript.count('"Aguardando histórico"') >= 3
    assert 'formatCurrency(recommendation.investimento_sugerido)' in javascript
    assert 'formatCurrency(recommendation.aporte_sugerido_para_reserva)' in javascript
    assert '"Histórico insuficiente"' in javascript


def test_dashboard_formats_investment_values_when_history_is_sufficient():
    response = client.get("/static/js/dashboard.js")

    assert response.status_code == 200
    javascript = response.text

    assert '''investmentSuggestedAmount.textContent = hasInsufficientHistory
            ? "Aguardando histórico"
            : formatCurrency(recommendation.investimento_sugerido);''' in javascript

    assert '''investmentReserveContribution.textContent = hasInsufficientHistory
            ? "Aguardando histórico"
            : formatCurrency(recommendation.aporte_sugerido_para_reserva);''' in javascript
