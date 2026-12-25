"""Enchanted wood: ancient oaks with roots like sleeping dragons, curtains of hanging moss, a still pool, bluebells and
mushrooms that glow a little when the light goes. The fireflies are added live by the reader."""
import math

import bpy
import numpy as np

from cotswolds import cards, glass, stones
from kit import box, lathe, link, plain, reset, scanned
from wilds import bark, fern, grid_faces, leaf, noise, put, quads, sorrel, step

POOL = (0.6, 9.4, 4.6, 3.1)     # x, y, half widths
LEVEL = -.30
OAKS = [  # x, y, girth, which model, turn
    (-5.6, 4.2, 1.25, 0, 20), (7.4, 7.6, 1.1, 1, 200), (1.8, 17.2, 1.35, 2, 80), (-8.6, -6.4, 1.15, 1, 60), (5.6, -5.8, 1.2, 2, 300),
    (13.5, -.5, 1.0, 0, 140), (-13.4, 10.6, 1.2, 2, 10), (-1.4, -13.4, 1.1, 0, 250), (11.8, 16.5, 1.1, 0, 330), (-8.4, 17.5, 1.0, 1, 100)]


def pool(x, y):
    """Below 1 inside the water."""
    x, y = np.asarray(x, 'f8'), np.asarray(y, 'f8')
    return np.hypot((x - POOL[0]) / POOL[2], (y - POOL[1]) / POOL[3]) + .16 * noise(x / 1.7, y / 1.7, 4)


def height(x, y):
    x, y = np.asarray(x, 'f8'), np.asarray(y, 'f8')
    d = np.hypot(x, y - 2)
    h = (1.3 * noise(x / 15, y / 15, 3) + .42 * noise(x / 5, y / 5, 5)) * (.35 + .65 * step(8, 24, d)) + .09 * noise(x / 1.4, y / 1.4, 6)
    for tx, ty, r, *_ in OAKS:
        h = h + .55 * np.exp(-(np.hypot(x - tx, y - ty) / (1.7 * r)) ** 2)
    p = pool(x, y)
    h = h * step(1.0, 1.7, p) + (LEVEL + .10) * step(1.7, 1.0, p)
    return h - .75 * step(1.02, .55, p) + 5 * step(24, 70, d)


class Wood:
    """Gathers limbs into one mesh."""

    def __init__(self):
        self.V, self.F, self.U, self.S, self.n = [], [], [], [], 0

    def limb(self, path, radii, seed, sides=20, knots=.22, twist=.5, squash=1.0):
        path, radii = np.asarray(path, 'f8'), np.asarray(radii, 'f8')
        m = len(path)
        T = np.gradient(path, axis=0)
        T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9
        u = np.cross(T[0], [.21, .37, .90] if abs(T[0][2]) < .8 else [1, 0, 0])
        U = []
        for t in T:   # carry the frame along without spinning
            u = u - t * np.dot(u, t)
            u = u / np.linalg.norm(u)
            U.append(u)
        U = np.array(U)
        W = np.cross(T, U)
        th = np.linspace(0, 2 * math.pi, sides + 1)[None]
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])[:, None]
        turn = th / (2 * math.pi) + twist * L / 6
        r = radii[:, None]
        k = 5 + seed % 3
        big = noise(turn * k, L * .55 / (r.max() + .15), seed, k)
        rib = np.abs(noise(turn * k * 3, L * .8, seed + 1, k * 3))
        fine = noise(turn * k * 9, L * 5, seed + 2, k * 9)
        rr = r * (1 + knots * big + .13 * step(0, .5, rib) - .07 + .025 * fine)
        P = path[:, None] + (U[:, None] * (np.cos(th) * rr)[..., None] + W[:, None] * (np.sin(th) * rr * squash)[..., None])
        self.V.append(P.reshape(-1, 3))
        self.F.append(grid_faces(m, sides + 1) + self.n)
        self.U.append(np.stack(np.broadcast_arrays(th * r.max(), L), -1).reshape(-1, 2))
        self.S.append(np.stack(np.broadcast_arrays(step(0, .45, rib), big * .5 + .5), -1).reshape(-1, 2))
        self.n += m * (sides + 1)

    def data(self, name, mat):
        o = quads(name, np.concatenate(self.V), np.concatenate(self.F), mat, np.concatenate(self.U), np.concatenate(self.S))
        me = o.data
        bpy.data.objects.remove(o)
        return me


def oak(name, wood, green, seed, R=1.0, H=11.0, leaves=56000):
    """An old oak on its own foot at the origin. Returns wood, leaves, and the places where moss would hang."""
    g = np.random.default_rng(seed)
    w, tips, hang = Wood(), [], []

    def wander(p, d, length, n, wild, lift):
        pts = [np.array(p, 'f8')]
        d = np.array(d, 'f8')
        bend = g.normal(0, 1, 3)
        for _ in range(n):
            bend = bend * .75 + g.normal(0, .75, 3)
            d = d + bend * wild + [0, 0, lift]
            d = d / np.linalg.norm(d)
            pts.append(pts[-1] + d * length / n)
        return np.array(pts), d
    trunk, d = wander((0, 0, -.5), (g.normal(0, .12), g.normal(0, .12), 1), H * .36, 26, .035, .10)
    z = trunk[:, 2]
    w.limb(trunk, R * (.62 + .60 * np.exp(-np.maximum(z, 0) / .75) + .10 * step(H * .22, H * .36, z)), seed, 72, .20, .35)

    def grow(p, d, length, r, depth):
        n = 16 if depth < 2 else 9
        pts, e = wander(p, d, length, n, .11 if depth < 3 else .09, .035 if depth < 3 else -.01)
        low = 2.9 - .25 * depth   # branches dip, but not into a reader's face
        pts[1:, 2] = np.where(pts[1:, 2] < low, low - .35 * np.tanh((low - pts[1:, 2]) / 1.2), pts[1:, 2])
        rad = np.linspace(r, r * .55, n + 1)
        w.limb(pts, rad, g.integers(1, 9999), (26, 18, 12, 8, 5, 4)[depth], .20)
        if depth < 4:
            for q in pts[2:]:
                if q[2] > 2.6:
                    hang.append((q, depth))
        if depth >= 3:
            tips.extend(pts[1:])
        if depth < 5:
            for i in range((4, 3, 3, 3, 2)[depth]):
                j = n if i == 0 else g.integers(n // 3, n + 1)
                f = e + g.normal(0, .72, 3)
                f[2] = f[2] * .55 + (.22 if depth < 3 else .02)
                grow(pts[j], f / np.linalg.norm(f), length * g.uniform(.60, .80), rad[j] * (.80 if i == 0 else .62), depth + 1)
    a0 = g.uniform(0, 6.3)
    for i in range(5):   # great limbs, low and wide
        a = a0 + i * 1.257 + g.normal(0, .25)
        up = g.uniform(.45, 1.0)
        grow(trunk[-2 - i % 3], np.array([math.cos(a), math.sin(a), up]) / math.hypot(1, up), H * g.uniform(.30, .42), R * g.uniform(.34, .46), 0)
    tips = np.array(tips)
    P = tips[g.integers(len(tips), size=leaves)] + g.normal(0, .26, (leaves, 3)) * [1, 1, .7]
    return w.data(name, wood), cards(name + 'l', P, np.tile([0, 0, 1.0], (leaves, 1)), .085, green, g.random(leaves), seed, 1.35), hang


def roots(wood, x, y, R, seed, avoid):
    """Roots that heave out of the ground, dive and rise again, some arching clear of it."""
    g = np.random.default_rng(seed)
    w = Wood()

    def one(a, p, length, r, depth, z0=None):
        n = int(length / .06)
        pts, bend = [], 0.0
        px, py = p
        phase, wave = g.uniform(0, 6.28), g.uniform(1.4, 2.6)
        rad = r * (1 - np.linspace(0, 1, n + 1) ** 1.2) ** .75 + .012
        if depth:
            rad = rad * (.35 + .65 * step(0, .16, np.linspace(0, 1, n + 1)))   # a fork swells out of its parent
        arch = g.uniform(.15, .45) if g.random() < .4 and depth == 0 else 0
        for i in range(n + 1):
            f = i / n
            z = float(height(px, py)) + rad[i] * (.30 + .75 * math.sin(phase + f * length / wave * 2.2)) + arch * math.exp(-((f - .34) / .19) ** 2) + .42 * R * math.exp(-f * length / .55) - .16 * f ** 5
            if z0 is not None:   # a fork starts inside its parent
                z += (z0 - z) * (1 - float(step(0, .30, f)))
            pts.append((px - x, py - y, z))
            bend = bend * .93 + g.normal(0, .034)
            a += bend
            px += math.cos(a) * length / n
            py += math.sin(a) * length / n
            if depth < 2 and i in (n // 3, n // 2, int(n * .7)) and rad[i] > .05:
                one(a + g.choice([-1, 1]) * g.uniform(.45, .95), (px, py), length * (1 - f) * g.uniform(.6, 1.0), rad[i] * .74, depth + 1, z)
        w.limb(pts, rad, g.integers(1, 9999), 30 if r > .12 else 14, .20, .25)
    k = 11
    a0 = g.uniform(0, 6.3)
    for i in range(k):
        a = a0 + i * 2 * math.pi / k + g.normal(0, .12)
        if any(math.hypot(x + math.cos(a) * d - s[0], y + math.sin(a) * d - s[1]) < .75 for s in avoid for d in (1.2, 1.8, 2.4)):
            continue
        one(a, (x + math.cos(a) * R * .55, y + math.sin(a) * R * .55), g.uniform(3.4, 7.2), R * g.uniform(.20, .34), 0)
    put(w.data('roots', wood), (x, y, 0))


def beard(name, mat, seed, length):
    """A tress of hanging moss: many fine curling threads, full above and ragged below."""
    g = np.random.default_rng(seed)
    n, k = 150, 26
    t = np.linspace(0, 1, k)
    ln = length * g.uniform(.25, 1, n) ** .8
    a = g.uniform(0, 6.283, n)
    top = np.stack([np.cos(a), np.sin(a) * .5, 0 * a], -1) * (.10 * np.sqrt(g.random(n)))[:, None]
    P = top[:, None] - np.array([0, 0, 1]) * (ln[:, None] * t)[..., None]
    curl = np.cumsum(np.cumsum(g.normal(0, .0042, (n, k, 2)), 1), 1) * .55 + np.stack([np.sin(t * 9 * ln[:, None] + a[:, None]), np.cos(t * 7 * ln[:, None] + a[:, None])], -1) * .013
    P[..., :2] += curl
    P[..., :2] *= (1 + .9 * np.sin(t * math.pi) ** .8)[None, :, None]
    V, F, S = [], [], []
    b = g.uniform(0, 6.283, n)
    side = np.stack([np.cos(b), np.sin(b), 0 * b], -1)[:, None] * (.0042 * (1 - .75 * t))[None, :, None]
    q = np.stack([P[:, :-1] - side[:, :-1], P[:, :-1] + side[:, :-1], P[:, 1:] + side[:, 1:], P[:, 1:] - side[:, 1:]], 2).reshape(-1, 3)
    # short curls off the threads give it body
    m = 5200
    i, j = g.integers(n, size=m), g.integers(1, k - 1, size=m)
    c = P[i, j]
    d = g.normal(0, 1, (m, 3)) * [1, 1, .8] - [0, 0, .7]
    d = d / np.linalg.norm(d, axis=1)[:, None] * g.uniform(.03, .085, m)[:, None] * (1.15 - t[j])[:, None]
    e = np.cross(d, g.normal(0, 1, (m, 3)))
    e = e / np.linalg.norm(e, axis=1)[:, None] * .0024
    q2 = np.stack([c - e, c + e, c + d * .6 + e - [0, 0, .006], c + d + [0, 0, .008]], 1).reshape(-1, 3)
    v = np.concatenate([q, q2])
    sh = np.concatenate([np.repeat(g.random(n), 4 * (k - 1)), np.repeat(g.random(m), 4)])
    o = quads(name, v, np.arange(len(v)).reshape(-1, 4), mat, None, sh[:, None], smooth=False)
    me = o.data
    bpy.data.objects.remove(o)
    return me


def bluebells(name, bell, green, seed, n=64, radius=.45):
    g = np.random.default_rng(seed)
    a, r = g.uniform(0, 6.283, n), radius * np.sqrt(g.random(n))
    foot = np.stack([np.cos(a) * r, np.sin(a) * r, 0 * a], -1)
    b = g.uniform(0, 6.283, n)
    lean = np.stack([np.cos(b), np.sin(b), 0 * b], -1)
    hi = g.uniform(.20, .36, n)
    t = np.linspace(0, 1, 9)
    stem = foot[:, None] + np.array([0, 0, 1]) * (hi[:, None] * (t - .22 * t ** 4))[..., None] + lean[:, None] * (hi[:, None] * .38 * t ** 3)[..., None]
    s = np.array([.0014, .0008, 0])
    V = [np.stack([stem[:, :-1] - s, stem[:, :-1] + s, stem[:, 1:] + s, stem[:, 1:] - s], 2).reshape(-1, 3)]
    mats = [np.zeros(len(V[0]) // 4, 'i4')]
    m = 260   # strap leaves
    f2 = foot[g.integers(n, size=m)]
    c = g.uniform(0, 6.283, m)
    o = np.stack([np.cos(c), np.sin(c), 0 * c], -1)
    e = np.stack([-np.sin(c), np.cos(c), 0 * c], -1) * .0055
    L = g.uniform(.14, .30, m)[:, None]
    up = np.array([0, 0, 1])
    pts = [f2, f2 + o * L * .22 + up * L * .55, f2 + o * L * .58 + up * L * .72, f2 + o * L * .95 + up * L * .42]
    for p, q, w0, w1 in zip(pts, pts[1:], (.7, 1, .8), (1, .8, .1)):
        V.append(np.stack([p - e * w0, p + e * w0, q + e * w1, q - e * w1], 1).reshape(-1, 3))
        mats.append(np.zeros(m, 'i4'))
    # nodding bells, all to one side: six petals curled at the lip
    j = np.tile(np.arange(4, 9), n)
    i = np.repeat(np.arange(n), 5)
    c = stem[i, j] + lean[i] * .012 + g.normal(0, .004, (len(i), 3)) - [0, 0, .004]
    for k in range(6):
        th = k * 1.0472 + b[i]
        o = np.stack([np.cos(th), np.sin(th), 0 * th], -1)
        e = np.stack([-np.sin(th), np.cos(th), 0 * th], -1)
        for (r0, z0, w0), (r1, z1, w1) in ((((.0015, 0, .003)), (.0058, -.011, .0042)), ((.0058, -.011, .0042), (.0135, -.0185, .0012))):
            p, q = c + o * r0 + up * z0, c + o * r1 + up * z1
            V.append(np.stack([p - e * w0, p + e * w0, q + e * w1, q - e * w1], 1).reshape(-1, 3))
            mats.append(np.ones(len(p), 'i4'))
    v = np.concatenate(V)
    o = quads(name, v, np.arange(len(v)).reshape(-1, 4), None, None, g.random((len(v) // 4, 1)).repeat(4, 0), smooth=False)
    me = o.data
    me.materials.append(green)
    me.materials.append(bell)
    me.polygons.foreach_set('material_index', np.concatenate(mats))
    bpy.data.objects.remove(o)
    return me


def toadstool(cap, gill, stalk, g):
    """One mushroom, about as tall as a hand at scale 1."""
    r = g.uniform(.045, .075)
    h = g.uniform(.09, .15)
    prof = [(0, h + r * .72)] + [(r * math.sin(a), h + r * .72 * math.cos(a) * (1 - .10 * math.sin(a * 3))) for a in np.linspace(.15, 1.62, 12)] + [(r * .97, h - r * .06)]
    a = lathe('cap', prof, cap, 26)
    b = lathe('gill', [(r * .96, h - r * .05), (r * .6, h + r * .08), (.012, h + r * .14)], gill, 26)
    c = lathe('stalk', [(.017, 0), (.012, h * .3), (.0095, h * .75), (.012, h + r * .12)], stalk, 14)
    return [a, b, c], [(r * .90, h - r * .065), (r * .6, h + r * .055), (.013, h + r * .115)]  # and where its gills glow


def ground():
    m = scanned('moss floor', 'forest_leaves_02', size=2.3, value=.62, sat=1.05, bump=1.6, rough=.1)
    nt = m.node_tree
    N, L = nt.nodes.new, nt.links.new
    bsdf = nt.nodes['Principled BSDF']
    under = bsdf.inputs['Base Color'].links[0].from_socket
    geo, a, b, r, r2, mix, col = N('ShaderNodeNewGeometry'), N('ShaderNodeTexNoise'), N('ShaderNodeTexNoise'), N('ShaderNodeMapRange'), N('ShaderNodeMapRange'), N('ShaderNodeMix'), N('ShaderNodeMix')
    a.inputs['Scale'].default_value, a.inputs['Detail'].default_value = .85, 9
    b.inputs['Scale'].default_value, b.inputs['Detail'].default_value = 60, 5
    for n in (a, b):
        L(geo.outputs['Position'], n.inputs['Vector'])
    r.interpolation_type = 'SMOOTHSTEP'
    r.inputs[1].default_value, r.inputs[2].default_value = .36, .56
    L(a.outputs[0], r.inputs[0])
    r2.inputs[1].default_value, r2.inputs[2].default_value = .3, .7
    L(b.outputs[0], r2.inputs[0])
    col.data_type = mix.data_type = 'RGBA'
    col.inputs['A'].default_value, col.inputs['B'].default_value = (.022, .038, .008, 1), (.110, .150, .034, 1)
    L(r2.outputs[0], col.inputs['Factor'])
    L(r.outputs[0], mix.inputs['Factor'])
    L(under, mix.inputs['A'])
    L(col.outputs['Result'], mix.inputs['B'])
    L(mix.outputs['Result'], bsdf.inputs['Base Color'])
    n = 720
    t = np.linspace(-1, 1, n)
    k = np.sign(t) * (np.abs(t) * 17 + np.abs(t) ** 4 * 85)
    X, Y = np.meshgrid(k, k + 4)
    Z = height(X, Y) + .030 * noise(X / .30, Y / .30, 8) + .012 * noise(X / .09, Y / .09, 9)
    link(quads('ground', np.stack([X, Y, Z], -1).reshape(-1, 3), grid_faces(n, n), m))


def build():
    sc = reset(13)
    g = np.random.default_rng(13)
    old = bark('ancient', tint=(1.05, .90, .72), moss=1.0, flat=True, tex='jolcham_oak_bark_01', repeat=(.8, .8), value=.9, green=(.135, .155, .030))
    green = leaf('oakleaf', (.080, .150, .032), through=.5, vary=.3)
    grey = leaf('spanish moss', (.180, .215, .150), through=.35, vary=.25)
    ground()

    # -- water, dark and clear, with a few pads on it
    w = glass()
    w.name = 'pool'
    for n in w.node_tree.nodes:
        if n.type == 'BUMP':
            n.inputs['Distance'].default_value, n.inputs['Strength'].default_value = .004, .5
        if n.type == 'BSDF_TRANSPARENT':
            n.inputs[0].default_value = (.42, .55, .40, 1)
    x0, y0, rx, ry = POOL
    link(quads('water', [(x0 - rx * 1.4, y0 - ry * 1.5, LEVEL), (x0 + rx * 1.4, y0 - ry * 1.5, LEVEL), (x0 + rx * 1.4, y0 + ry * 1.5, LEVEL), (x0 - rx * 1.4, y0 + ry * 1.5, LEVEL)], [(0, 1, 2, 3)], w))
    pad = leaf('pad', (.060, .130, .040), through=.2)
    petal = leaf('lily', (.86, .74, .76), through=.4, vary=.1)
    for _ in range(46):
        a, d = g.uniform(0, 6.283), g.uniform(.45, .92)
        x, y = x0 + rx * d * math.cos(a), y0 + ry * d * math.sin(a)
        if pool(x, y) > .93 or noise(np.array(x / 1.6), np.array(y / 1.6), 31) < -.1:
            continue
        s = g.uniform(.10, .21)
        th = np.linspace(.18, 6.10, 22) + g.uniform(0, 6.3)
        v = [(x, y, LEVEL + .010)] + [(x + s * math.cos(q), y + s * math.sin(q), LEVEL + .008 + .010 * math.sin(q * 3)) for q in th]
        link(quads('pad', v, [(0, i, i + 1, i + 1) for i in range(1, 22)], pad))
        if g.random() < .30:
            d3 = g.normal(0, 1, (34, 3)) * [1, 1, .45] + [0, 0, .75]
            d3 /= np.linalg.norm(d3, axis=1)[:, None]
            put(cards('lily', np.array([x, y, LEVEL + .03]) + d3 * .045, np.cross(d3, [0, 0, 1.0]) + [0, 0, .5], .075, petal, g.random(34), 5, 1.3), (0, 0, 0))

    # -- the oaks and their roots
    kinds = [oak(f'oak{i}', old, green, 50 + i) for i in range(3)]
    tress = [beard(f'beard{i}', grey, 70 + i, (1.0, 1.5, 2.1, 2.8, .7)[i]) for i in range(5)]

    def grown(x, y, s, k, turn, moss):
        wood, lv, hang = kinds[k]
        z, a = float(height(x, y)) - .15, math.radians(turn)
        put(wood, (x, y, z), (0, 0, a), s)
        put(lv, (x, y, z), (0, 0, a), s)
        for _ in range(moss):
            q, depth = hang[g.integers(len(hang))]
            px, py = x + s * (q[0] * math.cos(a) - q[1] * math.sin(a)), y + s * (q[0] * math.sin(a) + q[1] * math.cos(a))
            pz = z + s * q[2] - .02
            room = pz - float(height(px, py)) - 1.95   # never into anyone's face
            i = int(g.integers(5))
            ln = (1.0, 1.5, 2.1, 2.8, .7)[i]
            scale = min(g.uniform(.8, 1.35), room / ln)
            if scale > .25:
                put(tress[i], (px, py, pz), (0, 0, g.uniform(0, 6.3)), (g.uniform(.9, 1.6), g.uniform(.9, 1.6), scale))
    for x, y, r, k, turn in OAKS:
        grown(x, y, r, k, turn, 210)
        roots(old, x, y, r * .95, int(abs(x * 31 + y * 17)) + 3, SEATS)
    spots = [(o[0], o[1]) for o in OAKS]
    tries = 0
    while len(spots) < 95 and tries < 6000:
        tries += 1
        d, a = g.uniform(16, 62), g.uniform(0, 6.283)
        x, y = d * math.cos(a), 4 + d * math.sin(a)
        if min(math.hypot(x - p, y - q) for p, q in spots) > 5.4:
            spots.append((x, y))
            grown(x, y, g.uniform(.7, 1.35), int(g.integers(3)), g.uniform(0, 360), 60 if d < 34 else 16)

    # -- underfoot
    frond = leaf('frond', (.052, .115, .024), through=.36)
    clover = leaf('clover', (.066, .142, .030), through=.42)
    bell = leaf('bluebell', (.170, .150, .560), through=.45, vary=.25)
    blade = leaf('bladegreen', (.060, .125, .030), through=.4)
    ferns = [fern(f'fern{i}', frond, 30 + i, fronds=12 + 2 * i, length=.62 + .08 * i) for i in range(4)]
    mats = [sorrel(f'sorrel{i}', clover, seed=i) for i in range(3)]
    bells = [bluebells(f'bells{i}', bell, blade, 80 + i) for i in range(4)]

    def dry(x, y, gap=.9):
        return pool(x, y) > 1.10 and all(math.hypot(x - o[0], y - o[1]) > o[2] * gap for o in OAKS)

    def clear(x, y, d):
        return all(math.hypot(x - s[0], y - s[1]) > d for s in SEATS)
    for _ in range(1500):
        d, a = 45 * g.random() ** .8, g.uniform(0, 6.283)
        x, y = d * math.cos(a), 4 + d * math.sin(a)
        if dry(x, y, 1.1) and clear(x, y, 1.0) and math.hypot(x - 7.8, y - .6) > 2 and noise(np.array(x / 3.6), np.array(y / 3.6), 12) > -.05:
            put(ferns[g.integers(4)], (x, y, float(height(x, y)) - .03), (g.normal(0, .1), g.normal(0, .1), g.uniform(0, 6.3)), g.uniform(.6, 1.3))
    for _ in range(2600):
        d, a = 38 * g.random() ** .75, g.uniform(0, 6.283)
        x, y = d * math.cos(a), 4 + d * math.sin(a)
        if dry(x, y) and clear(x, y, .5) and math.hypot(x - 7.8, y - .6) > 1.9:
            drift = noise(np.array(x / 5.2), np.array(y / 5.2), 15)
            me = bells[g.integers(4)] if drift > .02 else mats[g.integers(3)] if drift < -.12 else None
            if me:
                put(me, (x, y, float(height(x, y)) - .012), (0, 0, g.uniform(0, 6.3)), g.uniform(.8, 1.25))

    # -- thickets of young growth, closing in the view between the far trunks
    bush = []
    for k in range(3):
        n = 5200
        d = g.normal(0, 1, (n, 3))
        d /= np.linalg.norm(d, axis=1)[:, None]
        P = d * [1.0, 1.0, .85] * (g.random(n) ** .4)[:, None] * (1 + .35 * noise(d[:, 0] * 3 + k, d[:, 1] * 3 + d[:, 2] * 2, 40 + k))[:, None] + [0, 0, .75]
        bush.append(cards(f'bush{k}', P, d + [0, 0, .8], .085, green, g.random(n), k, 1.4))
    for _ in range(620):
        d, a = g.uniform(13, 46), g.uniform(0, 6.283)
        x, y = d * math.cos(a), 4 + d * math.sin(a)
        if dry(x, y, 1.6) and clear(x, y, 5) and noise(np.array(x / 6), np.array(y / 6), 44) > -.22:
            s = g.uniform(.6, 1.5) * (1 + d / 90)
            put(bush[g.integers(3)], (x, y, float(height(x, y)) - .1), (0, 0, g.uniform(0, 6.3)), (s, s, s * g.uniform(.7, 1.2)))

    # -- mushrooms: red ones with pale spots and honey ones, faintly alight when it is dull; a ring of them by one seat
    capr, caph = plain('red cap', (.42, .030, .018), .32), plain('honey cap', (.46, .24, .075), .40)
    nt = capr.node_tree   # pale warts
    co, vo, rg, mx = (nt.nodes.new(k) for k in ('ShaderNodeTexCoord', 'ShaderNodeTexVoronoi', 'ShaderNodeMapRange', 'ShaderNodeMix'))
    vo.inputs['Scale'].default_value = 46
    nt.links.new(co.outputs['Object'], vo.inputs['Vector'])
    nt.links.new(vo.outputs['Distance'], rg.inputs[0])
    rg.inputs[1].default_value, rg.inputs[2].default_value = .22, .30
    mx.data_type = 'RGBA'
    mx.inputs['A'].default_value, mx.inputs['B'].default_value = (.74, .68, .56, 1), (.42, .030, .018, 1)
    nt.links.new(rg.outputs[0], mx.inputs['Factor'])
    nt.links.new(mx.outputs['Result'], nt.nodes['Principled BSDF'].inputs['Base Color'])
    gill, stalk = plain('gill', (.70, .58, .42), .7), plain('stalk', (.72, .64, .50), .75)
    lit = plain('lit gill', (.3, .2, .1), .7, emit=(1, .60, .24), strength=.45)
    places = [(7.8 + 1.45 * math.cos(t) + g.normal(0, .06), .6 + 1.45 * math.sin(t) + g.normal(0, .06)) for t in np.arange(0, 6.28, .30)]
    while len(places) < 95:
        o = OAKS[g.integers(6)]
        a, d = g.uniform(0, 6.283), o[2] * g.uniform(1.1, 2.6)
        places.append((o[0] + d * math.cos(a), o[1] + d * math.sin(a)))
    for i, (x, y) in enumerate(places):
        if pool(x, y) < 1.1 or not clear(x, y, .5):
            continue
        cap = capr if i % 3 == 0 else caph
        for _ in range(1 if i < 21 else g.integers(2, 6)):
            px, py, s = x + g.normal(0, .06), y + g.normal(0, .06), g.uniform(1.5, 2.7) if i < 21 else g.uniform(.6, 1.7)
            obs, under = toadstool(cap, gill, stalk, g)
            glow = lathe('glow', under, lit, 26)
            glow['lamp'] = True
            tilt = (g.normal(0, .12), g.normal(0, .12), g.uniform(0, 6))
            for o in obs + [glow]:
                o.location, o.rotation_euler, o.scale = (px, py, float(height(px, py)) - .01), tilt, (s,) * 3

    # -- little lanterns hung in the branches near the pool, and worn steps between the roots
    iron = plain('iron', (.05, .042, .03), .45, .8)
    flame_ = plain('lantern light', (.9, .7, .4), .6, emit=(1, .56, .20), strength=4.0)
    for x, y, z in ((-3.2, 6.9, 2.5), (-1.6, 12.8, 2.7), (4.6, 5.4, 2.6), (5.0, 12.2, 2.3), (-5.4, .6, 2.7), (3.2, -3.4, 2.6), (8.8, 3.6, 2.4), (-7.0, 9.4, 2.4)):
        z += float(height(x, y)) if pool(x, y) > 1 else LEVEL
        for lo, hi in (((-.07, -.07, 0), (.07, .07, .012)), ((-.075, -.075, .19), (.075, .075, .205)), ((-.03, -.03, .205), (.03, .03, .24)), ((-.0025, -.0025, .24), (.0025, .0025, 3.2))):
            box('lantern', lo, hi, iron).location = (x, y, z)
        for sx in (-1, 1):
            for sy in (-1, 1):
                box('post', (sx * .062 - .005, sy * .062 - .005, .01), (sx * .062 + .005, sy * .062 + .005, .19), iron).location = (x, y, z)
        lathe('candle', [(0, .11), (.018, .11), (.018, .012)], plain('wax', (.75, .68, .52), .5), 14).location = (x, y, z)
        f = lathe('light', [(0, .165), (.008, .14), (.011, .122), (0, .112)], flame_, 12)
        f.location, f['lamp'] = (x, y, z), True
        l = bpy.data.lights.new('lamp', 'POINT')
        l.energy, l.color, l.shadow_soft_size = 5, (1, .56, .24), .03
        o = link(bpy.data.objects.new('lamp', l))
        o.location, o['lamp'] = (x, y, z + .14), True

    class M:
        rubble = scanned('stone', 'worn_rock_natural_01', size=.8, value=.27, sat=.6, bump=1.4, vary=.2)
    st = stones(M, g, 3)
    for _ in range(210):   # stones round the pool
        a = g.uniform(0, 6.283)
        d = g.uniform(.98, 1.16)
        x, y, s = x0 + rx * d * math.cos(a), y0 + ry * d * math.sin(a), g.uniform(.14, .62)
        if clear(x, y, .6):
            put(st[g.integers(12)], (x, y, float(height(x, y)) + s * .05), (g.normal(0, .2), g.normal(0, .2), g.uniform(0, 6.3)), (s, s * .8, s * .5))
    for i in range(7):   # steps up to the great oak
        x, y = -2.5 - i * .02 + .25 * math.sin(i), -4.6 + i * .62
        put(st[i], (x, y, float(height(x, y)) + .03), (0, 0, .2 * math.sin(i * 2)), (.95, .55, .16))
    return sc


def seat(x, y, turn, name, up=1.15):
    return (x, y, float(height(x, y)) + up, turn, name)


EXPOSURE = 3.3
SUN = dict(turn=-32, height=46)
SEATS = [
    seat(-.6, 2.4, 6, 'Beside the still pool'),
    seat(-3.3, 2.0, 40, 'Among the old roots', 1.05),
    seat(7.8, .6, -48, 'In the mushroom ring', .95),
    seat(-2.6, -5.0, 8, 'On the mossy steps'),
    seat(4.9, 13.4, 214, 'Under the hanging moss'),
    seat(-5.6, 10.6, 112, 'Where the bluebells begin', 1.0),
]
