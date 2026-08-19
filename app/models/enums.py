from enum import IntEnum, StrEnum


class CardState(StrEnum):
    """Ciclo de vida de una tarjeta dentro del algoritmo de repetición espaciada."""

    NEW = "new"
    LEARNING = "learning"
    REVIEW = "review"
    RELEARNING = "relearning"


class Rating(IntEnum):
    """Calificación que da el usuario al revelar el reverso."""

    AGAIN = 1
    HARD = 2
    GOOD = 3
    EASY = 4

    @property
    def sm2_quality(self) -> int:
        """Equivalencia con la escala 0-5 del SM-2 original."""
        return {Rating.AGAIN: 0, Rating.HARD: 3, Rating.GOOD: 4, Rating.EASY: 5}[self]
