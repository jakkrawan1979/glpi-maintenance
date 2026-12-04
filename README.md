# ระบบ Maintenance Computer (GLPI 12)

## ติดตั้งบน Server (อัตโนมัติ)

> repo นี้เป็น **private** — ต้องใช้ GitHub Token ในการ clone

```bash
# 1) clone โปรเจค
git clone https://<GITHUB_TOKEN>@github.com/jakkrawan1979/glpi-maintenance.git /opt/glpi-maintenance
cd /opt/glpi-maintenance

# 2) รัน script ติดตั้งอัตโนมัติ (ต้องใช้ root)
sudo bash install-server.sh
```

**พร้อม Cloudflare Tunnel ในคำสั่งเดียว:**
```bash
git clone https://<GITHUB_TOKEN>@github.com/jakkrawan1979/glpi-maintenance.git /opt/glpi-maintenance \
  && cd /opt/glpi-maintenance \
  && TUNNEL_TOKEN="eyJ..." sudo -E bash install-server.sh
```

script จะ: ติดตั้ง Docker → clone/update repo → สร้าง `.env` → รัน GLPI → ตั้ง cron backup ทุกวัน ตี 2

ดูรายละเอียดทุกขั้นตอนได้ที่ [INSTALL.md](INSTALL.md)

---

เปิดใช้งาน (local): `./setup.sh` แล้วเข้า http://localhost:8080  (รหัสผ่านอยู่ใน `CREDENTIALS.txt` — เก็บให้ดี/ลบเมื่อแจกจ่ายแล้ว)

## ผู้ใช้
| กลุ่ม | บัญชี | สิทธิ์ |
|---|---|---|
| ผู้ดูแล | `glpi` | ทุกอย่าง |
| ช่าง 6 คน | nut, ford, jo, guy, mick, nueng | Technician เห็นทุกบริษัท |
| ลูกค้า 17 บริษัท | cust01…cust19 | Self-Service เห็นเฉพาะ Ticket ของบริษัทตัวเอง + แจ้งซ่อมออนไลน์ได้ |
บัญชีตัวอย่างเดิม (tech/normal/post-only) ถูกปิดแล้ว

## การแจ้งซ่อม
- **ออนไลน์:** ลูกค้าล็อกอิน > แค็ตตาล็อกบริการ > "แจ้งซ่อม / แจ้งปัญหา"
- **Walk-in / โทร:** ช่างกด + สร้างใบแจ้งซ่อม แล้วเลือก "แหล่งคำร้องขอ" = Walk-in / โทรศัพท์
- **PM ตามรอบ:** สร้างอัตโนมัติ 14 วันก่อนถึงกำหนด (1 มี.ค., 1 ก.ค., 1 พ.ย. ทุกปี ต่อบริษัท) ที่เมนู ใบแจ้งซ่อมแบบวนซ้ำ

## ข้อมูลที่นำเข้า (`import/`)
MA.sql → 17 Entity, 108 Location, 416 Computer, 1,857 Ticket (ปิดแล้ว, ผูกเครื่อง+ช่าง). `import_ma.py` ทำซ้ำได้ / `--wipe` ลบ

## การแจ้งเตือน Discord / LINE OA

Webhook 6 รายการถูกสร้างไว้แล้วใน GLPI (ปิดอยู่ รอตั้งค่า URL/token):

| # | ชื่อ | เหตุการณ์ |
|---|------|-----------|
| 1–3 | Discord – … | ใบแจ้งซ่อมใหม่ / อัปเดต / ข้อความตอบกลับ |
| 4–6 | LINE OA – … | เดียวกัน ส่งผ่าน Messaging API |

### ตั้งค่า Discord
```bash
./notify/notify-config.sh discord --url "https://discord.com/api/webhooks/XXX/YYY"
```

### ตั้งค่า LINE OA (Messaging API)
```bash
# ส่งถึง userId เฉพาะ:
./notify/notify-config.sh line --token "Channel-Access-Token" --to "Uxxxxxxxx"

# หรือ broadcast ถึงผู้ติดตามทุกคน:
./notify/notify-config.sh line --token "Channel-Access-Token" --broadcast
```
> **LINE Notify ถูกยกเลิก พ.ค. 2025** — ใช้ LINE Messaging API แทน
> สร้าง Channel Access Token ที่: https://developers.line.biz > Messaging API channel > Messaging API tab

### เปิด/ปิดแต่ละช่องทาง
```bash
./notify/notify-config.sh status          # ดูสถานะ
./notify/notify-config.sh disable discord # ปิด Discord ชั่วคราว
./notify/notify-config.sh enable all      # เปิดทั้งหมด
```

### ตั้งค่าด้วยมือ (UI)
ตั้งค่า > Webhooks — แก้ URL และเปิด is_active ต่อรายการ

### หมายเหตุ
- Webhook ส่งผ่าน cron ทุก ~1 นาที (cron รันอยู่ใน container glpi อัตโนมัติ)
- "อัปเดตใบแจ้งซ่อม" จะ fire ทุกครั้งที่มีการแก้ไข รวมถึงมอบหมายงานและปิดงาน — ถ้ารับมากเกินไปสามารถปิดได้: `./notify/notify-config.sh disable discord` แล้วเปิดเฉพาะ id ที่ต้องการใน UI
- เนื้อหา Twig template อยู่ใน `notify/add_webhooks.py` (แก้แล้วรันใหม่เพื่อ recreate)

## Cloudflare Tunnel (เปิดอินเทอร์เน็ตแบบปลอดภัย)

ใช้ Cloudflare Tunnel แทน reverse proxy ทั่วไป — ไม่ต้องเปิด port บน firewall เลย

```bash
./tunnel-setup.sh           # ดูขั้นตอน
./tunnel-setup.sh --token <TUNNEL_TOKEN>   # ตั้งค่าและสตาร์ท
```

ขั้นตอนสร้าง token:
1. https://one.dash.cloudflare.com > Zero Trust > Networks > Tunnels > Create
2. ตั้ง Public hostname: `glpi.yourdomain.com` → Service: `http://glpi:80`
3. คัดลอก token มาใส่ `--token`
4. ตั้ง URL ใน GLPI:
   ```bash
   docker compose exec glpi php bin/console config:set url_base "https://glpi.yourdomain.com"
   ```

เมื่อใช้ tunnel แล้ว Webhook Discord/LINE จะทำงานได้ทันที (GLPI ส่งออกสาธารณะ ไม่ติดบล็อก private IP)

## อัปเดตโปรเจคจาก GitHub

```bash
cd /opt/glpi-maintenance
git pull
```

ถ้า branch diverged (มี local commit ค้างอยู่):
```bash
git reset --hard origin/main
git pull
```

หลัง pull แล้วถ้ามีการเปลี่ยนแปลง docker-compose หรือ config:
```bash
docker compose up -d
```

เปลี่ยนโลโก้และข้อความท้ายหน้า login (หน้า login + เมนูด้านข้าง + เมนูย่อ — เก็บใน DB ไม่หายเมื่อ recreate container):
```bash
./logo/apply_logo.sh
```
แล้วกด Ctrl+Shift+R ที่หน้าเว็บ

ใช้ไฟล์ PNG (พื้นโปร่งใส) 4 ไฟล์ใน `logo/output/` — ถ้าจะเปลี่ยนโลโก้ ให้แทนที่ไฟล์ชื่อเดิมแล้วรันสคริปต์ใหม่:

| ไฟล์ | ใช้ที่ |
|---|---|
| `logo_web.png` | หน้า login (พื้นขาว) — แนะนำกว้าง ~600px |
| `logo_web_light.png` | เมนูด้านข้าง (พื้นเข้ม) — ตัวอักษรสีขาว ~400px |
| `logo_icon.png` / `logo_icon_light.png` | เมนูแบบย่อ — ไอคอนสี่เหลี่ยม ~96px |

ข้อความท้ายหน้า login (ชื่อบริษัท ที่อยู่ เบอร์โทร) แก้ได้ที่ `FOOTER_LINES` ด้านบนของ `logo/apply_logo.sh` แล้วรันใหม่

> GLPI 12 ไม่ได้อ่านไฟล์ใน `public/pics/logos/` โดยตรง การ `docker cp` ทับไฟล์จึงไม่ได้ผล

## คำถามที่พบบ่อย (FAQ) สำหรับลูกค้า

FAQ ภาษาไทย 21 ข้อ (4 หมวด: การแจ้งซ่อม / การติดตามสถานะ / งาน PM / บัญชีผู้ใช้) แสดงที่เมนู **ถาม-ตอบ** ของลูกค้า และค้นหาได้จากช่องค้นหาหน้าหลัก

```bash
python3 kb/add_faq.py        # สร้าง/อัปเดต FAQ (รันซ้ำได้ ไม่สร้างซ้ำ)
```
- แก้เนื้อหาที่ `kb/faq_th.py` แล้วรันใหม่ — ข้อที่ชื่อเดิมจะถูกอัปเดต
- ใช้รหัส `glpi` จาก `CREDENTIALS.txt` (หรือ `GLPI_ADMIN_PASS=... python3 kb/add_faq.py`)
- เนื้อหาตรวจกับระบบจริงแล้ว ถ้าเปลี่ยนการตั้งค่า (เช่น เปิดอีเมลแจ้งเตือน, ปิดงานอัตโนมัติ, รอบ PM) ให้แก้ข้อที่เกี่ยวข้องด้วย

## ดูแลระบบ
- สำรอง: `./backup.sh` (ตั้ง cron ได้) / กู้คืน: `./restore.sh backups/db-….sql.gz`
- อัปเดต GLPI: แก้ tag ใน docker-compose.yml แล้ว `docker compose pull && docker compose up -d`
- SMTP: ตั้งค่า > การแจ้งเตือน > อีเมล (ถ้าต้องการส่งอีเมลด้วย)
