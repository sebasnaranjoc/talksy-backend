import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.card import card_state_enum
from app.models.enums import CardState

if TYPE_CHECKING:
    from app.models.card import Card
    from app.models.user import User

from app.models.base import Base


class ReviewLog(Base):
    """Histórico inmutable de calificaciones. Es la fuente de verdad de las estadísticas."""

    __tablename__ = "review_logs"
    __table_args__ = (
        CheckConstraint("rating BETWEEN 1 AND 4", name="rating_range"),
        Index("ix_review_logs_user_id_reviewed_at", "user_id", "reviewed_at"),
        Index("ix_review_logs_card_id_reviewed_at", "card_id", "reviewed_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    card_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("cards.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )

    rating: Mapped[int] = mapped_column(SmallInteger, nullable=False)

    state_before: Mapped[CardState] = mapped_column(card_state_enum, nullable=False)
    state_after: Mapped[CardState] = mapped_column(card_state_enum, nullable=False)
    interval_before: Mapped[float] = mapped_column(Float, nullable=False)
    interval_after: Mapped[float] = mapped_column(Float, nullable=False)
    ease_before: Mapped[float] = mapped_column(Float, nullable=False)
    ease_after: Mapped[float] = mapped_column(Float, nullable=False)
    due_at_after: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    #: Milisegundos que tardó el usuario en contestar (opcional, lo envía el frontend).
    elapsed_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)

    reviewed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), index=True
    )

    card: Mapped["Card"] = relationship(back_populates="review_logs")
    user: Mapped["User"] = relationship(back_populates="review_logs")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<ReviewLog card={self.card_id} rating={self.rating}>"
