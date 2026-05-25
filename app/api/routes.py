"""HTTP routes for service control and review queries."""
from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db import get_db_session
from app.repositories.reviews import ReviewRepository
from app.schemas import HealthResponse, ReviewRead, RunResult
from app.services.ai import AIService
from app.services.marketplace import MockMarketplaceClient
from app.services.responder import ReviewResponder

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/", response_model=HealthResponse)
def health_check() -> HealthResponse:
    return HealthResponse(status="ok")


@router.post("/run", response_model=RunResult)
def run_processing(session: Session = Depends(get_db_session)) -> RunResult:
    try:
        ai_service = AIService()
    except ValueError as exc:
        logger.error("AI service initialization failed", extra={"event": "ai_init_error", "error": str(exc)})
        raise HTTPException(status_code=503, detail="AI provider is not configured") from exc

    responder = ReviewResponder(
        repository=ReviewRepository(session),
        marketplace_client=MockMarketplaceClient(),
        ai_service=ai_service,
    )
    return responder.run_once()


@router.get("/reviews", response_model=list[ReviewRead])
def list_reviews(session: Session = Depends(get_db_session)) -> list[ReviewRead]:
    repository = ReviewRepository(session)
    return [ReviewRead.model_validate(item, from_attributes=True) for item in repository.list_reviews()]


@router.get("/reviews/{review_id}", response_model=ReviewRead)
def get_review(review_id: int, session: Session = Depends(get_db_session)) -> ReviewRead:
    repository = ReviewRepository(session)
    review = repository.get_by_id(review_id)
    if review is None:
        raise HTTPException(status_code=404, detail="Review not found")
    return ReviewRead.model_validate(review, from_attributes=True)
