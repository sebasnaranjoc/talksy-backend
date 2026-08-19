from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.core.config import settings
from app.core.database import engine
from app.routers import api_router
from app.services.errors import DomainError

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description=(
        "API de tarjetas de estudio con repetición espaciada (SM-2).\n\n"
        "Documentación interactiva en `/docs` (Swagger) y `/redoc`."
    ),
    openapi_tags=[
        {"name": "decks", "description": "CRUD de mazos y alta de tarjetas."},
        {"name": "cards", "description": "Operaciones sobre una tarjeta concreta."},
        {"name": "study", "description": "Cola de repaso del día y calificaciones."},
        {"name": "stats", "description": "Racha, retención y volumen de repasos."},
    ],
)

# ── CORS ────────────────────────────────────────────────────────────────────
# En desarrollo el frontend usa el proxy de Angular (mismo origen), así que
# CORS no llega a intervenir. Esto cubre el despliegue en dominios distintos.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Total-Count"],
)


@app.exception_handler(DomainError)
async def domain_error_handler(_: Request, exc: DomainError) -> JSONResponse:
    """Traduce los errores de negocio a respuestas HTTP sin ensuciar los servicios."""
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})


@app.get("/health", tags=["infra"], summary="Health check")
def health() -> dict[str, str]:
    """Comprueba que la API responde y que la conexión a Postgres está viva."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        db_status = "up"
    except Exception as exc:  # pragma: no cover - depende del entorno
        db_status = f"down: {exc.__class__.__name__}"
    return {"status": "ok", "database": db_status}


app.include_router(api_router, prefix=settings.api_prefix)
