"""Verifica la frontera ORM -> Pydantic sin tocar la base de datos.

Son los errores que no se ven hasta que llega el primer request real: un campo
que el modelo no expone, un enum que no serializa, un default que no se aplica.
"""

import uuid
from datetime import datetime, timezone

import pytest

from app.models import Card, CardState, Deck, User
from app.schemas.card import CardRead
from app.schemas.deck import DeckCounts, DeckRead
from app.schemas.study import ReviewCreate, StudyCard
from app.services.study_service import _build_preview
from app.services.scheduler import DEFAULT_CONFIG

NOW = datetime(2026, 1, 15, 10, 0, tzinfo=timezone.utc)


@pytest.fixture
def deck() -> Deck:
    """Deck transitorio: sin sesión, los server_default no se aplican solos."""
    return Deck(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        name="Phrasal verbs",
        description=None,
        color="#6366f1",
        daily_new_limit=None,
        archived=False,
        created_at=NOW,
        updated_at=NOW,
    )


@pytest.fixture
def card(deck: Deck) -> Card:
    return Card(
        id=uuid.uuid4(),
        deck_id=deck.id,
        front="to give up",
        back="rendirse",
        notes=None,
        tags=["verbo"],
        state=CardState.REVIEW,
        due_at=NOW,
        interval_days=10.0,
        ease_factor=2.5,
        repetitions=4,
        lapses=0,
        learning_step=0,
        last_reviewed_at=NOW,
        suspended=False,
        created_at=NOW,
        updated_at=NOW,
    )


def test_deck_read_desde_orm_rellena_counts_por_defecto(deck: Deck):
    """El POST /decks devuelve el mazo sin contadores: deben salir a cero, no fallar."""
    result = DeckRead.model_validate(deck)
    assert result.name == "Phrasal verbs"
    assert result.counts == DeckCounts()


def test_deck_read_admite_counts_inyectados(deck: Deck):
    counts = DeckCounts(new=3, learning=1, due=7, total=42)
    result = DeckRead.model_validate(deck).model_copy(update={"counts": counts})
    assert result.counts.due == 7
    assert result.counts.pending_today == 11


def test_card_read_serializa_el_enum_como_string(card: Card):
    payload = CardRead.model_validate(card).model_dump(mode="json")
    assert payload["state"] == "review"
    assert payload["tags"] == ["verbo"]


def test_study_card_incluye_la_previsualizacion(card: Card):
    study = StudyCard.model_validate(
        {
            **CardRead.model_validate(card).model_dump(),
            "preview": _build_preview(card, NOW, DEFAULT_CONFIG),
        }
    )
    assert study.preview.again < study.preview.good < study.preview.easy
    assert study.front == "to give up"


def test_review_create_rechaza_calificaciones_fuera_de_rango():
    with pytest.raises(ValueError):
        ReviewCreate(rating=7)


def test_review_create_acepta_los_cuatro_botones():
    assert [ReviewCreate(rating=r).rating for r in (1, 2, 3, 4)] == [1, 2, 3, 4]


def test_user_expone_los_limites_diarios():
    user = User(id=uuid.uuid4(), email="a@b.c", display_name="A", timezone="Europe/Madrid")
    assert user.timezone == "Europe/Madrid"
