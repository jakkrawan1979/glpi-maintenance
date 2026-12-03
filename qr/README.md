# QR Code สำหรับเครื่องคอมพิวเตอร์

สร้าง QR code ต่อเครื่อง — สแกนแล้วเปิดหน้ารายละเอียดเครื่องใน GLPI ทันที
เหมาะสำหรับติดสติ๊กเกอร์บนเครื่อง เพื่อให้ช่างค้นหาข้อมูลและสร้างใบแจ้งซ่อมได้เร็ว

## การใช้งาน

### 1. เปิด GLPI REST API (ครั้งแรกครั้งเดียว)

```bash
docker compose exec glpi php bin/console config:set enable_api 1
docker compose exec -T db mariadb -uglpi -p$(grep GLPI_DB_PASSWORD .env | cut -d= -f2) glpi \
  -e "INSERT IGNORE INTO glpi_apiclients
        (name,is_active,ipv4_range_start,ipv4_range_end,app_token_date,date_creation,date_mod)
      VALUES ('QR-gen',1,0,4294967295,NOW(),NOW(),NOW());"
```

### 2. สร้าง QR code

```bash
# ทุกเครื่อง (416+ เครื่อง)
pip3 install qrcode[pil] pillow
python3 qr/generate_qr.py

# กรองเฉพาะบริษัท
python3 qr/generate_qr.py --entity "ชื่อบริษัท"

# ถ้าใช้ Cloudflare Tunnel (URL สาธารณะ)
GLPI_BASE_URL="https://glpi.yourdomain.com" python3 qr/generate_qr.py
```

### 3. พิมพ์สติ๊กเกอร์

เปิด `qr/output/qr-sheet.html` ในเบราว์เซอร์ → Ctrl+P → A4, ไม่มีขอบ
ได้ 4 คอลัมน์ × หลายแถว ขนาดการ์ด 55×38 mm ต่อใบ

## รูปแบบ QR code

```
URL: https://glpi.yourdomain.com/front/computer.form.php?id={id}
```

แสดงข้อมูลในการ์ด:
- ชื่อผู้ใช้เครื่อง (name)
- บริษัท (entity)
- แผนก/ที่ตั้ง (location)
- รหัสเครื่อง (asset tag / serial)

## Output

```
qr/output/
├── qr-sheet.html          ← เปิดพิมพ์ในเบราว์เซอร์
├── qr_1_ชื่อ.png          ← PNG แยกต่อเครื่อง
├── qr_2_ชื่อ.png
└── ...
```
