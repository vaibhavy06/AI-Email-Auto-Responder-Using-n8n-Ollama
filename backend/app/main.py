from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import analytics, approvals, auth, drafts, emails, settings, system
from app.config import get_settings
from app.core.exceptions import AppError
from app.core.logging import setup_logging
from app.database.session import Base, engine

cfg = get_settings()
setup_logging("DEBUG" if cfg.debug else "INFO")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create tables for SQLite dev; Alembic handles real migrations.
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title=cfg.app_name, version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=cfg.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(emails.router)
app.include_router(drafts.router)
app.include_router(approvals.router)
app.include_router(analytics.router)
app.include_router(settings.router)
app.include_router(system.router)


@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError):
    return JSONResponse(status_code=exc.status_code, content={"error": exc.message})


@app.exception_handler(Exception)
async def unhandled_error_handler(request: Request, exc: Exception):
    return JSONResponse(status_code=500, content={"error": "Internal server error"})
