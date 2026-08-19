import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.time import utc_now
from app.models import Card, CardState, Deck, User
from app.schemas.card import CardCreate, CardUpdate
from app.services import deck_service
from app.services.errors import NotFoundError


def get_card(db: Session, user: User, card_id: uuid.UUID) -> Card:
    """Carga una tarjeta comprobando que su mazo pertenece al usuario."""
    card = db.scalars(
        select(Card).join(Deck, Deck.id == Card.deck_id).where(
            Card.id == card_id, Deck.user_id == user.id
        )
    ).one_or_none()
    if card is None:
        raise NotFoundError(f"No existe la tarjeta {card_id}")
    return card


def list_cards(
    db: Session,
    user: User,
    deck_id: uuid.UUID,
    *,
    search: str | None = None,
    state: CardState | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[Card], int]:
    deck_service.get_deck(db, user, deck_id)  # valida propiedad

    filters = [Card.deck_id == deck_id]
    if state is not None:
        filters.append(Card.state == state)
    if search:
        pattern = f"%{search}%"
        filters.append(Card.front.ilike(pattern) | Card.back.ilike(pattern))

    total = db.scalar(select(func.count()).select_from(Card).where(*filters)) or 0
    items = list(
        db.scalars(
            select(Card)
            .where(*filters)
            .order_by(Card.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
    )
    return items, total


def create_card(db: Session, user: User, deck_id: uuid.UUID, payload: CardCreate) -> Card:
    deck_service.get_deck(db, user, deck_id)
    card = Card(deck_id=deck_id, due_at=utc_now(), **payload.model_dump())
    db.add(card)
    db.commit()
    db.refresh(card)
    return card


def create_cards_bulk(
    db: Session, user: User, deck_id: uuid.UUID, payloads: list[CardCreate]
) -> list[Card]:
    deck_service.get_deck(db, user, deck_id)
    now = utc_now()
    cards = [Card(deck_id=deck_id, due_at=now, **p.model_dump()) for p in payloads]
    db.add_all(cards)
    db.commit()
    for card in cards:
        db.refresh(card)
    return cards


def update_card(db: Session, user: User, card_id: uuid.UUID, payload: CardUpdate) -> Card:
    card = get_card(db, user, card_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(card, field, value)
    db.commit()
    db.refresh(card)
    return card


def delete_card(db: Session, user: User, card_id: uuid.UUID) -> None:
    card = get_card(db, user, card_id)
    db.delete(card)
    db.commit()


def reset_card(db: Session, user: User, card_id: uuid.UUID) -> Card:
    """Devuelve la tarjeta al estado `new` conservando su histórico de repasos."""
    card = get_card(db, user, card_id)
    card.state = CardState.NEW
    card.interval_days = 0.0
    card.ease_factor = 2.5
    card.repetitions = 0
    card.learning_step = 0
    card.due_at = utc_now()
    db.commit()
    db.refresh(card)
    return card
