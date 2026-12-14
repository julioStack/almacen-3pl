#!/bin/sh
(
    set -eu
    psql --no-psqlrc --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
        --set=ON_ERROR_STOP=1 --set=app_password="$APP_DB_PASSWORD" \
        --set=n8n_password="$N8N_DB_PASSWORD" <<'SQL'
CREATE ROLE almacen_app LOGIN PASSWORD :'app_password';
CREATE ROLE almacen_n8n LOGIN PASSWORD :'n8n_password';
CREATE DATABASE almacen OWNER almacen_app;
CREATE DATABASE automatizacion OWNER almacen_n8n;
REVOKE ALL ON DATABASE almacen FROM PUBLIC;
REVOKE ALL ON DATABASE automatizacion FROM PUBLIC;
SQL
)
