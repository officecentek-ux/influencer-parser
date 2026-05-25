"""LLM integration for generating marketplace replies."""
from __future__ import annotations

from dataclasses import dataclass
import logging
from pathlib import Path
import time

from openai import APITimeoutError, OpenAI

from app.config import settings

logger = logging.getLogger(__name__)

PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / "review_prompt.txt"


@dataclass
class AIResult:
    text: str
    confidence: float | None = None


class AIService:
    """OpenAI-based reply generation service."""

    def __init__(self) -> None:
        if not settings.openai_api_key:
            raise ValueError("OPENAI_API_KEY is required")
        self.client = OpenAI(api_key=settings.openai_api_key, timeout=settings.openai_timeout_seconds)
        self.prompt_template = PROMPT_PATH.read_text(encoding="utf-8")

    def generate_reply(self, review_text: str, product_name: str | None = None) -> AIResult:
        prompt = self.prompt_template.format(review_text=review_text, product_name=product_name or "не указано")

        for attempt in range(1, 4):
            try:
                logger.info("Generating AI reply", extra={"event": "ai_generation", "attempt": attempt})
                response = self.client.responses.create(
                    model=settings.openai_model,
                    input=[{"role": "user", "content": prompt}],
                    temperature=settings.openai_temperature,
                )
                text = (response.output_text or "").strip()
                confidence = None
                return AIResult(text=text, confidence=confidence)
            except APITimeoutError as exc:
                logger.warning(
                    "AI timeout",
                    extra={"event": "ai_timeout", "attempt": attempt, "error": str(exc)},
                )
            except Exception as exc:  # noqa: BLE001
                logger.exception(
                    "AI generation failed",
                    extra={"event": "ai_error", "attempt": attempt, "error": str(exc)},
                )
            if attempt < 3:
                time.sleep(1.0)

        raise RuntimeError("AI generation failed after 3 attempts")
