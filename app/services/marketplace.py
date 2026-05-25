"""Marketplace integration abstraction and mock implementation."""
from __future__ import annotations

from dataclasses import dataclass, field
import logging
from typing import Protocol

from app.schemas import ReviewIngestionItem

logger = logging.getLogger(__name__)


class MarketplaceClient(Protocol):
    def get_new_reviews(self) -> list[ReviewIngestionItem]: ...

    def send_reply(self, marketplace_review_id: str, text: str, idempotency_key: str) -> None: ...


@dataclass
class MockMarketplaceClient:
    """Mocked marketplace client for MVP.

    Keeps local idempotency memory to emulate external API idempotency semantics.
    """

    _sent_idempotency_keys: set[str] = field(default_factory=set)

    def get_new_reviews(self) -> list[ReviewIngestionItem]:
        logger.info("Fetched mock reviews", extra={"event": "marketplace_fetch"})
        raw_reviews = [
            {
                "marketplace_review_id": "wb-1001",
                "review_text": "Товар отличный, пришел вовремя, спасибо!",
                "rating": 5,
                "product_name": "Футболка базовая",
            },
            {
                "marketplace_review_id": "ozon-1002",
                "review_text": "Хорошее качество, но коробка слегка повреждена.",
                "rating": 4,
                "product_name": "Термокружка 450мл",
            },
            {
                "marketplace_review_id": "ozon-1003",
                "review_text": "Цвет не совпал с фото",
                "rating": 2,
                "product_name": "Плед велсофт",
            },
        ]
        return [ReviewIngestionItem.model_validate(item) for item in raw_reviews]

    def send_reply(self, marketplace_review_id: str, text: str, idempotency_key: str) -> None:
        if idempotency_key in self._sent_idempotency_keys:
            logger.info(
                "Reply already sent (idempotent replay)",
                extra={"event": "marketplace_send_deduplicated", "marketplace_review_id": marketplace_review_id},
            )
            return

        self._sent_idempotency_keys.add(idempotency_key)
        logger.info(
            "Reply sent to mock marketplace",
            extra={"event": "marketplace_send", "marketplace_review_id": marketplace_review_id},
        )
        print(f"[MOCK SEND] review_id={marketplace_review_id} reply={text}")
