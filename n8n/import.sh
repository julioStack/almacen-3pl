#!/bin/sh
set -eu
umask 077

source_dir=$(CDPATH= cd "$(dirname "$0")" && pwd)
data_dir=${ALMACEN_N8N_DATA_DIR:-${N8N_USER_FOLDER:-/home/node}/.n8n}
marker="$data_dir/.almacen-bootstrap-v1"

if [ -f "$marker" ]; then
    printf '%s\n' 'Los flujos de almacén ya están inicializados.'
    exit 0
fi

mkdir -p "$data_dir"
temporary=$(mktemp -d)
trap 'rm -rf "$temporary"' EXIT

node "$source_dir/credentials.mjs" "$temporary/credentials.json"
n8n import:credentials --input="$temporary/credentials.json"
n8n import:workflow --separate --input="$source_dir/workflows"

for flow_id in AlmacenPedidos01 AlmacenCorte0001 AlmacenAvisos001; do
    n8n publish:workflow --id="$flow_id"
done

touch "$marker"
