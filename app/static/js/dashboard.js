"use strict";

function requestConfirmation(options = {}) {
    if (typeof options === "string") {
        const message = options;
        const normalized = message.toLocaleLowerCase("pt-BR");
        let title = "Confirmar ação";
        let confirmLabel = "Confirmar";
        let danger = true;

        if (normalized.includes("recorrência")) {
            if (normalized.includes("reativar")) {
                title = "Reativar recorrência";
                confirmLabel = "Reativar";
                danger = false;
            } else if (normalized.includes("desativar")) {
                title = "Desativar recorrência";
                confirmLabel = "Desativar";
            } else {
                title = "Excluir recorrência";
                confirmLabel = "Excluir";
            }
        } else if (normalized.includes("orçamento")) {
            title = "Excluir orçamento";
            confirmLabel = "Excluir";
        } else if (normalized.includes("meta")) {
            title = "Excluir meta financeira";
            confirmLabel = "Excluir";
        } else if (normalized.includes("aporte")) {
            title = "Excluir aporte";
            confirmLabel = "Excluir";
        } else if (normalized.includes("deseja realmente excluir")) {
            title = "Excluir movimentação";
            confirmLabel = "Excluir";
        } else if (normalized.startsWith("excluir")) {
            title = "Confirmar exclusão";
            confirmLabel = "Excluir";
        }

        options = { title, message, confirmLabel, danger };
    }

    const {
        title = "Confirmar ação",
        message = "Deseja continuar?",
        confirmLabel = "Confirmar",
        danger = true,
    } = options;

    const overlay = document.getElementById("confirmation-dialog");
    const dialog = overlay?.querySelector(".confirmation-dialog");
    const titleElement = document.getElementById("confirmation-dialog-title");
    const messageElement = document.getElementById(
        "confirmation-dialog-message",
    );
    const cancelButton = document.getElementById(
        "cancel-confirmation-button",
    );
    const confirmButton = document.getElementById(
        "accept-confirmation-button",
    );

    if (
        !overlay
        || !dialog
        || !titleElement
        || !messageElement
        || !cancelButton
        || !confirmButton
    ) {
        console.error("Não foi possível abrir o diálogo de confirmação.");
        return Promise.resolve(false);
    }

    return new Promise((resolve) => {
        const previouslyFocused = document.activeElement;
        let settled = false;

        function finish(confirmed) {
            if (settled) {
                return;
            }

            settled = true;
            overlay.hidden = true;
            cancelButton.removeEventListener("click", handleCancel);
            confirmButton.removeEventListener("click", handleConfirm);
            overlay.removeEventListener("click", handleOverlayClick);
            document.removeEventListener("keydown", handleKeydown);
            document.body.classList.remove("confirmation-dialog-open");

            if (previouslyFocused instanceof HTMLElement) {
                previouslyFocused.focus();
            }

            resolve(confirmed);
        }

        function handleCancel() {
            finish(false);
        }

        function handleConfirm() {
            finish(true);
        }

        function handleOverlayClick(event) {
            if (event.target === overlay) {
                finish(false);
            }
        }

        function handleKeydown(event) {
            if (event.key === "Escape") {
                event.preventDefault();
                finish(false);
                return;
            }

            if (event.key !== "Tab") {
                return;
            }

            const focusable = [cancelButton, confirmButton].filter(
                (button) => !button.disabled,
            );

            if (!focusable.length) {
                return;
            }

            const first = focusable[0];
            const last = focusable[focusable.length - 1];

            if (event.shiftKey && document.activeElement === first) {
                event.preventDefault();
                last.focus();
            } else if (
                !event.shiftKey
                && document.activeElement === last
            ) {
                event.preventDefault();
                first.focus();
            }
        }

        titleElement.textContent = title;
        messageElement.textContent = message;
        confirmButton.textContent = confirmLabel;
        confirmButton.classList.toggle("button-danger", danger);
        confirmButton.classList.toggle("button-primary", !danger);

        cancelButton.addEventListener("click", handleCancel);
        confirmButton.addEventListener("click", handleConfirm);
        overlay.addEventListener("click", handleOverlayClick);
        document.addEventListener("keydown", handleKeydown);
        document.body.classList.add("confirmation-dialog-open");

        overlay.hidden = false;
        cancelButton.focus();
    });
}

const monthInput = document.getElementById("month");
const yearInput = document.getElementById("year");
const refreshButton = document.getElementById("refresh-button");
const messageElement = document.getElementById("dashboard-message");

const incomeElement = document.getElementById("total-income");
const expensesElement = document.getElementById("total-expenses");
const contributionsElement = document.getElementById("total-contributions");
const balanceElement = document.getElementById("monthly-balance");

const incomeComparisonElement = document.getElementById(
    "income-month-comparison",
);
const expensesComparisonElement = document.getElementById(
    "expenses-month-comparison",
);
const contributionsComparisonElement = document.getElementById(
    "contributions-month-comparison",
);
const balanceComparisonElement = document.getElementById(
    "balance-month-comparison",
);

const financialIncomeUsage = document.getElementById(
    "financial-income-usage",
);
const financialIncomeUsageRing = document.getElementById(
    "financial-income-usage-ring",
);
const financialIncomeUsageDetail = document.getElementById(
    "financial-income-usage-detail",
);
const financialMonthlyMargin = document.getElementById(
    "financial-monthly-margin",
);
const financialMonthlyMarginDetail = document.getElementById(
    "financial-monthly-margin-detail",
);
const financialDiagnosisStatus = document.getElementById(
    "financial-diagnosis-status",
);
const financialDiagnosis = document.getElementById(
    "financial-diagnosis",
);

const financialProfileForm = document.getElementById(
    "financial-profile-form",
);
const emergencyReserveBalanceInput = document.getElementById(
    "emergency-reserve-balance",
);
const highInterestDebtBalanceInput = document.getElementById(
    "high-interest-debt-balance",
);
const upcomingCommitmentsInput = document.getElementById(
    "upcoming-commitments",
);
const reserveMonthsInput = document.getElementById("reserve-months");
const investmentRatePercentInput = document.getElementById(
    "investment-rate-percent",
);
const saveFinancialProfileButton = document.getElementById(
    "save-financial-profile-button",
);
const financialProfileFormMessage = document.getElementById(
    "financial-profile-form-message",
);
const investmentRecommendationStatus = document.getElementById(
    "investment-recommendation-status",
);
const investmentRecommendationText = document.getElementById(
    "investment-recommendation-text",
);
const investmentCurrentReserve = document.getElementById(
    "investment-current-reserve",
);
const investmentReserveTarget = document.getElementById(
    "investment-reserve-target",
);
const investmentAvailableMargin = document.getElementById(
    "investment-available-margin",
);
const investmentSuggestedAmount = document.getElementById(
    "investment-suggested-amount",
);
const investmentReserveContribution = document.getElementById(
    "investment-reserve-contribution",
);
const investmentRecommendationNote = document.getElementById(
    "investment-recommendation-note",
);

const financialGoalsList = document.getElementById("financial-goals-list");
const financialGoalForm = document.getElementById("financial-goal-form");
const goalNameInput = document.getElementById("goal-name");
const goalTypeInput = document.getElementById("goal-type");
const goalTargetAmountInput = document.getElementById("goal-target-amount");
const goalTargetDateInput = document.getElementById("goal-target-date");
const saveFinancialGoalButton = document.getElementById(
    "save-financial-goal-button",
);
const financialGoalFormMessage = document.getElementById(
    "financial-goal-form-message",
);
const contributionForm = document.getElementById(
    "financial-contribution-form",
);
const contributionGoalSelect = document.getElementById(
    "contribution-goal-select",
);
const contributionAmountInput = document.getElementById(
    "contribution-amount",
);
const contributionDateInput = document.getElementById("contribution-date");
const contributionNotesInput = document.getElementById("contribution-notes");
const saveContributionButton = document.getElementById(
    "save-contribution-button",
);
const contributionFormMessage = document.getElementById(
    "financial-contribution-form-message",
);
const financialContributionsList = document.getElementById(
    "financial-contributions-list",
);
const refreshFinancialGoalsButton = document.getElementById(
    "refresh-financial-goals-button",
);
const cancelGoalEditButton = document.getElementById(
    "cancel-goal-edit-button",
);
const cancelContributionEditButton = document.getElementById(
    "cancel-contribution-edit-button",
);
const financialGoalFormTitle = document.getElementById("create-goal-title");
const contributionFormTitle = document.getElementById(
    "register-contribution-title",
);
const goalsCountElement = document.getElementById("goals-count");
const goalsTotalSavedElement = document.getElementById("goals-total-saved");
const goalsTotalTargetElement = document.getElementById("goals-total-target");

const categoriesElement = document.getElementById("categories-list");
const budgetsElement = document.getElementById("budgets-list");
const categoryChartElement = document.getElementById("category-chart");
const trendChartElement = document.getElementById("trend-chart");
const trendPeriodSelect = document.getElementById("trend-period-select");
const trendChartTitleElement = document.getElementById("trend-chart-title");
const trendSummaryIncomeElement = document.getElementById("trend-summary-income");
const trendSummaryExpenseElement = document.getElementById("trend-summary-expense");
const trendSummaryBalanceElement = document.getElementById("trend-summary-balance");
const trendSummaryMonthElement = document.getElementById("trend-summary-month");
const trendPeriodLabels = Object.freeze({
    "3": "Últimos 3 meses",
    "6": "Últimos 6 meses",
    "12": "Últimos 12 meses",
});

const transactionForm = document.getElementById("transaction-form");
const transactionDateInput = document.getElementById("transaction-date");
const saveTransactionButton = document.getElementById(
    "save-transaction-button",
);
const transactionFormMessage = document.getElementById(
    "transaction-form-message",
);
const budgetForm = document.getElementById("budget-form");
const budgetCategoryInput = document.getElementById("budget-category");
const budgetLimitInput = document.getElementById("budget-limit");
const saveBudgetButton = document.getElementById("save-budget-button");
const budgetFormMessage = document.getElementById("budget-form-message");

const budgetEditForm = document.getElementById("budget-edit-form");
const budgetEditIdInput = document.getElementById("budget-edit-id");
const budgetEditCategoryName = document.getElementById(
    "budget-edit-category-name",
);
const budgetEditLimitInput = document.getElementById("budget-edit-limit");
const budgetEditFormMessage = document.getElementById(
    "budget-edit-form-message",
);
const saveBudgetEditButton = document.getElementById("save-budget-edit-button");
const cancelBudgetEditButton = document.getElementById(
    "cancel-budget-edit-button",
);

const transactionsList = document.getElementById("transactions-list");
const transactionsMessage = document.getElementById("transactions-message");

const transactionEditForm = document.getElementById("transaction-edit-form");
const transactionEditIdInput = document.getElementById("edit-transaction-id");
const transactionEditTypeInput = document.getElementById("edit-transaction-type");
const transactionEditDescriptionInput = document.getElementById(
    "edit-transaction-description",
);
const transactionEditAmountInput = document.getElementById(
    "edit-transaction-amount",
);
const transactionEditCategoryInput = document.getElementById(
    "edit-transaction-category",
);
const transactionEditDateInput = document.getElementById("edit-transaction-date");
const transactionEditFormMessage = document.getElementById(
    "transaction-edit-form-message",
);
const saveTransactionEditButton = document.getElementById(
    "save-transaction-edit-button",
);
const cancelTransactionEditButton = document.getElementById(
    "cancel-transaction-edit-button",
);

const transactionTypeFilter = document.getElementById("transaction-type-filter");
const transactionCategoryFilter = document.getElementById("transaction-category-filter");
const transactionStartDateFilter = document.getElementById("transaction-start-date-filter");
const transactionEndDateFilter = document.getElementById("transaction-end-date-filter");
const transactionPageSizeSelect = document.getElementById("transaction-page-size");
const transactionsPreviousButton = document.getElementById("transactions-previous");
const transactionsNextButton = document.getElementById("transactions-next");
const transactionsPageInfo = document.getElementById("transactions-page-info");
const exportTransactionsButton = document.getElementById(
    "export-transactions-button",
);
const importTransactionsButton = document.getElementById(
    "import-transactions-button",
);
const importTransactionsFile = document.getElementById(
    "import-transactions-file",
);

const recurringTransactionForm = document.getElementById(
    "recurring-transaction-form",
);
const recurringTypeInput = document.getElementById("recurring-type");
const recurringAmountInput = document.getElementById("recurring-amount");
const recurringDescriptionInput = document.getElementById(
    "recurring-description",
);
const recurringCategoryInput = document.getElementById("recurring-category");
const recurringFrequencyInput = document.getElementById("recurring-frequency");
const recurringStartDateInput = document.getElementById("recurring-start-date");
const recurringEndDateInput = document.getElementById("recurring-end-date");
const saveRecurringTransactionButton = document.getElementById(
    "save-recurring-transaction-button",
);
const cancelRecurringEditingButton = document.getElementById(
    "cancel-recurring-edit-button",
);
const recurringTransactionFormMessage = document.getElementById(
    "recurring-transaction-form-message",
);
const recurringTransactionsList = document.getElementById(
    "recurring-transactions-list",
);
const recurringTransactionsMessage = document.getElementById(
    "recurring-transactions-message",
);
const refreshRecurringTransactionsButton = document.getElementById(
    "refresh-recurring-transactions-button",
);

let currentTransactions = [];
let currentPage = 1;
let currentPageSize = 10;
let currentTotalPages = 1;

let editingGoalId = null;
let editingContributionId = null;

let currentRecurringTransactions = [];
let editingRecurringTransactionId = null;

const currencyFormatter = new Intl.NumberFormat("pt-BR", {
    style: "currency",
    currency: "BRL",
});

const numberFormatter = new Intl.NumberFormat("pt-BR", {
    maximumFractionDigits: 2,
});

const dateFormatter = new Intl.DateTimeFormat("pt-BR", {
    timeZone: "UTC",
});

const STATUS_LABELS = {
    normal: "Dentro do limite",
    alerta: "Atenção",
    limite_atingido: "Limite atingido",
    limite_ultrapassado: "Limite ultrapassado",
};

function formatCurrency(value) {
    const amount = Number(value ?? 0);

    return currencyFormatter.format(
        Number.isFinite(amount) ? amount : 0,
    );
}

function formatPercentage(value) {
    const amount = Number(value ?? 0);

    return `${numberFormatter.format(
        Number.isFinite(amount) ? amount : 0,
    )}%`;
}

function renderFinancialInsights(income, expenses, balance) {
    financialIncomeUsage.className = "insight-value";
    financialMonthlyMargin.className = "insight-value";

    if (income <= 0) {
        financialIncomeUsage.textContent = "—";
        financialIncomeUsageRing.style.setProperty("--usage", "0%");
        financialIncomeUsageRing.setAttribute(
            "aria-label",
            "Sem receita registrada para calcular a renda comprometida",
        );
        financialIncomeUsageDetail.textContent = expenses > 0
            ? "Há despesas, mas nenhuma receita registrada neste período."
            : "Cadastre receitas para calcular o percentual.";

        financialMonthlyMargin.textContent = formatCurrency(balance);
        financialMonthlyMarginDetail.textContent = balance < 0
            ? "As despesas registradas superam as receitas."
            : "Ainda não há receitas suficientes para avaliar sua margem.";

        financialDiagnosisStatus.className = "insight-status neutral";
        financialDiagnosisStatus.textContent = "Dados insuficientes";
        financialDiagnosis.textContent = expenses > 0
            ? "Confira se todas as receitas foram cadastradas antes de "
                + "avaliar sua capacidade financeira."
            : "Registre suas receitas e despesas para receber uma análise "
                + "do período.";

        return;
    }

    const incomeUsage = (expenses / income) * 100;
    const ringUsage = Math.min(Math.max(incomeUsage, 0), 100);

    financialIncomeUsageRing.style.setProperty(
        "--usage",
        `${ringUsage}%`,
    );
    financialIncomeUsageRing.setAttribute(
        "aria-label",
        `Renda comprometida: ${formatPercentage(incomeUsage)}`,
    );

    financialIncomeUsage.textContent = formatPercentage(incomeUsage);
    financialIncomeUsageDetail.textContent = expenses > income
        ? "As despesas ultrapassam as receitas registradas."
        : "Percentual da renda registrada consumido pelas despesas.";

    financialMonthlyMargin.textContent = formatCurrency(balance);
    financialMonthlyMargin.classList.add(
        balance < 0 ? "negative" : "positive",
    );

    financialMonthlyMarginDetail.textContent = balance < 0
        ? "Você registrou mais despesas do que receitas neste período."
        : "Diferença entre as receitas e despesas registradas.";

    if (balance < 0) {
        financialDiagnosisStatus.className = "insight-status negative";
        financialDiagnosisStatus.textContent = "Saldo negativo";
        financialDiagnosis.textContent =
            "As despesas superaram as receitas. Priorize revisar os gastos "
            + "e os compromissos antes de considerar novos investimentos.";
    } else if (incomeUsage >= 80) {
        financialDiagnosisStatus.className = "insight-status warning";
        financialDiagnosisStatus.textContent = "Margem apertada";
        financialDiagnosis.textContent =
            "As despesas consomem grande parte da renda registrada. "
            + "Revise gastos e contas futuras antes de separar dinheiro "
            + "para investir.";
    } else if (incomeUsage >= 50) {
        financialDiagnosisStatus.className = "insight-status warning";
        financialDiagnosisStatus.textContent = "Acompanhe os gastos";
        financialDiagnosis.textContent =
            "Uma parcela significativa da renda está comprometida. "
            + "Acompanhe as categorias de despesas e mantenha uma margem "
            + "para imprevistos.";
    } else {
        financialDiagnosisStatus.className = "insight-status positive";
        financialDiagnosisStatus.textContent = "Fluxo positivo";
        financialDiagnosis.textContent =
            "As receitas cobrem as despesas registradas. Antes de definir "
            + "um valor para investir, considere dívidas, contas futuras "
            + "e sua reserva de emergência.";
    }
}

function createElement(tag, className, text) {
    const element = document.createElement(tag);

    if (className) {
        element.className = className;
    }

    if (text !== undefined && text !== null) {
        element.textContent = String(text);
    }

    return element;
}

async function readErrorMessage(response, fallback) {
    try {
        const data = await response.json();

        if (typeof data.detail === "string") {
            return data.detail;
        }

        if (Array.isArray(data.detail)) {
            return data.detail
                .map((item) => item.msg || "Campo inválido")
                .join(" ");
        }
    } catch {
        // Mantém a mensagem padrão quando a resposta não é JSON.
    }

    return fallback;
}

function showMessage(text, type = "") {
    messageElement.textContent = text;
    messageElement.className = "message visible";

    if (type) {
        messageElement.classList.add(type);
    }
}

function showTransactionMessage(text, type = "") {
    transactionFormMessage.textContent = text;
    transactionFormMessage.className = "form-feedback";

    if (type) {
        transactionFormMessage.classList.add(type);
    }
}

function showBudgetMessage(text, type = "") {
    budgetFormMessage.textContent = text;
    budgetFormMessage.className = "form-feedback";

    if (type) {
        budgetFormMessage.classList.add(type);
    }
}

function setLoading(isLoading) {
    refreshButton.disabled = isLoading;
    refreshButton.textContent = isLoading
        ? "Carregando..."
        : "Atualizar";
}

function getLocalDateString() {
    const now = new Date();
    const year = now.getFullYear();
    const month = String(now.getMonth() + 1).padStart(2, "0");
    const day = String(now.getDate()).padStart(2, "0");

    return `${year}-${month}-${day}`;
}

function formatTransactionDate(value) {
    const parts = String(value).split("-").map(Number);

    if (
        parts.length !== 3
        || parts.some((part) => !Number.isInteger(part))
    ) {
        return String(value);
    }

    return dateFormatter.format(
        new Date(Date.UTC(parts[0], parts[1] - 1, parts[2])),
    );
}

function renderCategories(categories, totalExpenses) {
    categoriesElement.replaceChildren();

    if (!categories.length) {
        categoriesElement.append(
            createElement(
                "p",
                "empty-state",
                "Nenhuma despesa registrada neste mês.",
            ),
        );
        return;
    }

    const largestCategory = Math.max(
        ...categories.map((item) => Number(item.total_despesas || 0)),
        0,
    );

    for (const category of categories) {
        const total = Number(category.total_despesas || 0);
        const quantity = Number(category.quantidade || 0);

        const row = createElement("article", "category-row");
        const heading = createElement("div", "category-heading");

        heading.append(
            createElement("span", "category-name", category.category),
            createElement("span", "category-total", formatCurrency(total)),
        );

        const track = createElement("div", "progress-track");
        track.setAttribute("role", "progressbar");
        track.setAttribute(
            "aria-label",
            `Gastos com ${category.category}`,
        );
        track.setAttribute("aria-valuemin", "0");
        track.setAttribute("aria-valuemax", "100");

        const percentageOfLargest = largestCategory > 0
            ? Math.min((total / largestCategory) * 100, 100)
            : 0;

        track.setAttribute(
            "aria-valuenow",
            String(percentageOfLargest),
        );

        const fill = createElement("div", "progress-fill");
        fill.style.width = `${percentageOfLargest}%`;
        track.append(fill);

        const quantityText = quantity === 1
            ? "1 lançamento"
            : `${quantity} lançamentos`;

        const share = totalExpenses > 0
            ? (total / totalExpenses) * 100
            : 0;

        const meta = createElement("div", "category-meta");

        meta.append(
            createElement("span", "", quantityText),
            createElement(
                "span",
                "",
                `${formatPercentage(share)} das despesas`,
            ),
        );

        row.append(heading, track, meta);
        categoriesElement.append(row);
    }
}

function getBudgetProgressClass(status) {
    if (
        status === "limite_atingido"
        || status === "limite_ultrapassado"
    ) {
        return "red";
    }

    if (status === "alerta") {
        return "orange";
    }

    return "green";
}

function renderBudgets(budgets) {
    budgetsElement.replaceChildren();

    if (!budgets.length) {
        budgetsElement.append(
            createElement(
                "p",
                "empty-state",
                "Nenhum orçamento definido para este mês.",
            ),
        );
        return;
    }

    for (const budget of budgets) {
        const spent = Number(budget.total_despesas || 0);
        const limit = Number(budget.monthly_limit || 0);
        const remaining = Number(budget.valor_restante || 0);
        const percentage = Number(budget.percentual_utilizado || 0);
        const safePercentage = Math.max(0, Math.min(percentage, 100));
        const status = budget.status || "normal";

        const row = createElement("article", "budget-row");
        const heading = createElement("div", "budget-heading");
        const details = createElement("div", "");

        details.append(
            createElement("div", "budget-name", budget.category),
            createElement(
                "span",
                `budget-status ${status}`,
                STATUS_LABELS[status] || "Status desconhecido",
            ),
        );

        heading.append(
            details,
            createElement("div", "budget-total", formatCurrency(limit)),
        );

        const meta = createElement("div", "budget-meta");

        meta.append(
            createElement("span", "", `Gasto: ${formatCurrency(spent)}`),
            createElement("span", "", formatPercentage(percentage)),
        );

        const track = createElement("div", "progress-track");
        track.setAttribute("role", "progressbar");
        track.setAttribute(
            "aria-label",
            `Orçamento de ${budget.category}`,
        );
        track.setAttribute("aria-valuemin", "0");
        track.setAttribute("aria-valuemax", "100");
        track.setAttribute("aria-valuenow", String(safePercentage));

        const fill = createElement(
            "div",
            `progress-fill ${getBudgetProgressClass(status)}`,
        );

        fill.style.width = `${safePercentage}%`;
        track.append(fill);

        const remainingText = remaining < 0
            ? `Excedido em ${formatCurrency(Math.abs(remaining))}`
            : `Restante: ${formatCurrency(remaining)}`;

        const footer = createElement("div", "budget-meta");
        footer.append(createElement("span", "", remainingText));

        const actions = createElement("div", "budget-actions");
        const editButton = createElement(
            "button",
            "transaction-action-button",
            "Alterar limite",
        );

        editButton.type = "button";
        editButton.addEventListener("click", () => {
            updateBudgetLimit(budget);
        });

        const deleteButton = createElement(
            "button",
            "transaction-action-button delete",
            "Excluir",
        );

        deleteButton.type = "button";
        deleteButton.addEventListener("click", () => {
            deleteBudget(budget);
        });

        actions.append(editButton, deleteButton);
        row.append(heading, meta, track, footer, actions);
        budgetsElement.append(row);
    }
}


function renderCategoryChart(categories, totalExpenses) {
    categoryChartElement.replaceChildren();

    if (!categories.length) {
        categoryChartElement.append(
            createElement(
                "p",
                "empty-state",
                "Não há despesas registradas neste mês.",
            ),
        );
        return;
    }

    const largestCategory = Math.max(
        ...categories.map((item) => Number(item.total_despesas || 0)),
        0,
    );

    for (const category of categories) {
        const total = Number(category.total_despesas || 0);
        const share = totalExpenses > 0
            ? (total / totalExpenses) * 100
            : 0;

        const row = createElement("div", "chart-category-row");
        const heading = createElement("div", "chart-category-heading");

        heading.append(
            createElement(
                "span",
                "chart-category-name",
                category.category,
            ),
            createElement(
                "span",
                "chart-category-value",
                formatCurrency(total),
            ),
        );

        const track = createElement("div", "chart-category-track");
        track.setAttribute("role", "progressbar");
        track.setAttribute(
            "aria-label",
            `Despesas da categoria ${category.category}`,
        );
        track.setAttribute("aria-valuemin", "0");
        track.setAttribute("aria-valuemax", "100");

        const width = largestCategory > 0
            ? Math.min((total / largestCategory) * 100, 100)
            : 0;

        track.setAttribute("aria-valuenow", String(width));

        const fill = createElement("div", "chart-category-fill");
        fill.style.width = `${width}%`;
        track.append(fill);

        row.append(
            heading,
            track,
            createElement(
                "div",
                "chart-category-meta",
                `${formatPercentage(share)} das despesas do mês`,
            ),
        );

        categoryChartElement.append(row);
    }
}

function createSvgElement(tag, attributes = {}, text = null) {
    const element = document.createElementNS(
        "http://www.w3.org/2000/svg",
        tag,
    );

    for (const [name, value] of Object.entries(attributes)) {
        element.setAttribute(name, String(value));
    }

    if (text !== null) {
        element.textContent = String(text);
    }

    return element;
}

function formatCompactCurrency(value) {
    const numericValue = Number(value) || 0;

    if (Math.abs(numericValue) < 1000) {
        return formatCurrency(numericValue);
    }

    const formatted = new Intl.NumberFormat("pt-BR", {
        notation: "compact",
        maximumFractionDigits: 1,
    }).format(numericValue);

    return `R$ ${formatted}`;
}

function renderTrendChartSummary(history) {
    const latestItem = history.length ? history[history.length - 1] : null;
    const monthNames = [
        "janeiro", "fevereiro", "março", "abril",
        "maio", "junho", "julho", "agosto",
        "setembro", "outubro", "novembro", "dezembro",
    ];
    const month = Number(latestItem?.month);
    const year = Number(latestItem?.year);
    const monthLabel = latestItem
        ? Number.isInteger(month) && month >= 1 && month <= 12
            && Number.isInteger(year) && year > 0
            ? `${monthNames[month - 1]} de ${year}`
            : latestItem.label || "—"
        : "—";

    if (trendSummaryMonthElement) {
        trendSummaryMonthElement.textContent = monthLabel;
    }
    const summaryValues = [
        [trendSummaryIncomeElement, latestItem?.total_receitas],
        [trendSummaryExpenseElement, latestItem?.total_despesas],
        [trendSummaryBalanceElement, latestItem?.saldo],
    ];

    for (const [element, value] of summaryValues) {
        if (!element) {
            continue;
        }

        element.textContent = latestItem
            ? formatCurrency(Number(value || 0))
            : "—";
    }
}

function renderTrendChart(history) {
    trendChartElement.replaceChildren();
    renderTrendChartSummary(history);

    if (!history.length) {
        trendChartElement.append(
            createElement(
                "p",
                "empty-state",
                "Não há dados disponíveis para o período.",
            ),
        );
        return;
    }

    const hasMovements = history.some((item) =>
        ["total_receitas", "total_despesas", "saldo"].some(
            (key) => Number(item[key] || 0) !== 0,
        ),
    );

    if (!hasMovements) {
        trendChartElement.append(
            createElement(
                "p",
                "empty-state trend-chart-empty",
                "Nenhuma movimentação financeira neste período.",
            ),
        );
        return;
    }

    const width = 440;
    const height = 265;
    const left = 64;
    const right = 14;
    const top = 18;
    const bottom = 42;
    const plotWidth = width - left - right;
    const plotHeight = height - top - bottom;

    const series = [
        {
            key: "total_receitas",
            label: "Receitas",
            className: "income",
        },
        {
            key: "total_despesas",
            label: "Despesas",
            className: "expense",
        },
        {
            key: "saldo",
            label: "Saldo",
            className: "balance",
        },
    ];

    const values = history.flatMap((item) =>
        series.map((itemSeries) => Number(item[itemSeries.key] || 0)),
    );

    let minValue = Math.min(0, ...values);
    let maxValue = Math.max(0, ...values);

    if (minValue === maxValue) {
        maxValue = minValue + 1;
    }

    const padding = (maxValue - minValue) * 0.08;
    const hasNegativeValues = values.some((value) => value < 0);

    if (hasNegativeValues) {
        minValue -= padding;
    }

    maxValue += padding;

    const x = (index) => history.length === 1
        ? left + plotWidth / 2
        : left + (index / (history.length - 1)) * plotWidth;

    const y = (value) =>
        top + ((maxValue - value) / (maxValue - minValue)) * plotHeight;

    const svg = createSvgElement("svg", {
        viewBox: `0 0 ${width} ${height}`,
        role: "img",
        "aria-label": "Evolução mensal das receitas, despesas e saldo",
        preserveAspectRatio: "xMidYMid meet",
    });



    // Linhas horizontais, incluindo os valores do eixo vertical.
    for (let index = 0; index <= 4; index += 1) {
        const value = maxValue - (
            (maxValue - minValue) * index / 4
        );
        const positionY = y(value);

        svg.append(
            createSvgElement("line", {
                x1: left,
                y1: positionY,
                x2: width - right,
                y2: positionY,
                class: "chart-grid-line",
            }),
            createSvgElement(
                "text",
                {
                    x: left - 8,
                    y: positionY + 3,
                    "text-anchor": "end",
                    class: "chart-axis-label",
                },
                formatCompactCurrency(value),
            ),
        );
    }

    // Distribui os rótulos uniformemente para evitar sobreposição.
    const maxLabels = 6;
    const labelCount = Math.min(history.length, maxLabels);

    const labelIndexes = new Set(
        Array.from({ length: labelCount }, (_, labelIndex) => {
            if (labelCount === 1) {
                return 0;
            }

            return Math.round(
                labelIndex * (history.length - 1) / (labelCount - 1),
            );
        }),
    );

    history.forEach((item, index) => {
        if (!labelIndexes.has(index)) {
            return;
        }

        // Alinha as extremidades para não cortar os rótulos nas bordas.
        const anchor = history.length === 1
            ? "middle"
            : index === 0
                ? "start"
                : index === history.length - 1
                    ? "end"
                    : "middle";

        svg.append(
            createSvgElement(
                "text",
                {
                    x: x(index),
                    y: height - 12,
                    "text-anchor": anchor,
                    class: "chart-axis-label",
                },
                item.label,
            ),
        );
    });

    // Desenha primeiro o saldo e deixa despesas por último,
    // para que a linha vermelha não fique escondida pela linha do saldo.
    const drawingOrder = [...series].sort((left, right) => {
        const priority = {
            balance: 0,
            income: 1,
            expense: 2,
        };

        return priority[left.className] - priority[right.className];
    });

    const tooltipWidth = 156;
    const tooltipHeight = 52;

    const tooltipGroup = createSvgElement("g", {
        class: "chart-tooltip",
        "aria-hidden": "true",
        visibility: "hidden",
    });

    const tooltipBackground = createSvgElement("rect", {
        width: tooltipWidth,
        height: tooltipHeight,
        rx: 9,
        class: "chart-tooltip-background",
    });

    const tooltipHeading = createSvgElement("text", {
        x: 12,
        y: 19,
        class: "chart-tooltip-heading",
    });

    const tooltipValue = createSvgElement("text", {
        x: 12,
        y: 40,
        class: "chart-tooltip-value",
    });

    tooltipGroup.append(tooltipBackground, tooltipHeading, tooltipValue);

    function showTrendTooltip(point, itemSeries) {
        const tooltipX = Math.max(
            4,
            Math.min(point.x - tooltipWidth / 2, width - tooltipWidth - 4),
        );

        const aboveY = point.y - tooltipHeight - 10;
        const tooltipY = aboveY >= 4
            ? aboveY
            : Math.min(height - tooltipHeight - 4, point.y + 10);

        tooltipHeading.setAttribute(
            "class",
            `chart-tooltip-heading ${itemSeries.className}`,
        );
        tooltipHeading.textContent = `${itemSeries.label} · ${point.label}`;
        tooltipValue.textContent = formatCurrency(point.value);

        tooltipGroup.setAttribute(
            "transform",
            `translate(${tooltipX} ${tooltipY})`,
        );
        tooltipGroup.setAttribute("visibility", "visible");
        tooltipGroup.setAttribute("aria-hidden", "false");
    }

    function hideTrendTooltip() {
        tooltipGroup.setAttribute("visibility", "hidden");
        tooltipGroup.setAttribute("aria-hidden", "true");
    }

    for (const itemSeries of drawingOrder) {
        const points = history.map((item, index) => ({
            x: x(index),
            y: y(Number(item[itemSeries.key] || 0)),
            value: Number(item[itemSeries.key] || 0),
            label: item.label,
        }));

        const pathData = points.map((point, index) =>
            `${index === 0 ? "M" : "L"} ${point.x} ${point.y}`,
        ).join(" ");

        svg.append(
            createSvgElement("path", {
                d: pathData,
                class: `chart-series-line ${itemSeries.className}`,
            }),
        );

        for (const point of points) {
            const circle = createSvgElement("circle", {
                cx: point.x,
                cy: point.y,
                r: 4,
                class: `chart-point ${itemSeries.className}`,
                tabindex: "0",
                "aria-label": `${itemSeries.label} — ${point.label}: ${
                    formatCurrency(point.value)
                }`,
            });

            circle.addEventListener("mouseenter", () => {
                showTrendTooltip(point, itemSeries);
            });

            circle.addEventListener("focus", () => {
                showTrendTooltip(point, itemSeries);
            });

            circle.addEventListener("mouseleave", () => {
                if (document.activeElement !== circle) {
                    hideTrendTooltip();
                }
            });

            circle.addEventListener("blur", hideTrendTooltip);
            svg.append(circle);
        }
    }

    svg.append(tooltipGroup);
    trendChartElement.append(svg);
}

async function loadMonthlyHistory(year, month) {
    const period = trendPeriodSelect.value || "6";
    const periodLabel = trendPeriodLabels[period] || trendPeriodLabels["6"];

    if (trendChartTitleElement) {
        trendChartTitleElement.textContent = periodLabel;
    }

    const params = new URLSearchParams({
        year: String(year),
        month: String(month),
        period,
    });

    try {
        const response = await fetch(
            `/dashboard/history?${params.toString()}`,
            {
                headers: {
                    Accept: "application/json",
                },
            },
        );

        if (!response.ok) {
            throw new Error(
                await readErrorMessage(
                    response,
                    "Não foi possível carregar a evolução mensal.",
                ),
            );
        }

        const history = await response.json();
        renderTrendChart(history);
    } catch (error) {
        console.error("Erro ao carregar o histórico mensal:", error);

        renderTrendChartSummary([]);
        trendChartElement.replaceChildren();
        trendChartElement.append(
            createElement(
                "p",
                "empty-state",
                "Não foi possível carregar o gráfico de evolução mensal.",
            ),
        );
    }
}

function renderMonthlyComparison(element, currentValue, previousValue, inverse = false) {
    const current = Number(currentValue ?? 0);
    const previous = Number(previousValue ?? 0);

    element.className = "metric-comparison";

    if (current === previous) {
        element.textContent = "Sem variação em relação ao mês anterior";
        element.classList.add("neutral");
        return;
    }

    if (previous === 0) {
        element.textContent =
            `Sem base percentual (mês anterior: ${formatCurrency(previous)})`;
        element.classList.add("neutral");
        return;
    }

    const difference = current - previous;
    const percentage = Math.abs(difference / Math.abs(previous)) * 100;
    const direction = difference > 0 ? "↑" : "↓";
    const isPositive = inverse ? difference < 0 : difference > 0;

    element.textContent =
        `${direction} ${formatPercentage(percentage)} em relação ao mês anterior`;
    element.classList.add(isPositive ? "positive" : "negative");
}

function renderDashboard(data) {
    const income = Number(data.total_receitas || 0);
    const expenses = Number(data.total_despesas || 0);
    const contributions = Number(data.total_aportes || 0);
    const balance = Number(data.saldo || 0);

    incomeElement.textContent = formatCurrency(income);
    expensesElement.textContent = formatCurrency(expenses);
    contributionsElement.textContent = formatCurrency(contributions);
    balanceElement.textContent = formatCurrency(balance);

    balanceElement.style.color = balance < 0
        ? "var(--red)"
        : "var(--green)";

    const previous = data.comparativo_mes_anterior || {};

    renderMonthlyComparison(
        incomeComparisonElement,
        income,
        previous.total_receitas,
    );
    renderMonthlyComparison(
        expensesComparisonElement,
        expenses,
        previous.total_despesas,
        true,
    );
    renderMonthlyComparison(
        contributionsComparisonElement,
        contributions,
        previous.total_aportes,
    );
    renderMonthlyComparison(
        balanceComparisonElement,
        balance,
        previous.saldo,
    );

    renderFinancialInsights(income, expenses, balance);

    renderCategories(data.gastos_por_categoria || [], expenses);
    renderCategoryChart(data.gastos_por_categoria || [], expenses);
    renderBudgets(data.orcamentos || []);
}

function populateCategoryFilter(categories) {
    const previousCategory = transactionCategoryFilter.value;
    const values = new Set(categories.filter(Boolean));

    // Preserva uma categoria selecionada mesmo se a página atual não
    // contiver lançamentos dessa categoria.
    if (previousCategory) {
        values.add(previousCategory);
    }

    transactionCategoryFilter.replaceChildren();

    const allOption = createElement("option", "", "Todas as categorias");
    allOption.value = "";
    transactionCategoryFilter.append(allOption);

    for (const category of [...values].sort((a, b) =>
        a.localeCompare(b, "pt-BR")
    )) {
        const option = createElement("option", "", category);
        option.value = category;
        transactionCategoryFilter.append(option);
    }

    transactionCategoryFilter.value = previousCategory;
}

function applyTransactionFilters() {
    currentPage = 1;
    loadTransactions(Number(yearInput.value), Number(monthInput.value));
}

function updatePaginationControls(total, page, pageSize, totalPages) {
    currentPage = page;
    currentPageSize = pageSize;
    currentTotalPages = totalPages;

    const first = total === 0 ? 0 : ((page - 1) * pageSize) + 1;
    const last = Math.min(page * pageSize, total);

    transactionsPageInfo.textContent =
        `Exibindo ${first}–${last} de ${total} · Página ${page} de ${totalPages}`;

    transactionsPreviousButton.disabled = page <= 1;
    transactionsNextButton.disabled = page >= totalPages;
}

function renderTransactions(transactions) {
    transactionsList.replaceChildren();

    if (!transactions.length) {
        const row = createElement("tr", "");
        const cell = createElement(
            "td",
            "empty-state",
            "Nenhuma movimentação encontrada para os filtros selecionados.",
        );

        cell.colSpan = 6;
        row.append(cell);
        transactionsList.append(row);
        return;
    }

    for (const transaction of transactions) {
        const isIncome = transaction.type === "receita";
        const typeClass = isIncome ? "income" : "expense";
        const typeLabel = isIncome ? "Receita" : "Despesa";
        const row = createElement("tr", "");

        row.append(
            createElement(
                "td",
                "",
                formatTransactionDate(transaction.transaction_date),
            ),
            createElement(
                "td",
                "transaction-description",
                transaction.description,
            ),
            createElement("td", "", transaction.category),
        );

        const typeCell = createElement("td", "");
        typeCell.append(
            createElement("span", `transaction-type ${typeClass}`, typeLabel),
        );
        row.append(typeCell);

        row.append(
            createElement(
                "td",
                `transaction-amount ${typeClass}`,
                `${isIncome ? "+" : "−"} ${formatCurrency(transaction.amount)}`,
            ),
        );

        const actionsCell = createElement("td", "");
        const actions = createElement("div", "transaction-actions");

        const editButton = createElement(
            "button",
            "transaction-action-button",
            "Editar",
        );
        editButton.type = "button";
        editButton.setAttribute(
            "aria-label",
            `Editar ${transaction.description}`,
        );
        editButton.addEventListener("click", () => editTransaction(transaction));

        const deleteButton = createElement(
            "button",
            "transaction-action-button delete",
            "Excluir",
        );
        deleteButton.type = "button";
        deleteButton.setAttribute(
            "aria-label",
            `Excluir ${transaction.description}`,
        );
        deleteButton.addEventListener("click", () => deleteTransaction(transaction));

        actions.append(editButton, deleteButton);
        actionsCell.append(actions);
        row.append(actionsCell);
        transactionsList.append(row);
    }
}

async function loadTransactions(year, month) {
    transactionsMessage.textContent = "Carregando movimentações...";
    transactionsList.replaceChildren();

    const startDate = transactionStartDateFilter.value;
    const endDate = transactionEndDateFilter.value;

    if (startDate && endDate && startDate > endDate) {
        transactionsMessage.textContent =
            "A data inicial não pode ser posterior à data final.";
        currentTransactions = [];
        renderTransactions([]);
        updatePaginationControls(0, 1, currentPageSize, 1);
        return;
    }

    currentPageSize = Number(transactionPageSizeSelect.value) || 10;

    const params = new URLSearchParams({
        page: String(currentPage),
        page_size: String(currentPageSize),
    });

    const type = transactionTypeFilter.value;
    const category = transactionCategoryFilter.value;

    if (type) params.set("tipo", type);
    if (category) params.set("categoria", category);
    if (startDate) params.set("data_inicio", startDate);
    if (endDate) params.set("data_fim", endDate);

    try {
        const response = await fetch(
            `/transactions/paginated?${params.toString()}`,
            {
                headers: { Accept: "application/json" },
            },
        );

        if (!response.ok) {
            throw new Error(
                await readErrorMessage(
                    response,
                    "Não foi possível carregar as movimentações.",
                ),
            );
        }

        const data = await response.json();

        currentTransactions = data.items;
        currentPage = data.page;
        currentTotalPages = data.total_pages;

        populateCategoryFilter(data.categories);
        renderTransactions(currentTransactions);

        updatePaginationControls(
            data.total,
            data.page,
            data.page_size,
            data.total_pages,
        );

        transactionsMessage.textContent =
            data.total === 1
                ? "1 movimentação encontrada."
                : `${data.total} movimentações encontradas.`;
    } catch (error) {
        console.error("Erro ao carregar movimentações:", error);

        currentTransactions = [];
        renderTransactions([]);
        updatePaginationControls(0, 1, currentPageSize, 1);

        transactionsMessage.textContent =
            "Não foi possível carregar as movimentações. Verifique a conexão com a API.";
    }
}

function setTransactionDateRangeToMonth(year, month) {
    const monthText = String(month).padStart(2, "0");
    const lastDay = new Date(year, month, 0).getDate();

    transactionStartDateFilter.value = `${year}-${monthText}-01`;
    transactionEndDateFilter.value =
        `${year}-${monthText}-${String(lastDay).padStart(2, "0")}`;
}


async function exportTransactionsCsv() {
    const startDate = transactionStartDateFilter.value;
    const endDate = transactionEndDateFilter.value;

    if (startDate && endDate && startDate > endDate) {
        transactionsMessage.textContent =
            "A data inicial não pode ser posterior à data final.";
        return;
    }

    exportTransactionsButton.disabled = true;
    exportTransactionsButton.textContent = "Exportando...";

    try {
        const params = new URLSearchParams();

        if (transactionTypeFilter.value) {
            params.set("tipo", transactionTypeFilter.value);
        }

        if (transactionCategoryFilter.value) {
            params.set("categoria", transactionCategoryFilter.value);
        }

        if (startDate) {
            params.set("data_inicio", startDate);
        }

        if (endDate) {
            params.set("data_fim", endDate);
        }

        const query = params.toString();
        const url = query
            ? `/transactions/export.csv?${query}`
            : "/transactions/export.csv";

        const response = await fetch(url, {
            headers: {
                Accept: "text/csv",
            },
        });

        if (!response.ok) {
            throw new Error(
                await readErrorMessage(
                    response,
                    "Não foi possível exportar as movimentações.",
                ),
            );
        }

        const blob = await response.blob();
        const records = Number(
            response.headers.get("X-Exported-Records") || 0,
        );

        const objectUrl = URL.createObjectURL(blob);
        const link = document.createElement("a");

        link.href = objectUrl;
        link.download = `movimentacoes_${startDate || "inicio"}_${
            endDate || "sem_limite"
        }.csv`;

        document.body.append(link);
        link.click();
        link.remove();

        window.setTimeout(() => URL.revokeObjectURL(objectUrl), 1000);

        transactionsMessage.textContent =
            `CSV exportado com ${records} movimentação(ões).`;
    } catch (error) {
        console.error("Erro ao exportar CSV:", error);

        transactionsMessage.textContent =
            error.message || "Não foi possível exportar o CSV.";
    } finally {
        exportTransactionsButton.disabled = false;
        exportTransactionsButton.textContent = "Exportar CSV";
    }
}


async function importTransactionsCsv(file) {
    if (!file) {
        return;
    }

    importTransactionsButton.disabled = true;
    importTransactionsButton.textContent = "Importando...";
    transactionsMessage.textContent = "Importando movimentações do CSV...";

    try {
        const formData = new FormData();
        formData.append("file", file);

        const response = await fetch("/transactions/import.csv", {
            method: "POST",
            body: formData,
            headers: {
                Accept: "application/json",
            },
        });

        if (!response.ok) {
            throw new Error(
                await readErrorMessage(
                    response,
                    "Não foi possível importar o arquivo CSV.",
                ),
            );
        }

        const result = await response.json();
        const imported = Number(result.importadas || 0);
        const duplicates = Number(result.duplicadas || 0);
        const invalid = Number(result.invalidas || 0);

        let message =
            `Importação concluída: ${imported} importada(s), ` +
            `${duplicates} duplicada(s) e ${invalid} inválida(s).`;

        if (Array.isArray(result.detalhes_invalidos)
            && result.detalhes_invalidos.length > 0) {
            const details = result.detalhes_invalidos
                .slice(0, 5)
                .map((item) => {
                    if (typeof item === "string") {
                        return item;
                    }

                    return item.mensagem
                        || item.erro
                        || JSON.stringify(item);
                });

            message += " Detalhes: " + details.join(" | ");

            if (result.detalhes_invalidos.length > 5) {
                message += " | Há mais erros no resultado da importação.";
            }
        }

        transactionsMessage.textContent = message;
        currentPage = 1;

        await loadDashboard();
    } catch (error) {
        console.error("Erro ao importar CSV:", error);
        transactionsMessage.textContent =
            error.message || "Não foi possível importar o CSV.";
    } finally {
        importTransactionsButton.disabled = false;
        importTransactionsButton.textContent = "Importar CSV";
        importTransactionsFile.value = "";
    }
}

function handleDashboardPeriodChange() {
    const year = Number(yearInput.value);
    const month = Number(monthInput.value);

    if (
        Number.isInteger(year) && year >= 2000 && year <= 2100 &&
        Number.isInteger(month) && month >= 1 && month <= 12
    ) {
        setTransactionDateRangeToMonth(year, month);
    }

    currentPage = 1;
    loadDashboard();
}


const GOAL_TYPE_LABELS = {
    reserva_emergencia: "Reserva de emergência",
    investimento: "Investimento",
    compra: "Compra",
    viagem: "Viagem",
    outro: "Outro",
};

function showFinancialGoalMessage(text, type = "") {
    financialGoalFormMessage.textContent = text;
    financialGoalFormMessage.className = "form-feedback";

    if (type) {
        financialGoalFormMessage.classList.add(type);
    }
}

function showContributionMessage(text, type = "") {
    contributionFormMessage.textContent = text;
    contributionFormMessage.className = "form-feedback";

    if (type) {
        contributionFormMessage.classList.add(type);
    }
}

function formatGoalDate(value) {
    if (!value) {
        return "Sem data-alvo definida";
    }

    return dateFormatter.format(new Date(`${value}T00:00:00Z`));
}

function startGoalEditing(goal) {
    editingGoalId = goal.id;
    goalNameInput.value = goal.name;
    goalTypeInput.value = goal.goal_type;
    goalTargetAmountInput.value = goal.target_amount;
    goalTargetDateInput.value = goal.target_date || "";

    financialGoalFormTitle.textContent = "Editar meta";
    saveFinancialGoalButton.textContent = "Salvar alterações";
    cancelGoalEditButton.hidden = false;
    showFinancialGoalMessage("Editando meta. Salve ou cancele a alteração.");
    financialGoalForm.scrollIntoView({ behavior: "smooth", block: "center" });
    goalNameInput.focus();
}

function cancelGoalEditing() {
    editingGoalId = null;
    financialGoalForm.reset();
    financialGoalFormTitle.textContent = "Criar nova meta";
    saveFinancialGoalButton.textContent = "Criar meta";
    cancelGoalEditButton.hidden = true;
    showFinancialGoalMessage("");
}

function startContributionEditing(contribution, goalId) {
    editingContributionId = contribution.id;
    contributionGoalSelect.value = goalId;
    contributionAmountInput.value = contribution.amount;
    contributionDateInput.value = contribution.contribution_date;
    contributionNotesInput.value = contribution.notes || "";

    contributionFormTitle.textContent = "Editar aporte";
    saveContributionButton.textContent = "Salvar alterações";
    cancelContributionEditButton.hidden = false;
    showContributionMessage("Editando aporte. Salve ou cancele a alteração.");
    contributionForm.scrollIntoView({ behavior: "smooth", block: "center" });
    contributionAmountInput.focus();
}

function cancelContributionEditing() {
    const selectedGoalId = contributionGoalSelect.value;

    editingContributionId = null;
    contributionForm.reset();
    contributionGoalSelect.value = selectedGoalId;
    contributionDateInput.value = getLocalDateString();

    contributionFormTitle.textContent = "Registrar aporte realizado";
    saveContributionButton.textContent = "Registrar aporte";
    cancelContributionEditButton.hidden = true;
    showContributionMessage("");
}

function renderFinancialGoals(goals) {
    financialGoalsList.replaceChildren();

    const totalSaved = goals.reduce(
        (sum, goal) => sum + Number(goal.total_contributed || 0),
        0,
    );
    const totalTarget = goals.reduce(
        (sum, goal) => sum + Number(goal.target_amount || 0),
        0,
    );

    goalsCountElement.textContent = String(goals.length);
    goalsTotalSavedElement.textContent = formatCurrency(totalSaved);
    goalsTotalTargetElement.textContent = formatCurrency(totalTarget);

    if (goals.length === 0) {
        financialGoalsList.append(
            createElement(
                "p",
                "empty-state",
                "Você ainda não cadastrou metas. Crie sua primeira meta acima.",
            ),
        );
        return;
    }

    for (const goal of goals) {
        const card = createElement("article", "financial-goal-card");
        const header = createElement("div", "financial-goal-card-header");
        const titleGroup = createElement("div", "financial-goal-title-group");
        const title = createElement("h4", "financial-goal-name", goal.name);
        const type = createElement(
            "span",
            "financial-goal-type",
            GOAL_TYPE_LABELS[goal.goal_type] || goal.goal_type,
        );

        titleGroup.append(title, type);
        header.append(titleGroup);

        const target = createElement(
            "p",
            "financial-goal-target",
            `Meta: ${formatCurrency(goal.target_amount)}`,
        );

        const progressRow = createElement("div", "financial-goal-progress-row");
        const progressLabel = createElement("span", "", "Progresso");
        const progressPercent = Number(goal.progress_percent || 0);
        const progressValue = createElement(
            "strong",
            "",
            formatPercentage(progressPercent),
        );
        progressRow.append(progressLabel, progressValue);

        const progressTrack = createElement("div", "goal-progress-track");
        progressTrack.setAttribute("role", "progressbar");
        progressTrack.setAttribute(
            "aria-label",
            `Progresso da meta ${goal.name}`,
        );
        progressTrack.setAttribute("aria-valuemin", "0");
        progressTrack.setAttribute("aria-valuemax", "100");
        progressTrack.setAttribute(
            "aria-valuenow",
            String(Math.min(100, Math.max(0, progressPercent))),
        );

        const progressFill = createElement("div", "goal-progress-fill");
        progressFill.style.width =
            `${Math.min(100, Math.max(0, progressPercent))}%`;
        progressTrack.append(progressFill);

        const values = createElement("div", "financial-goal-values");
        const saved = createElement("div", "financial-goal-value-item");
        saved.append(
            createElement("span", "", "Acumulado"),
            createElement("strong", "", formatCurrency(goal.total_contributed)),
        );

        const remaining = createElement("div", "financial-goal-value-item");
        remaining.append(
            createElement("span", "", "Falta"),
            createElement("strong", "", formatCurrency(goal.amount_remaining)),
        );
        values.append(saved, remaining);

        const date = createElement(
            "p",
            "financial-goal-date",
            formatGoalDate(goal.target_date),
        );

        const actions = createElement("div", "financial-goal-actions");

        const editButton = createElement(
            "button",
            "button-secondary",
            "Editar meta",
        );
        editButton.type = "button";
        editButton.addEventListener("click", () => startGoalEditing(goal));

        const historyButton = createElement(
            "button",
            "button-secondary",
            "Ver aportes",
        );
        historyButton.type = "button";
        historyButton.addEventListener("click", () => {
            contributionGoalSelect.value = goal.id;
            loadGoalContributions(goal.id);
            contributionGoalSelect.focus();
        });

        const deleteButton = createElement(
            "button",
            "goal-delete-button",
            "Excluir meta",
        );
        deleteButton.type = "button";
        deleteButton.addEventListener("click", () => {
            deleteFinancialGoal(goal.id, goal.name);
        });

        actions.append(editButton, historyButton, deleteButton);
        card.append(header, target, progressRow, progressTrack, values, date, actions);
        financialGoalsList.append(card);
    }
}

async function loadGoalContributions(goalId) {
    financialContributionsList.replaceChildren();

    if (!goalId) {
        financialContributionsList.append(
            createElement(
                "p",
                "empty-state",
                "Cadastre uma meta para registrar e consultar aportes.",
            ),
        );
        return;
    }

    try {
        const response = await fetch(
            `/financial-goals/${encodeURIComponent(goalId)}/contributions`,
            { headers: { Accept: "application/json" } },
        );

        if (!response.ok) {
            throw new Error(
                await readErrorMessage(
                    response,
                    "Não foi possível carregar o histórico de aportes.",
                ),
            );
        }

        const contributions = await response.json();

        if (contributions.length === 0) {
            financialContributionsList.append(
                createElement(
                    "p",
                    "empty-state",
                    "Nenhum aporte registrado para esta meta.",
                ),
            );
            return;
        }

        for (const contribution of contributions) {
            const item = createElement("article", "financial-contribution-item");
            const details = createElement(
                "div",
                "financial-contribution-details",
            );
            details.append(
                createElement(
                    "strong",
                    "",
                    formatCurrency(contribution.amount),
                ),
                createElement(
                    "span",
                    "",
                    formatGoalDate(contribution.contribution_date),
                ),
            );

            const notes = createElement(
                "p",
                "financial-contribution-notes",
                contribution.notes || "Sem observação",
            );

            const actions = createElement(
                "div",
                "financial-contribution-actions",
            );

            const editButton = createElement(
                "button",
                "button-secondary",
                "Editar aporte",
            );
            editButton.type = "button";
            editButton.addEventListener("click", () => {
                startContributionEditing(contribution, goalId);
            });

            const deleteButton = createElement(
                "button",
                "goal-delete-button",
                "Excluir aporte",
            );
            deleteButton.type = "button";
            deleteButton.addEventListener("click", () => {
                deleteFinancialContribution(
                    contribution.id,
                    contribution.amount,
                );
            });

            actions.append(editButton, deleteButton);
            item.append(details, notes, actions);
            financialContributionsList.append(item);
        }
    } catch (error) {
        console.error("Erro ao carregar aportes:", error);
        financialContributionsList.replaceChildren(
            createElement(
                "p",
                "empty-state",
                "Não foi possível carregar os aportes desta meta.",
            ),
        );
    }
}

async function loadFinancialProfile() {
    try {
        const response = await fetch("/financial-profile", {
            headers: { Accept: "application/json" },
        });

        if (!response.ok) {
            throw new Error(
                await readErrorMessage(
                    response,
                    "Não foi possível carregar o perfil financeiro.",
                ),
            );
        }

        const profile = await response.json();

        emergencyReserveBalanceInput.value =
            profile.emergency_reserve_balance ?? 0;
        highInterestDebtBalanceInput.value =
            profile.high_interest_debt_balance ?? 0;
        upcomingCommitmentsInput.value =
            profile.upcoming_commitments ?? 0;
        reserveMonthsInput.value = profile.reserve_months ?? 6;
        investmentRatePercentInput.value =
            profile.investment_rate_percent ?? 20;
    } catch (error) {
        console.error("Erro ao carregar perfil financeiro:", error);
        showFinancialProfileMessage(
            error.message || "Não foi possível carregar o perfil financeiro.",
            "error",
        );
    }
}

function showFinancialProfileMessage(text, type = "") {
    financialProfileFormMessage.textContent = text;
    financialProfileFormMessage.className = "form-feedback";

    if (type) {
        financialProfileFormMessage.classList.add(type);
    }
}

async function loadInvestmentRecommendation(year, month) {
    if (!investmentRecommendationStatus) {
        return;
    }

    investmentRecommendationStatus.textContent = "Calculando recomendação...";

    try {
        const params = new URLSearchParams({
            year: String(year),
            month: String(month),
        });

        const response = await fetch(
            `/financial-profile/recommendation?${params.toString()}`,
            { headers: { Accept: "application/json" } },
        );

        if (!response.ok) {
            throw new Error(
                await readErrorMessage(
                    response,
                    "Não foi possível carregar a recomendação financeira.",
                ),
            );
        }

        const recommendation = await response.json();

        investmentRecommendationStatus.textContent =
            recommendation.status === "insufficient_history"
                ? "Histórico insuficiente"
                : "Recomendação atualizada";
        investmentRecommendationText.textContent =
            recommendation.recomendacao;
        investmentCurrentReserve.textContent =
            formatCurrency(recommendation.reserva_atual);
        investmentReserveTarget.textContent =
            recommendation.meta_reserva == null
                ? "Aguardando histórico"
                : formatCurrency(recommendation.meta_reserva);
        investmentAvailableMargin.textContent =
            formatCurrency(recommendation.margem_apos_compromissos);
        const hasInsufficientHistory =
            recommendation.status === "insufficient_history";
        investmentSuggestedAmount.textContent = hasInsufficientHistory
            ? "Aguardando histórico"
            : formatCurrency(recommendation.investimento_sugerido);
        investmentReserveContribution.textContent = hasInsufficientHistory
            ? "Aguardando histórico"
            : formatCurrency(recommendation.aporte_sugerido_para_reserva);
        investmentRecommendationNote.textContent =
            recommendation.meta_reserva == null
                ? `${recommendation.observacao} Histórico com movimentações: ${recommendation.meses_com_movimentacoes}/3 meses necessários para definir a meta.`
                : recommendation.observacao;
    } catch (error) {
        console.error("Erro ao carregar recomendação financeira:", error);
        investmentRecommendationStatus.textContent =
            "Não foi possível atualizar";
        investmentRecommendationText.textContent =
            error.message || "Não foi possível carregar a recomendação financeira.";
    }
}

async function loadFinancialGoals() {
    financialGoalsList.replaceChildren(
        createElement("p", "empty-state", "Carregando metas financeiras..."),
    );

    try {
        const response = await fetch("/financial-goals", {
            headers: { Accept: "application/json" },
        });

        if (!response.ok) {
            throw new Error(
                await readErrorMessage(
                    response,
                    "Não foi possível carregar as metas financeiras.",
                ),
            );
        }

        const goals = await response.json();
        renderFinancialGoals(goals);

        const previousSelection = contributionGoalSelect.value;
        contributionGoalSelect.replaceChildren();

        if (goals.length === 0) {
            const option = createElement(
                "option",
                "",
                "Cadastre uma meta primeiro",
            );
            option.value = "";
            contributionGoalSelect.append(option);
            contributionGoalSelect.disabled = true;
            saveContributionButton.disabled = true;
            await loadGoalContributions("");
            return;
        }

        for (const goal of goals) {
            const option = createElement("option", "", goal.name);
            option.value = goal.id;
            contributionGoalSelect.append(option);
        }

        const selectionExists = goals.some(
            (goal) => goal.id === previousSelection,
        );
        contributionGoalSelect.value = selectionExists
            ? previousSelection
            : goals[0].id;

        contributionGoalSelect.disabled = false;
        saveContributionButton.disabled = false;

        await loadGoalContributions(contributionGoalSelect.value);
    } catch (error) {
        console.error("Erro ao carregar metas financeiras:", error);
        financialGoalsList.replaceChildren(
            createElement(
                "p",
                "empty-state",
                "Não foi possível carregar as metas. Confira a conexão com a API.",
            ),
        );
        showFinancialGoalMessage(
            error.message || "Erro ao carregar metas financeiras.",
            "error",
        );
    }
}

async function submitFinancialProfile(event) {
    event.preventDefault();

    const payload = {
        emergency_reserve_balance: emergencyReserveBalanceInput.value,
        high_interest_debt_balance: highInterestDebtBalanceInput.value,
        upcoming_commitments: upcomingCommitmentsInput.value,
        reserve_months: Number(reserveMonthsInput.value),
        investment_rate_percent: Number(investmentRatePercentInput.value),
    };

    saveFinancialProfileButton.disabled = true;
    showFinancialProfileMessage("Salvando perfil financeiro...");

    try {
        const response = await fetch("/financial-profile", {
            method: "PUT",
            headers: {
                "Content-Type": "application/json",
                Accept: "application/json",
            },
            body: JSON.stringify(payload),
        });

        if (!response.ok) {
            throw new Error(
                await readErrorMessage(
                    response,
                    "Não foi possível salvar o perfil financeiro.",
                ),
            );
        }

        await loadFinancialProfile();
        await loadInvestmentRecommendation(
            Number(yearInput.value),
            Number(monthInput.value),
        );

        showFinancialProfileMessage(
            "Perfil financeiro salvo com sucesso.",
            "success",
        );
    } catch (error) {
        console.error("Erro ao salvar perfil financeiro:", error);
        showFinancialProfileMessage(
            error.message || "Não foi possível salvar o perfil financeiro.",
            "error",
        );
    } finally {
        saveFinancialProfileButton.disabled = false;
    }
}

async function submitFinancialGoal(event) {
    event.preventDefault();

    const isEditing = editingGoalId !== null;
    const payload = {
        name: goalNameInput.value.trim(),
        goal_type: goalTypeInput.value,
        target_amount: goalTargetAmountInput.value,
        target_date: goalTargetDateInput.value || null,
    };

    saveFinancialGoalButton.disabled = true;
    showFinancialGoalMessage(
        isEditing ? "Salvando alterações da meta..." : "Criando meta...",
    );

    try {
        const url = isEditing
            ? `/financial-goals/${encodeURIComponent(editingGoalId)}`
            : "/financial-goals";
        const response = await fetch(url, {
            method: isEditing ? "PUT" : "POST",
            headers: {
                "Content-Type": "application/json",
                Accept: "application/json",
            },
            body: JSON.stringify(payload),
        });

        if (!response.ok) {
            throw new Error(
                await readErrorMessage(
                    response,
                    "Não foi possível salvar a meta.",
                ),
            );
        }

        cancelGoalEditing();
        await loadFinancialGoals();
        showFinancialGoalMessage(
            isEditing ? "Meta atualizada com sucesso." : "Meta criada com sucesso.",
            "success",
        );
    } catch (error) {
        console.error("Erro ao salvar meta financeira:", error);
        showFinancialGoalMessage(
            error.message || "Não foi possível salvar a meta.",
            "error",
        );
    } finally {
        saveFinancialGoalButton.disabled = false;
    }
}

async function submitFinancialContribution(event) {
    event.preventDefault();

    const goalId = contributionGoalSelect.value;
    if (!goalId) {
        showContributionMessage("Selecione uma meta válida.", "error");
        return;
    }

    const isEditing = editingContributionId !== null;
    const payload = {
        amount: contributionAmountInput.value,
        contribution_date: contributionDateInput.value,
        notes: contributionNotesInput.value.trim() || null,
    };

    saveContributionButton.disabled = true;
    showContributionMessage(
        isEditing ? "Salvando correções do aporte..." : "Registrando aporte...",
    );

    try {
        const url = isEditing
            ? `/financial-goals/contributions/${encodeURIComponent(editingContributionId)}`
            : `/financial-goals/${encodeURIComponent(goalId)}/contributions`;

        const response = await fetch(url, {
            method: isEditing ? "PUT" : "POST",
            headers: {
                "Content-Type": "application/json",
                Accept: "application/json",
            },
            body: JSON.stringify(payload),
        });

        if (!response.ok) {
            throw new Error(
                await readErrorMessage(
                    response,
                    "Não foi possível salvar o aporte.",
                ),
            );
        }

        cancelContributionEditing();

        const [contributionYear, contributionMonth] =
            payload.contribution_date.split("-").map(Number);

        yearInput.value = String(contributionYear);
        monthInput.value = String(contributionMonth);

        await Promise.all([
            loadFinancialGoals(),
            loadDashboard(),
        ]);

        showContributionMessage(
            isEditing
                ? "Aporte corrigido; progresso recalculado."
                : "Aporte registrado com sucesso.",
            "success",
        );
    } catch (error) {
        console.error("Erro ao salvar aporte:", error);
        showContributionMessage(
            error.message || "Não foi possível salvar o aporte.",
            "error",
        );
    } finally {
        saveContributionButton.disabled = contributionGoalSelect.disabled;
    }
}

async function deleteFinancialGoal(goalId, goalName) {
    if (!await requestConfirmation(
        `Excluir a meta "${goalName}" e seu histórico de aportes?`,
    )) {
        return;
    }

    try {
        const response = await fetch(
            `/financial-goals/${encodeURIComponent(goalId)}`,
            { method: "DELETE" },
        );

        if (!response.ok) {
            throw new Error(
                await readErrorMessage(
                    response,
                    "Não foi possível excluir a meta.",
                ),
            );
        }

        if (editingGoalId === goalId) {
            cancelGoalEditing();
        }

        showFinancialGoalMessage("Meta excluída.", "success");
        await loadFinancialGoals();
    } catch (error) {
        console.error("Erro ao excluir meta:", error);
        showFinancialGoalMessage(
            error.message || "Não foi possível excluir a meta.",
            "error",
        );
    }
}

async function loadDashboard() {
    const month = Number(monthInput.value);
    const year = Number(yearInput.value);

    if (
        !Number.isInteger(month)
        || month < 1
        || month > 12
        || !Number.isInteger(year)
        || year < 2000
        || year > 2100
    ) {
        showMessage("Informe um mês e um ano válidos.", "error");
        return;
    }

    setLoading(true);
    showMessage("Carregando os dados financeiros...");

    const params = new URLSearchParams({
        year: String(year),
        month: String(month),
    });

    try {
        const response = await fetch(
            `/dashboard/monthly?${params.toString()}`,
            {
                headers: {
                    Accept: "application/json",
                },
            },
        );

        if (!response.ok) {
            throw new Error(
                `A API respondeu com o status ${response.status}.`,
            );
        }

        const data = await response.json();

        renderDashboard(data);

        const selectedMonthName =
            monthInput.options[monthInput.selectedIndex].text;

        const hasMonthlyMovements = [
            data.total_receitas,
            data.total_despesas,
            data.total_aportes,
        ].some((value) => Number(value || 0) !== 0);

        if (hasMonthlyMovements) {
            showMessage(
                `Dados de ${selectedMonthName} de ${year} atualizados.`,
            );
        } else {
            showMessage(
                `Nenhuma movimentação registrada em ${selectedMonthName} `
                + `de ${year}. Os indicadores mensais estão zerados para `
                + `este período; as metas e os valores acumulados continuam disponíveis.`,
            );
        }

        await Promise.all([
            loadTransactions(year, month),
            loadMonthlyHistory(year, month),
        ]);

        await loadInvestmentRecommendation(year, month);
    } catch (error) {
        console.error("Erro ao carregar o painel financeiro:", error);

        showMessage(
            "Não foi possível carregar os dados. Verifique se a API está funcionando e tente novamente.",
            "error",
        );
    } finally {
        setLoading(false);
    }
}

async function submitTransaction(event) {
    event.preventDefault();

    if (!transactionForm.reportValidity()) {
        return;
    }

    const formData = new FormData(transactionForm);

    const transaction = {
        type: formData.get("type"),
        description: formData.get("description").trim(),
        amount: formData.get("amount"),
        category: formData.get("category").trim(),
        transaction_date: formData.get("transaction_date"),
    };

    if (
        !transaction.description
        || !transaction.category
        || !transaction.transaction_date
        || !Number.isFinite(Number(transaction.amount))
        || Number(transaction.amount) <= 0
    ) {
        showTransactionMessage(
            "Preencha todos os campos com valores válidos.",
            "error",
        );
        return;
    }

    saveTransactionButton.disabled = true;
    saveTransactionButton.textContent = "Salvando...";
    showTransactionMessage("Enviando movimentação...");

    try {
        const response = await fetch("/transactions/", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                Accept: "application/json",
            },
            body: JSON.stringify(transaction),
        });

        if (!response.ok) {
            throw new Error(
                await readErrorMessage(
                    response,
                    "Não foi possível salvar a movimentação.",
                ),
            );
        }

        showTransactionMessage(
            "Movimentação salva com sucesso!",
            "success",
        );

        transactionForm.reset();
        transactionDateInput.value = getLocalDateString();

        const [year, month] = transaction.transaction_date
            .split("-")
            .map(Number);

        yearInput.value = String(year);
        monthInput.value = String(month);

        await loadDashboard();
    } catch (error) {
        console.error("Erro ao salvar a movimentação:", error);

        showTransactionMessage(
            error.message || "Erro ao salvar a movimentação.",
            "error",
        );
    } finally {
        saveTransactionButton.disabled = false;
        saveTransactionButton.textContent = "Salvar movimentação";
    }
}

function editTransaction(transaction) {
    transactionEditForm.hidden = false;
    transactionEditIdInput.value = String(transaction.id);
    transactionEditTypeInput.value = transaction.type;
    transactionEditDescriptionInput.value = transaction.description ?? "";
    transactionEditAmountInput.value = String(transaction.amount ?? "");
    transactionEditCategoryInput.value = transaction.category ?? "";
    transactionEditDateInput.value =
        String(transaction.transaction_date ?? "").slice(0, 10);

    transactionEditFormMessage.textContent = "";
    transactionEditFormMessage.classList.remove("error", "success");
    saveTransactionEditButton.disabled = false;
    saveTransactionEditButton.textContent = "Salvar alterações";

    transactionEditForm.scrollIntoView({
        behavior: "smooth",
        block: "nearest",
    });
    transactionEditDescriptionInput.focus();
}

function cancelTransactionEditing() {
    transactionEditForm.reset();
    transactionEditForm.hidden = true;
    transactionEditFormMessage.textContent = "";
    transactionEditFormMessage.classList.remove("error", "success");
}

async function submitTransactionEdit(event) {
    event.preventDefault();

    if (!transactionEditForm.reportValidity()) {
        return;
    }

    const transactionId = transactionEditIdInput.value;
    const type = transactionEditTypeInput.value;
    const description = transactionEditDescriptionInput.value.trim();
    const amount = Number(transactionEditAmountInput.value);
    const category = transactionEditCategoryInput.value.trim();
    const transactionDate = transactionEditDateInput.value;

    if (
        !transactionId
        || !["receita", "despesa"].includes(type)
        || !description
        || !category
        || !transactionDate
        || !Number.isFinite(amount)
        || amount <= 0
    ) {
        transactionEditFormMessage.textContent =
            "Confira os campos e informe um valor maior que zero.";
        transactionEditFormMessage.classList.remove("success");
        transactionEditFormMessage.classList.add("error");
        return;
    }

    saveTransactionEditButton.disabled = true;
    saveTransactionEditButton.textContent = "Salvando...";
    transactionEditFormMessage.textContent = "Salvando alterações...";
    transactionEditFormMessage.classList.remove("error", "success");

    try {
        const response = await fetch(
            `/transactions/${encodeURIComponent(transactionId)}`,
            {
                method: "PATCH",
                headers: {
                    "Content-Type": "application/json",
                    Accept: "application/json",
                },
                body: JSON.stringify({
                    type,
                    description,
                    amount: amount.toFixed(2),
                    category,
                    transaction_date: transactionDate,
                }),
            },
        );

        if (!response.ok) {
            throw new Error(
                await readErrorMessage(
                    response,
                    "Não foi possível atualizar a movimentação.",
                ),
            );
        }

        cancelTransactionEditing();
        await loadDashboard();
        transactionsMessage.textContent =
            "Movimentação atualizada com sucesso.";
    } catch (error) {
        console.error("Erro ao editar movimentação:", error);

        transactionEditFormMessage.textContent =
            error.message || "Erro ao atualizar a movimentação.";
        transactionEditFormMessage.classList.remove("success");
        transactionEditFormMessage.classList.add("error");
    } finally {
        saveTransactionEditButton.disabled = false;
        saveTransactionEditButton.textContent = "Salvar alterações";
    }
}

async function deleteTransaction(transaction) {
    const confirmed = await requestConfirmation(
        `Deseja realmente excluir "${transaction.description}"? Esta ação não pode ser desfeita.`,
    );

    if (!confirmed) {
        return;
    }

    try {
        const response = await fetch(
            `/transactions/${encodeURIComponent(transaction.id)}`,
            {
                method: "DELETE",
            },
        );

        if (!response.ok) {
            throw new Error(
                await readErrorMessage(
                    response,
                    "Não foi possível excluir a movimentação.",
                ),
            );
        }

        transactionsMessage.textContent =
            "Movimentação excluída com sucesso.";

        await loadDashboard();
    } catch (error) {
        console.error("Erro ao excluir movimentação:", error);

        transactionsMessage.textContent =
            error.message || "Erro ao excluir a movimentação.";
    }
}

async function submitBudget(event) {
    event.preventDefault();

    if (!budgetForm.reportValidity()) {
        return;
    }

    const category = budgetCategoryInput.value.trim();
    const monthlyLimit = Number(budgetLimitInput.value);
    const year = Number(yearInput.value);
    const month = Number(monthInput.value);

    if (
        !category
        || category.length > 50
        || !Number.isFinite(monthlyLimit)
        || monthlyLimit <= 0
        || !Number.isInteger(year)
        || year < 2000
        || year > 2100
        || !Number.isInteger(month)
        || month < 1
        || month > 12
    ) {
        showBudgetMessage(
            "Confira a categoria, o limite e o período selecionado.",
            "error",
        );
        return;
    }

    saveBudgetButton.disabled = true;
    saveBudgetButton.textContent = "Salvando...";
    showBudgetMessage("Cadastrando orçamento...");

    try {
        const response = await fetch("/budgets/", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                Accept: "application/json",
            },
            body: JSON.stringify({
                category,
                year,
                month,
                monthly_limit: monthlyLimit.toFixed(2),
            }),
        });

        if (!response.ok) {
            throw new Error(
                await readErrorMessage(
                    response,
                    "Não foi possível cadastrar o orçamento.",
                ),
            );
        }

        budgetForm.reset();
        showBudgetMessage(
            "Orçamento cadastrado com sucesso!",
            "success",
        );

        await loadDashboard();
    } catch (error) {
        console.error("Erro ao cadastrar orçamento:", error);

        showBudgetMessage(
            error.message || "Erro ao cadastrar o orçamento.",
            "error",
        );
    } finally {
        saveBudgetButton.disabled = false;
        saveBudgetButton.textContent = "Salvar orçamento";
    }
}

async function deleteBudget(budget) {
    const confirmed = await requestConfirmation(
        `Deseja realmente excluir o orçamento de "${budget.category}" ` +
        `referente a ${String(budget.month).padStart(2, "0")}/${budget.year}? ` +
        "Essa ação não pode ser desfeita.",
    );

    if (!confirmed) {
        return;
    }

    try {
        const response = await fetch(
            `/budgets/${encodeURIComponent(budget.id)}`,
            {
                method: "DELETE",
                headers: {
                    Accept: "application/json",
                },
            },
        );

        if (!response.ok) {
            throw new Error(
                await readErrorMessage(
                    response,
                    "Não foi possível excluir o orçamento.",
                ),
            );
        }

        showBudgetMessage(
            "Orçamento excluído com sucesso.",
            "success",
        );

        await loadDashboard();
    } catch (error) {
        console.error("Erro ao excluir orçamento:", error);

        showBudgetMessage(
            error.message || "Erro ao excluir o orçamento.",
            "error",
        );
    }
}

function updateBudgetLimit(budget) {
    budgetEditForm.hidden = false;
    budgetEditIdInput.value = String(budget.id);
    budgetEditCategoryName.textContent = budget.category;
    budgetEditLimitInput.value = String(budget.monthly_limit ?? "");

    budgetEditFormMessage.textContent = "";
    budgetEditFormMessage.className = "form-feedback";
    saveBudgetEditButton.disabled = false;
    saveBudgetEditButton.textContent = "Salvar alterações";

    budgetEditForm.scrollIntoView({
        behavior: "smooth",
        block: "nearest",
    });
    budgetEditLimitInput.focus();
}

function cancelBudgetEditing() {
    budgetEditForm.reset();
    budgetEditForm.hidden = true;
    budgetEditFormMessage.textContent = "";
    budgetEditFormMessage.className = "form-feedback";
}

async function submitBudgetEdit(event) {
    event.preventDefault();

    if (!budgetEditForm.reportValidity()) {
        return;
    }

    const budgetId = budgetEditIdInput.value;
    const monthlyLimit = Number(budgetEditLimitInput.value);

    if (!budgetId || !Number.isFinite(monthlyLimit) || monthlyLimit <= 0) {
        budgetEditFormMessage.textContent =
            "Informe um limite mensal maior que zero.";
        budgetEditFormMessage.className = "form-feedback error";
        return;
    }

    saveBudgetEditButton.disabled = true;
    saveBudgetEditButton.textContent = "Salvando...";
    budgetEditFormMessage.textContent = "Salvando alterações...";
    budgetEditFormMessage.className = "form-feedback";

    try {
        const response = await fetch(
            `/budgets/${encodeURIComponent(budgetId)}`,
            {
                method: "PATCH",
                headers: {
                    "Content-Type": "application/json",
                    Accept: "application/json",
                },
                body: JSON.stringify({
                    monthly_limit: monthlyLimit.toFixed(2),
                }),
            },
        );

        if (!response.ok) {
            throw new Error(
                await readErrorMessage(
                    response,
                    "Não foi possível atualizar o limite.",
                ),
            );
        }

        cancelBudgetEditing();
        showBudgetMessage("Limite atualizado com sucesso!", "success");
        await loadDashboard();
    } catch (error) {
        console.error("Erro ao atualizar orçamento:", error);

        budgetEditFormMessage.textContent =
            error.message || "Erro ao atualizar o limite.";
        budgetEditFormMessage.className = "form-feedback error";
    } finally {
        saveBudgetEditButton.disabled = false;
        saveBudgetEditButton.textContent = "Salvar alterações";
    }
}

async function deleteFinancialContribution(contributionId, amount) {
    if (!await requestConfirmation(
        `Excluir o aporte de ${formatCurrency(amount)}? O progresso da meta será recalculado.`,
    )) {
        return;
    }

    try {
        const response = await fetch(
            `/financial-goals/contributions/${encodeURIComponent(contributionId)}`,
            { method: "DELETE" },
        );

        if (!response.ok) {
            throw new Error(
                await readErrorMessage(
                    response,
                    "Não foi possível excluir o aporte.",
                ),
            );
        }

        if (editingContributionId === contributionId) {
            cancelContributionEditing();
        }

        await loadFinancialGoals();
        showContributionMessage(
            "Aporte excluído; progresso recalculado.",
            "success",
        );
    } catch (error) {
        console.error("Erro ao excluir aporte:", error);
        showContributionMessage(
            error.message || "Não foi possível excluir o aporte.",
            "error",
        );
    }
}

function initializeSectionNavigation() {
    const links = Array.from(
        document.querySelectorAll(".navigation .nav-item[href^='#']"),
    );

    const sectionLinks = links
        .map((link) => ({
            link,
            target: document.querySelector(link.getAttribute("href")),
        }))
        .filter(({ link, target }) => (
            target && link.getAttribute("href") !== "#overview"
        ));

    function activateLink(activeLink) {
        links.forEach((link) => {
            const isActive = link === activeLink;
            link.classList.toggle("active", isActive);

            if (isActive) {
                link.setAttribute("aria-current", "location");
            } else {
                link.removeAttribute("aria-current");
            }
        });
    }

    function updateActiveLink() {
        const threshold = 160;
        let current = null;

        for (const item of sectionLinks) {
            if (item.target.getBoundingClientRect().top <= threshold) {
                current = item.link;
            }
        }

        activateLink(current || links.find(
            (link) => link.getAttribute("href") === "#overview",
        ));
    }

    links.forEach((link) => {
        if (link.getAttribute("href").startsWith("#")) {
            link.addEventListener("click", () => activateLink(link));
        }
    });

    window.addEventListener("scroll", updateActiveLink, { passive: true });
    window.addEventListener("resize", updateActiveLink);

    updateActiveLink();
}


const RECURRING_FREQUENCY_LABELS = {
    diaria: "Diária",
    semanal: "Semanal",
    mensal: "Mensal",
    anual: "Anual",
};

function showRecurringFormMessage(text, type = "") {
    recurringTransactionFormMessage.textContent = text;
    recurringTransactionFormMessage.className = "form-feedback";

    if (type) {
        recurringTransactionFormMessage.classList.add(type);
    }
}

function showRecurringTransactionsMessage(text, type = "") {
    recurringTransactionsMessage.textContent = text;
    recurringTransactionsMessage.className = "message visible";

    if (type) {
        recurringTransactionsMessage.classList.add(type);
    }
}

function renderRecurringTransactions(recurrences) {
    recurringTransactionsList.replaceChildren();

    if (!recurrences.length) {
        recurringTransactionsList.append(
            createElement(
                "p",
                "empty-state",
                "Nenhuma movimentação recorrente cadastrada.",
            ),
        );
        return;
    }

    for (const recurrence of recurrences) {
        const row = createElement("article", "budget-row");
        const heading = createElement("div", "budget-heading");
        const details = createElement("div", "");
        const statusClass = recurrence.active ? "normal" : "alerta";

        details.append(
            createElement("div", "budget-name", recurrence.description),
            createElement(
                "span",
                `budget-status ${statusClass}`,
                recurrence.active ? "Ativa" : "Inativa",
            ),
        );

        heading.append(
            details,
            createElement("div", "budget-total", formatCurrency(recurrence.amount)),
        );

        const meta = createElement("div", "budget-meta");
        const typeLabel = recurrence.type === "receita" ? "Receita" : "Despesa";
        const frequencyLabel =
            RECURRING_FREQUENCY_LABELS[recurrence.frequency]
            || recurrence.frequency;

        meta.append(
            createElement(
                "span",
                "",
                `${typeLabel} · ${recurrence.category} · ${frequencyLabel}`,
            ),
            createElement(
                "span",
                "",
                `Próxima execução: ${formatTransactionDate(recurrence.next_run_date)}`,
            ),
            createElement(
                "span",
                "",
                recurrence.end_date
                    ? `Data final: ${formatTransactionDate(recurrence.end_date)}`
                    : "Sem data final definida",
            ),
        );

        const actions = createElement("div", "form-actions");

        const editButton = createElement(
            "button",
            "button-secondary",
            "Editar",
        );
        editButton.type = "button";
        editButton.dataset.recurringAction = "edit";
        editButton.dataset.recurringId = recurrence.id;

        const toggleButton = createElement(
            "button",
            "button-secondary",
            recurrence.active ? "Desativar" : "Reativar",
        );
        toggleButton.type = "button";
        toggleButton.dataset.recurringAction = "toggle";
        toggleButton.dataset.recurringId = recurrence.id;

        const deleteButton = createElement(
            "button",
            "button-secondary recurring-delete-button",
            "Excluir",
        );
        deleteButton.type = "button";
        deleteButton.dataset.recurringAction = "delete";
        deleteButton.dataset.recurringId = recurrence.id;

        actions.append(editButton, toggleButton, deleteButton);
        row.append(heading, meta, actions);
        recurringTransactionsList.append(row);
    }
}

async function loadRecurringTransactions() {
    recurringTransactionsList.replaceChildren(
        createElement("p", "empty-state", "Carregando recorrências..."),
    );

    let processingError = null;
    let transactionsCreated = 0;

    // Processa apenas ocorrências vencidas; o backend evita duplicações.
    try {
        const processResponse = await fetch(
            "/recurring-transactions/process-due",
            {
                method: "POST",
                headers: {
                    Accept: "application/json",
                },
            },
        );

        if (!processResponse.ok) {
            throw new Error(
                await readErrorMessage(
                    processResponse,
                    "Não foi possível processar as recorrências vencidas.",
                ),
            );
        }

        const processingData = await processResponse.json();
        transactionsCreated = Number(
            processingData.transactions_created || 0,
        );
    } catch (error) {
        processingError = error;
        console.error("Erro ao processar recorrências vencidas:", error);
    }

    // Mesmo se o processamento falhar, tenta exibir a lista cadastrada.
    try {
        const response = await fetch("/recurring-transactions/", {
            headers: {
                Accept: "application/json",
            },
        });

        if (!response.ok) {
            throw new Error(
                await readErrorMessage(
                    response,
                    "Não foi possível carregar as recorrências.",
                ),
            );
        }

        const data = await response.json();
        currentRecurringTransactions = Array.isArray(data) ? data : [];

        renderRecurringTransactions(currentRecurringTransactions);

        if (processingError) {
            showRecurringTransactionsMessage(
                "Lista carregada, mas não foi possível processar "
                    + "as recorrências vencidas: "
                    + processingError.message,
                "error",
            );
            return;
        }

        if (transactionsCreated > 0) {
            // Atualiza o resumo financeiro e o histórico mensal.
            await loadDashboard();

            showRecurringTransactionsMessage(
                `${transactionsCreated} movimentação(ões) gerada(s) `
                    + "por recorrências vencidas. "
                    + `${currentRecurringTransactions.length} recorrência(s) cadastrada(s).`,
                "success",
            );
            return;
        }

        showRecurringTransactionsMessage(
            `${currentRecurringTransactions.length} recorrência(s) encontrada(s).`,
        );
    } catch (error) {
        console.error("Erro ao carregar recorrências:", error);

        recurringTransactionsList.replaceChildren(
            createElement(
                "p",
                "empty-state",
                "Não foi possível carregar a lista.",
            ),
        );

        showRecurringTransactionsMessage(
            error.message || "Não foi possível carregar as recorrências.",
            "error",
        );
    }
}

function startRecurringEditing(recurrence) {
    editingRecurringTransactionId = recurrence.id;

    recurringTypeInput.value = recurrence.type;
    recurringAmountInput.value = recurrence.amount;
    recurringDescriptionInput.value = recurrence.description;
    recurringCategoryInput.value = recurrence.category;
    recurringFrequencyInput.value = recurrence.frequency;
    recurringStartDateInput.value = recurrence.start_date;
    recurringStartDateInput.disabled = true;
    recurringEndDateInput.value = recurrence.end_date || "";
    recurringEndDateInput.min = recurrence.start_date;

    saveRecurringTransactionButton.textContent = "Salvar alterações";
    cancelRecurringEditingButton.style.display = "inline-flex";

    showRecurringFormMessage(
        "Modo de edição: a data inicial não pode ser alterada.",
    );

    recurringTransactionForm.scrollIntoView({
        behavior: "smooth",
        block: "center",
    });
}

function cancelRecurringEditing() {
    editingRecurringTransactionId = null;
    recurringTransactionForm.reset();

    recurringStartDateInput.disabled = false;
    recurringStartDateInput.value = getLocalDateString();
    recurringEndDateInput.min = recurringStartDateInput.value;

    saveRecurringTransactionButton.textContent = "Cadastrar recorrência";
    cancelRecurringEditingButton.style.display = "none";

    showRecurringFormMessage("");
}

async function submitRecurringTransaction(event) {
    event.preventDefault();

    if (!recurringTransactionForm.reportValidity()) {
        return;
    }

    const formData = new FormData(recurringTransactionForm);
    const wasEditing = editingRecurringTransactionId !== null;

    const payload = {
        type: formData.get("type"),
        description: String(formData.get("description") || "").trim(),
        amount: formData.get("amount"),
        category: String(formData.get("category") || "").trim(),
        frequency: formData.get("frequency"),
        end_date: formData.get("end_date") || null,
    };

    if (!wasEditing) {
        payload.start_date = formData.get("start_date");
    }

    if (
        !payload.description
        || !payload.category
        || !Number.isFinite(Number(payload.amount))
        || Number(payload.amount) <= 0
    ) {
        showRecurringFormMessage(
            "Preencha todos os campos com valores válidos.",
            "error",
        );
        return;
    }

    if (
        payload.end_date
        && payload.end_date < (payload.start_date || recurringStartDateInput.value)
    ) {
        showRecurringFormMessage(
            "A data final não pode ser anterior à data inicial.",
            "error",
        );
        return;
    }

    const url = wasEditing
        ? `/recurring-transactions/${encodeURIComponent(editingRecurringTransactionId)}`
        : "/recurring-transactions/";

    saveRecurringTransactionButton.disabled = true;
    cancelRecurringEditingButton.disabled = true;
    saveRecurringTransactionButton.textContent = "Salvando...";

    try {
        const response = await fetch(url, {
            method: wasEditing ? "PATCH" : "POST",
            headers: {
                "Content-Type": "application/json",
                Accept: "application/json",
            },
            body: JSON.stringify(payload),
        });

        if (!response.ok) {
            throw new Error(
                await readErrorMessage(
                    response,
                    "Não foi possível salvar a recorrência.",
                ),
            );
        }

        if (wasEditing) {
            cancelRecurringEditing();
        } else {
            recurringTransactionForm.reset();
            recurringStartDateInput.value = getLocalDateString();
            recurringEndDateInput.min = recurringStartDateInput.value;
        }

        showRecurringFormMessage(
            wasEditing
                ? "Recorrência atualizada com sucesso!"
                : "Recorrência cadastrada com sucesso!",
            "success",
        );

        await loadRecurringTransactions();
    } catch (error) {
        console.error("Erro ao salvar recorrência:", error);

        showRecurringFormMessage(
            error.message || "Não foi possível salvar a recorrência.",
            "error",
        );
    } finally {
        saveRecurringTransactionButton.disabled = false;
        cancelRecurringEditingButton.disabled = false;
        saveRecurringTransactionButton.textContent =
            editingRecurringTransactionId !== null
                ? "Salvar alterações"
                : "Cadastrar recorrência";
    }
}

async function handleRecurringTransactionsListClick(event) {
    if (!(event.target instanceof Element)) {
        return;
    }

    const button = event.target.closest("button[data-recurring-action]");

    if (!button) {
        return;
    }

    const recurrence = currentRecurringTransactions.find(
        (item) => item.id === button.dataset.recurringId,
    );

    if (!recurrence) {
        showRecurringTransactionsMessage(
            "Não foi possível localizar essa recorrência. Atualize a lista.",
            "error",
        );
        return;
    }

    if (button.dataset.recurringAction === "edit") {
        startRecurringEditing(recurrence);
        return;
    }

    if (button.dataset.recurringAction === "delete") {
        const confirmed = await requestConfirmation(
            `Excluir a recorrência "${recurrence.description}"? `
            + "As movimentações já registradas serão mantidas no histórico.",
        );

        if (!confirmed) {
            return;
        }

        button.disabled = true;

        try {
            const response = await fetch(
                `/recurring-transactions/${encodeURIComponent(recurrence.id)}`,
                {
                    method: "DELETE",
                    headers: {
                        Accept: "application/json",
                    },
                },
            );

            if (!response.ok) {
                throw new Error(
                    await readErrorMessage(
                        response,
                        "Não foi possível excluir a recorrência.",
                    ),
                );
            }

            await loadRecurringTransactions();

            showRecurringTransactionsMessage(
                "Recorrência excluída. As movimentações anteriores "
                    + "foram preservadas no histórico.",
                "success",
            );
        } catch (error) {
            console.error("Erro ao excluir recorrência:", error);

            showRecurringTransactionsMessage(
                error.message || "Não foi possível excluir a recorrência.",
                "error",
            );
        }

        return;
    }

    if (button.dataset.recurringAction !== "toggle") {
        return;
    }

    const newActiveState = !recurrence.active;
    const actionLabel = newActiveState ? "reativar" : "desativar";

    if (
        !await requestConfirmation(
            `Deseja ${actionLabel} a recorrência "${recurrence.description}"?`,
        )
    ) {
        return;
    }

    button.disabled = true;

    try {
        const response = await fetch(
            `/recurring-transactions/${encodeURIComponent(recurrence.id)}`,
            {
                method: "PATCH",
                headers: {
                    "Content-Type": "application/json",
                    Accept: "application/json",
                },
                body: JSON.stringify({ active: newActiveState }),
            },
        );

        if (!response.ok) {
            throw new Error(
                await readErrorMessage(
                    response,
                    `Não foi possível ${actionLabel} a recorrência.`,
                ),
            );
        }

        await loadRecurringTransactions();

        showRecurringTransactionsMessage(
            newActiveState
                ? "Recorrência reativada com sucesso."
                : "Recorrência desativada com sucesso.",
            "success",
        );
    } catch (error) {
        console.error("Erro ao alterar recorrência:", error);

        showRecurringTransactionsMessage(
            error.message || `Não foi possível ${actionLabel} a recorrência.`,
            "error",
        );
    }
}

function initializeDashboard() {
    initializeSectionNavigation();

    const now = new Date();

    monthInput.value = String(now.getMonth() + 1);
    yearInput.value = String(now.getFullYear());
    transactionDateInput.value = getLocalDateString();
    recurringStartDateInput.value = getLocalDateString();
    recurringEndDateInput.min = recurringStartDateInput.value;
    cancelRecurringEditingButton.style.display = "none";

    recurringStartDateInput.addEventListener("change", () => {
        recurringEndDateInput.min = recurringStartDateInput.value;

        if (
            recurringEndDateInput.value
            && recurringEndDateInput.value < recurringStartDateInput.value
        ) {
            recurringEndDateInput.value = "";
        }
    });

    setTransactionDateRangeToMonth(
        Number(yearInput.value),
        Number(monthInput.value),
    );

    refreshButton.addEventListener("click", loadDashboard);
    monthInput.addEventListener("change", handleDashboardPeriodChange);

    trendPeriodSelect.addEventListener("change", () => {
        loadMonthlyHistory(
            Number(yearInput.value),
            Number(monthInput.value),
        );
    });

    yearInput.addEventListener("keydown", (event) => {
        if (event.key === "Enter") {
            handleDashboardPeriodChange();
        }
    });

    transactionForm.addEventListener("submit", submitTransaction);

    transactionEditForm.addEventListener("submit", submitTransactionEdit);
    cancelTransactionEditButton.addEventListener(
        "click",
        cancelTransactionEditing,
    );
    recurringTransactionForm.addEventListener(
        "submit",
        submitRecurringTransaction,
    );
    cancelRecurringEditingButton.addEventListener(
        "click",
        cancelRecurringEditing,
    );
    refreshRecurringTransactionsButton.addEventListener(
        "click",
        loadRecurringTransactions,
    );
    recurringTransactionsList.addEventListener(
        "click",
        handleRecurringTransactionsListClick,
    );

    budgetForm.addEventListener("submit", submitBudget);

    budgetEditForm.addEventListener("submit", submitBudgetEdit);
    cancelBudgetEditButton.addEventListener("click", cancelBudgetEditing);
    financialProfileForm.addEventListener(
        "submit",
        submitFinancialProfile,
    );
    financialGoalForm.addEventListener("submit", submitFinancialGoal);
    contributionForm.addEventListener(
        "submit",
        submitFinancialContribution,
    );
    contributionGoalSelect.addEventListener("change", () => {
        loadGoalContributions(contributionGoalSelect.value);
    });
    refreshFinancialGoalsButton.addEventListener(
        "click",
        loadFinancialGoals,
    );
    cancelGoalEditButton.addEventListener("click", cancelGoalEditing);
    cancelContributionEditButton.addEventListener(
        "click",
        cancelContributionEditing,
    );

    contributionDateInput.value = getLocalDateString();
    loadFinancialProfile();
    loadFinancialGoals();

    if (!document.body.classList.contains("demo-mode")) {
        loadRecurringTransactions();
    }

    transactionTypeFilter.addEventListener("change", applyTransactionFilters);
    transactionCategoryFilter.addEventListener("change", applyTransactionFilters);
    transactionStartDateFilter.addEventListener("change", applyTransactionFilters);
    transactionEndDateFilter.addEventListener("change", applyTransactionFilters);

    transactionPageSizeSelect.addEventListener("change", () => {
        currentPage = 1;
        loadTransactions(Number(yearInput.value), Number(monthInput.value));
    });

    transactionsPreviousButton.addEventListener("click", () => {
        if (currentPage > 1) {
            currentPage -= 1;
            loadTransactions(Number(yearInput.value), Number(monthInput.value));
        }
    });

    transactionsNextButton.addEventListener("click", () => {
        if (currentPage < currentTotalPages) {
            currentPage += 1;
            loadTransactions(Number(yearInput.value), Number(monthInput.value));
        }
    });

    exportTransactionsButton.addEventListener(
        "click",
        exportTransactionsCsv,
    );

    importTransactionsButton.addEventListener("click", () => {
        importTransactionsFile.click();
    });

    importTransactionsFile.addEventListener("change", () => {
        const file = importTransactionsFile.files[0];

        if (file) {
            if (!file.name.toLowerCase().endsWith(".csv")) {
                transactionsMessage.textContent =
                    "Selecione um arquivo com extensão .csv.";
                importTransactionsFile.value = "";
                return;
            }

            importTransactionsCsv(file);
        }
    });

    loadDashboard();
}


function initializeDashboardMode() {
    const button = document.getElementById("dashboard-edit-toggle");

    if (!button) {
        return;
    }

    const pageTitle = document.querySelector(".page-header h1");
    const pageSubtitle = document.querySelector(".page-header .subtitle");
    const defaultPageTitle = pageTitle ? pageTitle.textContent.trim() : "";
    const defaultPageSubtitle = pageSubtitle
        ? pageSubtitle.textContent.trim()
        : "";

    const links = Array.from(
        document.querySelectorAll(".navigation .nav-item[href^='#']")
    );

    const managementAreaIds = new Set([
        "financial-profile-panel",
        "financial-goals-panel",
        "budgets",
        "new-transaction",
        "recurring-transactions-panel",
        "transactions",
        "categories",
    ]);

    function activateManagementArea(id, shouldScroll = false) {
        const target = document.getElementById(id);

        if (!target || !managementAreaIds.has(id)) {
            return;
        }

        document.querySelectorAll(".manage-area").forEach((section) => {
            section.classList.toggle(
                "active-edit-area",
                section.id === id,
            );
        });

        if (shouldScroll) {
            target.scrollIntoView({
                behavior: "smooth",
                block: "start",
            });
        }

        syncNavigation();
    }


    function syncNavigation() {
        const candidates = links.map((link) => {
            const target = document.querySelector(link.getAttribute("href"));

            if (
                link.offsetParent === null
                || !target
                || target.offsetParent === null
            ) {
                return null;
            }

            return {
                link,
                top: target.getBoundingClientRect().top,
            };
        }).filter(Boolean);

        const passed = candidates
            .filter((item) => item.top <= 150)
            .sort((a, b) => b.top - a.top);

        const active = passed[0]
            || candidates.sort((a, b) => a.top - b.top)[0];

        links.forEach((link) => {
            link.classList.toggle(
                "active",
                Boolean(active) && link === active.link
            );
        });
    }

    function setMode(editing) {
        document.body.classList.toggle("dashboard-view-mode", !editing);
        document.body.classList.toggle("dashboard-edit-mode", editing);

        button.setAttribute("aria-pressed", String(editing));
        button.setAttribute(
            "aria-label",
            editing
                ? "Voltar à visualização financeira"
                : "Ativar modo de edição"
        );

        button.innerHTML = editing
            ? '<span aria-hidden="true">✓</span> Concluir edição'
            : '<span aria-hidden="true">✎</span> Editar painel';

        if (pageTitle) {
            pageTitle.textContent = editing
                ? "Gerenciar dados financeiros"
                : defaultPageTitle;
        }

        if (pageSubtitle) {
            pageSubtitle.textContent = editing
                ? "Adicione, edite ou remova movimentações, metas e orçamentos."
                : defaultPageSubtitle;
        }

        if (editing) {
            activateManagementArea("new-transaction", true);
        } else {
            document.querySelectorAll(".manage-area").forEach((section) => {
                section.classList.remove("active-edit-area");
            });
        }

        syncNavigation();
    }

    button.addEventListener("click", () => {
        setMode(!document.body.classList.contains("dashboard-edit-mode"));
    });

    links.forEach((link) => {
        link.addEventListener("click", (event) => {
            if (!document.body.classList.contains("dashboard-edit-mode")) {
                return;
            }

            const href = link.getAttribute("href") || "";
            const id = href.startsWith("#") ? href.slice(1) : "";

            if (!managementAreaIds.has(id)) {
                return;
            }

            event.preventDefault();
            activateManagementArea(id, true);
        });
    });

    setMode(false);

    window.addEventListener("scroll", syncNavigation, { passive: true });
    window.addEventListener("resize", syncNavigation);
}

document.addEventListener("DOMContentLoaded", initializeDashboard);
document.addEventListener("DOMContentLoaded", initializeDashboardMode);
