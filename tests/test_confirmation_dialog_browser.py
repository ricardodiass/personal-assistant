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
    /* REQUEST_CONFIRMATION_FUNCTION */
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
