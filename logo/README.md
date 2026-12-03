# Logo Generator

## ไฟล์
| ไฟล์ | คำอธิบาย |
|------|----------|
| `source.png` | ต้นฉบับโลโก้ (B&W geometric) |
| `logo_preview.png` | ตัวอย่างผลลัพธ์ |
| `generate_logo.py` | script สร้าง logo — แก้ CONFIG แล้วรันได้เลย |
| `output/logo.png` | ผลลัพธ์ที่สร้างแล้ว |

## วิธีใช้
```bash
# ติดตั้ง dependency (ครั้งแรกครั้งเดียว)
pip3 install pillow scipy --break-system-packages

# รันสร้าง logo
python3 logo/generate_logo.py
```

## ปรับแต่ง
แก้ค่าใน `CONFIG` ของ `generate_logo.py`:
- `center_text` / `sub_text` / `arc_text` — เปลี่ยนข้อความ
- `bg_inner` / `bg_outer` — สีพื้นหลัง (RGB)
- `ring_colors` — สีวงแหวนนอก
- `gear_color` / `wrench1_color` / `wrench2_color` — สีองค์ประกอบ
- `show_wrench` / `show_gears` / `show_circuit` — เปิด/ปิดส่วนต่างๆ

## ใส่ใน GLPI
```bash
docker cp logo/output/logo.png glpi-maintenance-glpi-1:/var/www/glpi/public/pics/logos/logo-GLPI-250-white.png
```
