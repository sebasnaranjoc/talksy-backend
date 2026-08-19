import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import CardState


class CardBase(BaseModel):
    front: str = Field(min_length=1, max_length=10_000)
    back: str = Field(min_length=1, max_length=10_000)
    notes: str | None = Field(default=None, max_length=10_000)
    tags: list[str] = Field(default_factory=list, max_length=20)


class CardCreate(CardBase):
    pass


class CardUpdate(BaseModel):
    front: str | None = Field(default=None, min_length=1, max_length=10_000)
    back: str | None = Field(default=None, min_length=1, max_length=10_000)
    notes: str | None = Field(default=None, max_length=10_000)
    tags: list[str] | None = Field(default=None, max_length=20)
    suspended: bool | None = None


class CardBulkCreate(BaseModel):
    """Alta masiva, útil para importar una lista pegada desde un CSV."""

    cards: list[CardCreate] = Field(min_length=1, max_length=500)


class CardRead(CardBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    deck_id: uuid.UUID
    state: CardState
    due_at: datetime
    interval_days: float
    ease_factor: float
    repetitions: int
    lapses: int
    suspended: bool
    last_reviewed_at: datetime | None
    created_at: datetime
    updated_at: datetime


class CardPage(BaseModel):
    """Respuesta paginada del listado de tarjetas de un mazo."""

    items: list[CardRead]
    total: int
    limit: int
    offset: int
