-- =============================================================================
--  Talksy — datos de ejemplo
-- =============================================================================
--  psql -U talksy -d talksy -f sql/02_seed.sql
--
--  Crea el usuario por defecto (DEFAULT_USER_EMAIL del .env) y dos mazos con
--  tarjetas listas para estudiar. Idempotente.
-- =============================================================================

BEGIN;

INSERT INTO users (email, display_name, timezone, daily_new_limit, daily_review_limit)
VALUES ('demo@talksy.dev', 'Demo', 'Europe/Madrid', 20, 200)
ON CONFLICT (email) DO NOTHING;

WITH u AS (SELECT id FROM users WHERE email = 'demo@talksy.dev')
INSERT INTO decks (user_id, name, description, color)
SELECT u.id, d.name, d.description, d.color
FROM u,
     (VALUES
        ('Phrasal verbs',    'Verbos con partícula más frecuentes en inglés', '#6366f1'),
        ('Vocabulario B2',   'Léxico de nivel intermedio-alto',               '#10b981')
     ) AS d(name, description, color)
ON CONFLICT (user_id, name) DO NOTHING;

-- Tarjetas del mazo "Phrasal verbs".
WITH d AS (
    SELECT decks.id
    FROM decks JOIN users ON users.id = decks.user_id
    WHERE users.email = 'demo@talksy.dev' AND decks.name = 'Phrasal verbs'
)
INSERT INTO cards (deck_id, front, back, tags)
SELECT d.id, c.front, c.back, c.tags
FROM d,
     (VALUES
        ('to give up',    'rendirse, abandonar',              ARRAY['verbo']),
        ('to look after', 'cuidar de alguien',                ARRAY['verbo']),
        ('to run into',   'encontrarse con alguien por azar', ARRAY['verbo']),
        ('to put off',    'posponer, aplazar',                ARRAY['verbo']),
        ('to figure out', 'averiguar, resolver',              ARRAY['verbo'])
     ) AS c(front, back, tags)
WHERE NOT EXISTS (
    SELECT 1 FROM cards WHERE cards.deck_id = d.id AND cards.front = c.front
);

-- Tarjetas del mazo "Vocabulario B2".
WITH d AS (
    SELECT decks.id
    FROM decks JOIN users ON users.id = decks.user_id
    WHERE users.email = 'demo@talksy.dev' AND decks.name = 'Vocabulario B2'
)
INSERT INTO cards (deck_id, front, back, tags)
SELECT d.id, c.front, c.back, c.tags
FROM d,
     (VALUES
        ('cumbersome',   'engorroso, poco manejable', ARRAY['adjetivo']),
        ('to thrive',    'prosperar, florecer',       ARRAY['verbo']),
        ('reluctant',    'reacio, poco dispuesto',    ARRAY['adjetivo']),
        ('breakthrough', 'avance decisivo',           ARRAY['sustantivo'])
     ) AS c(front, back, tags)
WHERE NOT EXISTS (
    SELECT 1 FROM cards WHERE cards.deck_id = d.id AND cards.front = c.front
);

COMMIT;

-- Comprobación rápida:
--   SELECT d.name, count(c.id) FROM decks d LEFT JOIN cards c ON c.deck_id = d.id GROUP BY d.name;
