"""Pieces for places out of doors: fluted trunks, boughs of needles, ground, and scattering things over it."""
import math

import bpy
import numpy as np

from kit import ASSETS, _img, link, model


# ---- noise -------------------------------------------------------------------------------

def _hash(i, j, seed):
    n = (i.astype('i8') * 374761393 + j.astype('i8') * 668265263 + int(seed) * 1442695040888963407 % 2147483647) & 0x7fffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0x7fffffff
    return ((n ^ (n >> 16)) & 0xffff) / 65535.0 * 2 - 1


def noise(u, v, seed=0, wrap=None):
    """Smooth noise in -1..1. With `wrap`, u repeats after that many cells, to go round a trunk."""
    i, j = np.floor(u), np.floor(v)
    fu, fv = u - i, v - j
    fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
    i0, i1 = (i % wrap, (i + 1) % wrap) if wrap else (i, i + 1)
    a, b, c, d = _hash(i0, j, seed), _hash(i1, j, seed), _hash(i0, j + 1, seed), _hash(i1, j + 1, seed)
    return (a + (b - a) * fu) * (1 - fv) + (c + (d - c) * fu) * fv


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---- meshes ------------------------------------------------------------------------------

def quads(name, verts, faces, mat, uv=None, shade=None, smooth=True):
    """A mesh from arrays: verts (n, 3), faces (m, 4), and per vertex a uv and up to four numbers for the material to read."""
    me = bpy.data.meshes.new(name)
    faces = np.asarray(faces, 'i4').reshape(-1, 4)
    me.vertices.add(len(verts))
    me.vertices.foreach_set('co', np.asarray(verts, 'f4').ravel())
    me.loops.add(faces.size)
    me.loops.foreach_set('vertex_index', faces.ravel())
    me.polygons.add(len(faces))
    me.polygons.foreach_set('loop_start', np.arange(0, faces.size, 4, 'i4'))
    if uv is not None:
        me.uv_layers.new().data.foreach_set('uv', np.asarray(uv, 'f4')[faces.ravel()].ravel())
    if shade is not None:
        s = np.zeros((len(verts), 4), 'f4')
        s[:, :shade.shape[1]] = shade
        me.attributes.new('shade', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', s.ravel())
    me.update(calc_edges=True)
    me.polygons.foreach_set('use_smooth', np.full(len(faces), smooth))
    if mat:
        me.materials.append(mat)
    return bpy.data.objects.new(name, me)


def grid_faces(rows, cols):
    i = np.arange(rows - 1)[:, None] * cols + np.arange(cols - 1)[None]
    return np.stack([i, i + 1, i + cols + 1, i + cols], -1).reshape(-1, 4)


# ---- trunks ------------------------------------------------------------------------------

def trunk(name, R, H, mat, seed=0, detail=1.0, flare=.5, hollow=None, top=None, inside=None):
    """An old conifer: buttressed foot, long flutes, and deep furrowed bark that is really modeled. Foot at the origin.
    `hollow` is (degrees it opens toward, half its width in metres, its height): a burnt-out room inside the trunk."""
    top = top or H
    cols = max(24, int(2 * math.pi * R / .022 * detail))
    z = [-.6]
    while z[-1] < top:
        z.append(z[-1] + max(.03, min(1.2, (.035 + max(0, z[-1] - 5) * .012))) / detail)
    z = np.array(z)
    s = np.linspace(0, 1, cols)
    open_ = np.zeros_like(z)
    face = 0.0
    if hollow:
        face, half, high = math.radians(90 - hollow[0]), hollow[1], hollow[2]
        open_ = np.where(z < high, half / (R * (1 + flare * .75 * np.exp(-np.maximum(z, 0) / (.9 + .25 * R)))) * np.sqrt(np.clip(1 - np.clip(z / high, 0, 1) ** 2.2, 0, 1)) * (1 + .07 * noise(z * 1.1, z * 0, seed + 9)), 0)
    th = face + open_[:, None] + s[None] * (2 * math.pi - 2 * open_[:, None])
    Z = np.broadcast_to(z[:, None], th.shape)

    def radius(th):
        turn = th / (2 * math.pi)
        taper = (1 - .5 * np.clip(Z / H, 0, 1)) * np.sqrt(np.clip((H - Z) / (H * .22), 0.0004, 1))
        foot = np.exp(-np.maximum(Z, 0) / (.9 + .25 * R))
        n = 7 + seed % 3
        but = noise(turn * n, Z * .10 + seed, seed, n)
        but = 1 - np.abs(but) * 1.6
        r = R * taper * (1 + flare * foot * (.55 + .75 * but) + .045 * but * np.exp(-np.maximum(Z, 0) / 16))
        r += R * .03 * noise(turn * 5, Z * .35, seed + 1, 5)
        n = max(8, int(2 * math.pi * R / .125))
        warp = .9 * noise(turn * (n // 3), Z * .8, seed + 2, n // 3)
        f = np.abs(noise(turn * n + warp, Z * .55 + .5 * warp, seed + 3, n))
        furrow = step(.0, .42, f)       # 0 in the bottom of a furrow
        n2 = n * 3
        f2 = noise(turn * n2 + warp * 3, Z * 1.5, seed + 4, n2)
        n3 = n * 9
        f3 = noise(turn * n3 + warp * 9, Z * 3.2, seed + 5, n3)
        deep = min(.062, R * .06)
        r += (furrow - 1) * deep + f2 * deep * .26 + f3 * deep * .16
        return r, furrow * (.86 + .14 * f2), but
    r, furrow, but = radius(th)
    lean = np.stack([noise(z * .02, z * 0 + 3, seed + 6), noise(z * .02, z * 0 + 8, seed + 7)], -1) * np.clip(z / 30, 0, 1)[:, None] * .9
    x, y = r * np.cos(th) + lean[:, :1], r * np.sin(th) + lean[:, 1:]
    v = np.stack([x, y, Z], -1).reshape(-1, 3)
    uv = np.stack([th * R, Z], -1).reshape(-1, 2)
    patch = noise(th / (2 * math.pi) * 6, Z * .22, seed + 8, 6)
    shade = np.stack([furrow, patch * .5 + .5, np.full_like(r, (seed * .37) % 1), np.zeros_like(r)], -1).reshape(-1, 4)
    out = [link(quads(name, v, grid_faces(len(z), cols), mat, uv, shade))]
    if hollow:
        k = np.searchsorted(z, hollow[2] + 2.2)
        zi = Z[:k]
        dome = np.sqrt(np.clip(1 - np.clip((zi - 1.2) / (z[k - 1] - 1.2), 0, 1) ** 2, 0, 1))
        ri = (R * (.84 + .06 * noise(th[:k] * 2.2, zi * .5, seed + 11)) + (furrow[:k] - 1) * .03 + .05 * noise(th[:k] * 6, zi * 1.4, seed + 12)) * dome
        vi = np.stack([ri * np.cos(th[:k]), ri * np.sin(th[:k]), zi], -1).reshape(-1, 3)
        out.append(link(quads(name + '_in', vi, grid_faces(k, cols)[:, ::-1], inside, uv[:k * cols], shade[:k * cols])))
        m = np.searchsorted(z, hollow[2]) + 1
        for c in (0, cols - 1):  # the thickness of the wall, rounded and charred
            a, b = v.reshape(len(z), cols, 3)[:m, c], vi.reshape(k, cols, 3)[:m, c]
            t = np.linspace(0, 1, 9)[None, :, None]
            tang = np.stack([-np.sin(th[:m, c]), np.cos(th[:m, c]), th[:m, c] * 0], -1)[:, None] * (1 if c else -1)
            w = a[:, None] * (1 - t) + b[:, None] * t + tang * (.10 * np.sin(t * math.pi) * (1 + .5 * noise(z[:m] * 3, z[:m] * 0, seed + 13)[:, None, None])) * np.clip((hollow[2] - z[:m]) / .5, 0, 1)[:, None, None]
            sh = np.tile(np.array([.8, .5, .5, 0]), (m * 9, 1))
            out.append(link(quads(name + '_rim', w.reshape(-1, 3), grid_faces(m, 9), inside, w.reshape(-1, 3)[:, [1, 2]], sh)))
    return out


def bark(name, tint=(1.42, .90, .66), moss=.5, value=1.0, char=0.0, flat=False, tex='japanese_cedar_bark', repeat=(.62, 1.24), green=(.085, .108, .030)):
    """Fibrous cedar bark, colored by the shape under it: dark in the furrows, weathered on the ridges, mossy low down and on top."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes.new, nt.links.new
    bsdf = nt.nodes['Principled BSDF']
    uv = N('ShaderNodeTexCoord')
    mp = N('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1 / repeat[0], 1 / repeat[1], 1)
    L(uv.outputs['UV'], mp.inputs['Vector'])
    d = f'{ASSETS}/tex/{tex}/'
    col, nor = _img(nt, d + 'diff.jpg'), _img(nt, d + 'disp.jpg', True)
    for n in (col, nor):
        L(mp.outputs[0], n.inputs[0])
    at = N('ShaderNodeAttribute')
    at.attribute_name = 'shade'
    sep = N('ShaderNodeSeparateColor')
    L(at.outputs['Color'], sep.inputs[0])

    def mixer(kind, fac, a, b):
        x = N('ShaderNodeMix')
        x.data_type, x.blend_type = 'RGBA', kind
        for s, val in (('Factor', fac), ('A', a), ('B', b)):
            if isinstance(val, (int, float)):
                x.inputs[s].default_value = val
            elif isinstance(val, tuple):
                x.inputs[s].default_value = (*val, 1)
            else:
                L(val, x.inputs[s])
        return x.outputs['Result']

    def ranged(src, a, b, c=0.0, d_=1.0):
        x = N('ShaderNodeMapRange')
        x.interpolation_type = 'SMOOTHSTEP'
        for i, val in enumerate((a, b, c, d_)):
            x.inputs[i + 1].default_value = val
        L(src, x.inputs[0])
        return x.outputs[0]

    def math_(op, a, b):
        x = N('ShaderNodeMath')
        x.operation = op
        for i, val in enumerate((a, b)):
            if isinstance(val, (int, float)):
                x.inputs[i].default_value = val
            else:
                L(val, x.inputs[i])
        return x.outputs[0]
    red = mixer('MULTIPLY', 1.0, col.outputs['Color'], tuple(t * 1.5 * value for t in tint))
    grey = mixer('MULTIPLY', 1.0, col.outputs['Color'], (1.75 * value, 1.42 * value, 1.2 * value))
    c = mixer('MIX', ranged(sep.outputs['Green'], .30, .72, .12, .85), red, grey)
    c = mixer('MULTIPLY', 1.0, c, mixer('MIX', ranged(sep.outputs['Red'], .0, .9), (.16, .11, .09), (1.12, 1.08, 1.05)))
    if char:
        c = mixer('MIX', char, c, (.013, .011, .010))
    if moss:
        geo = N('ShaderNodeNewGeometry')
        pos = N('ShaderNodeSeparateXYZ')
        L(geo.outputs['Position'], pos.inputs[0])
        nrm = N('ShaderNodeSeparateXYZ')
        L(geo.outputs['Normal'], nrm.inputs[0])
        tex = N('ShaderNodeTexNoise')
        tex.inputs['Scale'].default_value = 1.6
        tex.inputs['Detail'].default_value = 9
        tex.inputs['Roughness'].default_value = .68
        L(geo.outputs['Position'], tex.inputs['Vector'])
        if flat:   # lying down: moss lies on top
            where = math_('ADD', ranged(nrm.outputs['Z'], -.05, .70), ranged(pos.outputs['Z'], .1, 2.6, .20, 0))
        else:      # standing: low down, and up the damp north side
            side = math_('ADD', math_('MULTIPLY', nrm.outputs['Y'], -.55), math_('MULTIPLY', nrm.outputs['X'], -.35))
            where = math_('ADD', ranged(pos.outputs['Z'], .2, 5.5, .62, 0), math_('MULTIPLY', ranged(side, -.1, .7), ranged(pos.outputs['Z'], 3, 24, .42, 0)))
        amount = ranged(math_('ADD', tex.outputs[0], math_('MULTIPLY', where, moss)), .64, .96)
        fine = N('ShaderNodeTexNoise')
        fine.inputs['Scale'].default_value = 85
        fine.inputs['Detail'].default_value = 4
        L(geo.outputs['Position'], fine.inputs['Vector'])
        green = mixer('MIX', ranged(fine.outputs[0], .3, .7), tuple(c * .22 for c in green), green)
        c = mixer('MIX', math_('MULTIPLY', amount, ranged(sep.outputs['Red'], .1, .8, .55, 1)), c, green)
        clumps = N('ShaderNodeTexNoise')   # cushions of moss, light on top and brown where it is old
        clumps.inputs['Scale'].default_value, clumps.inputs['Detail'].default_value = 11, 6
        L(geo.outputs['Position'], clumps.inputs['Vector'])
        c = mixer('MULTIPLY', amount, c, mixer('MIX', ranged(clumps.outputs[0], .34, .66), (.50, .46, .42), (1.32, 1.22, 1.05)))
        soft = math_('ADD', fine.outputs[0], math_('MULTIPLY', clumps.outputs[0], 2.2))
        height = math_('ADD', nor.outputs['Color'], math_('MULTIPLY', math_('MULTIPLY', soft, amount), 1.4))
    else:
        height = nor.outputs['Color']
    L(c, bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = .88
    bsdf.inputs['Specular IOR Level'].default_value = .25
    b = N('ShaderNodeBump')
    b.inputs['Strength'].default_value = .9
    b.inputs['Distance'].default_value = .012
    L(height, b.inputs['Height'])
    L(b.outputs[0], bsdf.inputs['Normal'])
    return m


# ---- needles -----------------------------------------------------------------------------

def leaf(name, col, back=None, through=.45, vary=.35):
    """Thin living leaf: light comes through it. Each plant is a little different."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.remove(nt.nodes['Principled BSDF'])
    N, L = nt.nodes.new, nt.links.new
    info = N('ShaderNodeObjectInfo')
    at = N('ShaderNodeAttribute')
    at.attribute_name = 'shade'
    ramp = N('ShaderNodeMix')
    ramp.data_type = 'RGBA'
    ramp.inputs['A'].default_value = (*[c * (1 - vary) for c in col], 1)
    ramp.inputs['B'].default_value = (*[c * (1 + vary) * k for c, k in zip(col, (1.25, 1.0, .8))], 1)
    add = N('ShaderNodeMath')
    add.operation = 'MULTIPLY_ADD'
    add.inputs[1].default_value = .5
    L(info.outputs['Random'], add.inputs[0])
    sep = N('ShaderNodeSeparateColor')
    L(at.outputs['Color'], sep.inputs[0])
    half = N('ShaderNodeMath')
    half.operation = 'MULTIPLY'
    half.inputs[1].default_value = .5
    L(sep.outputs['Red'], half.inputs[0])
    L(half.outputs[0], add.inputs[2])
    L(add.outputs[0], ramp.inputs['Factor'])
    dif, tra, glo = N('ShaderNodeBsdfDiffuse'), N('ShaderNodeBsdfTranslucent'), N('ShaderNodeBsdfGlossy')
    warm = N('ShaderNodeMix')
    warm.data_type, warm.blend_type = 'RGBA', 'MULTIPLY'
    warm.inputs['Factor'].default_value = 1
    warm.inputs['B'].default_value = (1.5, 1.6, .55, 1)
    L(ramp.outputs['Result'], warm.inputs['A'])
    L(ramp.outputs['Result'], dif.inputs[0])
    L(warm.outputs['Result'], tra.inputs[0])
    glo.inputs['Roughness'].default_value = .42
    a, b = N('ShaderNodeMixShader'), N('ShaderNodeMixShader')
    a.inputs[0].default_value = through
    L(dif.outputs[0], a.inputs[1])
    L(tra.outputs[0], a.inputs[2])
    b.inputs[0].default_value = .035
    L(a.outputs[0], b.inputs[1])
    L(glo.outputs[0], b.inputs[2])
    L(b.outputs[0], nt.nodes['Material Output'].inputs[0])
    return m


def bough(name, mat, wood, seed, L_=3.0, fine=True, droop=.35, twig=1.0):
    """A flat spray of needles on side twigs, hanging a little, growing along +x from the origin."""
    g = np.random.default_rng(seed)
    pos, dirs, wide, size = [], [], [], []
    limb = []

    def curve(p, d, length, n, sag):
        pts = [p]
        for _ in range(n):
            d = d + np.array([0, 0, -sag / n]) + g.normal(0, .03, 3)
            d = d / np.linalg.norm(d)
            pts.append(pts[-1] + d * length / n)
        return np.array(pts)

    def at(pts, t):
        f = t * (len(pts) - 1)
        i = min(int(f), len(pts) - 2)
        return pts[i] + (pts[i + 1] - pts[i]) * (f - i), (pts[i + 1] - pts[i]) / np.linalg.norm(pts[i + 1] - pts[i])
    main = curve(np.zeros(3), np.array([1, 0, .22]), L_, 14, droop)
    limb.append((main, .012 * L_, .003))
    nl, nw, gap = (.017, .0028, .0042) if fine else (.05, .011, .017)
    count = int(L_ / .085)
    for k in range(count):
        t = .08 + .92 * (k + g.random()) / count
        p, d = at(main, t)
        for side in ((-1, 1) if fine else (1 if k % 2 else -1,)):
            out = np.array([-d[1], d[0], 0]) * side
            reach = twig * L_ * .36 * math.sin(math.pi * min(1, .12 + t * .86)) ** .7 * g.uniform(.6, 1.15)
            tw = curve(p, d * g.uniform(.55, .9) + out + [0, 0, g.normal(-.05, .12)], reach, 6, droop * 1.3)
            limb.append((tw, .004, .0012))
            spr = [(tw, .12, 1.0)]
            for j in range(int(reach / .055)):
                u = .1 + .88 * (j + g.random()) / max(1, int(reach / .055))
                q, e = at(tw, u)
                o2 = np.cross([0, 0, 1], e) * (1 if j % 2 else -1)
                spr.append((curve(q, e * .85 + o2 * .8 + [0, 0, g.normal(0, .1)], g.uniform(.07, .19) * (1.15 - .6 * u), 4, droop), 0, 1.0))
            for pts, t0, w in spr:
                ln = np.linalg.norm(np.diff(pts, axis=0), axis=1).sum()
                n = max(2, int(ln * (1 - t0) / gap))
                u = t0 + (1 - t0) * (np.arange(n) + .5) / n
                f = u * (len(pts) - 1)
                i = np.minimum(f.astype(int), len(pts) - 2)
                P = pts[i] + (pts[i + 1] - pts[i]) * (f - i)[:, None]
                D = pts[i + 1] - pts[i]
                D = D / np.linalg.norm(D, axis=1)[:, None]
                O = np.cross([0, 0, 1], D)
                O = O / np.linalg.norm(O, axis=1)[:, None]
                for sd in (-1, 1):
                    pos.append(P)
                    dirs.append(D * .62 + O * sd + g.normal(0, .10, P.shape))
                    wide.append(D)
                    size.append(nl * g.uniform(.75, 1.15, n) * (1 - .5 * u ** 4))
    P, D, W, S = map(np.concatenate, (pos, dirs, wide, size))
    D = D / np.linalg.norm(D, axis=1)[:, None]
    W = W * (nw / 2)
    tip = P + D * S[:, None]
    mid = P + D * S[:, None] * .5
    # a needle is a flat lozenge
    v = np.stack([P, mid + W, tip, mid - W], 1).reshape(-1, 3)
    f = np.arange(len(v)).reshape(-1, 4)
    sh = np.repeat(np.clip(np.linalg.norm(P, axis=1) / L_ * .6 + g.uniform(0, .4, len(P)), 0, 1), 4)[:, None]
    leaves = quads(name, v, f, mat, None, sh, smooth=False)
    me = leaves.data
    # the twigs, as thin square rods
    V, F = [v], [f]
    base = len(v)
    for pts, r0, r1 in limb:
        r = np.linspace(r0, r1, len(pts))[:, None, None]
        ring = np.array([[0, 1, 0], [0, 0, 1], [0, -1, 0], [0, 0, -1], [0, 1, 0]], 'f4')
        if abs(pts[-1][1] - pts[0][1]) > abs(pts[-1][0] - pts[0][0]):
            ring = ring[:, [1, 0, 2]]
        V.append((pts[:, None] + ring[None] * r).reshape(-1, 3))
        F.append(grid_faces(len(pts), 5) + base)
        base += len(V[-1])
    nv, nf = len(v), len(f)
    V, F = np.concatenate(V), np.concatenate(F)
    s2 = np.full((len(V), 1), .5)
    s2[:nv] = sh
    whole = quads(name, V, F, None, V[:, :2], s2, smooth=False)
    whole.data.materials.append(mat)
    whole.data.materials.append(wood)
    idx = np.zeros(len(F), 'i4')
    idx[nf:] = 1
    whole.data.polygons.foreach_set('material_index', idx)
    bpy.data.objects.remove(leaves)
    bpy.data.meshes.remove(me)
    return whole.data


def put(data, loc, rot=(0, 0, 0), scale=1.0, name='it'):
    o = link(bpy.data.objects.new(name, data))
    o.location, o.rotation_euler = loc, rot
    o.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale
    return o


def whole(name):
    """A scanned model as one or more meshes about its own foot, to be put down many times."""
    import mathutils
    parts = model(name, (0, 0, 0))
    bpy.context.view_layer.update()
    out = []
    for o in parts:
        me = o.data.copy()
        me.transform(o.matrix_world)
        out.append(me)
    root = parts[0].parent
    for o in parts + [root]:
        bpy.data.objects.remove(o)
    return out


def centred(me):
    """Moves a mesh so that it stands on the origin."""
    n = len(me.vertices)
    a = np.empty(n * 3, 'f4')
    me.vertices.foreach_get('co', a)
    a = a.reshape(-1, 3)
    a[:, :2] -= (a[:, :2].min(0) + a[:, :2].max(0)) / 2
    me.vertices.foreach_set('co', a.ravel())
    me.update()
    return me


def patch(name, meshes, count, radius, scale, seed=1, thick=1.0):
    """Many small plants joined into one round mat, thinner toward its edge, so that a few hundred mats cover a wood."""
    g = np.random.default_rng(seed)
    bpy.ops.object.select_all(action='DESELECT')
    obs = []
    for _ in range(count):
        r, t = radius * g.random() ** (.5 * thick), g.uniform(0, 2 * math.pi)
        s = g.uniform(*scale)
        o = put(meshes[g.integers(len(meshes))].copy(), (r * math.cos(t), r * math.sin(t), g.uniform(-.01, .01)), (g.normal(0, .15), g.normal(0, .15), g.uniform(0, 6.3)), s)
        o.select_set(True)
        obs.append(o)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    me = o.data
    me.name = name
    bpy.data.objects.remove(o)
    return me


def fern(name, mat, seed, fronds=17, length=.95):
    """A sword fern: arching fronds in a crown, each with some forty pairs of toothed leaflets."""
    g = np.random.default_rng(seed)
    V, S = [], []
    for k in range(fronds):
        a = k * 2.399 + g.normal(0, .2)
        inner = k / fronds                       # the young ones in the middle stand up
        ln = length * g.uniform(.75, 1.1) * (1 - .25 * inner)
        n = int(ln / .019)
        t = (np.arange(n) + .5) / n
        rise = math.radians(48 + 32 * inner + g.normal(0, 7))
        bend = rise - (1.35 - .35 * inner) * t ** 1.4 * g.uniform(.8, 1.25)
        dr, dz = np.cos(bend) * ln / n, np.sin(bend) * ln / n
        rr, zz = np.cumsum(dr), np.cumsum(dz)
        sway = np.cumsum(np.full(n, g.normal(0, .25) / n)) * t
        out = np.stack([np.cos(a + sway), np.sin(a + sway), 0 * t], -1)
        P = out * rr[:, None] + np.array([0, 0, 1]) * zz[:, None]
        D = out * np.cos(bend)[:, None] + np.array([0, 0, 1]) * np.sin(bend)[:, None]
        B = np.cross(D, np.array([0, 0, 1.0]))
        B /= np.linalg.norm(B, axis=1)[:, None]
        U = np.cross(B, D)
        half = .085 * ln / .95 * np.clip(np.sin(math.pi * np.clip(t * .93 + .09, 0, 1)) ** .55 * (1 - .55 * t), .02, 1) * step(.05, .22, t + .06)
        tone = np.full(n, g.uniform(0, 1))
        for sd in (-1, 1):
            tip = B * sd * .97 + D * .26 - U * (.18 + .22 * g.random(n))[:, None]
            w = .0068 * (half / .085 + .35)
            base = P + U * .001
            fold = U * .0016
            a0, a1 = base - D * w[:, None], base + D * (w * 1.25)[:, None]
            for u0, u1, w0, w1 in ((0, .34, 1, .92), (.34, .70, .92, .62), (.70, 1, .62, .04)):
                p0, p1 = base + tip * (half * u0)[:, None], base + tip * (half * u1)[:, None]
                dn0, dn1 = U * (half * .16 * u0 ** 2)[:, None], U * (half * .16 * u1 ** 2)[:, None]
                q = np.stack([p0 - D * (w * w0)[:, None] - dn0, p1 - D * (w * w1)[:, None] - dn1, p1 + D * (w * w1)[:, None] - dn1 + fold, p0 + D * (w * w0)[:, None] - dn0 + fold], 1)
                V.append(q.reshape(-1, 3))
                S.append(np.repeat(tone * .6 + .4 * g.random(n), 4))
        q = np.stack([P - B * .0022, P + B * .0022, P + D * ln / n * 1.05 + B * .0020, P + D * ln / n * 1.05 - B * .0020], 1)
        V.append(q.reshape(-1, 3))
        S.append(np.full(n * 4, 1.6))
    V = np.concatenate(V)
    o = quads(name, V, np.arange(len(V)).reshape(-1, 4), mat, None, np.concatenate(S)[:, None], smooth=False)
    me = o.data
    bpy.data.objects.remove(o)
    return me


def sorrel(name, mat, seed, count=260, radius=.6):
    """A mat of wood sorrel: three folded, heart-shaped leaflets on every stem."""
    g = np.random.default_rng(seed)
    rad = radius * np.sqrt(g.random(count))
    a = g.uniform(0, 6.283, count)
    foot = np.stack([rad * np.cos(a), rad * np.sin(a), 0 * a], -1)
    high = g.uniform(.05, .15, count) * (1.1 - .6 * rad / radius)
    top = foot + np.stack([g.normal(0, .02, count), g.normal(0, .02, count), high], -1)
    size = g.uniform(.021, .038, count)
    tilt = g.normal(0, .20, (count, 2))
    V, S = [], []
    spin = g.uniform(0, 6.283, count)
    tone = g.random(count)
    # half a heart, along x: root, shoulder, lobe, notch
    outline = np.array([[0, 0], [.50, .46], [.98, .50], [.84, 0]])
    outline2 = np.array([[.98, .50], [1.10, .30], [1.02, .08], [.84, 0]])
    for k in range(3):
        th = spin + k * 2.0944
        ex = np.stack([np.cos(th), np.sin(th), tilt[:, 0] - .16], -1)
        ey = np.stack([-np.sin(th), np.cos(th), tilt[:, 1]], -1)
        for sd in (-1, 1):
            for o in (outline, outline2):
                q = [top + ex * (size * px)[:, None] + ey * (size * py * sd)[:, None] - np.array([0, 0, 1]) * (size * py * .34)[:, None] for px, py in o]
                V.append(np.stack(q, 1).reshape(-1, 3))
                S.append(np.repeat(tone, 4))
    s = np.array([.0011, 0, 0])
    V.append(np.stack([foot - s, foot + s, top + s, top - s], 1).reshape(-1, 3))
    S.append(np.repeat(tone, 4))
    V = np.concatenate(V)
    o = quads(name, V, np.arange(len(V)).reshape(-1, 4), mat, None, np.concatenate(S)[:, None], smooth=False)
    me = o.data
    bpy.data.objects.remove(o)
    return me
