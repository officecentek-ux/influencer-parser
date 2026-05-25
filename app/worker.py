"""Background worker process entrypoint."""
from __future__ import annotations

from app.config import settings
from app.db import init_db
from app.logger import setup_logging
from app.services.scheduler import run_scheduler


def run_worker() -> None:
    setup_logging(settings.log_level)
    init_db()
    run_scheduler()


if __name__ == "__main__":
    run_worker()
