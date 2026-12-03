#!/usr/bin/env python3
"""นำเข้าบันทึก PM (MA.sql -> ma.jsonl) เข้า GLPI ผ่าน REST API

  ลูกค้า        -> Entity (ลูกของ Root)
  แผนก          -> Location (ใน Entity ของลูกค้า)
  เครื่อง (id)  -> Computer
  แถว PM        -> Ticket (ปิดแล้ว) ผูกกับ Computer

ใช้:  python3 import_ma.py [--limit N] [--wipe]
ทำซ้ำได้: เก็บ map ไว้ใน import/state.json, ข้ามรายการที่นำเข้าแล้ว
"""
import argparse, json, os, re, sys, collections, requests

BASE = os.environ.get("GLPI_URL", "http://localhost:8080/apirest.php")
AUTH = (os.environ.get("GLPI_USER", "glpi"), os.environ.get("GLPI_PASS", "glpi"))
HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HERE, "state.json")

ap = argparse.ArgumentParser()
ap.add_argument("--limit", type=int)
ap.add_argument("--wipe", action="store_true", help="ลบสิ่งที่นำเข้าไว้ตาม state.json แล้วจบ")
args = ap.parse_args()

s = requests.Session()
tok = s.get(f"{BASE}/initSession", auth=AUTH).json()["session_token"]
s.headers["Session-Token"] = tok
s.post(f"{BASE}/changeActiveEntities", json={"entities_id": "all", "is_recursive": True})


def api(method, path, **kw):
    r = s.request(method, f"{BASE}/{path}", **kw)
    if r.status_code >= 400:
        raise RuntimeError(f"{method} {path} -> {r.status_code} {r.text[:300]}")
    return r.json()


def create(_kind, **fields):
    out = api("POST", _kind, json={"input": fields})
    return out["id"]


def search_id(itemtype, name, extra=None):
    r = api("GET", itemtype, params={"searchText[name]": name, "range": "0-50", "is_deleted": 0})
    for row in r:
        if row["name"] == name:
            return int(row["id"])
    return None


state = json.load(open(STATE)) if os.path.exists(STATE) else {"entities": {}, "locations": {}, "computers": {}, "tickets": {}}

if args.wipe:
    for kind, itemtype in (("tickets", "Ticket"), ("computers", "Computer"), ("locations", "Location"), ("entities", "Entity")):
        for k, i in state[kind].items():
            requests.Session()
            s.delete(f"{BASE}/{itemtype}/{i}", params={"force_purge": 1})
    os.remove(STATE)
    print("wiped")
    sys.exit(0)

rows = [json.loads(l) for l in open(os.path.join(HERE, "ma.jsonl"), encoding="utf-8")]
if args.limit:
    rows = rows[: args.limit]


def ckey(n):  # รวมชื่อลูกค้าที่พิมพ์ต่างกันเล็กน้อย
    n = n.replace(" ", "").replace("ํา", "ำ").replace("มาเก็ต", "มาร์เก็ต")
    return n


# ชื่อแสดงผล = รูปแบบที่พบบ่อยที่สุดของแต่ละกลุ่ม
variants = collections.defaultdict(collections.Counter)
for r in rows:
    variants[ckey(r["cust"])][r["cust"].replace("ํา", "ำ")] += 1
cust_name = {k: v.most_common(1)[0][0] for k, v in variants.items()}

# ค่าอ้างอิงใน GLPI
cat_pm = search_id("ITILCategory", "ทำความสะอาด / ตรวจเช็กเครื่อง")
rt_pm = search_id("RequestType", "ช่างพบระหว่างตรวจเช็ก (PM)")
assert cat_pm and rt_pm, (cat_pm, rt_pm)

# เครื่อง: ข้อมูลล่าสุดของแต่ละ id
dev_latest = {}
for r in rows:  # rows เรียงตามวันที่อยู่แล้ว
    dev_latest[r["dev"]] = r

n_ent = n_loc = n_pc = n_tk = 0


def entity_id(r):
    global n_ent
    k = ckey(r["cust"])
    if k not in state["entities"]:
        state["entities"][k] = search_id("Entity", cust_name[k]) or create(
            "Entity", name=cust_name[k], entities_id=0, comment="นำเข้าจาก MA.sql (service_team_v1)")
        n_ent += 1
        s.post(f"{BASE}/changeActiveEntities", json={"entities_id": "all", "is_recursive": True})
    return state["entities"][k]


def location_id(eid, dept):
    global n_loc
    d = re.sub(r"\s+", " ", dept.strip())
    if not d:
        return 0
    k = f"{eid}|{d.lower()}"
    if k not in state["locations"]:
        state["locations"][k] = create("Location", name=d, entities_id=eid)
        n_loc += 1
    return state["locations"][k]


def computer_id(dev, r):
    global n_pc
    if dev not in state["computers"]:
        last = dev_latest[dev]
        eid = entity_id(last)
        did, _, mac = dev.partition(": ")
        state["computers"][dev] = create(
            "Computer", name=last["user"].strip(), entities_id=eid,
            locations_id=location_id(eid, last["dept"]), otherserial=did,
            comment=f"MAC: {mac}\nรหัสเครื่องในระบบเดิม: {did}\nแผนก: {last['dept']}")
        n_pc += 1
    return state["computers"][dev]


def save():
    json.dump(state, open(STATE, "w"), ensure_ascii=False)


def run():
  global n_tk
  for i, r in enumerate(rows, 1):
    if r["doc"] in state["tickets"]:
        continue
    eid = entity_id(r)
    pc = computer_id(r["dev"], r)
    checks = [c.strip() for c in r["checks"].split(",") if c.strip()]
    body = [f"<p><b>รอบบริการ {r['svc']}</b> &nbsp;|&nbsp; เลขที่เอกสารเดิม: {r['doc']}</p>",
            f"<p>เครื่อง: {r['user']} &nbsp;|&nbsp; แผนก: {r['dept']}</p>",
            "<p>รายการที่ตรวจ/ดำเนินการ:</p><ul>" + "".join(f"<li>{c}</li>" for c in checks) + "</ul>",
            f"<p>สถานะหลังตรวจ: <b>{r['status']}</b></p>",
            f"<p>ผู้ตรวจสอบ: {r['tech']}</p>"]
    if r["note"]:
        body.append(f"<p>หมายเหตุ: {r['note']}</p>")
    body.append(f"<p>ไฟล์ลายเซ็นลูกค้า (ระบบเดิม): {r['sig']}</p>")
    tid = create(
        "Ticket", name=f"PM รอบที่ {r['svc']} - {r['user'].strip()}"[:250],
        content="".join(body), entities_id=eid, type=2, status=6,
        itilcategories_id=cat_pm, requesttypes_id=rt_pm,
        locations_id=location_id(eid, r["dept"]),
        urgency=2, impact=2, priority=2, items_id={"Computer": [pc]},
        date=r["date"], date_creation=r["date"], date_mod=r["date"],
        solvedate=r["date"], closedate=r["date"])
    state["tickets"][r["doc"]] = tid
    n_tk += 1
    if i % 100 == 0:
        save()
        print(f"{i}/{len(rows)}", flush=True)


try:
    run()
finally:
    save()
print(f"entities+{n_ent} locations+{n_loc} computers+{n_pc} tickets+{n_tk}")
