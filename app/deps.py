"""Dependencias compartidas por los routers."""

import uuid
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.models import User

DbSession = Annotated[Session, Depends(get_db)]


def get_current_user(
    db: DbSession,
    x_user_id: Annotated[uuid.UUID | None, Header(alias="X-User-Id")] = None,
) -> User:
    """Resuelve el usuario de la petición.

    Modo single-user: si no llega la cabecera `X-User-Id` se usa el usuario
    sembrado en `sql/02_seed.sql` (`DEFAULT_USER_EMAIL`).

    ── Punto de extensión ──────────────────────────────────────────────────
    Cuando añadas autenticación real, esta es la única función que cambia:
    lee el `Authorization: Bearer <jwt>`, valida la firma y busca el usuario
    por el `sub` del token. Ni los routers ni los servicios se enteran.
    """
    if x_user_id is not None:
        user = db.get(User, x_user_id)
    else:
        user = db.scalars(select(User).where(User.email == settings.default_user_email)).first()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=(
                "No se pudo resolver el usuario. ¿Ejecutaste sql/02_seed.sql "
                f"para crear {settings.default_user_email}?"
            ),
        )
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
