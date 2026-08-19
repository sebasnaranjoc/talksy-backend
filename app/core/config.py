from functools import lru_cache
from typing import Annotated

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración de la aplicación, leída de variables de entorno / .env."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Talksy API"
    api_prefix: str = "/api/v1"

    database_url: str = "postgresql+psycopg://talksy:talksy@localhost:5432/talksy"
    sql_echo: bool = False

    # `NoDecode` es imprescindible aquí: sin él, pydantic-settings ve un campo
    # de tipo lista y trata de parsear el valor del .env como JSON *antes* de
    # llamar a los validadores. `CORS_ORIGINS=http://a,http://b` reventaría en
    # json.loads y el validador de abajo no llegaría a ejecutarse nunca.
    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:4200"],
    )

    # Modo single-user mientras no haya login. Ver app/deps.py.
    default_user_email: str = "demo@talksy.dev"

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_origins(cls, value: object) -> object:
        """Permite definir CORS_ORIGINS como lista separada por comas."""
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
