#!/usr/bin/env bash
#
# Crea (o sincroniza) los roles de base de datos a partir de back/api/.env
# y aplica los permisos de ddl.sql con los nombres reales.
#
# Idempotente: se puede re-ejecutar. Si un rol existe, solo sincroniza su
# contraseña con lo que diga el .env (rotación de claves sin editar SQL).
#
# Uso (desde cualquier carpeta, en el host con docker compose disponible):
#   bash scripts/db-setup.sh
set -euo pipefail
cd "$(dirname "$0")/.."

ENV_FILE="back/api/.env"
COMPOSE="docker compose -f docker-compose.prod.yml"

get_var() { grep -E "^$1=" "$ENV_FILE" | tail -1 | cut -d'=' -f2-; }

DATABASE_URL=$(get_var DATABASE_URL)
MIGRATION_URL=$(get_var MIGRATION_DATABASE_URL)
POSTGRES_USER=$(get_var POSTGRES_USER)
POSTGRES_DB=$(get_var POSTGRES_DB)

: "${DATABASE_URL:?back/api/.env sin DATABASE_URL}"
: "${POSTGRES_DB:?back/api/.env sin POSTGRES_DB}"
POSTGRES_USER=${POSTGRES_USER:-postgres}
MIGRATION_URL=${MIGRATION_URL:-$DATABASE_URL}

# extrae usuario y contraseña (URL-decoded) de una URL de conexión
parse_url() {
  python3 - "$1" <<'PY'
import sys, urllib.parse as u
p = u.urlsplit(sys.argv[1])
print(p.username or "")
print(u.unquote(p.password or ""))
PY
}

# escapa comillas simples para meter la contraseña en SQL
sql_escape() { local s=$1; printf "%s" "${s//\'/\'\'}"; }

ensure_role() {
  local name=$1 pass=$2
  pass=$(sql_escape "$pass")
  if $COMPOSE exec -T db psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -tc \
       "SELECT 1 FROM pg_roles WHERE rolname = '$name'" | grep -q 1; then
    $COMPOSE exec -T db psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" \
      -c "ALTER ROLE \"$name\" WITH LOGIN PASSWORD '$pass'"
    echo "[db-setup] rol '$name' ya existía — contraseña sincronizada"
  else
    $COMPOSE exec -T db psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" \
      -c "CREATE ROLE \"$name\" LOGIN PASSWORD '$pass' NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION"
    echo "[db-setup] rol '$name' creado"
  fi
}

CRUD_USER=$(parse_url "$DATABASE_URL" | head -1)
CRUD_PASS=$(parse_url "$DATABASE_URL" | tail -1)
DDL_USER=$(parse_url "$MIGRATION_URL" | head -1)
DDL_PASS=$(parse_url "$MIGRATION_URL" | tail -1)

: "${CRUD_USER:?no se pudo leer el usuario de DATABASE_URL}"
: "${DDL_USER:?no se pudo leer el usuario de MIGRATION_DATABASE_URL}"

echo "[db-setup] sincronizando roles — ddl: $DDL_USER, crud: $CRUD_USER"
ensure_role "$DDL_USER" "$DDL_PASS"
ensure_role "$CRUD_USER" "$CRUD_PASS"

# aplica los permisos de ddl.sql sustituyendo los placeholders por los nombres reales
sed -e "s/<ddl_user>/$DDL_USER/g" \
    -e "s/<crud_user>/$CRUD_USER/g" \
    -e "s/<db_name>/$POSTGRES_DB/g" ddl.sql \
  | $COMPOSE exec -T db psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"

echo "[db-setup] roles y permisos listos."
