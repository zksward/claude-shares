"""Small-triangle geometry for the curiosities: everything one material and one object needs, gathered in a single mesh."""
import contextlib
import math

import bpy
from mathutils import Matrix, Vector

import m3
import kit

V = Vector


def T(at=(0, 0, 0), turn=0, scale=1, tilt=0):
    """Stand at `at`, turned about Z (degrees); `tilt` leans it about its own X first."""
    return Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ Matrix.Rotation(math.radians(tilt), 4, 'X') @ Matrix.Scale(scale, 4)


def aim(p, d, roll=0):
    """A frame at p whose Z runs along d."""
    return Matrix.Translation(p) @ V(d).to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Rotation(roll, 4, 'Z')


def hang(a, b, sag, n):
    """A swag from a to b, hanging `sag` below the straight line, as n + 1 points."""
    a, b = V(a), V(b)
    return [a.lerp(b, i / n) - V((0, 0, 4 * sag * (i / n) * (1 - i / n))) for i in range(n + 1)]


def smooth(pts, n=4):
    """Catmull-Rom through the points."""
    p = [V(q) for q in pts]
    p = [p[0] * 2 - p[1]] + p + [p[-1] * 2 - p[-2]]
    out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1:i + 3]
        for k in range(n):
            t = k / n
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [p[-2]]


def spiral(c, r0, r1, a0, turns, n, plane=((1, 0, 0), (0, 0, 1))):
    u, w, c = V(plane[0]), V(plane[1]), V(c)
    return [c + (u * math.cos(a0 + turns * math.tau * i / n) + w * math.sin(a0 + turns * math.tau * i / n)) * (r0 + (r1 - r0) * (i / n) ** .8) for i in range(n + 1)]


class Geo:
    def __init__(self, name, vert=True, sharp=38):
        self.name, self.vert, self.sharp = name, vert, sharp
        self.M = Matrix.Identity(4)
        self.v, self.f, self.mi, self.sm, self.uv, self.mats, self.cr = [], [], [], [], [], [], []

    @contextlib.contextmanager
    def at(self, M):
        old, self.M = self.M, self.M @ M
        yield self
        self.M = old

    def add(self, verts, faces, mat, uvs=None, flat=False, crease=None):
        """uvs: one per vertex. crease: edges bent more than this many degrees stay sharp"""
        b = len(self.v)
        self.v += [self.M @ V(p) for p in verts]
        if mat not in self.mats:
            self.mats.append(mat)
        flip = self.M.determinant() < 0
        for f in faces:
            f = f[::-1] if flip else f
            self.f.append(tuple(b + i for i in f))
            self.mi.append(self.mats.index(mat)); self.sm.append(not flat); self.cr.append(crease or self.sharp)
            self.uv += [uvs[i] if uvs else (0, 0) for i in f]

    def lathe(self, prof, mat, n=12, at=(0, 0, 0), a0=0, flat=False, cell=None, squash=1, flute=0):
        """prof [(r, z)] from bottom to top; r = 0 closes it. cell: (u0, v0, u1, v1) to wrap a picture round."""
        v, f, ids, uv = [], [], [], []
        L = [0]
        for (r, z), (r2, z2) in zip(prof, prof[1:]):
            L.append(L[-1] + math.hypot(r2 - r, z2 - z))
        k = n + 1 if cell else n
        for (r, z), l in zip(prof, L):
            row = []
            for t in range(k if r > 1e-5 else 1):
                a = a0 + math.tau * t / n
                q = r * (1 + flute * (-1) ** t)
                row.append(len(v)); v.append((at[0] + q * math.cos(a), at[1] + q * math.sin(a) * squash, at[2] + z))
                if cell:
                    uv.append((cell[0] + (cell[2] - cell[0]) * t / n, cell[1] + (cell[3] - cell[1]) * l / L[-1]))
            ids.append(row)
        for p, q in zip(ids, ids[1:]):
            for t in range(n):
                a, b = p[t % len(p)], p[(t + 1) % len(p)]
                c, d = q[(t + 1) % len(q)], q[t % len(q)]
                e = [a, b, c, d] if len(p) > 1 and len(q) > 1 else [a, c, d] if len(p) == 1 else [a, b, c]
                if len(set(e)) == len(e) and not (len(p) == 1 and len(q) == 1):
                    f.append(tuple(e))
        self.add(v, f, mat, uv if cell else None, flat, max(self.sharp, 360 / n + 6))

    def tube(self, pts, r, mat, n=5, closed=False, squash=1.0, ends=True):
        """r: a number, or a function of 0..1 along it."""
        pts = [V(p) for p in pts]
        R = r if callable(r) else lambda t: r
        m = len(pts)
        d = [(pts[(i + 1) % m] - pts[i - 1] if closed or 0 < i < m - 1 else pts[1] - pts[0] if i == 0 else pts[-1] - pts[-2]).normalized() for i in range(m)]
        x = d[0].orthogonal().normalized()
        if abs(d[0].z) < .9:
            x = d[0].cross(V((0, 0, 1))).normalized()
        v, f = [], []
        for i in range(m):
            x = (x - d[i] * x.dot(d[i])).normalized()
            y = d[i].cross(x)
            q = R(i / (m - 1))
            v += [pts[i] + (x * math.cos(math.tau * k / n) + y * math.sin(math.tau * k / n) * squash) * q for k in range(n)]
        for i in range(m if closed else m - 1):
            j = (i + 1) % m
            f += [(i * n + k, i * n + (k + 1) % n, j * n + (k + 1) % n, j * n + k) for k in range(n)]
        if ends and not closed:
            f += [tuple(range(n - 1, -1, -1)), tuple((m - 1) * n + k for k in range(n))]
        self.add(v, f, mat, crease=360 / n + 8)

    def box(self, lo, hi, mat, bev=.003, skip=''):
        """A box with one flat chamfer on every edge (44 triangles). skip: sides nobody sees, of 'xXyYzZ'."""
        c = [(a + b) / 2 for a, b in zip(lo, hi)]
        h = [abs(b - a) / 2 for a, b in zip(lo, hi)]
        b = min(bev, min(h) * .8)
        v, f, id_ = [], [], {}
        for ax in range(3):
            for s in (-1, 1):
                for a in (-1, 1):
                    for e in (-1, 1):
                        p = [0, 0, 0]
                        p[ax] = s * h[ax]
                        i, j = [q for q in range(3) if q != ax]
                        p[i], p[j] = a * (h[i] - b), e * (h[j] - b)
                        sg = [0, 0, 0]; sg[ax], sg[i], sg[j] = s, a, e
                        id_[ax, tuple(sg)] = len(v); v.append([c[q] + p[q] for q in range(3)])

        def face(ids):
            p = [V(v[i]) - V(c) for i in ids]
            n = (p[1] - p[0]).cross(p[2] - p[0])
            f.append(tuple(ids if n.dot(sum(p, V())) > 0 else ids[::-1]))
        for ax in range(3):
            i, j = [q for q in range(3) if q != ax]
            for s in (-1, 1):
                if 'xyz'[ax] in skip and s < 0 or 'XYZ'[ax] in skip and s > 0:
                    continue
                k = []
                for a, e in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    sg = [0, 0, 0]; sg[ax], sg[i], sg[j] = s, a, e
                    k.append(id_[ax, tuple(sg)])
                face(k)
        gone = [('xyz'.index(q.lower()), -1 if q.islower() else 1) for q in skip]
        for ax in range(3):  # chamfers along ax
            i, j = [q for q in range(3) if q != ax]
            for a in (-1, 1):
                for e in (-1, 1):
                    if (i, a) in gone or (j, e) in gone:
                        continue
                    k = []
                    for s, o in ((-1, i), (1, i), (1, j), (-1, j)):
                        sg = [0, 0, 0]; sg[ax], sg[i], sg[j] = s, a, e
                        k.append(id_[o, tuple(sg)])
                    face(k)
        for s in [(a, e, g) for a in (-1, 1) for e in (-1, 1) for g in (-1, 1)]:
            if not any((q, s[q]) in gone for q in range(3)):
                face([id_[q, s] for q in range(3)])
        self.add(v, f, mat)

    def slab(self, out, y0, y1, mat, holes=(), flat=False):
        """An outline [(x, z)], anticlockwise seen from -Y, with a front face at y0 and sides back to y1."""
        n = len(out)
        self.add([(x, y0, z) for x, z in out], [tuple(range(n))], mat, flat=True)
        v = [(x, y, z) for x, z in out for y in (y0, y1)]
        self.add(v, [(2 * i, 2 * i + 1, 2 * ((i + 1) % n) + 1, 2 * ((i + 1) % n)) for i in range(n)], mat, flat=flat)

    def leaf(self, pts, width, up, mat, ridge=.25, lobes=0, cell=None, steps=None):
        """A carved or living leaf along pts: two halves folded at the rib. width: number or function of 0..1; up: its face."""
        pts = [V(p) for p in pts]
        m = len(pts)
        W = width if callable(width) else lambda t: width * math.sin(math.pi * min(1, .12 + .88 * t)) ** .8
        v, uv = [], []
        up = V(up)
        for i, p in enumerate(pts):
            t = i / (m - 1)
            d = (pts[min(m - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
            s = d.cross(up).normalized()
            n = s.cross(d)
            w = W(t) * (1 if not lobes else (.62 if i % 2 else 1.1)) if 0 < i < m - 1 else W(t)
            v += [p - s * w - n * w * ridge + (d * w * .5 if lobes and not i % 2 else V()), p, p + s * w - n * w * ridge + (d * w * .5 if lobes and not i % 2 else V())]
            if cell:
                x, y = (cell[0] + cell[2]) / 2, (cell[2] - cell[0]) / 2 * .94
                k = min(1, W(t) / max(1e-6, max(W(q / 8) for q in range(9))))
                uv += [(x - y * k, cell[1] + (cell[3] - cell[1]) * (.03 + .94 * t)), (x, cell[1] + (cell[3] - cell[1]) * (.03 + .94 * t)), (x + y * k, cell[1] + (cell[3] - cell[1]) * (.03 + .94 * t))]
        f = [(3 * i + k, 3 * i + k + 1, 3 * i + k + 4, 3 * i + k + 3) for i in range(m - 1) for k in (0, 1)]
        self.add(v, f, mat, uv if cell else None, crease=70)

    # cut glass: always flat facets
    def bead(self, p, r, mat, n=6, long=1.0, along=(0, 0, 1)):
        d = V(along).normalized()
        x = d.cross(V((0, 0, 1))) if abs(d.z) < .95 else V((1, 0, 0))
        x = (x - d * x.dot(d)).normalized()
        y, p = d.cross(x), V(p)
        v = [p - d * r * long, p + d * r * long] + [p + (x * math.cos(math.tau * k / n) + y * math.sin(math.tau * k / n)) * r for k in range(n)]
        self.add(v, [(1, 2 + k, 2 + (k + 1) % n) for k in range(n)] + [(0, 2 + (k + 1) % n, 2 + k) for k in range(n)], mat, flat=True)

    def prism(self, p, l, w, mat, turn=0, n=4, flat=.6):
        """A long icicle hanging from p: narrow neck, shoulders low down, a point."""
        self.gem(p, l, [(.16, .10), (w and 1, .80)], w, mat, turn, n, flat)

    def pear(self, p, l, w, mat, turn=0, n=5, flat=.55):
        self.gem(p, l, [(.55, .42), (1, .72)], w, mat, turn, n, flat)

    def gem(self, p, l, rings, w, mat, turn=0, n=4, flat=.6):
        x, y, z = p
        v = [(x, y, z), (x, y, z - l)]
        c, s = math.cos(turn), math.sin(turn)
        for r, h in rings:
            for k in range(n):
                a = math.tau * k / n
                q, e = w / 2 * r * math.cos(a), w / 2 * r * math.sin(a) * flat
                v.append((x + q * c - e * s, y + q * s + e * c, z - l * h))
        f = [(0, 2 + k, 2 + (k + 1) % n) for k in range(n)]
        for q in range(len(rings) - 1):
            f += [(2 + q * n + k, 2 + (q + 1) * n + k, 2 + (q + 1) * n + (k + 1) % n, 2 + q * n + (k + 1) % n) for k in range(n)]
        b = 2 + (len(rings) - 1) * n
        f += [(1, b + (k + 1) % n, b + k) for k in range(n)]
        self.add(v, f, mat, flat=True)

    def string(self, pts, gap, r, mat, grow=None):
        """Beads threaded along pts at even spacing."""
        pts = [V(p) for p in pts]
        L = sum((b - a).length for a, b in zip(pts, pts[1:]))
        n = max(2, round(L / gap))
        want, run, i = 0, 0, 0
        for k in range(n):
            want = (k + .5) * L / n
            while i < len(pts) - 2 and run + (pts[i + 1] - pts[i]).length < want:
                run += (pts[i + 1] - pts[i]).length; i += 1
            s = (pts[i + 1] - pts[i]).length
            q = pts[i].lerp(pts[i + 1], (want - run) / max(1e-6, s))
            k_ = r * (grow((k + .5) / n) if grow else 1)
            self.bead(q, k_, mat, 6, L / n * .5 / k_, pts[i + 1] - pts[i])  # they touch, end to end

    def tris(self):
        return sum(len(f) - 2 for f in self.f)

    def done(self):
        me = bpy.data.meshes.new(self.name)
        me.from_pydata(self.v, [], self.f)
        for m in self.mats:
            me.materials.append(m)
        me.polygons.foreach_set('material_index', self.mi)
        me.polygons.foreach_set('use_smooth', self.sm)
        me.uv_layers.new(name='uv').data.foreach_set('uv', [c for p in self.uv for c in p])
        me.update()
        ne, seen = [], {}
        for p in me.polygons:
            for e in p.edge_keys:
                seen.setdefault(e, []).append(p.index)
        no = [p.normal.copy() for p in me.polygons]
        for e in me.edges:
            q = seen.get(e.key, ())
            ne.append(len(q) == 2 and no[q[0]].dot(no[q[1]]) < math.cos(math.radians(min(170, max(self.cr[q[0]], self.cr[q[1]])))))
        me.attributes.new('sharp_edge', 'BOOLEAN', 'EDGE').data.foreach_set('value', ne)
        me.update()
        o = kit.link(bpy.data.objects.new(self.name, me))
        if self.vert:
            o['lm'] = 'vert'
        return o
