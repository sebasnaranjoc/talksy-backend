"""Operaciones sobre una tarjeta concreta (las de creación viven bajo /decks)."""

import uuid

from fastapi import APIRouter, status

from app.deps import CurrentUser, DbSession
from app.schemas.card import CardRead, CardUpdate
from app.services import card_service

router = APIRouter(prefix="/cards", tags=["cards"])


@router.get("/{card_id}", response_model=CardRead, summary="Detalle de una tarjeta")
def get_card(card_id: uuid.UUID, db: DbSession, user: CurrentUser) -> CardRead:
    return CardRead.model_validate(card_service.get_card(db, user, card_id))


@router.patch(
    "/{card_id}",
    response_model=CardRead,
    summary="Actualizar tarjeta",
    description="Actualización parcial. Editar el contenido no altera la programación.",
)
def update_card(
    card_id: uuid.UUID, payload: CardUpdate, db: DbSession, user: CurrentUser
) -> CardRead:
    return CardRead.model_validate(card_service.update_card(db, user, card_id, payload))


@router.delete("/{card_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Eliminar tarjeta")
def delete_card(card_id: uuid.UUID, db: DbSession, user: CurrentUser) -> None:
    card_service.delete_card(db, user, card_id)


@router.post(
    "/{card_id}/reset",
    response_model=CardRead,
    summary="Reiniciar el progreso de una tarjeta",
    description="La devuelve a estado `new` conservando su histórico de repasos.",
)
def reset_card(card_id: uuid.UUID, db: DbSession, user: CurrentUser) -> CardRead:
    return CardRead.model_validate(card_service.reset_card(db, user, card_id))
