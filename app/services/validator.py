"""Guardrails validation for generated AI replies."""
from __future__ import annotations

import logging

from app.config import settings

logger = logging.getLogger(__name__)

BLACKLIST_WORDS = [
    "гарантируем",
    "обязательно",
    "100%",
    "лучший на рынке",
]


def validate_or_fallback(reply_text: str | None) -> tuple[str, bool, str | None]:
    """Validate reply and return safe text.

    Returns tuple: (reply, is_fallback, reason)
    """
    if reply_text is None or not reply_text.strip():
        logger.warning(
            "Validation failed: empty response",
            extra={"event": "validation_failure", "status": "empty_response"},
        )
        return settings.fallback_reply, True, "empty_response"

    normalized = reply_text.strip()
    if len(normalized) > settings.max_reply_length:
        logger.warning(
            "Validation failed: response too long",
            extra={"event": "validation_failure", "status": "too_long"},
        )
        return settings.fallback_reply, True, "too_long"

    lowered = normalized.lower()
    for blocked_word in BLACKLIST_WORDS:
        if blocked_word in lowered:
            logger.warning(
                "Validation failed: blacklisted content",
                extra={"event": "validation_failure", "status": "blacklist", "error": blocked_word},
            )
            return settings.fallback_reply, True, f"blacklist:{blocked_word}"

    return normalized, False, None
