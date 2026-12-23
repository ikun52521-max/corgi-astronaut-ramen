#!/usr/bin/env python3
"""Corgi Astronaut Slurping Ramen in Zero Gravity.

Original procedural illustration drawn entirely with Pillow primitives:
a cheerful corgi in a tiny spacesuit floats before a porthole window
over Earth, slurping levitating ramen through its helmet's noodle port.
Writes a 1024x1024 PNG to /output/entry.png (or a path given as argv[1]).
"""
import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

S = 2  # supersample factor; final image is 1024x1024
W = H = 1024


def P(x, y):
    return (x * S, y * S)


def box(x0, y0, x1, y1):
    return [x0 * S, y0 * S, x1 * S, y1 * S]


def font(size, bold=True):
    names = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]
    for n in names:
        if os.path.exists(n):
            return ImageFont.truetype(n, int(size * S))
    return ImageFont.load_default()


def smooth(points, samples=14):
    """Catmull-Rom spline through points -> dense polyline."""
    pts = [points[0]] + list(points) + [points[-1]]
    out = []
    for i in range(len(pts) - 3):
        p0, p1, p2, p3 = pts[i:i + 4]
        for j in range(samples):
            t = j / samples
            t2, t3 = t * t, t * t * t
            out.append(tuple(
                0.5 * ((2 * p1[k]) + (-p0[k] + p2[k]) * t
                       + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2
                       + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3)
                for k in (0, 1)))
    out.append(points[-1])
    return out


def thick(d, points, width, fill):
    pts = [P(x, y) for x, y in smooth(points)]
    d.line(pts, fill=fill, width=int(width * S), joint="curve")
    r = width * S / 2
    for x, y in (pts[0], pts[-1]):
        d.ellipse([x - r, y - r, x + r, y + r], fill=fill)


def ell(d, cx, cy, rx, ry, **kw):
    d.ellipse(box(cx - rx, cy - ry, cx + rx, cy + ry), **kw)


def circle(d, cx, cy, r, **kw):
    ell(d, cx, cy, r, r, **kw)


def rrect(d, x0, y0, x1, y1, r, **kw):
    d.rounded_rectangle(box(x0, y0, x1, y1), radius=r * S, **kw)


def poly(d, points, **kw):
    d.polygon([P(x, y) for x, y in points], **kw)


def rot_layer(size, draw_fn, angle, center):
    """Draw on a transparent layer, rotate it, paste centred at center."""
    layer = Image.new("RGBA", (int(size[0] * S), int(size[1] * S)), (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(layer), size[0] / 2, size[1] / 2)
    layer = layer.rotate(angle, resample=Image.BICUBIC, expand=False)
    return layer, (int((center[0] - size[0] / 2) * S),
                   int((center[1] - size[1] / 2) * S))


INK = (43, 36, 64, 255)
ORANGE = (232, 138, 60, 255)
ORANGE_D = (196, 102, 38, 255)
CREAM = (255, 243, 224, 255)
PINK = (244, 150, 160, 255)
SUIT = (245, 247, 252, 255)
SUIT_SH = (196, 208, 232, 255)
TEAL = (38, 166, 178, 255)
RED = (226, 75, 75, 255)
GOLD = (250, 197, 66, 255)
NOODLE = (250, 214, 120, 255)
NOODLE_D = (226, 172, 74, 255)


def background(img):
    d = ImageDraw.Draw(img, "RGBA")
    # cabin wall: vertical gradient
    for y in range(H):
        t = y / H
        c = tuple(int(a + (b - a) * t) for a, b in
                  zip((46, 58, 102), (24, 30, 62)))
        d.line([(0, y * S), (W * S, y * S)], fill=c + (255,), width=S + 1)
    # wall panel seams + rivets
    for x in (90, 934):
        d.line([P(x, 0), P(x, H)], fill=(74, 90, 138, 255), width=2 * S)
    for y in (110, 914):
        d.line([P(0, y), P(W, y)], fill=(66, 82, 128, 255), width=2 * S)
    for x in range(60, W, 120):
        for y in (52, 972):
            circle(d, x, y, 6, fill=(150, 168, 210, 160))
            circle(d, x - 2, y - 2, 2, fill=(230, 238, 255, 200))
    # soft warm glow top-left
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    ell(gd, 240, 150, 420, 300, fill=(255, 196, 120, 52))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(90 * S // 2)))


def window(img):
    """Big round porthole with Earth, stars and a crescent moon."""
    cx, cy, r = 540, 430, 352
    d = ImageDraw.Draw(img, "RGBA")
    # outer rim shadow + metal ring
    circle(d, cx + 10, cy + 16, r + 46, fill=(10, 14, 36, 120))
    circle(d, cx, cy, r + 44, fill=(122, 140, 178, 255), outline=INK, width=5 * S)
    circle(d, cx, cy, r + 26, fill=(86, 104, 148, 255))
    circle(d, cx, cy, r + 8, fill=(160, 178, 214, 255))
    # space inside, clipped
    space = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(space)
    for y in range(int(cy - r), int(cy + r)):
        t = (y - (cy - r)) / (2 * r)
        c = tuple(int(a + (b - a) * t) for a, b in
                  zip((8, 12, 44), (30, 44, 96)))
        sd.line([P(cx - r, y), P(cx + r, y)], fill=c + (255,), width=S + 1)
    # nebula washes
    neb = Image.new("RGBA", img.size, (0, 0, 0, 0))
    nd = ImageDraw.Draw(neb)
    ell(nd, cx - 190, cy - 190, 190, 110, fill=(120, 80, 200, 70))
    ell(nd, cx + 210, cy - 90, 160, 90, fill=(40, 170, 200, 60))
    ell(nd, cx + 60, cy - 260, 130, 70, fill=(240, 120, 180, 46))
    space.alpha_composite(neb.filter(ImageFilter.GaussianBlur(45 * S)))
    sd = ImageDraw.Draw(space)
    rng = random.Random(42)
    for _ in range(210):
        x = rng.uniform(cx - r, cx + r)
        y = rng.uniform(cy - r, cy + r)
        if (x - cx) ** 2 + (y - cy) ** 2 > (r - 8) ** 2:
            continue
        rad = rng.choice([1.2, 1.6, 2.2, 3.0])
        a = rng.randint(120, 255)
        circle(sd, x, y, rad, fill=(255, 255, 240, a))
        if rad >= 3.0:
            sd.line([P(x - 9, y), P(x + 9, y)], fill=(255, 255, 230, 110),
                    width=2 * S)
            sd.line([P(x, y - 9), P(x, y + 9)], fill=(255, 255, 230, 110),
                    width=2 * S)
    # crescent moon top-right inside window
    circle(sd, cx + 238, cy - 232, 34, fill=(250, 240, 200, 255))
    circle(sd, cx + 256, cy - 244, 30, fill=(16, 24, 62, 255))
    # Earth: big arc along the bottom of the window
    ex, ey, er = cx - 30, cy + 505, 470
    circle(sd, ex, ey, er, fill=(52, 128, 214, 255))
    # continents (stylised blobs)
    for (bx, by, brx, bry) in [(cx - 260, cy + 210, 120, 52),
                               (cx - 60, cy + 268, 150, 60),
                               (cx + 180, cy + 222, 110, 48),
                               (cx + 40, cy + 190, 70, 34)]:
        ell(sd, bx, by, brx, bry, fill=(86, 196, 130, 255))
        ell(sd, bx - brx * 0.3, by - bry * 0.4, brx * 0.55, bry * 0.6,
            fill=(120, 214, 150, 255))
    # cloud swirls
    for (bx, by, brx) in [(cx - 300, cy + 170, 90), (cx - 110, cy + 215, 120),
                          (cx + 120, cy + 180, 100), (cx + 280, cy + 250, 80),
                          (cx - 20, cy + 300, 130)]:
        ell(sd, bx, by, brx, 17, fill=(255, 255, 255, 215))
        ell(sd, bx + 24, by - 13, brx * 0.55, 13, fill=(255, 255, 255, 200))
    # atmosphere rim light on Earth
    sd.arc(box(ex - er, ey - er, ex + er, ey + er), start=195, end=345,
           fill=(150, 220, 255, 255), width=9 * S)
    sd.arc(box(ex - er - 14, ey - er - 14, ex + er + 14, ey + er + 14),
           start=200, end=340, fill=(120, 200, 255, 90), width=16 * S)
    # clip to window circle
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).ellipse(box(cx - r, cy - r, cx + r, cy + r), fill=255)
    space.putalpha(mask)
    img.alpha_composite(space)
    d = ImageDraw.Draw(img, "RGBA")
    circle(d, cx, cy, r, outline=INK, width=5 * S)
    # glass sheen
    sheen = Image.new("RGBA", img.size, (0, 0, 0, 0))
    shd = ImageDraw.Draw(sheen)
    poly(shd, [(cx - 300, cy + 180), (cx - 60, cy - 330),
               (cx + 60, cy - 330), (cx - 190, cy + 240)],
         fill=(255, 255, 255, 13))
    poly(shd, [(cx - 150, cy + 260), (cx + 90, cy - 300),
               (cx + 140, cy - 290), (cx - 90, cy + 280)],
         fill=(255, 255, 255, 16))
    sa = sheen.split()[3].point(lambda a: a)
    from PIL import ImageChops
    sheen.putalpha(ImageChops.multiply(sa, mask))
    img.alpha_composite(sheen)
    d = ImageDraw.Draw(img, "RGBA")
    # rim bolts
    for i in range(16):
        a = i * math.pi / 8
        bx, by = cx + (r + 26) * math.cos(a), cy + (r + 26) * math.sin(a)
        circle(d, bx, by, 9, fill=(196, 210, 236, 255), outline=INK, width=3 * S)
        d.line([P(bx - 5, by), P(bx + 5, by)], fill=INK, width=3 * S)


def tether(d):
    thick(d, [(150, 880), (240, 820), (210, 730), (300, 660), (345, 640)],
          13, (250, 197, 66, 255))
    thick(d, [(150, 880), (240, 820), (210, 730), (300, 660), (345, 640)],
          5, (255, 226, 140, 255))
    circle(d, 150, 880, 17, fill=(160, 178, 214, 255), outline=INK, width=4 * S)
    circle(d, 150, 880, 6, fill=INK)


def corgi(img):
    """The astronaut corgi, floating centre-left, tilted with joy."""
    d = ImageDraw.Draw(img, "RGBA")
    # backpack (behind body, left side)
    rrect(d, 218, 520, 330, 720, 42, fill=(206, 219, 240, 255),
          outline=INK, width=5 * S)
    rrect(d, 238, 545, 310, 610, 16, fill=TEAL, outline=INK, width=4 * S)
    for i, c in enumerate([RED, GOLD, (90, 205, 130, 255)]):
        circle(d, 256 + i * 24, 578, 8, fill=c, outline=INK, width=3 * S)
    rrect(d, 238, 632, 310, 692, 14, fill=(255, 255, 255, 160),
          outline=INK, width=4 * S)
    # antenna from backpack with blinking ball
    thick(d, [(262, 525), (232, 440), (214, 392)], 8, INK)
    circle(d, 212, 384, 15, fill=RED, outline=INK, width=4 * S)
    circle(d, 207, 379, 5, fill=(255, 255, 255, 230))
    # tail: happy corgi nub wagging out of the suit
    ell(d, 300, 742, 44, 34, fill=ORANGE, outline=INK, width=5 * S)
    ell(d, 282, 736, 22, 17, fill=CREAM)
    # legs: short suit legs kicking in zero-g (drawn before torso bottom)
    # left leg bent up
    thick(d, [(392, 760), (352, 828), (312, 838)], 72, INK)
    thick(d, [(392, 760), (352, 828), (312, 838)], 60, SUIT)
    ell(d, 300, 842, 46, 34, fill=RED, outline=INK, width=5 * S)  # boot
    ell(d, 282, 830, 18, 12, fill=(255, 255, 255, 140))
    # right leg stretched down-right
    thick(d, [(520, 768), (566, 840), (612, 862)], 72, INK)
    thick(d, [(520, 768), (566, 840), (612, 862)], 60, SUIT)
    ell(d, 632, 868, 48, 35, fill=RED, outline=INK, width=5 * S)
    ell(d, 614, 855, 18, 12, fill=(255, 255, 255, 140))
    # torso: plump suit body
    ell(d, 462, 648, 168, 158, fill=SUIT, outline=INK, width=6 * S)
    ell(d, 462, 690, 118, 104, fill=(255, 255, 255, 255))  # belly panel
    # suit shading crescent
    d.arc(box(462 - 168, 648 - 158, 462 + 168, 648 + 158), start=300, end=80,
          fill=SUIT_SH, width=20 * S)
    # belt
    d.arc(box(330, 660, 594, 820), start=25, end=155, fill=TEAL, width=22 * S)
    rrect(d, 436, 752, 488, 790, 10, fill=GOLD, outline=INK, width=4 * S)
    # chest control panel
    rrect(d, 398, 596, 528, 682, 20, fill=(52, 66, 110, 255),
          outline=INK, width=5 * S)
    rrect(d, 412, 610, 470, 640, 8, fill=(120, 230, 220, 255))
    # tiny heartbeat line on the screen
    thick(d, [(416, 626), (428, 626), (434, 614), (442, 634), (448, 626),
              (466, 626)], 4, (20, 90, 90, 255))
    for i, c in enumerate([RED, GOLD, (90, 205, 130, 255), (120, 170, 255, 255)]):
        circle(d, 492 + (i % 2) * 24, 620 + (i // 2) * 28, 9, fill=c,
               outline=INK, width=3 * S)
    # mission patch: paw planet
    circle(d, 356, 586, 34, fill=(38, 60, 130, 255), outline=GOLD, width=5 * S)
    circle(d, 356, 592, 13, fill=ORANGE)
    for dx, dy in [(-16, -12), (0, -18), (16, -12)]:
        circle(d, 356 + dx, 592 + dy, 6, fill=ORANGE)
    d.arc(box(316, 566, 396, 606), start=15, end=165, fill=GOLD, width=5 * S)
    # left arm waving / reaching toward floating egg
    thick(d, [(330, 620), (252, 580), (206, 512)], 68, INK)
    thick(d, [(330, 620), (252, 580), (206, 512)], 56, SUIT)
    circle(d, 200, 500, 36, fill=SUIT, outline=INK, width=5 * S)  # glove
    ell(d, 200, 492, 20, 16, fill=ORANGE)  # paw pad hint
    for dx, dy in [(-18, -16), (0, -22), (18, -16)]:
        circle(d, 200 + dx, 492 + dy, 8, fill=ORANGE)
    # right arm reaching to chopsticks (drawn up to paw; sticks later)
    thick(d, [(578, 618), (716, 544), (820, 440)], 68, INK)
    thick(d, [(578, 618), (716, 544), (820, 440)], 56, SUIT)
    # suit seam stripes on arms
    d.arc(box(700, 486, 776, 562), start=200, end=330, fill=RED, width=12 * S)

    # ---- head inside helmet bubble ----
    hx, hy = 462, 402
    # ears: big upright corgi ears
    for sgn in (-1, 1):
        ex = hx + sgn * 92
        poly(d, [(ex - 52, hy - 62), (ex + sgn * 6, hy - 196),
                 (ex + 58, hy - 70)], fill=ORANGE, outline=INK, width=6 * S)
        poly(d, [(ex - 28, hy - 78), (ex + sgn * 4, hy - 164),
                 (ex + 34, hy - 84)], fill=PINK)
    # head
    ell(d, hx, hy, 138, 122, fill=ORANGE, outline=INK, width=6 * S)
    # white blaze + muzzle
    ell(d, hx, hy + 58, 88, 66, fill=CREAM)
    poly(d, [(hx - 34, hy - 118), (hx + 34, hy - 118), (hx + 16, hy + 6),
             (hx - 16, hy + 6)], fill=CREAM)
    # cheek fluff
    for sgn in (-1, 1):
        ell(d, hx + sgn * 118, hy + 52, 34, 44, fill=ORANGE)
        ell(d, hx + sgn * 126, hy + 66, 20, 30, fill=CREAM)
    # happy closed-arc eyes (bliss) with highlights row above
    for sgn in (-1, 1):
        ex = hx + sgn * 62
        d.arc(box(ex - 26, hy - 38, ex + 26, hy + 14), start=195, end=345,
              fill=INK, width=9 * S)
        # brow dots
        ell(d, ex, hy - 58, 13, 8, fill=CREAM)
    # blush
    for sgn in (-1, 1):
        ell(d, hx + sgn * 96, hy + 38, 24, 14, fill=(250, 150, 140, 190))
    # nose
    ell(d, hx, hy + 34, 26, 19, fill=(52, 40, 56, 255))
    ell(d, hx - 8, hy + 28, 9, 6, fill=(255, 255, 255, 200))
    # open slurping mouth: O shape around the noodle
    ell(d, hx + 6, hy + 82, 30, 34, fill=(120, 44, 52, 255),
        outline=INK, width=5 * S)
    ell(d, hx + 6, hy + 98, 19, 15, fill=(240, 120, 140, 255))  # tongue
    # helmet bubble
    circle(d, hx, hy - 18, 196, outline=(210, 232, 255, 255), width=7 * S)
    # collar ring
    d.arc(box(hx - 150, hy + 96, hx + 150, hy + 216), start=15, end=165,
          fill=(160, 178, 214, 255), width=26 * S)
    d.arc(box(hx - 150, hy + 96, hx + 150, hy + 216), start=15, end=165,
          fill=INK, width=4 * S)
    # glass reflections
    d.arc(box(hx - 176, hy - 194, hx + 176, hy + 158), start=118, end=168,
          fill=(255, 255, 255, 235), width=15 * S)
    d.arc(box(hx - 150, hy - 168, hx + 150, hy + 132), start=126, end=152,
          fill=(255, 255, 255, 150), width=8 * S)
    # noodle port: little ring on the bubble where the strand enters
    px, py = hx + 152, hy + 66
    circle(d, px, py, 30, fill=GOLD, outline=INK, width=5 * S)
    circle(d, px, py, 13, fill=(120, 84, 30, 255))
    return (hx + 6, hy + 82), (px, py), (722, 540)


def ramen(img, mouth, port, paw):
    d = ImageDraw.Draw(img, "RGBA")
    cup_cx, cup_cy = 806, 560
    # levitating noodle ribbons escaping the cup, looping in zero-g
    ribbons = [
        [(770, 470), (700, 400), (640, 440), (660, 520), (730, 540)],
        [(820, 452), (780, 360), (700, 330), (650, 380)],
        [(856, 478), (900, 400), (862, 330), (796, 338)],
    ]
    for pts in ribbons:
        thick(d, pts, 17, NOODLE_D)
        thick(d, pts, 11, NOODLE)
    # the hero strand: cup -> chopsticks -> noodle port -> mouth
    hero = [(796, 462), (748, 414), (712, 462), (724, 528), (682, 552),
            port, (566, 522), (516, 496), mouth]
    thick(d, hero, 16, NOODLE_D)
    thick(d, hero, 10, NOODLE)
    # a second loose strand dangling from the sticks
    loose = [(724, 470), (690, 520), (706, 590), (676, 640)]
    thick(d, loose, 13, NOODLE_D)
    thick(d, loose, 8, NOODLE)
    circle(d, 676, 646, 9, fill=NOODLE, outline=NOODLE_D, width=3 * S)
    # chopsticks held by the paw, tips pinching the hero strand
    for off in (-13, 13):
        thick(d, [(906, 348 + off), (816, 402 + off // 2), (720, 464 + off // 3)],
              13, (146, 92, 48, 255))
        thick(d, [(906, 348 + off), (816, 402 + off // 2), (720, 464 + off // 3)],
              5, (196, 140, 84, 255))
    # paw glove gripping the sticks
    circle(d, paw[0] + 108, paw[1] - 128, 38, fill=SUIT, outline=INK, width=5 * S)
    ell(d, paw[0] + 102, paw[1] - 136, 19, 15, fill=ORANGE)
    for dx, dy in [(-17, -15), (1, -21), (18, -14)]:
        circle(d, paw[0] + 102 + dx, paw[1] - 136 + dy, 8, fill=ORANGE)
    # cup body (tilted trapezoid, drawn rotated)
    def draw_cup(dd, cx, cy):
        poly(dd, [(cx - 108, cy - 66), (cx + 108, cy - 66),
                  (cx + 76, cy + 108), (cx - 76, cy + 108)],
             fill=(255, 250, 238, 255), outline=INK, width=6 * S)
        # red band + wave pattern
        poly(dd, [(cx - 98, cy - 6), (cx + 98, cy - 6),
                  (cx + 90, cy + 44), (cx - 90, cy + 44)], fill=RED)
        for i in range(-3, 4):
            dd.arc(box(cx + i * 27 - 15, cy + 2, cx + i * 27 + 15, cy + 30),
                   start=0, end=180, fill=(255, 255, 255, 220), width=4 * S)
        f = font(34)
        dd.text(P(cx, cy + 74), "RAMEN", font=f, fill=RED, anchor="mm")
        # broth surface
        ell(dd, cx, cy - 66, 108, 30, fill=(244, 166, 76, 255),
            outline=INK, width=6 * S)
        ell(dd, cx, cy - 70, 88, 21, fill=(250, 190, 102, 255))
        # noodle swirls on the surface
        for (sx, sy, sr) in [(-48, -70, 26), (6, -76, 30), (54, -66, 22)]:
            dd.arc(box(cx + sx - sr, cy + sy - sr // 2,
                       cx + sx + sr, cy + sy + sr // 2),
                   start=10, end=330, fill=NOODLE, width=9 * S)
        # naruto slice + green onions on top
        circle(dd, cx - 58, cy - 78, 17, fill=(255, 255, 255, 255),
               outline=INK, width=3 * S)
        dd.arc(box(cx - 68, cy - 88, cx - 48, cy - 68), start=0, end=300,
               fill=(244, 120, 150, 255), width=6 * S)
        rng = random.Random(7)
        for _ in range(9):
            gx = cx + rng.uniform(-80, 80)
            gy = cy - 66 + rng.uniform(-14, 12)
            circle(dd, gx, gy, 6, fill=(96, 196, 110, 255),
                   outline=(46, 130, 66, 255), width=2 * S)
    layer, pos = rot_layer((300, 300), draw_cup, 14, (cup_cx, cup_cy))
    img.alpha_composite(layer, pos)
    d = ImageDraw.Draw(img, "RGBA")
    # peeled foil lid flapping beside the cup
    poly(d, [(648, 690), (724, 660), (744, 714), (674, 748)],
         fill=(214, 224, 240, 255), outline=INK, width=4 * S)
    poly(d, [(664, 698), (716, 676), (728, 708), (680, 734)],
         fill=(240, 246, 255, 255))
    # steam curls rising and curling into a heart-ish swirl
    for pts in [[(760, 420), (736, 372), (764, 330), (742, 292)],
                [(838, 428), (862, 380), (836, 338), (858, 300)]]:
        thick(d, pts, 9, (255, 255, 255, 120))


def floaters(img):
    """Zero-g extras: broth orbs, egg, shrimp, onions, packet, spoon."""
    d = ImageDraw.Draw(img, "RGBA")
    # broth droplets as shiny orbs
    for (x, y, r) in [(668, 300, 17), (716, 236, 12), (606, 352, 10),
                      (884, 300, 14), (928, 452, 11), (640, 668, 13),
                      (902, 690, 16), (556, 262, 9), (170, 660, 11),
                      (120, 420, 9), (940, 600, 9)]:
        circle(d, x, y, r, fill=(250, 190, 102, 235), outline=NOODLE_D,
               width=3 * S)
        circle(d, x - r * 0.35, y - r * 0.4, r * 0.32,
               fill=(255, 255, 255, 235))
    # halved marinated egg drifting by the waving paw
    def draw_egg(dd, cx, cy):
        ell(dd, cx, cy, 42, 52, fill=(255, 252, 244, 255), outline=INK,
            width=5 * S)
        circle(dd, cx, cy + 8, 24, fill=(250, 164, 52, 255), outline=INK,
               width=4 * S)
        circle(dd, cx - 8, cy, 7, fill=(255, 220, 150, 255))
    layer, pos = rot_layer((130, 150), draw_egg, -24, (168, 344))
    img.alpha_composite(layer, pos)
    # shrimp curled like a comma
    def draw_shrimp(dd, cx, cy):
        dd.arc(box(cx - 44, cy - 44, cx + 44, cy + 44), start=300, end=190,
               fill=(248, 138, 110, 255), width=30 * S)
        for a in range(310, 560, 42):
            rad = math.radians(a % 360)
            x1, y1 = cx + 30 * math.cos(rad), cy + 30 * math.sin(rad)
            x2, y2 = cx + 58 * math.cos(rad), cy + 58 * math.sin(rad)
            dd.line([P(x1, y1), P(x2, y2)], fill=(214, 92, 70, 255),
                    width=5 * S)
        poly(dd, [(cx + 40, cy + 30), (cx + 78, cy + 52), (cx + 34, cy + 62)],
             fill=(248, 138, 110, 255), outline=INK, width=4 * S)
        circle(dd, cx + 34, cy - 38, 6, fill=INK)
    layer, pos = rot_layer((150, 150), draw_shrimp, -14, (836, 222))
    img.alpha_composite(layer, pos)
    d = ImageDraw.Draw(img, "RGBA")
    # green onion rings
    for (x, y, r) in [(600, 180, 13), (952, 356, 11), (250, 238, 12),
                      (700, 760, 12), (120, 560, 10)]:
        circle(d, x, y, r, outline=(96, 196, 110, 255), width=7 * S)
        circle(d, x, y, r - 6, outline=(160, 226, 170, 255), width=3 * S)
    # seasoning packet tumbling away
    def draw_packet(dd, cx, cy):
        rrect(dd, cx - 44, cy - 30, cx + 44, cy + 30, 8, fill=TEAL,
              outline=INK, width=4 * S)
        for i in range(-3, 4):
            dd.line([P(cx + i * 12, cy - 30), P(cx + i * 12, cy - 20)],
                    fill=INK, width=3 * S)
            dd.line([P(cx + i * 12, cy + 20), P(cx + i * 12, cy + 30)],
                    fill=INK, width=3 * S)
        dd.text(P(cx, cy), "YUM", font=font(24), fill=(255, 255, 255, 255),
                anchor="mm")
    layer, pos = rot_layer((130, 110), draw_packet, 28, (196, 800))
    img.alpha_composite(layer, pos)
    # spoon drifting bottom-right
    def draw_spoon(dd, cx, cy):
        thick(dd, [(cx - 6, cy + 6), (cx + 52, cy + 64)], 13,
              (190, 202, 224, 255))
        ell(dd, cx - 24, cy - 18, 34, 26, fill=(214, 224, 240, 255),
            outline=INK, width=4 * S)
        ell(dd, cx - 28, cy - 22, 20, 14, fill=(255, 255, 255, 200))
    layer, pos = rot_layer((180, 180), draw_spoon, -12, (856, 812))
    img.alpha_composite(layer, pos)
    # sparkles / motion stars around the corgi
    d = ImageDraw.Draw(img, "RGBA")
    for (x, y, r) in [(238, 300, 16), (700, 150, 13), (130, 730, 12),
                      (958, 780, 14), (330, 150, 11)]:
        poly(d, [(x, y - r), (x + r * 0.28, y - r * 0.28), (x + r, y),
                 (x + r * 0.28, y + r * 0.28), (x, y + r),
                 (x - r * 0.28, y + r * 0.28), (x - r, y),
                 (x - r * 0.28, y - r * 0.28)], fill=(255, 226, 140, 235))


def vignette(img):
    v = Image.new("RGBA", img.size, (0, 0, 0, 0))
    vd = ImageDraw.Draw(v)
    ell(vd, 512, 500, 760, 700, fill=(0, 0, 0, 0))
    # darken corners with a blurred inverse ellipse
    mask = Image.new("L", img.size, 255)
    md = ImageDraw.Draw(mask)
    md.ellipse(box(512 - 720, 500 - 660, 512 + 720, 500 + 660), fill=0)
    mask = mask.filter(ImageFilter.GaussianBlur(120 * S))
    dark = Image.new("RGBA", img.size, (6, 8, 26, 150))
    img.paste(dark, (0, 0), mask)


def main():
    img = Image.new("RGBA", (W * S, H * S), (24, 30, 62, 255))
    background(img)
    window(img)
    d = ImageDraw.Draw(img, "RGBA")
    tether(d)
    mouth, port, paw = corgi(img)
    ramen(img, mouth, port, paw)
    floaters(img)
    vignette(img)
    out = img.convert("RGB").resize((W, H), Image.LANCZOS)
    if len(sys.argv) > 1:
        path = sys.argv[1]
    elif os.path.isdir("/output") or os.access("/", os.W_OK):
        path = "/output/entry.png"
    else:
        path = os.path.join("output", "entry.png")
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    out.save(path, "PNG", optimize=True)
    print(f"wrote {path} {out.size[0]}x{out.size[1]} "
          f"{os.path.getsize(path)} bytes")


if __name__ == "__main__":
    main()
