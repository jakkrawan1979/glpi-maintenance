"""Minimal GLPI REST client that runs curl inside the glpi container (API only allows localhost)."""
import json, os, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def admin_password():
    if os.environ.get("GLPI_ADMIN_PASS"):
        return os.environ["GLPI_ADMIN_PASS"]
    with open(os.path.join(ROOT, "CREDENTIALS.txt"), encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 3 and parts[1] == "glpi":
                return parts[2]
    raise SystemExit("ไม่พบรหัสผ่าน glpi — ตั้งค่า GLPI_ADMIN_PASS=... แล้วรันใหม่")


class Api:
    def __init__(self, user="glpi", password=None):
        self.token = None
        r = self._curl("GET", "initSession", auth=f"{user}:{password or admin_password()}")
        if not isinstance(r, dict) or "session_token" not in r:
            raise SystemExit(f"เข้าสู่ระบบ API ไม่สำเร็จ: {r}")
        self.token = r["session_token"]
        self.call("POST", "changeActiveEntities", {"entities_id": 0, "is_recursive": True})

    def _curl(self, method, path, body=None, auth=None):
        cmd = ["docker", "compose", "exec", "-T", "glpi", "curl", "-s", "-X", method,
               "-H", "Content-Type: application/json"]
        if auth:
            cmd += ["-u", auth]
        if self.token:
            cmd += ["-H", f"Session-Token: {self.token}"]
        if body is not None:
            cmd += ["--data-binary", "@-"]
        cmd.append(f"http://localhost/apirest.php/{path}")
        out = subprocess.run(cmd, cwd=ROOT, input=json.dumps(body) if body is not None else None,
                             capture_output=True, text=True, check=True).stdout
        try:
            return json.loads(out) if out.strip() else None
        except json.JSONDecodeError:
            raise SystemExit(f"{method} {path}: คำตอบไม่ใช่ JSON: {out[:300]}")

    def call(self, method, path, body=None):
        r = self._curl(method, path, body)
        if isinstance(r, list) and r and isinstance(r[0], str) and r[0].startswith("ERROR"):
            raise SystemExit(f"{method} {path}: {r}")
        return r
