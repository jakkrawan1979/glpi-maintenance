#!/usr/bin/env bash
# notify-config.sh — ตั้งค่าการแจ้งเตือน Discord / LINE OA สำหรับ GLPI
# ใช้: ./notify/notify-config.sh [คำสั่ง] [ตัวเลือก]
#
# คำสั่ง:
#   discord   --url <webhook-url>              ตั้ง URL Discord Webhook (เปิดใช้งานทันที)
#   line      --token <channel-access-token>   ตั้ง LINE Messaging API token
#             --to <userId|groupId>            ส่งถึง userId/groupId ที่ระบุ  (ค่าเริ่มต้น)
#             --broadcast                      ส่งหาผู้ติดตามทุกคน (broadcast)
#   status                                     แสดงสถานะ Webhook ทั้งหมด
#   enable    discord|line|all                 เปิดใช้งาน
#   disable   discord|line|all                 ปิดใช้งาน

set -euo pipefail
cd "$(dirname "$0")/.."
source .env 2>/dev/null || true

DB_CMD="docker compose exec -T db mariadb -uglpi -p${GLPI_DB_PASSWORD} glpi --default-character-set=utf8mb4"

q() { # escape single-quote for SQL
  printf '%s' "$1" | sed "s/'/\\\\'/g"
}

sql() { $DB_CMD -e "$1"; }
sql_silent() { $DB_CMD -N -e "$1"; }

usage() {
  sed -n '2,20p' "$0" | sed 's/^# //'
  exit 1
}

cmd="${1:-status}"
shift || true

case "$cmd" in

# ──────────────────────────────────────────────────────
status)
  echo "=== สถานะ Webhook ใน GLPI ==="
  sql_silent "
    SELECT
      CONCAT(LPAD(id,2,' '),'. ',
        IF(is_active,'[เปิด] ','[ปิด] '),
        RPAD(SUBSTRING(name,1,45),46,' '),
        SUBSTRING(url,1,65)) AS info
    FROM glpi_webhooks
    ORDER BY id;"
  echo ""
  echo "รายการในคิว (ยังไม่ส่ง):"
  sql_silent "SELECT COUNT(*) AS รายการรอส่ง FROM glpi_queuedwebhooks WHERE sent=0;"
  ;;

# ──────────────────────────────────────────────────────
discord)
  DISCORD_URL=""
  while [[ $# -gt 0 ]]; do
    case "$1" in --url) DISCORD_URL="$2"; shift 2;; *) shift;; esac
  done
  [[ -z "$DISCORD_URL" ]] && { echo "ต้องระบุ --url"; exit 1; }
  # ตรวจรูปแบบคร่าวๆ
  if [[ "$DISCORD_URL" != https://discord.com/api/webhooks/* ]] && \
     [[ "$DISCORD_URL" != https://discordapp.com/api/webhooks/* ]]; then
    echo "คำเตือน: URL ไม่ใช่รูปแบบ discord webhook ปกติ — ดำเนินการต่อ..."
  fi
  ESCAPED=$(q "$DISCORD_URL")
  sql "UPDATE glpi_webhooks SET url='$ESCAPED', is_active=1
       WHERE name LIKE 'Discord%';"
  echo "✓ Discord webhook ตั้งค่า URL และเปิดใช้งาน 3 รายการแล้ว"
  echo "  ทดสอบได้โดยสร้างใบแจ้งซ่อมใน GLPI — ระบบจะส่งผ่าน cron ทุก ~1 นาที"
  ;;

# ──────────────────────────────────────────────────────
line)
  LINE_TOKEN=""
  LINE_TO=""
  LINE_BROADCAST=false
  while [[ $# -gt 0 ]]; do
    case "$1" in
      --token)     LINE_TOKEN="$2"; shift 2;;
      --to)        LINE_TO="$2";    shift 2;;
      --broadcast) LINE_BROADCAST=true; shift;;
      *) shift;;
    esac
  done
  [[ -z "$LINE_TOKEN" ]] && { echo "ต้องระบุ --token <channel-access-token>"; exit 1; }
  if [[ "$LINE_BROADCAST" == false ]] && [[ -z "$LINE_TO" ]]; then
    echo "ต้องระบุ --to <userId> หรือ --broadcast"
    echo "  userId: เปิด LINE OA Manager > Users > คลิกผู้ใช้ > คัดลอก User ID"
    echo "  groupId: ดูจาก Webhook event ที่ส่งเข้า bot (source.groupId)"
    exit 1
  fi

  if [[ "$LINE_BROADCAST" == true ]]; then
    LINE_URL="https://api.line.me/v2/bot/message/broadcast"
    # broadcast ไม่ต้องมี "to" ใน payload — อัปเดต payload ด้วย
    PAYLOAD_PATCH="REPLACE(payload, '\"to\":\"__LINE_TO__\",', '')"
    echo "โหมด: Broadcast (ส่งหาผู้ติดตามทุกคน)"
  else
    LINE_URL="https://api.line.me/v2/bot/message/push"
    ESCAPED_TO=$(q "$LINE_TO")
    PAYLOAD_PATCH="REPLACE(payload, '__LINE_TO__', '$ESCAPED_TO')"
    echo "โหมด: Push ถึง $LINE_TO"
  fi

  ESCAPED_URL=$(q "$LINE_URL")
  ESCAPED_TOKEN=$(q "$LINE_TOKEN")
  HEADER_JSON="{\"Authorization\":\"Bearer $ESCAPED_TOKEN\",\"Content-Type\":\"application/json\"}"

  sql "UPDATE glpi_webhooks
       SET url='$ESCAPED_URL',
           custom_headers='$(q "$HEADER_JSON")',
           payload=$PAYLOAD_PATCH,
           is_active=1
       WHERE name LIKE 'LINE OA%';"
  echo "✓ LINE OA webhook ตั้งค่า token และเปิดใช้งาน 3 รายการแล้ว"
  echo "  ทดสอบได้โดยสร้างใบแจ้งซ่อมใน GLPI"
  ;;

# ──────────────────────────────────────────────────────
enable|disable)
  IS_ACTIVE=$( [[ "$cmd" == "enable" ]] && echo 1 || echo 0 )
  TARGET="${1:-all}"; shift || true
  case "$TARGET" in
    discord) WHERE="name LIKE 'Discord%'";;
    line)    WHERE="name LIKE 'LINE OA%'";;
    all)     WHERE="1=1";;
    *) echo "ระบุ discord | line | all"; exit 1;;
  esac
  sql "UPDATE glpi_webhooks SET is_active=$IS_ACTIVE WHERE $WHERE;"
  echo "✓ $TARGET: $( [[ $IS_ACTIVE == 1 ]] && echo 'เปิดใช้งาน' || echo 'ปิดใช้งาน' )แล้ว"
  ;;

# ──────────────────────────────────────────────────────
*)
  usage
  ;;
esac
