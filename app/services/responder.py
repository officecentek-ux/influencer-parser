"""Core review processing business logic."""
from __future__ import annotations

import hashlib
import logging
import random
import time
from typing import Callable, TypeVar

from app.models import ResponseStatus
from app.repositories.reviews import ReviewRepository
from app.schemas import RunResult
from app.services.ai import AIService
from app.services.marketplace import MarketplaceClient
from app.services.validator import validate_or_fallback

logger = logging.getLogger(__name__)
T = TypeVar("T")


def retry(operation: Callable[[], T], attempts: int = 3, base_delay_seconds: float = 0.5) -> T:
    """Execute operation with bounded retries and jitter."""
    last_exception: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            return operation()
        except Exception as exc:  # noqa: BLE001
            last_exception = exc
            logger.exception("Operation failed", extra={"event": "retry_error", "attempt": attempt, "error": str(exc)})
            if attempt < attempts:
                sleep_for = base_delay_seconds * (2 ** (attempt - 1)) + random.uniform(0.0, 0.25)
                time.sleep(sleep_for)
    assert last_exception is not None
    raise last_exception


class ReviewResponder:
    """Orchestrates ingest -> filter -> AI -> validate -> publish -> persist."""

    def __init__(self, repository: ReviewRepository, marketplace_client: MarketplaceClient, ai_service: AIService) -> None:
        self.repository = repository
        self.marketplace_client = marketplace_client
        self.ai_service = ai_service

    def run_once(self) -> RunResult:
        stats = RunResult(processed=0, skipped=0, failed=0)
        reviews = retry(self.marketplace_client.get_new_reviews)
        logger.info("Received reviews batch", extra={"event": "reviews_batch", "status": len(reviews)})

        for incoming in reviews:
            review = self.repository.get_or_create(incoming)
            review = self.repository.refresh(review)

            if review.answered or review.response_status == ResponseStatus.PROCESSED.value:
                stats.skipped += 1
                logger.info(
                    "Review already finalized",
                    extra={"event": "review_skip_finalized", "marketplace_review_id": review.marketplace_review_id},
                )
                continue

            if review.rating not in (4, 5):
                self.repository.mark_skipped(review)
                stats.skipped += 1
                logger.info(
                    "Review skipped by rating",
                    extra={"event": "review_skip_rating", "marketplace_review_id": review.marketplace_review_id},
                )
                continue

            try:
                ai_result = retry(lambda: self.ai_service.generate_reply(review.review_text, incoming.product_name))
                safe_reply, _is_fallback, _reason = validate_or_fallback(ai_result.text)

                idempotency_key = self._build_idempotency_key(review.marketplace_review_id, safe_reply)
                retry(lambda: self.marketplace_client.send_reply(review.marketplace_review_id, safe_reply, idempotency_key))

                self.repository.mark_processed(review, safe_reply, ai_result.confidence)
                stats.processed += 1
                logger.info(
                    "Review processed successfully",
                    extra={
                        "event": "review_processed",
                        "marketplace_review_id": review.marketplace_review_id,
                        "status": ResponseStatus.PROCESSED.value,
                    },
                )
            except Exception as exc:  # noqa: BLE001
                self.repository.mark_failed(review)
                stats.failed += 1
                logger.exception(
                    "Review processing failed",
                    extra={
                        "event": "review_failed",
                        "marketplace_review_id": review.marketplace_review_id,
                        "status": ResponseStatus.FAILED.value,
                        "error": str(exc),
                    },
                )

        return stats

    @staticmethod
    def _build_idempotency_key(marketplace_review_id: str, safe_reply: str) -> str:
        digest = hashlib.sha256(f"{marketplace_review_id}:{safe_reply}".encode("utf-8")).hexdigest()
        return digest
