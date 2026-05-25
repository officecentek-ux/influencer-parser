"""Pydantic schemas for API and service boundaries."""
from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, Field


class ResponseStatusSchema(StrEnum):
    PENDING = "pending"
    PROCESSED = "processed"
    FAILED = "failed"


class HealthResponse(BaseModel):
    status: str = "ok"


class ReviewIngestionItem(BaseModel):
    marketplace_review_id: str = Field(min_length=1, max_length=128)
    review_text: str = Field(min_length=1)
    rating: int = Field(ge=1, le=5)
    product_name: str | None = None


class ReviewRead(BaseModel):
    id: int
    marketplace_review_id: str
    review_text: str
    rating: int
    generated_response: str | None
    response_status: ResponseStatusSchema
    ai_confidence: float | None
    answered: bool
    created_at: datetime
    updated_at: datetime


class RunResult(BaseModel):
    processed: int = 0
    skipped: int = 0
    failed: int = 0
