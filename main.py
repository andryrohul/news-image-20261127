#!/usr/bin/env python3
"""THE WORLD IN ONE DAY - one image summing up Friday 27 November 2026.

Renders a 1024x1024 newspaper front page as a truecolor PNG.
Internal canvas is 2048x2048 (2x supersampling); the finished page is
box-downscaled to 1024x1024 so every edge, gradient and letterform is
anti-aliased. Pure standard library, deterministic, no network.
Writes only to $MAKEFUN_OUTPUT_DIR/entry.png.
"""

import os
import struct
import zlib

SS = 2                      # supersample factor
W, H = 1024, 1024           # final page size
CW, CH = W * SS, H * SS     # internal canvas size
img = bytearray(CW * CH * 3)

GRAIN_AMP = 10              # deterministic grain strength (file-size/texture)
GRAIN_BLOCK = 2             # grain cell size in final pixels (blocky = compressible)
GRAIN_DENSITY = 42          # % of pixels getting a +-1 dither step (fine texture)

# ---------------------------------------------------------------- colours
PAPER = (247, 242, 231)
PAPER_D = (238, 231, 214)
INK = (24, 24, 34)
GREY = (110, 106, 96)
RED = (176, 48, 38)
NAVY = (26, 44, 74)
CHIP = {
    "CONFIRMED": (38, 116, 52),
    "CLAIM": (196, 110, 0),
    "REPORTED": (40, 88, 160),
    "PENDING": (106, 50, 140),
    "FORECAST": (14, 116, 100),
}

# ---------------------------------------------------------------- canvas ops
def C(v):
    return int(round(v * SS))

def span(cy, xa, xb, col):
    if cy < 0 or cy >= CH:
        return
    if xa < 0:
        xa = 0
    if xb > CW - 1:
        xb = CW - 1
    if xb < xa:
        return
    row = bytes(col) * (xb - xa + 1)
    i = (cy * CW + xa) * 3
    img[i:i + len(row)] = row

def rect(x, y, w, h, col):
    xa, ya, xb, yb = C(x), C(y), C(x + w) - 1, C(y + h) - 1
    for cy in range(ya, yb + 1):
        span(cy, xa, xb, col)

def vgrad(x, y, w, h, c1, c2):
    xa, xb = C(x), C(x + w) - 1
    ya, yb = C(y), C(y + h) - 1
    n = max(1, yb - ya)
    for cy in range(ya, yb + 1):
        t = (cy - ya) / n
        col = (int(c1[0] + (c2[0] - c1[0]) * t),
               int(c1[1] + (c2[1] - c1[1]) * t),
               int(c1[2] + (c2[2] - c1[2]) * t))
        span(cy, xa, xb, col)

def hline(x, y, w, col, t=1):
    rect(x, y, w, t, col)

def vline(x, y, h, col, t=1):
    rect(x, y, t, h, col)

def disc(cx, cy, r, col):
    ccx, ccy, cr = C(cx), C(cy), C(r)
    for dy in range(-cr, cr + 1):
        dx = int((cr * cr - dy * dy) ** 0.5)
        span(ccy + dy, ccx - dx, ccx + dx, col)

def ellipse(cx, cy, rx, ry, col):
    ccx, ccy, crx, cry = C(cx), C(cy), C(rx), C(ry)
    if crx == 0 or cry == 0:
        return
    for dy in range(-cry, cry + 1):
        dx = int(crx * (1 - (dy / cry) ** 2) ** 0.5)
        span(ccy + dy, ccx - dx, ccx + dx, col)

def bdisc(cx, cy, r, col, a0):
    """Soft-edged disc blended over the canvas (smoke, glows)."""
    ccx, ccy, cr = C(cx), C(cy), C(r)
    for dy in range(-cr, cr + 1):
        for dx in range(-cr, cr + 1):
            d2 = dx * dx + dy * dy
            if d2 > cr * cr:
                continue
            a = a0 * (1 - (d2 ** 0.5) / cr)
            if a <= 0.01:
                continue
            x, y = ccx + dx, ccy + dy
            if 0 <= x < CW and 0 <= y < CH:
                i = (y * CW + x) * 3
                img[i] = int(img[i] * (1 - a) + col[0] * a)
                img[i + 1] = int(img[i + 1] * (1 - a) + col[1] * a)
                img[i + 2] = int(img[i + 2] * (1 - a) + col[2] * a)

def line(x0, y0, x1, y1, col, w=1):
    steps = int(max(abs(x1 - x0), abs(y1 - y0)) * SS) + 1
    r = max(0.5, w / 2)
    for i in range(steps + 1):
        t = i / steps
        disc(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, col)

def poly(pts, col):
    P = [(C(x), C(y)) for x, y in pts]
    ys = [p[1] for p in P]
    n = len(P)
    for cy in range(min(ys), max(ys) + 1):
        xs = []
        for i in range(n):
            x1, y1 = P[i]
            x2, y2 = P[(i + 1) % n]
            if (y1 <= cy < y2) or (y2 <= cy < y1):
                xs.append(int(x1 + (cy - y1) * (x2 - x1) / (y2 - y1)))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(cy, xs[i], xs[i + 1], col)

def tri(a, b, c, col):
    poly([a, b, c], col)

# ---------------------------------------------------------------- font (5x7)
_FONT = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", ".#.#.", "..#..", "..#..", "..#..", ".#.#.", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "0": (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", "#####"),
    "2": (".###.", "#...#", "....#", "..##.", ".#...", "#....", "#####"),
    "3": (".###.", "#...#", "....#", "..##.", "....#", "#...#", ".###."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    ":": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ";": (".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "%": ("#...#", "#..#.", "...#.", "..#..", ".#...", "#..#.", "#...#"),
    "+": (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    "/": ("....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."),
    "(": ("...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."),
    ")": (".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."),
    "$": (".####", "#.#.#", "#.#..", ".###.", "..#.#", "#.#.#", ".###."),
    "&": (".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"),
    "*": (".....", "#.#.#", ".###.", "#####", ".###.", "#.#.#", "....."),
    "=": (".....", ".....", "#####", ".....", "#####", ".....", "....."),
}

def tw(s, sc):
    return (len(s) * 6 - 1) * sc

def txt(x, y, sc, col, s, bold=False):
    s = s.upper()
    cx = x
    for ch in s:
        g = _FONT.get(ch, _FONT[" "])
        for r in range(7):
            row = g[r]
            for cidx in range(5):
                if row[cidx] == "#":
                    rect(cx + cidx * sc, y + r * sc, sc, sc, col)
                    if bold:
                        rect(cx + cidx * sc + sc * 0.5, y + r * sc, sc, sc, col)
        cx += 6 * sc
    return cx

def txtc(cx, y, sc, col, s, bold=False):
    return txt(cx - tw(s, sc) / 2, y, sc, col, s, bold)

# ---------------------------------------------------------------- helpers
def chip(x, y, label):
    w = len(label) * 6 + 8
    rect(x, y - 1, w, 9, CHIP[label])
    txt(x + 4, y, 1, (255, 255, 255), label, bold=True)
    return w

def figure(cx, by, col, h=9):
    """Tiny person: head + body, standing on baseline by."""
    disc(cx, by - h + 1.6, 1.6, col)
    rect(cx - 1.1, by - h + 3.4, 2.2, h - 3.4, col)

def wheat(x, by, col, h=16):
    line(x, by, x, by - h, col, 1)
    for i in range(4):
        yy = by - h + 2 + i * 3
        ellipse(x - 2, yy, 1.6, 2.6, col)
        ellipse(x + 2, yy, 1.6, 2.6, col)
    ellipse(x, by - h, 1.6, 2.8, col)

# ---------------------------------------------------------------- hero scene
def hero_scene(x, y, w, h):
    sky_h = h * 0.58
    vgrad(x, y, w, sky_h, (38, 62, 110), (232, 138, 58))
    vgrad(x, y + sky_h, w, h - sky_h, (64, 108, 156), (24, 46, 82))
    # sun low on the right with halo
    bdisc(x + w * 0.80, y + sky_h - 16, 46, (255, 176, 84), 0.55)
    disc(x + w * 0.80, y + sky_h - 16, 21, (255, 196, 96))
    disc(x + w * 0.80, y + sky_h - 16, 15, (255, 216, 130))
    # headlands both sides at the horizon
    poly([(x, y + sky_h - 14), (x + 62, y + sky_h - 30), (x + 118, y + sky_h - 6),
          (x + 128, y + sky_h + 4), (x, y + sky_h + 4)], (44, 52, 66))
    poly([(x + w, y + sky_h - 10), (x + w - 54, y + sky_h - 26),
          (x + w - 104, y + sky_h - 4), (x + w - 110, y + sky_h + 4),
          (x + w, y + sky_h + 4)], (44, 52, 66))
    # distant second vessel on the horizon (right)
    dvx, dvy = x + w * 0.90, y + sky_h - 2
    rect(dvx, dvy - 9, 30, 5, (52, 60, 76))
    rect(dvx + 6, dvy - 13, 12, 4, (52, 60, 76))
    rect(dvx + 20, dvy - 12, 3, 3, (52, 60, 76))
    # jet silhouette top-left with contrails
    jx, jy = x + 118, y + 34
    poly([(jx, jy), (jx + 34, jy + 5), (jx + 52, jy + 13), (jx + 34, jy + 13),
          (jx + 22, jy + 20), (jx + 26, jy + 12), (jx + 8, jy + 11),
          (jx - 6, jy + 16), (jx + 2, jy + 7)], (22, 24, 34))
    for i in range(16):
        a = 0.30 * (1 - i / 16)
        bdisc(jx - 8 - i * 6, jy + 15 + i * 0.8, 3.2, (240, 244, 250), a)
        bdisc(jx - 8 - i * 6, jy + 20 + i * 0.8, 2.6, (240, 244, 250), a * 0.8)
    # gulls
    for gx, gy in [(x + 300, y + 40), (x + 336, y + 30), (x + 420, y + 52)]:
        line(gx, gy, gx + 5, gy - 3, (30, 34, 44), 1)
        line(gx + 5, gy - 3, gx + 10, gy, (30, 34, 44), 1)
    # main ship
    sx, sy = x + 66, y + sky_h + 26          # hull top-left area
    hull_y = sy + 30
    poly([(sx, hull_y), (sx + 400, hull_y), (sx + 384, hull_y + 22),
          (sx + 20, hull_y + 22)], (26, 32, 48))
    rect(sx + 4, hull_y + 18, 392, 4, (168, 44, 34))
    rect(sx, hull_y - 3, 400, 3, (16, 20, 30))
    cont_cols = [(192, 57, 43), (41, 128, 185), (39, 174, 96),
                 (243, 156, 18), (142, 68, 173), (230, 126, 34)]
    for i in range(9):                        # container stacks
        cx0 = sx + 14 + i * 27
        hh = 2 + (i * 7) % 3
        for j in range(hh):
            cc = cont_cols[(i + j) % len(cont_cols)]
            rect(cx0, hull_y - 12 - j * 11, 24, 10, cc)
            rect(cx0, hull_y - 12 - j * 11, 24, 3,
                 (min(255, cc[0] + 46), min(255, cc[1] + 46), min(255, cc[2] + 46)))
    # bridge tower (right) with lit windows
    bx = sx + 330
    rect(bx, hull_y - 46, 40, 46, (226, 228, 232))
    rect(bx, hull_y - 46, 40, 6, (188, 192, 198))
    for r in range(3):
        for cidx in range(4):
            rect(bx + 5 + cidx * 9, hull_y - 36 + r * 11, 5, 6, (250, 214, 120))
    rect(bx + 44, hull_y - 38, 10, 38, (60, 64, 74))       # funnel
    rect(bx + 44, hull_y - 38, 10, 5, (168, 44, 34))
    # graduated smoke from the funnel
    for i in range(15):
        bdisc(bx + 52 + i * 7, hull_y - 44 - i * 5.2, 6 + i * 2.1,
              (96, 96, 108), 0.34 * (1 - i / 17))
    for i in range(9):
        bdisc(bx + 52 + i * 6, hull_y - 44 - i * 5.0, 4 + i * 1.5,
              (52, 52, 62), 0.4 * (1 - i / 11))
    # stern fire (left end) with glow
    bdisc(sx + 6, hull_y + 8, 26, (255, 138, 30), 0.5)
    disc(sx + 6, hull_y + 8, 9, (244, 110, 18))
    disc(sx + 6, hull_y + 8, 5, (255, 196, 60))
    for i in range(8):                        # dark plume from stern
        bdisc(sx + 2 - i * 4, hull_y - 2 - i * 6, 5 + i * 1.8,
              (46, 44, 50), 0.42 * (1 - i / 10))
    # water reflections: sun shimmer + ship shadow streaks
    for i in range(46):
        v = (i * 2654435761) % 997
        rx = x + 20 + (v % 540)
        ry = y + sky_h + 8 + (v % 88)
        ln = 5 + (v % 12)
        colr = (120, 158, 196) if rx < x + w * 0.68 else (238, 168, 96)
        rect(rx, ry, ln, 1.4, colr)
    rect(sx + 16, hull_y + 26, 360, 3, (18, 34, 58))
    # caption band
    rect(x, y + h - 24, w, 24, (18, 22, 34))
    txtc(x + w / 2, y + h - 15, 1, (244, 240, 228),
         "A SECOND SHIP THAT TRIED TO RUN THE BLOCKADE LIES DISABLED - CREW SAFE",
         bold=True)

# ---------------------------------------------------------------- tile scenes
def tile_frame(x, y, w, sh):
    rect(x, y, w, sh, (30, 34, 46))

def t_grain(x, y, w, sh):
    vgrad(x, y, w, sh * 0.62, (126, 178, 224), (196, 226, 244))
    vgrad(x, y + sh * 0.62, w, sh * 0.38, (58, 104, 156), (34, 66, 108))
    rect(x + 52, y + sh * 0.62 - 8, 66, 6, (30, 36, 50))          # hull
    rect(x + 58, y + sh * 0.62 - 15, 40, 7, (196, 120, 40))       # containers
    rect(x + 100, y + sh * 0.62 - 12, 14, 4, (150, 60, 40))
    vline(x + 22, y + 10, sh * 0.62 - 12, (70, 60, 44), 2)       # crane post
    line(x + 22, y + 10, x + 52, y + 14, (70, 60, 44), 2)        # crane jib
    line(x + 48, y + 13, x + 48, y + 26, (70, 60, 44), 1)        # cable
    rect(x + 45, y + 26, 6, 4, (120, 84, 40))                    # hook load
    for i, sx0 in enumerate([10, 20, 30]):                       # wheat sacks
        ellipse(x + sx0, y + sh - 6, 6, 4, (206, 172, 96))
    wheat(x + w - 16, y + sh - 3, (232, 196, 92), 20)
    wheat(x + w - 24, y + sh - 3, (222, 182, 80), 15)

def t_storm(x, y, w, sh):
    vgrad(x, y, w, sh, (52, 58, 78), (96, 102, 122))
    ellipse(x + 34, y + 14, 26, 10, (70, 76, 94))                # clouds
    ellipse(x + 62, y + 11, 22, 9, (62, 68, 86))
    ellipse(x + 96, y + 15, 26, 10, (70, 76, 94))
    rect(x + 16, y + sh - 24, 30, 18, (24, 26, 36))              # house
    tri((x + 13, y + sh - 24), (x + 49, y + sh - 24), (x + 31, y + sh - 36),
        (16, 18, 26))
    rect(x + 26, y + sh - 16, 6, 6, (250, 214, 120))             # lit window
    rect(x + 36, y + sh - 14, 5, 8, (10, 12, 18))                # dark window
    line(x + 118, y + sh - 4, x + 112, y + sh - 30, (40, 48, 40), 2)  # tree trunk
    disc(x + 104, y + sh - 36, 11, (44, 66, 44))                 # bent foliage
    disc(x + 94, y + sh - 32, 8, (50, 74, 48))
    poly([(x + 76, y + 12), (x + 68, y + 30), (x + 74, y + 30),
          (x + 66, y + 46), (x + 80, y + 26), (x + 74, y + 26)],
         (250, 214, 60))                                         # lightning
    for i in range(16):                                          # rain
        rx = x + 6 + (i * 37) % (w - 12)
        ry = y + 8 + (i * 23) % (sh - 26)
        line(rx, ry, rx - 3, ry + 7, (170, 196, 226), 1)

def t_balloon(x, y, w, sh):
    vgrad(x, y, w, sh, (110, 168, 224), (206, 232, 246))
    ellipse(x + 26, y + 12, 14, 5, (244, 248, 252))              # clouds
    ellipse(x + 128, y + 9, 16, 5, (244, 248, 252))
    for bx in [4, 22, 108, 128, 142]:                            # skyline
        bh = 12 + (bx * 7) % 14
        rect(x + bx, y + sh - bh, 15, bh, (88, 104, 128))
    ellipse(x + w / 2, y + 24, 21, 17, (206, 52, 44))            # balloon
    ellipse(x + w / 2, y + 24, 9, 17, (240, 240, 236))
    ellipse(x + w / 2, y + 24, 21, 6, (178, 40, 36))
    rect(x + w / 2 - 5, y + 44, 10, 6, (120, 84, 44))            # basket
    line(x + w / 2 - 14, y + 38, x + w / 2 - 4, y + 44, (60, 50, 40), 1)
    line(x + w / 2 + 14, y + 38, x + w / 2 + 4, y + 44, (60, 50, 40), 1)
    line(x + w / 2 - 4, y + 50, x + 30, y + sh - 2, (90, 80, 60), 1)   # tethers
    line(x + w / 2 + 4, y + 50, x + w - 30, y + sh - 2, (90, 80, 60), 1)

def t_ebola(x, y, w, sh):
    vgrad(x, y, w, sh * 0.7, (238, 206, 150), (246, 226, 178))
    rect(x, y + sh * 0.7, w, sh * 0.3, (186, 152, 96))           # ground
    disc(x + w - 22, y + 12, 8, (250, 200, 90))                  # sun
    tri((x + 18, y + 30), (x + 62, y + 30), (x + 40, y + 12), (240, 238, 230))
    rect(x + 24, y + 30, 32, 18, (240, 238, 230))                # clinic tent
    rect(x + 36, y + 34, 8, 14, (120, 110, 96))
    rect(x + 52, y + 16, 4, 12, (206, 48, 40))                   # cross
    rect(x + 49, y + 19, 10, 4, (206, 48, 40))
    tri((x + 96, y + 38), (x + 128, y + 38), (x + 112, y + 24), (226, 220, 204))
    rect(x + 101, y + 38, 22, 11, (226, 220, 204))               # small tent
    figure(x + 76, y + sh - 6, (52, 54, 66), 13)
    figure(x + 86, y + sh - 6, (240, 238, 230), 13)

def t_ballot(x, y, w, sh):
    vgrad(x, y, w, sh, (214, 208, 196), (188, 180, 168))
    vline(x + 18, y + 8, sh - 16, (90, 80, 70), 2)               # flag pole
    rect(x + 20, y + 8, 26, 6, (206, 48, 40))                    # Spain flag
    rect(x + 20, y + 14, 26, 6, (250, 196, 40))
    rect(x + 20, y + 20, 26, 6, (206, 48, 40))
    rect(x + 62, y + 16, 34, 34, (240, 238, 232))                # booth
    for i in range(4):
        vline(x + 66 + i * 8, y + 18, 30, (170, 60, 50), 1)     # curtain stripes
    rect(x + 62, y + 16, 34, 4, (90, 80, 70))
    rect(x + 112, y + 40, 30, 12, (70, 90, 140))                 # ballot box
    rect(x + 118, y + 38, 18, 3, (240, 240, 240))                # paper in slot
    figure(x + 122, y + sh - 4, (52, 54, 66), 12)
    figure(x + 134, y + sh - 4, (120, 60, 50), 12)
    figure(x + 146, y + sh - 4, (52, 54, 66), 12)

def t_stocks(x, y, w, sh):
    rect(x, y, w, sh, (16, 24, 34))
    for i in range(1, 5):
        hline(x + 6, y + i * sh / 5, w - 12, (40, 54, 70), 1)
    for i in range(1, 6):
        vline(x + i * w / 6, y + 4, sh - 8, (34, 46, 60), 1)
    pts = [(x + 10, y + sh - 14), (x + 34, y + sh - 24), (x + 58, y + sh - 20),
           (x + 82, y + sh - 36), (x + 106, y + sh - 32), (x + 132, y + sh - 50)]
    for i in range(len(pts) - 1):
        line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], (52, 220, 120), 2)
    for i, (cx0, cy0) in enumerate([(24, sh - 30), (58, sh - 26), (92, sh - 40),
                                    (122, sh - 44)]):
        up = i % 3 != 2
        cc = (52, 200, 110) if up else (226, 84, 70)
        rect(x + cx0, y + cy0, 7, 13, cc)
        vline(x + cx0 + 3, y + cy0 - 4, 21, cc, 1)
    txt(x + w - 52, y + 6, 1, (52, 220, 120), "+3.74%", bold=True)

def t_sat(x, y, w, sh):
    vgrad(x, y, w, sh, (8, 12, 34), (20, 34, 66))
    for i in range(22):                                          # stars
        sx0 = x + 4 + (i * 61) % (w - 8)
        sy0 = y + 3 + (i * 29) % (sh - 30)
        rect(sx0, sy0, 1.6, 1.6, (230, 236, 250))
    disc(x + w / 2, y + sh + 42, 74, (52, 110, 190))             # earth curve
    disc(x + w / 2, y + sh + 42, 74, (52, 110, 190))
    ellipse(x + w / 2 - 24, y + sh - 12, 18, 7, (74, 160, 100))
    ellipse(x + w / 2 + 26, y + sh - 6, 14, 6, (74, 160, 100))
    for cx0, cy0, rr in [(w / 2, 30, 52), (w / 2, 30, 34)]:      # orbit arcs
        for a in range(-160, -19, 6):
            import math
            px0 = x + cx0 + rr * math.cos(a * 3.14159 / 180)
            py0 = y + cy0 + rr * 0.42 * math.sin(a * 3.14159 / 180)
            rect(px0, py0, 1.6, 1.6, (140, 170, 220))
    for sx0, sy0 in [(30, 16), (76, 8), (118, 20)]:              # satellites
        rect(x + sx0, y + sy0, 10, 6, (210, 214, 220))
        rect(x + sx0 - 9, y + sy0 + 1, 8, 4, (70, 110, 190))
        rect(x + sx0 + 11, y + sy0 + 1, 8, 4, (70, 110, 190))

def t_eu(x, y, w, sh):
    vgrad(x, y, w, sh, (36, 62, 140), (54, 88, 168))
    cx0, cy0 = x + w / 2, y + 24
    import math
    for i in range(12):                                          # star circle
        a = i * 30 * 3.14159 / 180
        sx0 = cx0 + 17 * math.cos(a)
        sy0 = cy0 + 17 * math.sin(a)
        poly([(sx0, sy0 - 3), (sx0 + 1.2, sy0 - 1), (sx0 + 3, sy0 - 1),
              (sx0 + 1.6, sy0 + 0.6), (sx0 + 2.2, sy0 + 3), (sx0, sy0 + 1.6),
              (sx0 - 2.2, sy0 + 3), (sx0 - 1.6, sy0 + 0.6), (sx0 - 3, sy0 - 1),
              (sx0 - 1.2, sy0 - 1)], (250, 205, 60))
    tri((x + 30, y + sh - 20), (x + w - 30, y + sh - 20),
        (x + w / 2, y + sh - 30), (226, 224, 216))               # pediment
    for i in range(5):                                           # columns
        rect(x + 38 + i * 17, y + sh - 20, 6, 12, (236, 234, 226))
    rect(x + 30, y + sh - 8, w - 60, 3, (226, 224, 216))         # base

def t_shield(x, y, w, sh):
    vgrad(x, y, w, sh * 0.72, (120, 168, 220), (190, 220, 242))
    for bx in [2, 118, 136]:                                     # skyline
        bh = 10 + (bx * 5) % 12
        rect(x + bx, y + sh * 0.72 - bh, 16, bh, (96, 112, 136))
    rect(x, y + sh * 0.72, w, sh * 0.28, (108, 128, 104))
    cx0 = x + w / 2
    poly([(cx0 - 20, y + 8), (cx0 + 20, y + 8), (cx0 + 20, y + 30),
          (cx0 + 12, y + 44), (cx0, y + 52), (cx0 - 12, y + 44),
          (cx0 - 20, y + 30)], (36, 40, 52))                     # shield
    poly([(cx0 - 16, y + 12), (cx0 + 16, y + 12), (cx0 + 16, y + 29),
          (cx0 + 10, y + 40), (cx0, y + 47), (cx0 - 10, y + 40),
          (cx0 - 16, y + 29)], (226, 224, 216))
    rect(cx0 - 16, y + 21, 32, 5, (206, 48, 40))
    rect(cx0 - 16, y + 26, 32, 4, (250, 196, 40))
    poly([(cx0 - 24, y + 52), (cx0 + 24, y + 52), (cx0 + 18, y + 60),
          (cx0 - 18, y + 60)], (168, 44, 34))                   # banner

def t_globe(x, y, w, sh):
    vgrad(x, y, w, sh, (250, 226, 170), (252, 240, 205))
    disc(x + 26, y + 16, 10, (250, 176, 60))                     # sun
    for a in range(0, 360, 45):
        import math
        x1 = x + 26 + 13 * math.cos(a * 3.14159 / 180)
        y1 = y + 16 + 13 * math.sin(a * 3.14159 / 180)
        x2 = x + 26 + 17 * math.cos(a * 3.14159 / 180)
        y2 = y + 16 + 17 * math.sin(a * 3.14159 / 180)
        line(x1, y1, x2, y2, (240, 150, 40), 1)
    disc(x + 62, y + 38, 24, (64, 120, 196))                     # globe
    ellipse(x + 52, y + 30, 9, 6, (84, 164, 96))
    ellipse(x + 70, y + 44, 10, 7, (84, 164, 96))
    ellipse(x + 58, y + 52, 6, 4, (84, 164, 96))
    rect(x + 118, y + 12, 7, 34, (236, 234, 228))                # thermometer
    disc(x + 121.5, y + 50, 8, (236, 234, 228))
    rect(x + 120.5, y + 22, 3, 24, (216, 52, 44))
    disc(x + 121.5, y + 50, 5, (216, 52, 44))
    txt(x + 104, y + 58, 1, (200, 44, 34), "+2C", bold=True)

def t_hunger(x, y, w, sh):
    vgrad(x, y, w, sh * 0.66, (246, 214, 140), (250, 230, 175))
    rect(x, y + sh * 0.66, w, sh * 0.34, (206, 176, 110))        # field
    disc(x + w - 24, y + 13, 9, (250, 190, 80))                  # sun
    poly([(x + 8, y + sh * 0.66 - 12), (x + 30, y + sh * 0.66 - 12),
          (x + 19, y + sh * 0.66 - 22)], (150, 110, 70))         # hut
    rect(x + 13, y + sh * 0.66 - 12, 12, 10, (170, 134, 84))
    for i, wx in enumerate([52, 66, 96, 110, 124]):
        wheat(x + wx, y + sh - 4, (196, 150, 52), 22 - (i % 2) * 5)
    ellipse(x + 79, y + sh - 12, 15, 6, (120, 84, 44))           # bowl
    rect(x + 64, y + sh - 14, 30, 3, (146, 104, 58))
    ellipse(x + 79, y + sh - 15, 12, 3, (240, 226, 180))         # grain in bowl

def t_boat(x, y, w, sh):
    vgrad(x, y, w, sh * 0.4, (240, 190, 120), (246, 214, 160))
    vgrad(x, y + sh * 0.4, w, sh * 0.6, (52, 96, 150), (30, 62, 108))
    poly([(x + w - 34, y + sh * 0.4), (x + w, y + sh * 0.4 - 16),
          (x + w, y + sh * 0.4)], (70, 84, 70))                  # coast
    rect(x + w - 12, y + sh * 0.4 - 24, 4, 9, (240, 238, 230))   # lighthouse
    rect(x + w - 13, y + sh * 0.4 - 26, 6, 3, (206, 48, 40))
    poly([(x + 26, y + sh * 0.52), (x + 96, y + sh * 0.52),
          (x + 86, y + sh * 0.52 + 10), (x + 36, y + sh * 0.52 + 10)],
         (96, 62, 40))                                           # hull
    for i in range(5):
        figure(x + 40 + i * 11, y + sh * 0.52 + 1, (30, 32, 42), 11)
    for i in range(6):                                           # wave arcs
        ellipse(x + 14 + i * 24, y + sh - 8, 9, 3, (96, 148, 200))

TILES = [
    (t_grain, "BLACK SEA GRAIN DEAL"),
    (t_storm, "US STORM OUTAGES"),
    (t_balloon, "MACY PARADE MOVED"),
    (t_ebola, "CONGO EBOLA 12,000"),
    (t_ballot, "SPAIN VOTES SUNDAY"),
    (t_stocks, "CHINA STOCKS SOAR"),
    (t_sat, "1M SATELLITES CLEARED"),
    (t_eu, "EU SUMMIT: NO DEAL"),
    (t_shield, "GERMAN DEFENCE RECORD"),
    (t_globe, "EARTH PAST 2C WEEK"),
    (t_hunger, "HUNGER: 16 HOTSPOTS"),
    (t_boat, "CANARY BOAT DEATHS"),
]

# ---------------------------------------------------------------- map
def project(lon, lat):
    mx = 14 + (lon + 168) / 360 * 996
    my = 678 + (78 - lat) / 136 * 84
    return mx, my

def land_poly(lonlat, col):
    poly([project(lon, lat) for lon, lat in lonlat], col)

LAND = (198, 178, 128)
LAND_D = (172, 152, 104)

NA = [(-168, 66), (-140, 70), (-125, 72), (-110, 68), (-95, 69), (-85, 66),
      (-80, 62), (-76, 58), (-70, 45), (-75, 38), (-80, 32), (-81, 26),
      (-84, 30), (-90, 21), (-97, 16), (-105, 20), (-114, 29), (-122, 37),
      (-124, 46), (-132, 56), (-152, 60), (-165, 60)]
SA = [(-80, 9), (-72, 12), (-62, 10), (-52, 5), (-44, -3), (-35, -8),
      (-39, -13), (-41, -23), (-48, -27), (-52, -33), (-58, -39), (-62, -41),
      (-65, -45), (-67, -50), (-69, -54), (-71, -54), (-73, -46), (-73, -37),
      (-71, -30), (-70, -20), (-75, -15), (-79, -8), (-81, -4), (-80, 1),
      (-77, 4)]
AF = [(-6, 35), (0, 36), (10, 37), (11, 34), (20, 32), (30, 31), (35, 28),
      (38, 22), (40, 15), (43, 12), (48, 11), (51, 10), (44, 0), (40, -8),
      (40, -16), (36, -22), (33, -27), (28, -33), (20, -35), (17, -32),
      (15, -27), (13, -18), (12, -10), (13, -2), (9, 4), (-8, 5), (-13, 8),
      (-17, 15), (-17, 21), (-16, 27), (-10, 31)]
EA = [(-10, 36), (-9, 44), (-4, 48), (0, 51), (6, 54), (8, 57), (6, 59),
      (12, 56), (18, 56), (21, 60), (24, 64), (30, 70), (45, 69), (65, 68),
      (85, 66), (105, 66), (125, 64), (145, 62), (165, 61), (178, 63),
      (175, 68), (155, 71), (135, 72), (115, 73), (95, 72), (75, 71),
      (58, 69), (44, 67), (36, 60), (31, 51), (34, 46), (30, 46), (27, 42),
      (30, 40), (27, 37), (23, 36), (19, 40), (16, 38), (12, 42), (8, 44),
      (3, 43), (0, 38), (-2, 37), (-6, 36)]
ARAB = [(36, 36), (42, 38), (48, 38), (55, 35), (59, 30), (58, 24),
        (55, 20), (52, 17), (45, 12), (43, 12), (40, 15), (38, 22),
        (35, 28), (34, 31)]
IND = [(68, 35), (72, 32), (76, 30), (80, 28), (85, 25), (88, 22),
       (91, 22), (89, 18), (86, 15), (82, 10), (78, 8), (75, 12),
       (72, 18), (70, 24), (68, 30)]
SEA = [(92, 22), (95, 18), (97, 12), (99, 8), (100, 5), (103, 8),
       (105, 12), (107, 15), (109, 18), (106, 20), (103, 22), (100, 24),
       (96, 24)]
JPN = [(130, 31), (133, 34), (137, 35), (140, 37), (141, 40), (142, 44),
       (140, 45), (138, 39), (135, 35), (131, 33)]
UK = [(-5, 50), (-3, 53), (-5, 56), (-3, 58), (-1, 57), (0, 53), (1, 51)]
AUS = [(113, -22), (114, -28), (115, -34), (118, -35), (124, -33),
       (129, -32), (132, -32), (135, -35), (138, -36), (140, -38),
       (145, -38), (150, -37), (153, -31), (153, -27), (151, -24),
       (146, -19), (142, -15), (142, -11), (140, -13), (136, -15),
       (135, -12), (132, -11), (130, -13), (126, -14), (122, -17),
       (118, -20)]

PINS = [
    (-74, 41, "NEW YORK", -34, -3),
    (-16, 28, "CANARY IS", -16, 9),
    (-4, 40, "MADRID", -13, -11),
    (30, 50, "KYIV", -8, -11),
    (34, 31, "GAZA", -26, 3),
    (44, 33, "BAGHDAD", -14, -11),
    (58, 25, "GULF OF OMAN", -6, 9),
    (23, -1, "CONGO", -12, 9),
    (90, 24, "DHAKA", 5, -3),
    (107, -7, "BOGOR", 5, 2),
    (121, 24, "TAIWAN", 5, 8),
    (127, 37, "SEOUL", 3, -11),
    (140, 36, "TOKYO", 5, -3),
    (172, -41, "NZ", -14, -3),
]

def draw_map():
    rect(14, 678, 996, 84, (178, 205, 226))
    vgrad(14, 678, 996, 84, (186, 212, 232), (168, 196, 220))
    for pts in (NA, SA, AF, EA, ARAB, IND, SEA, JPN, UK, AUS):
        land_poly(pts, LAND)
    ellipse(*project(100, 0), 16, 4, LAND)       # Indonesia islands
    ellipse(*project(113, -2), 12, 4, LAND)
    ellipse(*project(125, -2), 10, 4, LAND)
    ellipse(*project(140, -4), 13, 5, LAND)
    ellipse(*project(47, -19), 5, 9, LAND)       # Madagascar
    ellipse(*project(172, -41), 4, 7, LAND)      # New Zealand
    ellipse(*project(168, -46), 3, 5, LAND)
    for lon, lat, label, dx, dy in PINS:
        px0, py0 = project(lon, lat)
        disc(px0, py0, 2.6, RED)
        disc(px0, py0, 1.2, (255, 240, 230))
        txt(px0 + dx, py0 + dy, 1, (120, 30, 22), label, bold=True)

# ---------------------------------------------------------------- stories
STORIES = [
    ("PENDING", "KYIV OFFERS BLACK SEA CEASEFIRE FOR GRAIN; MOSCOW SILENT"),
    ("CONFIRMED", "EU SUMMIT ENDS WITH NO DEAL ON $1.7T BUDGET; LOAN HELD"),
    ("CLAIM", "RUSSIA HITS UKRAINE ENERGY; KYIV CLAIMS LASER DRONE KILL"),
    ("CONFIRMED", "SPAIN VOTES SUNDAY: CONSERVATIVES LEAD SNAP ELECTION"),
    ("CONFIRMED", "SPAIN'S HERNANDEZ DE COS PICKED AS NEXT ECB PRESIDENT"),
    ("CONFIRMED", "CONGO EBOLA PASSES 12,000 CASES AND 5,900 DEATHS"),
    ("CONFIRMED", "US STORMS CUT POWER TO 100,000S; 400 FLIGHTS AXED"),
    ("CONFIRMED", "KENYA CONVICTS CULT LEADER MACKENZIE OF MANSLAUGHTER"),
    ("REPORTED", "ISRAELI STRIKES KILL 4 IN GAZA; MSF SAYS 2 STAFF DIED"),
    ("CONFIRMED", "MECCA PACT STATES MEET IN ISLAMABAD, CONDEMN HOUTHIS"),
    ("CLAIM", "ITALY, KUWAIT BLAME IRAN FOR DEADLY DRONE HIT; IRAN DENIES"),
    ("CONFIRMED", "BAGHDAD ORDERS FEDERAL TAKEOVER OF KURDISH OIL EXPORTS"),
    ("CONFIRMED", "US PROPOSES NEW TARIFFS; JAPAN PUSHES BACK ON 15% RATE"),
    ("CONFIRMED", "SHANGHAI +3.74%, HANG SENG +3.32%: CHINA STOCKS SOAR"),
    ("CONFIRMED", "NORSE ATLANTIC BANKRUPT, ALL FLIGHTS OFF; UK BILLS +26%"),
    ("CONFIRMED", "AI SHARES REBOUND: SANDISK +16%; POLAND-PALANTIR AI DEAL"),
    ("CONFIRMED", "FCC CLEARS SPACEX PLAN FOR UP TO 1 MILLION SATELLITES"),
    ("CONFIRMED", "GERMANY APPROVES RECORD DEFENCE SPENDING SINCE COLD WAR"),
    ("CONFIRMED", "ESTONIA TO SHUT 5 RUSSIA ROAD CROSSINGS ON 1 DEC"),
    ("CONFIRMED", "TAIWAN VOTES SATURDAY IN TEST FOR PRESIDENT LAI"),
    ("CONFIRMED", "CANADA TOP COURT MOSTLY UPHOLDS QUEBEC SYMBOLS BAN"),
    ("CONFIRMED", "NZ FINAL COUNT: LUXON COALITION 65 SEATS, ONE SHORT"),
    ("REPORTED", "EARTH ABOVE 2C WARMING FOR 7 STRAIGHT DAYS, A FIRST"),
    ("CONFIRMED", "UN WARNS HUNGER TO DEEPEN IN 16 HOTSPOTS; SUDAN TOP"),
    ("CONFIRMED", "8 MIGRANTS FOUND DEAD ON BOAT NEAR CANARY ISLANDS"),
    ("CONFIRMED", "CAIRO TANKER FIRE: DRIVER HELD; 31 KILLED, 21 HURT"),
    ("CONFIRMED", "BANGLADESH: 400 GARMENT FACTORIES SHUT IN WAGE CLASH"),
    ("CONFIRMED", "BRAZIL: LULA NAMES TRABUCO CAPPI AS FINANCE MINISTER"),
    ("CONFIRMED", "VENEZUELA TO REPEAL BAN ON OPPOSITION FIGURES IN OFFICE"),
    ("CONFIRMED", "AUSTRALIA PASSES 20% DOMESTIC GAS RESERVATION LAW"),
    ("CONFIRMED", "TOKYO CORE INFLATION 2.9%, HIGHEST SINCE JULY 2025"),
    ("CONFIRMED", "UK NET MIGRATION FALLS TO 77,000, LOWEST SINCE 1997"),
    ("CLAIM", "KIM URGES BIGGER NUCLEAR ARSENAL; RUSSIA DENIES SAT CLAIM"),
    ("CONFIRMED", "BOGOR: SEARCH ENDS FOR 14 MISSING MINERS; 13 DEAD IN FLOOD"),
    ("CONFIRMED", "BANGKOK OIL FACILITY BLAST INJURES 9, THREE CRITICALLY"),
    ("CONFIRMED", "SOUTH KOREA RAISES KEY INTEREST RATE TO 3.25%"),
    ("CONFIRMED", "DIESEL TANKER CAPSIZES OFF IBIZA: 1 DEAD, 16 RESCUED"),
    ("FORECAST", "BLACK FRIDAY: ADOBE SEES $13BN ONLINE SALES; BRENT NEAR $97"),
]

ZONES = [("TOKYO", "UTC+9"), ("SHANGHAI", "UTC+8"), ("BOGOR", "UTC+7"),
         ("HORMUZ", "UTC+4:30"), ("KYIV", "UTC+2"), ("MADRID", "UTC+1"),
         ("LONDON", "UTC+0"), ("NEW YORK", "UTC-5")]

# ---------------------------------------------------------------- page
def build():
    vgrad(0, 0, W, H, PAPER, PAPER_D)
    # ---- masthead
    txtc(512, 10, 6, INK, "THE WORLD IN ONE DAY", bold=True)
    hline(14, 57, 996, INK, 2.4)
    hline(14, 61.5, 996, INK, 1)
    txt(14, 65, 1, INK, "FRIDAY 27 NOVEMBER 2026", bold=True)
    txtc(512, 65, 1, RED, "39 STORIES - 11 REGIONS - ONE IMAGE", bold=True)
    txt(1010 - tw("ALL STORIES DATED 27 NOV", 1), 65, 1, INK,
        "ALL STORIES DATED 27 NOV", bold=True)
    # ---- day-sweep strip
    rect(14, 78, 996, 34, NAVY)
    txt(22, 86, 1, (250, 214, 120), "THE DAY", bold=True)
    txt(22, 97, 1, (250, 214, 120), "SWEEPS WEST", bold=True)
    zx = 118
    zw = (1010 - zx) / 8
    for i, (city, off) in enumerate(ZONES):
        cx0 = zx + i * zw + zw / 2
        if i:
            vline(zx + i * zw, 83, 24, (70, 92, 128), 1)
        txtc(cx0, 84, 1, (240, 244, 250), city, bold=True)
        txtc(cx0, 96, 1, (250, 196, 92), off)
        disc(cx0, 107.5, 1.6, (250, 196, 92))
    # ---- hero
    hero_scene(14, 118, 582, 320)
    rect(14, 118, 582, 320, INK) if False else None
    lx = 608
    txt(lx, 118, 1, RED, "LEAD STORY - GULF OF OMAN", bold=True)
    for i, ln in enumerate(["US DISABLES A", "SECOND SHIP", "BREACHING THE",
                            "IRAN BLOCKADE"]):
        txt(lx, 132 + i * 34, 4, INK, ln, bold=True)
    body = [
        "US AIRCRAFT FIRED PRECISION MUNITIONS AT THE STERN OF A",
        "PALAU-FLAGGED MERCHANT SHIP AFTER REPEATED WARNINGS.",
        "ITS PROPULSION WAS KNOCKED OUT; THE CREW IS UNHARMED.",
        "IT IS THE SECOND BLOCKADE RUNNER STOPPED.",
        "",
        "TEHRAN ADVISER MOKHBER:",
        "'THE STRAIT OF HORMUZ WILL NOT REOPEN.'",
        "",
        "SOURCE: US CENTRAL COMMAND VIA CBS / AL JAZEERA / PBS",
    ]
    for i, ln in enumerate(body):
        if ln:
            txt(lx, 276 + i * 10, 1, INK, ln)
    # date check box
    rect(lx, 376, 402, 62, (252, 249, 240))
    vline(lx, 376, 62, RED, 2)
    vline(lx + 400, 376, 62, RED, 2)
    hline(lx, 376, 402, RED, 2)
    hline(lx, 436, 402, RED, 2)
    txt(lx + 8, 381, 1, RED, "DATE CHECK - LEFT OUT, AND WHY", bold=True)
    dc = [
        "SAUDI JAZAN ATTACK: THURSDAY 26 NOV - EXCLUDED.",
        "ACEH + SUMATRA FLOOD FIGURES: DATA AS OF 25 NOV.",
        "OLESHKY CEASEFIRE: TIMING UNVERIFIED - EXCLUDED.",
        "OIL SPLIT $91 VS $97: WE PRINT NEAR $97.",
    ]
    for i, ln in enumerate(dc):
        txt(lx + 8, 393 + i * 10, 1, INK, ln)
    # ---- tiles
    txt(14, 446, 1, INK, "THE DAY IN PICTURES - TWELVE MORE SCENES FROM FRIDAY",
        bold=True)
    hline(14, 457, 996, INK, 1)
    twd, tht, tsh = 158, 94, 68
    for idx, (fn, cap) in enumerate(TILES):
        r, cidx = divmod(idx, 6)
        x = 14 + cidx * (twd + 9.6)
        y = 462 + r * (tht + 6)
        tile_frame(x, y, twd, tsh)
        fn(x + 2, y + 2, twd - 4, tsh - 4)
        rect(x, y + tsh, twd, tht - tsh, (24, 28, 40))
        txtc(x + twd / 2, y + tsh + 9, 1, (244, 240, 228), cap, bold=True)
    # ---- map
    txt(14, 664, 1, INK, "WHERE IT HAPPENED - FRIDAY'S HOTSPOTS", bold=True)
    draw_map()
    # ---- legend
    ly = 770
    items = [("CONFIRMED", "VERIFIED"), ("CLAIM", "ONE SIDE ASSERTS"),
             ("REPORTED", "ATTRIBUTED"), ("PENDING", "AWAITED"),
             ("FORECAST", "EXPECTED TODAY")]
    cx = 14
    txt(cx, ly + 1, 1, INK, "LABELS:", bold=True)
    cx += tw("LABELS:", 1) + 8
    for lab, meaning in items:
        wch = chip(cx, ly + 1, lab)
        cx += wch + 4
        txt(cx, ly + 1, 1, INK, "= " + meaning)
        cx += tw("= " + meaning, 1) + 14
    # ---- stories
    txt(14, 788, 1, INK,
        "THE FULL DAY - 38 MORE STORIES, LABELLED AS REPORTED", bold=True)
    txt(1010 - tw("1 LEAD + 38 BELOW", 1), 788, 1, RED, "1 LEAD + 38 BELOW",
        bold=True)
    hline(14, 799, 996, INK, 1)
    pitch = 11
    for i, (lab, head) in enumerate(STORIES):
        col = 0 if i < 19 else 1
        row = i if i < 19 else i - 19
        x = 14 + col * 508
        y = 806 + row * pitch
        if row % 2 == 0:
            rect(x - 3, y - 1.5, 494, pitch - 0.5, (241, 235, 220))
        txt(x, y, 1, GREY, "%02d" % (i + 2))
        wch = chip(x + 17, y, lab)
        txt(x + 17 + wch + 5, y, 1, INK, head)

# ---------------------------------------------------------------- finish
def downscale_grain():
    out = bytearray(W * H * 3)
    for yy in range(H):
        for xx in range(W):
            i = ((2 * yy) * CW + 2 * xx) * 3
            o = (yy * W + xx) * 3
            for ch in range(3):
                out[o + ch] = (img[i + ch] + img[i + 3 + ch] +
                               img[i + CW * 3 + ch] + img[i + CW * 3 + 3 + ch]) // 4
    seed = 123456789
    bs = GRAIN_BLOCK
    for by in range(0, H, bs):
        for bx in range(0, W, bs):
            seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
            n = (seed >> 8) % (2 * GRAIN_AMP + 1) - GRAIN_AMP
            if n == 0:
                continue
            for yy in range(by, min(by + bs, H)):
                o = (yy * W + bx) * 3
                for xx in range(min(bs, W - bx)):
                    for ch in range(3):
                        v = out[o + ch] + n
                        out[o + ch] = 0 if v < 0 else (255 if v > 255 else v)
                    o += 3
    seed = 987654321
    for i in range(0, len(out), 3):
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        if (seed >> 8) % 100 < GRAIN_DENSITY:
            n = 1 if (seed >> 16) & 1 else -1
            for ch in range(3):
                v = out[i + ch] + n
                out[i + ch] = 0 if v < 0 else (255 if v > 255 else v)
    return out

def _filter_row(ftype, row, prev):
    if ftype == 1:                       # Sub
        return bytes((row[i] - (row[i - 3] if i >= 3 else 0)) & 0xFF
                     for i in range(len(row)))
    return bytes((row[i] - prev[i]) & 0xFF for i in range(len(row)))  # Up

def _score(buf):
    return sum(b if b < 128 else 256 - b for b in buf[::37])

def png_bytes(rgb):
    raw = bytearray()
    stride = W * 3
    prev = bytes(stride)
    for yy in range(H):
        row = bytes(rgb[yy * stride:(yy + 1) * stride])
        best_t, best_s, best_b = 0, _score(row), row
        for t in (1, 2):
            fb = _filter_row(t, row, prev)
            s = _score(fb)
            if s < best_s:
                best_t, best_s, best_b = t, s, fb
        raw.append(best_t)
        raw += best_b
        prev = row
    comp = zlib.compress(bytes(raw), 9)
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" +
            chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
            chunk(b"IDAT", comp) + chunk(b"IEND", b""))

def main():
    build()
    data = png_bytes(downscale_grain())
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    print("wrote", path, len(data), "bytes")

if __name__ == "__main__":
    main()
