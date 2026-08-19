# talksy-backend

API de tarjetas de estudio con repetición espaciada (SM-2). FastAPI + SQLAlchemy 2 + PostgreSQL.

## Puesta en marcha

### 1. Base de datos

Los scripts están en `sql/` y se lanzan a mano. En Windows, `psql` suele estar en
`C:\Program Files\PostgreSQL\16\bin\psql.exe`.

```powershell
$psql = "C:\Program Files\PostgreSQL\16\bin\psql.exe"

# Crea el rol `talksy` y la base `talksy` (como superusuario)
& $psql -U postgres -d postgres -f sql/00_database.sql

# Tablas, índices y constraints
& $psql -U talksy -d talksy -f sql/01_schema.sql

# Usuario demo + dos mazos de ejemplo (opcional pero recomendado:
# el modo single-user necesita que exista demo@talksy.dev)
& $psql -U talksy -d talksy -f sql/02_seed.sql
```

Los tres scripts son idempotentes: se pueden relanzar sin romper nada.

### 2. Entorno Python

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
Copy-Item .env.example .env      # ajusta DATABASE_URL si hace falta
```

### 3. Arrancar

```powershell
uvicorn app.main:app --reload --port 8000
```

- Swagger: <http://localhost:8000/docs>
- ReDoc: <http://localhost:8000/redoc>
- Health: <http://localhost:8000/health> (incluye el estado de la conexión a Postgres)

### 4. Tests

```powershell
pytest
```

Los tests de `tests/test_scheduler.py` no necesitan base de datos: el algoritmo
es una función pura.

## Estructura

```
app/
├── main.py                  # FastAPI, CORS, manejador de errores de dominio
├── deps.py                  # get_db / get_current_user  <- punto de extensión de auth
├── core/
│   ├── config.py            # Settings (pydantic-settings, lee .env)
│   ├── database.py          # engine + SessionLocal + dependencia get_db
│   └── time.py              # UTC vs. "día natural" del usuario
├── models/                  # SQLAlchemy 2.0 (Mapped / mapped_column)
│   ├── enums.py             # CardState, Rating
│   ├── user.py  deck.py  card.py  review_log.py
├── schemas/                 # Pydantic v2: contratos de entrada y salida
│   ├── deck.py  card.py  study.py  stats.py
├── routers/                 # HTTP: rutas, códigos de estado, documentación
│   ├── decks.py  cards.py  study.py  stats.py
└── services/                # Lógica de negocio, sin dependencias de FastAPI
    ├── scheduler.py         # ALGORITMO SM-2 (puro, sin BD)
    ├── deck_service.py  card_service.py  study_service.py  stats_service.py
    └── errors.py            # DomainError -> HTTP
sql/
├── 00_database.sql          # rol + base de datos
├── 01_schema.sql            # tablas, índices, constraints, triggers
└── 02_seed.sql              # usuario demo y mazos de ejemplo
```

La regla que ordena todo: **los routers no saben SQL y los servicios no saben HTTP.**
`scheduler.py` no sabe ni una cosa ni la otra, lo que permite testearlo con
`datetime` fijos y cambiar de algoritmo (p. ej. a FSRS) tocando un solo archivo.

## Autenticación

Ahora mismo funciona en **modo single-user**: `get_current_user` (en `app/deps.py`)
devuelve el usuario cuyo email es `DEFAULT_USER_EMAIL`, y acepta una cabecera
opcional `X-User-Id` para probar con otros usuarios.

La tabla `users` y las claves ajenas ya están montadas para multiusuario. Para
añadir login real solo cambia esa función: lee `Authorization: Bearer <jwt>`,
valida la firma y busca el usuario por el `sub`. Routers y servicios no cambian.

## Endpoints

| Método | Ruta | Qué hace |
| --- | --- | --- |
| GET | `/api/v1/decks` | Mazos del usuario con contadores de hoy |
| POST | `/api/v1/decks` | Crear mazo |
| GET | `/api/v1/decks/{id}` | Detalle |
| PATCH | `/api/v1/decks/{id}` | Actualización parcial |
| DELETE | `/api/v1/decks/{id}` | Borrado en cascada |
| GET | `/api/v1/decks/{id}/cards` | Tarjetas paginadas (`search`, `state`, `limit`, `offset`) |
| POST | `/api/v1/decks/{id}/cards` | Crear tarjeta |
| POST | `/api/v1/decks/{id}/cards/bulk` | Alta masiva (hasta 500) |
| GET | `/api/v1/cards/{id}` | Detalle de tarjeta |
| PATCH | `/api/v1/cards/{id}` | Editar contenido (no toca la programación) |
| DELETE | `/api/v1/cards/{id}` | Eliminar |
| POST | `/api/v1/cards/{id}/reset` | Devolver a `new` conservando el histórico |
| GET | `/api/v1/study/decks/{id}/queue` | **Cola de repaso de hoy** |
| POST | `/api/v1/study/cards/{id}/review` | **Registrar calificación** |
| GET | `/api/v1/stats/summary` | Racha, retención, repasos, reparto por estado |

## El algoritmo

Ver `app/services/scheduler.py`. Es SM-2 con una fase de aprendizaje al estilo Anki:

```
new ──good──> learning ──good──> review ──again──> relearning ──good──> review
                 ^                                      │
                 └───────────────── again ──────────────┘
```

- Botones: `Again(1)` `Hard(2)` `Good(3)` `Easy(4)`, mapeados a la escala 0-5 del
  SM-2 original como 0 / 3 / 4 / 5.
- El *ease factor* se actualiza con la fórmula clásica
  `EF' = EF + (0.1 - (5-q)(0.08 + (5-q)0.02))`, con suelo en 1.3.
- En `review`: Hard = `max(ivl*1.2, ivl+1)`, Good = `ivl*EF`, Easy = `ivl*EF*1.3`.
- Al fallar (`Again`) el intervalo se reduce a la mitad y la tarjeta pasa por
  `relearning` antes de volver a contar.
- Los intervalos largos llevan una dispersión aleatoria de ±5 % para que las
  tarjetas no se acumulen todas el mismo día.

Todos los parámetros viven en `SchedulerConfig` y se pueden cambiar sin tocar la lógica.
