#!/usr/bin/env python3
"""The Fridge at 3 A.M. -- one image, drawn with the standard library only.

Candidate scenes considered (see build-log.md for the full list): the
leftovers' meeting, the milk on guard duty, the cake pretending it was
never touched, pickles playing poker, eggs asleep in their carton, cheese
sunbathing under the bulb, a ketchup DJ, carrot limbo, a yogurt spa, and
broccoli as a Christmas tree.  The chosen frame combines the three
clearest beats into one readable story: in the middle of the glowing
fridge the leftovers hold a secret meeting around a table (takeout-box
chairman, pizza slice, drumstick, pickle jar, egg), the milk carton
stands guard on the top shelf with a spoon spear, and beside it a cake
with a slice missing whistles innocently.  A wall clock reads 3:00 and
the crisper drawer sleeps below.  No caption carries the joke; the only
words are a MILK label, the clock, and one small "SHH!".

Rendering: everything is drawn as flat cartoon shapes into a pixel
buffer at 2x supersampling, box-downscaled for smooth edges, and encoded
as a PNG with zlib/struct.  Fully deterministic: same bytes every run.
"""
import math
import os
import struct
import sys
import zlib

W = H = 1024
SS = 2                      # supersampling factor
SW, SH = W * SS, H * SS
MAX_BYTES = 1_048_576

# palette
INK = (27, 34, 64)
NAVY = (11, 16, 38)
NAVY2 = (20, 28, 58)
CREAM = (255, 248, 230)
ICE = (219, 243, 252)
ICE2 = (178, 224, 242)
STEEL = (203, 216, 228)
STEEL_D = (140, 160, 182)
RED = (232, 72, 72)
PINK = (255, 150, 175)
ORANGE = (245, 146, 44)
YELLOW = (255, 205, 66)
GREEN = (74, 184, 96)
GREEN_D = (38, 130, 66)
BROWN = (150, 92, 48)
WHITE = (255, 255, 255)
BLACK = (20, 22, 34)

buf = bytearray(SW * SH * 3)


def _blend(x, y, color, alpha):
    i = (y * SW + x) * 3
    if alpha >= 255:
        buf[i], buf[i + 1], buf[i + 2] = color
    else:
        a = alpha / 255.0
        buf[i] = int(buf[i] * (1 - a) + color[0] * a)
        buf[i + 1] = int(buf[i + 1] * (1 - a) + color[1] * a)
        buf[i + 2] = int(buf[i + 2] * (1 - a) + color[2] * a)


def px(x, y, color, alpha=255):
    x, y = int(round(x * SS)), int(round(y * SS))
    if 0 <= x < SW and 0 <= y < SH:
        _blend(x, y, color, alpha)


def rect(x0, y0, x1, y1, color, alpha=255):
    xa, xb = max(0, int(x0 * SS)), min(SW, int(round(x1 * SS)))
    ya, yb = max(0, int(y0 * SS)), min(SH, int(round(y1 * SS)))
    if alpha >= 255:
        row = bytes(color) * (xb - xa)
        for y in range(ya, yb):
            i = (y * SW + xa) * 3
            buf[i:i + len(row)] = row
    else:
        for y in range(ya, yb):
            for x in range(xa, xb):
                _blend(x, y, color, alpha)


def ellipse(cx, cy, rx, ry, color, alpha=255):
    xa, xb = int((cx - rx) * SS), int((cx + rx) * SS) + 1
    ya, yb = int((cy - ry) * SS), int((cy + ry) * SS) + 1
    for y in range(max(0, ya), min(SH, yb)):
        dy = (y / SS - cy) / ry
        if abs(dy) >= 1:
            continue
        half = rx * math.sqrt(1 - dy * dy)
        x0 = max(0, int((cx - half) * SS))
        x1 = min(SW, int((cx + half) * SS) + 1)
        if alpha >= 255:
            row = bytes(color) * (x1 - x0)
            i = (y * SW + x0) * 3
            buf[i:i + len(row)] = row
        else:
            for x in range(x0, x1):
                _blend(x, y, color, alpha)


def circle(cx, cy, r, color, alpha=255):
    ellipse(cx, cy, r, r, color, alpha)


def rrect(x0, y0, x1, y1, r, color, alpha=255):
    rect(x0 + r, y0, x1 - r, y1, color, alpha)
    rect(x0, y0 + r, x1, y1 - r, color, alpha)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, color, alpha)


def polygon(points, color, alpha=255):
    ys = [p[1] for p in points]
    ya, yb = int(min(ys) * SS), int(max(ys) * SS) + 1
    n = len(points)
    for y in range(max(0, ya), min(SH, yb)):
        yy = y / SS
        nodes = []
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            x0 = max(0, int(nodes[i] * SS))
            x1 = min(SW, int(nodes[i + 1] * SS) + 1)
            if alpha >= 255:
                row = bytes(color) * (x1 - x0)
                j = (y * SW + x0) * 3
                buf[j:j + len(row)] = row
            else:
                for x in range(x0, x1):
                    _blend(x, y, color, alpha)


def line(x0, y0, x1, y1, width, color, alpha=255):
    dist = math.hypot(x1 - x0, y1 - y0)
    steps = max(1, int(dist * SS))
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, width / 2, color, alpha)


def polyline(points, width, color, alpha=255):
    for a, b in zip(points, points[1:]):
        line(a[0], a[1], b[0], b[1], width, color, alpha)


def outline_rect(x0, y0, x1, y1, width, color):
    polyline([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], width, color)


def outline_rrect(x0, y0, x1, y1, r, width, color):
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0),
                       (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for a in range(a0, a0 + 91, 10):
            pts.append((cx + r * math.cos(math.radians(a)),
                        cy + r * math.sin(math.radians(a))))
    pts.append(pts[0])
    polyline(pts, width, color)


def outline_ellipse(cx, cy, rx, ry, width, color, a0=0, a1=360):
    pts = [(cx + rx * math.cos(math.radians(a)),
            cy + ry * math.sin(math.radians(a)))
           for a in range(a0, a1 + 1, 4)]
    polyline(pts, width, color)


def eyes(cx, cy, gap, r=13, look=(0, 0), brow=0):
    """Two cartoon eyes; brow>0 draws stern angled brows."""
    for s in (-1, 1):
        ex = cx + s * gap
        ellipse(ex, cy, r, r * 1.18, WHITE)
        outline_ellipse(ex, cy, r, r * 1.18, 4, INK)
        circle(ex + look[0], cy + look[1], r * 0.45, BLACK)
        circle(ex + look[0] + 3, cy + look[1] - 4, r * 0.16, WHITE)
        if brow:
            line(ex - s * r, cy - r * 1.7, ex + s * r, cy - r * 1.7 + brow,
                 6, INK)


def mouth(cx, cy, w, kind="smile"):
    if kind == "smile":
        outline_ellipse(cx, cy - w * 0.35, w, w * 0.7, 5, INK, 15, 165)
    elif kind == "o":
        ellipse(cx, cy, w * 0.45, w * 0.6, INK)
    elif kind == "flat":
        line(cx - w, cy, cx + w, cy, 5, INK)
    elif kind == "whistle":
        circle(cx, cy, w * 0.5, WHITE)
        outline_ellipse(cx, cy, w * 0.5, w * 0.5, 4, INK)


# tiny 5x7 bitmap font, only the glyphs the picture needs
FONT = {
    "3": ["01110", "10001", "00001", "00110", "00001", "10001", "01110"],
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    ":": ["00000", "00110", "00110", "00000", "00110", "00110", "00000"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "!": ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    " ": ["00000"] * 7,
}


def text(x, y, s, scale, color):
    """Draw s with top-left at (x, y); each font pixel is scale x scale."""
    cx = x
    for ch in s:
        glyph = FONT[ch]
        for row_i, row in enumerate(glyph):
            for col_i, bit in enumerate(row):
                if bit == "1":
                    rect(cx + col_i * scale, y + row_i * scale,
                         cx + (col_i + 1) * scale, y + (row_i + 1) * scale,
                         color)
        cx += 6 * scale
    return cx - x - scale  # drawn width


def text_width(s, scale):
    return len(s) * 6 * scale - scale


# ---------------------------------------------------------------- scene
def draw():
    # night kitchen
    rect(0, 0, W, H, NAVY)
    for i in range(26):  # deterministic stars / dust in the dark
        sx = (i * 173 + 41) % 1024
        sy = (i * 97 + 23) % 1024
        if sx < 150 or sx > 880 or sy < 45 or sy > 980:
            circle(sx, sy, 3, (120, 140, 200))
    rect(0, 962, W, H, NAVY2)                      # floor
    # crescent moon, top right
    circle(945, 92, 42, YELLOW)
    circle(968, 78, 38, NAVY)
    # wall clock reading 3:00, top left
    circle(88, 100, 58, CREAM)
    outline_ellipse(88, 100, 58, 58, 8, INK)
    for a in range(0, 360, 30):
        line(88 + 46 * math.cos(math.radians(a)),
             100 + 46 * math.sin(math.radians(a)),
             88 + 53 * math.cos(math.radians(a)),
             100 + 53 * math.sin(math.radians(a)), 4, INK)
    line(88, 100, 88, 62, 8, INK)                  # minute hand up
    line(88, 100, 122, 100, 8, RED)                # hour hand at 3
    circle(88, 100, 7, INK)

    # fridge body
    rrect(168, 48, 862, 972, 34, STEEL)
    outline_rrect(168, 48, 862, 972, 34, 7, INK)
    rrect(196, 76, 834, 944, 24, ICE)
    # interior gradient: bright near the bulb, cooler at the bottom
    for i in range(60):
        y0 = 76 + i * (868 / 60)
        t = i / 60
        c = tuple(int(ICE[k] * (1 - t) + ICE2[k] * t) for k in range(3))
        rect(210, y0, 820, y0 + 16, c)
    outline_rrect(196, 76, 834, 944, 24, 6, STEEL_D)
    # bulb glow
    for r, a in ((300, 26), (220, 34), (150, 44), (90, 60)):
        circle(515, 128, r, (255, 240, 180), a)
    circle(515, 122, 26, (255, 246, 200))
    outline_ellipse(515, 122, 26, 26, 5, INK)
    rect(498, 84, 532, 100, STEEL_D)
    outline_rect(498, 84, 532, 100, 4, INK)
    # light spill onto the floor
    polygon([(250, 972), (780, 972), (900, 1024), (130, 1024)],
            (255, 240, 180), 40)

    # shelves
    for sy in (352, 712):
        rect(210, sy, 820, sy + 14, WHITE)
        outline_rect(210, sy, 820, sy + 14, 5, STEEL_D)
        for gx in range(240, 810, 46):             # shelf slats hint
            line(gx, sy + 3, gx, sy + 11, 3, ICE2)

    # ---- top shelf: the cake pretending it was never touched ----------
    ellipse(385, 348, 150, 20, STEEL)              # plate
    outline_ellipse(385, 348, 150, 20, 5, INK)
    # cake body with a wedge already missing on the right
    rrect(268, 232, 438, 340, 16, (255, 214, 150))
    rect(268, 282, 438, 300, PINK)                 # filling stripe
    rrect(258, 206, 448, 246, 18, PINK)            # frosting top
    for dx, dl in ((292, 34), (352, 22), (412, 40)):
        ellipse(dx, 246 + dl / 2, 17, dl / 2 + 8, PINK)   # drips
    outline_rrect(268, 232, 438, 340, 16, 6, INK)
    # one slice already cut and pulled away from the cake
    polygon([(456, 234), (536, 288), (456, 340)], (255, 214, 150))
    polygon([(456, 282), (500, 291), (456, 300)], PINK)
    line(456, 234, 536, 288, 14, PINK)
    polyline([(456, 234), (536, 288), (456, 340), (456, 234)], 6, INK)
    circle(330, 196, 21, RED)                      # cherry
    outline_ellipse(330, 196, 21, 21, 5, INK)
    line(330, 178, 348, 158, 5, GREEN_D)
    circle(322, 188, 6, WHITE)
    eyes(340, 300, 30, 14, look=(-6, -4))           # looking away, innocent
    mouth(340, 332, 12, "whistle")                 # whistling
    for cx, cy in ((548, 344), (578, 350), (520, 352)):   # crumb trail
        circle(cx, cy, 6, (255, 214, 150))
        outline_ellipse(cx, cy, 6, 6, 3, INK)
    # musical notes from the whistle
    for nx, ny in ((300, 262), (262, 228)):
        ellipse(nx, ny, 11, 8, INK)
        line(nx + 10, ny - 2, nx + 10, ny - 34, 5, INK)
        polygon([(nx + 10, ny - 34), (nx + 30, ny - 26), (nx + 10, ny - 16)],
                INK)

    # ---- top shelf: milk standing guard -------------------------------
    mx = 688                                       # carton centre
    polygon([(mx - 62, 352), (mx - 62, 208), (mx, 158), (mx + 62, 208),
             (mx + 62, 352)], WHITE)
    polygon([(mx - 62, 208), (mx, 158), (mx + 62, 208)], (120, 180, 240))
    rect(mx - 62, 268, mx + 62, 352, (120, 180, 240))
    polyline([(mx - 62, 352), (mx - 62, 208), (mx, 158), (mx + 62, 208),
              (mx + 62, 352)], 6, INK)
    line(mx - 62, 208, mx + 62, 208, 5, INK)
    # guard cap
    polygon([(mx - 48, 196), (mx, 150), (mx + 48, 196)], NAVY2)
    rect(mx - 58, 192, mx + 58, 206, NAVY2)
    circle(mx, 176, 9, YELLOW)
    eyes(mx, 240, 26, 13, look=(-5, 2), brow=9)    # stern, watching cake
    mouth(mx, 268, 16, "flat")
    text(mx - text_width("MILK", 5) / 2, 302, "MILK", 5, WHITE)
    # arms: one holding a spoon spear upright
    line(mx - 62, 334, mx - 98, 348, 13, WHITE)
    circle(mx - 100, 348, 12, WHITE)
    outline_ellipse(mx - 100, 348, 12, 12, 4, INK)
    line(mx + 62, 296, mx + 94, 282, 13, WHITE)
    circle(mx + 96, 280, 12, WHITE)
    outline_ellipse(mx + 96, 280, 12, 12, 4, INK)
    line(mx + 96, 352, mx + 96, 196, 7, STEEL_D)   # spear shaft
    ellipse(mx + 96, 168, 17, 30, STEEL)           # spoon head
    outline_ellipse(mx + 96, 168, 17, 30, 5, INK)
    ellipse(mx + 96, 172, 9, 20, ICE)

    # ---- middle shelf: the leftovers' secret meeting ------------------
    # chairman: takeout box, centre back, pointing at the agenda
    bx, by = 515, 470
    polygon([(bx - 78, by + 96), (bx - 62, by - 66), (bx + 62, by - 66),
             (bx + 78, by + 96)], CREAM)
    polyline([(bx - 78, by + 96), (bx - 62, by - 66), (bx + 62, by - 66),
              (bx + 78, by + 96)], 6, INK)
    rect(bx - 66, by - 84, bx + 66, by - 60, RED)  # lid band
    outline_rect(bx - 66, by - 84, bx + 66, by - 60, 5, INK)
    line(bx - 30, by - 84, bx - 48, by - 116, 6, STEEL_D)   # chopsticks
    line(bx + 6, by - 84, bx + 2, by - 120, 6, STEEL_D)
    polygon([(bx, by + 34), (bx + 20, by + 58), (bx, by + 82),
             (bx - 20, by + 58)], RED)             # takeout emblem
    polyline([(bx, by + 34), (bx + 20, by + 58), (bx, by + 82),
              (bx - 20, by + 58), (bx, by + 34)], 4, INK)
    eyes(bx, by - 16, 27, 14, look=(5, 0))
    mouth(bx, by + 14, 13, "o")                    # mid-speech
    line(bx + 70, by + 30, bx + 128, by - 22, 13, CREAM)    # pointing arm
    circle(bx + 132, by - 26, 12, CREAM)
    outline_ellipse(bx + 132, by - 26, 12, 12, 4, INK)
    line(bx - 70, by + 40, bx - 112, by + 78, 13, CREAM)
    circle(bx - 116, by + 82, 12, CREAM)
    outline_ellipse(bx - 116, by + 82, 12, 12, 4, INK)
    # gavel raised to call the meeting to order
    line(bx + 132, by - 26, bx + 168, by - 74, 9, BROWN)
    rrect(bx + 138, by - 104, bx + 196, by - 72, 8, BROWN)
    outline_rrect(bx + 138, by - 104, bx + 196, by - 72, 8, 5, INK)
    # speech bubble: SHH! (drawn later, over the pizza crust)

    # pizza slice, left of the table, taking notes
    polygon([(258, 452), (392, 452), (325, 618)], YELLOW)
    polyline([(258, 452), (392, 452), (325, 618), (258, 452)], 6, INK)
    rrect(246, 424, 404, 464, 18, (240, 178, 92))  # crust
    outline_rrect(246, 424, 404, 464, 18, 6, INK)
    for cx, cy in ((282, 528), (370, 532), (326, 572)):
        circle(cx, cy, 17, RED)
        outline_ellipse(cx, cy, 17, 17, 4, INK)
    eyes(325, 486, 24, 12, look=(5, 2))
    mouth(325, 514, 11, "smile")
    line(292, 560, 250, 606, 12, YELLOW)           # arm to notepad
    circle(246, 610, 11, YELLOW)
    outline_ellipse(246, 610, 11, 11, 4, INK)
    polygon([(196, 586), (262, 574), (272, 640), (206, 652)], WHITE)
    polyline([(196, 586), (262, 574), (272, 640), (206, 652), (196, 586)],
             5, INK)
    line(212, 606, 252, 598, 5, STEEL_D)
    line(216, 624, 256, 616, 5, STEEL_D)

    ellipse(338, 398, 86, 42, WHITE)
    outline_ellipse(338, 398, 86, 42, 5, INK)
    polygon([(396, 428), (440, 448), (386, 440)], WHITE)
    line(396, 428, 440, 448, 5, INK)
    text(338 - text_width("SHH!", 6) / 2, 398 - 21, "SHH!", 6, RED)

    # drumstick, right of the table, arms crossed, unimpressed
    ellipse(716, 520, 62, 84, (198, 112, 52))
    outline_ellipse(716, 520, 62, 84, 6, INK)
    ellipse(690, 478, 26, 40, (226, 146, 78))      # highlight
    line(716, 598, 716, 652, 20, CREAM)            # bone
    circle(700, 662, 17, CREAM)
    circle(732, 662, 17, CREAM)
    outline_ellipse(700, 662, 17, 17, 5, INK)
    outline_ellipse(732, 662, 17, 17, 5, INK)
    eyes(716, 512, 25, 13, look=(-5, 0), brow=7)
    mouth(716, 544, 14, "flat")
    line(672, 566, 758, 540, 13, (198, 112, 52))   # crossed arms
    line(758, 570, 674, 544, 13, (178, 96, 44))

    # the meeting table (drawn over laps, under front-row characters)
    ellipse(515, 648, 238, 62, BROWN)
    outline_ellipse(515, 648, 238, 62, 6, INK)
    ellipse(515, 636, 238, 58, (196, 138, 84))
    outline_ellipse(515, 636, 238, 58, 5, INK)
    rect(500, 690, 530, 712, BROWN)                # pedestal
    # papers and tiny cups on the table
    for px_, py_, ang in ((420, 622, -8), (540, 640, 6), (626, 618, -4)):
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        pts = [(px_ + dx * ca - dy * sa, py_ + dx * sa + dy * ca)
               for dx, dy in ((-38, -22), (38, -22), (38, 22), (-38, 22))]
        polygon(pts, WHITE)
        polyline(pts + [pts[0]], 4, INK)
    for cx, cy in ((478, 606), (592, 600)):
        rrect(cx - 15, cy - 16, cx + 15, cy + 14, 5, RED)
        outline_rrect(cx - 15, cy - 16, cx + 15, cy + 14, 5, 4, INK)
        outline_ellipse(cx + 22, cy, 9, 11, 4, INK)
        polyline([(cx - 6, cy - 26), (cx - 12, cy - 40), (cx - 4, cy - 52)],
                 4, STEEL_D)                       # steam

    # pickle jar, front left, whispering
    rrect(268, 596, 356, 712, 18, (196, 236, 210))
    for cx, cy in ((296, 668), (330, 684), (312, 640)):
        ellipse(cx, cy, 15, 30, GREEN)
        outline_ellipse(cx, cy, 15, 30, 4, GREEN_D)
    outline_rrect(268, 596, 356, 712, 18, 6, INK)
    rrect(260, 574, 364, 600, 8, RED)              # lid
    outline_rrect(260, 574, 364, 600, 8, 5, INK)
    eyes(312, 632, 20, 11, look=(6, -2))
    mouth(312, 656, 9, "o")

    # egg, front right, wide awake and taking it all in
    ellipse(700, 650, 46, 58, CREAM)
    outline_ellipse(700, 650, 46, 58, 6, INK)
    eyes(700, 640, 19, 12, look=(-5, -3))
    mouth(700, 668, 10, "o")
    circle(664, 664, 9, PINK)                      # blush
    circle(736, 664, 9, PINK)

    # ---- crisper drawer: everybody else asleep ------------------------
    rrect(232, 748, 798, 922, 20, (196, 232, 246))
    outline_rrect(232, 748, 798, 922, 20, 6, STEEL_D)
    rect(472, 762, 558, 778, STEEL_D)              # drawer handle
    # sleeping carrots
    for cx, tilt in ((330, -14), (420, 10)):
        polygon([(cx - 26, 812), (cx + 26, 812), (cx + tilt, 906)], ORANGE)
        polyline([(cx - 26, 812), (cx + 26, 812), (cx + tilt, 906),
                  (cx - 26, 812)], 5, INK)
        for dx in (-14, 0, 14):
            line(cx + dx, 812, cx + dx * 1.7, 778, 7, GREEN)
        outline_ellipse(cx - 11, 842, 8, 5, 4, INK, 0, 180)   # closed eyes
        outline_ellipse(cx + 11, 842, 8, 5, 4, INK, 0, 180)
    # sleeping broccoli
    line(590, 906, 590, 846, 26, (150, 205, 130))
    for cx, cy, r in ((590, 806, 48), (544, 828, 34), (636, 828, 34)):
        circle(cx, cy, r, GREEN)
        outline_ellipse(cx, cy, r, r, 5, GREEN_D)
    outline_ellipse(574, 812, 9, 6, 4, INK, 0, 180)
    outline_ellipse(606, 812, 9, 6, 4, INK, 0, 180)
    mouth(590, 836, 8, "o")
    # sleeping cheese wedge
    polygon([(676, 906), (776, 906), (776, 816)], YELLOW)
    polyline([(676, 906), (776, 906), (776, 816), (676, 906)], 5, INK)
    for cx, cy, r in ((742, 880, 13), (762, 848, 9), (714, 896, 8)):
        circle(cx, cy, r, (232, 172, 40))
    outline_ellipse(742, 862, 8, 5, 4, INK, 0, 180)
    text(430, 842, "Z", 5, (90, 120, 150))
    text(462, 812, "Z", 6, (90, 120, 150))


def encode_png():
    """Box-downscale the supersampled buffer and encode a PNG."""
    raw = bytearray()
    for y in range(H):
        raw.append(0)                              # filter: none
        for x in range(W):
            acc = [0, 0, 0]
            for dy in range(SS):
                base = ((y * SS + dy) * SW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    acc[0] += buf[i]
                    acc[1] += buf[i + 1]
                    acc[2] += buf[i + 2]
            n = SS * SS
            raw += bytes((acc[0] // n, acc[1] // n, acc[2] // n))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    if W > 1024 or H > 1024:                       # gate guard
        print("image exceeds 1024x1024 gate", file=sys.stderr)
        return 1
    draw()
    png = encode_png()
    if len(png) > MAX_BYTES:                       # gate guard
        print("image exceeds 1 MiB gate", file=sys.stderr)
        return 1
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "entry.png"), "wb") as f:
        f.write(png)
    return 0


if __name__ == "__main__":
    sys.exit(main())
