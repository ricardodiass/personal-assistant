import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BROWSER = (
    shutil.which("google-chrome")
    or shutil.which("chromium")
    or shutil.which("chromium-browser")
)


@pytest.mark.skipif(
    BROWSER is None,
    reason="Google Chrome ou Chromium não está instalado.",
)
def test_confirmation_dialog_browser_interactions():
    javascript_path = PROJECT_ROOT / "app/static/js/dashboard.js"
    javascript = javascript_path.read_text(encoding="utf-8")

    start_marker = "function requestConfirmation("
    end_marker = "\n\nconst monthInput"

    start = javascript.find(start_marker)
    if start == -1:
        pytest.fail("Função requestConfirmation não encontrada.")

    end = javascript.find(end_marker, start)
    if end == -1:
        pytest.fail("Não foi possível localizar o final da função.")

    confirmation_function = javascript[start:end]

    html = """
<!doctype html>
<html lang="pt-BR">
<head>
    <meta charset="utf-8">
    <title>Teste do diálogo de confirmação</title>
</head>
<body>
    <button id="invoker" type="button">Abrir diálogo</button>

    <div id="confirmation-dialog" hidden>
        <section
            class="confirmation-dialog"
            role="alertdialog"
            aria-modal="true"
            aria-labelledby="confirmation-dialog-title"
            aria-describedby="confirmation-dialog-message"
            tabindex="-1"
        >
            <h2 id="confirmation-dialog-title">Confirmar ação</h2>
            <p id="confirmation-dialog-message"></p>
            <button id="cancel-confirmation-button" type="button">
                Cancelar
            </button>
            <button id="accept-confirmation-button" type="button">
                Confirmar
            </button>
        </section>
    </div>

    <pre id="test-result" data-status="running">Testando...</pre>

    <script>
    const transactionsMessage = { textContent: "" };
    let deleteFetchCalls = [];
    let deleteDashboardReloads = 0;
    let financialGoalLoads = 0;
    let recurringLoads = 0;
    let currentRecurringTransactions = [];
    let editingGoalId = null;
    let editingContributionId = null;

    function formatCurrency(amount) {
        return String(amount);
    }

    function cancelGoalEditing() {}
    function cancelContributionEditing() {}

    async function loadFinancialGoals() {
        financialGoalLoads += 1;
    }

    async function loadRecurringTransactions() {
        recurringLoads += 1;
    }

    function showFinancialGoalMessage() {}
    function showBudgetMessage() {}
    function showContributionMessage() {}
    function showRecurringTransactionsMessage() {}

    window.fetch = async function(url, options = {}) {
        deleteFetchCalls.push({ url: String(url), options });
        return { ok: true };
    };

    async function loadDashboard() {
        deleteDashboardReloads += 1;
    }

    async function readErrorMessage(_response, fallback) {
        return fallback;
    }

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
    /* DELETE_TRANSACTION_FUNCTION */
/* DELETE_FINANCIAL_GOAL_FUNCTION */
/* DELETE_BUDGET_FUNCTION */
/* DELETE_FINANCIAL_CONTRIBUTION_FUNCTION */
/* RECURRING_HANDLER_FUNCTION */
    </script>

    <script>
    (async function runTests() {
        const output = document.getElementById("test-result");
        const invoker = document.getElementById("invoker");
        const overlay = document.getElementById("confirmation-dialog");
        const title = document.getElementById("confirmation-dialog-title");
        const message = document.getElementById("confirmation-dialog-message");
        const cancelButton = document.getElementById("cancel-confirmation-button");
        const confirmButton = document.getElementById("accept-confirmation-button");
        const checks = [];

        function assert(condition, description) {
            if (!condition) {
                throw new Error(description);
            }
            checks.push(description);
        }

        try {
            invoker.focus();

            const cancellation = requestConfirmation({
                title: "Excluir movimentação",
                message: "Deseja excluir esta movimentação?",
                confirmLabel: "Excluir",
            });

            assert(!overlay.hidden, "Diálogo aberto");
            assert(title.textContent === "Excluir movimentação", "Título correto");
            assert(
                message.textContent === "Deseja excluir esta movimentação?",
                "Mensagem correta",
            );
            assert(confirmButton.textContent === "Excluir", "Rótulo correto");
            assert(
                document.activeElement === cancelButton,
                "Foco inicial no botão Cancelar",
            );

            cancelButton.click();

            assert(await cancellation === false, "Cancelar não confirma a ação");
            assert(overlay.hidden, "Diálogo fechado após cancelar");
            assert(
                document.activeElement === invoker,
                "Foco restaurado após cancelar",
            );

            const escapeCancellation = requestConfirmation({
                message: "Teste de fechamento com Escape",
            });

            document.dispatchEvent(
                new KeyboardEvent("keydown", {
                    key: "Escape",
                    bubbles: true,
                    cancelable: true,
                }),
            );

            assert(
                await escapeCancellation === false,
                "Escape cancela a ação",
            );
            assert(overlay.hidden, "Escape fecha o diálogo");

            const confirmation = requestConfirmation({
                title: "Confirmar exclusão",
                message: "Confirmar a ação de teste?",
                confirmLabel: "Confirmar",
            });

            confirmButton.click();

            assert(
                await confirmation === true,
                "Confirmar autoriza a ação",
            );
            assert(overlay.hidden, "Diálogo fechado após confirmar");

            // Cenário 1: cancelar a exclusão não pode chamar a API.
            deleteFetchCalls = [];
            deleteDashboardReloads = 0;
            transactionsMessage.textContent = "Estado inicial";

            const cancelDelete = deleteTransaction({
                id: 52001,
                description: "Movimentação fictícia",
            });

            assert(!overlay.hidden, "Exclusão solicita confirmação");

            cancelButton.click();
            await cancelDelete;

            assert(
                deleteFetchCalls.length === 0,
                "Cancelar exclusão não envia requisição",
            );
            assert(
                deleteDashboardReloads === 0,
                "Cancelar exclusão não recarrega o dashboard",
            );
            assert(
                transactionsMessage.textContent === "Estado inicial",
                "Cancelar exclusão preserva a mensagem",
            );

            // Cenário 2: confirmar envia DELETE somente para o ID fictício.
            const confirmDelete = deleteTransaction({
                id: 52002,
                description: "Outra movimentação fictícia",
            });

            confirmButton.click();
            await confirmDelete;

            assert(
                deleteFetchCalls.length === 1,
                "Confirmar exclusão envia uma única requisição",
            );
            assert(
                deleteFetchCalls[0].url === "/transactions/52002",
                "DELETE usa o ID fictício esperado",
            );
            assert(
                deleteFetchCalls[0].options.method === "DELETE",
                "Confirmar exclusão usa o método DELETE",
            );
            assert(
                deleteDashboardReloads === 1,
                "Dashboard recarrega após exclusão confirmada",
            );
            assert(
                transactionsMessage.textContent
                    === "Movimentação excluída com sucesso.",
                "Mensagem de sucesso é exibida após a exclusão",
            );

            async function verifyDeleteFlow(
                label,
                action,
                expectedUrl,
                completionCheck,
            ) {
                deleteFetchCalls = [];
                deleteDashboardReloads = 0;
                financialGoalLoads = 0;
                recurringLoads = 0;

                const cancellation = action();

                assert(
                    !overlay.hidden,
                    `${label}: diálogo aparece antes da exclusão`,
                );

                cancelButton.click();
                await cancellation;

                assert(
                    deleteFetchCalls.length === 0,
                    `${label}: cancelar não envia requisição`,
                );
                assert(
                    overlay.hidden,
                    `${label}: cancelar fecha o diálogo`,
                );

                const confirmation = action();

                assert(
                    !overlay.hidden,
                    `${label}: diálogo abre novamente`,
                );

                confirmButton.click();
                await confirmation;

                assert(
                    deleteFetchCalls.length === 1,
                    `${label}: confirmar envia uma requisição`,
                );
                assert(
                    deleteFetchCalls[0].url === expectedUrl,
                    `${label}: URL correta`,
                );
                assert(
                    deleteFetchCalls[0].options.method === "DELETE",
                    `${label}: método DELETE`,
                );
                assert(
                    completionCheck(),
                    `${label}: operação concluída após confirmar`,
                );
            }

            await verifyDeleteFlow(
                "Meta financeira",
                () => deleteFinancialGoal(52003, "Meta fictícia"),
                "/financial-goals/52003",
                () => financialGoalLoads === 1,
            );

            await verifyDeleteFlow(
                "Orçamento",
                () => deleteBudget({
                    id: 52004,
                    category: "Lazer",
                    month: 10,
                    year: 2026,
                }),
                "/budgets/52004",
                () => deleteDashboardReloads === 1,
            );

            await verifyDeleteFlow(
                "Aporte",
                () => deleteFinancialContribution(52005, 100),
                "/financial-goals/contributions/52005",
                () => financialGoalLoads === 1,
            );

            const recurringButton = document.createElement("button");
            recurringButton.dataset.recurringAction = "delete";
            recurringButton.dataset.recurringId = "52006";
            recurringButton.textContent = "Excluir recorrência";
            document.body.append(recurringButton);

            currentRecurringTransactions = [{
                id: "52006",
                description: "Recorrência fictícia",
                active: true,
            }];

            await verifyDeleteFlow(
                "Recorrência",
                () => handleRecurringTransactionsListClick({
                    target: recurringButton,
                }),
                "/recurring-transactions/52006",
                () => recurringLoads === 1,
            );

            assert(
                recurringButton.disabled,
                "Recorrência fica desativada durante a exclusão confirmada",
            );

            output.dataset.status = "passed";
            output.textContent = "PASS: " + checks.join(" | ");
        } catch (error) {
            output.dataset.status = "failed";
            output.textContent = "FAIL: " + error.stack;
        }
    })();
    </script>
</body>
</html>
"""

    html = html.replace(
        "/* REQUEST_CONFIRMATION_FUNCTION */",
        confirmation_function,
    )

    function_regions = {
        "DELETE_TRANSACTION_FUNCTION": (
            "async function deleteTransaction(transaction) {",
            "\n\nasync function submitBudget(",
        ),
        "DELETE_FINANCIAL_GOAL_FUNCTION": (
            "async function deleteFinancialGoal(goalId, goalName) {",
            "\n\nasync function loadDashboard(",
        ),
        "DELETE_BUDGET_FUNCTION": (
            "async function deleteBudget(budget) {",
            "\n\nfunction updateBudgetLimit(",
        ),
        "DELETE_FINANCIAL_CONTRIBUTION_FUNCTION": (
            "async function deleteFinancialContribution(contributionId, amount) {",
            "\n\nfunction initializeSectionNavigation(",
        ),
        "RECURRING_HANDLER_FUNCTION": (
            "async function handleRecurringTransactionsListClick(event) {",
            "\n\nfunction initializeDashboard(",
        ),
    }

    for marker, (function_start_marker, function_end_marker) in (
        function_regions.items()
    ):
        function_start = javascript.find(function_start_marker)
        if function_start == -1:
            pytest.fail(f"Função não encontrada no dashboard: {marker}")

        function_end = javascript.find(function_end_marker, function_start)
        if function_end == -1:
            pytest.fail(f"Final da função não encontrado: {marker}")

        html_marker = f"/* {marker} */"
        if html.count(html_marker) != 1:
            pytest.fail(f"Marcador inválido no HTML de teste: {marker}")

        html = html.replace(
            html_marker,
            javascript[function_start:function_end],
            1,
        )

    with tempfile.NamedTemporaryFile(
        mode="w",
        suffix=".html",
        encoding="utf-8",
        delete=False,
    ) as handle:
        handle.write(html)
        html_path = Path(handle.name)

    try:
        result = subprocess.run(
            [
                BROWSER,
                "--headless=new",
                "--no-sandbox",
                "--disable-gpu",
                "--disable-dev-shm-usage",
                "--no-first-run",
                "--no-default-browser-check",
                "--virtual-time-budget=5000",
                "--dump-dom",
                html_path.as_uri(),
            ],
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )

        assert result.returncode == 0, (
            f"Chrome terminou com código {result.returncode}.\n"
            f"STDERR:\n{result.stderr[-3000:]}"
        )

        assert 'data-status="passed"' in result.stdout, (
            "Os testes no navegador não passaram.\n"
            f"HTML retornado:\n{result.stdout[-5000:]}\n"
            f"STDERR:\n{result.stderr[-2000:]}"
        )
        assert "PASS:" in result.stdout
    finally:
        html_path.unlink(missing_ok=True)
