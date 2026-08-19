import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import Rating
from app.schemas.card import CardRead
from app.schemas.deck import DeckCounts


class ReviewIntervalPreview(BaseModel):
    """Cuántos días caería cada botón si se pulsara ahora. Se pinta bajo los botones."""

    again: float
    hard: float
    good: float
    easy: float


class StudyCard(CardRead):
    """Tarjeta tal como se sirve en el modo estudio, con la previsualización."""

    preview: ReviewIntervalPreview


class StudyQueue(BaseModel):
    deck_id: uuid.UUID
    deck_name: str
    #: Tarjetas en el orden en que deben mostrarse.
    cards: list[StudyCard]
    counts: DeckCounts
    #: Momento en que se generó la cola (UTC). El frontend lo usa para detectar colas obsoletas.
    generated_at: datetime


class ReviewCreate(BaseModel):
    """Cuerpo de POST /study/cards/{card_id}/review."""

    rating: Rating
    #: Milisegundos que el usuario tardó en responder. Opcional.
    elapsed_ms: int | None = Field(default=None, ge=0, le=1000 * 60 * 60)


class ReviewResult(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    card: CardRead
    #: Cuántas tarjetas quedan pendientes en el mazo tras esta calificación.
    remaining: DeckCounts
