#!/usr/bin/env bash
# tunnel-setup.sh — ติดตั้ง Cloudflare Tunnel ให้ GLPI เข้าได้จากอินเทอร์เน็ต
# ต้องการบัญชี Cloudflare (ฟรีใช้ได้) และโดเมนที่ผูกกับ Cloudflare แล้ว
#
# วิธีใช้:
#   1) สร้าง tunnel บน Cloudflare Dashboard ก่อน แล้วคัดลอก token
#   2) รัน:  ./tunnel-setup.sh --token <TUNNEL_TOKEN>
#   3) ระบบจะเพิ่ม token ใน .env และสตาร์ท container tunnel
#
# หยุด tunnel:
#   docker compose --profile tunnel stop tunnel
# เริ่มใหม่:
#   docker compose --profile tunnel up -d tunnel

set -euo pipefail
cd "$(dirname "$0")"
source .env 2>/dev/null || true

TOKEN=""
while [[ $# -gt 0 ]]; do
  case "$1" in --token) TOKEN="$2"; shift 2;; *) shift;; esac
done

if [[ -z "$TOKEN" ]]; then
  cat <<'HELP'
=== ขั้นตอนสร้าง Cloudflare Tunnel ===

1. เปิด https://one.dash.cloudflare.com
2. ไปที่ Networks > Tunnels > Create a tunnel
3. เลือก Cloudflared > ตั้งชื่อ เช่น "glpi-maintenance"
4. ที่ "Install connector" คัดลอกค่า token ยาวๆ (ขึ้นต้น eyJ…)
5. ที่ "Route traffic" เพิ่ม Public hostname:
     Subdomain : glpi  (หรือชื่อที่ต้องการ)
     Domain    : yourdomain.com
     Service   : http://glpi:80
6. บันทึก แล้วรันคำสั่ง:
     ./tunnel-setup.sh --token <token ที่คัดลอกมา>

หมายเหตุ:
- GLPI ต้องตั้ง URL ให้ตรงกับโดเมนนั้นด้วย:
    docker compose exec glpi php bin/console config:set url_base "https://glpi.yourdomain.com"
- Webhook Discord/LINE จะทำงานผ่าน tunnel ได้ทันที (ไม่บล็อก private IP แล้ว)
HELP
  exit 0
fi

# บันทึก token ลง .env
if grep -q "^CLOUDFLARE_TUNNEL_TOKEN=" .env; then
  sed -i "s|^CLOUDFLARE_TUNNEL_TOKEN=.*|CLOUDFLARE_TUNNEL_TOKEN=$TOKEN|" .env
else
  echo "CLOUDFLARE_TUNNEL_TOKEN=$TOKEN" >> .env
fi

echo "✓ บันทึก token ใน .env แล้ว"
echo "กำลังสตาร์ท cloudflared tunnel..."
docker compose --profile tunnel up -d tunnel
echo ""
echo "✓ Tunnel ทำงานแล้ว — ตรวจสถานะได้ที่:"
echo "  docker compose --profile tunnel logs -f tunnel"
echo ""
echo "อย่าลืมตั้ง URL ใน GLPI ให้ตรงกับโดเมนใน Cloudflare:"
echo "  docker compose exec glpi php bin/console config:set url_base \"https://glpi.yourdomain.com\""
