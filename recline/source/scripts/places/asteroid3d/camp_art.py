"""Paints the pictures of our own that the camp wears: star charts, embroidery, two carpets, book bindings, worn enamel.
Every constellation, planet and script here is invented; nothing can be read. python camp_art.py [charts needle rugs books enamel plain]"""
import math
import os
import random
import shutil
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw

ART = '/home/user/space/art/camp'
MANOR, CASTLE = '/home/user/manor/art', '/home/user/castle/art'
TAU, S, K = math.tau, 1024, 2                       # pictures are painted at K times their size
SHEET = dict(chart=(0, 0, 640, 640), orbits=(640, 0, 1024, 384), book=(640, 384, 1024, 640), lantern=(0, 640, 384, 1024), globe=(384, 640, 896, 896), blank=(896, 640, 1024, 768),
             sketch=(896, 768, 1024, 896), dial=(384, 896, 512, 1024), dial2=(512, 896, 640, 1024), moon=(640, 896, 768, 1024), tin=(768, 896, 896, 1024), dark=(896, 896, 1024, 1024))
RECT = dict(bouquet=(0, 0, 510, 510), vine=(513, 0, 1023, 510), trellis=(0, 513, 510, 895), page=(513, 513, 767, 895), flame=(770, 513, 1023, 895), gimp=(0, 900, 1024, 932), fringe=(0, 936, 1024, 1024))  # as the manor's needlework
INK, GOLD, NIGHT = (58, 38, 24), (196, 148, 66), (24, 33, 62)


def save(name, a):
    p = f'{ART}/{name}.png'; os.makedirs(os.path.dirname(p), exist_ok=True)
    a = np.clip(np.asarray(a, 'f4'), 0, 1); a = cv2.resize(a, (S, S), interpolation=cv2.INTER_AREA)
    Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('u1')).save(p)


def noise(h, w, cell, seed, octaves=4):
    """Soft noise 0..1 that repeats seamlessly; `cell`: its largest blob in pixels."""
    g = np.random.default_rng(seed); out = np.zeros((h, w), 'f4'); amp = 1.0; tot = 0
    cy, cx = cell if isinstance(cell, tuple) else (cell, cell)
    for _ in range(octaves):
        n, m = max(2, round(h / cy)), max(2, round(w / cx)); a = g.random((n, m)).astype('f4'); a = np.pad(a, 2, 'wrap')
        b = cv2.resize(a, (int(w * (m + 4) / m), int(h * (n + 4) / n)), interpolation=cv2.INTER_CUBIC); oy, ox = int(2 * h / n), int(2 * w / m)
        out += amp * b[oy:oy + h, ox:ox + w]; tot += amp; amp *= .55; cy, cx = max(1.5, cy / 2), max(1.5, cx / 2)
    return np.clip(out / tot, 0, 1)


def normals(ht, k):
    gx = (np.roll(ht, -1, 1) - np.roll(ht, 1, 1)) / 2 * k; gy = (np.roll(ht, 1, 0) - np.roll(ht, -1, 0)) / 2 * k
    n = np.dstack([-gx, -gy, np.ones_like(gx)]); return n / np.linalg.norm(n, axis=2, keepdims=True) * .5 + .5


def star(d, x, y, r, col, n=8, inner=.36, turn=0.0, long=None):
    """A star of n points; every second one shorter when `long` is given."""
    p = []
    for i in range(n * 2):
        q = r * (inner if i % 2 else (1 if long is None or (i // 2) % 2 == 0 else long)); a = turn - math.pi / 2 + math.pi * i / n; p.append((x + q * math.cos(a), y + q * math.sin(a)))
    d.polygon(p, fill=col)


def moon(d, x, y, r, col, ground, phase=.5, turn=0.0):
    """A crescent: a disc bitten by the ground's colour."""
    d.ellipse([x - r, y - r, x + r, y + r], fill=col); q = r * .86; o = r * phase
    d.ellipse([x - q + o * math.cos(turn), y - q + o * math.sin(turn), x + q + o * math.cos(turn), y + q + o * math.sin(turn)], fill=ground)


def constellation(d, rnd, x, y, size, star_, line, n=7, w=2):
    """A made-up figure: a wandering chain of stars with a branch or two."""
    p = [(x, y)]; a = rnd.uniform(0, TAU)
    for _ in range(n - 1):
        a += rnd.uniform(-1.1, 1.1); q = p[-1] if rnd.random() < .8 else rnd.choice(p); s = size / n * rnd.uniform(1.1, 2.1); p.append((q[0] + s * math.cos(a), q[1] + s * math.sin(a)))
        d.line([q, p[-1]], fill=line, width=w)
    for q in p: star(d, *q, rnd.uniform(2.6, 5.2) * w, star_, 4 if rnd.random() < .5 else 8, .34)
    return p


def script(d, x0, y0, x1, y1, step, rnd, col, w=2):
    """Lines of a handwriting nobody can read."""
    y = y0
    while y < y1:
        x = x0; end = x1 - (rnd.uniform(0, .4) * (x1 - x0) if rnd.random() < .15 else rnd.uniform(0, 14))
        while x < end:
            l = rnd.uniform(1.2, 4.2) * step * .55; n = max(4, int(l / step * 7)); p = [(x + l * i / n, y + step * .17 * math.sin(i * 2.1 + rnd.uniform(-.5, .5)) - (step * .34 if rnd.random() < .10 else 0)) for i in range(n + 1)]
            d.line(p, fill=col, width=w, joint='curve'); x += l + step * .35
        y += step


def parchment(h, w, seed, base=(206, 176, 124)):
    a, b, c = noise(h, w, 170, seed), noise(h, w, 34, seed + 1), noise(h, w, 5, seed + 2, 2); y, x = np.mgrid[0:h, 0:w]; e = np.minimum(np.minimum(x, w - x) / w, np.minimum(y, h - y) / h)
    return np.array(base, 'f4') / 255 * (.80 + .30 * a + .14 * b + .08 * c - .22 * np.exp(-e / .035))[..., None]


def onto(base, draw, soft=.6, seed=9):
    """Ink soaks into the paper: `draw` paints on a mask-like picture that is multiplied in."""
    h, w = base.shape[:2]; im = Image.new('RGB', (w, h), (255, 255, 255)); draw(ImageDraw.Draw(im), w, h); a = cv2.GaussianBlur(np.asarray(im, 'f4') / 255, (0, 0), soft)
    k = .82 + .18 * noise(h, w, 14, seed)[..., None]; return base * (1 - (1 - a) * k)


def charts():
    n = S * K; img = np.zeros((n, n, 3), 'f4'); r = random.Random(4)

    def put(name, a):
        x0, y0, x1, y1 = (q * K for q in SHEET[name]); assert a.shape[:2] == (y1 - y0, x1 - x0), (name, a.shape); img[y0:y1, x0:x1] = a

    def size(name): x0, y0, x1, y1 = SHEET[name]; return (y1 - y0) * K, (x1 - x0) * K
    # the great planisphere: an indigo sky on parchment
    h, w = size('chart'); base = parchment(h, w, 1); c = w / 2; R = w * .425
    im = Image.fromarray((base * 255).clip(0, 255).astype('u1')); d = ImageDraw.Draw(im)
    for q, col, k in ((1.075, INK, 3), (1.06, GOLD, 7), (1.035, INK, 2)): d.ellipse([c - R * q, c - R * q, c + R * q, c + R * q], outline=col, width=k)
    d.ellipse([c - R, c - R, c + R, c + R], fill=NIGHT)
    for i in range(180): a = TAU * i / 180; e = 1.035 - (.030 if i % 15 == 0 else .018 if i % 5 == 0 else .009); d.line([(c + R * 1.035 * math.cos(a), c + R * 1.035 * math.sin(a)), (c + R * e * math.cos(a), c + R * e * math.sin(a))], fill=INK, width=3)
    for q in (.33, .62, .88): d.ellipse([c - R * q, c - R * q, c + R * q, c + R * q], outline=(82, 88, 104), width=2)
    for i in range(12): a = TAU * i / 12; d.line([(c + R * .08 * math.cos(a), c + R * .08 * math.sin(a)), (c + R * math.cos(a), c + R * math.sin(a))], fill=(58, 66, 90), width=2)
    q = R * .70; d.ellipse([c - q + R * .22, c - q - R * .10, c + q + R * .22, c + q - R * .10], outline=(150, 98, 60), width=3)
    glow = np.asarray(im, 'f4') / 255; y, x = np.mgrid[0:h, 0:w]; t = (x - c) * .55 + (y - c) * .83; band = np.exp(-((t - 80 * np.sin((x - y) / 260)) / (R * .15)) ** 2) * (np.hypot(x - c, y - c) < R * .99) * np.clip(noise(h, w, 90, 21) * 1.9 - .45, 0, 1)
    glow += band[..., None] * np.array([.24, .23, .22]); im = Image.fromarray((glow * 255).clip(0, 255).astype('u1')); d = ImageDraw.Draw(im)
    for _ in range(620):
        a, q = r.uniform(0, TAU), R * .985 * r.random() ** .5; s = r.choice([1, 1, 1, 2, 2, 3]); X, Y = c + q * math.cos(a), c + q * math.sin(a); d.ellipse([X - s, Y - s, X + s, Y + s], fill=(226, 208, 164))
    for i in range(17): a = i * 2.4; q = R * .83 * ((i + .6) / 17) ** .5; constellation(d, r, c + q * math.cos(a), c + q * math.sin(a), R * .24, (240, 206, 130), (150, 128, 88), r.randrange(5, 9), 3)
    star(d, c, c, R * .07, GOLD, 16, .5, 0, .7); d.ellipse([c - R * .025] * 2 + [c + R * .025] * 2, fill=(236, 206, 140))
    for sx in (-1, 1):
        for sy in (-1, 1):
            X, Y = c + sx * w * .425, c + sy * w * .425
            for q in (.052, .046): d.ellipse([X - w * q, Y - w * q, X + w * q, Y + w * q], outline=INK, width=3)
            if sx * sy > 0: star(d, X, Y, w * .040, (150, 90, 44), 12, .55, 0, .75); d.ellipse([X - 17, Y - 17, X + 17, Y + 17], fill=GOLD)
            else: moon(d, X, Y, w * .034, (118, 104, 84), (196, 166, 116), .5, 0 if sx > 0 else math.pi)
    a = np.asarray(im, 'f4') / 255; put('chart', a * (.86 + .28 * noise(h, w, 24, 6))[..., None])

    def orbits(d, w, h):
        cx, cy = w * .42, h * .56; q = 22; d.rectangle([q, q, w - q, h - q], outline=INK, width=4); d.rectangle([q + 10, q + 10, w - q - 10, h - q - 10], outline=INK, width=2)
        star(d, cx, cy, 44, (176, 104, 40), 16, .55, 0, .75); d.ellipse([cx - 18, cy - 18, cx + 18, cy + 18], fill=(226, 176, 90)); cols = [(150, 100, 60), (90, 120, 130), (170, 90, 60), (190, 160, 110), (120, 110, 140)]
        for i, e in enumerate((74, 118, 172, 238, 318)):
            b = e * .80; d.arc([cx - e, cy - b, cx + e, cy + b], 0, 360, fill=INK, width=2); a = 2.4 + i * 1.75; X, Y = cx + e * math.cos(a), cy + b * math.sin(a); s = (9, 12, 11, 26, 19)[i]
            if i == 3: d.ellipse([X - 46, Y - 12, X + 46, Y + 12], outline=INK, width=4)
            d.ellipse([X - s, Y - s, X + s, Y + s], fill=cols[i], outline=INK, width=3)
            if i in (2, 4): d.ellipse([X + s + 9, Y - 13, X + s + 17, Y - 5], fill=INK)
        p = [(w * .97 - 520 * t + 90, h * .10 + 300 * t * t + 40) for t in np.linspace(0.08, .9, 30)]; d.line(p[::1], fill=(130, 90, 50), width=2); star(d, *p[9], 17, (150, 90, 44), 8, .4)
        for o in (-9, 0, 9): d.line([p[9], (p[3][0] + 10, p[3][1] + o * 1.6)], fill=INK, width=2)
        script(d, w * .70, h * .74, w * .92, h * .90, 22, r, INK, 2); script(d, 60, 60, w * .34, 110, 22, r, INK, 2)
    h, w = size('orbits'); put('orbits', onto(parchment(h, w, 12, (198, 166, 116)), orbits))

    def pages(d, w, h):
        for s in (0, 1):
            x0, x1 = s * w / 2 + 44 - 10 * s, (s + 1) * w / 2 - 34 - 10 * (1 - s)
            if s == 0:
                X, Y = (x0 + x1) / 2, h * .30; d.rectangle([x0 + 20, 46, x1 - 20, h * .52], outline=INK, width=3); q = 58
                d.ellipse([X - q, Y - q, X + q, Y + q], outline=INK, width=3); d.arc([X - 118, Y - 26, X + 118, Y + 34], -28, 208, fill=INK, width=4); d.arc([X - 98, Y - 18, X + 98, Y + 26], -20, 200, fill=INK, width=2)
                for i in range(15): t = -q + 10 + i * 7.4; e = math.sqrt(max(0, q * q - t * t)); d.line([(X + e * .1 + 8, Y + t), (X + e, Y + t)], fill=(110, 84, 58), width=2)
                for _ in range(9): star(d, r.uniform(x0 + 40, x1 - 40), r.uniform(64, h * .48), 7, INK, 4)
                script(d, x0, h * .60, x1, h * .90, 21, r, INK, 2)
            else: script(d, x0, 54, x1, h * .90, 21, r, INK, 2)
    h, w = size('book'); b = parchment(h, w, 22, (218, 194, 146)); x = np.abs(np.linspace(-1, 1, w)); b *= (1 - .45 * np.exp(-x / .05))[None, :, None]; put('book', onto(b, pages))
    # lantern paper: strong fibres, lit from behind (this cell is used as a glowing picture)
    h, w = size('lantern'); f = np.zeros((h, w), 'u1')
    for _ in range(520): a = r.uniform(0, TAU); p = [r.uniform(0, w), r.uniform(0, h)]; pts = [tuple(p)]; [(pts.append((pts[-1][0] + 26 * math.cos(a + i * .1), pts[-1][1] + 26 * math.sin(a + i * .1)))) for i in range(r.randrange(2, 6))]; cv2.polylines(f, [np.array(pts, 'i4')], False, r.randrange(50, 170), 2, cv2.LINE_AA)
    f = cv2.GaussianBlur(f.astype('f4') / 255, (0, 0), 1.2); v = np.linspace(1, 0, h)[:, None]; g = .40 + .72 * np.exp(-((v - .42) / .34) ** 2); g = g * (.84 + .30 * noise(h, w, 80, 31)) * (1 - .28 * f)
    put('lantern', np.stack([g * 1.0, g ** 1.35 * .66, g ** 1.9 * .30], -1).clip(0, 1))
    # a globe of the heavens, in deep blue and gold
    h, w = size('globe'); a = np.array(NIGHT, 'f4') / 255 * (1.0 + .9 * noise(h, w, 120, 41))[..., None]; im = Image.fromarray((a * 255).clip(0, 255).astype('u1')); d = ImageDraw.Draw(im)
    for i in range(13): d.line([(i * w / 12, 0), (i * w / 12, h)], fill=(92, 88, 82), width=2)
    for i in range(1, 6): d.line([(0, i * h / 6), (w, i * h / 6)], fill=(92, 88, 82) if i != 3 else GOLD, width=2 if i != 3 else 5)
    d.line([(x, h / 2 + h * .13 * math.sin(x / w * TAU)) for x in range(0, w, 8)], fill=(170, 100, 58), width=4)
    for _ in range(500): X, Y, s = r.uniform(0, w), r.uniform(0, h), r.choice([1, 1, 2, 2, 3]); d.ellipse([X - s, Y - s, X + s, Y + s], fill=(226, 206, 160))
    for i in range(13): constellation(d, r, w * (i + .5) / 13, h * (.32 + .36 * ((i * 5) % 7) / 6), 190, (236, 200, 120), (168, 138, 82), 7, 3)
    put('globe', np.asarray(im, 'f4') / 255)
    h, w = size('blank'); put('blank', parchment(h, w, 51))

    def sketch(d, w, h):
        cx, cy = w * .5, h * .46
        for i in range(26): t = -46 + i * 3.6; e = math.sqrt(max(0, 46 ** 2 - t * t)); d.line([(cx - e, cy + t), (cx + e * (1 - .3 * (i % 3)), cy + t)], fill=(150, 116, 84), width=2)
        d.ellipse([cx - 46, cy - 46, cx + 46, cy + 46], outline=INK, width=3); d.arc([cx - 92, cy - 22, cx + 92, cy + 26], -35, 215, fill=INK, width=4)
        for _ in range(8): star(d, r.uniform(20, w - 20), r.uniform(20, h * .8), 7, INK, 4)
        script(d, 40, h * .84, w - 40, h * .9, 22, r, INK, 2)
    h, w = size('sketch'); put('sketch', onto(parchment(h, w, 52), sketch))
    for k, nm in enumerate(('dial', 'dial2')):
        h, w = size(nm); im = Image.new('RGB', (w, h), (30, 27, 24) if k else (214, 200, 168)); d = ImageDraw.Draw(im); c = w / 2; fg = (220, 196, 140) if k else (40, 32, 26); d.ellipse([6, 6, w - 6, h - 6], outline=fg, width=4)
        for i in range(41):
            a = math.radians(135 + 270 * i / 40); q = .80 if i % 5 else .70; d.line([(c + c * .88 * math.cos(a), c + c * .88 * math.sin(a)), (c + c * q * math.cos(a), c + c * q * math.sin(a))], fill=(170, 40, 28) if i > 33 else fg, width=5 if i % 5 == 0 else 3)
        a = math.radians(230 + 60 * k); d.polygon([(c + c * .70 * math.cos(a), c + c * .70 * math.sin(a)), (c - 9 * math.sin(a), c + 9 * math.cos(a)), (c - 30 * math.cos(a), c - 30 * math.sin(a)), (c + 9 * math.sin(a), c - 9 * math.cos(a))], fill=(168, 60, 34)); d.ellipse([c - 14] * 2 + [c + 14] * 2, fill=fg)
        for i in range(3): star(d, c + (i - 1) * 34, c * 1.42, 11, fg, 4 + 4 * (i == 1))
        put(nm, np.asarray(im, 'f4') / 255 * (.86 + .2 * noise(h, w, 40, 60 + k))[..., None])
    h, w = size('moon'); y, x = np.mgrid[0:h, 0:w]; a = parchment(h, w, 71) * .5 + .12; g = noise(h, w, 60, 72); D = np.hypot(x - w / 2, y - h / 2) / (w * .42); m = np.clip((1 - D) * 40, 0, 1); a = a * (1 - m[..., None]) + (np.array([.80, .74, .62]) * (.45 + .62 * g)[..., None]) * m[..., None]; put('moon', a)
    h, w = size('tin'); im = Image.new('RGB', (w, h), (22, 62, 66)); d = ImageDraw.Draw(im)
    for y in (18, 26, h - 26, h - 18): d.line([(0, y), (w, y)], fill=GOLD, width=3)
    for i in range(4): (moon(d, w * (i + .5) / 4, h * .5, 22, GOLD, (22, 62, 66), .5) if i % 2 else star(d, w * (i + .5) / 4, h * .5, 30, GOLD, 8, .34, 0, .6))
    for i in range(8): star(d, w * i / 8 + 16, h * (.24 if i % 2 else .76), 8, GOLD, 4)
    put('tin', np.asarray(im, 'f4') / 255 * (.8 + .35 * noise(h, w, 30, 80))[..., None]); h, w = size('dark'); put('dark', np.full((h, w, 3), .03, 'f4')); save('charts', img)


def weave(n, px, seed=3):
    """Height of a tight stitch, px pixels to a stitch: each a little slanting barrel."""
    y, x = np.mgrid[0:n, 0:n].astype('f4'); r = np.floor(y / px); u, v = ((x + (r % 2) * px * .5) / px) % 1, (y / px) % 1
    return np.clip(np.sin(np.pi * u) * np.sin(np.pi * ((v + .25 * u) % 1)), 0, 1) ** .6 * (.85 + .3 * noise(n, n, 9, seed, 2))


def cloth(im, px, seed):
    """Turns a drawing into stitches: one colour to a stitch, uneven dye, dark between them."""
    a = np.asarray(im, 'f4') / 255; n = len(a); m = round(n / px); q = cv2.resize(cv2.resize(a, (m, m), interpolation=cv2.INTER_AREA), (n, n), interpolation=cv2.INTER_NEAREST); w = weave(n, px, seed)
    dye = .78 + .30 * noise(n, n, (18, 420), seed + 1) + .14 * noise(n, n, 300, seed + 2); return (q * .7 + a * .3) * (dye * (.58 + .52 * w))[..., None], w


def needle():
    n = S * K; im = Image.new('RGB', (n, n), (20, 16, 18)); r = random.Random(8); CR, GO, IND, TEAL, RED = (222, 206, 166), (192, 142, 62), (24, 32, 66), (24, 74, 78), (112, 30, 32)

    def part(name, fn, ground):
        x0, y0, x1, y1 = (q * K for q in RECT[name]); s = Image.new('RGB', (x1 - x0, y1 - y0), ground); fn(ImageDraw.Draw(s), x1 - x0, y1 - y0, ground); im.paste(s, (x0, y0))

    def sunmoon(d, w, h, g):
        c = w / 2
        for q, col, k in ((.47, GO, 10), (.445, RED, 16), (.42, GO, 6)): d.ellipse([c - q * w, c - q * w, c + q * w, c + q * w], outline=col, width=k)
        for i in range(24): a = TAU * i / 24; (star(d, c + w * .372 * math.cos(a), c + w * .372 * math.sin(a), 24, CR, 4, .3, a) if i % 2 else d.ellipse([c + w * .372 * math.cos(a) - 9, c + w * .372 * math.sin(a) - 9, c + w * .372 * math.cos(a) + 9, c + w * .372 * math.sin(a) + 9], fill=GO))
        star(d, c, c, w * .325, GO, 16, .62, 0, .84); star(d, c, c, w * .27, RED, 16, .72, TAU / 32); d.ellipse([c - w * .185] * 2 + [c + w * .185] * 2, fill=GO); d.ellipse([c - w * .170] * 2 + [c + w * .170] * 2, fill=IND)
        moon(d, c - 8, c, w * .125, CR, IND, .52, -.5); star(d, c + w * .055, c - w * .035, 38, GO, 8, .34, 0, .6)
        for sx in (-1, 1):
            for sy in (-1, 1): star(d, c + sx * w * .43, c + sy * w * .43, 52, CR, 8, .34, 0, .55)
    part('bouquet', sunmoon, IND)

    def comet(d, w, h, g):
        for i in range(70): star(d, r.uniform(0, w), r.uniform(0, h), r.choice([7, 9, 13, 18]), r.choice([CR, GO, (120, 150, 150)]), 4, .32)
        for i in range(9):
            t = (i - 4) / 4; p = [(w * .70 - 660 * s * math.cos(.60 + t * .20), h * .30 + 660 * s * math.sin(.60 + t * .20) + 70 * s * s * t) for s in np.linspace(.08, 1 - .28 * abs(t), 24)]; d.line(p, fill=(CR, GO, (200, 110, 70))[i % 3], width=15 - 2 * abs(i - 4), joint='curve')
        star(d, w * .70, h * .30, 118, GO, 8, .42, .2, .7); star(d, w * .70, h * .30, 74, CR, 8, .5, .59)
        for q in (18, 34): d.rectangle([q, q, w - q, h - q], outline=GO if q == 18 else CR, width=7)
    part('vine', comet, TEAL)

    def lattice(d, w, h, g):
        q = w / 6
        for i in range(-8, 16):
            for s in (-1, 1): d.line([(i * q, 0), (i * q + s * h, h)], fill=(112, 78, 36), width=9)
        for j in range(-1, 2 * int(h / q) + 3):
            for i in range(-1, 8):
                x, y = i * q + (j % 2) * q / 2, j * q / 2; star(d, x, y, 17, GO, 4, .4)
                if j % 2: (moon(d, x + q / 2, y, 34, CR, g, .5, -.6) if (i + j // 2) % 3 == 0 else star(d, x + q / 2, y, 44, CR if (i + j) % 2 else (200, 150, 90), 8, .32, 0, .6))
    part('trellis', lattice, IND)
    part('page', lambda d, w, h, g: (script(d, 50, 70, w - 50, h - 60, 24, r, INK, 3)), (212, 188, 140))

    def zig(d, w, h, g):
        C = [IND, (44, 62, 104), (92, 122, 144), CR, GO, (150, 74, 44), RED, (60, 20, 34)]; H = 26
        for j in range(-12, int(h / H) + 12):
            p = [(x, j * H + 96 * abs(((x / w * 5) % 1) * 2 - 1) - 40) for x in np.linspace(0, w, 81)]; d.polygon(p + [(x, y + H + 1) for x, y in p[::-1]], fill=C[j % 8])
    part('flame', zig, IND)
    w_ = RECT['gimp']; d = ImageDraw.Draw(im)
    for x in range(0, n, 32): y0, y1 = w_[1] * K, w_[3] * K; d.ellipse([x - 4, y0 + 8, x + 28, y1 - 8], outline=GO, width=9); d.line([(x, y0 + 5), (x + 32, y0 + 5)], fill=(150, 104, 44), width=8); d.line([(x, y1 - 5), (x + 32, y1 - 5)], fill=(150, 104, 44), width=8)
    a, ht = cloth(im, 8, 5); y0 = 936 * K; y, x = np.mgrid[y0:n, 0:n].astype('f4'); u = (x / 16) % 1; c = np.sin(np.pi * u) ** .7 * (.75 + .25 * np.sin((y + x * 1.5) / 5)); a[y0:] = np.array([.56, .40, .19]) * (.35 + .75 * c)[..., None]; ht[y0:] = c
    save('needle/diff', a); save('needle/nor', normals(cv2.GaussianBlur(ht, (0, 0), 1.2) * 3.4, 1.0))


def rugs():
    n = S * K; r = random.Random(12); CR, GO, IND, RED, TEAL, BR = (206, 188, 150), (180, 136, 72), (32, 40, 70), (108, 38, 34), (40, 92, 94), (70, 42, 30)
    im = Image.new('RGB', (n, n), IND); d = ImageDraw.Draw(im); c = n / 2                       # the fireside rug, 2.9 x 2.0: x is squeezed by 1.45
    A = 1.45; sq = Image.new('RGB', (int(n * A), n), IND); d = ImageDraw.Draw(sq); W, H = sq.size; cx, cy = W / 2, H / 2
    for k, (col, w) in enumerate(((BR, 40), (GO, 14), (RED, 200), (GO, 12), (CR, 34), (GO, 10), (TEAL, 40), (GO, 8))):
        o = sum(q for _, q in ((BR, 40), (GO, 14), (RED, 200), (GO, 12), (CR, 34), (GO, 10), (TEAL, 40), (GO, 8))[:k]); d.rectangle([o, o, W - o, H - o], fill=col)
    o = 358; d.rectangle([o, o, W - o, H - o], fill=IND); m = 154; nx, ny = 15, 10
    def border(x, y, i, a):
        if i % 2 == 0: star(d, x, y, 74, GO, 8, .55, 0, .86); star(d, x, y, 52, IND, 8, .55, 0, .86); star(d, x, y, 34, CR, 8, .4, 0, .6)
        else: moon(d, x, y, 46, CR, RED, .5, a); star(d, x + 22 * math.cos(a), y + 22 * math.sin(a), 20, GO, 4, .36)
    for i in range(nx): x = m + (W - 2 * m) * i / (nx - 1); border(x, m, i, math.pi / 2); border(x, H - m, i, -math.pi / 2)
    for i in range(1, ny): y = m + (H - 2 * m) * i / ny; border(m, y, i if ny % 2 == 0 else i, 0); border(W - m, y, i, math.pi)
    for i in range(int((W - 600) / 34)): x = 300 + i * 34 + 8; [d.polygon([(x, y - 11), (x + 11, y), (x, y + 11), (x - 11, y)], fill=RED if i % 2 else TEAL) for y in (283, H - 283)]
    for i in range(int((H - 600) / 34)): y = 300 + i * 34 + 8; [d.polygon([(x, y - 11), (x + 11, y), (x, y + 11), (x - 11, y)], fill=RED if i % 2 else TEAL) for x in (283, W - 283)]
    for i in range(520): x, y = r.uniform(o + 16, W - o - 16), r.uniform(o + 16, H - o - 16); star(d, x, y, r.choice([6, 7, 9, 13]), r.choice([CR, CR, GO, (110, 126, 150)]), 4, .34)
    for sx in (-1, 1):                                                                            # invented constellations on both sides, and a planet with rings in each corner
        for sy in (-1, 1): constellation(d, r, cx + sx * W * .245, cy + sy * H * .15, 360, CR, (120, 110, 100), 8, 5)
    for sx in (-1, 1): x = cx + sx * W * .275; d.ellipse([x - 62, cy - 62, x + 62, cy + 62], fill=(168, 92, 52)); [d.line([(x - math.sqrt(max(0, 62 ** 2 - t * t)), cy + t), (x + math.sqrt(max(0, 62 ** 2 - t * t)), cy + t)], fill=q, width=11) for t, q in ((-30, CR), (-2, (196, 128, 74)), (28, RED))]; d.arc([x - 128, cy - 34, x + 128, cy + 34], -24, 204, fill=GO, width=15)
    for R, q, col, k, inn, lg in ((.330, 0, RED, 24, .80, .92), (.305, 0, GO, 24, .78, .90), (.285, 0, IND, 24, .80, 1), (.262, TAU / 48, CR, 24, .55, .86), (.215, 0, RED, 12, .74, .9), (.175, 0, GO, 12, .6, .8)): star(d, cx, cy, H * R, col, k, inn, q, lg)
    q = H * .108; d.ellipse([cx - q, cy - q, cx + q, cy + q], fill=IND); star(d, cx, cy, q * .92, CR, 8, .36, 0, .62); d.ellipse([cx - 30, cy - 30, cx + 30, cy + 30], fill=GO)
    a, w = cloth(sq.resize((n, n), Image.LANCZOS), 6, 15); f = noise(n, n, 420, 90); a = a * (1 - .35 * f[..., None]) + np.array([.42, .35, .26]) * .20 * f[..., None]; save('rug/diff', a); save('rug/nor', normals(cv2.GaussianBlur(w, (0, 0), 1.0) * 2.6, 1.0))
    im = Image.new('RGB', (n, n), BR); d = ImageDraw.Draw(im)                                      # the round one in the dome: the moon's whole month
    for q, col in ((.497, GO), (.488, TEAL), (.400, GO), (.392, CR), (.366, RED), (.354, GO), (.346, (34, 58, 74))): d.ellipse([c - n * q, c - n * q, c + n * q, c + n * q], fill=col)
    for i in range(16):
        a = TAU * i / 16; x, y = c + n * .444 * math.cos(a), c + n * .444 * math.sin(a); t = i / 8; R = 62; d.ellipse([x - R, y - R, x + R, y + R], fill=(24, 48, 58)); lit = [(x + R * .88 * math.cos(b), y + R * .88 * math.sin(b)) for b in np.linspace(-math.pi / 2, math.pi / 2, 20)]; e = math.cos(math.pi * t); p = lit + [(x + e * R * .88 * math.cos(b), y + R * .88 * math.sin(b)) for b in np.linspace(math.pi / 2, -math.pi / 2, 20)]
        d.polygon(p if i <= 8 else [(2 * x - X, Y) for X, Y in p], fill=CR); star(d, c + n * .444 * math.cos(a + TAU / 32), c + n * .444 * math.sin(a + TAU / 32), 20, GO, 4, .34, a)
    for i in range(72): a = TAU * i / 72; star(d, c + n * .379 * math.cos(a), c + n * .379 * math.sin(a), 19, RED if i % 2 else TEAL, 4, .5, a)
    for i in range(300): a, q = r.uniform(0, TAU), n * .335 * r.random() ** .5; star(d, c + q * math.cos(a), c + q * math.sin(a), r.choice([6, 8, 11]), r.choice([CR, GO]), 4, .34)
    for R, q, col, k, inn, lg in ((.250, 0, GO, 16, .56, .80), (.225, 0, RED, 16, .60, .80), (.165, TAU / 32, CR, 16, .7, 1), (.135, 0, GO, 16, .8, 1)): star(d, c, c, n * R, col, k, inn, q, lg)
    d.ellipse([c - n * .10] * 2 + [c + n * .10] * 2, fill=(34, 58, 74)); moon(d, c - 10, c, n * .078, CR, (34, 58, 74), .5, -.4); star(d, c + n * .035, c - n * .018, 40, GO, 8, .34, 0, .6)
    a, _ = cloth(im, 6, 25); f = noise(n, n, 380, 91); save('rug/round', a * (1 - .25 * f[..., None]) + np.array([.42, .35, .26]) * .16 * f[..., None])


def books():
    """The castle's bindings, stamped anew in gold with moons and stars; the few lettered labels vanish under a plain one."""
    P = f'{CASTLE}/things/books'; a = np.asarray(Image.open(P + '/diff.png').convert('RGB').resize((S * K, S * K), Image.LANCZOS), 'f4') / 255; arm = np.asarray(Image.open(P + '/arm.png').convert('RGB').resize((S * K, S * K)), 'f4') / 255
    n = S * K; tint = [(1, .9, .9), (.55, .62, 1.1), (.9, .9, .8), (1, 1, 1), (.45, .85, .95), (1.1, .7, .6), (.6, .6, 1.0), (.8, 1, .8), (.9, .75, .6), (.7, .5, .8), (1, 1, 1), (.5, .8, .8)]
    g = Image.new('L', (n, n), 0); d = ImageDraw.Draw(g); cw = n / 12; zs = (.13, .32, .51, .70, .88)
    for i in range(12):
        x0, x1 = int(i * cw), int((i + 1) * cw); s = a[:512 * K, x0:x1]; grey = s.mean(-1, keepdims=True); s[:] = (s * .45 + grey * .55 * np.array(tint[i])) * np.array(tint[i]) * (.72 if i % 3 else .62); X = (x0 + x1) / 2
        if i % 3 == 0: y0, y1 = int(.325 * 512 * K), int(.475 * 512 * K); q = np.array([.30, .07, .06] if i % 2 else [.06, .10, .16]); a[y0:y1, x0 + 14:x1 - 14] = q * (.8 + .4 * noise(y1 - y0, x1 - x0 - 28, 20, i))[..., None]; [d.line([(x0 + 14, y), (x1 - 14, y)], fill=255, width=3) for y in (y0 + 6, y1 - 6)]
        for z in zs:
            for o in (-13, 13): y = (1 - z) * 512 * K + o * K; d.line([(x0 + 10, y), (x1 - 10, y)], fill=210, width=3)
        mids = [(p + q) / 2 for p, q in zip((0,) + zs, zs + (1,))]
        for k, z in enumerate(mids):
            y = (1 - z) * 512 * K
            if (k + i) % 3 == 0: moon(d, X, y, 24, 255, 0, .55, -.4)
            elif (k + i) % 3 == 1: star(d, X, y, 32, 255, 8, .32, 0, .6)
            elif i % 2: d.ellipse([X - 17, y - 17, X + 17, y + 17], outline=255, width=4); d.line([(X - 36, y + 9), (X + 36, y - 9)], fill=255, width=4)
            else: [star(d, X + (e - 1) * 34, y, 13, 255, 4) for e in range(3)]
    r = random.Random(3); bw = n / 6
    for i, j in enumerate((0, 3, 4, 8, 7, 9)):
        x0, x1 = int(i * bw), int((i + 1) * bw); y0, y1 = 512 * K, 800 * K; s = a[y0:y1, x0:x1]; base = a[200:900, int(j * cw) + 40:int(j * cw) + 120].mean((0, 1)); f = noise(y1 - y0, x1 - x0, 60, 40 + i); s[:] = base * (.72 + .55 * f + .25 * noise(y1 - y0, x1 - x0, 6, 50 + i, 2))[..., None]
        X, Y = (x0 + x1) / 2, (y0 + y1) / 2
        for o, w in ((18, 5), (30, 2)): d.rectangle([x0 + o, y0 + o, x1 - o, y1 - o], outline=235, width=w)
        [star(d, X + sx * (bw / 2 - 58), Y + sy * ((y1 - y0) / 2 - 58), 22, 240, 8, .34, 0, .6) for sx in (-1, 1) for sy in (-1, 1)]
        if i % 3 == 0: [d.ellipse([X - q, Y - q, X + q, Y + q], outline=240, width=4) for q in (112, 100)]; moon(d, X, Y, 66, 250, 0, .5, -.4); star(d, X + 30, Y - 18, 26, 250, 8, .34, 0, .6)
        elif i % 3 == 1: star(d, X, Y, 112, 245, 16, .5, 0, .7); d.ellipse([X - 40, Y - 40, X + 40, Y + 40], fill=0, outline=250, width=5)
        else: d.ellipse([X - 60, Y - 60, X + 60, Y + 60], outline=250, width=6); d.arc([X - 122, Y - 34, X + 122, Y + 34], -30, 210, fill=250, width=7); [star(d, X + r.uniform(-120, 120), Y + r.choice([-1, 1]) * r.uniform(90, 180), 9, 240, 4) for _ in range(12)]
    m = cv2.GaussianBlur(np.asarray(g, 'f4') / 255, (0, 0), .8) * np.clip(noise(n, n, 22, 77) * 3.6 - .75, .15, 1); m[800 * K:] = 0; a = a * (1 - m[..., None]) + np.array([.86, .62, .28]) * m[..., None]
    arm[..., 1] = arm[..., 1] * (1 - m) + .38 * m; arm[..., 2] = m; save('books/diff', a); save('books/arm', arm); shutil.copy(P + '/nor.png', f'{ART}/books/nor.png')


def enamel():
    """Vitreous paint on metal, seen every 1.6 m: hairline scratches, rubbed and chipped places, soot that has run down. Tinted by its material."""
    n = S * K; a, b, f = noise(n, n, 420, 1), noise(n, n, 60, 2), noise(n, n, 8, 3, 2); run = noise(n, n, (700, 16), 4, 3); r = random.Random(6); sc = np.zeros((n, n), 'u1')
    for _ in range(240): x, y, t, l = r.uniform(0, n), r.uniform(0, n), r.gauss(1.4, .7), r.uniform(20, 240); cv2.line(sc, (int(x), int(y)), (int(x + l * math.cos(t)), int(y + l * math.sin(t))), r.randrange(40, 170), 1, cv2.LINE_AA)
    sc = sc.astype('f4') / 255; t = b * .62 + f * .20 + a * .30; chip = np.clip((t - .845) * 60, 0, 1); rim = np.clip((t - .827) * 60, 0, 1) - chip
    v = .90 + .10 * (a - .5) + .05 * (f - .5) - .20 * np.clip(run * a * 2.4 - .72, 0, 1) - .22 * sc; col = v[..., None] * (1 - np.clip(run * a * 2.2 - .62, 0, 1)[..., None] * np.array([.05, .13, .24])); col = col * (1 - rim[..., None] * .45); col = col * (1 - chip[..., None]) + np.array([.16, .125, .10]) * (.7 + .8 * f)[..., None] * chip[..., None]
    ro = .27 + .16 * (b - .4) + .20 * np.clip(run - .4, 0, 1) + .30 * sc; ro = ro * (1 - chip) + .55 * chip; save('enamel/diff', col); save('enamel/arm', np.dstack([np.ones_like(ro), np.clip(ro, .12, .9), chip * .7]))


def plain():
    """Scans that need no picture for their roughness: folders with only the pictures the camp loads."""
    T = '/home/user/envwork/assets/tex'
    for name, src, files in (('stone', f'{T}/worn_rock_natural_01', ('diff.jpg', 'nor.jpg')), ('velvet', f'{T}/velour_velvet', ('diff.jpg', 'nor.jpg')), ('leather', f'{T}/brown_leather', ('diff.jpg', 'nor.jpg')), ('boucle', f'{T}/wool_boucle', ('diff.jpg', 'nor.jpg')),
                             ('oak', f'{CASTLE}/furniture/oak', ('diff.png', 'nor.png')), ('knit', f'{MANOR}/knit', ('diff.png', 'nor.png')), ('fur', f'{CASTLE}/furniture/fur', ('diff.png', 'nor.png')), ('flora', f'{MANOR}/curios_flora', ('diff.png',))):
        os.makedirs(f'{ART}/{name}', exist_ok=True)
        for f in files: shutil.copy(f'{src}/{f}', f'{ART}/{name}/{f}')


if __name__ == '__main__':
    for n in sys.argv[1:] or ('charts', 'needle', 'rugs', 'books', 'enamel', 'plain'): globals()[n](); print('painted', n, flush=True)
