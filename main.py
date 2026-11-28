#!/usr/bin/env python3
"""THE WORLD IN ONE DAY - Friday 27 November 2026.

Draws one 1024x1024 truecolor PNG summing up the day's world news and
writes it to $MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png).
Python 3.13 standard library only. Deterministic: two runs, same bytes.
"""
import os
import struct
import zlib

W = 1024
H = 1024

# ---------------------------------------------------------------- canvas
PX = bytearray(W * H * 3)


def put(x, y, rgb):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        PX[i] = rgb[0]
        PX[i + 1] = rgb[1]
        PX[i + 2] = rgb[2]


def get(x, y):
    i = (y * W + x) * 3
    return PX[i], PX[i + 1], PX[i + 2]


def rect(x, y, w, h, rgb):
    for yy in range(y, y + h):
        if 0 <= yy < H:
            base = (yy * W) * 3
            for xx in range(max(0, x), min(W, x + w)):
                i = base + xx * 3
                PX[i] = rgb[0]
                PX[i + 1] = rgb[1]
                PX[i + 2] = rgb[2]


def grad(x, y, w, h, top, bot, vertical=True):
    for k in range(h if vertical else w):
        t = k / max(1, (h - 1) if vertical else (w - 1))
        c = tuple(int(top[c] + (bot[c] - top[c]) * t) for c in range(3))
        if vertical:
            rect(x, y + k, w, 1, c)
        else:
            rect(x + k, y, 1, h, c)


def line(x0, y0, x1, y1, rgb, thick=1):
    dx = x1 - x0
    dy = y1 - y0
    steps = max(abs(dx), abs(dy), 1)
    for s in range(steps + 1):
        x = x0 + dx * s // steps
        y = y0 + dy * s // steps
        for ox in range(thick):
            for oy in range(thick):
                put(x + ox, y + oy, rgb)


def disc(cx, cy, r, rgb):
    for yy in range(cy - r, cy + r + 1):
        for xx in range(cx - r, cx + r + 1):
            if (xx - cx) * (xx - cx) + (yy - cy) * (yy - cy) <= r * r:
                put(xx, yy, rgb)


def ring(cx, cy, r, rgb, thick=2):
    for yy in range(cy - r - thick, cy + r + thick + 1):
        for xx in range(cx - r - thick, cx + r + thick + 1):
            d = ((xx - cx) ** 2 + (yy - cy) ** 2) ** 0.5
            if r - thick <= d <= r:
                put(xx, yy, rgb)


def poly(points, rgb):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    for yy in range(min(ys), max(ys) + 1):
        nodes = []
        n = len(points)
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if (y0 <= yy < y1) or (y1 <= yy < y0):
                nodes.append(int(x0 + (yy - y0) * (x1 - x0) / (y1 - y0)))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for xx in range(nodes[i], nodes[i + 1] + 1):
                put(xx, yy, rgb)


def grain(x, y, w, h, seed, amp=4):
    s = seed
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            s = (s * 1103515245 + 12345) & 0x7FFFFFFF
            d = (s >> 8) % (2 * amp + 1) - amp
            if d:
                r, g, b = get(xx, yy)
                put(xx, yy, (max(0, min(255, r + d)),
                             max(0, min(255, g + d)),
                             max(0, min(255, b + d))))


# ------------------------------------------------------------------ font
# 5x7 bitmap font, each glyph is 7 rows of 5 bits, drawn fresh for this entry.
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
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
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
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "+": ("00000", "00100", "00100", "01110", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "*": ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
    '"': ("01010", "01010", "01010", "00000", "00000", "00000", "00000"),
}


def text(x, y, s, rgb, scale=2, spacing=1):
    cx = x
    for ch in s.upper():
        g = FONT.get(ch, FONT[" "])
        for row in range(7):
            bits = g[row]
            for col in range(5):
                if bits[col] == "1":
                    rect(cx + col * scale, y + row * scale, scale, scale, rgb)
        cx += (5 + spacing) * scale
    return cx


def text_w(s, scale=2, spacing=1):
    return len(s) * (5 + spacing) * scale


def wrap(s, max_chars):
    words = s.split()
    lines = []
    cur = ""
    for wd in words:
        if len(cur) + (1 if cur else 0) + len(wd) <= max_chars:
            cur = cur + (" " if cur else "") + wd
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


def block(x, y, s, rgb, scale=2, max_chars=30, lh=None):
    if lh is None:
        lh = 8 * scale + 3
    for ln in wrap(s, max_chars):
        text(x, y, ln, rgb, scale)
        y += lh
    return y


# ---------------------------------------------------------------- colors
PAPER = (247, 242, 231)
INK = (24, 26, 38)
NAVY = (18, 32, 64)
RED = (178, 34, 44)
BLUE = (30, 84, 160)
SKY = (120, 178, 224)
SEA = (26, 92, 138)
SAND = (226, 205, 160)
GREEN = (34, 120, 70)
GOLD = (198, 148, 32)
GREY = (96, 100, 110)
LGREY = (214, 210, 198)
WHITE = (255, 255, 255)
BLACK = (10, 10, 12)

LABEL_COLORS = {
    "CON": (22, 110, 60),
    "PEN": (150, 96, 10),
    "CLM": (150, 44, 120),
    "REP": (30, 84, 160),
    "FOR": (110, 70, 170),
}


def chip(x, y, label):
    c = LABEL_COLORS[label]
    rect(x, y, 34, 15, c)
    text(x + 3, y + 1, label, WHITE, 1)
    return x + 40


# ---------------------------------------------------------------- scenes
def scene_ship(x, y, w, h, grain_seed):
    grad(x, y, w, h // 2, (250, 196, 110), (168, 205, 232), True)
    grad(x, y + h // 2, w, h - h // 2, (64, 140, 190), (16, 66, 110), True)
    disc(x + w - 52, y + 30, 17, (250, 214, 90))
    ring(x + w - 52, y + 30, 22, (250, 190, 80), 2)
    # distant tanker silhouette
    rect(x + 18, y + h // 2 - 16, 74, 8, (70, 84, 96))
    rect(x + 40, y + h // 2 - 24, 16, 8, (70, 84, 96))
    # main cargo ship, stern to the right where the smoke is
    sy = y + h // 2 + 26
    poly([(x + 60, sy), (x + w - 90, sy), (x + w - 130, sy + 34),
          (x + 96, sy + 34)], (30, 34, 44))
    rect(x + 60, sy - 6, w - 150, 7, RED)
    cols = [(196, 60, 50), (40, 110, 170), (40, 150, 90), (220, 160, 40),
            (120, 70, 160), (200, 110, 40)]
    for i, c in enumerate(cols):
        bx = x + 84 + i * 52
        rect(bx, sy - 34, 46, 26, c)
        rect(bx, sy - 34, 46, 4, tuple(max(0, v - 40) for v in c))
    rect(x + 84, sy - 58, 40, 24, WHITE)
    rect(x + 90, sy - 52, 28, 6, (90, 140, 190))
    rect(x + 108, sy - 74, 5, 18, (60, 60, 66))
    # smoke plume at the stern (right side)
    for i, (dx, dy, r) in enumerate([(0, -6, 13), (20, -20, 16),
                                     (42, -36, 19), (62, -50, 22),
                                     (80, -62, 24)]):
        disc(x + w - 108 + dx, sy - 8 + dy, r,
             (70 + i * 16, 70 + i * 16, 74 + i * 16))
    disc(x + w - 112, sy - 2, 8, (240, 130, 40))
    disc(x + w - 112, sy - 2, 4, (250, 200, 90))
    # jet overhead
    jx, jy = x + w - 210, y + 26
    poly([(jx, jy), (jx + 58, jy + 8), (jx + 12, jy + 14)], (44, 48, 58))
    poly([(jx + 10, jy + 2), (jx - 12, jy - 8), (jx + 16, jy + 8)],
         (44, 48, 58))
    line(jx - 30, jy + 12, jx - 4, jy + 9, WHITE, 2)
    # waves
    for i in range(26):
        wx = x + 12 + (i * 47) % (w - 30)
        wy = sy + 46 + (i * 29) % max(10, h - (sy - y) - 52)
        line(wx, wy, wx + 22, wy, (190, 224, 244), 2)
    grain(x, y, w, h, grain_seed, 3)


def scene_grain_ship(x, y, w, h):
    grad(x, y, w, h, (170, 208, 234), (30, 96, 146), True)
    sy = y + h - 26
    poly([(x + 14, sy), (x + w - 20, sy), (x + w - 40, sy + 12),
          (x + 30, sy + 12)], (36, 40, 50))
    rect(x + 30, sy - 20, w - 70, 18, (214, 170, 60))
    for i in range(5):
        line(x + 40 + i * 22, sy - 20, x + 46 + i * 22, sy - 34,
             (160, 120, 40), 2)
    rect(x + w - 52, sy - 34, 20, 14, WHITE)


def scene_storm(x, y, w, h):
    grad(x, y, w, h, (88, 96, 118), (52, 58, 74), True)
    for cx, cy in [(x + 34, y + 16), (x + 66, y + 12), (x + 98, y + 17)]:
        disc(cx, cy, 13, (60, 64, 80))
    poly([(x + 58, y + 22), (x + 48, y + 40), (x + 57, y + 40),
          (x + 50, y + 56), (x + 66, y + 34), (x + 58, y + 34)],
         (250, 205, 60))
    for i in range(6):
        line(x + 10 + i * 20, y + 34, x + 4 + i * 20, y + 48,
             (150, 190, 230), 2)
    rect(x + 12, y + h - 18, 26, 14, (30, 32, 40))
    poly([(x + 8, y + h - 18), (x + 25, y + h - 28), (x + 42, y + h - 18)],
         (120, 40, 40))
    rect(x + 70, y + h - 16, 22, 12, (24, 26, 34))
    poly([(x + 67, y + h - 16), (x + 81, y + h - 25), (x + 95, y + h - 16)],
         (40, 60, 110))


def scene_balloon(x, y, w, h):
    grad(x, y, w, h, (196, 220, 244), (240, 240, 235), True)
    disc(x + w // 2, y + 26, 20, (216, 60, 70))
    disc(x + w // 2 - 7, y + 20, 6, (240, 130, 140))
    line(x + w // 2 - 12, y + 42, x + w // 2 - 4, y + 54, INK, 1)
    line(x + w // 2 + 12, y + 42, x + w // 2 + 4, y + 54, INK, 1)
    rect(x + w // 2 - 6, y + 54, 12, 7, (140, 96, 40))
    rect(x + 6, y + h - 10, w - 12, 3, GREY)


def scene_health(x, y, w, h):
    grad(x, y, w, h, (226, 240, 228), (170, 205, 180), True)
    disc(x + w // 2, y + h // 2 - 2, 24, WHITE)
    ring(x + w // 2, y + h // 2 - 2, 24, GREEN, 3)
    rect(x + w // 2 - 5, y + h // 2 - 16, 10, 28, RED)
    rect(x + w // 2 - 14, y + h // 2 - 7, 28, 10, RED)


def scene_ballot(x, y, w, h):
    grad(x, y, w, h, (240, 226, 170), (214, 178, 96), True)
    rect(x + 22, y + 30, w - 44, 26, (250, 250, 248))
    rect(x + 22, y + 30, w - 44, 4, INK)
    poly([(x + 40, y + 6), (x + 74, y + 6), (x + 70, y + 30),
          (x + 44, y + 30)], WHITE)
    line(x + 48, y + 14, x + 58, y + 22, GREEN, 3)
    line(x + 58, y + 22, x + 68, y + 10, GREEN, 3)
    rect(x + 30, y + 38, 12, 8, RED)
    rect(x + 48, y + 38, 12, 8, GOLD)


def scene_chart(x, y, w, h):
    grad(x, y, w, h, (20, 30, 54), (34, 52, 88), True)
    for i in range(4):
        line(x + 8, y + 12 + i * 14, x + w - 8, y + 12 + i * 14,
             (70, 90, 130), 1)
    pts = [(x + 8, y + 48), (x + 30, y + 42), (x + 48, y + 46),
           (x + 66, y + 30), (x + 84, y + 32), (x + w - 10, y + 12)]
    for i in range(len(pts) - 1):
        line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
             (80, 230, 140), 3)
    disc(pts[-1][0], pts[-1][1], 3, (80, 230, 140))


def scene_satellite(x, y, w, h):
    grad(x, y, w, h, (10, 14, 34), (30, 40, 80), True)
    for i, (sx, sy) in enumerate([(14, 10), (40, 22), (70, 8), (96, 20),
                                  (24, 34), (86, 36), (56, 14)]):
        put(x + sx, y + sy, WHITE)
        put(x + sx + 1, y + sy, WHITE)
    rect(x + w // 2 - 8, y + 22, 16, 12, (200, 204, 214))
    rect(x + w // 2 - 34, y + 24, 22, 8, (60, 110, 200))
    rect(x + w // 2 + 12, y + 24, 22, 8, (60, 110, 200))
    for i in range(3):
        ring(x + w // 2, y + 44, 4 + i * 5, (120, 200, 250), 1)


SCENES = [
    ("BLACK SEA GRAIN SHIP", scene_grain_ship),
    ("US STORMS: POWER OUT", scene_storm),
    ("MACY PARADE MOVED", scene_balloon),
    ("CONGO EBOLA FIGHT", scene_health),
    ("SPAIN VOTES SUNDAY", scene_ballot),
    ("CHINA SHARES SOAR", scene_chart),
    ("1M SATELLITES OKAYED", scene_satellite),
]

# ---------------------------------------------------------------- stories
# (label, headline) - every headline is one line at scale 2 in a 500px column.
STORIES = [
    ("PEN", "KYIV OFFERS BLACK SEA GRAIN TRUCE"),
    ("CON", "EU: NO DEAL, UKRAINE LOAN ON HOLD"),
    ("CON", "RUSSIA STRIKES UKRAINE ENERGY GRID"),
    ("CLM", "LASER DOWNS JET DRONE, KYIV SAYS"),
    ("CON", "SPAIN VOTES SUNDAY, RIGHT LEADS"),
    ("CON", "EBOLA CONGO: 12,000 CASES, 5,900 DEAD"),
    ("CON", "US STORMS CUT POWER TO 100,000S"),
    ("CON", "KENYA CULT LEADER GUILTY, 123 DEAD"),
    ("CON", "GAZA STRIKES KILL 4 PALESTINIANS"),
    ("CON", "3 STATES CONDEMN HOUTHI ATTACKS"),
    ("CON", "KUWAIT DRONE STRIKE KILLS 2 ITALIANS"),
    ("CON", "BAGHDAD SEIZES KURDISH OIL, BORDERS"),
    ("CON", "US TARIFF PLAN DRAWS JAPAN PUSHBACK"),
    ("CON", "SHANGHAI +3.74 PCT, SHARES SOAR"),
    ("CON", "NORSE ATLANTIC BANKRUPT, FLIGHTS OFF"),
    ("CON", "AI SHARES REBOUND, SANDISK +16 PCT"),
    ("CON", "SPACEX WINS OK FOR 1M SATELLITES"),
    ("CON", "GERMANY OKAYS RECORD DEFENCE BUDGET"),
    ("CON", "ESTONIA TO SHUT RUSSIA CROSSINGS"),
    ("CON", "TAIWAN VOTE TESTS PRESIDENT LAI"),
    ("CON", "CANADA COURT UPHOLDS QUEBEC BAN"),
    ("CON", "NZ COALITION ONE SEAT SHORT"),
    ("REP", "EARTH ABOVE 2C FOR 7 STRAIGHT DAYS"),
    ("CON", "UN: HUNGER TO DEEPEN IN 16 HOTSPOTS"),
    ("CON", "8 MIGRANTS DEAD ON BOAT OFF CANARIES"),
    ("CON", "CAIRO FIRE: DRIVER HELD, 31 DEAD"),
    ("CON", "BANGLADESH: 400 GARMENT PLANTS SHUT"),
    ("CON", "LULA PICKS TRABUCO, FINANCE CHIEF"),
    ("CON", "MEXICO PROTESTS DEA CARTEL TIP LINES"),
    ("CON", "VENEZUELA TO REPEAL OPPOSITION BAN"),
    ("CON", "AUSTRALIA SETS 20 PCT GAS RESERVE"),
    ("CON", "TOKYO INFLATION 2.9 PCT IN NOV"),
    ("CON", "UK NET MIGRATION LOWEST SINCE 1997"),
    ("CON", "KIM CALLS FOR BIGGER NUCLEAR ARSENAL"),
    ("CON", "BOGOR MINE SEARCH ENDS, 13 DEAD"),
    ("CON", "BANGKOK OIL DEPOT BLAST INJURES 9"),
    ("CON", "SOUTH KOREA RAISES RATES TO 3.25 PCT"),
    ("CON", "TANKER CAPSIZES OFF IBIZA, 1 DEAD"),
    ("FOR", "BLACK FRIDAY: $13BN SPEND SEEN"),
]

# ---------------------------------------------------------------- layout
rect(0, 0, W, H, PAPER)
grain(0, 0, W, H, 987654, 2)

# masthead
rect(0, 0, W, 62, NAVY)
text(24, 10, "THE WORLD IN ONE DAY", WHITE, 4)
text(24, 44, "FRIDAY 27 NOVEMBER 2026", (250, 205, 90), 1)
r = "40 STORIES - 11 REGIONS - ONE IMAGE"
text(W - text_w(r, 1) - 24, 44, r, (200, 214, 240), 1)
rect(0, 62, W, 4, RED)

# hero
HY = 74
rect(14, HY, 636, 250, WHITE)
line(14, HY, 650, HY, INK, 2)
scene_ship(18, HY + 4, 628, 196, 4242)
text(18, HY + 208, "GULF OF OMAN - THE BLOCKADED STRAIT OF HORMUZ",
     NAVY, 2)
rect(664, HY, 346, 250, (255, 252, 244))
chip(678, HY + 10, "CON")
text(718, HY + 12, "LEAD STORY", RED, 1)
block(678, HY + 34, "US DISABLES 2ND SHIP BREACHING IRAN BLOCKADE",
      INK, 3, 17, 26)
rect(678, HY + 118, 318, 2, LGREY)
block(678, HY + 128,
      "PALAU-FLAG SHIP STOPPED AT SEA. US JET HIT ITS STERN AFTER "
      "WARNINGS. CREW UNHARMED. PROPULSION OUT - CENTCOM. "
      "IRAN: HORMUZ STAYS SHUT.",
      INK, 2, 27, 17)
text(678, HY + 234, "SOURCES: CBS - AL JAZEERA - PBS", GREY, 1)

# scenes strip
SY = 332
text(14, SY, "THE DAY IN PICTURES", NAVY, 2)
tile_w = (W - 28 - 6 * 8) // 7
for i, (cap, fn) in enumerate(SCENES):
    tx = 14 + i * (tile_w + 8)
    fn(tx, SY + 22, tile_w, 64)
    grain(tx, SY + 22, tile_w, 64, 777 + i * 131, 3)
    text(tx + 2, SY + 90, cap[:20], INK, 1)

# map strip
MY = 438
rect(14, MY, W - 28, 78, (16, 40, 74))
grain(14, MY, W - 28, 78, 31337, 3)
text(26, MY + 6, "WHERE IT HAPPENED", (250, 205, 90), 2)
# stylised continents as soft blobs
for cx, cy, r in [(210, 46, 15), (268, 60, 10), (352, 36, 12),
                  (392, 56, 14), (430, 42, 10), (520, 34, 11),
                  (560, 52, 14), (610, 62, 9), (700, 38, 11),
                  (760, 56, 12), (850, 42, 14), (905, 60, 10)]:
    disc(14 + cx, MY + cy, r, (52, 96, 140))
PINS = [("HORMUZ", 596, 40), ("BLACK SEA", 520, 26), ("KYIV", 496, 20),
        ("MADRID", 356, 30), ("CONGO", 420, 62), ("NEW YORK", 196, 30),
        ("SHANGHAI", 838, 36), ("BOGOR", 792, 66), ("BANGKOK", 806, 48)]
for name, px, py in PINS:
    disc(14 + px, MY + py, 4, (250, 120, 90))
    disc(14 + px, MY + py, 2, WHITE)
text(700, MY + 64, "PINS: 9 HOTSPOTS", (180, 200, 230), 1)
for name, px, py in [PINS[0], PINS[1]]:
    text(14 + px - 8, MY + py - 14, name, (220, 232, 250), 1)

# stories in two columns
TY = 524
text(14, TY, "THE DAY'S 40 STORIES - LABELLED AS REPORTED", NAVY, 2)
rect(14, TY + 20, W - 28, 2, NAVY)
col_x = [14, 518]
per_col = 20
row_h = 17
for idx, (label, head) in enumerate(STORIES):
    col = 0 if idx < per_col else 1
    row = idx % per_col
    x = col_x[col]
    y = TY + 28 + row * row_h
    if row % 2 == 0:
        rect(x, y - 1, 492, row_h, (255, 255, 255))
    chip(x + 2, y, label)
    text(x + 44, y + 1, head, INK, 2)

# bottom boxes
BY = 900
bh = H - BY - 10
rect(14, BY, 320, bh, WHITE)
rect(14, BY, 320, 2, NAVY)
text(24, BY + 8, "HOW TO READ THE LABELS", NAVY, 1)
block(24, BY + 24,
      "CON = CONFIRMED BY SOURCES. PEN = OFFER MADE, ANSWER PENDING. "
      "CLM = ONE SIDE'S CLAIM. REP = REPORTED, NOT YET CONFIRMED. "
      "FOR = FORECAST FOR THE DAY.", INK, 1, 50, 11)
rect(346, BY, 330, bh, (250, 244, 224))
rect(346, BY, 330, 2, GOLD)
text(356, BY + 8, "DATE CHECK - LEFT OUT ON PURPOSE", NAVY, 1)
block(356, BY + 24,
      "JAZAN REFINERY ATTACK WAS 26 NOV, NOT 27. ACEH FLOOD FIGURES "
      "ARE AS OF 25 NOV; ONLY THE BMKG RAIN WARNING COVERS 27 NOV. "
      "OLESHKY TRUCE TIMING UNVERIFIED.", INK, 1, 52, 11)
rect(688, BY, 322, bh, WHITE)
rect(688, BY, 322, 2, NAVY)
text(698, BY + 8, "THE DAY IN BRIEF", NAVY, 1)
block(698, BY + 24,
      "SHIPS AND STRAITS SET THE TONE: IRAN BLOCKADE, BLACK SEA "
      "GRAIN OFFER. EUROPE SPLIT ON UKRAINE MONEY. STORMS DARKENED "
      "THE US HOLIDAY. MARKETS ROSE ANYWAY.", INK, 1, 50, 11)

# ------------------------------------------------------------------- png
def chunk(tag, data):
    c = struct.pack(">I", len(data)) + tag + data
    c += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    return c


raw = bytearray()
for yy in range(H):
    row = PX[yy * W * 3:(yy + 1) * W * 3]
    prev = PX[(yy - 1) * W * 3:yy * W * 3] if yy else bytes(len(row))
    # try Sub and Up filters, keep the one with the smaller absolute sum
    sub = bytearray(len(row))
    up = bytearray(len(row))
    ssum = 0
    usum = 0
    for i, v in enumerate(row):
        left = row[i - 3] if i >= 3 else 0
        sv = (v - left) & 0xFF
        sub[i] = sv
        ssum += sv if sv < 128 else 256 - sv
        uv = (v - prev[i]) & 0xFF
        up[i] = uv
        usum += uv if uv < 128 else 256 - uv
    if ssum <= usum:
        raw.append(1)
        raw += sub
    else:
        raw.append(2)
        raw += up

png = b"\x89PNG\r\n\x1a\n"
png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
png += chunk(b"IEND", b"")

out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
os.makedirs(out_dir, exist_ok=True)
with open(os.path.join(out_dir, "entry.png"), "wb") as f:
    f.write(png)
print("wrote", os.path.join(out_dir, "entry.png"), len(png), "bytes")
