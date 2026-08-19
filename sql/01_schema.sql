-- =============================================================================
--  Talksy — esquema de base de datos (PostgreSQL 13+)
-- =============================================================================
--  Ejecutar con:
--      psql -U postgres -f sql/00_database.sql      (crea rol + base de datos)
--      psql -U talksy -d talksy -f sql/01_schema.sql
--      psql -U talksy -d talksy -f sql/02_seed.sql
--
--  Es idempotente: se puede volver a lanzar sin romper nada.
-- =============================================================================

BEGIN;

-- gen_random_uuid() es nativo desde PostgreSQL 13. En versiones anteriores vive
-- en pgcrypto, y CREATE EXTENSION exige superusuario: por eso solo se intenta
-- si la función no existe ya, y el error se traduce a un mensaje accionable.
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_proc WHERE proname = 'gen_random_uuid') THEN
        EXECUTE 'CREATE EXTENSION IF NOT EXISTS pgcrypto';
    END IF;
EXCEPTION
    WHEN insufficient_privilege THEN
        RAISE EXCEPTION
            'Falta gen_random_uuid(). Ejecuta como superusuario en esta base: CREATE EXTENSION pgcrypto;';
END
$$;

-- -----------------------------------------------------------------------------
--  users
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id                 UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    email              VARCHAR(255) NOT NULL,
    display_name       VARCHAR(100) NOT NULL,
    hashed_password    VARCHAR(255),
    -- Zona horaria IANA: define dónde empieza "hoy" para la cola y la racha.
    timezone           VARCHAR(64)  NOT NULL DEFAULT 'UTC',
    daily_new_limit    INTEGER      NOT NULL DEFAULT 20,
    daily_review_limit INTEGER      NOT NULL DEFAULT 200,
    created_at         TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at         TIMESTAMPTZ  NOT NULL DEFAULT now(),

    CONSTRAINT uq_users_email        UNIQUE (email),
    CONSTRAINT ck_users_limits_range CHECK (daily_new_limit >= 0 AND daily_review_limit >= 0)
);

CREATE INDEX IF NOT EXISTS ix_users_email ON users (email);

-- -----------------------------------------------------------------------------
--  decks
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS decks (
    id              UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID         NOT NULL,
    name            VARCHAR(120) NOT NULL,
    description     TEXT,
    color           VARCHAR(9),
    -- NULL => hereda users.daily_new_limit
    daily_new_limit INTEGER,
    archived        BOOLEAN      NOT NULL DEFAULT false,
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ  NOT NULL DEFAULT now(),

    CONSTRAINT fk_decks_user_id     FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    CONSTRAINT uq_decks_user_id_name UNIQUE (user_id, name),
    CONSTRAINT ck_decks_new_limit    CHECK (daily_new_limit IS NULL OR daily_new_limit >= 0)
);

CREATE INDEX IF NOT EXISTS ix_decks_user_id ON decks (user_id);

-- -----------------------------------------------------------------------------
--  cards
-- -----------------------------------------------------------------------------
--  Campos del algoritmo:
--    state         -> fase dentro del ciclo SM-2
--    due_at        -> cuándo vuelve a aparecer (fuente de verdad del calendario)
--    interval_days -> espaciado en días; solo significativo en state='review'.
--                     En 'relearning' guarda el intervalo con el que volverá.
--    ease_factor   -> EF del SM-2, mínimo 1.3
--    learning_step -> índice dentro de los pasos de aprendizaje
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS cards (
    id               UUID             PRIMARY KEY DEFAULT gen_random_uuid(),
    deck_id          UUID             NOT NULL,

    front            TEXT             NOT NULL,
    back             TEXT             NOT NULL,
    notes            TEXT,
    tags             TEXT[]           NOT NULL DEFAULT '{}'::text[],

    state            VARCHAR(16)      NOT NULL DEFAULT 'new',
    due_at           TIMESTAMPTZ      NOT NULL DEFAULT now(),
    interval_days    DOUBLE PRECISION NOT NULL DEFAULT 0,
    ease_factor      DOUBLE PRECISION NOT NULL DEFAULT 2.5,
    repetitions      INTEGER          NOT NULL DEFAULT 0,
    lapses           INTEGER          NOT NULL DEFAULT 0,
    learning_step    INTEGER          NOT NULL DEFAULT 0,

    last_reviewed_at TIMESTAMPTZ,
    suspended        BOOLEAN          NOT NULL DEFAULT false,
    created_at       TIMESTAMPTZ      NOT NULL DEFAULT now(),
    updated_at       TIMESTAMPTZ      NOT NULL DEFAULT now(),

    CONSTRAINT fk_cards_deck_id    FOREIGN KEY (deck_id) REFERENCES decks (id) ON DELETE CASCADE,
    CONSTRAINT ck_cards_state      CHECK (state IN ('new', 'learning', 'review', 'relearning')),
    CONSTRAINT ck_cards_ease       CHECK (ease_factor >= 1.3),
    CONSTRAINT ck_cards_interval   CHECK (interval_days >= 0),
    CONSTRAINT ck_cards_counters   CHECK (repetitions >= 0 AND lapses >= 0 AND learning_step >= 0),
    CONSTRAINT ck_cards_front_back CHECK (length(btrim(front)) > 0 AND length(btrim(back)) > 0)
);

-- Índice que sirve la cola de repaso: "tarjetas de este mazo vencidas".
CREATE INDEX IF NOT EXISTS ix_cards_deck_id_due_at ON cards (deck_id, due_at);
CREATE INDEX IF NOT EXISTS ix_cards_deck_id_state  ON cards (deck_id, state);
-- Búsqueda por etiquetas.
CREATE INDEX IF NOT EXISTS ix_cards_tags           ON cards USING gin (tags);

-- -----------------------------------------------------------------------------
--  review_logs
-- -----------------------------------------------------------------------------
--  Histórico inmutable: nunca se actualiza, solo se inserta. Es la fuente de
--  verdad de las estadísticas (racha, retención) y del límite diario de nuevas.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS review_logs (
    id              BIGSERIAL        PRIMARY KEY,
    card_id         UUID             NOT NULL,
    user_id         UUID             NOT NULL,

    rating          SMALLINT         NOT NULL,   -- 1=Again 2=Hard 3=Good 4=Easy

    state_before    VARCHAR(16)      NOT NULL,
    state_after     VARCHAR(16)      NOT NULL,
    interval_before DOUBLE PRECISION NOT NULL,
    interval_after  DOUBLE PRECISION NOT NULL,
    ease_before     DOUBLE PRECISION NOT NULL,
    ease_after      DOUBLE PRECISION NOT NULL,
    due_at_after    TIMESTAMPTZ      NOT NULL,

    elapsed_ms      INTEGER,
    reviewed_at     TIMESTAMPTZ      NOT NULL DEFAULT now(),

    CONSTRAINT fk_review_logs_card_id FOREIGN KEY (card_id) REFERENCES cards (id) ON DELETE CASCADE,
    CONSTRAINT fk_review_logs_user_id FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    CONSTRAINT ck_review_logs_rating_range CHECK (rating BETWEEN 1 AND 4),
    CONSTRAINT ck_review_logs_states CHECK (
        state_before IN ('new', 'learning', 'review', 'relearning')
        AND state_after IN ('new', 'learning', 'review', 'relearning')
    )
);

CREATE INDEX IF NOT EXISTS ix_review_logs_user_id_reviewed_at ON review_logs (user_id, reviewed_at);
CREATE INDEX IF NOT EXISTS ix_review_logs_card_id_reviewed_at ON review_logs (card_id, reviewed_at);
CREATE INDEX IF NOT EXISTS ix_review_logs_reviewed_at         ON review_logs (reviewed_at);

-- -----------------------------------------------------------------------------
--  Trigger de updated_at
-- -----------------------------------------------------------------------------
--  SQLAlchemy ya actualiza updated_at con onupdate=func.now(), pero el trigger
--  garantiza la coherencia si alguien toca los datos desde psql.
-- -----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION set_updated_at() RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at := now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DO $$
DECLARE
    tbl TEXT;
BEGIN
    FOREACH tbl IN ARRAY ARRAY['users', 'decks', 'cards'] LOOP
        EXECUTE format('DROP TRIGGER IF EXISTS trg_%1$s_updated_at ON %1$s', tbl);
        EXECUTE format(
            'CREATE TRIGGER trg_%1$s_updated_at BEFORE UPDATE ON %1$s
             FOR EACH ROW EXECUTE FUNCTION set_updated_at()', tbl
        );
    END LOOP;
END;
$$;

COMMIT;
