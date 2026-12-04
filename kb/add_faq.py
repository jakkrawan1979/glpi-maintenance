#!/usr/bin/env python3
"""สร้าง/อัปเดต FAQ ภาษาไทยในเมนู "ถาม-ตอบ" ของ GLPI จาก kb/faq_th.py (รันซ้ำได้ ไม่สร้างซ้ำ)
ใช้: python3 kb/add_faq.py     (อ่านรหัส glpi จาก CREDENTIALS.txt หรือ GLPI_ADMIN_PASS)
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glpi_api import Api
from faq_th import ROOT, TOPICS

api = Api()
root_id = int(api.call("GET", "getGlpiConfig")["cfg_glpi"]["root_knowbaseitems_id"])
existing = {i["name"]: i["id"] for i in api.call("GET", "KnowbaseItem?range=0-999") or []}


def ensure_visible(kid):
    links = api.call("GET", f"KnowbaseItem/{kid}/Entity_KnowbaseItem") or []
    if not any(l.get("entities_id") == 0 and l.get("is_recursive") for l in links):
        api.call("POST", "Entity_KnowbaseItem", {"input": {"knowbaseitems_id": kid, "entities_id": 0, "is_recursive": 1}})


def upsert(name, answer, parent):
    data = {"name": name, "answer": answer.strip(), "is_faq": 1, "_parents": [parent]}
    if name in existing:
        kid = existing[name]
        api.call("PUT", f"KnowbaseItem/{kid}", {"input": data})
        state = "อัปเดต"
    else:
        kid = api.call("POST", "KnowbaseItem", {"input": data})["id"]
        state = "สร้าง"
    ensure_visible(kid)
    return kid, state


api.call("PUT", f"KnowbaseItem/{root_id}", {"input": {"name": ROOT["name"], "answer": ROOT["answer"]}})

count = {"สร้าง": 0, "อัปเดต": 0}
for topic, intro, items in TOPICS:
    tid, st = upsert(topic, intro, root_id)
    count[st] += 1
    for q, a in items:
        _, st = upsert(q, a, tid)
        count[st] += 1
    print(f"✓ {topic} ({len(items)} คำถาม)")
print(f"เสร็จ: สร้าง {count['สร้าง']} / อัปเดต {count['อัปเดต']} รายการ — ดูได้ที่เมนู ถาม-ตอบ")
