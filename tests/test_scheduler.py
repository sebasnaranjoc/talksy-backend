"""Tests del algoritmo de repetición espaciada.

No tocan la base de datos: `scheduler` es una función pura.
    pytest
"""

from datetime import datetime, timedelta, timezone

import pytest

from app.models.enums import CardState, Rating
from app.services.scheduler import (
    DEFAULT_CONFIG,
    MINUTE,
    CardSchedule,
    SchedulerConfig,
    preview,
    review,
)

NOW = datetime(2026, 1, 15, 10, 0, tzinfo=timezone.utc)


def days_until(schedule: CardSchedule) -> float:
    assert schedule.due_at is not None
    return (schedule.due_at - NOW).total_seconds() / 86400.0


# --------------------------------------------------------------------------- #
# Tarjetas nuevas y fase de aprendizaje
# --------------------------------------------------------------------------- #


def test_new_card_good_avanza_al_segundo_paso():
    result = review(CardSchedule(), Rating.GOOD, NOW)
    assert result.state is CardState.LEARNING
    assert result.learning_step == 1
    assert days_until(result) == pytest.approx(10 * MINUTE)


def test_new_card_good_dos_veces_se_gradua():
    first = review(CardSchedule(), Rating.GOOD, NOW)
    second = review(first, Rating.GOOD, NOW)
    assert second.state is CardState.REVIEW
    assert second.interval_days == DEFAULT_CONFIG.graduating_interval
    assert second.repetitions == 1


def test_new_card_easy_se_gradua_de_golpe():
    result = review(CardSchedule(), Rating.EASY, NOW)
    assert result.state is CardState.REVIEW
    assert result.interval_days == DEFAULT_CONFIG.easy_interval
    assert result.ease_factor == pytest.approx(2.6)  # +0.10 de SM-2


def test_again_en_aprendizaje_vuelve_al_primer_paso():
    advanced = review(CardSchedule(), Rating.GOOD, NOW)
    lapsed = review(advanced, Rating.AGAIN, NOW)
    assert lapsed.state is CardState.LEARNING
    assert lapsed.learning_step == 0
    assert days_until(lapsed) == pytest.approx(1 * MINUTE)


# --------------------------------------------------------------------------- #
# Estado review: el núcleo del SM-2
# --------------------------------------------------------------------------- #


@pytest.fixture
def mature() -> CardSchedule:
    return CardSchedule(
        state=CardState.REVIEW, interval_days=10.0, ease_factor=2.5, repetitions=4, due_at=NOW
    )


def test_good_multiplica_por_el_ease_factor(mature):
    result = review(mature, Rating.GOOD, NOW)
    assert result.interval_days == pytest.approx(25.0)  # 10 * 2.5
    assert result.ease_factor == pytest.approx(2.5)     # Good no mueve el EF
    assert result.repetitions == 5


def test_easy_aplica_el_bonus(mature):
    result = review(mature, Rating.EASY, NOW)
    assert result.interval_days == pytest.approx(10 * 2.5 * 1.3)
    assert result.ease_factor == pytest.approx(2.6)


def test_hard_avanza_poco_y_baja_el_ease(mature):
    result = review(mature, Rating.HARD, NOW)
    assert result.interval_days == pytest.approx(12.0)  # max(10*1.2, 10+1)
    assert result.ease_factor == pytest.approx(2.36)    # 2.5 - 0.14


def test_hard_siempre_avanza_al_menos_un_dia():
    card = CardSchedule(state=CardState.REVIEW, interval_days=1.0, ease_factor=2.5, due_at=NOW)
    result = review(card, Rating.HARD, NOW)
    assert result.interval_days == pytest.approx(2.0)  # max(1.2, 2.0)


def test_again_manda_a_relearning_y_registra_el_lapso(mature):
    result = review(mature, Rating.AGAIN, NOW)
    assert result.state is CardState.RELEARNING
    assert result.lapses == 1
    assert result.ease_factor == pytest.approx(1.7)      # 2.5 - 0.8
    assert result.interval_days == pytest.approx(5.0)    # 10 * lapse_factor
    assert days_until(result) == pytest.approx(10 * MINUTE)  # el vencimiento lo marca el paso


def test_relearning_good_devuelve_al_intervalo_post_lapso(mature):
    lapsed = review(mature, Rating.AGAIN, NOW)
    recovered = review(lapsed, Rating.GOOD, NOW)
    assert recovered.state is CardState.REVIEW
    assert recovered.interval_days == pytest.approx(5.0)


# --------------------------------------------------------------------------- #
# Invariantes
# --------------------------------------------------------------------------- #


def test_el_ease_factor_nunca_baja_de_1_3():
    card = CardSchedule(state=CardState.REVIEW, interval_days=5.0, ease_factor=1.35, due_at=NOW)
    for _ in range(10):
        card = review(card, Rating.AGAIN, NOW)
    assert card.ease_factor == pytest.approx(DEFAULT_CONFIG.minimum_ease)


def test_el_intervalo_respeta_el_maximo():
    config = SchedulerConfig(maximum_interval=100.0)
    card = CardSchedule(state=CardState.REVIEW, interval_days=90.0, ease_factor=2.5, due_at=NOW)
    result = review(card, Rating.EASY, NOW, config)
    assert result.interval_days == pytest.approx(100.0)


def test_review_no_muta_la_entrada(mature):
    snapshot = (mature.state, mature.interval_days, mature.ease_factor)
    review(mature, Rating.AGAIN, NOW)
    assert (mature.state, mature.interval_days, mature.ease_factor) == snapshot


def test_now_debe_ser_aware():
    with pytest.raises(ValueError, match="zona horaria"):
        review(CardSchedule(), Rating.GOOD, datetime(2026, 1, 15, 10, 0))


def test_preview_devuelve_los_cuatro_botones_en_orden_creciente(mature):
    result = preview(mature, NOW)
    assert set(result) == set(Rating)
    assert result[Rating.AGAIN] < result[Rating.HARD] < result[Rating.GOOD] < result[Rating.EASY]
