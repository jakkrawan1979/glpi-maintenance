"""Minimal GLPI REST client that runs curl inside the glpi container (API only allows localhost)."""
import json, os, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


API_HELP = {
    "ERROR_API_DISABLED": "API ของ GLPI ปิดอยู่ — เปิดด้วย:\n"
        "  docker compose exec glpi php bin/console config:set enable_api 1\n"
        "  docker compose exec glpi php bin/console config:set enable_api_login_credentials 1",
    "ERROR_LOGIN_PARAMETERS_DISABLED": "ยังไม่ได้อนุญาตให้ login API ด้วยรหัสผ่าน — เปิดด้วย:\n"
        "  docker compose exec glpi php bin/console config:set enable_api_login_credentials 1",
    "ERROR_GLPI_LOGIN": "ชื่อผู้ใช้หรือรหัสผ่าน glpi ไม่ถูกต้อง (ใช้รหัสเดียวกับที่เข้าสู่ระบบหน้าเว็บ)",
}


def admin_password():
    if os.environ.get("GLPI_ADMIN_PASS"):
        return os.environ["GLPI_ADMIN_PASS"]
    path = os.path.join(ROOT, "CREDENTIALS.txt")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                parts = line.rstrip("\n").split("\t")
                if len(parts) >= 3 and parts[1] == "glpi":
                    return parts[2]
    import getpass
    return getpass.getpass("รหัสผ่านผู้ดูแลระบบ (บัญชี glpi): ")


class Api:
    def __init__(self, user="glpi", password=None):
        self.token = None
        r = self._curl("GET", "initSession", auth=f"{user}:{password or admin_password()}")
        if not isinstance(r, dict) or "session_token" not in r:
            code = r[0] if isinstance(r, list) and r else ""
            if code == "ERROR":  # API disabled: GLPI answers a generic code with a translated message
                code = "ERROR_API_DISABLED"
            raise SystemExit(API_HELP.get(code, f"เข้าสู่ระบบ API ไม่สำเร็จ: {r}"))
        self.token = r["session_token"]
        self.call("POST", "changeActiveEntities", {"entities_id": 0, "is_recursive": True})

    def _curl(self, method, path, body=None, auth=None):
        cmd = ["docker", "compose", "exec", "-T", "glpi", "curl", "-s", "-X", method,
               "-H", "Content-Type: application/json"]
        stdin = None
        if auth:
            # credentials go through stdin (curl config), never on the command line
            cmd += ["-K", "-"]
            stdin = 'user = "%s"\n' % auth.replace("\\", "\\\\").replace('"', '\\"')
        if self.token:
            cmd += ["-H", f"Session-Token: {self.token}"]
        if body is not None:
            cmd += ["--data-binary", "@-"]
            stdin = json.dumps(body)
        cmd.append(f"http://localhost/apirest.php/{path}")
        p = subprocess.run(cmd, cwd=ROOT, input=stdin, capture_output=True, text=True)
        if p.returncode != 0:
            raise SystemExit(f"เรียก GLPI ไม่สำเร็จ ({method} {path}) — ตรวจว่า container glpi ทำงานอยู่ "
                             f"(docker compose ps)\n{p.stderr.strip()[:300]}")
        out = p.stdout
        try:
            return json.loads(out) if out.strip() else None
        except json.JSONDecodeError:
            raise SystemExit(f"{method} {path}: คำตอบไม่ใช่ JSON: {out[:300]}")

    def call(self, method, path, body=None):
        r = self._curl(method, path, body)
        if isinstance(r, list) and r and isinstance(r[0], str) and r[0].startswith("ERROR"):
            raise SystemExit(f"{method} {path}: {r}")
        return r
