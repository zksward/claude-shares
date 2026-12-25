"""A small pen for ornament: leaves, scrolls, flowers and bands as polygons, drawn with a gap round each one, as a weaver would."""
import math

import cv2
import numpy as np


def curve(p, n=40):
    """A smooth line through the points p (Catmull-Rom), evenly spaced."""
    p = np.asarray(p, 'f8')
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(q) - 2):
        t = np.linspace(0, 1, 24, endpoint=False)[:, None]
        a, b, c, d = q[i - 1:i + 3]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    pts = np.vstack(out + [p[-1:]])
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]
    u = np.linspace(0, s[-1], n)
    return np.c_[np.interp(u, s, pts[:, 0]), np.interp(u, s, pts[:, 1])]


def frame(c):
    t = np.gradient(c, axis=0)
    t /= np.maximum(1e-9, np.hypot(*t.T))[:, None]
    return t, np.c_[-t[:, 1], t[:, 0]]


def spiral(at, r, start, turns, n=60, tight=.12):
    a = np.linspace(0, turns * math.tau, n)
    k = r * (1 - (1 - tight) * np.linspace(0, 1, n) ** .8)
    return np.c_[at[0] + k * np.cos(start + a), at[1] + k * np.sin(start + a)]


def ribbon(c, w):
    """Outline of a band of (varying) width w along the line c."""
    c = np.asarray(c, 'f8')
    w = np.broadcast_to(np.asarray(w, 'f8') / 2, (len(c),))[:, None]
    _, n = frame(c)
    return np.vstack([c + n * w, (c - n * w)[::-1]])


def leaf(spine, width, lobes=0, cut=.45, lean=.6, peak=.4, left=1.0, right=1.0):
    """An acanthus or plain leaf on a spine. Returns (outline, veins)."""
    n = max(80, lobes * 22)
    c = curve(spine, n)
    t, nn = frame(c)
    u = np.linspace(0, 1, n)
    a = math.log(.5) / math.log(peak)
    env = np.sin(math.pi * u ** a).clip(0) ** .85
    if lobes:
        f = (u * lobes) % 1
        tooth = np.where(f < .72, np.sin(np.minimum(f, .72) / .72 * math.pi / 2) ** .7, np.cos((np.maximum(f, .72) - .72) / .28 * math.pi / 2).clip(0) ** .8)
        k = 1 - cut + cut * tooth
        fwd = lean * tooth
    else:
        k, fwd = 1, 0
    w = (width * env * k)[:, None]
    push = t * (width * env * fwd * .5)[:, None]
    out = np.vstack([c + nn * w * left + push, (c - nn * w * right + push)[::-1]])
    veins = [c[int(n * .04):int(n * .86)]]
    for i in range(lobes):
        j = int((i + .25) / lobes * n); m = min(n - 1, int((i + .72) / lobes * n))
        for s, q in ((1, left), (-1, right)):
            e = c[m] + nn[m] * s * w[m] * .74 * q + push[m]
            veins.append(np.array([c[j], c[j] * .45 + e * .55 + t[j] * width * .05, e]))
    return out, veins


def flower(at, r, petals, turn=0.0, cut=.35, squash=1.0, point=0.0, n=16):
    a = np.linspace(0, math.tau, petals * n, endpoint=False)
    f = np.abs(np.cos(a * petals / 2)) ** (.55 + point)
    k = r * (1 - cut + cut * f)
    return np.c_[at[0] + k * np.cos(a + turn), at[1] + k * np.sin(a + turn) * squash]


def ellipse(at, rx, ry, turn=0.0, n=48):
    a = np.linspace(0, math.tau, n, endpoint=False)
    x, y = rx * np.cos(a), ry * np.sin(a)
    return np.c_[at[0] + x * math.cos(turn) - y * math.sin(turn), at[1] + x * math.sin(turn) + y * math.cos(turn)]


class Pen:
    """Draws in design units on a picture. `copies` repeats every stroke at offsets, `mirror` also draws it mirrored in x (and y)."""

    def __init__(self, img, scale, origin, copies=((0, 0),), gap=0.0, ground=0):
        self.img, self.s, self.o, self.copies, self.gap, self.ground = img, scale, origin, copies, gap, ground
        self.mirror = ((1, 1),)

    def _px(self, p, m, d):
        q = np.asarray(p, 'f8') * m + d
        return np.round(np.c_[self.o[0] + q[:, 0] * self.s, self.o[1] - q[:, 1] * self.s] * 16).astype('i4')

    def fill(self, p, c, gap=None):
        gap = self.gap if gap is None else gap
        for d in self.copies:
            for m in self.mirror:
                q = self._px(p, m, d)
                if (q.max(0) < -400).any() or q[:, 0].min() > self.img.shape[1] * 16 + 400 or q[:, 1].min() > self.img.shape[0] * 16 + 400:
                    continue
                if gap:
                    cv2.polylines(self.img, [q], True, self.ground, max(1, round(gap * 2 * self.s)), cv2.LINE_AA, 4)
                cv2.fillPoly(self.img, [q], c, cv2.LINE_AA, 4)

    def line(self, p, c, w):
        for d in self.copies:
            for m in self.mirror:
                cv2.polylines(self.img, [self._px(p, m, d)], False, c, max(1, round(w * self.s)), cv2.LINE_AA, 4)

    def stroke(self, c, w, col, gap=None):
        self.fill(ribbon(c, w), col, gap)

    def leaf(self, spine, width, col, vein=None, vw=.004, gap=None, **k):
        o, v = leaf(spine, width, **k)
        self.fill(o, col, gap)
        if vein is not None:
            for i, q in enumerate(v):
                self.line(q, vein, vw * (1.5 if i == 0 else 1))


def noise(h, w, sy, sx, rng):
    """Seamless soft noise, about -1..1, with grain sizes sy, sx in pixels."""
    f = np.fft.rfft2(rng.standard_normal((h, w)))
    ky, kx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None]
    n = np.fft.irfft2(f * np.exp(-2 * math.pi ** 2 * ((ky * sy) ** 2 + (kx * sx) ** 2)), s=(h, w))
    return (n / n.std() / 2.5).clip(-1.6, 1.6)


def normals(height, strength):
    """OpenGL normal map from a seamless height picture (in pixels)."""
    gx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) / 2 * strength
    gy = (np.roll(height, 1, 0) - np.roll(height, -1, 0)) / 2 * strength
    n = np.dstack([-gx, -gy, np.ones_like(gx)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return ((n * .5 + .5) * 255).round().astype('u1')
