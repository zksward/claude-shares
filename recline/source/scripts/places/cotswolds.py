"""A Cotswold village: honey-stone cottages under stone slates, a clear stream, a low bridge, roses and dry-stone walls."""
import math

import bpy
import mathutils
import numpy as np

from kit import box, lathe, link, mesh, plain, reset, scanned
from wilds import grid_faces, leaf, noise, put, quads, step

LEVEL = -.50   # the water


def stream(y):
    return -6.2 + 1.3 * np.sin(np.asarray(y, 'f8') / 13 + .4) + .4 * np.sin(np.asarray(y, 'f8') / 5)


def lane(y):
    return 2.7 + .9 * np.sin(np.asarray(y, 'f8') / 17 + 1.1) + 2.8 * step(26, 60, np.asarray(y, 'f8'))


def height(x, y):
    x, y = np.asarray(x, 'f8'), np.asarray(y, 'f8')
    d = np.hypot(x + 4, y - 4)
    h = .10 * noise(x / 6, y / 6, 2) * step(.4, 2.5, np.abs(x - lane(y)) - 1.4)
    h = h + 17 * step(62, 190, d) * (.75 + .5 * noise(x / 70, y / 70, 5)) + 6 * step(150, 330, d)
    bank = np.abs(x - stream(y)) + .18 * noise(x / 1.1, y / 1.1, 3)
    return h - 1.05 * step(2.75, 1.75, bank) * step(140, 110, d)


# ---- materials ----------------------------------------------------------------------------

def slate_stone():
    m = scanned('slates', 'worn_rock_natural_01', size=1.1, value=.62, sat=.55, bump=1.2, rough=.1)
    nt = m.node_tree
    N, L = nt.nodes.new, nt.links.new
    bsdf = nt.nodes['Principled BSDF']
    under = bsdf.inputs['Base Color'].links[0].from_socket
    at, sep, geo = N('ShaderNodeAttribute'), N('ShaderNodeSeparateColor'), N('ShaderNodeNewGeometry')
    at.attribute_name = 'shade'
    L(at.outputs['Color'], sep.inputs[0])

    def mix(kind, a, b, fac):
        x = N('ShaderNodeMix')
        x.data_type, x.blend_type = 'RGBA', kind
        L(a, x.inputs['A'])
        if isinstance(b, tuple):
            x.inputs['B'].default_value = (*b, 1)
        else:
            L(b, x.inputs['B'])
        if isinstance(fac, (int, float)):
            x.inputs['Factor'].default_value = fac
        else:
            L(fac, x.inputs['Factor'])
        return x.outputs['Result']

    def blot(scale, a, b, detail=6):
        n, r = N('ShaderNodeTexNoise'), N('ShaderNodeMapRange')
        n.inputs['Scale'].default_value, n.inputs['Detail'].default_value = scale, detail
        L(geo.outputs['Position'], n.inputs['Vector'])
        r.interpolation_type = 'SMOOTHSTEP'
        r.inputs[1].default_value, r.inputs[2].default_value = a, b
        L(n.outputs[0], r.inputs[0])
        return r.outputs[0]
    tone = N('ShaderNodeMix')
    tone.data_type = 'RGBA'
    tone.inputs['A'].default_value, tone.inputs['B'].default_value = (.62, .58, .54, 1), (1.32, 1.22, 1.06, 1)
    L(sep.outputs['Red'], tone.inputs['Factor'])
    c = mix('MULTIPLY', under, tone.outputs['Result'], 1.0)
    c = mix('MIX', c, (.34, .33, .27), blot(9, .60, .70))      # pale lichen
    c = mix('MIX', c, (.33, .23, .06), blot(6.5, .66, .74))    # yellow lichen
    c = mix('MIX', c, (.050, .066, .020), blot(1.3, .56, .72, 10))   # moss in the damp places
    L(c, bsdf.inputs['Base Color'])
    return m


def glass():
    m = bpy.data.materials.new('pane')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new
    a, b, x, f, o = N('ShaderNodeBsdfTransparent'), N('ShaderNodeBsdfGlossy'), N('ShaderNodeMixShader'), N('ShaderNodeFresnel'), N('ShaderNodeOutputMaterial')
    n, bump = N('ShaderNodeTexNoise'), N('ShaderNodeBump')
    n.inputs['Scale'].default_value = 5
    bump.inputs['Distance'].default_value = .006
    L(n.outputs[0], bump.inputs['Height'])
    L(bump.outputs[0], b.inputs['Normal'])
    a.inputs[0].default_value = (.78, .84, .80, 1)
    b.inputs['Roughness'].default_value = .015
    f.inputs[0].default_value = 1.55
    for i, s in ((0, f), (1, a), (2, b)):
        L(s.outputs[0], x.inputs[i])
    L(x.outputs[0], o.inputs[0])
    return m


def water():
    m = glass()
    m.name = 'water'
    nt = m.node_tree
    for n in nt.nodes:
        if n.type == 'TEX_NOISE':
            n.inputs['Scale'].default_value, n.inputs['Detail'].default_value = 2.6, 5
            co, mp = nt.nodes.new('ShaderNodeTexCoord'), nt.nodes.new('ShaderNodeMapping')
            mp.inputs['Scale'].default_value = (1.7, .6, 1)
            nt.links.new(co.outputs['Object'], mp.inputs[0])
            nt.links.new(mp.outputs[0], n.inputs['Vector'])
        if n.type == 'BUMP':
            n.inputs['Distance'].default_value, n.inputs['Strength'].default_value = .035, .7
        if n.type == 'BSDF_TRANSPARENT':
            n.inputs[0].default_value = (.66, .74, .60, 1)
        if n.type == 'FRESNEL':
            n.inputs[0].default_value = 1.4
    return m


def ground_material():
    m = scanned('turf', 'leafy_grass', size=2.2, value=1.0, sat=1.25, hue=.53, bump=1.2, rough=.1)
    nt = m.node_tree
    N, L = nt.nodes.new, nt.links.new
    bsdf = nt.nodes['Principled BSDF']
    c = bsdf.inputs['Base Color'].links[0].from_socket
    at, sep, geo = N('ShaderNodeAttribute'), N('ShaderNodeSeparateColor'), N('ShaderNodeNewGeometry')
    at.attribute_name = 'shade'
    L(at.outputs['Color'], sep.inputs[0])

    def over(under, tex, size, value, tint, fac, sharp=(.35, .65)):
        m2 = scanned('tmp', tex, size=size)
        img = [n for n in m2.node_tree.nodes if n.type == 'TEX_IMAGE'][0].image
        mp, tx, mul, mx, ns, ad, rg = N('ShaderNodeMapping'), N('ShaderNodeTexImage'), N('ShaderNodeMix'), N('ShaderNodeMix'), N('ShaderNodeTexNoise'), N('ShaderNodeMath'), N('ShaderNodeMapRange')
        mp.inputs['Scale'].default_value = (1 / size,) * 3
        tx.image, tx.projection, tx.projection_blend = img, 'BOX', .1
        L(geo.outputs['Position'], mp.inputs[0])
        L(mp.outputs[0], tx.inputs[0])
        mul.data_type, mul.blend_type = 'RGBA', 'MULTIPLY'
        mul.inputs['Factor'].default_value = 1
        mul.inputs['B'].default_value = (*[value * t for t in tint], 1)
        L(tx.outputs[0], mul.inputs['A'])
        ns.inputs['Scale'].default_value, ns.inputs['Detail'].default_value = 3.2, 8
        L(geo.outputs['Position'], ns.inputs['Vector'])
        ad.operation = 'MULTIPLY_ADD'
        L(ns.outputs[0], ad.inputs[0])
        ad.inputs[1].default_value = .7
        L(fac, ad.inputs[2])
        rg.interpolation_type = 'SMOOTHSTEP'
        rg.inputs[1].default_value, rg.inputs[2].default_value = .35 + sharp[0], .35 + sharp[1]
        L(ad.outputs[0], rg.inputs[0])
        mx.data_type = 'RGBA'
        L(rg.outputs[0], mx.inputs['Factor'])
        L(under, mx.inputs['A'])
        L(mul.outputs['Result'], mx.inputs['B'])
        return mx.outputs['Result']
    # far fields: each its own green or gold
    v, r = N('ShaderNodeTexVoronoi'), N('ShaderNodeValToRGB')
    v.inputs['Scale'].default_value = .019
    L(geo.outputs['Position'], v.inputs['Vector'])
    s2 = N('ShaderNodeSeparateColor')
    L(v.outputs['Color'], s2.inputs[0])
    L(s2.outputs['Red'], r.inputs[0])
    e = r.color_ramp.elements
    e[0].color, e[1].color = (.060, .098, .022, 1), (.250, .200, .060, 1)
    for p, col in ((.35, (.092, .130, .030, 1)), (.6, (.070, .115, .030, 1)), (.8, (.150, .160, .045, 1))):
        e.new(p).color = col
    f = N('ShaderNodeMix')
    f.data_type = 'RGBA'
    L(sep.outputs['Blue'], f.inputs['Factor'])
    L(c, f.inputs['A'])
    L(r.outputs[0], f.inputs['B'])
    c = over(f.outputs['Result'], 'gravel_ground_01', 1.9, 1.05, (1.05, .98, .84), sep.outputs['Red'])
    c = over(c, 'gravel_floor_02', .8, .52, (1.0, .86, .62), sep.outputs['Green'])
    L(c, bsdf.inputs['Base Color'])
    return m


# ---- plants ---------------------------------------------------------------------------------

def cards(name, P, N_, size, mat, shade, seed=0, long=1.0):
    """Leaves or petals as small folded lozenges at the points P, facing roughly along N_."""
    g = np.random.default_rng(seed)
    n = len(P)
    N_ = N_ + g.normal(0, .45, (n, 3))
    N_ /= np.linalg.norm(N_, axis=1)[:, None] + 1e-9
    T = np.cross(N_, g.normal(0, 1, (n, 3)))
    T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9
    B = np.cross(N_, T)
    s = np.broadcast_to(size, (n,)) * g.uniform(.7, 1.25, n)
    s = s[:, None]
    # two halves folded along the midrib, widest near the stalk, the tip curling down
    a, b = P - T * s * long * .5, P + T * s * long * .5 - N_ * s * .14
    m1, m2 = P - T * s * long * .16, P + T * s * long * .20
    v = np.concatenate([np.stack([a, m1 + sd * B * s * .32 + N_ * s * .10, m2 + sd * B * s * .27 + N_ * s * .07, b], 1)[:, ::sd] for sd in (1, -1)])
    o = quads(name, v.reshape(-1, 3), np.arange(8 * n).reshape(-1, 4), mat, None, np.tile(np.repeat(shade, 4), 2)[:, None], smooth=False)
    me = o.data
    bpy.data.objects.remove(o)
    return me


def tree(name, wood, green, seed, H=9.0, weep=0.0, leaves=95000, size=.10):
    """A broad old tree: branches that fork, each carrying clouds of leaves. With `weep`, a willow."""
    g = np.random.default_rng(seed)
    V, F, base, tips = [], [], 0, []

    def grow(p, d, length, r, depth):
        nonlocal base
        n = 6
        pts, dirs = [p], [d]
        for _ in range(n):
            d = d + g.normal(0, .10, 3) + np.array([0, 0, .05 if depth < 3 else (-.01 - .10 * weep)])
            d = d / np.linalg.norm(d)
            pts.append(pts[-1] + d * length / n)
            dirs.append(d)
        pts = np.array(pts)
        k = 14 if depth == 0 else 7 if depth < 3 else 4
        u = np.cross(dirs[0], [.3, .5, .81])
        u /= np.linalg.norm(u)
        w = np.cross(dirs[0], u)
        th = np.linspace(0, 2 * math.pi, k + 1)
        rr = np.linspace(r, r * .66, n + 1)
        if depth == 0:
            rr = rr * (1 + .9 * np.exp(-np.arange(n + 1) * 1.2))
        ring = pts[:, None] + rr[:, None, None] * (np.cos(th)[None, :, None] * u + np.sin(th)[None, :, None] * w) * (1 + .10 * noise(th * 1.9, th * 0 + depth, seed, 12))[None, :, None]
        V.append(ring.reshape(-1, 3))
        F.append(grid_faces(n + 1, k + 1) + base)
        base += (n + 1) * (k + 1)
        if depth >= 3:
            tips.extend(pts[2:])
        if depth < 5:
            for i in range(3 if depth < 4 else 2):
                q = pts[-1] if i == 0 else pts[g.integers(3, n + 1)]
                e = dirs[-1] + g.normal(0, .60 if depth else .85, 3)
                if depth < 3:
                    e[2] = abs(e[2]) * .6 + .18
                e = e / np.linalg.norm(e)
                grow(q, e, length * g.uniform(.66, .88), r * (.62 if i else .7), depth + 1)
    grow(np.zeros(3), np.array([0, 0, 1.0]), H * .26, H * .036, 0)
    tips = np.array(tips)
    if weep:   # long hanging strands
        c = tips[g.integers(len(tips), size=leaves // 60)]
        drop = np.clip(c[:, 2] - g.uniform(1.9, 3.6, len(c)), .4, None) * g.uniform(.35, 1, len(c))
        t = np.linspace(0, 1, 60)[None]
        P = c[:, None] - np.stack([0 * t, 0 * t, t], -1) * drop[:, None, None] + (g.normal(0, .25, (len(c), 1, 3)) * [1, 1, 0]) * t[..., None] ** 2
        P = P.reshape(-1, 3) + g.normal(0, .025, (len(c) * 60, 3))
        N_ = np.tile([0, 0, .1], (len(P), 1)) + g.normal(0, .5, P.shape)
        lf = cards(name + 'l', P, N_, size, green, g.random(len(P)), seed, long=2.0)
    else:
        P = tips[g.integers(len(tips), size=leaves)] + g.normal(0, .34, (leaves, 3)) * [1, 1, .8]
        lf = cards(name + 'l', P, np.tile([0, 0, 1.0], (leaves, 1)), size, green, g.random(leaves), seed)
    wo = quads(name + 'w', np.concatenate(V), np.concatenate(F), wood)
    wm = wo.data
    bpy.data.objects.remove(wo)
    return [wm, lf]


def plants():
    """Meshes for the borders, by name."""
    out, g = {}, np.random.default_rng(4)
    green = leaf('stemgreen', (.060, .115, .030), through=.35)
    grey = leaf('greygreen', (.115, .150, .085), through=.3)

    def colour(n, c):
        return leaf(n, c, through=.4, vary=.25)

    def both(name, *ms):
        obs = [link(bpy.data.objects.new('t', m)) for m in ms]
        bpy.ops.object.select_all(action='DESELECT')
        for o in obs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = obs[0]
        bpy.ops.object.join()
        o = bpy.context.view_layer.objects.active
        me = o.data
        bpy.data.objects.remove(o)
        out.setdefault(name, []).append(me)

    def stems(tops, foot, mat, w=.0025):
        s = np.array([w, 0, 0])
        o = quads('st', np.stack([foot - s, foot + s, tops + s, tops - s], 1).reshape(-1, 3), np.arange(4 * len(tops)).reshape(-1, 4), mat, None, np.full((4 * len(tops), 1), .4), False)
        me = o.data
        bpy.data.objects.remove(o)
        return me
    for k in range(3):   # lavender: a grey mound under purple spikes
        n = 210
        a, r = g.uniform(0, 6.283, n), np.sqrt(g.random(n))
        d = np.stack([np.cos(a) * r * .75, np.sin(a) * r * .75, 0 * a + 1], -1)
        top = d * g.uniform(.42, .60, n)[:, None]
        t = g.random((n, 16)) * .20 + .82
        P = (top[:, None] * t[..., None]).reshape(-1, 3) + g.normal(0, .006, (n * 16, 3))
        Q = (d[:, None] * (g.random((n, 14)) * .30)[..., None]).reshape(-1, 3) + g.normal(0, .03, (n * 14, 3)) + [0, 0, .04]
        both('lavender', cards('lv', P, g.normal(0, 1, P.shape), .017, colour('lavender', (.21, .12, .40)), g.random(len(P)), k), stems(top, top * .05, grey), cards('lg', Q, Q + [0, 0, .1], .05, grey, g.random(len(Q)), k, 2.6))
    for k, c in enumerate(((.55, .13, .26), (.72, .55, .60), (.38, .10, .42))):   # foxgloves and hollyhocks: tall spires of bells
        n = 7
        foot = np.stack([g.normal(0, .12, n), g.normal(0, .12, n), 0 * np.arange(n)], -1)
        top = foot + np.stack([g.normal(0, .06, n), g.normal(0, .06, n), g.uniform(.95, 1.6, n)], -1)
        t = np.linspace(.42, 1, 34)
        ang = g.uniform(0, 6.283, (n, 34))
        rad = .05 * (1.15 - t) / .7 + .006
        P = (foot[:, None] + (top - foot)[:, None] * t[None, :, None] + np.stack([np.cos(ang) * rad, np.sin(ang) * rad, 0 * ang], -1))
        O = np.stack([np.cos(ang), np.sin(ang), 0 * ang - .4], -1).reshape(-1, 3)
        sz = np.tile(.060 * (1.25 - t), n)
        P = P.reshape(-1, 3)
        petals = [cards(f'fx{j}', P + O * .01 * j, O, sz, colour(f'bell{k}', c), g.random(len(P)), j) for j in range(3)]
        m = 60
        lf = foot[g.integers(n, size=m)] + np.stack([g.normal(0, .12, m), g.normal(0, .12, m), g.uniform(.03, .45, m)], -1)
        both('spire', *petals, stems(top, foot, green, .005), cards('fl', lf, np.tile([0, 0, 1.0], (m, 1)), .15, green, g.random(m), k, 1.5))
    for k, (c, sz) in enumerate((((.80, .78, .72), .032), ((.75, .52, .10), .028), ((.70, .22, .32), .04))):   # daisies, buttercups, cranesbill
        n = 90
        a, r = g.uniform(0, 6.283, n), np.sqrt(g.random(n)) * .30
        foot = np.stack([np.cos(a) * r * .6, np.sin(a) * r * .6, 0 * a], -1)
        top = np.stack([np.cos(a) * r, np.sin(a) * r, g.uniform(.20, .42, n)], -1)
        P = np.repeat(top, 5, 0)
        th = np.tile(np.arange(5) * 1.2566, n)
        P = P + np.stack([np.cos(th), np.sin(th), 0 * th], -1) * sz * .4
        m = 420
        a2, r2 = g.uniform(0, 6.283, m), np.sqrt(g.random(m)) * .33
        Q = np.stack([np.cos(a2) * r2, np.sin(a2) * r2, g.uniform(.02, .26, m)], -1)
        both('daisy', cards('dp', P, np.tile([0, 0, 2.0], (len(P), 1)), sz, colour(f'petal{k}', c), g.random(len(P)), k, 1.3), stems(top, foot, green, .0015), cards('dl', Q, np.tile([0, 0, 1.0], (m, 1)), .055, green, g.random(m), k, 1.6))
    for k in range(2):   # clipped box
        n = 5200
        d = g.normal(0, 1, (n, 3))
        d /= np.linalg.norm(d, axis=1)[:, None]
        P = d * (.40 + .018 * g.normal(0, 1, n))[:, None] + [0, 0, .38]
        both('box', cards('bx', P, d, .030, leaf('boxleaf', (.034, .072, .018), through=.25), g.random(n), k, 1.2))
    for k, c in enumerate(((.74, .30, .36), (.80, .70, .55))):   # rose bushes
        n = 1500
        d = g.normal(0, 1, (n, 3))
        d /= np.linalg.norm(d, axis=1)[:, None]
        P = d * (np.array([.42, .42, .40]) * (g.random(n) ** .35)[:, None]) + [0, 0, .55]
        q = d[:55] * [.46, .46, .44] + [0, 0, .57]
        both('rosebush', cards('rl', P, d + [0, 0, .5], .06, green, g.random(n), k, 1.5), roses(q, d[:55], colour(f'rose{k}', c), .065, k))
    n = 2300   # a square metre of lawn
    foot = np.stack([g.uniform(-.55, .55, n), g.uniform(-.55, .55, n), 0 * np.arange(n)], -1)
    for k in range(3):
        hi = g.uniform(.03, .085, n)
        mid = foot + np.stack([g.normal(0, .012, n), g.normal(0, .012, n), hi * .6], -1)
        top = mid + np.stack([g.normal(0, .025, n), g.normal(0, .025, n), hi * .4], -1)
        a = g.uniform(0, 6.283, n)
        s = np.stack([np.cos(a), np.sin(a), 0 * a], -1) * .0022
        v = np.concatenate([np.stack([foot - s, foot + s, mid + s * .8, mid - s * .8], 1).reshape(-1, 3), np.stack([mid - s * .8, mid + s * .8, top + s * .1, top - s * .1], 1).reshape(-1, 3)])
        sh = g.random(n)
        o = quads('lawn', v, np.arange(len(v)).reshape(-1, 4), leaf('blade', (.105, .190, .040), through=.4, vary=.3), None, np.concatenate([np.repeat(sh, 4)] * 2)[:, None], False)
        out.setdefault('lawn', []).append(o.data)
        bpy.data.objects.remove(o)
        foot = foot[g.permutation(n)] * [1, -1, 1]
    # reeds at the water
    n = 60
    for k in range(2):
        a, r = g.uniform(0, 6.283, n), np.sqrt(g.random(n)) * .16
        foot = np.stack([np.cos(a) * r, np.sin(a) * r, 0 * a - .1], -1)
        d = np.stack([np.cos(a) * .35, np.sin(a) * .35, 0 * a + 1], -1)
        P = np.concatenate([foot + d * (.12 + .16 * j) + [0, 0, -.03 * j * j] for j in range(4)])
        o = []
        hi = g.uniform(.45, .95, n)[:, None]
        s = np.stack([-np.sin(a), np.cos(a), 0 * a], -1) * .008
        rows = [foot + d * hi * t - [0, 0, 1] * (hi * .35 * t ** 3) for t in (0, .35, .7, 1)]
        v = [np.stack([p - s * w0, p + s * w0, q + s * w1, q - s * w1], 1) for p, q, w0, w1 in zip(rows, rows[1:], (1, 1, .8), (1, .8, .1))]
        v = np.concatenate(v).reshape(-1, 3)
        o = quads('reed', v, np.arange(len(v)).reshape(-1, 4), leaf('reedleaf', (.070, .125, .030), through=.4), None, np.full((len(v), 1), .5) + g.normal(0, .2, (len(v), 1)), False)
        out.setdefault('reed', []).append(o.data)
        bpy.data.objects.remove(o)
    return out


def roses(P, N_, mat, size, seed=0):
    """Full old-fashioned blooms: petals cupped round each point."""
    g = np.random.default_rng(seed + 90)
    n, k = len(P), 16
    N_ = N_ / (np.linalg.norm(N_, axis=1)[:, None] + 1e-9)
    d = g.normal(0, 1, (n, k, 3))
    d /= np.linalg.norm(d, axis=2)[..., None]
    d = d + N_[:, None] * .9
    d /= np.linalg.norm(d, axis=2)[..., None]
    Q = (P[:, None] + d * size * .42 * g.uniform(.5, 1, (n, k, 1))).reshape(-1, 3)
    return cards('bloom', Q, d.reshape(-1, 3), size * .62, mat, g.random(n * k), seed, 1.0)


# ---- cottages ---------------------------------------------------------------------------------

class Mats:
    pass


def slates(name, corner, along_, up, length, rise, mat, seed, sag=.03, trim=None):
    """One slope of stone slates, big at the eaves and small at the ridge. `trim(u, v)` drops those outside a cut."""
    g = np.random.default_rng(seed)
    along_, up = np.asarray(along_, 'f8'), np.asarray(up, 'f8')
    nrm = np.cross(along_, up)
    V, S = [], []
    v = 0.0
    while v < rise:
        f = v / rise
        gauge = .29 - .15 * f
        u = -g.uniform(0, .25)
        while u < length:
            w = g.uniform(.17, .36) * (1.15 - .4 * f)
            a, b = max(u, -.02), min(u + w - .006, length + .02)
            u += w
            if b - a < .05 or (trim and not trim((a + b) / 2, v + gauge * .5)):
                continue
            h, th, lift = min(gauge * 1.75, rise - v + .03), g.uniform(.014, .026), g.uniform(.0, .010)
            s0 = v - g.uniform(0, .022)
            sink = -sag * math.sin(math.pi * np.clip((a + b) / 2 / length, 0, 1)) * math.sin(math.pi * min(1, f + .1))
            lo, hi = .020 + th + lift, .004
            q = []
            for uu, vv, zz in ((a, s0, lo - th), (b, s0, lo - th), (b, s0, lo), (a, s0, lo), (b, s0 + h, hi), (a, s0 + h, hi)):
                q.append(np.asarray(corner) + along_ * (uu + g.normal(0, .004)) + up * (vv + g.normal(0, .004)) + nrm * (zz + sink + .012))
            q = np.array(q)
            for idx in ((0, 1, 2, 3), (3, 2, 4, 5), (0, 3, 5, 5), (1, 4, 2, 2)):
                V.append(q[list(idx)])
            S.append(np.full(16, g.random()))
        v += gauge
    if not V:
        return None
    V = np.concatenate(V)
    return link(quads(name, V, np.arange(len(V)).reshape(-1, 4), mat, None, np.concatenate(S)[:, None], smooth=False))


def window(M, x, z, w, h, lights, y=0.0, hood=True, tight=False):
    """A stone-mullioned window in a wall that faces -y: lead lights in iron casements, set back in the stone."""
    obs = []
    t, d = .13, .16
    for lo, hi in (((x - w / 2 - t, y - .03, z - .02), (x - w / 2, y + d, z + h)), ((x + w / 2, y - .03, z - .02), (x + w / 2 + t, y + d, z + h)),
                   ((x - w / 2 - t, y - .03, z + h), (x + w / 2 + t, y + d, z + h + t)), ((x - w / 2 - t - .03, y - .07, z - t), (x + w / 2 + t + .03, y + d, z))):
        obs.append(box('dress', lo, hi, M.ashlar, .012))
    if hood:
        obs.append(box('hood', (x - w / 2 - t - .10, y - .10, z + h + t + .03), (x + w / 2 + t + .10, y + .02, z + h + t + .10), M.ashlar, .02))
        for s in (-1, 1):
            cx = x + s * (w / 2 + t + .06)
            obs.append(box('drop', (cx - .04, y - .09, z + h + t - .13), (cx + .04, y + .02, z + h + t + .06), M.ashlar, .015))
    lw = w / lights
    for i in range(1, lights):
        cx = x - w / 2 + i * lw
        obs.append(box('mullion', (cx - .05, y - .005, z), (cx + .05, y + d, z + h), M.ashlar, .02))
    for i in range(lights):
        a = x - w / 2 + i * lw + (.05 if i else 0)
        b = x - w / 2 + (i + 1) * lw - (.05 if i < lights - 1 else 0)
        yy = y + .10
        for lo, hi in (((a, yy, z), (a + .032, yy + .03, z + h)), ((b - .032, yy, z), (b, yy + .03, z + h)), ((a, yy, z), (b, yy + .03, z + .032)), ((a, yy, z + h - .032), (b, yy + .03, z + h))):
            obs.append(box('casement', lo, hi, M.paint, .004))
        nx, nz = max(2, round((b - a) / .15)), max(3, round(h / .20))
        for j in range(1, nx):
            cx = a + (b - a) * j / nx
            obs.append(box('bar', (cx - .007, yy + .004, z), (cx + .007, yy + .022, z + h), M.paint))
        for j in range(1, nz):
            cz = z + h * j / nz
            obs.append(box('bar', (a, yy + .004, cz - .007), (b, yy + .022, cz + .007), M.paint))
        obs.append(mesh('pane', [(a, yy + .012, z), (b, yy + .012, z), (b, yy + .012, z + h), (a, yy + .012, z + h)], [(0, 1, 2, 3)], M.glass))
    # the room behind: dark by day, lamplit when it is dull; curtains drawn back
    a, b, yy = x - w / 2, x + w / 2, y + d
    m, lo_, hi_, back = (.05, .05, .05, .42) if tight else (.4, .5, .3, .9)   # a gable leaves little room behind its window
    a_, b_, z0_, z1_ = a - m, b + m, z - lo_, z + h + hi_
    room = mesh('room', [(xx, yy + dy, zz) for dy in (back, 0) for xx, zz in ((a_, z0_), (b_, z0_), (b_, z1_), (a_, z1_))],
                [(3, 2, 1, 0), (0, 4, 7, 3), (2, 6, 5, 1), (4, 0, 1, 5), (3, 7, 6, 2)], M.room)
    dy = yy + back - .04
    glow = mesh('glow', [(a_, dy, z0_), (b_, dy, z0_), (b_, dy, z1_), (a_, dy, z1_)], [(3, 2, 1, 0)], M.glow)
    glow['lamp'] = True
    obs += [room, glow]
    for s, c in ((1, a), (-1, b)):
        n = 26
        V = [(c + s * (w * .20 * i / n), yy + .10 + .022 * math.sin(i * 1.9), zz) for zz in (z - .04, z + h + .04) for i in range(n + 1)]
        obs.append(mesh('curtain', V, grid_faces(2, n + 1).tolist(), M.cloth, True))
    return obs


def climber(M, spots, holes, seed, bloom, y=0.0, blooms=130, leaves=4200):
    """A rose trained up a wall. `spots` are (x, z, radius) clouds of growth; `holes` are windows and doors it is kept clear of."""
    g = np.random.default_rng(seed)

    def spread(n):
        out = []
        weight = np.array([s[2] for s in spots]) ** 2
        k = g.choice(len(spots), n * 3, p=weight / weight.sum())
        c = np.array(spots)[k]
        a, r = g.uniform(0, 6.283, n * 3), np.sqrt(g.random(n * 3)) * c[:, 2]
        x, z = c[:, 0] + np.cos(a) * r, c[:, 1] + np.sin(a) * r
        ok = z > .05
        for hx0, hx1, hz0, hz1 in holes:
            ok &= ~((x > hx0 - .04) & (x < hx1 + .04) & (z > hz0 - .04) & (z < hz1 + .04))
        return x[ok][:n], z[ok][:n]
    x, z = spread(leaves)
    puff = .20 * (.5 + .5 * noise(x * 2.1, z * 2.1, seed))
    P = np.stack([x, y - .03 - puff * g.random(len(x)), z], -1)
    a = put(cards('climb', P, np.tile([0, -1.0, .5], (len(P), 1)), .068, M.rosegreen, g.random(len(P)), seed, 1.5), (0, 0, 0))
    x, z = spread(blooms)
    P = np.stack([x, y - .10 - .20 * (.5 + .5 * noise(x * 2.1, z * 2.1, seed)), z], -1)
    b = put(roses(P, np.tile([0, -1.0, .3], (len(P), 1)), bloom, .085, seed), (0, 0, 0))
    obs = [a, b]
    for x0, z0, r in spots[:3]:   # old stems
        n = 14
        xs = x0 + .10 * np.sin(np.linspace(0, 5, n) + x0)
        obs.append(mesh('stem', [(xx + dx, y - .035 - .02 * (dx == 0), zz) for xx, zz in zip(xs, np.linspace(-.05, z0, n)) for dx in (-.018, 0, .018)], grid_faces(n, 3).tolist(), M.wood, True))
    return obs


def cottage(M, x, y, turn, seed, W=9.0, D=5.6, eave=2.9, pitch=52, bays=(-2.6, 2.4), door=0.0, doorcol=None, rose=None, chimneys=(-1, 1), z=None):
    """One cottage, its front toward -y before turning. Bays are the gabled windows that rise through the eaves."""
    g = np.random.default_rng(seed)
    before = set(bpy.data.objects)
    tan = math.tan(math.radians(pitch))
    ridge = eave + D / 2 * tan
    slope = D / 2 / math.cos(math.radians(pitch))
    up = np.array([0, math.cos(math.radians(pitch)), math.sin(math.radians(pitch))])
    hw = W / 2

    # the front, with openings
    holes = [(door - .48, door + .48, -.2, 2.02)] if door is not None else []
    wins = []
    low = [b for b in bays] + ([] if len(bays) > 1 else [-bays[0]])
    for b in low:
        if door is None or abs(b - door) > 1.35:
            wins.append((b, .78, 1.35, 1.08, 3))
    for a, b_, z0, h, _ in [(w[0] - w[2] / 2, w[0] + w[2] / 2, w[1], w[3], 0) for w in wins]:
        holes.append((a, b_, z0, z0 + h))
    gab = [(b, 1.12, eave - .28, .95, 2) for b in bays]
    gw, gh = 1.25, 1.25 * tan * .98     # half width and height of a gablet
    for b, w, z0, h, _ in gab:
        holes.append((b - w / 2, b + w / 2, z0, z0 + h))
    xs = sorted({-hw, hw} | {v for h in holes for v in h[:2]} | {b + s * gw for b in bays for s in (-1, 1)})
    zs = sorted({-.6, eave} | {v for h in holes for v in h[2:] if v < eave})
    faces, verts = [], []

    def quad(a, b, c, d):
        n = len(verts)
        verts.extend(((a, 0, c), (b, 0, c), (b, 0, d), (a, 0, d)))
        faces.append((n, n + 1, n + 2, n + 3))
    for a, b in zip(xs, xs[1:]):
        for c, d in zip(zs, zs[1:]):
            if not any(h[0] - 1e-6 <= a and b <= h[1] + 1e-6 and h[2] - 1e-6 <= c and d <= h[3] + 1e-6 for h in holes):
                quad(a, b, c, d)
    for b, w, z0, h, _ in gab:   # each gablet, round its window
        top = z0 + h
        n = len(verts)
        k = lambda zz: gw * (1 - (zz - eave) / gh)
        verts.extend(((b - gw, 0, eave), (b - w / 2, 0, eave), (b - w / 2, 0, top), (b - k(top), 0, top), (b + w / 2, 0, eave), (b + gw, 0, eave), (b + k(top), 0, top), (b + w / 2, 0, top), (b, 0, eave + gh)))
        faces += [(n, n + 1, n + 2, n + 3), (n + 4, n + 5, n + 6, n + 7), (n + 3, n + 6, n + 8)] if k(top) > w / 2 else [(n, n + 1, n + 2, n + 8), (n + 4, n + 5, n + 8, n + 7), (n + 2, n + 7, n + 8)]
    mesh('front', verts, faces, M.wall)
    mesh('walls', [(hw, D, -.6), (-hw, D, -.6), (-hw, D, eave), (hw, D, eave)], [(0, 1, 2, 3)], M.wall)
    ew, e0, e1 = .375, eave + .35, eave + 1.30   # a small light high in each end
    for s in (-1, 1):
        X = s * hw
        k = lambda zz: (D / 2) * (1 - (zz - eave) / (ridge - eave))
        P = [(-D / 2, -.6), (D / 2, -.6), (D / 2, eave), (k(e0), e0), (k(e1), e1), (0, ridge), (-k(e1), e1), (-k(e0), e0), (-D / 2, eave), (-ew, e0), (ew, e0), (ew, e1), (-ew, e1)]
        f = [(0, 1, 2, 8), (8, 2, 3, 10, 9, 7), (10, 3, 4, 11), (7, 9, 12, 6), (6, 12, 11, 4, 5)]
        mesh('gable', [(X, D / 2 + s * u, v) for u, v in P], f, M.wall)
    for s in (-1, 1):   # quoins
        zz, k = -.5, 0
        while zz < eave - .1:
            h = g.uniform(.24, .34)
            lx, ly = (.42, .24) if k % 2 else (.24, .42)
            a, b = sorted((s * (hw + .014), s * (hw - lx)))
            box('quoin', (a, -.014, zz), (b, ly, min(eave, zz + h - .008)), M.ashlar, .014)
            zz, k = zz + h, k + 1
    for w in wins:
        window(M, w[0], w[1], w[2], w[3], w[4])
    for b, w, z0, h, n in gab:
        window(M, b, z0, w, h, n, tight=True)
    for s in (-1, 1):   # a small light in each end
        w = window(M, 0, eave + .35, .75, .95, 2, tight=True)
        for o in w:
            o.matrix_world = mathutils.Matrix.Translation((s * hw, D / 2, 0)) @ mathutils.Matrix.Rotation(s * math.pi / 2, 4, 'Z') @ o.matrix_world

    # roof
    ov = .16
    v0 = -ov / math.cos(math.radians(pitch))

    def cut(u, v):   # where the gablets break through
        zz = eave + (v + v0) * up[2]
        xx = u - hw - .10
        return not any(abs(xx - b) < gw * (1 - (zz - eave) / gh) - .02 for b in bays)
    c0 = np.array([-hw - .10, 0, eave]) + up * v0
    slates('roof', c0, (1, 0, 0), up, W + .20, slope - v0, M.slate, seed, trim=cut)
    upb = up * [1, -1, 1]
    slates('roofb', np.array([hw + .10, D, eave]) + upb * v0, (-1, 0, 0), upb, W + .20, slope - v0, M.slate, seed + 1)
    mesh('under', [(-hw - .05, -.1, eave - .1 * tan), (hw + .05, -.1, eave - .1 * tan), (hw + .05, D / 2, ridge - .01), (-hw - .05, D / 2, ridge - .01), (hw + .05, D + .1, eave - .1 * tan), (-hw - .05, D + .1, eave - .1 * tan)], [(2, 3, 5, 4)], M.dark)
    for b in bays:
        run = gh / tan
        for s in (-1, 1):
            e = np.array([-s * gw, 0, gh])
            ln = np.linalg.norm(e)
            e /= ln

            def tri(u, v, s=s, ln=ln):
                yy = u if s < 0 else run + .1 - u
                return yy - .1 < run * (v / ln) + .12 or yy < .1 + run * v / ln + .1
            start = np.array([b + s * gw, -.10, eave]) - e * .10
            ax = (0, -1, 0) if s < 0 else (0, 1, 0)
            if s < 0:
                start = start + np.array([0, run + .1, 0])
                slates('gabroof', start, ax, e, run + .1, ln + .10, M.slate, seed + 5, 0, trim=lambda u, v, ln=ln: (run - u) < run * v / ln + .22)
            else:
                slates('gabroof', start, ax, e, run + .1, ln + .10, M.slate, seed + 6, 0, trim=lambda u, v, ln=ln: (u - .1) < run * v / ln + .22)
        n = int(run / .33)
        for i in range(n):
            box('ridge', (b - .10, -.12 + i * .34, eave + gh - .03), (b + .10, .20 + i * .34, eave + gh + .055), M.ashlar, .03)
    for i in range(int((W + .2) / .45)):
        a = -hw - .1 + i * .45
        box('ridge', (a, D / 2 - .13, ridge - .02), (a + .44, D / 2 + .13, ridge + .075 + g.normal(0, .006)), M.ashlar, .035)
    for s in chimneys:
        cx = s * (hw - .42)
        box('stack', (cx - .42, D / 2 - .36, ridge - .9), (cx + .42, D / 2 + .36, ridge + 1.0), M.wall, .02)
        box('cap', (cx - .50, D / 2 - .44, ridge + .92), (cx + .50, D / 2 + .44, ridge + 1.04), M.ashlar, .03)
        for dx in (-.2, .2):
            o = lathe('pot', [(.10, 0), (.13, .02), (.12, .10), (.10, .32), (.125, .36), (.125, .42), (.085, .42), (.08, .1)], M.pot, 20)
            o.location = (cx + dx, D / 2, ridge + 1.03)

    if door is not None:
        for lo, hi in (((door - .63, -.04, -.1), (door - .48, .2, 2.02)), ((door + .48, -.04, -.1), (door + .63, .2, 2.02)), ((door - .68, -.05, 2.02), (door + .68, .2, 2.24))):
            box('jamb', lo, hi, M.ashlar, .015)
        for i in range(6):
            box('plank', (door - .48 + i * .16 + .003, .11, .02), (door - .32 + i * .16 - .003, .15, 2.02), doorcol, .006)
        for zz in (.35, 1.6):
            box('strap', (door - .46, .10, zz), (door + .22, .112, zz + .045), M.iron, .003)
        box('latch', (door + .30, .085, 1.02), (door + .36, .112, 1.16), M.iron, .006)
        box('step', (door - .75, -.50, -.3), (door + .75, .15, .02), M.ashlar, .03)
        # a stone hood on brackets, or a lean-to porch of slates
        slates('hoodroof', (door - .85, -.72, 2.36), (1, 0, 0), np.array([0, .80, .60]), 1.7, .92, M.slate, seed + 9, 0)
        for s in (-1, 1):
            box('bracket', (door + s * .66 - .05, -.55, 2.22), (door + s * .66 + .05, .02, 2.33), M.wood, .01)
    if rose:
        climber(M, rose[0], [(a - .16, b + .16, c - .16, d + .14) for a, b, c, d in holes], seed, rose[1])
    lampbox = box('lantern', (door + .84, -.17, 1.72), (door + .96, -.05, 1.92), M.glow) if door is not None else None
    if lampbox:
        lampbox['lamp'] = True
        box('lanterntop', (door + .82, -.19, 1.92), (door + .98, -.03, 1.95), M.iron, .01)
        box('lanternarm', (door + .885, -.11, 1.95), (door + .915, .02, 1.98), M.iron)

    T = mathutils.Matrix.Translation((x, y, float(height(x, y)) if z is None else z)) @ mathutils.Matrix.Rotation(math.radians(-turn), 4, 'Z')
    bpy.context.view_layer.update()
    for o in set(bpy.data.objects) - before:
        o.matrix_world = T @ o.matrix_world
    return T


def stones(M, g, square=7):
    out = []
    for k in range(12):
        n = 5
        V, F = [], []
        for ax in range(3):
            for sd in (-1, 1):
                u = np.linspace(-1, 1, n)
                A, B = np.meshgrid(u, u)
                P = np.zeros((n * n, 3))
                P[:, ax], P[:, (ax + 1) % 3], P[:, (ax + 2) % 3] = sd, A.ravel(), B.ravel() * sd
                F.append(grid_faces(n, n) + len(V) * n * n)
                V.append(P)
        P = np.concatenate(V)
        P = P / (np.abs(P) ** square).sum(1)[:, None] ** (1 / square)
        P = P + .09 * np.stack([noise(P[:, 1] * 1.3 + i * 5 + k, P[:, 2] * 1.3 + P[:, 0], k * 3 + i) for i in range(3)], -1)
        me = quads('stone', P * .5, np.concatenate(F), M.rubble).data
        out.append(me)
    return out


def dry_wall(M, st, pts, g, h=.82, coping=True):
    pts = np.array(pts, 'f8')
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    total = seg.sum()

    def at(s):
        i = min(np.searchsorted(np.cumsum(seg), s), len(seg) - 1)
        f = (s - (np.cumsum(seg)[i] - seg[i])) / seg[i]
        p = pts[i] + (pts[i + 1] - pts[i]) * f
        d = (pts[i + 1] - pts[i]) / seg[i]
        return p, d, math.atan2(d[1], d[0])
    zz = -.08
    while zz < h:
        th = g.uniform(.055, .105)
        for side in (-1, 1):
            s = -g.uniform(0, .2)
            while s < total:
                w = g.uniform(.13, .36)
                p, d, a = at(np.clip(s + w / 2, 0, total))
                q = p + np.array([-d[1], d[0]]) * side * (.19 - .07 * zz / h + g.normal(0, .010))
                put(st[g.integers(12)], (q[0], q[1], float(height(*p)) + zz + th / 2), (g.normal(0, .04), g.normal(0, .04), a + g.normal(0, .06)), (w * 1.03, .24, th * 1.10))
                s += w
        zz += th
    if coping:
        s = 0
        while s < total:
            p, d, a = at(s)
            w = g.uniform(.05, .10)
            put(st[g.integers(12)], (p[0], p[1], float(height(*p)) + h + .10), (g.normal(0, .06), g.normal(.12, .08), a), (w * 1.1, .40, g.uniform(.22, .30)))
            s += w
    for i in range(len(pts) - 1):   # nothing shows through
        p, q = pts[i], pts[i + 1]
        d = (q - p) / seg[i]
        n = np.array([-d[1], d[0]]) * .12
        z0, z1 = float(height(*p)), float(height(*q))
        mesh('core', [(*(p - n), z0 - .2), (*(q - n), z1 - .2), (*(q - n), z1 + h), (*(p - n), z0 + h), (*(p + n), z0 - .2), (*(q + n), z1 - .2), (*(q + n), z1 + h), (*(p + n), z0 + h)], [(0, 1, 2, 3), (5, 4, 7, 6), (3, 2, 6, 7)], M.dark)


def bridge(M, y0=6.0, w=1.9):
    """A low footbridge of three flat arches."""
    c = float(stream(y0))
    n = 121
    x = np.linspace(-4.6, 4.6, n)
    top = .34 * np.cos(np.clip(x / 4.6, -1, 1) * math.pi / 2) ** .8 + .10
    bot = np.full(n, -1.6)
    for cx, half, crown in ((0, 1.15, .02), (-2.45, .85, -.10), (2.45, .85, -.10)):
        m = np.abs(x - cx) < half
        bot[m] = LEVEL - .1 + (crown - LEVEL + .1) * np.sqrt(1 - ((x[m] - cx) / half) ** 2)
    for s in (-1, 1):
        y = y0 + s * w / 2
        V = np.concatenate([np.stack([x + c, 0 * x + y, bot], -1), np.stack([x + c, 0 * x + y, top + .02], -1)])
        f = grid_faces(2, n)
        link(quads('spandrel', V, f if s < 0 else f[:, ::-1], M.wall, None, None, False))
        for i in range(24):   # parapet: big flat blocks on edge
            a = -4.5 + i * .375
            z = float(np.interp(a + .19, x, top))
            o = box('parapet', (-.185, -.13, -.05), (.185, .13, .30), M.ashlar, .03)
            o.location = (c + a + .19, y, z)
            o.rotation_euler = (0, -math.atan2(float(np.interp(a + .3, x, top) - np.interp(a + .08, x, top)), .22), 0)
    for zz, m, fl in ((bot, M.wall, True), (top, M.path, False)):
        V = np.concatenate([np.stack([x + c, 0 * x + y0 - w / 2, zz], -1), np.stack([x + c, 0 * x + y0 + w / 2, zz], -1)])
        f = grid_faces(2, n)
        link(quads('deck', V, f[:, ::-1] if fl else f, m, None, None, False))


def church(M, x, y, turn):
    before = set(bpy.data.objects)
    box('tower', (-2.6, -2.6, -1), (2.6, 2.6, 15), M.wall, .03)
    for zz in (5, 10, 14.6):
        box('string', (-2.72, -2.72, zz), (2.72, 2.72, zz + .22), M.ashlar, .04)
    for i in range(-3, 4):
        for a, b in (((i * .78 - .24, -2.66), (i * .78 + .24, -2.3)), ((i * .78 - .24, 2.3), (i * .78 + .24, 2.66)), ((-2.66, i * .78 - .24), (-2.3, i * .78 + .24)), ((2.3, i * .78 - .24), (2.66, i * .78 + .24))):
            box('merlon', (*a, 14.8), (*b, 15.7), M.ashlar, .03)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box('butt', (sx * 2.75 - .4, sy * 2.75 - .4, -1), (sx * 2.75 + .4, sy * 2.75 + .4, 12), M.ashlar, .04)
            o = lathe('pin', [(0, 1.7), (.05, 1.5), (.2, .5), (.24, 0)], M.ashlar, 4)
            o.location = (sx * 2.5, sy * 2.5, 15.6)
    for yy, r in ((-2.63, 0), (-2.63, 0)):
        for dx in (-.55, .55):
            mesh('louvre', [(dx - .36, yy, 11), (dx + .36, yy, 11), (dx + .36, yy, 13), (dx, yy, 13.7), (dx - .36, yy, 13)], [(0, 1, 2, 3, 4)], M.dark)
    box('nave', (-3.8, 2.6, -1), (3.8, 17, 5), M.wall)
    mesh('navegable', [(-3.8, 17, 5), (3.8, 17, 5), (0, 17, 8.2), (-3.8, 2.6, 5), (3.8, 2.6, 5), (0, 2.6, 8.2)], [(0, 1, 2), (4, 3, 5)], M.wall)
    for s in (-1, 1):
        slates('naveroof', (-3.95, 17.2, 4.9) if s < 0 else (3.95, 2.5, 4.9), (0, -1, 0) if s < 0 else (0, 1, 0), np.array([-s * .77, 0, .64]), 14.7, 5.1, M.slate, 77 + s)
    T = mathutils.Matrix.Translation((x, y, float(height(x, y)))) @ mathutils.Matrix.Rotation(math.radians(-turn), 4, 'Z')
    bpy.context.view_layer.update()
    for o in set(bpy.data.objects) - before:
        o.matrix_world = T @ o.matrix_world


# ---- the village --------------------------------------------------------------------------------

HOMES = [   # x, y, turn (the front looks toward the lane), seed and shape
    (9.0, -8.5, 90, dict(W=9.2, eave=2.7, bays=(-2.7, 2.6), door=.1, col='sage')),
    (9.7, 1.6, 88, dict(W=8.4, eave=3.15, bays=(-2.2,), door=1.0, col='blue')),
    (9.3, 11.9, 90, dict(W=10, bays=(-3.0, 0, 3.0), door=-1.5, col='cream', D=6.0, eave=3.2)),
    (10.2, 23.6, 91, dict(W=9.0, eave=2.75, pitch=54, bays=(-2.5, 2.5), door=0, col='green')),
    (10.4, 34.4, 84, dict(W=8.8, bays=(2.2,), door=-1.1, col='sage')),
    (-24.0, -12.0, -78, dict(W=10, bays=(-2.8, 2.8), door=0, col='blue')),
    (-26.5, 2.5, -90, dict(W=9.0, bays=(-2.4,), door=.9, col='green')),
    (-24.5, 17.0, -104, dict(W=10.5, bays=(-3.2, 0, 3.2), door=-1.6, col='cream', D=6.0, eave=3.2)),
    (-14.0, 37.0, -150, dict(W=9.0, bays=(-2.4, 2.4), door=0, col='sage')),
    (3.2, 51.0, 180, dict(W=9.6, bays=(-2.6, 2.6), door=0, col='blue')),
    (9.9, -20.3, 93, dict(W=8.8, eave=3.3, bays=(-2.4, 2.4), door=0, col='cream')),
    (4.0, -38.0, 4, dict(W=9.4, bays=(-2.6, 2.6), door=0, col='green')),
    (-15.0, -33.0, -25, dict(W=9.0, bays=(2.3,), door=-1, col='sage')),
]


def build():
    sc = reset(8)
    g = np.random.default_rng(8)
    M = Mats()
    M.wall = scanned('cotswold', 'white_sandstone_bricks_03', size=1.55, tint=(1.0, .86, .62), value=1.0, sat=1.25, bump=1.6)
    M.ashlar = scanned('ashlar', 'sandstone_blocks_04', size=1.7, tint=(1.0, .95, .82), value=.80, sat=.80, bump=1.0)
    M.rubble = scanned('rubble', 'worn_rock_natural_01', size=.9, tint=(1, .95, .84), value=.95, sat=.75, bump=1.3, vary=.28)
    M.path = scanned('deckpath', 'gravel_ground_01', size=1.6, tint=(1.05, .98, .84), bump=1.2)
    M.slate, M.glass = slate_stone(), glass()
    M.paint = plain('casement', (.62, .60, .52), .5)
    M.room = plain('room', (.10, .085, .07), .9)
    M.glow = plain('glow', (0, 0, 0), 1, emit=(1, .52, .20), strength=1.1)
    M.cloth = plain('curtain', (.55, .50, .42), .95)
    M.wood = scanned('oak', 'wood_planks_grey', size=1.2, value=.55, bump=.8)
    M.iron, M.dark, M.pot = plain('iron', (.02, .02, .022), .5, .6), plain('shade', (.03, .026, .02), 1), plain('pot', (.42, .20, .11), .85)
    M.rosegreen = leaf('rosegreen', (.050, .105, .028), through=.4)
    cols = dict(sage=(.27, .33, .25), blue=(.16, .24, .32), cream=(.62, .58, .46), green=(.05, .11, .07))
    paint = {k: plain('door' + k, v, .45) for k, v in cols.items()}
    pinks = [leaf('pink', (.78, .36, .40), through=.4, vary=.2), leaf('white', (.85, .78, .66), through=.4, vary=.1), leaf('blush', (.82, .55, .48), through=.4, vary=.18)]

    # -- ground
    n = 760
    t = np.linspace(-1, 1, n)
    a = np.sign(t) * (np.abs(t) * 24 + np.abs(t) ** 5 * 400)
    X, Y = np.meshgrid(a - 2, a + 3)
    Z = height(X, Y)
    road = step(1.75, 1.25, np.abs(X - lane(Y))) * step(120, 90, np.abs(Y))
    bed = step(2.3, 1.7, np.abs(X - stream(Y)))
    yard = step(7.6, 8.4, X) * step(24, 12, X) * step(48, 40, np.abs(Y)) * .0
    foot = step(1.0, .6, np.abs(Y - 6)) * step(-1.0, .5, X - stream(Y) - 3.6) * step(1.5, 0, X - lane(Y))
    d = np.hypot(X + 4, Y - 4)
    sh = np.stack([np.maximum(np.maximum(road, foot), yard), bed, step(70, 110, d)], -1).reshape(-1, 3)
    link(quads('ground', np.stack([X, Y, Z], -1).reshape(-1, 3), grid_faces(n, n), ground_material(), None, sh))
    ys = np.linspace(-110, 110, 221)
    c = stream(ys)
    V = np.concatenate([np.stack([c - 2.9, ys, 0 * ys + LEVEL], -1), np.stack([c + 2.9, ys, 0 * ys + LEVEL], -1)])
    link(quads('water', V, grid_faces(2, 221)[:, ::-1], water()))
    st = stones(M, g)
    for _ in range(3600):   # stones along both banks and on the bed
        y = g.uniform(-42, 42)
        e = g.random()
        off = g.choice([-1, 1]) * (2.18 + g.normal(0, .10)) if e < .72 else g.uniform(-1.7, 1.7)
        s = g.uniform(.12, .42) if e < .72 else g.uniform(.05, .2)
        x = float(stream(y)) + off
        z = g.uniform(LEVEL - .12, -.08) if e < .72 else float(height(x, y)) + .02
        put(st[g.integers(12)], (x, y, z), (g.normal(0, .2), g.normal(0, .2), g.uniform(0, 6.3)), (s, s * .8, s * .45))
    bridge(M)

    # -- homes
    pl = plants()
    for k, (x, y, turn, o) in enumerate(HOMES):
        o = dict(o)
        col, door = paint[o.pop('col')], o['door']
        near = math.hypot(x + 2, y - 4) < 25
        spots = [(door - .95, 1.6, .55), (door - .75, 2.45, .60), (door + .9, 1.3, .35), (door, 2.75, .55), (door + .8, 2.5, .5)]
        if k % 2:
            hw = o['W'] / 2
            spots += [(-hw + .5, 1.4, .8), (-hw + .7, 2.5, .8)]
        T = cottage(M, x, y, turn, 100 + 13 * k, doorcol=col, rose=(spots, pinks[k % 3]), **o)
        if near:   # a border along the front, and pots by the door
            hw = o['W'] / 2
            for _ in range(int(o['W'] * 11)):
                u, v = g.uniform(-hw, hw), -g.uniform(.25, 1.05)
                if abs(u - door) < .85:
                    continue
                kind = g.choice(['lavender', 'spire', 'daisy', 'rosebush'], p=[.32, .16, .40, .12] if v < -.55 else [.12, .42, .26, .20])
                p = T @ mathutils.Vector((u, v, 0))
                me = pl[kind][g.integers(len(pl[kind]))]
                put(me, (p.x, p.y, float(height(p.x, p.y)) - .02), (0, 0, g.uniform(0, 6.3)), g.uniform(.75, 1.15))
            for s in (-1, 1):
                p = T @ mathutils.Vector((door + s * .98, -.35, 0))
                put(pl['box'][0], (p.x, p.y, float(height(p.x, p.y)) + .22), (0, 0, 1), .72)
                q = lathe('tub', [(0, 0), (.17, 0), (.21, .28), (.23, .30), (.20, .30), (.18, .26), (0, .26)], M.pot, 26)
                q.location = (p.x, p.y, float(height(p.x, p.y)))
    church(M, -9, 74, -78)

    # -- garden walls, with gaps at the doors
    def front(y0, y1):
        ys = np.linspace(y0, y1, max(2, int((y1 - y0) / 1.5)))
        return [(float(lane(y)) + 2.45 + .5 * step(26, 60, y), y) for y in ys]
    for y0, y1 in ((-25, -21.2), (-19.8, -9.2), (-7.9, .2), (1.5, 11.6 + 1.2), (14.1, 22.6), (24.0, 34.7)):
        dry_wall(M, st, front(y0, y1), g)
    dry_wall(M, st, [(-19.5, -20), (-20.2, -8), (-20.8, 0)], g)
    dry_wall(M, st, [(-20.8, 2), (-20.4, 12), (-18.6, 24)], g)

    # -- trees
    oakbark = scanned('bark', 'jolcham_oak_bark_01', size=1.0, value=.8, bump=2)
    greens = leaf('oakleaf', (.090, .170, .038), through=.45, vary=.3)
    willow = leaf('willowleaf', (.135, .205, .060), through=.45, vary=.25)
    kinds = [tree(f'oak{i}', oakbark, greens, 20 + i, H=11) for i in range(3)]
    wil = tree('willow', oakbark, willow, 33, H=10.5, weep=1.0, leaves=170000, size=.055)

    def plant(k, x, y, s):
        r = g.uniform(0, 6.3)
        for me in k:
            put(me, (x, y, float(height(x, y)) - .05), (0, 0, r), s)
    plant(kinds[0], -13.2, -5.0, 1.0)
    plant(wil, -9.6, 14.5, 1.0)
    for x, y, s in ((-16, 24, 1.1), (18, -3, 1.1), (19.5, 18, 1.25), (17, 30, 1.0), (-30, -4, 1.2), (-33, 11, 1.3), (-28, 27, 1.1), (18, -15, 1.2), (-11.5, -24, 1.05), (-1.4, 40, .85), (12, 47, 1.2), (-4, 62, 1.0), (-22, 60, 1.2), (6, 66, 1.3), (-6, 84, 1.3), (-24, -26, 1.2), (20, 8, 1.35), (18.5, -10, 1.0), (21, 26, 1.2), (-31, 18, 1.3), (-29, -15, 1.2), (-17, 47, 1.1), (3, 76, 1.2), (-20, 70, 1.3), (12, -33, 1.2), (-4.5, -46, 1.3), (15, -44, 1.3)):
        plant(kinds[g.integers(3)], x, y, s)
    for _ in range(620):   # hedgerows and copses on the hills
        d, a = g.uniform(66, 330), g.uniform(0, 6.283)
        x, y = d * math.cos(a) - 4, d * math.sin(a) + 4
        cell = abs(noise(np.array(x / 46), np.array(y / 46), 17))
        if cell < .10 or g.random() < .06:
            plant(kinds[g.integers(3)], x, y, g.uniform(.35, .95))

    # -- lawn underfoot, reeds, wild flowers
    taken = [(x, y) for x, y, *_ in HOMES]

    def green(x, y):
        return abs(x - float(lane(y))) > 1.75 and abs(x - float(stream(y))) > 2.55 and abs(y - 6) + max(0, float(stream(y)) + 2 - x) > .8 and x < float(lane(y)) + 6.2 and x > -20 and (x < 8.0 if 0 < x and -26 < y < 38 else all(math.hypot(x - p, y - q) > 5 for p, q in taken))
    for _ in range(15000):
        d, a = 15 * g.random() ** .62, g.uniform(0, 6.283)
        s = SEATS[g.integers(len(SEATS))]
        x, y = s[0] + d * math.cos(a), s[1] + d * math.sin(a)
        if green(x, y):
            put(pl['lawn'][g.integers(3)], (x, y, float(height(x, y))), (0, 0, g.integers(4) * math.pi / 2), (g.uniform(.6, .8), g.uniform(.6, .8), g.uniform(.6, 1.25)))
    for _ in range(420):
        y = g.uniform(-34, 34)
        if abs(y - 6) < 2:
            continue
        x = float(stream(y)) + g.choice([-1, 1]) * g.uniform(1.95, 2.6)
        me = pl['reed'] if g.random() < .62 else pl['daisy']
        if noise(np.array(y / 3.1), np.array(x / 9), 21) > -.1 and all(math.hypot(x - s[0], y - s[1]) > 1.0 for s in SEATS):
            put(me[g.integers(len(me))], (x, y, max(LEVEL, float(height(x, y))) - .02), (0, 0, g.uniform(0, 6.3)), g.uniform(.6, 1.05))
    # a bench under the oak
    for lo, hi in [((-.8, -.2 + i * .13, .44), (.8, -.09 + i * .13, .47)) for i in range(4)] + [((-.8, .32, .56 + i * .13), (.8, .345, .66 + i * .13)) for i in range(3)] + [((s * .7 - .03, -.2, 0), (s * .7 + .03, .34, .44)) for s in (-1, 1)] + [((s * .7 - .03, .30, .4), (s * .7 + .03, .35, .95)) for s in (-1, 1)]:
        o = box('bench', lo, hi, M.wood, .008)
        o.rotation_euler, o.location = (0, 0, math.radians(-74)), (-11.05, -2.35, float(height(-11, -2.3)))
    return sc


def seat(x, y, turn, name, up=1.2):
    return (x, y, float(height(x, y)) + up, turn, name)


EXPOSURE = .5
BRIGHT = .50   # pale stone fills these views: expose for it
SUN = dict(turn=215, height=44)
SEATS = [
    seat(-10.6, -2.2, 66, 'On the green'),
    (float(stream(6)) + .3, 6.0, 1.75, 14, 'On the bridge'),
    seat(2.6, -13.5, 2, 'In the lane'),
    seat(7.0, 16.2, 168, 'In the cottage garden'),
    seat(-3.0, -9.5, 22, 'By the water', 1.05),
    seat(-8.6, 13.5, 118, 'Under the willow'),
]
