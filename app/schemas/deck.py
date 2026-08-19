import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class DeckBase(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    color: str | None = Field(default=None, pattern=r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")
    daily_new_limit: int | None = Field(default=None, ge=0, le=9999)


class DeckCreate(DeckBase):
    pass


class DeckUpdate(BaseModel):
    """Todos los campos opcionales: es un PATCH."""

    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    color: str | None = Field(default=None, pattern=r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")
    daily_new_limit: int | None = Field(default=None, ge=0, le=9999)
    archived: bool | None = None


class DeckCounts(BaseModel):
    """Contadores de la cola de hoy, para pintar los badges de la lista de mazos."""

    new: int = 0
    learning: int = 0
    due: int = 0
    total: int = 0

    @property
    def pending_today(self) -> int:
        return self.new + self.learning + self.due


class DeckRead(DeckBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    archived: bool
    created_at: datetime
    updated_at: datetime
    counts: DeckCounts = Field(default_factory=DeckCounts)
