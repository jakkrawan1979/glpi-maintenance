#!/usr/bin/env python3
"""สร้าง Webhook แจ้งเตือน Discord + LINE OA (ปิดอยู่ รอใส่ URL/โทเคน) รันซ้ำได้"""
import os, subprocess, sys, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
env = dict(l.strip().split("=", 1) for l in open(os.path.join(ROOT, ".env")) if "=" in l and not l.startswith("#"))
BASE = os.environ.get("GLPI_BASE_URL", "http://localhost:8080")


def sql(q, out=False):
    r = subprocess.run(["docker", "compose", "exec", "-T", "db", "mariadb", "-uglpi", f"-p{env['GLPI_DB_PASSWORD']}",
                        env["GLPI_DB_NAME"], "--default-character-set=utf8mb4", "-N", "-B", "-e", q],
                       cwd=ROOT, capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr)
    return r.stdout


def q(s):
    return "'" + s.replace("\\", "\\\\").replace("'", "\\'") + "'"


# ข้อความ (\n ในเทมเพลตคือขึ้นบรรทัดใหม่ตาม JSON)
LINK = BASE + "/front/ticket.form.php?id={{{{ item.id }}}}"
TICKET_TXT = ("{title}\\n[{{{{ item.entity.name|replace({{\"&quot;\": \"'\", \"&#039;\": \"'\", \"&amp;\": \"&\", \"\\\\\": \" \"}}) }}}}] #{{{{ item.id }}}} {{{{ item.name|replace({{\"&quot;\": \"'\", \"&#039;\": \"'\", \"&amp;\": \"&\", \"\\\\\": \" \"}}) }}}}\\n"
              "สถานะ: {{{{ item.status.name }}}}  หมวด: {{{{ item.category.name|replace({{\"&quot;\": \"'\", \"&#039;\": \"'\", \"&amp;\": \"&\", \"\\\\\": \" \"}}) }}}}\\n" + LINK)
FOLLOW_TXT = ("{title}\\n[{{{{ parent_item.entity.name|replace({{\"&quot;\": \"'\", \"&#039;\": \"'\", \"&amp;\": \"&\", \"\\\\\": \" \"}}) }}}}] #{{{{ parent_item.id }}}} {{{{ parent_item.name|replace({{\"&quot;\": \"'\", \"&#039;\": \"'\", \"&amp;\": \"&\", \"\\\\\": \" \"}}) }}}}\\n"
              "{{{{ item.content|replace({{\"</p>\": \" \", \"<br>\": \" \", \"<br />\": \" \", \"\\n\": \" \", \"\\r\": \" \"}})|striptags|replace({{\"&quot;\": \"'\", \"&#039;\": \"'\", \"&amp;\": \"&\", \"&nbsp;\": \" \", \"\\\\\": \" \"}})|slice(0,200) }}}}\\n"
              + BASE + "/front/ticket.form.php?id={{{{ parent_item.id }}}}")

EVENTS = [
    ("Ticket", "new", "🆕 แจ้งซ่อมใหม่", TICKET_TXT, "ใบแจ้งซ่อมใหม่"),
    ("Ticket", "update", "🔄 อัปเดตใบแจ้งซ่อม", TICKET_TXT, "อัปเดตใบแจ้งซ่อม (รวมปิดงาน/มอบหมาย)"),
    ("ITILFollowup", "new", "💬 ข้อความตอบกลับใหม่", FOLLOW_TXT, "ข้อความ/ความคืบหน้าใหม่"),
]


def discord_payload(text, title):
    t = text.format(title=title)
    head, body = t.split("\\n", 1)
    return ('{"username":"GLPI แจ้งซ่อม","embeds":[{"title":"' + head + '","description":"' + body +
            '","color":15105570}]}')


def line_payload(text, title):
    return ('{"to":"__LINE_TO__","messages":[{"type":"text","text":"' + text.format(title=title) + '"}]}')


CH = {
    "Discord": dict(url="https://discord.com/api/webhooks/__SET_ME__/__SET_ME__", headers={}, payload=discord_payload,
                    comment="ใส่ Discord Webhook URL ที่ช่อง URL แล้วเปิดใช้งาน หรือใช้ ./notify-config.sh discord <URL>"),
    "LINE OA": dict(url="https://api.line.me/v2/bot/message/push",
                    headers={"Authorization": "Bearer __LINE_TOKEN__", "Content-Type": "application/json"},
                    payload=line_payload,
                    comment="ใส่ Channel access token ในส่วนหัว Authorization และ userId/groupId ใน payload (to) หรือใช้ ./notify-config.sh line --token ... --to ..."),
}
made = 0
for ch, c in CH.items():
    for itemtype, ev, title, txt, label in EVENTS:
        name = f"{ch} – {label}"
        if sql(f"select id from glpi_webhooks where name={q(name)}").strip():
            continue
        sql("insert into glpi_webhooks (entities_id,is_recursive,name,comment,webhookcategories_id,itemtype,event,payload,"
            "use_default_payload,custom_headers,url,http_method,sent_try,expiration,is_active,save_response_body,"
            "log_in_item_history,use_cra_challenge,use_oauth,date_creation,date_mod) values "
            f"(0,1,{q(name)},{q(c['comment'])},0,{q(itemtype)},{q(ev)},{q(c['payload'](txt, title))},0,"
            f"{q(json.dumps(c['headers']))},{q(c['url'])},'POST',3,24,0,1,0,0,0,now(),now())")
        made += 1
print("webhooks created:", made)
