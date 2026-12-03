#!/usr/bin/env bash
# สำรองฐานข้อมูล + ไฟล์แนบ GLPI -> ./backups/  (เก็บ 14 ชุดล่าสุด)  ตั้ง cron: 0 2 * * * /path/backup.sh
set -euo pipefail
cd "$(dirname "$0")"; set -a; source .env; set +a
mkdir -p backups; ts=$(date +%Y%m%d-%H%M%S)
docker compose exec -T db mariadb-dump -uroot -p"$DB_ROOT_PASSWORD" --single-transaction --routines "$GLPI_DB_NAME" | gzip > "backups/db-$ts.sql.gz"
docker compose exec -T glpi tar -C /var/glpi -czf - files config 2>/dev/null > "backups/files-$ts.tar.gz"
ls -1t backups/db-*.sql.gz   | tail -n +15 | xargs -r rm --
ls -1t backups/files-*.tar.gz | tail -n +15 | xargs -r rm --
echo "backup ok: backups/db-$ts.sql.gz"
