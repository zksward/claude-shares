"""Upholsterer's tools for seating.py: surfaces from numpy grids, deep buttoning, piping, carving, cushions.
Pieces are modelled facing -Y, standing on z = 0, metres."""
import math
import os

import bpy
import numpy as np

import m3
import palette
from m3 import kit
from seating_art import RECT, S

TAU = math.tau
ART = m3.OWN


def needlework():
    return m3.image('seating_needlework', f'{ART}/needlework/diff.png', nor=f'{ART}/needlework/nor.png', r=f'{ART}/needlework/rough.png', bump=.8)


def knit():
    return m3.image('seating_knit', f'{ART}/knit/diff.png', nor=f'{ART}/knit/nor.png', r=f'{ART}/knit/rough.png', bump=1.0, tint=(.80, .74, .66))


def gold_thread(): return m3.solid('seating_gold_thread', (.34, .20, .07), .62, sheen=.2)


def on_sheet(name, u, v):
    """u, v 0..1 (v upwards) inside one part of the needlework sheet, kept off its border."""
    x0, y0, x1, y1 = RECT[name]; e = 3
    return np.stack([(x0 + e + u * (x1 - x0 - 2 * e)) / S, 1 - (y1 - e - v * (y1 - y0 - 2 * e)) / S], -1)


# ---- numbers -----------------------------------------------------------------------------

def smooth(x, a=0.0, b=1.0):
    t = np.clip((np.asarray(x, 'f8') - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def bump(x, c, w): return np.exp(-((np.asarray(x) - c) / w) ** 2)


def noise(x, y, seed, scale=1.0, n=5):
    """Gentle wandering, about -1 to 1."""
    r = np.random.default_rng(seed); out = 0
    for _ in range(n):
        a, f, p = r.uniform(0, TAU), r.uniform(.6, 1.7) / scale, r.uniform(0, TAU)
        out = out + np.sin((np.cos(a) * x + np.sin(a) * y) * f * TAU + p)
    return out / n * 1.5


def line(pts, n=None, closed=False, dense=16):
    """A smooth curve through pts, evenly spaced: n points, or a function of 0..1."""
    p = np.asarray(pts, 'f8'); m = len(p)
    q = np.vstack([p[-1:], p, p[:2]]) if closed else np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, m + (1 if closed else 0)):
        t = np.linspace(0, 1, dense, endpoint=False)[:, None]; a, b, c, d = q[i - 1:i + 3]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    out = np.vstack(out + [p[:1] if closed else p[-1:]])
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(out, axis=0), axis=1))])

    def f(t):
        t = np.asarray(t) * L[-1]
        return np.stack([np.interp(t, L, out[:, k]) for k in range(p.shape[1])], -1)
    f.length = L[-1]
    return f if n is None else f(np.linspace(0, 1, n, endpoint=not closed))


def turnz(p, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a); p = np.asarray(p, 'f8')
    return np.stack([p[..., 0] * c - p[..., 1] * s, p[..., 0] * s + p[..., 1] * c, p[..., 2]], -1)


def frame(P, origin, x, y):
    """Put flat shapes (x, y, height) into the world: x and y directions, height along their cross product."""
    x = np.asarray(x, 'f8'); x = x / np.linalg.norm(x); y = np.asarray(y, 'f8'); y = y - x * (y @ x); y = y / np.linalg.norm(y); z = np.cross(x, y)
    P = np.asarray(P, 'f8')
    return np.asarray(origin, 'f8') + P[..., :1] * x + P[..., 1:2] * y + P[..., 2:3] * z


# ---- meshes ------------------------------------------------------------------------------

class Bag:
    """Many small parts gathered into one object."""

    def __init__(self, name, mat, vert=True):
        self.name, self.mat, self.vert, self.v, self.f, self.uv, self.n = name, mat, vert, [], [], [], 0

    def tri(self, V, F, uv=None):
        V = np.asarray(V, 'f8').reshape(-1, 3)
        self.v.append(V); self.f.extend([tuple(int(i) + self.n for i in q) for q in F])
        self.uv.append(np.zeros((len(V), 2)) if uv is None else np.asarray(uv).reshape(-1, 2)); self.n += len(V)

    def grid(self, P, inside=None, uv=None, wu=False, wv=False, diag=None, flip=False):
        """P (nu, nv, 3). `inside`: a point or points that the outer face looks away from. diag: per quad, True cuts from (0,0) to (1,1)."""
        P = np.asarray(P, 'f8'); nu, nv = P.shape[:2]
        if inside is not None:
            N = normal(P, wu, wv); flip = float((N * (P - np.asarray(inside))).sum(-1).mean()) < 0
        idx = np.arange(nu * nv).reshape(nu, nv)
        a = np.vstack([idx, idx[:1]]) if wu else idx
        a = np.hstack([a, a[:, :1]]) if wv else a
        A, B, C, D = a[:-1, :-1], a[1:, :-1], a[1:, 1:], a[:-1, 1:]
        if diag is None:
            q = np.stack([A, B, C, D], -1).reshape(-1, 4)
            if flip: q = q[:, ::-1]
            F = q.tolist()
        else:
            d = np.asarray(diag)[..., None]
            t1 = np.where(d, np.stack([A, B, C], -1), np.stack([A, B, D], -1)).reshape(-1, 3)
            t2 = np.where(d, np.stack([A, C, D], -1), np.stack([B, C, D], -1)).reshape(-1, 3)
            F = np.vstack([t1, t2])
            if flip: F = F[:, ::-1]
            F = F.tolist()
        self.tri(P, F, uv)

    def fan(self, ring, centre, inside=None):
        """Close a ring with a point."""
        ring = np.asarray(ring); n = len(ring); V = np.vstack([ring, [centre]])
        F = [(i, (i + 1) % n, n) for i in range(n)]
        if inside is not None:
            nn = np.cross(V[F[0][1]] - V[0], V[n] - V[0])
            nn = sum(np.cross(V[b] - V[a], V[c] - V[a]) for a, b, c in F)
            if nn @ (np.asarray(centre) - np.asarray(inside)) < 0: F = [q[::-1] for q in F]
        self.tri(V, F)

    def tube(self, pts, r, sides=6, closed=False, squash=1.0, up=None, caps=True):
        """A cord along pts; r may vary along it. squash flattens it along the `up` direction."""
        p = np.asarray(pts, 'f8'); n = len(p); r = np.broadcast_to(np.asarray(r, 'f8'), n)
        T = (np.roll(p, -1, 0) - np.roll(p, 1, 0)) if closed else np.gradient(p, axis=0)
        T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)
        if up is None:
            u = np.cross(T[0], (0, 0, 1) if abs(T[0][2]) < .9 else (0, 1, 0)); U = []
            for t in T:
                u = u - t * (u @ t); u = u / max(1e-9, np.linalg.norm(u)); U.append(u)
            U = np.array(U)
        else:
            U = np.broadcast_to(np.asarray(up, 'f8'), p.shape); U = U - T * (U * T).sum(1, keepdims=True); U /= np.maximum(np.linalg.norm(U, axis=1, keepdims=True), 1e-9)
        W = np.cross(T, U); a = np.arange(sides) * TAU / sides + .3
        P = p[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * U[:, None] * squash + np.sin(a)[None, :, None] * W[:, None])
        self.grid(P, inside=p[:, None], wu=closed, wv=True)
        if caps and not closed:
            for e, s in ((0, 1), (-1, -1)):
                if r[e] > .0015: self.fan(P[e], p[e] - s * T[e] * r[e] * .5, inside=p[e] + s * T[e])

    def mould(self, pts, up, sec, scale=1.0, closed=False):
        """Run a closed section [(sideways, up)] along pts; sideways is travel cross up."""
        p = np.asarray(pts, 'f8'); T = (np.roll(p, -1, 0) - np.roll(p, 1, 0)) if closed else np.gradient(p, axis=0)
        T /= np.linalg.norm(T, axis=1, keepdims=True); U = np.broadcast_to(np.asarray(up, 'f8'), p.shape); U = U - T * (U * T).sum(1, keepdims=True); U = U / np.linalg.norm(U, axis=1, keepdims=True)
        W = np.cross(T, U); q = np.asarray(sec, 'f8'); k = np.broadcast_to(np.asarray(scale, 'f8'), len(p))[:, None, None]
        P = p[:, None] + k * (q[None, :, :1] * W[:, None] + q[None, :, 1:] * U[:, None]); m = q.mean(0)
        c = p[:, None] + k * (m[0] * W[:, None] + m[1] * U[:, None]); self.grid(P, inside=c, wu=closed, wv=True)
        if not closed:
            for e, f in ((0, 1), (-1, -2)): self.fan(P[e], c[e, 0], inside=c[f, 0])

    def shell(self, at, up, out, R, spread=105, ribs=7, thick=.016):
        """A carved scallop, solid, seen from both sides."""
        n = ribs * 4; a = np.radians(np.linspace(-spread, spread, n + 1))[:, None]; f = np.linspace(-.5, ribs - .5, n + 1)[:, None] ; r = np.array([.10, .35, .62, .85, .97, 1.0])[None]
        rib = np.abs(np.cos(np.pi * f)) ** .7; rr = R * r * (1 + .07 * rib * r ** 2) * (1 - .10 * (np.abs(a) / math.radians(spread)) ** 2); x = np.cross(np.asarray(up, 'f8'), np.asarray(out, 'f8'))
        h = thick * (.35 + .65 * rib * r ** .5) * np.array([1.2, 1.1, 1.0, 1.15, .9, .0])[None]
        for s in (1, -1):
            P = frame(np.stack([rr * np.sin(a), rr * np.cos(a), h * (s if s > 0 else -.6)], -1), at, x, up); self.grid(P, inside=np.asarray(at) - np.asarray(out, 'f8') * s)

    def lathe(self, prof, at=(0, 0, 0), sides=12, x=(1, 0, 0), y=(0, 1, 0)):
        a = np.arange(sides) * TAU / sides; r, z = np.asarray(prof, 'f8').T; tip = None
        if r[-1] < .001: tip, r, z = z[-1], r[:-1], z[:-1]  # close it with a point
        P = np.stack([r[:, None] * np.cos(a), r[:, None] * np.sin(a), np.broadcast_to(z[:, None], (len(r), sides))], -1)
        self.grid(frame(P, at, x, y), inside=frame(np.stack([z * 0, z * 0, z * .98 + z.mean() * .02], -1), at, x, y)[:, None], wv=True)
        if tip is not None: self.fan(frame(P[-1], at, x, y), frame([0, 0, tip], at, x, y), inside=frame([0, 0, z[0] - .01], at, x, y))

    def leaf(self, at, x, out, L, W, curl=.35, n=8, m=4, lobes=3.5, thick=.4, cup=0.0, side=0.0):
        """An acanthus leaf lying from `at` along x, its face to `out`; the tip curls up."""
        y = np.cross(np.asarray(out, 'f8'), np.asarray(x, 'f8'))
        t = np.linspace(0, 1, n + 1)[:, None]; j = np.linspace(-1, 1, m + 1)[None]
        w = W * np.sin(np.pi * np.clip(t * .93 + .07, 0, 1) ** .75) ** .8 * (1 - .24 * np.abs(np.cos(lobes * np.pi * t)) * np.abs(j) ** 2)
        h = W * thick * (1 - np.abs(j) ** 2.2) * (np.sin(np.pi * np.clip(t * .9 + .1, 0, 1)) ** .5 + .15) - W * .24 * bump(j, 0, .16) * (1 - t) - W * .10 * np.abs(np.sin(lobes * np.pi * t)) * np.abs(j)
        h = h * np.clip(t * 7 + .1, 0, 1)
        a = curl * 3 * t ** 2; X = L * (t - .25 * curl * t ** 3); Z = L * curl * .45 * t ** 2.4
        P = np.stack([X + 0 * w, w * j + side * L * t ** 2, h + Z - cup * w * np.abs(j)], -1)
        self.grid(frame(P, at, x, y), flip=False)

    def volute(self, c, x, y, r0, r1, turns, w0, w1, start=0.0, sides=6, n=None, lead=None, zs=1):
        """A carved scroll: a tapering spiral round c in the plane of x and y, after an optional run-in of points."""
        n = n or int(12 * turns) + 4; t = np.linspace(0, 1, n); a = start + t * turns * TAU; r = r0 * (r1 / r0) ** t
        P = frame(np.stack([r * np.cos(a), r * np.sin(a), zs * .4 * (w0 - w1) * t], -1), c, x, y); w = w0 + (w1 - w0) * t ** .8
        if lead is not None:
            lead = np.asarray(lead, 'f8'); P = np.vstack([lead, P]); w = np.concatenate([np.linspace(w0 * .9, w0, len(lead)), w])
        self.tube(P, w, sides, up=np.cross(np.asarray(x, 'f8'), np.asarray(y, 'f8')), squash=.9)
        b = [(w1 * 2.0, 0), (w1 * 1.9, w1 * .9), (w1 * 1.1, w1 * 1.7), (.0002, w1 * 1.9)]
        self.lathe(b, frame([0, 0, zs * .3 * w0], c, x, y), 8, *((x, y) if zs > 0 else (y, x)))

    def done(self):
        me = bpy.data.meshes.new(self.name); V = np.vstack(self.v)
        me.from_pydata(V.tolist(), [], self.f)
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
        uv = np.vstack(self.uv); vi = np.empty(len(me.loops), 'i4'); me.loops.foreach_get('vertex_index', vi)
        me.uv_layers.new(name='uv').data.foreach_set('uv', uv[vi].astype('f4').ravel())
        me.update(); me.materials.append(self.mat)
        o = kit.link(bpy.data.objects.new(self.name, me))
        if self.vert: o['lm'] = 'vert'
        return o


def normal(P, wu=False, wv=False):
    def d(ax, w):
        return (np.roll(P, -1, ax) - np.roll(P, 1, ax)) if w else np.gradient(P, axis=ax)
    N = np.cross(d(0, wu), d(1, wv)); return N / np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9)


def one(name, P, mat, inside, vert=True, **k):
    b = Bag(name, mat, vert); b.grid(P, inside, **k); return b.done()


# ---- deep buttoning ----------------------------------------------------------------------

def tuft(x, y, A, B, x0, x1, y0, y1, seed=1, lift=.22, pit=.5, pow_=2.3, r0=.020):
    """Height 0..1 of deep buttoning. x, y count half-diamonds: buttons sit where x + y is even, inside x0..x1, y0..y1. Outside that
    the last row's pleats run straight out to the edge, as they do over the roll of a back. Creases fall exactly on grid lines
    and diagonals when the grid divides a half-diamond evenly. Returns height, crease-following diagonals."""
    xc, yc = np.clip(x, x0, x1), np.clip(y, y0, y1)
    p, q = (xc + yc) / 2, (xc - yc) / 2
    ip, iq = np.floor(p + 1e-6), np.floor(q + 1e-6); fp, fq = np.clip(p - ip, 0, 1), np.clip(q - iq, 0, 1)
    w = lambda f: np.clip(1 - np.abs(2 * f - 1) ** pow_, 0, 1) ** .62
    rnd = np.abs(np.sin(ip * 127.1 + iq * 311.7 + seed * 17.3) * 43758.5) % 1
    h = np.sqrt(w(fp) * w(fq)) * (.80 + .26 * rnd) * (1 - lift * .5) + lift * .5 * (np.sin(np.pi * fp) + np.sin(np.pi * fq))
    bp, bq = np.round(p), np.round(q); d = np.hypot((x - bp - bq) * A, (y - bp + bq) * B)
    h = h - pit * np.exp(-(d / r0) ** 2)
    # fine pulls that run out from each button
    ang = np.arctan2((y - bp + bq) * B, (x - bp - bq) * A)
    h = h + .05 * np.sin(ang * 5 + rnd * 6) * np.exp(-((d - .028) / .016) ** 2)
    mid = lambda a: (a[:-1, :-1] + a[1:, 1:]) / 2
    cp, cq = mid(p), mid(q)
    diag = np.abs(cq - np.round(cq)) < 1e-4  # crease along (1,1)
    anti = np.abs(cp - np.round(cp)) < 1e-4
    rest = np.abs(cq - np.round(cq)) < np.abs(cp - np.round(cp))  # and beside a crease, run along it
    return h, np.where(diag, True, np.where(anti, False, rest))


def buttoned(name, base, nx, ny, A, B, mat, inside, D=.03, k=6, x0=1, x1=None, y0=1, y1=None, seed=1, edge=(0, 0, 0, 0), buttons=None, kx=None, extra=None, par=0, br=.0115, sink=.06, **tk):
    """base(u, v) gives points for u, v in 0..1; nx by ny half-diamonds. edge: metres over which the stuffing thins at u0, u1, v0, v1."""
    x1, y1 = nx - 1 if x1 is None else x1, ny - 1 if y1 is None else y1
    x, y = np.meshgrid(np.linspace(0, nx, nx * (kx or k) + 1), np.linspace(0, ny, ny * k + 1), indexing='ij')
    P = base(x / nx, y / ny); N = normal(P)
    inside = inside(x / nx, y / ny) if callable(inside) else inside
    s = 1 if (N * (P - np.asarray(inside))).sum(-1).mean() > 0 else -1
    N = N * s
    h, diag = tuft(x + par, y, A, B, x0 + par, x1 + par, y0, y1, seed, **tk)
    f = np.ones_like(h)
    for e, d in zip(edge, (x * A, (nx - x) * A, y * B, (ny - y) * B)):
        if e: f = f * (.01 + .99 * smooth(d, 0, e) ** .7)
    Q = P + N * (h * f * D)[..., None]
    if extra is not None: Q = Q + N * extra(x / nx, y / ny)[..., None]
    b = Bag(name, mat); b.grid(Q, inside=None, diag=diag, flip=s < 0); o = b.done()
    B_ = buttons or Bag(name + '_buttons', mat)
    kk = kx or k
    for i in range(int(math.ceil(x0)), int(x1) + 1):
        for j in range(int(math.ceil(y0)), int(y1) + 1):
            if (i + j + par) % 2 == 0:
                n = N[i * kk, j * k]; c = P[i * kk, j * k] + n * (-tk.get('pit', .5) * D * sink + .001); t = np.cross(n, (0, 0, 1) if abs(n[2]) < .9 else (0, 1, 0))
                B_.lathe([(br * 1.02, -.002), (br, .003), (br * .62, .0062), (.0002, .0072)], c, 6, t, np.cross(n, t))
    if buttons is None: B_.done()
    return o


# ---- small parts -------------------------------------------------------------------------

def nails(bag, pts, normal_, step=.0235, r=.0064):
    """Brass-headed nails in a row, never perfectly spaced."""
    f = line(pts); n = max(2, int(f.length / step)); g = np.random.default_rng(int(f.length * 1e5) % 9999)
    P = f((np.arange(n) + .5) / n); N = np.broadcast_to(np.asarray(normal_, 'f8'), P.shape)
    for p, q in zip(P, N):
        q = q / np.linalg.norm(q); t = np.cross(q, (.3, .2, .9)); t /= np.linalg.norm(t); r_ = r * g.uniform(.94, 1.06)
        bag.lathe([(r_, -.0006), (r_ * .72, r_ * .5), (.0002, r_ * .74)], p + t * g.normal(0, .0005), 5, t, np.cross(q, t))


def band(bag, pts, out, part='gimp', h=.013, lift=.0015, per=.0135, down=(0, 0, -1), droop=None):
    """Flat trimming from the sheet along pts (its middle for gimp, its top for fringe). out: which way it faces."""
    p = np.asarray(pts, 'f8'); d = np.broadcast_to(np.asarray(down, 'f8'), p.shape); o = np.broadcast_to(np.asarray(out, 'f8'), p.shape)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); x0, y0, x1, y1 = RECT[part]; u = L / per * (32 / S)
    a, b = p - d * h / 2 + o * lift, p + d * h / 2 + o * lift
    uv = np.stack([np.stack([u, u * 0 + 1 - (y0 + .5) / S], -1), np.stack([u, u * 0 + 1 - (y1 - .5) / S], -1)], 1)
    bag.grid(np.stack([a, b], 1), inside=(p - o)[:, None], uv=uv)


def fringe(bag, pts, out, h=.085, seed=3, step=.011):
    """Bullion fringe: cords hung side by side in soft clumps, slightly ragged below, with its own braid on top."""
    f = line(pts); n = int(f.length / step); t = np.linspace(0, 1, n + 1); p = f(t); g = np.random.default_rng(seed)
    o = np.stack([np.interp(t, np.linspace(0, 1, len(out)), np.asarray(out)[:, k]) for k in range(3)], -1); o /= np.linalg.norm(o, axis=1, keepdims=True)
    T = np.gradient(p, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    s = t * f.length; wave = .005 * np.sin(s * 60 + 2 * np.sin(s * 11)) ; zig = np.where(np.arange(n + 1) % 2, .0035, -.0015)
    x0, y0, x1, y1 = RECT['fringe']; u = np.arange(n + 1) * (8 * 1.5) / S
    rows, uv = [], []
    for v in (0, .45, 1):
        z = h * v + (g.uniform(-.006, .003, n + 1) if v == 1 else 0)
        rows.append(p + o * (.004 + (zig + wave * v) * (v > 0) + .004 * v)[:, None] + T * (g.normal(0, .0016, n + 1) * v)[:, None] - np.stack([0 * s, 0 * s, 0 * s + z], -1))
        uv.append(np.stack([u, 0 * u + 1 - (y0 + 1 + v * (y1 - y0 - 3)) / S], -1))
    bag.grid(np.stack(rows, 1), inside=(p - o)[:, None], uv=np.stack(uv, 1))
    band(bag, f(np.linspace(0, 1, max(8, n // 4))), np.stack([np.interp(np.linspace(0, 1, max(8, n // 4)), t, o[:, k]) for k in range(3)], -1), 'gimp', .015, .008)


def cabriole(bag, at, out, h, knee=.036, big=1.0, leaf=True, back=False):
    """A carved S-leg: `out` is the way its knee points."""
    o = np.array([*out, 0.0]); o /= np.linalg.norm(o); at = np.array([at[0], at[1], 0.0]); n = 13; t = np.linspace(0, 1, n)
    off = np.interp(t, [0, .07, .2, .42, .72, .9, 1], [.030, .026, .000, -.006, .020, .026, .018]) * big
    off = off if not back else -off * .6 + .055 * big * (1 - t) ** 2
    r = np.interp(t, [0, .03, .08, .16, .3, .5, .75, .9, 1], [.018, .026, .027, .019, .0155, .0185, .031, knee, knee * .98]) * big
    p = at + o * off[:, None] + np.stack([0 * t, 0 * t, t * h], -1); s = np.cross((0, 0, 1), o)
    a = np.arange(10) * TAU / 10; sq = 1 / np.maximum(np.abs(np.cos(a)) ** 5 + np.abs(np.sin(a)) ** 5, .0001) ** .2 * .92 + 0
    k = smooth(t, .5, 1)[:, None]; rr = r[:, None] * (1 + (sq - 1) * k)
    P = p[:, None] + rr[..., None] * (np.cos(a + .785)[None, :, None] * o + np.sin(a + .785)[None, :, None] * s)
    bag.grid(P, inside=p[:, None], wv=True); bag.fan(P[0], p[0] - (0, 0, .001), inside=p[1]); bag.fan(P[-1], p[-1] + (0, 0, .001), inside=p[-2])
    if leaf:
        z = h * .97; q = at + o * (.018 * big + knee * big * .80) + (0, 0, z)
        bag.leaf(q, (-.10 * o[0], -.10 * o[1], -1), o, h * .62, knee * big * .62, .10, 7, 4, 3.5, .35, cup=.35)
        for e in (-1, 1):
            bag.leaf(q + s * e * knee * big * .46 - o * .019, (.0 - .25 * o[0] + s[0] * e * .25, -.25 * o[1] + s[1] * e * .25, -1), o + s * e * .8, h * .36, knee * big * .38, .15, 5, 2, 2.5, .35)


def turned(bag, metal, at, h, r=.03, lean=(0, 0), sides=11):
    """A ring-turned leg on a brass caster."""
    c = .052; H = h - c
    pr = [(.42, 0), (.46, .02), (.50, .10), (.44, .13), (.62, .16), (.62, .19), (.50, .21), (.72, .40), (.98, .62), (1.02, .70), (.80, .78), (.66, .80), (.95, .83), (.95, .87), (.70, .90), (1.05, .94), (1.08, 1.0)]
    x = np.array([1, 0, lean[0]], 'f8'); y = np.array([0, 1, lean[1]], 'f8')
    bag.lathe([(a * r, b * H) for a, b in pr], (at[0], at[1], c), sides)
    metal.lathe([(r * .30, -.012), (r * .62, -.006), (r * .60, .022), (r * .52, .026)], (at[0], at[1], c), 8)
    metal.lathe([(.004, -.008), (.016, -.0075), (.019, -.004), (.019, .004), (.016, .0075), (.004, .008)], (at[0] + .008, at[1] + .004, .019), 8, (0, .35, 1), (1, -.4, .1))
    for e in (-1, 1):
        metal.tube([(at[0] + e * .002, at[1] + e * .010, c - .008), (at[0] + .006, at[1] + .002 + e * .011, .03), (at[0] + .008, at[1] + .004 + e * .010, .018)], .0028, 4)


def cushion(name, at, face, up, w, h, T, mat, part=None, seed=1, n=15, cord=None, tassels=False, chop=0.0, sag=.0, bend=0.0, rot=0, mirror=False):
    """A feather cushion: pulled-in sides, eared corners, wrinkles off the seam, slumped and dented. `at` is its middle,
    `face` the way its good side looks. part: which needlework it wears. bend: how it folds round what it leans on."""
    g = np.sin(np.linspace(-1, 1, n) * np.pi / 2) * .55 + np.linspace(-1, 1, n) * .45
    u, v = np.meshgrid(g, g, indexing='ij'); f = np.asarray(face, 'f8'); f /= np.linalg.norm(f); up = np.asarray(up, 'f8'); x = np.cross(up, f)
    c = math.cos(math.radians(rot)), math.sin(math.radians(rot)); x = x / np.linalg.norm(x); y = np.cross(f, x); x, y = x * c[0] + y * c[1], y * c[0] - x * c[1]
    body = np.clip((1 - u ** 2) * (1 - v ** 2), 0, 1) ** .40; seam = np.maximum(np.abs(u), np.abs(v))
    pull = lambda a, b: a * (1 - .085 * (1 - b ** 2) * np.abs(a) ** 3)
    slack = lambda a, b: .010 * np.sin(b * 5.3 + a * 2 + seed) * (1 - b ** 2)  # no side of an old cushion is straight
    X, Y = (pull(u, v) + slack(u, v)) * w / 2, (pull(v, u) + slack(v, u)) * h / 2
    out = Bag(name, mat); mid = np.asarray(at, 'f8')

    def place(X, Y, Z):
        # weight settles: fuller below, slack above; a dent where somebody's hand or back has been
        Y2 = Y - sag * h * (Y / h + .5) ** 2 * (1 - .4 * (2 * X / w) ** 2) * 1.0
        Z = Z - bend * ((2 * X / w) ** 2) * w * .5
        return frame(np.stack([X, Y2, Z], -1), mid, x, y)
    for s in (1, -1):
        low = 1 + .22 * (-v) * (1 - u ** 2)
        wr = np.clip(1 - seam, 0, 1) ** .5 * seam ** 2
        ang = np.arctan2(v, u); z = T / 2 * body * low
        z = z + T * .045 * wr * (1 - smooth(seam, .8, 1)) * np.sin(ang * 9 + 3 * np.sin(ang * 2 + seed) + seed) * (1 + noise(u, v, seed + s, .9))
        z = z + T * .12 * noise(u, v, seed * 3 + s, .62) * body * (1 - seam ** 4)
        z = z + .10 * T * (np.exp(-((np.abs(u) - np.abs(v)) / .16) ** 2) * seam ** 3 * (1 - seam ** 6))  # ridge to the ears
        z = z * (1 - .75 * chop * np.exp(-(u / .34) ** 2) * smooth(v, -.45, .9))
        uu, vv = (u * .5 + .5), (v * .5 + .5)
        uv = on_sheet(part, 1 - uu if mirror else uu, vv) if part else None
        out.grid(place(X, Y, z * s), inside=mid - f * s * T * .8, uv=uv)
    edge = np.concatenate([np.stack([g[:-1], -np.ones(n - 1)], -1), np.stack([np.ones(n - 1), g[:-1]], -1), np.stack([-g[:-1], np.ones(n - 1)], -1), np.stack([-np.ones(n - 1), -g[:-1]], -1)])
    E = place((pull(edge[:, 0], edge[:, 1]) + slack(edge[:, 0], edge[:, 1])) * w / 2, (pull(edge[:, 1], edge[:, 0]) + slack(edge[:, 1], edge[:, 0])) * h / 2, 0 * edge[:, 0])
    o = out.done(); cm = cord or mat; b = Bag(name + '_piping', cm)
    b.tube(E, .0048 if cord is None else .0058, 4, closed=True); 
    if tassels:
        for sx in (-1, 1):
            for sy in (-1, 1):
                p = place(np.array(sx * w / 2 * .985), np.array(sy * h / 2 * .985), np.array(0.)); q = p - mid; q /= np.linalg.norm(q)
                d = q * .35 + np.array([0, 0, -1.0]) + f * .35; d /= np.linalg.norm(d); e = np.cross(d, (.2, .9, .1)); e /= np.linalg.norm(e)
                if tassels == 'low' and p[2] < mid[2]: d = q + f * .5; d /= np.linalg.norm(d); e = np.cross(d, (.2, .1, .9)); e /= np.linalg.norm(e)
                b.lathe([(.0022, -.004), (.0025, .006), (.0085, .010), (.0095, .017), (.0055, .023), (.0060, .025), (.0095, .034), (.0120, .062), (.0115, .066), (.0002, .063)], p, 8, e, np.cross(d, e))
    b.done()
    return o


# ---- upholstery that several pieces share --------------------------------------------------

def rolled(z0, ztop, R, zb, lean=.0, tuck=58, thick=None):
    """Section of a rolled arm: (outward, up) from the seat, over the roll, to where the outside is tacked; and the outside below."""
    c = (R + lean, ztop - R); a = np.radians(np.linspace(178, -tuck, 12))
    top = [(0, z0), (lean * .3, (z0 + c[1]) / 2)] + [(c[0] + R * math.cos(q), c[1] + R * math.sin(q)) for q in a]
    x, z = top[-1]; w = thick or c[0] + .2 * R
    return np.array(top), np.array([(x - .002, z + .004), (w - .004, z - .045), (w, (z + zb) / 2 - .02), (w, zb)]), np.array(c)


def facing(bag, prof, place, inside, rows=14, cols=5, puff=.012, nbtn=None):
    """Fill a section's outline as a padded front: place(a, z, puffed) gives points."""
    q = line(prof, 240); z = np.linspace(q[:, 1].min() + 1e-4, q[:, 1].max() - 1e-4, 160); g = np.sin(np.linspace(-1, 1, rows + 1) * np.pi / 2); zz = z[0] + (g * .5 + .5) * (z[-1] - z[0])
    lo, hi = [], []
    for h in zz:
        i = np.where((q[:-1, 1] - h) * (q[1:, 1] - h) <= 0)[0]; e = [q[k, 0] + (q[k + 1, 0] - q[k, 0]) * (h - q[k, 1]) / (q[k + 1, 1] - q[k, 1] + 1e-12) for k in i]
        lo.append(min(e)); hi.append(max(e))
    j = np.sin(np.linspace(-1, 1, cols + 1) * np.pi / 2); lo, hi = np.array(lo)[:, None], np.array(hi)[:, None]
    a = lo + (hi - lo) * (j * .5 + .5); Z = np.broadcast_to(zz[:, None], a.shape)
    b = puff * np.clip((1 - j ** 4) * (1 - g[:, None] ** 6), 0, 1) ** .5
    bag.grid(place(a, Z, b), inside=inside)


def loose_cushion(name, outline, z0, h, mat, seed=1, crown=.03, sag=.02, piping=True, vert=False, rings=6, cord=None, dents=((0, .0, .2),)):
    """A box cushion on the seat: outline [(x, y)], z0 its underside, h its thickness at the edge."""
    f = line(outline, closed=True); n = max(40, int(f.length / .042)); E = f(np.linspace(0, 1, n, endpoint=False)); c = (E.min(0) + E.max(0)) / 2; b = Bag(name, mat, vert); loops = []
    for r in np.linspace(.0, 1, rings + 1)[1:] ** .8:
        p = c + (E - c) * r; z = z0 + h + crown * (1 - r ** 2.6)
        for x, y, w in dents: z = z - sag * np.exp(-((p[:, 0] - x) ** 2 + (p[:, 1] - y) ** 2) / w ** 2)
        a = np.arctan2(p[:, 1], p[:, 0]); z = z + .005 * noise(p[:, 0], p[:, 1], seed, .28) + .004 * smooth(r, .4, .9) * (r < .99) * np.sin(a * 17 + 3 * np.sin(3 * a))
        loops.append(np.column_stack([p, z]))
    top = loops[-1]
    for k, o in ((.25, .009), (.6, .012), (1.0, .0)):
        d = E - c; d /= np.linalg.norm(d, axis=1, keepdims=True); q = E + d * (o + .003 * np.sin(np.arange(n) * 1.1))[:, None] if k < 1 else E
        loops.append(np.column_stack([q, top[:, 2] * (1 - k) + z0 * k]))
    b.grid(np.stack(loops), inside=np.array([c[0], c[1], z0 - .1]), wv=True)
    mid = np.array([c[0], c[1], loops[0][:, 2].mean() + .001]); b.fan(loops[0], mid, inside=mid - (0, 0, 1)); o = b.done()
    if piping:
        q = Bag(name + '_piping', cord or mat); q.tube(top + (0, 0, .001), .0055, 5, closed=True); q.tube(np.column_stack([E, 0 * E[:, 0] + z0 + .004]), .005, 3, closed=True); q.done()
    return o
