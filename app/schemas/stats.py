from datetime import date

from pydantic import BaseModel, Field


class DailyPoint(BaseModel):
    """Un punto del histograma de actividad."""

    day: date
    reviews: int
    correct: int


class StatsSummary(BaseModel):
    """Resumen que alimenta la vista de estadísticas."""

    reviews_today: int = 0
    reviews_last_30_days: int = 0
    #: Días consecutivos (hasta hoy) con al menos un repaso.
    current_streak: int = 0
    longest_streak: int = 0
    #: Aciertos / total en los últimos 30 días. Un repaso "acierta" si no fue Again.
    retention_30d: float = Field(default=0.0, ge=0.0, le=1.0)
    #: Retención restringida a tarjetas maduras (intervalo >= 21 días).
    mature_retention_30d: float = Field(default=0.0, ge=0.0, le=1.0)
    total_cards: int = 0
    cards_by_state: dict[str, int] = Field(default_factory=dict)
    daily: list[DailyPoint] = Field(default_factory=list)
