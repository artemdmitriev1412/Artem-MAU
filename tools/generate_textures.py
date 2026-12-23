#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Генератор оригинальных текстур McUpgrade.

Рисует все PNG-ассеты в едином гладком мультяшном векторном стиле
(намеренно без пиксель-арта): 63 иконки предметов, 4 декоративные иконки,
монету, замок, фон-плитку и иконки приложения.

Запуск:  py -3.15 tools/generate_textures.py
"""
import math
import os
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG_DIR = os.path.join(ROOT, "assets", "img")
SIZE = 512
ICON_OUT = 128
INK = (24, 27, 38, 255)


# ---------------------------------------------------------------------------
# Цвет и градиенты
# ---------------------------------------------------------------------------
def clamp8(v):
    return max(0, min(255, int(round(v))))


def col(c, a=255):
    return (clamp8(c[0]), clamp8(c[1]), clamp8(c[2]), a)


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return (
        clamp8(a[0] + (b[0] - a[0]) * t),
        clamp8(a[1] + (b[1] - a[1]) * t),
        clamp8(a[2] + (b[2] - a[2]) * t),
    )


def lighten(c, t):
    return mix(c, (255, 255, 255), t)


def darken(c, t):
    return mix(c, (0, 0, 0), t)


_GRAD = {}


def grad_image(size, stops, direction="v"):
    key = (tuple((t, tuple(c[:3])) for t, c in stops), direction)
    if key not in _GRAD:
        n = 64
        g = Image.new("RGBA", (n, n))
        px = g.load()
        for y in range(n):
            for x in range(n):
                if direction == "d":
                    t = ((x + y) / 2) / (n - 1)
                elif direction == "dh":
                    t = ((n - 1 - x + y) / 2) / (n - 1)
                elif direction == "h":
                    t = x / (n - 1)
                else:
                    t = y / (n - 1)
                c = stops[-1][1]
                if t <= stops[0][0]:
                    c = stops[0][1]
                else:
                    for i in range(len(stops) - 1):
                        t0, c0 = stops[i]
                        t1, c1 = stops[i + 1]
                        if t0 <= t <= t1:
                            c = mix(c0, c1, (t - t0) / (t1 - t0) if t1 > t0 else 0)
                            break
                px[x, y] = col(c)
        _GRAD[key] = g
    return _GRAD[key].resize(size, Image.BICUBIC)


def radial_image(size, cx, cy, r, inner, outer):
    n = 72
    g = Image.new("RGBA", (n, n))
    px = g.load()
    w, h = size
    for y in range(n):
        for x in range(n):
            ax = (x + 0.5) / n * w
            ay = (y + 0.5) / n * h
            t = min(1.0, math.hypot(ax - cx, ay - cy) / max(r, 1))
            t = t * t * (3 - 2 * t)
            px[x, y] = col(mix(inner, outer, t))
    return g.resize(size, Image.BICUBIC)


# ---------------------------------------------------------------------------
# Маски и базовые фигуры
# ---------------------------------------------------------------------------
def new_canvas():
    return Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))


def mask_poly(size, pts):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).polygon(pts, fill=255)
    return m


def mask_ell(size, box):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).ellipse(box, fill=255)
    return m


def mask_rrect(size, box, radius):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).rounded_rectangle(box, radius=radius, fill=255)
    return m


def mask_union(*ms):
    out = ms[0]
    for m in ms[1:]:
        out = ImageChops.lighter(out, m)
    return out


def remap_mask(img, mask, stops=None, direction="v", fill=None, alpha=255, radial=None):
    m = mask
    if alpha < 255:
        m = m.point(lambda v: int(v * alpha / 255))
    if radial is not None:
        source = radial_image(img.size, *radial)
    elif stops is not None:
        source = grad_image(img.size, stops, direction)
    elif fill is not None:
        source = Image.new("RGBA", img.size, col(fill))
    else:
        source = Image.new("RGBA", img.size, (0, 0, 0, 0))
    img.paste(source, (0, 0), m)


def draw_poly(img, pts, stops=None, direction="v", fill=None, outline=INK, ow=8, alpha=255, radial=None):
    m = mask_poly(img.size, pts)
    remap_mask(img, m, stops, direction, fill, alpha, radial)
    if outline and ow:
        ImageDraw.Draw(img).line(list(pts) + [pts[0]], fill=outline, width=ow, joint="curve")


def draw_ell(img, box, stops=None, direction="v", fill=None, outline=INK, ow=8, alpha=255, radial=None):
    m = mask_ell(img.size, box)
    remap_mask(img, m, stops, direction, fill, alpha, radial)
    if outline and ow:
        ImageDraw.Draw(img).ellipse(box, outline=outline, width=ow)


def draw_rrect(img, box, radius, stops=None, direction="v", fill=None, outline=INK, ow=8, alpha=255, radial=None):
    m = mask_rrect(img.size, box, radius)
    remap_mask(img, m, stops, direction, fill, alpha, radial)
    if outline and ow:
        ImageDraw.Draw(img).rounded_rectangle(box, radius=radius, outline=outline, width=ow)


def overlay_ell(img, box, fill, alpha=None):
    a = fill[3] if len(fill) == 4 else (alpha if alpha is not None else 255)
    m = mask_ell(img.size, box)
    remap_mask(img, m, fill=fill[:3], alpha=a)


def overlay_poly(img, pts, fill, alpha=None):
    a = fill[3] if len(fill) == 4 else (alpha if alpha is not None else 255)
    m = mask_poly(img.size, pts)
    remap_mask(img, m, fill=fill[:3], alpha=a)


def overlay_line(img, pts, fill, width, closed=False):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    seq = list(pts) + ([pts[0]] if closed else [])
    d.line(seq, fill=fill, width=width, joint="curve")
    img.alpha_composite(layer)


def outline_poly(img, pts, color=INK, ow=8):
    ImageDraw.Draw(img).line(list(pts) + [pts[0]], fill=color, width=ow, joint="curve")


def soft_layer(img, draw_fn, blur=0):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(layer))
    if blur:
        layer = layer.filter(ImageFilter.GaussianBlur(blur))
    img.alpha_composite(layer)


# ---------------------------------------------------------------------------
# Геометрия
# ---------------------------------------------------------------------------
def round_poly(pts, r, n=6):
    out = []
    m = len(pts)
    for i in range(m):
        p0 = pts[(i - 1) % m]
        p1 = pts[i]
        p2 = pts[(i + 1) % m]
        v1 = (p0[0] - p1[0], p0[1] - p1[1])
        v2 = (p2[0] - p1[0], p2[1] - p1[1])
        l1 = math.hypot(*v1) or 1.0
        l2 = math.hypot(*v2) or 1.0
        r1 = min(r, l1 * 0.45)
        r2 = min(r, l2 * 0.45)
        a = (p1[0] + v1[0] / l1 * r1, p1[1] + v1[1] / l1 * r1)
        b = (p1[0] + v2[0] / l2 * r2, p1[1] + v2[1] / l2 * r2)
        for k in range(n + 1):
            t = k / n
            x = (1 - t) ** 2 * a[0] + 2 * (1 - t) * t * p1[0] + t * t * b[0]
            y = (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * p1[1] + t * t * b[1]
            out.append((x, y))
    return out


def capsule_pts(p1, p2, r, n=18):
    a = math.atan2(p2[1] - p1[1], p2[0] - p1[0])
    pts = []
    for i in range(n + 1):
        t = a - math.pi / 2 + math.pi * i / n
        pts.append((p2[0] + math.cos(t) * r, p2[1] + math.sin(t) * r))
    for i in range(n + 1):
        t = a + math.pi / 2 + math.pi * i / n
        pts.append((p1[0] + math.cos(t) * r, p1[1] + math.sin(t) * r))
    return pts


def rot_ell_pts(cx, cy, rx, ry, deg, n=40):
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x, y = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return pts


def lump_pts(cx, cy, rx, ry, seed, n=9, jitter=0.18, rot=0.0):
    rnd = random.Random(seed)
    pts = []
    for i in range(n):
        a = rot + 2 * math.pi * i / n + rnd.uniform(-0.16, 0.16)
        k = 1.0 + rnd.uniform(-jitter, jitter)
        pts.append((cx + math.cos(a) * rx * k, cy + math.sin(a) * ry * k))
    return round_poly(pts, min(rx, ry) * 0.40, 4)


def bez(p0, p1, p2, p3, n=14):
    pts = []
    for i in range(n):
        t = i / n
        u = 1 - t
        pts.append(
            (
                u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
                u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1],
            )
        )
    return pts


def flame_pts(cx, cy, w, h, sway=0.0, n=12):
    tip = (cx + sway, cy - h)
    pts = [tip]
    pts += bez(tip, (cx + sway + w * 0.35, cy - h * 0.70), (cx + w * 1.05, cy - h * 0.48), (cx + w * 0.84, cy - h * 0.14), n)
    pts += bez((cx + w * 0.84, cy - h * 0.14), (cx + w * 0.72, cy + h * 0.18), (cx - w * 0.72, cy + h * 0.18), (cx - w * 0.84, cy - h * 0.14), n + 4)
    pts += bez((cx - w * 0.84, cy - h * 0.14), (cx - w * 1.05, cy - h * 0.48), (cx + sway - w * 0.35, cy - h * 0.70), tip, n)
    return pts


def mound_pts(cx, base_y, half_w, h1, h2):
    top = []
    for i in range(49):
        x = -half_w + 2 * half_w * i / 48
        prof = h1 * math.exp(-((x + half_w * 0.42) / (half_w * 0.46)) ** 2) + h2 * math.exp(-((x - half_w * 0.38) / (half_w * 0.40)) ** 2)
        edge = max(0.0, 1 - (abs(x) / half_w) ** 4)
        top.append((cx + x, base_y - prof * edge))
    right, left = top[-1], top[0]
    bottom = []
    for i in range(1, 24):
        t = i / 24
        bottom.append((right[0] + (left[0] - right[0]) * t, base_y + math.sin(math.pi * t) * 14))
    return top + bottom


def sparkle(img, cx, cy, r, fill=(255, 255, 255, 240), rot=0):
    pts = []
    for i in range(8):
        a = math.radians(rot + i * 45)
        rad = r if i % 2 == 0 else r * 0.24
        pts.append((cx + math.cos(a) * rad, cy + math.sin(a) * rad))
    overlay_poly(img, pts, fill, fill[3] if len(fill) == 4 else 255)


def gloss_ell(img, box, alpha=110, color=(255, 255, 255)):
    overlay_ell(img, box, col(color, alpha))


# ---------------------------------------------------------------------------
# Изометрический куб
# ---------------------------------------------------------------------------
class IsoCube:
    def __init__(self, cx, cy, w, h, sh):
        self.w, self.h, self.sh = w, h, sh
        self.cy0 = cy - sh / 2
        self.N = (cx, self.cy0 - h)
        self.E = (cx + w, self.cy0)
        self.S = (cx, self.cy0 + h)
        self.W = (cx - w, self.cy0)

    def top(self, u, v):
        return (
            self.N[0] + u * (self.E[0] - self.N[0]) + v * (self.W[0] - self.N[0]),
            self.N[1] + u * (self.E[1] - self.N[1]) + v * (self.W[1] - self.N[1]),
        )

    def left(self, u, v):
        return (
            self.W[0] + u * (self.S[0] - self.W[0]),
            self.W[1] + u * (self.S[1] - self.W[1]) + v * self.sh,
        )

    def right(self, u, v):
        return (
            self.S[0] + u * (self.E[0] - self.S[0]),
            self.S[1] + u * (self.E[1] - self.S[1]) + v * self.sh,
        )

    def quad(self, fn, u0, v0, u1, v1):
        return [fn(u0, v0), fn(u1, v0), fn(u1, v1), fn(u0, v1)]


def iso_block(img, cx, cy, w, h, sh, pal, detail=None, ow=8, outline=INK, alpha=255):
    c = IsoCube(cx, cy, w, h, sh)
    top_pal, left_pal, right_pal = pal
    draw_poly(img, [c.N, c.E, c.S, c.W], [(0, top_pal[0]), (1, top_pal[1])], "d", outline=None, alpha=alpha)
    draw_poly(img, [c.W, c.S, c.S and (c.S[0], c.S[1] + sh), (c.W[0], c.W[1] + sh)], [(0, left_pal[0]), (1, left_pal[1])], "v", outline=None, alpha=alpha)
    draw_poly(img, [c.S, c.E, (c.E[0], c.E[1] + sh), (c.S[0], c.S[1] + sh)], [(0, right_pal[0]), (1, right_pal[1])], "v", outline=None, alpha=alpha)
    if detail:
        detail(img, c)
    outline_poly(img, [c.N, c.E, (c.E[0], c.E[1] + sh), (c.S[0], c.S[1] + sh), (c.W[0], c.W[1] + sh), c.W], outline, ow)
    d = ImageDraw.Draw(img)
    d.line([c.W, c.S, c.E], fill=outline, width=ow, joint="curve")
    d.line([c.S, (c.S[0], c.S[1] + sh)], fill=outline, width=ow)
    return c


def sheen_detail(img, c, top_alpha=46, side_alpha=34, violet=False):
    cl = (232, 220, 255, violet and 70 or side_alpha)
    overlay_poly(img, [c.left(0.05, 0.06), c.left(0.30, 0.06), c.left(0.15, 0.94), c.left(0.05, 0.94)], cl)
    overlay_poly(img, [c.left(0.40, 0.06), c.left(0.47, 0.06), c.left(0.32, 0.94), c.left(0.25, 0.94)], cl[:3] + (int(cl[3] * 0.7),))
    overlay_poly(img, [c.top(0.10, 0.55), c.top(0.34, 0.16), c.top(0.48, 0.24), c.top(0.24, 0.63)], col((255, 255, 255), top_alpha))
    overlay_poly(img, [c.right(0.12, 0.08), c.right(0.24, 0.08), c.right(0.10, 0.9), c.right(0.03, 0.9)], col((255, 255, 255), 18))


def rivets_detail(img, c, color=(255, 255, 255, 110)):
    for u, v in ((0.22, 0.50), (0.78, 0.50), (0.50, 0.22), (0.50, 0.78)):
        x, y = c.top(u, v)
        overlay_ell(img, (x - 8, y - 5, x + 8, y + 5), color)
        overlay_ell(img, (x - 4, y - 5, x + 2, y - 1), (255, 255, 255, 190))


def make_metal_detail(violet=False, rivets=True, extra=None):
    def fn(img, c):
        sheen_detail(img, c, violet=violet)
        if rivets:
            rivets_detail(img, c)
        if extra:
            extra(img, c)
    return fn


def make_ore_detail(blob_pal, spots=None):
    light, mid, dark = blob_pal

    def fn(img, c):
        spots_use = spots or [
            ("l", 0.30, 0.34, 0.17),
            ("l", 0.68, 0.60, 0.18),
            ("l", 0.34, 0.82, 0.12),
            ("r", 0.30, 0.40, 0.17),
            ("r", 0.66, 0.74, 0.15),
            ("r", 0.64, 0.20, 0.10),
            ("t", 0.40, 0.42, 0.13),
            ("t", 0.66, 0.60, 0.10),
        ]
        for face, u, v, r in spots_use:
            if face == "t":
                px, py = c.top(u, v)
                rx, ry = r * c.w, r * c.w * 0.62
            elif face == "l":
                px, py = c.left(u, v)
                rx, ry = r * c.w, r * c.w * 0.95
            else:
                px, py = c.right(u, v)
                rx, ry = r * c.w, r * c.w * 0.95
            box = (px - rx, py - ry, px + rx, py + ry)
            draw_ell(img, box, stops=[(0, light), (0.55, mid), (1, dark)], direction="v", outline=INK, ow=6)
            overlay_ell(img, (px - rx * 0.55, py - ry * 0.62, px - rx * 0.02, py - ry * 0.12), col(lighten(light, 0.45), 190))
    return fn


# ---------------------------------------------------------------------------
# Блоки и руды
# ---------------------------------------------------------------------------
STONE_PAL = (
    ((190, 197, 208), (146, 154, 168)),
    ((156, 164, 178), (112, 120, 136)),
    ((112, 120, 136), (72, 80, 96)),
)


def icon_ore(img, blob_pal, spots=None):
    def stone_detail(im, c):
        overlay_poly(im, [c.top(0.10, 0.55), c.top(0.34, 0.16), c.top(0.48, 0.24), c.top(0.24, 0.63)], col((255, 255, 255), 40))
        # лёгкие сколы на камне
        overlay_poly(im, [c.left(0.60, 0.72), c.left(0.82, 0.78), c.left(0.70, 0.92), c.left(0.52, 0.88)], col(darken(blob_pal[2], 0.35), 70))
    iso_block(img, 256, 250, 150, 90, 150, STONE_PAL, stone_detail)
    ore_detail = make_ore_detail(blob_pal, spots)
    ore_detail(img, IsoCube(256, 250, 150, 90, 150))


ORE_SPECS = {
    "coalore": (((112, 120, 142), (56, 60, 78), (24, 26, 38)), None),
    "copperore": (((255, 196, 150), (236, 132, 78), (170, 76, 40)), None),
    "ironore": (((255, 236, 214), (226, 188, 150), (160, 118, 88)), None),
    "lapisore": (((140, 180, 255), (60, 106, 228), (26, 52, 160)), None),
    "quartzore": (((255, 255, 255), (240, 232, 218), (186, 172, 152)), None),
    "redore": (((255, 140, 128), (230, 50, 58), (150, 18, 34)), None),
    "goldore": (((255, 246, 166), (250, 200, 72), (190, 126, 26)), None),
    "diaore": (((206, 252, 255), (96, 224, 246), (34, 152, 206)), None),
    "emore": (((176, 252, 200), (64, 214, 134), (20, 146, 88)), None),
}


def icon_coalblock(img):
    pal = (
        ((136, 144, 166), (76, 82, 104)),
        ((84, 90, 112), (46, 50, 68)),
        ((44, 48, 66), (24, 26, 40)),
    )

    def detail(im, c):
        overlay_poly(im, [c.left(0.10, 0.12), c.left(0.48, 0.12), c.left(0.30, 0.62), c.left(0.08, 0.54)], col((255, 255, 255), 40))
        overlay_poly(im, [c.left(0.58, 0.50), c.left(0.86, 0.58), c.left(0.70, 0.92), c.left(0.44, 0.86)], col((0, 0, 0), 46))
        overlay_poly(im, [c.right(0.16, 0.16), c.right(0.52, 0.22), c.right(0.34, 0.66), c.right(0.10, 0.54)], col((255, 255, 255), 28))
        overlay_poly(im, [c.top(0.12, 0.56), c.top(0.36, 0.14), c.top(0.50, 0.26), c.top(0.26, 0.66)], col((255, 255, 255), 44))
        sparkle(im, c.top(0.34, 0.34)[0], c.top(0.34, 0.34)[1], 22, col((220, 232, 255), 200))

    iso_block(img, 256, 250, 150, 90, 150, pal, detail)


def icon_lapblock(img):
    pal = (
        ((132, 180, 255), (52, 102, 232)),
        ((64, 114, 238), (26, 66, 182)),
        ((26, 62, 172), (14, 38, 118)),
    )

    def detail(im, c):
        sheen_detail(im, c, top_alpha=50, side_alpha=30)
        rnd = random.Random(7)
        for face, n in ((c.left, 9), (c.right, 7), (c.top, 5)):
            for _ in range(n):
                u = rnd.uniform(0.14, 0.86)
                v = rnd.uniform(0.14, 0.86)
                x, y = face(u, v)
                r = rnd.uniform(5, 10)
                overlay_ell(im, (x - r, y - r * 0.75, x + r, y + r * 0.75), col((255, 220, 120), 210))
                overlay_ell(im, (x - r * 0.5, y - r * 0.55, x, y - r * 0.1), col((255, 250, 220), 220))

    iso_block(img, 256, 250, 150, 90, 150, pal, detail)


def icon_qblock(img):
    pal = (
        ((255, 255, 255), (240, 236, 228)),
        ((244, 240, 232), (204, 196, 184)),
        ((200, 192, 180), (156, 146, 134)),
    )

    def detail(im, c):
        sheen_detail(im, c, top_alpha=70, side_alpha=46, violet=True)
        for pts in (
            [c.left(0.10, 0.30), c.left(0.32, 0.46), c.left(0.56, 0.38), c.left(0.86, 0.56)],
            [c.left(0.16, 0.76), c.left(0.42, 0.64), c.left(0.66, 0.82)],
            [c.right(0.12, 0.30), c.right(0.40, 0.50), c.right(0.72, 0.42), c.right(0.90, 0.60)],
            [c.right(0.20, 0.78), c.right(0.50, 0.66), c.right(0.74, 0.84)],
        ):
            overlay_line(im, pts, col((150, 138, 124), 95), 8)
        rivets_detail(im, c, col((255, 255, 255), 150))

    iso_block(img, 256, 250, 150, 90, 150, pal, detail)


def icon_redblock(img):
    pal = (
        ((255, 142, 120), (234, 56, 60)),
        ((238, 64, 68), (170, 24, 40)),
        ((164, 24, 36), (106, 12, 28)),
    )

    def detail(im, c):
        sheen_detail(im, c, top_alpha=54, side_alpha=34)
        for pts, a in (
            ([c.left(0.12, 0.22), c.left(0.36, 0.42), c.left(0.64, 0.34), c.left(0.86, 0.52)], 90),
            ([c.left(0.16, 0.74), c.left(0.46, 0.60), c.left(0.78, 0.78)], 80),
            ([c.right(0.12, 0.34), c.right(0.38, 0.52), c.right(0.70, 0.44), c.right(0.88, 0.62)], 70),
        ):
            overlay_line(im, pts, col((255, 170, 150), a), 9)
        for x, y in (c.left(0.30, 0.56), c.left(0.64, 0.78), c.right(0.30, 0.70), c.right(0.68, 0.28)):
            overlay_ell(im, (x - 9, y - 7, x + 9, y + 7), col((255, 210, 190), 190))
        rivets_detail(im, c, col((255, 220, 200), 120))

    iso_block(img, 256, 250, 150, 90, 150, pal, detail)


def icon_dblock(img):
    pal = (
        ((212, 253, 255), (96, 222, 244)),
        ((108, 226, 246), (42, 164, 212)),
        ((36, 148, 198), (18, 102, 156)),
    )

    def detail(im, c):
        overlay_poly(im, [c.left(0.14, 0.10), c.left(0.52, 0.10), c.left(0.34, 0.90), c.left(0.10, 0.90)], col((255, 255, 255), 44))
        overlay_poly(im, [c.left(0.64, 0.10), c.left(0.88, 0.10), c.left(0.68, 0.90), c.left(0.50, 0.90)], col((255, 255, 255), 24))
        overlay_poly(im, [c.right(0.16, 0.24), c.right(0.54, 0.24), c.right(0.80, 0.80), c.right(0.42, 0.80)], col((255, 255, 255), 24))
        overlay_line(im, [c.left(0.52, 0.10), c.left(0.34, 0.90)], col((10, 90, 140), 80), 6)
        overlay_line(im, [c.right(0.54, 0.24), c.right(0.80, 0.80)], col((10, 70, 120), 80), 6)
        overlay_poly(im, [c.top(0.12, 0.54), c.top(0.36, 0.14), c.top(0.50, 0.24), c.top(0.26, 0.64)], col((255, 255, 255), 66))
        sparkle(im, c.top(0.36, 0.34)[0], c.top(0.36, 0.34)[1], 26, (255, 255, 255, 235))
        sparkle(im, c.left(0.74, 0.34)[0], c.left(0.74, 0.34)[1], 15, (255, 255, 255, 220))

    iso_block(img, 256, 250, 150, 90, 150, pal, detail)


def icon_eblock(img):
    pal = (
        ((176, 252, 200), (64, 214, 134)),
        ((76, 218, 142), (26, 166, 100)),
        ((26, 152, 96), (12, 106, 68)),
    )

    def detail(im, c):
        overlay_poly(im, [c.left(0.14, 0.10), c.left(0.52, 0.10), c.left(0.34, 0.90), c.left(0.10, 0.90)], col((255, 255, 255), 42))
        overlay_poly(im, [c.left(0.64, 0.10), c.left(0.88, 0.10), c.left(0.68, 0.90), c.left(0.50, 0.90)], col((255, 255, 255), 22))
        overlay_poly(im, [c.right(0.16, 0.24), c.right(0.54, 0.24), c.right(0.80, 0.80), c.right(0.42, 0.80)], col((255, 255, 255), 22))
        overlay_line(im, [c.left(0.52, 0.10), c.left(0.34, 0.90)], col((8, 84, 52), 85), 6)
        overlay_line(im, [c.right(0.54, 0.24), c.right(0.80, 0.80)], col((8, 64, 42), 85), 6)
        overlay_poly(im, [c.top(0.12, 0.54), c.top(0.36, 0.14), c.top(0.50, 0.24), c.top(0.26, 0.64)], col((255, 255, 255), 64))
        sparkle(im, c.top(0.38, 0.34)[0], c.top(0.38, 0.34)[1], 25, (255, 255, 255, 235))
        sparkle(im, c.right(0.30, 0.50)[0], c.right(0.30, 0.50)[1], 14, (230, 255, 236, 210))

    iso_block(img, 256, 250, 150, 90, 150, pal, detail)


def icon_iblock(img):
    pal = (
        ((248, 251, 255), (204, 212, 224)),
        ((216, 224, 236), (164, 174, 192)),
        ((158, 170, 188), (106, 118, 138)),
    )

    def detail(im, c):
        sheen_detail(im, c, top_alpha=70, side_alpha=52, violet=True)
        rivets_detail(im, c, col((255, 255, 255), 170))
        overlay_line(im, [c.left(0.5, 0.14), c.left(0.5, 0.86)], col((70, 82, 102), 70), 6)
        overlay_line(im, [c.right(0.5, 0.14), c.right(0.5, 0.86)], col((50, 62, 82), 70), 6)
        sparkle(im, c.top(0.30, 0.34)[0], c.top(0.30, 0.34)[1], 24, (255, 255, 255, 240))

    iso_block(img, 256, 250, 150, 90, 150, pal, detail)


def icon_gblock(img):
    pal = (
        ((255, 248, 190), (255, 214, 96)),
        ((255, 218, 94), (220, 156, 42)),
        ((202, 142, 38), (150, 94, 18)),
    )

    def detail(im, c):
        sheen_detail(im, c, top_alpha=80, side_alpha=46, violet=True)
        rivets_detail(im, c, col((120, 76, 14), 120))
        overlay_poly(im, [c.left(0.50, 0.14), c.left(0.62, 0.14), c.left(0.46, 0.86), c.left(0.36, 0.86)], col((255, 255, 255), 46))
        sparkle(im, c.top(0.34, 0.34)[0], c.top(0.34, 0.34)[1], 28, (255, 255, 255, 240))

    iso_block(img, 256, 250, 150, 90, 150, pal, detail)


def icon_cublock(img):
    pal = (
        ((255, 208, 162), (240, 150, 96)),
        ((238, 152, 98), (190, 102, 56)),
        ((180, 96, 54), (126, 64, 34)),
    )

    def detail(im, c):
        sheen_detail(im, c, top_alpha=66, side_alpha=44, violet=True)
        rivets_detail(im, c, col((255, 226, 196), 130))
        rnd = random.Random(21)
        for face, n in ((c.left, 6), (c.right, 5)):
            for _ in range(n):
                x, y = face(rnd.uniform(0.16, 0.84), rnd.uniform(0.18, 0.82))
                r = rnd.uniform(7, 15)
                overlay_ell(im, (x - r, y - r * 0.78, x + r, y + r * 0.78), col((104, 226, 190), 150))
                overlay_ell(im, (x - r * 0.5, y - r * 0.45, x, y), col((190, 255, 228), 150))

    iso_block(img, 256, 250, 150, 90, 150, pal, detail)


def icon_nblock(img):
    pal = (
        ((158, 142, 162), (98, 84, 100)),
        ((100, 86, 102), (62, 52, 68)),
        ((60, 50, 66), (32, 26, 40)),
    )

    def detail(im, c):
        sheen_detail(im, c, top_alpha=54, side_alpha=42, violet=True)
        rivets_detail(im, c, col((210, 196, 226), 110))
        overlay_line(im, [c.left(0.5, 0.14), c.left(0.5, 0.86)], col((20, 16, 28), 80), 6)
        overlay_line(im, [c.right(0.5, 0.14), c.right(0.5, 0.86)], col((20, 16, 28), 80), 6)
        sparkle(im, c.top(0.34, 0.36)[0], c.top(0.34, 0.36)[1], 20, (224, 208, 255, 210))

    iso_block(img, 256, 250, 150, 90, 150, pal, detail)


def icon_planks(img):
    pal = (
        ((240, 206, 148), (212, 172, 108)),
        ((204, 154, 92), (164, 116, 64)),
        ((160, 112, 64), (122, 80, 42)),
    )

    def detail(im, c):
        for fn, a in ((c.left, 130), (c.right, 110)):
            for v in (0.36, 0.68):
                overlay_line(im, [fn(0.03, v), fn(0.97, v)], col((96, 58, 26), a), 7)
            overlay_line(im, [fn(0.36, 0.0), fn(0.36, 0.36)], col((96, 58, 26), a), 6)
            overlay_line(im, [fn(0.68, 0.36), fn(0.68, 0.68)], col((96, 58, 26), a), 6)
            overlay_line(im, [fn(0.28, 0.68), fn(0.28, 1.0)], col((96, 58, 26), a), 6)
        overlay_line(im, [c.top(0.05, 0.5), c.top(0.95, 0.5)], col((140, 96, 46), 110), 6)
        overlay_line(im, [c.top(0.32, 0.05), c.top(0.32, 0.5)], col((140, 96, 46), 110), 6)
        overlay_line(im, [c.top(0.68, 0.5), c.top(0.68, 0.95)], col((140, 96, 46), 110), 6)
        for u, v in ((0.14, 0.20), (0.42, 0.78), (0.80, 0.28)):
            x, y = c.top(u, v)
            overlay_ell(im, (x - 6, y - 4, x + 6, y + 4), col((110, 70, 32), 150))
        overlay_poly(im, [c.top(0.08, 0.56), c.top(0.26, 0.2), c.top(0.36, 0.28), c.top(0.18, 0.64)], col((255, 255, 255), 46))
        overlay_poly(im, [c.left(0.05, 0.06), c.left(0.2, 0.06), c.left(0.1, 0.34), c.left(0.05, 0.34)], col((255, 255, 255), 34))

    iso_block(img, 256, 250, 150, 90, 150, pal, detail)


def icon_dirt(img):
    pal = (
        ((134, 220, 118), (76, 176, 92)),
        ((164, 118, 80), (120, 82, 54)),
        ((122, 86, 58), (86, 58, 40)),
    )

    def detail(im, c):
        # травинки и росток на верхней грани
        for face, spots in (
            (c.left, ((0.28, 0.34, 0.07), (0.64, 0.62, 0.08), (0.42, 0.82, 0.055))),
            (c.right, ((0.34, 0.42, 0.07), (0.68, 0.70, 0.06))),
        ):
            for u, v, r in spots:
                x, y = face(u, v)
                overlay_ell(im, (x - r * c.w, y - r * c.w * 0.8, x + r * c.w, y + r * c.w * 0.8), col((110, 74, 48), 120))
                overlay_ell(im, (x - r * c.w * 0.6, y - r * c.w * 0.55, x + r * c.w * 0.2, y - r * c.w * 0.05), col((210, 164, 120), 110))
        overlay_line(im, [c.left(0.56, 0.44), c.left(0.64, 0.56), c.left(0.60, 0.70)], col((84, 56, 36), 120), 7)
        overlay_line(im, [c.right(0.20, 0.30), c.right(0.30, 0.46), c.right(0.24, 0.60)], col((70, 46, 30), 120), 7)
        overlay_poly(im, [c.top(0.08, 0.54), c.top(0.30, 0.16), c.top(0.42, 0.24), c.top(0.20, 0.62)], col((255, 255, 255), 40))
        bx, by = c.top(0.5, 0.5)
        # росток: стебель и два листика
        overlay_line(im, [(bx, by - 4), (bx + 4, by - 46)], col((52, 128, 62), 255), 11)
        overlay_poly(im, [(bx + 2, by - 40), (bx + 46, by - 62), (bx + 28, by - 32)], (112, 222, 118), 255)
        overlay_poly(im, [(bx, by - 40), (bx - 44, by - 64), (bx - 28, by - 34)], (98, 206, 108), 255)
        overlay_ell(im, (bx - 2, by - 46, bx + 16, by - 34), col((176, 250, 170), 170))

    iso_block(img, 256, 250, 150, 90, 150, pal, detail)


def icon_sand(img):
    pal = (
        ((255, 238, 174), (244, 216, 140)),
        ((250, 222, 148), (216, 186, 112)),
        ((214, 184, 112), (176, 146, 82)),
    )

    def detail(im, c):
        for fn, a in ((c.left, 110), (c.right, 90)):
            overlay_line(im, [fn(0.08, 0.32), fn(0.28, 0.24), fn(0.50, 0.32), fn(0.72, 0.24), fn(0.92, 0.32)], col((186, 146, 76), a), 8)
            overlay_line(im, [fn(0.08, 0.70), fn(0.30, 0.62), fn(0.54, 0.70), fn(0.78, 0.62), fn(0.94, 0.70)], col((186, 146, 76), a), 8)
        overlay_line(im, [c.top(0.12, 0.42), c.top(0.30, 0.58), c.top(0.52, 0.44), c.top(0.74, 0.60), c.top(0.90, 0.46)], col((206, 170, 96), 100), 8)
        overlay_poly(im, [c.top(0.10, 0.56), c.top(0.32, 0.16), c.top(0.44, 0.24), c.top(0.22, 0.64)], col((255, 255, 255), 60))
        overlay_poly(im, [c.left(0.05, 0.06), c.left(0.22, 0.06), c.left(0.10, 0.42), c.left(0.05, 0.42)], col((255, 255, 255), 44))
        rnd = random.Random(4)
        for face in (c.left, c.right, c.top):
            for _ in range(6):
                x, y = face(rnd.uniform(0.15, 0.85), rnd.uniform(0.15, 0.85))
                overlay_ell(im, (x - 5, y - 4, x + 5, y + 4), col((255, 250, 214), 170))
        sparkle(im, c.top(0.36, 0.36)[0], c.top(0.36, 0.36)[1], 20, (255, 255, 255, 230))

    iso_block(img, 256, 250, 150, 90, 150, pal, detail)


def icon_snowblock(img):
    pal = (
        ((252, 254, 255), (224, 240, 252)),
        ((232, 246, 255), (198, 224, 244)),
        ((190, 218, 242), (150, 188, 224)),
    )

    def detail(im, c):
        sheen_detail(im, c, top_alpha=90, side_alpha=56, violet=True)
        x, y = c.left(0.5, 0.5)
        for ang in (0, 60, 120):
            a = math.radians(ang)
            dx, dy = math.cos(a) * 46, math.sin(a) * 46
            overlay_line(im, [(x - dx, y - dy), (x + dx, y + dy)], col((104, 164, 216), 190), 10)
            for sgn in (-1, 1):
                bx, by = x + dx * 0.62 * sgn, y + dy * 0.62 * sgn
                for da in (-40, 40):
                    aa = a + math.radians(180 + da if sgn > 0 else da)
                    overlay_line(im, [(bx, by), (bx + math.cos(aa) * 20, by + math.sin(aa) * 20)], col((104, 164, 216), 190), 8)
        overlay_ell(im, (x - 9, y - 9, x + 9, y + 9), col((255, 255, 255), 240))
        for fx, fy in ((0.3, 0.3), (0.72, 0.72)):
            px, py = c.right(fx, fy)
            overlay_ell(im, (px - 12, py - 9, px + 12, py + 9), col((255, 255, 255), 120))
        sparkle(im, c.top(0.36, 0.34)[0], c.top(0.36, 0.34)[1], 22, (255, 255, 255, 240))

    iso_block(img, 256, 250, 150, 90, 150, pal, detail)


def icon_glass(img):
    pal = (
        ((236, 252, 255), (196, 234, 248)),
        ((190, 234, 250), (146, 206, 236)),
        ((140, 200, 232), (100, 164, 208)),
    )

    def detail(im, c):
        overlay_poly(im, [c.left(0.06, 0.10), c.left(0.34, 0.10), c.left(0.18, 0.9), c.left(0.06, 0.9)], col((255, 255, 255), 130))
        overlay_poly(im, [c.left(0.48, 0.10), c.left(0.56, 0.10), c.left(0.40, 0.9), c.left(0.32, 0.9)], col((255, 255, 255), 90))
        overlay_poly(im, [c.right(0.16, 0.12), c.right(0.38, 0.12), c.right(0.20, 0.62), c.right(0.10, 0.62)], col((255, 255, 255), 90))
        overlay_poly(im, [c.top(0.12, 0.54), c.top(0.36, 0.14), c.top(0.48, 0.24), c.top(0.24, 0.64)], col((255, 255, 255), 110))
        overlay_line(im, [c.left(0.5, 0.0), c.left(0.5, 1.0)], col((255, 255, 255), 90), 7)
        overlay_line(im, [c.left(0.0, 0.5), c.left(1.0, 0.5)], col((255, 255, 255), 70), 6)
        sparkle(im, c.top(0.66, 0.36)[0], c.top(0.66, 0.36)[1], 22, (255, 255, 255, 240))

    iso_block(img, 256, 250, 150, 90, 150, pal, detail, alpha=186)


def icon_debris(img):
    pal = (
        ((136, 100, 78), (94, 64, 48)),
        ((108, 76, 56), (68, 44, 34)),
        ((70, 46, 36), (42, 26, 22)),
    )

    def detail(im, c):
        for fn, a in ((c.left, 150), (c.right, 120)):
            overlay_line(im, [fn(0.10, 0.28), fn(0.36, 0.42), fn(0.62, 0.30), fn(0.90, 0.46)], col((48, 28, 20), a), 9)
            overlay_line(im, [fn(0.08, 0.70), fn(0.34, 0.58), fn(0.60, 0.74), fn(0.92, 0.62)], col((48, 28, 20), a), 9)
            overlay_line(im, [fn(0.14, 0.44), fn(0.30, 0.52), fn(0.44, 0.44), fn(0.58, 0.52)], col((214, 164, 104), 150), 7)
        overlay_line(im, [c.top(0.14, 0.42), c.top(0.34, 0.58), c.top(0.54, 0.42), c.top(0.78, 0.58), c.top(0.90, 0.46)], col((70, 44, 32), 130), 8)
        overlay_poly(im, [c.top(0.10, 0.56), c.top(0.34, 0.16), c.top(0.46, 0.24), c.top(0.22, 0.64)], col((255, 220, 170), 46))
        for u, v in ((0.26, 0.62), (0.70, 0.44), (0.74, 0.80)):
            x, y = c.left(u, v)
            overlay_ell(im, (x - 8, y - 6, x + 8, y + 6), col((255, 204, 118), 220))
            overlay_ell(im, (x - 4, y - 4, x, y), col((255, 246, 204), 220))

    iso_block(img, 256, 250, 150, 90, 150, pal, detail)


def icon_bedrock(img):
    pal = (
        ((132, 136, 154), (88, 92, 110)),
        ((92, 96, 114), (58, 62, 80)),
        ((60, 64, 82), (34, 36, 52)),
    )
    rnd = random.Random(99)
    cracks = []
    for face in ("l", "r", "t"):
        for _ in range(5):
            cracks.append((face, rnd.uniform(0.12, 0.86), rnd.uniform(0.12, 0.84), rnd.uniform(0, 6.28), rnd.uniform(26, 44)))

    def detail(im, c):
        faces = {"l": c.left, "r": c.right, "t": c.top}
        for face, u, v, ang, length in cracks:
            fn = faces[face]
            x, y = fn(u, v)
            x2, y2 = x + math.cos(ang) * length, y + math.sin(ang) * length * (0.55 if face == "t" else 1.0)
            overlay_line(im, [(x, y), ((x + x2) / 2 + 6, (y + y2) / 2 - 5), (x2, y2)], col((18, 18, 28), 150), 7)
        overlay_poly(im, [c.left(0.12, 0.14), c.left(0.44, 0.20), c.left(0.30, 0.52), c.left(0.08, 0.42)], col((255, 255, 255), 28))
        overlay_poly(im, [c.right(0.22, 0.56), c.right(0.56, 0.44), c.right(0.84, 0.66), c.right(0.50, 0.86)], col((0, 0, 0), 40))
        overlay_poly(im, [c.top(0.14, 0.54), c.top(0.36, 0.16), c.top(0.50, 0.26), c.top(0.28, 0.64)], col((255, 255, 255), 32))

    iso_block(img, 256, 250, 150, 90, 150, pal, detail)
def load_font(size):
    for name in ("ariblk.ttf", "arialbd.ttf", "segoeuib.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except Exception:
            pass
    return ImageFont.load_default()


# ---------------------------------------------------------------------------
# Слитки, самоцветы, кристаллы, сферы, яблоки
# ---------------------------------------------------------------------------
def ingot_icon(img, pal):
    cx, cy = 256, 264
    pts = round_poly([(cx - 140, cy + 84), (cx - 92, cy - 62), (cx + 92, cy - 62), (cx + 140, cy + 84)], 36, 7)
    draw_poly(img, pts, stops=[(0, pal["light"]), (0.5, pal["mid"]), (1, pal["dark"])], direction="d", ow=10)
    top = round_poly([(cx - 82, cy - 40), (cx + 82, cy - 40), (cx + 110, cy + 12), (cx - 110, cy + 12)], 20, 6)
    overlay_poly(img, top, col(pal["top"], 185))
    overlay_poly(img, [(cx - 76, cy + 5), (cx - 30, cy - 42), (cx + 4, cy - 42), (cx - 42, cy + 5)], col((255, 255, 255), 95))
    overlay_poly(img, [(cx + 48, cy + 5), (cx + 72, cy - 19), (cx + 94, cy - 19), (cx + 70, cy + 5)], col((255, 255, 255), 70))
    overlay_line(img, [(cx - 104, cy + 58), (cx + 112, cy + 58)], col(pal["dark"], 105), 7)
    sparkle(img, cx + 110, cy - 54, 22, (255, 255, 255, 235))


INGOT_PALS = {
    "copper": {"light": (255, 198, 148), "top": (255, 228, 196), "mid": (236, 126, 74), "dark": (154, 66, 34)},
    "iron": {"light": (252, 253, 255), "top": (255, 255, 255), "mid": (190, 200, 216), "dark": (110, 122, 144)},
    "gold": {"light": (255, 245, 172), "top": (255, 253, 214), "mid": (250, 196, 64), "dark": (172, 108, 20)},
    "neth": {"light": (144, 128, 138), "top": (182, 166, 178), "mid": (86, 72, 82), "dark": (42, 32, 42)},
}


def gem_icon(img, pal, cx=256, cy=268, s=1.0, ow=9, spark=True):
    TL = (cx - 94 * s, cy - 28 * s)
    T1 = (cx - 48 * s, cy - 96 * s)
    T2 = (cx + 48 * s, cy - 96 * s)
    TR = (cx + 94 * s, cy - 28 * s)
    G1 = (cx - 32 * s, cy - 28 * s)
    G2 = (cx + 32 * s, cy - 28 * s)
    B = (cx, cy + 108 * s)
    facets = [
        ([TL, T1, G1], pal["f1a"], pal["f1b"]),
        ([T1, T2, G2, G1], pal["f2a"], pal["f2b"]),
        ([T2, TR, G2], pal["f3a"], pal["f3b"]),
        ([TL, G1, B], pal["f4a"], pal["f4b"]),
        ([G1, G2, B], pal["f5a"], pal["f5b"]),
        ([G2, TR, B], pal["f6a"], pal["f6b"]),
    ]
    for pts, c1, c2 in facets:
        draw_poly(img, pts, [(0, c1), (1, c2)], "v", outline=None)
    lw = max(4, int(round(6 * s)))
    for a, b, al in ((T1, G1, 110), (T2, G2, 110), (TL, G1, 90), (TR, G2, 90), (G1, G2, 90), (G1, B, 80), (G2, B, 80)):
        overlay_line(img, [a, b], col(pal["line"], al), lw)
    overlay_poly(img, [(T1[0] + 8 * s, T1[1] + 20 * s), (T1[0] + 34 * s, T1[1] + 20 * s), (G1[0] + 22 * s, G1[1] - 12 * s), (G1[0] + 4 * s, G1[1] - 12 * s)], col((255, 255, 255), 125))
    overlay_ell(img, (T1[0] + 44 * s, T1[1] + 42 * s, T1[0] + 76 * s, T1[1] + 56 * s), col((255, 255, 255), 175))
    outline_poly(img, [TL, T1, T2, TR, B], INK, ow)
    if spark:
        sparkle(img, TR[0] + 34 * s, TR[1] - 42 * s, 24 * s, (255, 255, 255, 240))
        sparkle(img, TL[0] - 26 * s, TL[1] + 28 * s, 14 * s, col(pal["glint"], 230))


GEM_DIA = {
    "f1a": (190, 250, 255), "f1b": (112, 226, 250),
    "f2a": (228, 255, 255), "f2b": (150, 240, 255),
    "f3a": (112, 226, 250), "f3b": (64, 188, 238),
    "f4a": (84, 208, 244), "f4b": (44, 164, 220),
    "f5a": (140, 238, 250), "f5b": (70, 196, 234),
    "f6a": (40, 152, 212), "f6b": (20, 108, 172),
    "line": (12, 96, 150), "glint": (220, 255, 255),
}
GEM_EM = {
    "f1a": (150, 248, 184), "f1b": (72, 218, 142),
    "f2a": (210, 255, 226), "f2b": (120, 236, 166),
    "f3a": (84, 222, 146), "f3b": (34, 176, 108),
    "f4a": (58, 200, 128), "f4b": (24, 150, 92),
    "f5a": (104, 230, 152), "f5b": (52, 192, 120),
    "f6a": (26, 154, 96), "f6b": (12, 108, 68),
    "line": (8, 84, 52), "glint": (220, 255, 236),
}


def crystal_pts(cx, base_y, w, h, tilt):
    local = [(0, -h), (w * 0.5, -h * 0.72), (w * 0.5, 0), (0, 10), (-w * 0.5, 0), (-w * 0.5, -h * 0.72)]
    a = math.radians(tilt)
    ca, sa = math.cos(a), math.sin(a)
    return [(cx + x * ca - y * sa, base_y + x * sa + y * ca) for x, y in local]


def draw_crystal(img, cx, base_y, w, h, tilt, pal, ow=8):
    pts = crystal_pts(cx, base_y, w, h, tilt)
    tip, ur, lr, bm, ll, ul = pts
    draw_poly(img, pts, [(0, pal["mid"]), (1, pal["dark"])], "v", outline=None)
    draw_poly(img, [tip, ul, ll, bm], [(0, pal["light"]), (1, pal["mid"])], "v", outline=None)
    mx, my = (tip[0] + bm[0]) / 2, (tip[1] + bm[1]) / 2
    overlay_line(img, [ur, (mx + w * 0.16, my - h * 0.14)], col(pal["dark"], 140), 6)
    overlay_line(img, [tip, bm], col((255, 255, 255), 135), 7)
    overlay_line(img, [(tip[0] + 6, tip[1] + h * 0.16), (tip[0] + 6, tip[1] + h * 0.52)], col((255, 255, 255), 130), 8)
    outline_poly(img, pts, INK, ow)


def crystal_cluster(img, pal, specs, sparks=()):
    for cx, by, w, h, tilt in specs:
        draw_crystal(img, cx, by, w, h, tilt, pal)
    for sx, sy, sr in sparks:
        sparkle(img, sx, sy, sr, (255, 255, 255, 238))


def icon_amet(img):
    pal = {"light": (244, 210, 255), "mid": (176, 112, 240), "dark": (104, 56, 188)}
    crystal_cluster(img, pal, [
        (152, 398, 94, 192, -26),
        (362, 398, 96, 204, 26),
        (214, 412, 112, 286, -10),
        (304, 412, 106, 256, 14),
        (256, 424, 128, 356, 0),
    ], [(392, 120, 24), (126, 236, 15), (330, 66, 13)])


def icon_quartz(img):
    pal = {"light": (255, 255, 255), "mid": (240, 232, 216), "dark": (176, 160, 138)}
    crystal_cluster(img, pal, [
        (172, 402, 96, 204, -24),
        (342, 402, 96, 214, 24),
        (256, 420, 130, 352, 0),
    ], [(392, 132, 24), (122, 220, 15), (318, 76, 13)])


def pile_icon(img, pal, seed, spark, n=30):
    cx, base = 256, 406
    pts = mound_pts(cx, base, 158, 100, 112)
    draw_poly(img, pts, stops=[(0, pal["light"]), (0.42, pal["mid"]), (1, pal["dark"])], direction="v", ow=9)
    top = pts[:49]
    rnd = random.Random(seed)
    for _ in range(n):
        idx = rnd.uniform(0.06, 0.94) * 48
        i0 = min(47, int(idx))
        f = idx - i0
        ty = top[i0][1] * (1 - f) + top[i0 + 1][1] * f
        x = top[i0][0] * (1 - f) + top[i0 + 1][0] * f
        y = rnd.uniform(ty + 28, base - 6)
        if y <= ty + 20:
            continue
        r = rnd.uniform(5, 11)
        c = lighten(pal["light"], 0.18) if rnd.random() < 0.5 else darken(pal["dark"], 0.12)
        overlay_ell(img, (x - r, y - r * 0.72, x + r, y + r * 0.72), col(c, 170))
    gloss_ell(img, (108, base - 76, 188, base - 36), 50)
    for sx, sy, sr in ((cx - 78, base - 128, 28), (cx + 94, base - 136, 20), (cx + 2, base - 160, 13)):
        sparkle(img, sx, sy, sr, col(spark, 240))


def icon_pearl(img):
    cx, cy, r = 256, 262, 146
    box = (cx - r, cy - r, cx + r, cy + r)
    draw_ell(img, box, radial=(cx - r * 0.3, cy - r * 0.34, r * 1.6, (216, 255, 240), (20, 148, 132)), outline=None)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.arc((cx - r * 0.78, cy - r * 0.7, cx + r * 0.7, cy + r * 0.92), 190, 330, fill=(220, 255, 242, 160), width=16)
    d.arc((cx - r * 0.62, cy - r * 0.3, cx + r * 0.85, cy + r * 0.86), 20, 140, fill=(10, 92, 92, 110), width=18)
    img.alpha_composite(layer)
    overlay_ell(img, (cx - r * 0.56, cy - r * 0.68, cx - r * 0.02, cy - r * 0.24), col((255, 255, 255), 170))
    overlay_ell(img, (cx - r * 0.74, cy - r * 0.24, cx - r * 0.58, cy - r * 0.04), col((255, 255, 255), 120))
    ImageDraw.Draw(img).ellipse(box, outline=INK, width=10)
    sparkle(img, cx + r * 0.64, cy - r * 0.72, 24, (255, 255, 255, 235))


def icon_eye(img):
    cx, cy, r = 256, 262, 146
    box = (cx - r, cy - r, cx + r, cy + r)
    draw_ell(img, box, radial=(cx - r * 0.25, cy - r * 0.3, r * 1.55, (198, 255, 216), (14, 126, 106)), outline=None)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.arc((cx - r * 0.82, cy - r * 0.82, cx + r * 0.82, cy + r * 0.82), 20, 150, fill=(8, 78, 74, 140), width=18)
    d.arc((cx - r * 0.8, cy - r * 0.8, cx + r * 0.8, cy + r * 0.8), 195, 300, fill=(190, 255, 220, 120), width=14)
    img.alpha_composite(layer)
    draw_ell(img, (cx - 64, cy - 90, cx + 64, cy + 90), stops=[(0, (94, 230, 172)), (1, (14, 124, 100))], direction="v", outline=col((8, 70, 62), 255), ow=9)
    draw_ell(img, (cx - 24, cy - 74, cx + 24, cy + 74), radial=(cx, cy - 10, 84, (12, 38, 38), (4, 14, 16)), outline=None)
    ImageDraw.Draw(img).ellipse((cx - 24, cy - 74, cx + 24, cy + 74), outline=col((6, 26, 26), 255), width=8)
    overlay_ell(img, (cx - 52, cy - 88, cx - 14, cy - 50), col((255, 255, 255), 190))
    overlay_ell(img, (cx - 8, cy + 46, cx + 12, cy + 66), col((190, 255, 220), 150))
    ImageDraw.Draw(img).ellipse(box, outline=INK, width=10)
    sparkle(img, cx + r * 0.66, cy - r * 0.68, 24, (230, 255, 236, 235))


def icon_egg(img):
    cx, cy = 256, 270
    pts = []
    for i in range(48):
        t = 2 * math.pi * i / 48
        pts.append((cx + 106 * math.sin(t) * (0.86 - 0.14 * math.cos(t)), cy - 142 * math.cos(t)))
    draw_poly(img, pts, stops=[(0, (122, 76, 162)), (0.45, (72, 40, 106)), (1, (34, 20, 58))], direction="v", ow=10)
    spots = [(-52, -34, 26, 20), (44, -62, 22, 18), (56, 34, 30, 24), (-36, 60, 24, 18), (-4, 4, 16, 13), (-66, 24, 14, 11)]
    for dx, dy, rx, ry in spots:
        overlay_ell(img, (cx + dx - rx, cy + dy - ry, cx + dx + rx, cy + dy + ry), col((238, 122, 228), 150))
        overlay_ell(img, (cx + dx - rx * 0.6, cy + dy - ry * 0.65, cx + dx + rx * 0.1, cy + dy), col((255, 200, 248), 170))
    gloss_ell(img, (cx - 78, cy - 98, cx - 30, cy - 40), 110)
    overlay_ell(img, (cx + 30, cy + 88, cx + 64, cy + 122), col((190, 150, 236), 90))
    outline_poly(img, pts, INK, 10)
    sparkle(img, cx + 92, cy - 126, 22, (255, 230, 255, 235))


def icon_lapis(img):
    cx, cy = 256, 262
    pts = round_poly([(cx - 132, cy + 10), (cx - 84, cy - 92), (cx + 36, cy - 108), (cx + 130, cy - 40), (cx + 110, cy + 76), (cx - 10, cy + 112), (cx - 100, cy + 84)], 44, 6)
    draw_poly(img, pts, stops=[(0, (146, 194, 255)), (0.45, (58, 104, 232)), (1, (24, 46, 148))], direction="d", ow=10)
    overlay_poly(img, [(cx - 96, cy - 10), (cx - 50, cy - 82), (cx + 24, cy - 52), (cx - 28, cy + 4)], col((176, 212, 255), 95))
    overlay_poly(img, [(cx + 44, cy - 76), (cx + 108, cy - 34), (cx + 74, cy + 10), (cx + 20, cy - 20)], col((150, 196, 255), 55))
    overlay_poly(img, [(cx - 74, cy + 44), (cx - 14, cy + 20), (cx + 20, cy + 84), (cx - 30, cy + 92)], col((16, 30, 110), 90))
    gloss_ell(img, (cx - 84, cy - 76, cx - 38, cy - 40), 130)
    rnd = random.Random(3)
    for _ in range(9):
        x = cx + rnd.uniform(-96, 96)
        y = cy + rnd.uniform(-70, 78)
        r = rnd.uniform(5, 9)
        overlay_ell(img, (x - r, y - r * 0.8, x + r, y + r * 0.8), col((255, 226, 136), 220))
    sparkle(img, cx + 92, cy - 84, 22, (255, 255, 255, 235))


def icon_scrap(img):
    cx, cy = 256, 262
    pts = round_poly([(cx - 128, cy - 10), (cx - 98, cy - 86), (cx - 22, cy - 60), (cx + 12, cy - 112), (cx + 92, cy - 78), (cx + 76, cy - 6), (cx + 130, cy + 44), (cx + 76, cy + 96), (cx + 14, cy + 74), (cx - 44, cy + 112), (cx - 78, cy + 46)], 22, 5)
    draw_poly(img, pts, stops=[(0, (198, 160, 134)), (0.5, (112, 84, 72)), (1, (46, 34, 38))], direction="d", ow=10)
    overlay_poly(img, [(cx - 94, cy - 30), (cx - 20, cy - 58), (cx - 4, cy - 14), (cx - 66, cy + 22)], col((238, 208, 182), 110))
    overlay_poly(img, [(cx + 22, cy - 78), (cx + 82, cy - 56), (cx + 62, cy - 8), (cx + 10, cy - 28)], col((238, 208, 182), 80))
    overlay_poly(img, [(cx + 10, cy + 30), (cx + 94, cy + 30), (cx + 62, cy + 78), (cx + 14, cy + 60)], col((22, 14, 20), 90))
    overlay_poly(img, [(cx - 56, cy + 42), (cx - 20, cy + 48), (cx - 38, cy + 90), (cx - 64, cy + 66)], col((22, 14, 20), 80))
    overlay_line(img, [(cx - 86, cy - 20), (cx - 36, cy - 40), (cx, cy - 10)], col((255, 236, 210), 130), 8)
    gloss_ell(img, (cx - 44, cy - 92, cx - 14, cy - 70), 130)
    sparkle(img, cx + 92, cy - 96, 22, (255, 236, 210, 235))


def icon_obs(img):
    cx, cy = 256, 262
    pts = round_poly([(cx - 128, cy + 10), (cx - 96, cy - 74), (cx - 28, cy - 124), (cx + 44, cy - 108), (cx + 112, cy - 46), (cx + 134, cy + 34), (cx + 66, cy + 112), (cx - 36, cy + 118), (cx - 104, cy + 74)], 26, 6)
    draw_poly(img, pts, stops=[(0, (126, 96, 190)), (0.45, (68, 46, 112)), (1, (26, 16, 46))], direction="d", ow=10)
    overlay_poly(img, [(cx - 92, cy - 44), (cx - 24, cy - 112), (cx + 18, cy - 76), (cx - 48, cy - 12)], col((198, 170, 250), 150))
    overlay_poly(img, [(cx - 48, cy - 12), (cx + 18, cy - 76), (cx + 86, cy - 38), (cx + 20, cy + 8)], col((152, 120, 216), 110))
    overlay_poly(img, [(cx - 90, cy + 20), (cx - 48, cy - 12), (cx + 20, cy + 8), (cx - 30, cy + 104), (cx - 84, cy + 64)], col((36, 22, 66), 100))
    overlay_poly(img, [(cx + 20, cy + 8), (cx + 86, cy - 38), (cx + 118, cy + 30), (cx + 58, cy + 98), (cx - 30, cy + 104)], col((18, 10, 36), 90))
    overlay_line(img, [(cx - 24, cy - 108), (cx - 44, cy - 16), (cx - 28, cy + 96)], col((220, 198, 256), 140), 8)
    overlay_line(img, [(cx - 44, cy - 16), (cx + 78, cy - 34)], col((220, 198, 256), 110), 7)
    gloss_ell(img, (cx - 74, cy - 84, cx - 34, cy - 50), 140)
    sparkle(img, cx + 88, cy - 84, 22, (232, 216, 255, 235))


def icon_gunp(img):
    pile_icon(img, {"light": (158, 164, 180), "mid": (96, 100, 118), "dark": (52, 54, 68)}, 5, (236, 240, 252), 30)


def icon_blazep(img):
    pile_icon(img, {"light": (255, 246, 172), "mid": (255, 186, 64), "dark": (206, 92, 22)}, 8, (255, 250, 210), 34)


def icon_red(img):
    pile_icon(img, {"light": (255, 134, 120), "mid": (220, 42, 54), "dark": (136, 16, 34)}, 11, (255, 224, 214), 32)


def apple_icon(img, pal, enchanted=False):
    cx, cy = 256, 262
    if enchanted:
        def glow(d):
            d.ellipse((cx - 166, cy - 136, cx + 166, cy + 218), fill=(186, 108, 255, 76))
            d.ellipse((cx - 122, cy - 104, cx + 122, cy + 180), fill=(255, 186, 236, 56))
        soft_layer(img, glow, blur=20)
    else:
        def glow2(d):
            d.ellipse((cx - 150, cy - 112, cx + 150, cy + 200), fill=(255, 214, 110, 44))
        soft_layer(img, glow2, blur=18)
    lobes = [
        ((cx - 122, cy - 66, cx + 82, cy + 132), 11),
        ((cx - 82, cy - 66, cx + 122, cy + 132), 11),
        ((cx - 130, cy + 10, cx + 130, cy + 196), 11),
    ]
    ink_mask = Image.new("L", img.size, 0)
    for box, grow in lobes:
        ImageDraw.Draw(ink_mask).ellipse((box[0] - grow, box[1] - grow, box[2] + grow, box[3] + grow), fill=255)
    img.paste(Image.new("RGBA", img.size, INK), (0, 0), ink_mask)
    fill_mask = Image.new("L", img.size, 0)
    for box, _ in lobes:
        ImageDraw.Draw(fill_mask).ellipse(box, fill=255)
    remap_mask(img, fill_mask, stops=[(0, pal["light"]), (0.42, pal["mid"]), (1, pal["dark"])], direction="v")
    overlay_ell(img, (cx - 40, cy - 76, cx + 40, cy - 18), col(pal["dark"], 130))
    overlay_line(img, [(cx, cy - 30), (cx, cy - 2)], col(pal["dark"], 90), 10)
    overlay_ell(img, (cx - 96, cy + 130, cx + 96, cy + 208), col(pal["dark"], 80))
    gloss_ell(img, (cx - 94, cy - 26, cx - 24, cy + 76), 120)
    gloss_ell(img, (cx - 104, cy + 86, cx - 82, cy + 116), 95)
    if enchanted:
        overlay_ell(img, (cx + 20, cy + 18, cx + 86, cy + 94), col((255, 170, 240), 70))
        overlay_ell(img, (cx + 44, cy - 8, cx + 72, cy + 20), col((180, 220, 255), 110))
        sparkle(img, cx + 124, cy - 22, 16, (255, 190, 240, 220))
        sparkle(img, cx - 142, cy + 112, 12, (200, 220, 255, 210))
    draw_poly(img, capsule_pts((cx + 2, cy - 66), (cx + 14, cy - 126), 16), stops=[(0, (156, 104, 58)), (1, (100, 62, 34))], direction="h", outline=INK, ow=9)
    lcx, lcy, lrx, lry, ldeg = cx + 76, cy - 118, 66, 26, -24
    draw_poly(img, rot_ell_pts(lcx, lcy, lrx, lry, ldeg), stops=[(0, pal["leaf2"]), (1, pal["leaf1"])], direction="v", outline=INK, ow=9)
    ca, sa = math.cos(math.radians(ldeg)), math.sin(math.radians(ldeg))
    overlay_line(img, [(lcx - ca * lrx * 0.8, lcy - sa * lrx * 0.8), (lcx + ca * lrx * 0.8, lcy + sa * lrx * 0.8)], col(darken(pal["leaf2"], 0.35), 150), 7)


def icon_apple(img):
    apple_icon(img, {"light": (255, 130, 120), "mid": (232, 52, 62), "dark": (154, 22, 40), "leaf2": (168, 232, 128), "leaf1": (62, 164, 88)})


def icon_gapple(img):
    apple_icon(img, {"light": (255, 246, 170), "mid": (250, 196, 64), "dark": (186, 114, 22), "leaf2": (176, 238, 134), "leaf1": (66, 172, 94)})
    sparkle(img, 128, 150, 16, (255, 250, 214, 225))
    sparkle(img, 404, 300, 13, (255, 244, 180, 220))


def icon_eapple(img):
    apple_icon(img, {"light": (255, 248, 190), "mid": (252, 202, 86), "dark": (178, 112, 46), "leaf2": (196, 236, 208), "leaf1": (84, 172, 156)}, enchanted=True)
    sparkle(img, 118, 140, 20, (255, 220, 250, 235))
    sparkle(img, 408, 286, 16, (214, 228, 255, 230))
    sparkle(img, 150, 386, 12, (255, 236, 190, 220))


# ---------------------------------------------------------------------------
# Инструменты и оружие
# ---------------------------------------------------------------------------
SWORD_PALS = {
    "wood": {"light": (238, 200, 140), "mid": (194, 144, 86), "dark": (138, 92, 50), "guard1": (228, 180, 108), "guard2": (160, 108, 56), "grip1": (164, 112, 62), "grip2": (112, 72, 38), "pom1": (238, 192, 118), "pom2": (164, 112, 58), "sparkle": (255, 236, 190)},
    "stone": {"light": (238, 244, 252), "mid": (172, 182, 198), "dark": (104, 114, 134), "guard1": (208, 162, 102), "guard2": (144, 100, 58), "grip1": (160, 110, 64), "grip2": (108, 72, 40), "pom1": (220, 176, 112), "pom2": (152, 106, 58), "sparkle": (255, 255, 255)},
    "iron": {"light": (255, 255, 255), "mid": (204, 214, 228), "dark": (130, 142, 164), "guard1": (252, 206, 98), "guard2": (186, 130, 34), "grip1": (130, 86, 60), "grip2": (86, 54, 38), "pom1": (255, 222, 132), "pom2": (196, 140, 44), "sparkle": (255, 255, 255)},
    "diamond": {"light": (216, 254, 255), "mid": (96, 224, 246), "dark": (34, 146, 202), "guard1": (255, 226, 122), "guard2": (196, 138, 34), "grip1": (76, 124, 162), "grip2": (38, 72, 110), "pom1": (172, 246, 255), "pom2": (62, 176, 214), "sparkle": (220, 255, 255)},
}

PICK_PALS = {
    "wood": {"h1": (228, 186, 124), "h2": (150, 102, 58), "light": (248, 212, 152), "mid": (202, 154, 94), "dark": (138, 92, 52), "sparkle": (255, 236, 190)},
    "stone": {"h1": (228, 186, 124), "h2": (150, 102, 58), "light": (240, 246, 254), "mid": (174, 184, 200), "dark": (104, 114, 134), "sparkle": (255, 255, 255)},
    "iron": {"h1": (228, 186, 124), "h2": (150, 102, 58), "light": (255, 255, 255), "mid": (206, 216, 230), "dark": (126, 138, 162), "sparkle": (255, 255, 255)},
    "diamond": {"h1": (228, 186, 124), "h2": (150, 102, 58), "light": (220, 255, 255), "mid": (98, 226, 248), "dark": (32, 146, 202), "sparkle": (220, 255, 255)},
}


def sword_icon(img, pal, spark=True):
    G = (204, 322)
    T = (418, 104)
    dx, dy = T[0] - G[0], T[1] - G[1]
    L = math.hypot(dx, dy)
    u = (dx / L, dy / L)
    n = (-u[1], u[0])
    hb = 36
    shoulder = (G[0] + u[0] * (L - 92), G[1] + u[1] * (L - 92))
    b1 = (G[0] + n[0] * hb, G[1] + n[1] * hb)
    b2 = (G[0] - n[0] * hb, G[1] - n[1] * hb)
    s1 = (shoulder[0] + n[0] * hb, shoulder[1] + n[1] * hb)
    s2 = (shoulder[0] - n[0] * hb, shoulder[1] - n[1] * hb)
    # рукоять
    grip0 = (G[0] - u[0] * 112, G[1] - u[1] * 112)
    draw_poly(img, capsule_pts(G, grip0, 22), stops=[(0, pal["grip1"]), (1, pal["grip2"])], direction="dh", ow=9)
    for k in range(1, 4):
        cx0 = G[0] - u[0] * (28 * k)
        cy0 = G[1] - u[1] * (28 * k)
        overlay_line(img, [(cx0 - n[0] * 17, cy0 - n[1] * 17), (cx0 + n[0] * 17, cy0 + n[1] * 17)], col(pal["grip2"], 175), 7)
    # навершие
    pc = (grip0[0] - u[0] * 18, grip0[1] - u[1] * 18)
    draw_ell(img, (pc[0] - 34, pc[1] - 34, pc[0] + 34, pc[1] + 34), stops=[(0, pal["pom1"]), (1, pal["pom2"])], direction="v", ow=9)
    gloss_ell(img, (pc[0] - 20, pc[1] - 20, pc[0] - 4, pc[1] - 4), 165)
    # гарда
    gc = (G[0] + u[0] * 8, G[1] + u[1] * 8)
    g1 = (gc[0] + n[0] * 98, gc[1] + n[1] * 98)
    g2 = (gc[0] - n[0] * 98, gc[1] - n[1] * 98)
    draw_poly(img, capsule_pts(g1, g2, 21), stops=[(0, pal["guard1"]), (1, pal["guard2"])], direction="v", ow=9)
    # клинок
    blade = [b2, s2, T, s1, b1]
    draw_poly(img, blade, stops=[(0, pal["light"]), (0.5, pal["mid"]), (1, pal["dark"])], direction="d", ow=None)
    overlay_poly(img, [G, b1, s1, shoulder], col(pal["dark"], 92))
    overlay_poly(img, [G, s2, shoulder], col((255, 255, 255), 74))
    overlay_line(img, [(G[0] + u[0] * 14, G[1] + u[1] * 14), (shoulder[0] - u[0] * 4, shoulder[1] - u[1] * 4)], col(lighten(pal["light"], 0.5), 150), 9)
    outline_poly(img, blade, INK, 10)
    if spark:
        sparkle(img, 392, 132, 24, (255, 255, 255, 240))
        sparkle(img, 344, 92, 14, col(pal["sparkle"], 225))


def pick_icon(img, pal, spark=True):
    H0 = (236, 448)
    C = (262, 176)
    dx, dy = C[0] - H0[0], C[1] - H0[1]
    L = math.hypot(dx, dy)
    u = (dx / L, dy / L)
    n = (-u[1], u[0])
    # рукоять
    H1 = (C[0] + u[0] * 30, C[1] + u[1] * 30)
    draw_poly(img, capsule_pts(H0, H1, 24), stops=[(0, pal["h1"]), (1, pal["h2"])], direction="dh", ow=9)
    overlay_line(img, [(H0[0] + u[0] * 28 - 6, H0[1] + u[1] * 28), (C[0] - u[0] * 40 - 6, C[1] - u[1] * 40)], col(lighten(pal["h1"], 0.42), 115), 8)

    # головка в форме изогнутого полумесяца (симметричные острые концы)
    def outer(s):
        f = max(0.0, 1 - s * s) ** 0.62
        return (C[0] + n[0] * s * 178 + u[0] * (-46 + 118 * f), C[1] + n[1] * s * 178 + u[1] * (-46 + 118 * f))

    def inner(s):
        f = max(0.0, 1 - s * s) ** 0.62
        return (C[0] + n[0] * s * 178 + u[0] * (-46 + 60 * f), C[1] + n[1] * s * 178 + u[1] * (-46 + 60 * f))

    outer_pts = [outer(-1 + 2 * i / 24) for i in range(25)]
    inner_pts = [inner(1 - 2 * i / 24) for i in range(25)]
    head = outer_pts + inner_pts
    draw_poly(img, head, stops=[(0, pal["light"]), (0.5, pal["mid"]), (1, pal["dark"])], direction="d", ow=None)
    overlay_line(img, outer_pts[3:-3], col((255, 255, 255), 105), 9)
    overlay_line(img, [inner(-1 + 2 * i / 24) for i in range(3, 22)], col(pal["dark"], 115), 9)
    outline_poly(img, head, INK, 10)
    if spark:
        sparkle(img, 400, 112, 24, (255, 255, 255, 240))
        sparkle(img, 122, 316, 14, col(pal["sparkle"], 225))


# ---------------------------------------------------------------------------
# Прочие предметы
# ---------------------------------------------------------------------------
def icon_blaze(img):
    p1, p2 = (138, 398), (372, 108)

    def glow(d):
        d.ellipse((96, 54, 444, 444), fill=(255, 170, 50, 40))
    soft_layer(img, glow, blur=24)
    draw_poly(img, capsule_pts(p1, p2, 34), stops=[(0, (255, 240, 140)), (0.5, (255, 190, 56)), (1, (226, 108, 22))], direction="dh", ow=10)
    for t in (0.30, 0.52, 0.74):
        mx = p1[0] + (p2[0] - p1[0]) * t
        my = p1[1] + (p2[1] - p1[1]) * t
        overlay_line(img, [(mx - 20, my + 12), (mx + 20, my - 12)], col((176, 74, 14), 185), 8)
    overlay_line(img, [(172, 370), (344, 156)], col((255, 252, 210), 150), 11)
    overlay_poly(img, flame_pts(390, 100, 26, 60, sway=8), (255, 190, 70), 235)
    overlay_poly(img, flame_pts(386, 96, 14, 36, sway=4), (255, 246, 190), 235)
    sparkle(img, 434, 88, 18, (255, 240, 160, 235))
    sparkle(img, 340, 72, 12, (255, 220, 120, 220))
    overlay_ell(img, (424, 152, 444, 172), col((255, 200, 90), 225))


def icon_stick(img):
    draw_poly(img, capsule_pts((256, 262), (326, 302), 18), stops=[(0, (214, 168, 106)), (1, (142, 94, 52))], direction="dh", ow=8)
    draw_poly(img, capsule_pts((146, 408), (372, 116), 28), stops=[(0, (222, 178, 114)), (0.55, (178, 128, 74)), (1, (128, 84, 46))], direction="dh", ow=10)
    overlay_line(img, [(176, 366), (336, 162)], col((255, 236, 196), 125), 10)
    overlay_line(img, [(214, 372), (238, 342)], col((118, 76, 40), 130), 7)
    overlay_line(img, [(288, 282), (316, 246)], col((118, 76, 40), 130), 7)
    overlay_ell(img, (158, 384, 176, 402), col((236, 196, 136), 180))
    sparkle(img, 380, 96, 18, (255, 240, 200, 225))


def icon_torch(img):
    H0 = (232, 430)
    C = (282, 196)
    draw_poly(img, capsule_pts(H0, C, 28), stops=[(0, (206, 158, 96)), (1, (140, 92, 50))], direction="dh", ow=9)
    overlay_line(img, [(246, 386), (280, 236)], col((255, 232, 190), 105), 9)
    draw_poly(img, capsule_pts((266, 232), (296, 200), 31), stops=[(0, (200, 154, 92)), (1, (140, 94, 52))], direction="dh", ow=8)
    outer = flame_pts(286, 148, 62, 118, sway=-8)
    draw_poly(img, outer, stops=[(0, (255, 214, 84)), (0.55, (255, 146, 38)), (1, (232, 78, 26))], direction="v", ow=9)
    overlay_poly(img, flame_pts(280, 158, 34, 70, sway=-4), (255, 244, 176), 230)
    overlay_poly(img, flame_pts(278, 164, 18, 40, sway=-2), (255, 255, 236), 220)
    sparkle(img, 360, 82, 18, (255, 230, 150, 230))
    sparkle(img, 210, 116, 13, (255, 214, 120, 220))
    overlay_ell(img, (338, 150, 352, 164), col((255, 210, 120), 220))


def icon_log(img):
    x0, x1 = 120, 392
    top_y, bottom_y = 142, 408
    body_pts = round_poly([(x0, top_y), (x1, top_y), (x1, bottom_y), (x0, bottom_y)], 54, 7)
    draw_poly(img, body_pts, stops=[(0, (206, 152, 92)), (0.5, (160, 108, 60)), (1, (112, 72, 40))], direction="h", ow=10)
    for pts in (
        [(152, 190), (162, 260), (150, 330), (160, 390)],
        [(198, 208), (190, 290), (200, 366)],
        [(340, 196), (350, 268), (338, 340), (348, 386)],
        [(302, 220), (310, 300), (300, 364)],
    ):
        overlay_line(img, pts, col((100, 62, 34), 150), 9)
    overlay_poly(img, [(136, 186), (160, 186), (158, 388), (136, 380)], col((255, 236, 200), 74))
    draw_ell(img, (x0, top_y - 62, x1, top_y + 62), stops=[(0, (250, 224, 176)), (1, (206, 170, 116))], direction="v", ow=10)
    for r in (0.78, 0.56, 0.34, 0.14):
        rx, ry = 136 * r, 62 * r
        ImageDraw.Draw(img).ellipse((256 - rx, top_y - ry, 256 + rx, top_y + ry), outline=col((160, 112, 62), 190), width=8)
    overlay_ell(img, (176, top_y - 42, 226, top_y - 16), col((255, 255, 255), 85))
    sparkle(img, 388, 126, 18, (255, 240, 200, 225))


def icon_snowball(img):
    cx, cy, r = 256, 262, 148
    box = (cx - r, cy - r, cx + r, cy + r)
    draw_ell(img, box, radial=(cx - r * 0.34, cy - r * 0.36, r * 1.7, (255, 255, 255), (176, 214, 242)), outline=None)
    # мягкая тень в нижней части (внутри круга)
    overlay_ell(img, (cx - 70, cy + 62, cx + 70, cy + 124), col((104, 156, 208), 52))
    overlay_ell(img, (cx - r * 0.62, cy - r * 0.64, cx - r * 0.12, cy - r * 0.24), col((255, 255, 255), 205))
    rnd = random.Random(6)
    for _ in range(9):
        a = rnd.uniform(0, 6.28)
        d = rnd.uniform(0.1, 0.68) * r
        x, y = cx + math.cos(a) * d, cy + math.sin(a) * d + 8
        rr = rnd.uniform(5, 10)
        overlay_ell(img, (x - rr, y - rr, x + rr, y + rr), col((190, 224, 246), 135))
    ImageDraw.Draw(img).ellipse(box, outline=INK, width=10)
    sparkle(img, cx + r * 0.66, cy - r * 0.66, 22, (255, 255, 255, 235))


def icon_brick(img):
    cx, cy = 256, 266
    pts = round_poly([(cx - 148, cy - 4), (cx - 120, cy - 76), (cx + 108, cy - 76), (cx + 148, cy - 4), (cx + 148, cy + 74), (cx - 118, cy + 74), (cx - 148, cy + 34)], 20, 6)
    draw_poly(img, pts, stops=[(0, (255, 154, 124)), (0.45, (220, 84, 66)), (1, (148, 40, 42))], direction="d", ow=10)
    overlay_poly(img, [(cx - 114, cy - 68), (cx + 102, cy - 68), (cx + 122, cy - 34), (cx - 124, cy - 34)], col((255, 196, 168), 100))
    gloss_ell(img, (cx - 122, cy - 24, cx - 88, cy - 2), 120)
    overlay_line(img, [(cx - 108, cy + 40), (cx + 110, cy + 40)], col((116, 28, 34), 120), 7)
    rnd = random.Random(12)
    for _ in range(10):
        x = cx + rnd.uniform(-110, 110)
        y = cy + rnd.uniform(-50, 60)
        rr = rnd.uniform(3, 7)
        overlay_ell(img, (x - rr, y - rr, x + rr, y + rr), col((120, 32, 34), 110))
    sparkle(img, cx + 110, cy - 54, 16, (255, 240, 230, 225))


def icon_tnt(img):
    draw_rrect(img, (118, 150, 394, 424), 30, stops=[(0, (255, 122, 98)), (0.5, (232, 58, 56)), (1, (170, 26, 40))], direction="d", ow=10)
    overlay_poly(img, [(336, 154), (392, 154), (392, 420), (336, 420)], col((120, 14, 30), 70))
    overlay_line(img, [(256, 152), (256, 424)], col((120, 16, 30), 120), 8)
    for x in (166, 256, 346):
        draw_ell(img, (x - 40, 132, x + 40, 170), stops=[(0, (255, 172, 142)), (1, (220, 80, 66))], direction="v", ow=8)
    draw_rrect(img, (106, 250, 406, 340), 12, stops=[(0, (255, 246, 216)), (1, (232, 208, 160))], direction="v", ow=9)
    font = load_font(84)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).text((258, 298), "TNT", font=font, fill=(40, 30, 34, 255), anchor="mm")
    img.alpha_composite(layer)
    overlay_poly(img, [(136, 174), (168, 174), (162, 244), (136, 244)], col((255, 255, 255), 62))
    fuse = [(256, 140), (258, 108), (286, 92), (300, 66), (326, 56)]
    overlay_line(img, fuse, INK, 28)
    overlay_line(img, fuse, col((232, 204, 150), 255), 12)
    sx, sy = 336, 50
    for i in range(8):
        a = math.radians(i * 45 + 10)
        rr = 38 if i % 2 == 0 else 25
        overlay_line(img, [(sx + math.cos(a) * 8, sy + math.sin(a) * 8), (sx + math.cos(a) * rr, sy + math.sin(a) * rr)], col((255, 168, 46), 255), 8)
    overlay_ell(img, (sx - 19, sy - 19, sx + 19, sy + 19), col((255, 208, 70), 255))
    overlay_ell(img, (sx - 10, sy - 10, sx + 10, sy + 10), col((255, 250, 200), 255))


# ---------------------------------------------------------------------------
# Слитки, самоцветы (обёртки)
# ---------------------------------------------------------------------------
def icon_dia(img):
    gem_icon(img, GEM_DIA)


def icon_em(img):
    gem_icon(img, GEM_EM)


def icon_copper(img):
    ingot_icon(img, INGOT_PALS["copper"])


def icon_iron(img):
    ingot_icon(img, INGOT_PALS["iron"])


def icon_gold(img):
    ingot_icon(img, INGOT_PALS["gold"])


def icon_neth(img):
    ingot_icon(img, INGOT_PALS["neth"])
    sparkle(img, 152, 288, 12, (224, 200, 255, 210))


def icon_coal(img):
    pal = {"light": (128, 138, 164), "mid": (64, 68, 88), "dark": (26, 28, 40)}
    specs = [(262, 342, 140, 112, 5, 0.15, 0.15), (350, 210, 86, 76, 9, 0.20, 0.7), (150, 226, 92, 80, 13, 0.18, -0.4)]
    for cx, cy, rx, ry, seed, jit, rot in specs:
        pts = lump_pts(cx, cy, rx, ry, seed, n=9, jitter=jit, rot=rot)
        draw_poly(img, pts, stops=[(0, pal["light"]), (0.5, pal["mid"]), (1, pal["dark"])], direction="v", ow=9)
        overlay_poly(img, [(cx - rx * 0.6, cy - ry * 0.16), (cx - rx * 0.18, cy - ry * 0.68), (cx + rx * 0.2, cy - ry * 0.44), (cx - rx * 0.16, cy - ry * 0.02)], col((200, 214, 250), 72))
        gloss_ell(img, (cx - rx * 0.48, cy - ry * 0.56, cx - rx * 0.2, cy - ry * 0.3), 130)
    sparkle(img, 396, 114, 20, (232, 240, 255, 230))


def icon_charcoal(img):
    pal = {"light": (128, 112, 104), "mid": (68, 56, 54), "dark": (30, 24, 28)}
    specs = [(252, 348, 144, 116, 15, 0.17, -0.1), (354, 220, 86, 74, 23, 0.20, 0.3), (146, 250, 84, 74, 31, 0.20, -0.6)]
    for cx, cy, rx, ry, seed, jit, rot in specs:
        pts = lump_pts(cx, cy, rx, ry, seed, n=8, jitter=jit, rot=rot)
        draw_poly(img, pts, stops=[(0, pal["light"]), (0.5, pal["mid"]), (1, pal["dark"])], direction="v", ow=9)
        overlay_poly(img, [(cx - rx * 0.58, cy - ry * 0.14), (cx - rx * 0.16, cy - ry * 0.66), (cx + rx * 0.2, cy - ry * 0.42), (cx - rx * 0.14, cy)], col((214, 190, 168), 68))
        gloss_ell(img, (cx - rx * 0.46, cy - ry * 0.54, cx - rx * 0.2, cy - ry * 0.3), 120)
    sparkle(img, 140, 132, 18, (255, 232, 210, 225))


def icon_cobble(img):
    pal = {"light": (226, 232, 240), "mid": (162, 170, 186), "dark": (98, 106, 124)}
    stones = [
        (150, 350, 104, 92, 11, 0.16, 0.3),
        (366, 344, 106, 94, 23, 0.14, -0.2),
        (256, 196, 122, 104, 37, 0.13, 0.0),
        (256, 344, 110, 88, 41, 0.15, 0.1),
    ]
    for cx, cy, rx, ry, seed, jit, rot in stones:
        pts = lump_pts(cx, cy, rx, ry, seed, n=8, jitter=jit, rot=rot)
        draw_poly(img, pts, stops=[(0, pal["light"]), (0.5, pal["mid"]), (1, pal["dark"])], direction="v", ow=9)
        overlay_poly(img, [(cx - rx * 0.56, cy - ry * 0.2), (cx - rx * 0.16, cy - ry * 0.62), (cx + rx * 0.18, cy - ry * 0.4), (cx - rx * 0.18, cy - ry * 0.02)], col((255, 255, 255), 75))
        gloss_ell(img, (cx - rx * 0.46, cy - ry * 0.54, cx - rx * 0.22, cy - ry * 0.32), 135)
    sparkle(img, 404, 130, 18, (255, 255, 255, 225))
# ---------------------------------------------------------------------------
# Декоративные иконки: сундук, верстак, печь
# ---------------------------------------------------------------------------
def icon_chest(img):
    overlay_ell(img, (96, 424, 416, 470), col((0, 0, 0), 70))
    # крышка
    lid_ell = (86, 134, 426, 318)
    lid_rect = (86, 226, 426, 306)
    ink = mask_union(mask_ell(img.size, (lid_ell[0] - 10, lid_ell[1] - 10, lid_ell[2] + 10, lid_ell[3] + 10)), mask_rrect(img.size, (lid_rect[0] - 10, lid_rect[1], lid_rect[2] + 10, lid_rect[3] + 6), 10))
    remap_mask(img, ink, fill=INK)
    lm = mask_union(mask_ell(img.size, lid_ell), mask_rrect(img.size, lid_rect, 10))
    remap_mask(img, lm, stops=[(0, (234, 168, 96)), (0.5, (184, 120, 64)), (1, (136, 84, 44))], direction="v")
    overlay_poly(img, [(112, 230), (128, 188), (174, 158), (186, 172), (148, 196), (140, 232)], col((255, 236, 200), 76))
    overlay_line(img, [(150, 160), (162, 236), (156, 300)], col((116, 68, 32), 80), 6)
    overlay_line(img, [(346, 156), (336, 236), (344, 300)], col((116, 68, 32), 80), 6)
    # корпус
    draw_rrect(img, (92, 296, 420, 430), 24, stops=[(0, (222, 156, 86)), (0.45, (176, 112, 58)), (1, (126, 78, 40))], direction="v", ow=10)
    overlay_poly(img, capsule_pts((116, 326), (116, 402), 9), col((255, 255, 255), 62))
    overlay_line(img, [(260, 330), (280, 376), (262, 410)], col((116, 68, 32), 85), 6)
    overlay_line(img, [(340, 330), (356, 380)], col((116, 68, 32), 85), 6)
    # вертикальные золотые полосы
    for x0, x1 in ((134, 168), (344, 378)):
        draw_rrect(img, (x0, 152, x1, 316), 10, stops=[(0, (255, 238, 146)), (0.5, (246, 194, 74)), (1, (186, 114, 26))], direction="h", ow=8)
        overlay_ell(img, (x0 + 8, 236, x0 + 22, 250), col((255, 248, 200), 190))
        overlay_ell(img, (x0 + 8, 278, x0 + 22, 292), col((255, 248, 200), 190))
    # поперечная полоса
    draw_rrect(img, (80, 278, 432, 310), 13, stops=[(0, (255, 240, 156)), (0.5, (246, 194, 74)), (1, (186, 114, 26))], direction="v", ow=9)
    # замок
    draw_rrect(img, (222, 268, 290, 352), 18, stops=[(0, (255, 244, 168)), (0.5, (248, 196, 80)), (1, (184, 112, 24))], direction="v", ow=9)
    overlay_ell(img, (256 - 12, 310 - 12, 256 + 12, 310 + 12), col((36, 28, 40), 255))
    overlay_poly(img, [(247, 316), (265, 316), (274, 338), (238, 338)], (36, 28, 40), 255)
    gloss_ell(img, (232, 278, 246, 296), 170)
    sparkle(img, 408, 150, 18, (255, 246, 210, 225))


def icon_table(img):
    pal = (
        ((244, 210, 152), (216, 176, 114)),
        ((200, 150, 90), (160, 114, 64)),
        ((158, 112, 66), (118, 80, 44)),
    )

    def detail(im, c):
        for k in (1 / 3, 2 / 3):
            overlay_line(im, [c.top(k, 0.06), c.top(k, 0.94)], col((132, 88, 42), 150), 6)
            overlay_line(im, [c.top(0.06, k), c.top(0.94, k)], col((132, 88, 42), 150), 6)
        overlay_poly(im, [c.top(0.10, 0.58), c.top(0.30, 0.16), c.top(0.42, 0.22), c.top(0.22, 0.64)], col((255, 255, 255), 44))
        # панель с ручкой на левой грани
        panel = c.quad(c.left, 0.16, 0.28, 0.84, 0.72)
        overlay_poly(im, panel, col((104, 64, 30), 150))
        overlay_line(im, panel, col((82, 48, 22), 210), 7, closed=True)
        kx, ky = c.left(0.5, 0.5)
        overlay_ell(im, (kx - 16, ky - 12, kx + 16, ky + 12), col((255, 216, 110), 255))
        overlay_ell(im, (kx - 8, ky - 8, kx + 2, ky - 2), col((255, 250, 210), 235))
        # молоток и стамеска на правой грани
        overlay_line(im, [c.right(0.30, 0.80), c.right(0.58, 0.36)], col((54, 58, 72), 255), 15)
        overlay_line(im, [c.right(0.38, 0.22), c.right(0.82, 0.42)], col((60, 66, 84), 255), 30)
        overlay_line(im, [c.right(0.38, 0.22), c.right(0.82, 0.42)], col((186, 196, 216), 255), 20)
        overlay_line(im, [c.right(0.42, 0.22), c.right(0.62, 0.31)], col((236, 242, 252), 190), 7)
        overlay_line(im, [c.right(0.70, 0.66), c.right(0.92, 0.56)], col((176, 132, 80), 255), 15)
        overlay_poly(im, c.quad(c.right, 0.02, 0.06, 0.20, 0.94), col((255, 255, 255), 22))
        for u, v in ((0.14, 0.5), (0.86, 0.5), (0.5, 0.14), (0.5, 0.86)):
            x, y = c.top(u, v)
            overlay_ell(im, (x - 8, y - 5, x + 8, y + 5), col((116, 74, 34), 200))

    iso_block(img, 256, 250, 156, 92, 148, pal, detail)


def icon_furnace(img):
    # ножки
    draw_rrect(img, (126, 424, 186, 456), 12, fill=(64, 70, 86), outline=INK, ow=8)
    draw_rrect(img, (326, 424, 386, 456), 12, fill=(64, 70, 86), outline=INK, ow=8)
    # корпус
    draw_rrect(img, (100, 106, 412, 432), 28, stops=[(0, (194, 200, 214)), (0.5, (140, 148, 164)), (1, (84, 92, 110))], direction="d", ow=10)
    overlay_line(img, [(120, 206), (392, 206)], col((60, 68, 86), 105), 7)
    overlay_line(img, [(120, 396), (392, 396)], col((60, 68, 86), 105), 7)
    overlay_line(img, [(168, 140), (168, 206)], col((60, 68, 86), 85), 6)
    overlay_line(img, [(344, 140), (344, 206)], col((60, 68, 86), 85), 6)
    overlay_poly(img, [(116, 144), (142, 144), (128, 198), (116, 198)], col((255, 255, 255), 46))
    # тёплое свечение топки
    def glow(d):
        d.ellipse((164, 214, 348, 412), fill=(255, 150, 60, 86))
    gl = Image.new("RGBA", img.size, (0, 0, 0, 0))
    glow(ImageDraw.Draw(gl))
    img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(18)))
    # арка топки
    arch_ell = (182, 226, 330, 374)
    arch_rect = (182, 300, 330, 398)
    ink = mask_union(mask_ell(img.size, (arch_ell[0] - 11, arch_ell[1] - 11, arch_ell[2] + 11, arch_ell[3] + 11)), mask_rrect(img.size, (arch_rect[0] - 11, arch_rect[1], arch_rect[2] + 11, arch_rect[3] + 11), 11))
    remap_mask(img, ink, fill=INK)
    m = mask_union(mask_ell(img.size, arch_ell), mask_rrect(img.size, arch_rect, 10))
    remap_mask(img, m, radial=(256, 352, 150, (255, 244, 170), (206, 56, 22)))
    # пламя
    overlay_poly(img, flame_pts(256, 338, 46, 98), (255, 164, 40), 255)
    overlay_poly(img, flame_pts(256, 344, 28, 68), (255, 232, 110), 255)
    overlay_poly(img, flame_pts(256, 348, 14, 38), (255, 255, 224), 255)
    # тень сверху внутри арки
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).arc((186, 230, 326, 378), 200, 340, fill=(110, 26, 14, 120), width=16)
    img.alpha_composite(layer)
    overlay_ell(img, (212, 300, 224, 312), col((255, 220, 130), 230))
    overlay_ell(img, (296, 286, 306, 296), col((255, 220, 130), 220))
    # верхняя плита
    draw_rrect(img, (82, 84, 430, 134), 20, stops=[(0, (234, 240, 250)), (0.5, (178, 186, 202)), (1, (126, 134, 152))], direction="v", ow=10)
    overlay_poly(img, [(104, 96), (200, 96), (176, 108), (104, 108)], col((255, 255, 255), 80))
    sparkle(img, 398, 190, 16, (255, 230, 180, 225))


# ---------------------------------------------------------------------------
# Монета, замок, фон-плитка
# ---------------------------------------------------------------------------
def icon_coin(img):
    cx, cy = 256, 256
    r = 190
    box = (cx - r, cy - r, cx + r, cy + r)
    draw_ell(img, box, stops=[(0, (255, 242, 160)), (0.5, (250, 200, 80)), (1, (198, 126, 28))], direction="d", outline=None)
    draw_ell(img, (cx - 150, cy - 150, cx + 150, cy + 150), radial=(cx - 50, cy - 60, 240, (255, 238, 154), (230, 162, 46)), outline=col((150, 92, 16), 255), ow=7)
    crown = round_poly([(cx - 84, cy + 56), (cx - 92, cy - 30), (cx - 42, cy + 4), (cx, cy - 58), (cx + 42, cy + 4), (cx + 92, cy - 30), (cx + 84, cy + 56)], 18, 6)
    overlay_poly(img, [(x + 4, y + 6) for x, y in crown], col((150, 92, 16), 150))
    draw_poly(img, crown, stops=[(0, (255, 244, 160)), (0.55, (238, 176, 54)), (1, (190, 118, 24))], direction="v", outline=col((126, 74, 14), 255), ow=8)
    for px, py in ((cx - 92, cy - 34), (cx, cy - 62), (cx + 92, cy - 34)):
        overlay_ell(img, (px - 11, py - 11, px + 11, py + 11), col((255, 250, 210), 240))
    overlay_line(img, [(cx - 78, cy + 34), (cx + 78, cy + 34)], col((150, 92, 16), 130), 7)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).arc((cx - 158, cy - 158, cx + 158, cy + 158), 196, 258, fill=(255, 255, 255, 165), width=14)
    img.alpha_composite(layer)
    overlay_ell(img, (cx - 132, cy - 136, cx - 62, cy - 88), col((255, 255, 255), 110))
    ImageDraw.Draw(img).ellipse(box, outline=INK, width=12)
    sparkle(img, cx + 130, cy - 130, 26, (255, 255, 255, 240))


def icon_lock(img):
    outer = (154, 62, 358, 322)
    inner = (204, 112, 308, 272)
    ring_mask = ImageChops.subtract(mask_ell(img.size, outer), mask_ell(img.size, inner))
    ink_mask = ImageChops.subtract(mask_ell(img.size, (140, 48, 372, 336)), mask_ell(img.size, (190, 98, 322, 256)))
    remap_mask(img, ink_mask, fill=INK)
    remap_mask(img, ring_mask, stops=[(0, (252, 253, 255)), (0.5, (188, 198, 216)), (1, (110, 122, 146))], direction="d")
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).arc((174, 84, 338, 302), 196, 252, fill=(255, 255, 255, 185), width=14)
    img.alpha_composite(layer)
    # корпус замка
    draw_rrect(img, (100, 226, 412, 452), 56, stops=[(0, (255, 240, 156)), (0.45, (250, 198, 80)), (1, (192, 118, 26))], direction="v", ow=11)
    draw_rrect(img, (128, 244, 384, 300), 24, fill=(255, 250, 214), alpha=72, outline=None)
    for x in (152, 360):
        overlay_ell(img, (x - 14, 400 - 14, x + 14, 400 + 14), col((160, 96, 18), 175))
        overlay_ell(img, (x - 9, 392 - 9, x + 1, 392 + 1), col((255, 240, 180), 225))
    overlay_ell(img, (256 - 34, 326 - 34, 256 + 34, 326 + 34), col((34, 28, 40), 255))
    overlay_poly(img, [(240, 336), (272, 336), (286, 408), (226, 408)], (34, 28, 40), 255)
    overlay_ell(img, (256 - 20, 326 - 22, 256 - 4, 326 - 4), col((96, 86, 110), 170))
    overlay_poly(img, capsule_pts((134, 262), (134, 340), 10), col((255, 255, 255), 110))
    sparkle(img, 396, 204, 22, (255, 255, 255, 235))


def make_bg_tile():
    n = 128
    base = Image.new("RGB", (n, n), (15, 21, 24))
    px = base.load()
    for y in range(n):
        for x in range(n):
            u = 2 * math.pi * x / n
            v = 2 * math.pi * y / n
            wave = (
                0.22 * math.sin(u + 0.7) * math.cos(v - 0.4)
                + 0.16 * math.sin(2 * u - v + 1.1)
                + 0.12 * math.cos(3 * v + 2 * u)
            )
            px[x, y] = (clamp8(17 + wave * 11), clamp8(24 + wave * 15), clamp8(27 + wave * 17))
    big = base.resize((SIZE, SIZE), Image.BICUBIC).convert("RGBA")
    layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    step = SIZE // 2
    for c in range(-SIZE, 2 * SIZE + 1, step):
        for dx in (-SIZE, 0, SIZE):
            for dy in (-SIZE, 0, SIZE):
                d.line([(c + dx, dy), (dx, c + dy)], fill=(126, 228, 190, 13), width=6)
                d.line([(dx, c + dy), (SIZE + dx, SIZE + c + dy)], fill=(126, 228, 190, 13), width=6)
    half = step // 2
    for gi in range(SIZE // half + 1):
        for gj in range(SIZE // half + 1):
            if (gi + gj) % 2 == 0:
                for ox in (-SIZE, 0):
                    for oy in (-SIZE, 0):
                        x, y = gi * half + ox, gj * half + oy
                        d.ellipse((x - 8, y - 8, x + 8, y + 8), fill=(242, 201, 107, 30))
                        d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(255, 236, 180, 40))
                for ox in (-SIZE, 0):
                    for oy in (-SIZE, 0):
                        x, y = gi * half + ox, gj * half + oy
                        if (gi - gj) % 2 == 0:
                            d.ellipse((x - 56, y - 56, x + 56, y + 56), fill=(120, 200, 170, 7))
    big.alpha_composite(layer)
    return big.resize((n, n), Image.LANCZOS).convert("RGB")


# ---------------------------------------------------------------------------
# Иконки приложения
# ---------------------------------------------------------------------------
def make_app_icon():
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    bg_mask = mask_rrect(img.size, (0, 0, SIZE, SIZE), 112)
    remap_mask(img, bg_mask, stops=[(0, (26, 82, 78)), (0.55, (13, 50, 54)), (1, (7, 24, 34))], direction="v")
    # мягкое внутреннее свечение
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).ellipse((104, 116, 408, 474), fill=(76, 226, 160, 92))
    layer = layer.filter(ImageFilter.GaussianBlur(38))
    layer.putalpha(ImageChops.multiply(layer.getchannel("A"), bg_mask))
    img.alpha_composite(layer)
    # декоративные окружности
    for r, a, wdt in ((214, 26, 10), (252, 14, 8)):
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(layer).ellipse((256 - r, 290 - r, 256 + r, 290 + r), outline=(130, 240, 190, a), width=wdt)
        layer.putalpha(ImageChops.multiply(layer.getchannel("A"), bg_mask))
        img.alpha_composite(layer)
    # тонкая внутренняя рамка
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).rounded_rectangle((20, 20, 492, 492), radius=96, outline=(255, 255, 255, 34), width=5)
    img.alpha_composite(layer)

    cx, cy = 256, 288
    # тень под эмблемой
    sl = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sl).ellipse((cx - 166, cy + 118, cx + 166, cy + 190), fill=(0, 0, 0, 120))
    sl = sl.filter(ImageFilter.GaussianBlur(18))
    sl.putalpha(ImageChops.multiply(sl.getchannel("A"), bg_mask))
    img.alpha_composite(sl)
    # свечение внутри кольца
    outer_mask = mask_ell(img.size, (cx - 166, cy - 166, cx + 166, cy + 166))
    inner_mask = mask_ell(img.size, (cx - 132, cy - 132, cx + 132, cy + 132))
    img.paste(radial_image(img.size, cx, cy, 138, (140, 255, 204), (20, 84, 78)), (0, 0), inner_mask)
    # тёмная окантовка и золотое кольцо
    ring_ink = ImageChops.subtract(mask_ell(img.size, (cx - 178, cy - 178, cx + 178, cy + 178)), mask_ell(img.size, (cx - 120, cy - 120, cx + 120, cy + 120)))
    remap_mask(img, ring_ink, fill=INK)
    ring_mask = ImageChops.subtract(outer_mask, inner_mask)
    remap_mask(img, ring_mask, stops=[(0, (255, 242, 164)), (0.45, (250, 198, 78)), (1, (190, 120, 28))], direction="v")
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.arc((cx - 149, cy - 149, cx + 149, cy + 149), 194, 262, fill=(255, 255, 255, 160), width=13)
    ld.arc((cx - 149, cy - 149, cx + 149, cy + 149), 20, 68, fill=(120, 74, 12, 95), width=12)
    layer.putalpha(ImageChops.multiply(layer.getchannel("A"), ring_mask))
    img.alpha_composite(layer)
    # самоцвет
    gem_icon(img, GEM_EM, cx=cx, cy=cy + 4, s=0.86, ow=10)
    # корона
    crown = round_poly([(172, 176), (142, 86), (214, 128), (256, 62), (298, 128), (370, 86), (340, 176)], 18, 6)
    draw_poly(img, crown, stops=[(0, (255, 246, 164)), (0.5, (250, 198, 78)), (1, (192, 120, 28))], direction="v", outline=INK, ow=14)
    overlay_poly(img, [(182, 168), (160, 104), (204, 132), (214, 164)], col((255, 255, 255), 76))
    overlay_line(img, [(186, 156), (326, 156)], col((150, 92, 18), 150), 8)
    for px, py, rr, c1, c2 in ((142, 84, 21, (255, 150, 132), (200, 60, 66)), (256, 60, 24, (186, 252, 206), (46, 190, 122)), (370, 84, 21, (150, 220, 255), (46, 140, 206))):
        draw_ell(img, (px - rr, py - rr, px + rr, py + rr), stops=[(0, c1), (1, c2)], direction="v", outline=INK, ow=8)
        glare_m = mask_ell(img.size, (px - rr * 0.55, py - rr * 0.6, px - rr * 0.05, py - rr * 0.15))
        remap_mask(img, glare_m, fill=(255, 255, 255), alpha=190)
    # искры и точки
    sparkle(img, 112, 126, 34, (255, 255, 255, 246))
    sparkle(img, 410, 166, 24, (255, 238, 156, 232))
    sparkle(img, 398, 420, 18, (206, 255, 230, 224))
    sparkle(img, 104, 396, 16, (255, 238, 156, 214))
    for px, py, rr, cc in ((116, 252, 6, (255, 224, 130, 190)), (402, 264, 5, (150, 244, 196, 190)), (132, 436, 5, (150, 244, 196, 160)), (388, 372, 4, (255, 224, 130, 170))):
        overlay_ell(img, (px - rr, py - rr, px + rr, py + rr), cc)
    # финальная обрезка по скруглённому квадрату
    img.putalpha(ImageChops.multiply(img.getchannel("A"), bg_mask))
    return img


# ---------------------------------------------------------------------------
# Реестр и сборка
# ---------------------------------------------------------------------------
ICON_DRAWERS = {
    "dirt": icon_dirt,
    "sand": icon_sand,
    "snowblock": icon_snowblock,
    "cobble": icon_cobble,
    "coal": icon_coal,
    "apple": icon_apple,
    "copper": icon_copper,
    "iron": icon_iron,
    "gunp": icon_gunp,
    "lapis": icon_lapis,
    "blaze": icon_blaze,
    "blazep": icon_blazep,
    "gold": icon_gold,
    "quartz": icon_quartz,
    "red": icon_red,
    "amet": icon_amet,
    "obs": icon_obs,
    "pearl": icon_pearl,
    "dia": icon_dia,
    "em": icon_em,
    "egg": icon_egg,
    "debris": icon_debris,
    "log": icon_log,
    "planks": icon_planks,
    "stick": icon_stick,
    "snowball": icon_snowball,
    "glass": icon_glass,
    "charcoal": icon_charcoal,
    "scrap": icon_scrap,
    "neth": icon_neth,
    "brick": icon_brick,
    "torch": icon_torch,
    "tnt": icon_tnt,
    "gapple": icon_gapple,
    "eye": icon_eye,
    "iblock": icon_iblock,
    "gblock": icon_gblock,
    "dblock": icon_dblock,
    "coalblock": icon_coalblock,
    "cublock": icon_cublock,
    "lapblock": icon_lapblock,
    "qblock": icon_qblock,
    "redblock": icon_redblock,
    "eblock": icon_eblock,
    "wpick": lambda img: pick_icon(img, PICK_PALS["wood"], False),
    "spick": lambda img: pick_icon(img, PICK_PALS["stone"], False),
    "ipick": lambda img: pick_icon(img, PICK_PALS["iron"], True),
    "dpick": lambda img: pick_icon(img, PICK_PALS["diamond"], True),
    "wsword": lambda img: sword_icon(img, SWORD_PALS["wood"], False),
    "ssword": lambda img: sword_icon(img, SWORD_PALS["stone"], False),
    "isword": lambda img: sword_icon(img, SWORD_PALS["iron"], True),
    "dsword": lambda img: sword_icon(img, SWORD_PALS["diamond"], True),
    "nblock": icon_nblock,
    "bedrock": icon_bedrock,
}

for _ore_name in ORE_SPECS:
    _pal, _spots = ORE_SPECS[_ore_name]
    ICON_DRAWERS[_ore_name] = (lambda p, s: (lambda img: icon_ore(img, p, s)))(_pal, _spots)

DECO_DRAWERS = {
    "chest": icon_chest,
    "table": icon_table,
    "furnace": icon_furnace,
    "eapple": icon_eapple,
}

ITEM_NAMES = [
    "amet", "apple", "bedrock", "blaze", "blazep", "brick", "charcoal", "coal", "coalblock", "coalore",
    "cobble", "copper", "copperore", "cublock", "dblock", "debris", "dia", "diaore", "dirt", "dpick",
    "dsword", "eblock", "egg", "em", "emore", "eye", "gapple", "gblock", "glass", "gold", "goldore",
    "gunp", "iblock", "ipick", "iron", "ironore", "isword", "lapblock", "lapis", "lapisore", "log",
    "nblock", "neth", "obs", "pearl", "planks", "qblock", "quartz", "quartzore", "red", "redblock",
    "redore", "sand", "scrap", "snowball", "snowblock", "spick", "ssword", "stick", "tnt", "torch",
    "wpick", "wsword",
]


def save_icon(img, rel):
    path = os.path.join(IMG_DIR, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.resize((ICON_OUT, ICON_OUT), Image.LANCZOS).save(path, "PNG", optimize=True)


def main():
    missing = [n for n in ITEM_NAMES if n not in ICON_DRAWERS]
    extra = [n for n in ICON_DRAWERS if n not in ITEM_NAMES]
    if missing or extra:
        raise SystemExit("Item registry mismatch: missing=%s extra=%s" % (missing, extra))
    for name in ITEM_NAMES:
        img = new_canvas()
        ICON_DRAWERS[name](img)
        save_icon(img, os.path.join("items", name + ".png"))
    for name, fn in DECO_DRAWERS.items():
        img = new_canvas()
        fn(img)
        save_icon(img, os.path.join("deco", name + ".png"))
    coin = new_canvas()
    icon_coin(coin)
    save_icon(coin, "coin.png")
    lock = new_canvas()
    icon_lock(lock)
    lock.resize((160, 160), Image.LANCZOS).save(os.path.join(IMG_DIR, "lock.png"), "PNG", optimize=True)
    make_bg_tile().save(os.path.join(IMG_DIR, "dirt.png"), "PNG", optimize=True)
    print("OK: %d items, %d deco, coin, lock, tile (app icons untouched)" % (len(ITEM_NAMES), len(DECO_DRAWERS)))


if __name__ == "__main__":
    main()
