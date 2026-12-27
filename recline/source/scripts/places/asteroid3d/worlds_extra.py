"""Rings (one line of colour and thickness from the inside out), the spiral galaxy, and the filaments of the dying star's shell.
Run: python worlds_extra.py. Output: sky/ring_*.webp, galaxy.webp, shell.webp."""
import cv2
import numpy as np
from PIL import Image

from worlds_lib import OUT, WORK, byte, fbm, lin, smooth, sphere, srgb

N = 4096


def line(x, freq, octaves, rough, seed):
    return fbm(np.stack([x, x * 0 + seed * 1.7, x * 0], -1).astype('f4'), freq, octaves, rough, seed)


def ring(name, c, tau):
    a = np.clip((1 - np.exp(-np.clip(tau, 0, 5))) / .985, 0, 1)
    row = (np.clip(np.concatenate([srgb(c), a[:, None]], -1), 0, 1) * 255 + .5).astype('u1')
    Image.fromarray(np.repeat(row[None], 4, 0), 'RGBA').save(OUT + f'ring_{name}.webp', lossless=True, exact=True, quality=100, method=6)
    Image.fromarray(np.repeat((row[None, ::2, :3] * (row[None, ::2, 3:] / 255.)).astype('u1'), 120, 0)).save(WORK + f'look/ring_{name}.png')


def saturn():
    """Radii in planet radii, thickness as Cassini measured it: C 1.24-1.53, B 1.53-1.95, the Cassini division, A 2.03-2.27 with the Encke and Keeler gaps, F at 2.33."""
    r = np.linspace(1.10, 2.34, N)
    n1, n2, n3 = line(r, 22, 6, .72, 1), line(r, 90, 5, .75, 2), line(r, 7, 3, .5, 3)
    inside = lambda a, b, s=.0015: smooth(a - s, a + s, r) * smooth(b + s, b - s, r)
    t = .02 * inside(1.11, 1.236) * smooth(1.10, 1.236, r)                                              # D
    c = .07 + .06 * smooth(1.24, 1.5, r) + .05 * n1
    for k in (1.292, 1.312, 1.338, 1.352, 1.380, 1.402, 1.424, 1.443, 1.468, 1.490, 1.506):               # the bright steps of C
        c = c + .20 * np.exp(-((r - k) / .0035) ** 6)
    c *= 1 - .97 * inside(1.290, 1.2935, .0006) - .95 * inside(1.4505, 1.4545, .0006)
    t += np.clip(c, .02, 1) * inside(1.239, 1.526)
    b = np.interp(r, [1.526, 1.58, 1.64, 1.66, 1.72, 1.83, 1.90, 1.951], [.75, .95, 1.15, 1.9, 2.4, 2.9, 1.9, 1.5]) * np.exp(.55 * n1 + .45 * n2 * smooth(1.55, 1.7, r) + .3 * n3)
    t += b * inside(1.526, 1.951)
    d = .10 + .07 * n1 + .03 * smooth(1.98, 2.02, r)
    d *= 1 - .97 * inside(1.953, 1.9585, .0006)
    for k in (1.9595, 1.966, 1.973, 1.981, 1.988, 1.9935):
        d *= 1 - .8 * np.exp(-((r - k) / .0009) ** 2)
    t += np.clip(d, .005, 1) * inside(1.951, 2.027)
    a = np.interp(r, [2.027, 2.05, 2.1, 2.2, 2.269], [1.0, .75, .55, .48, .62]) * np.exp(.10 * n1 + .16 * n2 + .22 * np.sin(np.clip(r - 2.02, 0, 1) ** 1.4 * 900) * smooth(2.0, 2.15, r) * .5)
    a *= 1 - .995 * inside(2.2119, 2.2173, .0005) - .98 * inside(2.2641, 2.2655, .0003)
    t += a * inside(2.027, 2.269)
    t += .22 * np.exp(-((r - 2.326) / .0012) ** 2) + .02 * np.exp(-((r - 2.326) / .006) ** 2)             # F
    warm = lin(np.array([[128, 116, 104], [150, 132, 112], [196, 170, 134], [226, 204, 168], [232, 212, 180], [158, 146, 132], [196, 184, 164], [204, 192, 174], [200, 190, 176]], 'f4'))
    k = [1.10, 1.45, 1.53, 1.70, 1.93, 1.96, 2.04, 2.2, 2.34]
    col = np.stack([np.interp(r, k, warm[:, i]) for i in range(3)], -1)
    col = col * np.exp((.22 * n1 + .20 * n2)[:, None] * np.array([.8, 1, 1.25]))
    ring('saturn', col.clip(.01, 1), t)


def uranus():
    r = np.linspace(1.55, 2.06, N)
    t = 0 * r + .0035
    for k, w, d in ((1.637, .0010, .7), (1.652, .0010, .6), (1.666, .0012, .7), (1.750, .0016, 1.2), (1.786, .0018, 1.3), (1.834, .0009, .8), (1.863, .0012, 1.0), (1.900, .0014, 1.2), (1.957, .0008, .3), (2.006, .0050, 2.2)):
        t += d * np.exp(-((r - k) / w) ** 4)
    ring('uranus', np.repeat(lin(np.array([[118, 116, 116]], 'f4')), N, 0), t)


def exo():
    r = np.linspace(1.45, 2.25, N)
    n1, n2, n3 = line(r, 16, 6, .72, 11), line(r, 80, 5, .75, 12), line(r, 5, 3, .5, 13)
    t = np.clip(.55 + 1.3 * n3 + .5 * n1, .01, 3) * np.exp(.4 * n2) * smooth(1.45, 1.50, r) * smooth(2.24, 2.14, r)
    for k, w in ((1.62, .012), (1.79, .020), (1.935, .006), (2.06, .010)):
        t *= 1 - .98 * np.exp(-((r - k) / w) ** 6)
    a, b = lin(np.array([222, 178, 120], 'f4')), lin(np.array([176, 146, 190], 'f4'))
    k = np.clip(.5 + 1.2 * n3, 0, 1)[:, None]
    ring('exo', ((a * (1 - k) + b * k) * np.exp(.3 * n1)[:, None]).clip(.01, 1), t)


def galaxy(n=1024):
    ss = n * 2
    y, x = np.meshgrid((np.arange(ss) + .5) / ss * 2 - 1, (np.arange(ss) + .5) / ss * 2 - 1, indexing='ij')
    p = np.stack([x, y, x * 0], -1).astype('f4')
    w = np.stack([fbm(p, 3.2, 5, .55, s) for s in (1, 2)] + [x * 0], -1)
    q = p + w * .055
    r = np.hypot(q[..., 0], q[..., 1]) + 1e-4
    a = np.arctan2(q[..., 1], q[..., 0])
    wind = np.log(r + .03) / np.tan(np.radians(15.5))
    n1 = fbm(p * 1.0, 5, 7, .60, 7)
    # Gas follows the arms: noise drawn out along them.
    along = np.stack([np.cos(a - wind) * 1.0, np.sin(a - wind), np.log(r + .03) * 2.6], -1).astype('f4')
    flow = fbm(along, 2.6, 8, .62, 21)
    web = fbm(along + w * .3, 4.2, 6, .6, 31, True) / 2.4 - .55
    arm = lambda shift, m, sharp: np.exp((np.cos(m * (a - wind) + shift) - 1) * sharp)
    arms = arm(0, 2, 2.2) + .45 * arm(1.9, 2, 3.5) * smooth(.3, .55, r) + .30 * arm(.8, 4, 3) * smooth(.4, .7, r)
    disc = np.exp(-r / .27) * smooth(1.0, .72, r + .10 * n1)
    grain = np.exp(1.0 * n1 + 1.5 * flow)
    blue = disc * (.10 + 1.7 * arms * grain) * smooth(.06, .24, r)
    old = np.exp(-r / .16) * .8 + np.exp(-(r / .085) ** 1.2) * 1.6
    dust = np.clip((arm(.75, 2, 5) * 1.15 + .55 * arm(2.7, 2, 6) + .30) * np.exp(1.9 * web + 1.1 * flow) - .16, 0, 4) * smooth(.03, .10, r) * smooth(.95, .5, r) * 1.35
    knots = smooth(.36, .62, fbm(along * 1.0 + p * 2, 7, 5, .62, 61)) * arm(.25, 2, 4) * smooth(.14, .25, r) * smooth(.95, .6, r)
    rng = np.random.default_rng(3)
    young = np.zeros((ss, ss), 'f4')
    pr = (disc * arms * grain * smooth(.1, .25, r)).ravel(); pr = np.cumsum(pr / pr.sum())
    np.add.at(young.ravel(), np.searchsorted(pr, rng.random(26000)).clip(0, ss * ss - 1), np.minimum((1 - rng.random(26000)) ** -.8, 30))
    young = cv2.GaussianBlur(young, (0, 0), 1.1) * .55 + cv2.GaussianBlur(young, (0, 0), 5) * 1.2
    t = np.exp(-dust[..., None] * np.array([.75, 1.05, 1.45]))
    c = (blue[..., None] * np.array([.52, .74, 1.25]) + old[..., None] * np.array([1.15, .80, .46])) * t + (young * (.3 + .7 * t[..., 1]))[..., None] * np.array([.55, .78, 1.2]) * .10 + knots[..., None] * np.array([1.2, .26, .48]) * .32 * smooth(1.0, .3, r)[..., None]
    c = 1 - np.exp(-c * 1.5)
    small = lambda v: cv2.resize(v.astype('f4'), (n, n), interpolation=cv2.INTER_AREA)
    out = np.dstack([np.sqrt(small(c).clip(0, 1)), small(np.exp(-dust))])
    Image.fromarray(byte(out), 'RGBA').save(OUT + 'galaxy.webp', quality=84, alpha_quality=70, exact=True, method=6)
    Image.fromarray(byte(srgb(small(c)))).save(WORK + 'look/galaxy.jpg', quality=92)


def shell():
    p = sphere(1024, 512)
    w = np.stack([fbm(p, 2.4, 5, .55, s) for s in (1, 11, 21)], -1)
    a = fbm(p + w * .22, 3.4, 7, .62, 31, True) / 2.5
    b = fbm(p + w * .35, 2.0, 6, .55, 41)
    knots = fbm(p + w * .1, 16, 4, .6, 51, True) / 2.2
    v = np.clip((a - .30) * 1.5, 0, 1) ** 1.5 * (.75 + .7 * b) + .25 * np.clip(knots - .45, 0, 1) + .10
    g = byte(np.clip(v / np.percentile(v, 99.7), 0, 1) ** .7)
    Image.fromarray(g).save(OUT + 'shell.webp', quality=82, method=6)
    Image.fromarray(g).save(WORK + 'look/shell.jpg')


if __name__ == '__main__':
    for f in (saturn, uranus, exo, galaxy, shell):
        f()
        print(f.__name__, flush=True)
