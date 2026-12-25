"""One sheet of carved ornament for all the picture frames: running patterns in strips and four carvings to set on corners and middles.
Writes art/trim/{diff,nor,rough}.png and carvings.npz (their heights, for real relief)."""
import math
import os

import cv2
import numpy as np

from art_draw import curve, ellipse, flower, frame, leaf, noise, normals, ribbon, spiral

OUT = os.path.join(os.environ.get('MANOR_ART', '/home/user/manor/art'), 'trim')
N, K = 1024, 2  # sheet, oversampling
STRIPS = [('acanthus', 150), ('laurel', 104), ('egg', 76), ('bead', 40), ('ripple', 110), ('vine', 128), ('plain', 100), ('rope', 28)]
PAD = 4
ROWS, _y = {}, 0
for _n, _h in STRIPS:
    ROWS[_n] = (_y + PAD, _y + PAD + _h)
    _y += _h + 2 * PAD
CARVE = {n: (i * 256, 768) for i, n in enumerate(('corner', 'leafcorner', 'shell', 'bow'))}


class Relief:
    """Heights in final pixels. Shapes are laid over one another, each with a rounded edge."""

    def __init__(self, w, h, wrap=False):
        self.h, self.w, self.wrap = np.zeros((h * K, w * K), 'f4'), w * K, wrap
        self.mask = np.zeros((h * K, w * K), 'f4')

    def add(self, poly, height, soft, base=0.0, over=True):
        P = np.asarray(poly, 'f8') * K
        for dx in ((-self.w, 0, self.w) if self.wrap else (0,)):
            q = P + (dx, 0)
            lo, hi = np.floor(q.min(0)).astype(int) - 3, np.ceil(q.max(0)).astype(int) + 4
            lo, hi = np.maximum(lo, 0), np.minimum(hi, (self.h.shape[1], self.h.shape[0]))
            if (hi - lo < 2).any():
                continue
            m = np.zeros((hi[1] - lo[1] + 2, hi[0] - lo[0] + 2), 'u1')
            cv2.fillPoly(m, [np.round((q - lo + 1) * 16).astype('i4')], 255, cv2.LINE_8, 4)
            d = cv2.distanceTransform(m, cv2.DIST_L2, 5)[1:-1, 1:-1]
            t = np.clip(d / (soft * K), 0, 1)
            dome = base + height * np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1))
            s = (slice(lo[1], hi[1]), slice(lo[0], hi[0]))
            i = m[1:-1, 1:-1] > 0
            self.h[s] = np.where(i, dome if over else np.maximum(self.h[s], dome), self.h[s])
            self.mask[s] = np.maximum(self.mask[s], i)

    def groove(self, line, w, depth):
        m = np.zeros_like(self.h)
        for dx in ((-self.w, 0, self.w) if self.wrap else (0,)):
            cv2.polylines(m, [np.round((np.asarray(line) * K + (dx, 0)) * 16).astype('i4')], False, 1.0, max(1, round(w * K)), cv2.LINE_AA, 4)
        self.h -= cv2.GaussianBlur(m, (0, 0), w * K * .35) * depth

    def leaf(self, spine, width, height, soft, base=0.0, vein=1.2, **k):
        o, v = leaf(spine, width, **k)
        self.add(o, height, soft, base)
        for i, q in enumerate(v):
            self.groove(q, vein * (1.4 if i == 0 else 1), height * (.42 if i == 0 else .28))

    def stroke(self, c, w, height, base=0.0):
        self.add(ribbon(c, w), height, np.max(w) / 2, base)

    def done(self):
        return cv2.resize(self.h, None, fx=1 / K, fy=1 / K, interpolation=cv2.INTER_AREA), cv2.resize(self.mask, None, fx=1 / K, fy=1 / K, interpolation=cv2.INTER_AREA)


def strips():
    out = {}
    size = dict(STRIPS)
    # acanthus: upright leaves with smaller ones peeping between; v grows away from the picture
    H = size['acanthus']; r = Relief(N, H, True); n = 12; s = N / n
    for i in range(n):
        x = (i + .5) * s + s / 2
        r.leaf([(x, H * .96), (x, H * .6), (x, H * .30), (x, H * .16)], s * .30, 7, 9, 0, lobes=4, cut=.35)
    for i in range(n):
        x = (i + .5) * s
        r.leaf([(x, H * 1.02), (x, H * .62), (x, H * .28), (x, H * .05)], s * .50, 13, 15, 1, 1.6, lobes=6, cut=.42, peak=.45)
        r.add(ellipse((x, H * .10), s * .16, H * .055), 9, 7, 6)
    r.add([(0, H * .95), (N, H * .95), (N, H), (0, H)], 3, 5, 3)
    out['acanthus'] = r
    # laurel bundles, with a crossed ribbon now and then; runs to the right
    H = size['laurel']; r = Relief(N, H, True); n = 36; s = N / n
    for i in range(n):
        x = i * s
        for y, a in ((.13, -.30), (.87, .30), (.33, -.14), (.67, .14), (.5, 0)):
            d = np.array([math.cos(a), math.sin(a)]) * s * 1.65
            c = np.array([x + (abs(y - .5) * -.9 * s), H * y])
            r.leaf([c, c + d * .5 + (0, a * 4), c + d], H * .108, 7, 6, 2 + 7 * (1 - abs(y - .5) * 1.6), 1.0, peak=.42)
        if i % 3 == 0:
            for y in (.25, .75):
                r.add(ellipse((x + s * .3, H * y), 4.2, 4.2), 5, 4.5, 8)
    for i in range(4):
        x = (i + .5) * N / 4
        for m in (-1, 1):
            r.add(ribbon(np.array([(x - 26 * m, -3), (x, H / 2), (x + 26 * m, H + 3)]), 15), 3.5, 4, 13)
            r.groove([(x - 26 * m - 4, -3), (x - 4, H / 2), (x + 26 * m - 4, H + 3)], 1, 1.5)
    out['laurel'] = r
    H = size['egg']; r = Relief(N, H, True); n = 20; s = N / n
    for i in range(n):
        x = (i + .5) * s
        t = np.linspace(0, math.tau, 60, endpoint=False)
        egg = lambda k: np.c_[x + s * .5 * k * np.sin(t) * (1 - .14 * np.cos(t)), H * .40 - H * .54 * k * np.cos(t)]
        r.add(egg(.86), 5, 3, 1)
        r.add(egg(.68), .1, 2, 0)
        r.add(egg(.56), 12, 13, 0)
        r.add([(x + s / 2 - 1.6, 0), (x + s / 2 + 1.6, 0), (x + s / 2 + 2, H * .62), (x + s / 2 + 5, H * .66), (x + s / 2, H * .96), (x + s / 2 - 5, H * .66), (x + s / 2 - 2, H * .62)], 7, 3, 2)
    r.add([(0, 0), (N, 0), (N, H * .09), (0, H * .09)], 4, 3, 6)
    out['egg'] = r
    H = size['bead']; r = Relief(N, H, True); n = 16; s = N / n
    for i in range(n):
        x = i * s
        r.add(ellipse((x + s * .30, H / 2), s * .25, H * .42), 13, H * .42, 0)
        for q in (.66, .86):
            r.add(ellipse((x + s * q, H / 2), s * .055, H * .40), 9, 3.4, 0)
        r.add(ellipse((x + s * .76, H / 2), s * .06, H * .22), 7, 3.4, 0)
    out['bead'] = r
    # Dutch ripple: waves cut across the wood, three courses and two smooth beads
    H = size['ripple']; r = Relief(N, H, True)
    x = np.arange(N * K) / K; y = np.arange(H * K) / K
    w = np.zeros((H * K, N * K), 'f4')
    for a, b, p, ph, hh in ((0, .30, 16, 0, 5), (.36, .66, 12.8, 2, 4.2), (.74, 1.0, 16, 1, 5)):
        q = np.clip((y / H - a) / (b - a), 0, 1)
        prof = np.sqrt(np.clip(1 - (2 * q - 1) ** 2, 0, 1)) * ((y / H >= a) & (y / H <= b))
        X, Q = np.meshgrid(x, q)
        w += prof[:, None] * (3 + hh * (.5 + .5 * np.cos((X + 3.0 * np.sin(Q * math.pi)) / p * math.tau + ph)) ** .8)
    for c in (.33, .70):
        w += 7 * np.exp(-((y / H - c) / .018) ** 2)[:, None]
    r.h[:] = w; r.mask[:] = 1
    out['ripple'] = r
    # a running vine: scrolls that turn over and under, leaves, small roses
    H = size['vine']; r = Relief(N, H, True); n = 8; s = N / n
    x = np.linspace(-20, N + 20, 900)
    r.stroke(np.c_[x, H / 2 + np.sin(x / s * math.pi) * H * .29], 6.5, 6, 1)
    for i in range(n):
        sg = 1 if i % 2 else -1
        c = np.array([(i + .5) * s, H / 2 + sg * H * .02])
        sp = spiral((0, 0), H * .32, math.pi if sg > 0 else math.pi, .95, 50, .25)
        sp[:, 1] *= sg
        r.stroke(c + sp, np.linspace(5.5, 3.5, 50), 5, 1.5)
        for a, l, wd in ((.3, .34, .10), (1.5, .30, .09), (2.7, .30, .09), (4.0, .28, .085), (5.2, .30, .09)):
            d = np.array([math.cos(a), math.sin(a) * sg]); m = np.array([-d[1], d[0]]) * sg
            b = c + d * H * .19
            r.leaf([b, b + d * H * l * .5 + m * H * .05, b + d * H * l * .75 + m * H * .16], H * wd, 7, 6, 1.5, 1.0, lobes=3, cut=.4)
        r.add(flower(c, H * .155, 6, i * .5, .3), 6, 6, 3)
        r.add(flower(c, H * .09, 6, i * .5 + .5, .3), 5, 5, 7)
        r.add(ellipse(c, H * .035, H * .035), 5, 4, 10)
    out['vine'] = r
    H = size['plain']; r = Relief(N, H, True); r.mask[:] = 1
    out['plain'] = r
    H = size['rope']; r = Relief(N, H, True); n = 44; s = N / n
    for i in range(n):
        x = i * s
        r.add(ribbon(curve([(x - s * .55, H), (x - s * .1, H * .72), (x + s * .1, H * .28), (x + s * .55, 0)], 16), s * .84), 8, s * .42, 0)
    env = np.sqrt(np.clip(1 - np.linspace(-1, 1, H * K) ** 2, 0, 1))[:, None]
    r.h *= env; r.h += 6 * env
    out['rope'] = r
    return out


def flute(o, e, l, w):
    """One hollow rib of a shell: narrow at the root, round at the rim."""
    t = np.linspace(.10, 1, 40)
    k = np.where(t < .80, .16 + .84 * (t / .80) ** 1.15, np.sqrt(np.clip(1 - ((t - .80) / .20) ** 2, 0, 1)))
    return ribbon(np.array([o + e * l * q for q in t]), np.maximum(w * k, .3))


def carvings():
    out = {}
    S = 256
    both = lambda f: [f(lambda q: np.asarray(q, 'f8')), f(lambda q: np.asarray(q, 'f8')[:, ::-1])]
    # corner: a pierced shell on the mitre, C-scrolls and leaves running along both sides. The outer corner of the frame is at (0, 0) of the tile.
    r = Relief(S, S)

    def arm(T):
        r.leaf(T([(70, 40), (130, 26), (190, 44), (246, 30)]), 19, 13, 14, 0, 1.6, lobes=8, cut=.45, peak=.35)
        r.leaf(T([(60, 62), (110, 66), (150, 92), (196, 84)]), 14, 11, 11, 0, 1.4, lobes=6, cut=.45, peak=.4)
        c = np.vstack([curve([(24, 128), (60, 138), (104, 104), (126, 62)], 30)[:-1], spiral((106, 48), 21, .5, -1.1, 40, .22)])
        r.stroke(T(c), np.linspace(9, 13, len(c)), 9, 9)
        r.add(T(ellipse((106, 48), 7.5, 7.5)), 9, 7, 14)
        r.leaf(T([(96, 96), (112, 112), (118, 134), (108, 152)]), 9, 9, 8, 3, 1.2, lobes=4)
        r.leaf(T([(118, 66), (146, 62), (166, 66), (184, 58)]), 9, 9, 8, 10, 1.2, lobes=4)
    both(arm)
    d = np.array([1, 1]) / math.sqrt(2); m = np.array([-1, 1]) / math.sqrt(2); o = np.array([112., 112.])
    for k in (4, -4, 3, -3, 2, -2, 1, -1, 0):  # the shell fans out to the corner
        a = k * .30
        e = -d * math.cos(a) + m * math.sin(a)
        l = 128 - abs(k) * 11
        r.add(flute(o, e, l * 1.03, 33), 10, 12, 7 + (4 - abs(k)) * 1.0)
        r.add(flute(o + e * l * .10, e, l * .80, 15), -5, 6, 16 + (4 - abs(k)) * 1.0)
    r.leaf([o - d * 16, o + d * 26, o + d * 62, o + d * 104], 25, 13, 14, 8, 1.6, lobes=6, cut=.42, peak=.42)
    r.add(ellipse(o - d * 8, 19, 13, -math.pi / 4), 13, 13, 15)
    out['corner'] = r
    # leafcorner: one great leaf folded over the mitre with a pair of buds
    r = Relief(S, S)

    def arm2(T):
        r.leaf(T([(60, 36), (120, 20), (180, 34), (236, 22)]), 17, 10, 12, 0, 1.4, lobes=7, cut=.4, peak=.3)
        r.leaf(T([(70, 70), (120, 62), (160, 74), (192, 60)]), 13, 9, 10, 2, 1.3, lobes=5, cut=.4)
        r.add(T(ellipse((206, 58), 11, 11)), 9, 10, 2)
    both(arm2)
    r.leaf([(206, 206), (150, 150), (84, 84), (8, 8)], 54, 17, 30, 4, 2.4, lobes=7, cut=.42, peak=.55)
    r.add(ellipse((190, 190), 17, 12, -math.pi / 4), 10, 11, 8)
    out['leafcorner'] = r
    # shell: for the middle of a side; top of the tile points away from the picture
    r = Relief(S, S)
    for sx in (-1, 1):
        T = lambda q: np.asarray(q, 'f8') * (sx, 1) + (S / 2, 0)
        r.leaf(T([(30, 190), (70, 170), (100, 190), (126, 172)]), 16, 11, 12, 0, 1.4, lobes=6, cut=.45, peak=.35)
        c = np.vstack([curve([(8, 214), (42, 214), (74, 194), (84, 162)], 30)[:-1], spiral((64, 152), 21, .5, -1.1, 40, .22)])
        r.stroke(T(c), np.linspace(9, 13, len(c)), 9, 7)
        r.add(T(ellipse((64, 152), 7.5, 7.5)), 9, 7, 12)
        r.leaf(T([(80, 150), (100, 128), (112, 104), (104, 84)]), 11, 9, 9, 3, 1.2, lobes=5)
    o = np.array([S / 2, 186.])
    for k in (4, -4, 3, -3, 2, -2, 1, -1, 0):
        a = k * .33
        e = np.array([math.sin(a), -math.cos(a)]); l = 152 - abs(k) * 13
        r.add(flute(o, e, l * 1.03, 40), 11, 14, 5 + (4 - abs(k)) * 1.0)
        r.add(flute(o + e * l * .10, e, l * .80, 18), -5.5, 7, 15 + (4 - abs(k)) * 1.0)
    r.leaf([(S / 2, 176), (S / 2, 200), (S / 2, 226), (S / 2, 252)], 22, 12, 13, 8, 1.5, lobes=5)
    r.add(ellipse((S / 2, 184), 22, 14), 13, 13, 15)
    out['shell'] = r
    # bow: a ribbon tied over an oval
    r = Relief(S, S)
    for sx in (-1, 1):
        T = lambda q: np.asarray(q, 'f8') * (sx, 1) + (S / 2, 0)
        c = curve([(10, 150), (44, 190), (60, 214), (96, 236), (120, 226)], 40)
        r.stroke(T(c), np.interp(np.linspace(0, 1, 40), [0, .3, .5, .7, 1], [16, 26, 17, 25, 12]), 8, 2)
        r.add(T(curve([(4, 140), (40, 92), (92, 76), (116, 104), (96, 140), (50, 152), (4, 148)], 60)), 13, 18, 4)
        r.add(T(curve([(22, 138), (48, 108), (84, 98), (96, 112), (80, 130), (48, 142), (22, 142)], 50)), .5, 5, 4)
        for q in ([(6, 146), (44, 120), (86, 100)], [(8, 150), (50, 146), (84, 138)]):
            r.groove(T(curve(q, 20)), 1.6, 4)
    r.add(ellipse((S / 2, 144), 17, 21), 12, 15, 14)
    out['bow'] = r
    return out


def make():
    os.makedirs(OUT, exist_ok=True)
    rng = np.random.default_rng(8)
    h = np.zeros((N, N), 'f4'); cav = np.zeros((N, N), 'f4')
    flat = np.zeros((N, N), bool)
    for n, r in strips().items():
        a, b = ROWS[n]
        q, _ = r.done()
        h[a - PAD:b + PAD] = np.pad(q, ((PAD, PAD), (0, 0)), 'edge')
        flat[a - PAD:b + PAD] = n == 'plain'
    keep = {}
    for n, r in carvings().items():
        x, y = CARVE[n]
        q, m = r.done()
        rough = cv2.GaussianBlur(q, (0, 0), 5) * (m > .5)
        keep[n + '_h'], keep[n + '_m'] = cv2.GaussianBlur(q, (0, 0), 3), m
        h[y:y + 256, x:x + 256] = q - .75 * cv2.GaussianBlur(q, (0, 0), 6)  # the big forms are modelled
    np.savez_compressed(f'{OUT}/carvings.npz', **keep)
    grain = noise(N, N, 1.2, 1.2, rng); long_ = noise(N, N, 2, 40, rng); blot = noise(N, N, 22, 30, rng)
    crack = np.abs(noise(N, N, 5, 3, rng)) < .035  # gesso crackle
    crack = cv2.GaussianBlur((crack & (blot > .1)).astype('f4'), (0, 0), .7)
    hh = h + .22 * grain + .35 * long_ * flat - .5 * crack
    low = cv2.GaussianBlur(h, (0, 0), 4) - h
    grime = np.clip(low / 3.2 + .10 + .16 * blot, 0, 1)
    high = np.clip(-low / 4 - .12 + .20 * grain + .25 * blot, 0, 1)
    gold, dirt, bole = np.array([.62, .385, .140]), np.array([.060, .034, .016]), np.array([.36, .105, .050])
    lin = gold * (1 + .10 * blot + .06 * grain)[..., None]
    lin = lin * (1 - grime[..., None] * .92) + dirt * grime[..., None] * .92
    rub = (np.clip(high * 1.3 + (blot - .75) * 1.6 * flat, 0, 1) * (grain > -.1))[..., None] * .55
    lin = lin * (1 - rub) + bole * rub
    lin *= (1 - .5 * crack)[..., None]
    lin = lin.clip(.003, 1)
    cv2.imwrite(f'{OUT}/diff.png', (lin ** (1 / 2.2) * 255).round().astype('u1')[..., ::-1])
    cv2.imwrite(f'{OUT}/nor.png', normals(hh, .75)[..., ::-1])
    ro = .27 + .38 * grime + .05 * grain + .07 * blot + .20 * rub[..., 0] + .15 * crack
    cv2.imwrite(f'{OUT}/rough.png', (ro.clip(.15, 1) * 255).round().astype('u1'))
    return h


if __name__ == '__main__':
    h = make()
    d = cv2.imread(f'{OUT}/diff.png'); n = cv2.imread(f'{OUT}/nor.png')
    l = np.clip((n[..., ::-1] / 127.5 - 1) @ (np.array([-.5, .6, .62]) / .997), 0, 1)[..., None]
    cv2.imwrite('/home/user/manor/out/art/trim_flat.jpg', np.clip(d * (.2 + 1.3 * l), 0, 255))
