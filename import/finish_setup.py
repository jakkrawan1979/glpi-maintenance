#!/usr/bin/env python3
"""ขั้นตอนสุดท้ายหลังนำเข้า MA.sql (ใช้ API ชั่วคราว):
  1) เปลี่ยนรหัสผ่านผู้ดูแล + ปิดบัญชีตัวอย่าง
  2) สร้างบัญชีช่างจากรายชื่อผู้ตรวจสอบ + ผูกเป็นผู้รับผิดชอบ Ticket เดิม
  3) สร้างบัญชีลูกค้าต่อ Entity (เห็นเฉพาะบริษัทตัวเอง)
  4) สร้าง Template + Ticket ตามรอบ PM (มี.ค./ก.ค./พ.ย.) ต่อลูกค้า
เขียนรหัสผ่านลง ../CREDENTIALS.txt (chmod 600)
"""
import json, os, re, secrets, string, subprocess, requests

BASE = "http://localhost:8080/apirest.php"
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OLD = ("glpi", os.environ.get("GLPI_OLD_PASS", "glpi"))

s = requests.Session()
s.headers["Session-Token"] = s.get(f"{BASE}/initSession", auth=OLD).json()["session_token"]
s.post(f"{BASE}/changeActiveEntities", json={"entities_id": "all", "is_recursive": True})


def api(m, p, **kw):
    r = s.request(m, f"{BASE}/{p}", **kw)
    if r.status_code >= 400:
        raise RuntimeError(f"{m} {p} -> {r.status_code} {r.text[:300]}")
    return r.json()


def pw():
    a = string.ascii_letters + string.digits
    return "".join(secrets.choice(a) for _ in range(12)) + "-" + secrets.choice(string.digits) + secrets.choice(string.ascii_uppercase)


def find(kind, name):
    for r in api("GET", kind, params={"searchText[name]": name, "range": "0-50"}):
        if r["name"] == name:
            return r["id"]


cred = []
state = json.load(open(os.path.join(HERE, "state.json")))
rows = [json.loads(l) for l in open(os.path.join(HERE, "ma.jsonl"), encoding="utf-8")]

# ---------- 1) ผู้ดูแล + ปิดบัญชีตัวอย่าง ----------
admin_pw = pw()
api("PUT", "User/2", json={"input": {"password": admin_pw, "password2": admin_pw, "current_password": OLD[1]}})
cred.append(("ผู้ดูแลระบบ (Super-Admin)", "glpi", admin_pw))
OLD = ("glpi", admin_pw)
for uid in (3, 4, 5):  # post-only, tech, normal
    api("PUT", f"User/{uid}", json={"input": {"is_active": 0}})

# ---------- 2) บัญชีช่าง ----------
TECH_LOGIN = {"นัท": "nut", "ฟอร์ด": "ford", "โจ้": "jo", "กาย": "guy", "มิ๊ก": "mick", "เหน่ง": "nueng"}
tech_id = {}
for th, login in TECH_LOGIN.items():
    p = pw()
    uid = find("User", login) or api("POST", "User", json={"input": {
        "name": login, "realname": th, "password": p, "password2": p, "language": "th_TH",
        "entities_id": 0, "_profiles_id": 6, "_entities_id": 0, "_is_recursive": 1}})["id"]
    api("POST", "Profile_User", json={"input": {"users_id": uid, "profiles_id": 6, "entities_id": 0, "is_recursive": 1}}) \
        if not api("GET", f"User/{uid}/Profile_User") else None
    tech_id[th] = uid
    cred.append((f"ช่าง {th} (Technician)", login, p))

# ผูกช่างเป็นผู้รับผิดชอบ Ticket เดิม (ตรง SQL: Ticket ปิดแล้วแก้ผ่าน API ไม่ได้)
sql = ["INSERT IGNORE INTO glpi_tickets_users (tickets_id,users_id,type,use_notification) VALUES"]
vals = []
for r in rows:
    t, u = state["tickets"].get(r["doc"]), tech_id.get(r["tech"].strip())
    if t and u:
        vals.append(f"({t},{u},2,0)")
open(os.path.join(HERE, "assign_techs.sql"), "w").write(sql[0] + ",".join(vals) + ";\n")

# ---------- 3) บัญชีลูกค้าต่อ Entity ----------
ents = api("GET", "Entity", params={"range": "0-100"})
ents = [e for e in ents if e["id"] != 0]
for n, e in enumerate(sorted(ents, key=lambda x: x["id"]), 1):
    login = f"cust{e['id']:02d}"
    p = pw()
    uid = find("User", login)
    if not uid:
        uid = api("POST", "User", json={"input": {
            "name": login, "realname": e["name"], "password": p, "password2": p,
            "language": "th_TH", "entities_id": e["id"]}})["id"]
        api("POST", "Profile_User", json={"input": {"users_id": uid, "profiles_id": 1, "entities_id": e["id"], "is_recursive": 0}})
        cred.append((f"ลูกค้า: {e['name']}", login, p))

# ---------- 4) PM ตามรอบ ----------
cat = find("ITILCategory", "ทำความสะอาด / ตรวจเช็กเครื่อง")
rt = find("RequestType", "ช่างพบระหว่างตรวจเช็ก (PM)")
tpl = find("TicketTemplate", "PM ตามรอบ") or api("POST", "TicketTemplate", json={"input": {
    "name": "PM ตามรอบ", "entities_id": 0, "is_recursive": 1}})["id"]
pre = {7: cat, 14: 2, 9: rt,
       21: "<p>งานบำรุงรักษาตามรอบ (PM) รายการที่ต้องทำต่อเครื่อง:</p><ul><li>เป่าฝุ่น / ทำความสะอาดคอมพิวเตอร์</li>"
           "<li>ตรวจสอบจุดเสียฮาร์ดดิสก์</li><li>จัดเรียงข้อมูลฮาร์ดดิสก์</li><li>ตรวจสอบไวรัสและอัปเดตการป้องกัน</li>"
           "<li>ตรวจเครื่องสำรองไฟ</li></ul><p>ลูกค้าเซ็นรับงานหลังตรวจเสร็จ</p>"}
if not api("GET", f"TicketTemplate/{tpl}/TicketTemplatePredefinedField"):
    for fnum, v in pre.items():
        api("POST", "TicketTemplatePredefinedField", json={"input": {"tickettemplates_id": tpl, "num": fnum, "value": v}})

ROUNDS = [("รอบ 1 (มีนาคม)", "2027-03-01 08:00:00"), ("รอบ 2 (กรกฎาคม)", "2027-07-01 08:00:00"),
          ("รอบ 3 (พฤศจิกายน)", "2027-11-01 08:00:00")]
nrec = 0
for e in ents:
    for label, begin in ROUNDS:
        name = f"PM {label} - {e['name']}"
        if find("TicketRecurrent", name):
            continue
        api("POST", "TicketRecurrent", json={"input": {
            "name": name, "entities_id": e["id"], "is_active": 1, "tickettemplates_id": tpl,
            "begin_date": begin, "periodicity": "1YEAR", "create_before": 14 * 86400}})
        nrec += 1
print("recurrent created:", nrec)

# ---------- เก็บรหัสผ่าน ----------
path = os.path.join(ROOT, "CREDENTIALS.txt")
with open(path, "a", encoding="utf-8") as f:
    f.write("# รหัสผ่านที่ระบบสร้างให้ (เปลี่ยนได้ที่ ตั้งค่า > ผู้ใช้) ห้ามส่งต่อในที่สาธารณะ\n")
    for role, u, p in cred:
        f.write(f"{role}\t{u}\t{p}\n")
os.chmod(path, 0o600)
print("accounts:", len(cred), "->", path)
