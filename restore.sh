#!/usr/bin/env bash
# กู้คืนฐานข้อมูล:  ./restore.sh backups/db-YYYYMMDD-HHMMSS.sql.gz
set -euo pipefail; cd "$(dirname "$0")"; set -a; source .env; set +a
gunzip -c "$1" | docker compose exec -T db mariadb -uroot -p"$DB_ROOT_PASSWORD" "$GLPI_DB_NAME"
echo "restored from $1"
