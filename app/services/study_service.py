"""Orquesta la cola de repaso y la aplicación de una calificación.

Es la capa que traduce entre el mundo persistente (modelos SQLAlchemy) y el
algoritmo puro de `app.services.scheduler`.
"""

import random
import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.time import utc_now
from app.models import Card, CardState, Deck, Rating, ReviewLog, User
from app.schemas.card import CardRead
from app.schemas.deck import DeckCounts
from app.schemas.study import (
    ReviewCreate,
    ReviewIntervalPreview,
    ReviewResult,
    StudyCard,
    StudyQueue,
)
from app.services import card_service, deck_service
from app.services.scheduler import (
    DEFAULT_CONFIG,
    CardSchedule,
    SchedulerConfig,
    preview,
    review,
)

#: Generador compartido para la dispersión de intervalos. Un `random.Random()`
#: explícito (en vez del global de `random`) permite fijar la semilla en tests.
_RNG = random.Random()


def _to_schedule(card: Card) -> CardSchedule:
    return CardSchedule(
        state=card.state,
        interval_days=card.interval_days,
        ease_factor=card.ease_factor,
        repetitions=card.repetitions,
        lapses=card.lapses,
        learning_step=card.learning_step,
        due_at=card.due_at,
    )


def _apply_schedule(card: Card, schedule: CardSchedule, reviewed_at: datetime) -> None:
    card.state = schedule.state
    card.interval_days = schedule.interval_days
    card.ease_factor = schedule.ease_factor
    card.repetitions = schedule.repetitions
    card.lapses = schedule.lapses
    card.learning_step = schedule.learning_step
    card.due_at = schedule.due_at or reviewed_at
    card.last_reviewed_at = reviewed_at


def _build_preview(card: Card, now: datetime, config: SchedulerConfig) -> ReviewIntervalPreview:
    days = preview(_to_schedule(card), now, config)
    return ReviewIntervalPreview(
        again=days[Rating.AGAIN],
        hard=days[Rating.HARD],
        good=days[Rating.GOOD],
        easy=days[Rating.EASY],
    )


# --------------------------------------------------------------------------- #
# Cola de repaso
# --------------------------------------------------------------------------- #


def build_queue(
    db: Session,
    user: User,
    deck_id: uuid.UUID,
    *,
    limit: int = 100,
    config: SchedulerConfig = DEFAULT_CONFIG,
) -> StudyQueue:
    """Construye la cola de hoy: aprendizaje primero, luego repasos, luego nuevas.

    Los límites diarios (`daily_new_limit` del mazo o del usuario) se aplican
    contando desde `review_logs`, no desde el estado actual de las tarjetas.
    """
    deck = deck_service.get_deck(db, user, deck_id)
    now = utc_now()

    def _query(*filters, order_by, cap: int) -> list[Card]:
        if cap <= 0:
            return []
        return list(
            db.scalars(
                select(Card)
                .where(Card.deck_id == deck.id, Card.suspended.is_(False), *filters)
                .order_by(order_by)
                .limit(cap)
            )
        )

    # 1. Tarjetas en aprendizaje / reaprendizaje ya vencidas: máxima prioridad.
    learning = _query(
        Card.state.in_((CardState.LEARNING, CardState.RELEARNING)),
        Card.due_at <= now,
        order_by=Card.due_at.asc(),
        cap=limit,
    )

    # 2. Repasos vencidos, los más atrasados primero.
    review_cap = min(limit - len(learning), user.daily_review_limit)
    reviews = _query(
        Card.state == CardState.REVIEW,
        Card.due_at <= now,
        order_by=Card.due_at.asc(),
        cap=review_cap,
    )

    # 3. Tarjetas nuevas, hasta agotar el presupuesto diario del mazo.
    new_budget = max(
        0,
        deck_service.deck_new_limit(deck, user)
        - deck_service.new_cards_introduced_today(db, user, deck.id),
    )
    new_cards = _query(
        Card.state == CardState.NEW,
        order_by=Card.created_at.asc(),
        cap=min(limit - len(learning) - len(reviews), new_budget),
    )

    ordered = learning + reviews + new_cards

    return StudyQueue(
        deck_id=deck.id,
        deck_name=deck.name,
        cards=[_to_study_card(card, now, config) for card in ordered],
        counts=deck_service.count_deck_queue(db, user, deck),
        generated_at=now,
    )


def _to_study_card(card: Card, now: datetime, config: SchedulerConfig) -> StudyCard:
    """Serializa la tarjeta y le adjunta la previsualización de los cuatro botones."""
    return StudyCard.model_validate(
        {
            **CardRead.model_validate(card).model_dump(),
            "preview": _build_preview(card, now, config),
        }
    )


# --------------------------------------------------------------------------- #
# Registrar una calificación
# --------------------------------------------------------------------------- #


def grade_card(
    db: Session,
    user: User,
    card_id: uuid.UUID,
    payload: ReviewCreate,
    *,
    config: SchedulerConfig = DEFAULT_CONFIG,
) -> ReviewResult:
    """Aplica una calificación: reprograma la tarjeta y deja rastro en review_logs.

    Todo ocurre en una única transacción; si algo falla no se pierde el log ni
    queda la tarjeta reprogramada a medias.
    """
    card = card_service.get_card(db, user, card_id)
    now = utc_now()

    before = _to_schedule(card)
    after = review(before, payload.rating, now, config, rng=_RNG)

    db.add(
        ReviewLog(
            card_id=card.id,
            user_id=user.id,
            rating=int(payload.rating),
            state_before=before.state,
            state_after=after.state,
            interval_before=before.interval_days,
            interval_after=after.interval_days,
            ease_before=before.ease_factor,
            ease_after=after.ease_factor,
            due_at_after=after.due_at or now,
            elapsed_ms=payload.elapsed_ms,
            reviewed_at=now,
        )
    )
    _apply_schedule(card, after, now)

    db.commit()
    db.refresh(card)

    deck = db.get(Deck, card.deck_id)
    assert deck is not None
    return ReviewResult(
        card=card,
        remaining=deck_service.count_deck_queue(db, user, deck),
    )


def counts_for_all_decks(db: Session, user: User) -> dict[uuid.UUID, DeckCounts]:
    """Contadores de todos los mazos del usuario, para la pantalla de lista."""
    return {
        deck.id: deck_service.count_deck_queue(db, user, deck)
        for deck in deck_service.list_decks(db, user)
    }
