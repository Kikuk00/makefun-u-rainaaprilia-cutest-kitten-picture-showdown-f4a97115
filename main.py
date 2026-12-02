#!/usr/bin/env python3
"""Cutest Kitten Picture Showdown — make.fun entry.

Draws one endearing kitten picture with the Python standard library only
(zlib + struct for the PNG encoder). No Pillow, no numpy, no network.

Scene (fresh idea, not a plain portrait): a tiny cream kitten peeks over
the rim of a terracotta flowerpot, chin tucked behind the rim, one paw
draped over the edge, while a small sunflower sprouts beside it in warm
golden-hour light with soft bokeh. No text anywhere.

Deterministic: fixed geometry and a fixed-seed LCG for the fur speckles,
so running this twice produces a byte-identical PNG.

Usage: python3 main.py  ->  writes /output/entry.png (768x768).
"""
import math
import os
import struct
import zlib

OUT = "/output/entry.png"
SIZE = 768          # final image, square
SS = 2              # supersample factor (render at 1536, downsample)
W = SIZE * SS       # render width/height


# ---------------------------------------------------------------- palette
def rgb(r, g, b):
    return (r, g, b)


HONEY_TOP = rgb(247, 214, 158)
HONEY_BOT = rgb(232, 158, 82)
GLOW = rgb(255, 236, 190)
BOKEH = rgb(255, 244, 214)
TABLE_TOP = rgb(190, 132, 74)
TABLE_BOT = rgb(146, 96, 50)
POT_TOP = rgb(205, 111, 63)
POT_BOT = rgb(168, 84, 46)
POT_RIM = rgb(222, 133, 79)
POT_RIM_HI = rgb(238, 164, 106)
POT_DARK = rgb(140, 66, 34)
FUR = rgb(255, 241, 220)
FUR_DEEP = rgb(243, 214, 178)
FUR_OUTLINE = rgb(216, 160, 102)
GINGER = rgb(242, 184, 128)
GINGER_DEEP = rgb(226, 158, 94)
EAR_PINK = rgb(244, 168, 172)
NOSE_PINK = rgb(240, 150, 158)
BLUSH = rgb(246, 178, 172)
EYE_AMBER = rgb(232, 150, 60)
EYE_DARK = rgb(122, 74, 30)
PUPIL = rgb(38, 24, 14)
WHISKER = rgb(120, 88, 60)
STEM_GREEN = rgb(94, 155, 74)
LEAF_GREEN = rgb(110, 168, 84)
PETAL = rgb(255, 201, 60)
PETAL_DEEP = rgb(244, 178, 38)
SUN_CENTER = rgb(122, 74, 33)
SUN_SEED = rgb(90, 52, 22)


def mix(a, b, t):
    """Linear blend of two rgb tuples, t=0 -> a, t=1 -> b."""
    return (round(a[0] + (b[0] - a[0]) * t),
            round(a[1] + (b[1] - a[1]) * t),
            round(a[2] + (b[2] - a[2]) * t))


def vgrad(c0, c1, y, y0, y1):
    t = (y - y0) / max(1, y1 - y0)
    t = 0.0 if t < 0.0 else (1.0 if t > 1.0 else t)
    return mix(c0, c1, t)


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w):
        self.w = w
        self.buf = bytearray(w * w * 3)

    def _span(self, y, x0, x1, color):
        """Opaque horizontal span (render coords, clipped)."""
        if y < 0 or y >= self.w:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        n = x1 - x0 + 1
        i = (y * self.w + x0) * 3
        self.buf[i:i + n * 3] = bytes(color) * n

    def _span_blend(self, y, x0, x1, fg, alpha, bg):
        """Span of fg over a known background colour bg (per-row)."""
        if y < 0 or y >= self.w:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        c = mix(bg, fg, alpha)
        self._span(y, x0, x1, c)

    def disc(self, cx, cy, r, color):
        r = int(r)
        for dy in range(-r, r + 1):
            y = cy + dy
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            self._span(y, cx - dx, cx + dx, color)

    def disc_blend(self, cx, cy, r, fg, alpha, bgfn):
        """Soft disc blended over a background given by bgfn(y)."""
        r = int(r)
        for dy in range(-r, r + 1):
            y = cy + dy
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            self._span_blend(y, cx - dx, cx + dx, fg, alpha, bgfn(y))

    def ellipse(self, cx, cy, rx, ry, c0, c1=None):
        """Vertical-gradient ellipse (solid when c1 is None)."""
        for dy in range(-ry, ry + 1):
            y = cy + dy
            t = 1.0 - (dy * dy) / float(ry * ry)
            dx = int(rx * math.sqrt(max(0.0, t)))
            col = vgrad(c0, c1, y, cy - ry, cy + ry) if c1 else c0
            self._span(y, cx - dx, cx + dx, col)

    def ellipse_blend(self, cx, cy, rx, ry, fg, alpha, bgfn):
        for dy in range(-ry, ry + 1):
            y = cy + dy
            t = 1.0 - (dy * dy) / float(ry * ry)
            dx = int(rx * math.sqrt(max(0.0, t)))
            self._span_blend(y, cx - dx, cx + dx, fg, alpha, bgfn(y))

    def poly(self, pts, color):
        """Scanline-filled polygon (list of (x, y))."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        y0, y1 = min(ys), max(ys)
        n = len(pts)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x1, y1p = pts[i]
                x2, y2p = pts[(i + 1) % n]
                if y1p == y2p:
                    continue
                if (y1p <= y < y2p) or (y2p <= y < y1p):
                    t = (y - y1p) / (y2p - y1p)
                    xs.append(int(x1 + t * (x2 - x1)))
            if len(xs) >= 2:
                xs.sort()
                self._span(y, xs[0], xs[-1], color)

    def rellipse(self, cx, cy, rx, ry, angle_deg, color):
        """Rotated ellipse, drawn as a 40-gon."""
        a = math.radians(angle_deg)
        ca, sa = math.cos(a), math.sin(a)
        pts = []
        for i in range(40):
            th = 2 * math.pi * i / 40
            x = rx * math.cos(th)
            y = ry * math.sin(th)
            pts.append((int(cx + x * ca - y * sa), int(cy + x * sa + y * ca)))
        self.poly(pts, color)

    def line(self, x0, y0, x1, y1, w, color):
        """Thick line as stamped discs (w = radius in render px)."""
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(dist))
        for i in range(steps + 1):
            t = i / steps
            x = int(x0 + (x1 - x0) * t)
            y = int(y0 + (y1 - y0) * t)
            self.disc(x, y, w, color)

    def curve(self, pts, w, color):
        """Polyline through pts (Catmull-Rom-ish: just dense segments)."""
        for a, b in zip(pts, pts[1:]):
            self.line(a[0], a[1], b[0], b[1], w, color)


# deterministic pseudo-random (LCG, fixed seed) for fur speckles
class Rng:
    def __init__(self, seed):
        self.s = seed

    def next(self):
        self.s = (1103515245 * self.s + 12345) & 0x7FFFFFFF
        return self.s / 0x7FFFFFFF


def draw():
    S = SS  # render scale; all scene coords below are 768-space * S
    cv = Canvas(W)
    rng = Rng(20261202)

    def X(v):
        return int(round(v * S))

    # ---------------------------------------------------------- background
    for y in range(W):
        col = vgrad(HONEY_TOP, HONEY_BOT, y, 0, W)
        cv._span(y, 0, W - 1, col)

    def bg_at(y):
        return vgrad(HONEY_TOP, HONEY_BOT, y, 0, W)

    # warm glow behind the kitten (concentric soft discs)
    for r, a in ((560, 0.10), (460, 0.12), (360, 0.14), (260, 0.16)):
        cv.disc_blend(X(384), X(360), r, GLOW, a, bg_at)

    # bokeh dots, kept away from the face
    bokeh = [(120, 150, 40, 0.16), (660, 120, 30, 0.14), (90, 420, 26, 0.13),
             (700, 480, 34, 0.12), (180, 600, 22, 0.12), (640, 620, 26, 0.10),
             (120, 260, 18, 0.12), (700, 260, 20, 0.12)]
    for bx, by, br, ba in bokeh:
        cv.disc_blend(X(bx), X(by), X(br), BOKEH, ba, bg_at)

    # ---------------------------------------------------------- table
    for y in range(X(640), W):
        col = vgrad(TABLE_TOP, TABLE_BOT, y, X(640), W)
        cv._span(y, 0, W - 1, col)

    def table_at(y):
        return vgrad(TABLE_TOP, TABLE_BOT, y, X(640), W)

    # soft shadow under the pot
    cv.ellipse_blend(X(384), X(700), X(240), X(20), (90, 55, 28), 0.28, table_at)

    # ---------------------------------------------------------- sunflower
    # stem: gentle S-curve rising from inside the pot to the flower head
    stem_pts = [(X(520), X(500)), (X(540), X(440)), (X(556), X(400)),
                (X(568), X(360)), (X(576), X(330))]
    cv.curve(stem_pts, X(5), STEM_GREEN)
    # leaf on the stem
    cv.poly([(X(540), X(408)), (X(500), X(382)), (X(496), X(424)),
             (X(528), X(432))], LEAF_GREEN)
    cv.poly([(X(540), X(408)), (X(512), X(392)), (X(508), X(420))],
            mix(LEAF_GREEN, (255, 255, 255), 0.18))

    # flower head: 12 petals around a brown centre
    fx, fy = X(584), X(300)
    for i in range(12):
        ang = i * 30.0
        rad = math.radians(ang)
        px = int(fx + math.cos(rad) * X(38))
        py = int(fy + math.sin(rad) * X(38))
        cv.rellipse(px, py, X(26), X(13), ang + 90, PETAL if i % 2 == 0 else PETAL_DEEP)
    cv.disc(fx, fy, X(26), SUN_CENTER)
    # seed speckles
    for _ in range(26):
        a = rng.next() * 2 * math.pi
        d = rng.next() * 20
        cv.disc(int(fx + math.cos(a) * d * S), int(fy + math.sin(a) * d * S),
                X(2), SUN_SEED)

    # ---------------------------------------------------------- kitten head
    # ears (behind the head): soft outline + fur + pink inner
    for sgn in (-1, 1):
        bx = 384 + sgn * 108
        tip = (X(bx + sgn * 6), X(152))
        outer = [(X(bx - sgn * 52), X(292)), tip, (X(bx + sgn * 44), X(278))]
        cv.poly(outer, FUR_OUTLINE)
        inner = [(X(bx - sgn * 38), X(272)), (X(bx + sgn * 4), X(186)),
                 (X(bx + sgn * 30), X(264))]
        cv.poly(inner, FUR)
        pink = [(X(bx - sgn * 24), X(258)), (X(bx + sgn * 2), X(204)),
                (X(bx + sgn * 18), X(250))]
        cv.poly(pink, EAR_PINK)

    # head: outline then gradient fur
    cv.ellipse(X(384), X(365), X(154), X(134), FUR_OUTLINE)
    cv.ellipse(X(384), X(365), X(148), X(128), FUR, FUR_DEEP)

    # ginger markings: short forehead stripes + right cheek patch
    cv.ellipse(X(470), X(452), X(30), X(20), GINGER, GINGER_DEEP)
    # forehead stripes
    for dx, ln in ((-28, 20), (0, 24), (28, 20)):
        cv.line(X(384 + dx), X(248), X(384 + dx), X(248 + ln), X(4), GINGER_DEEP)

    # fur speckles on cheeks (subtle)
    for _ in range(90):
        a = rng.next() * 2 * math.pi
        d = 60 + rng.next() * 78
        px = int(X(384) + math.cos(a) * d * S)
        py = int(X(365) + math.sin(a) * d * S * 0.85)
        if 300 < py < X(470):
            cv.disc(px, py, X(2), mix(FUR, GINGER, 0.35))

    # ---------------------------------------------------------- face
    # blush (blended over fur)
    def fur_at(y):
        return vgrad(FUR, FUR_DEEP, y, X(365 - 128), X(365 + 128))

    for sgn in (-1, 1):
        cv.ellipse_blend(X(384 + sgn * 96), X(432), X(26), X(15), BLUSH, 0.55, fur_at)

    # eyes: dark rim, amber iris, pupil, catchlights
    for sgn in (-1, 1):
        ex = X(384 + sgn * 72)
        ey = X(370)
        cv.disc(ex, ey, X(38), EYE_DARK)
        cv.disc(ex, ey, X(34), EYE_AMBER)
        cv.disc(ex, ey, X(16), PUPIL)
        cv.disc(ex - X(11), ey - X(12), X(9), (255, 255, 255))
        cv.disc(ex + X(12), ey + X(11), X(4), (255, 255, 255))

    # nose: rounded triangle
    cv.poly([(X(372), X(424)), (X(396), X(424)), (X(384), X(444))], NOSE_PINK)
    cv.disc(X(384), X(426), X(8), NOSE_PINK)
    # mouth: two small arcs
    cv.curve([(X(384), X(446)), (X(376), X(454)), (X(368), X(452))], X(2), WHISKER)
    cv.curve([(X(384), X(446)), (X(392), X(454)), (X(400), X(452))], X(2), WHISKER)

    # whiskers: three per side, fanning out and drooping slightly
    for sgn in (-1, 1):
        base_x = X(384 + sgn * 78)
        base_y = X(436)
        for dy, reach in ((-14, 96), (2, 106), (18, 94)):
            cv.line(base_x, base_y + X(dy // 2),
                    base_x + sgn * X(reach), base_y + X(dy), X(2), WHISKER)

    # ---------------------------------------------------------- flowerpot
    # body: trapezoid with vertical gradient, then rim band on top
    pot_top_y, pot_bot_y = X(495), X(695)
    for y in range(pot_top_y, pot_bot_y + 1):
        t = (y - pot_top_y) / max(1, pot_bot_y - pot_top_y)
        half = int(X(194) + (X(134) - X(194)) * t)
        col = vgrad(POT_TOP, POT_BOT, y, pot_top_y, pot_bot_y)
        cv._span(y, X(384) - half, X(384) + half, col)
    # right-side shading (blended over the pot gradient)
    for y in range(pot_top_y, pot_bot_y + 1):
        t = (y - pot_top_y) / max(1, pot_bot_y - pot_top_y)
        half = int(X(194) + (X(134) - X(194)) * t)
        bg = vgrad(POT_TOP, POT_BOT, y, pot_top_y, pot_bot_y)
        cv._span_blend(y, X(384) + half - X(46), X(384) + half, POT_DARK, 0.30, bg)
    # rim band: rounded, lighter, with highlight
    cv.ellipse(X(384), X(488), X(212), X(26), POT_RIM, POT_RIM_HI)
    cv.ellipse(X(384), X(484), X(212), X(20), POT_RIM_HI, POT_RIM)
    # tiny daisy decal on the pot front
    dx_, dy_ = X(384), X(600)
    for i in range(5):
        a = math.radians(i * 72 - 90)
        cv.disc(int(dx_ + math.cos(a) * X(14)), int(dy_ + math.sin(a) * X(14)),
                X(8), (255, 250, 240))
    cv.disc(dx_, dy_, X(8), PETAL)

    # ---------------------------------------------------------- paws over rim
    for sgn in (-1, 1):
        px = X(384 + sgn * 79)
        py = X(504)
        cv.ellipse(px, py, X(38), X(26), FUR_OUTLINE)
        cv.ellipse(px, py, X(34), X(22), FUR, FUR_DEEP)
        # toe lines
        for k, off in enumerate((-14, 0, 14)):
            cv.line(px + X(off), py + X(6), px + X(off), py + X(18), X(2), WHISKER)
        # pink toe beans
        for off in (-12, 0, 12):
            cv.disc(px + X(off), py + X(14), X(4), NOSE_PINK)

    # scattered petals on the table
    for px, py, ang in ((250, 726, 20), (520, 730, -30), (300, 742, 60)):
        cv.rellipse(X(px), X(py), X(10), X(5), ang, PETAL_DEEP)

    # ---------------------------------------------------------- downsample
    out = bytearray(SIZE * SIZE * 3)
    for y in range(SIZE):
        for x in range(SIZE):
            acc = [0, 0, 0]
            for dy in range(SS):
                base = ((y * SS + dy) * W + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    acc[0] += cv.buf[i]
                    acc[1] += cv.buf[i + 1]
                    acc[2] += cv.buf[i + 2]
            o = (y * SIZE + x) * 3
            out[o] = acc[0] // (SS * SS)
            out[o + 1] = acc[1] // (SS * SS)
            out[o + 2] = acc[2] // (SS * SS)
    return bytes(out)


# ---------------------------------------------------------------- PNG write
def write_png(path, px, size):
    def chunk(typ, data):
        c = struct.pack(">I", len(data)) + typ + data
        return c + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    raw = bytearray()
    stride = size * 3
    for y in range(size):
        raw.append(0)  # filter: None
        raw += px[y * stride:(y + 1) * stride]
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    px = draw()
    n = write_png(OUT, px, SIZE)
    print(f"wrote {OUT}: {SIZE}x{SIZE}, {n} bytes")


if __name__ == "__main__":
    main()
