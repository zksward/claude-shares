"""The shipyard: shapes that come with their own flat pattern (chart), a packer, painters' tools, light baking and export.
Modelled in metres, nose towards +Y, +X right, Z up (Blender's axes); exported for the browser as x right, y up, -z ahead.
Every shape is a patch: corners, triangles and metric pattern coordinates (s, t), so a painter can lay plates, planks and windows in real sizes.
Needs numba and embreex on PYTHONPATH (/home/user/space/fleet/py)."""
import contextlib
import gzip
import json
import math
import os
import sys
import time

import numpy as np

sys.path.append('/home/user/space/fleet/py')
from numba import njit, prange  # noqa: E402

WORK, OUT = '/home/user/space/fleet/work/', '/home/user/space/build/fleet/'
A = lambda *a: np.array(a, 'f8')
TAU = math.tau


# ---------- small maths ----------
def mat(at=(0, 0, 0), turn=(0, 0, 0), size=1):
    """Move, turn (degrees about x, then y, then z) and scale as one 4x4."""
    x, y, z = np.radians(turn)
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    R = A([cz, -sz, 0], [sz, cz, 0], [0, 0, 1]) @ A([cy, 0, sy], [0, 1, 0], [-sy, 0, cy]) @ A([1, 0, 0], [0, cx, -sx], [0, sx, cx])
    M = np.eye(4)
    M[:3, :3] = R * np.broadcast_to(size, 3)
    M[:3, 3] = at
    return M


def frame(a, b, up=(0, 0, 1)):
    """Turns +Z into the way from a to b, standing at a."""
    a, b = A(*a), A(*b)
    w = b - a
    w /= np.linalg.norm(w)
    u = np.cross(up, w)
    if np.linalg.norm(u) < 1e-4:
        u = np.cross((0, 1, 0), w)
    u /= np.linalg.norm(u)
    M = np.eye(4)
    M[:3, :3] = np.stack([u, np.cross(w, u), w], 1)
    M[:3, 3] = a
    return M


def curve(pts, n):
    """A smooth line (Catmull-Rom) through the points."""
    P = np.asarray(pts, 'f8')
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    t = np.linspace(0, len(P) - 3 - 1e-9, n)
    i = t.astype(int)
    f = (t - i)[:, None]
    a, b, c, d = P[i], P[i + 1], P[i + 2], P[i + 3]
    return .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, k):
    a, b = np.asarray(a, 'f4'), np.asarray(b, 'f4')
    if np.ndim(k) == 1 and (a.ndim == 2 or b.ndim == 2 or a.shape == (3,) or b.shape == (3,)):
        k = np.asarray(k, 'f4')[:, None]
    return a * (1 - k) + b * k


def rnd(*k):
    v = np.sin(sum(np.asarray(q, 'f8') * m for q, m in zip(k, (127.1, 311.7, 74.7, 191.3)))) * 43758.5453
    return (v - np.floor(v)).astype('f4')


@njit(cache=True, fastmath=True)
def _h(i, j, k):
    n = (i * 374761393 + j * 668265263 + k * 1274126177) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1103515245) & 0xffffffff
    return ((n ^ (n >> 16)) & 0xffff) / 65535.0


@njit(parallel=True, cache=True, fastmath=True)
def _fbm(x, y, z, octaves, rough):
    out = np.empty(len(x), np.float32)
    for q in prange(len(x)):
        s, a, tot, f = 0.0, 1.0, 0.0, 1.0
        for o in range(octaves):
            px, py, pz = x[q] * f + 13.7 * o, y[q] * f - 7.3 * o, z[q] * f + 3.1 * o
            i, j, k = int(np.floor(px)), int(np.floor(py)), int(np.floor(pz))
            u, v, w = px - i, py - j, pz - k
            u, v, w = u * u * (3 - 2 * u), v * v * (3 - 2 * v), w * w * (3 - 2 * w)
            e = 0.0
            for a1 in range(2):
                for b1 in range(2):
                    for c1 in range(2):
                        e += _h(i + a1, j + b1, k + c1) * (u if a1 else 1 - u) * (v if b1 else 1 - v) * (w if c1 else 1 - w)
            s += a * e
            tot += a
            a *= rough
            f *= 2.03
        out[q] = s / tot
    return out


def noise(P, size, octaves=4, rough=.55, seed=0):
    """Cloudy noise from 0 to 1 (mostly .25 to .75). P: n by 3 or n by 2; size: one number, or one per axis."""
    P = np.asarray(P, 'f8')
    if P.shape[1] == 2:
        P = np.column_stack([P, np.zeros(len(P))])
    P = P / np.broadcast_to(size, 3) + seed * 17.31
    return _fbm(P[:, 0], P[:, 1], P[:, 2], octaves, rough)


# ---------- the ship ----------
class Ship:
    def __init__(self, name, length, res=1024, res_n=None, res_v=None):
        self.name, self.length, self.res, self.res_n = name, length, res, res_n or res
        self.P, self.F, self.UV, self.C = [], [], [], []       # per patch: corners, triangles, pattern, chart number
        self.part, self.lamp, self.hue, self.set, self.crease = [], [], [], [], []
        self.charts, self.nv = [], 0                         # chart: dict(size, dens, mat, par)
        self.M, self.keys, self.rec, self.play = np.eye(4), {}, None, None
        self.now = dict(part=0, lamp=0, hue=0, set=0)              # set: 0 hull, 1 glass, 2 sails, 3 dome
        self.lights, self.lamps, self.extra, self.meta = [], [], {}, {}
        self.t0 = time.time()

    @contextlib.contextmanager
    def at(self, *a, **k):
        old = self.M
        self.M = old @ (a[0] if len(a) == 1 and np.shape(a[0]) == (4, 4) else mat(*a, **k))
        yield
        self.M = old

    @contextlib.contextmanager
    def tag(self, **k):
        old = dict(self.now)
        self.now.update(k)
        yield
        self.now = old

    @contextlib.contextmanager
    def same(self, key):
        """Whatever is built twice under one key shares its piece of the picture."""
        if self.rec is not None or self.play is not None:
            yield
            return
        if key in self.keys:
            self.play = iter(self.keys[key])
        else:
            self.rec = self.keys[key] = []
        yield
        self.rec = self.play = None

    def patch(self, P, F, uv, mat, dens=1.0, crease=38, flip=False, lamp=None, **par):
        P = np.asarray(P, 'f8').reshape(-1, 3)
        F = np.asarray(F, 'i8').reshape(-1, 3)
        uv = np.asarray(uv, 'f8').reshape(-1, 2)
        P = P @ self.M[:3, :3].T + self.M[:3, 3]
        if flip != (np.linalg.det(self.M[:3, :3]) < 0):
            F = F[:, ::-1]
        if self.play is not None:
            c = next(self.play)
        else:
            lo = uv.min(0)
            c = len(self.charts)
            self.charts.append(dict(lo=lo, size=np.maximum(uv.max(0) - lo, 1e-4), dens=dens, mat=mat, par=par))
            if self.rec is not None:
                self.rec.append(c)
        self.P.append(P); self.F.append(F); self.UV.append(uv - self.charts[c]['lo']); self.C.append(c)
        self.part.append(self.now['part']); self.set.append(self.now['set']); self.crease.append(crease)
        self.lamp.append(np.broadcast_to(np.asarray(self.now['lamp'] if lamp is None else lamp).ravel(), len(P)) if lamp is not None else np.full(len(P), self.now['lamp']))
        self.hue.append(self.now['hue'])

    # ----- shapes -----
    def grid(self, P, mat, uv=None, **k):
        """P: rows by columns by 3. Faces look along (columns x rows)."""
        P = np.asarray(P, 'f8')
        n, m = P.shape[:2]
        if uv is None:
            du = np.linalg.norm(np.diff(P, axis=1), axis=2).max(0)
            dv = np.linalg.norm(np.diff(P, axis=0), axis=2).max(1)
            uv = np.stack(np.meshgrid(np.r_[0, np.cumsum(du)], np.r_[0, np.cumsum(dv)]), -1)
        i = np.arange((n - 1) * m).reshape(n - 1, m)[:, :-1].ravel()
        F = np.vstack([np.column_stack([i, i + 1, i + m + 1]), np.column_stack([i, i + m + 1, i + m])])
        a = np.linalg.norm(np.cross(P.reshape(-1, 3)[F[:, 1]] - P.reshape(-1, 3)[F[:, 0]], P.reshape(-1, 3)[F[:, 2]] - P.reshape(-1, 3)[F[:, 0]]), axis=1)
        self.patch(P, F[a > 1e-9], uv, mat, **k)

    def lathe(self, prof, mat, seg=32, a0=0, a1=360, cut=None, **k):
        """Turns a profile [(radius, z), ...] about Z; listed from bottom to top it looks outward. cut: split into several charts here."""
        prof = np.asarray(prof, 'f8')
        cuts = [0, *(cut or []), len(prof) - 1]
        th = np.radians(np.linspace(a0, a1, seg + 1))
        for a, b in zip(cuts[:-1], cuts[1:]):
            q = prof[a:b + 1]
            P = np.stack([q[:, :1] * np.cos(th), q[:, :1] * np.sin(th), np.repeat(q[:, 1:], len(th), 1)], -1)
            L = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
            R = np.abs(q[:, 0]).max()
            uv = np.stack(np.meshgrid((th - th[0]) * R, L), -1)
            self.grid(P, mat, uv=uv, **k)

    def disc(self, r, z, mat, seg=32, r0=0, rings=1, down=False, dish=0, **k):
        rr = np.linspace(r0, r, rings + 1)
        th = np.linspace(0, TAU, seg + 1)
        P = np.stack([np.outer(rr, np.cos(th)), np.outer(rr, np.sin(th)), z + dish * np.outer((rr / r) ** 2, np.ones(seg + 1))], -1)
        self.grid(P, mat, uv=P[..., :2], flip=down is False, **k)

    def box(self, size, mat, at=(0, 0, 0), sides='xXyYzZ', n=1, **k):
        """n: how often the long side is divided, so that shade can change along it."""
        s = np.asarray(size, 'f8') / 2
        for f in sides:
            ax = 'xyz'.index(f.lower())
            u, v = [(1, 2), (0, 2), (0, 1)][ax]
            nu, nv = (max(1, round(n * s[q] / s.max())) for q in (u, v))
            U, V = np.meshgrid(np.linspace(-s[u], s[u], nu + 1), np.linspace(-s[v], s[v], nv + 1))
            P = np.zeros((*U.shape, 3))
            P[..., u], P[..., v], P[..., ax] = U, V, s[ax] * (1 if f.isupper() else -1)
            out = f.isupper() if ax != 1 else f.islower()
            self.grid(P + np.asarray(at), mat, uv=np.stack([U + s[u], V + s[v]], -1), flip=not out, **k)

    def tube(self, path, r, mat, seg=8, caps=False, closed=False, **k):
        """A pipe along a line; r may change along it."""
        P = np.asarray(path, 'f8')
        r = np.broadcast_to(r, len(P))
        T = np.gradient(P, axis=0) if not closed else np.roll(P[:-1], -1, 0)[np.arange(len(P)) % (len(P) - 1)] - np.roll(P[:-1], 1, 0)[np.arange(len(P)) % (len(P) - 1)]
        T /= np.linalg.norm(T, axis=1, keepdims=True)
        u = np.cross(T[0], (0, 0, 1) if abs(T[0][2]) < .9 else (0, 1, 0))
        U = []
        for t in T:
            u = u - t * (u @ t)
            u /= np.linalg.norm(u)
            U.append(u)
        U = np.array(U)
        V = np.cross(T, U)
        if closed:                                              # share out the leftover twist
            tw = math.atan2(U[-1] @ V[0], U[-1] @ U[0])
            a = -np.linspace(0, tw, len(P))[:, None]
            U, V = U * np.cos(a) + V * np.sin(a), V * np.cos(a) - U * np.sin(a)
        th = np.linspace(0, TAU, seg + 1)
        G = P[:, None] + r[:, None, None] * (U[:, None] * np.cos(th)[None, :, None] + V[:, None] * np.sin(th)[None, :, None])
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        self.grid(G, mat, uv=np.stack(np.meshgrid(th * r.max(), L), -1), crease=60, **k)
        if caps:
            for e, s in ((0, -1), (-1, 1)):
                if r[e] > 1e-3:
                    with self.at(frame(P[e], P[e] + s * T[e])):
                        self.disc(r[e], 0, mat, seg=seg, **k)

    def rod(self, a, b, r, mat, seg=6, **k):
        self.tube([a, b], r, mat, seg=seg, **k)

    def loft(self, rows, mat, **k):
        self.grid(np.asarray(rows), mat, **k)

    def ball(self, r, mat, seg=16, rings=8, a=-90, b=90, squash=1, **k):
        t = np.radians(np.linspace(a, b, rings + 1))
        self.lathe(np.column_stack([np.maximum(r * np.cos(t), 0), r * squash * np.sin(t)]), mat, seg=seg, **k)

    # ----- lights that shine out -----
    def light(self, p, size, color, kind=0, phase=0., lamp=0, to=None):
        """A point of light with a soft glow. kind 0 steady, 1 blinking beacon, 2 lantern that wavers, 3 follows a rim lamp. to: the way it faces."""
        q = self.M[:3, :3] @ np.asarray(to, 'f8') if to is not None else np.zeros(3)
        self.lights.append([*(self.M[:3, :3] @ np.asarray(p, 'f8') + self.M[:3, 3]), size, *color, kind, phase, lamp, *q, self.now['part']])

    def shed(self, p, power, reach=1e9):
        """A lamp whose light is painted on what is around it (power: brightness at one metre)."""
        self.lamps.append([*(self.M[:3, :3] @ np.asarray(p, 'f8') + self.M[:3, 3]), power, reach])

    # ----- put together -----
    def assemble(self):
        P, F, UV, C, part, lamp, hue, sets = [], [], [], [], [], [], [], []
        N = []
        o = 0
        for i in range(len(self.P)):
            p, f = self.P[i], self.F[i]
            N.append(corner_normals(p, f, math.cos(math.radians(self.crease[i]))))
            P.append(p); F.append(f + o); UV.append(self.UV[i])
            n = len(f)
            C.append(np.full(n, self.C[i])); part.append(np.full(n, self.part[i])); lamp.append(self.lamp[i][f]); hue.append(np.full(n, self.hue[i])); sets.append(np.full(n, self.set[i]))
            o += len(p)
        self.p, self.f, self.uv = np.vstack(P), np.vstack(F), np.vstack(UV)
        self.n, self.fc, self.fpart, self.flamp, self.fhue, self.fset = np.vstack(N), np.concatenate(C), np.concatenate(part), np.concatenate(lamp), np.concatenate(hue), np.concatenate(sets)
        print(f'{self.name}: {len(self.f)} triangles, {len(self.charts)} charts', flush=True)

    def pack(self, pad=3):
        """Lays every chart on the sheet, all to one scale (times its own density), as large as fits."""
        size = np.array([c['size'] * c['dens'] for c in self.charts])
        R = self.res
        lo, hi = 0.0, 3 * R / math.sqrt((size[:, 0] * size[:, 1]).sum())
        best = None
        for _ in range(18):
            k = (lo + hi) / 2 if best is not None or _ else hi
            wh = np.ceil(np.clip(size * k, 2, R - pad * 2)) + pad * 2      # what is longer than the sheet is squeezed along its length
            turn = wh[:, 1] > wh[:, 0]
            wh[turn] = wh[turn][:, ::-1]
            at = shelves(wh.astype('i8'), R)
            if at is None:
                hi = k
            else:
                lo, best = k, (k, at, turn, wh)
        k, at, turn, wh = best
        self.k = k
        self.tu, self.turned = np.empty((len(self.f), 3, 2), 'f4'), turn
        c = self.fc
        inner = wh - pad * 2
        uv = self.uv[self.f]
        q = uv / np.array([x['size'] for x in self.charts])[c][:, None]            # 0..1 in the chart
        q = np.where(turn[c][:, None, None], q[..., ::-1], q)
        self.tu = (at[c][:, None] + pad + q * inner[c][:, None]).astype('f4')
        self.metre = np.array([x['size'] for x in self.charts]) / np.where(turn[:, None], inner[:, ::-1], inner)   # metres per texel, along s and t
        print(f'  {k:.1f} texels a metre, sheet {100 * (inner[:, 0] * inner[:, 1]).sum() / R / R:.0f}% used', flush=True)

    def raster(self):
        R = self.res
        self.tid, self.bary = fill(self.tu.astype('f8'), R)
        self.on = np.nonzero(self.tid.ravel() >= 0)[0]
        t = self.tid.ravel()[self.on]
        b = self.bary.reshape(-1, 2)[self.on]
        b = np.column_stack([1 - b.sum(1), b])
        self.texel = lambda v: np.einsum('ij,ij...->i...', b.astype('f4'), v[t].astype('f4'))
        self.tc = self.fc[t]
        self.tt = t
        self.tp = self.texel(self.p[self.f])
        n = self.texel(self.n)
        self.tn = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)
        self.tst = self.texel(self.uv[self.f])

    def scene(self):
        from embreex import rtcore_scene as rs
        from embreex.mesh_construction import TriangleMesh
        s = rs.EmbreeScene()
        T = self.p[self.f[self.fset == 0]].astype('f4')
        TriangleMesh(s, T)
        self.sc = s

    def hidden(self, o, d, far):
        return self.sc.run(o.astype('f4'), d.astype('f4'), dists=np.full(len(o), far, 'f4'), query='OCCLUDED') >= 0

    def cavity(self, reach, rays=24):
        """How much of the near surroundings each texel can see, 0 to 1."""
        P, N = self.tp, self.tn
        out = np.zeros(len(P), 'f4')
        rng = np.random.default_rng(1)
        eps = self.length * 2e-5 + .002
        ph = rng.random(len(P)).astype('f4')
        U = np.cross(N, np.where(np.abs(N[:, 2:]) < .9, A([0, 0, 1]), A([1, 0, 0])))
        U /= np.linalg.norm(U, axis=1, keepdims=True)
        V = np.cross(N, U)
        for i in range(rays):
            z = math.sqrt(1 - (i + .5) / rays)
            a = TAU * (i * .618034 + ph)
            r = math.sqrt(1 - z * z)
            d = U * (np.cos(a) * r)[:, None] + V * (np.sin(a) * r)[:, None] + N * z
            for q in np.array_split(np.arange(len(P)), max(1, len(P) // 400000)):
                out[q] += ~self.hidden(P[q] + N[q] * eps, d[q], reach)
        self.cav = out / rays

    def lamplight(self):
        """Painted light of the ship's own lamps, in units of 1 = a lamp of power 1 from one metre."""
        out = np.zeros(len(self.tp), 'f4')
        eps = self.length * 2e-5 + .002
        for x, y, z, power, reach in self.lamps:
            d = np.array([x, y, z], 'f4') - self.tp
            r2 = (d * d).sum(1)
            q = np.nonzero((r2 < min(reach, math.sqrt(power / .004)) ** 2) & ((d * self.tn).sum(1) > 0))[0]
            if not len(q):
                continue
            r = np.sqrt(r2[q])
            D = d[q] / r[:, None]
            open_ = ~self.sc_run(self.tp[q] + self.tn[q] * eps, D, r - eps * 3 - .02 * r)
            out[q] += open_ * (D * self.tn[q]).sum(1) * power / (r2[q] + .02 * power)
        return out

    def sc_run(self, o, d, far):
        return self.sc.run(o.astype('f4'), d.astype('f4'), dists=np.maximum(far, 1e-3).astype('f4'), query='OCCLUDED') >= 0

    def visible(self, P, N, rays=40):
        """What each corner sees of the sky towards +x -x +y -y +z -z (browser axes come at export): 6 numbers from 0 to 1."""
        out = np.ones((len(P), 6), 'f4')
        i = np.arange(rays) + .5
        eps = self.length * 1e-4 + .003
        for a in range(6):
            ax = a // 2
            s = 1 - 2 * (a % 2)
            z = (1 - i / rays) ** (1 / 4.)                      # a lobe like cos^3 round the axis
            r = np.sqrt(1 - z * z)
            th = i * 2.399963
            D = np.zeros((rays, 3), 'f4')
            D[:, ax], D[:, (ax + 1) % 3], D[:, (ax + 2) % 3] = s * z, r * np.cos(th), r * np.sin(th)
            seen, tot = np.zeros(len(P), 'f4'), np.zeros(len(P), 'f4')
            for d in D:
                nd = N @ d
                q = np.nonzero(nd > .03)[0]
                if len(q):
                    w = np.minimum(nd[q] * 3, 1)
                    seen[q] += w * ~self.hidden(P[q] + N[q] * eps, np.repeat(d[None], len(q), 0), self.length * 3)
                    tot[q] += w
            out[:, a] = np.where(tot > .3, seen / np.maximum(tot, 1e-3), 1)
        return out

    def paint(self, painters, dirt=.75):
        """Asks each material's painter for colour (linear), height (metres), roughness, metal and lamp light."""
        n = len(self.on)
        base, h, rough, metal, em = np.zeros((n, 3), 'f4'), np.zeros(n, 'f4'), np.full(n, .5, 'f4'), np.zeros(n, 'f4'), np.zeros(n, 'f4')
        slope = np.zeros((n, 2), 'f4')
        names = np.array([c['mat'] for c in self.charts])
        for m in dict.fromkeys(names):
            q = np.nonzero((names == m)[self.tc])[0]
            if not len(q):
                continue
            c = Ctx(self, q)
            r = painters[m](c)
            base[q] = np.broadcast_to(np.asarray(r['base'], 'f4'), (len(q), 3))
            for k, v in (('h', h), ('rough', rough), ('metal', metal), ('e', em)):
                if k in r:
                    v[q] = r[k]
            if 'slope' in r:
                slope[q] = r['slope']
        # relief: how the height changes from texel to texel, within one chart
        R = self.res
        H, I = np.zeros(R * R, 'f4'), np.full(R * R, -1, 'i4')
        H[self.on], I[self.on] = h, self.tc
        H, I = H.reshape(R, R), I.reshape(R, R)
        g = []
        for ax in (1, 0):
            a, b, ia, ib = np.roll(H, -1, ax), np.roll(H, 1, ax), np.roll(I, -1, ax) == I, np.roll(I, 1, ax) == I
            g.append(((np.where(ia, a, H) - np.where(ib, b, H)) / np.maximum(ia.astype('i4') + ib, 1)).ravel()[self.on])
        tn = self.turned[self.tc]
        m = self.metre[self.tc]
        gx, gy = g[0] / np.where(tn, m[:, 1], m[:, 0]), g[1] / np.where(tn, m[:, 0], m[:, 1])
        sx, sy = np.where(tn, slope[:, 1], slope[:, 0]), np.where(tn, slope[:, 0], slope[:, 1])
        nn = np.column_stack([-gx + sx, -gy + sy, np.ones(n)])
        nn /= np.linalg.norm(nn, axis=1, keepdims=True)
        cav = self.cav
        base *= (1 - dirt + dirt * cav ** .8)[:, None]
        if self.lamps:
            em = np.maximum(em, np.clip(self.lamplight(), 0, 1))
        self.out = dict(base=base, n=nn[:, :2], rough=np.clip(rough, .04, 1), metal=metal, e=em)
        self.out['base'] = np.clip(base, 0, 1)
        return self.out

    def sheet(self, v, R2):
        """Texels back on the sheet, spread a little past the charts' edges, and made smaller if asked."""
        from scipy.ndimage import distance_transform_edt
        R = self.res
        if not hasattr(self, 'near'):
            _, ix = distance_transform_edt(self.tid < 0, return_indices=True)
            self.near = ix[0] * R + ix[1]
        v = np.asarray(v, 'f4').reshape(len(self.on), -1)
        S = np.zeros((R * R, v.shape[1]), 'f4')
        S[self.on] = v
        S = S[self.near.ravel()].reshape(R, R, -1)
        if R2 == R:
            return S
        from PIL import Image
        return np.dstack([np.asarray(Image.fromarray(S[..., i]).resize((R2, R2), Image.BOX)) for i in range(S.shape[2])])

    def save(self, quality=128, rdo=3):
        from PIL import Image
        os.makedirs(WORK + 'tex', exist_ok=True)
        os.makedirs(OUT, exist_ok=True)
        srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 0, None) ** (1 / 2.4) - .055)
        u8 = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype('u1')
        o = self.out
        a = self.sheet(np.column_stack([o['base'], o['e']]), self.meta.get('res_a', min(self.res, 1024 if self.extra.get('double') else 2048)))
        a = np.dstack([srgb(a[..., :3]), np.sqrt(np.clip(a[..., 3], 0, 1))])
        n = self.sheet(np.column_stack([o['n'] * .5 + .5, o['rough'], o['metal']]), self.res_n)
        Image.fromarray(u8(a), 'RGBA').save(f'{WORK}tex/{self.name}_a.png', compress_level=1)
        Image.fromarray(u8(n), 'RGBA').save(f'{WORK}tex/{self.name}_n.png', compress_level=1)
        json.dump(dict(quality=quality, rdo=rdo), open(f'{WORK}tex/{self.name}.json', 'w'))
        self.geometry()

    def geometry(self):
        """Corners sorted into columns, each stored as differences from the one before: that packs far better."""
        if self.extra.get('double'):                            # models from elsewhere come in any order: neighbours in space become neighbours in the file
            m = self.p[self.f].mean(1)
            q = ((m - m.min(0)) / np.ptp(self.p) * 1023).astype('i8')
            z = np.zeros(len(q), 'i8')
            for b in range(10):
                for a in range(3):
                    z |= ((q[:, a] >> b) & 1) << (3 * b + a)
            o = np.lexsort((z, self.fpart, self.fset))
            for k in ('f', 'tu', 'n', 'fpart', 'flamp', 'fhue', 'fset'):
                setattr(self, k, getattr(self, k)[o])
        f = self.f
        T = len(f)
        P = self.p[f].reshape(-1, 3)
        N = self.n.reshape(-1, 3)
        uv = self.tu.reshape(-1, 2) / self.res
        lo, hi = P.min(0), P.max(0)
        q = np.round((P - lo) / np.maximum(hi - lo, 1e-6) * 4095 + 1e-3).astype('i8') * 16     # the nudge keeps a corner in the middle from falling to either side, which would open a seam
        nq = octa(N)
        uq = np.round(np.clip(uv, 0, 1) * 8191).astype('i8') * 8
        tag = np.column_stack([np.repeat(self.fpart, 3), self.flamp.ravel(), np.repeat(self.fhue, 3)]).astype('i8')
        K = np.column_stack([q, nq, uq, tag])
        _, first, inv = np.unique(K, axis=0, return_index=True, return_inverse=True)
        rank = np.full(len(first), -1, 'i8')                    # corners in the order the triangles want them
        order = np.argsort(first)
        rank[order] = np.arange(len(first))
        idx = rank[inv.ravel()].reshape(T, 3)
        K = K[first[order]]
        good = (idx[:, 0] != idx[:, 1]) & (idx[:, 1] != idx[:, 2]) & (idx[:, 0] != idx[:, 2])
        sets = self.fset[good]
        by = np.argsort(sets, kind='stable')                     # hull first, then glass, sails and dome
        idx, sets = idx[good][by], sets[by]
        P, N = P[first[order]], N[first[order]]
        V = np.round(np.clip(self.visible(P, N), 0, 1) * 31).astype('u1') * 8
        n = len(K)
        cols = [(K[:, i], 'u2') for i in (0, 2, 1)] + [(K[:, 5], 'u2'), (K[:, 6], 'u2')]      # x, z, y -> room axes (z is turned round when read)
        blob = b''
        for c, _ in cols:
            blob += np.diff(c, prepend=0).astype('u2').tobytes()
        for c in (K[:, 3], K[:, 4], *V[:, [0, 1, 4, 5, 3, 2]].T.astype('i8'), K[:, 7], K[:, 8], K[:, 9]):
            blob += np.diff(c, prepend=0).astype('u1').tobytes()
        if len(blob) % 4:
            blob += b'\0' * (4 - len(blob) % 4)
        at = len(blob)
        blob += np.diff(idx.ravel(), prepend=0).astype('i4').tobytes()
        room = lambda v: [round(float(v[0]), 4), round(float(v[2]), 4), round(float(-v[1]), 4)]
        L = [[*room(l[:3]), *[round(float(x), 4) for x in l[3:10]], *room(l[10:13]), int(l[13])] for l in self.lights]
        J = dict(self.meta, name=self.name, length=self.length, verts=n, tris=len(idx), index=at, sets=np.bincount(sets, minlength=4).tolist(), lo=[lo[0], lo[2], -lo[1]], hi=[hi[0], hi[2], -hi[1]], lights=L, extra=self.extra)
        open(f'{OUT}{self.name}.pack', 'wb').write(gzip.compress(blob, 9))
        json.dump(J, open(f'{OUT}{self.name}.json', 'w'), separators=(',', ':'), default=lambda v: v.tolist() if hasattr(v, 'tolist') else float(v))
        print(f'  {n} corners, {len(idx)} triangles, pack {os.path.getsize(OUT + self.name + ".pack") // 1024} KB, {time.time() - self.t0:.0f} s', flush=True)

    def finish(self, painters, reach=None, dirt=.75, rays=24, pad=3, **k):
        self.assemble(); self.pack(pad); self.raster(); self.scene()
        self.cavity(reach or self.length * .04, rays)
        self.paint(painters, dirt)
        self.save(**k)


class Ctx:
    """What a painter sees: one entry per texel of its material."""
    def __init__(self, ship, q):
        self.ship, self.q = ship, q
        self.s, self.t = ship.tst[q].T
        self.P, self.N, self.cav = ship.tp[q], ship.tn[q], ship.cav[q]
        self.x, self.y, self.z = self.P.T
        self.c = ship.tc[q]
        m = ship.metre[self.c]
        self.tx = np.maximum(m[:, 0], m[:, 1]).astype('f4')
        size = np.array([c['size'] for c in ship.charts], 'f4')
        self.w, self.h = size[self.c].T
        self.edge = np.minimum(np.minimum(self.s, self.w - self.s), np.minimum(self.t, self.h - self.t))
        self.st = np.column_stack([self.s, self.t, self.c * 3.7])
        self.n = len(q)

    def par(self, name, default=0.):
        v = np.array([np.asarray(c['par'].get(name, default), 'f4') for c in self.ship.charts])
        return v[self.c]

    def line(self, d, w):
        """1 inside a line of half-width w, softened over a texel. Lines thinner than a texel fade instead of breaking up."""
        k = np.maximum(self.tx, w)
        return np.clip((k - np.abs(d)) / np.maximum(self.tx, 1e-6) + .5, 0, 1) * np.minimum(1, w / k * 1.0 + .15)

    def fill(self, d):
        """1 where d > 0, softened."""
        return np.clip(d / self.tx + .5, 0, 1)

    def cells(self, w, h, stagger=.5, s=None, t=None, seed=0):
        """Plates or planks: distance to the nearest seam, two random numbers per plate, and the place inside it."""
        s, t = (self.s if s is None else s), (self.t if t is None else t)
        row = np.floor(t / h)
        u = s / w + (rnd(row, seed) if stagger == 'x' else stagger * row)
        col = np.floor(u)
        fu, fv = (u - col) * w, t - row * h
        d = np.minimum(np.minimum(fu, w - fu), np.minimum(fv, h - fv))
        return d, rnd(col, row, seed + 1.7), rnd(col, row, seed + 9.1), fu, fv


# ---------- the parts that count ----------
@njit(cache=True)
def _normals(f, w, fn, area, cosc, start, faces):
    out = np.zeros((len(f), 3, 3))
    for i in range(len(f)):
        for j in range(3):
            v = w[f[i, j]]
            for a in range(start[v], start[v + 1]):
                k = faces[a]
                if fn[i, 0] * fn[k, 0] + fn[i, 1] * fn[k, 1] + fn[i, 2] * fn[k, 2] > cosc:
                    out[i, j] += fn[k] * area[k]
    return out


def corner_normals(p, f, cosc):
    """A normal for each corner of each triangle, smoothed over faces that meet at less than the crease angle."""
    size = np.ptp(p, axis=0).max() + 1e-9
    _, w = np.unique(np.round(p / size * 2e5).astype('i8'), axis=0, return_inverse=True)
    w = w.ravel()
    c = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
    ar = np.linalg.norm(c, axis=1)
    fn = c / np.maximum(ar, 1e-12)[:, None]
    g = w[f].ravel()
    o = np.argsort(g, kind='stable')
    start = np.searchsorted(g[o], np.arange(w.max() + 2))
    n = _normals(f, w, fn, ar, cosc, start, o // 3)
    l = np.linalg.norm(n, axis=2, keepdims=True)
    return np.where(l > 1e-12, n / np.maximum(l, 1e-12), fn[:, None])


@njit(cache=True)
def _sky(wh, order, R):
    at = np.zeros((len(wh), 2), np.int64)
    sky = np.zeros(R, np.int64)
    for i in order:
        w, h = wh[i]
        if w > R:
            return at, False
        bx, by = -1, 1 << 40
        x = 0
        while x + w <= R:
            y = sky[x]
            last = x
            for k in range(x, x + w):
                if sky[k] > y:
                    y = sky[k]
            if y < by:
                bx, by = x, y
            n = x + 1                                            # jump to the next step in the skyline
            while n + w <= R and sky[n] == sky[n - 1]:
                n += 1
            x = n if n + w <= R else (R - w if x < R - w else R)
        if by + h > R:
            return at, False
        at[i, 0], at[i, 1] = bx, by
        for k in range(bx, bx + w):
            sky[k] = by + h
    return at, True


def shelves(wh, R):
    at, ok = _sky(wh, np.lexsort((-wh[:, 0], -wh[:, 1])), R)
    return at if ok else None


@njit(cache=True)
def fill(tu, R):
    tid = np.full((R, R), -1, np.int32)
    best = np.full((R, R), -1e9, np.float32)
    bar = np.zeros((R, R, 2), np.float32)
    for i in range(len(tu)):
        ax, ay, bx, by, cx, cy = tu[i, 0, 0], tu[i, 0, 1], tu[i, 1, 0], tu[i, 1, 1], tu[i, 2, 0], tu[i, 2, 1]
        det = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
        if abs(det) < 1e-9:
            continue
        span = max(abs(bx - ax), abs(cx - ax), abs(cx - bx), abs(by - ay), abs(cy - ay), abs(cy - by))
        tol = -.75 * span / abs(det)                              # reach three quarters of a texel past each edge
        for y in range(max(0, int(min(ay, by, cy)) - 1), min(R, int(max(ay, by, cy)) + 2)):
            for x in range(max(0, int(min(ax, bx, cx)) - 1), min(R, int(max(ax, bx, cx)) + 2)):
                px, py = x + .5 - ax, y + .5 - ay
                u = (px * (cy - ay) - (cx - ax) * py) / det
                v = ((bx - ax) * py - px * (by - ay)) / det
                m = min(u, v, 1 - u - v)
                if m >= tol and (tid[y, x] < 0 or (best[y, x] < 0 and m > best[y, x])):
                    tid[y, x], best[y, x], bar[y, x, 0], bar[y, x, 1] = i, m, u, v
    return tid, bar


def octa(n):
    """A direction in two bytes."""
    n = n[:, [0, 2, 1]] * A(1, 1, -1)                             # room axes
    n = n / np.maximum(np.abs(n).sum(1, keepdims=True), 1e-9)
    s = np.where(n[:, :2] >= 0, 1, -1)
    q = np.where(n[:, 2:] >= 0, n[:, :2], (1 - np.abs(n[:, [1, 0]])) * s)
    return np.round(q * 127).astype('i8')
