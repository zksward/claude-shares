"""Modelling helpers for the bar: everything is collected as plain vertices and faces, bent along the counter's plan and
poured into a few merged objects. Local axes of the makers: x along the piece, y up, z out towards the viewer."""
import math

import bpy
import numpy as np
import kit

TAU = math.tau


class Path:
    """The counter's plan: straight along the wall side, a quarter turn, then back to the wall. s = metres along its front face,
    d = metres out of that face."""

    def __init__(self, x, y0, y1, r, x_end):
        self.x, self.y0, self.y1, self.r = x, y0, y1, r
        self.l1, self.l2, self.l3 = y1 - y0, r * math.pi / 2, (x - r) - x_end
        self.length = self.l1 + self.l2 + self.l3

    def at(self, s):
        if s <= self.l1:
            return self.x, self.y0 + s, 1.0, 0.0
        if s <= self.l1 + self.l2:
            a = (s - self.l1) / self.r
            return self.x - self.r + self.r * math.cos(a), self.y1 + self.r * math.sin(a), math.cos(a), math.sin(a)
        return self.x - self.r - (s - self.l1 - self.l2), self.y1 + self.r, 0.0, 1.0

    def m(self, p):  # local (s, z, d) to the room
        x, y, nx, ny = self.at(p[0])
        return x + nx * p[2], y + ny * p[2], p[1]

    def cuts(self, s0, s1, n=22):
        """Where a moulding needs a joint: ends, and small steps through the turn."""
        c = [s0] + [self.l1 + self.l2 * i / n for i in range(n + 1)] + [s1]
        return sorted({round(q, 5) for q in c if s0 <= q <= s1})


class G:
    """A growing heap of geometry in one material."""

    def __init__(self, name, mat, sharp=38, lm='vert'):
        self.name, self.mat, self.sharp, self.lm = name, mat, sharp, lm
        self.v, self.f, self.uv, self.has_uv = [], [], [], False

    def add(self, vf, m=None, uv=None):
        v, f = vf
        b = len(self.v)
        self.v += [m(p) for p in v] if m else [tuple(p) for p in v]
        self.f += [tuple(b + i for i in q) for q in f]
        if uv:
            self.has_uv = True
        self.uv += uv or [(0, 0)] * len(v)
        return self

    def make(self):
        if not self.f:
            return None
        o = kit.mesh(self.name, self.v, self.f, self.mat, True, self.uv if self.has_uv else None)
        o.data.set_sharp_from_angle(angle=math.radians(self.sharp))
        if self.lm:
            o['lm'] = self.lm
        return o


def move(at=(0, 0, 0), turn=0.0, scale=1.0, tilt=0.0, lean=0.0):
    """Room placing for z-up pieces: scale, tilt about x, lean about y, turn about z, then shift."""
    from mathutils import Euler, Matrix, Vector
    mt = Matrix.Translation(at) @ Euler((tilt, lean, math.radians(turn))).to_matrix().to_4x4() @ Matrix.Scale(scale, 4)
    return lambda p: tuple(mt @ Vector(p))


def chain(*fs):
    def g(p):
        for f in fs:
            p = f(p)
        return p
    return g


def up(cx, cy, cz=0.0):
    """Stands a z-up piece (lathe) in a relief frame: its axis along local y."""
    return lambda p: (cx + p[0], cy + p[2], cz - p[1])


# ---- makers: each returns (verts, faces) ----

def turned(prof, n=16, flute=None, phase=0.0, half=False, sides=None):
    """Lathe work; faces look outwards when the profile runs upwards. flute = (count, depth, z0, z1). half: only the side towards local -y."""
    v, f = [], []
    k = n // 2 + 1 if half else n
    for r, z in prof:
        for t in range(k):
            a = phase + (math.pi + math.pi * t / (k - 1) if half else TAU * t / n)
            q = r
            if flute and flute[2] < z < flute[3]:
                q = r * (1 - flute[1] * (.5 + .5 * math.cos(flute[0] * (a - phase))))
            v.append((q * math.cos(a), q * math.sin(a), z))
    for i in range(len(prof) - 1):
        for t in range(k - 1 if half else n):
            u = t + 1 if half else (t + 1) % n
            a, b, c, d = i * k + t, i * k + u, (i + 1) * k + u, (i + 1) * k + t
            if prof[i][0] < 2e-4:
                f.append((a, c, d))
            elif prof[i + 1][0] < 2e-4:
                f.append((a, b, c))
            else:
                f.append((a, b, c, d))
    return v, f


def block(lo, hi, ch=0.0, skip=''):
    """A box, its edges chamfered by ch. skip drops sides nobody sees: any of x X y Y z Z (only without chamfer)."""
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    if not ch:
        v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
        fs = dict(x=(0, 1, 3, 2), X=(4, 6, 7, 5), y=(0, 4, 5, 1), Y=(2, 3, 7, 6), z=(0, 2, 6, 4), Z=(1, 5, 7, 3))
        return v, [q for k, q in fs.items() if k not in skip]
    c = min(ch, (x1 - x0) * .45, (y1 - y0) * .45, (z1 - z0) * .45)
    v, idx = [], {}
    P = ((x0, x1), (y0, y1), (z0, z1))
    for sx in (0, 1):
        for sy in (0, 1):
            for sz in (0, 1):
                s = (sx, sy, sz)
                for a in range(3):
                    p = [P[i][s[i]] + (0 if i == a else (c if s[i] == 0 else -c)) for i in range(3)]
                    idx[s, a] = len(v)
                    v.append(p)
    f = []
    mid = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)

    def face(ids):
        a, b, d = (np.array(v[ids[i]]) for i in (0, 1, 2))
        n = np.cross(b - a, d - a)
        ctr = sum(np.array(v[i]) for i in ids) / len(ids)
        f.append(tuple(ids if n @ (ctr - mid) > 0 else ids[::-1]))
    for a in range(3):
        b, d = [i for i in range(3) if i != a]
        for s in (0, 1):
            def S(p, q): t = [0, 0, 0]; t[a], t[b], t[d] = s, p, q; return tuple(t)
            face([idx[S(0, 0), a], idx[S(1, 0), a], idx[S(1, 1), a], idx[S(0, 1), a]])
        for p in (0, 1):
            for q in (0, 1):
                def S(w): t = [0, 0, 0]; t[a], t[b], t[d] = w, p, q; return tuple(t)
                face([idx[S(0), b], idx[S(1), b], idx[S(1), d], idx[S(0), d]])
    for sx in (0, 1):
        for sy in (0, 1):
            for sz in (0, 1):
                face([idx[(sx, sy, sz), a] for a in range(3)])
    return v, f


def run(prof, cuts, ends=False):
    """A moulding: prof [(d, z)] from the bottom front round to the top, carried along s."""
    k = len(prof)
    v = [(s, z, d) for s in cuts for d, z in prof]
    f = [(i * k + q, (i + 1) * k + q, (i + 1) * k + q + 1, i * k + q + 1) for i in range(len(cuts) - 1) for q in range(k - 1)]
    if ends:
        f += [tuple(range(k))[::-1], tuple((len(cuts) - 1) * k + q for q in range(k))]
    return v, f


def ribbon(pts, w, h, closed=False, top=.45, z=0.0):
    """Relief bar with sloping sides along a 2D line: the unit of all tracery."""
    if w < .0095:   # fine work comes to a ridge
        top, w = 0, w * 1.12
    p = [np.array(q[:2], float) for q in pts]
    if closed and np.linalg.norm(p[0] - p[-1]) < 1e-6:
        p = p[:-1]
    n = len(p)
    v = []
    for i in range(n):
        a = p[i] - p[i - 1] if (i or closed) else p[1] - p[0]
        b = p[(i + 1) % n] - p[i] if (i < n - 1 or closed) else a
        a, b = a / (np.linalg.norm(a) or 1), b / (np.linalg.norm(b) or 1)
        na, nb = np.array((-a[1], a[0])), np.array((-b[1], b[0]))
        m = na + nb
        m = m / (np.linalg.norm(m) or 1)
        m = m / max(.45, m @ na)
        for o, q in ((w / 2, 0), (w / 2 * top, h), (-w / 2 * top, h), (-w / 2, 0)) if top else ((w / 2, 0), (0, h), (-w / 2, 0)):
            v.append((*(p[i] + m * o), z + q))
    f, k = [], 4 if top else 3
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        f += [(i * k + q, i * k + q + 1, j * k + q + 1, j * k + q) for q in range(k - 1)]
    return v, f


def pipe(pts, r, n=8, cap=True, flat=1.0, closed=False, axis=None):
    """A round bar along 3D points; r a number or one per point. flat squeezes it along the frame's second axis."""
    p = [np.array(q, float) for q in pts]
    m = len(p)
    R = [r] * m if isinstance(r, (int, float)) else list(r)
    T = []
    for i in range(m):
        t = p[(i + 1) % m] - p[i - 1] if closed else p[min(m - 1, i + 1)] - p[max(0, i - 1)]
        T.append(t / (np.linalg.norm(t) or 1))
    a = np.array(axis, float) if axis is not None else np.eye(3)[int(np.argmin(np.abs(T[0])))]
    v = []
    for i in range(m):
        a = a - T[i] * (a @ T[i])
        a = a / (np.linalg.norm(a) or 1)
        b = np.cross(T[i], a)
        for t in range(n):
            q = TAU * t / n
            v.append(tuple(p[i] + a * math.cos(q) * R[i] + b * math.sin(q) * R[i] * flat))
    f = [(i * n + t, i * n + (t + 1) % n, ((i + 1) % m) * n + (t + 1) % n, ((i + 1) % m) * n + t) for i in range(m if closed else m - 1) for t in range(n)]
    if cap and not closed:
        f += [tuple(range(n))[::-1], tuple((m - 1) * n + t for t in range(n))]
    return v, f


def dome(rx, ry, h, n=8, rings=3, at=(0, 0, 0)):
    """Half an egg lying on a face, bulging out along z."""
    v, f = [], []
    for i in range(rings):
        a = math.pi / 2 * i / rings
        v += [(at[0] + rx * math.cos(a) * math.cos(TAU * t / n), at[1] + ry * math.cos(a) * math.sin(TAU * t / n), at[2] + h * math.sin(a)) for t in range(n)]
    v.append((at[0], at[1], at[2] + h))
    for i in range(rings - 1):
        f += [(i * n + t, i * n + (t + 1) % n, (i + 1) * n + (t + 1) % n, (i + 1) * n + t) for t in range(n)]
    b = (rings - 1) * n
    f += [(b + t, b + (t + 1) % n, len(v) - 1) for t in range(n)]
    return v, f


def ball(r, n=8, rings=5, at=(0, 0, 0), sz=1.0):
    pr = [(max(1e-4, r * math.sin(math.pi * i / rings)), -r * sz * math.cos(math.pi * i / rings)) for i in range(rings + 1)]
    v, f = turned(pr, n)
    return [(x + at[0], y + at[1], z + at[2]) for x, y, z in v], f


def leaf(l, w, curl=.6, rows=5, fold=.25, lobes=.12, power=1.8):
    """An acanthus-like leaf growing up local y, standing off z and curling forward at its tip; both sides are modelled."""
    v, f = [], []
    a, y, z = 0.0, 0.0, 0.0
    for i in range(rows + 1):
        t = i / rows
        ww = w / 2 * (math.sin(math.pi * min(1, .22 + .78 * t)) ** .7 if t < 1 else .08) * (1 + lobes * (-.5 if i % 2 else .5))
        for u in (-1, -.5, 0, .5, 1):
            v.append((u * ww, y, z + (fold * ww * (abs(u) - (0 if u else -.35)) * -1 + fold * ww)))
        a = curl * math.pi * t ** power
        y += l / rows * math.cos(a)
        z += l / rows * math.sin(a)
    for i in range(rows):
        for u in range(4):
            f.append((i * 5 + u, i * 5 + u + 1, i * 5 + u + 6, i * 5 + u + 5))
    n = len(v)
    v += [(x, y, z - .0022) for x, y, z in v[:n]]
    f += [tuple(n + i for i in q[::-1]) for q in f[-rows * 2:]]  # the back of the curling tip
    return v, f


def spiral(c, r0, turns, a0, n=22, sign=1, grow=.16):
    """Points of a scroll winding inwards from radius r0 round c, in 2D."""
    return [(c[0] + r0 * math.exp(-grow * TAU * turns * i / n) * math.cos(a0 + sign * TAU * turns * i / n),
             c[1] + r0 * math.exp(-grow * TAU * turns * i / n) * math.sin(a0 + sign * TAU * turns * i / n)) for i in range(n + 1)]


def foil(cx, cy, r, lobes=4, k=3, turn=0.0):
    """A trefoil, quatrefoil ...: round lobes meeting in sharp cusps. k points on each lobe between its cusps; turn 0 sets a lobe at the top."""
    q = math.pi / lobes
    c = r / (1 + 1.13 * math.sin(q))
    p = r - c
    cusp = c * math.cos(q) + math.sqrt(max(0, p * p - (c * math.sin(q)) ** 2))
    e = math.atan2(cusp * math.sin(q), cusp * math.cos(q) - c)   # how far round the lobe its cusps lie
    out = []
    for i in range(lobes):
        a = math.pi / 2 + turn + TAU * i / lobes
        out.append((cx + cusp * math.cos(a - q), cy + cusp * math.sin(a - q)))
        for t in range(1, k + 1):
            b = a - e + 2 * e * t / (k + 1)
            out.append((cx + c * math.cos(a) + p * math.cos(b), cy + c * math.sin(a) + p * math.sin(b)))
    return out


def ring(cx, cy, r, n=16):
    return [(cx + r * math.cos(TAU * t / n), cy + r * math.sin(TAU * t / n)) for t in range(n)]


def frame(x0, y0, x1, y1, prof):
    """A mitred picture-frame moulding: prof [(inwards from the outer edge, height)] starting at the outer edge."""
    v, f = [], []
    k = len(prof)
    for cx, cy, sx, sy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x1, y1, -1, -1), (x0, y1, 1, -1)):
        v += [(cx + sx * i, cy + sy * i, h) for i, h in prof]
    for a in range(4):
        b = (a + 1) % 4
        f += [(a * k + q, b * k + q, b * k + q + 1, a * k + q + 1) for q in range(k - 1)]
    return v, f


def sub(vf, m):
    return [m(p) for p in vf[0]], vf[1]


def flip(vf):
    return vf[0], [q[::-1] for q in vf[1]]


def quad(x0, y0, x1, y1, z=0.0, nx=1):
    v = [(x0 + (x1 - x0) * i / nx, y, z) for i in range(nx + 1) for y in (y0, y1)]
    return v, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(nx)]
