import uuid

from sqlalchemy import Select, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.time import day_bounds, utc_now
from app.models import Card, CardState, Deck, ReviewLog, User
from app.schemas.deck import DeckCounts, DeckCreate, DeckUpdate
from app.services.errors import ConflictError, NotFoundError


def _owned(user: User) -> Select[tuple[Deck]]:
    return select(Deck).where(Deck.user_id == user.id)


def get_deck(db: Session, user: User, deck_id: uuid.UUID) -> Deck:
    """Devuelve el mazo o lanza NotFoundError. Aplica siempre el filtro de propietario."""
    deck = db.scalars(_owned(user).where(Deck.id == deck_id)).one_or_none()
    if deck is None:
        raise NotFoundError(f"No existe el mazo {deck_id}")
    return deck


def list_decks(db: Session, user: User, *, include_archived: bool = False) -> list[Deck]:
    stmt = _owned(user).order_by(Deck.name)
    if not include_archived:
        stmt = stmt.where(Deck.archived.is_(False))
    return list(db.scalars(stmt))


def create_deck(db: Session, user: User, payload: DeckCreate) -> Deck:
    deck = Deck(user_id=user.id, **payload.model_dump())
    db.add(deck)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError(f"Ya tienes un mazo llamado {payload.name!r}") from exc
    db.refresh(deck)
    return deck


def update_deck(db: Session, user: User, deck_id: uuid.UUID, payload: DeckUpdate) -> Deck:
    deck = get_deck(db, user, deck_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(deck, field, value)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError("Ya tienes un mazo con ese nombre") from exc
    db.refresh(deck)
    return deck


def delete_deck(db: Session, user: User, deck_id: uuid.UUID) -> None:
    """Borrado en cascada: se llevan por delante las tarjetas y sus review_logs."""
    deck = get_deck(db, user, deck_id)
    db.delete(deck)
    db.commit()


# --------------------------------------------------------------------------- #
# Contadores de la cola de hoy
# --------------------------------------------------------------------------- #


def new_cards_introduced_today(db: Session, user: User, deck_id: uuid.UUID) -> int:
    """Tarjetas nuevas que ya se han empezado hoy en este mazo.

    Se calcula desde review_logs (no desde cards) porque es el único registro
    fiable de *cuándo* una tarjeta dejó de ser nueva.
    """
    start, end = day_bounds(utc_now(), user.timezone)
    stmt = (
        select(func.count())
        .select_from(ReviewLog)
        .join(Card, Card.id == ReviewLog.card_id)
        .where(
            ReviewLog.user_id == user.id,
            Card.deck_id == deck_id,
            ReviewLog.state_before == CardState.NEW,
            ReviewLog.reviewed_at >= start,
            ReviewLog.reviewed_at < end,
        )
    )
    return db.scalar(stmt) or 0


def deck_new_limit(deck: Deck, user: User) -> int:
    return deck.daily_new_limit if deck.daily_new_limit is not None else user.daily_new_limit


def count_deck_queue(db: Session, user: User, deck: Deck) -> DeckCounts:
    """Contadores de la cola de hoy para un mazo, ya recortados por los límites diarios."""
    now = utc_now()

    rows = db.execute(
        select(Card.state, func.count())
        .where(Card.deck_id == deck.id, Card.suspended.is_(False))
        .group_by(Card.state)
    ).all()
    by_state = {state: count for state, count in rows}

    total = db.scalar(select(func.count()).select_from(Card).where(Card.deck_id == deck.id)) or 0

    due_stmt = (
        select(Card.state, func.count())
        .where(
            Card.deck_id == deck.id,
            Card.suspended.is_(False),
            Card.state != CardState.NEW,
            Card.due_at <= now,
        )
        .group_by(Card.state)
    )
    due_rows = {state: count for state, count in db.execute(due_stmt).all()}

    learning = due_rows.get(CardState.LEARNING, 0) + due_rows.get(CardState.RELEARNING, 0)
    due = due_rows.get(CardState.REVIEW, 0)

    remaining_new_budget = max(
        0, deck_new_limit(deck, user) - new_cards_introduced_today(db, user, deck.id)
    )
    new = min(by_state.get(CardState.NEW, 0), remaining_new_budget)

    return DeckCounts(new=new, learning=learning, due=due, total=total)
