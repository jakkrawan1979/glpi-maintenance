# คู่มือติดตั้ง GLPI Maintenance Computer System

## วิธีติดตั้งเร็ว (อัตโนมัติ)

> repo นี้เป็น **private** — ต้องใช้ GitHub Personal Access Token

```bash
# clone + ติดตั้งอัตโนมัติ
git clone https://<GITHUB_TOKEN>@github.com/jakkrawan1979/glpi-maintenance.git /opt/glpi-maintenance
cd /opt/glpi-maintenance
sudo bash install-server.sh
```

**พร้อม Cloudflare Tunnel:**
```bash
git clone https://<GITHUB_TOKEN>@github.com/jakkrawan1979/glpi-maintenance.git /opt/glpi-maintenance \
  && cd /opt/glpi-maintenance \
  && TUNNEL_TOKEN="eyJ..." sudo -E bash install-server.sh
```

**ตัวเลือกเพิ่มเติม (ตั้งก่อนรัน):**

| ตัวแปร | ค่าเริ่มต้น | คำอธิบาย |
|--------|------------|----------|
| `GLPI_PORT` | `8080` | port ที่ต้องการ |
| `TUNNEL_TOKEN` | — | Cloudflare Tunnel token |
| `INSTALL_DIR` | `/opt/glpi-maintenance` | โฟลเดอร์ติดตั้ง |

---

## ติดตั้งทีละขั้นตอน (manual)

## ความต้องการของระบบ

| รายการ | เวอร์ชันขั้นต่ำ |
|--------|--------------|
| Docker Engine | 24.0+ |
| Docker Compose | v2.20+ |
| RAM | 2 GB (แนะนำ 4 GB) |
| Disk | 10 GB ว่าง |
| OS | Ubuntu 22.04 / Debian 12 / CentOS 9 หรือใหม่กว่า |

---

## ขั้นตอนที่ 1 — ติดตั้ง Docker

### Ubuntu / Debian
```bash
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER
newgrp docker
```

### CentOS / RHEL
```bash
sudo dnf install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
sudo systemctl enable --now docker
sudo usermod -aG docker $USER
newgrp docker
```

ตรวจสอบ:
```bash
docker --version
docker compose version
```

---

## ขั้นตอนที่ 2 — Clone โปรเจค

```bash
git clone https://github.com/jakkrawan1979/glpi-maintenance.git
cd glpi-maintenance
```

> ถ้า repo เป็น private ต้องใช้ token:
> ```bash
> git clone https://<GITHUB_TOKEN>@github.com/jakkrawan1979/glpi-maintenance.git
> ```

---

## ขั้นตอนที่ 3 — ตั้งค่า Environment

```bash
cp .env.example .env
nano .env
```

แก้ค่าต่อไปนี้:

```dotenv
GLPI_HTTP_PORT=8080           # port ที่ต้องการ (เปลี่ยนถ้า 8080 ถูกใช้อยู่)
GLPI_DB_PASSWORD=รหัสผ่านที่ซับซ้อน
DB_ROOT_PASSWORD=รหัสผ่านที่ซับซ้อน

# ถ้าจะใช้ Cloudflare Tunnel (ดูขั้นตอนที่ 6)
# CLOUDFLARE_TUNNEL_TOKEN=eyJ...
```

---

## ขั้นตอนที่ 4 — รัน Setup

```bash
chmod +x setup.sh backup.sh restore.sh tunnel-setup.sh notify/notify-config.sh
./setup.sh
```

สคริปต์จะ:
1. สร้าง Docker containers (GLPI + MariaDB)
2. รอ GLPI ติดตั้งอัตโนมัติ (~2-3 นาที)
3. ใส่ข้อมูลตั้งต้น (หมวดหมู่, แหล่งคำร้องขอ, ประเภทงาน)

เมื่อเสร็จเข้าระบบที่: **http://localhost:8080** (หรือ IP เครื่อง server)

---

## ขั้นตอนที่ 5 — นำเข้าข้อมูลเดิม (ถ้ามี)

> ข้ามขั้นตอนนี้ถ้าเริ่มใช้งานใหม่ตั้งแต่ต้น

### เตรียมไฟล์
วางไฟล์ MA.sql ไว้ที่ `import/MA.sql` แล้วแปลงเป็น JSONL:

```bash
docker compose exec -T db mariadb -uroot -p${DB_ROOT_PASSWORD} < import/MA.sql
# (แล้วรัน export script ถ้ามี)
```

### นำเข้า
```bash
cd import
pip3 install requests
# เปิด API ชั่วคราวใน GLPI: ตั้งค่า > API > เปิดใช้ REST API
python3 import_ma.py
python3 finish_setup.py
```

รหัสผ่านบัญชีทั้งหมดจะถูกบันทึกใน **CREDENTIALS.txt** (chmod 600)

---

## ขั้นตอนที่ 6 — เปิดให้เข้าจากอินเทอร์เน็ต (Cloudflare Tunnel)

วิธีนี้ปลอดภัยกว่าการเปิด port บน firewall — ใช้ได้ฟรีกับ Cloudflare

### สร้าง Tunnel
1. เปิด https://one.dash.cloudflare.com
2. Zero Trust → Networks → Tunnels → **Create a tunnel**
3. ตั้งชื่อ เช่น `glpi-maintenance`
4. เลือก **Cloudflared** → คัดลอก token (`eyJ...`)
5. เพิ่ม Public hostname:
   - Subdomain: `glpi`
   - Domain: `yourdomain.com`
   - Service: `http://glpi:80`

### เปิดใช้งาน
```bash
./tunnel-setup.sh --token <TOKEN_ที่คัดลอกมา>
```

### ตั้ง URL ใน GLPI
```bash
docker compose exec glpi php bin/console config:set url_base "https://glpi.yourdomain.com"
```

### ตรวจสอบ
```bash
docker compose --profile tunnel logs -f tunnel
```

---

## ขั้นตอนที่ 7 — ตั้งค่าการแจ้งเตือน

### Discord
```bash
# สร้าง Webhook ใน Discord: Server Settings → Integrations → Webhooks
./notify/notify-config.sh discord --url "https://discord.com/api/webhooks/XXX/YYY"
```

### LINE OA (Messaging API)
```bash
# สร้าง Channel ที่ https://developers.line.biz
# Messaging API tab → Issue Channel access token

# ส่งถึง userId เฉพาะ:
./notify/notify-config.sh line --token "TOKEN" --to "Uxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"

# หรือ broadcast ถึงผู้ติดตามทุกคน:
./notify/notify-config.sh line --token "TOKEN" --broadcast
```

> **LINE Notify ถูกยกเลิกแล้ว (พ.ค. 2025)** — ใช้ LINE Messaging API แทน

### เปิด/ปิดการแจ้งเตือน
```bash
./notify/notify-config.sh status        # ดูสถานะ
./notify/notify-config.sh disable all   # ปิดทั้งหมด
./notify/notify-config.sh enable discord # เปิดเฉพาะ Discord
```

---

## ขั้นตอนที่ 8 — ตั้งเวลา Backup อัตโนมัติ

```bash
# เพิ่มใน crontab (สำรองทุกวัน ตี 2)
(crontab -l 2>/dev/null; echo "0 2 * * * cd $(pwd) && ./backup.sh >> backups/backup.log 2>&1") | crontab -
```

ไฟล์ backup จะอยู่ที่ `backups/db-YYYYMMDD-HHMMSS.sql.gz`

### กู้คืน
```bash
./restore.sh backups/db-20261203-025640.sql.gz
```

---

## การจัดการ Container

```bash
# ดูสถานะ
docker compose ps

# ดู logs
docker compose logs -f glpi
docker compose logs -f db

# หยุด
docker compose down

# เริ่มใหม่
docker compose up -d

# อัปเดต GLPI
docker compose pull
docker compose up -d
```

---

## โครงสร้างบัญชีผู้ใช้

| กลุ่ม | บัญชี | สิทธิ์ |
|-------|-------|--------|
| ผู้ดูแล | `glpi` | ทุกอย่าง |
| ช่าง | nut, ford, jo, guy, mick, nueng | Technician — เห็นทุก Entity |
| ลูกค้า | cust01…cust19 | Self-Service — เห็นเฉพาะ Entity ตัวเอง |

รหัสผ่านทั้งหมดอยู่ใน `CREDENTIALS.txt` (สร้างหลัง `finish_setup.py`)

---

## แก้ปัญหาเบื้องต้น

### GLPI ไม่เปิด
```bash
docker compose ps          # ตรวจว่า container ทำงานอยู่
docker compose logs glpi   # ดู error
```

### ฐานข้อมูลไม่ตอบสนอง
```bash
docker compose restart db
docker compose logs db
```

### Webhook ไม่ส่ง
```bash
# ตรวจคิว
docker compose exec -T db mariadb -uglpi -p${GLPI_DB_PASSWORD} glpi \
  -e "SELECT id,itemtype,event,sent,response_code FROM glpi_queuedwebhooks ORDER BY id DESC LIMIT 10;"

# cron ทำงานอยู่หรือเปล่า
docker compose exec glpi php front/cron.php
```

### Tunnel ไม่เชื่อมต่อ
```bash
docker compose --profile tunnel logs tunnel
# ตรวจ token ใน .env: CLOUDFLARE_TUNNEL_TOKEN=
```

---

## ขั้นตอนที่ 9 — สร้าง QR Code สำหรับเครื่องคอมพิวเตอร์

ติดสติ๊กเกอร์บนเครื่องแต่ละเครื่อง — ช่างสแกนแล้วเปิดหน้าเครื่องใน GLPI ทันที

### เปิด API (ครั้งแรกครั้งเดียว)
```bash
docker compose exec glpi php bin/console config:set enable_api 1
docker compose exec -T db mariadb -uglpi -p$(grep GLPI_DB_PASSWORD .env | cut -d= -f2) glpi \
  -e "INSERT IGNORE INTO glpi_apiclients
        (name,is_active,ipv4_range_start,ipv4_range_end,app_token_date,date_creation,date_mod)
      VALUES ('QR-gen',1,0,4294967295,NOW(),NOW(),NOW());"
```

### สร้าง QR code
```bash
pip3 install qrcode[pil] pillow

# ทุกเครื่อง (ใช้ URL localhost)
python3 qr/generate_qr.py

# ถ้าใช้ Cloudflare Tunnel (แนะนำ — URL ที่ติดสติ๊กเกอร์ต้องเป็น public URL)
GLPI_BASE_URL="https://glpi.yourdomain.com" python3 qr/generate_qr.py

# กรองเฉพาะบริษัท
python3 qr/generate_qr.py --entity "ชื่อบริษัท"
```

### พิมพ์
เปิด `qr/output/qr-sheet.html` → Ctrl+P → A4, ไม่มีขอบ → ได้ 4 คอลัมน์ต่อหน้า
