from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from loguru import logger
from starlette.middleware.sessions import SessionMiddleware

from app.config import settings
from app.db import init_db
from app.logging_setup import setup_logging
from app.middleware import EnsureCSRFTokenMiddleware
from app.routes import pages as pages_routes
from app.seed import seed_initial_admin


@asynccontextmanager
async def lifespan(_app: FastAPI):
    setup_logging()
    logger.info("Startar James May ({})", settings.app_env)
    init_db()
    seed_initial_admin()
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

app.include_router(pages_routes.router)


@app.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok"}
