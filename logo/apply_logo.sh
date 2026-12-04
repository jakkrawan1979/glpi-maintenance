#!/usr/bin/env bash
# Replace the GLPI logo (login + sidebar + collapsed sidebar) and login footer using root-entity custom CSS.
# GLPI 12 draws the logo from CSS variables (--glpi-logo-*), so we override those with embedded PNGs.
# Stored in the DB: survives container recreate. Usage: ./logo/apply_logo.sh
set -euo pipefail
cd "$(dirname "$0")/.."
set -a; . ./.env; set +a

FOOTER_LINES=(
  "© ALL IN ONE SOFTWARE CO., LTD."
  "152/300 Chaloem Phra Kiat Rama IX Road, Prawet, Bangkok 10250, Thailand"
  "Tel: +66 02 185 6050 | Fax: +66 02 185 6059 | Website: https://www.allinonesoft.com"
)

D=logo/output
for f in logo_web.png logo_web_light.png logo_icon.png logo_icon_light.png; do
  [ -f "$D/$f" ] || { echo "ไม่พบไฟล์ $D/$f"; exit 1; }
done
FOOTER=$(printf '%s\\A ' "${FOOTER_LINES[@]}"); FOOTER=${FOOTER%\\A }
uri() { printf 'url(data:image/png;base64,%s)' "$(base64 -w0 "$D/$1")"; }

CSS=":root,.page,.page-anonymous{\
--sa-dark:$(uri logo_web.png);--sa-light:$(uri logo_web_light.png);\
--sa-icon-dark:$(uri logo_icon.png);--sa-icon-light:$(uri logo_icon_light.png);\
--glpi-logo-dark:var(--sa-dark) !important;--glpi-logo-light:var(--sa-light) !important;\
--glpi-logo-dark-login:var(--sa-dark) !important;--glpi-logo-light-login:var(--sa-light) !important;\
--glpi-logo-dark-reduced:var(--sa-icon-dark) !important;--glpi-logo-light-reduced:var(--sa-icon-light) !important;}\
.glpi-logo{background-size:contain !important;background-position:center !important;}\
body:not(.navbar-collapsed) .page .navbar-brand .glpi-logo{width:190px !important;height:50px !important;}\
.page-anonymous .glpi-logo{width:340px !important;height:auto !important;max-width:90%;}\
.page-anonymous main + .text-center.text-muted{font-size:0 !important;}\
.page-anonymous main + .text-center.text-muted::after{content:\"${FOOTER}\";white-space:pre-line;display:block;font-size:.8rem;line-height:1.6;color:var(--tblr-secondary);}\
.page-anonymous main ~ .text-center.mt-3:not(.text-muted){display:none !important;}"

DB="docker compose exec -T db mariadb -uroot -p$DB_ROOT_PASSWORD $GLPI_DB_NAME --default-character-set=utf8mb4"
CSS_SQL=${CSS//\\/\\\\}; CSS_SQL=${CSS_SQL//\'/\'\'}
$DB <<SQL
UPDATE glpi_entities SET enable_custom_css=1, custom_css_code='${CSS_SQL}' WHERE id=0;
UPDATE glpi_entities SET enable_custom_css=-2
 WHERE id>0 AND enable_custom_css=0 AND (custom_css_code IS NULL OR custom_css_code='');
SQL
docker compose exec -T glpi php bin/console cache:clear >/dev/null
echo "✅ เปลี่ยนโลโก้และ footer แล้ว — กด Ctrl+Shift+R ที่หน้าเว็บ"
