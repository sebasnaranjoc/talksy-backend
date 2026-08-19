import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Integer, String, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.deck import Deck
    from app.models.review_log import ReviewLog


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(100), nullable=False)
    hashed_password: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # Zona horaria IANA (p. ej. "Europe/Madrid"). Define dónde empieza "hoy"
    # para la cola de repaso y para el cálculo de la racha.
    timezone: Mapped[str] = mapped_column(String(64), nullable=False, server_default="UTC")

    daily_new_limit: Mapped[int] = mapped_column(Integer, nullable=False, server_default="20")
    daily_review_limit: Mapped[int] = mapped_column(Integer, nullable=False, server_default="200")

    decks: Mapped[list["Deck"]] = relationship(
        back_populates="owner", cascade="all, delete-orphan", passive_deletes=True
    )
    review_logs: Mapped[list["ReviewLog"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )

    def __repr__(self) -> str:  # pragma: no cover - ayuda al depurar
        return f"<User {self.email}>"
