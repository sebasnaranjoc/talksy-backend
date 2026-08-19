"""Algoritmo de repetición espaciada (SM-2 con fase de aprendizaje tipo Anki).

Este módulo es **puro**: no conoce SQLAlchemy, ni FastAPI, ni el reloj del sistema.
Recibe el estado actual de una tarjeta y una calificación, y devuelve el estado
siguiente. Eso lo hace trivialmente testeable (ver tests/test_scheduler.py) y
permite cambiar de algoritmo (FSRS, SM-18...) tocando un solo archivo.

Modelo mental
-------------
Una tarjeta atraviesa cuatro estados:

    new ──good──> learning ──good──> review ──again──> relearning ──good──> review
                     ^                                     │
                     └──────────────── again ──────────────┘

* En `new` / `learning` el vencimiento lo marcan los *pasos de aprendizaje*
  (minutos), no el intervalo SM-2.
* `interval_days` solo es significativo en `review`; durante `relearning` guarda
  el intervalo con el que la tarjeta volverá a `review` al graduarse.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, replace
from datetime import datetime, timedelta

from app.models.enums import CardState, Rating

#: Un minuto expresado en días, para escribir los pasos de aprendizaje de forma legible.
MINUTE = 1.0 / 1440.0


@dataclass(frozen=True, slots=True)
class SchedulerConfig:
    """Parámetros del algoritmo. Inmutable: se pasa explícitamente a `review()`."""

    #: Pasos por los que pasa una tarjeta nueva antes de graduarse (en días).
    learning_steps: tuple[float, ...] = (1 * MINUTE, 10 * MINUTE)
    #: Pasos tras un fallo en una tarjeta ya madura.
    relearning_steps: tuple[float, ...] = (10 * MINUTE,)

    #: Intervalo al graduarse con "Good".
    graduating_interval: float = 1.0
    #: Intervalo al graduarse directamente con "Easy".
    easy_interval: float = 4.0

    starting_ease: float = 2.5
    minimum_ease: float = 1.3

    #: Multiplicadores aplicados en estado `review`.
    hard_factor: float = 1.2
    easy_bonus: float = 1.3
    #: Al fallar, el intervalo se multiplica por esto (new interval de Anki).
    lapse_factor: float = 0.5

    minimum_interval: float = 1.0
    maximum_interval: float = 365.0 * 5

    #: Dispersión aleatoria (±5 %) para evitar que las tarjetas se agrupen
    #: siempre en el mismo día. Solo se aplica a intervalos >= `fuzz_threshold`.
    fuzz_ratio: float = 0.05
    fuzz_threshold: float = 2.5


DEFAULT_CONFIG = SchedulerConfig()


@dataclass(frozen=True, slots=True)
class CardSchedule:
    """Fotografía del estado de programación de una tarjeta."""

    state: CardState = CardState.NEW
    interval_days: float = 0.0
    ease_factor: float = 2.5
    repetitions: int = 0
    lapses: int = 0
    learning_step: int = 0
    due_at: datetime | None = None


def _clamp_ease(ease: float, config: SchedulerConfig) -> float:
    return max(config.minimum_ease, ease)


def _apply_sm2_ease(ease: float, rating: Rating, config: SchedulerConfig) -> float:
    """Fórmula original de SM-2 sobre la escala de calidad 0-5.

        EF' = EF + (0.1 - (5 - q) * (0.08 + (5 - q) * 0.02))

    Con nuestro mapeo de botones: Easy +0.10, Good +0.00, Hard -0.14, Again -0.80.
    """
    q = rating.sm2_quality
    delta = 0.1 - (5 - q) * (0.08 + (5 - q) * 0.02)
    return _clamp_ease(ease + delta, config)


def _clamp_interval(interval: float, config: SchedulerConfig) -> float:
    return min(max(interval, config.minimum_interval), config.maximum_interval)


def _fuzz(interval: float, config: SchedulerConfig, rng: random.Random | None) -> float:
    """Añade ruido ±fuzz_ratio a intervalos largos. Sin `rng` es determinista."""
    if rng is None or interval < config.fuzz_threshold:
        return interval
    spread = interval * config.fuzz_ratio
    return min(interval + rng.uniform(-spread, spread), config.maximum_interval)


def _next_review_interval(
    current: CardSchedule, rating: Rating, config: SchedulerConfig
) -> float:
    """Nuevo intervalo para una tarjeta que ya está en `review` y no ha fallado."""
    interval = current.interval_days
    match rating:
        case Rating.HARD:
            # Al menos un día más que el anterior, para que "Hard" siempre avance.
            return max(interval * config.hard_factor, interval + 1.0)
        case Rating.GOOD:
            return interval * current.ease_factor
        case Rating.EASY:
            return interval * current.ease_factor * config.easy_bonus
        case _:  # pragma: no cover - AGAIN se trata antes de llegar aquí
            raise ValueError(f"Calificación inesperada en estado review: {rating!r}")


def review(
    current: CardSchedule,
    rating: Rating,
    now: datetime,
    config: SchedulerConfig = DEFAULT_CONFIG,
    rng: random.Random | None = None,
) -> CardSchedule:
    """Calcula la nueva programación de una tarjeta tras una calificación.

    Args:
        current: estado de programación antes del repaso.
        rating: botón pulsado por el usuario (Again / Hard / Good / Easy).
        now: instante del repaso (con tzinfo, normalmente UTC).
        config: parámetros del algoritmo.
        rng: generador para la dispersión aleatoria. `None` => sin dispersión.

    Returns:
        Un `CardSchedule` nuevo (el original no se muta).
    """
    if now.tzinfo is None:
        raise ValueError("`now` debe ser un datetime con zona horaria (aware).")

    ease = _apply_sm2_ease(current.ease_factor, rating, config)

    if current.state in (CardState.NEW, CardState.LEARNING):
        return _review_learning(current, rating, now, ease, config)
    if current.state is CardState.RELEARNING:
        return _review_relearning(current, rating, now, ease, config, rng)
    return _review_mature(current, rating, now, ease, config, rng)


def _graduate(
    current: CardSchedule,
    now: datetime,
    ease: float,
    interval: float,
    config: SchedulerConfig,
) -> CardSchedule:
    interval = _clamp_interval(interval, config)
    return replace(
        current,
        state=CardState.REVIEW,
        interval_days=interval,
        ease_factor=ease,
        repetitions=current.repetitions + 1,
        learning_step=0,
        due_at=now + timedelta(days=interval),
    )


def _review_learning(
    current: CardSchedule,
    rating: Rating,
    now: datetime,
    ease: float,
    config: SchedulerConfig,
) -> CardSchedule:
    """Tarjeta nueva o en aprendizaje: avanza, repite o se salta los pasos."""
    steps = config.learning_steps

    if rating is Rating.EASY:
        return _graduate(current, now, ease, config.easy_interval, config)

    if rating is Rating.AGAIN:
        step = 0
    elif rating is Rating.HARD:
        step = current.learning_step  # se queda en el mismo peldaño
    else:  # GOOD
        step = current.learning_step + 1
        if step >= len(steps):
            return _graduate(current, now, ease, config.graduating_interval, config)

    step = min(step, len(steps) - 1)
    return replace(
        current,
        state=CardState.LEARNING,
        ease_factor=ease,
        learning_step=step,
        due_at=now + timedelta(days=steps[step]),
    )


def _review_relearning(
    current: CardSchedule,
    rating: Rating,
    now: datetime,
    ease: float,
    config: SchedulerConfig,
    rng: random.Random | None,
) -> CardSchedule:
    """Tarjeta que falló y está reaprendiendo. `interval_days` ya es el post-lapso."""
    steps = config.relearning_steps

    if rating is Rating.EASY:
        interval = _fuzz(_clamp_interval(current.interval_days * config.easy_bonus, config), config, rng)
        return _graduate(current, now, ease, interval, config)

    if rating is Rating.AGAIN:
        step = 0
    elif rating is Rating.HARD:
        step = current.learning_step
    else:  # GOOD
        step = current.learning_step + 1
        if step >= len(steps):
            interval = _fuzz(_clamp_interval(current.interval_days, config), config, rng)
            return _graduate(current, now, ease, interval, config)

    step = min(step, len(steps) - 1)
    return replace(
        current,
        state=CardState.RELEARNING,
        ease_factor=ease,
        learning_step=step,
        due_at=now + timedelta(days=steps[step]),
    )


def _review_mature(
    current: CardSchedule,
    rating: Rating,
    now: datetime,
    ease: float,
    config: SchedulerConfig,
    rng: random.Random | None,
) -> CardSchedule:
    """Tarjeta en estado `review`: aquí vive el núcleo del SM-2."""
    if rating is Rating.AGAIN:
        # Lapso: guardamos el intervalo reducido y mandamos la tarjeta a relearning.
        post_lapse = _clamp_interval(current.interval_days * config.lapse_factor, config)
        return replace(
            current,
            state=CardState.RELEARNING,
            interval_days=post_lapse,
            ease_factor=ease,
            lapses=current.lapses + 1,
            learning_step=0,
            due_at=now + timedelta(days=config.relearning_steps[0]),
        )

    interval = _fuzz(_clamp_interval(_next_review_interval(current, rating, config), config), config, rng)
    return replace(
        current,
        state=CardState.REVIEW,
        interval_days=interval,
        ease_factor=ease,
        repetitions=current.repetitions + 1,
        learning_step=0,
        due_at=now + timedelta(days=interval),
    )


def preview(
    current: CardSchedule,
    now: datetime,
    config: SchedulerConfig = DEFAULT_CONFIG,
) -> dict[Rating, float]:
    """Días hasta el próximo repaso para cada botón.

    Lo consume el frontend para pintar "10 min / 1 d / 3 d / 5 d" bajo los botones.
    Sin dispersión aleatoria: es solo una estimación mostrada al usuario.
    """
    result: dict[Rating, float] = {}
    for rating in Rating:
        nxt = review(current, rating, now, config, rng=None)
        assert nxt.due_at is not None
        result[rating] = (nxt.due_at - now).total_seconds() / 86400.0
    return result
