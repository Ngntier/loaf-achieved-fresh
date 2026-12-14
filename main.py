#!/usr/bin/env python3
"""Loaf Achieved: a flour-dusted robot hoists its first lopsided sourdough.

Pure-stdlib raster illustration. Draws a warm kitchen scene with layered
shapes, gradients, soft shadows and deterministic speckles, then encodes a
1024x1024 PNG with zlib/struct.
"""
import math
import os
import random
import struct
import zlib

W = H = 1024
rng = random.Random(20261214)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.buf = bytearray(w * h * 3)

    def span(self, y, x0, x1, color, alpha=255):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(x0))
        x1 = min(self.w - 1, int(x1))
        if x1 < x0:
            return
        base = (y * self.w + x0) * 3
        n = x1 - x0 + 1
        if alpha >= 255:
            self.buf[base:base + n * 3] = bytes(color) * n
        else:
            a = alpha / 255.0
            ia = 1.0 - a
            r, g, b = color
            buf = self.buf
            for i in range(base, base + n * 3, 3):
                buf[i] = int(r * a + buf[i] * ia)
                buf[i + 1] = int(g * a + buf[i + 1] * ia)
                buf[i + 2] = int(b * a + buf[i + 2] * ia)

    def rect(self, x0, y0, x1, y1, top, bottom=None, alpha=255):
        if bottom is None:
            bottom = top
        for y in range(int(y0), int(y1) + 1):
            t = (y - y0) / max(1, (y1 - y0))
            self.span(y, x0, x1, lerp(top, bottom, t), alpha)

    def ellipse(self, cx, cy, rx, ry, top, bottom=None, alpha=255):
        if bottom is None:
            bottom = top
        for y in range(int(cy - ry), int(cy + ry) + 1):
            dy = (y - cy) / ry
            if abs(dy) > 1:
                continue
            dx = rx * math.sqrt(1 - dy * dy)
            t = (y - (cy - ry)) / (2 * ry)
            self.span(y, cx - dx, cx + dx, lerp(top, bottom, t), alpha)

    def circle(self, cx, cy, r, top, bottom=None, alpha=255):
        self.ellipse(cx, cy, r, r, top, bottom, alpha)

    def rrect(self, x0, y0, x1, y1, rad, top, bottom=None, alpha=255):
        if bottom is None:
            bottom = top
        for y in range(int(y0), int(y1) + 1):
            t = (y - y0) / max(1, (y1 - y0))
            inset = 0
            if y < y0 + rad:
                dy = (y0 + rad - y) / rad
                inset = rad - rad * math.sqrt(max(0.0, 1 - dy * dy))
            elif y > y1 - rad:
                dy = (y - (y1 - rad)) / rad
                inset = rad - rad * math.sqrt(max(0.0, 1 - dy * dy))
            self.span(y, x0 + inset, x1 - inset, lerp(top, bottom, t), alpha)

    def poly(self, pts, top, bottom=None, alpha=255):
        if bottom is None:
            bottom = top
        ys = [p[1] for p in pts]
        y0, y1 = int(min(ys)), int(max(ys))
        n = len(pts)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                ax, ay = pts[i]
                bx, by = pts[(i + 1) % n]
                if (ay <= y < by) or (by <= y < ay):
                    xs.append(ax + (y - ay) * (bx - ax) / (by - ay))
            if len(xs) >= 2:
                t = (y - y0) / max(1, (y1 - y0))
                self.span(y, min(xs), max(xs), lerp(top, bottom, t), alpha)

    def capsule(self, x1, y1, x2, y2, r, color, alpha=255):
        dist = math.hypot(x2 - x1, y2 - y1)
        steps = max(2, int(dist / max(2.0, r * 0.45)))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, color, color, alpha)

    def arc(self, cx, cy, rx, ry, a0, a1, r, color, alpha=255):
        steps = max(8, int(abs(a1 - a0) * max(rx, ry) / 6))
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev:
                self.capsule(prev[0], prev[1], p[0], p[1], r, color, alpha)
            prev = p

    def soft_ellipse(self, cx, cy, rx, ry, color, alpha=70, rings=7):
        for i in range(rings, 0, -1):
            t = i / rings
            self.ellipse(cx, cy, rx * t, ry * t, color, color,
                         int(alpha * (1.15 - t)))

    def speckle_in_ellipse(self, cx, cy, rx, ry, count, color, alpha, rmax=4):
        for _ in range(count):
            a = rng.uniform(0, math.tau)
            d = math.sqrt(rng.uniform(0, 1))
            x = cx + rx * d * math.cos(a)
            y = cy + ry * d * math.sin(a)
            self.circle(x, y, rng.uniform(1, rmax), color, color,
                        rng.randint(alpha // 2, alpha))

    def sparkle(self, cx, cy, size, color=(255, 226, 140), alpha=235):
        pts = [(cx, cy - size), (cx + size * 0.22, cy - size * 0.22),
               (cx + size, cy), (cx + size * 0.22, cy + size * 0.22),
               (cx, cy + size), (cx - size * 0.22, cy + size * 0.22),
               (cx - size, cy), (cx - size * 0.22, cy - size * 0.22)]
        self.poly(pts, color, color, alpha)
        self.circle(cx, cy, size * 0.16, (255, 252, 230), alpha=alpha)


def draw():
    c = Canvas(W, H)

    # ---------- warm kitchen backdrop ----------
    c.rect(0, 0, W - 1, 790, (250, 222, 178), (238, 183, 128))
    # soft light wash from upper left
    c.soft_ellipse(190, 150, 430, 340, (255, 240, 200), alpha=52, rings=9)
    c.soft_ellipse(880, 90, 340, 260, (255, 214, 160), alpha=34, rings=8)
    # subtle wall tiles
    for x in range(64, W, 128):
        c.rect(x, 0, x + 3, 788, (232, 190, 142), alpha=70)
    for y in range(96, 790, 128):
        c.rect(0, y, W - 1, y + 3, (232, 190, 142), alpha=60)

    # string of warm bulbs along the top
    prev = None
    for i in range(41):
        x = 30 + i * (964 / 40)
        y = 34 + 44 * math.sin(i / 40 * math.pi)
        if prev:
            c.capsule(prev[0], prev[1], x, y, 2, (150, 104, 70), alpha=170)
        prev = (x, y)
    for i in range(9):
        x = 84 + i * 107
        y = 40 + 44 * math.sin((x - 30) / 964 * math.pi)
        c.soft_ellipse(x, y + 16, 26, 26, (255, 205, 110), alpha=46, rings=5)
        c.capsule(x, y, x, y + 9, 3, (120, 82, 52))
        c.circle(x, y + 17, 9, (255, 224, 150), (244, 178, 84))

    # arched window, left
    c.rrect(58, 118, 292, 430, 108, (146, 96, 58), (116, 72, 42))
    c.rrect(76, 136, 274, 412, 92, (255, 238, 190), (250, 196, 128))
    c.circle(140, 205, 34, (255, 250, 214), (255, 226, 150))
    c.soft_ellipse(140, 205, 74, 74, (255, 244, 190), alpha=60, rings=6)
    c.ellipse(222, 350, 92, 44, (244, 176, 112), (226, 146, 92), alpha=150)
    c.ellipse(112, 378, 84, 38, (238, 164, 104), (218, 134, 86), alpha=140)
    c.rect(168, 140, 180, 410, (146, 96, 58))
    c.rect(80, 268, 270, 280, (146, 96, 58))
    c.rrect(48, 424, 302, 448, 10, (160, 106, 62), (124, 78, 44))
    # little plant on the sill
    c.poly([(226, 424), (262, 424), (256, 392), (232, 392)],
           (196, 104, 70), (160, 76, 50))
    for dx, dy, r in [(-16, -26, 15), (2, -38, 18), (20, -24, 14), (0, -18, 13)]:
        c.circle(244 + dx, 392 + dy, r, (116, 166, 96), (82, 130, 72))

    # shelf with jars, right
    c.rrect(706, 238, 972, 260, 8, (160, 106, 62), (122, 76, 42))
    for jx, jw, jh, fill in [(726, 54, 86, (244, 214, 150)),
                             (798, 62, 104, (232, 170, 104)),
                             (880, 56, 78, (214, 226, 196))]:
        c.rrect(jx, 238 - jh, jx + jw, 238, 14, (252, 240, 216), (236, 214, 180))
        c.rrect(jx + 6, 238 - jh + 26, jx + jw - 6, 232, 10, fill,
                lerp(fill, (120, 80, 50), 0.25))
        c.rrect(jx + 4, 238 - jh - 12, jx + jw - 4, 238 - jh + 4, 7,
                (176, 118, 72), (140, 88, 50))
        c.rect(jx + 10, 238 - jh + 14, jx + 16, 226, (255, 255, 248), alpha=110)
    # hanging pans under the shelf, kept muted
    c.capsule(724, 306, 956, 306, 4, (150, 104, 70))
    for px, pr, col in [(772, 44, (196, 128, 84)), (884, 54, (176, 112, 76))]:
        c.capsule(px, 306, px, 338, 5, (120, 82, 52))
        c.circle(px, 338 + pr, pr, lerp(col, (255, 230, 190), 0.25),
                 lerp(col, (70, 40, 24), 0.3))
        c.circle(px, 338 + pr, pr - 12, lerp(col, (255, 255, 255), 0.08),
                 lerp(col, (60, 34, 20), 0.38))
        c.ellipse(px - pr * 0.34, 338 + pr * 0.62, pr * 0.3, pr * 0.16,
                  (255, 238, 210), alpha=90)

    # ---------- counter ----------
    c.rect(0, 792, W - 1, H - 1, (176, 112, 66), (128, 76, 42))
    c.rect(0, 776, W - 1, 800, (206, 142, 88), (178, 114, 66))
    c.rect(0, 776, W - 1, 782, (232, 176, 116))
    for y in (846, 912, 978):
        c.rect(0, y, W - 1, y + 4, (104, 60, 34), alpha=110)
    for _ in range(46):
        gx, gy = rng.uniform(10, 990), rng.uniform(812, 1010)
        c.capsule(gx, gy, gx + rng.uniform(40, 130), gy + rng.uniform(-3, 3),
                  2, (146, 92, 52), alpha=70)
    c.soft_ellipse(512, 806, 330, 34, (90, 52, 30), alpha=64, rings=7)

    # flour sack, left of robot, with a spill
    c.soft_ellipse(176, 796, 104, 20, (96, 58, 34), alpha=70, rings=6)
    c.poly([(104, 796), (112, 668), (150, 640), (208, 640), (244, 668),
            (252, 796)], (238, 222, 192), (208, 184, 148))
    c.rrect(140, 624, 218, 656, 12, (224, 202, 164), (196, 168, 126))
    c.ellipse(179, 632, 34, 12, (255, 252, 244), (240, 232, 216))
    c.rrect(132, 700, 226, 762, 10, (250, 240, 218), (238, 222, 190))
    # wheat sprig on the label
    c.capsule(179, 752, 179, 712, 3, (196, 150, 76))
    for i in range(4):
        yy = 744 - i * 9
        c.ellipse(168, yy, 11, 6, (222, 176, 96), (196, 146, 70))
        c.ellipse(190, yy, 11, 6, (222, 176, 96), (196, 146, 70))
    c.ellipse(272, 792, 58, 15, (255, 252, 244), (238, 230, 212))
    c.speckle_in_ellipse(250, 788, 90, 16, 60, (255, 255, 250), 200, 3)

    # bowl of eggs, right
    c.soft_ellipse(852, 798, 96, 18, (96, 58, 34), alpha=66, rings=6)
    for ex, ey in [(812, 736), (852, 724), (892, 738)]:
        c.ellipse(ex, ey, 26, 32, (252, 240, 222), (232, 210, 180))
        c.ellipse(ex - 8, ey - 12, 8, 12, (255, 255, 250), alpha=150)
    c.poly([(766, 752), (938, 752), (906, 800), (798, 800)],
           (104, 158, 152), (72, 118, 114))
    c.rrect(758, 742, 946, 762, 10, (128, 182, 174), (96, 146, 140))
    c.ellipse(852, 752, 86, 10, (66, 104, 100))

    # ---------- robot arms (behind board, in front of backdrop) ----------
    arm = (96, 150, 146)
    arm_dark = (66, 112, 112)
    # long earnest arms reaching up to the board
    c.capsule(392, 712, 318, 500, 27, arm_dark)
    c.capsule(392, 712, 318, 500, 20, arm)
    c.capsule(318, 500, 292, 372, 24, arm_dark)
    c.capsule(318, 500, 292, 372, 17, arm)
    c.capsule(632, 712, 706, 500, 27, arm_dark)
    c.capsule(632, 712, 706, 500, 20, arm)
    c.capsule(706, 500, 732, 372, 24, arm_dark)
    c.capsule(706, 500, 732, 372, 17, arm)
    # elbow joints + flour smudges on arms
    for ex, ey in [(318, 500), (706, 500)]:
        c.circle(ex, ey, 26, (232, 150, 92), (196, 112, 64))
        c.circle(ex, ey, 11, (250, 196, 140), (224, 150, 96))
    c.speckle_in_ellipse(330, 560, 26, 90, 46, (255, 255, 250), 190, 4)
    c.speckle_in_ellipse(694, 560, 26, 90, 46, (255, 255, 250), 190, 4)

    # ---------- the board ----------
    c.soft_ellipse(512, 402, 300, 30, (120, 76, 44), alpha=52, rings=7)
    c.poly([(216, 348), (806, 322), (826, 356), (236, 384)],
           (196, 138, 84), (156, 102, 58))
    c.poly([(216, 348), (806, 322), (810, 334), (220, 360)],
           (222, 166, 104), (196, 138, 84))
    for i in range(5):
        yy = 342 + i * 8
        c.capsule(250, yy + 6, 790, yy - 18, 2, (150, 98, 56), alpha=90)
    # handle hole end
    c.ellipse(782, 340, 13, 7, (120, 78, 44))
    # flour dust settled on the board
    c.speckle_in_ellipse(420, 348, 190, 13, 90, (255, 252, 244), 210, 4)
    c.speckle_in_ellipse(690, 336, 110, 11, 60, (255, 252, 244), 200, 4)
    # little gripping hands under the board
    for hx, hy in [(292, 380), (732, 356)]:
        c.circle(hx, hy, 27, (250, 196, 140), (224, 150, 96))
        for f in (-16, 0, 16):
            c.capsule(hx + f, hy - 8, hx + f, hy - 30, 8, (250, 196, 140))
        c.speckle_in_ellipse(hx, hy, 24, 24, 26, (255, 255, 250), 210, 3)

    # ---------- the lopsided sourdough ----------
    # main dome, leaning right: high left shoulder, sagging right lobe
    c.ellipse(548, 252, 262, 126, (238, 178, 104), (196, 122, 62))
    c.ellipse(438, 206, 168, 104, (246, 192, 118), (214, 142, 76))
    c.ellipse(668, 272, 158, 98, (232, 166, 94), (186, 112, 56))
    # the sag: dough slumping over the right edge of the board
    c.ellipse(788, 318, 56, 66, (228, 158, 88), (182, 108, 54))
    c.ellipse(806, 384, 30, 52, (224, 152, 84), (178, 104, 52))
    c.circle(808, 442, 17, (220, 148, 80), (176, 102, 50))
    c.ellipse(800, 372, 12, 34, (250, 204, 140), alpha=120)
    # a smaller drip on the left, for balance of the joke
    c.ellipse(306, 322, 34, 40, (230, 162, 92), (188, 114, 58))
    c.circle(300, 368, 12, (224, 154, 86), (182, 108, 54))
    # crust shading: warm highlight top-left, deep toast at the base
    c.ellipse(446, 178, 150, 62, (255, 220, 158), alpha=120)
    c.arc(548, 262, 238, 104, math.radians(24), math.radians(156), 9,
          (164, 94, 44), alpha=70)
    c.arc(548, 252, 252, 118, math.radians(36), math.radians(144), 6,
          (146, 80, 38), alpha=60)
    # flour dusting across the crown
    c.ellipse(486, 150, 150, 40, (255, 250, 238), alpha=150)
    c.ellipse(640, 176, 104, 32, (255, 250, 238), alpha=120)
    c.speckle_in_ellipse(530, 196, 220, 84, 240, (255, 252, 244), 190, 4)
    # scored slashes, pale and opening
    for sx, sy, ln in [(392, 196, 96), (512, 168, 112), (632, 196, 96)]:
        c.capsule(sx - ln // 2, sy + 20, sx + ln // 2, sy - 20, 13,
                  (176, 108, 56), alpha=160)
        c.capsule(sx - ln // 2, sy + 16, sx + ln // 2, sy - 24, 10,
                  (252, 232, 196))
        c.capsule(sx - ln // 2 + 8, sy + 12, sx + ln // 2 - 8, sy - 22, 4,
                  (255, 248, 228))
    # crust crackle
    c.speckle_in_ellipse(548, 252, 240, 108, 170, (170, 102, 52), 110, 3)
    c.speckle_in_ellipse(548, 238, 230, 100, 90, (255, 224, 168), 130, 3)
    # hopeful little steam wisps rising off the crust
    for sx, sy, sway in [(424, 118, 16), (596, 104, -18), (512, 92, 12)]:
        pts = [(sx + sway * math.sin(t * 2.4), sy - t * 52)
               for t in (i / 12 for i in range(13))]
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            c.capsule(ax, ay, bx, by, 5, (255, 252, 246), alpha=105)
    # ---- front lip of the board, drawn over the loaf's base so the
    # hoist reads instantly: loaf sits ON a board the robot is lifting
    c.poly([(204, 352), (820, 326), (842, 366), (226, 396)],
           (210, 152, 94), (168, 112, 62))
    c.poly([(204, 352), (820, 326), (826, 340), (210, 366)],
           (232, 180, 116), (210, 152, 94))
    for i in range(4):
        yy = 356 + i * 9
        c.capsule(240, yy + 8, 806, yy - 16, 2, (152, 100, 56), alpha=100)
    c.speckle_in_ellipse(500, 362, 280, 15, 110, (255, 252, 244), 200, 4)
    # dough sagging right over the front edge, stretching toward a drip
    c.ellipse(782, 356, 52, 58, (230, 162, 92), (186, 112, 56))
    c.ellipse(798, 420, 32, 54, (226, 156, 88), (182, 108, 54))
    c.circle(800, 478, 18, (222, 150, 82), (178, 104, 52))
    c.ellipse(788, 404, 11, 36, (252, 208, 144), alpha=130)
    c.ellipse(258, 368, 34, 42, (232, 164, 94), (190, 116, 60))
    c.circle(250, 414, 13, (226, 156, 88), (184, 110, 56))
    # fingers curled over the board's front edge, gripping for dear life
    for hx, hy in [(292, 388), (724, 364)]:
        c.circle(hx, hy + 16, 26, (250, 196, 140), (224, 150, 96))
        for f in (-17, -6, 6, 17):
            c.capsule(hx + f, hy + 18, hx + f, hy - 14, 8, (250, 196, 140))
            c.circle(hx + f, hy - 16, 8, (252, 206, 152))
        c.speckle_in_ellipse(hx, hy, 26, 26, 30, (255, 255, 250), 215, 3)
    # extra lean: a high proud shoulder on the left, slumping to the right
    c.ellipse(392, 196, 120, 76, (248, 198, 126), (222, 152, 84), alpha=170)
    c.ellipse(368, 172, 76, 40, (255, 226, 168), alpha=140)
    c.speckle_in_ellipse(400, 182, 100, 52, 80, (255, 252, 244), 180, 4)

    # ---------- robot body + apron ----------
    c.rrect(356, 676, 668, 900, 84, (112, 172, 164), (76, 128, 124))
    c.ellipse(438, 730, 66, 110, (168, 214, 204), alpha=90)
    # apron: bib + skirt, cream and floury
    c.poly([(428, 688), (596, 688), (640, 896), (384, 896)],
           (250, 240, 220), (232, 214, 184))
    c.poly([(428, 688), (596, 688), (606, 760), (418, 760)],
           (252, 244, 228), (240, 226, 198))
    c.capsule(446, 690, 472, 640, 9, (216, 120, 92))
    c.capsule(578, 690, 552, 640, 9, (216, 120, 92))
    c.capsule(404, 768, 620, 768, 7, (216, 120, 92), alpha=200)
    # pocket with a spoon peeking out
    c.rrect(462, 796, 562, 878, 16, (244, 230, 204), (226, 206, 172))
    c.capsule(462, 812, 562, 812, 4, (206, 184, 146))
    c.capsule(534, 800, 552, 752, 6, (170, 170, 178))
    c.ellipse(556, 742, 15, 20, (206, 210, 218), (160, 166, 178))
    # flour handprints and smudges on the apron
    for hx, hy in [(446, 852), (592, 838)]:
        c.ellipse(hx, hy, 15, 18, (255, 255, 250), alpha=130)
        for f in (-13, -4, 4, 13):
            c.capsule(hx + f, hy - 10, hx + f * 1.25, hy - 28, 4,
                      (255, 255, 250), alpha=130)
    c.speckle_in_ellipse(512, 790, 110, 96, 150, (255, 255, 250), 170, 4)
    # neck ring
    c.rrect(462, 648, 562, 692, 18, (232, 150, 92), (196, 112, 64))

    # ---------- robot head ----------
    # ear caps
    for ex in (318, 706):
        c.circle(ex, 566, 42, (240, 164, 100), (204, 120, 66))
        c.circle(ex, 566, 24, (250, 198, 142), (228, 154, 98))
        c.circle(ex, 566, 10, (196, 112, 64))
    # shell
    c.ellipse(512, 548, 198, 172, (250, 238, 216), (226, 200, 164))
    c.ellipse(512, 548, 198, 172, (255, 255, 255), alpha=0)
    c.ellipse(428, 452, 96, 56, (255, 252, 240), alpha=130)
    c.arc(512, 556, 188, 162, math.radians(24), math.radians(156), 12,
          (206, 172, 128), alpha=110)
    # antenna with a flour blob on the bulb
    c.capsule(512, 386, 512, 344, 7, (150, 150, 160))
    c.circle(512, 332, 20, (255, 214, 120), (240, 172, 76))
    c.ellipse(502, 320, 17, 12, (255, 255, 250), alpha=225)
    c.speckle_in_ellipse(512, 330, 22, 20, 22, (255, 255, 250), 220, 3)
    # face plate
    c.rrect(368, 452, 656, 656, 92, (52, 64, 76), (34, 44, 56))
    c.ellipse(452, 492, 96, 40, (140, 170, 190), alpha=70)
    # flour splat across the top-left of the face: lost the fight
    c.ellipse(420, 478, 74, 42, (255, 255, 250), alpha=235)
    c.ellipse(468, 462, 52, 30, (255, 255, 250), alpha=220)
    c.ellipse(392, 516, 40, 30, (255, 255, 250), alpha=210)
    c.circle(500, 486, 14, (255, 255, 250), alpha=200)
    c.circle(372, 470, 12, (255, 255, 250), alpha=200)
    c.speckle_in_ellipse(452, 500, 110, 60, 90, (255, 255, 250), 200, 3)
    # left eye: round, glowing, hopeful
    c.soft_ellipse(452, 556, 46, 46, (140, 230, 220), alpha=70, rings=6)
    c.circle(452, 556, 27, (190, 250, 240), (110, 220, 208))
    c.circle(452, 556, 15, (36, 90, 96))
    c.circle(443, 546, 7, (255, 255, 255))
    c.circle(460, 564, 4, (220, 255, 250), alpha=220)
    # right eye: squinting with pride (happy arc), flour on its brow
    c.soft_ellipse(574, 556, 48, 34, (140, 230, 220), alpha=60, rings=6)
    c.arc(574, 566, 30, 24, math.radians(195), math.radians(345), 9,
          (170, 246, 234))
    c.capsule(540, 516, 606, 508, 8, (255, 255, 250), alpha=215)
    # rosy cheek lights
    c.soft_ellipse(416, 612, 34, 20, (255, 140, 140), alpha=120, rings=6)
    c.soft_ellipse(610, 612, 34, 20, (255, 140, 140), alpha=120, rings=6)
    # proud little open smile
    c.arc(512, 596, 34, 28, math.radians(18), math.radians(162), 8,
          (190, 250, 240))
    c.ellipse(512, 626, 20, 11, (255, 150, 150), alpha=220)
    # chin flour dust
    c.speckle_in_ellipse(512, 650, 90, 22, 60, (255, 255, 250), 190, 3)
    # flour dusted over the whole shell
    c.ellipse(612, 430, 72, 36, (255, 255, 250), alpha=170)
    c.speckle_in_ellipse(512, 500, 190, 150, 130, (255, 255, 250), 150, 3)

    # ---------- flour puffs + pride sparkles ----------
    for px, py, pr in [(262, 430, 40), (770, 452, 46), (330, 646, 34),
                       (700, 640, 38), (512, 110, 30)]:
        c.soft_ellipse(px, py, pr, pr * 0.72, (255, 252, 246), alpha=66,
                       rings=7)
        c.speckle_in_ellipse(px, py, pr, pr * 0.7, 26, (255, 255, 250),
                             170, 3)
    for sx, sy, ss in [(238, 196, 26), (838, 150, 30), (884, 520, 22),
                       (150, 540, 20), (512, 66, 22)]:
        c.sparkle(sx, sy, ss)
    # drifting flour motes in the warm light
    for _ in range(150):
        mx, my = rng.uniform(20, 1004), rng.uniform(60, 780)
        c.circle(mx, my, rng.uniform(1, 3), (255, 252, 244),
                 alpha=rng.randint(50, 140))
    # gentle vignette
    for i in range(9):
        inset = i * 14
        a = 10
        c.rect(inset, inset, W - 1 - inset, inset + 13, (120, 70, 40), alpha=a)
        c.rect(inset, H - 14 - inset, W - 1 - inset, H - 1 - inset,
               (120, 70, 40), alpha=a)
        c.rect(inset, inset, inset + 13, H - 1 - inset, (120, 70, 40), alpha=a)
        c.rect(W - 14 - inset, inset, W - 1 - inset, H - 1 - inset,
               (120, 70, 40), alpha=a)
    return c


def encode_png(canvas):
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)
        raw += canvas.buf[y * stride:(y + 1) * stride]
    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        return out
    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 6))
            + chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    data = encode_png(draw())
    with open(os.path.join(out_dir, "entry.png"), "wb") as fh:
        fh.write(data)


if __name__ == "__main__":
    main()
