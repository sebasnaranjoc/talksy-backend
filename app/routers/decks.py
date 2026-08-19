"""CRUD de mazos. Router completo, tomado como referencia para el resto."""

import uuid

from fastapi import APIRouter, Query, status

from app.deps import CurrentUser, DbSession
from app.schemas.card import CardBulkCreate, CardCreate, CardPage, CardRead
from app.schemas.deck import DeckCreate, DeckRead, DeckUpdate
from app.services import card_service, deck_service
from app.models.enums import CardState

router = APIRouter(prefix="/decks", tags=["decks"])


@router.get(
    "",
    response_model=list[DeckRead],
    summary="Listar mazos",
    description="Devuelve los mazos del usuario con los contadores de la cola de hoy.",
)
def list_decks(
    db: DbSession,
    user: CurrentUser,
    include_archived: bool = Query(False, description="Incluir mazos archivados"),
) -> list[DeckRead]:
    decks = deck_service.list_decks(db, user, include_archived=include_archived)
    return [
        DeckRead.model_validate(deck).model_copy(
            update={"counts": deck_service.count_deck_queue(db, user, deck)}
        )
        for deck in decks
    ]


@router.post(
    "",
    response_model=DeckRead,
    status_code=status.HTTP_201_CREATED,
    summary="Crear mazo",
    responses={409: {"description": "Ya existe un mazo con ese nombre"}},
)
def create_deck(payload: DeckCreate, db: DbSession, user: CurrentUser) -> DeckRead:
    deck = deck_service.create_deck(db, user, payload)
    return DeckRead.model_validate(deck)


@router.get(
    "/{deck_id}",
    response_model=DeckRead,
    summary="Detalle de un mazo",
    responses={404: {"description": "El mazo no existe o no es tuyo"}},
)
def get_deck(deck_id: uuid.UUID, db: DbSession, user: CurrentUser) -> DeckRead:
    deck = deck_service.get_deck(db, user, deck_id)
    return DeckRead.model_validate(deck).model_copy(
        update={"counts": deck_service.count_deck_queue(db, user, deck)}
    )


@router.patch(
    "/{deck_id}",
    response_model=DeckRead,
    summary="Actualizar mazo",
    description="Actualización parcial: solo se aplican los campos presentes en el body.",
    responses={404: {"description": "No encontrado"}, 409: {"description": "Nombre duplicado"}},
)
def update_deck(
    deck_id: uuid.UUID, payload: DeckUpdate, db: DbSession, user: CurrentUser
) -> DeckRead:
    deck = deck_service.update_deck(db, user, deck_id, payload)
    return DeckRead.model_validate(deck)


@router.delete(
    "/{deck_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar mazo",
    description="Borra el mazo, sus tarjetas y su histórico de repasos (cascada).",
    responses={404: {"description": "No encontrado"}},
)
def delete_deck(deck_id: uuid.UUID, db: DbSession, user: CurrentUser) -> None:
    deck_service.delete_deck(db, user, deck_id)


# --------------------------------------------------------------------------- #
# Tarjetas anidadas bajo su mazo
# --------------------------------------------------------------------------- #


@router.get(
    "/{deck_id}/cards",
    response_model=CardPage,
    summary="Listar tarjetas de un mazo",
)
def list_cards(
    deck_id: uuid.UUID,
    db: DbSession,
    user: CurrentUser,
    search: str | None = Query(None, description="Busca en anverso y reverso"),
    state: CardState | None = Query(None, description="Filtra por estado del algoritmo"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> CardPage:
    items, total = card_service.list_cards(
        db, user, deck_id, search=search, state=state, limit=limit, offset=offset
    )
    return CardPage(
        items=[CardRead.model_validate(card) for card in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/{deck_id}/cards",
    response_model=CardRead,
    status_code=status.HTTP_201_CREATED,
    summary="Crear tarjeta",
)
def create_card(
    deck_id: uuid.UUID, payload: CardCreate, db: DbSession, user: CurrentUser
) -> CardRead:
    card = card_service.create_card(db, user, deck_id, payload)
    return CardRead.model_validate(card)


@router.post(
    "/{deck_id}/cards/bulk",
    response_model=list[CardRead],
    status_code=status.HTTP_201_CREATED,
    summary="Crear tarjetas en lote",
    description="Alta masiva (hasta 500) en una sola transacción.",
)
def create_cards_bulk(
    deck_id: uuid.UUID, payload: CardBulkCreate, db: DbSession, user: CurrentUser
) -> list[CardRead]:
    cards = card_service.create_cards_bulk(db, user, deck_id, payload.cards)
    return [CardRead.model_validate(card) for card in cards]
