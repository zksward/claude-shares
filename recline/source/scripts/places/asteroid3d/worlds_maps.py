"""Maps of the solid worlds, from the USGS and NASA mosaics (public domain): gaps filled, seams evened out, and slopes read from the shading.
Run: python worlds_maps.py [names]. Output: grey webp straight to sky/ (src/space/worlds.js gives them their colours, by a ramp from dark to bright), WORK/tex/a_*.png (colour, see worlds_pack.py), n_*.png (slopes, see worlds_ktx.mjs)."""
import sys
import time

import cv2
import numpy as np
from PIL import Image

from worlds_lib import DL, OUT, WORK, byte, fbm, lin, smooth, sphere, srgb

U, T = DL + 'usgs/', DL + 'tg/package/example/'


def load(f, w, h):
    """A big picture made small, with its gaps (black) kept apart: colours 0..1 and how much of each point is known."""
    im = Image.open(f)
    a = np.asarray(im)
    a = a[..., None] if a.ndim == 2 else a[..., :3]
    ok = (a.max(-1) > 2).astype('f4')
    out = np.zeros((h, w, a.shape[2]), 'f4')
    m = cv2.resize(ok, (w, h), interpolation=cv2.INTER_AREA)
    for c in range(a.shape[2]):
        out[..., c] = cv2.resize(a[..., c].astype('f4') * ok, (w, h), interpolation=cv2.INTER_AREA) / np.maximum(m, 1e-3) / 255
    return out, m


def round_blur(a, s):
    """Blur that goes round the world."""
    w, k = a.shape[1], int(min(s * 3, a.shape[1] // 2))
    f = max(1, int(s / 6))
    p = np.concatenate([a[:, -k:], a, a[:, :k]], 1)
    if f > 1:
        q = cv2.resize(p, (p.shape[1] // f, p.shape[0] // f), interpolation=cv2.INTER_AREA)
        p = cv2.resize(cv2.GaussianBlur(q, (0, 0), s / f), (p.shape[1], p.shape[0]), interpolation=cv2.INTER_LINEAR)
    else:
        p = cv2.GaussianBlur(p, (0, 0), s)
    return p[:, k:k + w]


def fill(a, m, seed=0, rough=.16, scales=(4, 12, 40, 120, 300)):
    """Closes gaps with what lies round them, and carries the grain on with noise."""
    a = a.copy()
    h, w = m.shape
    hole = m < .5
    got = (~hole).astype('f4')
    grown = got * smooth(.5, .98, m)
    out = a * got[..., None]
    todo = hole.copy()
    for s in scales:
        k = round_blur(got, s)
        v = np.stack([round_blur(a[..., c] * got, s) for c in range(a.shape[2])], -1) / np.maximum(k, 1e-4)[..., None]
        take = todo & (k > .12)
        out[take] = v[take]
        todo &= ~take
    v = np.stack([round_blur(a[..., c] * got, 400) for c in range(a.shape[2])], -1) / np.maximum(round_blur(got, 400), 1e-4)[..., None]
    out[todo] = v[todo]
    p = sphere(w, h)
    n = fbm(p, 6, 7, .62, seed + 5) + .6 * (fbm(p, 11, 6, .6, seed + 25, True) / 2.4 - .5)
    soft = round_blur(hole.astype('f4'), 5)
    out = np.where(hole[..., None], np.stack([round_blur(out[..., c], 3) for c in range(a.shape[2])], -1), out)
    return np.clip(out * (1 + rough * 2 * (n * soft)[..., None]), 0, 1), grown


def slopes(i, sun, w=2048, k=1.0, wide=60):
    """How the ground leans, from light and shade: `i` grey 0..1, `sun` (east, north) of the light it was photographed in. Red leans east, green north."""
    i = cv2.resize(i, (w, w // 2), interpolation=cv2.INTER_AREA)
    d = i / np.maximum(round_blur(i, wide), .02) - 1
    d = np.clip(d, -.8, .8)
    p = np.concatenate([d, d[::-1]], 0)
    f = np.fft.rfft2(p)
    ky, kx = -np.fft.fftfreq(p.shape[0])[:, None], np.fft.rfftfreq(p.shape[1])[None]
    s = kx * sun[0] + ky * sun[1]
    r = np.hypot(kx, ky) + 1e-9
    g = f * s / (s * s + (.6 * r) ** 2)
    e, n = (np.fft.irfft2(g * q, s=p.shape)[:w // 2] for q in (kx, ky))
    q = np.stack([e, n * .5], -1).astype('f4') * k                          # what runs along the light is mostly guesswork
    return q / np.maximum(1, np.linalg.norm(q, axis=-1, keepdims=True) / .9)


def keep_slopes(name, q):
    o = np.zeros(q.shape[:2] + (3,), 'u1')
    o[..., :2] = np.clip(q * 127.5 + 128, 0, 255)
    Image.fromarray(o).save(WORK + f'tex/n_{name}.png', compress_level=2)


def look(name, a):
    Image.fromarray(a).resize((1600, 800), Image.LANCZOS).save(WORK + f'look/{name}.jpg', quality=92)


def keep(name, c):
    a = byte(srgb(c))
    Image.fromarray(a).save(WORK + f'tex/a_{name}.png', compress_level=2)
    look(name, a)


def grey(name, g, q=84):
    a = byte(np.clip(g, 0, 1))
    Image.fromarray(a).save(OUT + name + '.webp', quality=q, method=6)
    look(name, a)


def level(l, lo=.5, hi=99.7):
    a, b = np.percentile(l, [lo, hi])
    return np.clip((l - a) / (b - a), 0, 1)


def moon():
    w, h = 4096, 2048
    a = np.memmap(U + 'moon_kaguya.tif', '<i2', 'r', 93001, (11520, 23040))
    v, m = np.zeros((h, w), 'f4'), np.zeros((h, w), 'f4')
    edge = np.linspace(0, 11520, h // 128 + 1).astype(int)
    for k in range(h // 128):
        b = np.asarray(a[edge[k]:edge[k + 1]]).astype('f4')
        ok = ((b > 20) & (b < 6000)).astype('f4')
        o = cv2.resize(ok, (w, 128), interpolation=cv2.INTER_AREA)
        m[k * 128:k * 128 + 128] = o
        v[k * 128:k * 128 + 128] = cv2.resize(np.minimum(b, 2200) * ok, (w, 128), interpolation=cv2.INTER_AREA) / np.maximum(o, 1e-3)
    l = np.asarray(np.memmap(U + 'moon_albedo.tif', '<i2', 'r', 15043, (1800, 3600))).astype('f4')
    ok = ((l > 12) & (l < 80)).astype('f4')                               # points hit twice hold a double value: left out
    lw = cv2.resize(ok, (w, h), interpolation=cv2.INTER_AREA)
    l = cv2.resize(l * ok, (w, h), interpolation=cv2.INTER_AREA)
    wide = round_blur(l, 12) / np.maximum(round_blur(lw, 12), 1e-3)
    v, _ = fill(v[..., None] / 2200, m, 3, .10)
    v = v[..., 0]
    a, b = cv2.resize(round_blur(v, 24), (256, 128)), cv2.resize(round_blur(wide, 24), (256, 128))
    r = [np.corrcoef(a[30:-30].ravel(), np.roll(b, k, 1)[30:-30].ravel())[0, 1] for k in (0, 128)]
    print('  longitudes agree', np.round(r, 2))
    wide = np.roll(wide, w // 2, 1) if r[1] > r[0] else wide
    # Every patch of the mosaic gets the same strength of relief; where a patch was taken with the sun too low (rough), and at the poles, the laser gives the shade.
    d = v / np.maximum(round_blur(v, 26), .01) - 1
    rough = np.sqrt(round_blur(np.minimum(d * d, 1), 40))
    d = np.clip(d * np.minimum(1, .17 / np.maximum(rough, .02)), -.8, 1.4)
    for turn in (w // 3, w // 2, w // 6):                                  # ... and borrows the relief of a good patch elsewhere on the same latitude
        k = smooth(.24, .34, rough) * smooth(.30, .22, np.roll(rough, turn, 1))
        d = d * (1 - k) + np.roll(d, turn, 1) * k
    lat = np.abs(90 - (np.arange(h) + .5) / h * 180)[:, None]
    bad = np.maximum(smooth(.26, .40, rough), smooth(58, 70, lat))
    tone, laser = round_blur(v, 26), round_blur(wide, 26)
    good = bad < .1
    laser = np.polyval(np.polyfit(laser[good][::50], tone[good][::50], 1), laser)
    tone = round_blur(tone * (1 - bad) + laser * bad, 6)
    lo, hi = np.percentile(tone[good], [1, 99])
    print('  shades', lo, hi)
    tone = np.clip(.16 + .52 * (tone - lo) / (hi - lo), .1, .85)
    keep_slopes('moon', slopes(np.clip(.4 + .4 * d, 0, 1), (1, 0), k=1.1, wide=30))
    grey('moon', (tone * (1 + d * 1.7)).clip(.02, 1) ** .7)


def mars():
    w, h = 4096, 2048
    a, m = load(U + 'Mars_Viking_ClrMosaic_global_925m.tif', w, h)
    a, _ = fill(a, m, 7)
    r, b = a[..., 0], a[..., 2]
    l = level(r, .3, 99.8)
    ice = smooth(.34, .62, b / np.maximum(r, .05) * smooth(.45, .75, r)) * smooth(50, 72, np.abs(90 - (np.arange(h) + .5) / h * 180))[:, None]
    d = l / np.maximum(round_blur(l, 24), .05)
    g = np.clip(.88 * l * np.clip(1 + (d - 1) * .5, .4, 1.6), 0, .89)
    g = g * (1 - ice) + (.93 + .07 * (d - .6).clip(0, 1)) * ice                # the top of the scale is kept for ice
    keep_slopes('mars', slopes(l + .05, (-1, 0), k=.8, wide=24))
    grey('mars', g, 82)


def plain(name, f, seed, size=2048, contrast=1.0, lo=.5, hi=99.7, even=0):
    a, m = load(U + f, size, size // 2)
    l = fill(a.mean(-1, keepdims=True), m, seed)[0][..., 0]
    if even:
        l = l / np.maximum(round_blur(l, even), .02) * (.7 * l.mean() + .3 * round_blur(l, even))
    grey(name, .5 + (level(l, lo, hi) - .5) * contrast, 86)


def coloured(name, f, seed, mul=(1, 1, 1), sat=1.0, contrast=1.0, size=2048):
    a, m = load(U + f, size, size // 2)
    a, _ = fill(a, m, seed)
    c = lin(a)
    l = (c @ np.array([.3, .5, .2], 'f4'))[..., None]
    c = np.clip(l + (c - l) * sat, 0, None) * np.array(mul, 'f4')
    c = c / np.percentile(c, 99.7) * .9
    keep(name, np.clip(c, 0, 1) ** contrast)


def io():
    coloured('io', 'Io_GalileoSSI-Voyager_Global_Mosaic_ClrMerge_1km.tif', 11, (1.16, .93, .80), .95, 1.0)


def europa():
    plain('europa', 'Europa_Voyager_GalileoSSI_global_mosaic_500m.tif', 13, contrast=1.05)


def ganymede():
    coloured('ganymede', 'Ganymede_Voyager_GalileoSSI_Global_ClrMosaic_1435m.tif', 17, (1.05, .93, .97), .6, 1.15)


def enceladus():
    a, m = load(U + 'Enceladus_Cassini_mosaic_global_110m.tif', 2048, 1024)
    l = level(fill(a, m, 19)[0][..., 0], .3, 99.8)
    lat = 90 - (np.arange(1024) + .5) / 1024 * 180
    tiger = smooth(1.0, .8, round_blur(l, 2) / np.maximum(round_blur(l, 12), .05)) * smooth(-55, -70, lat)[:, None]
    grey('enceladus', l * (1 - .55 * tiger), 86)


def pluto():
    plain('pluto', 'Pluto_NewHorizons_Global_Mosaic_300m_Jul2017_8bit.tif', 23)


def charon():
    plain('charon', 'Charon_NewHorizons_Global_Mosaic_300m_Jul2017_8bit.tif', 29)


def triton():
    plain('triton', 'Triton_Voyager2_ClrMosaic_GlobalFill_600m.tif', 31, contrast=1.15, even=140)


def phobos():
    a, m = load(U + 'Phobos_Viking_Mosaic_40ppd_DLRcontrol.tif', 2048, 1024)
    g = level(fill(a, m, 37)[0][..., 0], .3, 99.8)
    keep_slopes('phobos', slopes(g * .8 + .1, (1, .3), k=.8, wide=24))
    grey('phobos', .12 + .8 * g)


def earth():
    c = lin(np.asarray(Image.open(T + 'img/earth-blue-marble.jpg').convert('RGB')))
    w, h = 4096, 2048
    sea = np.asarray(Image.open(T + 'img/earth-water.png').convert('L').resize((w, h), Image.BICUBIC)).astype('f4') / 255
    sea = smooth(.3, .7, sea)
    deep = c * np.array([.55, .80, .95], 'f4') + lin(np.array([4, 16, 38], 'f4')) * .7          # the marble's sea is flat ink; shelves stay visible
    l = (c @ np.array([.3, .5, .2], 'f4'))[..., None]
    land = np.clip(l + (c - l) * 1.05, 0, None) * np.array([1.12, 1.05, 1.0], 'f4')
    keep('earth', land * (1 - sea[..., None]) + deep * sea[..., None])
    n = lin(np.asarray(Image.open(T + 'img/earth-night.jpg').convert('RGB')))
    lights = np.clip(n[..., 0] - .55 * n[..., 2] - .004, 0, None)
    lights = np.clip(lights / np.percentile(lights, 99.93), 0, 1) ** .6
    o = np.zeros((h // 2, w // 2, 3), 'u1')
    half = lambda a: byte(cv2.resize(a, (w // 2, h // 2), interpolation=cv2.INTER_AREA))
    o[..., 0], o[..., 1] = half(lights), half(sea)
    Image.fromarray(o).save(WORK + 'tex/n_earth.png')
    look('earth_n', o)
    cl = np.asarray(Image.open(T + 'clouds/clouds.png').convert('RGBA')).astype('f4')[..., 3] / 255
    grey('clouds', cl ** .85, 80)


MAPS = {k: v for k, v in dict(globals()).items() if k in 'moon mars earth io europa ganymede enceladus pluto charon triton phobos'.split()}
if __name__ == '__main__':
    for n in (sys.argv[1] if len(sys.argv) > 1 else ','.join(MAPS)).split(','):
        t = time.time()
        MAPS[n]()
        print(n, round(time.time() - t), 's', flush=True)
