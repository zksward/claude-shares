"""One 1024 px picture for the bar: two leaded windows, lantern glass, a patch of cane and bottle labels. Our own drawing.
python bar_sheet.py writes ART/bar/sheet.png. BOX says where everything is (left, top, right, bottom in pixels)."""
import math
import os
import random

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

OUT = '/home/user/manor/art/bar/sheet.png'
BOX = dict(lily=(4, 4, 300, 820), fruit=(308, 4, 604, 820), cane=(612, 4, 1012, 404), lantern=(612, 412, 742, 672), lantern2=(748, 412, 878, 672),
           wood=(884, 412, 1012, 672))
LABELS = [(612 + (i % 4) * 101, 684 + (i // 4) * 112, 612 + (i % 4) * 101 + 95, 684 + (i // 4) * 112 + 106) for i in range(12)]
Q = 3  # drawn this many times larger


def uv(box, inset=2):
    x0, y0, x1, y1 = box
    return (x0 + inset) / 1024, 1 - (y1 - inset) / 1024, (x1 - inset) / 1024, 1 - (y0 + inset) / 1024


def bez(*p, n=40):
    out = []
    for i in range(n + 1):
        t = i / n
        q = [np.array(a, float) for a in p]
        while len(q) > 1:
            q = [a * (1 - t) + b * t for a, b in zip(q, q[1:])]
        out.append(tuple(q[0]))
    return out


class Window:
    """Pieces of glass laid over each other; each is outlined in lead, and shimmers by itself."""

    def __init__(self, w, h, seed):
        self.w, self.h, self.r = w * Q, h * Q, random.Random(seed)
        self.im = Image.new('RGB', (self.w, self.h), (10, 20, 30))
        self.lead = Image.new('L', (self.w, self.h), 0)
        self.g = np.random.default_rng(seed)

    def piece(self, pts, col, vary=.22, lead=2.6):
        pts = [(x * Q, y * Q) for x, y in pts]
        k = self.r.uniform(1 - vary, 1 + vary)
        c = tuple(int(max(0, min(255, a * k * self.r.uniform(.94, 1.06)))) for a in col)
        ImageDraw.Draw(self.im).polygon(pts, fill=c)
        d = ImageDraw.Draw(self.lead)
        d.polygon(pts, fill=0)
        d.line(pts + [pts[0], pts[1]], fill=255, width=int(lead * Q), joint='curve')

    def cut(self, pts, lead=2.2):
        ImageDraw.Draw(self.lead).line([(x * Q, y * Q) for x, y in pts], fill=255, width=int(lead * Q), joint='curve')

    def leafy(self, a, b, bend, wide, col, vein=True):
        """A leaf from a to b, split down its middle into a light and a dark half."""
        a, b = np.array(a, float), np.array(b, float)
        d = b - a
        n = np.array((-d[1], d[0]))
        mid = [a, a + d * .35 + n * bend, a + d * .7 + n * bend, b]
        L = [a, a + d * .25 + n * (bend + wide), a + d * .65 + n * (bend + wide * .8), b]
        R = [a, a + d * .25 + n * (bend - wide), a + d * .65 + n * (bend - wide * .8), b]
        m, l, r = bez(*mid, n=20), bez(*L, n=20), bez(*R, n=20)
        self.piece(l + m[::-1], [c * 1.12 for c in col])
        self.piece(r + m[::-1], [c * .74 for c in col])

    def done(self):
        w, h = self.w, self.h
        a = np.asarray(self.im).astype('f4') / 255
        n = Image.fromarray((self.g.random((h // 22, w // 60)) * 255).astype('u1')).resize((w, h), Image.BICUBIC)
        n2 = Image.fromarray((self.g.random((h // 90, w // 90)) * 255).astype('u1')).resize((w, h), Image.BICUBIC)
        seeds = Image.fromarray(((self.g.random((h // 4, w // 4)) > .9965) * 255).astype('u1')).resize((w, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(2))
        k = .80 + .30 * np.asarray(n) / 255. + .22 * (np.asarray(n2) / 255. - .5) + .5 * np.asarray(seeds) / 255.
        soft = np.asarray(self.lead.filter(ImageFilter.GaussianBlur(5 * Q))) / 255.  # grime gathers against the leads
        a = a * k[..., None] * (1 - .55 * soft[..., None])
        y, x = np.mgrid[0:h, 0:w]
        glow = 1.12 - .5 * (((x / w - .5) * 1.5) ** 2 + ((y / h - .55) * 1.1) ** 2)  # the lamp behind it is nearer the middle
        a = a * glow[..., None]
        l = self.lead
        hi = ImageChops.offset(l, Q, Q)
        L = np.asarray(l)[..., None] / 255.
        ridge = np.clip(L - np.asarray(hi)[..., None] / 255., 0, 1)
        a = a * (1 - L) + L * np.array((.045, .042, .040)) + ridge * .05
        return Image.fromarray((a.clip(0, 1) * 255).astype('u1')).resize((w // Q, h // Q), Image.LANCZOS)


TEAL, NIGHT, AMBER, RUBY, GREEN, CREAM, ROSE, PLUM = (38, 104, 116), (26, 52, 108), (226, 150, 48), (158, 20, 34), (62, 124, 52), (246, 222, 170), (214, 84, 92), (112, 36, 104)


def border(o, w, h, a, b):
    t = 24
    n = round((h - 2 * t) / 62)
    for i in range(n):
        y0, y1 = t + (h - 2 * t) * i / n, t + (h - 2 * t) * (i + 1) / n
        for x in (0, w - t):
            o.piece([(x, y0), (x + t, y0), (x + t, y1), (x, y1)], a if i % 2 else b)
            if i % 2 == 0:
                m, c = (y0 + y1) / 2, x + t / 2
                o.piece([(c - 9, m), (c, m - 17), (c + 9, m), (c, m + 17)], AMBER)
    n = 4
    for i in range(n):
        x0, x1 = t + (w - 2 * t) * i / n, t + (w - 2 * t) * (i + 1) / n
        for y in (0, h - t):
            o.piece([(x0, y), (x1, y), (x1, y + t), (x0, y + t)], a if i % 2 else b)
    for x in (0, w - t):
        for y in (0, h - t):
            o.piece([(x, y), (x + t, y), (x + t, y + t), (x, y + t)], AMBER)


def ground(o, w, h, low, high):
    dx, dy = 41.4, 60
    for j in range(-1, int(h / dy) * 2 + 3):
        for i in range(-1, int(w / dx) + 2):
            x, y = i * dx + (dx / 2 if j % 2 else 0), j * dy / 2
            t = max(0, min(1, y / h))
            col = [a * (1 - t) + b * t for a, b in zip(high, low)]
            if o.r.random() < .12:
                col = [c * 1.35 + 14 for c in col]
            o.piece([(x, y - dy / 2), (x + dx / 2, y), (x, y + dy / 2), (x - dx / 2, y)], col, .3, 1.8)


def lily():
    w, h = 296, 816
    o = Window(w, h, 4)
    ground(o, w, h, TEAL, NIGHT)
    cx, cy = 148, 208   # the moon behind the topmost flower
    for i in range(12):
        a, b = math.tau * i / 12, math.tau * (i + 1) / 12
        arc = lambda r, a0, a1: [(cx + r * math.cos(a0 + (a1 - a0) * k / 6), cy + r * math.sin(a0 + (a1 - a0) * k / 6)) for k in range(7)]
        o.piece(arc(98, a, b) + arc(78, a, b)[::-1], AMBER, .28)
    o.piece([(cx + 78 * math.cos(math.tau * k / 48), cy + 78 * math.sin(math.tau * k / 48)) for k in range(48)], (244, 206, 124))

    def stem(*p):
        c = bez(*p)
        d = np.gradient(np.array(c), axis=0)
        d = d / np.linalg.norm(d, axis=1)[:, None]
        L = [(x - v * 3.6, y + u * 3.6) for (x, y), (u, v) in zip(c, d)]
        R = [(x + v * 3.6, y - u * 3.6) for (x, y), (u, v) in zip(c, d)]
        o.piece(L + R[::-1], (70, 112, 44), .1, 2)
    stem((150, 792), (180, 620), (112, 440), (148, 240))
    stem((156, 700), (190, 600), (226, 540), (206, 452))
    stem((158, 640), (110, 600), (70, 560), (88, 500))
    for a, b, bend, wd in (((150, 780), (52, 600), .16, .17), ((152, 770), (250, 640), -.16, .17), ((152, 620), (236, 560), .2, .15), ((134, 520), (48, 400), -.14, .15), ((132, 430), (232, 340), .16, .15), ((136, 380), (58, 300), .12, .14)):
        o.leafy(a, b, bend, wd, GREEN)

    def bloom(x, y, s, turn, col):
        for k in (-2, 2, -1, 1, 0):
            a = turn - math.pi / 2 + k * .50
            q = (x + s * math.cos(a) * (1 - .10 * abs(k)), y + s * math.sin(a) * (1 - .10 * abs(k)))
            o.leafy((x, y), q, .06 * k, .23, col if k else [c * 1.05 for c in col])
        for k in (-1, 0, 1):
            a = turn - math.pi / 2 + k * .24
            o.cut([(x, y), (x + s * .62 * math.cos(a), y + s * .62 * math.sin(a))], 1.4)
        o.piece([(x - 11, y - 6), (x + 11, y - 6), (x + 5, y + 17), (x - 5, y + 17)], GREEN)
    bloom(148, 246, 104, 0, CREAM)
    bloom(206, 456, 74, .42, ROSE)
    bloom(88, 504, 68, -.5, CREAM)
    border(o, w, h, RUBY, (40, 70, 60))
    return o.done()


def fruit():
    w, h = 296, 816
    o = Window(w, h, 9)
    ground(o, w, h, (58, 40, 96), TEAL)
    c = bez((60, 800), (260, 640), (20, 470), (180, 330), (170, 130), n=60)
    d = np.gradient(np.array(c), axis=0)
    d = d / np.linalg.norm(d, axis=1)[:, None]
    o.piece([(x - v * 5.5, y + u * 5.5) for (x, y), (u, v) in zip(c, d)] + [(x + v * 5.5, y - u * 5.5) for (x, y), (u, v) in zip(c, d)][::-1], (122, 78, 36), .1)
    for i in range(5, 58, 5):
        (x, y), (u, v) = c[i], d[i]
        s = 1 if (i // 5) % 2 else -1
        nx, ny = -v * s, u * s
        L = 74 - i * .35
        o.leafy((x, y), (x + nx * L + u * 34, y + ny * L + v * 34), .13 * s, .20, GREEN if i % 3 else (120, 140, 46))

    def pome(x, y, r, open_=True):
        P = lambda q, a0, a1, n=16: [(x + q * math.cos(a0 + (a1 - a0) * k / n), y + q * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]
        for k in (-1, 0, 1):
            a = math.pi / 2 + k * .36
            o.leafy((x, y + r * .86), (x + r * .62 * k, y + r * 1.42), .1 * k, .3, AMBER)
        o.piece(P(r, 0, math.tau, 40), RUBY, .05)
        for a0, a1, k in ((-2.7, -1.1, 1.25), (-1.1, .4, 1.0), (.4, 1.6, .75), (1.6, 3.58, .9)):
            o.piece([(x, y)] + P(r, a0, a1), [min(255, q * k) for q in (182, 30, 38)])
        if open_:
            m = [(x + r * .40 * math.cos(q) * (1 if math.sin(q) > 0 else .8), y + r * .68 * math.sin(q)) for q in np.linspace(0, math.tau, 25)[:-1]]
            o.piece(m, (236, 176, 96), .05)
            for i in range(9):
                a = i * 2.4
                q = r * .13 * math.sqrt(i)
                X, Y = x + q * .75 * math.cos(a), y + q * 1.35 * math.sin(a)
                o.piece([(X + r * .10 * math.cos(b), Y + r * .13 * math.sin(b)) for b in np.linspace(0, math.tau, 9)[:-1]], (214, 40, 60), .3, 1.2)
    pome(196, 236, 58)
    pome(92, 452, 50, False)
    pome(204, 602, 54)
    for x, y in ((92, 262), (226, 420), (70, 640)):
        for k in range(5):
            a = math.tau * k / 5 + x
            o.leafy((x, y), (x + 27 * math.cos(a), y + 27 * math.sin(a)), 0, .34, (232, 120, 60))
        o.piece([(x + 7 * math.cos(b), y + 7 * math.sin(b)) for b in np.linspace(0, math.tau, 9)[:-1]], CREAM)
    border(o, w, h, (34, 58, 118), (96, 26, 52))
    return o.done()


def lantern(seed):
    w, h = 130, 260
    o = Window(w, h, seed)
    A, B = ((236, 160, 60), (196, 70, 34)) if seed % 2 else ((232, 176, 84), (170, 40, 40))
    o.piece([(0, 0), (w, 0), (w, h), (0, h)], A)
    for j in range(5):
        for i in range(3):
            x, y = w * (i + .5) / 3, h * (j + .5) / 5
            o.piece([(x - w / 6, y), (x, y - h / 10), (x + w / 6, y), (x, y + h / 10)], A if (i + j) % 2 else B, .25)
    c = (w / 2, h / 2)
    o.piece([(c[0] + 34 * (1 + .25 * math.cos(4 * a)) * math.cos(a), c[1] + 34 * (1 + .25 * math.cos(4 * a)) * math.sin(a)) for a in np.linspace(0, math.tau, 40)[:-1]], (120, 24, 40))
    o.piece([(c[0] + 15 * math.cos(a), c[1] + 15 * math.sin(a)) for a in np.linspace(0, math.tau, 16)[:-1]], CREAM)
    return o.done()


def cane():
    """Six-way woven cane, ebonised, with the dark showing through its eight-sided holes."""
    n = 400 * Q
    r = np.random.default_rng(2)
    im = np.zeros((n, n), 'f4')
    y, x = np.mgrid[0:n, 0:n].astype('f4')
    p = n / 16

    def strand(im, u, along, half, tone, over):
        k = np.floor(u / p)
        f = np.abs((u / p - k) - .5) * 2
        body = f < half
        round_ = np.sqrt(np.clip(1 - (f / half) ** 2, 0, 1))
        wave = .62 + .38 * np.sin((along / p + k + over) * math.pi)
        fib = .9 + .1 * np.sin(along * .7 + k * 9 + u * 2.3)
        s = tone * (.30 + .70 * round_) * wave * fib
        return np.where(body & (s > im * .72), s, im)
    for off in (-.17, .17):
        im = strand(im, x + off * p, y, .13, .62, 0)
        im = strand(im, y + off * p, x, .13, .70, 1)
    q = math.sqrt(.5)
    # diagonals, the same pitch along the edges, so they run between the pairs
    for a, b in ((x + y, x - y), (x - y + 32 * p, x + y)):
        k = np.floor(a / p + .5)
        f = np.abs(a / p + .5 - k - .5) * 2 / 1.0
        s = .55 * np.sqrt(np.clip(1 - (f / .20) ** 2, 0, 1)) * (.7 + .3 * np.sin(b / p * math.pi))
        im = np.where((f < .20) & (s > im), s, im)
    sh = np.asarray(Image.fromarray((r.random((9, 9)) * 255).astype('u1')).resize((n, n), Image.BICUBIC)) / 255.
    a = im[..., None] * np.array((.40, .30, .21)) * (.75 + .5 * sh[..., None]) + np.array((.016, .013, .011))
    return Image.fromarray((np.clip(a, 0, 1) ** (1 / 1.25) * 255).astype('u1')).resize((400, 400), Image.LANCZOS)


def label(i):
    """Old paper, ruled borders, a small ornament and lines that suggest print: no words at all."""
    r = random.Random(40 + i)
    w, h = 95, 106
    paper = [(206, 184, 138), (190, 164, 114), (24, 24, 26), (214, 196, 156), (96, 20, 24), (196, 172, 124), (22, 44, 40), (208, 186, 140), (184, 152, 96), (30, 28, 50), (212, 192, 148), (200, 178, 130)][i]
    dark = sum(paper) < 240
    ink = (190, 146, 70) if dark else r.choice([(52, 30, 20), (90, 22, 20), (34, 44, 40)])
    gold = (178, 130, 56)
    im = Image.new('RGB', (w * Q, h * Q), paper)
    d = ImageDraw.Draw(im)
    S = lambda *a: [q * Q for q in a]
    d.rectangle(S(4, 4, w - 5, h - 5), outline=gold, width=2 * Q)
    d.rectangle(S(8, 8, w - 9, h - 9), outline=ink, width=Q)
    cx, cy = w / 2, 32
    if i % 3 == 0:
        for k in range(8):
            a = math.tau * k / 8
            d.ellipse(S(cx + 10 * math.cos(a) - 5, cy + 10 * math.sin(a) - 5, cx + 10 * math.cos(a) + 5, cy + 10 * math.sin(a) + 5), fill=gold, outline=ink)
        d.ellipse(S(cx - 7, cy - 7, cx + 7, cy + 7), fill=ink)
    elif i % 3 == 1:
        d.polygon(S(cx, cy - 18, cx + 13, cy, cx, cy + 18, cx - 13, cy), fill=ink)
        d.polygon(S(cx, cy - 11, cx + 8, cy, cx, cy + 11, cx - 8, cy), fill=gold)
    else:
        for k in range(9):
            t = k / 8
            y = cy + 15 - 30 * t
            for s in (-1, 1):
                d.ellipse(S(cx + s * (15 - 11 * t) - 5, y - 3, cx + s * (15 - 11 * t) + 5, y + 3), fill=ink if k % 2 else gold)
        d.line(S(cx, cy + 18, cx, cy - 18), fill=ink, width=Q)
    # flourishes in place of a name
    y = 63
    x = 18
    while x < w - 20:
        k = r.uniform(4, 8)
        d.arc(S(x, y - k * .8, x + k * 1.2, y + k * .8), 160, 420, fill=ink, width=int(1.6 * Q))
        x += k * .9
    d.line(S(16, 72, w - 16, 72), fill=gold, width=Q)
    for k in range(3):
        m = r.uniform(18, 30)
        d.line(S(m, 80 + k * 6, w - m, 80 + k * 6), fill=ink, width=Q)
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(.8))).astype('f4')
    g = np.random.default_rng(i)
    st = np.asarray(Image.fromarray((g.random((6, 6)) * 255).astype('u1')).resize(im.size, Image.BICUBIC)).astype('f4')[..., None] / 255
    yy, xx = np.mgrid[0:h * Q, 0:w * Q]
    edge = np.minimum(np.minimum(xx, w * Q - xx), np.minimum(yy, h * Q - yy)) / (12. * Q)
    a = a * (.72 + .36 * st) * (.72 + .28 * np.clip(edge, 0, 1))[..., None]
    return Image.fromarray(a.clip(0, 255).astype('u1')).resize((w, h), Image.LANCZOS)


def make():
    s = Image.new('RGB', (1024, 1024), (12, 11, 10))
    for k, im in (('lily', lily()), ('fruit', fruit()), ('cane', cane()), ('lantern', lantern(1)), ('lantern2', lantern(2))):
        x0, y0, x1, y1 = BOX[k]
        im = im.resize((x1 - x0, y1 - y0), Image.LANCZOS)
        s.paste(im.resize((im.width + 4, im.height + 4)), (x0 - 2, y0 - 2))
        s.paste(im, (x0, y0))
    for i, b in enumerate(LABELS):
        s.paste(label(i), b[:2])
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    s.save(OUT)


if __name__ == '__main__':
    make()
