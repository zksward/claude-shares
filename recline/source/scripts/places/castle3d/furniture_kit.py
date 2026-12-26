"""Joiner's and carver's tools for furniture.py. Pieces are modelled facing -Y, standing on z = 0, metres.
Wood keeps its own UVs, so that the grain of every single board runs along that board, however many share one object."""
import contextlib
import math

import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt, tessellate_polygon

import place  # noqa: F401
import m3
import palette  # noqa: F401
from m3 import kit
from seating_kit import TAU, line, noise, smooth, bump  # noqa: F401
from furniture_art import OUT as ART, RECT, S

OAK = dict(tint=(.30, .20, .135), sat=.75, bump=.8)


def oak(): return m3.tile('furniture_oak', f'{ART}/oak', 1.0, tint=(.265, .188, .132), sat=.75, rough=.0, bump=.8, uv='uv', coat=.12)       # boards, with the grain where we put it
def worn(): return m3.tile('furniture_worn', f'{ART}/oak', 1.0, tint=(.385, .282, .200), sat=.75, rough=-.03, bump=.8, uv='uv', coat=.10)    # table tops and seats, rubbed paler by use
def carved(): return m3.tile('furniture_carved', f'{ART}/oak', 1.0, tint=(.228, .156, .107), sat=.75, rough=-.06, bump=.8, uv='uv', coat=.2)
def boxed(): return m3.tile('furniture_sculpt', f'{ART}/oak', 1.0, tint=(.228, .156, .107), sat=.75, rough=-.08, bump=.8, grain=True, coat=.2)  # curly carving
def fur(k='grey'):
    t = dict(grey=(.62, .60, .59), brown=(.46, .285, .175))[k]
    return m3.tile('furniture_fur_' + k, f'{ART}/fur', 1.0, tint=t, sat=.75, rough=.1, bump=.8, uv='uv', sheen=.12)
def fleece(): return m3.tile('furniture_fleece', f'{ART}/fleece', 1.0, tint=(.95, .92, .87), sat=.75, rough=.1, bump=.8, uv='uv', sheen=.10)
def covers(): return m3.image('furniture_covers', f'{ART}/covers/diff.png', nor=f'{ART}/covers/nor.png', r=f'{ART}/covers/rough.png', bump=.8)
def velvet(name, tint): return m3.tile('furniture_velvet_' + name, 'velour_velvet', .5, tint=tint, sat=0, rough=.1, bump=.5, sheen=.35)
def blue(): return velvet('blue', (.040, .062, .150))
def green(): return velvet('green', (.036, .085, .046))
def gold(): return m3.solid('furniture_gold_thread', (.36, .22, .075), .60, sheen=.2)


def on_cover(name, u, v):
    x0, y0, x1, y1 = RECT[name]; e = 5
    return np.stack([(x0 + e + u * (x1 - x0 - 2 * e)) / S, 1 - (y1 - e - v * (y1 - y0 - 2 * e)) / S], -1)


def T(at=(0, 0, 0), turn=0.0, tilt=0.0, lean=0.0, scale=1.0):
    """Leaned about Y, tilted about X, turned about Z (degrees), then moved to `at`."""
    a, b, c = (math.radians(q) for q in (turn, tilt, lean))
    Z = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    X = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
    Y = np.array([[math.cos(c), 0, math.sin(c)], [0, 1, 0], [-math.sin(c), 0, math.cos(c)]])
    s = np.ones(3) * scale; M = np.eye(4); M[:3, :3] = Z @ X @ Y @ np.diag(s); M[:3, 3] = at
    return M


def axes(at, x, y, z):
    M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, z, at
    return M


def fill(loops):
    """Triangles between an outline and its holes, as indices into all their points in a row."""
    A = np.vstack(loops); E = []; b = 0
    for p in loops: E += [(b + i, b + (i + 1) % len(p)) for i in range(len(p))]; b += len(p)
    v, _, f, ov, _, _ = delaunay_2d_cdt([Vector(p) for p in A], E, [], 0, 1e-7); v = np.array([tuple(p) for p in v]); f = np.array(f); c = v[f].mean(1); inn = np.zeros(len(c), bool)
    for a, e in E:
        (x0, y0), (x1, y1) = A[a], A[e]; hit = (y0 > c[:, 1]) != (y1 > c[:, 1]); inn ^= hit & (c[:, 0] < (x1 - x0) * (c[:, 1] - y0) / (y1 - y0 if y1 != y0 else 1) + x0)
    m = [o[0] if o else 0 for o in ov]; assert all(ov), 'an outline crosses itself'
    return [tuple(m[i] for i in t) for t in f[inn]]


class Wood:
    """Boards, mouldings and carving in one material, gathered into one object. lit: 'vert' for small and dense things, 'map' for broad faces."""

    def __init__(self, name, mat, lit='vert', crease=40, seed=None):
        self.name, self.mat, self.lit, self.crease = name, mat, lit, crease
        self.g = np.random.default_rng(m3.zlib.crc32(name.encode()) if seed is None else seed)
        self.M = np.eye(4); self.v, self.n, self.uv, self.f, self.count = [], [], [], [], 0

    @contextlib.contextmanager
    def at(self, *a, **k):
        old = self.M; self.M = old @ (a[0] if a and isinstance(a[0], np.ndarray) and a[0].shape == (4, 4) else T(*a, **k))
        yield self
        self.M = old

    def add(self, v, f, uv, n=None):
        """n: a normal for each vertex, or None to have them worked out, edges sharper than `crease` staying sharp."""
        v = np.asarray(v, 'f8'); A = self.M[:3, :3]; p = v @ A.T + self.M[:3, 3]
        if n is None: n = np.zeros_like(p)
        else:
            n = np.asarray(n, 'f8') @ np.linalg.inv(A); n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        self.v.append(p); self.n.append(n); self.uv.append(np.asarray(uv, 'f8'))
        fl = np.linalg.det(A) < 0
        self.f += [tuple(int(i) + self.count for i in (q[::-1] if fl else q)) for q in f]; self.count += len(p)

    def off(self): return self.g.uniform(0, 1, 2)

    def box(self, lo, hi, ch=.004, grain=None, skip='', wob=0.0, taper=None):
        """A board with every edge eased; its light rolls over the edges like a worn arris. skip: hidden sides, of 'xXyYzZ'.
        wob: how far its corners stray. taper: (dx, dy) by which the top is narrower on each side."""
        lo, hi = np.minimum(lo, hi).astype('f8'), np.maximum(lo, hi).astype('f8')
        for q in skip: (lo if q.islower() else hi)['xyz'.index(q.lower())] += (-1 if q.islower() else 1) * min(1.8 * ch, .010)   # hidden ends run on into their neighbour, so that eased edges leave no slit
        h = (hi - lo) / 2; c = (hi + lo) / 2; b = min(ch, *(h * .8))
        long = int(np.argmax(h)) if grain is None else 'xyz'.index(grain); o = self.off()
        v, n, uv, ix = [], [], [], {}; st = self.g.normal(0, wob, (8, 3)) if wob else np.zeros((8, 3))
        for ax in range(3):
            i, j = [q for q in range(3) if q != ax]; a_, b_ = (i, j) if j != long else (j, i)   # u runs along the grain
            if long == ax: a_, b_ = i, j
            for s in (-1, 1):
                for p in (-1, 1):
                    for q in (-1, 1):
                        g = [0, 0, 0]; g[ax], g[i], g[j] = s, p, q; g = tuple(g); w = c + h * g
                        w[i] -= p * b; w[j] -= q * b; ix[ax, g] = len(v); w = w + st[(g[0] > 0) * 4 + (g[1] > 0) * 2 + (g[2] > 0)]
                        if taper and g[2] > 0: w[0] -= g[0] * taper[0]; w[1] -= g[1] * taper[1]
                        v.append(w); e = [0, 0, 0]; e[ax] = s; n.append(e)
                        uv.append((w[a_] + o[0] + .17 * ax, w[b_] + o[1] + .31 * ax) if long != ax else (w[a_] * .35 + o[0], w[b_] + o[1]))
        v = np.array(v); f = []; gone = {('xyz'.index(q.lower()), -1 if q.islower() else 1) for q in skip}

        def face(ids):
            p = v[ids]; m = np.cross(p[1] - p[0], p[2] - p[0]); f.append(tuple(ids if m @ (p.mean(0) - c) > 0 else ids[::-1]))
        for ax in range(3):
            i, j = [q for q in range(3) if q != ax]

            def G(s, p, q): t = [0, 0, 0]; t[ax], t[i], t[j] = s, p, q; return tuple(t)
            for s in (-1, 1):
                if (ax, s) not in gone: face([ix[ax, G(s, *q)] for q in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
            for p in (-1, 1):
                for q in (-1, 1):
                    if (i, p) not in gone and (j, q) not in gone: face([ix[i, G(-1, p, q)], ix[i, G(1, p, q)], ix[j, G(1, p, q)], ix[j, G(-1, p, q)]])
        for g in ((a, d, e) for a in (-1, 1) for d in (-1, 1) for e in (-1, 1)):
            if not any((q, g[q]) in gone for q in range(3)): face([ix[q, g] for q in range(3)])
        self.add(v, f, uv, n)

    def plate(self, out, y0, y1, ch=.004, holes=(), grain='z', back=True, front=True):
        """A board sawn to an outline [(x, z)], its good face at y0 looking to -Y, thickness to y1, edges eased."""
        o = self.off(); loops = [np.asarray(q, 'f8') for q in (out, *holes)]; V, N, U, F = [], [], [], []; base = 0; inset = []
        area = lambda p: .5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
        loops = [p if (area(p) > 0) == (k == 0) else p[::-1] for k, p in enumerate(loops)]   # solid always on the left
        uvf = (lambda p: np.c_[p[:, 1] + o[0], p[:, 0] + o[1]]) if grain == 'z' else (lambda p: p + o)
        for p in loops:
            a = p - np.roll(p, 1, 0); b = np.roll(p, -1, 0) - p; a /= np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-9); b /= np.maximum(np.linalg.norm(b, axis=1, keepdims=True), 1e-9)
            na, nb = np.c_[a[:, 1], -a[:, 0]], np.c_[b[:, 1], -b[:, 0]]; m = na + nb; m /= np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9); m /= np.maximum(.5, (m * na).sum(1))[:, None]
            inset.append(p - m * ch); k = len(p); s = np.sign(y1 - y0)
            L = np.concatenate([[0], np.cumsum(np.linalg.norm(b * 1, axis=1) * 0 + np.linalg.norm(np.roll(p, -1, 0) - p, axis=1))])
            for i in range(k):                              # the edge, one strip per side: front ease, thickness, back ease
                j = (i + 1) % k; e = nb[i]; bend = (nb[i] @ na[i] > .8, nb[j] @ na[j] > .8)
                for q, w in ((i, 0), (j, 1)):
                    nn = m[q] / np.linalg.norm(m[q]) if bend[w] else e
                    P = [(*inset[-1][q], y0), (*p[q], y0 + s * ch), (*p[q], y1 - s * ch * back), (*inset[-1][q], y1)]
                    V += [(x, y, z) for x, z, y in P]; N += [(0, -s, 0), (nn[0], 0, nn[1]), (nn[0], 0, nn[1]), (0, s, 0)]
                    l = L[i + w]; al = abs(b[i][1 if grain == 'z' else 0]) > .5; U += [(l + o[0], y * 1.0 + o[1]) if al else (y * .5 + o[0], l + o[1]) for x, z, y in P]
                F += [q if s < 0 else q[::-1] for q in ((base + r, base + r + 4, base + r + 5, base + r + 1) for r in ((0, 1, 2) if back else (0, 1)))]; base += 8
        T3 = fill(inset); A = np.vstack(inset)
        for y, d, on in ((y0, -1, front), (y1, 1, back)):
            if not on: continue
            s = np.sign(y1 - y0) * d; V += [(x, y, z) for x, z in A]; N += [(0, s, 0)] * len(A); U += uvf(A).tolist()
            for t in T3:
                a, b, c = A[list(t)]; ccw = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
                if abs(ccw) < 1e-10: continue
                F.append(tuple(base + i for i in (t if (ccw > 0) == (s < 0) else t[::-1])))
            base += len(A)
        self.add(V, F, U, N)

    def grid(self, P, uv, wu=False, wv=False, inside=None, flip=False, normals=None):
        """P (nu, nv, 3); uv the same shape, 2."""
        P = np.asarray(P, 'f8'); nu, nv = P.shape[:2]
        if wu: P = np.concatenate([P, P[:1]]); uv = np.concatenate([uv, uv[:1] + [[[1e-9, 0]]]]) if uv.shape[0] == nu else uv
        if wv: P = np.concatenate([P, P[:, :1]], 1); uv = np.concatenate([uv, uv[:, :1]], 1) if uv.shape[1] == nv else uv
        d = lambda ax, w: np.gradient(P, axis=ax) if not w else (lambda q: (np.roll(q, -1, ax) - np.roll(q, 1, ax)))(np.take(P, range(P.shape[ax] - 1), ax))
        a, b = d(0, wu), d(1, wv)
        if wu: a = np.concatenate([a, a[:1]])
        if wv: b = np.concatenate([b, b[:, :1]], 1)
        n = np.cross(a, b); n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)
        if inside is not None: flip = float((n * (P - np.asarray(inside))).sum(-1).mean()) < 0
        if flip: n = -n
        nu, nv = P.shape[:2]; i = np.arange(nu * nv).reshape(nu, nv); q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
        if flip: q = q[:, ::-1]
        self.add(P.reshape(-1, 3), q.tolist(), np.asarray(uv).reshape(-1, 2), None if isinstance(normals, str) else (n if normals is None else normals).reshape(-1, 3))

    def run(self, pts, up, sec, closed=False, caps=True, soft=False, scale=None):
        """A moulding: section [(sideways, up)] (closed, any way round) carried along pts with mitred joints; sideways = travel x up."""
        p = np.asarray(pts, 'f8'); m = len(p); q = np.asarray(sec, 'f8'); k = len(q); up = np.broadcast_to(np.asarray(up, 'f8'), p.shape); o = self.off()
        a = p - np.roll(p, 1, 0); b = np.roll(p, -1, 0) - p
        if not closed: a[0], b[-1] = b[0], a[-1]
        a /= np.linalg.norm(a, axis=1, keepdims=True); b /= np.linalg.norm(b, axis=1, keepdims=True)
        sa, sb = np.cross(a, up), np.cross(b, up); sa /= np.linalg.norm(sa, axis=1, keepdims=True); sb /= np.linalg.norm(sb, axis=1, keepdims=True); s = sa + sb; s /= np.linalg.norm(s, axis=1, keepdims=True); s = s / np.maximum(.45, (s * sa).sum(1))[:, None]
        u2 = up / np.linalg.norm(up, axis=1, keepdims=True); K = np.ones(m) if scale is None else np.asarray(scale, 'f8')
        P = p[:, None] + (q[None, :, :1] * s[:, None] + q[None, :, 1:] * u2[:, None]) * K[:, None, None]
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(p, -1, 0) - p, axis=1))]); l2 = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(q, -1, 0) - q, axis=1))])
        ar = .5 * np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]); e = np.roll(q, -1, 0) - q; e /= np.maximum(np.linalg.norm(e, axis=1, keepdims=True), 1e-9); en = np.c_[e[:, 1], -e[:, 0]] * np.sign(ar)
        V, N, U, F = [], [], [], []; c = 0; rows = m if closed else m - 1
        for j in range(k):                                  # each face of the section is its own strip; gentle turns in it are smoothed
            j2 = (j + 1) % k; n0 = en[j] + en[j - 1] if soft or en[j] @ en[j - 1] > .72 else en[j]; n1 = en[j] + en[j2] if soft or en[j] @ en[j2] > .72 else en[j]
            for i in range(m + (1 if closed else 0)):
                r = i % m
                for h, nn, w in ((j, n0, l2[j]), (j2, n1, l2[j + 1])):
                    V.append(P[r, h]); N.append(nn[0] * (sa[r] + sb[r]) + nn[1] * u2[r]); U.append((L[i] + o[0], w + o[1]))
            for i in range(rows): F.append((c + 2 * i, c + 2 * i + 1, c + 2 * i + 3, c + 2 * i + 2) if ar < 0 else (c + 2 * i, c + 2 * i + 2, c + 2 * i + 3, c + 2 * i + 1))
            c += 2 * (m + (1 if closed else 0))
        # which way round is outwards depends on the frame: check one face
        x = V[F[0][0]], V[F[0][1]], V[F[0][2]]; g = np.cross(np.subtract(x[1], x[0]), np.subtract(x[2], x[0]))
        if g @ np.asarray(N[F[0][0]]) < 0: F = [t[::-1] for t in F]
        if caps and not closed:
            for r, d in ((0, -a[0]), (m - 1, b[-1])):
                V += list(P[r]); N += [d] * k; U += (q * .4 + o).tolist(); ring = list(range(c, c + k)); c += k
                for t in tessellate_polygon([[Vector((x, y, 0)) for x, y in q]]):
                    t = [ring[i] for i in t]; g = np.cross(np.subtract(V[t[1]], V[t[0]]), np.subtract(V[t[2]], V[t[0]])); F.append(tuple(t if g @ d > 0 else t[::-1]))
        self.add(V, F, U, N)

    def rib(self, pts, w, d, closed=False, y=0.0, both=False, flat=.36, caps=False):
        """Tracery bar along a 2D line [(x, z)], w wide, standing d proud of y towards -Y; `both`: openwork, the same seen from behind."""
        p = np.asarray(pts, 'f8')
        if closed and np.linalg.norm(p[0] - p[-1]) < 1e-6: p = p[:-1]
        P = np.c_[p[:, 0], np.full(len(p), y), p[:, 1]]; h = w / 2
        sec = [(-h, d * .30), (-h * flat, d), (h * flat, d), (h, d * .30)]
        sec = sec + [(h, -d * .30), (h * flat, -d), (-h * flat, -d), (-h, -d * .30)] if both else [(-h, 0)] + sec + [(h, 0)]
        o = self.off(); q = np.asarray(sec); m = len(p); a = P - np.roll(P, 1, 0); b = np.roll(P, -1, 0) - P
        if not closed: a[0], b[-1] = b[0], a[-1]
        a /= np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-9); b /= np.maximum(np.linalg.norm(b, axis=1, keepdims=True), 1e-9); up = np.array([0, -1., 0])
        s1, s2 = np.cross(a, up), np.cross(b, up); s = s1 + s2; s /= np.maximum(np.linalg.norm(s, axis=1, keepdims=True), 1e-9); s /= np.maximum(.5, (s * s1).sum(1))[:, None]; su = s / np.linalg.norm(s, axis=1, keepdims=True)
        R = P[:, None] + q[None, :, :1] * s[:, None] + q[None, :, 1:] * up; L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(P, -1, 0) - P, axis=1))]); k = len(q); K = k if both else k - 1
        # rounded shading: across the bar the normals fan out, so that the arris reads as soft carving
        qn = q / np.array([h, d]) * np.array([1, .8]); qn /= np.linalg.norm(qn, axis=1, keepdims=True); N = qn[None, :, :1] * su[:, None] + qn[None, :, 1:] * up
        rows = m + 1 if closed else m; ii = np.arange(rows) % m; V, NN = R[ii].reshape(-1, 3), N[ii].reshape(-1, 3); U = np.stack(np.broadcast_arrays((L[:rows] + o[0])[:, None], np.arange(k)[None] * w * .5 + o[1]), -1).reshape(-1, 2)
        F = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(rows - 1) for j in range(K)]
        g = np.cross(V[F[2][1]] - V[F[2][0]], V[F[2][2]] - V[F[2][0]])
        if g @ NN[F[2][0]] < 0: F = [t[::-1] for t in F]
        self.add(V, F, U, NN)

    def turned(self, prof, at=(0, 0, 0), n=12, x=(1, 0, 0), y=(0, 1, 0), flat=False, rot=0.0):
        """Lathe work, or an n-sided post when flat; prof [(r, z)] upwards."""
        pr = np.asarray(prof, 'f8'); r, z = pr.T; a = np.arange(n + 1) * TAU / n + rot; o = self.off(); x, y = np.asarray(x, 'f8'), np.asarray(y, 'f8'); w = np.cross(x, y); at = np.asarray(at, 'f8')
        s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(r), np.diff(z)))]); C = np.cos(a)[None, :, None] * x + np.sin(a)[None, :, None] * y
        P = at + r[:, None, None] * C + z[:, None, None] * w; U = np.stack(np.broadcast_arrays(s[:, None] + o[0], (a * max(r.max(), .01))[None] + o[1]), -1)
        V, N, UU, F = [], [], [], []; c = 0
        dr, dz = np.diff(r), np.diff(z); sn = np.c_[dz, -dr]; sn /= np.maximum(np.linalg.norm(sn, axis=1, keepdims=True), 1e-9)
        for i in range(len(r) - 1):
            n0 = sn[i] + sn[i - 1] if i and sn[i] @ sn[i - 1] > .55 else sn[i]; n1 = sn[i] + sn[i + 1] if i < len(sn) - 1 and sn[i] @ sn[i + 1] > .55 else sn[i]
            for t in range(n):
                ids = []
                for (row, col, nn) in ((i, t, n0), (i, t + 1, n0), (i + 1, t + 1, n1), (i + 1, t, n1)):
                    am = a[t] + TAU / n / 2; c_ = np.cos(am) * x + np.sin(am) * y if flat else C[0, col]
                    V.append(P[row, col]); N.append(nn[0] * c_ + nn[1] * w); UU.append(U[row, col]); ids.append(c); c += 1
                F.append(tuple(ids[1:] if r[i] < 1e-5 else ids[:3] if r[i + 1] < 1e-5 else ids))
        self.add(V, F, UU, N)

    def linenfold(self, x0, x1, z0, z1, y, folds=2, d=.014, cols=None):
        """A panel carved like folded linen: long soft pleats whose ends are cut to the zigzag of the cloth's edge. y is its ground."""
        W, H = x1 - x0, z1 - z0; u0 = .07; k = folds; n = cols or 8 * k + 4; o = self.off()
        t = np.linspace(-1, 1, 2 * n + 1); t = np.unique(np.round(np.concatenate([np.linspace(-1, 1, n + 1), [-.86, .86]]), 4)); X = (x0 + x1) / 2 + t * W / 2
        q = np.clip((np.abs(t) / .86), 0, 1); ph = q * k                                  # symmetrical about the middle roll
        fr = ph % 1; prof = .30 + .70 * np.abs(np.cos(np.pi * fr)) ** .8 - .45 * np.exp(-((fr - .5) / .13) ** 2); prof = np.where(np.abs(t) <= .861, prof, 0); prof[[0, -1]] = 0; prof = np.where(np.abs(np.abs(t) - .86) < .002, .25, prof)
        cut = .045 * H ** .5 * (.55 * np.abs(((ph + .5) % 1) * 2 - 1) + .55 * (1 - q)) ; e = .035 * H ** .5   # how far each pleat runs up
        zt, zb = z1 - e - cut, z0 + e + cut
        rows = [(np.full_like(X, z0), 0 * t), (zb - .003, 0 * t), (zb, prof * .74), (zb + .015, prof), (zt - .015, prof), (zt, prof * .74), (zt + .003, 0 * t), (np.full_like(X, z1), 0 * t)]
        P = np.stack([np.stack([X, y - h * d, z], -1) for z, h in rows], 1); uv = np.stack([P[..., 2] + o[0], P[..., 0] + o[1]], -1)
        self.grid(P, uv, flip=False, inside=(0, y + 1, 0), normals='auto')

    def leaf(self, at, x, out, L, W, curl=.35, n=6, m=4, lobes=3.5, thick=.4, side=0.0):
        """An acanthus leaf lying from `at` along x, its face to `out`; its tip curls up."""
        x = np.asarray(x, 'f8'); x = x / np.linalg.norm(x); z = np.asarray(out, 'f8'); z = z - x * (z @ x); z /= np.linalg.norm(z); y = np.cross(z, x); t = np.linspace(0, 1, n + 1)[:, None]; j = np.linspace(-1, 1, m + 1)[None]
        w = W * np.sin(np.pi * np.clip(t * .93 + .07, 0, 1) ** .75) ** .8 * (1 - .24 * np.abs(np.cos(lobes * np.pi * t)) * j ** 2)
        h = (W * thick * (1 - np.abs(j) ** 2.2) * (np.sin(np.pi * np.clip(t * .9 + .1, 0, 1)) ** .5 + .15) - W * .24 * bump(j, 0, .16) * (1 - t)) * np.clip(t * 7 + .1, 0, 1)
        P = np.asarray(at, 'f8') + (L * (t - .25 * curl * t ** 3) + 0 * w)[..., None] * x + (w * j + side * L * t ** 2)[..., None] * y + (h + L * curl * .45 * t ** 2.4)[..., None] * z
        o = self.off(); self.grid(P, np.stack([t * L + 0 * w + o[0], w * j + o[1]], -1), flip=False)

    def tube(self, pts, r, n=6, caps=True, closed=False, squash=1.0, up=None):
        p = np.asarray(pts, 'f8'); m = len(p); r = np.broadcast_to(np.asarray(r, 'f8'), m); t = np.gradient(p, axis=0) if not closed else np.roll(p, -1, 0) - np.roll(p, 1, 0); t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
        u = np.cross(t[0], (0, 0, 1) if abs(t[0][2]) < .9 else (0, 1, 0)) if up is None else np.asarray(up, 'f8'); Us = []
        for q in t: u = (u if up is None else np.asarray(up, 'f8')); u = u - q * (u @ q); u = u / max(np.linalg.norm(u), 1e-9); Us.append(u)
        Us = np.array(Us); w = np.cross(t, Us); a = np.arange(n) * TAU / n; o = self.off(); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        P = p[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * Us[:, None] * squash + np.sin(a)[None, :, None] * w[:, None])
        uv = np.stack(np.broadcast_arrays((L + o[0])[:, None], np.arange(n + 1)[None] / n * TAU * r.mean() + o[1]), -1); 
        self.grid(P, uv, wu=closed, wv=True, inside=np.concatenate([p, p[:1]] if closed else [p])[:, None])
        if caps and not closed:
            for e, s in ((0, -1), (-1, 1)):
                if r[e] > .0008:
                    V = np.vstack([P[e], [p[e] + s * t[e] * r[e] * .5]]); F = [(i, (i + 1) % n, n) for i in range(n)]
                    g = np.cross(V[1] - V[0], V[n] - V[0]) @ t[e] * s; self.add(V, F if g > 0 else [q[::-1] for q in F], np.tile(o, (n + 1, 1)), P[e].tolist() and np.vstack([(P[e] - p[e]) / max(r[e], 1e-6) * .7 + s * t[e], [s * t[e]]]))

    def volute(self, c, x, y, r0, r1, turns, w0, w1, start=0.0, sides=6, n=None, lead=None):
        """A carved scroll in the plane of x and y round c, after an optional run-in."""
        x, y, c = (np.asarray(q, 'f8') for q in (x, y, c)); z = np.cross(x, y); n = n or int(11 * turns) + 4; t = np.linspace(0, 1, n); a = start + t * turns * TAU; r = r0 * (r1 / r0) ** t
        P = c + (r * np.cos(a))[:, None] * x + (r * np.sin(a))[:, None] * y; w = w0 + (w1 - w0) * t ** .8
        if lead is not None: lead = np.asarray(lead, 'f8'); P = np.vstack([lead, P]); w = np.concatenate([np.linspace(w0 * .9, w0, len(lead)), w])
        self.tube(P, w, sides, up=z, squash=.95)
        for s in (1, -1):
            self.turned([(w1 * 2.0, 0), (w1 * 1.7, w1 * 1.2), (0, w1 * 1.9)], c, 8, x, y * s)

    def form(self, vfn, *a, **k):
        """Set a carved form (lion(), poppy()) at a place."""
        V, F, N = vfn; o = self.off()
        with self.at(*a, **k): self.add(V, F, V[:, [2, 0]] + o, N)

    def done(self):
        me = bpy.data.meshes.new(self.name); V, N, U = np.vstack(self.v), np.vstack(self.n), np.vstack(self.uv)
        me.from_pydata(V.tolist(), [], self.f); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.materials.append(self.mat)
        vi = np.empty(len(me.loops), 'i4'); me.loops.foreach_get('vertex_index', vi); me.uv_layers.new(name='uv').data.foreach_set('uv', U[vi].astype('f4').ravel()); me.update()
        me.set_sharp_from_angle(angle=math.radians(self.crease))
        if np.abs(N).sum(1).max() > 0:
            auto = np.empty(len(me.loops) * 3, 'f4'); me.corner_normals.foreach_get('vector', auto); auto = auto.reshape(-1, 3); q = N[vi]; z = np.abs(q).sum(1) < 1e-6; q[z] = auto[z]
            q /= np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-9); me.normals_split_custom_set(q.tolist())
        o = kit.link(bpy.data.objects.new(self.name, me))
        if self.lit == 'vert': o['lm'] = 'vert'
        return o


# ---- Gothic drawing, all in (x, z) ----------------------------------------------------------

def arch(x0, x1, z0, zs, rise, n=7, legs=True):
    """A pointed arch from (x0, z0) up and over to (x1, z0), springing at zs."""
    w = (x1 - x0) / 2; c = (x0 + x1) / 2; R = (w * w + rise * rise) / (2 * w); a1 = math.asin(min(1, rise / R)) if rise <= R else math.pi - math.asin(rise / R)
    q = [(x0 + R - R * math.cos(a), zs + R * math.sin(a)) for a in np.linspace(0, a1, n)]
    p = q + [(2 * c - x, z) for x, z in q[::-1][1:]]
    return ([(x0, z0)] if legs else []) + p + ([(x1, z0)] if legs else [])


def ogee(x0, x1, z0, zs, rise, n=6, legs=True):
    """An ogee arch: round shoulders sweeping up into a point."""
    w = (x1 - x0) / 2; c = (x0 + x1) / 2; q = line([(x0, zs), (x0 + w * .10, zs + rise * .24), (x0 + w * .42, zs + rise * .47), (x0 + w * .80, zs + rise * .66), (c, zs + rise)])(np.linspace(0, 1, 2 * n)).tolist()
    p = q + [(2 * c - x, z) for x, z in q[::-1][1:]]
    return ([(x0, z0)] if legs else []) + p + ([(x1, z0)] if legs else [])


def cusped(x0, x1, zs, rise, n=4):
    """The trefoiled line inside an arch head."""
    w = (x1 - x0) / 2; c = (x0 + x1) / 2; L = [(x0, zs - .02), (x0 + .02 * w, zs + rise * .12), (x0 + .18 * w, zs + rise * .32), (x0 + .52 * w, zs + rise * .26)]
    top = [(x0 + .52 * w, zs + rise * .26), (x0 + .40 * w, zs + rise * .52), (x0 + .60 * w, zs + rise * .78), (c, zs + rise * .92)]
    a = line(L, n + 1).tolist() + line(top, n + 2).tolist()[1:]
    return a + [(2 * c - x, z) for x, z in a[::-1][1:]]


def foil(cx, cz, r, lobes=4, k=3, turn=0.0):
    import bar_kit
    return bar_kit.foil(cx, cz, r, lobes, k, turn)


def ring(cx, cz, r, n=16): return [(cx + r * math.cos(TAU * t / n), cz + r * math.sin(TAU * t / n)) for t in range(n)]


# ---- carving in the round: blended lumps, turned into one skin -------------------------------

_forms = {}


def nets(D):
    """The skin where D passes through zero (surface nets): one point per crossed cell, one quad per crossed grid line."""
    S_ = D < 0; n = D.shape; acc = np.zeros((*[k - 1 for k in n], 3)); cnt = np.zeros([k - 1 for k in n]); E = []
    for ax in range(3):
        a = np.take(D, range(n[ax] - 1), ax); b = np.take(D, range(1, n[ax]), ax); hit = (a < 0) != (b < 0); i = np.argwhere(hit); t = (a / (a - b + 1e-12))[hit]; p = i.astype('f8'); p[:, ax] += t; E.append((i, S_[tuple(i.T)]))
        o = [q for q in range(3) if q != ax]
        for da in (0, 1):
            for db in (0, 1):
                j = i.copy(); j[:, o[0]] -= da; j[:, o[1]] -= db; ok = (j >= 0).all(1) & (j < np.array(cnt.shape)).all(1); np.add.at(acc, tuple(j[ok].T), p[ok]); np.add.at(cnt, tuple(j[ok].T), 1)
    idx = np.cumsum((cnt > 0).ravel()).reshape(cnt.shape) - 1; V = (acc / np.maximum(cnt, 1)[..., None])[cnt > 0]; F = []
    for ax, (i, s) in enumerate(E):
        u, w = (ax + 1) % 3, (ax + 2) % 3; q = []
        for du, dw in ((-1, -1), (0, -1), (0, 0), (-1, 0)): j = i.copy(); j[:, u] += du; j[:, w] += dw; q.append(idx[tuple(j.T)])
        q = np.stack(q, 1); q[~s] = q[~s][:, ::-1]; F.append(q)
    return V, np.vstack(F)


def carve(key, lumps, cell=.006, tris=2000, k=.012, detail=None):
    """lumps: [(centre, radii, turn matrix or None, sign)]: ellipsoids melted together, k metres of blend (sign -1 cuts away).
    detail(P): extra depth in metres. Returns (verts, faces, normals), cached by key."""
    if key in _forms: return _forms[key]
    C = np.array([l[0] for l in lumps], 'f8'); Rr = np.array([l[1] for l in lumps], 'f8'); lo = (C - Rr.max(1, keepdims=True)).min(0) - .02; hi = (C + Rr.max(1, keepdims=True)).max(0) + .02
    ax = [np.arange(a, b + cell, cell) for a, b in zip(lo, hi)]; P = np.stack(np.meshgrid(*ax, indexing='ij'), -1).astype('f4'); D = np.full(P.shape[:3], 1e3, 'f4')
    for l in lumps:
        c, r, M = np.asarray(l[0], 'f4'), np.asarray(l[1], 'f4'), l[2] if len(l) > 2 else None; s = l[3] if len(l) > 3 else 1; q = P - c
        if M is not None: q = q @ np.asarray(M, 'f4')
        a = np.sqrt(((q / r) ** 2).sum(-1)); b = np.sqrt(((q / r ** 2) ** 2).sum(-1)); d = a * (a - 1) / np.maximum(b, 1e-6)
        if s > 0: h = np.clip(.5 + .5 * (D - d) / k, 0, 1); D = D * (1 - h) + d * h - k * h * (1 - h)
        else: kk = k * .5; h = np.clip(.5 - .5 * (D + d) / kk, 0, 1); D = D * (1 - h) - d * h + kk * h * (1 - h)
    if detail is not None: D = D - detail(P)
    v, f = nets(D); v = v * cell + [a[0] for a in ax]
    me = bpy.data.meshes.new('carve'); me.from_pydata(v.tolist(), [], f.tolist()); o = kit.link(bpy.data.objects.new('carve', me))
    sm = o.modifiers.new('s', 'SMOOTH'); sm.iterations, sm.factor = 2, .5
    d = o.modifiers.new('d', 'DECIMATE'); d.ratio = min(1, tris / len(f) / 2); d.use_symmetry = False
    bpy.context.view_layer.update(); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); V = np.empty(len(e.vertices) * 3); e.vertices.foreach_get('co', V); V = V.reshape(-1, 3); F = [t for p in e.polygons for t in ((p.vertices[0], p.vertices[i], p.vertices[i + 1]) for i in range(1, len(p.vertices) - 1))]
    vol = sum(np.dot(V[a], np.cross(V[b], V[c])) for a, b, c in F)
    if vol < 0: F = [q[::-1] for q in F]
    from scipy.ndimage import gaussian_filter, map_coordinates
    G = np.gradient(gaussian_filter(D, .8)); q = ((V - lo) / cell).T; N = np.stack([map_coordinates(g, q, order=1) for g in G], -1)   # shaded from the full carving
    bpy.data.objects.remove(o); _forms[key] = V, F, N
    return _forms[key]


def rot(ax, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    return np.array(dict(x=[[1, 0, 0], [0, c, -s], [0, s, c]], y=[[c, 0, s], [0, 1, 0], [-s, 0, c]], z=[[c, -s, 0], [s, c, 0], [0, 0, 1]])[ax])


def poppy(tris=900):
    """A poppy-head: the leafy bud that finishes a Gothic bench end. Stands on z = 0, about .2 high, broad in x."""
    L = [((0, 0, .012), (.034, .026, .014)), ((0, 0, .030), (.020, .017, .022)), ((0, 0, .048), (.030, .023, .010)), ((0, 0, .110), (.026, .022, .060)), ((0, 0, .168), (.015, .015, .036)), ((0, 0, .197), (.009, .009, .014))]
    for s in (-1, 1):
        for t in np.linspace(0, 1, 9):                          # side leaves roll outwards and down
            a = -1.2 + 3.9 * t; L.append(((s * (.047 + .030 * math.cos(math.pi - a) * (1 - .35 * t)), 0, .098 + .034 * math.sin(math.pi - a + .4) * (1 - .3 * t)), (.0155 - .004 * t, .019 - .005 * t, .0155 - .004 * t)))
        L.append(((s * .022, 0, .072), (.022, .018, .018), rot('y', -s * 40)))
        for y in (-1, 1): L += [((s * .016, y * .014, .132), (.012, .010, .036), rot('y', s * 14)), ((s * .012, y * .016, .080), (.012, .010, .030), rot('y', -s * 12))]
    for y in (-1, 1): L += [((0, y * .021, .112), (.009, .009, .044)), ((0, y * .027, .150), (.008, .010, .012))]
    return carve(f'poppy{tris}', L, .0032, tris, .005, lambda P: .0011 * np.cos(P[..., 0] * 520) * np.cos((P[..., 2] - np.abs(P[..., 0])) * 260))


def lion(tris=2600):
    """A small recumbent lion, long side along -Y (it looks out over the front of the arm), paws forward, friendly. Stands on z = 0."""
    L = [((0, .085, .058), (.036, .095, .048)), ((0, .160, .050), (.045, .050, .048)), ((0, .020, .072), (.043, .050, .058)), ((0, -.012, .110), (.036, .036, .046))]
    for s in (-1, 1):
        L += [((s * .030, -.050, .015), (.013, .058, .014)), ((s * .030, -.104, .016), (.016, .020, .014)), ((s * .038, .000, .040), (.016, .034, .036)),           # forelegs, paws, shoulders
              ((s * .043, .150, .040), (.018, .046, .038)), ((s * .050, .098, .014), (.013, .042, .013)), ((s * .050, .060, .015), (.015, .017, .013)),              # haunches, hind feet
              ((s * .020, -.058, .183), (.010, .010, .011)), ((s * .0115, -.0885, .1395), (.0115, .012, .0095)), ((s * .014, -.0785, .162), (.0095, .008, .0045), rot('y', s * 14)),    # ears... cheeks, brows
              ((s * .0128, -.0835, .1555), (.0052, .005, .0042), None, -1), ((s * .005, -.0985, .1465), (.0024, .004, .002), None, -1)]
        for i in range(3): L.append(((s * (.022 + .008 * i), -.112 - .004 * (i == 1) , .010), (.0018, .012, .012), None, -1))
    L += [((0, -.045, .150), (.031, .034, .034)), ((0, -.080, .140), (.0165, .021, .0135)), ((0, -.0985, .1475), (.0068, .0055, .0050)), ((0, -.082, .1245), (.0125, .0150, .0065)), ((0, -.086, .158), (.0062, .018, .0055), rot('x', 38))]
    for r, n, z0, y0, l in ((.042, 11, .150, -.036, .016), (.052, 12, .142, -.012, .020), (.050, 11, .118, .014, .022)):       # mane: rings of locks round the face
        for i in range(n):
            a = math.tau * (i + .5 * (r > .045)) / n; c, s_ = math.cos(a), math.sin(a)
            L.append(((r * .92 * s_, y0 + .004, z0 + r * c * .95), (.0115, l * .8, .0105), rot('x', -18 * c) @ rot('z', 22 * s_)))
    for t in np.linspace(0, 1, 9): L.append(((.052 + .006 * math.sin(t * 3), .185 - .130 * t, .030 + .055 * math.sin(t * 2.6)), (.0075,) * 3))   # tail laid along the flank
    L.append(((.056, .050, .062), (.012, .020, .012)))
    return carve(f'lion{tris}', L, .0034, tris, .0055, lambda P: .0010 * np.sin(np.arctan2(P[..., 0], P[..., 2] - .14) * 34) * np.exp(-((P[..., 1] + .010) / .045) ** 2) * (P[..., 2] > .085))
