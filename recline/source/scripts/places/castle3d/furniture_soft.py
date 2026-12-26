"""Soft things for furniture.py: squabs, fur and fleece made of real tufts. No transparency anywhere."""
import math

import numpy as np

from furniture_kit import TAU, Wood, bump, noise, smooth  # noqa: F401
from seating_kit import Bag


def squab(name, hx, hy, z0, h, mat, cord, seed=1, nu=16, nv=8, crown=.03, sag=.018, dents=((0, 0, .2),), r=.045, tufts=0, tassels=None, vert=False, cr=.0055, slope=None):
    """A flat stuffed cushion, 2 hx by 2 hy, its underside at z0: rounded borders, corded seams, sat in at `dents`.
    tufts: (nx, ny) little stitched pulls. slope(x, y): lifts it to follow what lies beneath."""
    g = lambda n: np.sin(np.linspace(-1, 1, n) * np.pi / 2) * .5 + np.linspace(-1, 1, n) * .5
    u, v = np.meshgrid(g(nu + 1), g(nv + 1), indexing='ij'); lift = slope or (lambda x, y: 0 * x)

    def plan(u, v, k=1.0):                                 # corners rounded, sides a little drawn in
        x, y = u * hx, v * hy; ex, ey = np.clip(np.abs(x) - (hx - r), 0, None), np.clip(np.abs(y) - (hy - r), 0, None); e = np.hypot(ex, ey); q = np.where(e > 1e-9, np.minimum(1, np.maximum(ex, ey) / np.maximum(e, 1e-9)), 1)
        x = np.sign(x) * (np.minimum(np.abs(x), hx - r) + ex * q); y = np.sign(y) * (np.minimum(np.abs(y), hy - r) + ey * q)
        return x * (1 - .010 * np.cos(v * 1.5) * u ** 2) * k, y * (1 - .018 * np.cos(u * 5 + seed) * v ** 2) * k
    x, y = plan(u, v); body = np.clip((1 - np.abs(u) ** 5) * (1 - np.abs(v) ** 4), 0, 1) ** .55
    z = z0 + h * .86 + (crown + h * .14) * body + .006 * noise(x, y, seed, .33) * body
    for a, b, w in dents: z = z - sag * np.exp(-((x - a) ** 2 + (y - b) ** 2) / w ** 2)
    edge = np.maximum(np.abs(u), np.abs(v)); z = z + .0035 * np.sin((x / hx * 11 if hx > hy else y / hy * 11) * 2.1 + 2 * np.sin(y * 13 + seed)) * smooth(edge, .45, .9) * (1 - smooth(edge, .93, 1))
    if tufts:
        for i in range(tufts[0]):
            for j in range(tufts[1]):
                a, b = ((i + .5) / tufts[0] * 2 - 1) * hx, ((j + .5) / tufts[1] * 2 - 1) * hy; z = z - .020 * np.exp(-np.hypot(x - a, y - b) / .032)
    z = z + lift(x, y); b = Bag(name, mat, vert); b.grid(np.stack([x, y, z], -1), inside=(0, 0, z0 - 1))
    ring = lambda A: np.concatenate([A[:-1, 0], A[-1, :-1], A[:0:-1, -1], A[0, :0:-1]]); ru, rv = ring(u), ring(v); X, Y = plan(ru, rv); zt = ring(z); m = len(X); w = .003 * np.sin(np.arange(m) * 1.3 + seed)
    rows = [np.stack([X, Y, zt], -1)]
    for t, o in ((.25, .008), (.6, .011), (1.0, .0)):
        k = 1 + (o + w * (t < 1)) / min(hx, hy) * .8; rows.append(np.stack([X * (1 + (k - 1) * min(hx, hy) / hx), Y * (1 + (k - 1) * min(hx, hy) / hy), zt * (1 - t) + (z0 + lift(X, Y)) * t], -1))
    b.grid(np.stack(rows), inside=(0, 0, z0 + h / 2), wv=True); b.done()
    c = Bag(name + '_cord', cord); c.tube(rows[0] + (0, 0, .0015), cr, 4, closed=True)
    if tassels:
        for sx in (-1, 1):
            for sy in tassels:
                p = np.array([*plan(np.array(sx * .995), np.array(sy * .995)), 0]); p[2] = z0 + h * .8 + float(lift(p[0], p[1])); d = np.array([sx * .55, sy * .65, -1.0]); d /= np.linalg.norm(d); e = np.cross(d, (.2, .9, .1)); e /= np.linalg.norm(e)
                c.lathe([(.0025, -.004), (.0028, .008), (.0085, .012), (.0095, .019), (.0055, .025), (.0060, .027), (.0095, .036), (.0125, .066), (.0002, .066)], p, 7, e, np.cross(d, e))
    c.done()


def pelt(name, surf, half, mat, count, L, W, seed=1, nu=14, nv=30, flow=None, lean=(16, 42), thick=.010, edge=.22, curl=.0, scale=.35, lump=.004, area=None, under=False, part=None):
    """Fur over the surface surf(x, v): x metres across from the spine, v 0..1 along it; half(v) is half its width there.
    flow(k, v): (across, along) direction the hair lies, k = -1..1. `edge`: share of tufts that fringe the rim."""
    r = np.random.default_rng(seed); flow = flow or (lambda k, v: (k * .8, 1 + 0 * k)); e = 1e-3

    def at(k, v): return surf(k * half(v), v)

    def frame(k, v):
        p = at(k, v); h = half(v); a = surf(k * h + e, v) - surf(k * h - e, v); b = surf(k * h, np.clip(v + e, 0, 1)) - surf(k * h, np.clip(v - e, 0, 1))
        a /= np.linalg.norm(a, axis=-1, keepdims=True); b = b - a * (a * b).sum(-1, keepdims=True); b /= np.maximum(np.linalg.norm(b, axis=-1, keepdims=True), 1e-9); return p, a, b, np.cross(a, b)
    k, v = np.meshgrid(np.sin(np.linspace(-1, 1, nu + 1) * np.pi / 2) * .4 + np.linspace(-1, 1, nu + 1) * .6, np.linspace(0, 1, nv + 1), indexing='ij'); p, a, b, n = frame(k, v)
    s = 1 if n[nu // 2, nv // 2] @ np.array([0, -.35, 1.0]) > 0 else -1; rim = np.clip(1 - np.abs(k) ** 6, 0, 1) * np.clip(np.sin(np.pi * np.clip(v, 0, 1)) * 5, 0, 1); P = p + n * s * (thick * rim + lump * rim * (noise(k * half(v), v * 1.4, seed, .12)))[..., None]
    Ls = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(at(0 * v[0], v[0]), axis=0), axis=1))]); Lv = lambda q: np.interp(q, np.linspace(0, 1, nv + 1), Ls)
    B = Wood(name, mat); B.grid(P, np.stack([k * half(v) / scale, -Lv(v) / scale], -1), flip=s < 0)
    if under:                                                 # the skin side, for pelts that can be seen from behind
        i, j = np.arange(0, nu + 1, 2), np.arange(0, nv + 1, 2); H = p[i][:, j] - n[i][:, j] * s * .004; under.grid(H, np.stack([k * half(v), Lv(v)], -1)[i][:, j], flip=s > 0)
    # tufts, laid from the tail end forward so that every row covers the roots of the next
    m = count * 3; K, Q = r.uniform(-1, 1, m), r.uniform(.0, 1, m); w = half(Q); keep = r.uniform(0, 1, m) < w / w.max(); K, Q = K[keep][:int(count * (1 - edge))], Q[keep][:int(count * (1 - edge))]
    ne = count - len(K); q = np.linspace(0, 1, 400); arc = np.concatenate([[0], np.cumsum(np.hypot(np.diff(half(q)), np.diff(Lv(q))))]); Qe = np.interp(r.uniform(0, arc[-1], ne), arc, q); K = np.r_[K, np.where(r.uniform(size=ne) < .5, -1, 1) * r.uniform(.90, 1.0, ne)]; Q = np.r_[Q, Qe]
    for z0, sg in ((.0, -1), (1.0, 1)):                       # both ends
        t = int(40 * half(np.array(z0)) / .1); K = np.r_[K, r.uniform(-1, 1, t)]; Q = np.r_[Q, np.full(t, z0)]
    p, a, b, n = frame(K, Q); n = n * s; ff = np.stack(flow(K, Q), -1).astype('f8'); out = np.abs(K) > .88
    ff[:, 0] += np.where(out, np.sign(K) * .9, 0); ff[Q < .02] = (0, -1); sn = noise(K * half(Q), Q * 1.3, seed + 9, .22); ff += np.stack([sn * .45, 0 * sn], -1) + r.normal(0, .13, ff.shape); ff /= np.linalg.norm(ff, axis=1, keepdims=True); d = a * ff[:, :1] + b * ff[:, 1:]
    c = np.cross(n, d); N = len(p); l = L * r.uniform(.65, 1.25, N) * np.where(out, .9, 1); wd = W * r.uniform(.6, 1.35, N); th = np.radians(r.uniform(*lean, N)); th = np.where(out, th * .5, th); rimk = np.clip((1 - np.abs(K)) * 6, 0, 1); p = p + n * (thick * rimk * .55)[:, None]
    sw = curl * np.sin(7 * noise(K * half(Q), Q * 1.3, seed + 5, .16) + r.normal(0, .6, N)) * l; o = r.uniform(0, 1, (N, 2)); V, NN, UV = [], [], []; tl = r.normal(0, .10, (N, 3)); fork = r.uniform(.72, 1.08, (N, 2)); part_ = r.uniform(.30, .62, (N, 2))
    for i, (t, j) in enumerate(((0, -.42), (0, .42), (.46, -.55), (.46, .06), (.46, .55), (1, -1), (1, 1))):     # a lock of hair that parts into two points
        tt = t if i < 5 else fork[:, i - 5]; w_ = j * wd if i < 5 else j * part_[:, i - 5] * wd; hk = (0, .72, .80)[(i > 1) + (i > 4)]; ang = th * (1 - .4 * t)
        cen = p + d * (l * tt * np.cos(ang))[:, None] + n * (l * np.sin(th) * hk * .9 + .001 + (.0016 if i == 3 else 0))[:, None] + c * (w_ + sw * np.sin(tt * 2.6) * .5)[:, None]
        V.append(cen); NN.append(n + c * (j * .22) - d * (.10 - .16 * t) + tl + np.array([0, 0, .1])); UV.append(np.stack([o[:, 0] + w_ / scale, o[:, 1] + l * tt / scale], -1))
    V, NN, UV = (np.stack(q, 1) for q in (V, NN, UV)); f = np.array([(0, 1, 3), (0, 3, 2), (1, 4, 3), (2, 3, 5), (3, 4, 6)]); x = np.cross(V[0, f[0, 1]] - V[0, f[0, 0]], V[0, f[0, 2]] - V[0, f[0, 0]])
    if x @ n[0] < 0: f = f[:, ::-1]
    F = (f[None] + 7 * np.arange(N)[:, None, None]).reshape(-1, 3); B.add(V.reshape(-1, 3), F.tolist(), UV.reshape(-1, 2), NN.reshape(-1, 3)); return B.done()
