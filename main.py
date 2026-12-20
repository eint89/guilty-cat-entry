#!/usr/bin/env python3
"""Caught red-handed: a guilty cat beside a knocked-over coffee mug.
Pure stdlib. Renders 1024x1024 PNG to /output/entry.png (or argv[1]).
Bold flat vector-style shapes, 2x oversampling, deterministic.
"""
import math, os, struct, sys, zlib

W = H = 1024
SS = 2
IW, IH = W * SS, H * SS
buf = bytearray(IW * IH * 3)

def C(hexs):
    return (int(hexs[1:3], 16), int(hexs[3:5], 16), int(hexs[5:7], 16))

# palette
CREAM   = C("#f7e8c9"); WALL = C("#f3dfba"); TILE = C("#7fb5a8"); TILE2 = C("#6aa394")
WOOD    = C("#b06a35"); WOOD2 = C("#96552a"); WOOD3 = C("#c9834a")
INK     = C("#2b1a12"); ORANGE = C("#f08a24"); ORANGE2 = C("#d96f12"); ORANGE3 = C("#ffb04a")
BELLY   = C("#fff3dd"); PINK = C("#ff8fab"); NOSE = C("#e75480")
RED     = C("#d92b2b"); RED2 = C("#b31b1b"); WHITE = C("#ffffff")
COFFEE  = C("#4a2410"); COFFEE2 = C("#6b3a1c"); COFFEE3 = C("#8a5a30")
GOLD    = C("#f5c542"); TEAL = C("#1f6f63"); BROWN = C("#3a2113")

def _span(y, x0, x1, col):
    if y < 0 or y >= IH: return
    x0 = max(0, int(x0)); x1 = min(IW - 1, int(x1))
    if x1 < x0: return
    r, g, b = col
    base = (y * IW + x0) * 3
    n = x1 - x0 + 1
    buf[base:base + n * 3] = bytes((r, g, b)) * n

def rect(x, y, w, h, col):
    for yy in range(int(y * SS), int((y + h) * SS)):
        _span(yy, x * SS, (x + w) * SS - 1, col)

def ellipse(cx, cy, rx, ry, col, rot=0.0):
    if rot == 0.0:
        for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            dy = (yy / SS - cy) / ry
            if abs(dy) > 1: continue
            dx = rx * math.sqrt(1 - dy * dy)
            _span(yy, (cx - dx) * SS, (cx + dx) * SS, col)
    else:
        # rotated ellipse via polygon approximation
        pts = []
        ca, sa = math.cos(rot), math.sin(rot)
        for i in range(72):
            t = 2 * math.pi * i / 72
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
        poly(pts, col)

def circle(cx, cy, r, col):
    ellipse(cx, cy, r, r, col)

def poly(pts, col):
    ys = [p[1] for p in pts]
    y0, y1 = int(min(ys) * SS), int(max(ys) * SS)
    n = len(pts)
    for yy in range(y0, y1 + 1):
        y = yy / SS
        xs = []
        for i in range(n):
            x1, yy1 = pts[i]; x2, yy2 = pts[(i + 1) % n]
            if (yy1 <= y < yy2) or (yy2 <= y < yy1):
                xs.append(x1 + (y - yy1) * (x2 - x1) / (yy2 - yy1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(yy, xs[i] * SS, xs[i + 1] * SS, col)

def line(x1, y1, x2, y2, w, col):
    d = math.hypot(x2 - x1, y2 - y1)
    steps = max(2, int(d / max(1.0, w * 0.35)))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, col)

def arc(cx, cy, rx, ry, a0, a1, w, col):
    steps = max(8, int(abs(a1 - a0) * max(rx, ry) / max(1.0, w * 0.35)))
    px = py = None
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        x, y = cx + rx * math.cos(t), cy + ry * math.sin(t)
        if px is not None:
            line(px, py, x, y, w, col)
        px, py = x, y

def outline_ellipse(cx, cy, rx, ry, w, col, rot=0.0):
    if rot == 0.0:
        arc(cx, cy, rx, ry, 0, 2 * math.pi, w, col)
    else:
        ca, sa = math.cos(rot), math.sin(rot)
        px = py = None
        for i in range(73):
            t = 2 * math.pi * i / 72
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            x, y = cx + ex * ca - ey * sa, cy + ex * sa + ey * ca
            if px is not None: line(px, py, x, y, w, col)
            px, py = x, y

def blob(cx, cy, rx, ry, wobble, seed, col):
    pts = []
    for i in range(64):
        t = 2 * math.pi * i / 64
        k = 1 + wobble * math.sin(3 * t + seed) + wobble * 0.6 * math.sin(5 * t + seed * 2)
        pts.append((cx + rx * k * math.cos(t), cy + ry * k * math.sin(t)))
    poly(pts, col)

def paw_print(cx, cy, s, ang, col):
    ca, sa = math.cos(ang), math.sin(ang)
    def rot(dx, dy):
        return (cx + dx * ca - dy * sa, cy + dx * sa + dy * ca)
    x, y = rot(0, 6 * s); ellipse(x, y, 15 * s, 12 * s, col, rot=ang)
    for dx, dy in ((-17, -8), (-6, -15), (6, -15), (17, -8)):
        x, y = rot(dx * s, dy * s); ellipse(x, y, 6.5 * s, 8.5 * s, col, rot=ang)

# ---- tiny 5x7 bitmap font (only glyphs we need, bold by double-stamp) ----
FONT = {
 'A':["01110","10001","10001","11111","10001","10001","10001"],
 'C':["01110","10001","10000","10000","10000","10001","01110"],
 'E':["11111","10000","10000","11110","10000","10000","11111"],
 'H':["10001","10001","10001","11111","10001","10001","10001"],
 'I':["01110","00100","00100","00100","00100","00100","01110"],
 'M':["10001","11011","10101","10101","10001","10001","10001"],
 'N':["10001","11001","10101","10011","10001","10001","10001"],
 'O':["01110","10001","10001","10001","10001","10001","01110"],
 'R':["11110","10001","10001","11110","10100","10010","10001"],
 'S':["01111","10000","10000","01110","00001","00001","11110"],
 'T':["11111","00100","00100","00100","00100","00100","00100"],
 'W':["10001","10001","10001","10101","10101","11011","10001"],
 ' ':["00000"]*7,
 '.':["00000","00000","00000","00000","00000","01100","01100"],
 ',':["00000","00000","00000","00000","01100","00100","01000"],
 '?':["01110","10001","00001","00010","00100","00000","00100"],
 '!':["00100","00100","00100","00100","00100","00000","00100"],
}
def text(s, cx, y, scale, col):
    cw = 6 * scale
    x = cx - cw * len(s) / 2
    for ch in s:
        g = FONT[ch]
        for r in range(7):
            for c in range(5):
                if g[r][c] == '1':
                    rect(x + c * scale, y + r * scale, scale + scale * 0.45, scale + scale * 0.45, col)
        x += cw

def draw():
    # ---- backdrop: warm kitchen wall + teal tile band + wooden table ----
    rect(0, 0, 1024, 1024, WALL)
    rect(0, 150, 1024, 330, TILE)
    for i in range(9):  # tile grout
        rect(i * 128, 150, 5, 330, TILE2)
    rect(0, 150, 1024, 5, TILE2); rect(0, 312, 1024, 5, TILE2); rect(0, 475, 1024, 5, TILE2)
    rect(0, 700, 1024, 324, WOOD)
    rect(0, 700, 1024, 14, WOOD3)
    for yy, cc in ((790, WOOD2), (880, WOOD2), (962, WOOD2)):
        rect(0, yy, 1024, 6, cc)
    for x in (90, 330, 620, 880):
        ellipse(x, 845, 46, 9, WOOD2)
    # window light patch, top right
    poly([(700, 150), (1024, 150), (1024, 480), (820, 480)], C("#8fc4b6"))

    # ---- coffee spill FIRST (under mug, over table) ----
    blob(820, 905, 195, 72, 0.16, 1.7, COFFEE)
    blob(820, 898, 172, 60, 0.16, 1.7, COFFEE2)
    blob(770, 888, 90, 26, 0.2, 4.0, COFFEE3)
    blob(645, 952, 80, 30, 0.22, 0.6, COFFEE)
    blob(645, 946, 64, 23, 0.22, 0.6, COFFEE2)
    # drips off table front edge
    for x, ln in ((880, 70), (950, 46), (700, 38)):
        line(x, 960, x, 960 + ln, 16, COFFEE)
        circle(x, 962 + ln, 11, COFFEE)
    # splash droplets
    for x, y, r in ((640, 845, 12), (610, 875, 9), (985, 820, 13), (955, 790, 9),
                    (690, 800, 8), (1010, 880, 10), (600, 915, 8)):
        circle(x, y, r, COFFEE)
    # paw-print trail: spill -> cat (the evidence!)
    paw_print(588, 968, 1.0, -0.5, COFFEE)
    paw_print(612, 888, 0.95, -0.9, COFFEE)
    paw_print(560, 922, 0.85, -0.3, COFFEE)

    # ---- overturned saucer + spoon (left of spill) ----
    ellipse(638, 728, 62, 17, INK)
    ellipse(638, 724, 58, 15, WHITE)
    ellipse(638, 722, 36, 9, C("#d8d0be"))

    # ---- CAT (huge, centre-left) ----
    # tail curling around, striped, tip twitching up
    arc(215, 790, 150, 95, math.pi * 0.95, math.pi * 1.95, 52, ORANGE)
    arc(215, 790, 150, 95, math.pi * 0.95, math.pi * 1.95, 52, ORANGE)
    for a in (1.15, 1.4, 1.65):
        x = 215 + 150 * math.cos(math.pi * a); y = 790 + 95 * math.sin(math.pi * a)
        circle(x, y, 27, ORANGE2)
    circle(88, 700, 34, ORANGE3)
    # body
    ellipse(385, 745, 235, 215, INK)
    ellipse(385, 738, 228, 208, ORANGE)
    ellipse(385, 800, 140, 140, BELLY)
    # body stripes
    for x, y, a in ((205, 700, 0.5), (195, 770, 0.2), (565, 705, -0.5), (575, 775, -0.2)):
        line(x - 34 * math.cos(a), y - 34 * math.sin(a), x + 34 * math.cos(a), y + 34 * math.sin(a), 20, ORANGE2)
    # coffee paw-print stain on the chest (smoking gun)
    paw_print(430, 735, 1.25, 0.35, COFFEE)
    # hind paws on table
    ellipse(250, 940, 82, 40, INK); ellipse(250, 934, 76, 36, ORANGE)
    ellipse(520, 940, 82, 40, INK); ellipse(520, 934, 76, 36, ORANGE)
    for x in (222, 252, 282, 492, 522, 552):
        line(x, 912, x, 940, 7, ORANGE2)
    # front leg down (left) with coffee-dipped paw
    line(300, 800, 285, 905, 74, INK); line(300, 800, 285, 905, 64, ORANGE)
    ellipse(285, 922, 52, 34, INK); ellipse(285, 917, 47, 30, ORANGE3)
    ellipse(272, 934, 30, 15, COFFEE)
    # RAISED paw: "who, me?" (right arm up beside face)
    line(520, 760, 640, 620, 78, INK); line(520, 760, 640, 620, 68, ORANGE)
    circle(662, 592, 62, INK); circle(662, 592, 56, ORANGE3)
    ellipse(662, 606, 26, 20, PINK)
    for dx, dy in ((-34, -26), (-12, -38), (12, -38), (34, -26)):
        ellipse(662 + dx, 592 + dy, 11, 14, PINK)
    # coffee smear on raised paw
    blob(636, 622, 20, 13, 0.3, 2.0, COFFEE)

    # ears: flattened sideways = guilty
    poly([(225, 318), (72, 398), (170, 470)], INK)
    poly([(230, 336), (104, 398), (178, 454)], ORANGE)
    poly([(220, 362), (138, 398), (188, 440)], PINK)
    poly([(535, 318), (688, 394), (592, 472)], INK)
    poly([(530, 336), (656, 396), (584, 456)], ORANGE)
    poly([(540, 362), (622, 396), (574, 442)], PINK)
    # head
    ellipse(380, 470, 245, 222, INK)
    ellipse(380, 463, 238, 215, ORANGE)
    # forehead stripes
    for x in (310, 380, 450):
        line(x, 262, x + (x - 380) * 0.18, 330, 22, ORANGE2)
    # cheek stripes
    for sx in (-1, 1):
        line(380 + sx * 205, 500, 380 + sx * 150, 512, 18, ORANGE2)
        line(380 + sx * 198, 552, 380 + sx * 148, 548, 18, ORANGE2)
    # muzzle
    ellipse(380, 575, 128, 88, BELLY)
    # EYES: huge, pupils slid far LEFT, away from the mug (right)
    for cx in (282, 478):
        ellipse(cx, 452, 74, 84, INK)
        ellipse(cx, 452, 68, 78, WHITE)
        ellipse(cx - 38, 446, 30, 46, INK)          # pupil hugging left edge
        circle(cx - 48, 424, 11, WHITE)
        circle(cx - 30, 470, 6, WHITE)
        # heavy guilty upper lid line
        arc(cx, 446, 70, 80, math.pi * 1.08, math.pi * 1.92, 13, INK)
    # raised innocent brows, tilted
    line(218, 366, 340, 328, 16, INK)
    line(542, 366, 420, 328, 16, INK)
    # nose + tiny forced innocent smile, offset, with one fang of shame
    poly([(356, 548), (404, 548), (380, 576)], NOSE)
    line(380, 576, 380, 588, 8, INK)
    # wide forced grin: gritted teeth, corners pulled up too hard
    poly([(296, 594), (464, 594), (448, 642), (312, 642)], INK)
    poly([(305, 601), (455, 601), (442, 635), (318, 635)], WHITE)
    line(304, 618, 456, 618, 6, INK)
    for tx in (343, 380, 417):
        line(tx, 603, tx, 633, 6, INK)
    line(288, 586, 305, 601, 10, INK); line(472, 586, 455, 601, 10, INK)
    # blush / sweat
    ellipse(215, 560, 34, 18, PINK); ellipse(548, 560, 34, 18, PINK)
    poly([(618, 380), (596, 428), (640, 428)], C("#7fd4f7"))
    circle(618, 428, 22, C("#7fd4f7"))
    circle(610, 420, 7, WHITE)
    # whiskers (drooping)
    for sx in (-1, 1):
        for dy, droop in ((-14, 6), (8, 22), (30, 40)):
            line(380 + sx * 105, 565 + dy, 380 + sx * 265, 548 + dy + droop, 7, INK)
    # tilted halo of innocence
    outline_ellipse(380, 205, 105, 30, 17, GOLD, rot=-0.16)
    outline_ellipse(380, 205, 105, 30, 7, C("#ffe08a"), rot=-0.16)

    # ---- KNOCKED-OVER MUG (right foreground, on its side) ----
    # handle behind
    arc(762, 688, 42, 52, math.pi * 1.0, math.pi * 2.0, 30, INK)
    arc(762, 688, 42, 52, math.pi * 1.0, math.pi * 2.0, 19, RED2)
    # body: tapered cylinder lying down, mouth to the right
    poly([(700, 668), (905, 700), (905, 838), (700, 862)], INK)
    poly([(706, 678), (898, 708), (898, 830), (706, 852)], RED)
    # base ellipse (left end)
    ellipse(706, 765, 30, 88, INK)
    ellipse(708, 765, 24, 82, RED2)
    ellipse(712, 765, 13, 62, RED)
    # mouth ellipse (right end) with coffee inside + drip lip
    ellipse(900, 769, 42, 66, INK)
    ellipse(900, 769, 36, 60, WHITE)
    ellipse(902, 778, 28, 50, COFFEE)
    ellipse(895, 752, 14, 22, COFFEE3)
    # stripe + paw logo on mug
    poly([(760, 690), (800, 695), (800, 845), (760, 850)], WHITE)
    paw_print(828, 770, 0.95, 0.2, WHITE)
    # coffee pouring lip stream to puddle
    poly([(918, 812), (946, 812), (960, 905), (925, 905)], COFFEE)
    circle(942, 905, 20, COFFEE)
    # steam curls still rising from spill (fresh!)
    for x in (775, 860):
        pts = [(x + 20 * math.sin(i / 9 * math.pi * 1.6), 655 - i * 11) for i in range(10)]
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            line(x1, y1, x2, y2, 10, C("#ffffff"))

    # ---- caption banner ----
    rect(0, 0, 1024, 128, BROWN)
    rect(0, 128, 1024, 8, GOLD)
    text("I WAS NOWHERE NEAR IT.", 512, 36, 7, WHITE)

def save(path):
    # downsample 2x (box filter) then PNG-encode, stdlib only
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        r0 = (2 * y) * IW * 3; r1 = (2 * y + 1) * IW * 3
        for x in range(W):
            i0 = r0 + 6 * x; i1 = r1 + 6 * x
            raw.append((buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2)
            raw.append((buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2)
            raw.append((buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2)
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    d = os.path.dirname(path)
    if d: os.makedirs(d, exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)

if __name__ == "__main__":
    draw()
    save(sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png")
