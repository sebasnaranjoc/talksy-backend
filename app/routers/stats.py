"""Estadísticas de estudio."""

import uuid

from fastapi import APIRouter, Query

from app.deps import CurrentUser, DbSession
from app.schemas.stats import StatsSummary
from app.services import stats_service

router = APIRouter(prefix="/stats", tags=["stats"])


@router.get(
    "/summary",
    response_model=StatsSummary,
    summary="Resumen de estadísticas",
    description=(
        "Repasos de hoy y de la ventana, racha actual y máxima, retención y "
        "reparto de tarjetas por estado. Con `deck_id` se limita a un mazo."
    ),
)
def get_summary(
    db: DbSession,
    user: CurrentUser,
    deck_id: uuid.UUID | None = Query(None, description="Limita las métricas a un mazo"),
    window_days: int = Query(30, ge=1, le=365, description="Tamaño de la ventana en días"),
) -> StatsSummary:
    return stats_service.summary(db, user, deck_id=deck_id, window_days=window_days)
