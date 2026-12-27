"""One square picture: a tiny kitchen robot showing off its bread.

Standard library only. The little baker lifts a sourdough loaf much
bigger than itself, and the loaf leans hard to one side like it grew
that way on purpose. Flour got everywhere. Pride got there first.
Writes /output/entry.png when that folder exists, else ./entry.png.
"""
import math
import random
import struct
import zlib
from pathlib import Path

S = 2
W = H = 1024 * S
OUT = 1024

INK = (52, 38, 30)
WALL_TOP = (252, 233, 199)
WALL_BOT = (238, 199, 155)
COUNTER = (172, 116, 70)
COUNTER_DK = (128, 82, 46)
COUNTER_LT = (205, 150, 96)
MINT = (94, 184, 168)
MINT_DK = (52, 128, 122)
MINT_DEEP = (34, 92, 92)
MINT_LT = (158, 222, 204)
CREAM = (255, 246, 228)
FLOUR = (255, 252, 244)
FLOUR_SH = (232, 218, 192)
FACE = (36, 58, 62)
CORAL = (240, 110, 88)
CORAL_DK = (196, 76, 58)
GOLD = (240, 178, 74)
CRUST = (205, 132, 62)
CRUST_DK = (156, 88, 38)
CRUST_DEEP = (116, 60, 26)
CRUST_LT = (238, 178, 102)
CRUMB = (250, 226, 176)


class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def _row(self, y, x0, x1, color, alpha=1.0):
        x0 = max(0, int(x0))
        x1 = min(W - 1, int(x1))
        y = int(y)
        if x1 < x0 or not (0 <= y < H):
            return
        i = (y * W + x0) * 3
        n = x1 - x0 + 1
        if alpha >= 1.0:
            self.px[i:i + n * 3] = bytes(color) * n
        else:
            keep = 1.0 - alpha
            for k in range(n):
                j = i + k * 3
                for c in range(3):
                    self.px[j + c] = int(self.px[j + c] * keep
                                         + color[c] * alpha)

    def vgrad(self, top, bottom, y0=0, y1=1024):
        for y in range(int(y0 * S), int(y1 * S)):
            t = (y / S - y0) / max(1.0, y1 - y0)
            c = tuple(int(top[k] + (bottom[k] - top[k]) * t)
                      for k in range(3))
            self.px[y * W * 3:(y + 1) * W * 3] = bytes(c) * W

    def rect(self, x0, y0, x1, y1, color, alpha=1.0):
        for y in range(int(y0 * S), int(y1 * S) + 1):
            self._row(y, x0 * S, x1 * S, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._row(y, cx - dx, cx + dx, color, alpha)

    def circle(self, cx, cy, r, color, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, alpha)

    def polygon(self, pts, color, alpha=1.0):
        pts = [(x * S, y * S) for x, y in pts]
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(len(pts)):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % len(pts)]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._row(y, nodes[i], nodes[i + 1], color, alpha)

    def capsule(self, x0, y0, x1, y1, width, color, alpha=1.0):
        dx, dy = x1 - x0, y1 - y0
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length * width / 2, dx / length * width / 2
        self.polygon([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
                      (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], color, alpha)
        self.circle(x0, y0, width / 2, color, alpha)
        self.circle(x1, y1, width / 2, color, alpha)

    def rrect(self, x0, y0, x1, y1, r, color, alpha=1.0):
        self.rect(x0 + r, y0, x1 - r, y1, color, alpha)
        self.rect(x0, y0 + r, x1, y1 - r, color, alpha)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.circle(cx, cy, r, color, alpha)

    def arc(self, cx, cy, r, a0, a1, width, color, alpha=1.0):
        steps = max(8, int(abs(a1 - a0) * r / 3))
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            self.circle(cx + r * math.cos(a), cy + r * math.sin(a),
                        width / 2, color, alpha)

    def curve(self, p0, p1, p2, width, color, alpha=1.0):
        steps = 34
        prev = p0
        for i in range(1, steps + 1):
            t = i / steps
            x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
            y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
            self.capsule(prev[0], prev[1], x, y, width, color, alpha)
            prev = (x, y)


def speckle(cv, rng, cx, cy, rx, ry, count, colors, rmax=3.2, alpha=0.5):
    for _ in range(count):
        a = rng.uniform(0, math.tau)
        rr = math.sqrt(rng.uniform(0, 1))
        x = cx + rx * rr * math.cos(a)
        y = cy + ry * rr * math.sin(a)
        cv.circle(x, y, rng.uniform(1.3, rmax), rng.choice(colors), alpha)


def soft_shadow(cv, cx, cy, rx, ry, strength=1.0):
    for scale, alpha in ((1.0, 0.12), (0.82, 0.15), (0.62, 0.19)):
        cv.ellipse(cx, cy, rx * scale, ry * scale, (64, 38, 20),
                   alpha * strength)


def flour_puff(cv, cx, cy, r, rng):
    # a soft cloud of flour: shaded lumps under a bright top
    cv.circle(cx, cy + r * 0.24, r * 0.94, FLOUR_SH, 0.85)
    for _ in range(8):
        a = rng.uniform(0, math.tau)
        d = rng.uniform(0, r * 0.55)
        cv.circle(cx + d * math.cos(a), cy + d * math.sin(a) * 0.78,
                  r * rng.uniform(0.4, 0.64), FLOUR, 0.92)
    cv.circle(cx - r * 0.24, cy - r * 0.3, r * 0.38, (255, 255, 252), 0.95)
    speckle(cv, rng, cx, cy, r, r * 0.8, 26, [FLOUR_SH], 2.6, 0.5)


def backdrop(cv):
    cv.vgrad(WALL_TOP, WALL_BOT, 0, 820)
    # warm halo behind the loaf, like the kitchen light found it first
    for r, alpha in ((470, 0.10), (400, 0.12), (330, 0.14), (262, 0.16)):
        cv.ellipse(512, 330, r, r * 0.82, (255, 226, 160), alpha)
    # faint wall tiles, kept quiet so the baker stays the story
    for x in range(0, 1025, 128):
        cv.rect(x, 0, x + 3, 820, (222, 182, 140), 0.35)
    for y in range(96, 820, 128):
        cv.rect(0, y, 1024, y + 3, (222, 182, 140), 0.3)
    # slanted morning light from the upper left
    cv.polygon([(0, 0), (470, 0), (860, 820), (250, 820)],
               (255, 240, 198), 0.15)
    cv.polygon([(0, 170), (300, 0), (720, 820), (390, 820)],
               (255, 246, 214), 0.11)
    # wooden counter the baker stands on
    cv.rect(0, 812, 1024, 830, COUNTER_LT)
    cv.vgrad(COUNTER, COUNTER_DK, 830, 1024)
    rng = random.Random(7)
    for y in (872, 928, 984):
        cv.rect(0, y, 1024, y + 4, COUNTER_DK, 0.6)
    for _ in range(42):
        x = rng.uniform(0, 900)
        y = rng.uniform(842, 1012)
        cv.curve((x, y), (x + rng.uniform(60, 130), y + rng.uniform(-4, 4)),
                 (x + rng.uniform(150, 250), y + rng.uniform(-6, 6)),
                 3, COUNTER_DK, 0.3)
    # flour dusted all over the counter, thicker near the middle
    speckle(cv, rng, 512, 905, 470, 92, 520, [FLOUR, FLOUR_SH], 3.4, 0.55)
    speckle(cv, rng, 512, 880, 300, 55, 300, [FLOUR], 3.0, 0.7)


def loaf_shape(scale=1.0, dx=0, dy=0):
    # lopsided on purpose: the right dome ballooned, the left end
    # stayed humble, and the whole loaf leans like it is showing off
    cx, cy = 512 + dx, 330 + dy
    pts = []
    for i in range(96):
        a = i / 96 * math.tau
        u = math.cos(a)          # -1 at the humble end, +1 at the dome
        v = math.sin(a)
        # the right half ballooned in the oven, the left never got
        # the memo: top edge climbs steeply toward the big dome and
        # the small end droops down like a tired tail
        rx = 386 * scale * (1.0 + 0.10 * max(0.0, u))
        top = 118 + 168 * max(0.0, u + 0.25) ** 1.35
        bot = 128 + 44 * max(0.0, u)
        ry = (top if v < 0 else bot) * scale
        x = rx * u
        y = ry * v
        y += 46 * scale * max(0.0, -u) ** 2   # droop at the small end
        y -= 30 * scale * max(0.0, u) ** 2    # dome rears up
        tilt = -0.10
        pts.append((cx + x * math.cos(tilt) - y * math.sin(tilt),
                    cy + x * math.sin(tilt) + y * math.cos(tilt)))
    return pts


def loaf(cv):
    rng = random.Random(11)
    # shadow the loaf throws on the wall, offset down and right
    cv.polygon(loaf_shape(1.0, 34, 44), (150, 98, 58), 0.20)
    cv.polygon(loaf_shape(0.99, 22, 30), (150, 98, 58), 0.16)
    # crust built in layers: deep rim, mid crust, lit top
    cv.polygon(loaf_shape(1.0, 0, 14), CRUST_DEEP)
    cv.polygon(loaf_shape(1.0, 0, 4), CRUST_DK)
    cv.polygon(loaf_shape(0.985, -4, -6), CRUST)
    cv.polygon(loaf_shape(0.90, -26, -34), CRUST_LT, 0.85)
    cv.polygon(loaf_shape(0.72, -70, -62), (246, 198, 128), 0.75)
    # the giant bubble dome on the right gets its own shine
    cv.ellipse(712, 196, 168, 92, (250, 210, 146), 0.8)
    cv.ellipse(664, 168, 96, 48, (255, 228, 176), 0.85)
    cv.ellipse(612, 150, 44, 20, (255, 244, 208), 0.9)
    # humble left end, a touch darker and flatter
    cv.ellipse(252, 316, 84, 52, CRUST_LT, 0.35)
    # scoring slashes opening into pale crumb, short and curved,
    # climbing the dome the way the loaf itself leans
    for (x0, y0, x1, y1, w) in ((300, 300, 402, 252, 24),
                                (470, 262, 596, 182, 30),
                                (650, 206, 782, 140, 28)):
        cv.curve((x0, y0 + 10), ((x0 + x1) / 2, (y0 + y1) / 2 - 16),
                 (x1, y1 + 10), w + 12, CRUST_DEEP, 0.85)
        cv.curve((x0, y0), ((x0 + x1) / 2, (y0 + y1) / 2 - 20),
                 (x1, y1), w, CRUMB)
        cv.curve((x0 + 14, y0 - 4), ((x0 + x1) / 2, (y0 + y1) / 2 - 22),
                 (x1 - 14, y1 - 2), w * 0.45, (255, 240, 204))
    # cracks and toasted freckles across the crust
    for _ in range(26):
        x = rng.uniform(210, 830)
        y = rng.uniform(150, 420)
        if ((x - 512) / 370) ** 2 + ((y - 300) / 190) ** 2 > 0.92:
            continue
        cv.curve((x, y), (x + rng.uniform(14, 40), y + rng.uniform(-8, 8)),
                 (x + rng.uniform(44, 78), y + rng.uniform(-12, 12)),
                 rng.uniform(3, 6), CRUST_DEEP, 0.4)
    speckle(cv, rng, 512, 300, 340, 165, 700,
             [CRUST_DK, CRUST_LT, CRUST_DEEP], 3.4, 0.4)
    # flour still sitting on top where it was dusted before baking
    speckle(cv, rng, 470, 196, 300, 74, 420, [FLOUR, FLOUR_SH], 4.2, 0.75)
    speckle(cv, rng, 716, 168, 150, 52, 220, [FLOUR], 4.0, 0.8)
    for cx, cy, r in ((392, 182, 46), (586, 138, 52), (760, 150, 40)):
        cv.ellipse(cx, cy, r, r * 0.34, FLOUR, 0.55)
    # steam curls, because it just came out and it knows it
    for x, lean in ((356, -26), (540, 18), (726, -14)):
        cv.curve((x, 118), (x + lean, 74), (x - lean * 0.6, 34),
                 13, (255, 252, 244), 0.55)
        cv.curve((x, 118), (x + lean, 74), (x - lean * 0.6, 34),
                 6, (255, 255, 252), 0.8)


def arm(cv, side):
    # thin segmented arm reaching up to grip the loaf from underneath
    sx, sy = 512 + side * 118, 688
    ex, ey = 512 + side * 196, 586
    hx, hy = 512 + side * 232, 438
    for (x0, y0, x1, y1) in ((sx, sy, ex, ey), (ex, ey, hx, hy)):
        cv.capsule(x0, y0 + 6, x1, y1 + 6, 40, MINT_DEEP)
        cv.capsule(x0, y0, x1, y1, 34, MINT)
        cv.capsule(x0 - 6, y0 - 4, x1 - 6, y1 - 4, 12, MINT_LT, 0.8)
    cv.circle(ex, ey, 27, MINT_DK)
    cv.circle(ex, ey, 19, GOLD)
    cv.circle(ex - 5, ey - 6, 6, (255, 232, 170))
    cv.circle(sx, sy, 34, MINT_DK)
    cv.circle(sx, sy, 24, MINT)
    # oven mitt hand, coral, fingers curled under the crust
    cv.ellipse(hx, hy + 8, 52, 44, CORAL_DK)
    cv.ellipse(hx, hy, 50, 42, CORAL)
    cv.ellipse(hx - side * 14, hy - 14, 28, 20, (250, 150, 124), 0.85)
    for i in range(3):
        fx = hx + side * (-26 + i * 26)
        cv.capsule(fx, hy - 30, fx + side * 6, hy - 52, 19, CORAL)
        cv.circle(fx + side * 6, hy - 54, 10, (250, 150, 124))
    # flour on the mitt, obviously
    rng = random.Random(20 + side)
    speckle(cv, rng, hx, hy, 42, 34, 60, [FLOUR], 3.2, 0.85)


def robot(cv):
    rng = random.Random(5)
    cx = 512
    soft_shadow(cv, cx, 926, 238, 44)
    # little legs and wide feet, planted like a weightlifter
    for side in (-1, 1):
        cv.capsule(cx + side * 62, 830, cx + side * 84, 892, 44, MINT_DEEP)
        cv.capsule(cx + side * 60, 828, cx + side * 82, 890, 36, MINT_DK)
        cv.ellipse(cx + side * 96, 914, 76, 26, (120, 52, 42))
        cv.ellipse(cx + side * 96, 904, 74, 30, CORAL_DK)
        cv.ellipse(cx + side * 96, 896, 70, 27, CORAL)
        cv.ellipse(cx + side * 78, 890, 36, 13, (250, 150, 124), 0.9)
        speckle(cv, rng, cx + side * 96, 898, 58, 18, 34, [FLOUR], 3.0, 0.8)
    # round belly body, chest pushed out with pride
    cv.ellipse(cx, 748, 152, 138, MINT_DEEP)
    cv.ellipse(cx, 738, 148, 136, MINT)
    cv.ellipse(cx - 52, 676, 88, 84, MINT_LT, 0.65)
    cv.ellipse(cx + 92, 786, 56, 92, MINT_DK, 0.4)
    # rivets around the belly seam
    for i in range(9):
        a = math.pi * (0.12 + i * 0.095)
        x = cx + 132 * math.cos(a)
        y = 742 + 118 * math.sin(a)
        cv.circle(x, y, 7, MINT_DEEP)
        cv.circle(x - 2, y - 2, 3, MINT_LT)
    # apron, cream, with a pocket and one floury handprint
    cv.polygon([(cx - 96, 660), (cx + 96, 660), (cx + 116, 838),
                (cx - 116, 838)], (226, 208, 176))
    cv.polygon([(cx - 92, 654), (cx + 92, 654), (cx + 110, 830),
                (cx - 110, 830)], CREAM)
    cv.ellipse(cx - 40, 706, 62, 52, (255, 252, 240), 0.8)
    cv.capsule(cx - 96, 664, cx + 96, 664, 10, CORAL)
    for side in (-1, 1):
        cv.curve((cx + side * 92, 664), (cx + side * 140, 640),
                 (cx + side * 128, 606), 11, CORAL)
    # pocket with a wooden spoon handle poking out
    cv.rrect(cx - 52, 752, cx + 52, 826, 14, (238, 220, 188))
    cv.rrect(cx - 52, 752, cx + 52, 776, 12, (222, 198, 162))
    cv.capsule(cx + 26, 762, cx + 52, 700, 13, COUNTER)
    cv.ellipse(cx + 56, 692, 17, 24, COUNTER_LT)
    # flour handprint pressed into the apron front
    hx, hy = cx - 48, 724
    cv.ellipse(hx + 4, hy + 5, 26, 30, (214, 192, 158), 0.9)
    cv.ellipse(hx, hy, 24, 28, FLOUR, 0.95)
    for dx, dy in ((-24, -30), (-8, -40), (8, -40), (24, -30), (32, -6)):
        cv.capsule(hx + dx * 0.5, hy + dy * 0.5, hx + dx, hy + dy,
                   11, FLOUR, 0.95)
    speckle(cv, rng, cx, 748, 100, 84, 190, [FLOUR, FLOUR_SH], 3.2, 0.8)
    # glowing heart gauge above the apron strap
    cv.circle(cx, 632, 30, MINT_DEEP)
    cv.circle(cx, 632, 24, (255, 240, 210))
    cv.polygon([(cx, 646), (cx - 15, 628), (cx - 7, 618), (cx, 626),
                (cx + 7, 618), (cx + 15, 628)], CORAL)
    # neck ring
    cv.rrect(cx - 52, 592, cx + 52, 626, 14, MINT_DK)
    cv.rrect(cx - 52, 592, cx + 52, 606, 12, GOLD)
    # ear dials
    for side in (-1, 1):
        cv.circle(cx + side * 138, 512, 34, MINT_DEEP)
        cv.circle(cx + side * 138, 512, 26, GOLD)
        cv.circle(cx + side * 138, 512, 11, CORAL_DK)
        cv.circle(cx + side * 130, 502, 6, (255, 232, 170))
    # big round head, chin up
    cv.ellipse(cx, 500, 142, 122, MINT_DEEP)
    cv.ellipse(cx, 492, 138, 118, MINT)
    cv.ellipse(cx - 56, 434, 78, 54, MINT_LT, 0.7)
    cv.ellipse(cx + 92, 540, 44, 66, MINT_DK, 0.35)
    # face screen
    cv.rrect(cx - 104, 428, cx + 104, 568, 52, FACE)
    cv.rrect(cx - 104, 428, cx + 104, 470, 40, (58, 84, 88), 0.7)
    cv.ellipse(cx - 52, 452, 52, 18, (120, 160, 158), 0.45)
    # eyes sparkling up at the loaf, brows raised in wonder
    for side in (-1, 1):
        ex = cx + side * 48
        cv.arc(ex, 462, 34, math.pi * 1.12, math.pi * 1.86, 9, MINT_LT)
        cv.ellipse(ex, 492, 27, 34, (255, 252, 240))
        cv.circle(ex + side * 3, 480, 16, (40, 34, 30))
        cv.circle(ex - 5, 470, 7, (255, 255, 255))
        cv.circle(ex + 8, 488, 4, (255, 255, 255))
    # rosy cheeks and a small open grin, mid happy gasp
    for side in (-1, 1):
        cv.ellipse(cx + side * 76, 528, 24, 15, (246, 140, 118), 0.85)
    cv.ellipse(cx, 534, 26, 20, (92, 40, 36))
    cv.ellipse(cx, 544, 17, 10, (238, 130, 120))
    cv.rrect(cx - 22, 518, cx + 22, 532, 6, (255, 252, 244))
    # flour smudge across one cheek and the forehead
    speckle(cv, rng, cx - 84, 512, 34, 40, 70, [FLOUR], 3.4, 0.9)
    speckle(cv, rng, cx + 30, 420, 70, 26, 60, [FLOUR], 3.2, 0.85)
    # chef hat, tilted, floppy, dusted white on white
    cv.polygon([(cx - 92, 404), (cx + 108, 372), (cx + 116, 424),
                (cx - 84, 452)], (226, 212, 188))
    cv.polygon([(cx - 92, 396), (cx + 108, 364), (cx + 114, 414),
                (cx - 82, 442)], FLOUR)
    for (hx2, hy2, r) in ((cx - 58, 356, 58), (cx + 6, 322, 72),
                          (cx + 72, 344, 60), (cx + 116, 386, 40)):
        cv.circle(hx2, hy2 + 8, r, FLOUR_SH)
        cv.circle(hx2, hy2, r, FLOUR)
        cv.circle(hx2 - r * 0.3, hy2 - r * 0.34, r * 0.42,
                  (255, 255, 252))
    # one flop of the hat folding over, with a flour puff on top
    cv.ellipse(cx + 128, 404, 46, 30, FLOUR)
    cv.ellipse(cx + 128, 396, 40, 24, (255, 255, 252))
    speckle(cv, rng, cx + 10, 356, 110, 52, 90, [FLOUR_SH], 3.0, 0.55)
    flour_puff(cv, cx - 44, 306, 34, rng)


def flour_mess(cv):
    rng = random.Random(23)
    # piles and drifts on the counter around small feet
    for cx, cy, r in ((196, 912, 62), (828, 920, 68), (330, 954, 48),
                      (706, 958, 54), (512, 968, 58)):
        cv.ellipse(cx, cy + 6, r, r * 0.26, FLOUR_SH, 0.75)
        for k in range(9):
            a = k / 9 * math.tau
            cv.circle(cx + r * 0.62 * math.cos(a),
                      cy + r * 0.16 * math.sin(a) - r * 0.1,
                      r * rng.uniform(0.22, 0.34), FLOUR, 0.92)
        cv.circle(cx - r * 0.12, cy - r * 0.24, r * 0.34,
                  (255, 255, 252), 0.95)
        speckle(cv, rng, cx, cy, r, r * 0.3, 40, [FLOUR_SH], 2.6, 0.6)
    # tiny flour footprints wandering in from the left
    for i, (x, y) in enumerate(((120, 966), (196, 938), (272, 962),
                                (348, 936))):
        cv.ellipse(x, y, 26, 13, FLOUR, 0.75)
        for dx in (-14, 0, 14):
            cv.circle(x + dx, y - 16, 6, FLOUR, 0.75)
    # dust clouds still hanging in the air from the big lift
    flour_puff(cv, 168, 640, 52, rng)
    flour_puff(cv, 862, 612, 58, rng)
    flour_puff(cv, 128, 452, 34, rng)
    flour_puff(cv, 908, 430, 38, rng)
    # drifting motes in the light
    for _ in range(130):
        x = rng.uniform(40, 984)
        y = rng.uniform(30, 800)
        cv.circle(x, y, rng.uniform(1.5, 3.6), (255, 250, 232), 0.55)


def draw():
    cv = Canvas()
    backdrop(cv)
    loaf(cv)
    arm(cv, -1)
    arm(cv, 1)
    robot(cv)
    flour_mess(cv)
    # gentle corner shading, no hard border
    cv.polygon([(0, 1024), (0, 900), (260, 1024)], (64, 38, 20), 0.13)
    cv.polygon([(1024, 1024), (1024, 900), (764, 1024)],
               (64, 38, 20), 0.13)
    cv.polygon([(0, 0), (220, 0), (0, 220)], (64, 38, 20), 0.08)
    cv.polygon([(1024, 0), (804, 0), (1024, 220)], (64, 38, 20), 0.08)
    return cv


def write_png(cv, path):
    raw = bytearray()
    px = cv.px
    for y in range(OUT):
        raw.append(0)
        row0 = (y * S) * W * 3
        row1 = (y * S + 1) * W * 3
        for x in range(OUT):
            i0 = row0 + x * S * 3
            i1 = row1 + x * S * 3
            for c in range(3):
                raw.append((px[i0 + c] + px[i0 + 3 + c]
                            + px[i1 + c] + px[i1 + 3 + c]) // 4)

    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body
                + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", OUT, OUT, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    Path(path).write_bytes(png)
    return len(png)


if __name__ == "__main__":
    canvas = draw()
    target = "/output/entry.png" if Path("/output").is_dir() else "entry.png"
    size = write_png(canvas, target)
    print(target, OUT, "x", OUT, size, "bytes")
