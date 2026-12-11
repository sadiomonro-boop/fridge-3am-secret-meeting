#!/usr/bin/env python3
"""The Fridge at 3 A.M. -- one deterministic cartoon, drawn from scratch.

Scene (one joke, no words): inside a dark fridge, a stern milk carton
interrogates a giant pink cake with a flashlight. A wedge is missing
from the cake, its cut faces are sponge-coloured, and a crumb trail
leads from the cake to a frosting-smeared fork it failed to hide.

Pure standard library, offline, no assets. Writes exactly one PNG to
/output/entry.png (1024x1024, well under the 1 MiB gate).
"""

import math
import os
import struct
import zlib

W = H = 1024
OUT = "/output/entry.png"

# Palette: cold fridge blues against warm bulb / flashlight light.
BG = (5, 9, 20)
FRAME = (199, 214, 228)
FRAME_SHADE = (143, 166, 188)
GASKET = (38, 54, 76)
WALL = (10, 24, 48)
WALL_LINE = (18, 38, 68)
SHELF = (178, 198, 218)
SHELF_EDGE = (96, 122, 152)
JAR = (26, 46, 78)
JAR_LID = (16, 30, 56)
BULB = (255, 244, 205)
MILK = (242, 246, 250)
MILK_SHADE = (205, 219, 232)
MILK_BLUE = (108, 158, 209)
INK = (14, 20, 34)
CAKE = (244, 143, 177)
CAKE_TOP = (252, 183, 205)
CAKE_SHADE = (222, 110, 152)
SPONGE = (250, 222, 160)
SPONGE_TOP = (253, 234, 188)
JAM = (198, 62, 110)
CHERRY = (214, 40, 64)
PLATE = (236, 242, 248)
BEAM = (255, 226, 140)
SWEAT = (140, 205, 245)
CRUMB = (232, 190, 120)
STEEL = (190, 202, 216)
DRAWER = (22, 44, 76)
VEG = (28, 62, 58)
CARROT = (110, 66, 40)

buf = bytearray(W * H * 3)


def put(x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i:i + 3] = bytes(color)


def blend(x, y, color, alpha):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        a = alpha / 255.0
        buf[i] = int(buf[i] * (1 - a) + color[0] * a)
        buf[i + 1] = int(buf[i + 1] * (1 - a) + color[1] * a)
        buf[i + 2] = int(buf[i + 2] * (1 - a) + color[2] * a)


def rect(x0, y0, x1, y1, color):
    x0, x1 = max(0, x0), min(W - 1, x1)
    row = bytes(color) * (x1 - x0 + 1)
    for y in range(max(0, y0), min(H - 1, y1) + 1):
        i = (y * W + x0) * 3
        buf[i:i + len(row)] = row


def rounded(x0, y0, x1, y1, r, color):
    rect(x0 + r, y0, x1 - r, y1, color)
    rect(x0, y0 + r, x1, y1 - r, color)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        ellipse(cx, cy, r, r, color)


def ellipse(cx, cy, rx, ry, color):
    for y in range(cy - ry, cy + ry + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = int(rx * math.sqrt(1 - t * t))
        rect(cx - dx, y, cx + dx, y, color)


def ellipse_blend(cx, cy, rx, ry, color, alpha):
    for y in range(cy - ry, cy + ry + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = int(rx * math.sqrt(1 - t * t))
        for x in range(cx - dx, cx + dx + 1):
            blend(x, y, color, alpha)


def polygon(points, color, alpha=None):
    ys = [p[1] for p in points]
    for y in range(min(ys), max(ys) + 1):
        nodes = []
        for i in range(len(points)):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % len(points)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for x in range(int(nodes[i]), int(nodes[i + 1]) + 1):
                if alpha is None:
                    put(x, y, color)
                else:
                    blend(x, y, color, alpha)


def thick_line(x0, y0, x1, y1, width, color):
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    r = width // 2
    for s in range(steps + 1):
        x = x0 + (x1 - x0) * s // steps
        y = y0 + (y1 - y0) * s // steps
        ellipse(x, y, r, r, color)


def glow(cx, cy, radius, color, strength):
    # Quantised radial falloff: deliberate light, small PNG.
    for y in range(cy - radius, cy + radius + 1):
        for x in range(cx - radius, cx + radius + 1):
            d = math.hypot(x - cx, y - cy) / radius
            if d < 1:
                a = int(strength * (1 - d) ** 2)
                a = (a // 4) * 4
                if a:
                    blend(x, y, color, a)


def fridge_shell():
    rect(0, 0, W - 1, H - 1, BG)
    # Open door frame + rubber gasket: unmistakably a fridge interior.
    rounded(24, 24, 999, 999, 42, FRAME)
    rounded(24, 24, 999, 120, 42, FRAME_SHADE)
    rounded(52, 52, 971, 971, 34, GASKET)
    rounded(76, 76, 947, 947, 26, WALL)
    # Gasket ridges.
    for inset in (60, 68):
        rounded(inset, inset, 1023 - inset, 1023 - inset, 30, (52, 72, 98))
        rounded(inset + 5, inset + 5, 1018 - inset, 1018 - inset, 28, GASKET)
    rounded(76, 76, 947, 947, 26, WALL)
    # Hinges on the left, handle shadow on the right.
    rect(18, 210, 44, 300, FRAME_SHADE)
    rect(18, 720, 44, 810, FRAME_SHADE)
    rounded(958, 380, 984, 640, 12, FRAME_SHADE)
    # Back-wall panel seams, kept faint.
    for x in (300, 512, 724):
        rect(x, 90, x + 4, 940, WALL_LINE)


def top_shelf_and_bulb():
    glow(512, 168, 360, (255, 214, 130), 118)
    # Sleepy jars on the top shelf, silhouettes only.
    for x, w, h in ((742, 84, 118), (850, 76, 92)):
        rounded(x, 262 - h, x + w, 262, 14, JAR)
        rect(x - 4, 262 - h - 16, x + w + 4, 262 - h, JAR_LID)
    rect(84, 262, 940, 276, SHELF)
    rect(84, 276, 940, 286, SHELF_EDGE)
    # The fridge bulb.
    rect(488, 92, 536, 128, INK)
    ellipse(512, 168, 42, 42, BULB)
    ellipse(512, 168, 24, 24, (255, 252, 238))


def clock_three():
    ellipse(178, 168, 60, 60, INK)
    ellipse(178, 168, 52, 52, (238, 244, 250))
    thick_line(178, 168, 178, 128, 9, INK)   # hour hand up-ish
    thick_line(178, 168, 214, 168, 9, INK)   # minute hand: 3:00
    ellipse(178, 168, 7, 7, INK)


def milk_carton():
    # Body and gable.
    rounded(128, 408, 322, 812, 18, MILK)
    rect(292, 408, 322, 812, MILK_SHADE)
    polygon([(128, 420), (168, 330), (282, 330), (322, 420)], MILK_BLUE)
    polygon([(282, 330), (322, 420), (292, 420), (262, 330)], (84, 132, 184))
    rect(196, 306, 254, 334, MILK_BLUE)
    rect(128, 742, 322, 770, MILK_BLUE)
    # Stern interrogator face.
    thick_line(158, 512, 206, 530, 11, INK)
    thick_line(292, 512, 244, 530, 11, INK)
    ellipse(184, 562, 20, 22, (255, 255, 255))
    ellipse(266, 562, 20, 22, (255, 255, 255))
    ellipse(190, 564, 9, 10, INK)
    ellipse(260, 564, 9, 10, INK)
    rect(196, 618, 254, 626, INK)
    # Arm reaching out with the flashlight.
    thick_line(318, 640, 378, 606, 34, MILK_SHADE)
    thick_line(318, 640, 378, 606, 24, MILK)
    rounded(362, 580, 424, 632, 10, INK)
    ellipse(424, 606, 12, 26, BULB)


def flashlight_beam():
    polygon([(430, 588), (716, 500), (716, 756), (430, 626)], BEAM, alpha=96)
    polygon([(430, 596), (700, 540), (700, 700), (430, 618)], BEAM, alpha=68)


def guilty_cake():
    # Plate first, then the huge cake body.
    ellipse(648, 818, 308, 36, PLATE)
    ellipse(648, 810, 308, 32, (214, 228, 240))
    rect(402, 500, 894, 802, CAKE)
    rect(402, 760, 894, 802, CAKE_SHADE)
    ellipse(648, 500, 246, 64, CAKE_TOP)
    # Missing wedge: sponge-coloured cut faces, never a black void.
    polygon([(648, 500), (894, 532), (700, 452)], SPONGE_TOP)
    polygon([(700, 452), (894, 532), (894, 802), (700, 802)], SPONGE)
    for y in (576, 656, 736):  # jam layers inside the cut
        polygon([(700, y), (894, y + 22), (894, y + 40), (700, y + 18)], JAM)
    rect(694, 452, 706, 802, CAKE_SHADE)
    # Frosting drips on the untouched side.
    for x, ln in ((452, 54), (512, 78), (576, 46), (632, 64)):
        rounded(x, 486, x + 30, 486 + ln, 15, CAKE_TOP)
    # Cherry, still on duty.
    thick_line(524, 438, 552, 404, 7, (52, 120, 70))
    ellipse(518, 452, 27, 27, CHERRY)
    ellipse(508, 442, 8, 8, (255, 170, 180))
def guilty_face():
    # Guilty face, eyes sliding toward the evidence (drawn over the beam).
    ellipse(528, 648, 24, 27, (255, 255, 255))
    ellipse(612, 648, 24, 27, (255, 255, 255))
    ellipse(540, 650, 11, 12, INK)
    ellipse(624, 650, 11, 12, INK)
    ellipse(572, 712, 15, 19, INK)
    # Sweat drop and a frosting smear it forgot to wipe.
    polygon([(470, 560), (448, 606), (492, 606)], SWEAT)
    ellipse(470, 604, 22, 18, SWEAT)
    ellipse(648, 700, 20, 12, CAKE_TOP)


def evidence():
    # Crumb trail from the cut wedge across the shelf...
    crumbs = [(716, 828, 11), (758, 842, 9), (798, 830, 12),
              (834, 848, 8), (664, 840, 8), (624, 828, 7)]
    for x, y, r in crumbs:
        ellipse(x, y, r, r - 3, CRUMB)
    # ...to the fork it tried to hide at the shelf edge, tines frosted.
    thick_line(852, 858, 952, 908, 20, STEEL)
    for dy in (-26, -9, 9, 26):
        thick_line(852, 858 + dy // 2, 796, 836 + dy, 9, STEEL)
    ellipse(818, 844, 26, 17, CAKE)
    ellipse(848, 856, 18, 13, CAKE_TOP)


def main_shelf_and_drawer():
    rect(84, 812, 940, 830, SHELF)
    rect(84, 830, 940, 840, SHELF_EDGE)
    # Crisper drawer fills the bottom: no dead space.
    rounded(112, 856, 912, 934, 16, DRAWER)
    ellipse(250, 912, 74, 30, VEG)
    ellipse(760, 914, 88, 30, VEG)
    polygon([(470, 934), (512, 878), (540, 934)], CARROT)
    rounded(432, 866, 592, 882, 8, SHELF_EDGE)


def render():
    fridge_shell()
    top_shelf_and_bulb()
    clock_three()
    main_shelf_and_drawer()
    guilty_cake()
    flashlight_beam()
    guilty_face()
    milk_carton()
    evidence()
    # Re-light the cake face where the beam lands.
    ellipse_blend(700, 620, 90, 130, BEAM, 46)


def write_png(path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += buf[y * stride:(y + 1) * stride]

    def chunk(kind, data):
        c = struct.pack(">I", len(data)) + kind + data
        return c + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(png)


if __name__ == "__main__":
    render()
    write_png(OUT)
