#!/usr/bin/env python3
"""THE WORLD IN ONE DAY - 27 November 2026 in one image (make.fun news-image-20261127).

Renders a magazine-style newspaper front page at 2x internal resolution
(2048x2048) and box-downscales to 1024x1024 for smooth, anti-aliased
edges, gradients and letterforms. Pure stdlib, deterministic, no network.
Writes only to $MAKEFUN_OUTPUT_DIR/entry.png.
"""
import os
import struct
import zlib
from math import isqrt

SS = 2                      # supersampling factor
FW, FH = 1024, 1024         # final size
W, H = FW * SS, FH * SS     # internal canvas
px = bytearray(W * H * 3)

PAPER = (246, 241, 229)
INK = (28, 29, 38)
GRAY = (96, 96, 104)
RED = (176, 44, 38)
NAVY = (23, 41, 62)
GOLD = (216, 164, 65)

CHIP = {
    "CONFIRMED": (30, 122, 70),
    "CLAIM": (188, 102, 0),
    "REPORTED": (37, 99, 168),
    "PENDING": (109, 79, 161),
    "FORECAST": (15, 118, 110),
}


def blend(c1, c2, t):
    return (int(c1[0] + (c2[0] - c1[0]) * t),
            int(c1[1] + (c2[1] - c1[1]) * t),
            int(c1[2] + (c2[2] - c1[2]) * t))


def rect(x, y, w, h, col):
    x0 = max(0, int(x * SS + 0.5)); y0 = max(0, int(y * SS + 0.5))
    x1 = min(W, int((x + w) * SS + 0.5)); y1 = min(H, int((y + h) * SS + 0.5))
    if x1 <= x0 or y1 <= y0:
        return
    line = bytes(col) * (x1 - x0)
    n = (x1 - x0) * 3
    for yy in range(y0, y1):
        o = yy * W * 3 + x0 * 3
        px[o:o + n] = line


def vgrad(x, y, w, h, c1, c2):
    y0 = max(0, int(y * SS + 0.5)); y1 = min(H, int((y + h) * SS + 0.5))
    x0 = max(0, int(x * SS + 0.5)); x1 = min(W, int((x + w) * SS + 0.5))
    if x1 <= x0 or y1 <= y0:
        return
    n = (x1 - x0) * 3
    span = max(1, y1 - y0 - 1)
    for yy in range(y0, y1):
        col = blend(c1, c2, (yy - y0) / span)
        o = yy * W * 3 + x0 * 3
        px[o:o + n] = bytes(col) * (x1 - x0)


def disc(cx, cy, r, col):
    cx2, cy2, r2 = cx * SS, cy * SS, r * SS
    y0 = max(0, int(cy2 - r2)); y1 = min(H, int(cy2 + r2) + 1)
    line_cache = {}
    for yy in range(y0, y1):
        dy = yy - cy2
        rem = r2 * r2 - dy * dy
        if rem < 0:
            continue
        dx = isqrt(int(rem))
        x0 = max(0, int(cx2 - dx)); x1 = min(W, int(cx2 + dx))
        if x1 <= x0:
            continue
        wdt = x1 - x0
        if wdt not in line_cache:
            line_cache[wdt] = bytes(col) * wdt
        o = yy * W * 3 + x0 * 3
        px[o:o + wdt * 3] = line_cache[wdt]


def ellipse(cx, cy, rx, ry, col):
    cx2, cy2, rx2, ry2 = cx * SS, cy * SS, rx * SS, ry * SS
    y0 = max(0, int(cy2 - ry2)); y1 = min(H, int(cy2 + ry2) + 1)
    for yy in range(y0, y1):
        t = (yy - cy2) / ry2
        rem = 1.0 - t * t
        if rem < 0:
            continue
        dx = int(rx2 * rem ** 0.5)
        x0 = max(0, int(cx2 - dx)); x1 = min(W, int(cx2 + dx))
        if x1 <= x0:
            continue
        o = yy * W * 3 + x0 * 3
        px[o:o + (x1 - x0) * 3] = bytes(col) * (x1 - x0)


def line(x1, y1, x2, y2, w, col):
    steps = max(2, int(max(abs(x2 - x1), abs(y2 - y1)) * SS / max(1.0, w * 0.45)))
    r = w / 2.0
    for i in range(steps + 1):
        t = i / steps
        disc(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, col)


def poly(points, col):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    y0 = max(0, int(min(ys))); y1 = min(H, int(max(ys)) + 1)
    n = len(pts)
    for yy in range(y0, y1):
        yc = yy + 0.5
        xs = []
        for i in range(n):
            xa, ya = pts[i]; xb, yb = pts[(i + 1) % n]
            if (ya <= yc < yb) or (yb <= yc < ya):
                xs.append(xa + (yc - ya) * (xb - xa) / (yb - ya))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            x0 = max(0, int(xs[i])); x1 = min(W, int(xs[i + 1]))
            if x1 > x0:
                o = yy * W * 3 + x0 * 3
                px[o:o + (x1 - x0) * 3] = bytes(col) * (x1 - x0)


def frame(x, y, w, h, col, t=1.2):
    rect(x, y, w, t, col); rect(x, y + h - t, w, t, col)
    rect(x, y, t, h, col); rect(x + w - t, y, t, h, col)


# ---------------------------------------------------------------- font (5x7)
_F = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11100", "10010", "10001", "10001", "10001", "10010", "11100"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    'X': ("10001", "01010", "00100", "00100", "00100", "01010", "10001"),
    'Y': ("10001", "01010", "00100", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    '3': ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ',': ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ':': ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ';': ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '?': ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
    '-': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    '+': ("00000", "00100", "00100", "01110", "00100", "00100", "00000"),
    '/': ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    '%': ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '$': ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    '&': ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    '*': ("00000", "10101", "01110", "10101", "00000", "00000", "00000"),
    '#': ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    '=': ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    '<': ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    '>': ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
    '@': ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
}


def twidth(s, u, spacing=0.0):
    return len(s) * (6.0 + spacing) * u - spacing * u


def text(x, y, s, u, col, bold=False, spacing=0.0):
    cw = u * (1.38 if bold else 1.03)
    cx = x
    for ch in s.upper():
        g = _F.get(ch, _F[' '])
        for r in range(7):
            row = g[r]
            if '1' not in row:
                continue
            yy = y + r * u
            for c in range(5):
                if row[c] == '1':
                    rect(cx + c * u, yy, cw, u * 1.03, col)
        cx += (6.0 + spacing) * u
    return cx


def text_c(cx, y, s, u, col, bold=False):
    return text(cx - twidth(s, u) / 2.0, y, s, u, col, bold)


def text_r(xr, y, s, u, col, bold=False):
    return text(xr - twidth(s, u), y, s, u, col, bold)


def fit_u(s, u, maxw):
    while twidth(s, u) > maxw and u > 0.8:
        u -= 0.04
    return u


def wrap(s, u, maxw):
    words = s.split()
    lines, cur = [], ""
    for wd in words:
        t = (cur + " " + wd).strip()
        if twidth(t, u) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


class LCG:
    def __init__(self, seed):
        self.s = seed & 0x7fffffff

    def next(self, n):
        self.s = (self.s * 1103515245 + 12345) & 0x7fffffff
        return self.s % n


# ---------------------------------------------------------------- scenes
def hero_scene(x, y, w, h):
    horizon = y + 190
    vgrad(x, y, w, horizon - y, (46, 74, 107), (233, 164, 92))
    vgrad(x, horizon - 26, w, 26, (233, 164, 92), (198, 128, 84))
    # sun + halo
    disc(x + 445, y + 74, 46, (238, 178, 100))
    disc(x + 445, y + 74, 36, (243, 192, 96))
    disc(x + 445, y + 74, 27, (247, 203, 96))
    # distant shores
    poly([(x, horizon), (x + 62, y + 168), (x + 118, horizon)], (98, 108, 112))
    poly([(x + w - 58, horizon), (x + w, y + 148), (x + w, horizon)], (69, 88, 76))
    # jet + contrails
    line(x + 118, y + 44, x + 232, y + 52, 2.2, (216, 224, 232))
    line(x + 118, y + 66, x + 234, y + 60, 2.2, (216, 224, 232))
    poly([(x + 232, y + 54), (x + 288, y + 48), (x + 304, y + 56),
          (x + 288, y + 64), (x + 234, y + 62)], (20, 24, 31))
    poly([(x + 258, y + 62), (x + 272, y + 74), (x + 282, y + 62)], (20, 24, 31))
    # birds
    for bx, by in ((150, 128), (186, 118), (540, 120)):
        line(x + bx, y + by, x + bx + 7, y + by - 4, 1.6, (40, 48, 58))
        line(x + bx + 7, y + by - 4, x + bx + 14, y + by, 1.6, (40, 48, 58))
    # sea
    vgrad(x, horizon, w, y + h - horizon, (39, 75, 99), (18, 36, 56))
    rng = LCG(20261127)
    for _ in range(46):
        wx = x + 8 + rng.next(int(w - 40))
        wy = horizon + 8 + rng.next(int(y + h - horizon - 44))
        ln = 8 + rng.next(12)
        line(wx, wy, wx + ln, wy, 1.3, (96, 138, 164))
    # ship hull
    poly([(x + 58, y + 240), (x + 562, y + 240), (x + 530, y + 286),
          (x + 92, y + 286)], (31, 42, 54))
    poly([(x + 92, y + 286), (x + 530, y + 286), (x + 522, y + 276),
          (x + 100, y + 276)], (163, 51, 39))
    line(x + 92, y + 284, x + 528, y + 284, 1.6, (210, 220, 226))
    # container stacks
    cols = [(179, 74, 58), (58, 110, 165), (74, 158, 107), (201, 134, 47),
            (122, 91, 166), (63, 143, 138)]
    for r in range(2):
        for i in range(8):
            cx0 = x + 118 + i * 44
            cy0 = y + 196 + r * 22
            c = cols[(i + r * 3) % len(cols)]
            rect(cx0, cy0, 42, 21, c)
            rect(cx0, cy0, 42, 4, blend(c, (255, 255, 255), 0.28))
            rect(cx0, cy0, 3, 21, blend(c, (0, 0, 0), 0.18))
    # bridge + funnel
    rect(x + 472, y + 156, 62, 84, (232, 230, 223))
    rect(x + 472, y + 156, 62, 8, (198, 196, 188))
    for r in range(3):
        for i in range(4):
            rect(x + 479 + i * 14, y + 172 + r * 14, 9, 7, (38, 52, 68))
    rect(x + 494, y + 128, 26, 30, (44, 48, 56))
    rect(x + 494, y + 128, 26, 7, (176, 44, 38))
    line(x + 452, y + 240, x + 452, y + 168, 2.4, (30, 34, 40))
    line(x + 452, y + 170, x + 486, y + 182, 1.6, (30, 34, 40))
    # funnel smoke
    for i, (dx, dy, r) in enumerate(((0, -12, 7), (-13, -26, 10), (-29, -42, 14),
                                     (-48, -58, 18), (-70, -74, 23))):
        c = blend((104, 110, 118), (233, 164, 92), 0.10 + i * 0.13)
        disc(x + 507 + dx, y + 126 + dy, r, c)
    # stern fire + dark plume (the hit)
    for i, (dx, dy, r) in enumerate(((0, 0, 15), (-12, -22, 19), (-26, -46, 24),
                                     (-42, -72, 29), (-58, -100, 34))):
        c = blend((52, 54, 60), (120, 116, 112), i * 0.16)
        disc(x + 88 + dx, y + 226 + dy, r, c)
    disc(x + 88, y + 232, 13, (224, 110, 40))
    disc(x + 88, y + 234, 8, (243, 178, 60))
    disc(x + 88, y + 236, 4, (250, 226, 140))
    # caption band
    rect(x, y + h - 26, w, 26, (13, 20, 28))
    text(x + 12, y + h - 18, "A SECOND SHIP THAT TRIED TO RUN THE BLOCKADE LIES DISABLED - CREW SAFE.",
         1.28, (240, 240, 235), bold=True)
    frame(x, y, w, h, INK, 1.4)


def tile_base(x, y, w, h, c1, c2):
    vgrad(x, y, w, h, c1, c2)


def t_grain(x, y, w, h):
    tile_base(x, y, w, h, (168, 198, 224), (214, 228, 238))
    rect(x, y + h - 16, w, 16, (43, 84, 116))
    poly([(x + 18, y + h - 18), (x + 96, y + h - 18), (x + 88, y + h - 8),
          (x + 26, y + h - 8)], (31, 42, 54))
    for i, c in enumerate(((201, 134, 47), (179, 74, 58), (58, 110, 165))):
        rect(x + 34 + i * 18, y + h - 27, 16, 9, c)
    for i in range(3):
        sx = x + 116 + i * 14
        line(sx, y + h - 6, sx, y + 12, 1.8, (168, 124, 40))
        for k in range(3):
            ellipse(sx - 4, y + 16 + k * 7, 3.4, 4.6, (216, 164, 65))
            ellipse(sx + 4, y + 16 + k * 7, 3.4, 4.6, (216, 164, 65))


def t_storm(x, y, w, h):
    tile_base(x, y, w, h, (52, 62, 78), (96, 106, 122))
    for cx, cy, r in ((34, 16, 13), (58, 12, 16), (86, 15, 14), (112, 12, 15), (136, 16, 12)):
        disc(x + cx, y + cy, r, (70, 78, 94))
    poly([(x + 84, y + 22), (x + 70, y + 40), (x + 80, y + 40), (x + 66, y + 54),
          (x + 90, y + 34), (x + 81, y + 34), (x + 94, y + 22)], (250, 205, 60))
    for hx in (14, 118):
        rect(x + hx, y + h - 16, 30, 16, (22, 26, 34))
        poly([(x + hx - 3, y + h - 16), (x + hx + 15, y + h - 26), (x + hx + 33, y + h - 16)],
             (16, 19, 25))
        rect(x + hx + 11, y + h - 11, 7, 7, (30, 34, 42))
    rng = LCG(77)
    for _ in range(12):
        rx = x + 4 + rng.next(int(w - 10))
        line(rx, y + 26, rx - 3, y + 34, 1.1, (170, 190, 210))


def t_balloon(x, y, w, h):
    tile_base(x, y, w, h, (170, 205, 232), (226, 238, 246))
    cx, cy = x + w / 2, y + 22
    ellipse(cx, cy, 27, 20, (198, 52, 48))
    ellipse(cx, cy, 18, 20, (240, 240, 238))
    ellipse(cx, cy, 9, 20, (46, 92, 160))
    line(cx - 14, cy + 17, cx - 4, cy + 30, 1.2, (60, 60, 66))
    line(cx + 14, cy + 17, cx + 4, cy + 30, 1.2, (60, 60, 66))
    rect(cx - 6, cy + 30, 12, 8, (140, 96, 52))
    rect(x, y + h - 6, w, 6, (110, 116, 108))
    for fx in (cx - 34, cx + 30):
        disc(x + 0 + fx - x + x - x + fx, y + h - 10, 2.4, (40, 40, 46)) if False else None
    disc(cx - 34, y + h - 9, 2.4, (40, 40, 46))
    disc(cx + 30, y + h - 9, 2.4, (40, 40, 46))


def t_ebola(x, y, w, h):
    tile_base(x, y, w, h, (240, 232, 205), (232, 220, 188))
    poly([(x + 52, y + 8), (x + 84, y + 6), (x + 98, y + 18), (x + 92, y + 34),
          (x + 98, y + 46), (x + 78, y + 50), (x + 62, y + 42), (x + 48, y + 26)],
         (206, 172, 106))
    disc(x + 122, y + 26, 13, (245, 245, 242))
    rect(x + 118.6, y + 17, 6.8, 18, (198, 44, 40))
    rect(x + 113, y + 22.6, 18, 6.8, (198, 44, 40))
    disc(x + 30, y + 40, 3, (178, 60, 50))
    disc(x + 40, y + 44, 2.4, (178, 60, 50))


def t_spain(x, y, w, h):
    tile_base(x, y, w, h, (226, 232, 238), (240, 242, 244))
    poly([(x + 42, y + 34), (x + 122, y + 34), (x + 114, y + 52), (x + 50, y + 52)],
         (84, 92, 108))
    rect(x + 42, y + 30, 80, 6, (58, 64, 78))
    rect(x + 66, y + 32, 32, 3.4, (20, 22, 28))
    rect(x + 62, y + 8, 40, 26, (248, 248, 246))
    rect(x + 62, y + 15, 40, 5, (198, 44, 40))
    rect(x + 62, y + 25, 40, 5, (238, 190, 60))
    line(x + 70, y + 20, x + 76, y + 26, 2.0, (30, 122, 70))
    line(x + 76, y + 26, x + 90, y + 12, 2.0, (30, 122, 70))


def t_china(x, y, w, h):
    tile_base(x, y, w, h, (242, 245, 240), (250, 250, 247))
    line(x + 14, y + 8, x + 14, y + 46, 1.6, (120, 124, 128))
    line(x + 14, y + 46, x + 108, y + 46, 1.6, (120, 124, 128))
    pts = [(18, 42), (36, 38), (52, 40), (68, 30), (84, 26), (104, 12)]
    for i in range(len(pts) - 1):
        line(x + pts[i][0], y + pts[i][1], x + pts[i + 1][0], y + pts[i + 1][1],
             2.6, (30, 140, 74))
    poly([(x + 104, y + 12), (x + 96, y + 12), (x + 103, y + 5)], (30, 140, 74))
    text(x + 106, y + 26, "+3.74%", 1.45, (24, 120, 64), bold=True)


def t_sat(x, y, w, h):
    tile_base(x, y, w, h, (10, 16, 34), (24, 36, 62))
    rng = LCG(4242)
    for _ in range(16):
        disc(x + 3 + rng.next(int(w - 6)), y + 3 + rng.next(int(h - 16)), 0.9,
             (235, 238, 245))
    disc(x + w / 2, y + h + 34, 62, (58, 110, 165))
    disc(x + w / 2, y + h + 34, 62, (0, 0, 0)) if False else None
    ellipse(x + w / 2, y + h - 2, 66, 10, (52, 102, 156))
    for sx, sy, s in ((52, 20, 1.0), (106, 12, 0.7), (128, 30, 0.55)):
        rect(x + sx - 5 * s, y + sy - 4 * s, 10 * s, 8 * s, (196, 200, 208))
        rect(x + sx - 16 * s, y + sy - 3 * s, 9 * s, 6 * s, (64, 102, 178))
        rect(x + sx + 7 * s, y + sy - 3 * s, 9 * s, 6 * s, (64, 102, 178))


def t_eu(x, y, w, h):
    tile_base(x, y, w, h, (30, 58, 122), (38, 72, 148))
    import math
    cx, cy = x + w / 2, y + h / 2
    for i in range(12):
        a = i * math.pi / 6.0
        disc(cx + 30 * math.cos(a), cy + 17 * math.sin(a), 2.6, (244, 197, 66))
    text_c(cx, cy - 6, "EU", 1.7, (245, 245, 245), bold=True)


def t_shield(x, y, w, h):
    tile_base(x, y, w, h, (228, 230, 233), (240, 241, 243))
    cx = x + w / 2
    poly([(cx - 20, y + 8), (cx + 20, y + 8), (cx + 20, y + 28), (cx, y + 50),
          (cx - 20, y + 28)], (96, 104, 116))
    poly([(cx - 18.2, y + 30), (cx + 18.2, y + 30), (cx, y + 50)], (176, 44, 38))
    disc(cx, y + 22, 5.5, (244, 197, 66))
    rect(cx - 1.6, y + 15, 3.2, 14, (60, 64, 72))
    rect(cx - 6, y + 19.5, 12, 3.2, (60, 64, 72))


def t_globe(x, y, w, h):
    tile_base(x, y, w, h, (250, 240, 222), (252, 246, 230))
    disc(x + 56, y + 27, 21, (66, 118, 178))
    poly([(x + 44, y + 14), (x + 58, y + 10), (x + 62, y + 20), (x + 50, y + 24),
          (x + 42, y + 20)], (88, 156, 96))
    poly([(x + 58, y + 32), (x + 70, y + 30), (x + 72, y + 40), (x + 60, y + 42)],
         (88, 156, 96))
    rect(x + 108, y + 10, 7, 30, (232, 232, 230))
    rect(x + 109.6, y + 14, 3.8, 26, (214, 60, 44))
    disc(x + 111.5, y + 44, 6.5, (214, 60, 44))
    frame(x + 108, y + 10, 7, 30, (120, 120, 124), 0.9)
    text(x + 122, y + 8, "+2C", 1.4, (198, 44, 38), bold=True)


def t_wheat(x, y, w, h):
    tile_base(x, y, w, h, (246, 238, 214), (250, 244, 226))
    for i, sx in enumerate((52, 76, 100)):
        line(x + sx, y + 46, x + sx, y + 12, 2.0, (178, 132, 44))
        for k in range(3):
            ellipse(x + sx - 4.4, y + 15 + k * 7, 3.4, 4.8, (222, 172, 72))
            ellipse(x + sx + 4.4, y + 15 + k * 7, 3.4, 4.8, (222, 172, 72))
    ellipse(x + 76, y + 50, 30, 7, (146, 100, 58))
    ellipse(x + 76, y + 48, 30, 6, (170, 122, 74))


def t_boat(x, y, w, h):
    tile_base(x, y, w, h, (150, 188, 214), (58, 104, 140))
    vgrad(x, y + 30, w, h - 30, (58, 104, 140), (34, 72, 104))
    poly([(x + 34, y + 34), (x + 128, y + 34), (x + 116, y + 44), (x + 46, y + 44)],
         (120, 74, 44))
    rect(x + 40, y + 30, 82, 5, (146, 96, 56))
    for i, c in enumerate(((232, 198, 160), (120, 84, 60), (240, 214, 180),
                            (96, 66, 48), (226, 186, 148))):
        hx = x + 54 + i * 13
        disc(hx, y + 24, 3.2, c)
        rect(hx - 2.6, y + 27, 5.2, 5, c)
    for wx in (16, 66, 118):
        line(x + wx, y + 49, x + wx + 12, y + 49, 1.4, (210, 228, 240))


TILES = [
    (t_grain, "BLACK SEA GRAIN DEAL"),
    (t_storm, "US STORM OUTAGES"),
    (t_balloon, "MACY PARADE MOVED"),
    (t_ebola, "CONGO EBOLA 12,000"),
    (t_spain, "SPAIN VOTES SUNDAY"),
    (t_china, "CHINA STOCKS SOAR"),
    (t_sat, "1M SATELLITES CLEARED"),
    (t_eu, "EU SUMMIT: NO DEAL"),
    (t_shield, "GERMAN DEFENCE RECORD"),
    (t_globe, "EARTH PAST 2C WEEK"),
    (t_wheat, "HUNGER: 16 HOTSPOTS"),
    (t_boat, "CANARY BOAT DEATHS"),
]

STORIES = [
    ("PENDING", "KYIV OFFERS BLACK SEA CEASEFIRE FOR GRAIN"),
    ("CONFIRMED", "EU SUMMIT ENDS WITH NO DEAL ON $1.7T BUDGET"),
    ("CLAIM", "RUSSIA HITS UKRAINE ENERGY; KYIV CLAIMS LASER"),
    ("CONFIRMED", "SPAIN VOTES SUNDAY: CONSERVATIVES LEAD POLLS"),
    ("CONFIRMED", "HERNANDEZ DE COS PICKED AS NEXT ECB CHIEF"),
    ("CONFIRMED", "CONGO EBOLA PASSES 12,000 CASES, 5,900 DEATHS"),
    ("CONFIRMED", "US STORMS CUT POWER; 400 FLIGHTS CANCELLED"),
    ("CONFIRMED", "KENYA COURT CONVICTS CULT LEADER MACKENZIE"),
    ("REPORTED", "ISRAEL STRIKES KILL 4 IN GAZA; MSF: 2 DEAD"),
    ("CONFIRMED", "MECCA PACT STATES CONDEMN HOUTHI ATTACKS"),
    ("CLAIM", "ITALY, KUWAIT BLAME IRAN; TEHRAN DENIES"),
    ("CONFIRMED", "BAGHDAD ORDERS TAKEOVER OF KURDISH OIL"),
    ("CONFIRMED", "US PROPOSES NEW TARIFFS; JAPAN PUSHES BACK"),
    ("CONFIRMED", "SHANGHAI +3.74%: CHINA STOCKS' BEST IN 2 YEARS"),
    ("CONFIRMED", "NORSE ATLANTIC BANKRUPT; UK BILLS +26%"),
    ("CONFIRMED", "AI SHARES REBOUND; SANDISK +16%, AI DEAL"),
    ("CONFIRMED", "FCC CLEARS SPACEX PLAN FOR 1M SATELLITES"),
    ("CONFIRMED", "GERMANY APPROVES RECORD DEFENCE SPENDING"),
    ("CONFIRMED", "ESTONIA TO SHUT 5 RUSSIA CROSSINGS DEC 1"),
    ("CONFIRMED", "TAIWAN VOTES SATURDAY, TEST FOR PRES. LAI"),
    ("CONFIRMED", "CANADA COURT UPHOLDS QUEBEC SYMBOLS BAN"),
    ("CONFIRMED", "NZ FINAL: LUXON COALITION ONE SEAT SHORT"),
    ("REPORTED", "EARTH ABOVE 2C FOR 7 STRAIGHT DAYS, A FIRST"),
    ("CONFIRMED", "UN: HUNGER TO DEEPEN IN 16 HOTSPOTS"),
    ("CONFIRMED", "8 MIGRANTS DEAD ON BOAT NEAR CANARY ISLANDS"),
    ("CONFIRMED", "BANGLADESH: 400 GARMENT FACTORIES SHUT"),
    ("CONFIRMED", "BRAZIL: LULA NAMES TRABUCO CAPPI FINANCE MINISTER"),
    ("CONFIRMED", "VENEZUELA TO REPEAL BAN ON OPPOSITION FIGURES"),
    ("CONFIRMED", "AUSTRALIA PASSES 20% DOMESTIC GAS RESERVE"),
    ("CONFIRMED", "TOKYO CORE INFLATION 2.9%, HIGHEST SINCE JUL 25"),
    ("CONFIRMED", "UK NET MIGRATION 77,000, LOWEST SINCE 1997"),
    ("CLAIM", "KIM URGES BIGGER ARSENAL; RUSSIA DENIES SAT"),
    ("CONFIRMED", "BOGOR: SEARCH ENDS FOR 14 MINERS, 13 DEAD"),
    ("CONFIRMED", "BANGKOK OIL BLAST INJURES 9, 3 CRITICALLY"),
    ("CONFIRMED", "SOUTH KOREA RAISES KEY RATE TO 3.25%"),
    ("CONFIRMED", "TANKER CAPSIZES OFF IBIZA: 1 DEAD, 16 SAVED"),
    ("FORECAST", "BLACK FRIDAY: ADOBE SEES $13BN; BRENT NEAR $97"),
]


def build():
    rect(0, 0, FW, FH, PAPER)
    # page frame
    frame(4, 4, FW - 8, FH - 8, INK, 1.6)
    frame(7.5, 7.5, FW - 15, FH - 15, INK, 0.7)

    # ---- masthead
    text_c(512, 14, "THE WORLD IN ONE DAY", 5.6, INK, bold=True)
    rect(10, 57, 1004, 3, INK)
    rect(10, 63, 1004, 1, INK)
    text(10, 68, "FRIDAY 27 NOVEMBER 2026", 1.55, INK, bold=True)
    text_c(512, 68, "38 STORIES - 11 REGIONS - ONE IMAGE", 1.55, RED, bold=True)
    text_r(1012, 68, "ALL STORIES DATED 27 NOV", 1.5, INK, bold=True)

    # ---- day sweeps west strip
    rect(10, 84, 1004, 32, NAVY)
    for dx in range(16, 1000, 16):
        rect(10 + dx, 99.4, 8, 1.4, (216, 164, 65))
    cities = [("TOKYO", "UTC+9"), ("SHANGHAI", "UTC+8"), ("BOGOR", "UTC+7"),
              ("HORMUZ", "UTC+4:30"), ("KYIV", "UTC+2"), ("MADRID", "UTC+1"),
              ("LONDON", "UTC+0"), ("NEW YORK", "UTC-5")]
    for i, (nm, off) in enumerate(cities):
        cx = 72 + i * 125.7
        text_c(cx, 87, nm, 1.3, (245, 245, 242), bold=True)
        disc(cx, 100, 2.6, GOLD)
        text_c(cx, 104.5, off, 1.1, GOLD, bold=True)
    disc(990, 93, 6, GOLD)
    for a in range(8):
        import math
        x2 = 990 + 10.5 * math.cos(a * math.pi / 4)
        y2 = 93 + 10.5 * math.sin(a * math.pi / 4)
        line(990 + 7.5 * math.cos(a * math.pi / 4), 93 + 7.5 * math.sin(a * math.pi / 4),
             x2, y2, 1.3, GOLD)

    # ---- hero
    hero_scene(10, 124, 620, 340)
    rx, rw = 642, 372
    text(rx, 126, "LEAD STORY - GULF OF OMAN", 1.5, RED, bold=True)
    hy = 144
    for ln in ("US DISABLES A", "SECOND SHIP", "BREACHING THE", "IRAN BLOCKADE"):
        text(rx, hy, ln, 3.05, INK, bold=True)
        hy += 28.5
    rect(rx, hy + 2, rw, 2, INK)
    by = hy + 12
    body = ("US AIRCRAFT FIRED PRECISION MUNITIONS AT THE STERN OF A PALAU-FLAGGED "
            "MERCHANT SHIP AFTER REPEATED WARNINGS. ITS PROPULSION WAS KNOCKED OUT; "
            "THE CREW IS UNHARMED. IT IS THE SECOND BLOCKADE RUNNER STOPPED.")
    for ln in wrap(body, 1.45, rw):
        text(rx, by, ln, 1.45, INK)
        by += 13.4
    by += 4
    for ln in ("TEHRAN ADVISER MOKHBER:", '"THE STRAIT OF HORMUZ WILL', 'NOT REOPEN."'):
        text(rx, by, ln, 1.45, NAVY, bold=True)
        by += 13.4
    by += 3
    text(rx, by, "SOURCE: US CENTRAL COMMAND VIA CBS / AL JAZEERA / PBS", 1.13, GRAY)
    # date check box
    dcy = 396
    rect(rx, dcy, rw, 68, (252, 248, 238))
    frame(rx, dcy, rw, 68, INK, 1.1)
    text(rx + 9, dcy + 6, "DATE CHECK - LEFT OUT, AND WHY", 1.25, RED, bold=True)
    dc_lines = [
        "SAUDI JAZAN ATTACK: THURSDAY 26 NOV - EXCLUDED.",
        "ACEH + SUMATRA FLOOD FIGURES: DATA AS OF 25 NOV.",
        "OLESHKY CEASEFIRE: TIMING UNVERIFIED - EXCLUDED.",
        "OIL SPLIT $91 VS $97 - NEAR $97 PRINTED HERE.",
    ]
    ly = dcy + 21
    for ln in dc_lines:
        text(rx + 9, ly, ln, 1.12, INK)
        ly += 11

    # ---- tiles
    text(10, 472, "THE DAY IN PICTURES - TWELVE MORE SCENES FROM FRIDAY", 1.5, INK, bold=True)
    tw_ = (1004 - 5 * 5) / 6.0
    for i, (fn, cap) in enumerate(TILES):
        col, row = i % 6, i // 6
        tx = 10 + col * (tw_ + 5)
        ty = 490 + row * 82
        rect(tx - 1.5, ty - 1.5, tw_ + 3, 81, (228, 222, 205))
        fn(tx, ty, tw_, 54)
        frame(tx, ty, tw_, 54, INK, 1.0)
        rect(tx, ty + 54, tw_, 24, (32, 34, 43))
        text_c(tx + tw_ / 2, ty + 61.5, cap, fit_u(cap, 1.12, tw_ - 8),
               (243, 243, 240), bold=True)

    # ---- map strip
    my = 664
    vgrad(10, my, 1004, 54, (186, 207, 222), (168, 192, 210))
    land = (216, 199, 158)
    poly([(105, my + 15), (170, my + 8), (225, my + 12), (245, my + 25),
          (215, my + 32), (205, my + 45), (185, my + 50), (160, my + 38),
          (130, my + 32), (108, my + 24)], land)
    poly([(455, my + 10), (520, my + 6), (560, my + 12), (575, my + 24),
          (560, my + 32), (565, my + 44), (545, my + 52), (520, my + 50),
          (505, my + 36), (480, my + 28), (458, my + 22)], land)
    poly([(575, my + 8), (700, my + 4), (830, my + 10), (905, my + 20),
          (880, my + 36), (800, my + 32), (720, my + 40), (650, my + 36),
          (590, my + 24)], land)
    poly([(905, my + 44), (960, my + 42), (975, my + 50), (930, my + 52)], land)
    text(16, my + 5, "WHERE IT HAPPENED", 1.15, (52, 74, 94), bold=True)
    pins = [("NEW YORK", 185, 24, -52, -9), ("CANARY IS", 438, 28, -6, 12),
            ("MADRID", 468, 20, -14, -10), ("KYIV", 548, 16, 6, -9),
            ("GULF OF OMAN", 612, 28, 6, 2), ("CONGO", 520, 40, 8, 5),
            ("BOGOR", 798, 38, -12, 6), ("TOKYO", 878, 18, 4, -9),
            ("NZ", 958, 46, -16, -9)]
    for nm, px_, py_, ox, oy in pins:
        disc(px_, my + py_, 4.4, (250, 250, 248))
        disc(px_, my + py_, 3.1, RED)
        text(px_ + ox, my + py_ + oy, nm, 0.95, (40, 56, 72), bold=True)
    frame(10, my, 1004, 54, INK, 1.1)

    # ---- stories header + legend
    text(10, 728, "THE FULL DAY - 37 MORE STORIES, LABELLED AS REPORTED", 1.6, INK, bold=True)
    lx = 10
    ly = 750
    legend = [("CONFIRMED", "VERIFIED"), ("CLAIM", "ONE SIDE ASSERTS"),
              ("REPORTED", "ATTRIBUTED"), ("PENDING", "OUTCOME AWAITED"),
              ("FORECAST", "EXPECTED TODAY")]
    for lab, dfn in legend:
        rect(lx, ly + 1, 8, 8, CHIP[lab])
        s = lab + " = " + dfn
        text(lx + 12, ly, s, 1.05, INK, bold=False)
        lx += 12 + twidth(s, 1.05) + 16
    rect(10, 766, 1004, 1.2, INK)

    # ---- story rows
    y0, rowh = 772, 12.9
    half = 19
    for idx, (lab, head) in enumerate(STORIES):
        col = 0 if idx < half else 1
        r = idx if col == 0 else idx - half
        x = 10 + col * 507
        y = y0 + r * rowh
        if r % 2 == 0:
            rect(x - 3, y - 1.6, 500, rowh, (240, 234, 218))
        text(x, y + 1.2, "%02d" % (idx + 2), 1.22, GRAY, bold=True)
        rect(x + 21, y + 0.6, 62, 11, CHIP[lab])
        text_c(x + 52, y + 2.6, lab, 1.0, (250, 250, 248), bold=True)
        text(x + 90, y + 1.4, head, fit_u(head, 1.4, 404), INK)


def downscale(grain=2):
    out = bytearray(FW * FH * 3)
    w3 = W * 3
    for yy in range(FH):
        r0 = (2 * yy) * w3
        r1 = r0 + w3
        orow = yy * FW * 3
        yhash = (yy * 2246822519) & 0xffffffff
        for xx in range(FW):
            i0 = r0 + 6 * xx
            i1 = r1 + 6 * xx
            o = orow + 3 * xx
            n = ((xx * 2654435761) ^ yhash) & 0xffffffff
            g = ((n >> 8) % (2 * grain + 1)) - grain
            v = (px[i0] + px[i0 + 3] + px[i1] + px[i1 + 3] + 2) // 4 + g
            out[o] = 0 if v < 0 else (255 if v > 255 else v)
            v = (px[i0 + 1] + px[i0 + 4] + px[i1 + 1] + px[i1 + 4] + 2) // 4 + g
            out[o + 1] = 0 if v < 0 else (255 if v > 255 else v)
            v = (px[i0 + 2] + px[i0 + 5] + px[i1 + 2] + px[i1 + 5] + 2) // 4 + g
            out[o + 2] = 0 if v < 0 else (255 if v > 255 else v)
    return out


def write_png(path, img):
    raw = bytearray()
    stride = FW * 3
    prev = bytes(stride)
    for yy in range(FH):
        row = bytes(img[yy * stride:(yy + 1) * stride])
        best, bestdata = 0, b"\x00" + row
        # score Sub vs Up on a sample
        sub = bytearray(stride); up = bytearray(stride)
        ss = su = 0
        for i in range(stride):
            left = row[i - 3] if i >= 3 else 0
            s = (row[i] - left) & 0xff
            u = (row[i] - prev[i]) & 0xff
            sub[i] = s; up[i] = u
            if i % 29 == 0:
                ss += s if s < 128 else 256 - s
                su += u if u < 128 else 256 - u
        if ss <= su and ss <= 1 << 30:
            best, bestdata = 1, b"\x01" + bytes(sub)
        if su < ss:
            best, bestdata = 2, b"\x02" + bytes(up)
        raw += bestdata
        prev = row
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", FW, FH, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", comp)
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    build()
    img = downscale()
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "entry.png")
    n = write_png(path, img)
    print("wrote", path, n, "bytes")


if __name__ == "__main__":
    main()
