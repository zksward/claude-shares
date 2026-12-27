"""Weather for the giants: jets, belts and storms worked out by a small simulation, then painted with true colours.
Run: python worlds_giants.py [jupiter,saturn,uranus,neptune,exo]  Output: WORK/tex/a_<name>.png, 4096 x 2048 (uranus: 2048).

The air of a giant is a thin turning sheet. What it carries with it is its spin (vorticity); from the spin of the whole sheet follows the wind.
The map is stretched so that small shapes keep their form (Mercator) up to 76 degrees; the caps are painted apart."""
import ctypes as C
import sys
import time

import cv2
import numpy as np
from PIL import Image
from scipy import fft, ndimage

from worlds_lib import WORK, byte, fbm, lib, lin, ptr, smooth, sphere, srgb

W, H = 1536, 1024
CELL = 2 * np.pi / W
Y = (H / 2 - .5 - np.arange(H)) * CELL            # rows run from north to south
LAT = 2 * np.arctan(np.exp(Y)) - np.pi / 2
COS = np.cos(LAT)
DEG = np.degrees(LAT)
merc = lambda lat: H / 2 - .5 - np.log(np.tan(np.pi / 4 + np.radians(lat) / 2)) / CELL  # latitude to row


def weather(jets, steps, keep, storms, spots=(), fast=3.0, beta=1.9, size=14, seed=1, relax=.004):
    """jets: (latitude, wind, width in degrees); storms: (latitude, half width, share, strength, radius), spin against the planet's = positive.
    spots: (lon, lat, half length, half height in degrees, strength) held in place. Returns the last `keep` winds (half size) and the final spin."""
    r = np.random.default_rng(seed)
    top = max(abs(j[1]) for j in jets)
    u0 = sum(a / top * np.exp(-((DEG - l) / w) ** 2) for l, a, w in jets) * fast * CELL          # wind, radians per step
    spin0 = -np.gradient(u0 * COS, Y) / COS ** 2
    base = (beta * np.sin(LAT) + spin0)[:, None].astype('f4')
    kx = np.arange(W // 2 + 1)[None]
    ky = (np.arange(1, H + 1) * np.pi / (H * CELL))[:, None]
    inv = (-1 / (kx ** 2 + ky ** 2 + 1 / (size * CELL) ** 2)).astype('f4')
    damp = np.exp(-(kx ** 2 + ky ** 2) / (W / 2.2) ** 2 * .5) .astype('f4')
    c2 = (COS ** 2)[:, None].astype('f4')
    sgn = np.sign(DEG)[:, None]
    xx, yy = np.meshgrid(np.arange(W, dtype='f4'), np.arange(H, dtype='f4'))
    held = np.zeros((H, W), 'f4')
    mask = np.zeros((H, W), 'f4')
    for lon, lat, a, b, s in spots:
        q = (((xx - (lon / 360 + .5) * W + W / 2) % W - W / 2) * 360 / W / a) ** 2 + ((DEG[:, None] - lat) / b) ** 2
        held += -np.sign(lat) * s * np.exp(-q ** 2 * .8) * beta * .12
        mask = np.maximum(mask, np.exp(-q ** 3 * .3))
    noise = r.normal(0, 1, (H, W)).astype('f4')
    q = base + held + ndimage.gaussian_filter(noise, 3, mode='wrap') * .10 * beta
    us, vs = np.zeros((keep, H // 2, W // 2), 'f4'), np.zeros((keep, H // 2, W // 2), 'f4')
    share = np.array([s[2] for s in storms], 'f8')
    out = np.empty_like(q)
    u0c = (u0 / COS / CELL)[:, None].astype('f4')
    for t in range(steps + 1):
        z = c2 * (q - base)
        f = fft.dst(fft.rfft(z, axis=1, workers=4), type=2, axis=0, workers=4)
        psi = fft.irfft(fft.idst(f * inv * damp, type=2, axis=0, workers=4), n=W, axis=1, workers=4).astype('f4')
        px = (np.roll(psi, -1, 1) - np.roll(psi, 1, 1)) / (2 * CELL)
        py = -np.gradient(psi, axis=0) / CELL                        # towards the north
        k = 1 / c2 / CELL
        u = np.clip(-py * k + u0c, -9, 9).astype('f4')
        v = np.clip(-(px * k), -9, 9).astype('f4')                   # rows go south
        if t >= steps - keep and t < steps:
            i = t - (steps - keep)
            us[i], vs[i] = (cv2.resize(a, (W // 2, H // 2), interpolation=cv2.INTER_AREA) / 2 for a in (u, v))
        if t == steps:
            break
        lib.carry(ptr(q), ptr(u), ptr(v), ptr(out), W, H)
        q, out = out, q
        q += relax * (base - q) + .06 * mask * (base + held - q)
        for _ in range(r.poisson(share.sum())):                      # a cloud tower bursts and starts to turn
            lat, wide, _, s, rad = storms[r.choice(len(storms), p=share / share.sum())]
            la, x = r.normal(lat, wide * .6), r.random() * W
            y, rad = merc(np.clip(la, -74, 74)), rad * r.uniform(.6, 1.3) / np.cos(np.radians(min(abs(la), 74)))
            j0, j1 = max(0, int(y - 4 * rad)), min(H, int(y + 4 * rad) + 1)
            dx = (np.arange(W) - x + W / 2) % W - W / 2
            blob = np.exp(-(dx[None] ** 2 + (np.arange(j0, j1) - y)[:, None] ** 2) / (2 * rad * rad)).astype('f4')
            q[j0:j1] += -np.sign(la) * s * beta * .10 * blob
        if t % 200 == 0:
            print('  step', t, 'eddies', round(float(np.abs(q - base).mean()), 4), 'wind', round(float(np.abs(u).max()), 2), flush=True)
    return us, vs, (q - base - held * 0) / beta * -sgn


class Map:
    """A picture w x h whose points know where their air was some steps ago."""

    def __init__(self, w, h, us, vs, spin, ox=.5, oy=.5):
        self.w, self.h, self.us, self.vs = w, h, us, vs
        lat = 90 - (np.arange(h) + oy) / h * 180
        self.lat = np.repeat(lat[:, None], w, 1).astype('f4')
        x = (np.arange(w) + ox) / w * W - .5
        self.x = np.repeat(x[None], h, 0).astype('f4')
        self.y = np.repeat(merc(np.clip(lat, -75.9, 75.9))[:, None], w, 1).astype('f4')
        self.spin = self.see(spin)
        self.p = np.stack([(self.x - .5) / 2, (self.y - .5) / 2])
        self.age = 0

    def see(self, field):
        pad = np.concatenate([field[:, -4:], field, field[:, :4]], 1).astype('f4')
        return cv2.remap(pad, self.x + 4, self.y, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)

    def back(self, age):
        """Origins `age` steps ago: longitude (radians), latitude (degrees), and the point on a cylinder for noise."""
        n = age - self.age
        end = len(self.us) - self.age
        a, b = (np.ascontiguousarray(p, 'f4') for p in self.p)
        lib.trace(ptr(self.us[end - n:end]), ptr(self.vs[end - n:end]), n, W // 2, H // 2, C.c_long(a.size), ptr(a), ptr(b))
        self.p, self.age = np.stack([a, b]), age
        lon, y = (a * 2 + 1) * CELL, (H / 2 - .5 - (b * 2 + .5)) * CELL
        return lon, np.degrees(2 * np.arctan(np.exp(y)) - np.pi / 2), np.stack([np.cos(lon), y, np.sin(lon)], -1)


def ramp(lat, stops):
    """Colours by latitude, from (latitude, (r, g, b) as seen on a screen)."""
    s = sorted(stops)
    k = np.array([a for a, _ in s], 'f4')
    c = lin(np.array([b for _, b in s], 'f4'))
    return np.stack([np.interp(lat, k, c[:, i]) for i in range(3)], -1).astype('f4')


def caps(m, c, seed, start=66, end=76, freq=7.0, amount=.55):
    """Beyond the last jets: a calm mottled cap of curling cloud."""
    rows = np.abs(m.lat[:, 0]) > start - 3
    la, lo = np.radians(m.lat[rows]), (m.x[rows] + .5) * CELL
    turn = lo + 5.0 * np.cos(la)                                            # wound up a little round the pole
    p = np.stack([np.cos(la) * np.cos(turn), np.sin(la), np.cos(la) * np.sin(turn)], -1)
    w = np.stack([fbm(p, freq, 3, .5, seed + i) for i in (0, 10, 20)], -1)
    w2 = np.stack([fbm(p + w * .13, freq * 2.7, 3, .5, seed + i) for i in (30, 40, 50)], -1)
    q = p + w * .11 + w2 * .05
    n = .8 * fbm(q, freq * 1.6, 8, .62, seed + 60) + .9 * (fbm(q, freq * 2.4, 6, .6, seed + 70, True) / 2.4 - .55)
    lat = m.lat[rows]
    k = smooth(start, end, np.abs(lat) + 5.0 * w[..., 0] + 4 * w2[..., 0])[..., None]
    north, south = (c[np.abs(m.lat[:, 0] - s * (start + 1)).argmin()].mean(0) for s in (1, -1))
    tone = np.where((lat > 0)[..., None], north, south) * np.exp(amount * n[..., None] * np.array([.8, 1, 1.2])) * (1 - .25 * smooth(start, 90, np.abs(lat)))[..., None]
    c[rows] = c[rows] * (1 - k) + tone * k
    return c


def paint(name, w, wind, brush, seed, amount=.55, last=lambda m, c: c):
    """Four looks at every point, averaged, so that the finest threads stay clean."""
    c = sum(last(m, caps(m, brush(m).clip(.004, 1), seed, amount=amount)) for m in (Map(w, w // 2, *wind, ox, oy) for ox in (.25, .75) for oy in (.25, .75))) / 4
    keep(name, c)


def keep(name, c):
    e = np.concatenate([c[:, -8:], c, c[:, :8]], 1).astype('f4')             # threads thinner than a dot break into beads: smoothed a little along the wind
    c = cv2.GaussianBlur(e, (0, 0), sigmaX=1.5 * c.shape[1] / 4096, sigmaY=.45)[:, 8:-8]
    Image.fromarray(byte(srgb(c))).save(WORK + f'tex/a_{name}.png', compress_level=2)
    a = Image.fromarray((np.clip(srgb(c), 0, 1) * 255).astype('u1'))
    a.resize((1600, 800), Image.LANCZOS).save(WORK + f'look/{name}.jpg', quality=92)
    print(name, 'mean', c.mean((0, 1)).round(3))


def cached(name, make):
    import os
    f = WORK + name + '_wind.npz'
    if os.environ.get('REUSE') and os.path.exists(f):
        z = np.load(f)
        return z['u'], z['v'], z['s']
    u, v, s = make()
    np.savez(f, u=u, v=v, s=s)
    return u, v, s


SPOT = (-38, -22.6, 9.4, 5.9)


def jupiter():
    jets = [(23.5, 150, 2.0), (17.0, -30, 2.6), (7.2, 105, 3.0), (0, 55, 4.5), (-6.8, 125, 3.0), (-18.5, -62, 2.6), (-26.8, 45, 2.2), (-32, -18, 2), (-36, 32, 1.8), (-43, 30, 2), (-48, -8, 2), (-53, 34, 2), (-61, 30, 2.2), (-68, 24, 2),
            (30.5, -22, 2.2), (35, 24, 1.8), (39, -10, 2), (43, 22, 1.8), (48, 25, 2), (56, 22, 2.2), (64, 20, 2.2)]
    storms = [(13, 4, .5, -1.5, 4.5), (-13.5, 4, .9, -1.6, 4.5), (-15, 3, .5, 1.3, 4), (-33.5, 2, .10, 2.6, 7), (-40.5, 2, .10, 2.8, 7), (-50, 8, .5, 1.6, 4.5), (42, 8, .5, 1.6, 4.5), (52, 8, .4, -1.6, 4), (-57, 6, .4, -1.6, 4), (28, 4, .3, -1.2, 3.5), (7.5, 1.5, .12, -2.2, 8), (0, 6, .2, 1.0, 4)]
    u, v, s = cached('jupiter', lambda: weather(jets, 1500, 260, storms, [(*SPOT, 3.6)], seed=4))
    paint('jupiter', 4096, (u, v, s), jupiter_paint, 300)


def jupiter_paint(m):
    lon1, lat1, c1 = m.back(28)
    fine = fbm(c1, 26, 7, .62, 5)
    lon2, lat2, c2 = m.back(90)
    mid = fbm(c2, 9, 7, .60, 17)
    thread = fbm(c2, 14, 5, .6, 29, True) / 2.4 - .55
    lon3, lat3, c3 = m.back(250)
    big = fbm(c3, 4.0, 6, .58, 41)
    far = smooth(24, 34, np.abs(m.lat))                                    # the quieter belts away from the equator keep to their latitudes
    lat = (lat3 * .55 + lat2 * .45) * (1 - .55 * far) + m.lat * .55 * far + big * 1.1 + mid * .5
    c = ramp(lat, [(-90, (120, 116, 114)), (-70, (142, 130, 118)), (-62, (158, 138, 118)), (-57, (188, 168, 142)), (-53, (156, 128, 104)), (-49, (200, 180, 150)), (-45, (160, 138, 120)), (-41, (206, 192, 172)), (-37, (170, 146, 124)), (-34, (212, 198, 178)), (-31, (178, 146, 118)), (-28, (190, 160, 132)),
                   (-25.5, (232, 222, 206)), (-21.5, (236, 226, 208)), (-20, (176, 122, 88)), (-17, (158, 98, 66)), (-14, (186, 140, 106)), (-11.5, (196, 158, 126)), (-9, (160, 102, 70)), (-7.2, (182, 130, 94)), (-5.5, (232, 218, 192)), (-2, (240, 230, 210)), (0, (228, 208, 176)), (2.5, (240, 230, 210)), (5.5, (226, 214, 192)),
                   (7.2, (164, 120, 92)), (9.5, (140, 78, 50)), (13, (150, 88, 58)), (16, (168, 108, 74)), (18, (206, 180, 150)), (20.5, (238, 230, 214)), (23, (226, 210, 186)), (24.5, (178, 120, 82)), (27, (186, 146, 114)), (30, (214, 198, 176)), (33, (176, 146, 120)), (37, (206, 190, 168)), (41, (170, 144, 122)), (45, (196, 180, 160)),
                   (49, (168, 136, 108)), (53, (194, 172, 144)), (58, (162, 136, 114)), (64, (152, 136, 120)), (72, (134, 128, 122)), (90, (118, 116, 116))])
    belt = 1 - smooth(.10, .55, c.mean(-1))
    light = .16 + .34 * belt
    c = c * np.exp(light[..., None] * (1.25 * mid + 1.1 * fine * (.6 + belt) + .9 * thread)[..., None] * np.array([.75, 1.0, 1.3], 'f4'))
    # Fresh white cloud in the belts; blue-grey clearings along the edge of the equator's bright zone.
    white = smooth(.35, .95, big * .7 + mid * .8 + fine * .5)[..., None] * (.55 * belt)[..., None]
    c = c * (1 - white) + lin(np.array([240, 232, 218], 'f4')) * white
    blue = smooth(.05, .7, -big * .9 - mid * .5 + .15) * np.exp(-((lat2 - 6.6) / 2.0) ** 2)
    c = c * (1 - .72 * blue[..., None]) + lin(np.array([112, 122, 140], 'f4')) * .72 * blue[..., None]
    # Ovals: high white storms turning against the planet, brown barges turning with it.
    s = cv2.GaussianBlur(m.spin, (0, 0), 3)
    away = np.abs(m.lat) > 24
    k = (smooth(.075, .17, s) * away * .75)[..., None]
    c = c * (1 - k) + lin(np.array([238, 230, 218], 'f4')) * k * (1 + .2 * fine[..., None])
    k = (smooth(.09, .2, -s) * (np.abs(m.lat) > 9) * .40)[..., None]
    c = c * (1 - k) + lin(np.array([112, 66, 44], 'f4')) * k
    # The great red spot: salmon to brick, wound up like a skein, with a pale collar.
    dx, dy = (((m.x + .5) * 360 / W - 180 - SPOT[0]) + 540) % 360 - 180, m.lat - SPOT[1]
    e = np.hypot(dx / SPOT[2], dy / SPOT[3])
    near = e < 2.2
    ex, ey, el = dx[near] / SPOT[2], dy[near] / SPOT[3], e[near]
    turn = np.arctan2(ey, ex) + 5.5 * el
    q = np.stack([el * np.cos(turn) * 1.5, el * np.sin(turn) * 1.5, el * 5.0], -1)
    q = q + .22 * np.stack([fbm(q, 1.6, 4, .55, 80 + i) for i in (0, 9, 18)], -1)
    skein = fbm(q, 1.7, 7, .62, 71) + .7 * (fbm(q, 2.6, 5, .6, 75, True) / 2.4 - .55)
    el = el + .045 * skein
    c0 = c[near]
    k = (np.exp(-((el - 1.20) / .15) ** 2) * .8)[:, None]
    c0 = c0 * (1 - k) + lin(np.array([238, 226, 208], 'f4')) * k
    red = lin(np.array([200, 104, 68], 'f4')) * np.exp(skein[:, None] * np.array([.42, .75, .95])) * (1 - .28 * np.exp(-((el - .86) / .10) ** 2) + .16 * np.exp(-(el / .4) ** 2))[:, None]
    k = smooth(1.06, .93, el)[:, None]
    c[near] = c0 * (1 - k) + red * k
    return c


def saturn():
    jets = [(0, 420, 13), (-38, 90, 3), (-49, 100, 3), (-60, 90, 3), (-70, 90, 3), (-30, -10, 3), (33, 20, 3), (40, 110, 3), (47, 0, 2), (54, 90, 3), (62, 100, 3), (70, 70, 2.5)]
    storms = [(-40, 5, .5, 1.6, 4), (38, 5, .5, 1.6, 4), (50, 8, .5, -1.5, 4), (-55, 8, .6, 1.5, 4), (15, 8, .3, 1.2, 4), (-15, 8, .3, 1.2, 4), (62, 6, .3, 1.5, 4)]
    wind = cached('saturn', lambda: weather(jets, 1000, 240, storms, fast=3.6, seed=11))

    def brush(m):
        _, lat1, c1 = m.back(30)
        fine = fbm(c1 * (1, 1.6, 1), 22, 6, .6, 5)
        _, lat2, c2 = m.back(110)
        mid = fbm(c2 * (1, 2.2, 1), 6, 7, .58, 17)
        _, lat3, c3 = m.back(230)
        big = fbm(c3, 3.0, 6, .55, 41)
        lat = m.lat * .45 + lat2 * .3 + lat3 * .25 + big * .9 + mid * .5
        c = ramp(lat, [(-90, (150, 138, 112)), (-74, (168, 152, 120)), (-64, (190, 170, 130)), (-60, (176, 154, 116)), (-54, (204, 182, 138)), (-49, (188, 162, 118)), (-43, (214, 190, 144)), (-38, (196, 166, 120)), (-33, (222, 198, 152)), (-27, (206, 176, 128)), (-21, (224, 198, 150)), (-16, (212, 180, 130)), (-10, (236, 212, 164)), (-5, (244, 224, 180)), (0, (238, 214, 166)),
                       (5, (246, 228, 186)), (10, (236, 212, 164)), (15, (214, 184, 134)), (20, (228, 202, 154)), (26, (206, 178, 130)), (31, (222, 198, 150)), (36, (194, 168, 124)), (41, (212, 190, 146)), (46, (186, 166, 128)), (52, (200, 182, 142)), (58, (178, 164, 132)), (66, (170, 160, 134)), (74, (150, 148, 132)), (78, (120, 128, 126)), (90, (104, 112, 116))])
        # Hundreds of thin bands, the mark of this planet.
        y = m.lat * .8 + lat * .2
        y = np.stack([y * .11, y * 0 + 3.3, y * 0], -1)
        c = c * np.exp((.26 * fbm(y, 3.0, 6, .72, 91) + .16 * mid + .09 * fine + .08 * big)[..., None] * np.array([.8, 1, 1.35], 'f4'))
        c = c * np.array([1.05, .955, .97], 'f4')
        s = (smooth(.05, .14, cv2.GaussianBlur(m.spin, (0, 0), 3)) * .3 * (np.abs(m.lat) > 25))[..., None]
        c = c * (1 - s) + lin(np.array([244, 230, 198], 'f4')) * s
        return c

    def hexagon(m, c):  # the six-sided jet round the north pole
        lo = (m.x + .5) * CELL
        ring = 90 - m.lat
        side = ring * np.cos((lo % (np.pi / 3)) - np.pi / 6) / np.cos(np.pi / 6 * .4)
        return c * (1 - .24 * smooth(13.6, 12.4, side) - .16 * np.exp(-((side - 13.2) / .5) ** 2) - .3 * smooth(3.4, 1.6, ring))[..., None]
    paint('saturn', 4096, wind, brush, 400, .22, hexagon)


def neptune():
    jets = [(0, -300, 24), (-70, 200, 12), (70, 200, 12), (-45, 60, 6), (45, 60, 6)]
    storms = [(-42, 8, .35, 1.8, 6), (35, 10, .35, 1.8, 6), (-60, 8, .4, 1.5, 5), (10, 14, .3, 1.2, 6)]
    spot = (30, -21, 9, 5.5)
    wind = cached('neptune', lambda: weather(jets, 900, 240, storms, [(*spot, 3.0)], fast=2.6, seed=21))

    def brush(m):
        _, _, c1 = m.back(60)
        fine = fbm(c1 * (1, 2.2, 1), 12, 7, .6, 5)
        wisps = fbm(c1 * (1, 3.0, 1), 8, 7, .62, 9, True) / 2.5
        _, lat2, c2 = m.back(200)
        big = fbm(c2, 3.0, 7, .58, 17)
        lat = m.lat * .5 + lat2 * .5 + 3 * big
        c = ramp(lat, [(-90, (70, 118, 190)), (-72, (58, 104, 184)), (-60, (74, 130, 204)), (-48, (52, 100, 186)), (-35, (76, 138, 212)), (-22, (58, 112, 196)), (-8, (84, 148, 218)), (8, (70, 132, 210)), (22, (88, 152, 220)), (36, (60, 114, 196)), (50, (78, 136, 208)), (65, (56, 104, 184)), (90, (62, 108, 180))])
        c = c * np.exp((.42 * big + .20 * fine)[..., None] * np.array([1.3, 1.0, .6], 'f4'))
        dx = (((m.x + .5) * 360 / W - 180 - spot[0]) + 540) % 360 - 180
        e = np.hypot(dx / spot[2], (m.lat - spot[1]) / spot[3]) + .10 * big + .05 * fine
        k = (smooth(1.12, .72, e) * .62)[..., None]
        c = c * (1 - k) + lin(np.array([28, 58, 130], 'f4')) * k
        # White cirrus of frozen methane, drawn out along the winds; brightest under the dark spot.
        where = .95 * np.exp(-((m.lat + 28.5) / 2.0) ** 2) * np.exp(-(dx / 14) ** 2) + .55 * smooth(.25, .75, fbm(c2, 1.5, 4, .5, 33) + .25) * (np.exp(-((m.lat + 44) / 6) ** 2) + np.exp(-((m.lat - 30) / 7) ** 2) + .6 * np.exp(-((m.lat + 8) / 4) ** 2))
        k = np.clip(smooth(.52, 1.0, wisps + .35 * where) * where * 1.25, 0, .92)[..., None]
        return c * (1 - k) + lin(np.array([236, 244, 252], 'f4')) * k
    paint('neptune', 2048, wind, brush, 500)


def uranus():
    """Almost bare: a pale sea-green ball with a brighter polar hood and the faintest bands."""
    p = sphere(2048, 1024)
    lat = np.degrees(np.arcsin(p[..., 1]))
    n = fbm(p * (1, 5, 1), 2.2, 6, .55, 3)
    lat = lat + 2.5 * n
    c = ramp(lat, [(-90, (150, 204, 214)), (-50, (146, 202, 214)), (-20, (156, 212, 222)), (0, (150, 208, 220)), (20, (160, 214, 222)), (38, (168, 220, 226)), (46, (196, 232, 234)), (70, (212, 238, 238)), (90, (218, 240, 240))])
    y = np.stack([lat * .07, lat * 0 + 1.3, lat * 0], -1)
    c = c * np.exp((.05 * fbm(y, 3, 5, .7, 7) + .035 * n)[..., None] * np.array([1.4, 1, .8], 'f4'))
    for lo, la, a, b, s in ((40, 33, 5, .8, .5), (-70, 28, 7, .7, .35), (120, 40, 4, .7, .4)):
        q = np.hypot((((np.arange(2048) + .5) / 2048 * 360 - 180 - lo + 540) % 360 - 180)[None] / a, (lat - la) / b) + .8 * fbm(p, 14, 4, .6, 12)
        k = (smooth(1.2, .2, q) * s)[..., None]
        c = c * (1 - k) + .95 * k
    keep('uranus', c)


def exo():
    """A world of our own: violet and gold, with pearl-white storms."""
    jets = [(0, 190, 5), (12, -110, 4), (24, 150, 3.6), (36, -80, 3.6), (47, 110, 3.6), (58, -50, 3.5), (68, 60, 3.5), (-12, -120, 4), (-25, 160, 3.8), (-37, -90, 3.6), (-48, 110, 3.6), (-59, -50, 3.5), (-69, 60, 3.5)]
    storms = [(18, 5, .8, -1.8, 6), (-19, 5, .8, 1.8, 6), (-31, 4, .3, 2.6, 8), (41, 5, .6, 1.8, 6), (-53, 7, .6, 1.8, 6), (0, 5, .3, 1.4, 6), (56, 6, .5, -1.6, 5)]
    spot = (55, 30, 9.5, 5.5)
    wind = cached('exo', lambda: weather(jets, 1300, 260, storms, [(*spot, 3.2)], fast=2.8, seed=35))

    def brush(m):
        _, _, c1 = m.back(28)
        fine = fbm(c1, 24, 7, .62, 5)
        _, lat2, c2 = m.back(100)
        mid, thread = fbm(c2, 8, 7, .60, 17), fbm(c2, 12, 5, .6, 29, True) / 2.4 - .55
        _, lat3, c3 = m.back(250)
        big = fbm(c3, 3.6, 6, .58, 41)
        lat = lat3 * .45 + lat2 * .35 + m.lat * .2 + 1.6 * big + .5 * mid
        v, i, g, p, r = (84, 58, 122), (54, 40, 92), (222, 172, 98), (242, 220, 186), (158, 94, 126)
        c = ramp(lat, [(-90, (66, 56, 104)), (-66, (92, 74, 132)), (-60, (184, 142, 118)), (-55, i), (-49, v), (-44, g), (-39, p), (-35, r), (-30, v), (-25, i), (-20, r), (-16, g), (-11, p), (-6, (232, 190, 122)), (-2, (206, 146, 92)), (2, (238, 204, 146)), (7, p), (11, g), (15, r), (20, v), (25, i), (31, (122, 82, 148)), (35, r), (39, p), (44, g), (49, v), (55, i), (61, (170, 122, 124)), (67, (92, 74, 132)), (90, (62, 54, 104))])
        c = c * np.exp((.52 * mid + .42 * fine + .34 * thread)[..., None] * np.array([.95, 1.05, .8], 'f4'))
        s = cv2.GaussianBlur(m.spin, (0, 0), 3)
        k = (smooth(.09, .20, np.abs(s)) * (np.abs(m.lat) > 9) * .6)[..., None]
        c = c * (1 - k) + lin(np.array([244, 226, 206], 'f4')) * k * (1 + .25 * fine[..., None])
        dx = (((m.x + .5) * 360 / W - 180 - spot[0]) + 540) % 360 - 180
        e = np.hypot(dx / spot[2], (m.lat - spot[1]) / spot[3]) + .12 * mid
        k = (np.exp(-((e - 1.1) / .16) ** 2) * .8)[..., None]
        c = c * (1 - k) + lin(np.array([250, 226, 176], 'f4')) * k
        k = (smooth(1.0, .75, e) * .8)[..., None]
        return c * (1 - k) + lin(np.array([92, 44, 104], 'f4')) * np.exp((.8 * mid + .6 * thread)[..., None]) * k
    paint('exo', 4096, wind, brush, 600)


def venus():
    """The cloud deck as ultraviolet eyes see it: pale cream, swept into great sideways chevrons."""
    jets = [(0, -100, 48), (55, -60, 12), (-55, -60, 12)]
    storms = [(0, 18, .25, .8, 7), (0, 35, .25, -.8, 6)]
    wind = cached('venus', lambda: weather(jets, 700, 240, storms, fast=2.4, seed=51))

    def brush(m):
        lon1, lat1, c1 = m.back(50)
        fine = fbm(c1 * (1, 1.5, 1), 14, 7, .6, 5)
        lon2, lat2, _ = m.back(110)
        sweep = lon2 + np.radians(np.abs(lat2) ** 1.25) * 1.15
        y = np.radians(lat2)
        q = np.stack([np.cos(sweep) * .75, y * 3.4, np.sin(sweep) * .75], -1)
        q2 = q + np.array([.22, .30, .22], 'f4') * np.stack([fbm(q, 1.6, 4, .55, 60 + i) for i in (0, 9, 18)], -1)
        big, thread = fbm(q2, 1.7, 8, .6, 41), fbm(q2, 3.0, 6, .6, 47, True) / 2.4 - .55
        t = big * 1.0 + .45 * thread + .25 * fine + .25 * smooth(50, 72, np.abs(m.lat))
        c = ramp(t, [(-.9, (148, 104, 62)), (-.35, (194, 152, 100)), (0, (222, 190, 140)), (.35, (240, 218, 176)), (.9, (252, 242, 216))])
        return c
    paint('venus', 2048, wind, brush, 700)


GIANTS = dict(jupiter=jupiter, saturn=saturn, neptune=neptune, exo=exo, venus=venus, uranus=uranus)
if __name__ == '__main__':
    for n in (sys.argv[1] if len(sys.argv) > 1 else ','.join(GIANTS)).split(','):
        t = time.time()
        GIANTS[n]()
        print(n, round(time.time() - t), 's', flush=True)
