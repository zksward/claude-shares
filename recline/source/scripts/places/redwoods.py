"""Redwood grove: coast redwoods as old as the oldest stories, ferns and sorrel under them, one giant down and one hollow."""
import math

import bpy
import numpy as np

from kit import link, plain, reset, scanned
from wilds import bark, bough, centred, fern, grid_faces, leaf, noise, put, quads, sorrel, step, trunk, whole

# x, y, radius at breast height, height
GIANTS = [(-2.2, 10.5, 2.25, 84), (6.0, 7.6, 1.55, 76), (-8.2, 5.4, 1.95, 80), (8.6, -2.4, 2.05, 82), (2.6, -9.6, 1.5, 74), (-10.5, -13, 1.7, 78), (13.5, 11.5, 1.8, 79), (-15.5, 14.5, 2.0, 82), (12.5, -12.5, 1.6, 77), (-17.0, 1.5, 1.6, 75)]
HOLLOW = (-6.2, -5.2, 2.45, 83)
LOG = dict(a=(-19, 20.5), b=(17.5, 17.0), r=(1.15, 1.75))   # thin end, root end


def height(x, y):
    x, y = np.asarray(x, 'f8'), np.asarray(y, 'f8')
    h = 1.5 * noise(x / 23, y / 23, 3) + .45 * noise(x / 7, y / 7, 4) + .12 * noise(x / 2.1, y / 2.1, 5)
    d = np.hypot(x, y)
    h = h * step(3, 26, d) * .9 + h * .28 + .09 * np.maximum(0, d - 26)
    h -= .16 * trail(x, y)
    for tx, ty, r, _ in GIANTS + [HOLLOW]:
        h = h + .5 * np.exp(-np.maximum(0, np.hypot(x - tx, y - ty) - r) / 1.1)   # centuries of fallen bark heaped at the foot
    return h


def trail(x, y):
    """1 on the path that winds through the grove, 0 off it."""
    c = 1.6 + 2.0 * np.sin(y / 9.0) + .8 * np.sin(y / 3.9 + 1)
    return step(1.15, .45, np.abs(x - c) + .22 * noise(x * 1.7, y * 1.7, 8))


def ground():
    m = scanned('duff', 'mud_forest', size=2.4, value=1.15, sat=.95, bump=1.6, rough=.1)
    nt = m.node_tree
    N, L = nt.nodes.new, nt.links.new
    bsdf = nt.nodes['Principled BSDF']
    under = bsdf.inputs['Base Color'].links[0].from_socket
    m2 = scanned('needles', 'winter_leaves', size=1.3)   # only to load its picture
    img = [n for n in m2.node_tree.nodes if n.type == 'TEX_IMAGE'][0].image
    co, mp, tx = N('ShaderNodeTexCoord'), N('ShaderNodeMapping'), N('ShaderNodeTexImage')
    mp.inputs['Scale'].default_value = (1 / .9,) * 3
    tx.image, tx.projection, tx.projection_blend = img, 'BOX', .1
    L(co.outputs['Object'], mp.inputs[0])
    L(mp.outputs[0], tx.inputs[0])
    tint = N('ShaderNodeMix')
    tint.data_type, tint.blend_type = 'RGBA', 'MULTIPLY'
    tint.inputs['Factor'].default_value = 1
    tint.inputs['B'].default_value = (.92, .56, .36, 1)
    L(tx.outputs[0], tint.inputs['A'])
    at, sep, ns, add, rng = N('ShaderNodeAttribute'), N('ShaderNodeSeparateColor'), N('ShaderNodeTexNoise'), N('ShaderNodeMath'), N('ShaderNodeMapRange')
    at.attribute_name = 'shade'
    L(at.outputs['Color'], sep.inputs[0])
    ns.inputs['Scale'].default_value, ns.inputs['Detail'].default_value = .9, 8
    L(co.outputs['Object'], ns.inputs['Vector'])
    L(sep.outputs['Red'], add.inputs[0])
    L(ns.outputs[0], add.inputs[1])
    rng.interpolation_type = 'SMOOTHSTEP'
    rng.inputs[1].default_value, rng.inputs[2].default_value = .42, .72
    L(add.outputs[0], rng.inputs[0])
    mix = N('ShaderNodeMix')
    mix.data_type = 'RGBA'
    L(rng.outputs[0], mix.inputs['Factor'])
    L(under, mix.inputs['A'])
    L(tint.outputs['Result'], mix.inputs['B'])
    green = N('ShaderNodeMix')   # far off, ferns and sorrel run together
    green.data_type = 'RGBA'
    green.inputs['B'].default_value = (.040, .068, .018, 1)
    L(sep.outputs['Green'], green.inputs['Factor'])
    L(mix.outputs['Result'], green.inputs['A'])
    L(green.outputs['Result'], bsdf.inputs['Base Color'])
    n = 700
    t = np.linspace(-1, 1, n)
    a = np.sign(t) * (np.abs(t) * 14 + np.abs(t) ** 4 * 146)   # fine underfoot, coarse far off
    X, Y = np.meshgrid(a, a)
    Z = height(X, Y) + .025 * noise(X / .45, Y / .45, 6) + .010 * noise(X / .13, Y / .13, 7)
    near = np.zeros_like(X)
    for tx_, ty_, r, _ in GIANTS + [HOLLOW]:
        near = np.maximum(near, np.exp(-np.maximum(0, np.hypot(X - tx_, Y - ty_) - r - .4) / .9))
    link(quads('ground', np.stack([X, Y, Z], -1).reshape(-1, 3), grid_faces(n, n), m, None, np.stack([np.maximum(trail(X, Y), near), step(20, 55, np.hypot(X, Y)) * .85 * (1 - trail(X, Y))], -1).reshape(-1, 2)))


def along(s, t=0.0, lift=0.0):
    """A point on the fallen giant: s from its thin end to its roots, t degrees round from the top toward +y."""
    (ax, ay), (bx, by), (r0, r1) = LOG['a'], LOG['b'], LOG['r']
    x, y, r = ax + (bx - ax) * s, ay + (by - ay) * s, r0 + (r1 - r0) * s
    z = height(x, y) * .55 + .45 * (height(ax, ay) + (height(bx, by) - height(ax, ay)) * s) + r * .72
    t = math.radians(t)
    return x, y + (r + lift) * math.sin(t), float(z) + (r + lift) * math.cos(t)


def build():
    sc = reset(11)
    g = np.random.default_rng(21)
    red, burnt = bark('redwood'), bark('burnt', moss=0, char=.62)
    twig = plain('twig', (.075, .042, .024), .9)
    needle = leaf('needle', (.034, .078, .020), through=.42)
    fresh = leaf('fresh', (.058, .125, .026), through=.5)
    ground()

    # -- the giants
    for k, (x, y, r, h) in enumerate(GIANTS):
        for o in trunk('giant', r, h, red, seed=k * 5 + 1, detail=1 if math.hypot(x, y) < 13 else .6):
            o.location = (x, y, float(height(x, y)) - .45)
    x, y, r, h = HOLLOW
    for o in trunk('hollow', r, h, red, seed=71, hollow=(50, 1.05, 3.3), inside=burnt):
        o.location = (x, y, float(height(x, y)) - .45)

    # -- the wood beyond: thinner the farther it goes
    far, tries = [], 0
    spots = [(p[0], p[1]) for p in GIANTS + [HOLLOW]]
    while len(far) < 260 and tries < 20000:
        tries += 1
        d, a = 17 + 150 * g.random() ** .8, g.uniform(0, 2 * math.pi)
        x, y = d * math.cos(a), d * math.sin(a)
        if trail(x, y) > .05 or min(math.hypot(x - p, y - q) for p, q in spots) < 4.6 or abs(y - 19) < 3.4 and -21 < x < 20:
            continue
        spots.append((x, y))
        far.append((x, y, g.uniform(.45, 1.75), g.uniform(52, 84)))
    models = []
    for k in range(9):
        o = trunk('far', .55 + .14 * k, 62 + 2.5 * k, red, seed=200 + k * 7, detail=.42)[0]
        models.append(o.data)
        bpy.data.objects.remove(o)
    for x, y, r, h in far:
        k = int(np.clip((r - .55) / .14, 0, 8))
        put(models[k], (x, y, float(height(x, y)) - .4), (g.normal(0, .012), g.normal(0, .012), g.uniform(0, 6.3)), (1, 1, h / (62 + 2.5 * k)))

    # -- crowns: boughs from far overhead to the top
    high = [bough(f'high{i}', needle, twig, 40 + i, 3.0, fine=False, droop=.5) for i in range(6)]
    for x, y, r, h in GIANTS + [HOLLOW] + far:
        z0 = g.uniform(.30, .44) * h
        base = float(height(x, y))
        n = int(105 if math.hypot(x, y) < 45 else 85)
        for i in range(n):
            f = (i + g.random()) / n
            z = z0 + (h * .985 - z0) * f
            rr = r * (1 - .5 * z / h) * math.sqrt(max(.01, min(1, (h - z) / (h * .22))))
            a = g.uniform(0, 2 * math.pi)
            s = (1.0 + 1.25 * math.sin(math.pi * min(1, .16 + f * .84)) ** .8) * g.uniform(.7, 1.2)
            put(high[g.integers(6)], (x + rr * .8 * math.cos(a), y + rr * .8 * math.sin(a), base + z), (g.normal(0, .25), g.uniform(-.1, .35), a), s)
        for _ in range(3):  # a few dead or stray boughs below the crown
            z, a = g.uniform(.16, .32) * h, g.uniform(0, 6.3)
            put(high[g.integers(6)], (x + r * .75 * math.cos(a), y + r * .75 * math.sin(a), base + z), (0, .4, a), g.uniform(.35, .7))

    # -- young trees in the light gaps, with every needle modeled
    low = [bough(f'low{i}', fresh, twig, 60 + i, 1.5, fine=True, droop=.45) for i in range(5)]
    stem = trunk('stem', .055, 6.5, red, seed=310, detail=.5, flare=.3)[0]
    stem_me = stem.data
    bpy.data.objects.remove(stem)
    young = [(-4.6, 12.8, 1.0), (4.1, 11.6, .8), (10.6, 3.6, 1.1), (-12.0, 8.6, 1.2), (6.3, -7.2, .9), (-2.6, -11.0, 1.1), (-11.5, -4.4, .9), (15.5, 3.5, 1.3), (-9.6, 11.6, .7), (11.6, -7.6, 1.2), (5.8, 15.0, .6), (-14.2, -8.4, 1.2)]
    for _ in range(110):
        d, a = g.uniform(17, 85), g.uniform(0, 6.3)
        young.append((d * math.cos(a), d * math.sin(a), g.uniform(.8, 2.6)))
    for x, y, s in young:
        if trail(x, y) > .1:
            continue
        b = float(height(x, y))
        put(stem_me, (x, y, b), (g.normal(0, .03), g.normal(0, .03), g.uniform(0, 6)), s)
        n = 30
        for i in range(n):
            f = (i + g.random()) / n
            z, a = (.55 + 5.5 * f) * s, i * 2.4 + g.normal(0, .3)
            put(low[g.integers(5)], (x, y, b + z), (g.normal(0, .15), g.uniform(-.25, .15), a), s * (1.05 - .85 * f) * g.uniform(.8, 1.1))
    for x, y, r, h in GIANTS[:5] + [HOLLOW]:  # sprouts round the foot, as redwoods have
        for _ in range(7):
            a = g.uniform(0, 6.3)
            if (x, y) == HOLLOW[:2] and abs((math.degrees(a) - 40 + 180) % 360 - 180) < 50:
                continue
            px, py = x + (r + .75) * math.cos(a), y + (r + .75) * math.sin(a)
            if trail(px, py) < .3:
                for _ in range(4):
                    put(low[g.integers(5)], (px, py, float(height(px, py)) - .02), (g.normal(0, .3), g.uniform(-1.2, -.6), a + g.normal(0, .7)), g.uniform(.3, .62))

    # -- the fallen giant, a garden along its back
    (ax, ay), (bx, by), (r0, r1) = LOG['a'], LOG['b'], LOG['r']
    lying = bark('lying', moss=1.05, flat=True, value=.8)
    n = math.hypot(bx - ax, by - ay)
    o = trunk('fallen', 1.6, 62, lying, seed=91, detail=.8, flare=.25, top=n + 1.5)[0]
    p1, p0 = np.array(along(1, 90)), np.array(along(0, 90))
    c1 = np.array([bx, by, along(1)[2] - r1])
    c0 = np.array([ax, ay, along(0)[2] - r0])
    import mathutils
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = mathutils.Vector(c0 - c1).to_track_quat('Z', 'Y')
    o.location = c1
    roots = whole('root_cluster_02')
    turn = mathutils.Vector(c1 - c0).to_track_quat('Z', 'Y')
    for me in roots:  # the torn-up root plate
        for k, s in ((0, 1.75), (2.2, 1.5)):
            q = put(me, c1 + (c1 - c0) / n * .35, (0, 0, 0), s)
            q.rotation_mode = 'QUATERNION'
            q.rotation_quaternion = turn @ mathutils.Euler((0, 0, k)).to_quaternion()

    # -- ferns and sorrel
    frond = leaf('frond', (.044, .100, .022), through=.34)
    clover = leaf('clover', (.066, .142, .030), through=.42)
    mats = [sorrel(f'sorrel{i}', clover, seed=i) for i in range(4)]
    clump = [fern(f'fern{i}', frond, 30 + i, fronds=13 + 2 * i, length=.8 + .07 * i) for i in range(5)]

    def free(x, y, gap=.35):
        if trail(x, y) > .12:
            return False
        for tx, ty, r, _ in GIANTS + [HOLLOW]:
            if math.hypot(x - tx, y - ty) < r * 1.35 + gap:
                return False
        t = (x - ax) / (bx - ax)
        return not (0 < t < 1.03 and abs(y - (ay + (by - ay) * t)) < 1.7)

    def clear(x, y, d):
        return all(math.hypot(x - s[0], y - s[1]) > d for s in SEATS)
    for _ in range(3400):
        d, a = 2.2 + 95 * g.random() ** 1.3, g.uniform(0, 6.3)
        x, y = d * math.cos(a), d * math.sin(a)
        if free(x, y) and clear(x, y, 1.15) and noise(np.array(x / 4.5), np.array(y / 4.5), 12) > -.25:
            put(clump[g.integers(5)], (x, y, float(height(x, y)) - .03), (g.normal(0, .08), g.normal(0, .08), g.uniform(0, 6.3)), g.uniform(.7, 1.35))
    for _ in range(3600):
        d, a = 26 * g.random() ** .72, g.uniform(0, 6.3)
        x, y = d * math.cos(a), d * math.sin(a)
        if free(x, y, .1) and noise(np.array(x / 3.1), np.array(y / 3.1), 13) > -.35:
            put(mats[g.integers(4)], (x, y, float(height(x, y)) - .005), (0, 0, g.uniform(0, 6.3)), g.uniform(.8, 1.25))
    for _ in range(95):
        s, t = g.uniform(.03, .97), g.normal(0, 30)
        x, y, z = along(s, t)
        if clear(x, y, 1.3):
            if g.random() < .45:
                put(clump[g.integers(5)], (x, y, z - .04), (-math.radians(t) * .6, 0, g.uniform(0, 6.3)), g.uniform(.35, .75))
            else:
                put(mats[g.integers(4)], (x, y, z - .02), (-math.radians(t), 0, 0), (g.uniform(.6, 1.1), .55, .8))
    for s, k in ((.22, .5), (.36, .75), (.81, .45)):  # young trees rooted on the log
        x, y, z = along(s, 0)
        put(stem_me, (x, y, z - .05), (0, 0, 1), k)
        for i in range(22):
            f = i / 22
            put(low[i % 5], (x, y, z + (.5 + 5.5 * f) * k), (0, g.uniform(-.2, .1), i * 2.4), k * (1.05 - .85 * f))

    # -- what has come down
    debris, sticks = [centred(m) for m in whole('bark_debris_01')], [centred(m) for m in whole('dry_branches_medium_01')]
    old = whole('dead_tree_trunk_02')[0]
    for _ in range(420):
        d, a = 1.0 + 19 * g.random() ** .8, g.uniform(0, 6.3)
        x, y = d * math.cos(a), d * math.sin(a)
        me = (debris if g.random() < .5 else sticks)
        put(me[g.integers(len(me))], (x, y, float(height(x, y)) + .004), (g.normal(0, .1), g.normal(0, .1), g.uniform(0, 6.3)), g.uniform(.35, 1.0))
    # brown sprays let fall by the crowns: they lie all over a redwood path
    brown = leaf('brown', (.115, .050, .022), through=.1, vary=.5)
    shed = [bough(f'shed{i}', brown, twig, 80 + i, .32, fine=True, droop=.05, twig=1.2) for i in range(4)]
    for _ in range(1900):
        d, a = .3 + 13 * g.random() ** .75, g.uniform(0, 6.3)
        x, y = d * math.cos(a), d * math.sin(a)
        put(shed[g.integers(4)], (x, y, float(height(x, y)) + .012), (g.normal(0, .12), .14 + g.normal(0, .06), g.uniform(0, 6.3)), g.uniform(.6, 1.3))
    for x, y, a, s in ((4.3, 3.4, .5, .9), (-9.4, .4, 2.2, 1.1), (9.5, 14.4, 1.2, 1.2), (0.0, -15.5, .2, 1.1)):
        put(old, (x, y, float(height(x, y)) + .12 * s), (0, 0, a), s)
    return sc


def seat(x, y, turn, name, up=1.2, z=None):
    return (x, y, (float(height(x, y)) if z is None else z) + up, turn, name)


EXPOSURE = 2.9
SUN = dict(turn=38, height=52)
SEATS = [
    seat(.4, .2, -8, 'In the ring of giants'),
    seat(-5.4, 3.9, 118, 'At the foot of a giant'),
    seat(-6.45, -5.4, 50, 'Inside the hollow tree', .95),
    seat(3.4, along(.614)[1], 188, 'On the fallen giant', .85, along(.614)[2]),
    seat(-.6, -15.2, 9, 'On the path'),
    seat(8.6, 11.0, -96, 'Among the ferns', 1.0),
]
