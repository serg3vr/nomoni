# DEPLOY.md — subir Nomoni a producción (Linode + Netlify)

Arquitectura:

```
Navegador ──HTTPS──> Netlify (SPA estática + proxy /api/*)
                          │ HTTP (proxy interno)
                          ▼
                 Linode: docker compose (Postgres + API :8000)
```

El frontend vive en Netlify; el backend en el Linode sin dominio: Netlify
proxyea `/api/*` hacia la IP del Linode, así el navegador nunca habla HTTP
directo (sin mixed content ni CORS).

---

## 1. Preparar el Linode (una vez)

```bash
# como root, Ubuntu 24.04
apt update && apt upgrade -y
curl -fsSL https://get.docker.com | sh
ufw allow OpenSSH
ufw allow 8000/tcp   # el proxy de Netlify llega por aquí
ufw enable
```

`5432` **nunca** se abre: solo el servicio `api` alcanza la base de datos
dentro de la red interna de compose.

## 2. Traer el código al Linode (deploy key)

Si el repo es privado, el Linode necesita credenciales. La forma profesional
es un **deploy key** (SSH, solo lectura, revocable sin tocar tu cuenta):

```bash
# en el Linode, como root
ssh-keygen -t ed25519 -C "nomoni-linode" -f ~/.ssh/nomoni_deploy -N ""

# muestra la clave pública — cópiala completa
cat ~/.ssh/nomoni_deploy.pub
```

Pégala en GitHub: `serg3vr/nomoni → Settings → Deploy keys → Add deploy key`
(sin marcar "Allow write access" — solo lectura).

```bash
# configura el alias y clona
cat >> ~/.ssh/config <<'EOF'
Host github-nomoni
  HostName github.com
  User git
  IdentityFile ~/.ssh/nomoni_deploy
  IdentitiesOnly yes
EOF

# clona la rama con el trabajo real (o hace merge a master antes)
# y chequea qué rama tiene tus commits antes de elegir
git clone -b development git@github-nomoni:serg3vr/nomoni.git /opt/nomoni
cd /opt/nomoni
```

Las actualizaciones futuras (DEPLOY §10) son un `git pull` normal.

Alternativa rápida si prefieres HTTPS: un **fine-grained PAT** de GitHub
(solo lectura de este repo) y clonar con
`https://<TOKEN>@github.com/serg3vr/nomoni.git`. Git guarda la credencial
en el `.git-credentials` del server — funciona, pero la llave SSH es más
limpia y revocable.

## 3. Crear `back/api/.env` de producción

```env
# Postgres del contenedor (crea el superusuario y la BD al arrancar)
POSTGRES_USER=postgres
POSTGRES_PASSWORD=<clave-root-fuerte>
POSTGRES_DB=nomoni

# Dos usuarios de BD (los crea ddl.sql en el paso 5)
DATABASE_URL=postgresql+asyncpg://<crud_user>:<clave>@db:5432/nomoni
MIGRATION_DATABASE_URL=postgresql+asyncpg://<ddl_user>:<clave>@db:5432/nomoni

JWT_SECRET=<32+ bytes aleatorios, ej: openssl rand -hex 32>
CORS_ORIGINS=https://<tu-dominio-de-netlify>
```

Ojo: el host es `db` (nombre del servicio en compose), **no** `host.docker.internal`.

## 4. Levantar la base de datos

```bash
docker compose -f docker-compose.prod.yml up -d db
```

## 5. Roles y permisos (script, sin editar nada a mano)

El script lee los usuarios y contraseñas **directamente de `back/api/.env`**
(las URLs de conexión), crea los roles si no existen y sincroniza sus
contraseñas si ya existen (rotación sin editar SQL), y luego aplica los
permisos de `ddl.sql` con los nombres reales:

```bash
bash scripts/db-setup.sh
```

Output esperado: `[db-setup] rol 'nomonim' creado`, `rol 'nomoniu' creado`,
seguido de las líneas `ALTER DATABASE`/`GRANT` y el cierre
`[db-setup] roles y permisos listos.`

Es idempotente: re-ejecutarlo no falla ni duplica nada. `ddl.sql` nunca se
edita a mano ni ve contraseñas (está versionado; solo lleva placeholders).

## 6. API + migraciones

```bash
docker compose -f docker-compose.prod.yml up -d --build api

# migraciones (corren dentro del contenedor; el host de BD es `db`)
docker compose -f docker-compose.prod.yml run --rm api alembic upgrade head
```

## 7. Rotar el seed (¡no lo saltes!)

La migración `0002` crea dos usuarios con la contraseña conocida `12345678`:

```bash
# genera un hash para la nueva contraseña
docker compose -f docker-compose.prod.yml run --rm api \
  python -c "from app.core.security import hash_password; print(hash_password('<nueva-clave-fuerte>'))"
```

```bash
# actualiza al usuario system y elimina el tester
docker compose -f docker-compose.prod.yml exec -T db psql -U postgres -d nomoni <<'SQL'
update users set password_hash = '<hash-anterior>' where email = 'system@nomoni.com';
delete from users where email = 'sergio@hotmail.com';
SQL
```

## 8. Frontend en Netlify

1. Conecta el repo a Netlify (o `netlify deploy`). Usa el `netlify.toml` de la raíz:
   build `npm run build:prod` (carga `.env.production`), publish `dist/spa`.
2. Edita `front/web/public/_redirects`: reemplaza `TU_IP_DEL_LINODE` por la IP
   pública real (ese archivo viaja dentro del build; es la única fuente de las
   reglas de Netlify).
3. Deploy. Refrescar `/transactions` en el navegador debe funcionar (SPA fallback)
   y las llamadas van por `/api/*` proxyeado.

Prueba de humo: registra una cuenta nueva (no uses el tester), crea un egreso y
un ingreso, y verifica el dashboard.

Sobre los targets de API del frontend:

- `front/web/.env.development` → build local (`npm run build`): `/api`.
- `front/web/.env.production` → build de producción (`npm run build:prod`): `/api`
  (hoy igual porque Netlify proxyea; cuando la API tenga dominio con TLS,
  se cambia ahí por la URL absoluta).
- Las variables usan el prefijo `QCLI_` (sistema de env de Quasar) y son
  **públicas por diseño** (viajan en el bundle); secretos van en `back/api/.env`.
  En Netlify puedes sobrescribirlas como variables de entorno del build.
- Borrar `ejemplo_redirects` de la raíz: su contenido ya vive en
  `front/web/public/_redirects`.

## 9. Backups diarios (no negociable)

Cron en el host (`crontab -e`):

```cron
0 3 * * * cd /opt/nomoni && docker compose -f docker-compose.prod.yml exec -T db pg_dump -U postgres nomoni | gzip > /var/backups/nomoni-$(date +\%F).sql.gz
```

Restaurar (en una BD limpia):

```bash
gunzip -c nomoni-2026-12-13.sql.gz | docker compose -f docker-compose.prod.yml exec -T db psql -U postgres -d nomoni
```

## 10. Actualizaciones futuras

### 10a. Auto-deploy (workflow montado, flujo normal)

Con `.github/workflows/deploy-backend.yml` versionado, el flujo de releases es:

```
trabajas en development → merge a master → push
   • Netlify redeployea el frontend (production branch = master, automático)
   • Actions entra al Linode: git pull + rebuild API + alembic upgrade head
```

Setup que se hizo una sola vez (referencia):

1. **Llave de Actions en el Linode**:
   ```bash
   ssh-keygen -t ed25519 -f ~/.ssh/actions -N ""
   command='command="cd /opt/nomoni && git pull --ff-only && docker compose -f docker-compose.prod.yml up -d --build api && docker compose -f docker-compose.prod.yml run --rm api alembic upgrade head",restrict'
   echo "$command $(cat ~/.ssh/actions.pub)" >> ~/.ssh/authorized_keys
   ```
   El `command=`+`restrict` hace que la llave solo pueda ejecutar ESE comando
   exacto — sin shell, sin port-forwarding, sin nada más.
2. **Secrets en GitHub** (repo → Settings → Secrets and variables → Actions):
   - `SSH_PRIVATE_KEY`: contenido de `~/.ssh/actions` (la privada, completa).
   - `LINODE_HOST`: la IP del Linode. `LINODE_USER`: `root`.
3. **El Linode escucha `master`**: `cd /opt/nomoni && git fetch && git checkout master`.

Nota: con el comando forzado, el `script:` del workflow es ignorado por el
server — el comando de `authorized_keys` es la única verdad que corre.

### 10b. Deploy manual (sin Actions)

```bash
cd /opt/nomoni
git pull
docker compose -f docker-compose.prod.yml up -d --build api
docker compose -f docker-compose.prod.yml run --rm api alembic upgrade head
```

**Regla a partir de producción: la BD ya no se rehace.** Los cambios de esquema
son migraciones nuevas (`0003`, `0004`...) — nunca editar `0001`/`0002`.

## Deuda conocida en producción (ver TODO.md)

- Sin rate limiting en `/auth/login` — la API es alcanzable por IP pública.
- El tramo Netlify→Linode viaja en HTTP plano (sin dominio en el backend);
  con dominio propio, agregar Caddy con TLS y cerrar el 8000 al mundo.
- Sin monitoreo de errores (los 500 mueren en silencio).
