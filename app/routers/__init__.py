from fastapi import APIRouter

from app.routers import cards, decks, stats, study

api_router = APIRouter()
api_router.include_router(decks.router)
api_router.include_router(cards.router)
api_router.include_router(study.router)
api_router.include_router(stats.router)

__all__ = ["api_router"]
