"""The shape of the asteroid's upper side, as a height for every (x, y): shared by everyone who stands something on it."""
import numpy as np

RX, RY = 22.0, 35.0  # half width and half length
CAMP = [(0, 1.2, 5.2, 0.0), (-7.5, 3.6, 4.2, .15), (8.8, -4.0, 3.2, .25), (.6, 20, 1.8, .9), (-1.5, -19, 2.2, .35)]  # flat spots: x, y, radius, height
CRATERS = [(6.6, 9.4, 3.2, 1.0), (-13.5, -7.5, 4.6, 1.5), (13.5, 2.5, 2.4, .6), (-4.2, 13.5, 2.0, .5), (4.6, -13.5, 3.0, .8), (-9, 17, 3.4, 1.0), (-15.5, 7, 1.6, .4), (9.5, 18.5, 2.2, .6), (-6.5, -12, 1.2, .3), (13, -12, 2.6, .7)]  # x, y, radius, depth


def _noise(x, y, seed):
    ix, iy = np.floor(x).astype('i8'), np.floor(y).astype('i8')
    fx, fy = x - ix, y - iy
    r = lambda i, j: (lambda v: v - np.floor(v))(np.sin(i * 127.1 + j * 311.7 + seed * 74.7) * 43758.5453)
    sx, sy = fx * fx * fx * (fx * (fx * 6 - 15) + 10), fy * fy * fy * (fy * (fy * 6 - 15) + 10)
    g = lambda i, j: (lambda a: np.cos(a) * (fx - i) + np.sin(a) * (fy - j))(r(ix + i, iy + j) * 2 * np.pi)
    return (g(0, 0) * (1 - sx) + g(1, 0) * sx) * (1 - sy) + (g(0, 1) * (1 - sx) + g(1, 1) * sx) * sy


def fbm(x, y, size, octaves, seed, rough=.5):
    return sum(rough ** k * _noise(x / size * 2 ** k + 17.3 * k, y / size * 2 ** k - 9.1 * k, seed + k) for k in range(octaves))


def height(x, y, fine=True):
    """Metres above the campfire's ground. Works on numbers and arrays. Bumps under about 3 cm are left to the texture."""
    x, y = np.asarray(x, 'f8'), np.asarray(y, 'f8')
    e = np.hypot(x / RX, y / RY)
    h = -.0016 * (x * x) - .0006 * y * y - 60 * np.clip(e - .66, 0, None) ** 2      # the bulk falls away, fast towards the edges
    wild = 1.5 * fbm(x, y, 9, 3, 1) + (.35 * fbm(x, y, 1.9, 3, 8) if fine else 0)
    for cx, cy, r, d in CRATERS:
        q = np.hypot(x - cx, y - cy) / r * (1 + .10 * fbm(x, y, 2.2, 2, 30))
        h = h + np.where(q < 1, d * (q * q * 1.25 - 1) * (1 - .18 * q ** 6), 0) + .24 * d * np.exp(-((q - 1.04) / .22) ** 2) + np.where(q >= 1, .10 * d * np.exp(-(q - 1) * 2), 0)
    h = h + wild
    for cx, cy, r, z in CAMP:
        q = np.hypot(x - cx, y - cy)
        w = np.clip((q - r * .75) / (r * .8), 0, 1); w = w * w * (3 - 2 * w)
        flat = z + .035 * fbm(x, y, 1.1, 2, 50)
        h = flat * (1 - w) + h * w
    return h if h.ndim else float(h)
