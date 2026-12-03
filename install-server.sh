#!/usr/bin/env bash
# install-server.sh — ติดตั้ง GLPI Maintenance Computer System อัตโนมัติ
#
# ใช้งาน (รันครั้งเดียวบน server ใหม่):
#   curl -fsSL https://raw.githubusercontent.com/jakkrawan1979/glpi-maintenance/main/install-server.sh | bash
#
#   หรือหลัง git clone:
#   ./install-server.sh
#
# ตัวเลือก (environment variables ก่อนรัน):
#   GLPI_PORT=8080            port ที่ต้องการ (default: 8080)
#   TUNNEL_TOKEN=eyJ...       Cloudflare Tunnel token (ถ้ามี)
#   INSTALL_DIR=/opt/glpi     โฟลเดอร์ติดตั้ง (default: /opt/glpi-maintenance)
#   REPO_URL=https://...      URL repo (default: GitHub jakkrawan1979)
#
# ตัวอย่างพร้อม tunnel:
#   TUNNEL_TOKEN="eyJ..." GLPI_PORT=80 ./install-server.sh

set -euo pipefail

# ── ค่าตั้งต้น ─────────────────────────────────────────────────
GLPI_PORT="${GLPI_PORT:-8080}"
TUNNEL_TOKEN="${TUNNEL_TOKEN:-}"
INSTALL_DIR="${INSTALL_DIR:-/opt/glpi-maintenance}"
REPO_URL="${REPO_URL:-https://github.com/jakkrawan1979/glpi-maintenance.git}"
LOG_FILE="/tmp/glpi-install.log"

RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; BLUE='\033[0;34m'; NC='\033[0m'
info()    { echo -e "${BLUE}[INFO]${NC}  $*"; }
ok()      { echo -e "${GREEN}[OK]${NC}    $*"; }
warn()    { echo -e "${YELLOW}[WARN]${NC}  $*"; }
error()   { echo -e "${RED}[ERROR]${NC} $*"; exit 1; }
step()    { echo -e "\n${BLUE}══════════════════════════════════════${NC}"; echo -e "${BLUE}  $*${NC}"; echo -e "${BLUE}══════════════════════════════════════${NC}"; }

exec > >(tee -a "$LOG_FILE") 2>&1

echo ""
echo "╔══════════════════════════════════════════════╗"
echo "║   GLPI Maintenance Computer — Auto Installer  ║"
echo "╚══════════════════════════════════════════════╝"
echo "  log: $LOG_FILE"
echo ""

# ── 1) ตรวจ OS ─────────────────────────────────────────────────
step "1/7  ตรวจสอบระบบปฏิบัติการ"
[[ $EUID -eq 0 ]] || error "ต้องรันด้วย root หรือ sudo bash $0"

if grep -qi "ubuntu\|debian" /etc/os-release 2>/dev/null; then
  DISTRO="debian"
elif grep -qi "centos\|rhel\|fedora\|rocky\|alma" /etc/os-release 2>/dev/null; then
  DISTRO="rhel"
else
  warn "ไม่รู้จัก distro — ลองใช้สูตร debian"
  DISTRO="debian"
fi
ok "Distro: $DISTRO | Kernel: $(uname -r)"

# ── 2) ติดตั้ง Docker ──────────────────────────────────────────
step "2/7  ติดตั้ง Docker"
if command -v docker &>/dev/null && docker compose version &>/dev/null; then
  ok "Docker $(docker --version | awk '{print $3}' | tr -d ',') พบแล้ว — ข้าม"
else
  info "กำลังติดตั้ง Docker..."
  if [[ "$DISTRO" == "debian" ]]; then
    apt-get update -qq
    apt-get install -y -qq ca-certificates curl gnupg
    install -m 0755 -d /etc/apt/keyrings
    curl -fsSL https://download.docker.com/linux/$(. /etc/os-release && echo "$ID")/gpg \
      | gpg --dearmor -o /etc/apt/keyrings/docker.gpg
    chmod a+r /etc/apt/keyrings/docker.gpg
    echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] \
https://download.docker.com/linux/$(. /etc/os-release && echo "$ID") \
$(. /etc/os-release && echo "$VERSION_CODENAME") stable" \
      > /etc/apt/sources.list.d/docker.list
    apt-get update -qq
    apt-get install -y -qq docker-ce docker-ce-cli containerd.io docker-compose-plugin
  else
    dnf install -y -q docker-ce docker-ce-cli containerd.io docker-compose-plugin
  fi
  systemctl enable --now docker
  ok "Docker ติดตั้งสำเร็จ"
fi

# ── 3) Clone repo ──────────────────────────────────────────────
step "3/7  Clone โปรเจค"
if [[ -d "$INSTALL_DIR/.git" ]]; then
  info "พบ repo แล้วที่ $INSTALL_DIR — git pull..."
  git -C "$INSTALL_DIR" pull --ff-only
  ok "อัปเดตแล้ว"
else
  info "Clone ไปที่ $INSTALL_DIR ..."
  git clone "$REPO_URL" "$INSTALL_DIR"
  ok "Clone สำเร็จ"
fi
cd "$INSTALL_DIR"
chmod +x setup.sh backup.sh restore.sh tunnel-setup.sh notify/notify-config.sh 2>/dev/null || true

# ── 4) สร้าง .env ──────────────────────────────────────────────
step "4/7  ตั้งค่า Environment"
if [[ -f .env ]]; then
  ok ".env มีอยู่แล้ว — ใช้ค่าเดิม"
else
  info "สร้าง .env..."
  gen_pw() { tr -dc 'A-Za-z0-9' </dev/urandom | head -c 24; }
  cat > .env <<EOF
GLPI_HTTP_PORT=${GLPI_PORT}
GLPI_DB_HOST=db
GLPI_DB_PORT=3306
GLPI_DB_NAME=glpi
GLPI_DB_USER=glpi
GLPI_DB_PASSWORD=$(gen_pw)
DB_ROOT_PASSWORD=$(gen_pw)
EOF
  [[ -n "$TUNNEL_TOKEN" ]] && echo "CLOUDFLARE_TUNNEL_TOKEN=${TUNNEL_TOKEN}" >> .env
  chmod 600 .env
  ok ".env สร้างแล้ว"
fi
source .env

# ── 5) Setup GLPI ──────────────────────────────────────────────
step "5/7  ติดตั้ง GLPI (อาจใช้เวลา 3-5 นาที)"
./setup.sh

# ── 6) Cloudflare Tunnel ───────────────────────────────────────
step "6/7  Cloudflare Tunnel"
if [[ -n "$TUNNEL_TOKEN" ]]; then
  info "เปิด tunnel..."
  docker compose --profile tunnel up -d tunnel
  ok "Tunnel ทำงานแล้ว"
  info "ตั้ง URL ใน GLPI (แก้โดเมนให้ตรง)..."
  warn "อย่าลืมรัน: docker compose exec glpi php bin/console config:set url_base 'https://glpi.yourdomain.com'"
else
  warn "ไม่มี TUNNEL_TOKEN — ข้ามขั้นตอน Tunnel"
  info "เปิดได้ทีหลัง: TUNNEL_TOKEN=eyJ... ./tunnel-setup.sh --token <token>"
fi

# ── 7) Backup cron ─────────────────────────────────────────────
step "7/7  ตั้งเวลา Backup อัตโนมัติ"
CRON_CMD="0 2 * * * cd ${INSTALL_DIR} && ./backup.sh >> ${INSTALL_DIR}/backups/backup.log 2>&1"
if crontab -l 2>/dev/null | grep -qF "glpi-maintenance"; then
  ok "cron backup มีอยู่แล้ว"
else
  (crontab -l 2>/dev/null; echo "$CRON_CMD") | crontab -
  ok "cron backup ตั้งแล้ว (ทุกวัน ตี 2)"
fi

# ── ติดตั้ง pip packages สำหรับ QR (ถ้ามี pip3) ───────────────
if command -v pip3 &>/dev/null; then
  pip3 install -q --break-system-packages qrcode[pil] pillow 2>/dev/null && ok "qrcode/pillow พร้อมแล้ว" || true
fi

# ── สรุป ───────────────────────────────────────────────────────
IP=$(hostname -I | awk '{print $1}')
echo ""
echo "╔══════════════════════════════════════════════════════╗"
echo "║              ติดตั้งสำเร็จ!                          ║"
echo "╠══════════════════════════════════════════════════════╣"
printf "║  URL ภายใน  : %-38s║\n" "http://${IP}:${GLPI_PORT}"
[[ -n "$TUNNEL_TOKEN" ]] && printf "║  Tunnel     : %-38s║\n" "(ดู Cloudflare Dashboard)"
echo "║  โฟลเดอร์   : ${INSTALL_DIR}"
echo "║  Log ติดตั้ง: ${LOG_FILE}"
echo "╠══════════════════════════════════════════════════════╣"
echo "║  รหัสผ่าน: ดูได้ที่ CREDENTIALS.txt (หลัง import)   ║"
echo "║            หรือดู .env สำหรับ DB password            ║"
echo "╠══════════════════════════════════════════════════════╣"
echo "║  ขั้นตอนถัดไป:                                       ║"
echo "║  1) นำเข้าข้อมูลเดิม: ดู INSTALL.md ขั้นตอน 5       ║"
echo "║  2) ตั้งการแจ้งเตือน: ./notify/notify-config.sh       ║"
echo "║  3) สร้าง QR code:    python3 qr/generate_qr.py      ║"
[[ -n "$TUNNEL_TOKEN" ]] && echo "║  4) ตั้ง URL:  docker compose exec glpi php \\          ║"
[[ -n "$TUNNEL_TOKEN" ]] && echo "║               bin/console config:set url_base URL     ║"
echo "╚══════════════════════════════════════════════════════╝"
echo ""
