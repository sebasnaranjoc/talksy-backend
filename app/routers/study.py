"""Cola de repaso del día y registro de calificaciones."""

import uuid

from fastapi import APIRouter, Query

from app.deps import CurrentUser, DbSession
from app.schemas.study import ReviewCreate, ReviewResult, StudyQueue
from app.services import study_service

router = APIRouter(prefix="/study", tags=["study"])


@router.get(
    "/decks/{deck_id}/queue",
    response_model=StudyQueue,
    summary="Cola de repaso de hoy",
    description=(
        "Devuelve las tarjetas pendientes en el orden en que deben estudiarse: "
        "primero las que están en aprendizaje, luego los repasos vencidos "
        "(más atrasados primero) y por último las nuevas, hasta agotar el "
        "límite diario del mazo. Cada tarjeta incluye `preview` con los días "
        "que resultarían de pulsar cada uno de los cuatro botones."
    ),
    responses={404: {"description": "El mazo no existe o no es tuyo"}},
)
def get_queue(
    deck_id: uuid.UUID,
    db: DbSession,
    user: CurrentUser,
    limit: int = Query(100, ge=1, le=500, description="Máximo de tarjetas a devolver"),
) -> StudyQueue:
    return study_service.build_queue(db, user, deck_id, limit=limit)


@router.post(
    "/cards/{card_id}/review",
    response_model=ReviewResult,
    summary="Registrar una calificación",
    description=(
        "Aplica el algoritmo de repetición espaciada: reprograma la tarjeta, "
        "escribe una entrada en `review_logs` y devuelve la tarjeta actualizada "
        "junto con los contadores restantes del mazo. Idempotencia: cada llamada "
        "cuenta como un repaso, el frontend no debe reintentar a ciegas."
    ),
    responses={404: {"description": "La tarjeta no existe o no es tuya"}},
)
def grade_card(
    card_id: uuid.UUID, payload: ReviewCreate, db: DbSession, user: CurrentUser
) -> ReviewResult:
    return study_service.grade_card(db, user, card_id, payload)
