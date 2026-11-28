#!/usr/bin/env python3
"""THE WORLD IN ONE DAY - Friday 27 November 2026 in a single image.

Renders a 1024x1024 truecolor PNG newspaper front page for the make.fun
bounty news-image-20261127. Pure standard library, no network, fully
deterministic: the same bytes come out on every run.

Output: $MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png)
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024

# --------------------------------------------------------------------------
# 5x7 bitmap font (rows of 5 bits, top to bottom)
# --------------------------------------------------------------------------
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11100", "10010", "10001", "10001", "10001", "10010", "11100"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "10001", "11001", "10101", "10011", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "01010", "00100", "00100", "00100", "01010", "10001"),
    "Y": ("10001", "01010", "00100", "00100", "00100", "00100", "00100"),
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
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "01010", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "+": ("00000", "00100", "00100", "01110", "00100", "00100", "00000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "01000", "00000", "01000"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "*": ("00000", "10101", "01110", "10101", "00000", "00000", "00000"),
    "=": ("00000", "00000", "01110", "00000", "01110", "00000", "00000"),
}

# --------------------------------------------------------------------------
# Colours
# --------------------------------------------------------------------------
PAPER = (247, 243, 233)
INK = (24, 24, 28)
FAINT = (120, 116, 106)
RULE = (40, 40, 44)
RED = (168, 32, 40)
WHITE = (255, 255, 255)

LABEL_COLORS = {
    "CONFIRMED": (30, 110, 62),
    "CLAIM": (196, 110, 20),
    "REPORTED": (36, 84, 158),
    "PENDING": (110, 74, 158),
    "FORECAST": (16, 122, 128),
}


def mix(a, b, t):
    return (int(a[0] + (b[0] - a[0]) * t),
            int(a[1] + (b[1] - a[1]) * t),
            int(a[2] + (b[2] - a[2]) * t))


def noise(x, y, amp):
    """Deterministic per-pixel grain in [-amp, amp]."""
    h = (x * 374761393 + y * 668265263) & 0xFFFFFFFF
    h = (h ^ (h >> 13)) & 0xFFFFFFFF
    h = (h * 1274126177) & 0xFFFFFFFF
    h = (h ^ (h >> 16)) & 0xFFFFFFFF
    if amp <= 0:
        return 0
    return int((h % 1000) / 1000.0 * 2 * amp - amp)


class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.buf = bytearray(bg * (w * h))
        self.clip = (0, 0, w - 1, h - 1)

    def set_clip(self, x0, y0, x1, y1):
        self.clip = (max(0, x0), max(0, y0),
                     min(self.w - 1, x1), min(self.h - 1, y1))

    def clear_clip(self):
        self.clip = (0, 0, self.w - 1, self.h - 1)

    def px(self, x, y, c):
        cx0, cy0, cx1, cy1 = self.clip
        if x < cx0 or x > cx1 or y < cy0 or y > cy1:
            return
        i = (y * self.w + x) * 3
        self.buf[i] = c[0]
        self.buf[i + 1] = c[1]
        self.buf[i + 2] = c[2]

    def get(self, x, y):
        i = (y * self.w + x) * 3
        return (self.buf[i], self.buf[i + 1], self.buf[i + 2])

    def rect(self, x0, y0, x1, y1, c):
        cx0, cy0, cx1, cy1 = self.clip
        x0 = max(x0, cx0)
        y0 = max(y0, cy0)
        x1 = min(x1, cx1)
        y1 = min(y1, cy1)
        if x1 < x0 or y1 < y0:
            return
        row = bytes(c) * (x1 - x0 + 1)
        for y in range(y0, y1 + 1):
            i = (y * self.w + x0) * 3
            self.buf[i:i + len(row)] = row

    def frame(self, x0, y0, x1, y1, c, t=1):
        for k in range(t):
            self.rect(x0 + k, y0 + k, x1 - k, y0 + k, c)
            self.rect(x0 + k, y1 - k, x1 - k, y1 - k, c)
            self.rect(x0 + k, y0 + k, x0 + k, y1 - k, c)
            self.rect(x1 - k, y0 + k, x1 - k, y1 - k, c)

    def grad_v(self, x0, y0, x1, y1, top, bot, grain=0, step=2):
        """Vertical gradient in horizontal bands of `step` px."""
        span = max(1, y1 - y0)
        y = y0
        while y <= y1:
            t = (y - y0) / span
            c = mix(top, bot, t)
            yb = min(y1, y + step - 1)
            if grain:
                for yy in range(y, yb + 1):
                    for x in range(x0, x1 + 1):
                        n = noise(x, yy, grain)
                        self.px(x, yy, (max(0, min(255, c[0] + n)),
                                        max(0, min(255, c[1] + n)),
                                        max(0, min(255, c[2] + n))))
            else:
                self.rect(x0, y, x1, yb, c)
            y = yb + 1

    def line(self, x0, y0, x1, y1, c, t=1):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        x, y = x0, y0
        while True:
            for ox in range(t):
                for oy in range(t):
                    self.px(x + ox, y + oy, c)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x += sx
            if e2 <= dx:
                err += dx
                y += sy

    def circle(self, cx, cy, r, c):
        for y in range(cy - r, cy + r + 1):
            dy = y - cy
            rem = r * r - dy * dy
            if rem < 0:
                continue
            dx = int(rem ** 0.5)
            self.rect(cx - dx, y, cx + dx, y, c)

    def ellipse(self, cx, cy, rx, ry, c):
        if rx <= 0 or ry <= 0:
            return
        for y in range(cy - ry, cy + ry + 1):
            t = (y - cy) / ry
            dx = int(rx * (1 - t * t) ** 0.5)
            self.rect(cx - dx, y, cx + dx, y, c)

    def poly(self, pts, c):
        ys = [p[1] for p in pts]
        y0, y1 = min(ys), max(ys)
        n = len(pts)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                xa, ya = pts[i]
                xb, yb = pts[(i + 1) % n]
                if ya == yb:
                    continue
                if (ya <= y < yb) or (yb <= y < ya):
                    xs.append(int(xa + (y - ya) * (xb - xa) / (yb - ya)))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.rect(xs[i], y, xs[i + 1], y, c)

    # -- text -------------------------------------------------------------
    def text_w(self, s, scale):
        return len(s) * 6 * scale - scale

    def text(self, x, y, s, scale, c, bold=False):
        s = s.upper()
        for ch in s:
            glyph = FONT.get(ch, FONT[" "])
            for gy, rowbits in enumerate(glyph):
                for gx, bit in enumerate(rowbits):
                    if bit == "1":
                        self.rect(x + gx * scale, y + gy * scale,
                                  x + gx * scale + scale - 1,
                                  y + gy * scale + scale - 1, c)
                        if bold:
                            self.rect(x + gx * scale + 1, y + gy * scale,
                                      x + gx * scale + scale,
                                      y + gy * scale + scale - 1, c)
            x += 6 * scale
        return x

    def text_c(self, cx, y, s, scale, c, bold=False):
        return self.text(cx - self.text_w(s, scale) // 2, y, s, scale, c, bold)

    def text_r(self, xr, y, s, scale, c, bold=False):
        return self.text(xr - self.text_w(s, scale), y, s, scale, c, bold)


def wrap(s, maxchars):
    words = s.split()
    lines = []
    cur = ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > maxchars:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w) if cur else w
    if cur:
        lines.append(cur)
    return lines


# --------------------------------------------------------------------------
# Small scene painters (each draws inside tile rect x0,y0,x1,y1)
# --------------------------------------------------------------------------
def tile_sky(cv, x0, y0, x1, y1, top, bot):
    cv.set_clip(x0, y0, x1, y1)
    cv.grad_v(x0, y0, x1, y1, top, bot, grain=3, step=2)


def scene_grain_ship(cv, x0, y0, x1, y1):
    tile_sky(cv, x0, y0, x1, y1, (168, 205, 232), (216, 232, 240))
    w = x1 - x0
    sea = y0 + int((y1 - y0) * 0.66)
    cv.grad_v(x0, sea, x1, y1, (64, 116, 160), (36, 78, 116), grain=3)
    cv.rect(x0, sea - 2, x0 + int(w * 0.2), y1, (206, 172, 84))
    for i in range(6):
        gx = x0 + 4 + i * 5
        cv.line(gx, y1 - 2, gx, sea + 4, (150, 118, 40), 1)
        cv.circle(gx, sea + 3, 2, (226, 190, 96))
    hx0, hx1 = x0 + int(w * 0.28), x0 + int(w * 0.94)
    hy = sea - 4
    cv.poly([(hx0, hy), (hx1, hy), (hx1 - 8, hy + 9), (hx0 + 6, hy + 9)],
            (44, 52, 64))
    cv.rect(hx0 + 6, hy - 8, hx0 + 26, hy - 1, (196, 168, 92))
    cv.rect(hx1 - 16, hy - 12, hx1 - 6, hy - 1, (226, 226, 230))
    cv.line(hx0 + 34, hy - 1, hx0 + 34, hy - 13, (60, 60, 66), 2)
    cv.line(hx0 + 34, hy - 13, hx0 + 52, hy - 13, (60, 60, 66), 1)
    cv.clear_clip()


def scene_storm(cv, x0, y0, x1, y1):
    tile_sky(cv, x0, y0, x1, y1, (74, 84, 104), (128, 138, 156))
    w = x1 - x0
    h = y1 - y0
    for (cx, cy, r) in [(0.22, 0.2, 0.16), (0.45, 0.14, 0.2),
                        (0.7, 0.2, 0.18), (0.9, 0.14, 0.13)]:
        cv.ellipse(x0 + int(w * cx), y0 + int(h * cy),
                   int(w * r), int(h * 0.16), (52, 58, 74))
    for i in range(14):
        rx = x0 + 4 + (i * 37) % max(1, w - 8)
        ry = y0 + 12 + (i * 23) % max(1, h // 2)
        cv.line(rx, ry, rx - 3, ry + 7, (196, 214, 232), 1)
    bx = x0 + int(w * 0.6)
    by = y0 + int(h * 0.3)
    cv.poly([(bx, by), (bx + 7, by), (bx + 2, by + 10), (bx + 8, by + 10),
             (bx - 3, by + 24), (bx, by + 12), (bx - 4, by + 12)],
            (250, 214, 84))
    gy = y1 - 12
    cv.rect(x0, gy + 8, x1, y1, (40, 42, 50))
    for i, hx in enumerate([0.08, 0.34, 0.62, 0.84]):
        hxx = x0 + int(w * hx)
        cv.rect(hxx, gy - 4, hxx + 16, gy + 8, (30, 32, 40))
        cv.poly([(hxx - 2, gy - 4), (hxx + 18, gy - 4), (hxx + 8, gy - 11)],
                (20, 22, 28))
        if i == 1:
            cv.rect(hxx + 5, gy, hxx + 8, gy + 3, (250, 214, 120))
    cv.clear_clip()


def scene_balloon(cv, x0, y0, x1, y1):
    tile_sky(cv, x0, y0, x1, y1, (170, 208, 236), (224, 238, 246))
    w = x1 - x0
    h = y1 - y0
    cv.ellipse(x0 + int(w * 0.46), y0 + int(h * 0.34), int(w * 0.3),
               int(h * 0.26), (216, 84, 92))
    cv.ellipse(x0 + int(w * 0.38), y0 + int(h * 0.28), int(w * 0.1),
               int(h * 0.09), (240, 150, 152))
    cv.circle(x0 + int(w * 0.4), y0 + int(h * 0.32), 2, (30, 30, 36))
    gy = y1 - 4
    for fx in (0.18, 0.46, 0.74):
        cv.line(x0 + int(w * 0.46), y0 + int(h * 0.55),
                x0 + int(w * fx), gy - 6, (90, 80, 70), 1)
        cv.circle(x0 + int(w * fx), gy - 4, 2, (40, 44, 60))
    for (bx, bh) in [(0.02, 0.3), (0.12, 0.42), (0.82, 0.36), (0.92, 0.26)]:
        bxx = x0 + int(w * bx)
        cv.rect(bxx, y1 - int(h * bh), bxx + int(w * 0.08), y1, (150, 164, 182))
    cv.clear_clip()


def scene_health(cv, x0, y0, x1, y1):
    tile_sky(cv, x0, y0, x1, y1, (240, 226, 196), (246, 238, 218))
    w = x1 - x0
    h = y1 - y0
    ax, ay = x0 + int(w * 0.14), y0 + int(h * 0.1)
    cv.poly([(ax + 8, ay), (ax + 30, ay - 2), (ax + 38, ay + 8),
             (ax + 34, ay + 20), (ax + 26, ay + 34), (ax + 18, ay + 40),
             (ax + 12, ay + 30), (ax + 4, ay + 18), (ax + 2, ay + 8)],
            (196, 152, 84))
    cx, cy = x0 + int(w * 0.68), y0 + int(h * 0.34)
    cv.circle(cx, cy, 11, WHITE)
    cv.rect(cx - 2, cy - 7, cx + 2, cy + 7, (200, 40, 44))
    cv.rect(cx - 7, cy - 2, cx + 7, cy + 2, (200, 40, 44))
    for (vx, vy) in [(0.6, 0.72), (0.78, 0.8), (0.88, 0.62)]:
        cv.circle(x0 + int(w * vx), y0 + int(h * vy), 3, (150, 60, 130))
    cv.clear_clip()


def scene_ballot(cv, x0, y0, x1, y1):
    tile_sky(cv, x0, y0, x1, y1, (214, 226, 240), (236, 240, 246))
    w = x1 - x0
    h = y1 - y0
    bx0, by0 = x0 + int(w * 0.3), y0 + int(h * 0.48)
    bx1, by1 = x0 + int(w * 0.72), y1 - 4
    cv.rect(bx0, by0, bx1, by1, (52, 84, 140))
    cv.rect(bx0 + 6, by0 + 4, bx1 - 6, by0 + 6, (24, 40, 70))
    px0 = x0 + int(w * 0.42)
    cv.poly([(px0, y0 + 4), (px0 + 16, y0 + 8), (px0 + 12, by0 + 5),
             (px0 - 3, by0 + 2)], (250, 250, 252))
    cv.line(px0 + 2, y0 + 9, px0 + 13, y0 + 12, (150, 60, 60), 1)
    cv.line(px0 + 13, y0 + 8, px0 + 3, by0 - 1, (150, 60, 60), 1)
    cv.rect(x0 + 4, y0 + 4, x0 + 22, y0 + 7, (196, 48, 52))
    cv.rect(x0 + 4, y0 + 7, x0 + 22, y0 + 10, (240, 196, 60))
    cv.rect(x0 + 4, y0 + 10, x0 + 22, y0 + 13, (196, 48, 52))
    cv.clear_clip()


def scene_chart(cv, x0, y0, x1, y1):
    tile_sky(cv, x0, y0, x1, y1, (232, 240, 234), (244, 248, 244))
    w = x1 - x0
    h = y1 - y0
    ax0, ay1 = x0 + 8, y1 - 8
    cv.line(ax0, y0 + 4, ax0, ay1, (120, 120, 120), 1)
    cv.line(ax0, ay1, x1 - 4, ay1, (120, 120, 120), 1)
    for i in range(1, 4):
        gy = ay1 - i * (h - 14) // 4
        cv.line(ax0, gy, x1 - 4, gy, (206, 214, 208), 1)
    pts = [(0.06, 0.72), (0.26, 0.62), (0.44, 0.68), (0.62, 0.44),
           (0.8, 0.3), (0.94, 0.14)]
    prev = None
    for (fx, fy) in pts:
        p = (x0 + int(w * fx), y0 + int(h * fy))
        if prev:
            cv.line(prev[0], prev[1], p[0], p[1], (28, 128, 62), 2)
        cv.circle(p[0], p[1], 2, (28, 128, 62))
        prev = p
    cv.poly([(x1 - 12, y0 + 4), (x1 - 4, y0 + 6), (x1 - 8, y0 + 13)],
            (28, 128, 62))
    cv.text(x0 + int(w * 0.52), y0 + int(h * 0.55), "+3.74%", 1,
            (28, 110, 56), bold=True)
    cv.clear_clip()


def scene_satellite(cv, x0, y0, x1, y1):
    tile_sky(cv, x0, y0, x1, y1, (16, 22, 48), (36, 48, 88))
    w = x1 - x0
    h = y1 - y0
    for i in range(18):
        sx = x0 + (i * 53) % max(1, w)
        sy = y0 + (i * 31) % max(1, h)
        cv.px(sx, sy, (230, 236, 250))
        if i % 5 == 0:
            cv.px(sx + 1, sy, (180, 190, 220))
    cv.ellipse(x0 + w // 2, y1 + int(h * 0.5), int(w * 0.62),
               int(h * 0.52), (58, 110, 178))
    cv.ellipse(x0 + int(w * 0.36), y1 + int(h * 0.42), int(w * 0.16),
               int(h * 0.12), (84, 150, 96))
    cx, cy = x0 + int(w * 0.52), y0 + int(h * 0.36)
    cv.rect(cx - 6, cy - 5, cx + 6, cy + 5, (216, 220, 228))
    cv.rect(cx - 26, cy - 4, cx - 9, cy + 4, (66, 96, 178))
    cv.rect(cx + 9, cy - 4, cx + 26, cy + 4, (66, 96, 178))
    for gx in range(cx - 24, cx - 10, 5):
        cv.line(gx, cy - 4, gx, cy + 4, (40, 60, 120), 1)
    for gx in range(cx + 11, cx + 25, 5):
        cv.line(gx, cy - 4, gx, cy + 4, (40, 60, 120), 1)
    cv.line(cx, cy + 5, cx + 8, cy + 12, (200, 204, 214), 1)
    cv.rect(x0 + int(w * 0.14), y0 + int(h * 0.16), x0 + int(w * 0.2),
            y0 + int(h * 0.22), (180, 186, 198))
    cv.clear_clip()


def scene_eu(cv, x0, y0, x1, y1):
    tile_sky(cv, x0, y0, x1, y1, (28, 52, 128), (44, 76, 168))
    w = x1 - x0
    h = y1 - y0
    cx, cy = x0 + w // 2, y0 + h // 2
    r = int(min(w, h) * 0.34)
    for i in range(12):
        a = 2 * math.pi * i / 12 - math.pi / 2
        sx = int(cx + r * math.cos(a))
        sy = int(cy + r * math.sin(a))
        cv.poly([(sx, sy - 3), (sx + 1, sy - 1), (sx + 3, sy - 1),
                 (sx + 2, sy + 1), (sx + 2, sy + 3), (sx, sy + 2),
                 (sx - 2, sy + 3), (sx - 2, sy + 1), (sx - 3, sy - 1),
                 (sx - 1, sy - 1)], (246, 204, 60))
    cv.text_c(cx, cy - 3, "EU", 1, (240, 244, 252), bold=True)
    cv.clear_clip()


def scene_shield(cv, x0, y0, x1, y1):
    tile_sky(cv, x0, y0, x1, y1, (226, 228, 232), (240, 240, 242))
    w = x1 - x0
    h = y1 - y0
    cx = x0 + w // 2
    top = y0 + 5
    bot = y1 - 5
    hw = int(w * 0.26)
    cv.poly([(cx - hw, top), (cx + hw, top), (cx + hw, top + int(h * 0.4)),
             (cx, bot), (cx - hw, top + int(h * 0.4))], (52, 56, 66))
    cv.poly([(cx - hw + 4, top + 4), (cx + hw - 4, top + 4),
             (cx + hw - 4, top + int(h * 0.4)), (cx, bot - 5),
             (cx - hw + 4, top + int(h * 0.4))], (96, 102, 116))
    by = top + int(h * 0.3)
    cv.rect(cx - hw + 6, by, cx + hw - 6, by + 3, (30, 30, 30))
    cv.rect(cx - hw + 6, by + 3, cx + hw - 6, by + 6, (196, 40, 48))
    cv.rect(cx - hw + 6, by + 6, cx + hw - 6, by + 9, (240, 196, 60))
    cv.line(cx - 12, bot - 8, cx + 10, top + 12, (250, 220, 90), 2)
    cv.clear_clip()


def scene_hot_globe(cv, x0, y0, x1, y1):
    tile_sky(cv, x0, y0, x1, y1, (250, 232, 200), (252, 244, 224))
    w = x1 - x0
    h = y1 - y0
    cx, cy = x0 + int(w * 0.42), y0 + int(h * 0.52)
    r = int(h * 0.34)
    cv.circle(cx, cy, r, (240, 148, 66))
    cv.circle(cx, cy, r - 3, (248, 178, 92))
    cv.ellipse(cx - 6, cy - 5, 7, 4, (214, 96, 44))
    cv.ellipse(cx + 5, cy + 6, 6, 4, (214, 96, 44))
    tx = x0 + int(w * 0.78)
    cv.rect(tx - 2, y0 + 6, tx + 2, y1 - 12, (210, 210, 214))
    cv.rect(tx - 1, y0 + int(h * 0.3), tx + 1, y1 - 12, (208, 48, 44))
    cv.circle(tx, y1 - 8, 5, (208, 48, 44))
    cv.text(x0 + 4, y0 + 3, "+2C", 1, (186, 52, 40), bold=True)
    cv.clear_clip()


def scene_wheat(cv, x0, y0, x1, y1):
    tile_sky(cv, x0, y0, x1, y1, (238, 214, 164), (246, 232, 196))
    w = x1 - x0
    h = y1 - y0
    cv.rect(x0, y1 - 8, x1, y1, (168, 128, 76))
    cv.line(x0 + 8, y1 - 3, x0 + 22, y1 - 6, (120, 88, 48), 1)
    cv.line(x0 + int(w * 0.6), y1 - 2, x0 + int(w * 0.74), y1 - 5,
            (120, 88, 48), 1)
    for i in range(7):
        sx = x0 + 8 + i * (w - 16) // 6
        base = y1 - 8
        tip = y0 + 8 + (i % 3) * 3
        cv.line(sx, base, sx, tip + 8, (176, 138, 52), 1)
        for k in range(4):
            gy = tip + k * 3
            cv.line(sx, gy + 4, sx - 3, gy, (206, 168, 76), 1)
            cv.line(sx, gy + 4, sx + 3, gy, (206, 168, 76), 1)
    bx, by = x0 + w // 2, y1 - 16
    cv.ellipse(bx, by, 13, 5, (120, 124, 132))
    cv.ellipse(bx, by - 1, 13, 4, (228, 230, 234))
    cv.clear_clip()


def scene_boat(cv, x0, y0, x1, y1):
    tile_sky(cv, x0, y0, x1, y1, (150, 186, 214), (206, 226, 238))
    w = x1 - x0
    h = y1 - y0
    sea = y0 + int(h * 0.52)
    cv.grad_v(x0, sea, x1, y1, (52, 100, 146), (30, 66, 102), grain=3)
    for i in range(8):
        wx = x0 + (i * 41) % max(1, w - 10)
        wy = sea + 4 + (i * 17) % max(1, (y1 - sea) - 6)
        cv.line(wx, wy, wx + 7, wy, (168, 204, 226), 1)
    bx0, bx1 = x0 + int(w * 0.2), x0 + int(w * 0.82)
    by = sea + 2
    cv.poly([(bx0, by), (bx1, by), (bx1 - 7, by + 9), (bx0 + 6, by + 9)],
            (120, 74, 44))
    for i in range(6):
        hx = bx0 + 8 + i * (bx1 - bx0 - 14) // 5
        cv.circle(hx, by - 4, 3, (70, 54, 44))
        cv.rect(hx - 2, by - 2, hx + 2, by + 1,
                (90, 96, 120) if i % 2 else (140, 90, 70))
    cv.poly([(x0 + 2, sea), (x0 + int(w * 0.16), sea - 8),
             (x0 + int(w * 0.3), sea)], (110, 118, 104))
    cv.clear_clip()


# --------------------------------------------------------------------------
# Hero scene: Gulf of Oman cargo ship, stern smoke, jet above
# --------------------------------------------------------------------------
def hero_scene(cv, x0, y0, x1, y1):
    cv.set_clip(x0, y0, x1, y1)
    w = x1 - x0
    h = y1 - y0
    horizon = y0 + int(h * 0.58)
    cv.grad_v(x0, y0, x1, horizon, (126, 168, 208), (238, 208, 168),
              grain=4, step=2)
    sx, sy = x0 + int(w * 0.82), y0 + int(h * 0.4)
    cv.circle(sx, sy, 26, (250, 214, 130))
    cv.circle(sx, sy, 19, (252, 230, 164))
    cv.poly([(x0, horizon), (x0 + int(w * 0.2), horizon - int(h * 0.12)),
             (x0 + int(w * 0.34), horizon)], (122, 116, 108))
    cv.poly([(x0 + int(w * 0.62), horizon),
             (x0 + int(w * 0.8), horizon - int(h * 0.07)), (x1, horizon)],
            (134, 126, 116))
    cv.grad_v(x0, horizon, x1, y1, (58, 104, 142), (26, 56, 92),
              grain=3, step=2)
    for i in range(26):
        wx = x0 + (i * 67) % max(1, w - 16)
        wy = horizon + 6 + (i * 29) % max(1, (y1 - horizon) - 10)
        ln = 8 + (i % 4) * 4
        cv.line(wx, wy, wx + ln, wy, (150, 188, 214), 1)
    # the ship
    ship_y = horizon + int(h * 0.1)
    hx0 = x0 + int(w * 0.16)
    hx1 = x0 + int(w * 0.78)
    cv.poly([(hx0, ship_y), (hx1 - 18, ship_y), (hx1, ship_y + 8),
             (hx1 - 12, ship_y + 24), (hx0 + 10, ship_y + 24),
             (hx0, ship_y + 12)], (38, 44, 56))
    cv.rect(hx0 + 2, ship_y + 18, hx1 - 14, ship_y + 21, (150, 52, 48))
    cols = [(196, 84, 60), (64, 110, 168), (72, 148, 96), (214, 164, 70),
            (120, 90, 160), (196, 84, 60), (64, 110, 168)]
    cw = (hx1 - hx0 - 90) // len(cols)
    for i, cc in enumerate(cols):
        bx = hx0 + 12 + i * cw
        stack = 2 if i % 3 else 3
        for k in range(stack):
            cv.rect(bx, ship_y - 12 - k * 11, bx + cw - 3,
                    ship_y - 3 - k * 11, cc)
            cv.line(bx, ship_y - 12 - k * 11, bx + cw - 3,
                    ship_y - 12 - k * 11, mix(cc, (0, 0, 0), 0.25), 1)
    cv.rect(hx0 + 2, ship_y - 34, hx0 + 22, ship_y - 2, (228, 230, 234))
    cv.rect(hx0 + 5, ship_y - 30, hx0 + 19, ship_y - 25, (70, 110, 150))
    cv.line(hx0 + 12, ship_y - 34, hx0 + 12, ship_y - 44, (60, 62, 70), 2)
    # stern smoke drifting left and up
    for i, (fx, fy, r) in enumerate([(0.13, -0.06, 10), (0.09, -0.14, 14),
                                     (0.05, -0.23, 18), (0.02, -0.33, 23),
                                     (-0.02, -0.44, 28)]):
        cx = x0 + int(w * (0.16 + fx))
        cy = ship_y + int(h * fy)
        tone = 96 + i * 22
        cv.ellipse(cx, cy, r, int(r * 0.72), (tone, tone, tone + 4))
    cv.ellipse(hx0 + 4, ship_y - 4, 8, 5, (240, 140, 60))
    cv.ellipse(hx0 + 4, ship_y - 4, 4, 3, (250, 200, 90))
    for i in range(5):
        wy = ship_y + 26 + i * 4
        cv.line(hx0 - 26 + i * 3, wy, hx0 + 60, wy, (196, 220, 236), 1)
    # jet aircraft
    jx, jy = x0 + int(w * 0.56), y0 + int(h * 0.16)
    cv.poly([(jx - 34, jy + 4), (jx - 8, jy - 2), (jx + 26, jy - 2),
             (jx + 40, jy + 2), (jx + 26, jy + 5), (jx - 8, jy + 6)],
            (52, 58, 70))
    cv.poly([(jx - 2, jy - 2), (jx - 14, jy - 12), (jx - 6, jy - 12),
             (jx + 6, jy - 2)], (52, 58, 70))
    cv.poly([(jx - 30, jy + 4), (jx - 40, jy - 6), (jx - 34, jy - 6),
             (jx - 24, jy + 3)], (52, 58, 70))
    cv.line(jx - 90, jy + 8, jx - 38, jy + 5, (240, 244, 248), 2)
    cv.line(jx - 84, jy + 13, jx - 38, jy + 9, (226, 234, 242), 1)
    cv.rect(x0 + int(w * 0.3), y0 + int(h * 0.1), x0 + int(w * 0.33),
            y0 + int(h * 0.11), (70, 76, 90))
    cv.clear_clip()


# --------------------------------------------------------------------------
# World map strip (very stylised continents + pins)
# --------------------------------------------------------------------------
def world_map(cv, x0, y0, x1, y1):
    cv.set_clip(x0, y0, x1, y1)
    cv.grad_v(x0, y0, x1, y1, (172, 204, 224), (148, 186, 212), grain=2,
              step=2)
    land = (196, 178, 128)
    land2 = (170, 168, 116)
    w = x1 - x0
    h = y1 - y0

    def P(fx, fy):
        return (x0 + int(w * fx), y0 + int(h * fy))

    cv.poly([P(0.03, 0.18), P(0.1, 0.06), P(0.2, 0.08), P(0.26, 0.2),
             P(0.24, 0.36), P(0.18, 0.44), P(0.13, 0.38), P(0.08, 0.4),
             P(0.04, 0.3)], land)
    cv.poly([P(0.2, 0.52), P(0.27, 0.5), P(0.3, 0.62), P(0.27, 0.82),
             P(0.23, 0.92), P(0.2, 0.74), P(0.18, 0.6)], land2)
    cv.poly([P(0.45, 0.14), P(0.5, 0.06), P(0.54, 0.12), P(0.53, 0.24),
             P(0.49, 0.3), P(0.46, 0.26), P(0.44, 0.2)], land)
    cv.poly([P(0.46, 0.36), P(0.55, 0.34), P(0.58, 0.46), P(0.55, 0.66),
             P(0.51, 0.8), P(0.48, 0.62), P(0.45, 0.48)], land2)
    cv.poly([P(0.55, 0.08), P(0.68, 0.04), P(0.82, 0.08), P(0.88, 0.2),
             P(0.83, 0.3), P(0.78, 0.26), P(0.76, 0.42), P(0.72, 0.5),
             P(0.69, 0.38), P(0.64, 0.34), P(0.6, 0.42), P(0.58, 0.3),
             P(0.55, 0.2)], land)
    for (fx, fy) in [(0.72, 0.56), (0.76, 0.6), (0.8, 0.57), (0.84, 0.62)]:
        p = P(fx, fy)
        cv.circle(p[0], p[1], 3, land2)
    cv.poly([P(0.82, 0.68), P(0.89, 0.66), P(0.91, 0.76), P(0.87, 0.86),
             P(0.82, 0.8)], land2)
    p = P(0.965, 0.86)
    cv.circle(p[0], p[1], 3, land2)

    pins = [
        (0.585, 0.3, "GULF OF OMAN", 1),
        (0.525, 0.18, "KYIV", 2),
        (0.465, 0.2, "MADRID", -1),
        (0.525, 0.55, "CONGO", 2),
        (0.155, 0.3, "NEW YORK", 1),
        (0.435, 0.33, "CANARY IS", 2),
        (0.755, 0.55, "BOGOR", 1),
        (0.855, 0.24, "TOKYO", 1),
        (0.955, 0.8, "NZ", 1),
    ]
    for (fx, fy, label, side) in pins:
        px_, py_ = P(fx, fy)
        cv.circle(px_, py_, 4, RED)
        cv.circle(px_, py_, 2, (250, 220, 200))
        cv.line(px_, py_ + 4, px_, py_ + 8, RED, 1)
        tw = cv.text_w(label, 1)
        if side == 2:      # label below the pin
            tx = px_ - tw // 2
            ty = py_ + 10
        elif side == 1:    # label above the pin
            tx = px_ - tw // 2
            ty = py_ - 12
        else:              # label left of the pin
            tx = px_ - tw - 6
            ty = py_ - 3
        tx = max(x0 + 2, min(tx, x1 - tw - 2))
        ty = max(y0 + 2, min(ty, y1 - 9))
        cv.text(tx, ty, label, 1, (120, 24, 28), bold=True)
    cv.clear_clip()


# --------------------------------------------------------------------------
# Content
# --------------------------------------------------------------------------
STORIES = [
    ("PENDING",   "KYIV OFFERS BLACK SEA CEASEFIRE FOR GRAIN; AWAITS MOSCOW"),
    ("CONFIRMED", "EU SUMMIT ENDS WITH NO DEAL ON 2028-34 BUDGET; LOAN ON HOLD"),
    ("CLAIM",     "RUSSIA HITS UKRAINE ENERGY/RAIL; KYIV CLAIMS LASER DRONE KILL"),
    ("CONFIRMED", "SPAIN SNAP ELECTION SUNDAY; CONSERVATIVES LEAD THE POLLS"),
    ("CONFIRMED", "SPAIN'S HERNANDEZ DE COS PICKED AS NEXT ECB PRESIDENT"),
    ("CONFIRMED", "CONGO EBOLA PASSES 12,000 CASES AND 5,900 DEATHS"),
    ("CONFIRMED", "US THANKSGIVING STORMS CUT POWER; 400 FLIGHTS CANCELLED"),
    ("CONFIRMED", "KENYA COURT CONVICTS CULT LEADER MACKENZIE OF MANSLAUGHTER"),
    ("REPORTED",  "ISRAELI STRIKES KILL 4 IN GAZA; MSF REPORTS 2 STAFF DEAD"),
    ("CONFIRMED", "MECCA PACT STATES MEET IN ISLAMABAD, CONDEMN HOUTHI ATTACKS"),
    ("CLAIM",     "TWO ITALIAN TECHNICIANS DIE IN KUWAIT DRONE STRIKE; IRAN DENIES"),
    ("CONFIRMED", "BAGHDAD ORDERS FEDERAL TAKEOVER OF KURDISH OIL EXPORTS"),
    ("CONFIRMED", "US PROPOSES NEW TARIFFS; JAPAN PUSHES BACK ON 15% RATE"),
    ("CONFIRMED", "SHANGHAI +3.74%, HANG SENG +3.32%: CHINA STOCKS SOAR"),
    ("CONFIRMED", "NORSE ATLANTIC BANKRUPT, FLIGHTS OFF; UK BILLS TO RISE 26%"),
    ("CONFIRMED", "AI SHARES REBOUND; SANDISK +16%; POLAND-PALANTIR AI DEAL"),
    ("CONFIRMED", "FCC CLEARS SPACEX PLAN FOR UP TO 1 MILLION SATELLITES"),
    ("CONFIRMED", "GERMANY APPROVES RECORD DEFENCE SPENDING SINCE COLD WAR"),
    ("CONFIRMED", "ESTONIA TO SHUT 5 RUSSIA ROAD CROSSINGS ON 1 DEC"),
    ("CONFIRMED", "TAIWAN LOCAL ELECTIONS SATURDAY TEST PRESIDENT LAI"),
    ("CONFIRMED", "CANADA TOP COURT MOSTLY UPHOLDS QUEBEC SYMBOLS BAN"),
    ("CONFIRMED", "NZ FINAL COUNT: LUXON COALITION 65 SEATS, ONE SHORT"),
    ("REPORTED",  "EARTH ABOVE 2C WARMING FOR 7 STRAIGHT DAYS, A FIRST"),
    ("CONFIRMED", "UN WARNS HUNGER TO DEEPEN ACROSS 16 HOTSPOTS; SUDAN TOP"),
    ("CONFIRMED", "AT LEAST 8 MIGRANTS FOUND DEAD ON BOAT NEAR CANARIES"),
    ("CONFIRMED", "CAIRO TANKER FIRE: DRIVER HELD; 31 KILLED, 21 INJURED"),
    ("CONFIRMED", "BANGLADESH: 400 GARMENT FACTORIES SHUT IN WAGE CLASH"),
    ("CONFIRMED", "BRAZIL: LULA NAMES TRABUCO CAPPI AS FINANCE MINISTER"),
    ("CONFIRMED", "MEXICO FILES COMPLAINT OVER DEA CARTEL TIP LINES"),
    ("CONFIRMED", "VENEZUELA TO REPEAL BAN ON OPPOSITION FIGURES IN OFFICE"),
    ("CONFIRMED", "AUSTRALIA PASSES 20% DOMESTIC GAS RESERVATION LAW"),
    ("CONFIRMED", "TOKYO CORE INFLATION 2.9%, HIGHEST SINCE JULY 2025"),
    ("CONFIRMED", "UK NET MIGRATION FALLS TO 77,000, LOWEST SINCE 1997"),
    ("CLAIM",     "KIM URGES BIGGER NUCLEAR ARSENAL; RUSSIA DENIES SAT REPORTS"),
    ("CONFIRMED", "BOGOR: SEARCH ENDS FOR 14 MISSING MINERS; 13 DEAD IN FLOOD"),
    ("CONFIRMED", "BANGKOK OIL FACILITY BLAST INJURES 9, THREE CRITICALLY"),
    ("CONFIRMED", "SOUTH KOREA RAISES KEY INTEREST RATE TO 3.25%"),
    ("CONFIRMED", "DIESEL TANKER CAPSIZES OFF IBIZA; 1 DEAD, 16 RESCUED"),
    ("FORECAST",  "BLACK FRIDAY: ADOBE SEES $13BN ONLINE SALES; BRENT NEAR $97"),
]

TILES = [
    (scene_grain_ship, "BLACK SEA GRAIN DEAL"),
    (scene_storm,      "US STORM OUTAGES"),
    (scene_balloon,    "MACY PARADE GROUNDED"),
    (scene_health,     "CONGO EBOLA 12,000"),
    (scene_ballot,     "SPAIN VOTES SUNDAY"),
    (scene_chart,      "CHINA STOCKS SOAR"),
    (scene_satellite,  "1M SATELLITES CLEARED"),
    (scene_eu,         "EU SUMMIT: NO DEAL"),
    (scene_shield,     "GERMAN DEFENCE RECORD"),
    (scene_hot_globe,  "EARTH PAST 2C WEEK"),
    (scene_wheat,      "HUNGER: 16 HOTSPOTS"),
    (scene_boat,       "CANARY BOAT DEATHS"),
]

SWEEP = [("TOKYO", "+9"), ("SHANGHAI", "+8"), ("BOGOR", "+7"),
         ("HORMUZ", "+4:30"), ("KYIV", "+2"), ("MADRID", "+1"),
         ("LONDON", "+0"), ("NEW YORK", "-5")]


def build():
    cv = Canvas(W, H, PAPER)
    # fine paper grain over the whole page
    for y in range(H):
        for x in range(W):
            n = noise(x, y, 3)
            if n:
                c = cv.get(x, y)
                cv.px(x, y, (max(0, min(255, c[0] + n)),
                             max(0, min(255, c[1] + n)),
                             max(0, min(255, c[2] + n))))

    M = 12  # page margin

    # ---------------- masthead ----------------
    cv.text_c(W // 2, 6, "THE WORLD IN ONE DAY", 4, INK, bold=True)
    cv.rect(M, 40, W - M, 42, RULE)
    cv.rect(M, 45, W - M, 45, RULE)
    cv.text(M, 50, "FRIDAY 27 NOVEMBER 2026", 1, INK, bold=True)
    cv.text_c(W // 2, 50, "40 STORIES - 11 REGIONS - ONE IMAGE", 1, RED,
              bold=True)
    cv.text_r(W - M, 50, "EVERY STORY DATED 27 NOV", 1, INK, bold=True)

    # ---------------- day sweep strip ----------------
    sy0, sy1 = 62, 96
    cv.rect(M, sy0, W - M, sy1, (238, 232, 216))
    cv.frame(M, sy0, W - M, sy1, RULE, 1)
    cv.text(M + 6, sy0 + 7, "THE DAY SWEEPS WEST", 1, RED, bold=True)
    cv.text(M + 6, sy0 + 19, "FRIDAY AROUND THE CLOCK", 1, FAINT)
    n = len(SWEEP)
    x_start = M + 176
    x_end = W - M - 70
    for i, (city, off) in enumerate(SWEEP):
        cx = x_start + (x_end - x_start) * i // (n - 1)
        cy = sy0 + 16
        cv.circle(cx, cy, 3, RED)
        if i < n - 1:
            nx = x_start + (x_end - x_start) * (i + 1) // (n - 1)
            cv.line(cx + 5, cy, nx - 5, cy, (176, 120, 90), 1)
        cv.text(cx - cv.text_w(city, 1) // 2, sy0 + 3, city, 1, INK, bold=True)
        off_t = "UTC" + off
        cv.text(cx - cv.text_w(off_t, 1) // 2, sy0 + 25, off_t, 1, FAINT)
    ax = W - M - 26
    cv.circle(ax, sy0 + 16, 6, (240, 180, 60))
    cv.line(ax - 14, sy0 + 16, ax - 8, sy0 + 16, (200, 130, 40), 2)

    # ---------------- hero ----------------
    hy0 = 104
    hero_scene(cv, M, hy0, 620, hy0 + 238)
    cv.frame(M, hy0, 620, hy0 + 238, RULE, 2)
    tx = 636
    cv.text(tx, hy0 + 2, "LEAD STORY - GULF OF OMAN", 1, RED, bold=True)
    cv.rect(tx, hy0 + 13, W - M, hy0 + 13, RULE)
    hy = hy0 + 20
    for ln in ["US DISABLES A", "SECOND SHIP", "BREACHING THE", "IRAN BLOCKADE"]:
        cv.text(tx, hy, ln, 2, INK, bold=True)
        hy += 17
    cv.rect(tx, hy + 2, tx + 60, hy + 3, RED)
    hy += 10
    lead = ("US AIRCRAFT FIRED PRECISION MUNITIONS AT THE STERN OF A "
            "PALAU-FLAGGED MERCHANT SHIP AFTER REPEATED WARNINGS. THE "
            "CREW IS UNHARMED; THE SHIP'S PROPULSION WAS KNOCKED OUT. "
            "IT IS THE SECOND BLOCKADE RUNNER STOPPED.")
    for ln in wrap(lead, 60):
        cv.text(tx, hy, ln, 1, INK)
        hy += 10
    hy += 4
    quote = ('TEHRAN ADVISER MOKHBER: "THE STRAIT OF HORMUZ WILL NOT '
             'REOPEN."')
    for ln in wrap(quote, 60):
        cv.text(tx, hy, ln, 1, (120, 40, 40))
        hy += 10
    hy += 4
    cv.text(tx, hy, "SOURCE: US CENTRAL COMMAND VIA CBS / AL JAZEERA / PBS",
            1, FAINT)
    # hero caption band
    cy0 = hy0 + 246
    cv.rect(M, cy0, W - M, cy0 + 30, (32, 40, 54))
    cv.text(M + 8, cy0 + 4, "THE LEAD IN ONE LINE", 1, (250, 214, 130),
            bold=True)
    cv.text(M + 8, cy0 + 16,
            "A SECOND MERCHANT SHIP THAT TRIED TO RUN THE US BLOCKADE OF "
            "IRANIAN PORTS LIES DISABLED IN THE GULF OF OMAN - PROPULSION "
            "GONE, CREW SAFE, HORMUZ SHUT.", 1, (238, 240, 244))

    # ---------------- picture tiles ----------------
    ty = cy0 + 40
    cv.text(M, ty, "THE DAY IN PICTURES", 1, INK, bold=True)
    cv.text(M + cv.text_w("THE DAY IN PICTURES", 1) + 10, ty,
            "- TWELVE MORE SCENES FROM FRIDAY", 1, FAINT)
    cv.rect(M, ty + 10, W - M, ty + 10, RULE)
    tile_w = (W - 2 * M - 5 * 6) // 6
    tile_h = 52
    for row in range(2):
        for col in range(6):
            idx = row * 6 + col
            painter, caption = TILES[idx]
            x0 = M + col * (tile_w + 6)
            y0 = ty + 16 + row * (tile_h + 22)
            painter(cv, x0, y0, x0 + tile_w, y0 + tile_h)
            cv.frame(x0, y0, x0 + tile_w, y0 + tile_h, (90, 90, 96), 1)
            cap = caption
            while cv.text_w(cap, 1) > tile_w and len(cap) > 4:
                cap = cap[:-1]
            cv.text_c(x0 + tile_w // 2, y0 + tile_h + 4, cap, 1, INK,
                      bold=True)

    # ---------------- map strip ----------------
    my0 = ty + 16 + 2 * (tile_h + 22) + 4
    cv.text(M, my0, "WHERE IT HAPPENED", 1, INK, bold=True)
    cv.text(M + cv.text_w("WHERE IT HAPPENED", 1) + 10, my0,
            "- FRIDAY'S HOTSPOTS", 1, FAINT)
    world_map(cv, M, my0 + 12, W - M, my0 + 76)
    cv.frame(M, my0 + 12, W - M, my0 + 76, RULE, 1)

    # ---------------- story index ----------------
    iy0 = my0 + 84
    cv.rect(M, iy0, W - M, iy0, RULE)
    cv.text(M, iy0 + 5, "THE FULL DAY - ALL 40 STORIES, LABELLED AS REPORTED",
            1, INK, bold=True)
    cv.text_r(W - M, iy0 + 5, "1 LEAD + 39 BELOW", 1, RED, bold=True)
    rows_y = iy0 + 18
    row_h = 11
    col_w = (W - 2 * M - 24) // 2
    for col_i, group in enumerate((STORIES[:20], STORIES[20:])):
        x0 = M + col_i * (col_w + 24)
        for r, (label, head) in enumerate(group):
            y = rows_y + r * row_h
            num = r + 2 + col_i * 20
            cv.text_r(x0 + 16, y + 1, str(num), 1, FAINT, bold=True)
            cv.rect(x0 + 20, y, x0 + 80, y + 9, LABEL_COLORS[label])
            cv.text_c(x0 + 50, y + 1, label, 1, WHITE, bold=True)
            head_x = x0 + 86
            maxchars = (x0 + col_w - head_x) // 6
            txt = head
            if len(txt) > maxchars:
                txt = txt[:maxchars - 1].rstrip() + "."
            cv.text(head_x, y + 1, txt, 1, INK)
    stories_end = rows_y + 20 * row_h

    # ---------------- legend + date check ----------------
    by0 = stories_end + 8
    by1 = H - 10
    cv.frame(M, by0, M + 470, by1, RULE, 1)
    cv.text(M + 8, by0 + 6, "HOW TO READ THE LABELS", 1, RED, bold=True)
    ly = by0 + 20
    legend = [
        ("CONFIRMED", "VERIFIED BY THE DAY'S SOURCES"),
        ("CLAIM", "ASSERTED BY ONE SIDE, NOT VERIFIED"),
        ("REPORTED", "ATTRIBUTED REPORT; DETAILS AS STATED"),
        ("PENDING", "OFFER MADE, OUTCOME STILL AWAITED"),
        ("FORECAST", "EXPECTED TODAY, NOT YET HAPPENED"),
    ]
    for label, desc in legend:
        cv.rect(M + 8, ly, M + 68, ly + 9, LABEL_COLORS[label])
        cv.text_c(M + 38, ly + 1, label, 1, WHITE, bold=True)
        cv.text(M + 76, ly + 1, desc, 1, INK)
        ly += 13
    dx = M + 482
    cv.frame(dx, by0, W - M, by1, RULE, 1)
    cv.text(dx + 8, by0 + 6, "DATE CHECK - WHAT WE LEFT OUT, AND WHY", 1,
            RED, bold=True)
    dlines = [
        "SAUDI JAZAN REFINERY ATTACK: IT HAPPENED THURSDAY 26 NOV.",
        "MARKETS REACTED FRIDAY, BUT IT IS NOT A 27 NOV EVENT.",
        "ACEH / WEST SUMATRA FLOOD TOLL: FIGURES ARE DATA AS OF",
        "25 NOV. ONLY BMKG'S WARNING FOR 27-30 NOV COULD COUNT.",
        "OLESHKY CEASEFIRE REPORTS: TIMING UNVERIFIED - EXCLUDED.",
        "OIL: SOURCES DISAGREE ($91 VS $97); WE PRINT NEAR $97",
        "ONLY WHERE THE MARKET STORIES SAY SO.",
    ]
    dy = by0 + 20
    for ln in dlines:
        cv.text(dx + 8, dy, ln, 1, INK)
        dy += 11
    cv.text(dx + 8, dy + 2,
            "EVERY STORY ABOVE WAS FIRST REPORTED ON 27 NOV 2026.",
            1, FAINT)
    return cv


# --------------------------------------------------------------------------
# PNG encoding (truecolor; per-row best of Sub / Up filter)
# --------------------------------------------------------------------------
def _filter_score(b):
    s = 0
    for v in b:
        s += v if v < 128 else 256 - v
    return s


def encode_png(cv):
    raw = bytearray()
    stride = W * 3
    prev = bytes(stride)
    for y in range(H):
        row = bytes(cv.buf[y * stride:(y + 1) * stride])
        sub = bytearray(stride)
        for i in range(stride):
            left = row[i - 3] if i >= 3 else 0
            sub[i] = (row[i] - left) & 0xFF
        up = bytearray(stride)
        for i in range(stride):
            up[i] = (row[i] - prev[i]) & 0xFF
        if _filter_score(bytes(sub)) <= _filter_score(bytes(up)):
            raw.append(1)
            raw.extend(sub)
        else:
            raw.append(2)
            raw.extend(up)
        prev = row
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", comp) + chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    cv = build()
    data = encode_png(cv)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    print("wrote", path, len(data), "bytes")


if __name__ == "__main__":
    main()
