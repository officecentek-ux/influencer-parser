"""Repository for review persistence."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.models import ResponseStatus, Review
from app.schemas import ReviewIngestionItem


class ReviewRepository:
    """Persistence abstraction for review records."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def list_reviews(self) -> list[Review]:
        return list(self.session.scalars(select(Review).order_by(Review.id.desc())).all())

    def get_by_id(self, review_id: int) -> Review | None:
        return self.session.get(Review, review_id)

    def get_by_marketplace_id(self, marketplace_review_id: str) -> Review | None:
        return self.session.scalar(select(Review).where(Review.marketplace_review_id == marketplace_review_id))

    def get_or_create(self, item: ReviewIngestionItem) -> Review:
        existing = self.get_by_marketplace_id(item.marketplace_review_id)
        if existing:
            return existing

        review = Review(
            marketplace_review_id=item.marketplace_review_id,
            review_text=item.review_text,
            rating=item.rating,
            response_status=ResponseStatus.PENDING.value,
        )
        self.session.add(review)
        try:
            self.session.commit()
            self.session.refresh(review)
            return review
        except IntegrityError:
            self.session.rollback()
            existing = self.get_by_marketplace_id(item.marketplace_review_id)
            if existing is None:
                raise RuntimeError("Integrity conflict occurred but review could not be loaded")
            return existing

    def refresh(self, review: Review) -> Review:
        self.session.refresh(review)
        return review

    def mark_processed(self, review: Review, response_text: str, ai_confidence: float | None) -> None:
        review.generated_response = response_text
        review.ai_confidence = ai_confidence
        review.answered = True
        review.response_status = ResponseStatus.PROCESSED.value
        self._commit_with_rollback()

    def mark_skipped(self, review: Review) -> None:
        review.response_status = ResponseStatus.PROCESSED.value
        self._commit_with_rollback()

    def mark_failed(self, review: Review) -> None:
        review.response_status = ResponseStatus.FAILED.value
        self._commit_with_rollback()

    def _commit_with_rollback(self) -> None:
        try:
            self.session.commit()
        except SQLAlchemyError:
            self.session.rollback()
            raise
