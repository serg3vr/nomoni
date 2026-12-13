-- ============================================================================
-- ddl.sql — setup de permisos de base de datos para Nomoni
-- ============================================================================
-- CÓMO USARLO (clonación del proyecto):
--   1. Crea la base de datos vacía (las migraciones nunca la crean).
--   2. Reemplaza los placeholders (buscar/reemplazar):
--        "<ddl_user>"    -> usuario de MIGRACIONES (DDL: crea/altera tablas)
--        "<ddl_password>" -> contraseña del usuario de migraciones
--        "<crud_user>"   -> usuario de la API (solo CRUD, sin DDL)
--        "<crud_password>" -> contraseña del usuario de la API
--        "<db_name>"     -> nombre de la base de datos (ej. nomoni)
--   3. Conéctate a "<db_name>" con un superusuario (postgres) y ejecuta todo.
--   4. Corre las migraciones: cd back/api && alembic upgrade head
--      (MIGRATION_DATABASE_URL usa <ddl_user>; DATABASE_URL usa <crud_user>)
--
-- Todo el archivo es idempotente: re-ejecutarlo no falla ni duplica nada.
--
-- Nota PG 15+: una BD nueva NO otorga CREATE en el esquema public por
-- defecto; por eso el usuario DDL debe ser dueño de la BD (paso 1).
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 0. Usuarios (roles) — al principio: los demás pasos dependen de ellos.
--    Ambos nacen SIN superuser, SIN createdb, SIN createrole: privilegios
--    mínimos; el poder que ganan es solo lo que este script les otorga.
--    Idempotente: si el rol ya existe, no se toca.
-- ----------------------------------------------------------------------------
DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '<ddl_user>') THEN
    EXECUTE format(
      'CREATE ROLE %I LOGIN PASSWORD %L NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION',
      '<ddl_user>', '<ddl_password>'
    );
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '<crud_user>') THEN
    EXECUTE format(
      'CREATE ROLE %I LOGIN PASSWORD %L NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION',
      '<crud_user>', '<crud_password>'
    );
  END IF;
END
$$;

-- ----------------------------------------------------------------------------
-- 1. Propiedad de la base de datos
--    El usuario de migraciones debe ser dueño: así controla el esquema public,
--    puede crear tablas y puede otorgar permisos sobre lo que cree.
-- ----------------------------------------------------------------------------
ALTER DATABASE "<db_name>" OWNER TO "<ddl_user>";

-- ----------------------------------------------------------------------------
-- 2. Esquema public
--    DDL: USAGE (conectarse/usar objetos) + CREATE (crear tablas nuevas)
--    CRUD: solo USAGE
-- ----------------------------------------------------------------------------
GRANT USAGE, CREATE ON SCHEMA public TO "<ddl_user>";
GRANT USAGE ON SCHEMA public TO "<crud_user>";

-- Endurece el esquema public: que ningún otro rol pueda crear objetos en él.
-- (En PG 15+ ya es el default; no hace daño re-ejecutarlo.)
REVOKE CREATE ON SCHEMA public FROM PUBLIC;

-- ----------------------------------------------------------------------------
-- 3. Tablas y secuencias YA EXISTENTES
--    CRUD: leer/escribir datos, nunca estructura.
--    DDL: todos los privilegios (por si las tablas las creó otro rol antes).
-- ----------------------------------------------------------------------------
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO "<crud_user>";
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO "<crud_user>";

GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO "<ddl_user>";
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO "<ddl_user>";

-- ----------------------------------------------------------------------------
-- 4. Tablas y secuencias QUE SE CREARÁN EN EL FUTURO
--    Las crea el usuario DDL (migraciones), por eso los DEFAULT PRIVILEGES
--    van FOR ROLE <ddl_user>: cada tabla/seq nueva que él cree hereda
--    automáticamente los permisos para el usuario CRUD.
--    Sin esto, tras cada migración la API perdería acceso a las tablas nuevas.
-- ----------------------------------------------------------------------------
ALTER DEFAULT PRIVILEGES FOR ROLE "<ddl_user>" IN SCHEMA public
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO "<crud_user>";

ALTER DEFAULT PRIVILEGES FOR ROLE "<ddl_user>" IN SCHEMA public
  GRANT ALL PRIVILEGES ON SEQUENCES TO "<crud_user>";
