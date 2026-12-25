"""Two pictures of our own for the soft things: a needlework sheet (bouquet, trailing vine, trellis, a printed page,
flame stitch, gimp braid, bullion fringe) and a cable-knit blanket. Run once: python seating_art.py"""
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = os.path.join(os.environ.get('MANOR_ART', '/home/user/manor/art'))
S = 1024
# where things are on the sheet, in pixels from the top left: x0, y0, x1, y1
RECT = dict(bouquet=(0, 0, 510, 510), vine=(513, 0, 1023, 510), trellis=(0, 513, 510, 895), page=(513, 513, 767, 895), flame=(770, 513, 1023, 895), gimp=(0, 900, 1024, 932), fringe=(0, 936, 1024, 1024))

ROSE = [(70, 12, 20), (112, 22, 30), (150, 44, 46), (188, 88, 78), (214, 140, 116)]
CREAM = [(112, 82, 46), (150, 116, 70), (186, 152, 98), (210, 184, 130), (226, 206, 160)]
BLUE = [(20, 28, 54), (34, 48, 86), (58, 78, 116), (92, 112, 140), (140, 152, 160)]
PLUM = [(44, 14, 38), (70, 26, 60), (100, 46, 84), (134, 78, 112), (164, 116, 138)]
LEAF = [(18, 34, 22), (34, 56, 32), (58, 80, 42), (92, 106, 56), (128, 132, 74)]


def rose(d, x, y, r, c, rnd, a0=None):
    a0 = rnd.uniform(0, 6.28) if a0 is None else a0
    for ring, (n, q, s) in enumerate(((6, .62, .46), (5, .42, .40), (4, .24, .30), (3, .10, .2))):
        for i in range(n):
            a = a0 + ring * .5 + i * math.tau / n
            px, py, pr = x + math.cos(a) * r * q, y + math.sin(a) * r * q, r * s
            lit = 1 if math.sin(a) < .2 else 0
            d.ellipse([px - pr, py - pr, px + pr, py + pr], fill=c[max(0, 1 + lit - (ring == 3))])
            k = pr * .78
            d.ellipse([px - k + pr * .12 * math.cos(a), py - k + pr * .12 * math.sin(a), px + k + pr * .12 * math.cos(a), py + k + pr * .12 * math.sin(a)], fill=c[min(4, 2 + lit + (ring in (0, 2)) * (i % 2))])
    k = r * .14
    d.ellipse([x - k, y - k, x + k, y + k], fill=c[0])


def daisy(d, x, y, r, c, n=8, eye=(200, 150, 60)):
    for i in range(n):
        a = i * math.tau / n
        for q, col in ((1, c[1]), (.7, c[3 if i % 2 else 4])):
            pts = [(x + math.cos(a + b) * r * m * (q if m > .5 else 1), y + math.sin(a + b) * r * m * (q if m > .5 else 1)) for b, m in ((0, .12), (-.32 * q, .72), (0, 1.0), (.32 * q, .72))]
            d.polygon(pts, fill=col)
    d.ellipse([x - r * .22, y - r * .22, x + r * .22, y + r * .22], fill=eye)


def leaf(d, x, y, a, l, c=LEAF, fat=.30):
    ca, sa = math.cos(a), math.sin(a)
    P = lambda u, v: (x + (u * ca - v * sa) * l, y + (u * sa + v * ca) * l)
    up = [(0, 0), (.2, fat * .8), (.42, fat), (.7, fat * .62), (1, 0)]
    d.polygon([P(u, v) for u, v in up], fill=c[2]); d.polygon([P(u, -v) for u, v in up], fill=c[1])
    d.polygon([P(u, v * .6 + .02) for u, v in up], fill=c[3])
    d.line([P(0, 0), P(1, 0)], fill=c[4], width=max(2, int(l * .05)))


def scroll(d, pts, col, w):
    d.line(pts, fill=col, width=w, joint='curve')


def bouquet(n):
    r = random.Random(11)
    im = Image.new('RGB', (n, n), (20, 15, 17)); d = ImageDraw.Draw(im); c = n / 2
    for k, (rad, col, w) in enumerate(((.465, (120, 82, 34), 9), (.445, (74, 20, 26), 12), (.425, (150, 108, 48), 6))):
        d.ellipse([c - rad * n, c - rad * n, c + rad * n, c + rad * n], outline=col, width=w)
    for i in range(26):  # wreath
        a = i * math.tau / 26
        for s in (-1, 1):
            leaf(d, c + math.cos(a) * n * .375, c + math.sin(a) * n * .375, a + math.pi / 2 + s * .75, n * .058)
        if i % 2 == 0:
            q = n * .012; px, py = c + math.cos(a + .1) * n * .375, c + math.sin(a + .1) * n * .375
            d.ellipse([px - q, py - q, px + q, py + q], fill=ROSE[3])
    for i in range(22):
        a = i * math.tau / 22 + r.uniform(-.1, .1); q = r.uniform(.13, .19)
        leaf(d, c + math.cos(a) * n * q, c + math.sin(a) * n * q, a + r.uniform(-.3, .3), n * r.uniform(.10, .14))
    for i, a in enumerate(np.linspace(0, math.tau, 7)[:-1]):
        x, y = c + math.cos(a) * n * .165, c + math.sin(a) * n * .165
        (rose if i % 2 == 0 else daisy)(d, x, y, n * (.082 if i % 2 == 0 else .068), (ROSE, BLUE, CREAM, PLUM, ROSE, CREAM)[i], **(dict(rnd=r) if i % 2 == 0 else {}))
    rose(d, c, c, n * .115, ROSE, r)
    for sx in (-1, 1):  # corners
        for sy in (-1, 1):
            x, y = c + sx * n * .43, c + sy * n * .43
            for b in (-.55, 0, .55):
                leaf(d, x, y, math.atan2(-sy, -sx) + b, n * .085)
            daisy(d, x, y, n * .04, CREAM, 6)
    return im


def vine(n):
    r = random.Random(5)
    im = Image.new('RGB', (n, n), (58, 10, 20)); d = ImageDraw.Draw(im)
    for s in (-1, 1):  # two mirrored trails that cross
        pts = [(n / 2 + s * n * .27 * math.sin(t * math.tau * 1.0), t * n) for t in np.linspace(-.02, 1.02, 90)]
        scroll(d, pts, (120, 84, 38), 13); scroll(d, pts, (176, 132, 66), 6)
        for k in range(12):
            t = (k + .5) / 12
            x, y = n / 2 + s * n * .27 * math.sin(t * math.tau), t * n
            side = 1 if k % 2 else -1
            for q in (.5, -.6):
                leaf(d, x, y, math.pi / 2 + side * 1.1 + q, n * r.uniform(.07, .095), CREAM if k % 3 == 0 else LEAF)
            curl = [(x + side * s * n * .012 * (9 - j * .55) * math.cos(j * .7) - side * s * n * .09, y + n * .012 * (9 - j * .55) * .6 * math.sin(j * .7)) for j in range(13)]
            scroll(d, curl, (150, 108, 50), 5)
    for x, y, q, c in ((.23, .25, .10, CREAM), (.77, .25, .10, CREAM), (.23, .75, .10, ROSE), (.77, .75, .10, ROSE), (.5, .5, .115, CREAM), (.5, .02, .07, BLUE), (.5, .98, .07, BLUE)):
        for i in range(8):
            leaf(d, x * n, y * n, i * math.tau / 8 + .3, n * q * 1.5)
        rose(d, x * n, y * n, n * q * .92, c, r, 0)
    for x in (.06, .94):
        for y in (.06, .5, .94):
            daisy(d, x * n, y * n, n * .05, BLUE)
    return im


def trellis(w, h):
    im = Image.new('RGB', (w, h), (14, 20, 40)); d = ImageDraw.Draw(im); q = w / 6
    for i in range(-8, 16):
        for s in (-1, 1):
            p = [(i * q - s * 20, -20), (i * q + s * h * 1.0 + s * 20, h + 20)]
            d.line(p, fill=(96, 66, 28), width=13); d.line(p, fill=(166, 124, 60), width=6)
    r = random.Random(3)
    for j in range(0, int(h / q) * 2 + 3):
        for i in range(-1, 8):
            x, y = i * q + (j % 2) * q / 2, j * q / 2
            if (j % 2) == 0:
                d.ellipse([x - 14, y - 14, x + 14, y + 14], fill=(176, 136, 70)); d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=(110, 26, 32))
            if (j % 2) == 1 or True:
                pass
    for j in range(-1, int(h / q) + 2):
        for i in range(-1, 8):
            for ox, oy in ((.5, 0), (0, .5)):
                x, y = (i + ox) * q, (j + oy) * q
                for b in (.6, 2.5, 4.7):
                    leaf(d, x, y, b, q * .27)
                daisy(d, x, y, q * .19, (ROSE, CREAM, PLUM)[(i + j) % 3], 6)
    return im


def flame(w, h):
    yy, xx = np.mgrid[0:h, 0:w].astype('f4')
    z = np.abs(((xx / w * 5) % 1) - .5) * 2
    z = z * .5 + .5 * np.abs(((xx / w * 10 + .25) % 1) - .5) * 2 * .5
    k = (yy / h * 5 + z * 1.0) % 1 * 10
    pal = np.array([ROSE[0], ROSE[1], ROSE[2], ROSE[3], CREAM[3], CREAM[1], LEAF[2], LEAF[1], LEAF[0], (20, 14, 18)])
    return Image.fromarray(pal[k.astype(int) % 10].astype('u1'))


def stitch(im, w, h, px=3, seed=0):
    """Half cross stitch: every stitch one yarn colour, a slanting lozenge, dark holes between."""
    g = np.random.default_rng(seed); nx, ny = w // px + 1, h // px + 1
    a = np.asarray(im.resize((nx, ny), Image.BOX)).astype('f4')
    a = a * g.normal(1, .07, (ny, nx, 1)) * (1 + .10 * np.sin(np.arange(ny) * .9 + 2 * np.sin(np.arange(ny) * .13)))[:, None, None]
    fade = np.asarray(Image.fromarray((g.random((6, 6)) * 255).astype('u1')).resize((nx, ny), Image.BICUBIC)).astype('f4')[..., None] / 255
    a = a * (.80 + .3 * fade)  # sun and hands
    k = np.array([[.55, .95, 1.12], [.95, 1.2, .95], [1.0, .9, .5]], 'f4')
    A = np.repeat(np.repeat(a, px, 0), px, 1) * np.tile(k, (ny, nx))[..., None]
    H = np.tile(np.array([[0, .7, .9], [.7, 1, .7], [.9, .7, 0]], 'f4'), (ny, nx))
    return A[:h, :w], H[:h, :w]


def page(w, h):
    r = random.Random(7); im = Image.new('RGB', (w * 2, h * 2), (196, 172, 128)); d = ImageDraw.Draw(im)
    x0, x1, y = 56, w * 2 - 48, 60
    d.line([(x0 + 130, y), (x1 - 130, y)], fill=(90, 66, 44), width=3); y += 34; k = 0
    while y < h * 2 - 70:
        x = x0 + (34 if k % 8 == 0 else 0); e = x1 if k % 8 != 7 else x0 + r.randint(120, 300)
        while x < e:
            q = min(r.randint(12, 48), e - x)
            if q > 5:
                d.line([(x, y), (x + q, y)], fill=(74, 54, 38), width=7)
                for _ in range(q // 12):
                    u = x + r.randrange(q); d.line([(u, y - 7), (u, y)], fill=(74, 54, 38), width=3)
            x += q + 9
        y += 22; k += 1
    a = np.asarray(im.resize((w, h), Image.LANCZOS)).astype('f4')
    e = np.minimum.reduce([*np.meshgrid(np.minimum(np.arange(w), w - 1 - np.arange(w)), np.minimum(np.arange(h), h - 1 - np.arange(h)))])[..., None]
    return a * (.80 + .2 * np.clip(e / 34, 0, 1))


def nor(h, k, wrap=True):
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k
    n = np.stack([-gx, gy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return ((n * .5 + .5) * 255).clip(0, 255).astype('u1')


def save(d, a, h, k, rough):
    os.makedirs(f'{OUT}/{d}', exist_ok=True)
    Image.fromarray(a.clip(0, 255).astype('u1')).save(f'{OUT}/{d}/diff.png')
    Image.fromarray(nor(h, k)).save(f'{OUT}/{d}/nor.png')
    Image.fromarray((rough * 255).clip(0, 255).astype('u1')).save(f'{OUT}/{d}/rough.png')


def needlework():
    A = np.zeros((S, S, 3), 'f4') + 20; Hh = np.zeros((S, S), 'f4') + .5; R = np.zeros((S, S), 'f4') + .86
    for i, (k, f) in enumerate(dict(bouquet=lambda w, h: bouquet(1020), vine=lambda w, h: vine(1020), trellis=lambda w, h: trellis(w * 2, h * 2), flame=flame).items()):
        x0, y0, x1, y1 = RECT[k]; w, h = x1 - x0, y1 - y0
        # run each a little over its edge so that small mip levels do not pull in the neighbour
        a, q = stitch(f(w, h), w, h, 3, i)
        A[y0:y1, x0:x1], Hh[y0:y1, x0:x1] = a, q
    x0, y0, x1, y1 = RECT['page']; A[y0:y1, x0:x1] = page(x1 - x0, y1 - y0); R[y0:y1, x0:x1] = .8
    # gimp: a flat braid, three plaited cords between two picot edges; 32 repeats across the sheet
    x0, y0, x1, y1 = RECT['gimp']; h = y1 - y0; yy, xx = np.mgrid[0:h, 0:S].astype('f4'); v = (yy + .5) / h * 2 - 1; b = np.zeros((h, S), 'f4')
    for ph in range(3):
        c = .42 * np.sin(xx / 32 * math.tau + ph * math.tau / 3); z = .5 + .35 * np.cos(2 * (xx / 32 * math.tau + ph * math.tau / 3) + 1)
        t = np.clip(1 - ((v - c) / .26) ** 2, 0, 1) ** .5 * (.55 + .45 * z) * (.86 + .14 * np.sin((xx + yy * 1.5) * 1.6)); b = np.maximum(b, t)
    for e in (-.84, .84):
        b = np.maximum(b, np.clip(1 - ((v - e) / .16) ** 2, 0, 1) ** .5 * (.62 + .3 * np.sin(xx / 8 * math.tau + e * 9)))
    A[y0 - 3:y0] = (60, 40, 16); A[y0:y1] = np.array([168, 124, 58]) * (.22 + .85 * b)[..., None]; A[y1:y1 + 4] = (60, 40, 16); Hh[y0:y1] = b * 2.2; R[y0:y1] = .62
    # bullion fringe: twisted cords hanging side by side, 8 px each
    x0, y0, x1, y1 = RECT['fringe']; h = y1 - y0; yy, xx = np.mgrid[0:h, 0:S].astype('f4'); u = (xx % 8) / 8 * 2 - 1; g = np.random.default_rng(2)
    cord = np.clip(1 - u ** 2, 0, 1) ** .5; tw = .72 + .28 * np.sin((yy * .9 + xx * .8)); lum = (cord * tw) * g.uniform(.8, 1.15, S // 8)[(xx // 8).astype(int)]
    top = np.clip(1 - yy / 10, 0, 1)
    A[y0:y1] = (np.array([150, 106, 48]) * (1 - .35 * yy[..., None] / h) * (.18 + .95 * lum)[..., None]) * (1 - .3 * top[..., None]); Hh[y0:y1] = cord * 2 + tw * .5; R[y0:y1] = .66
    save('needlework', A, Hh, .55, R)


def knit():
    """Aran blanket: 8 columns of plaits with moss stitch between; repeats both ways."""
    n = 1024; yy, xx = np.mgrid[0:n, 0:n].astype('f4'); P = 256.  # one plait every 256 px
    H = np.zeros((n, n), 'f4'); T = H.copy()
    sw, sh = 16., 12.8  # stockinette: V stitches
    u = (xx % sw) / sw * 2 - 1; vy = (yy + np.abs(u) * -9) % sh / sh * 2 - 1
    V = np.clip(1 - (vy * .95) ** 2, 0, 1) ** .5 * np.clip(1 - ((np.abs(u) - .5) / .55) ** 2, 0, 1) ** .5
    moss = np.clip(np.sin(xx / 16 * math.tau) * np.sin(yy / 12.8 * math.tau), 0, 1) ** .6
    m = (xx % P) / P
    inplait = (np.abs(m - .5) < .27)
    H = np.where(inplait, .1 * V, .35 * moss + .1)
    for ph in range(3):
        ang = yy / 204.8 * math.tau + ph * math.tau / 3; c = .5 + .145 * np.sin(ang); z = .5 + .5 * np.cos(2 * ang + 1.1)
        d = (m - c) / .098
        slope = .145 * P * math.tau / 204.8 * np.cos(ang)
        ux = d * 2; loc = np.abs((ux % 1) * 2 - 1); vy = (yy - slope * 0 + loc * 7) % sh / sh * 2 - 1
        st = .72 + .28 * np.clip(1 - vy ** 2, 0, 1) ** .5 * np.clip(loc * 1.8 + .2, 0, 1)
        r = np.where(np.abs(d) < 1, np.clip(1 - d ** 2, 0, 1) ** .5 * (.75 + .6 * z) * st, 0); H = np.maximum(H, r * 1.1)
    for e in (.20, .80):
        d = (m - e) / .022; H = np.maximum(H, np.clip(1 - d ** 2, 0, 1) ** .5 * (.4 + .2 * np.abs(np.sin(yy / 12.8 * math.pi))))
    h = H / H.max(); g = np.random.default_rng(1)
    fuzz = np.asarray(Image.fromarray((g.random((n, n)) * 255).astype('u1')).filter(ImageFilter.GaussianBlur(1))).astype('f4') / 255 - .5
    lum = .42 + .66 * h ** .7 + fuzz * .35
    save('knit', np.array([176, 150, 112]) * lum[..., None], h * 6, .5, np.full((n, n), .9, 'f4'))


if __name__ == '__main__':
    needlework(); knit()
