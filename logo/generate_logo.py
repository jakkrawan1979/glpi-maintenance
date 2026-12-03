#!/usr/bin/env python3
"""
generate_logo.py — สร้าง Logo สำหรับระบบ Maintenance Computer
แก้ค่าใน CONFIG แล้วรัน:  python3 logo/generate_logo.py
ผลลัพธ์จะอยู่ที่:         logo/output/logo.png
"""

from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np
import math, os, sys

# ═══════════════════════════════════════════════════════════════
#  CONFIG — แก้ตรงนี้ได้เลย
# ═══════════════════════════════════════════════════════════════

CONFIG = {
    # ── ขนาด ────────────────────────────────────────────────────
    "size":          600,       # ขนาดรูป (px) — แนะนำ 512, 600, 800

    # ── ข้อความ ────────────────────────────────────────────────
    "center_text":   "MC",              # ตัวอักษรกลางจอ (2-3 ตัว)
    "sub_text":      "SYSTEM",          # ข้อความใต้ตัวอักษรกลาง
    "arc_text":      "MAINTENANCE  COMPUTER",  # ข้อความโค้งรอบวง

    # ── สีพื้นหลัง (RGB) ────────────────────────────────────────
    "bg_inner":      (8,  20,  50),     # สีตรงกลาง (เข้มกว่า)
    "bg_outer":      (15, 35,  80),     # สีขอบใน (อ่อนกว่า)

    # ── สีวงแหวนนอก (outer ring) ──────────────────────────────
    "ring_colors": [
        {"width": 14, "color": (255, 165,  0), "alpha": 200},   # วงนอกสุด
        {"width": 10, "color": (255, 200, 50), "alpha": 255},   # วงกลาง
        {"width":  4, "color": (255, 230,120), "alpha": 255},   # วงใน
    ],

    # ── สีเฟือง ─────────────────────────────────────────────────
    "gear_color":    (255, 140,  0),    # เฟืองใหญ่
    "gear2_color":   (255, 160,  0),    # เฟืองเล็กขวา
    "gear3_color":   (255, 180, 30),    # เฟืองเล็กซ้าย

    # ── สีจอ monitor ────────────────────────────────────────────
    "screen_bg":     (5,  15,  40),     # พื้นหลังจอ
    "screen_border": (40,100, 200),     # ขอบจอ
    "screen_line":   (0, 200, 255),     # เส้นสแกน
    "monitor_body":  (15, 35,  90),     # ตัวเครื่อง monitor

    # ── สีข้อความ ───────────────────────────────────────────────
    "center_text_color": (0,   220, 255),   # ข้อความกลาง (สว่าง)
    "sub_text_color":    (80,  180, 255),   # ข้อความย่อย
    "arc_text_color":    (255, 200,  60),   # ข้อความโค้ง

    # ── สีเครื่องมือ (wrench) ────────────────────────────────────
    "wrench1_color": (255, 170, 30),    # ประแจบนซ้าย
    "wrench2_color": (200, 230,255),    # ประแจบนขวา

    # ── circuit board ────────────────────────────────────────────
    "circuit_count": 80,                # จำนวนเส้น circuit (0 = ปิด)
    "circuit_color": (30, 80, 160),     # สีเส้น circuit

    # ── เปิด/ปิด องค์ประกอบ ──────────────────────────────────────
    "show_wrench":   True,              # แสดงประแจ
    "show_gears":    True,              # แสดงเฟือง
    "show_circuit":  True,              # แสดง circuit
    "show_arc_text": True,              # แสดงข้อความโค้ง
    "show_monitor":  True,              # แสดงจอ monitor
    "glow":          True,              # เอฟเฟกต์เรืองแสง

    # ── ไฟล์ผลลัพธ์ ──────────────────────────────────────────────
    "output":  "logo/output/logo.png",  # path output (จาก project root)
}

# ═══════════════════════════════════════════════════════════════
#  เครื่องมือ
# ═══════════════════════════════════════════════════════════════

def load_font(size):
    paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ]
    for p in paths:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def rgba(color, alpha=255):
    if len(color) == 3:
        return (*color, alpha)
    return color

def draw_gear(draw, gx, gy, outer, inner, teeth, tooth_h, color, rot=0):
    pts = []
    for i in range(teeth * 4):
        angle = rot + i * math.pi * 2 / (teeth * 4)
        r = outer + tooth_h if i % 4 < 2 else outer
        pts.append((gx + math.cos(angle) * r, gy + math.sin(angle) * r))
    draw.polygon(pts, fill=rgba(color))
    draw.ellipse([gx-inner, gy-inner, gx+inner, gy+inner],
                 fill=rgba(CONFIG["bg_inner"]))

def draw_wrench(draw, wx, wy, length, angle, color):
    dx, dy = math.cos(angle), math.sin(angle)
    ex, ey = wx + dx*length, wy + dy*length
    draw.line([wx, wy, ex, ey], fill=rgba(color), width=10)
    draw.ellipse([wx-14, wy-14, wx+14, wy+14], fill=rgba(color))
    draw.ellipse([wx-6,  wy-6,  wx+6,  wy+6],  fill=rgba(CONFIG["bg_inner"]))
    draw.ellipse([ex-10, ey-10, ex+10, ey+10], fill=rgba(color))
    draw.ellipse([ex-5,  ey-5,  ex+5,  ey+5],  fill=rgba(CONFIG["bg_inner"]))

# ═══════════════════════════════════════════════════════════════
#  สร้าง Logo
# ═══════════════════════════════════════════════════════════════

def generate():
    C = CONFIG
    S = C["size"]
    cx, cy = S // 2, S // 2
    R = int(S * 0.467)

    img  = Image.new("RGBA", (S, S), (0,0,0,0))
    draw = ImageDraw.Draw(img)

    # ── พื้นหลัง gradient ─────────────────────────────────────
    for r in range(R, 0, -1):
        t = r / R
        col = tuple(int(a*(1-t) + b*t)
                    for a, b in zip(C["bg_inner"], C["bg_outer"]))
        draw.ellipse([cx-r, cy-r, cx+r, cy+r], fill=(*col, 255))

    # ── circuit board ─────────────────────────────────────────
    if C["show_circuit"] and C["circuit_count"] > 0:
        rng = np.random.default_rng(42)
        for _ in range(C["circuit_count"]):
            angle = rng.uniform(0, 2*math.pi)
            dist  = rng.uniform(80/600*S, 240/600*S)
            x0 = int(cx + math.cos(angle)*dist)
            y0 = int(cy + math.sin(angle)*dist)
            if rng.random() > 0.5:
                x1, y1 = x0 + rng.integers(-40,40), y0
            else:
                x1, y1 = x0, y0 + rng.integers(-40,40)
            if (math.sqrt((x0-cx)**2+(y0-cy)**2) < R-10 and
                    math.sqrt((x1-cx)**2+(y1-cy)**2) < R-10):
                draw.line([x0,y0,x1,y1],
                          fill=(*C["circuit_color"], 60), width=1)
                draw.ellipse([x0-3,y0-3,x0+3,y0+3],
                             fill=(*C["circuit_color"], 80))

    # ── outer ring ────────────────────────────────────────────
    for rc in C["ring_colors"]:
        draw.ellipse([cx-R, cy-R, cx+R, cy+R],
                     outline=rgba(rc["color"], rc["alpha"]),
                     width=rc["width"])

    # ── gear ──────────────────────────────────────────────────
    if C["show_gears"]:
        gear_cy = cy - int(20/600*S)
        draw_gear(draw, cx, gear_cy,
                  int(110/600*S), int(50/600*S),
                  12, int(10/600*S), C["gear_color"], rot=math.pi/24)

    # ── monitor ───────────────────────────────────────────────
    if C["show_monitor"]:
        gear_cy = cy - int(20/600*S)
        mw = int(160/600*S); mh = int(110/600*S)
        mx0 = cx - mw//2;    my0 = gear_cy - mh//2
        draw.rounded_rectangle([mx0, my0, mx0+mw, my0+mh], radius=12,
                                fill=rgba(C["monitor_body"]),
                                outline=rgba(C["screen_border"]), width=3)
        sw = int(136/600*S); sh = int(86/600*S)
        sx0 = cx - sw//2;   sy0 = gear_cy - sh//2
        draw.rounded_rectangle([sx0, sy0, sx0+sw, sy0+sh], radius=6,
                                fill=rgba(C["screen_bg"]),
                                outline=rgba(C["screen_border"], 180), width=2)
        for i, y in enumerate(range(sy0+8, sy0+sh-5, 10)):
            alpha = 120 if i % 2 == 0 else 70
            draw.line([sx0+8, y, sx0+sw-8, y],
                      fill=rgba(C["screen_line"], alpha), width=1)
        # stand
        draw.rectangle([cx-10, my0+mh, cx+10, my0+mh+20],
                       fill=rgba(C["screen_border"]))
        draw.rectangle([cx-30, my0+mh+18, cx+30, my0+mh+24],
                       fill=(*C["screen_border"][:2], min(C["screen_border"][2]+20,255), 255))

    # ── small gears ───────────────────────────────────────────
    if C["show_gears"]:
        draw_gear(draw, cx+int(70/600*S), cy+int(55/600*S),
                  int(32/600*S), int(14/600*S), 8, int(6/600*S),
                  C["gear2_color"], rot=0)
        draw_gear(draw, cx-int(68/600*S), cy+int(58/600*S),
                  int(25/600*S), int(11/600*S), 7, int(5/600*S),
                  C["gear3_color"], rot=math.pi/14)

    # ── wrench ────────────────────────────────────────────────
    if C["show_wrench"]:
        gear_cy = cy - int(20/600*S)
        draw_wrench(draw, cx-int(80/600*S), gear_cy-int(60/600*S),
                    int(60/600*S), math.pi*0.65, C["wrench1_color"])
        draw_wrench(draw, cx+int(75/600*S), gear_cy-int(65/600*S),
                    int(55/600*S), math.pi*0.35, C["wrench2_color"])

    # ── text ──────────────────────────────────────────────────
    gear_cy = cy - int(20/600*S)
    font_big = load_font(int(36/600*S*2))
    font_sm  = load_font(int(13/600*S*2))
    font_xs  = load_font(int(11/600*S*2))

    if C["show_monitor"] and C["center_text"]:
        draw.text((cx, gear_cy - int(5/600*S)), C["center_text"],
                  fill=rgba(C["center_text_color"]), font=font_big, anchor="mm")
    if C["show_monitor"] and C["sub_text"]:
        draw.text((cx, gear_cy + int(23/600*S)), C["sub_text"],
                  fill=rgba(C["sub_text_color"], 180), font=font_xs, anchor="mm")

    # ── arc text ──────────────────────────────────────────────
    if C["show_arc_text"] and C["arc_text"]:
        label = C["arc_text"]
        arc_r = int(230/600*S)
        arc_start = math.pi * 0.65
        arc_end   = math.pi * 2.35
        for i, ch in enumerate(label):
            angle = arc_start + (arc_end - arc_start) * i / max(len(label)-1, 1)
            tx = cx + math.cos(angle) * arc_r
            ty = cy + math.sin(angle) * arc_r
            rot_deg = math.degrees(angle) + 90
            ch_img  = Image.new("RGBA", (22, 22), (0,0,0,0))
            ch_draw = ImageDraw.Draw(ch_img)
            ch_draw.text((11,11), ch, fill=rgba(C["arc_text_color"]),
                         font=font_sm, anchor="mm")
            ch_rot = ch_img.rotate(-rot_deg, expand=True)
            img.paste(ch_rot, (int(tx - ch_rot.width/2),
                                int(ty - ch_rot.height/2)), ch_rot)
        for angle in [math.pi*0.62, math.pi*2.38]:
            tx = cx + math.cos(angle)*arc_r
            ty = cy + math.sin(angle)*arc_r
            draw.ellipse([tx-4,ty-4,tx+4,ty+4],
                         fill=rgba(C["arc_text_color"]))

    # ── glow ──────────────────────────────────────────────────
    if C["glow"]:
        glow_img = img.filter(ImageFilter.GaussianBlur(8))
        img = Image.alpha_composite(glow_img, img)

    # ── vignette / clip ──────────────────────────────────────
    arr = np.array(img, dtype=float)
    yy, xx = np.mgrid[:S, :S]
    dist = np.sqrt((xx-cx)**2 + (yy-cy)**2)
    alpha_mask = np.clip(1 - np.maximum(0, dist - R*0.9) / (R*0.1), 0, 1)
    arr[:,:,3] *= alpha_mask
    img = Image.fromarray(arr.astype(np.uint8), "RGBA")

    # ── save ─────────────────────────────────────────────────
    out_path = C["output"]
    # resolve relative to project root (parent of logo/)
    if not os.path.isabs(out_path):
        script_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.dirname(script_dir)
        out_path = os.path.join(project_root, out_path)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    img.save(out_path)
    print(f"✅ บันทึกแล้ว: {out_path}")
    return out_path

if __name__ == "__main__":
    generate()
