-- =============================================================================
--  Talksy — creación del rol y la base de datos
-- =============================================================================
--  Ejecutar como superusuario (normalmente `postgres`), CONECTADO A OTRA BASE:
--
--      psql -U postgres -d postgres -f sql/00_database.sql
--
--  CREATE DATABASE no puede ir dentro de una transacción, por eso este script
--  está separado de 01_schema.sql.
-- =============================================================================

-- Rol de la aplicación. Cambia la contraseña antes de usarlo fuera de local.
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'talksy') THEN
        CREATE ROLE talksy WITH LOGIN PASSWORD 'talksy';
    END IF;
END
$$;

-- `\gexec` ejecuta el texto generado por el SELECT: así evitamos el error
-- "database already exists" al relanzar el script.
SELECT 'CREATE DATABASE talksy OWNER talksy ENCODING ''UTF8'''
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = 'talksy')
\gexec

-- A partir de aquí, conéctate a la base recién creada:
--   psql -U talksy -d talksy -f sql/01_schema.sql
--   psql -U talksy -d talksy -f sql/02_seed.sql
