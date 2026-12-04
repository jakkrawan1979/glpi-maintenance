#!/usr/bin/env bash
# Replace the GLPI logo (login + sidebar) via root-entity custom CSS stored in the DB.
# Survives container recreate. Usage: ./logo/apply_logo.sh [path/to/logo.png]
set -euo pipefail
cd "$(dirname "$0")/.."
set -a; . ./.env; set +a

LOGO="${1:-logo/output/logo_web.png}"
[ -f "$LOGO" ] || { echo "ไม่พบไฟล์ $LOGO"; exit 1; }

DB="docker compose exec -T db mariadb -uroot -p$DB_ROOT_PASSWORD $GLPI_DB_NAME"

if ! $DB -N -e "SHOW COLUMNS FROM glpi_entities LIKE 'custom_css_code'" | grep -q custom_css_code; then
  echo "GLPI เวอร์ชันนี้ไม่มี custom_css_code — ใช้ ตั้งค่า > เอนทิตี > Root > ปรับแต่ง UI แทน"; exit 1
fi

B64=$(base64 -w0 "$LOGO")
CSS=".glpi-logo{background-image:url(data:image/png;base64,${B64}) !important;background-size:contain !important;background-repeat:no-repeat !important;background-position:center !important;background-color:#fff;border-radius:6px;}"

$DB -e "UPDATE glpi_entities SET enable_custom_css=1, custom_css_code='${CSS}' WHERE id=0;"
docker compose exec -T glpi php bin/console cache:clear >/dev/null
echo "✅ เปลี่ยนโลโก้แล้ว — กด Ctrl+Shift+R ที่หน้าเว็บ"
