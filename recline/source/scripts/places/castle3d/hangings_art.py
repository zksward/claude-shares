"""Draws every picture the hangings use into art/hangings: two figured tapestries, the cloth of estate, the heraldry sheet, the
fireside carpet and the rush matting. All our own designs. Run: python hangings_art.py [name,name]"""
import math
import os
import sys

import cv2
import numpy as np

import place  # noqa: F401
from art_draw import noise, normals
from hangings_loom import DYES, INK, Loom, Pose, bird, finish, hound, lady, leaf, limb, lion, plant, rabbit, save, scatter, spline, stag, tree, unicorn

OUT = os.path.join(os.environ['MANOR_ART'], 'hangings')
BIG, FRONT = (326, 236), (255, 236)  # cm
disc = lambda x, y, d: np.array([[x, y, d], [x + .01, y, d]])
rect = lambda x0, y0, x1, y1: np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 'f8')


def flat(L, dye, poly, t=.5, line=0):
    L.form(dye, [np.asarray(poly, 'f8')], r=.5, base=t, amp=0, line=line)


def border(L, b, rnd, ground='night', guard='gold'):
    """A garland border b cm deep: leaves, fruit and roses between two guard stripes."""
    W, H = L.w, L.h
    for q in (rect(0, 0, W, b), rect(0, H - b, W, H), rect(0, 0, b, H), rect(W - b, 0, W, H)): flat(L, ground, q, .55)
    for o, w, d, t in ((0, 1.6, 'night', .2), (1.6, .9, guard, .5), (b - 1.6, 1.0, guard, .65), (b - .6, .7, 'red', .55)):
        for q in (rect(o, o, W - o, o + w), rect(o, H - o - w, W - o, H - o), rect(o, o, o + w, H - o), rect(W - o - w, o, W - o, H - o)): flat(L, d, q, t)
    m = b / 2 + .1
    for a, z, side in (((m, m), (W - m, m), 0), ((m, H - m), (W - m, H - m), 0), ((m, m), (m, H - m), 1), ((W - m, m), (W - m, H - m), 1)):
        n = round(math.dist(a, z) / 19); ax = math.atan2(z[1] - a[1], z[0] - a[0])
        for i in range(n):
            p = np.array(a) + (np.array(z) - a) * (i + .5) / n
            sw = 1 if i % 2 else -1
            for k in range(5):
                for s in (-1, 1): leaf(L, p + np.array([math.cos(ax), math.sin(ax)]) * (k - 2) * 2.6, ax + s * (.75 + .1 * k), 6.0, 2.7, ('green', 'teal', 'olive')[(i + k) % 3], rnd.uniform(.42, .66))
            f = (i * 2 + side) % 5
            if f == 0:
                for k in range(6): c = p + np.array([math.cos(k * 1.047), math.sin(k * 1.047)]) * 1.7; L.form('rose', (), [disc(*c, 2.9)], r=1.2, base=.62, line=.15)
                L.form('gold', (), [disc(*p, 1.9)], r=.8, base=.7, line=.12)
            elif f in (1, 3):
                L.form('red' if f == 1 else 'gold', (), [disc(*p, 6.0)], r=2.8, base=.58, amp=.6)
                if f == 1:
                    L.form('gold', [[p + (-.7, 1.9), p + (.9, 1.6), p + (.6, -1.8), p + (-.5, -1.4)]], r=.6, base=.7, line=.12)
            elif f == 2:
                for k in range(9): L.form('blue', (), [disc(p[0] + (k % 3 - 1) * 1.7 + rnd.uniform(-.2, .2), p[1] - (k // 3 - 1) * 1.7, 2.1)], r=.9, base=.66, line=.12)
            else:
                for s in (-1, 1): L.form('ivory', [spline([p, p + (s * 2.6, 1.5), p + (s * 3.0, 4.2), p + (s * .6, 2.4)], 8, True)], r=1.0, base=.62, line=.15)
                L.form('ivory', [spline([p + (0, -1.8), p + (1.3, 1.6), p + (0, 4.8), p + (-1.3, 1.6)], 8, True)], r=1.0, base=.7, line=.15)
    for c in ((m, m), (W - m, m), (m, H - m), (W - m, H - m)):
        L.form('gold', (), [disc(*c, b * .74)], r=1.0, base=.45); L.form('red', (), [disc(*c, b * .58)], r=2, base=.5, line=.15)
        for k in range(8): q = c + np.array([math.cos(k * .785), math.sin(k * .785)]) * b * .16; L.form('ivory', (), [disc(*q, b * .13)], r=.8, base=.62, line=.12)
        L.form('gold', (), [disc(*c, b * .17)], r=.8, base=.7, line=.12)


def pennon(L, x, y0, y1, d, dye, turn):
    """A lance with a square banner of invented arms: a chevron between two roundels."""
    L.line(np.array([(x, y0), (x, y1)]), INK, 1.9); L.line(np.array([(x, y0), (x, y1)]), DYES['fawn'][3], 1.2); L.line(np.array([(x - .25, y0), (x - .25, y1)]), DYES['gold'][4], .35)
    L.form('ivory', [np.array([(x - 1.3, y1), (x, y1 + 6.5), (x + 1.3, y1)])], r=.8, base=.7)
    t = np.linspace(0, 1, 14); wv = 1.1 * np.sin(t * 7 + x) * t
    top, bot = np.c_[x + d * t * 27, y1 - 3 + wv], np.c_[x + d * t * 27, y1 - 29 + wv * 1.2 - 1.5 * t]
    sh = lambda X, Y: .16 * np.sin((X - x) * .52)
    L.form(dye, [np.vstack([top, bot[::-1]])], r=1.2, base=.5, amp=.3, extra=sh, line=.3)
    c = np.array([(x + d * 1.2, y1 - 24), (x + d * 13.5, y1 - 11.5), (x + d * 26.2, y1 - 24.5), (x + d * 26.2, y1 - 18.5), (x + d * 13.5, y1 - 5.5), (x + d * 1.2, y1 - 18)])
    L.form('gold', [c], r=.8, base=.62, amp=.3, extra=sh, line=.15)
    for q in ((6.5, 9), (20.5, 9), (13.5, 21.5)): L.form('ivory', (), [disc(x + d * q[0], y1 - q[1] - (1 if q[1] > 20 else 0), 4.4)], r=1.3, base=.66, amp=.4, line=.15)
    for k in range(18): L.line(np.array([(x + d * 27, y1 - 4 - k * 1.45), (x + d * 29.4, y1 - 4.6 - k * 1.45)]), DYES['gold'][3 if k % 2 else 2], .75)


def big():
    """The pavilion: a lady before her blue tent, a lion and a unicorn sitting by, on an island of flowers in a red field."""
    W, H = BIG; L = Loom(W, H, 9, 4); r = np.random.default_rng(12); b = 11
    yy, xx = np.mgrid[0:L.H, 0:L.W]
    flat(L, 'ground', rect(0, 0, W, H), .5)
    cx = W / 2
    isle = lambda x, y: ((x - cx) / 143) ** 2 + ((y - 45) / (33 + 2.2 * math.sin(x * .13) + 1.5 * math.sin(x * .31))) ** 2
    a = np.linspace(0, math.tau, 260, endpoint=False)
    isl = np.c_[cx + 143 * np.cos(a), 45 + (33 + 2.2 * np.sin((cx + 143 * np.cos(a)) * .13) + 1.5 * np.sin((cx + 143 * np.cos(a)) * .31)) * np.sin(a)]
    busy = [(cx, 110, 62, 118), (75, 178, 34, 36), (cx + 88, 178, 34, 36), (30, 150, 21, 40), (W - 30, 150, 21, 40)]
    field = lambda x, y: b + 4 < x < W - b - 4 and b + 1 < y < H - b - 13 and isle(x, y) > 1.10 and all(((x - q[0]) / q[2]) ** 2 + ((y - q[1]) / q[3]) ** 2 > .9 for q in busy)
    for p in scatter(r, (b, b, W - b, H - b), 11.2, field, 9000): plant(L, p, r.uniform(10.5, 15), r, greens=('teal', 'olive', 'green'))
    L.form('night', [isl], r=2.5, base=.5, amp=.4, line=.5)
    for p in scatter(r, (b, 14, W - b, 84), 8.0, lambda x, y: isle(x, y + 3) < .97 and isle(x, y + 12) < 1.12, 9000): plant(L, p, r.uniform(9, 13), r, greens=('green', 'olive', 'olive'))
    # trees at the ends of the island
    tree(L, (47, 56), 116, 27, r, 'green', None, 190, 9, lobes=3); tree(L, (W - 47, 56), 116, 27, r, 'teal', 'gold', 210, 8.5)
    # the tent
    c0, c1 = cx - 45, cx + 45; ey = 156
    stripe = lambda X, Y: .15 * np.sin((X - cx) * .55) - .1
    L.form('blue', [np.array([(c0, 58), (c0 - 3, 100), (c0, ey), (c1, ey), (c1 + 3, 100), (c1, 58)])], r=4, base=.5, amp=.3, extra=stripe, line=.4)
    L.form('red', [np.array([(cx - 30, 60), (cx - 25, 110), (cx - 4, ey - 3), (cx + 4, ey - 3), (cx + 25, 110), (cx + 30, 60)])], r=3, base=.18, amp=.2, extra=lambda X, Y: .12 * np.sin((X - cx) * .8), line=.4)
    for s in (-1, 1):  # the flaps, drawn aside
        L.form('gold', [spline([(cx + s * 3, ey), (cx + s * 14, 128), (cx + s * 27, 100), (cx + s * 41, 88), (cx + s * 45, 92), (cx + s * 36, 122), (cx + s * 20, ey)], 8, True)], r=3, base=.52, amp=.45, extra=lambda X, Y, s=s: .22 * np.sin((X * s - cx * s) * .7 + Y * .28), line=.3)
    roof = np.vstack([spline([(c0 - 6, ey), (cx - 27, 178), (cx - 8, 203), (cx, 214)], 10), spline([(cx, 214), (cx + 8, 203), (cx + 27, 178), (c1 + 6, ey)], 10)])
    L.form('blue', [roof], r=5, base=.55, amp=.45, extra=lambda X, Y: .13 * np.sin(np.arctan2(X - cx, 222 - Y) * 22), line=.4)
    for q in ((-30, 163), (-12, 163), (6, 164), (24, 163), (-20, 172), (-3, 175), (14, 172), (-10, 185), (5, 187), (-39, 112), (-38, 74), (38, 112), (37, 74), (-39, 130), (39, 130)):  # gold flames
        x, y = cx + q[0], q[1]; L.form('gold', [spline([(x, y - 2.6), (x + 1.7, y - .6), (x + .3, y + 1.6), (x + .7, y + 4.6), (x - 1.0, y + 1.8), (x - 1.6, y - 1)], 6, True)], r=.8, base=.72, amp=.4, line=.14)
    n = 13
    for k in range(n):  # valance
        x0, x1 = c0 - 7 + k * 104 / n, c0 - 7 + (k + 1) * 104 / n
        L.form('red' if k % 2 else 'gold', [np.array([(x0, ey + 2), (x1, ey + 2), (x1, ey - 6), ((x0 + x1) / 2, ey - 11), (x0, ey - 6)])], r=1.4, base=.56, amp=.4, line=.2)
        L.form('gold', (), [disc((x0 + x1) / 2, ey - 12, 1.9)], r=.8, base=.7, line=.12)
    L.form('gold', [rect(c0 - 8, ey + 1, c1 + 8, ey + 4)], r=1.2, base=.62, amp=.4); L.form('gold', (), [disc(cx, 216, 5), limb([(cx, 218), (cx, 223)], [2, .6])], r=1.8, base=.66)
    for s in (-1, 1): L.line(np.array([(cx + s * 50, ey), (cx + s * 66, 60)]), INK, .9); L.line(np.array([(cx + s * 50, ey), (cx + s * 66, 60)]), DYES['fawn'][4], .45)
    pennon(L, 83, 46, 204, 1, 'red', 0); pennon(L, W - 83, 46, 204, -1, 'red', 0)
    lion(L, (88, 42), 50); unicorn(L, (W - 91, 42), 43, flip=True)
    lady(L, (cx - 1, 45), 82); hound(L, (cx + 33, 33), 15, flip=True, run=False, spots=None, dye='white', collar='blue')
    rabbit(L, (cx - 34, 30), 13); rabbit(L, (cx + 74, 24), 12, True, 'fawn'); hound(L, (55, 26), 15, dye='fawn', spots='brown', run=False)
    rabbit(L, (22, 118), 12, dye='ivory'); bird(L, (112, 214), 9, dye='ivory', wing='grey'); bird(L, (W - 24, 100), 12, True, 'green', 'gold'); bird(L, (225, 212), 9, True, 'blue', 'teal'); bird(L, (26, 204), 9, False, 'red', 'gold')
    bird(L, (cx - 66, 27), 14, False, 'gold', 'red', 1.3); bird(L, (W - 36, 33), 12, True, 'blue', 'gold')
    for q in ((47, 180), (W - 52, 186)): bird(L, q, 9, q[0] > 99, 'ivory', 'blue', legs=False)
    border(L, b, r)
    return L


def castle_view(L, x, y, s, r):
    """A small far-off castle on a hill."""
    def tower(cx, y0, w, h, roof, dye='sky', b=.5):
        b -= .22
        L.form(dye, [rect(cx - w / 2, y0, cx + w / 2, y0 + h)], r=w * .5, base=b, amp=.45, line=.16)
        if roof: L.form('grey' if roof > 0 else 'brown', [np.array([(cx - w * .60, y0 + h), (cx, y0 + h + w * 1.0), (cx + w * .60, y0 + h)])], r=w * .4, base=.62, amp=.5, line=.16)
        else:
            for k in range(4): L.form(dye, [rect(cx - w * .56 + k * w * .32, y0 + h, cx - w * .56 + k * w * .32 + w * .18, y0 + h + w * .2)], r=.4, base=b + .1, line=.12)
            L.form(dye, [rect(cx - w * .58, y0 + h - w * .14, cx + w * .58, y0 + h + .1)], r=.6, base=b + .1, line=.12)
        for k in range(max(1, int(h / 9))): L.line(np.array([(cx + (.12 if k % 2 else -.15) * w, y0 + h - 4 - 7 * k), (cx + (.12 if k % 2 else -.15) * w, y0 + h - 6 - 7 * k)]), INK, .8)
    q = lambda a: a * s
    tower(x + q(4), y + q(6), q(11), q(34), 1, b=.42); tower(x - q(14), y + q(4), q(8), q(24), -1, b=.45); tower(x + q(20), y + q(3), q(8), q(26), 1, b=.45)
    tower(x - q(5), y, q(24), q(17), 0); tower(x + q(14), y - q(1), q(17), q(13), 0); tower(x - q(22), y - q(2), q(9), q(20), 0); tower(x + q(29), y - q(3), q(9), q(17), 1)
    L.form('brown', [np.vstack([[(x - q(8), y), (x - q(8), y + q(5))], spline([(x - q(8), y + q(5)), (x - q(4.6), y + q(9)), (x - q(1.2), y + q(5))], 6), [(x - q(1.2), y)]])], r=1, base=.15, amp=.2, line=.15)


def front():
    """The white hart in the greenwood, hounds after him, a castle far behind."""
    W, H = FRONT; L = Loom(W, H, 9.5, 7); r = np.random.default_rng(33); b = 11
    flat(L, 'sky', rect(0, 0, W, H), .62)
    for k, (y, d, t) in enumerate(((184, 'sky', .28), (172, 'teal', .82), (160, 'olive', .70))):
        x = np.linspace(-5, W + 5, 60); yy = y + 7 * np.sin(x * .045 + k * 2) + 4 * np.sin(x * .11 + k)
        L.form(d, [np.vstack([np.c_[x, yy], [(W + 5, 0), (-5, 0)]])], r=6, base=t, amp=.35, line=.18)
        for _ in range(26):  # far woods
            px = r.uniform(5, W - 5); py = float(np.interp(px, x, yy)) - r.uniform(1, 9); s = 2.6 + k * 1.1
            L.form(d if k else 'teal', (), [disc(px, py, s * r.uniform(1, 1.5)), disc(px + s * .7, py - .5, s)], r=1.6, base=t - .12, amp=.5, line=.14)
    castle_view(L, 124, 166, .80, r)
    x = np.linspace(-5, W + 5, 60)
    L.form('green', [np.vstack([np.c_[x, 150 + 7 * np.sin(x * .03 + 1) + 2 * np.sin(x * .2)], [(W + 5, 0), (-5, 0)]])], r=8, base=.68, amp=.4)
    for p in scatter(r, (8, 96, W - 8, 152), 8.5, lambda x, y: y < 146 or x < 120, 2500): plant(L, p, r.uniform(4, 6) + (150 - p[1]) * .06, r, greens=('olive', 'green'))
    # a stream
    st = np.array([(158, 156, .5), (149, 149, 2.5), (141, 140, 6), (156, 128, 10), (186, 116, 13), (206, 101, 17), (238, 91, 24), (270, 80, 30)])
    q = spline(st, 14); L.form('teal', (), [q], r=6, base=.66, amp=.3, line=.5, extra=lambda X, Y: .22 * np.sin(Y * 1.1 + 2.0 * np.sin(X * .12)))
    for k in range(20):
        i = int(r.integers(20, len(q) - 4)); o = r.uniform(-.3, .3) * q[i, 2]; L.line(spline([(q[i, 0] - 4, q[i, 1] + o + .4), (q[i, 0], q[i, 1] + o + .9), (q[i, 0] + 4, q[i, 1] + o)], 5), DYES['ivory'][3], .35)
    # great trees, near ones overlapping the sky
    tree(L, (62, 118), 82, 33, r, 'olive', None, 250, 8.5, lobes=3, w=5); tree(L, (196, 124), 74, 30, r, 'teal', 'red', 240, 8.0, w=4.4)
    L.form('green', [np.vstack([np.c_[x, 88 + 5 * np.sin(x * .05 + 3) - .03 * np.clip(x - 120, 0, None)], [(W + 5, 0), (-5, 0)]])], r=7, base=.36, amp=.45)
    for p in scatter(r, (6, 72, W - 6, 92), 9, lambda x, y: y < 87 + 5 * math.sin(x * .05 + 3) - .03 * max(0, x - 120), 900): plant(L, p, r.uniform(8, 12), r)
    tree(L, (22, 74), 118, 30, r, 'green', None, 260, 10, lobes=3, w=7); tree(L, (W - 24, 70), 116, 30, r, 'green', 'gold', 260, 9.5, w=6.5)
    bird(L, (150, 176), 8, False, 'brown', 'grey', legs=False, turn=.3); bird(L, (164, 188), 7, False, 'brown', 'grey', legs=False, turn=.2); bird(L, (60, 206), 9, True, 'red', 'gold', legs=False)
    # the chase
    stag(L, (160, 56), 45, pose='leap')
    L.form('night', [np.vstack([np.c_[x, 50 + 3 * np.sin(x * .07) + 2 * np.sin(x * .17)], [(W + 5, 0), (-5, 0)]])], r=4, base=.5, amp=.4)
    P = scatter(r, (4, 6, W - 4, 52), 8.6, lambda x, y: y < 47 + 3 * math.sin(x * .07), 4000)
    for p in [p for p in P if p[1] > 34]: plant(L, p, r.uniform(9, 13), r, greens=('green', 'olive', 'olive'))
    hound(L, (72, 42), 27, spots='fawn'); hound(L, (106, 28), 27, dye='fawn', collar='blue'); hound(L, (44, 25), 25, dye='white', spots='brown')
    for p in [p for p in P if p[1] <= 34]: plant(L, p, r.uniform(9, 14), r, greens=('green', 'olive', 'olive'))
    rabbit(L, (207, 24), 14, True, 'fawn'); bird(L, (168, 18), 17, False, 'gold', 'red', 1.5); rabbit(L, (228, 38), 11, True)
    border(L, b, r, 'red')
    return L


def estate():
    """Red velvet, voided and brocaded with pomegranates in gold: one repeat, .62 m wide by .93 tall, seamless both ways."""
    N = 1024; w, h = 62.0, 93.0
    L = Loom(w * 1, h, 2 * N / w, 9); L.img = np.zeros((round(h * L.px), 2 * N, 3), 'f4'); L.H = L.img.shape[0]
    flat(L, [(74, 12, 16)] * 2, rect(0, 0, w, h))
    L.comb *= .3
    fig = 'gold'
    dk = [(74, 12, 16)] * 2
    def ring(ox, oy, k, up=0):  # a cusped shield round the fruit
        a = np.linspace(0, math.tau, 360, endpoint=False); q = 1 + .13 * np.abs(np.cos(a * 4.5 + math.pi / 4)) ** .7
        return np.c_[ox + 15.5 * k * q * np.cos(a), oy + 1 + 20 * k * q * np.sin(a) + 5 * k * np.exp(-((a - math.pi / 2) / .22) ** 2) - 3 * k * np.exp(-((a - 3 * math.pi / 2) / .3) ** 2)]
    def motif(ox, oy):
        for s in (-1, 1):  # great stems that swell and meet
            t = np.linspace(0, 1, 60); X = ox + s * (w / 2) * (.5 - .5 * np.cos(t * math.pi)); Y = oy - h / 2 + t * h / 2
            X2 = ox + s * (w / 2) * (.5 + .5 * np.cos(t * math.pi)); Y2 = oy + t * h / 2
            for A, B in ((X, Y), (X2, Y2)):
                wd = 3.2 + 2.6 * np.sin(t * math.pi) ** 2
                for k in range(4, 58, 6):
                    d = np.array([A[min(59, k + 1)] - A[k - 1], B[min(59, k + 1)] - B[k - 1]]); an = math.atan2(d[1], d[0])
                    for q in (-1, 1): leaf(L, (A[k] - q * math.sin(an) * wd[k] * .3, B[k] + q * math.cos(an) * wd[k] * .3), an + q * .75, 7.6, 3.6, fig, .52, vein=False, line=0); leaf(L, (A[k] - q * math.sin(an) * wd[k] * .5, B[k] + q * math.cos(an) * wd[k] * .5), an + q * .75, 4.6, .9, dk, .5, vein=False, line=0)
                L.form(fig, (), [np.c_[A, B, wd]], r=1.2, base=.52, amp=.3, line=0)
                L.line(np.c_[A, B], dk[0], wd * .30)
                for k in range(6, 58, 8): L.form(fig, (), [disc(A[k], B[k], wd[k] * .26)], r=.5, base=.6, amp=.2, line=0)
        L.form(fig, [ring(ox, oy, 1.0)], r=1.2, base=.52, amp=.3, line=0); L.form(dk, [ring(ox, oy, .925)], line=0); L.form(fig, [ring(ox, oy, .89)], r=1, base=.44, amp=.2, line=0); L.form(dk, [ring(ox, oy, .865)], line=0)
        for k in range(-5, 6):  # the crown of leaves
            a = math.pi / 2 + k * .40; e = (ox + math.cos(a) * 4.5, oy + math.sin(a) * 5.5)
            leaf(L, e, a - k * .03, 11.2 - abs(k) * .45, 4.6, fig, .54, lobes=3, vein=False, line=0); leaf(L, (e[0] + math.cos(a) * 3.0, e[1] + math.sin(a) * 3.0), a - k * .03, 6.4 - abs(k) * .3, 1.1, dk, .5, vein=False, line=0)
        L.form(dk, [spline([(ox, oy - 9.4), (ox + 7.4, oy - 2.6), (ox + 6.1, oy + 6), (ox, oy + 10.4), (ox - 6.1, oy + 6), (ox - 7.4, oy - 2.6)], 10, True)], line=0)
        L.form(fig, [spline([(ox, oy - 8.4), (ox + 6.4, oy - 2.4), (ox + 5.2, oy + 5.2), (ox, oy + 9.2), (ox - 5.2, oy + 5.2), (ox - 6.4, oy - 2.4)], 10, True)], r=5, base=.52, amp=.3, line=0)
        for i in range(-4, 5):
            for j in range(-4, 6):
                x, y = ox + (i + (j % 2) * .5) * 1.75, oy + .4 + j * 1.55
                if ((x - ox) / 5.0) ** 2 + ((y - oy - .4) / 7.0) ** 2 < .9: L.form(dk, [np.array([(x - .62, y), (x, y - .7), (x + .62, y), (x, y + .7)])], line=0)
        L.form(fig, (), [np.array([(ox, oy - 21, 2.2), (ox, oy - 33, 1.8)])], r=1, base=.5, amp=.2, line=0)
        for s in (-1, 1):
            leaf(L, (ox, oy - 31), math.pi / 2 + s * 1.0, 12, 4.2, fig, .52, lobes=3, vein=False, line=0); leaf(L, (ox + s * 1.8, oy - 29.8), math.pi / 2 + s * 1.0, 7.5, 1.0, dk, .5, vein=False, line=0)
        for k in range(8):
            a = k * math.tau / 8; leaf(L, (ox + math.cos(a) * .9, oy - 36 + math.sin(a) * .9), a, 4.0, 2.4, fig, .58, vein=False, line=0)
        L.form(dk, (), [disc(ox, oy - 36, 2.4)], line=0); L.form(fig, (), [disc(ox, oy - 36, 1.3)], r=.6, base=.6, line=0)
    for ox in (0, w):
        for oy in (0, h): motif(ox, oy)
    motif(w / 2, h / 2)
    a = cv2.resize(L.img, (N, N), interpolation=cv2.INTER_AREA); r = np.random.default_rng(2)
    gold = np.clip((a[..., 1] - 40) / 40, 0, 1)[..., None]
    pile = noise(N, N, 1.2, 1.2, r); wear = noise(N, N, 60, 40, r); X, Y = np.meshgrid(np.arange(N), np.arange(N))
    thread = .5 + .5 * np.sin(math.tau * (X * 256 + Y * 128) / N)
    a = a * (1 + (1 - gold) * (.10 * pile + .13 * wear)[..., None] + gold * (.18 * (thread - .5) + .06 * pile + .05 * wear)[..., None])
    ht = cv2.GaussianBlur((1 - gold[..., 0]).astype('f4'), (0, 0), 1.6, borderType=cv2.BORDER_REPLICATE) * 2.6 + gold[..., 0] * thread * .55 + .12 * pile * (1 - gold[..., 0])
    return a.clip(0, 255).astype('u1'), normals(ht, .8)


# ---- heraldry: banners and shields on one sheet ----------------------------------------------------------------

SHEET = {'banner0': (0, 0, 256, 512), 'banner1': (256, 0, 512, 512), 'banner2': (512, 0, 768, 512), 'horn': (768, 0, 896, 256), 'wood': (896, 0, 1024, 256), 'shield6': (768, 256, 1024, 512),
         **{f'shield{i}': (256 * (i % 4), 512 + 256 * (i // 4), 256 * (i % 4) + 256, 768 + 256 * (i // 4)) for i in range(6)}, 'leather': (768, 768, 1024, 1024), 'steel': (512, 768, 768, 1024)}
CLOTH = (72, 144)   # cm of a banner
BOARD = (56, 68)    # and of a shield


def rampant(L, at, s, flip=False, dye='gold', claw='red'):
    """A lion on his hind feet, as heralds paint him."""
    P = Pose(L, at, s, flip); k = dict(r=.06, fillet=.012, amp=.45)
    P.form(dye, [[(-.13, .30, .05), (-.32, .30, .04), (-.40, .46, .035), (-.28, .62, .035), (-.40, .80, .035), (-.30, .92, .03)]], base=.55, **k)
    for q in ([(-.33, .88, .03), (-.40, .97, .07), (-.36, 1.08, .008)], [(-.32, .90, .03), (-.26, 1.0, .07), (-.24, 1.10, .008)], [(-.36, .66, .02), (-.46, .68, .04), (-.52, .74, .006)]): P.form(dye, [q], base=.6, **k)
    P.form(dye, [[(-.12, .28, .17), (-.24, .14, .09), (-.18, .03, .05), (-.08, .0, .07)], [(.10, .74, .14), (.28, .84, .075), (.38, .98, .05), (.47, 1.0, .07)]], base=.42, **k)
    P.form(dye, [[(-.10, .28, .21), (-.02, .48, .165), (.06, .70, .25), (.10, .86, .19)], [(-.08, .28, .19), (.12, .24, .11), (.10, .08, .055), (.21, .03, .075)], [(.10, .64, .15), (.30, .60, .08), (.42, .68, .05), (.52, .66, .07)]], base=.58, **k)
    for i in range(9):
        a = math.pi * (.30 + 1.10 * i / 8); x, y = .12 + math.cos(a) * .11, .92 + math.sin(a) * .11
        P.form(dye, [[(x, y, .06), (x + math.cos(a) * .08, y + math.sin(a) * .08 - .02, .055), (x + math.cos(a + .5) * .14, y + math.sin(a + .5) * .14 - .02, .008)]], base=.52, **k)
    P.form(dye, [[(.12, .95, .17), (.22, .945, .12), (.29, .925, .075)], [(.17, .89, .09), (.25, .865, .045)], [(.07, 1.02, .05), (.05, 1.07, .02)]], base=.64, **k)
    P.line([(.27, .885), (.32, .865), (.335, .835)], L.tone(claw, 3), .026); P.dot(.205, .965, .011, INK); P.line([(.17, .99), (.23, .985)], INK, .008)
    for x, y in ((.21, .03), (-.08, .0), (.52, .66), (.47, 1.0)):
        for d in (-.028, 0, .028): P.line([(x + .025, y + d), (x + .06, y + d * 1.5 - .008)], L.tone(claw, 3), .014, 2)
    P.line([(-.08, .40), (.0, .52), (.02, .64)], L.tone('fawn', 1), .012, k=.7); P.line([(-.02, .30), (.06, .29), (.10, .22)], L.tone('fawn', 1), .012, k=.7)


def lily(L, x, y, s, dye='gold'):
    k = dict(r=.10 * s, base=.6, amp=.5, line=.03 * s, fillet=0)
    for q in (-1, 1): L.form(dye, [spline([(x + q * .05 * s, y - .02 * s), (x + q * .10 * s, y + .18 * s), (x + q * .27 * s, y + .30 * s), (x + q * .38 * s, y + .14 * s), (x + q * .28 * s, y + .02 * s), (x + q * .27 * s, y + .13 * s), (x + q * .16 * s, y + .06 * s)], 8, True)], **k)
    L.form(dye, [spline([(x, y - .04 * s), (x + .12 * s, y + .24 * s), (x, y + .55 * s), (x - .12 * s, y + .24 * s)], 8, True)], **k)
    L.form(dye, [spline([(x - .04 * s, y - .04 * s), (x - .12 * s, y - .24 * s), (x, y - .33 * s), (x + .12 * s, y - .24 * s), (x + .04 * s, y - .04 * s)], 8, True)], **k)
    L.form(dye, [rect(x - .17 * s, y - .055 * s, x + .17 * s, y + .025 * s)], **k)


def rose(L, x, y, r, dye='white', heart='gold'):
    for k in range(5):
        a = math.pi / 2 + k * math.tau / 5; leaf(L, (x + math.cos(a + .63) * r * .4, y + math.sin(a + .63) * r * .4), a + .63, r * .8, r * .3, 'green', .5, vein=False, line=.12)
        L.form(dye, (), [disc(x + math.cos(a) * r * .55, y + math.sin(a) * r * .55, r * .92)], r=r * .3, base=.62, line=.12)
    L.form(heart, (), [disc(x, y, r * .6)], r=r * .25, base=.6, line=.12)


def chevron(L, cx, y, half, rise, w, dye):
    L.form(dye, [np.array([(cx - half, y - rise), (cx, y), (cx + half, y - rise), (cx + half, y - rise - w), (cx, y - w), (cx - half, y - rise - w)])], r=.8, base=.58, amp=.35, line=.2)


def cloth(i):
    w, h = CLOTH; L = Loom(w, h, 12, 20 + i); L.hatch, L.relief = .55, .55
    dye = ('red', 'blue', 'green')[i]
    flat(L, dye, rect(0, 0, w, h), (.50, .50, .50)[i])
    if i == 0:
        rampant(L, (w / 2 - 2, 82), 47); rampant(L, (w / 2 - 2, 24), 47)
        for q in ((14, 78), (58, 78), (36, 14)): lily(L, *q, 10)
    elif i == 1:
        stag(L, (w / 2 - 5, 79), 24, dye='white', tines=(176, 132, 66)); stag(L, (w / 2 - 5, 17), 24, dye='white', tines=(176, 132, 66))
        for q in ((20, 124), (20, 62)): rose(L, *q, 5.4, 'gold', 'red')
    else:
        for y in (124, 88, 52): chevron(L, w / 2, y, 34, 15, 11, 'gold')
        for x, y in ((14, 131), (58, 131), (36, 101), (36, 65), (36, 27), (14, 95), (58, 95), (14, 59), (58, 59)):
            L.form('ivory', (), [disc(x, y, 7)], r=1.5, base=.6); L.form('red', (), [disc(x, y, 3)], r=1, base=.55)
    for o, ww, d, t in ((0, 5.2, 'gold', .42), (5.2, .8, 'brown', .2)):
        for q in (rect(o, o, w - o, o + ww), rect(o, h - o - ww, w - o, h - o), rect(o, o, o + ww, h - o), rect(w - o - ww, o, w - o, h - o)): flat(L, d, q, t)
    n = 10
    for a, z, m in (((2.6, 2.6), (2.6, h - 2.6), 24), ((w - 2.6, 2.6), (w - 2.6, h - 2.6), 24), ((2.6, 2.6), (w - 2.6, 2.6), 12), ((2.6, h - 2.6), (w - 2.6, h - 2.6), 12)):  # needlework in the hem
        for k in range(m + 1):
            p = np.array(a) + (np.array(z) - a) * k / m; L.form(dye, [np.array([p + (0, 1.9), p + (1.5, 0), p + (0, -1.9), p + (-1.5, 0)])], r=.7, base=.45, line=.12)
    return L


def board(i):
    w, h = BOARD; L = Loom(w, h, 14, 40 + i); L.hatch, L.relief = .22, .60; r = np.random.default_rng(70 + i); c = w / 2
    F = lambda d, t=.5, q=None: flat(L, d, q if q is not None else rect(0, 0, w, h), t)
    if i == 0: F('red', .55); rampant(L, (c - 1, 13), 47)
    elif i == 1: F('blue', .5); F('white', .55, rect(0, h - 17, w, h)); stag(L, (c - 4, 9), 20, dye='white', tines=(178, 134, 70)); [rose(L, x, h - 9, 5.4, 'red') for x in (11, 28, 45)]
    elif i == 2: F('gold', .55); [chevron(L, c, y, 32, 17, 9.5, 'green') for y in (62, 41, 20)]
    elif i == 3:
        F('ivory', .62); F('red', .5, rect(c, h / 2 + 4, w, h)); F('red', .5, rect(0, 0, c, h / 2 + 4))
        for x, y, d in ((14, 54, 'red'), (42, 54, 'gold'), (17, 24, 'gold'), (39, 24, 'red')): lily(L, x, y - 2, 19, d)
        L.line(np.array([(c, 0), (c, h)]), INK, .5); L.line(np.array([(0, h / 2 + 4), (w, h / 2 + 4)]), INK, .5)
    elif i == 4:
        F('teal', .45); L.form('gold', [np.array([(-2, h + 2), (13, h + 2), (w + 2, 14), (w + 2, -4)])], r=1, base=.55, amp=.3)
        for x, y in ((13, 51), (28, 33.5), (42, 17)): rose(L, x + 1, y + 1, 5.6, 'red')
        for x, y in ((42, 52), (17, 24)): lily(L, x, y, 17, 'ivory')
    elif i == 5:
        F('night', .8); L.form('ivory', [rect(c - 5.5, -2, c + 5.5, h + 2)], r=1, base=.6, amp=.3); L.form('ivory', [rect(-2, 36, w + 2, 47)], r=1, base=.6, amp=.3); flat(L, 'ivory', rect(c - 5.2, 36.3, c + 5.2, 46.7), .6)
        for x, y in ((12, 56), (44, 56), (14, 22), (42, 22)): L.form('gold', (), [disc(x, y, 9)], r=2.5, base=.58)
        rose(L, c, 41.5, 5, 'red')
    elif i == 6:
        F('red', .5); chevron(L, c, 45, 32, 20, 10, 'gold')
        for x, y in ((14, 55), (42, 55), (28, 18)): rose(L, x, y, 7.4)
    return L


def aged(L, r, size=256):
    """Old paint on gessoed boards: scratches, chips down to the wood along the rim, smoke."""
    a = cv2.resize(L.img, (size * 4, size * 4), interpolation=cv2.INTER_AREA); n = size * 4
    big, mid, fine = noise(n, n, 90, 90, r), noise(n, n, 14, 14, r), noise(n, n, 3, 3, r)
    X, Y = np.meshgrid(np.linspace(-1, 1, n), np.linspace(0, 1, n))
    edge = np.abs(X) / np.maximum(.03, heater(Y))
    rim = np.clip((np.maximum(edge, 1 - Y / .10 * .22) - .72) / .28, 0, 1)
    ht = np.zeros((n, n), 'f4'); lost = np.clip((mid * .7 + fine * .5 + big * .4 + rim * 1.15 - 1.45) * 5, 0, 1)
    sc = np.zeros((n, n), 'u1')
    for _ in range(46):
        p = r.uniform(0, n, 2); an = r.normal(.9 * r.choice((-1, 1)), .35); l = r.uniform(20, 340) * r.choice((.3, .6, 1)); q = np.array([p, p + l * .5 * np.array([math.cos(an), math.sin(an)]) + r.normal(0, 5, 2), p + l * np.array([math.cos(an), math.sin(an)])])
        cv2.polylines(sc, [q.astype('i4')], False, int(r.uniform(90, 255)), int(r.choice((1, 2, 2, 3, 5))), cv2.LINE_AA)
    sc = sc / 255.
    gesso, wood = np.array([150, 128, 98]), np.array([92, 64, 40])
    a = a * (1 + .10 * big + .06 * mid + .05 * fine)[..., None]
    a = a + (gesso - a) * (np.clip(lost * 2, 0, 1) * .85)[..., None]; a = a + (wood * (1 + .2 * fine[..., None]) - a) * np.clip(lost * 2 - .8, 0, 1)[..., None]; a = a + (gesso * .8 - a) * (sc * .75)[..., None]
    a *= (1 - .34 * rim ** 1.5 - .10 * np.clip(big, 0, 1))[..., None]
    ht += -1.6 * lost - 1.6 * sc + .35 * mid + .16 * fine
    for _ in range(9):  # dents
        x, y, q = r.uniform(.1, .9) * n, r.uniform(.05, .8) * n, r.uniform(10, 34); ht -= (q * .16 * np.exp(-((np.arange(n)[None] - x) ** 2 + (np.arange(n)[:, None] - y) ** 2) / q ** 2)).astype('f4')
    ht += np.clip(1 - np.abs((X * 2.0) % 1 - .5) * 90, 0, 1) * -.5  # the joints between the boards show through
    return cv2.resize(a.astype('f4'), (size, size), interpolation=cv2.INTER_AREA), cv2.resize(normals(ht, .42).astype('f4'), (size, size), interpolation=cv2.INTER_AREA)


def heater(y):
    """Half width of a heater shield (0..1) at y, 0 at the top edge and 1 at the point."""
    y = np.asarray(y, 'f8')
    return np.where(y < .30, 1.0, np.sqrt(np.clip(1 - ((y - .30) / .70) ** 2, 0, 1)) * .55 + .45 * (1 - np.clip((y - .30) / .70, 0, 1) ** 1.5))


def heraldry():
    A = np.full((1024, 1024, 3), 90, 'f4'); M = np.full((1024, 1024, 3), (128, 128, 255), 'f4'); r = np.random.default_rng(8)
    for i in range(3):
        L = cloth(i); x0, y0, x1, y1 = SHEET[f'banner{i}']; a = cv2.resize(L.img, (256, 512), interpolation=cv2.INTER_AREA)
        y = a @ np.array([.3, .55, .15], 'f4'); a = a + (y[..., None] * (1.05, .99, .88) - a) * .10; X, Y = np.meshgrid(np.arange(256), np.arange(512))
        a = a * (1 + .05 * noise(512, 256, 1, 1, r) + .10 * noise(512, 256, 60, 40, r))[..., None]
        lum = cv2.GaussianBlur(y, (0, 0), .8) / 255; e = np.abs(lum - cv2.GaussianBlur(lum, (0, 0), 3))
        m = normals((.9 * ((X + Y) % 2) * .5 + .3 * noise(512, 256, 1, 1, r) + 2.2 * lum - 4 * e).astype('f4'), .7)
        A[y0:y1, x0:x1], M[y0:y1, x0:x1] = a, m
    for i in range(7):
        x0, y0, x1, y1 = SHEET[f'shield{i}']; A[y0:y1, x0:x1], M[y0:y1, x0:x1] = aged(board(i), r)
    Y, X = np.mgrid[0:256, 0:128]; g = Y / 256
    st = noise(256, 128, 30, 1.6, r); st2 = noise(256, 128, 8, 8, r); t = np.clip(g * 1.25 - .1 + .10 * st + .10 * st2, 0, 1)[..., None]  # horn: dark at the tip, honey at the mouth
    A[0:256, 768:896] = (np.array([34, 25, 20]) * (1 - t) ** 1.5 + np.array([158, 122, 76]) * t ** 1.2 + np.array([60, 36, 18]) * (t * (1 - t)) * 2) * (1 + .12 * st + .05 * st2)[..., None]
    M[0:256, 768:896] = normals((st * 1.0 + .4 * st2).astype('f4'), .5)
    w = noise(256, 128, 40, 1.3, r); w2 = noise(256, 128, 50, 9, r); A[0:256, 896:1024] = np.array([88, 62, 40]) * (1 + .22 * w + .15 * w2)[..., None]; M[0:256, 896:1024] = normals(w.astype('f4'), .6)
    x0, y0, x1, y1 = SHEET['leather']; h, q = y1 - y0, x1 - x0  # painted leather for the spare corner: rims and straps
    l1, l2 = noise(h, q, 3, 3, r), noise(h, q, 40, 40, r); A[y0:y1, x0:x1] = np.array([70, 44, 28]) * (1 + .16 * l1 + .22 * l2)[..., None]; M[y0:y1, x0:x1] = normals((l1 * .8).astype('f4'), .6)
    x0, y0, x1, y1 = SHEET['steel']; k = 256  # blades: forged, ground lengthwise, oiled for a century, a little pitted
    draw, cloud, pits = noise(k, k, 26, .9, r), noise(k, k, 26, 14, r), np.clip(noise(k, k, 1.6, 1.3, r) - .62 + .35 * noise(k, k, 22, 22, r), 0, .6) / .6
    st = np.array([112, 109, 103]) * (1 + .10 * draw + .20 * cloud)[..., None]; st = st + (np.array([52, 40, 31]) - st) * (pits * .8)[..., None]
    A[y0:y1, x0:x1] = st; M[y0:y1, x0:x1] = normals((.30 * draw + .25 * cloud * 3 - 1.6 * pits).astype('f4'), .32)
    return A.clip(0, 255).astype('u1'), M.clip(0, 255).astype('u1')


# ---- floor -----------------------------------------------------------------------------------------------------

RUG = (3.4, 2.8)


def rug():
    """A knotted carpet of the kind painters laid on tables about 1450: two great octagons of strapwork, a border like Kufic writing.
    One cell is one knot of 5 mm, so every slanting line goes in steps."""
    W, H = 680, 560; r = np.random.default_rng(31)
    C = dict(red=(112, 36, 28), deep=(80, 26, 23), blue=(32, 43, 60), sky=(74, 92, 98), ivory=(168, 148, 112), gold=(150, 110, 54), green=(50, 63, 42), brown=(40, 28, 22))
    K = list(C); T = np.zeros((H, W), 'i4'); ix = K.index
    y, x = np.mgrid[0:H, 0:W].astype('f8'); x += .5; y += .5
    def put(m, c): T[m] = ix(c)
    d8 = lambda X, Y: np.maximum(np.maximum(np.abs(X), np.abs(Y)), (np.abs(X) + np.abs(Y)) * .7072)
    s8 = lambda X, Y: np.minimum(np.maximum(np.abs(X), np.abs(Y)), (np.abs(X) + np.abs(Y)) * .7072)
    out = np.minimum(np.minimum(x, W - x), np.minimum(y, H - y))  # depth from the edge
    put(out > 0, 'red')
    b0, b1 = 26, 88
    # field: rows of small motifs, then the two compartments
    F = out > b1 + 14
    for i in range(-20, 21):
        for j in range(-20, 21):
            X, Y = x - W / 2 - i * 34 - 17, y - H / 2 - j * 34 - 17
            q = F & (np.abs(X) < 17) & (np.abs(Y) < 17); c = ('gold', 'sky', 'ivory', 'green')[(i + 2 * j) % 4]
            put(q & (np.abs(X) + np.abs(Y) < 12), 'blue'); put(q & (np.abs(X) + np.abs(Y) < 9), c); put(q & (np.abs(X) + np.abs(Y) < 4), 'red')
            put(q & (np.abs(X) < 1.6) & (np.abs(Y) > 9) & (np.abs(Y) < 14), 'gold'); put(q & (np.abs(Y) < 1.6) & (np.abs(X) > 9) & (np.abs(X) < 14), 'gold')
    R = 116
    for n, cx in enumerate((W / 2 - 121, W / 2 + 121)):
        X, Y = x - cx, y - H / 2; sq = np.maximum(np.abs(X), np.abs(Y))
        put(sq < R + 6, 'ivory'); put(sq < R + 4, 'brown'); put(sq < R + 2, ('green', 'blue')[n])
        dots = (((X + R) % 14 - 7).__abs__() + ((Y + R) % 14 - 7).__abs__()) < 3.4; put((sq < R - 2) & dots, 'gold')
        o = d8(X, Y)
        put(o < R + 1, 'brown'); put(o < R - 2, 'gold'); put(o < R - 6, 'brown'); put(o < R - 8, ('blue', 'green')[n])
        ang = np.arctan2(Y, X); per = ((ang / math.tau * 32) % 1 - .5).__abs__(); put((o < R - 10) & (o > R - 20) & (per + np.abs(o - R + 15) / 14 < .42), 'ivory')
        put(o < R - 21, 'brown'); put(o < R - 23, 'red')
        for dist, w, c in ((58, 5.2, 'ivory'), (38, 4.6, 'gold')):  # straps, eight straight bands woven through each other
            for wide, col in ((w / 2 + 1.7, 'brown'), (w / 2, c)):
                for k in range(8):
                    a = k * math.pi / 4 + (math.pi / 8 if dist == 38 else 0); u, v = X * math.cos(a) + Y * math.sin(a), -X * math.sin(a) + Y * math.cos(a)
                    put((np.abs(u - dist) < wide) & (np.abs(v) < dist * 1.02 * (1 if dist == 58 else .98) + 30) & (o < R - 24), col)
            for k in range(8):  # over, under: redraw one half of each band above its neighbour
                a = k * math.pi / 4 + (math.pi / 8 if dist == 38 else 0); u, v = X * math.cos(a) + Y * math.sin(a), -X * math.sin(a) + Y * math.cos(a)
                z = (v > dist * .25) & (v < dist * .62) & (o < R - 24); put(z & (np.abs(u - dist) < w / 2 + 1.7), 'brown'); put(z & (np.abs(u - dist) < w / 2), c)
        s = s8(X, Y); put(s < 30, 'brown'); put(s < 28, 'ivory'); put(s < 25, ('red', 'blue')[n] if n else 'blue'); put(s < 17, 'brown'); put(s < 15.5, 'gold'); put(d8(X, Y) < 11, 'red'); put(np.abs(X) + np.abs(Y) < 7, 'ivory'); put(np.abs(X) + np.abs(Y) < 3, 'blue')
        for k in range(8):
            a = k * math.pi / 4 + math.pi / 8; X2, Y2 = X - 73 * math.cos(a) * 1.02, Y - 73 * math.sin(a) * 1.02; q = np.abs(X2) + np.abs(Y2); put(q < 8, 'brown'); put(q < 6.5, ('sky', 'gold')[k % 2]); put(q < 2.6, 'red')
        for sx in (-1, 1):
            for sy in (-1, 1):
                X2, Y2 = X - sx * (R - 17), Y - sy * (R - 17); q = s8(X2, Y2); put(q < 13, 'brown'); put(q < 11.5, 'red'); put(q < 7, 'gold'); put(q < 3.5, 'blue')
    # borders
    put(out < b1 + 14, 'brown'); put(out < b1 + 12, 'gold'); put((out < b1 + 12) & (((x + y) // 4) % 3 == 0), 'red'); put(out < b1 + 3, 'brown')
    put(out < b1, 'blue')
    P = np.zeros((62, 58), 'u1')  # one letter-like knot, mirrored about its middle
    def ln(c, *p):
        for a, b in zip(p, p[1:]): cv2.line(P, a, b, c, 4)
    for col in (1,):
        ln(1, (0, 10), (57, 10)); ln(1, (10, 10), (10, 34), (18, 42), (18, 54)); ln(1, (47, 10), (47, 34), (39, 42), (39, 54))
        ln(1, (18, 20), (29, 31), (39, 20)); ln(1, (18, 42), (29, 31), (39, 42)); ln(1, (12, 54), (24, 54)); ln(1, (33, 54), (45, 54)); ln(1, (0, 26), (4, 30), (4, 44), (0, 48)); ln(1, (57, 26), (53, 30), (53, 44), (57, 48)); ln(1, (29, 31), (29, 50))
    Q = cv2.dilate(P, np.ones((3, 3), 'u1'))
    along = {0: x, 1: x, 2: y, 3: y}; deep = {0: y, 1: H - y, 2: x, 3: W - x}
    who = np.argmin(np.stack([y, H - y, x, W - x]), 0)
    for k in range(4):
        L_ = W if k < 2 else H; n = round((L_ - 2 * 0) / 58); u = (along[k] * n * 58 / L_).astype(int) % 58; v = np.clip(deep[k] - b0, 0, 61).astype(int); z = (who == k) & (out > b0) & (out < b1 - 1)
        put(z & (Q[v, u] > 0), 'brown'); put(z & (P[v, u] > 0), 'ivory')
        cell = ((along[k] * n / L_).astype(int) % 2 == 0); put(z & (np.abs(u - 29) + np.abs(v - 14) < 4) & cell, 'red'); put(z & (np.abs(u - 29) + np.abs(v - 14) < 4) & ~cell, 'gold'); put(z & (np.abs(u - 29) + np.abs(v - 57) < 3), 'gold')
    for sx in (0, 1):  # corner stones
        for sy in (0, 1):
            X2, Y2 = (W - x if sx else x) - (b0 + b1) / 2, (H - y if sy else y) - (b0 + b1) / 2; z = np.maximum(np.abs(X2), np.abs(Y2)) < 31; put(z, 'red'); q = s8(X2, Y2); put(z & (q < 24), 'brown'); put(z & (q < 22), 'ivory'); put(z & (q < 18), 'blue'); put(z & (q < 11), 'gold'); put(z & (q < 6), 'red')
    put(out < b0, 'brown'); put(out < b0 - 2, 'red'); saw = np.where(who < 2, x, y) % 16; put((out < b0 - 3) & (out > 8) & (np.abs(saw - 8) < (out - 7) * .55), 'gold'); put((out < b0 - 3) & (out > 8) & (np.abs(saw - 8) < (out - 12) * .5), 'green'); put(out < 8, 'brown'); put(out < 6, 'deep')
    pal = np.array([C[k] for k in K], 'f4'); a = pal[T]
    ab = np.cumsum(np.concatenate([[0], r.normal(0, 1, 26)])); ab = (ab - np.linspace(ab[0], ab[-1], 27)); ab /= np.abs(ab).max(); band = np.interp(np.arange(W), np.sort(np.r_[0, r.uniform(0, W, 25), W]), ab)  # abrash: every dye lot differs
    a = a * (1 + .13 * band[None, :, None]); a = a * (1 + .085 * r.standard_normal((H, W, 1)) + .09 * noise(H, W, 50, 50, r)[..., None])
    worn = np.clip(noise(H, W, 60, 60, r) * .5 + .15 - .4 * (T == ix('brown')) * 0, 0, .55)[..., None]; g = a @ np.array([.3, .55, .15], 'f4'); a = a + (g[..., None] * (1.08, .98, .82) * .9 + 14 - a) * worn * .35
    N = 1024
    big = cv2.resize(a.astype('f4'), (N * 2, N * 2), interpolation=cv2.INTER_NEAREST)
    yy, xx = np.mgrid[0:N * 2, 0:N * 2].astype('f4'); wx, wy = noise(N * 2, N * 2, 70, 70, r).astype('f4') * 3.0 + noise(N * 2, N * 2, 5, 5, r).astype('f4') * .9, noise(N * 2, N * 2, 70, 70, r).astype('f4') * 3.0 + noise(N * 2, N * 2, 5, 5, r).astype('f4') * .9
    big = cv2.remap(big, xx + wx, yy + wy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); a = cv2.resize(big, (N, N), interpolation=cv2.INTER_AREA)
    dark = cv2.resize((T == ix('brown')).astype('f4'), (N, N), interpolation=cv2.INTER_AREA)
    X, Y = np.meshgrid(np.arange(N), np.arange(N)); knot = .5 * np.sin(math.tau * X * W / N) * 0 + .35 * np.sin(math.tau * Y * H / 2 / N) * .6 + noise(N, N, 1.1, .8, r) * .55 + noise(N, N, 5, 5, r) * .35 - .9 * dark  # corroded browns lie lower
    return a.clip(0, 255).astype('u1'), normals(knot.astype('f4'), .75)


def rush():
    """Plaited rushes, eight plaits sewn side by side: .64 m square, seamless."""
    N, m = 2048, .64; r = np.random.default_rng(17); v, u = np.mgrid[0:N, 0:N] / N * m
    k = 8; w = m / k; p = np.minimum((u / w).astype(int), k - 1); f = u / w - p
    pit = .02; cnt = round(m / pit); off = r.uniform(0, m, k)[p]; sway = .0012 * np.sin(v / m * math.tau * 3 + p * 1.7)
    U = (f - .5) * w + sway; a, b = (U + v + off) / pit, (U - v - off) / pit
    i, j = np.floor(a).astype(int), np.floor(b).astype(int); over = ((i - j) % 2 == 0)
    fr, lo, hid = np.where(over, a - i, b - j), np.where(over, b - j, a - i), np.where(over, i % cnt, j % cnt + 40 + 0)
    tab = r.uniform(0, 1, (k, 120, 3)); q = tab[p, hid % 120]
    prof = np.sin(math.pi * fr) ** .55 * (.72 + .28 * np.sin(math.pi * lo)); fib = np.sin(fr * 37 + q[..., 0] * 9 + 2 * np.sin(lo * 2)) * .5 + np.sin(fr * 71 + q[..., 1] * 20) * .3
    seam = np.clip(np.minimum(f, 1 - f) * w / .0045, 0, 1); ht = prof * seam ** .6
    c0, c1, c2 = np.array([142, 112, 66.]), np.array([112, 98, 56.]), np.array([96, 66, 38.])
    c = c0 + (c1 - c0) * q[..., :1] + (c2 - c0) * np.clip(q[..., 1:2] * 1.6 - .8, 0, 1); c = c * (.80 + .36 * q[..., 2:3]) * (1 + .09 * fib[..., None]) * (.34 + .66 * np.clip(ht * 1.25, 0, 1))[..., None]
    c = c * (1 + .10 * noise(N, N, 160, 160, r) + .04 * noise(N, N, 2, 2, r))[..., None]
    A = cv2.resize(c.astype('f4'), (1024, 1024), interpolation=cv2.INTER_AREA); hh = cv2.resize((ht * 6 + fib * .28 * seam).astype('f4'), (1024, 1024), interpolation=cv2.INTER_AREA)
    return A.clip(0, 255).astype('u1'), normals(hh, .8)


def make(which=('big', 'front', 'estate', 'heraldry', 'rug', 'rush')):
    os.makedirs(OUT, exist_ok=True)
    for n in which:
        q = globals()[n]()
        a, m = finish(q, seed=len(n)) if isinstance(q, Loom) else q
        save(f'{OUT}/{n}', a, m)
        if n == 'rush':  # a tile wants a folder of its own
            os.makedirs(f'{OUT}/rushes', exist_ok=True); os.replace(f'{OUT}/rush.png', f'{OUT}/rushes/diff.png'); os.replace(f'{OUT}/rush_nor.png', f'{OUT}/rushes/nor.png')
        print(n, a.shape, a.mean((0, 1)))


if __name__ == '__main__':
    make(sys.argv[1].split(',')) if len(sys.argv) > 1 else make()
