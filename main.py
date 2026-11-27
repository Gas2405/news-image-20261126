#!/usr/bin/env python3
"""The World Today -- front page summing up Thursday 26 November 2026.

Draws a 1024x1024 newspaper front page with six verified stories, using
only the Python standard library.  The PNG encoder and the bitmap font are
implemented here from scratch; no network, no external assets, no fonts
loaded from disk.  Output is deterministic: two runs write byte-identical
files.

Run:  mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
"""

import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER   = (246, 241, 229)   # newsprint cream
INK     = (26, 26, 26)      # near-black ink
NAVY    = (31, 58, 95)      # masthead navy
RED     = (179, 38, 30)     # kicker red
GREY    = (110, 108, 100)   # rules / secondary text
SKY     = (168, 196, 216)   # pale sky
SKY_DK  = (96, 128, 158)
ORANGE  = (232, 122, 32)
YELLOW  = (245, 196, 66)
GOLD    = (201, 162, 39)
GREEN   = (46, 110, 74)
STORM   = (74, 84, 96)
CLOUD   = (140, 150, 162)
WHITE   = (255, 255, 255)
CREAM   = (232, 222, 196)

# ------------------------------------------------------- 5x7 bitmap font
# Each glyph: 7 rows of 5 bits, written as strings, '1' = ink.
_RAW = {
    "A": "01110,10001,10001,11111,10001,10001,10001",
    "B": "11110,10001,10001,11110,10001,10001,11110",
    "C": "01110,10001,10000,10000,10000,10001,01110",
    "D": "11110,10001,10001,10001,10001,10001,11110",
    "E": "11111,10000,10000,11110,10000,10000,11111",
    "F": "11111,10000,10000,11110,10000,10000,10000",
    "G": "01110,10001,10000,10111,10001,10001,01111",
    "H": "10001,10001,10001,11111,10001,10001,10001",
    "I": "01110,00100,00100,00100,00100,00100,01110",
    "J": "00111,00010,00010,00010,00010,10010,01100",
    "K": "10001,10010,10100,11000,10100,10010,10001",
    "L": "10000,10000,10000,10000,10000,10000,11111",
    "M": "10001,11011,10101,10101,10001,10001,10001",
    "N": "10001,11001,10101,10011,10001,10001,10001",
    "O": "01110,10001,10001,10001,10001,10001,01110",
    "P": "11110,10001,10001,11110,10000,10000,10000",
    "Q": "01110,10001,10001,10001,10101,10010,01101",
    "R": "11110,10001,10001,11110,10100,10010,10001",
    "S": "01111,10000,10000,01110,00001,00001,11110",
    "T": "11111,00100,00100,00100,00100,00100,00100",
    "U": "10001,10001,10001,10001,10001,10001,01110",
    "V": "10001,10001,10001,10001,10001,01010,00100",
    "W": "10001,10001,10001,10101,10101,11011,10001",
    "X": "10001,10001,01010,00100,01010,10001,10001",
    "Y": "10001,10001,01010,00100,00100,00100,00100",
    "Z": "11111,00001,00010,00100,01000,10000,11111",
    "0": "01110,10001,10011,10101,11001,10001,01110",
    "1": "00100,01100,00100,00100,00100,00100,01110",
    "2": "01110,10001,00001,00110,01000,10000,11111",
    "3": "11111,00010,00100,00010,00001,10001,01110",
    "4": "00010,00110,01010,10010,11111,00010,00010",
    "5": "11111,10000,11110,00001,00001,10001,01110",
    "6": "00110,01000,10000,11110,10001,10001,01110",
    "7": "11111,00001,00010,00100,01000,01000,01000",
    "8": "01110,10001,10001,01110,10001,10001,01110",
    "9": "01110,10001,10001,01111,00001,00010,01100",
    " ": "00000,00000,00000,00000,00000,00000,00000",
    ".": "00000,00000,00000,00000,00000,01100,01100",
    ",": "00000,00000,00000,00000,01100,00100,01000",
    ":": "00000,01100,01100,00000,01100,01100,00000",
    ";": "00000,01100,01100,00000,01100,00100,01000",
    "-": "00000,00000,00000,01110,00000,00000,00000",
    "'": "00100,00100,01000,00000,00000,00000,00000",
    "&": "01100,10010,10100,01000,10101,10010,01101",
    "/": "00001,00010,00010,00100,01000,01000,10000",
    "(": "00010,00100,01000,01000,01000,00100,00010",
    ")": "01000,00100,00010,00010,00010,00100,01000",
    "!": "00100,00100,00100,00100,00100,00000,00100",
    "?": "01110,10001,00001,00110,00100,00000,00100",
    "%": "11001,11010,00010,00100,01000,01011,10011",
    "+": "00000,00100,00100,11111,00100,00100,00000",
    "=": "00000,00000,11111,00000,11111,00000,00000",
    "$": "00100,01111,10100,01110,00101,11110,00100",
    # middle dot (used in the masthead date line)
    "·": "00000,00000,01100,01100,00000,00000,00000",
}
GLYPHS = {c: [int(r, 2) for r in rows.split(",")] for c, rows in _RAW.items()}
BLANK = [0] * 7


def glyph(ch):
    return GLYPHS.get(ch, BLANK)


# ------------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, col):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = col

    def rect(self, x, y, w, h, col):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = col

    def hline(self, x0, x1, y, col, thick=1):
        for t in range(thick):
            self.rect(x0, y + t, x1 - x0, 1, col)

    def vline(self, x, y0, y1, col, thick=1):
        for t in range(thick):
            self.rect(x + t, y0, 1, y1 - y0, col)

    def line(self, x0, y0, x1, y1, col, thick=1):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        x, y = x0, y0
        while True:
            self.rect(x - thick // 2, y - thick // 2, thick, thick, col)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    def circle(self, cx, cy, r, col):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, col)

    def ring(self, cx, cy, r, col, thick=2):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d = (xx - cx) ** 2 + (yy - cy) ** 2
                if (r - thick) ** 2 < d <= r * r:
                    self.set(xx, yy, col)

    def poly(self, pts, col):
        # scanline fill of a simple polygon
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                for x in range(int(xs[j]), int(xs[j + 1]) + 1):
                    self.set(x, y, col)

    def starburst(self, cx, cy, r_out, r_in, spikes, col):
        import math
        pts = []
        for i in range(spikes * 2):
            ang = math.pi * i / spikes - math.pi / 2
            r = r_out if i % 2 == 0 else r_in
            pts.append((int(cx + r * math.cos(ang)), int(cy + r * math.sin(ang))))
        self.poly(pts, col)

    def border(self, x, y, w, h, col, thick=2):
        self.rect(x, y, w, thick, col)
        self.rect(x, y + h - thick, w, thick, col)
        self.rect(x, y, thick, h, col)
        self.rect(x + w - thick, y, thick, h, col)


# -------------------------------------------------------------- text drawing
def text_w(s, scale):
    return sum(6 for _ in s) * scale - scale if s else 0


def draw_text(cv, x, y, s, scale, col, align="l"):
    s = s.upper()
    w = text_w(s, scale)
    if align == "c":
        x -= w // 2
    elif align == "r":
        x -= w
    for ch in s:
        g = glyph(ch)
        for row in range(7):
            bits = g[row]
            for bit in range(5):
                if bits & (1 << (4 - bit)):
                    cv.rect(x + bit * scale, y + row * scale, scale, scale, col)
        x += 6 * scale
    return w


def wrap(s, max_w, scale):
    """Greedy word wrap; returns a list of lines that fit max_w pixels."""
    lines, cur = [], ""
    for word in s.split(" "):
        trial = word if not cur else cur + " " + word
        if text_w(trial, scale) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# -------------------------------------------------------------- PNG encoding
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(cv, path):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)  # filter: none
        raw += cv.px[y * stride:(y + 1) * stride]
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0))
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ------------------------------------------------------------ illustrations
# Each draws a small flat-shape scene inside the box (x, y, w, h).

def illu_drone(cv, x, y, w, h):
    """Kuwait: a drone over a military site, explosion below."""
    cv.rect(x, y, w, h, SKY)
    cv.rect(x, y + h - 34, w, 34, (58, 64, 70))          # ground
    cv.rect(x + 8, y + h - 66, 46, 32, (44, 50, 58))      # buildings
    cv.rect(x + 62, y + h - 56, 34, 22, (44, 50, 58))
    cv.rect(x + 104, y + h - 74, 52, 40, (44, 50, 58))
    cv.rect(x + 118, y + h - 88, 6, 14, (44, 50, 58))     # antenna mast
    cv.circle(x + 121, y + h - 92, 3, RED)
    # explosion burst
    ex, ey = x + w - 78, y + h - 62
    cv.starburst(ex, ey, 46, 20, 10, ORANGE)
    cv.starburst(ex, ey, 30, 13, 10, YELLOW)
    cv.circle(ex, ey, 10, WHITE)
    # smoke
    cv.circle(ex - 34, ey - 30, 12, CLOUD)
    cv.circle(ex - 18, ey - 42, 15, CLOUD)
    cv.circle(ex + 2, ey - 46, 12, CLOUD)
    # drone silhouette, top left
    dx, dy = x + 34, y + 30
    cv.rect(dx - 16, dy - 3, 32, 6, INK)
    cv.rect(dx - 4, dy - 8, 8, 16, INK)
    cv.rect(dx - 26, dy - 10, 18, 3, INK)
    cv.rect(dx + 8, dy - 10, 18, 3, INK)
    cv.circle(dx - 20, dy - 11, 4, INK)
    cv.circle(dx + 20, dy - 11, 4, INK)
    cv.circle(dx, dy + 12, 3, RED)


def illu_refinery(cv, x, y, w, h):
    """Saudi Arabia: refinery towers, flame and smoke."""
    cv.rect(x, y, w, h, (214, 196, 164))
    cv.rect(x, y + h - 26, w, 26, (52, 50, 46))
    # distillation towers
    cv.rect(x + 18, y + 30, 26, h - 56, (70, 66, 60))
    cv.rect(x + 50, y + 44, 20, h - 70, (70, 66, 60))
    cv.rect(x + 76, y + 20, 30, h - 46, (88, 82, 74))
    cv.rect(x + 112, y + 52, 16, h - 78, (70, 66, 60))
    cv.rect(x + 14, y + 26, 34, 5, (70, 66, 60))
    cv.rect(x + 72, y + 16, 38, 5, (70, 66, 60))
    # pipework
    cv.hline(x + 18, x + 132, y + h - 40, (40, 38, 34), 4)
    # flame
    fx, fy = x + w - 34, y + h - 60
    cv.poly([(fx, fy - 34), (fx + 12, fy - 8), (fx + 6, fy),
             (fx - 6, fy), (fx - 12, fy - 8)], ORANGE)
    cv.poly([(fx, fy - 20), (fx + 6, fy - 4), (fx - 6, fy - 4)], YELLOW)
    # smoke
    cv.circle(fx - 8, fy - 44, 10, CLOUD)
    cv.circle(fx + 6, fy - 56, 12, CLOUD)
    cv.circle(fx - 2, fy - 68, 9, CLOUD)


def illu_ecb(cv, x, y, w, h):
    """Brussels: a bank building with columns and a gold euro coin."""
    cv.rect(x, y, w, h, (226, 222, 206))
    # pediment
    cv.poly([(x + 12, y + 34), (x + w // 2, y + 8), (x + w - 12, y + 34)], NAVY)
    cv.rect(x + 12, y + 34, w - 24, 6, NAVY)
    # columns
    for i in range(4):
        cx = x + 22 + i * ((w - 44) // 3)
        cv.rect(cx - 6, y + 44, 12, h - 66, NAVY)
    cv.rect(x + 12, y + h - 22, w - 24, 8, NAVY)
    # gold coin with E
    ccx, ccy, r = x + w // 2, y + h // 2 + 6, 26
    cv.circle(ccx, ccy, r, GOLD)
    cv.ring(ccx, ccy, r, (150, 116, 18), 3)
    draw_text(cv, ccx, ccy - 14, "E", 4, (122, 92, 10), align="c")


def illu_missile(cv, x, y, w, h):
    """North Korea: a missile rising over mountains, red star."""
    cv.rect(x, y, w, h, (38, 52, 74))
    cv.circle(x + w - 26, y + 22, 12, (240, 230, 200))   # moon
    # mountains
    cv.poly([(x, y + h), (x + 30, y + h - 46), (x + 62, y + h)], (22, 34, 48))
    cv.poly([(x + 46, y + h), (x + 96, y + h - 58), (x + w, y + h)], (22, 34, 48))
    # missile
    mx, my = x + w // 2 - 6, y + 26
    cv.poly([(mx + 6, my), (mx + 12, my + 16), (mx, my + 16)], (200, 200, 200))
    cv.rect(mx, my + 16, 12, 44, (200, 200, 200))
    cv.rect(mx - 5, my + 48, 5, 12, RED)
    cv.rect(mx + 12, my + 48, 5, 12, RED)
    cv.poly([(mx + 2, my + 60), (mx + 10, my + 60), (mx + 6, my + 78)], ORANGE)
    cv.poly([(mx + 4, my + 60), (mx + 8, my + 60), (mx + 6, my + 70)], YELLOW)
    # red star
    sx, sy = x + 24, y + 24
    cv.starburst(sx, sy, 12, 5, 5, RED)


def illu_ballot(cv, x, y, w, h):
    """Guinea-Bissau: a ballot box and a calendar page marked 2028."""
    cv.rect(x, y, w, h, (226, 222, 206))
    # calendar page
    cv.rect(x + 14, y + 12, w - 28, 52, WHITE)
    cv.border(x + 14, y + 12, w - 28, 52, INK, 2)
    cv.rect(x + 14, y + 12, w - 28, 14, RED)
    draw_text(cv, x + w // 2, y + 34, "2028", 3, INK, align="c")
    # ballot box
    bx, by = x + w // 2 - 34, y + h - 52
    cv.rect(bx, by, 68, 44, NAVY)
    cv.rect(bx - 6, by - 8, 80, 10, NAVY)
    cv.rect(bx + 24, by - 5, 20, 3, WHITE)
    # ballot slip going in
    cv.poly([(bx + 18, by - 26), (bx + 44, by - 26), (bx + 40, by - 8),
             (bx + 22, by - 8)], WHITE)
    cv.rect(bx + 26, by - 22, 10, 2, RED)


def illu_storm(cv, x, y, w, h):
    """United States: Thanksgiving storm, rain, lightning, leaning pole."""
    cv.rect(x, y, w, h, STORM)
    # clouds
    cv.circle(x + 34, y + 26, 20, CLOUD)
    cv.circle(x + 58, y + 18, 24, CLOUD)
    cv.circle(x + 86, y + 28, 18, CLOUD)
    cv.circle(x + 112, y + 20, 20, CLOUD)
    cv.rect(x + 16, y + 26, 116, 16, CLOUD)
    # lightning bolt
    cv.poly([(x + 96, y + 44), (x + 78, y + 76), (x + 90, y + 76),
             (x + 74, y + 104), (x + 102, y + 70), (x + 90, y + 70),
             (x + 106, y + 44)], YELLOW)
    # rain
    for i in range(9):
        rx = x + 12 + i * 14
        cv.line(rx, y + 56, rx - 6, y + 76, (170, 196, 220), 2)
    # leaning power pole
    cv.line(x + 22, y + h - 8, x + 34, y + 62, (30, 30, 30), 4)
    cv.line(x + 14, y + 70, x + 42, y + 66, (30, 30, 30), 3)
    cv.line(x + 34, y + 62, x + w - 8, y + 44, (30, 30, 30), 2)
    # fallen leaves / debris
    cv.circle(x + 52, y + h - 10, 3, ORANGE)
    cv.circle(x + 78, y + h - 14, 3, YELLOW)
    cv.circle(x + 108, y + h - 8, 3, ORANGE)


# ------------------------------------------------------------------- panels
def panel(cv, x, y, w, h, kicker, head, sub, illu):
    cv.rect(x, y, w, h, WHITE)
    cv.border(x, y, w, h, INK, 2)
    pad = 16
    tx = x + pad
    tw = w - pad * 2 - 150  # text column; illustration takes the right 150px
    draw_text(cv, tx, y + 14, kicker, 2, RED)
    cv.hline(tx, tx + tw, y + 34, GREY, 1)
    lines = wrap(head, tw, 2)
    ly = y + 44
    for ln in lines[:3]:
        draw_text(cv, tx, ly, ln, 2, INK)
        ly += 18
    sub_lines = wrap(sub, tw, 2)
    ly += 4
    for ln in sub_lines[:2]:
        draw_text(cv, tx, ly, ln, 2, GREY)
        ly += 16
    ix = x + w - 150
    cv.vline(ix - 8, y + 10, y + h - 10, GREY, 1)
    illu(cv, ix, y + 8, 142, h - 16)


# ---------------------------------------------------------------- masthead
def masthead(cv):
    # nameplate
    draw_text(cv, W // 2, 22, "THE WORLD TODAY", 6, INK, align="c")
    cv.hline(24, W - 24, 78, RED, 4)
    cv.hline(24, W - 24, 86, INK, 2)
    draw_text(cv, W // 2, 96, "THURSDAY \u00b7 26 NOVEMBER 2026", 3,
              INK, align="c")
    cv.hline(24, W - 24, 126, INK, 2)


# ---------------------------------------------------------------- hero story
def hero(cv, x, y, w, h):
    cv.rect(x, y, w, h, WHITE)
    cv.border(x, y, w, h, INK, 3)
    tx = x + 20
    tw = w - 40 - 380  # text column; illustration on the right
    draw_text(cv, tx, y + 18, "KUWAIT", 2, RED)
    draw_text(cv, tx + tw, y + 18, "TOP STORY", 2, GREY, align="r")
    cv.hline(tx, x + w - 20, y + 40, GREY, 1)
    lines = wrap("DRONE STRIKE KILLS TWO ITALIANS", tw, 4)
    ly = y + 54
    for ln in lines:
        draw_text(cv, tx, ly, ln, 4, INK)
        ly += 36
    ly += 6
    for ln in wrap("TEHRAN DENIES BLAME AS GULF TENSIONS RISE", tw, 2):
        draw_text(cv, tx, ly, ln, 2, GREY)
        ly += 17
    ly += 10
    body = ("TWO ITALIAN TECHNICIANS WERE KILLED WHEN IRANIAN DRONES "
            "HIT A KUWAITI MILITARY SITE. KUWAIT AND ITALY BLAME IRAN. "
            "THE MEN WORKED ON AIR-DEFENCE DETECTION ANTENNAS.")
    for ln in wrap(body, tw, 2)[:5]:
        draw_text(cv, tx, ly, ln, 2, INK)
        ly += 17
    illu_drone(cv, x + w - 380, y + 10, 360, h - 20)


# ------------------------------------------------------------------- build
def build():
    cv = Canvas(W, H, PAPER)
    masthead(cv)

    hero(cv, 24, 140, W - 48, 280)

    gy, gh = 436, 170
    panel(cv, 24, gy, 482, gh, "SAUDI ARABIA",
          "REFINERY HIT, WORKER KILLED",
          "ARAMCO HALTS SOME JAZAN OPERATIONS", illu_refinery)
    panel(cv, 518, gy, 482, gh, "BRUSSELS",
          "DE COS TO LEAD THE ECB",
          "LAGARDE'S SUCCESSOR PICKED BY EUROZONE", illu_ecb)
    panel(cv, 24, gy + gh + 6, 482, gh, "NORTH KOREA",
          "KIM ORDERS NUCLEAR BUILD-UP",
          "TACTICAL WEAPONS FOR EVERY DOMAIN", illu_missile)
    panel(cv, 518, gy + gh + 6, 482, gh, "GUINEA-BISSAU",
          "VOTE DELAYED TO 2028",
          "JUNTA EXTENDS RULE TWO MORE YEARS", illu_ballot)

    # bottom strip: Thanksgiving storm
    bx, by, bw, bh = 24, 792, W - 48, 164
    cv.rect(bx, by, bw, bh, WHITE)
    cv.border(bx, by, bw, bh, INK, 2)
    illu_storm(cv, bx + 8, by + 8, 210, bh - 16)
    tx = bx + 236
    tw = bw - 236 - 20
    draw_text(cv, tx, by + 16, "UNITED STATES", 2, RED)
    cv.hline(tx, bx + bw - 20, by + 36, GREY, 1)
    ly = by + 48
    for ln in wrap("STORM DARKENS THANKSGIVING", tw, 3):
        draw_text(cv, tx, ly, ln, 3, INK)
        ly += 27
    ly += 4
    for ln in wrap("NEARLY 1M LOSE POWER; PARADE POSTPONED", tw, 2):
        draw_text(cv, tx, ly, ln, 2, GREY)
        ly += 17
    ly += 8
    for ln in wrap("POWER OUT AT PEAK FOR 961,000 CUSTOMERS; "
                   "450 FLIGHTS CANCELLED.", tw, 2)[:2]:
        draw_text(cv, tx, ly, ln, 2, INK)
        ly += 17

    # footer
    draw_text(cv, W // 2, 972, "SOURCES: REUTERS, CNN, AP, WSJ", 2,
              GREY, align="c")
    draw_text(cv, W // 2, 994, "THE WORLD TODAY - 26 NOVEMBER 2026", 2,
              GREY, align="c")
    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    cv = build()
    path = os.path.join(out_dir, "entry.png")
    size = write_png(cv, path)
    print(f"wrote {path} ({size} bytes)")


if __name__ == "__main__":
    main()
