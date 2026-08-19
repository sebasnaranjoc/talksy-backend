"""Estadísticas: repasos, racha y retención.

Todas las agregaciones parten de `review_logs`, que es inmutable, así que el
resultado no depende del estado actual de las tarjetas.
"""

import uuid
from datetime import date, datetime, timedelta

from sqlalchemy import Select, case, func, select
from sqlalchemy.orm import Session

from app.core.time import day_bounds, day_bounds_for_date, local_date, utc_now
from app.models import Card, CardState, Deck, Rating, ReviewLog, User
from app.schemas.stats import DailyPoint, StatsSummary

#: Umbral clásico de Anki para considerar una tarjeta "madura".
MATURE_INTERVAL_DAYS = 21.0


def _scoped(stmt: Select, user: User, deck_id: uuid.UUID | None) -> Select:
    """Restringe una consulta sobre review_logs al usuario y, opcionalmente, a un mazo."""
    stmt = stmt.where(ReviewLog.user_id == user.id)
    if deck_id is not None:
        stmt = stmt.join(Card, Card.id == ReviewLog.card_id).where(Card.deck_id == deck_id)
    return stmt


def _local_day(user: User):
    """Expresión SQL que convierte `reviewed_at` (UTC) al día natural del usuario."""
    return func.date(func.timezone(user.timezone, ReviewLog.reviewed_at))


def _daily_series(
    db: Session, user: User, deck_id: uuid.UUID | None, since: datetime
) -> list[DailyPoint]:
    day = _local_day(user).label("day")
    correct = func.sum(case((ReviewLog.rating > Rating.AGAIN, 1), else_=0)).label("correct")

    stmt = _scoped(
        select(day, func.count().label("reviews"), correct).select_from(ReviewLog),
        user,
        deck_id,
    ).where(ReviewLog.reviewed_at >= since)

    rows = db.execute(stmt.group_by(day).order_by(day)).all()
    return [
        DailyPoint(day=row.day, reviews=row.reviews, correct=int(row.correct or 0)) for row in rows
    ]


def _active_days(db: Session, user: User, deck_id: uuid.UUID | None) -> set[date]:
    """Todos los días (zona del usuario) con al menos un repaso.

    Sin ventana temporal: la racha máxima histórica no puede recortarse a 30 días.
    """
    stmt = _scoped(select(_local_day(user)).select_from(ReviewLog), user, deck_id).distinct()
    return {row[0] for row in db.execute(stmt).all()}


def _streaks(active_days: set[date], today: date) -> tuple[int, int]:
    """Racha actual y máxima a partir de los días con actividad.

    La racha actual admite que hoy todavía no se haya estudiado: en ese caso
    cuenta desde ayer, para no romperse a media mañana.
    """
    if not active_days:
        return 0, 0

    current = 0
    cursor = today if today in active_days else today - timedelta(days=1)
    while cursor in active_days:
        current += 1
        cursor -= timedelta(days=1)

    longest = 0
    run = 0
    previous: date | None = None
    for day in sorted(active_days):
        run = run + 1 if previous is not None and day - previous == timedelta(days=1) else 1
        longest = max(longest, run)
        previous = day

    return current, longest


def summary(
    db: Session,
    user: User,
    *,
    deck_id: uuid.UUID | None = None,
    window_days: int = 30,
) -> StatsSummary:
    now = utc_now()
    today = local_date(now, user.timezone)
    window_start, _ = day_bounds_for_date(today - timedelta(days=window_days - 1), user.timezone)
    today_start, today_end = day_bounds(now, user.timezone)

    def _count(*filters) -> int:
        stmt = _scoped(select(func.count()).select_from(ReviewLog), user, deck_id)
        return db.scalar(stmt.where(*filters)) or 0

    reviews_today = _count(ReviewLog.reviewed_at >= today_start, ReviewLog.reviewed_at < today_end)
    reviews_window = _count(ReviewLog.reviewed_at >= window_start)

    def _retention(*extra: object) -> float:
        """Aciertos / total en la ventana. Un repaso acierta si no fue `Again`."""
        total = _count(ReviewLog.reviewed_at >= window_start, *extra)
        if total == 0:
            return 0.0
        hits = _count(
            ReviewLog.reviewed_at >= window_start, ReviewLog.rating > Rating.AGAIN, *extra
        )
        return round(hits / total, 4)

    # Solo cuentan los repasos de tarjetas ya maduradas: incluir el aprendizaje
    # inicial hundiría la retención sin aportar información.
    is_review = ReviewLog.state_before == CardState.REVIEW
    retention = _retention(is_review)
    mature_retention = _retention(is_review, ReviewLog.interval_before >= MATURE_INTERVAL_DAYS)

    current_streak, longest_streak = _streaks(_active_days(db, user, deck_id), today)

    card_stmt = (
        select(Card.state, func.count())
        .join(Deck, Deck.id == Card.deck_id)
        .where(Deck.user_id == user.id)
    )
    if deck_id is not None:
        card_stmt = card_stmt.where(Card.deck_id == deck_id)
    by_state = {
        state.value: count for state, count in db.execute(card_stmt.group_by(Card.state)).all()
    }

    return StatsSummary(
        reviews_today=reviews_today,
        reviews_last_30_days=reviews_window,
        current_streak=current_streak,
        longest_streak=longest_streak,
        retention_30d=retention,
        mature_retention_30d=mature_retention,
        total_cards=sum(by_state.values()),
        cards_by_state=by_state,
        daily=_daily_series(db, user, deck_id, window_start),
    )
