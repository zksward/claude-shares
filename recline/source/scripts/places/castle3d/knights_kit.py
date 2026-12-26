"""Armourer's tools: plates as grids of points with real edges, gathered bone by bone, plus a pose function to test them.

A `Knight` collects geometry. Everything rigid goes into one object per bone; everything soft into one object per name with vertex groups.
Left is -X. Pieces for the right side are made by mirroring (`with K.side(1)`)."""
import contextlib
import math

import bmesh
import bpy
import numpy as np

import place  # noqa: F401
import kit

A = np.array
TAU = math.tau


def unit(a):
    return a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1e-12)


def ease(x, a=0.0, b=1.0):
    t = np.clip((np.asarray(x, 'f8') - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def bump(x, c, w):
    return np.exp(-((np.asarray(x, 'f8') - c) / w) ** 2)


def curve(keys, t):
    """Smooth (monotone-ish Catmull-Rom) curve through rows (t, a, b, ...). Returns an array t.shape + (n,)."""
    k = A(sorted(map(tuple, keys)), 'f8'); x, y = k[:, 0], k[:, 1:]
    t = np.asarray(t, 'f8'); s = np.clip(t, x[0], x[-1])
    i = np.clip(np.searchsorted(x, s, 'right') - 1, 0, len(x) - 2)
    d = (y[1:] - y[:-1]) / (x[1:] - x[:-1])[:, None]
    m = np.concatenate([d[:1], (d[1:] + d[:-1]) / 2, d[-1:]])
    if len(d) > 1:  # no overshoot
        z = d[1:] * d[:-1] <= 0
        m[1:-1][z] = 0
        lim = 3 * np.minimum(np.abs(d[1:]), np.abs(d[:-1])); m[1:-1] = np.clip(m[1:-1], -lim, lim)
    h = (x[i + 1] - x[i]); u = ((s - x[i]) / h)[..., None]; h = h[..., None]
    return (2 * u ** 3 - 3 * u ** 2 + 1) * y[i] + (u ** 3 - 2 * u ** 2 + u) * h * m[i] + (-2 * u ** 3 + 3 * u ** 2) * y[i + 1] + (u ** 3 - u ** 2) * h * m[i + 1]


def mid(ridges, n0, a=0.0, b=1.0, d=.006):
    """Sample places from a to b: about n0 even ones, plus a tight trio at each ridge so that it comes out crisp."""
    r = [q for q in ridges]
    base = [x for x in np.linspace(a, b, n0) if all(abs(x - q) > d * 1.7 for q in r)]
    extra = [q + e for q in r for e in (-d, 0, d) if a <= q + e <= b]
    return A(sorted(set(np.round(base + extra, 6))))


def ridge(u, ridges, d=.006):
    """1 on each ridge, 0 one step away."""
    u = np.asarray(u, 'f8')
    out = np.zeros_like(u)
    for q in ridges:
        out = np.maximum(out, np.clip(1 - np.abs(u - q) / d, 0, 1))
    return out


BEAD = [(-.68, .14), (.12, 1.2), (.85, -.30)]


class Knight:
    def __init__(self, name, seed=1):
        self.name, self.parts, self.s = name, {}, -1
        self.rnd = np.random.default_rng(seed)
        self.xf = None

    @contextlib.contextmanager
    def side(self, s):
        """s = -1: the man's left, as modelled. s = 1: mirrored to his right."""
        old, self.s = self.s, s
        yield
        self.s = old

    @contextlib.contextmanager
    def at(self, M):
        """Points are first taken through the 4x4 M (rotation, scale, place)."""
        old = self.xf
        self.xf = np.asarray(M, 'f8') if old is None else old @ np.asarray(M, 'f8')
        yield
        self.xf = old

    def add(self, bone, v, f, uv, mat, w=None, flat=False):
        """v (n,3); f list of index tuples (outside anti-clockwise); uv per vertex (n,2) or a list per face corner; w: per-vertex weights {bone: array}."""
        v = np.asarray(v, 'f8').reshape(-1, 3)
        flip = self.s == 1
        if self.xf is not None:
            v = v @ self.xf[:3, :3].T + self.xf[:3, 3]
            flip ^= np.linalg.det(self.xf[:3, :3]) < 0
        if self.s == 1:
            v = v * [-1, 1, 1]
        if bone[-2:] == '_*':
            bone = bone[:-1] + ('R' if self.s == 1 else 'L')
        p = self.parts.setdefault(bone, dict(v=[], f=[], uv=[], m=[], mats=[], w=[], n=0, flat=[]))
        if mat not in p['mats']:
            p['mats'].append(mat)
        mi = p['mats'].index(mat)
        per = isinstance(uv, list)
        for i, q in enumerate(f):
            c = uv[i] if per else [uv[j] for j in q]
            q = [p['n'] + int(j) for j in q]
            if flip:
                q, c = q[::-1], list(c)[::-1]
            p['f'].append(q); p['uv'].append(c); p['m'].append(mi); p['flat'].append(flat)
        p['v'].append(v); p['w'].append((p['n'], w, self.s)); p['n'] += len(v)

    # ---- plates

    def shell(self, bone, P, mat, closed=False, rims={}, size=.5, out=1, uvs=None, w=None, core=None):
        """P (nu, nv, 3): a sheet. rims: {'v0'|'v1'|'u0'|'u1': ('roll', r[, mat]) | ('lip', thickness, depth) | ('band', width, height, mat)}.
        `closed`: joined up in u. out = -1 turns it inside out (else it faces away from its own middle)."""
        P = np.asarray(P, 'f8'); nu, nv = P.shape[:2]
        wrap = lambda a: np.concatenate([a, a[:1]], 0) if closed else a
        du = (np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else np.gradient(P, axis=0)
        dv = np.gradient(P, axis=1)
        N = np.cross(du, dv)
        for a, b in ((0, 1), (-1, -2)):  # poles
            z = np.linalg.norm(N[:, a], axis=1) < 1e-10
            N[z, a] = N[z, b]
        N = unit(N)
        c = P.reshape(-1, 3).mean(0) if core is None else A(core)
        sg = out * (1 if ((P - c) * N).sum() >= 0 else -1)
        N *= sg
        Q = wrap(P)
        if uvs is None:
            lu = np.linalg.norm(np.diff(Q, axis=0), axis=2).mean(1); lv = np.linalg.norm(np.diff(P, axis=1), axis=2).mean(0)
            U = np.concatenate([[0], np.cumsum(lu)]) / size; V = np.concatenate([[0], np.cumsum(lv)]) / size
            o = self.rnd.random(2)
            uvs = np.stack(np.meshgrid(U + o[0], V + o[1], indexing='ij'), -1)
        W = None if w is None else {k: np.asarray(q) for k, q in w.items()}
        self._grid(bone, P, closed, sg, uvs, mat, W)
        for e, r in rims.items():
            if e[0] == 'v':
                j = 0 if e == 'v0' else nv - 1; k = 1 if e == 'v0' else nv - 2
                E, I, n = P[:, j], P[:, k], N[:, j]; ue = uvs[:, j]; cl = closed; g = -1 if e == 'v0' else 1
                We = None if W is None else {q: a[:, j] for q, a in W.items()}
            else:
                j = 0 if e == 'u0' else nu - 1; k = 1 if e == 'u0' else nu - 2
                E, I, n = P[j], P[k], N[j]; ue = uvs[j]; cl = False; g = 1 if e == 'u0' else -1
                We = None if W is None else {q: a[j] for q, a in W.items()}
            t = E - I; t -= (t * n).sum(1, keepdims=True) * n
            al = np.gradient(E, axis=0) if not cl else np.roll(E, -1, 0) - np.roll(E, 1, 0)   # away from the plate, square to the edge
            al = unit(al); t -= (t * al).sum(1, keepdims=True) * al; t = unit(t)
            m2 = mat
            if r[0] == 'roll':
                m2 = r[2] if len(r) > 2 else mat
                prof = [(a * r[1], b * r[1]) for a, b in BEAD] + [(-.006, -.0022)]
            elif r[0] == 'rope':
                m2 = r[2] if len(r) > 2 else mat
                prof = [(a * r[1], b * r[1]) for a, b in BEAD] + [(-.006, -.0022)]
            elif r[0] == 'band':
                m2 = r[3]
                prof = [(-r[1], .0002), (-r[1] + .0008, r[2]), (-.0004, r[2]), (.0008, 0), (0, -.002), (-.008, -.002)]
            else:
                th, dp = r[1], r[2]
                prof = [(0, 0), (th * .45, -th * .75), (-dp, -th)]
            R = np.stack([E + t * a + n * b for a, b in prof], 1)
            if r[0] == 'rope':  # a twisted edge
                L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(E, axis=0), axis=1))])
                R[:, 1:2] += (n * (.25 * r[1] * np.sin(np.arange(len(E)) * math.pi))[:, None])[:, None]
            uu = np.stack([ue + A([0, a / size]) for a, b in prof], 1)
            Wr = None if We is None else {q: np.repeat(a[:, None], len(prof), 1) for q, a in We.items()}
            self._grid(bone, R, cl, sg * g, uu, m2, Wr)
        return P, N

    def _grid(self, bone, P, closed, sg, uvs, mat, W):
        nu, nv = P.shape[:2]
        f, c = [], []
        for i in range(nu if closed else nu - 1):
            i1 = (i + 1) % nu; j1 = i + 1
            for j in range(nv - 1):
                q = [i * nv + j, i1 * nv + j, i1 * nv + j + 1, i * nv + j + 1]
                a = min(j1, uvs.shape[0] - 1)
                k = [uvs[i, j], uvs[a, j], uvs[a, j + 1], uvs[i, j + 1]]
                if a == i:   # closed rim: the uv strip has no last column, step on by one
                    st = uvs[1] - uvs[0]; k[1], k[2] = uvs[i, j] + st[j], uvs[i, j + 1] + st[j + 1]
                if sg < 0:
                    q, k = q[::-1], k[::-1]
                f.append(q); c.append(k)
        self.add(bone, P.reshape(-1, 3), f, c, mat, None if W is None else {k: a.reshape(-1) for k, a in W.items()})

    def tube(self, bone, keys, mat, phi=None, lo=None, hi=None, nu=24, nv=6, us=None, vs=None, disp=None, axis=None, pw=2.0, **k):
        """Sections stacked in z: keys rows (z, cx, cy, ax, front, back). phi (a, b) degrees: 0 = +X, 90 = front (+Y), 180 = the man's left, 270 = back; None = all the way round.
        lo, hi: heights, numbers or functions of the angle (degrees). disp(phi, v, z) pushes outwards. pw > 2 squares the section."""
        closed = phi is None
        if closed:
            a = np.linspace(0, 360, nu, endpoint=False) if us is None else np.asarray(us) * 360
        else:
            a = phi[0] + (phi[1] - phi[0]) * (np.linspace(0, 1, nu) if us is None else np.asarray(us))
        v = np.linspace(0, 1, nv) if vs is None else np.asarray(vs, 'f8')
        z0 = min(q[0] for q in keys); z1 = max(q[0] for q in keys)
        f = lambda h, d: np.broadcast_to(d if h is None else h(a) if callable(h) else h, a.shape).astype('f8')
        lo, hi = f(lo, z0), f(hi, z1)
        z = lo[:, None] + (hi - lo)[:, None] * v[None]
        s = curve(keys, z)
        r = np.radians(a)[:, None]
        co, si = np.cos(r), np.sin(r)
        if pw != 2:
            m = (np.abs(co) ** pw + np.abs(si) ** pw) ** (-1 / pw)
            co, si = co * m, si * m
        dd = 0 if disp is None else disp(np.broadcast_to(a[:, None], z.shape), np.broadcast_to(v[None], z.shape), z)
        X = s[..., 0] + (s[..., 2] + dd) * co
        Y = s[..., 1] + (np.where(si > 0, s[..., 3], s[..., 4]) + dd) * si
        P = np.stack([X, Y, z], -1)
        if k.pop('ret', False):
            return P
        k.setdefault('core', (s[..., 0].mean(), s[..., 1].mean(), z.mean()))
        return self.shell(bone, P, mat, closed=closed, **k)

    def sect(self, keys, a, z, off=0, pw=2.0):
        """Points on the stacked sections `keys` at angles a (degrees) and heights z (arrays that broadcast), pushed out by off."""
        a, z, off = np.broadcast_arrays(np.asarray(a, 'f8'), np.asarray(z, 'f8'), np.asarray(off, 'f8'))
        s = curve(keys, z); r = np.radians(a); co, si = np.cos(r), np.sin(r)
        if pw != 2:
            m = (np.abs(co) ** pw + np.abs(si) ** pw) ** (-1 / pw); co, si = co * m, si * m
        return np.stack([s[..., 0] + (s[..., 2] + off) * co, s[..., 1] + (np.where(si > 0, s[..., 3], s[..., 4]) + off) * si, z], -1)

    def cup(self, bone, c, prof, wide, mat, psi, lam=(-78, 78), nu=14, nv=11, sharp=1.0, disp=None, tilt=0, us=None, vs=None, **k):
        """A plate that turns about a hinge along X through c. prof: rows (angle, radius) in the side view, 0 = front, 90 = up, 180 = back;
        `wide` half width at the hinge ends (one number, or (outer, inner)); lam: how far it reaches to each side (-90 = the left end)."""
        p = psi[0] + (psi[1] - psi[0]) * (np.linspace(0, 1, nu) if us is None else np.asarray(us))
        l = lam[0] + (lam[1] - lam[0]) * (np.linspace(0, 1, nv) if vs is None else np.asarray(vs))
        rho = curve(prof, p)[:, 0][:, None]
        L = np.radians(l)[None]
        wl, wr = wide if isinstance(wide, tuple) else (wide, wide)
        x = np.where(np.sin(L) < 0, wl, wr) * np.sin(L)
        cr = np.cos(L) ** sharp
        if disp is not None:
            d = disp(np.broadcast_to(p[:, None], (len(p), len(l))), np.broadcast_to(l[None], (len(p), len(l))))
        else:
            d = np.zeros((len(p), len(l)))
        q = np.radians(p + tilt)[:, None]
        x = np.broadcast_to(x, d.shape) + d * np.sin(L)
        rr = rho * cr + d * np.cos(L)
        P = np.stack([c[0] + x, c[1] + rr * np.cos(q), c[2] + rr * np.sin(q)], -1)
        if k.pop('ret', False):
            return P
        k.setdefault('core', c)
        return self.shell(bone, P, mat, **k)

    def drop(self, bones, hide):
        """Take out faces that nobody can see: hide(corner points (n,3)) -> True where hidden; a face goes if all its corners are."""
        for b in bones:
            p = self.parts[b]; h = hide(np.concatenate(p['v']))
            keep = [i for i, f in enumerate(p['f']) if not all(h[j] for j in f)]
            for q in ('f', 'uv', 'm', 'flat'):
                p[q] = [p[q][i] for i in keep]

    # ---- small things

    def rivet(self, bone, p, n, r=.0032, mat=None, h=.55, sides=5):
        p, n = A(p, 'f8'), unit(A(n, 'f8'))
        a = unit(np.cross(n, [0, 0, 1] if abs(n[2]) < .9 else [1, 0, 0])); b = np.cross(n, a)
        v = [p - n * r * .1 + (a * math.cos(t) + b * math.sin(t)) * r for t in np.arange(sides) * TAU / sides] + [p + n * r * h]
        self.add(bone, v, [(i, (i + 1) % sides, sides) for i in range(sides)], np.tile(self.rnd.random(2), (sides + 1, 1)) + A(v)[:, :2] * 2, mat)

    def rivets(self, bone, P, N, where, mat, r=.0032):
        """On a finished plate: where = [(iu, iv) fractions 0..1]."""
        nu, nv = P.shape[:2]
        for a, b in where:
            x, y = a * (nu - 1), b * (nv - 1); i, j = min(int(x), nu - 2), min(int(y), nv - 2); fx, fy = x - i, y - j
            m = lambda Q: (Q[i, j] * (1 - fx) + Q[i + 1, j] * fx) * (1 - fy) + (Q[i, j + 1] * (1 - fx) + Q[i + 1, j + 1] * fx) * fy
            self.rivet(bone, m(P), m(N), r, mat)

    def lathe(self, bone, p, d, prof, mat, n=12, size=.5, twist=0, squash=(1, 1), flute=None):
        """Turned round the axis d from p: prof rows (radius, along)."""
        p, d = A(p, 'f8'), unit(A(d, 'f8'))
        a = unit(np.cross(d, [0, 1, 0] if abs(d[1]) < .9 else [1, 0, 0])); b = np.cross(d, a)
        t = np.arange(n) * TAU / n
        R = np.stack([(p + d * z)[None] + (np.cos(t + twist * k)[:, None] * a * squash[0] + np.sin(t + twist * k)[:, None] * b * squash[1]) * (r * (1 if flute is None else flute(t)[:, None]))
                      for k, (r, z) in enumerate(prof)], 1)
        nv = len(prof); L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(A(prof, 'f8'), axis=0).T))]) / size
        o = self.rnd.random(2); rm = max(q[0] for q in prof)
        uv = np.stack(np.meshgrid(np.arange(n + 1) / n * TAU * rm / size + o[0], L + o[1], indexing='ij'), -1)
        self._grid(bone, R, True, 1, uv, mat, None)

    def rod(self, bone, pts, r, mat, n=6, flat=1.0, up=(0, 0, 1), size=.5, w=None, caps=True):
        """A tube along points; r a number or a list; flat < 1 squashes it along `up`."""
        P = A(pts, 'f8'); r = np.broadcast_to(np.asarray(r, 'f8'), (len(P),))
        d = unit(np.gradient(P, axis=0)); up = unit(A(up, 'f8'))
        a = unit(np.cross(d, up)); b = np.cross(a, d)
        t = np.arange(n) * TAU / n + (math.pi / n)
        R = P[:, None] + (a[:, None] * np.cos(t)[None, :, None] + b[:, None] * np.sin(t)[None, :, None] * flat) * r[:, None, None]
        R = R.transpose(1, 0, 2)
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]) / size
        o = self.rnd.random(2)
        uv = np.stack(np.meshgrid(np.arange(n + 1) / n * TAU * r.max() / size + o[0], L + o[1], indexing='ij'), -1)
        W = None if w is None else {k: np.repeat(np.asarray(q)[None], n, 0) for k, q in w.items()}
        self._grid(bone, R, True, -1, uv, mat, W)
        if caps and w is None:
            for e, q in ((0, range(n)), (-1, range(n - 1, -1, -1))):
                self.add(bone, R[:, e], [tuple(q)], R[:, e][:, :2] / size, mat)

    def ribbon(self, bone, P, B, wid, th, mat, size=.3, w=None):
        """A strap: middle line P, across direction B, `wid` wide, `th` thick, four sides."""
        P = A(P, 'f8'); B = unit(np.broadcast_to(A(B, 'f8'), P.shape)); d = unit(np.gradient(P, axis=0)); n = unit(np.cross(d, B))
        mid = A([-.095, 0, 0]) if bone.startswith('upleg') else A([-.11, .02, 0]) if bone.startswith('foot') else A([0, 0, 0])
        if float((n * (P - mid) * [1, 1, 0]).sum()) < 0:   # a strap lies on the body: its good side looks away from it
            B, n = -B, -n
        wid = np.broadcast_to(np.asarray(wid, 'f8'), (len(P),))[:, None]
        R = np.stack([P + B * wid / 2, P + B * wid / 2 + n * th, P - B * wid / 2 + n * th, P - B * wid / 2], 0)
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]) / size
        ww = float(wid.max()) / size
        uv = np.stack([np.stack([np.full(len(P), u) + .3, L], -1) for u in (0, .01, .01 + ww, .02 + ww)], 0)
        W = None if w is None else {k: np.repeat(np.asarray(q)[None], 4, 0) for k, q in w.items()}
        self._grid(bone, R, False, 1, uv, mat, W)
        return P + n * th, n

    def prism(self, bone, poly, o, a, b, n, mat, bevel=.001, size=.5):
        """A cut-out plate: poly [(s, t)] anti-clockwise seen from +n, set at o on axes a, b, half thickness n (vector); both faces."""
        o, a, b, n = (A(q, 'f8') for q in (o, a, b, n))
        poly = A(poly, 'f8'); m = len(poly); c = poly.mean(0)
        q = lambda s, z: o + (c + (poly - c) * s)[:, :1] * a + (c + (poly - c) * s)[:, 1:] * b + n * z
        ex = float(np.abs(poly - c).max()); s = 1 - bevel / ex
        v = np.concatenate([q(s, 1), q(1, .2), q(1, -.2), q(s, -1)])
        f = [tuple(range(m)), tuple(range(4 * m - 1, 3 * m - 1, -1))]
        for k in range(3):
            f += [(k * m + (i + 1) % m, k * m + i, (k + 1) * m + i, (k + 1) * m + (i + 1) % m) for i in range(m)]
        uv = np.tile(poly / size, (4, 1)) + self.rnd.random(2)
        self.add(bone, v, f, uv, mat)

    # ---- into Blender

    def finish(self, angle=40):
        out = []
        for bone, p in self.parts.items():
            soft = any(w[1] is not None for w in p['w'])
            v = np.concatenate(p['v'])
            me = bpy.data.meshes.new(f'{self.name}_{bone}')
            me.from_pydata(v.tolist(), [], p['f'])
            for m in p['mats']:
                me.materials.append(m)
            me.polygons.foreach_set('material_index', p['m'])
            me.polygons.foreach_set('use_smooth', [not q for q in p['flat']])
            me.uv_layers.new(name='uv').data.foreach_set('uv', A([c for q in p['uv'] for c in q], 'f4').ravel())
            o = kit.link(bpy.data.objects.new(me.name, me))
            if soft:
                gs = {}
                for start, w, s in p['w']:
                    tot = sum(w.values())
                    for b, a in w.items():
                        b = b[:-1] + ('R' if s == 1 else 'L') if b[-2:] == '_*' else b
                        g = gs.get(b) or gs.setdefault(b, o.vertex_groups.new(name=b))
                        for i, x in enumerate(np.asarray(a) / tot):
                            if x > .001:
                                g.add([start + i], float(x), 'REPLACE')
                o['soft'] = True
            else:
                o['bone'] = bone
            o['lm'] = 'vert'
            bm = bmesh.new(); bm.from_mesh(me)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-6)
            bmesh.ops.triangulate(bm, faces=[q for q in bm.faces if len(q.verts) > 4])
            bad = [q for q in bm.faces if q.calc_area() < 1e-10]
            bmesh.ops.delete(bm, geom=bad, context='FACES_ONLY')
            bmesh.ops.delete(bm, geom=[q for q in bm.verts if not q.link_faces], context='VERTS')
            bm.to_mesh(me); bm.free()
            me.set_sharp_from_angle(angle=math.radians(angle))
            out.append(o)
        return out


# ---- posing, for tests ---------------------------------------------------------------------

def rot(x=0, y=0, z=0):
    x, y, z = np.radians([x, y, z]); c, s = np.cos, np.sin
    X = A([[1, 0, 0], [0, c(x), -s(x)], [0, s(x), c(x)]]); Y = A([[c(y), 0, s(y)], [0, 1, 0], [-s(y), 0, c(y)]]); Z = A([[c(z), -s(z), 0], [s(z), c(z), 0], [0, 0, 1]])
    return Z @ Y @ X


def matrices(BONES, pose, free={}):
    """World 4x4 per bone. pose: bone -> (x, y, z) degrees about the room's axes at the rest pose; x > 0 swings a hanging limb forward. free: bone -> world rotation in degrees
    (the bone keeps its parent's place but not its turning)."""
    M = {}

    def get(b):
        if b in M:
            return M[b]
        d = BONES[b]; at = A(d['at'], 'f8')
        P = np.eye(4) if d['parent'] is None else get(d['parent'])
        if b in free:
            p = P[:3, :3] @ at + P[:3, 3]; R = rot(*free[b])
        else:
            R = P[:3, :3] @ rot(*pose.get(b, (0, 0, 0))); p = P[:3, :3] @ at + P[:3, 3]
        T = np.eye(4); T[:3, :3] = R; T[:3, 3] = p - R @ at + (A(pose['move'], 'f8') if d['parent'] is None and 'move' in pose else 0)
        M[b] = T
        return T
    for b in BONES:
        get(b)
    return M


def pose(objs, BONES, turns, free={}, at=(0, 0, 0), turn=0):
    """Bake a pose into the meshes, then stand the knight at `at`, turned `turn` degrees."""
    M = matrices(BONES, turns, free)
    G = np.eye(4); G[:3, :3] = rot(z=turn); G[:3, 3] = at
    for o in objs:
        me = o.data; n = len(me.vertices)
        v = np.empty(n * 3); me.vertices.foreach_get('co', v); v = np.c_[v.reshape(-1, 3), np.ones(n)]
        if o.get('bone'):
            q = v @ (G @ M[o['bone']]).T
        else:
            names = [g.name for g in o.vertex_groups]; q = np.zeros((n, 4))
            for i, x in enumerate(me.vertices):
                assert 1 <= len(x.groups) <= 2, (o.name, i, len(x.groups))
                for g in x.groups:
                    q[i] += g.weight * (G @ M[names[g.group]] @ v[i])
        me.vertices.foreach_set('co', q[:, :3].astype('f4').ravel()); me.update()


def prune(objs, BONES, poses, cache, log=False):
    """Drop every face that cannot be seen from anywhere in the room in any of `poses` [(turns, free)], as the headset draws them (front sides only).
    The answer is kept in the file `cache` for as long as the shapes stay the same."""
    import hashlib
    import os
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    V, T, own = [], [], []
    sizes = []
    for o in objs:
        me = o.data; me.calc_loop_triangles()
        v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', v)
        t = np.empty(len(me.loop_triangles) * 3, 'i4'); me.loop_triangles.foreach_get('vertices', t)
        p = np.empty(len(me.loop_triangles), 'i4'); me.loop_triangles.foreach_get('polygon_index', p)
        V.append(v.reshape(-1, 3)); T.append(t.reshape(-1, 3)); own.append(p); sizes.append(len(me.polygons))
    key = hashlib.md5(b''.join(np.round(v, 5).tobytes() + t.tobytes() for v, t in zip(V, T)) + repr(poses).encode()).hexdigest()
    seen = None
    if os.path.exists(cache):
        z = np.load(cache)
        if str(z['key']) == key:
            seen = np.split(z['seen'], np.cumsum(sizes)[:-1])
    if seen is None:
        i = np.arange(110) + .5; h = 1 - 1.42 * i / 110; a = i * 2.399963
        D = np.stack([np.sqrt(1 - h * h) * np.cos(a), np.sqrt(1 - h * h) * np.sin(a), h], 1); D = D[np.random.default_rng(0).permutation(len(D))]
        base = np.cumsum([0] + [len(v) for v in V]); tri = np.concatenate([t + b for t, b in zip(T, base)])
        ok = np.zeros(len(tri), bool)
        for turns, free in poses:
            M = matrices(BONES, turns, free); P = []
            for o, v in zip(objs, V):
                q = np.c_[v, np.ones(len(v))]
                if o.get('bone'):
                    P.append((q @ M[o['bone']].T)[:, :3]); continue
                names = [g.name for g in o.vertex_groups]; r = np.zeros((len(v), 4))
                W = np.zeros((len(names), len(v)))
                for j, x in enumerate(o.data.vertices):
                    for g in x.groups:
                        W[g.group, j] = g.weight
                for g, nm in enumerate(names):
                    r += W[g][:, None] * (q @ M[nm].T)
                P.append(r[:, :3])
            P = np.concatenate(P); c = P[tri]; n = unit(np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0])); m = c.mean(1)
            S = np.stack([m] + [m * .22 + c[:, j] * .78 for j in range(3)], 1) + n[:, None] * .0004
            bvh = BVHTree.FromPolygons(P.tolist(), tri.tolist(), all_triangles=True)
            nl = n.tolist()
            for f in np.where(~ok)[0]:
                for d in D[(D @ n[f]) > .08]:
                    dv = Vector(d)
                    for s in S[f]:
                        s = Vector(s); clear = True
                        for _ in range(14):
                            hit = bvh.ray_cast(s, dv, 4)
                            if hit[2] is None:
                                break
                            k = nl[hit[2]]
                            if k[0] * d[0] + k[1] * d[1] + k[2] * d[2] > 0:
                                clear = False; break
                            s = hit[0] + dv * 2e-4
                        if clear:
                            ok[f] = True; break
                    if ok[f]:
                        break
            if log:
                print('unseen', int((~ok).sum()), flush=True)
        seen = []; k = 0
        for t, p, sz in zip(T, own, sizes):
            s = np.zeros(sz, bool); np.logical_or.at(s, p, ok[k:k + len(t)]); k += len(t); seen.append(s)
        np.savez_compressed(cache, key=key, seen=np.concatenate(seen))
    for o, s in zip(objs, seen):
        if s.all():
            continue
        # keep the shading as it was: normals come from the whole shape
        me = o.data; nor = np.empty(len(me.loops) * 3, 'f4'); me.corner_normals.foreach_get('vector', nor); nor = nor.reshape(-1, 3)
        ls = np.empty(len(me.polygons), 'i4'); me.polygons.foreach_get('loop_total', ls); keep = nor[np.repeat(s, ls)]
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.where(~s)[0]], context='FACES_ONLY')
        bmesh.ops.delete(bm, geom=[q for q in bm.edges if not q.link_faces], context='EDGES')
        bmesh.ops.delete(bm, geom=[q for q in bm.verts if not q.link_faces], context='VERTS')
        bm.to_mesh(me); bm.free()
        me.normals_split_custom_set(keep.tolist())
    return objs
