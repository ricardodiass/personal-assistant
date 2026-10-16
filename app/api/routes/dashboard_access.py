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
    <meta name="color-scheme" content="light">
    <title>Acessar painel financeiro</title>

    <style>
        * {{
            box-sizing: border-box;
        }}

        body {{
            margin: 0;
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 24px;
            font-family:
                Inter,
                -apple-system,
                BlinkMacSystemFont,
                "Segoe UI",
                Roboto,
                Helvetica,
                Arial,
                sans-serif;
            color: #172033;
            background:
                radial-gradient(
                    circle at top left,
                    #244a78 0,
                    #132b4a 38%,
                    #0b1b30 100%
                );
        }}

        .page {{
            width: 100%;
            max-width: 460px;
        }}

        .brand {{
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 10px;
            margin-bottom: 22px;
            color: #ffffff;
            font-size: 18px;
            font-weight: 700;
            letter-spacing: -0.2px;
        }}

        .brand-icon {{
            width: 36px;
            height: 36px;
            display: flex;
            align-items: center;
            justify-content: center;
            border-radius: 10px;
            background: rgba(255, 255, 255, 0.14);
            border: 1px solid rgba(255, 255, 255, 0.18);
        }}

        .card {{
            background: #ffffff;
            border-radius: 20px;
            padding: 38px 34px 32px;
            box-shadow:
                0 24px 70px rgba(0, 0, 0, 0.28),
                0 4px 16px rgba(0, 0, 0, 0.12);
            text-align: center;
        }}

        .security-icon {{
            width: 68px;
            height: 68px;
            margin: 0 auto 22px;
            display: flex;
            align-items: center;
            justify-content: center;
            border-radius: 50%;
            color: #176b4d;
            background: #e8f6ef;
        }}

        .security-icon svg {{
            width: 32px;
            height: 32px;
        }}

        h1 {{
            margin: 0;
            color: #14213d;
            font-size: 27px;
            line-height: 1.2;
            letter-spacing: -0.7px;
        }}

        .description {{
            margin: 13px auto 0;
            max-width: 340px;
            color: #64748b;
            font-size: 15px;
            line-height: 1.6;
        }}

        .notice {{
            display: flex;
            align-items: flex-start;
            gap: 10px;
            margin: 24px 0;
            padding: 13px 14px;
            border-radius: 12px;
            background: #f5f8fb;
            color: #526174;
            font-size: 13px;
            line-height: 1.5;
            text-align: left;
        }}

        .notice svg {{
            flex-shrink: 0;
            margin-top: 1px;
            color: #315b86;
        }}

        #access-button {{
            width: 100%;
            min-height: 52px;
            border: 0;
            border-radius: 12px;
            padding: 0 20px;
            background: #176b4d;
            color: #ffffff;
            font-size: 15px;
            font-weight: 700;
            cursor: pointer;
            transition:
                background 0.2s ease,
                transform 0.15s ease,
                box-shadow 0.2s ease;
            box-shadow: 0 8px 18px rgba(23, 107, 77, 0.22);
        }}

        #access-button:hover {{
            background: #12583f;
            box-shadow: 0 10px 22px rgba(23, 107, 77, 0.28);
            transform: translateY(-1px);
        }}

        #access-button:active {{
            transform: translateY(0);
        }}

        #access-button:disabled {{
            opacity: 0.75;
            cursor: wait;
            transform: none;
        }}

        .button-content {{
            display: inline-flex;
            align-items: center;
            justify-content: center;
            gap: 9px;
        }}

        .spinner {{
            width: 17px;
            height: 17px;
            border: 2px solid rgba(255, 255, 255, 0.35);
            border-top-color: #ffffff;
            border-radius: 50%;
            animation: spin 0.7s linear infinite;
        }}

        @keyframes spin {{
            to {{
                transform: rotate(360deg);
            }}
        }}

        #access-message {{
            min-height: 20px;
            margin: 14px 0 0;
            color: #b42318;
            font-size: 13px;
            line-height: 1.5;
        }}

        .footer {{
            margin-top: 22px;
            color: rgba(255, 255, 255, 0.62);
            font-size: 12px;
            text-align: center;
        }}

        @media (max-width: 480px) {{
            body {{
                padding: 18px;
            }}

            .card {{
                padding: 32px 22px 27px;
                border-radius: 18px;
            }}

            h1 {{
                font-size: 24px;
            }}
        }}
    </style>
</head>

<body>
    <div class="page">

        <div class="brand">
            <div class="brand-icon">
                <svg
                    width="20"
                    height="20"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    stroke-width="2"
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    aria-hidden="true"
                >
                    <path d="M3 3v18h18"/>
                    <path d="m7 16 4-5 3 3 5-7"/>
                </svg>
            </div>
            <span>Personal Assistant</span>
        </div>

        <main class="card">

            <div class="security-icon">
                <svg
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    stroke-width="1.8"
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    aria-hidden="true"
                >
                    <path d="M12 3 5 6v5c0 4.5 2.9 8.4 7 10 4.1-1.6 7-5.5 7-10V6l-7-3Z"/>
                    <path d="m9 12 2 2 4-4"/>
                </svg>
            </div>

            <h1>Acessar meu dashboard</h1>

            <p class="description">
                Seu acesso seguro ao painel financeiro está pronto.
                Clique no botão abaixo para continuar.
            </p>

            <div class="notice">
                <svg
                    width="18"
                    height="18"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    stroke-width="2"
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    aria-hidden="true"
                >
                    <circle cx="12" cy="12" r="10"/>
                    <path d="M12 8v4"/>
                    <path d="M12 16h.01"/>
                </svg>

                <span>
                    Este link é temporário e pode ser utilizado uma única vez.
                </span>
            </div>

            <button id="access-button" type="button">
                <span class="button-content">
                    <span id="button-text">Acessar meu dashboard</span>
                </span>
            </button>

            <p id="access-message" role="status" aria-live="polite"></p>

        </main>

        <div class="footer">
            Acesso protegido por sessão segura
        </div>

    </div>

    <script>
        const token = {token_json};
        const button = document.getElementById("access-button");
        const buttonText = document.getElementById("button-text");
        const message = document.getElementById("access-message");

        button.addEventListener("click", async () => {{
            button.disabled = true;
            buttonText.textContent = "Validando acesso...";

            const spinner = document.createElement("span");
            spinner.className = "spinner";
            spinner.setAttribute("aria-hidden", "true");

            button.querySelector(".button-content").appendChild(spinner);

            try {{
                const response = await fetch(
                    "/dashboard/access/consume",
                    {{
                        method: "POST",
                        headers: {{
                            "Content-Type": "application/json"
                        }},
                        body: JSON.stringify({{ token }})
                    }}
                );

                const data = await response.json();

                if (!response.ok) {{
                    throw new Error(
                        data.detail || "Link inválido ou expirado."
                    );
                }}

                window.location.replace(data.redirect_url);
            }} catch (error) {{
                message.textContent =
                    error.message ||
                    "Não foi possível validar o acesso.";

                button.disabled = false;
                buttonText.textContent = "Tentar novamente";
                spinner.remove();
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
