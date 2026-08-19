"""Lectura de la configuración desde un .env.

Este archivo existe por un fallo real: la aplicación funcionó durante todo el
desarrollo con los valores por defecto, así que el camino "hay un .env en
disco" no se ejecutaba nunca. La primera vez que apareció uno, arrancar el
servidor petó con un JSONDecodeError.

No toca la base de datos: solo construye `Settings` sobre archivos temporales.
"""

from app.core.config import Settings


def write_env(tmp_path, body: str) -> str:
    env = tmp_path / ".env"
    env.write_text(body, encoding="utf-8")
    return str(env)


def test_cors_origins_acepta_lista_separada_por_comas(tmp_path):
    """La regresión: pydantic-settings intentaba parsear el valor como JSON.

    Un campo declarado `list[str]` se considera "complejo" y se decodifica con
    json.loads *antes* de llamar a los validadores, así que `http://a,http://b`
    reventaba y `_split_origins` no llegaba a ejecutarse. Lo arregla la
    anotación `NoDecode` en config.py.
    """
    settings = Settings(_env_file=write_env(tmp_path, "CORS_ORIGINS=http://a.test,http://b.test\n"))

    assert settings.cors_origins == ["http://a.test", "http://b.test"]


def test_cors_origins_ignora_espacios_y_entradas_vacias(tmp_path):
    settings = Settings(_env_file=write_env(tmp_path, "CORS_ORIGINS= http://a.test , ,http://b.test \n"))

    assert settings.cors_origins == ["http://a.test", "http://b.test"]


def test_cors_origins_admite_un_solo_origen(tmp_path):
    settings = Settings(_env_file=write_env(tmp_path, "CORS_ORIGINS=http://solo.test\n"))

    assert settings.cors_origins == ["http://solo.test"]


def test_sin_env_se_usan_los_valores_por_defecto(tmp_path):
    """El modo en que corría la app antes de que existiera ningún .env."""
    settings = Settings(_env_file=write_env(tmp_path, ""))

    assert settings.cors_origins == ["http://localhost:4200"]
    assert settings.default_user_email == "demo@talksy.dev"
    assert settings.api_prefix == "/api/v1"


def test_el_env_pisa_los_valores_por_defecto(tmp_path):
    body = (
        "DATABASE_URL=postgresql+psycopg://u:p@db:5432/otra\n"
        "DEFAULT_USER_EMAIL=otro@talksy.dev\n"
        "SQL_ECHO=true\n"
    )
    settings = Settings(_env_file=write_env(tmp_path, body))

    assert settings.database_url.endswith("/otra")
    assert settings.default_user_email == "otro@talksy.dev"
    assert settings.sql_echo is True


def test_una_lista_en_json_tambien_vale(tmp_path):
    """Formato alternativo: con NoDecode ya no lo decodifica pydantic, así que
    el validador lo trataría como una cadena con comas. Se documenta el
    comportamiento real para que nadie escriba JSON en el .env esperando otra
    cosa."""
    settings = Settings(_env_file=write_env(tmp_path, 'CORS_ORIGINS=["http://a.test"]\n'))

    assert settings.cors_origins == ['["http://a.test"]']
