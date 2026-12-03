#!/usr/bin/env bash
# ติดตั้ง GLPI + ตั้งค่าภาษาไทย + ใส่ข้อมูลเริ่มต้นสำหรับระบบแจ้งซ่อม
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -f .env ]; then
  cp .env.example .env
  sed -i "s/^GLPI_DB_PASSWORD=.*/GLPI_DB_PASSWORD=$(openssl rand -hex 16)/" .env
  sed -i "s/^DB_ROOT_PASSWORD=.*/DB_ROOT_PASSWORD=$(openssl rand -hex 16)/" .env
  echo "สร้าง .env พร้อมรหัสผ่านฐานข้อมูลแบบสุ่มแล้ว"
fi
set -a; source .env; set +a

docker compose up -d

echo "รอ GLPI ติดตั้งฐานข้อมูล..."
until docker compose exec -T glpi php bin/console db:is_up_to_date >/dev/null 2>&1; do sleep 5; done

echo "ตั้งค่าภาษาไทยและเขตเวลา..."
docker compose exec -T glpi php bin/console config:set language th_TH
docker compose exec -T db mariadb -uroot -p"$DB_ROOT_PASSWORD" \
  -e "GRANT SELECT ON mysql.time_zone_name TO '${GLPI_DB_USER}'@'%'; FLUSH PRIVILEGES;"
docker compose exec -T db sh -c "mariadb-tzinfo-to-sql /usr/share/zoneinfo 2>/dev/null | mariadb -uroot -p\"$DB_ROOT_PASSWORD\" mysql"
docker compose exec -T glpi php bin/console database:enable_timezones --no-interaction || true
docker compose exec -T glpi php bin/console config:set timezone Asia/Bangkok

echo "ใส่ข้อมูลเริ่มต้น (หมวดงานซ่อม, ช่องทางแจ้ง, ประเภทงานช่าง)..."
docker compose exec -T db sh -c "mariadb -u\"$GLPI_DB_USER\" -p\"$GLPI_DB_PASSWORD\" \"$GLPI_DB_NAME\" < /seed/01-thai-maintenance.sql"

docker compose exec -T glpi php bin/console cache:clear >/dev/null 2>&1 || true

cat <<MSG

เสร็จแล้ว! เปิด http://localhost:${GLPI_HTTP_PORT:-8080}
ผู้ใช้เริ่มต้น: glpi/glpi (ผู้ดูแล), tech/tech (ช่าง), normal/normal, post-only/postonly (ผู้แจ้ง)
** เปลี่ยนรหัสผ่านทุกบัญชีทันทีหลังล็อกอินครั้งแรก **
MSG
