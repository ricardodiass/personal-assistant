"use strict";

const monthInput = document.getElementById("month");
const yearInput = document.getElementById("year");
const refreshButton = document.getElementById("refresh-button");
const messageElement = document.getElementById("dashboard-message");

const incomeElement = document.getElementById("total-income");
const expensesElement = document.getElementById("total-expenses");
const balanceElement = document.getElementById("monthly-balance");
const categoriesElement = document.getElementById("categories-list");
const budgetsElement = document.getElementById("budgets-list");

const transactionForm = document.getElementById("transaction-form");
const transactionDateInput = document.getElementById("transaction-date");
const saveTransactionButton = document.getElementById(
    "save-transaction-button",
);
const transactionFormMessage = document.getElementById(
    "transaction-form-message",
);

const currencyFormatter = new Intl.NumberFormat("pt-BR", {
    style: "currency",
    currency: "BRL",
});

const numberFormatter = new Intl.NumberFormat("pt-BR", {
    maximumFractionDigits: 2,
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

function showMessage(text, type = "") {
    messageElement.textContent = text;
    messageElement.className = "message visible";

    if (type) {
        messageElement.classList.add(type);
    }
}

function hideMessage() {
    messageElement.textContent = "";
    messageElement.className = "message";
}

function showTransactionMessage(text, type = "") {
    transactionFormMessage.textContent = text;
    transactionFormMessage.className = "form-feedback";

    if (type) {
        transactionFormMessage.classList.add(type);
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

        row.append(heading, meta, track, footer);
        budgetsElement.append(row);
    }
}

function renderDashboard(data) {
    const income = Number(data.total_receitas || 0);
    const expenses = Number(data.total_despesas || 0);
    const balance = Number(data.saldo || 0);

    incomeElement.textContent = formatCurrency(income);
    expensesElement.textContent = formatCurrency(expenses);
    balanceElement.textContent = formatCurrency(balance);

    balanceElement.style.color = balance < 0
        ? "var(--red)"
        : "var(--green)";

    renderCategories(data.gastos_por_categoria || [], expenses);
    renderBudgets(data.orcamentos || []);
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

        showMessage(
            `Dados de ${
                monthInput.options[monthInput.selectedIndex].text
            } de ${year} atualizados.`,
        );
    } catch (error) {
        console.error(
            "Erro ao carregar o painel financeiro:",
            error,
        );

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
            let errorMessage = "Não foi possível salvar a movimentação.";

            try {
                const errorData = await response.json();

                if (typeof errorData.detail === "string") {
                    errorMessage = errorData.detail;
                } else if (Array.isArray(errorData.detail)) {
                    errorMessage = errorData.detail
                        .map((item) => item.msg)
                        .join(" ");
                }
            } catch {
                // Mantém a mensagem padrão se a resposta não for JSON.
            }

            throw new Error(errorMessage);
        }

        showTransactionMessage(
            "Movimentação salva com sucesso!",
            "success",
        );

        // Limpa os campos e prepara a data para o próximo lançamento.
        transactionForm.reset();
        transactionDateInput.value = getLocalDateString();

        // Mostra automaticamente o mês da transação recém-cadastrada.
        const [year, month] = transaction.transaction_date
            .split("-")
            .map(Number);

        yearInput.value = String(year);
        monthInput.value = String(month);

        // Atualiza os totais, as categorias e os orçamentos.
        await loadDashboard();
    } catch (error) {
        console.error(
            "Erro ao salvar a movimentação:",
            error,
        );

        showTransactionMessage(
            error.message || "Erro ao salvar a movimentação.",
            "error",
        );
    } finally {
        saveTransactionButton.disabled = false;
        saveTransactionButton.textContent = "Salvar movimentação";
    }
}

function initializeDashboard() {
    const now = new Date();

    monthInput.value = String(now.getMonth() + 1);
    yearInput.value = String(now.getFullYear());
    transactionDateInput.value = getLocalDateString();

    refreshButton.addEventListener("click", loadDashboard);
    monthInput.addEventListener("change", loadDashboard);

    yearInput.addEventListener("keydown", (event) => {
        if (event.key === "Enter") {
            loadDashboard();
        }
    });

    transactionForm.addEventListener("submit", submitTransaction);

    loadDashboard();
}

document.addEventListener("DOMContentLoaded", initializeDashboard);
