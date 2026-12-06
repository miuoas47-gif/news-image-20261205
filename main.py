#!/usr/bin/env python3
"""Sum up 5 December 2026's world news in one image.

Entrypoint for make.fun competition news-image-20261205.
Runs with no arguments, writes summary.png into $MAKEFUN_OUTPUT_DIR,
exits 0. Pure standard library only: the PNG is encoded by hand with
zlib/struct and every glyph and pictogram is drawn in code, so the
output is byte-identical on every run (no network, no clock, no
randomness, no external files).
"""

import os
import struct
import sys
import zlib

# ---------------------------------------------------------------- canvas

W, H = 1600, 1000

PAPER = (244, 239, 228)
INK = (16, 24, 38)
NAVY = (16, 35, 61)
NAVY_LT = (28, 58, 94)
GOLD = (201, 162, 39)
WHITE = (255, 255, 255)
GREY = (90, 96, 104)
PANEL = (255, 255, 255)
TICKER_BG = (16, 35, 61)

RED = (176, 42, 48)
AMBER = (176, 124, 16)
BLUE = (31, 78, 121)
TEAL = (46, 125, 107)
DARKGOLD = (150, 108, 8)


class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)
        self.fill_rect(0, 0, w, h, bg)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def fill_rect(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = c

    def rect(self, x, y, w, h, c, t=1):
        self.fill_rect(x, y, w, t, c)
        self.fill_rect(x, y + h - t, w, t, c)
        self.fill_rect(x, y, t, h, c)
        self.fill_rect(x + w - t, y, t, h, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            for a in range(-(t // 2), t // 2 + 1):
                for b in range(-(t // 2), t // 2 + 1):
                    self.set(x0 + a, y0 + b, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def disc(self, cx, cy, r, c):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, c)

    def triangle(self, x0, y0, x1, y1, x2, y2, c):
        # filled triangle via scanline interpolation
        pts = sorted([(x0, y0), (x1, y1), (x2, y2)], key=lambda p: p[1])
        (ax, ay), (bx, by), (cx, cy) = pts
        if ay == cy:
            return
        for y in range(ay, cy + 1):
            if y < by:
                t1 = (y - ay) / (by - ay) if by != ay else 0
                xa = ax + (bx - ax) * t1
            else:
                t1 = (y - by) / (cy - by) if cy != by else 0
                xa = bx + (cx - bx) * t1
            t2 = (y - ay) / (cy - ay)
            xb = ax + (cx - ax) * t2
            lo, hi = sorted([int(round(xa)), int(round(xb))])
            for x in range(lo, hi + 1):
                self.set(x, y, c)


# ---------------------------------------------------------------- 5x7 font

# Each glyph: 7 rows of 5 bits, '#' = on.
GLYPHS = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "+": ("00000", "00100", "00100", "01110", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "*": ("00000", "00100", "10101", "01110", "10101", "00100", "00000"),
}


def text_width(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(cv, x, y, s, color, scale):
    s = s.upper()
    cx = x
    for ch in s:
        g = GLYPHS.get(ch, GLYPHS[" "])
        for ry, row in enumerate(g):
            for rx, bit in enumerate(row):
                if bit == "1":
                    cv.fill_rect(cx + rx * scale, y + ry * scale,
                                 scale, scale, color)
        cx += 6 * scale
    return cx


def draw_text_centered(cv, cx, y, s, color, scale):
    draw_text(cv, cx - text_width(s, scale) // 2, y, s, color, scale)


def wrap_text(s, max_w, scale):
    words = s.split(" ")
    lines, cur = [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        if text_width(trial, scale) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- icons

def icon_kyiv(cv, x, y, w, h):
    # City skyline at night, lit windows, orange blast over the rooftops.
    base = y + h - 8
    cv.fill_rect(x, y, w, h, (24, 34, 52))
    buildings = [(0, 78, 52), (58, 58, 44), (108, 88, 46), (160, 48, 50),
                 (216, 72, 44), (266, 90, 40), (312, 60, 48), (366, 84, 44),
                 (416, 66, 46)]
    for bx, bh, bw in buildings:
        cv.fill_rect(x + bx, base - bh, bw, bh, (52, 66, 92))
        for wy in range(base - bh + 8, base - 6, 14):
            for wx in range(x + bx + 7, x + bx + bw - 7, 14):
                cv.fill_rect(wx, wy, 5, 6, (240, 196, 90))
    cx, cy = x + w // 2, y + 52
    for r, col in ((46, (176, 42, 48)), (34, (226, 110, 30)),
                   (22, (244, 176, 60))):
        cv.disc(cx, cy, r, col)
    for k in range(12):
        import math
        a = k * 3.14159 * 2 / 12
        x1 = cx + int(46 * math.cos(a))
        y1 = cy + int(46 * math.sin(a))
        x2 = cx + int(62 * math.cos(a))
        y2 = cy + int(62 * math.sin(a))
        cv.line(x1, y1, x2, y2, (244, 176, 60), 3)
    for sx, sy, sr in ((x + 90, y + 30, 12), (x + 400, y + 26, 14),
                       (x + 330, y + 18, 9)):
        cv.disc(sx, sy, sr, (120, 128, 140))


def icon_lebanon(cv, x, y, w, h):
    # Cedar-green hills, a white band and a red blast burst.
    cv.fill_rect(x, y, w, h, (238, 232, 214))
    cv.fill_rect(x, y + h - 46, w, 46, (46, 110, 72))
    cv.fill_rect(x, y + h - 46, w, 6, (176, 42, 48))
    cv.triangle(x + w // 2 - 14, y + h - 46, x + w // 2 + 14, y + h - 46,
                x + w // 2, y + h - 96, (46, 110, 72))
    cv.fill_rect(x + w // 2 - 3, y + h - 96, 6, 26, (110, 84, 52))
    cx, cy = x + w - 78, y + 46
    for r, col in ((40, (176, 42, 48)), (28, (226, 110, 30)),
                   (16, (244, 176, 60))):
        cv.disc(cx, cy, r, col)
    import math
    for k in range(10):
        a = k * 3.14159 * 2 / 10 + 0.3
        cv.line(cx + int(40 * math.cos(a)), cy + int(40 * math.sin(a)),
                cx + int(54 * math.cos(a)), cy + int(54 * math.sin(a)),
                (244, 176, 60), 3)


def icon_kim(cv, x, y, w, h):
    # Two flags side by side: China (red, yellow stars) and North Korea
    # (blue-white-red-white-blue bands with a white disc).
    cv.fill_rect(x, y, w, h, (238, 232, 214))
    fx, fy, fw, fh = x + 30, y + 26, 180, 108
    cv.fill_rect(fx, fy, fw, fh, (222, 41, 16))
    cv.disc(fx + 34, fy + 28, 14, (255, 222, 0))
    for sx, sy in ((fx + 74, fy + 16), (fx + 92, fy + 32), (fx + 92, fy + 56),
                   (fx + 74, fy + 70)):
        cv.disc(sx, sy, 6, (255, 222, 0))
    gx, gy, gw, gh = x + w - 210, y + 26, 180, 108
    cv.fill_rect(gx, gy, gw, 18, (12, 60, 150))
    cv.fill_rect(gx, gy + 18, gw, 10, WHITE)
    cv.fill_rect(gx, gy + 28, gw, 52, (210, 20, 40))
    cv.fill_rect(gx, gy + 80, gw, 10, WHITE)
    cv.fill_rect(gx, gy + 90, gw, 18, (12, 60, 150))
    cv.disc(gx + 62, gy + 54, 22, WHITE)
    cv.disc(gx + 62, gy + 54, 14, (210, 20, 40))
    cv.line(x + 210, y + 134, x + 210, y + h - 10, (110, 84, 52), 4)
    cv.line(x + w - 210, y + 134, x + w - 210, y + h - 10, (110, 84, 52), 4)


def icon_bitcoin(cv, x, y, w, h):
    # A big gold coin with a B, tumbling down on a red arrow.
    cv.fill_rect(x, y, w, h, (238, 232, 214))
    cx, cy = x + w // 2 - 40, y + h // 2
    cv.disc(cx, cy, 58, (150, 108, 8))
    cv.disc(cx, cy, 52, (240, 176, 40))
    cv.disc(cx, cy, 40, (247, 197, 84))
    draw_text_centered(cv, cx, cy - 21, "B", WHITE, 6)
    ax, ay = x + w - 90, y + 18
    cv.line(ax, ay, ax + 52, ay + 52, (176, 42, 48), 6)
    cv.line(ax + 52, ay + 52, ax + 52, ay + 30, (176, 42, 48), 6)
    cv.line(ax + 52, ay + 52, ax + 30, ay + 52, (176, 42, 48), 6)
    draw_text(cv, x + 16, y + h - 30, "BELOW $50,000", (176, 42, 48), 2)


def icon_flood(cv, x, y, w, h):
    # Flood water rising over rooftops, with rain and a rescue tent.
    cv.fill_rect(x, y, w, h, (214, 228, 236))
    for i in range(8):
        cv.line(x + 20 + i * 52, y + 8, x + 8 + i * 52, y + 34, (120, 150, 180), 3)
    hx, hy = x + 40, y + h - 78
    cv.fill_rect(hx, hy, 120, 54, (150, 110, 130))
    cv.triangle(hx - 10, hy, hx + 130, hy, hx + 60, hy - 34, (120, 84, 60))
    cv.fill_rect(hx + 48, hy + 20, 24, 34, (90, 66, 50))
    for wy, col in ((y + h - 34, (46, 110, 160)), (y + h - 20, (31, 90, 140)),
                    (y + h - 6, (20, 70, 120))):
        for wx in range(x, x + w, 26):
            cv.disc(wx + 13, wy, 12, col)
    tx, ty = x + w - 190, y + h - 96
    cv.triangle(tx, ty, tx + 120, ty, tx + 60, ty - 44, (46, 125, 107))
    cv.fill_rect(tx + 50, ty, 20, 26, (30, 90, 78))


# ---------------------------------------------------------------- layout

PANELS = [
    dict(kicker="UKRAINE", accent=RED, title="KYIV HIT HARD",
         caption="Overnight strikes kill 25 in Kyiv. The German embassy "
                 "is damaged as bombardment hits the capital.",
         icon=icon_kyiv),
    dict(kicker="LEBANON", accent=AMBER, title="GRENADE ATTACK",
         caption="A grenade attack rocks Lebanon, adding to fears of a "
                 "wider escalation across the region.",
         icon=icon_lebanon),
    dict(kicker="NORTH KOREA", accent=BLUE, title="KIM LEAVES CHINA",
         caption="Kim Jong Un wraps up a visit to China, ending a rare "
                 "trip abroad amid warming ties with Beijing.",
         icon=icon_kim),
    dict(kicker="MARKETS", accent=DARKGOLD, title="BITCOIN BELOW $50,000",
         caption="Bitcoin slides under $50,000 as the crypto sell-off "
                 "deepens, wiping out recent gains.",
         icon=icon_bitcoin),
    dict(kicker="AID", accent=TEAL, title="FLOODS AND APPEAL",
         caption="Floods swamp Gaza while the UN launches a Horn of Africa "
                 "appeal for millions in need.",
         icon=icon_flood),
]

TICKER_LINES = [
    "KYIV: 25 KILLED  *  GERMAN EMBASSY DAMAGED  *  LEBANON: GRENADE ATTACK",
    "KIM JONG UN ENDS CHINA VISIT  *  BITCOIN BELOW $50,000  *  GAZA FLOODS",
    "UN HORN OF AFRICA APPEAL  *  5 DECEMBER 2026",
]


def draw_panel(cv, x, y, w, h, panel):
    cv.fill_rect(x, y, w, h, PANEL)
    cv.rect(x, y, w, h, (200, 192, 172), 2)
    cv.fill_rect(x, y, w, 44, panel["accent"])
    draw_text(cv, x + 16, y + 12, panel["kicker"], WHITE, 3)
    iy = y + 44
    panel["icon"](cv, x + 2, iy, w - 4, 150)
    ty = iy + 150 + 14
    title_lines = wrap_text(panel["title"], w - 32, 3)
    for line in title_lines:
        draw_text(cv, x + 16, ty, line, INK, 3)
        ty += 26
    ty += 4
    for line in wrap_text(panel["caption"], w - 32, 2):
        draw_text(cv, x + 16, ty, line, (52, 58, 68), 2)
        ty += 20


def build_image():
    cv = Canvas(W, H, PAPER)
    # Headline banner.
    cv.fill_rect(0, 0, W, 140, NAVY)
    cv.fill_rect(0, 140, W, 6, GOLD)
    draw_text(cv, 24, 22, "THE WORLD IN ONE PICTURE", WHITE, 6)
    draw_text(cv, 24, 96, "5 DECEMBER 2026", GOLD, 3)
    draw_text(cv, W - 24 - text_width("WORLD NEWS", 3), 96, "WORLD NEWS",
              (200, 208, 220), 3)
    # Top row: three panels.
    top_y, top_h = 164, 380
    xs = [24, 549, 1074]
    ws = [501, 501, 502]
    for i in range(3):
        draw_panel(cv, xs[i], top_y, ws[i], top_h, PANELS[i])
    # Bottom row: two panels.
    bot_y, bot_h = 568, 300
    draw_panel(cv, 24, bot_y, 764, bot_h, PANELS[3])
    draw_panel(cv, 812, bot_y, 764, bot_h, PANELS[4])
    # Ticker strip: three short lines, each fitted to the canvas width,
    # plus a credit line underneath.
    cv.fill_rect(0, 884, W, 92, TICKER_BG)
    cv.fill_rect(0, 884, W, 4, GOLD)
    ty = 896
    for line in TICKER_LINES:
        draw_text(cv, 24, ty, line, (240, 196, 90), 2)
        ty += 20
    draw_text(cv, 24, 956, "DRAWN IN CODE  *  ONE IMAGE, ONE DAY",
              (160, 172, 188), 2)
    return cv


# ---------------------------------------------------------------- PNG encode

def chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(cv, path):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * cv.w * 3:(y + 1) * cv.w * 3]
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "output")
    os.makedirs(out_dir, exist_ok=True)
    cv = build_image()
    write_png(cv, os.path.join(out_dir, "summary.png"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
