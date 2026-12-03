from fastapi import Depends, FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.api.routes.budgets import router as budgets_router
from app.api.routes.dashboard import router as dashboard_router
from app.api.routes.dashboard_access import router as dashboard_access_router
from app.api.routes.financial_goals import router as financial_goals_router
from app.api.routes.financial_profile import router as financial_profile_router
from app.api.routes.health import router as health_router
from app.api.routes.recurring_transactions import (
    router as recurring_transactions_router,
)
from app.api.routes.tasks import router as tasks_router
from app.api.routes.transactions import router as transactions_router
from app.api.routes.webhook import router as webhook_router
from app.core.auth import get_current_user
from app.core.settings import settings
from app.models import UserModel

app = FastAPI(
    title=settings.app_name,
    description="Assistente pessoal integrado ao WhatsApp",
    version="0.1.0",
    debug=settings.app_debug,
)


@app.middleware("http")
async def prevent_demo_writes(request: Request, call_next):
    if settings.demo_mode and request.method in {
        "POST",
        "PUT",
        "PATCH",
        "DELETE",
    }:
        return JSONResponse(
            status_code=403,
            content={"detail": "A demonstração está disponível somente para leitura."},
        )

    return await call_next(request)


templates = Jinja2Templates(directory="app/templates")

app.mount(
    "/static",
    StaticFiles(directory="app/static"),
    name="static",
)


@app.get("/")
def home():
    return {
        "message": f"{settings.app_name} está funcionando!",
        "status": "online",
        "environment": settings.app_env,
    }


@app.get("/dashboard", response_class=HTMLResponse)
def dashboard_page(
    request: Request,
    current_user: UserModel = Depends(get_current_user),
):
    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "demo_mode": settings.demo_mode,
        },
    )


app.include_router(health_router)
app.include_router(webhook_router)
app.include_router(tasks_router)
app.include_router(transactions_router)
app.include_router(budgets_router)
app.include_router(dashboard_router)
app.include_router(dashboard_access_router)
app.include_router(financial_profile_router)
app.include_router(financial_goals_router)
app.include_router(recurring_transactions_router)
