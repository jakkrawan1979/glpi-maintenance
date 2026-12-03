#!/usr/bin/env python3
"""สร้าง QR Code ต่อเครื่องคอมพิวเตอร์ใน GLPI
   - สแกนแล้วเปิดหน้ารายละเอียดเครื่องใน GLPI (mobile-friendly)
   - สร้าง HTML sheet สำหรับพิมพ์สติ๊กเกอร์

ใช้:
  python3 qr/generate_qr.py                        # ทุกเครื่อง
  python3 qr/generate_qr.py --entity "บริษัท ก"   # กรองบริษัท
  python3 qr/generate_qr.py --out-dir /tmp/qr      # กำหนดโฟลเดอร์ output
"""

import argparse, base64, io, json, os, sys
import requests, qrcode
from PIL import Image

BASE_URL  = os.environ.get("GLPI_BASE_URL", "http://localhost:8080")
API_BASE  = BASE_URL.rstrip("/") + "/apirest.php"
GLPI_USER = os.environ.get("GLPI_USER", "glpi")
GLPI_PASS = os.environ.get("GLPI_PASS", "glpi")
HERE      = os.path.dirname(os.path.abspath(__file__))

ap = argparse.ArgumentParser()
ap.add_argument("--entity",  help="กรองชื่อ entity (บริษัท)")
ap.add_argument("--out-dir", default=os.path.join(HERE, "output"))
args = ap.parse_args()

os.makedirs(args.out_dir, exist_ok=True)

# ── API session ────────────────────────────────────────────────
s = requests.Session()
s.headers["Session-Token"] = s.get(f"{API_BASE}/initSession",
    auth=(GLPI_USER, GLPI_PASS)).json()["session_token"]
s.post(f"{API_BASE}/changeActiveEntities",
    json={"entities_id": "all", "is_recursive": True})


def api_get(path, **params):
    params.setdefault("range", "0-9999")
    r = s.get(f"{API_BASE}/{path}", params=params)
    if r.status_code == 206 or r.status_code == 200:
        return r.json()
    return []


# ── ดึงข้อมูล ────────────────────────────────────────────────
print("กำลังดึงข้อมูลเครื่อง...", flush=True)
computers = api_get("Computer",
    **{"searchText[is_deleted]": 0})

entities  = {e["id"]: e["name"] for e in api_get("Entity")}
locations = {l["id"]: l["name"] for l in api_get("Location")}

if args.entity:
    computers = [c for c in computers
                 if args.entity in entities.get(c.get("entities_id", 0), "")]

print(f"พบ {len(computers)} เครื่อง")


# ── สร้าง QR PNG (base64 สำหรับ embed ใน HTML) ────────────────
def make_qr_b64(url: str, size: int = 180) -> str:
    qr = qrcode.QRCode(
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=4, border=2)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    img = img.resize((size, size), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


# ── HTML sheet ────────────────────────────────────────────────
CSS = """
* { margin:0; padding:0; box-sizing:border-box; }
body { font-family: 'Sarabun', sans-serif; background:#fff; }
.grid {
  display: grid;
  grid-template-columns: repeat(4, 55mm);
  gap: 3mm;
  padding: 8mm;
}
.card {
  width: 55mm; height: 38mm;
  border: 0.5pt solid #ccc;
  border-radius: 2mm;
  display: flex; flex-direction: row;
  align-items: center;
  padding: 2mm;
  gap: 2mm;
  page-break-inside: avoid;
}
.qr img { width: 28mm; height: 28mm; flex-shrink:0; }
.info { font-size: 7pt; line-height: 1.5; overflow:hidden; }
.info .name { font-weight: bold; font-size: 8pt;
              white-space: nowrap; overflow: hidden;
              text-overflow: ellipsis; max-width: 22mm; }
.info .sub  { color: #555; }
@media print {
  @page { size: A4; margin: 0; }
  .grid { padding: 8mm; }
}
"""

rows_html = []
for c in sorted(computers, key=lambda x: (x.get("entities_id",0), x.get("name",""))):
    cid   = c["id"]
    name  = c.get("name", f"id:{cid}")
    ent   = entities.get(c.get("entities_id", 0), "—")
    loc   = locations.get(c.get("locations_id", 0), "—")
    asset = c.get("otherserial") or c.get("serial") or f"#{cid}"
    url   = f"{BASE_URL}/front/computer.form.php?id={cid}"
    qr_b64 = make_qr_b64(url)

    rows_html.append(f"""
<div class="card">
  <div class="qr"><img src="data:image/png;base64,{qr_b64}"></div>
  <div class="info">
    <div class="name" title="{name}">{name}</div>
    <div class="sub">🏢 {ent[:18]}</div>
    <div class="sub">📍 {loc[:18]}</div>
    <div class="sub">🔖 {asset}</div>
  </div>
</div>""")

    # บันทึก PNG แยกด้วย
    png_path = os.path.join(args.out_dir, f"qr_{cid}_{name[:30].replace('/','-')}.png")
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M,
                       box_size=10, border=4)
    qr.add_data(url)
    qr.make(fit=True)
    qr.make_image().save(png_path)

entity_label = f" — {args.entity}" if args.entity else ""
html = f"""<!DOCTYPE html>
<html lang="th">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>QR Codes เครื่องคอมพิวเตอร์{entity_label}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Sarabun:wght@400;700&display=swap" rel="stylesheet">
<style>{CSS}</style>
</head>
<body>
<div class="grid">
{''.join(rows_html)}
</div>
</body>
</html>"""

out_html = os.path.join(args.out_dir, "qr-sheet.html")
with open(out_html, "w", encoding="utf-8") as f:
    f.write(html)

print(f"\n✓ สร้าง QR code {len(rows_html)} รายการ")
print(f"  PNG แยก   : {args.out_dir}/qr_*.png")
print(f"  Sheet พิมพ์: {out_html}")
print(f"\nวิธีพิมพ์สติ๊กเกอร์:")
print(f"  เปิด {out_html} ในเบราว์เซอร์ → Ctrl+P → A4, No margins")
print(f"\nหมายเหตุ: URL ในรูปใช้ BASE_URL='{BASE_URL}'")
print(f"  ถ้าใช้ Cloudflare Tunnel ให้ตั้ง:")
print(f"  export GLPI_BASE_URL='https://glpi.yourdomain.com' && python3 qr/generate_qr.py")
