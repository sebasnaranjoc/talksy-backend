"""Errores de dominio. Los routers los traducen a respuestas HTTP (ver app/main.py)."""


class DomainError(Exception):
    """Base de los errores de negocio."""

    status_code = 400

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class NotFoundError(DomainError):
    status_code = 404


class ConflictError(DomainError):
    status_code = 409
