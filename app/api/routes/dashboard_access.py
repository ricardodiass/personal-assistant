import json

from fastapi import APIRouter, Depends, Query
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.auth import get_session_serializer, set_dashboard_session
from app.core.database import get_db
from app.models import UserModel
from app.services.dashboard_access import consume_dashboard_access_token


router = APIRouter(tags=["Acesso ao dashboard"])


class TokenExchangeRequest(BaseModel):
    token: str = Field(min_length=20, max_length=200)


@router.get("/dashboard/access", response_class=HTMLResponse)
def dashboard_access_page(
    token: str = Query(..., min_length=20, max_length=200),
):
    # Verifica a configuração, mas não consome o token neste GET.
    get_session_serializer()

    token_json = (
        json.dumps(token)
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
    )

    html = f"""<!doctype html>
<html lang="pt-BR">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <meta name="referrer" content="no-referrer">
    <title>Acessar painel financeiro</title>
</head>
<body>
    <main>
        <h1>Acessar meu dashboard</h1>
        <p>Confirme para abrir seu painel financeiro.</p>
        <button id="access-button" type="button">
            Acessar meu dashboard
        </button>
        <p id="access-message" role="status"></p>
    </main>
    <script>
        const token = {token_json};
        const button = document.getElementById("access-button");
        const message = document.getElementById("access-message");

        button.addEventListener("click", async () => {{
            button.disabled = true;
            message.textContent = "Validando o link...";

            try {{
                const response = await fetch("/dashboard/access/consume", {{
                    method: "POST",
                    headers: {{ "Content-Type": "application/json" }},
                    body: JSON.stringify({{ token }})
                }});

                const data = await response.json();

                if (!response.ok) {{
                    throw new Error(
                        data.detail || "Link inválido ou expirado."
                    );
                }}

                window.location.replace(data.redirect_url);
            }} catch (error) {{
                message.textContent =
                    error.message || "Não foi possível validar o acesso.";
                button.disabled = false;
            }}
        }});
    </script>
</body>
</html>"""

    return HTMLResponse(
        content=html,
        headers={
            "Cache-Control": "no-store",
            "Referrer-Policy": "no-referrer",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.post("/dashboard/access/consume")
def exchange_dashboard_access_token(
    data: TokenExchangeRequest,
    db: Session = Depends(get_db),
):
    get_session_serializer()

    user_id = consume_dashboard_access_token(db, data.token)

    if user_id is None:
        return JSONResponse(
            content={"detail": "Link inválido ou expirado. Solicite outro."},
            status_code=400,
            headers={
                "Cache-Control": "no-store",
                "Referrer-Policy": "no-referrer",
            },
        )

    user = db.get(UserModel, user_id)

    if user is None or not user.is_active:
        return JSONResponse(
            content={"detail": "Acesso indisponível."},
            status_code=403,
            headers={
                "Cache-Control": "no-store",
                "Referrer-Policy": "no-referrer",
            },
        )

    response = JSONResponse(
        content={"redirect_url": "/dashboard"},
        headers={
            "Cache-Control": "no-store",
            "Referrer-Policy": "no-referrer",
        },
    )
    set_dashboard_session(response, user.id)
    return response
