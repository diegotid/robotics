"""Low-definition front views of 8 face layouts for the iPhone head (two iPhone 6s/7 + mouth).

Flat schematic, not a Blender render: it only compares proportions (distance between phones,
phone orientation, mouth size and height, eye shape). Dimensions in mm, Z up, front view.
Run: python3 make_face_options.py   ->  face-options.png (same folder)
"""
import math
import os
import matplotlib
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(matplotlib.get_data_path(), "fonts", "ttf", "DejaVuSans.ttf")
FONT_B = os.path.join(matplotlib.get_data_path(), "fonts", "ttf", "DejaVuSans-Bold.ttf")

PH_W, PH_H = 67.1, 138.3          # iPhone 6s / 7
PH_Z0 = 253.0                     # lower edge of the phones in the current design
AXIS_Z = 224.0                    # tilt axis (body lid)
PITCH = 4.0                       # LED pitch
BASE_D = 280.0                    # base diameter reference (25-30 cm)

S = 1.5                           # px per mm
TILE_W, TILE_H = 500, 470
VIEW_Y, VIEW_Z0, VIEW_Z1 = 170.0, 205.0, 405.0   # half width and z range of the drawing

C_BG = (232, 235, 235)
C_TILE = (244, 246, 246)
C_BODY = (196, 210, 210)
C_PHONE = (74, 85, 89)
C_SCREEN = (16, 21, 23)
C_FACE = (184, 220, 214)
C_PLATE = (42, 48, 51)
C_LED_OFF = (66, 75, 79)
C_TEXT = (30, 38, 40)
C_MUTED = (96, 108, 110)


def rrect(w, h, r, n=7):
    """Points (u, v) of a rounded rectangle centred on the origin."""
    r = min(r, w / 2, h / 2)
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90),
                       (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def sdf_rrect(u, v, w, h, r):
    qx, qy = abs(u) - (w / 2 - r), abs(v) - (h / 2 - r)
    return math.hypot(max(qx, 0), max(qy, 0)) + min(max(qx, qy), 0) - r


class Tile:
    def __init__(self):
        self.img = Image.new("RGBA", (TILE_W, TILE_H), C_TILE + (255,))
        self.d = ImageDraw.Draw(self.img)

    def px(self, y, z):
        return (TILE_W / 2 + y * S, 60 + (VIEW_Z1 - z) * S)

    def poly(self, pts, cc, ang, fill, outline=None, layer=None):
        """pts local (u, v) mm; cc=(y, z) centre; ang degrees counter-clockwise."""
        a = math.radians(ang)
        out = []
        for u, v in pts:
            y = cc[0] + u * math.cos(a) - v * math.sin(a)
            z = cc[1] + u * math.sin(a) + v * math.cos(a)
            out.append(self.px(y, z))
        d = layer or self.d
        d.polygon(out, fill=fill, outline=outline)

    def shadow(self, pts, cc, ang):
        lay = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
        dl = ImageDraw.Draw(lay)
        a = math.radians(ang)
        out = []
        for u, v in pts:
            y = cc[0] + u * math.cos(a) - v * math.sin(a)
            z = cc[1] + u * math.sin(a) + v * math.cos(a)
            x, yy = self.px(y, z)
            out.append((x + 5, yy + 7))
        dl.polygon(out, fill=(0, 0, 0, 80))
        self.img = Image.alpha_composite(self.img, lay)
        self.d = ImageDraw.Draw(self.img)

    def dot(self, y, z, rad, fill):
        x, yy = self.px(y, z)
        self.d.ellipse((x - rad, yy - rad, x + rad, yy + rad), fill=fill)


def draw_body(t):
    # base reference (width Ø280) and fabric neck
    for sgn in (-1, 1):
        x0, _ = t.px(sgn * BASE_D / 2, 0)
        for yy in range(int(60 + 8), int(60 + (VIEW_Z1 - VIEW_Z0) * S), 10):
            t.d.line((x0, yy, x0, yy + 5), fill=(160, 172, 172), width=1)
    t.poly(rrect(BASE_D, 40, 14), (0, 204.0), 0, C_BODY)
    t.poly(rrect(60, 26, 6), (0, AXIS_Z + 12), 0, (170, 188, 188))


def draw_phone(t, cc, rot, camera=True):
    pts = rrect(PH_W, PH_H, 9)
    t.poly(pts, cc, rot, C_PHONE)
    t.poly(rrect(PH_W - 5, PH_H - 24, 3), cc, rot, C_SCREEN)
    if camera:
        a = math.radians(rot)
        v = PH_H / 2 - 9
        t.dot(cc[0] - v * math.sin(a), cc[1] + v * math.cos(a), 2.2, (28, 34, 36))


def draw_eye(t, pc, tilt, off, w, h, r=None):
    """Eye on a phone: off=(du, dv) from the phone centre, rotated with the tilt only."""
    a = math.radians(tilt)
    y = pc[0] + off[0] * math.cos(a) - off[1] * math.sin(a)
    z = pc[1] + off[0] * math.sin(a) + off[1] * math.cos(a)
    t.poly(rrect(w, h, r if r is not None else min(w, h) / 2), (y, z), tilt, C_FACE)


def draw_mouth_plate(t, cx, z_lo, w, h, radius, smile=True):
    cc = (cx, z_lo + h / 2)
    pts = rrect(w, h, radius)
    t.shadow(pts, cc, 0)
    t.poly(pts, cc, 0, C_PLATE)
    cols, rows = int(w // PITCH), int(h // PITCH)
    x0 = -(cols - 1) * PITCH / 2
    v0 = -(rows - 1) * PITCH / 2
    half = (cols - 1) * PITCH / 2
    for i in range(cols):
        for j in range(rows):
            u, v = x0 + i * PITCH, v0 + j * PITCH
            if sdf_rrect(u, v, w, h, radius) > -PITCH * 0.9:
                continue
            lit = False
            if smile:
                xn = max(-1.0, min(1.0, u / (half * 0.62)))
                vs = -0.05 * h + 0.34 * h * xn * xn - 0.12 * h
                lit = abs(u) <= half * 0.62 + 1 and abs(v - (vs + 0.1 * h)) <= PITCH * 0.9
            t.dot(cc[0] + u, cc[1] + v, 1.7, C_FACE if lit else C_LED_OFF)
    return cc


def text(t, xy, s, size=15, bold=False, fill=C_TEXT):
    f = ImageFont.truetype(FONT_B if bold else FONT, size)
    t.d.text(xy, s, font=f, fill=fill)


def build_variant(spec):
    t = Tile()
    draw_body(t)
    gap = spec["gap"]
    orient = spec["orient"]
    tilt = spec.get("tilt", 0.0)
    e = spec["eye"]
    pcs = []
    if orient == "portrait":
        yc = gap / 2 + PH_W / 2
        zc = PH_Z0 + PH_H / 2
        for sgn in (-1, 1):
            pc = (sgn * yc, zc)
            rot = -sgn * tilt          # top goes outward when tilt > 0
            draw_phone(t, pc, rot)
            draw_eye(t, pc, rot, (0, e["dv"]), e["w"], e["h"], e.get("r"))
            pcs.append(pc)
        span = gap + 2 * PH_W
        top = PH_Z0 + PH_H
    elif orient == "landscape":
        yc = gap / 2 + PH_H / 2
        zc = PH_Z0 + PH_W / 2
        for sgn in (-1, 1):
            pc = (sgn * yc, zc)
            draw_phone(t, pc, 90 if sgn < 0 else -90)
            draw_eye(t, pc, 0, (0, e["dv"]), e["w"], e["h"], e.get("r"))
        span = gap + 2 * PH_H
        top = PH_Z0 + PH_W
    else:  # stacked landscape: eyes on the top phone, mouth on the bottom one
        z_low = PH_Z0 + PH_W / 2
        z_up = PH_Z0 + PH_W + gap + PH_W / 2
        draw_phone(t, (0, z_low), 90, camera=False)
        draw_phone(t, (0, z_up), 90)
        for sgn in (-1, 1):
            draw_eye(t, (0, z_up), 0, (sgn * 32, 0), e["w"], e["h"])
        # mouth drawn on the lower screen
        pts = []
        for i in range(25):
            xn = -1 + i / 12
            pts.append((xn * 40, -6 + 22 * xn * xn - 8))
        t.d.line([t.px(p[0], z_low + p[1]) for p in pts], fill=C_FACE, width=7)
        span = PH_H
        top = PH_Z0 + 2 * PH_W + gap
    m = spec.get("mouth")
    cov = 100.0
    if m:
        draw_mouth_plate(t, 0, m["z0"], m["w"], m["h"], m["r"])
        z_hi = m["z0"] + m["h"]
        phone_h = PH_H if orient == "portrait" else PH_W
        cov = 100 * max(0.0, min(z_hi, PH_Z0 + phone_h) - PH_Z0) / phone_h
    return t, span, top, cov


VARIANTS = [
    dict(id="A", name="Boca ancha, ojos redondos", gap=40, orient="portrait",
         eye=dict(dv=25, w=46, h=46), mouth=dict(z0=255, w=192, h=64, r=6), mods="6×2 módulos"),
    dict(id="B", name="Juntos", gap=10, orient="portrait",
         eye=dict(dv=25, w=46, h=46), mouth=dict(z0=255, w=160, h=64, r=6), mods="5×2 módulos"),
    dict(id="C", name="Muy separados", gap=90, orient="portrait",
         eye=dict(dv=25, w=46, h=46), mouth=dict(z0=255, w=224, h=64, r=6), mods="7×2 módulos"),
    dict(id="D", name="Boca estrecha y alta", gap=40, orient="portrait",
         eye=dict(dv=32, w=52, h=34), mouth=dict(z0=270, w=128, h=64, r=6), mods="4×2 módulos"),
    dict(id="E", name="Apaisados, lado a lado", gap=8, orient="landscape",
         eye=dict(dv=10, w=62, h=26), mouth=dict(z0=255, w=288, h=32, r=4), mods="9×1 módulos"),
    dict(id="F", name="En V (12° hacia fuera)", gap=70, orient="portrait", tilt=12,
         eye=dict(dv=25, w=46, h=46), mouth=dict(z0=255, w=192, h=64, r=6), mods="6×2 módulos"),
    dict(id="G", name="Boca enorme, ojos ranura", gap=40, orient="portrait",
         eye=dict(dv=32, w=54, h=30), mouth=dict(z0=255, w=176, h=84, r=42), mods="44×21 LED a medida"),
    dict(id="H", name="Dos apaisados apilados", gap=6, orient="stacked",
         eye=dict(w=46, h=46), mouth=None, mods="sin matriz (boca en pantalla)"),
]


def main():
    cols, rows = 4, 2
    pad = 14
    sheet = Image.new("RGB", (cols * TILE_W + (cols + 1) * pad, rows * TILE_H + (rows + 1) * pad), C_BG)
    for k, spec in enumerate(VARIANTS):
        t, span, top, cov = build_variant(spec)
        text(t, (14, 12), spec["id"], size=26, bold=True)
        text(t, (50, 16), spec["name"], size=18, bold=True)
        ori = {"portrait": "verticales", "landscape": "apaisados", "stacked": "apilados"}[spec["orient"]]
        line1 = "%s · separación %d mm · ancho %d mm" % (ori, spec["gap"], round(span))
        if spec.get("mouth"):
            m = spec["mouth"]
            line2 = "boca %s, %d×%d mm, tapa %d %%" % (spec["mods"], m["w"], m["h"], round(cov))
        else:
            line2 = spec["mods"]
        line3 = "altura de la cabeza: %d mm" % round(top)
        warn = ""
        if span > BASE_D:
            warn = "  ·  más ancha que la base (Ø280)"
        elif top > 397.3:
            warn = "  ·  supera la altura de diseño"
        text(t, (14, TILE_H - 58), line1, size=13, fill=C_MUTED)
        text(t, (14, TILE_H - 40), line2, size=13, fill=C_MUTED)
        text(t, (14, TILE_H - 22), line3 + warn, size=13, bold=bool(warn), fill=(150, 60, 40) if warn else C_MUTED)
        r, c = divmod(k, cols)
        sheet.paste(t.img.convert("RGB"), (pad + c * (TILE_W + pad), pad + r * (TILE_H + pad)))
    out = os.path.join(HERE, "face-options.png")
    sheet.save(out)
    print(out, sheet.size)


if __name__ == "__main__":
    main()
