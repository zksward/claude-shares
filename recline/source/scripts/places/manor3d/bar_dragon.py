"""The bar's guardian: a winged serpent that coils on its pedestal with its back to a slender column. Our own creature.
`python bar_dragon.py` sculpts it finely as a distance field, thins it to a few thousand triangles and bakes the fine detail into
one colour and one normal picture (ART/bar/dragon_*.png, dragon.npz). place() stands it on the counter."""
import math
import os
import sys

import numpy as np

ART = '/home/user/manor/art/bar'
VOX = .0021
LO, HI = np.array((-.205, -.205, .018)), np.array((.225, .205, .985))
TAU = math.tau


def catmull(pts, n):
    p = np.array(pts, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(p) - 2):
        for t in np.linspace(0, 1, n, endpoint=False):
            a, b, c, d = p[i - 1:i + 3]
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out + [p[-2]])


def norm(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)


class Field:
    def __init__(self):
        self.n = np.ceil((HI - LO) / VOX).astype(int) + 1
        self.d = np.full(self.n, .05, 'f4')
        self.gold = np.zeros(self.n, 'f4')  # where the gilder's rag has been
        self.low = [[], []]                 # the light twin: corners and faces

    def box(self, lo, hi):
        a = np.clip(np.floor((np.array(lo) - LO) / VOX).astype(int), 0, self.n - 1)
        b = np.clip(np.ceil((np.array(hi) - LO) / VOX).astype(int) + 1, 1, self.n)
        s = tuple(slice(i, j) for i, j in zip(a, b))
        g = np.stack(np.meshgrid(*[LO[k] + VOX * np.arange(a[k], b[k]) for k in range(3)], indexing='ij'), -1).astype('f4')
        return s, g

    def put(self, s, q, k=.006, gold=None):
        d = self.d[s]
        h = np.clip(.5 + .5 * (d - q) / k, 0, 1)
        self.d[s] = d * (1 - h) + q * h - k * h * (1 - h)
        if gold is not None:
            self.gold[s] = self.gold[s] * (1 - h) + gold * h
        else:
            self.gold[s] *= 1 - h

    def cut(self, s, q, k=.003):
        d = self.d[s]
        h = np.clip(.5 - .5 * (d + q) / k, 0, 1)
        self.d[s] = d * (1 - h) - q * h + k * h * (1 - h)

    def limb(self, pts, r, k=.006, gold=None, ridges=0, squash=(1, 1, 1), cut=False):
        """A round tapering limb through points."""
        pts, r = np.array(pts, float), np.array(r, float)
        m = r.max() + .012
        s, g = self.box(pts.min(0) - m, pts.max(0) + m)
        best = np.full(g.shape[:3], 9., 'f4')
        sq = np.array(squash)
        L = 0
        for i in range(len(pts) - 1):
            a, b = pts[i] * sq, pts[i + 1] * sq
            ab = b - a
            t = np.clip(((g * sq - a) @ ab) / (ab @ ab), 0, 1)
            q = np.linalg.norm(g * sq - a - t[..., None] * ab, axis=-1) - (r[i] + (r[i + 1] - r[i]) * t)
            if ridges:
                q = q - .0012 * np.sin((L + t * np.linalg.norm(ab)) * ridges)
            L += np.linalg.norm(ab)
            best = np.minimum(best, q)
        (self.cut if cut else self.put)(s, best, k, *([] if cut else [None if gold is None else np.full_like(best, gold)]))

    def egg(self, c, r, k=.008, axes=np.eye(3), gold=None, cut=False):
        r = np.array(r)
        m = r.max() + .012
        s, g = self.box(np.array(c) - m, np.array(c) + m)
        q = (g - c) @ np.array(axes).T
        l = np.linalg.norm(q / r, axis=-1)
        d = (l - 1) * r.min() * (.6 + .4 * np.clip(l, 0, 1.5))
        (self.cut if cut else self.put)(s, d.astype('f4'), k, *([] if cut else [None if gold is None else np.full_like(d, gold)]))

    def twin(self, v, f):
        b = len(self.low[0])
        self.low[0] += [tuple(p) for p in v]
        self.low[1] += [tuple(b + i for i in q) for q in f]

    def leaflet(self, a, f, w, n, L, W, th, bend, tip, base, rows):
        v, half = [], lambda T: W / 2 * (base + (1 - base) * min(1, T / .35) ** .7) * max(0, 1 - max(0, (T - (1 - tip)) / tip) ** 2) ** .5
        Ts = [i / rows for i in range(rows)] + [1.0]
        if rows > 3:
            Ts = [0, .30, .60, 1 - tip * .55, 1 - tip * .16, 1]
        elif rows > 2:
            Ts[-2] = 1 - tip * .38
        for T in Ts:
            c = a + f * L * T + w * bend * L * 4 * T * (1 - T)
            h = max(half(T), .0006) * 1.03
            t = (th * (1 - .5 * T) + .0012) * (1 if T < 1 else .4)
            v += [c + w * h, c + n * t, c - w * h, c - n * t]
        k = [(i * 4 + q, i * 4 + (q + 1) % 4, i * 4 + 4 + (q + 1) % 4, i * 4 + 4 + q) for i in range(rows) for q in range(4)]
        self.twin(v, k + [(rows * 4, rows * 4 + 1, rows * 4 + 2, rows * 4 + 3)])

    def tube(self, pts, r, n):
        from bar_kit import pipe
        self.twin(*pipe(pts, list(r), n))

    def plume(self, a, b, wdir, W, th=.0032, bend=0.0, k=.0016, tip=.30, cup=.0, gold=None, base=.55, barbs=1.0, rows=0):
        """A feather, fin or leaf from a to b, W wide along wdir, bending by `bend` along wdir; ribbed like a feather."""
        a, b = np.array(a, float), np.array(b, float)
        L = np.linalg.norm(b - a)
        f = (b - a) / L
        w = np.array(wdir, float)
        w = norm(w - f * (w @ f))
        n = np.cross(f, w)
        if rows:
            self.leaflet(a, f, w, n, L, W, th, bend, tip, base, rows)
        m = W * .6 + abs(bend) * L + .008
        s, g = self.box(np.minimum(a, b) - m, np.maximum(a, b) + m)
        p = g - a
        t = (p @ f) / L
        T = np.clip(t, 0, 1)
        x = p @ w - bend * L * 4 * T * (1 - T)
        half = W / 2 * (base + (1 - base) * np.clip(T / .35, 0, 1) ** .7) * np.sqrt(np.clip(1 - np.clip((T - (1 - tip)) / tip, 0, 1) ** 2.0, 0, 1))
        y = p @ n + cup * (x / (W / 2)) ** 2 * W * .25
        quill = .0014 * np.exp(-(x / .0017) ** 2)
        rib = barbs * .00055 * np.sin((T * L - np.abs(x) * 1.1) * TAU / .0062)
        thick = th * (1 - .45 * np.clip(np.abs(x) / np.maximum(half, 1e-4), 0, 1) ** 2) * (1 - .5 * T) + quill + rib
        d = np.maximum(np.maximum(np.abs(x) - half, np.abs(y) - thick), np.maximum(-t, t - 1) * L)
        q = None if gold is None else gold * np.clip((np.abs(x) / np.maximum(half, 1e-4) - .62) * 4, 0, 1) * np.clip(T * 2.2 - .5, 0, 1) + .5 * np.exp(-(x / .002) ** 2) * gold
        self.put(s, d.astype('f4'), k, q)


def sculpt():
    from scipy.spatial import cKDTree
    F = Field()
    # ---- the body: a coil, then a long S ----
    coil = []
    for i in range(23):
        t = i / 22
        th = math.radians(-90 - 500 * (1 - t))
        coil.append(((.124 - .050 * t) * math.cos(th), (.124 - .050 * t) * math.sin(th), .036 + .012 * t + .026 * t ** 4))
    rise = [(.050, -.062, .100), (.084, -.024, .150), (.084, .002, .212), (.052, .004, .282), (.020, 0, .352), (.012, 0, .424), (.036, 0, .496), (.063, 0, .562), (.056, 0, .632), (.022, 0, .700),
            (-.008, 0, .765), (-.006, 0, .826), (.028, 0, .872), (.076, 0, .884)]
    sp = catmull(coil + rise, 26)
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(sp, axis=0), axis=1))]
    u = np.linspace(0, seg[-1], 1500)
    sp = np.stack([np.interp(u, seg, sp[:, k]) for k in range(3)], 1)
    T = norm(np.gradient(sp, axis=0))
    zc = np.interp(np.arange(len(sp)), np.arange(len(sp)), sp[:, 2])
    up = np.clip((T[:, 2] - .15) / .6, 0, 1)
    up = np.maximum.accumulate(up)[:, None]   # belly down and inwards in the coil, forward once it rears up
    inward = -norm(sp * (1, 1, 0))
    belly = norm((inward * .45 + np.array((0, 0, -1.))) * (1 - up) + np.array((1., 0, 0)) * up)
    belly = norm(belly - T * (belly * T).sum(1, keepdims=True))
    side = np.cross(T, belly)
    L = seg[-1]
    kn = [(0, .003), (.05, .008), (.18, .015), (.36, .022), (.54, .029), (L - .72, .036), (L - .62, .038), (L - .50, .041), (L - .38, .050), (L - .32, .0525), (L - .25, .043), (L - .17, .031), (L - .09, .0265), (L, .0265)]
    rad = np.interp(u, [a for a, _ in kn], [b for _, b in kn])
    rad = np.convolve(np.pad(rad, 30, 'edge'), np.ones(61) / 61, 'valid')
    F.head_from = None
    m = 62                                   # the twin of the body: rings, closer together where it bends
    for i0, i1, n in ((0, 1500, 92),):
        v, f = [], []
        for i in np.linspace(i0, i1 - 1, n).astype(int):
            for t in range(12):
                a = TAU * t / 12
                q = rad[i] * (1 + .10 * math.cos(a)) + .0006
                v.append(sp[i] + belly[i] * math.cos(a) * q * 1.06 + side[i] * math.sin(a) * q * .95)
        f = [(i * 12 + t, i * 12 + (t + 1) % 12, i * 12 + 12 + (t + 1) % 12, i * 12 + 12 + t) for i in range(n - 1) for t in range(12)]
        F.twin(v, f)
    s, g = F.box(LO, HI)
    tree = cKDTree(sp)
    zs = g[0, 0, :, 2]
    for z0 in range(0, len(zs), 60):
        q = g[:, :, z0:z0 + 60].reshape(-1, 3)
        dd, j = tree.query(q, distance_upper_bound=.085, workers=3)
        ok = np.isfinite(dd)
        j, qq = j[ok], q[ok]
        rel = qq - sp[j]
        al = (rel * T[j]).sum(1)
        b, sd = (rel * belly[j]).sum(1), (rel * side[j]).sum(1)
        s_ = u[j] + al
        r = rad[j]
        ang = np.arctan2(sd, b)   # 0 on the belly, pi on the back
        ry = r * (1.0 + .10 * np.cos(ang))
        base = np.hypot(b / 1.06, sd / .95) - ry
        head = np.clip((L - .03 - s_) / .05, 0, 1) * np.clip(r / .02, 0, 1)
        # belly plates
        ph = s_ / .0135
        saw = ph - np.floor(ph)
        plate = .0024 * (saw ** .6) - .0010
        onb = np.clip((math.radians(50) - np.abs(ang)) / .12, 0, 1)
        # scales, in rows that shift by half
        cols = 2 * np.maximum(8, np.round(.055 * TAU / .0125 * .5))
        rows = s_ / .0100
        k = np.floor(rows)
        x = (ang / TAU * cols + (k % 2) / 2)
        x = np.abs(x - np.floor(x) - .5) * 2
        y = rows - k
        k2 = k + 1
        x2 = (ang / TAU * cols + (k2 % 2) / 2)
        x2 = np.abs(x2 - np.floor(x2) - .5) * 2
        lap = np.maximum((1 - y) * (np.hypot(x, y) < 1), .001)
        sc = .0030 * np.where(np.hypot(x, y * .95) < 1.0, 1 - .75 * np.hypot(x, y), 0)
        edge = np.clip((np.abs(np.abs(ang) - math.radians(53))) / .07, 0, 1)
        disp = (plate * onb + sc * (1 - onb)) * (.35 + .65 * edge)
        d = base - disp * head
        out = np.full(len(q), .05, 'f4'); out[ok] = np.minimum(d, .05)
        gl = np.zeros(len(q), 'f4'); gl[ok] = head * (onb * np.clip(saw * 1.5 - .5, 0, 1) * .75 + (1 - onb) * np.clip(sc / .0030 - .35, 0, 1) * .35)
        F.d[:, :, z0:z0 + 60] = out.reshape(F.d[:, :, z0:z0 + 60].shape)
        F.gold[:, :, z0:z0 + 60] = gl.reshape(F.d[:, :, z0:z0 + 60].shape)
    at = lambda s: (np.array([np.interp(s, u, sp[:, k]) for k in range(3)]), norm(np.array([np.interp(s, u, T[:, k]) for k in range(3)])), norm(np.array([np.interp(s, u, belly[:, k]) for k in range(3)])), float(np.interp(s, u, rad)))
    # ---- crest down the back ----
    q = L - .055
    while q > L - .72:
        p, t, b, r = at(q)
        h = .007 + .024 * min(1, r / .040) * (1.25 if q > L - .32 else .75 if q > L - .75 else .45)
        F.plume(p - b * r * .88, p - b * (r + h) - t * h * 1.15, t, h * .95, .0030, .08, .003, .75, gold=.9, base=.95, barbs=.7, rows=2)
        q -= h * .72
    # tail tip: a small leaf
    p, t, b, r = at(.012)
    F.plume(p, p - t * .052 + (0, 0, .012), (0, 0, 1), .030, .003, .05, .003, .6, gold=.8, rows=3)
    # ---- wings, raised and folded ----
    for sy in (-1, 1):
        S = np.array((1, sy, 1))
        arm = catmull([np.array(p) * S for p in ((.036, .036, .570), (-.004, .084, .600), (-.040, .122, .672), (-.050, .134, .765), (-.052, .128, .855))], 12)
        tips = catmull([np.array(p) * S for p in ((-.075, .050, .385), (-.135, .076, .450), (-.182, .108, .570), (-.198, .134, .710), (-.180, .148, .845), (-.132, .146, .940), (-.082, .132, .968))], 12)
        A = lambda v: np.array([np.interp(v, np.linspace(0, 1, len(arm)), arm[:, k]) for k in range(3)])
        B = lambda v: np.array([np.interp(v, np.linspace(0, 1, len(tips)), tips[:, k]) for k in range(3)])
        out = np.array((0, sy, 0.))
        for frac, off, n, W in ((1.0, -.0035, 14, .056), (.66, .0005, 11, .044), (.36, .0040, 9, .032)):
            for i in range(n):
                v = i / (n - 1)
                a, b = A(.10 + .90 * v), B(v)
                b = a + (b - a) * frac * (1 + .035 * math.sin(i * 2.4))
                w = B(min(1, v + .04)) - B(max(0, v - .04))
                F.plume(a + out * off, b + out * (off + .0016 * (i % 2)), w * sy, W * (1.05 - .25 * v), .0030, .045, .0013, .26, .35, gold=1.0, base=.50, rows=5 if frac == 1 else 0)
        F.limb(arm, np.interp(np.linspace(0, 1, len(arm)), [0, .3, .62, .72, 1], [.022, .0145, .0115, .0125, .0045]), .010, .25)
        F.tube(arm[::4], np.interp(np.linspace(0, 1, len(arm[::4])), [0, .3, .62, .72, 1], [.022, .0155, .0125, .0135, .0050]), 7)
        for i in range(6):  # scales down the arm
            v = .12 + i * .14
            F.egg(A(v) + out * .007, (.010 - .0008 * i, .0085, .012 - .0008 * i), .002, gold=.5)
    # ---- the head: long, bowed, kind ----
    c = np.array((.092, 0, .876))
    e = math.radians(-27)
    f, uu = np.array((math.cos(e), 0, math.sin(e))), np.array((-math.sin(e), 0, math.cos(e)))
    y = np.array((0, 1., 0))
    P = lambda a, b=0, w=0: c + f * a + y * b + uu * w
    ax = np.array((f, y, uu))
    F.H = Field(); F.H.plain = True      # the head once more, plain, for the twin
    for F_ in (F.H, F):
        skull(F_, P, ax, f, uu, y)
    v, q, _ = skin(F.H)
    F.headskin = v, q
    return F


def skull(F, P, ax, f, uu, y):
    full = not hasattr(F, 'plain')
    F.egg(P(.004, 0, .000), (.041, .030, .029), .012, ax)
    F.limb([P(.020, 0, .001), P(.060, 0, -.004), P(.098, 0, -.004), P(.112, 0, -.006)], [.0255, .0185, .0150, .0125], .010)
    F.limb([P(.010, 0, .021), P(.055, 0, .0125), P(.100, 0, .0085)], [.008, .0060, .0050], .008)      # bridge of the nose
    F.limb([P(.004, 0, -.017), P(.050, 0, -.0205), P(.095, 0, -.0195)], [.0165, .0115, .0085], .004)  # jaw
    F.egg(P(.105, 0, -.0005), (.011, .0135, .0085), .005, ax)
    F.egg(P(.099, 0, -.028), (.007, .006, .007), .005, ax)
    if not full:   # the neck, for a clean join
        F.limb([P(-.060, 0, -.016), P(.0, 0, 0)], [.024, .024], .010)
    for sy in (-1, 1):
        F.egg(P(-.004, sy * .021, -.006), (.024, .014, .019), .008, ax)                                      # cheek
        F.egg(P(.037, sy * .0225, .0085), (.0125, .0070, .0085), .003, ax, cut=True)
        F.egg(P(.0365, sy * .0200, .0080), (.0100, .0078, .0084), .0008, ax, gold=1.0)                      # eye
        F.limb([P(.054, sy * .0165, .0125), P(.040, sy * .0235, .0195), P(.018, sy * .0275, .0195), P(-.006, sy * .027, .017)], [.0035, .0052, .0062, .004], .003, .6)  # brow
        F.limb([P(.052, sy * .0185, .003), P(.036, sy * .0240, -.0012), P(.019, sy * .0262, .004)], [.0018, .0026, .0018], .002)                                        # lid
        F.egg(P(.1105, sy * .0078, .0030), (.0045, .0030, .0032), .002, ax, cut=True)                       # nostril
        if full: F.limb([P(.110, sy * .0125, -.0135), P(.085, sy * .0165, -.0140), P(.055, sy * .0205, -.0120), P(.030, sy * .0265, -.0085), P(.020, sy * .029, -.0035)], [.0017] * 5, .0015, cut=True)  # a quiet smile
        for i in range(5 if full else 0):
            F.egg(P(.092 - .016 * i, sy * (.0140 + .0016 * i), -.0070 + .0008 * i), (.0050, .0030, .0034), .002, ax, gold=.4)
        horn = catmull([P(-.010, sy * .016, .022), P(-.036, sy * .026, .040), P(-.070, sy * .036, .046), P(-.102, sy * .046, .036), P(-.126, sy * .052, .046)], 8)
        if not full:
            continue
        F.tube(horn[::4], np.linspace(.0104, .0022, len(horn[::4])), 6)
        F.limb(horn, np.linspace(.0098, .0020, len(horn)) , .004, .55, ridges=TAU / .0085)
        for a, l, w_, k in ((-.018, .074, .010, 0), (-.020, .064, -.012, 1), (-.016, .050, -.032, 2)):   # ruff behind the cheek
            r0 = P(a, sy * .024, -.002 - .007 * k)
            F.plume(r0, r0 + (-f * .86 + uu * (w_ / .05) * .45 + y * sy * .50) * l, uu, .022 - .003 * k, .0026, .05 * (1 - k), .003, .7, gold=1.0, base=.7, rows=3)
        F.limb(catmull([P(.092, sy * .008, -.030), P(.082, sy * .014, -.046), P(.062, sy * .020, -.055), P(.050, sy * .021, -.047)], 6), np.linspace(.0040, .0014, 19), .003, .6)   # whisker
    for i in range(4 if full else 0):  # brow crest
        a = .022 - i * .017
        F.plume(P(a, 0, .023), P(a - .030, 0, .046 + .003 * i), f, .020, .0026, .05, .003, .75, gold=.9, base=.9, barbs=.6, rows=2)


def skin(F):
    """Surface nets: one corner in every cell that the surface crosses, one square on every crossed edge."""
    d = F.d
    d[0], d[-1], d[:, 0], d[:, -1], d[:, :, 0], d[:, :, -1] = (np.maximum(q, .001) for q in (d[0], d[-1], d[:, 0], d[:, -1], d[:, :, 0], d[:, :, -1]))
    s = d < 0
    c = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    n = np.array(d.shape)
    part = lambda a, o: a[o[0]:n[0] - 1 + o[0], o[1]:n[1] - 1 + o[1], o[2]:n[2] - 1 + o[2]]
    cnt = sum(part(s, o).astype('i1') for o in c)
    act = np.argwhere((cnt > 0) & (cnt < 8))
    val = np.stack([d[tuple((act + o).T)] for o in c], 1)
    acc, wt = np.zeros((len(act), 3)), np.zeros(len(act))
    for a in range(8):
        for b in range(a + 1, 8):
            if sum(abs(p - q) for p, q in zip(c[a], c[b])) != 1:
                continue
            x = (val[:, a] < 0) != (val[:, b] < 0)
            t = np.where(x, val[:, a] / np.where(x, val[:, a] - val[:, b], 1), 0)[:, None]
            acc += x[:, None] * (np.array(c[a]) * (1 - t) + np.array(c[b]) * t)
            wt += x
    v = LO + (act + acc / wt[:, None]) * VOX
    idx = np.full(n - 1, -1, 'i4')
    idx[tuple(act.T)] = np.arange(len(act))
    faces = []
    for a in range(3):
        b, e = (a + 1) % 3, (a + 2) % 3
        sl = [slice(1, -1)] * 3
        sl[a] = slice(0, -1)
        hi = list(sl); hi[a] = slice(1, None)
        s0, s1 = s[tuple(sl)], s[tuple(hi)]
        for flip, m in ((False, s0 & ~s1), (True, ~s0 & s1)):
            p = np.argwhere(m) + 1
            p[:, a] -= 1
            q = []
            for db, de in ((-1, -1), (0, -1), (0, 0), (-1, 0)):
                r = p.copy(); r[:, b] += db; r[:, e] += de
                q.append(idx[tuple(r.T)])
            faces.append(np.stack(q[::-1] if flip else q, 1))
    f = np.concatenate(faces)
    f = f[(f >= 0).all(1)]
    g = F.gold[tuple(np.clip(np.round((v - LO) / VOX).astype(int), 0, n - 1).T)]
    return v, f, g


def bake(tris=9000, size=1024):
    import bpy
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path[:0] = [here, os.path.join(here, '..')]
    import kit
    kit.reset()
    F = sculpt()
    v, f, gold = skin(F)
    # keep the one great body, drop crumbs
    import scipy.sparse as sps
    from scipy.sparse.csgraph import connected_components
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 3]]])
    _, lab = connected_components(sps.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(v),) * 2), False)
    keep = np.bincount(lab)[lab] > 1500
    f = f[keep[f].all(1)]
    print('fine mesh', len(v), len(f), flush=True)
    m0 = bpy.data.materials.new('fine'); m0.use_nodes = True
    hi = kit.mesh('fine', v.tolist(), f.tolist(), m0, True)
    import bmesh
    bm = bmesh.new(); bm.from_mesh(hi.data)
    bmesh.ops.delete(bm, geom=[q for q in bm.verts if not q.link_faces], context='VERTS')
    bm.verts.ensure_lookup_table()
    bm.to_mesh(hi.data); bm.free()
    used = np.zeros(len(v), bool); used[f.ravel()] = True
    gold = gold[used]
    # relief: how far each point stands proud of its smoothed surroundings
    nv = len(hi.data.vertices)
    co = np.empty(nv * 3); hi.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    no = np.empty(nv * 3); hi.data.vertices.foreach_get('normal', no); no = no.reshape(-1, 3)
    ed = np.empty(len(hi.data.edges) * 2, 'i4'); hi.data.edges.foreach_get('vertices', ed); ed = ed.reshape(-1, 2)
    A = sps.coo_matrix((np.ones(len(ed) * 2), (np.r_[ed[:, 0], ed[:, 1]], np.r_[ed[:, 1], ed[:, 0]])), shape=(nv, nv)).tocsr()
    A = sps.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
    sm = co.copy()
    for _ in range(14):
        sm = A @ sm
    proud = ((co - sm) * no).sum(1) / .0011
    for _ in range(2):
        proud = A @ proud
    rng = np.random.default_rng(3)
    noise = rng.random(nv)
    for _ in range(60):
        noise = A @ noise
    noise = (noise - noise.mean()) / noise.std()
    rub = np.clip((proud - .15 + .22 * noise) * .85, 0, 1) * np.clip(.32 + gold, 0, 1) + np.clip(gold - .55, 0, 1) * .55
    rub = np.clip(rub, 0, 1)[:, None]
    deep = np.clip(-proud * .7, 0, 1)[:, None]
    base = np.array((.030, .086, .120)) * (1 + .22 * noise[:, None]).clip(.5, 1.6)
    col = base * (1 - .75 * deep) * (1 - rub) + np.array((.42, .255, .085)) * rub
    at = hi.data.color_attributes.new('col', 'FLOAT_COLOR', 'POINT')
    at.data.foreach_set('color', np.c_[col, np.ones(nv)].ravel())
    nt = m0.node_tree
    vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'col'
    em = nt.nodes.new('ShaderNodeEmission')
    nt.links.new(vc.outputs[0], em.inputs[0])
    nt.links.new(em.outputs[0], nt.nodes['Material Output'].inputs[0])
    # its light twin: built by hand, only the head is thinned from the sculpture
    hv, hf = F.headskin
    ho = kit.mesh('headlow', hv.tolist(), hf.tolist(), None, True)
    bm = bmesh.new(); bm.from_mesh(ho.data)
    bmesh.ops.delete(bm, geom=[q for q in bm.verts if not q.link_faces], context='VERTS')
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(ho.data); bm.free()
    md = ho.modifiers.new('s', 'SMOOTH'); md.iterations = 2; md.factor = .5
    md = ho.modifiers.new('d', 'DECIMATE'); md.ratio = 1250 / len(ho.data.polygons)
    hl = bpy.data.meshes.new_from_object(ho.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    F.twin([tuple(q.co) for q in hl.vertices], [tuple(p.vertices) for p in hl.polygons])
    bpy.data.objects.remove(ho)
    lo = kit.mesh('low', F.low[0], F.low[1], None, True)
    bm = bmesh.new(); bm.from_mesh(lo.data); bmesh.ops.triangulate(bm, faces=bm.faces); bm.to_mesh(lo.data); bm.free()
    print('twin', len(lo.data.polygons), 'head', len(hl.polygons), flush=True)
    lo.data.materials.clear()
    m1 = bpy.data.materials.new('low'); m1.use_nodes = True; lo.data.materials.append(m1)
    lo.data.shade_smooth()
    for o in bpy.data.objects:
        o.select_set(o is lo)
    bpy.context.view_layer.objects.active = lo
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=.004, area_weight=.3)
    bpy.ops.object.mode_set(mode='OBJECT')
    lo.data.uv_layers.active.name = 'uv'
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.use_denoising = False
    hi.select_set(True)
    nt = m1.node_tree
    tn = nt.nodes.new('ShaderNodeTexImage'); nt.nodes.active = tn
    out = {}
    for kind, sp in (('NORMAL', 4), ('EMIT', 4), ('AO', 48)):
        im = bpy.data.images.new(kind, size, size, float_buffer=True); im.colorspace_settings.name = 'Non-Color'
        tn.image = im
        sc.cycles.samples = sp
        bpy.ops.object.bake(type=kind, use_selected_to_active=True, use_clear=True, cage_extrusion=.010, max_ray_distance=.024, margin=10, normal_space='TANGENT')
        a = np.empty(size * size * 4, 'f4'); im.pixels.foreach_get(a)
        out[kind] = a.reshape(size, size, 4)[::-1, :, :3]
        print('baked', kind, flush=True)
    from PIL import Image, ImageFilter
    miss = out['EMIT'].sum(-1) < .002
    out['EMIT'][miss] = (.030, .086, .120); out['NORMAL'][miss] = (.5, .5, 1); out['AO'][miss] = .5
    ao = out['AO'][..., 0]
    ao = np.asarray(Image.fromarray((ao.clip(0, 1) * 255).astype('u1')).filter(ImageFilter.GaussianBlur(1))) / 255.
    k = np.clip(.25 + .95 * ao, 0, 1.1)[..., None]
    c = np.clip(out['EMIT'] * k, 0, 1)
    os.makedirs(ART, exist_ok=True)
    Image.fromarray((np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055) * 255).astype('u1')).save(f'{ART}/dragon_colour.png')
    Image.fromarray((out['NORMAL'].clip(0, 1) * 255).round().astype('u1')).save(f'{ART}/dragon_normal.png')
    me = lo.data
    me.calc_loop_triangles()
    tv = np.empty(len(me.loop_triangles) * 3, 'i4'); me.loop_triangles.foreach_get('vertices', tv)
    tl = np.empty(len(me.loop_triangles) * 3, 'i4'); me.loop_triangles.foreach_get('loops', tl)
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
    uv = np.empty(len(me.loops) * 2); me.uv_layers['uv'].data.foreach_get('uv', uv)
    np.savez_compressed(f'{ART}/dragon.npz', v=co.reshape(-1, 3), f=tv.reshape(-1, 3), uv=uv.reshape(-1, 2)[tl].reshape(-1, 3, 2))


def place(at, turn, H):
    import bpy
    import kit
    import m3
    import palette
    import bar
    from bar_kit import G, block, move, turned
    d = np.load(f'{ART}/dragon.npz')
    M = move(at, turn)
    mat = m3.image('bar_dragon', f'{ART}/dragon_colour.png', nor=f'{ART}/dragon_normal.png', rough=.36, coat=.25)
    o = kit.mesh('bar_dragon', [M(p) for p in d['v']], d['f'].tolist(), mat, True)
    o.data.uv_layers.new(name='uv').data.foreach_set('uv', d['uv'].ravel())
    o['lm'] = 'vert'
    B, GD = bar.blue(), palette.gilt()
    g, gg = G('bar_dragon_column', B, 40), G('bar_dragon_gilt', GD, 45)
    n = 24
    g.add(turned([(.150, 0), (.153, .004), (.153, .014), (.146, .020), (.140, .022), (.138, .028), (.130, .032), (.0001, .034)], 28), M)
    gg.add(turned([(.1455, .0195), (.1495, .0215), (.1455, .0240)], 32), M)
    X = -.052
    N = chainx(M, X)
    # a rope-turned shaft
    v, f = [], []
    rows, k = 18, 12
    for i in range(rows + 1):
        z = .10 + (H - .30) * i / rows
        for t in range(k):
            a = TAU * t / k
            r = .024 * (1 + .13 * math.cos(4 * (a - z * 11)))
            v.append((r * math.cos(a), r * math.sin(a), z))
    f = [(i * k + t, i * k + (t + 1) % k, (i + 1) * k + (t + 1) % k, (i + 1) * k + t) for i in range(rows) for t in range(k)]
    g.add((v, f), N)
    N2 = chainx(M, -.030)
    gg.add(turned([(.050, H - .222), (.058, H - .214), (.050, H - .204)], 18), N2)
    g.add(turned([(.024, H - .235), (.040, H - .220), (.044, H - .206), (.044, H - .15), (.058, H - .09), (.092, H - .045), (.092, H - .040)], 16), N2)
    bar.capital(gg, H - .200, .046, N2)
    g.add(block((-.112, -.112, H - .042), (.112, .112, H - .018), .006), N2)
    g.add(block((-.100, -.100, H - .020), (.100, .100, H), .004), N2)
    g.make(); gg.make()


def chainx(M, x):
    return lambda p: M((p[0] + x, p[1], p[2]))


if __name__ == '__main__':
    bake()
