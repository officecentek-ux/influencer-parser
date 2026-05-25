"""Application entrypoint."""
from __future__ import annotations

from fastapi import FastAPI

from app.api.routes import router
from app.config import settings
from app.db import init_db
from app.logger import setup_logging

setup_logging(settings.log_level)

app = FastAPI(title=settings.app_name, version=settings.app_version)
app.include_router(router)


@app.on_event("startup")
def on_startup() -> None:
    init_db()
