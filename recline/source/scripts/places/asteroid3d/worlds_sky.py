"""The backdrops: six pictures of deep space all round, painted by marching through clouds of gas and dust, and the real stars.
Run: python worlds_sky.py [look,look|stars] [size]. Output: sky/<look>.webp, six cube faces as 3 x 2 tiles with edges of 8; sky/stars.bin."""
import csv
import ctypes as C
import os
import sys

import cv2
import numpy as np
from PIL import Image

from worlds_lib import DL, F, OUT, WORK, byte, fbm, lib, ptr, smooth

unit = lambda v: np.asarray(v, 'f8') / np.linalg.norm(v)
at = lambda az, el, r=1.0: np.array([np.sin(np.radians(az)) * np.cos(np.radians(el)), np.sin(np.radians(el)), -np.cos(np.radians(az)) * np.cos(np.radians(el))]) * r  # azimuth from straight ahead to the right
SUN = np.array([.788, .545, -.287])

# The galaxy's heart hangs ahead and a little left; its band climbs from the right horizon over the camp to the upper left.
HEART = unit(at(-16, 17))
_side = unit(np.cross(HEART, [0, 1, 0]))
_up = np.cross(_side, HEART)
NORTH = unit(_up * np.cos(np.radians(52)) + _side * np.sin(np.radians(52)))
GAL = np.stack([HEART, np.cross(NORTH, HEART), NORTH])  # room to galactic
EQ2GAL = np.array([[-.0548755604, -.8734370902, -.4838350155], [.4941094279, -.4448296300, .7469822445], [-.8676661490, -.1980763734, .4559837762]])
TURN = GAL.T @ EQ2GAL  # catalogue to room


class Neb(C.Structure):
    _fields_ = [(k, F) for k in 'freq warp contrast thresh top ridge finger near far reach kr kg kb fine'.split()] + [(k, F * 3) for k in ('c3', 'ca', 'cs', 'cd')] + [(k, F) for k in ('u0', 'u1', 'amb', 'haze')] + \
        [('nstar', C.c_int), ('nblob', C.c_int), ('star', (F * 5) * 6), ('blob', (F * 5) * 24), ('seed', C.c_uint32)]


def nebula(size, steps, grid, stars, blobs, seed, **k):
    n = Neb(nstar=len(stars), nblob=len(blobs), seed=seed)
    for a, v in k.items():
        setattr(n, a, (F * 3)(*v) if isinstance(v, (tuple, list)) else v)
    for i, (p, power, fall) in enumerate(stars):
        n.star[i][:] = [*p, power, fall]
    for i, (p, r, w) in enumerate(blobs):
        n.blob[i][:] = [*p, r, w]
    out = np.zeros((6, size, size, 4), 'f4')
    lib.nebula(C.byref(n), size, steps, grid, ptr(out))
    return out


def directions(size):
    v, u = np.meshgrid((np.arange(size) + .5) * 2 / size - 1, (np.arange(size) + .5) * 2 / size - 1, indexing='ij')
    o = np.ones_like(u)
    d = np.stack([np.stack(f, -1) for f in ((o, -v, -u), (-o, -v, u), (u, o, v), (u, -o, -v), (u, -v, o), (-u, -v, -o))]).astype('f4')
    return d / np.linalg.norm(d, axis=-1, keepdims=True)


def dust_of_stars(density, seed, per, scale, tint=.5, alpha=1.35):
    """Countless faint stars: `density` (6, n, n) says where there are many. Returns light to add."""
    r = np.random.default_rng(seed)
    n = density.shape[1]
    out = np.zeros(density.shape + (3,), 'f4')
    p = density.ravel().astype('f8')
    p /= p.sum()
    total = int(per * 1e6)
    where = np.searchsorted(np.cumsum(p), r.random(total)).clip(0, p.size - 1)
    flux = np.minimum((1 - r.random(total)) ** (-1 / alpha), 60).astype('f4') * scale
    heat = r.normal(0, 1, total)[:, None] * tint
    col = np.clip(1 + heat * np.array([.38, .04, -.42]), .15, 2).astype('f4')
    flat = out.reshape(-1, 3)
    for c in range(3):
        flat[:, c] = np.bincount(where, flux * col[:, c], p.size)
    return np.stack([cv2.GaussianBlur(f, (0, 0), .62) for f in out])


def fit(c, white, gamma=1.0):
    """Long exposure: brightness rolled off by eye while the hue is kept."""
    l = (c @ np.array([.3, .5, .2], 'f4'))[..., None] / white
    k = (1 - np.exp(-l ** gamma)) / np.maximum(l, 1e-6)
    c = c / white * k
    return c


def satur(c, s):
    l = (c @ np.array([.3, .5, .2], 'f4'))[..., None]
    return np.clip(l + (c - l) * s, 0, None)


def deep(size):
    def march():
        out = np.zeros((6, size, size, 4), 'f4')
        lib.galaxy(ptr(GAL.astype('f4').ravel()), size, 150, ptr(out), C.c_uint32(77))
        return out
    out = kept('deep', size, march)
    c, t = out[..., :3], out[..., 3]
    l = (c @ np.array([.3, .5, .2], 'f4'))[..., None]
    c = satur(fit(c * l / (l + 1.6), 11.0, 1.2), 1.5) * .62
    l = c @ np.array([.3, .5, .2], 'f4')
    return c * .9 + dust_of_stars(l * (.2 + t) + .002, 3, 1.6, .012 * (size / 1536) ** 2) + np.array([.0010, .0012, .0022], 'f4')


def kept(name, size, make):
    """The long march is kept, so that colours can be tried without waiting for it again (REUSE=1)."""
    f = f'{WORK}{name}_{size}.npy'
    if os.environ.get('REUSE') and os.path.exists(f):
        return np.load(f)
    out = make()
    np.save(f, out)
    return out


STEPS, GRID = int(os.environ.get('STEPS', 84)), int(os.environ.get('GRID', 128))


def seen(c, d):
    """What the cube shows in directions d."""
    n = c.shape[1]
    a = np.abs(d)
    ax = a.argmax(-1)
    m = np.take_along_axis(a, ax[..., None], -1)[..., 0]
    s = np.take_along_axis(d, ax[..., None], -1)[..., 0] > 0
    dx, dy, dz = d[..., 0], d[..., 1], d[..., 2]
    face = ax * 2 + (~s)
    u = np.choose(face, [-dz, dz, dx, dx, dx, -dx]) / m
    v = np.choose(face, [-dy, -dy, dz, -dz, -dy, -dy]) / m
    px, py = ((u + 1) * n / 2 - .5).astype('f4'), ((v + 1) * n / 2 - .5).astype('f4')
    out = np.zeros(d.shape[:2] + c.shape[3:], 'f4')
    for k in range(6):
        q = cv2.remap(c[k].astype('f4'), px, py, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        out[face == k] = q[face == k]
    return out


def clearer(c, steps=((.10, .45), (.025, .35))):
    """Brings out depth the way photographers do: every place is weighed against the light round it, near and far. Each face is looked at with its surroundings, so no seams show."""
    l = (c @ np.array([.3, .5, .2], 'f4')).clip(1e-5)
    low = np.stack([cv2.resize(f, (256, 256), interpolation=cv2.INTER_AREA) for f in l])
    gain = np.zeros_like(l)
    for wide, much in steps:
        n = 384                                                                 # one face and a quarter of its width on each side
        t = (np.arange(n) + .5) / n * 3 - 1.5
        v, u = np.meshgrid(t, t, indexing='ij')
        o = np.ones_like(u)
        for k, d in enumerate(((o, -v, -u), (-o, -v, u), (u, o, v), (u, -o, -v), (u, -v, o), (-u, -v, -o))):
            b = cv2.GaussianBlur(np.log(seen(low, np.stack(d, -1))), (0, 0), wide * n / 1.5)[64:320, 64:320]
            gain[k] += much * (np.log(l[k]) - cv2.resize(b, l.shape[1:], interpolation=cv2.INTER_CUBIC))
    return c * np.exp(np.clip(gain, -2.5, 1.2))[..., None]


def gas(name, size, white, gamma, sat, gain, seed, stars_per=.6, floor=(.001, .0012, .002), grade=(1, 1, 1), **k):
    n = min(size, 1024)
    out = kept(name, n, lambda: nebula(n, STEPS, GRID, seed=seed, **k))
    if n < size:
        out = np.stack([cv2.resize(f, (size, size), interpolation=cv2.INTER_CUBIC) for f in out]).clip(0)
    c, t = out[..., :3], out[..., 3]
    l = c @ np.array([.3, .5, .2], 'f4')
    print(name, 'light', np.percentile(l, [1, 20, 50, 80, 95, 99, 99.9]).round(3), 'clear', np.percentile(t, [5, 50, 95]).round(3))
    c = satur(fit(clearer(c * np.array(grade, 'f4')), white, gamma), sat) * gain
    return c + dust_of_stars(t ** 1.5 * .02 + .0008, seed, stars_per, .013 * (size / 1536) ** 2) + np.array(floor, 'f4')


def rose(size):
    return gas('rose', size, 4.0, 1.45, 1.15, .8, 5, grade=(1.05, .98, .78), freq=1.7, warp=.42, contrast=8.0, thresh=.40, top=.42, ridge=.42, finger=.62, near=.45, far=2.9, reach=.02, kr=1.6, kg=2.2, kb=2.7, fine=1.5,
               c3=(1.0, .82, .70), ca=(1.35, .40, .62), cs=(1.45, .74, .20), cd=(.50, .40, .85), u0=.7, u1=7.0, amb=.008, haze=.010,
               stars=[(at(12, 27, 1.45), 1.5, .015), (at(-62, 24, 1.7), .9, .02), (at(150, 30, 1.6), .8, .02)],
               blobs=[(at(12, 27, 1.35), .50, -.7), (at(4, 2, 1.3), .45, .45), (at(30, 5, 1.4), .40, .40), (at(-30, 12, 1.6), .5, .30), (at(80, 50, 1.6), .7, -.7), (at(-120, 45, 1.6), .8, -.6), (at(180, -20, 1.6), .8, .2)])


def teal(size):
    bank = [(at(a, e, 1.3), .55, w) for a, e, w in ((0, -8, .5), (55, -4, .45), (110, -10, .5), (165, -4, .45), (-140, -8, .5), (-90, -2, .5), (-42, 4, .5))]
    return gas('teal', size, 3.0, 1.45, 1.05, .66, 23, freq=1.45, warp=.55, contrast=7.0, thresh=.52, top=.42, ridge=.40, finger=.80, near=.55, far=2.9, reach=.03, kr=1.7, kg=1.3, kb=1.15, fine=1.0,
               c3=(.50, 1.05, .98), ca=(.16, .74, .86), cs=(.16, .40, .80), cd=(.42, .62, .95), u0=.6, u1=6.0, amb=.016, haze=.012,
               stars=[(at(-24, 21, 1.5), 1.2, .03), (at(66, 12, 1.6), 1.0, .03), (at(170, 22, 1.6), 1.0, .03)], blobs=bank + [(at(20, 60, 1.6), .8, -.35), (at(-24, 21, 1.4), .35, -.4)])


STORM = dict(freq=1.9, warp=.30, contrast=9.0, thresh=.40, top=.34, ridge=.20, finger=.95, near=.62, far=2.7, reach=.03, kr=2.6, kg=2.7, kb=2.3)
HEADS = [(at(-20, 10, 1.3), .5, .4), (at(25, 24, 1.5), .5, .35), (at(70, 8, 1.4), .5, .35), (at(-80, 22, 1.5), .6, .35), (at(150, 15, 1.5), .7, .3), (at(-10, 52, 1.4), .45, -.6), (at(100, 55, 1.5), .5, -.4)]


def storm(size):
    n = min(size, 768)
    lit = kept('storm_flash', n, lambda: nebula(n, STEPS, GRID, seed=41, fine=.9, c3=(1, 1, 1), ca=(1, 1, 1), cs=(1, 1, 1), cd=(0, 0, 0), u0=1., u1=2., amb=0, haze=.003, blobs=HEADS,
                                                stars=[(at(a, e, r), .5, .02) for a, e, r in ((-34, 14, 1.4), (20, 20, 1.5), (74, 14, 1.45), (-90, 24, 1.5), (140, 18, 1.5), (-150, 25, 1.5))], **STORM))
    l = lit[..., 1] / np.percentile(lit[..., 1], 99.5)
    tiles(byte(np.sqrt(np.clip(1 - np.exp(-1.6 * l), 0, 1)))).save(OUT + 'flash.webp', quality=80, method=6)
    return gas('storm', size, 2.0, 1.5, 1.1, .40, 41, stars_per=.35, fine=1.5, c3=(1.15, .85, 1.25), ca=(.70, .38, 1.15), cs=(.24, .27, .95), cd=(.26, .34, .85), u0=1.2, u1=9.0, amb=.020, haze=.004, blobs=HEADS,
               stars=[(at(6, 46, 1.25), .8, .03), (at(110, 50, 1.4), .7, .03), (at(-130, 40, 1.5), .7, .03)], **STORM)


def gold(size):
    d = directions(size)
    c = gas('gold', size, 3.6, 1.5, 1.2, .72, 67, stars_per=.35, freq=1.5, warp=.35, contrast=6.0, thresh=.56, top=.42, ridge=.5, finger=.40, near=.5, far=2.9, reach=.03, kr=.9, kg=1.4, kb=2.2, fine=1.2,
            c3=(1.1, .88, .52), ca=(1.2, .68, .30), cs=(1.1, .48, .20), cd=(.62, .44, .36), u0=.6, u1=6.0, amb=.004, haze=.004,
            stars=[(SUN * 1.75, 3.2, .03), (at(-70, 10, 1.8), .8, .04)], blobs=[(SUN * 1.6, .75, -.35), (at(-10, 8, 1.4), .5, .3), (at(-90, 20, 1.6), .7, .2), (at(180, 40, 1.6), .9, -.4)])
    away = np.arccos(np.clip(d @ SUN.astype('f4'), -1, 1))
    lean = d @ unit(np.cross(SUN, [.2, .75, .55])).astype('f4')                 # dust along the paths of the planets, lit by the sun
    glow = np.exp(-(lean / (.10 + .16 * away)) ** 2) * np.exp(-away * 1.25) * .34 + np.exp(-away * 2.2) * .12
    return c + glow[..., None] * np.array([1.0, .70, .36], 'f4') + np.array([.006, .0036, .002], 'f4')


def ice(size):
    d = directions(size)
    raw = np.load(WORK + 'deep_1536.npy')[..., :4]
    if size != 1536:
        raw = np.stack([cv2.resize(f, (size, size), interpolation=cv2.INTER_AREA) for f in raw])
    l = (raw[..., :3] @ np.array([.2, .4, .4], 'f4'))
    band = fit(np.repeat((l * l / (l + 1.2))[..., None], 3, -1), 11.0, 1.45) * np.array([.42, .66, .95], 'f4') * .42
    # The veil: curtains hanging along a wandering line, their folds seen edge on.
    p = d
    wander = np.stack([fbm(p, 1.1, 4, .5, s) for s in (1, 2, 3)], -1)
    q = (p + wander * .45) * np.array([1, .16, 1], 'f4')
    fold = fbm(q, 2.2, 5, .55, 11, True) / 2.2
    rays = fbm((p + wander * .25) * np.array([1, .05, 1], 'f4'), 14, 4, .6, 17) * .5 + .5
    el = d[..., 1] + wander[..., 0] * .22
    height = smooth(-.12, .10, el) * smooth(1.0, .18, el)
    veil = np.clip(fold - .34, 0, 1) ** 1.6 * height * (.45 + .9 * rays) * (.35 + .65 * smooth(-.4, .7, -d[..., 2] + .3 * d[..., 0]))
    hue = smooth(.0, .55, el)[..., None]
    c = band + veil[..., None] * (np.array([.30, .95, .90], 'f4') * (1 - hue) + np.array([.45, .60, 1.15], 'f4') * hue) * .5
    base = np.array([.0022, .0042, .0085], 'f4') * (.6 + .9 * smooth(.6, -.3, d[..., 1]))[..., None] * (1 + .25 * wander[..., 1:2])
    return c + base + dust_of_stars(raw[..., 3] * .02 + l * .01, 9, 1.8, .006 * (size / 1536) ** 2, tint=.25) * np.array([.85, .97, 1.15], 'f4')


LOOKS = dict(deep=deep, rose=rose, teal=teal, storm=storm, gold=gold, ice=ice)


def tiles(a):
    """Six faces in one picture, each with 8 more dots all round, so that compression can't smear one into the next."""
    a = np.pad(a, [(0, 0), (8, 8), (8, 8)] + [(0, 0)] * (a.ndim - 3), 'edge')
    return Image.fromarray(np.concatenate([np.concatenate(list(a[:3]), 1), np.concatenate(list(a[3:]), 1)], 0))


def save(look, c, size):
    """Stored as a square root, so that the dark parts keep their steps."""
    np.save(WORK + f'{look}_lin.npy', c.astype('f2'))
    a = byte(np.sqrt(np.clip(c, 0, 1)))
    tiles(a).save(OUT + look + '.webp', quality=82, method=6)
    look_at(look, c)


def look_at(look, c, w=1400, views=((0, 12), (55, 15), (-60, 20), (0, 65), (180, 10), (120, 10)), fov=80):
    """A contact sheet of the views from the fire, for judging."""
    W, H = w // 2, w // 3
    views_ = []
    for az, el in views:
        f = np.tan(np.radians(fov / 2))
        x, y = np.meshgrid((np.arange(W) + .5) / W * 2 - 1, 1 - (np.arange(H) + .5) / H * 2)
        fw, right = at(az, el), at(az + 90, 0)
        up = np.cross(right, fw)
        d = fw + x[..., None] * f * right + y[..., None] * f * H / W * up
        im = seen(c, d)
        views_.append(im)
    sheet = np.concatenate([np.concatenate(views_[i:i + 2], 1) for i in range(0, len(views_), 2)], 0)
    Image.fromarray((np.clip(sheet, 0, 1) ** (1 / 2.2) * 255).astype('u1')).save(WORK + f'look/sky_{look}.jpg', quality=90)


def stars():
    """The HYG catalogue (CC BY-SA 4.0, astronexus): direction, brightness and colour of every star the eye could see, and a few more. 8 bytes each."""
    rows = []
    for q in csv.DictReader(open(DL + 'hyg.csv')):
        m = float(q['mag'])
        if -2 < m < 7.6:
            rows.append((float(q['rarad']), float(q['decrad']), m, float(q['ci'] or .6)))
    a, d, m, ci = np.array(sorted(rows, key=lambda r: r[2])).T
    v = np.stack([np.cos(d) * np.cos(a), np.cos(d) * np.sin(a), np.sin(d)], -1) @ TURN.T
    t = 4600 * (1 / (.92 * ci.clip(-.4, 2) + 1.7) + 1 / (.92 * ci.clip(-.4, 2) + .62))
    b = np.zeros((len(m), 4), '<i2')
    b[:, :3] = np.round(v * 32767)
    b[:, 3] = (np.round((m + 2) / 10 * 255).astype('i4') | (np.clip((t - 2500) / 27500 * 127, 0, 127).astype('i4') << 8))
    b.tofile(OUT + 'stars.bin')
    print('stars', len(m), b.nbytes)


if __name__ == '__main__':
    import time
    size = int(sys.argv[2]) if len(sys.argv) > 2 else 1536
    for k in (sys.argv[1] if len(sys.argv) > 1 else 'stars,' + ','.join(LOOKS)).split(','):
        t = time.time()
        if k == 'stars':
            stars()
        else:
            save(k, LOOKS[k](size), size)
        print(k, round(time.time() - t), 's', flush=True)
