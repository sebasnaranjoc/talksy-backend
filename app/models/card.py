import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum as SAEnum,
    Float,
    ForeignKey,
    Index,
    Integer,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin
from app.models.enums import CardState

if TYPE_CHECKING:
    from app.models.deck import Deck
    from app.models.review_log import ReviewLog


card_state_enum = SAEnum(
    CardState,
    name="card_state",
    native_enum=False,  # -> VARCHAR + CHECK, más fácil de versionar que un ENUM nativo
    length=16,
    values_callable=lambda enum_cls: [member.value for member in enum_cls],
    validate_strings=True,
)


class Card(Base, TimestampMixin):
    __tablename__ = "cards"
    __table_args__ = (
        Index("ix_cards_deck_id_due_at", "deck_id", "due_at"),
        Index("ix_cards_deck_id_state", "deck_id", "state"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    deck_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("decks.id", ondelete="CASCADE"), nullable=False
    )

    # --- Contenido ---
    front: Mapped[str] = mapped_column(Text, nullable=False)
    back: Mapped[str] = mapped_column(Text, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    tags: Mapped[list[str]] = mapped_column(
        ARRAY(Text), nullable=False, server_default=text("'{}'::text[]")
    )

    # --- Estado del algoritmo (SM-2) ---
    state: Mapped[CardState] = mapped_column(
        card_state_enum, nullable=False, server_default=CardState.NEW.value
    )
    due_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    #: Intervalo de repaso en días. Solo es significativo en estado `review`;
    #: durante learning/relearning el vencimiento lo marcan los pasos de aprendizaje
    #: y este campo guarda el intervalo con el que la tarjeta volverá a `review`.
    interval_days: Mapped[float] = mapped_column(Float, nullable=False, server_default="0")
    ease_factor: Mapped[float] = mapped_column(Float, nullable=False, server_default="2.5")
    repetitions: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    lapses: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    #: Índice dentro de learning_steps / relearning_steps.
    learning_step: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")

    last_reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    suspended: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))

    deck: Mapped["Deck"] = relationship(back_populates="cards")
    review_logs: Mapped[list["ReviewLog"]] = relationship(
        back_populates="card", cascade="all, delete-orphan", passive_deletes=True
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Card {self.front[:24]!r} state={self.state}>"
