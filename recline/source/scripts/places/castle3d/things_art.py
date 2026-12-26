"""Paints the sheets that the castle's small things share. python things_art.py [psalter papers books food metal]
Everything here is drawn by us; the words are the Vulgate psalms (1, 2 and 120), written with a broad-nibbed pen."""
import math
import os
import random
import sys

import place  # noqa: F401
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import art_draw as ad

OUT = os.environ['MANOR_ART'] + '/things'
SERIF = '/usr/share/fonts/truetype/freefont/FreeSerif.ttf'


def save(name, **pics):
    os.makedirs(f'{OUT}/{name}', exist_ok=True)
    for k, a in pics.items():
        a = np.clip(a, 0, 1).astype('f4')
        im = cv2.resize(a, (1024, 1024), interpolation=cv2.INTER_AREA)
        Image.fromarray((np.clip(im, 0, 1) * 255 + .5).astype('u1')).save(f'{OUT}/{name}/{k}.png')


def noise(h, w, cell, seed, octaves=4):
    """Soft noise 0..1; `cell` is its largest blob in pixels, a number or (y, x)."""
    g = np.random.default_rng(seed)
    cy, cx = cell if isinstance(cell, tuple) else (cell, cell)
    out, amp, tot = np.zeros((h, w), 'f4'), 1.0, 0
    for _ in range(octaves):
        a = g.random((int(h / cy) + 3, int(w / cx) + 3)).astype('f4')
        out += amp * cv2.resize(a, (w, h), interpolation=cv2.INTER_CUBIC)
        tot += amp; amp *= .55; cy, cx = max(1, cy / 2), max(1, cx / 2)
    return np.clip(out / tot, 0, 1)


def normals(height, strength):
    gy, gx = np.gradient(height)
    n = np.dstack([-gx * strength, gy * strength, np.ones_like(gx)])
    return n / np.linalg.norm(n, axis=2, keepdims=True) * .5 + .5


# ---- the hand: a textura written with a nib held at 40 degrees ---------------------------------------------------------------
O1 = [(.95, 4.6), (.35, 3.95), (.35, 1.05), (1.25, .35)]
O2 = [(.95, 4.6), (1.95, 3.9), (1.95, 1.05), (1.25, .35)]
MIN = [(0, 4.35), (.4, 4.0), (.4, 1.0), (.95, .4)]


def mv(p, dx):
    return [(x + dx, y) for x, y in p]


ARCH = [(.5, 3.7), (1.45, 4.55), (1.9, 4.0), (1.9, 1.0), (2.45, .4)]
HAND = dict(
    a=(2.35, [[(.45, 3.9), (1.05, 4.6), (1.7, 3.95), (1.7, 1.0), (2.2, .4)], [(1.65, 2.75), (.4, 2.1), (.4, 1.0), (.9, .4), (1.65, 1.1)]]),
    b=(2.5, [[(.1, 7.6), (.4, 7.1), (.4, 1.0), (1.25, .35), (1.95, 1.05), (1.95, 3.9), (1.25, 4.5), (.5, 3.8)]]),
    c=(1.75, [O1 + [(1.6, .7)], [(.95, 4.6), (1.65, 4.1)]]), d=(2.5, [O1, [(.35, 6.9), (1.0, 6.4), (1.95, 4.2), (1.95, 1.05), (1.25, .35)], [(.4, 3.9), (1.6, 4.4)]]),
    e=(1.85, [O1 + [(1.6, .75)], [(.95, 4.6), (1.75, 3.9), (1.6, 3.2), (.45, 2.5)]]), f=(1.6, [[(.4, -.1), (.4, 6.3), (1.0, 7.0), (1.65, 6.5)], [(-.2, 4.4), (1.4, 4.4)]]),
    g=(2.5, [O1, [(.95, 4.6), (1.95, 4.1), (1.95, -.8), (1.2, -1.7), (.2, -1.1)], [(1.25, .35), (1.9, 1.0)]]),
    h=(2.5, [[(.1, 7.6), (.4, 7.1), (.4, 1.0), (.8, .5)], [(.5, 3.7), (1.45, 4.55), (1.95, 4.0), (1.95, .9), (1.2, -.7)]]),
    i=(1.35, [MIN, [(.35, 6.0), (.75, 6.4)]]), l=(1.35, [[(.1, 7.6), (.4, 7.1), (.4, 1.0), (.95, .4)]]),
    m=(4.25, [MIN[:3], ARCH[:4], mv(ARCH, 1.5)]), n=(2.75, [MIN[:3] + [(.7, .7)], ARCH]), o=(2.5, [O1, O2]),
    p=(2.5, [[(0, 4.35), (.4, 4.0), (.4, -2.3)], [(.5, 3.7), (1.35, 4.55), (1.95, 3.9), (1.95, 1.05), (1.25, .35), (.5, .9)]]),
    q=(2.5, [O1, [(.95, 4.6), (1.95, 4.1), (1.95, -2.3)], [(1.25, .35), (1.9, 1.0)]]), r=(1.8, [MIN, [(.5, 3.7), (1.2, 4.5), (1.65, 4.0)]]),
    s=(2.0, [[(1.7, 4.1), (1.05, 4.6), (.45, 3.8), (.6, 3.0), (1.6, 2.1), (1.75, 1.1), (1.0, .4), (.3, .9)]]), S=(1.5, [[(.4, -.1), (.4, 6.3), (1.0, 7.0), (1.65, 6.5)]]),
    t=(1.6, [[(.45, 5.6), (.45, 1.0), (1.0, .35), (1.45, .8)], [(-.1, 4.4), (1.35, 4.4)]]),
    u=(2.75, [MIN[:3] + [(.9, .4), (1.8, 1.2)], mv(MIN, 1.5)]), v=(2.4, [[(.1, 5.3), (.4, 4.6), (.4, 1.2), (1.1, .3)], [(.5, 3.7), (1.35, 4.55), (1.9, 3.9), (1.9, 1.2), (1.1, .3)]]),
    x=(2.0, [[(.3, 4.3), (1.0, 2.6), (1.8, .5)], [(1.7, 4.4), (.9, 2.4), (.1, .2)]]))
HAND['j'] = HAND['i']; HAND['y'] = HAND['v']; HAND['z'] = HAND['x']; HAND['k'] = HAND['h']; HAND['w'] = HAND['m']
HAND['.'] = (1.2, [[(.3, .9), (.6, .5)]])


def write(img, x, y, text, u, col, rnd, dots=None):
    """A line of the hand on img (a mask), foot of the letters at y, nib u pixels wide. Returns where it ends."""
    nx, ny = .5 * u * math.cos(math.radians(38)), .5 * u * math.sin(math.radians(38))
    for i, ch in enumerate(text):
        if ch == ' ':
            x += 1.7 * u; continue
        if ch == 's' and i + 1 < len(text) and text[i + 1] not in ' .':
            ch = 'S'
        adv, st = HAND[ch]
        jy = rnd.uniform(-.08, .08)
        for s in st:
            q = [(x + (px + rnd.uniform(-.04, .04)) * u, y - (py + jy) * u) for px, py in s]
            for (ax, ay), (bx, by) in zip(q, q[1:]):
                poly = np.array([(ax - nx, ay + ny), (ax + nx, ay - ny), (bx + nx, by - ny), (bx - nx, by + ny)])
                poly = cv2.convexHull(np.round(poly * 16).astype('i4'))
                cv2.fillPoly(img, [poly], col, cv2.LINE_AA, 4)
        x += (adv + .1) * u * rnd.uniform(.985, 1.015)
    return x


def width_of(text, u):
    return sum(1.7 * u if c == ' ' else (HAND[c][0] + .1) * u for c in text)


PSALM = '''Beatus vir qui non abiit in consilio impiorum et in via peccatorum non stetit et in cathedra pestilentie non sedit.
Sed in lege domini voluntas eius et in lege eius meditabitur die ac nocte.
Et erit tamquam lignum quod plantatum est secus decursus aquarum quod fructum suum dabit in tempore suo.
Et folium eius non defluet et omnia quecumque faciet prosperabuntur.
Non sic impii non sic sed tamquam pulvis quem proicit ventus a facie terre.
Ideo non resurgunt impii in iudicio neque peccatores in consilio iustorum.
Quoniam novit dominus viam iustorum et iter impiorum peribit.
Quare fremuerunt gentes et populi meditati sunt inania.
Astiterunt reges terre et principes convenerunt in unum adversus dominum et adversus christum eius.
Dirumpamus vincula eorum et proiciamus a nobis iugum ipsorum.
Qui habitat in celis irridebit eos.'''.split('\n')
MONTES = ['Levavi oculos meos in montes unde veniet auxilium michi.', 'Auxilium meum a domino qui fecit celum et terram.', 'Non det in commotionem pedem tuum neque dormitet qui custodit te.']
BLUE, RED, GREEN, GOLD, WHITE, INK = (38, 66, 138), (172, 44, 30), (52, 104, 62), (206, 152, 58), (238, 228, 204), (44, 30, 22)


class Page:
    """A vellum page painted in millimetres (297 x 424), with a separate mask for burnished gold."""
    def __init__(self, W=297.0, H=424.0, k=7.07, seed=1, tone=(212, 188, 146)):
        self.k, self.W, self.H = k, W, H
        w, h = int(W * k), int(H * k)
        self.r = random.Random(seed)
        n = noise(h, w, 500, seed)[..., None]; f = noise(h, w, 9, seed + 1, 2)[..., None]; m = noise(h, w, 90, seed + 2)[..., None]
        self.img = np.array(tone, 'f4') * (.91 + .13 * n + .07 * (f - .5) + .06 * (m - .5))
        x = np.minimum(np.arange(w), np.arange(w)[::-1])[None, :, None] / k; y = np.minimum(np.arange(h), np.arange(h)[::-1])[:, None, None] / k
        e = np.exp(-x / 9) * .16 + np.exp(-y / 9) * .16 + np.clip(noise(h, w, 260, seed + 3)[..., None] - .55, 0, 1) * .3
        self.img *= 1 - e * np.array([.55, .8, 1.1])
        self.gold = np.zeros((h, w), 'u1'); self.relief = np.zeros((h, w), 'u1')
        self.img = self.img.clip(0, 255).astype('u1')

    def px(self, p):
        return np.round(np.asarray(p, 'f8') * self.k * 16).astype('i4')

    def fill(self, p, c, gold=False, line=None, lw=.35):
        q = self.px(p)
        cv2.fillPoly(self.img, [q], c, cv2.LINE_AA, 4)
        cv2.fillPoly(self.gold, [q], 255 if gold else 0, cv2.LINE_AA, 4)
        cv2.fillPoly(self.relief, [q], 255 if gold else 110, cv2.LINE_AA, 4)
        if line:
            self.line(np.vstack([p, p[:1]]), line, lw)

    def line(self, p, c, w, gold=False):
        q = [self.px(p)]; t = max(1, round(w * self.k))
        cv2.polylines(self.img, q, False, c, t, cv2.LINE_AA, 4)
        cv2.polylines(self.gold, q, False, 255 if gold else 0, t, cv2.LINE_AA, 4)

    def band(self, c, w, col, **k):
        self.fill(ad.ribbon(c, w), col, **k)

    def leaf(self, sp, w, col, hi, lobes=5, **k):
        o, v = ad.leaf(sp, w, lobes=lobes, **k)
        self.fill(o, col, line=INK, lw=.22)
        light = tuple(int(a + (b - a) * .55) for a, b in zip(col, hi))
        for i, q in enumerate(v):
            self.line(q, hi if i == 0 else light, .7 if i == 0 else .35)

    def ball(self, x, y, r):
        for a in range(8):
            t = a * math.pi / 4 + .2
            self.line([(x + r * math.cos(t), y + r * math.sin(t)), (x + r * 1.8 * math.cos(t), y + r * 1.8 * math.sin(t))], INK, .14)
        self.fill(ad.ellipse((x, y), r, r), GOLD, True, INK, .2)

    def bloom(self, x, y, r, col, n=5):
        t = self.r.uniform(0, 6)
        for i in range(n):
            a = t + i * math.tau / n
            self.fill(ad.ellipse((x + r * .55 * math.cos(a), y + r * .55 * math.sin(a)), r * .5, r * .36, a), col, line=INK, lw=.18)
            self.line([(x, y), (x + r * .85 * math.cos(a), y + r * .85 * math.sin(a))], WHITE, .22)
        self.fill(ad.ellipse((x, y), r * .26, r * .26), GOLD, True, INK, .15)

    def ivy(self, x, y, a, s, col=None):
        """A little three-pointed gold leaf, the filler of every border"""
        c, d = math.cos(a), math.sin(a)
        p = [(0, 0), (.35, .55), (.30, 1.0), (.75, .62), (1.5, 0), (.75, -.62), (.30, -1.0), (.35, -.55)]
        self.fill([(x + s * (u * c - v * d), y + s * (u * d + v * c)) for u, v in p], col or GOLD, col is None, INK, .15)

    def spray(self, at, r, start, turns, seed=0):
        """A hairline tendril winding in on a flower, set with gold leaves and buds"""
        c = ad.spiral(at, r, start, turns * 1.25, 110, .16)
        self.line(c, INK, .3)
        t, n = ad.frame(c)
        s = 1
        for i in range(4, 92, 5):
            s = -s
            l = (3.4 + self.r.uniform(0, 1.6)) * (1 if i < 60 else .6)
            e = c[i] + n[i] * s * l + t[i] * 2.0
            self.line(ad.curve([c[i], c[i] + n[i] * s * l * .5 + t[i] * .3, e], 8), INK, .2)
            q = self.r.random()
            if q < .66:
                self.ivy(e[0], e[1], math.atan2(*(e - c[i])[::-1]), 1.9)
            elif q < .84:
                self.ball(e[0], e[1], 1.15)
            else:
                self.fill(ad.ellipse(e, 1.9, 1.2, math.atan2(*(e - c[i])[::-1])), self.r.choice([RED, BLUE, GREEN]), line=INK, lw=.16)
        self.bloom(at[0], at[1], min(5.6, r * .36), self.r.choice([RED, BLUE, (196, 96, 92)]))

    def vine(self, items, a, b):
        """A stem that runs from a to b, swinging past every spray it carries"""
        q = [a]
        for i, (x, y, r, *_) in enumerate(items):
            s = 1 if i % 2 else -1
            q.append((x + s * r * .98, y) if abs(b[1] - a[1]) > abs(b[0] - a[0]) else (x, y + s * r * .98))
        c = ad.curve(q + [b], 200)
        self.line(c, (58, 84, 44), .55)
        t, n = ad.frame(c)
        for i in range(6, 196, 7):
            e = c[i] + n[i] * (3 if i % 2 else -3) + t[i] * 1.6
            self.line([c[i], e], INK, .2); self.ivy(e[0], e[1], math.atan2(*(e - c[i])[::-1]), 1.6, (72, 116, 58) if i % 3 else None)
        for it in items:
            self.spray(*[(it[0], it[1])] + list(it[2:]))

    def acanthus(self, sp, w, a=BLUE, b=RED):
        """A big curling leaf, its turned-over edge in a second colour"""
        self.leaf(sp, w, a, WHITE, 7, cut=.5)
        c = ad.curve(sp, 60)
        t, n = ad.frame(c)
        self.leaf(c[18:] + n[18:] * w * .18, w * .36, b, (240, 190, 120), 4, cut=.4)

    def bar(self, x, y0, y1, w=3.4):
        """The upright gold and colour bar that borders hang on"""
        self.fill([(x, y0), (x + w, y0), (x + w, y1), (x, y1)], GOLD, True, INK, .3)
        y, i = y0 + 3, 0
        while y < y1 - 14:
            l = 21
            self.fill([(x + .8, y), (x + w - .8, y), (x + w - .8, min(y1 - 2, y + l)), (x + .8, min(y1 - 2, y + l))], (BLUE, RED)[i % 2], line=INK, lw=.15)
            yy = np.linspace(y + 1.5, min(y1 - 3, y + l - 1.5), 40)
            self.line(np.c_[x + w / 2 + .55 * np.sin((yy - y) * 1.35), yy], WHITE, .25)
            y += l + 2.2; i += 1

    def text(self, lines, x0, x1, y0, pitch, u=1.36, first=None, versal=True):
        """Verses set in lines between x0 and x1 (mm); every verse begins with a coloured versal. first: (lines, indent) beside a big initial."""
        k, mask = self.k, np.zeros(self.gold.shape, 'u1')
        words = []
        for v, verse in enumerate(lines):
            ws = verse.split()
            words += [(w, i == 0, v) for i, w in enumerate(ws)]
        row, j, used = 0, 0, []
        H = {}
        while j < len(words):
            a = x0 + (first[1] if first and row < first[0] else 0)
            line, wd = [], 0
            while j < len(words):
                w, start, v = words[j]
                big = start and versal and not (v == 0 and first)
                l = (width_of(w[1:].lower(), u) + pitch * .78 if big else width_of((w[1:] if start and first and v == 0 else w).lower(), u)) + 1.7 * u
                if wd + l - 1.7 * u > x1 - a:
                    break
                line.append((w, big, start and first and v == 0, v, l)); wd += l; j += 1
            last = j == len(words)
            gap = 0 if last else (x1 - a - wd + 1.7 * u) / max(1, len(line) - 1)
            x, y = a, y0 + row * pitch
            for w, big, cut, v, l in line:
                if big:
                    self.versal(x + pitch * .33, y, w[0], pitch, (BLUE, RED)[v % 2], (RED, BLUE)[v % 2])
                    write(mask, (x + pitch * .78) * k, y * k, w[1:].lower(), u * k, 255, self.r)
                else:
                    write(mask, x * k, y * k, (w[1:] if cut else w).lower(), u * k, 255, self.r)
                x += l + gap
            if last and x < x1 - 14:  # the line is filled out with a little painted bar
                self.fill([(x + 2, y - 5.6), (x1, y - 5.6), (x1, y - .4), (x + 2, y - .4)], BLUE, line=INK, lw=.3)
                xx = np.linspace(x + 4, x1 - 2, 120)
                self.line(np.c_[xx, y - 3 + 1.4 * np.sin(xx * .8)], GOLD, .7, True)
                self.line(np.c_[xx, y - 3 - 1.4 * np.sin(xx * .8)], WHITE, .3)
            used.append(y); row += 1
        for y in used:  # ruling
            for o in (0, 5 * u):
                self.line([(x0 - 2, y - o), (x1 + 2, y - o)], (176, 134, 104), .12)
        m = (mask / 255 * (.80 + .35 * noise(*mask.shape, 60, 5, 3)).clip(0, 1))[..., None]
        self.img = (self.img * (1 - m) + np.array(INK) * m).astype('u1')
        self.gold[mask > 128] = 0
        return used[-1]

    def versal(self, cx, y, ch, h, col, pen):
        f = ImageFont.truetype(SERIF, int(h * 1.12 * self.k))
        im = Image.new('L', self.gold.shape[::-1], 0)
        ImageDraw.Draw(im).text((cx * self.k, y * self.k), chr(0x1D56C + ord(ch) - 65), fill=255, font=f, anchor='ms')
        m = np.asarray(im, 'f4')[..., None] / 255
        for o in (-1, 1):  # penwork flourishes in the other colour
            self.line(ad.curve([(cx - h * .42, y - h * .5), (cx - h * .55, y - h * .5 + o * h * .4), (cx - h * .50, y + o * h * .72), (cx - h * .64, y + o * h * .95)], 24), pen, .2)
        self.img = (self.img * (1 - m) + np.array(col) * m).astype('u1')

    def done(self, name):
        h, w = self.gold.shape
        back = cv2.GaussianBlur(self.img[:, ::-1].astype('f4').mean(2), (0, 0), 5)  # the other side shows through faintly
        base = float(np.median(back))
        img = self.img.astype('f4') * (1 - .07 * np.clip((base - back) / base, 0, 1))[..., None]
        g = self.gold.astype('f4') / 255
        wear = np.clip((noise(h, w, 26, 8) - .63) * 5, 0, 1)
        g *= 1 - .8 * wear
        img = img / 255
        img = img * (1 - g[..., None]) + np.array([.90, .66, .27]) * (.86 + .22 * noise(h, w, 40, 9))[..., None] * g[..., None]
        img *= (.96 + .08 * noise(h, w, 5, 3, 2))[..., None]
        rough = .62 + .14 * (noise(h, w, 30, 4) - .5); rough = rough * (1 - g) + .30 * g
        ht = cv2.GaussianBlur(self.relief.astype('f4') / 255, (0, 0), 3) * 1.1 + noise(h, w, 420, 6, 2) * 26 + noise(h, w, 14, 7, 2) * .7
        save(name, diff=img, nor=normals(cv2.resize(ht, (1024, 1024), interpolation=cv2.INTER_AREA), 1.0), arm=np.dstack([np.ones_like(rough), rough, g * .92]))


def tower(p, x, y, w, h, stone, roof, lit=(236, 190, 92)):
    p.fill([(x - w / 2, y), (x + w / 2, y), (x + w / 2, y - h), (x - w / 2, y - h)], stone, line=INK, lw=.25)
    p.fill([(x + w * .12, y), (x + w / 2, y), (x + w / 2, y - h), (x + w * .12, y - h)], tuple(int(c * .78) for c in stone))
    p.fill([(x - w * .62, y - h), (x + w * .62, y - h), (x + w * .62, y - h - w * .28), (x - w * .62, y - h - w * .28)], stone, line=INK, lw=.22)
    for i in range(4):
        q = x - w * .62 + w * 1.24 * (i + .15) / 4
        p.fill([(q, y - h - w * .26), (q + w * .2, y - h - w * .26), (q + w * .2, y - h - w * .5), (q, y - h - w * .5)], stone, line=INK, lw=.18)
    if roof:
        t = y - h - w * .30; w = w * .95
        p.fill([(x - w * .5, t), (x + w * .5, t), (x, t - w * 1.15)], roof, line=INK, lw=.25)
        p.fill([(x + w * .1, t), (x + w * .5, t), (x, t - w * 1.15)], tuple(int(c * .7) for c in roof))
        p.line([(x, t - w * 1.15), (x, t - w * 1.75)], INK, .25)
        p.fill([(x, t - w * 1.75), (x + w * .8, t - w * 1.57), (x, t - w * 1.37)], RED, line=INK, lw=.15)
    for i in range(max(1, int(h / (w * 1.5)))):
        yy = y - h + w * .5 + i * w * 1.3
        p.fill([(x - w * .1, yy), (x + w * .1, yy), (x + w * .1, yy + w * .42), (x, yy + w * .0), (x - w * .1, yy + w * .42)][:2] + [(x + w * .1, yy + w * .45), (x - w * .1, yy + w * .45)], lit)
    for i in range(int(h / 2.4)):
        for j in range(3):
            if p.r.random() < .45:
                xx = x - w * .4 + w * .28 * j
                p.line([(xx, y - i * 2.4 - 1), (xx + w * .18, y - i * 2.4 - 1)], tuple(int(c * .7) for c in stone), .15)


def tree(p, x, y, s, dark, light):
    p.fill([(x - s * .06, y), (x + s * .06, y), (x + s * .04, y - s * .5), (x - s * .04, y - s * .5)], (92, 62, 38), line=INK, lw=.15)
    c = [(x + s * .3 * math.cos(a) * (1 + .12 * math.sin(a * 7)), y - s * .8 + s * .42 * math.sin(a) * (1 + .1 * math.cos(a * 5))) for a in np.linspace(0, math.tau, 60)]
    p.fill(c, dark, line=INK, lw=.2)
    for _ in range(int(26 * max(1, s / 14))):
        a, q = p.r.uniform(0, 6.28), p.r.uniform(0, .9) ** .5
        xx, yy = x + s * .27 * q * math.cos(a), y - s * .82 + s * .37 * q * math.sin(a)
        p.fill(ad.ellipse((xx, yy), s * .035, s * .022, p.r.uniform(0, 3)), light if xx < x + s * .08 else dark)


def miniature(p, x0, y0, x1, y1):
    """The castle on its hill beneath a sky of stars, in an arched gold frame"""
    cx, w = (x0 + x1) / 2, x1 - x0
    r = (x1 - x0) / 2
    arch = [(x0, y1), (x1, y1), (x1, y0 + r * .62)] + [(cx + r * math.cos(a), y0 + r * .62 - r * .62 * math.sin(a)) for a in np.linspace(0, math.pi, 50)][1:]
    p.fill([(x0 - 7, y0 - 7), (x1 + 7, y0 - 7), (x1 + 7, y1 + 7), (x0 - 7, y1 + 7)], GOLD, True, INK, .5)
    p.fill([(x0 - 4.6, y0 - 4.6), (x1 + 4.6, y0 - 4.6), (x1 + 4.6, y1 + 4.6), (x0 - 4.6, y1 + 4.6)], RED, line=INK, lw=.3)
    for s in (-1, 1):  # leaves in the corners over the arch
        X = cx + s * r
        p.acanthus([(X - s * 2, y0 + 30), (X - s * 3, y0 + 12), (X - s * 14, y0 + 2), (X - s * 34, y0 - 1), (X - s * 38, y0 + 4)], 6.0, (62, 96, 160), (214, 160, 70))
    for i in range(46):  # a string of pearls round the frame
        t = i / 46
        q = [(x0 - 5.8 + (w + 11.6) * t, y0 - 5.8), (x0 - 5.8 + (w + 11.6) * t, y1 + 5.8)]
        for a, b in q:
            p.fill(ad.ellipse((a, b), .7, .7), WHITE)
    p.fill(arch, (24, 38, 92), line=INK, lw=.5)
    m = np.zeros(p.gold.shape, 'u1'); cv2.fillPoly(m, [p.px(arch)], 255, cv2.LINE_AA, 4)
    keep, kg, kr = p.img.copy(), p.gold.copy(), p.relief.copy()
    h, W = p.gold.shape
    yy = (np.arange(h) / p.k)[:, None]
    t = np.clip((yy - y0) / (y1 - y0) / .62, 0, 1)[..., None]
    sky = np.array([22, 34, 88]) * (1 - t) + np.array([206, 150, 116]) * t ** 2.2 + np.array([70, 98, 158]) * (t * (1 - t) * 1.4)
    p.img = np.broadcast_to(sky * (.92 + .16 * noise(h, W, 70, 31))[..., None], p.img.shape).clip(0, 255).astype('u1').copy()
    for i in range(90):
        a, b = p.r.uniform(x0, x1), y0 + (y1 - y0) * .5 * p.r.random() ** 1.3
        s = p.r.choice([.5, .6, .8, 1.3])
        p.fill([(a + s * (1 if j % 2 == 0 else .34) * math.cos(j * math.pi / 4), b + s * (1 if j % 2 == 0 else .34) * math.sin(j * math.pi / 4)) for j in range(8)], GOLD, True)
    mx, my = x0 + w * .22, y0 + 34
    p.fill(ad.ellipse((mx, my), 8, 8), GOLD, True, INK, .2)
    p.fill(ad.ellipse((mx + 3.4, my - 1.5), 6.8, 6.8), (30, 46, 104))
    hills = [((92, 124, 150), .56, 9, .8), ((74, 118, 116), .63, 8, 1.6), ((62, 116, 74), .72, 9, 2.6), ((44, 92, 48), .86, 6, 4.4)]
    H = y1 - y0
    for n, (c, lv, amp, ph) in enumerate(hills):
        xs = np.linspace(x0 - 2, x1 + 2, 90)
        top = y0 + H * lv - amp * np.sin(xs * .045 + ph) - amp * .35 * np.sin(xs * .13 + ph * 3)
        if n == 1:  # the castle's crag
            top = top - 30 * np.exp(-((xs - (cx + 16)) / 25) ** 2)
        p.fill(np.vstack([np.c_[xs, top], [(x1 + 2, y1 + 2), (x0 - 2, y1 + 2)]]), c)
        for off in (1.2, 2.4, 3.8):
            p.line(np.c_[xs, top + off], tuple(int(min(255, q * (1.28 - off * .06))) for q in c), .35)
        if n == 1:
            S, A, L = (206, 186, 150), (160, 70, 44), None
            b = y0 + H * .63 - 30
            for q in ((cx - 8, 9, 22, L), (cx + 41, 8, 27, A), (cx + 27, 20, 33, L), (cx + 5, 9, 26, A)):
                tower(p, q[0], b + 6 + abs(q[0] - cx - 16) * .28, q[1], q[2], S, q[3])
            p.fill([(cx - 9, b + 14), (cx + 41, b + 14), (cx + 41, b - 1), (cx - 9, b - 1)], (190, 168, 132), line=INK, lw=.25)
            for i in range(12):
                q = cx - 9 + i * 4.25
                p.fill([(q, b - .8), (q + 2.4, b - .8), (q + 2.4, b - 3.4), (q, b - 3.4)], (190, 168, 132), line=INK, lw=.18)
            p.fill([(cx + 11, b + 14), (cx + 20, b + 14), (cx + 20, b + 7)] + [(cx + 15.5 + 4.5 * math.cos(a), b + 7 - 5 * math.sin(a)) for a in np.linspace(0, math.pi, 14)], (70, 44, 26), line=INK, lw=.25)
            road = ad.curve([(cx + 15, b + 14), (cx + 4, b + 27), (cx + 22, b + 40), (cx - 6, b + 60), (cx - 30, b + 96)], 60)
        if n == 2:
            riv = ad.curve([(x1 + 4, y0 + H * .74), (cx + 40, y0 + H * .77), (cx + 26, y0 + H * .84), (cx + 44, y0 + H * .92), (cx + 30, y1 + 6)], 50)
            p.band(riv, np.linspace(5, 24, 50), (96, 138, 178), line=INK, lw=.2)
            for o in (-.25, .1, .3):
                p.line(riv + np.c_[np.linspace(4, 22, 50) * o, np.zeros(50)], (206, 222, 226), .3)
            for i in range(9):
                tree(p, p.r.uniform(x0 + 4, x1 - 4), y0 + H * (.72 + .05 * p.r.random()), p.r.uniform(12, 17), (36, 80, 48), (150, 172, 84))
    p.band(road, np.linspace(3, 15, 60), (214, 184, 132), line=INK, lw=.2)
    for i, (a, b, s) in enumerate(((x0 + 14, y1 - 12, 46), (x0 + 38, y1 - 22, 34), (x1 - 12, y1 - 6, 52), (x1 - 34, y1 - 3, 30))):
        tree(p, a, b, s, (30, 74, 40), (176, 184, 82))
    for i in range(120):
        a, b = p.r.uniform(x0, x1), y1 - p.r.uniform(0, 26)
        c = p.r.choice([(232, 210, 190), (206, 60, 44), (232, 190, 80), (120, 150, 210)])
        p.line([(a, b), (a + p.r.uniform(-.6, .6), b - 2.2)], (112, 152, 66), .3)
        p.fill(ad.ellipse((a, b - 2.4), .75, .75), c)
    for a, b in ((cx - 26, y0 + H * .30), (cx - 34, y0 + H * .27), (cx - 18, y0 + H * .25)):  # birds
        p.line(ad.curve([(a - 3, b - 1.2), (a - 1.2, b - 1.4), (a, b), (a + 1.2, b - 1.4), (a + 3, b - 1.2)], 14), (232, 224, 206), .45)
    a = m.astype('f4')[..., None] / 255
    p.img = (keep * (1 - a) + p.img * a).astype('u1')
    p.gold = np.where(m > 127, p.gold, kg); p.relief = np.where(m > 127, p.relief, kr)
    p.line(np.vstack([arch, arch[:1]]), GOLD, 1.3, True)


def psalter():
    # recto: Beatus vir
    p = Page(seed=3)
    x0, x1, top, pitch = 44, 226, 66, 15.4
    p.bar(34, 30, 372)
    p.bar(234, 60, 340, 2.6)
    p.vine([(262, 78, 17, 3, 1.4), (266, 118, 17, 0, 1.4), (262, 158, 17, 3, 1.4), (266, 198, 17, 0, 1.4), (262, 238, 17, 3, 1.4), (266, 278, 17, 0, 1.4), (262, 318, 17, 3, 1.4)], (244, 62), (262, 346))
    p.vine([(98, 391, 15, 1.6, 1.4), (134, 391, 15, 4.7, 1.4), (170, 391, 15, 1.6, 1.4), (204, 391, 14, 4.7, 1.4)], (74, 386), (232, 394))
    p.vine([(98, 25, 12, 1.6, 1.4), (128, 25, 12, 4.7, 1.4), (158, 25, 12, 1.6, 1.4), (188, 25, 12, 4.7, 1.4), (216, 26, 12, 1.6, 1.4)], (78, 26), (238, 42))
    p.acanthus([(36, 32), (44, 20), (62, 17), (78, 24), (74, 36), (64, 33)], 8)
    p.acanthus([(236, 60), (240, 40), (256, 26), (274, 30), (274, 46), (264, 47)], 9, RED, BLUE)
    p.acanthus([(36, 368), (36, 392), (52, 404), (72, 398), (72, 384), (62, 384)], 9, GREEN, RED)
    p.acanthus([(236, 338), (238, 366), (252, 384), (274, 380), (278, 362), (266, 358)], 10, BLUE, (214, 140, 60))
    p.acanthus([(226, 384), (244, 398), (262, 400), (276, 394)], 6, RED, GREEN)
    # the great B
    bx, by, s = x0 - 2, 44, 78
    p.fill([(bx - 2.5, by - 2.5), (bx + s + 2.5, by - 2.5), (bx + s + 2.5, by + s + 2.5), (bx - 2.5, by + s + 2.5)], GOLD, True, INK, .5)
    p.fill([(bx + 1, by + 1), (bx + s - 1, by + 1), (bx + s - 1, by + s - 1), (bx + 1, by + s - 1)], (128, 34, 40), line=INK, lw=.3)
    for i in range(9):
        for j in range(9):
            a, b = bx + s * (i + .5) / 9, by + s * (j + .5) / 9
            p.fill([(a - .9, b), (a, b - .9), (a + .9, b), (a, b + .9)], GOLD, True)
    f = lambda q: [(bx + s * a, by + s * b) for a, b in q]
    st = ad.curve(f([(.20, .08), (.235, .3), (.215, .5), (.235, .7), (.20, .92)]), 50)
    up = ad.curve(f([(.22, .11), (.50, .09), (.70, .17), (.72, .32), (.56, .44), (.26, .47)]), 60)
    lo = ad.curve(f([(.26, .48), (.60, .48), (.84, .58), (.84, .76), (.62, .89), (.22, .88)]), 60)
    env = lambda n, a, b: a + (b - a) * np.sin(np.linspace(0, math.pi, n)) ** 1.2
    for bowl, g in ((up, (30, 74, 60)), (lo, (30, 74, 60))):
        p.fill(np.vstack([bowl, st[8:42][::-1] if bowl is up else st[20:46][::-1]]), g)
    for c, r, a, t in ((f([(.48, .29)])[0], .125 * s, 3.4, -2.0), (f([(.54, .69)])[0], .155 * s, 3.0, 2.1)):  # vines inside
        v = ad.spiral(c, r, a, t, 80, .12)
        p.band(v, np.linspace(2.4, 1.1, 80), (232, 216, 176), line=INK, lw=.2)
        tt, nn = ad.frame(v)
        for i in range(6, 66, 9):
            q = -1 if i % 2 else 1
            p.leaf([v[i], v[i] + nn[i] * q * 3 + tt[i] * 2.4, v[i] + nn[i] * q * 4.4 + tt[i] * 6], 1.9, (204, 84, 52) if i % 4 else (112, 158, 72), WHITE, 3)
        p.bloom(c[0], c[1], 5.4, (206, 72, 58), 6)
    for c, w in ((up, env(60, 5.4, 12)), (lo, env(60, 5.4, 13)), (st, env(50, 13, 10.5))):
        p.band(c, w, BLUE, line=INK, lw=.45)
        p.line(c + ad.frame(c)[1] * (w * .33)[:, None], (150, 176, 216), .5); p.line(c - ad.frame(c)[1] * (w * .33)[:, None], (150, 176, 216), .5)
        t, n = ad.frame(c)
        for i in range(4, len(c) - 4, 5):
            p.fill(ad.ellipse(c[i], 1.15, 1.15), WHITE)
            p.line([c[i] - n[i] * w[i] * .24, c[i] + n[i] * w[i] * .24], WHITE, .25)
    p.fill(ad.ellipse(f([(.27, .475)])[0], 5, 4), GOLD, True, INK, .3)
    p.text(PSALM, x0, x1, top - 12, pitch, first=(6, s + 6))
    p.done('psalter_r')
    # verso: the castle, and the beginning of another psalm
    p = Page(seed=8, tone=(208, 184, 143))
    x0, x1 = 70, 252
    p.bar(259, 40, 372, 3.0)
    p.bar(60, 40, 372, 2.6)
    p.vine([(32, 78, 17, 3, 1.4), (30, 118, 17, 0, 1.4), (32, 158, 17, 3, 1.4), (30, 198, 17, 0, 1.4), (32, 238, 17, 3, 1.4), (30, 278, 17, 0, 1.4), (32, 318, 17, 3, 1.4)], (56, 52), (36, 356))
    p.vine([(88, 391, 15, 1.6, 1.4), (122, 391, 15, 4.7, 1.4), (156, 391, 15, 1.6, 1.4), (190, 391, 15, 4.7, 1.4), (220, 393, 11, 1.6, 1.4)], (62, 384), (246, 396))
    p.acanthus([(61, 44), (56, 28), (40, 20), (24, 28), (26, 44), (36, 44)], 9, GREEN, RED)
    p.acanthus([(61, 366), (56, 388), (40, 402), (22, 394), (22, 378), (34, 374)], 9.5, BLUE, (214, 140, 60))
    p.acanthus([(261, 368), (262, 392), (248, 404), (234, 400), (234, 388), (242, 386)], 8, RED, BLUE)
    miniature(p, 78, 44, 244, 262)
    p.text(MONTES, x0, x1, 290, pitch)
    p.done('psalter_l')


# ---- papers: a map, an open book, letters ---------------------------------------------------------------------------------------
PAPER = dict(map=(0, 0, 1024, 640), book=(0, 640, 560, 1024), letter=(560, 640, 800, 1024), scroll=(800, 640, 1024, 900), blank=(800, 900, 1024, 1024))


def fraktur(im, xy, text, size, col, anchor='mm', turn=0):
    """Lower-case text in our own hand is `write`; this is only used for single coloured capitals."""
    f = ImageFont.truetype(SERIF, size)
    ImageDraw.Draw(im).text(xy, ''.join(chr(0x1D56C + ord(c) - 65) for c in text), fill=col, font=f, anchor=anchor)


def papers():
    K = 3
    N = 1024 * K
    r = random.Random(9)
    base = np.array([198, 168, 118], 'f4')
    n = noise(N, N, 700, 1)[..., None]; q = noise(N, N, 60, 2)[..., None]
    img = (base * (.80 + .30 * n + .12 * (q - .5))).clip(0, 255)
    # stains and folds on the map
    X, Y = np.meshgrid(np.arange(N) / K, np.arange(N) / K)
    fold = np.zeros((N, N), 'f4')
    for x in (256, 512, 768):
        fold += np.exp(-np.abs(X - x) / 1.2) * (Y < 640)
    fold += np.exp(-np.abs(Y - 320) / 1.2) * (Y < 640)
    edge = np.minimum(np.minimum(X, 1024 - X), np.minimum(Y, np.abs(640 - Y))) * (Y < 640) + 99 * (Y >= 640)
    img *= (1 - .16 * fold - .40 * np.exp(-edge / (10 + 10 * noise(N, N, 200, 3))))[..., None]
    img = img.astype('u1').copy()

    def P(p): return np.round(np.asarray(p, 'f8') * K * 16).astype('i4')
    def line(p, c, w=.8, closed=False): cv2.polylines(img, [P(p)], closed, c, max(1, round(w * K)), cv2.LINE_AA, 4)
    def fill(p, c): cv2.fillPoly(img, [P(p)], c, cv2.LINE_AA, 4)
    SEP = (74, 46, 26)
    # sea
    sea = np.zeros((N, N), 'u1')
    rough = lambda pts, amp, seed: coast(pts, amp, seed)

    def coast(pts, amp, seed):
        g = np.random.default_rng(seed)
        p = np.array(pts, 'f8')
        for _ in range(6):
            m = (p + np.roll(p, -1, 0)) / 2
            d = np.roll(p, -1, 0) - p
            m += np.c_[-d[:, 1], d[:, 0]] * g.normal(0, amp, (len(p), 1))
            p = np.stack([p, m], 1).reshape(-1, 2)
        return p
    lands = [coast([(24, 24), (420, 24), (455, 120), (380, 190), (410, 280), (330, 330), (352, 430), (250, 500), (180, 616), (24, 616)], .13, 1),
             coast([(560, 616), (610, 520), (720, 500), (760, 430), (880, 440), (905, 330), (1000, 300), (1000, 616)], .13, 2),
             coast([(560, 180), (640, 130), (730, 170), (760, 260), (690, 320), (590, 290)], .15, 3),
             coast([(850, 60), (940, 50), (960, 130), (890, 170)], .15, 4), coast([(470, 400), (520, 380), (540, 430), (490, 450)], .16, 5)]
    fill([(20, 20), (1004, 20), (1004, 620), (20, 620)], (140, 146, 118))
    img[:640 * K] = (img[:640 * K] * (.88 + .24 * noise(640 * K, N, 120, 14))[..., None]).clip(0, 255).astype('u1')
    for c in (12, 8, 4):
        for l in lands:
            line(l, (110 + c * 3, 124 + c * 2, 104), c, True)
    for l in lands:
        fill(l, (206, 176, 122)); line(l, SEP, 1.3, True)
    lm = np.zeros((N, N), 'u1')
    for l in lands:
        cv2.fillPoly(lm, [P(l)], 255, cv2.LINE_8, 4)
    on = lambda x, y: 0 <= x < 1024 and 0 <= y < 640 and lm[int(y * K), int(x * K)] > 0
    for hx, hy in ((500, 330), (820, 210)):  # rhumb lines
        for a in range(16):
            t = a * math.tau / 16
            e = (hx + 1300 * math.cos(t), hy + 1300 * math.sin(t))
            ov = img.copy(); cv2.line(ov, tuple(int(v * K) for v in (hx, hy)), tuple(int(v * K) for v in e), (150, 60, 40) if a % 4 == 0 else (92, 74, 50), 2, cv2.LINE_AA)
            img[:] = cv2.addWeighted(ov, .55, img, .45, 0)
    img[640 * K:] = (base * (.84 + .26 * n[640 * K:] + .1 * (q[640 * K:] - .5))).clip(0, 255).astype('u1')
    for _ in range(9000):  # hills in rows, woods, little towns
        x, y = r.uniform(30, 994), r.uniform(30, 610)
        if not (on(x, y) and on(x + 14, y) and on(x - 10, y - 10) and on(x, y + 12)):
            continue
        k = math.sin(x * .013 + 1) * math.cos(y * .017) + .4 * math.sin(x * .03 + y * .02)
        if k > .42 and r.random() < .08:
            s = r.uniform(6, 11)
            fill([(x - s, y), (x - s * .1, y - s * 1.25), (x + s, y)], (186, 150, 98)); line([(x - s, y), (x - s * .1, y - s * 1.25), (x + s, y)], SEP, .8)
            for z in (.3, .5, .7):
                line([(x - s * .1 + s * z * .8, y - s * 1.25 * (1 - z)), (x - s * .1 + s * z * .5, y - s * .15)], SEP, .4)
        elif k < -.45 and r.random() < .10:
            fill(ad.ellipse((x, y - 5), 3.4, 4.4), (96, 112, 58)); line(ad.ellipse((x, y - 5), 3.4, 4.4), SEP, .5, True); line([(x, y - 1), (x, y + 2)], SEP, .8)
    for a in ([(60, 90), (150, 130), (200, 210), (290, 230), (350, 235)], [(90, 560), (130, 470), (210, 420), (290, 400), (345, 400)], [(980, 560), (880, 540), (800, 500), (752, 440)]):
        line(ad.curve(a, 60) + np.c_[np.zeros(60), 3 * np.sin(np.arange(60) * .7)], (92, 118, 116), 2)
    mask = np.zeros((N, N), 'u1')
    for x, y, t in ((120, 70, 'terra'), (240, 160, 'civitas'), (120, 330, 'silva magna'), (210, 470, 'mons'), (640, 215, 'insula'), (800, 560, 'regnum'), (930, 400, 'portus'), (650, 580, 'castra'), (905, 110, 'avium')):
        s = 5
        fill([(x - 9, y), (x - 9, y - 9), (x - 5, y - 9), (x - 5, y - 16), (x, y - 21), (x + 4, y - 16), (x + 4, y - 9), (x + 10, y - 9), (x + 10, y)], (178, 66, 44)); line([(x - 9, y), (x - 9, y - 9), (x - 5, y - 9), (x - 5, y - 16), (x, y - 21), (x + 4, y - 16), (x + 4, y - 9), (x + 10, y - 9), (x + 10, y)], SEP, .7, True)
        write(mask, (x - 14) * K, (y + 15) * K, t, 2.0 * K, 255, r)
    for x, y, t, u in ((430, 350, 'mare', 3.6), (690, 390, 'mare internum', 3.2), (800, 40, 'septentrio', 2.4)):
        write(mask, x * K, y * K, t, u * K, 255, r)
    for a in range(32):  # compass rose
        t, l = a * math.tau / 32, (44 if a % 8 == 0 else 32 if a % 4 == 0 else 22 if a % 2 == 0 else 0)
        for s, c in ((-1, (150, 48, 32)), (1, (40, 62, 92))):
            if l:
                fill([(500, 330), (500 + 10 * math.cos(t + s * .30), 330 + 10 * math.sin(t + s * .30)), (500 + l * math.cos(t), 330 + l * math.sin(t))], c if a % 4 == 0 else (196, 150, 70))
    line(ad.ellipse((500, 330), 25, 25), SEP, .8, True); line(ad.ellipse((500, 330), 47, 47), SEP, .8, True)
    for x, y, s in ((470, 210, 1), (700, 460, .9), (850, 260, .8)):  # ships
        h = lambda q: [(x + a * s, y + b * s) for a, b in q]
        fill(h([(-20, 0), (20, -3), (14, 9), (-13, 9)]), (112, 70, 40)); line(h([(-20, 0), (20, -3), (14, 9), (-13, 9)]), SEP, .8, True)
        line(h([(0, 0), (0, -34)]), SEP, 1.3); fill(h([(-13, -30), (12, -30), (17, -18), (13, -7), (-12, -7), (-7, -18)]), (224, 208, 170)); line(h([(-13, -30), (12, -30), (17, -18), (13, -7), (-12, -7), (-7, -18)]), SEP, .7, True)
        fill(h([(-1, -29), (4, -29), (8, -18), (5, -8), (0, -8), (4, -18)]), (170, 52, 38))
    for o, w in ((12, 1), (16, 3), (21, 1)):
        line([(o, o), (1024 - o, o), (1024 - o, 640 - o), (o, 640 - o)], (120, 44, 30) if w == 3 else SEP, w, True)
    # open book, letter, scroll
    words = ' '.join(PSALM + MONTES).lower().replace('.', '').split()

    def block(x0, y0, x1, y1, pitch, u, pen=mask, seed=0, ragged=.0, cap=True):
        rr = random.Random(seed); i = rr.randrange(len(words)); y = y0 + pitch
        while y < y1:
            x = x0; e = x1 - ragged * rr.random() * (x1 - x0)
            while True:
                w = words[i % len(words)]
                if x + width_of(w, u) > e:
                    break
                x = write(pen, x * K, y * K, w, u * K, 235, rr) / K + 1.7 * u; i += 1
            y += pitch
    x0, y0, x1, y1 = PAPER['book']
    for s in (0, 1):
        for c in (0, 1):
            a = x0 + 30 + s * 266 + c * 113
            block(a, y0 + 34, a + 102, y1 - 42, 11.6, 1.02, seed=5 + s * 2 + c)
    im = Image.fromarray(img)
    for s, c, y, ch, col in ((0, 0, 0, 'L', (160, 40, 28)), (0, 1, 7, 'A', (40, 66, 132)), (1, 0, 3, 'Q', (40, 66, 132)), (1, 1, 0, 'E', (160, 40, 28)), (1, 1, 14, 'D', (40, 66, 132)), (0, 0, 15, 'S', (40, 66, 132))):
        a, b = x0 + 30 + s * 266 + c * 113, y0 + 38 + y * 11.6
        ImageDraw.Draw(im).rectangle([a * K, b * K, (a + 24) * K, (b + 22) * K], fill=(206, 160, 78) if y % 2 else (204, 178, 134))
        mask[int(b * K):int((b + 22) * K), int(a * K):int((a + 24) * K)] = 0
        fraktur(im, ((a + 12) * K, (b + 11) * K), ch, 23 * K, col)
    img = np.asarray(im).copy()
    x0, y0, x1, y1 = PAPER['letter']; block(x0 + 24, y0 + 30, x1 - 24, y1 - 90, 14, 1.15, seed=12, ragged=.12)
    write(mask, (x0 + 110) * K, (y1 - 56) * K, 'vale', 2.4 * K, 235, r)
    x0, y0, x1, y1 = PAPER['scroll']; block(x0 + 18, y0 + 18, x1 - 18, y1 - 10, 13, 1.1, seed=21, ragged=.05)
    m = (mask / 255 * (.7 + .4 * noise(N, N, 40, 5)).clip(0, 1) * .9)[..., None]
    img = img * (1 - m) + np.array([52, 34, 22]) * m
    x0, y0, x1, y1 = PAPER['book']
    g = np.exp(-np.abs(X - (x0 + x1) / 2) / 14) * (X < x1) * (Y > y0) * .45
    img = img * (1 - g[..., None])
    img[(y1 - 2) * K:, :] *= 1
    ht = noise(N, N, 260, 6, 3) * 40 + noise(N, N, 12, 7, 2) * 2 - fold * 6
    save('papers', diff=img / 255 * .95, nor=normals(cv2.resize(ht.astype('f4'), (1024, 1024), interpolation=cv2.INTER_AREA), .5))


# ---- books: 12 spines, 6 boards, leaf edges ----------------------------------------------------------------------------------------
SKINS = [(88, 48, 28), (58, 32, 22), (122, 78, 44), (196, 170, 124), (96, 38, 28), (70, 44, 30), (178, 148, 100), (46, 34, 30), (140, 96, 56), (54, 58, 44), (92, 58, 36), (206, 184, 142)]
BOARDS = [0, 3, 4, 8, 7, 9]  # which skin each board wears
BANDS = (.13, .32, .51, .70, .88)


def books():
    """Rows, in pixels of 1024: spines 0..512 (12 across), boards 512..800 (6), edges of the leaves 800..1024 (4: three fore-edges, one head)."""
    K = 2
    N = 1024 * K
    r = random.Random(4)
    big, mid, fine = noise(N, N, 260, 1), noise(N, N, 50, 2), noise(N, N, 7, 3, 2)
    crack = np.abs(noise(N, N, 44, 4, 3) - .5); crack = np.clip(1 - crack / .012, 0, 1)
    col = np.zeros((N, N, 3), 'f4'); ht = fine * .8 + mid * 1.0 - crack * 1.0; wear = np.zeros((N, N), 'f4'); rough = .50 + .22 * (mid - .5); ink = np.zeros((N, N), 'u1')
    yy, xx = np.mgrid[0:N, 0:N].astype('f4')
    for i, c in enumerate(SKINS):
        a, b = round(i * N / 12), round((i + 1) * N / 12)
        s = np.s_[0:512 * K, a:b]
        col[s] = np.array(c, 'f4') / 255
        u = np.abs((xx[s] - (a + b) / 2) / (b - a) * 2); v = yy[s] / (512 * K)
        for z in BANDS:
            d = np.abs(v - (1 - z)) * 512
            wear[s] += np.clip(1 - d / 5, 0, 1) * .75
            ht[s] += np.clip(1 - d / 7, 0, 1) ** .6 * 4 - np.clip(1 - np.abs(d - 9.5) / 1.4, 0, 1) * 1.6
            col[s] *= (1 - .45 * np.clip(1 - np.abs(d - 9) / 4, 0, 1))[..., None]
        wear[s] += np.clip(u - .72, 0, 1) * 1.6 + np.clip(1 - np.minimum(v, 1 - v) * 28, 0, 1) * .8
        if i % 3 == 0:  # a handwritten vellum label
            y0, y1 = int((1 - .68) * 512 * K) + 14 * K, int((1 - .53) * 512 * K) - 12 * K
            q = np.s_[y0:y1, a + 8 * K:b - 8 * K]
            col[q] = np.array([.72, .60, .40]) * (.85 + .3 * mid[q])[..., None]; wear[q] = 0; ht[q] += 1.5
            for k in range(3):
                write(ink, a + 13 * K, y0 + (17 + 19 * k) * K, r.choice(['liber', 'psalm', 'de avi', 'sermo', 'leges', 'summa', 'ars', 'herba'])[:5], 1.9 * K, 255, r)
    for i, j in enumerate(BOARDS):
        a, b = round(i * N / 6), round((i + 1) * N / 6)
        s = np.s_[512 * K:800 * K, a:b]
        col[s] = np.array(SKINS[j], 'f4') / 255
        tool = np.zeros((N, N), 'u1')
        w, h, cx, cy = b - a, 288 * K, (a + b) // 2, 656 * K
        R = lambda o, t: cv2.rectangle(tool, (a + o * K, 512 * K + o * K), (b - o * K, 800 * K - o * K), 255, t, cv2.LINE_AA)
        R(9, 2); R(13, 1); R(30, 2); R(33, 1)
        x0, x1, y0, y1 = a + 33 * K, b - 33 * K, 545 * K, 767 * K
        sub = np.zeros((N, N), 'u1')
        if i % 2 == 0:
            for t in range(-12, 13):  # a lozenge net with a flower in every mesh
                cv2.line(sub, (cx + t * 26 * K - 300 * K, cy - 300 * K * 1), (cx + t * 26 * K + 300 * K, cy + 300 * K), 255, 2, cv2.LINE_AA)
                cv2.line(sub, (cx + t * 26 * K + 300 * K, cy - 300 * K * 1), (cx + t * 26 * K - 300 * K, cy + 300 * K), 255, 2, cv2.LINE_AA)
            for p in range(-12, 13):
                for q in range(-12, 13):
                    if (p + q) % 2:
                        c0 = (cx + p * 13 * K, cy + q * 13 * K)
                        for e in range(4):
                            cv2.circle(sub, (int(c0[0] + 3.4 * K * math.cos(e * 1.571)), int(c0[1] + 3.4 * K * math.sin(e * 1.571))), int(1.7 * K), 255, -1, cv2.LINE_AA)
        else:
            for q in range(3):
                for p in range(-1, 2):
                    c0 = (cx + p * 32 * K, cy + (q - 1) * 72 * K)
                    cv2.circle(sub, c0, 14 * K, 255, 2, cv2.LINE_AA)
                    for e in range(8):
                        cv2.ellipse(sub, (int(c0[0] + 8 * K * math.cos(e * .785)), int(c0[1] + 8 * K * math.sin(e * .785))), (int(4 * K), int(1.6 * K)), e * 45, 0, 360, 255, -1, cv2.LINE_AA)
            for p in range(-2, 3):
                cv2.line(sub, (cx + p * 32 * K + 16 * K, y0), (cx + p * 32 * K + 16 * K, y1), 255, 2)
        m = np.zeros_like(sub); m[y0:y1, x0:x1] = 1
        tool = np.maximum(tool, sub * m)
        for t in range(a + 21 * K, b - 18 * K, 9 * K):  # a rolled border
            for y in (521.5 * K, 790.5 * K):
                cv2.circle(tool, (t, int(y)), 3 * K, 255, 1, cv2.LINE_AA)
        for t in range(534 * K, 780 * K, 9 * K):
            for x in (a + 21.5 * K, b - 21.5 * K):
                cv2.circle(tool, (int(x), t), 3 * K, 255, 1, cv2.LINE_AA)
        t = cv2.GaussianBlur(tool.astype('f4') / 255, (0, 0), 1.0)
        ht -= t * 5; col *= (1 - .45 * t)[..., None]
        e = np.minimum(np.minimum(xx[s] - a, b - xx[s]), np.minimum(yy[s] - 512 * K, 800 * K - yy[s])) / K
        wear[s] += np.clip(1 - e / 5, 0, 1) + np.clip(1 - e / 40, 0, 1) * .3
    col *= (.55 + .55 * big + .35 * (mid - .5) + .22 * (fine - .5) + .15)[..., None]
    light = np.clip(col * 1.7 + np.array([.10, .07, .04]), 0, .8)
    wear = np.clip(wear * np.clip((mid - .36) * 3.4, 0, 1), 0, 1)
    col += (light - col) * (wear * .75)[..., None]; col *= (1 - .35 * crack)[..., None]
    m = ink[..., None] / 255 * .85
    col = col * (1 - m) + np.array([.12, .07, .04]) * m
    rough += .15 * wear
    y0 = 800 * K
    for i in range(4):
        a, b = round(i * N / 4), round((i + 1) * N / 4)
        ln = noise(N - y0, b - a, (700, 3.2), 20 + i, 2) if i < 3 else noise(N - y0, b - a, (700, 3.0), 30, 2)
        wav = noise(N - y0, b - a, (90, 60), 40 + i, 3)
        c = [(196, 168, 120), (176, 146, 98), (150, 78, 52), (190, 160, 112)][i]
        col[y0:, a:b] = np.array(c, 'f4') / 255 * (.40 + .85 * ln + .35 * (wav - .5))[..., None]
        ht[y0:, a:b] = ln * 7; rough[y0:, a:b] = .85
    save('books', diff=col, nor=normals(ht, .55), arm=np.dstack([np.ones_like(rough), np.clip(rough, .2, 1), np.zeros_like(rough)]))


# ---- food, wood ends, flowers ----------------------------------------------------------------------------------------------------------
FOOD = dict(crust=(0, 0, 512, 384), crumb=(512, 0, 768, 256), cheese=(768, 0, 1024, 256), pie=(0, 384, 512, 768), apple=(512, 256, 768, 512), pear=(768, 256, 1024, 512),
            grape=(512, 512, 640, 640), filling=(640, 512, 896, 768), rind=(896, 512, 1024, 768), end=(0, 768, 256, 1024), split=(256, 768, 768, 1024), heather=(768, 768, 896, 1024), stem=(896, 768, 1024, 1024), green=(512, 640, 640, 768))


def food():
    K = 2
    N = 1024 * K
    big, mid, fine = noise(N, N, 200, 1), noise(N, N, 44, 2), noise(N, N, 8, 3, 2)
    col, ht, ro = np.zeros((N, N, 3), 'f4'), fine * .6 + mid, np.full((N, N), .6, 'f4')

    def at(name):
        x0, y0, x1, y1 = [v * K for v in FOOD[name]]
        h, w = y1 - y0, x1 - x0
        v, u = np.mgrid[0:h, 0:w].astype('f4')
        return np.s_[y0:y1, x0:x1], u / w, v / h, h, w
    mix = lambda a, b, t: np.array(a, 'f4') * (1 - t[..., None]) + np.array(b, 'f4') * t[..., None]
    ss = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
    # crust: v runs from the floor of the loaf to its crown
    s, u, v, h, w = at('crust')
    b, m, f = big[s], mid[s], fine[s]
    bake = np.clip(ss(v, 1.05, .25) * .75 + (b - .5) * 1.1 + (m - .5) * .5, 0, 1)
    c = mix((.66, .44, .20), (.27, .115, .035), bake)
    dust = np.clip((noise(h, w, 60, 8) - .50) * 4, 0, 1) * np.clip(f * 1.8 - .3, 0, 1) * ss(v, .75, .2)
    col[s] = c * (.82 + .36 * f)[..., None] * (1 - .55 * dust[..., None]) + np.array([.80, .72, .58]) * .55 * dust[..., None]
    ht[s] = m * 7 + f * 2.2; ro[s] = .62 + .2 * dust
    # crumb
    s, u, v, h, w = at('crumb')
    pores = np.clip((noise(h, w, 11, 9, 3) - .52) * 3.4, 0, 1); e = np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v))
    col[s] = mix((.70, .56, .36), (.44, .30, .15), pores) * (.9 + .2 * fine[s])[..., None]
    col[s] = mix((0, 0, 0), (1, 1, 1), ss(e, 0, .05) * .55 + .45) * col[s]; ht[s] = -pores * 5; ro[s] = .92
    # cheese: the cut
    s, u, v, h, w = at('cheese')
    col[s] = mix((.80, .55, .20), (.64, .38, .11), noise(h, w, 130, 10)) * (.94 + .1 * fine[s])[..., None]
    hole = np.zeros((h, w), 'u1'); r = random.Random(3)
    for _ in range(26):
        q = r.randrange(3, 13) * K // 2 + 2
        cv2.ellipse(hole, (r.randrange(w), r.randrange(int(h * .1), int(h * .9))), (q, int(q * .75)), 0, 0, 360, 255, -1, cv2.LINE_AA)
    hf = cv2.GaussianBlur(hole.astype('f4') / 255, (0, 0), 1.6)
    col[s] *= (1 - .55 * hf)[..., None]; ht[s] = -hf * 8 + fine[s]; ro[s] = .42
    s, u, v, h, w = at('rind')
    col[s] = mix((.48, .29, .11), (.70, .55, .33), np.clip((mid[s] - .4) * 3, 0, 1)) * (.8 + .4 * fine[s])[..., None]; ht[s] = mid[s] * 8 + fine[s] * 3; ro[s] = .75
    # pie crust: egg-washed
    s, u, v, h, w = at('pie')
    bake = np.clip((big[s] - .5) * 2.2 + .45 + (mid[s] - .5) * 1.0, 0, 1)
    col[s] = mix((.62, .35, .115), (.25, .092, .022), bake) * (.90 + .2 * fine[s])[..., None]; ht[s] = mid[s] * 4 + fine[s] * 1.5; ro[s] = .40 + .2 * mid[s]
    s, u, v, h, w = at('filling')
    lump = noise(h, w, 34, 12, 3); t = np.clip((lump - .36) * 3, 0, 1)
    col[s] = mix((.20, .075, .03), (.46, .24, .10), t); red = np.clip((noise(h, w, 40, 13) - .6) * 8, 0, 1); col[s] = mix((1, 1, 1), (1.0, .42, .25), red) * col[s]; ht[s] = lump * 22; ro[s] = .32
    # apple: u round it, v from the eye (0) to the stalk (1 = bottom of the picture)
    s, u, v, h, w = at('apple')
    st = noise(h, w, (500, 9), 14, 3); side = .5 + .5 * np.cos((u - .3) * math.tau)
    red = np.clip(side * 1.1 + .22 + (st - .5) * 1.5 + (big[s] - .5), 0, 1)
    c = mix((.60, .44, .11), (.40, .026, .020), red); dots = np.clip((noise(h, w, 9, 15, 1) - .83) * 12, 0, 1)
    c = c * (1 - dots[..., None] * .5) + np.array([.72, .58, .32]) * dots[..., None] * .5
    rus = ss(np.abs(v - .5), .42, .5); col[s] = c * (1 - rus[..., None]) + np.array([.34, .25, .08]) * rus[..., None]; ht[s] = fine[s] * .3; ro[s] = .30 + .2 * rus
    s, u, v, h, w = at('pear')
    dots = np.clip((noise(h, w, 7, 17, 1) - .74) * 9, 0, 1); rus = np.clip((big[s] - .48) * 4 + (mid[s] - .5) * 2, 0, 1)
    col[s] = mix((.52, .48, .12), (.42, .25, .08), rus) * (1 - .35 * dots[..., None]); blush = ss(np.cos((u - .6) * math.tau), .3, 1)[..., None] * .5; col[s] = col[s] * (1 - blush) + np.array([.50, .16, .05]) * blush
    ht[s] = fine[s] * .5 + dots; ro[s] = .45
    s, u, v, h, w = at('grape')
    bl = noise(h, w, 50, 18); col[s] = mix((.050, .012, .040), (.20, .16, .25), np.clip((bl - .42) * 3, 0, 1)); ro[s] = .28 + .3 * bl
    s, u, v, h, w = at('green')
    col[s] = mix((.10, .16, .045), (.24, .27, .09), noise(h, w, 40, 19))
    # the end of a log
    s, u, v, h, w = at('end')
    x, y = u - .52, v - .47; rad = np.hypot(x, y) * (1 + .10 * (noise(h, w, 200, 20) - .5)); an = np.arctan2(y, x)
    ring = .5 + .5 * np.sin(rad * 150 + 5 * noise(h, w, 120, 21)); ck = np.zeros((h, w), 'f4')
    for a, l, q in ((.4, .5, .016), (2.3, .42, .012), (3.6, .52, .015), (5.0, .35, .010), (5.6, .5, .008), (1.4, .3, .008)):
        d = np.abs((an - a + math.pi + .05 * np.sin(rad * 20)) % math.tau - math.pi) * rad
        ck = np.maximum(ck, np.clip(1 - d / (q * (.25 + rad)), 0, 1) * (rad < l) * (rad > .05))
    c = mix((.46, .31, .165), (.32, .19, .09), ring) * (1.05 - .8 * rad)[..., None] * (.8 + .4 * fine[s])[..., None]
    col[s] = c * (1 - .85 * ck[..., None]); ht[s] = ring * 2 - ck * 14 + fine[s] * 3; ro[s] = .85
    s, u, v, h, w = at('split')  # riven oak, the grain along u
    g = noise(h, w, (7, 500), 22, 3); g2 = noise(h, w, (40, 700), 23, 3)
    col[s] = mix((.30, .165, .070), (.60, .40, .20), np.clip(g * .6 + g2 * .8 - .2, 0, 1)); ht[s] = g * 8 + g2 * 14; ro[s] = .82
    s, u, v, h, w = at('heather')
    col[s] = mix((.20, .085, .23), (.42, .25, .47), noise(h, w, 12, 24, 2)); ro[s] = .9
    s, u, v, h, w = at('stem')
    col[s] = mix((.20, .19, .085), (.36, .33, .17), noise(h, w, (200, 9), 25, 2)); ro[s] = .85
    lin = np.clip(col, 0, 1)
    srgb = np.where(lin <= .0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - .055)
    save('food', diff=srgb, nor=normals(ht, .42), rough=ro)


# ---- one hammered surface for every metal: grey, tinted in the materials -----------------------------------------------------------------
def metal():
    N = 1024
    r = np.random.default_rng(5)
    pts = []
    n = 13
    for i in range(n):
        for j in range(n):
            pts.append(((i + r.uniform(.1, .9)) * N / n, (j + r.uniform(.1, .9)) * N / n, r.uniform(.75, 1.25)))
    y, x = np.mgrid[0:N, 0:N].astype('f4')
    d1 = np.full((N, N), 1e9, 'f4')
    for px, py, q in pts:
        dx, dy = np.abs(x - px), np.abs(y - py)
        d = (np.minimum(dx, N - dx) ** 2 + np.minimum(dy, N - dy) ** 2) * q
        d1 = np.minimum(d1, d)
    h = np.sqrt(d1) / (N / n)
    h = cv2.GaussianBlur(np.pad(np.minimum(h, .8) ** 1.6, 32, 'wrap'), (0, 0), 4)[32:-32, 32:-32]
    g = np.random.default_rng(6)
    a, b, c = ad.noise(N, N, 60, 60, g), ad.noise(N, N, 5, 5, g), ad.noise(N, N, 1.5, 1.5, g)
    ht = h * 8 + b * .45 + a * 1.6
    n_ = np.dstack([-(np.roll(ht, -1, 1) - np.roll(ht, 1, 1)) / 2, (np.roll(ht, -1, 0) - np.roll(ht, 1, 0)) / 2, np.ones_like(ht)])
    n_ = n_ / np.linalg.norm(n_, axis=2, keepdims=True) * .5 + .5
    v = np.clip(.80 + .10 * a + .06 * b + .05 * c, .4, 1)
    dirt = np.clip(h * 1.6 - .75 + .25 * a, 0, 1)
    diff = v[..., None] * (1 - .45 * dirt[..., None] * np.array([.8, 1.0, 1.15]))
    save('metal', diff=diff, nor=n_, rough=np.clip(.40 + .10 * a + .06 * b + .22 * dirt, .2, .9))


if __name__ == '__main__':
    for n in sys.argv[1:] or ('psalter', 'papers', 'books', 'food', 'metal'):
        globals()[n](); print('painted', n, flush=True)
