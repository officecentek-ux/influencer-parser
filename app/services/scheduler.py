"""Simple scheduler for periodic processing."""
from __future__ import annotations

import logging
import time

from app.config import settings
from app.db import SessionLocal
from app.repositories.reviews import ReviewRepository
from app.services.ai import AIService
from app.services.marketplace import MockMarketplaceClient
from app.services.responder import ReviewResponder

logger = logging.getLogger(__name__)


def run_scheduler() -> None:
    """Run processing loop every configured interval."""
    ai_service = AIService()
    marketplace_client = MockMarketplaceClient()

    while True:
        with SessionLocal() as session:
            responder = ReviewResponder(
                repository=ReviewRepository(session),
                marketplace_client=marketplace_client,
                ai_service=ai_service,
            )
            result = responder.run_once()
            logger.info("Worker cycle finished", extra={"event": "worker_cycle", "status": result.model_dump()})

        time.sleep(settings.worker_poll_interval_seconds)
