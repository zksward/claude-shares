"""Pictures for the furniture, all drawn here: smoke-dark waxed oak with pores, checks and old knocks; fur; fleece; and one sheet of
embroidered cushion covers. Run once: python furniture_art.py"""
import math
import os
import sys

import cv2
import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'manor3d'))
import art_draw as ad  # noqa: E402

OUT = '/home/user/castle/art/furniture'
TEX = os.environ.get('PLACE_ASSETS', '/home/user/envwork/assets') + '/tex'
S = 1024
RECT = dict(fleurs=(0, 0, 511, 511), pome=(513, 0, 1023, 511), roses=(0, 513, 511, 1023), lozenge=(513, 513, 1023, 1023))
R = np.random.default_rng(7)


def fnoise(sx, sy, rng=R, n=S):
    """Noise that wraps, smooth over sx by sy pixels, unit spread."""
    f = np.fft.rfft2(rng.normal(size=(n, n))); y = np.fft.fftfreq(n)[:, None]; x = np.fft.rfftfreq(n)[None]
    a = np.fft.irfft2(f * np.exp(-2 * np.pi ** 2 * ((x * sx) ** 2 + (y * sy) ** 2)), (n, n))
    return (a - a.mean()) / a.std()


def norm_map(h, k):
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k; gy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) * k
    n = np.dstack([-gx, -gy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    return n * .5 + .5


def save(name, col, nor, rough):
    d = f'{OUT}/{name}'; os.makedirs(d, exist_ok=True)
    cv2.imwrite(d + '/diff.png', (np.clip(col[..., ::-1], 0, 1) * 255 + .5).astype('u1'))
    cv2.imwrite(d + '/nor.png', (np.clip(nor[..., ::-1], 0, 1) * 255 + .5).astype('u1'))
    cv2.imwrite(d + '/rough.png', (np.clip(rough, 0, 1) * 255 + .5).astype('u1'))


def wrapped(fn, img, p, *a):
    """Draw line p with copies, so that the picture tiles."""
    for dx in (-S, 0, S):
        for dy in (-S, 0, S):
            q = p + (dx, dy)
            if q[:, 0].max() < -20 or q[:, 0].min() > S + 20 or q[:, 1].max() < -20 or q[:, 1].min() > S + 20: continue
            fn(img, q, *a)


def oak():
    rd = lambda t: cv2.resize(cv2.imread(f'{TEX}/{t}/diff.jpg'), (S, S), interpolation=cv2.INTER_AREA)[..., ::-1] / 255.
    a, b = rd('oak_h'), rd('oak_wood_planks')
    hi = lambda c: (lambda g: g - ndi.gaussian_filter(g, (30, 90), mode='wrap'))(c.mean(2))
    col = a * (1 + 1.7 * hi(a) + 1.1 * hi(b))[..., None]
    broad = fnoise(260, 34); col = col * (1 + .11 * broad + .06 * fnoise(60, 40))[..., None]                 # boards age unevenly
    warm = fnoise(180, 50)[..., None]; col = col * (1 + .028 * warm * np.array([1, 0, -1.4]))
    h = .30 * fnoise(60, 1.6) + .22 * fnoise(20, .8) + .8 * fnoise(150, 18)                                    # raised grain and hand-planed hollows
    pore = np.clip(fnoise(9, .55) - 1.55, 0, 1) ; col = col * (1 - .55 * np.clip(pore * 1.6, 0, 1))[..., None]; h = h - 1.8 * pore
    crack = np.zeros((S, S), 'f4')
    for _ in range(26):                                                                                          # drying checks along the grain
        L = R.uniform(70, 420); y = R.uniform(0, S); x = np.linspace(0, L, 40) + R.uniform(0, S)
        w = np.cumsum(R.normal(0, .35, 40)); big = R.uniform(.35, 1)
        def d(im, q, big=big):
            for i in range(39):
                k = math.sin(math.pi * (i + .5) / 39) ** .7 * big
                cv2.line(im, tuple(int(v * 16) for v in q[i]), tuple(int(v * 16) for v in q[i + 1]), float(k), 2 if k > .75 else 1, cv2.LINE_AA, 4)
        wrapped(d, crack, np.c_[x, y + w])
    col = col * (1 - .80 * crack)[..., None]; h = h - 7 * crack
    dent = np.zeros((S, S), 'f4')
    for _ in range(70):                                                                                          # knocks and scratches
        c = R.uniform(0, S, 2); r = R.uniform(3, 9); g = R.uniform(0, math.pi); l = R.uniform(0, 26)
        wrapped(lambda im, q: cv2.line(im, tuple(int(v) for v in q[0]), tuple(int(v) for v in q[1]), float(R.uniform(.3, 1)), int(r), cv2.LINE_AA), dent, np.array([c, c + l * np.array([math.cos(g), math.sin(g)])]))
    dent = ndi.gaussian_filter(dent, 2.2, mode='wrap'); h = h - 3.2 * dent; col = col * (1 - .22 * dent)[..., None]
    stain = np.clip(fnoise(38, 26) - .9, 0, 1.6); col = col * (1 - .17 * stain)[..., None]
    rough = .50 + .05 * broad + .10 * np.clip(-warm[..., 0], -1, 1) * .5 + .25 * crack + .12 * pore + .06 * stain
    save('oak', col, norm_map(h, .16), rough)


def strands(count, length, wave, seed, wide=(2, 4), spread=.16, lock=60):
    """Hairs running up the picture, laid over one another, in locks that lean together."""
    r = np.random.default_rng(seed); im = np.zeros((S, S), 'f4'); depth = np.zeros((S, S), 'f4')
    la, lb, tone = fnoise(lock, lock * 1.8, r), fnoise(lock * .6, lock, r), fnoise(lock * .5, lock * 1.4, r)
    for i in range(count):
        x, y = r.uniform(0, S, 2); L = r.uniform(*length); n = 12; t = np.linspace(0, 1, n)
        ix, iy = int(x) % S, int(y) % S; a = la[iy, ix] * spread + r.normal(0, spread * .45); ph = lb[iy, ix] * 2.5
        q = np.c_[x + np.sin(a) * L * t + wave * L * np.sin(t * 7 + ph) * t * .5 + lb[iy, ix] * 14 * t ** 2, y - np.cos(a) * L * t]
        v = np.clip(.62 + .13 * tone[iy, ix] + r.normal(0, .13), .1, 1); w = int(r.integers(wide[0], wide[1] + 1)); z = i / count
        def d(img, p, v=v, w=w, z=z):
            for k in range(n - 1):
                g = v * (.42 + .58 * (k / (n - 2)) ** .8)
                ww = max(1, round(w * (1 - .7 * (k / n) ** 2)))
                a_, b_ = tuple(int(u * 16) for u in p[k]), tuple(int(u * 16) for u in p[k + 1])
                cv2.line(im, a_, b_, float(g), ww, cv2.LINE_AA, 4)
        wrapped(d, im, q)
    return im, tone


def fur():
    v, tone = strands(15000, (110, 260), .05, 3)
    h = ndi.gaussian_filter(v, .8, mode='wrap')
    k = np.clip(v, 0, 1)[..., None]
    col = np.array([.60, .55, .50]) * (k * 1.5) ** 1.25 * (1 - .03 * tone[..., None] * np.array([0, .4, 1]))
    save('fur', col, norm_map(h, 2.6), np.full((S, S), .72))


def fleece():
    v, tone = strands(16000, (60, 150), .30, 5, (2, 4), .42, 26)
    h = ndi.gaussian_filter(v, 1.0, mode='wrap'); k = np.clip(v, 0, 1)[..., None]
    col = np.array([.88, .82, .73]) * (.56 + .56 * k) * (1 - .022 * tone[..., None] * np.array([.3, .7, 1.4]))
    save('fleece', col, norm_map(h, 2.2), np.full((S, S), .85))


# ---- embroidered covers -------------------------------------------------------------------

def fleur(c, s):
    """A fleur-de-lis as polygons round c, s high."""
    mid = np.array([(0, .52), (.10, .36), (.15, .20), (.12, .06), (.055, -.06), (0, -.08), (-.055, -.06), (-.12, .06), (-.15, .20), (-.10, .36)])
    wing = np.array([(.05, -.06), (.10, .08), (.20, .22), (.33, .25), (.42, .15), (.41, .02), (.32, -.04), (.27, .02), (.32, .06), (.29, .12), (.22, .09), (.17, -.02), (.12, -.08)])
    foot = np.array([(.05, -.14), (.09, -.26), (.19, -.36), (.10, -.36), (.04, -.32), (0, -.50), (-.04, -.32), (-.10, -.36), (-.19, -.36), (-.09, -.26), (-.05, -.14)])
    bar = np.array([(-.21, -.075), (.21, -.075), (.21, -.135), (-.21, -.135)])
    sm = lambda p: ad.curve(np.vstack([p, p[:1]]), 60)
    return [np.asarray(c) + s * p for p in (sm(mid), sm(wing), sm(wing * (-1, 1)), sm(foot), bar)]


GOLD, DGOLD, LGOLD = (.60, .42, .17), (.40, .26, .09), (.78, .60, .30)


def covers():
    K = 2; N = S * K; im = np.zeros((N, N, 3), 'f4'); ht = np.zeros((N, N), 'f4'); ang = np.zeros((N, N), 'f4')

    def fill(p, c, up=1.0, a=0.0, edge=None):
        q = np.round(np.asarray(p) * K * 16).astype('i4').reshape(-1, 1, 2)
        cv2.fillPoly(im, [q], tuple(map(float, c)), cv2.LINE_AA, 4); cv2.fillPoly(ht, [q], float(up), cv2.LINE_AA, 4); cv2.fillPoly(ang, [q], float(a), 8, 4)
        if edge is not None: cv2.polylines(im, [q], True, tuple(map(float, edge)), 3, cv2.LINE_AA, 4)

    def line(p, c, w, up=1.4, closed=False):
        q = np.round(np.asarray(p) * K * 16).astype('i4').reshape(-1, 1, 2)
        cv2.polylines(im, [q], closed, tuple(map(float, c)), int(w * K), cv2.LINE_AA, 4); cv2.polylines(ht, [q], closed, float(up), int(w * K), cv2.LINE_AA, 4)
    flip = lambda ps, c: [(np.asarray(p) - c) * (1, -1) + c for p in ps]

    def ground(n, c):
        x0, y0, x1, y1 = RECT[n]; im[y0 * K:(y1 + 1) * K, x0 * K:(x1 + 1) * K] = c

    def border(n, c1, c2):
        x0, y0, x1, y1 = RECT[n]; q = lambda e: [(x0 + e, y0 + e), (x1 - e, y0 + e), (x1 - e, y1 - e), (x0 + e, y1 - e)]
        line(q(30), c1, 5, closed=True); line(q(52), c1, 5, closed=True)
        for i in range(24):
            for side in range(4):
                t = (i + .5) / 24; a, b = np.array(q(41)[side], 'f8'), np.array(q(41)[(side + 1) % 4], 'f8'); p = a + (b - a) * t; d = (b - a) / np.linalg.norm(b - a); m = np.array([-d[1], d[0]])
                fill([p - d * 6, p + m * 6, p + d * 6, p - m * 6], c2 if i % 2 else c1, 1.2)
    # gold fleurs scattered on woad blue
    ground('fleurs', (.055, .085, .20)); x0, y0, *_ = RECT['fleurs']
    for r in range(4):
        for i in range(4 if r % 2 == 0 else 3):
            c = np.array([x0 + 256 + (i - (1.5 if r % 2 == 0 else 1)) * 108, y0 + 110 + r * 98]); 
            for k, p in enumerate(flip(fleur(c, 92), c)): fill(p, GOLD if k else LGOLD, 1.3, .8 * (k == 1) - .8 * (k == 2), DGOLD)
    for r in range(3):
        for i in range(4 if r % 2 else 3): pass
    border('fleurs', GOLD, (.45, .06, .05))
    # a pomegranate in an ogee net, old gold on madder
    ground('pome', (.235, .022, .026)); x0, y0, x1, y1 = RECT['pome']; o = np.array([(x0 + x1) / 2, (y0 + y1) / 2 + 6])
    og = lambda s: np.array([(0, -1.0), (.12, -.80), (.42, -.52), (.62, -.18), (.60, .16), (.40, .46), (.14, .74), (0, 1.0)]) * s
    for s, w, c in ((205, 9, GOLD), (184, 3, LGOLD)):
        r = ad.curve(og(s), 50); line(o + r, c, w); line(o + r * (-1, 1), c, w)
    for sx in (-1, 1):                              # quarter pomegranates in the corners
        for sy in (-1, 1):
            c = o + np.array([sx * 172, sy * 168])
            for i in range(7):
                a = i * math.tau / 7; out, v = ad.leaf([c, c + 26 * np.array([math.cos(a), math.sin(a)]), c + 52 * np.array([math.cos(a + .15), math.sin(a + .15)])], 13); fill(out, GOLD, 1.2, a, DGOLD)
            fill(ad.ellipse(c, 13, 13), LGOLD, 1.5, 0, DGOLD)
    for a, L, w in ((-90, 150, 40), (-52, 128, 34), (-128, 128, 34), (-18, 104, 28), (-162, 104, 28), (18, 92, 24), (162, 92, 24), (52, 96, 24), (128, 96, 24)):
        a = math.radians(a); d = np.array([math.cos(a), math.sin(a)]); m = np.array([-d[1], d[0]]) * (1 if d[0] > 0 else -1)
        out, vv = ad.leaf([o + d * 30, o + d * L * .6 - m * 6, o + d * L + m * 8], w, 3, .4); fill(out, GOLD, 1.2, a, DGOLD); line(vv[0], DGOLD, 2, .8)
    fill(ad.ellipse(o + (0, 4), 47, 56), LGOLD, 1.5, 0, DGOLD)
    for i in range(-3, 4):
        for j in range(-3, 4):
            p = o + (0, 4) + np.array([(i + j) * 11, (i - j) * 12.5])
            if ((p - o - (0, 4)) ** 2 / (40 ** 2, 48 ** 2)).sum() < 1: fill(ad.ellipse(p, 5.5, 6.5), (.36, .035, .035), 1.9)
    border('pome', GOLD, (.055, .085, .17))
    # white roses on a green trellis of briar
    ground('roses', (.060, .115, .060)); x0, y0, x1, y1 = RECT['roses']; o = np.array([(x0 + x1) / 2, (y0 + y1) / 2])
    at = [(0, 0), (-120, -120), (120, -120), (-120, 120), (120, 120)]
    for k, p in enumerate(at):                      # stems and leaves
        for q in range(4):
            a = q * math.pi / 2 + math.pi / 4; c = o + p; e = c + 84 * np.array([math.cos(a), math.sin(a)]); m = np.array([-math.sin(a), math.cos(a)])
            if np.abs(e - o).max() > 190: continue
            line(ad.curve([c, (c + e) / 2 + m * 12, e], 20), (.32, .33, .13), 5)
            for s in (-1, 1):
                b = (c * .42 + e * .58); out, vv = ad.leaf([b, b + s * m * 20 + (e - c) * .10, b + s * m * 40 + (e - c) * .10], 13); fill(out, (.30, .36, .16), 1.1, a, (.13, .19, .07)); line(vv[0], (.15, .2, .08), 1.5, .8)
    for i in range(4):
        a = i * math.pi / 2; c = o + 122 * np.array([math.cos(a), math.sin(a)]); fill(ad.flower(c, 20, 5, a, .4), (.50, .10, .07), 1.3, 0, (.25, .03, .03)); fill(ad.ellipse(c, 6, 6), LGOLD, 1.7)
    for p in at:
        c = o + p; r = 50 if p != (0, 0) else 62
        for i in range(5): a = -math.pi / 2 + (i + .5) * math.tau / 5; out, _ = ad.leaf([c + r * .5 * np.array([math.cos(a), math.sin(a)]), c + r * .9 * np.array([math.cos(a), math.sin(a)]), c + r * 1.18 * np.array([math.cos(a), math.sin(a)])], 10); fill(out, (.30, .36, .16), 1.0, a)
        for rr, col, ed, t in ((1, (.80, .72, .57), (.42, .33, .22), 0), (.62, (.70, .59, .43), (.40, .30, .18), math.pi / 5)):
            for i in range(5):
                a = -math.pi / 2 + t + i * math.tau / 5; d = np.array([math.cos(a), math.sin(a)]); m = np.array([-d[1], d[0]]); R_ = r * rr
                q = [c + d * R_ * .12, c + d * R_ * .45 + m * R_ * .44, c + d * R_ * .86 + m * R_ * .40, c + d * R_ * .90, c + d * R_ * .86 - m * R_ * .40, c + d * R_ * .45 - m * R_ * .44, c + d * R_ * .12]; fill(ad.curve(q, 40), col, 1.35, a, ed)
        fill(ad.ellipse(c, r * .2, r * .2), GOLD, 1.8, 0, DGOLD)
    border('roses', GOLD, (.50, .10, .07))
    # counted-stitch lozenges
    x0, y0, x1, y1 = RECT['lozenge']; yy, xx = np.mgrid[0:512, 0:512]; pal = np.array([(.30, .03, .03), (.52, .37, .15), (.62, .53, .38), (.06, .09, .19), (.42, .06, .045), (.05, .10, .055)])
    q = 4; u, v = (xx // q - 64) , (yy // q - 64); d = (np.abs((u + 16) % 32 - 16) + np.abs((v + 16) % 32 - 16)); idx = np.select([d < 3, d < 6, d < 8, d < 13, d < 15, d <= 17, d < 20, d < 25], [2, 4, 1, 3, 2, 1, 2, 0], 5)
    c = pal[idx]; c = np.repeat(np.repeat(c, K, 0), K, 1); im[y0 * K:y0 * K + 1024, x0 * K:][:1022, :1022] = c[:1022, :1022]
    for a, b, c_, e in ((x0, y0, x1, y0 + 56), (x0, y1 - 56, x1, y1), (x0, y0, x0 + 56, y1), (x1 - 56, y0, x1, y1)): im[b * K:(e + 1) * K, a * K:(c_ + 1) * K] = (.30, .03, .03)
    border('lozenge', (.52, .37, .15), (.06, .09, .19))
    # threads: every filled shape is satin stitch along its own angle; the ground is a close tent stitch
    yy, xx = np.mgrid[0:N, 0:N].astype('f4'); r = np.random.default_rng(1); j = ndi.gaussian_filter(r.normal(size=(N, N)), (1, 5)); j /= j.std()
    s = np.sin((xx * np.sin(ang) + yy * np.cos(ang)) * math.tau / 5.0 + j * .9); g = np.sin((xx + yy) * math.tau / 7) * np.sin((xx - yy) * math.tau / 7)
    thread = np.where(ht > .5, s, g); im *= (1 + np.where(ht > .5, .20, .16) * thread + .05 * j)[..., None]
    big = ndi.gaussian_filter(r.normal(size=(N // 8, N // 8)), 8); big = cv2.resize(big / big.std(), (N, N)); im *= (1 + .07 * big)[..., None]                         # faded here and there
    h = ndi.gaussian_filter(ht, 2.5) * 5 + thread * .55
    im, h = (cv2.resize(a.astype('f4'), (S, S), interpolation=cv2.INTER_AREA) for a in (im, h))
    srgb = np.where(im <= .0031308, im * 12.92, 1.055 * np.clip(im, 1e-6, None) ** (1 / 2.4) - .055)
    save('covers', srgb, norm_map(h, .42), np.where(cv2.resize(ht, (S, S)) > .5, .55, .85))


if __name__ == '__main__':
    for f in sys.argv[1:] or ('oak', 'fur', 'fleece', 'covers'): globals()[f]()
    sh = np.vstack([np.hstack([cv2.imread(f'{OUT}/{n}/diff.png') for n in q]) for q in (('oak', 'fur'), ('fleece', 'covers'))])
    cv2.imwrite('/home/user/castle/out/furniture/sheets.jpg', cv2.resize(sh, (1400, 1400), interpolation=cv2.INTER_AREA))
