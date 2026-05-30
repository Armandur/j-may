from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.exception_handlers import http_exception_handler
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from loguru import logger
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.sessions import SessionMiddleware

from app.config import settings
from app.db import init_db
from app.logging_setup import setup_logging
from app.middleware import EnsureCSRFTokenMiddleware
from app.routes import alerts as alerts_routes
from app.routes import auth as auth_routes
from app.routes import expenses as expenses_routes
from app.routes import fillups as fillups_routes
from app.routes import pages as pages_routes
from app.routes import profile as profile_routes
from app.routes import qr as qr_routes
from app.routes import scan as scan_routes
from app.routes import stations as stations_routes
from app.routes import vehicles as vehicles_routes
from app.routes.admin import fuel_types as admin_fuel_types_routes
from app.routes.admin import settings as admin_settings_routes
from app.routes.admin import users as admin_users_routes
from app.seed import seed_fuel_types, seed_initial_admin


@asynccontextmanager
async def lifespan(_app: FastAPI):
    setup_logging()
    logger.info("Startar James May ({})", settings.app_env)
    init_db()
    seed_initial_admin()
    seed_fuel_types()
    yield
    logger.info("Stoppar James May")


app = FastAPI(
    title="James May",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(EnsureCSRFTokenMiddleware)
app.add_middleware(
    SessionMiddleware,
    secret_key=settings.session_secret,
    same_site="lax",
    https_only=settings.app_env == "production",
)

app.mount("/static", StaticFiles(directory="app/static"), name="static")
settings.ensure_dirs()
app.mount("/uploads", StaticFiles(directory=str(settings.uploads_path)), name="uploads")

app.include_router(pages_routes.router)
app.include_router(auth_routes.router)
app.include_router(vehicles_routes.router)
app.include_router(fillups_routes.router)
app.include_router(expenses_routes.router)
app.include_router(alerts_routes.router)
app.include_router(stations_routes.router)
app.include_router(scan_routes.router)
app.include_router(qr_routes.router)
app.include_router(profile_routes.router)
app.include_router(admin_users_routes.router)
app.include_router(admin_fuel_types_routes.router)
app.include_router(admin_settings_routes.router)


@app.exception_handler(StarletteHTTPException)
async def auth_redirect_handler(request: Request, exc: StarletteHTTPException):
    """Skicka oinloggade till /login istället för en 401-JSON i webbläsaren."""
    if exc.status_code == status.HTTP_401_UNAUTHORIZED:
        return RedirectResponse("/login", status_code=302)
    return await http_exception_handler(request, exc)


@app.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok"}
