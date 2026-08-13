import sentry_sdk
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sentry_sdk.integrations.fastapi import FastApiIntegration
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from src.config import settings
from src.core.csrf import CSRFMiddleware
from src.core.dependencies import get_current_user
from src.core.logging import setup_logging
from src.core.templating import set_templates, template_ctx
from src.models.user import User
from src.routers import appointments as appointments_router
from src.routers import audit as audit_router
from src.routers import auth as auth_router
from src.routers import cars as cars_router
from src.routers import clients as clients_router
from src.routers import services as services_router
from src.routers import users as users_router

# send_default_pii=False — соответствие 152-ФЗ: персданные не уходят в Sentry.
if settings.sentry_dsn:
    sentry_sdk.init(
        dsn=settings.sentry_dsn,
        integrations=[FastApiIntegration()],
        traces_sample_rate=0.1,
        send_default_pii=False,
    )

setup_logging()

app = FastAPI(title="oklejka-crm", debug=settings.debug)

app.state.limiter = auth_router.limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(CSRFMiddleware)

app.mount("/static", StaticFiles(directory="src/static"), name="static")
set_templates(Jinja2Templates(directory="src/templates"))

app.include_router(auth_router.router)
app.include_router(clients_router.router)
app.include_router(cars_router.router)
app.include_router(services_router.router)
app.include_router(users_router.router)
app.include_router(appointments_router.router)
app.include_router(audit_router.router)


@app.get("/health")
async def health():
    return {"status": "ok", "version": "0.1.0"}


@app.get("/")
async def dashboard(request: Request, user: User = Depends(get_current_user)):
    from src.core.templating import get_templates

    return get_templates().TemplateResponse(
        "dashboard.html", template_ctx(request, user)
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    if exc.status_code == 401:
        return RedirectResponse(
            url=f"/login?next={request.url.path}", status_code=303
        )

    if exc.status_code in (403, 404, 500):
        from src.core.templating import get_templates

        t = get_templates()
        if request.headers.get("HX-Request"):
            return t.TemplateResponse(
                "_error_fragment.html",
                template_ctx(request, code=exc.status_code, detail=exc.detail),
                status_code=exc.status_code,
            )
        return t.TemplateResponse(
            f"errors/{exc.status_code}.html",
            template_ctx(request),
            status_code=exc.status_code,
        )

    raise exc
