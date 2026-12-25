"""Shared pieces for the path-traced reading places. Blender axes: +Y is where the reader faces, Z is up."""
import math
import os
import random

import bpy
from mathutils import Euler, Matrix, Vector

ASSETS = os.environ.get('PLACE_ASSETS', '/home/user/envwork/assets')


def reset(seed=5):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    random.seed(seed)
    return bpy.context.scene


# ---- materials ---------------------------------------------------------------------------

def _img(nt, path, data=False):
    n = nt.nodes.new('ShaderNodeTexImage')
    n.image = bpy.data.images.load(path, check_existing=True)
    if data:
        n.image.colorspace_settings.name = 'Non-Color'
    return n


def scanned(name, tex, size=1.0, tint=None, value=1.0, sat=1.0, rough=0.0, bump=1.0, rot=0.0, box=True, vary=0.0, coat=0.0, hue=0.5, grain=None):
    """A photo-scanned surface, box-projected in world metres. `size` is the width one repeat covers."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes['Principled BSDF']
    co = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1 / size,) * 3
    mp.inputs['Rotation'].default_value = (rot, rot, rot) if box else (0, 0, rot)
    src = co.outputs['Object' if box else 'UV']
    if grain:  # 'x' or 'y' is the way the wall faces: turns a horizontal grain upright
        sep = nt.nodes.new('ShaderNodeSeparateXYZ')
        com = nt.nodes.new('ShaderNodeCombineXYZ')
        nt.links.new(src, sep.inputs[0])
        for i, axis in enumerate({'y': 'ZYX', 'x': 'XZY'}[grain]):
            nt.links.new(sep.outputs[axis], com.inputs[i])
        src = com.outputs[0]
    nt.links.new(src, mp.inputs['Vector'])
    if vary:  # start each board at its own place in the scan
        oi = nt.nodes.new('ShaderNodeObjectInfo')
        off = nt.nodes.new('ShaderNodeVectorMath')
        off.operation = 'SCALE'
        off.inputs[0].default_value = (7.3, 11.9, 5.7)
        nt.links.new(oi.outputs['Random'], off.inputs['Scale'])
        nt.links.new(off.outputs[0], mp.inputs['Location'])
    d = f'{ASSETS}/tex/{tex}/'

    def img(kind, data):
        n = _img(nt, d + kind + '.jpg', data)
        if box:
            n.projection = 'BOX'
            n.projection_blend = 0.08
        nt.links.new(mp.outputs['Vector'], n.inputs['Vector'])
        return n
    col = img('diff', False).outputs['Color']
    hsv = nt.nodes.new('ShaderNodeHueSaturation')
    hsv.inputs['Saturation'].default_value = sat
    hsv.inputs['Value'].default_value = value
    hsv.inputs['Hue'].default_value = hue
    nt.links.new(col, hsv.inputs['Color'])
    col = hsv.outputs['Color']
    if vary:  # neighbouring boards are never quite the same
        oi = nt.nodes.new('ShaderNodeObjectInfo')
        mr = nt.nodes.new('ShaderNodeMapRange')
        mr.inputs['To Min'].default_value = value * (1 - vary)
        mr.inputs['To Max'].default_value = value * (1 + vary)
        nt.links.new(oi.outputs['Random'], mr.inputs['Value'])
        nt.links.new(mr.outputs['Result'], hsv.inputs['Value'])
    if tint:
        mix = nt.nodes.new('ShaderNodeMix')
        mix.data_type = 'RGBA'
        mix.blend_type = 'MULTIPLY'
        mix.inputs['Factor'].default_value = 1
        mix.inputs['B'].default_value = (*tint, 1)
        nt.links.new(col, mix.inputs['A'])
        col = mix.outputs['Result']
    nt.links.new(col, bsdf.inputs['Base Color'])
    if os.path.exists(d + 'rough.jpg'):
        r = img('rough', True)
        add = nt.nodes.new('ShaderNodeMath')
        add.use_clamp = True
        add.inputs[1].default_value = rough
        nt.links.new(r.outputs['Color'], add.inputs[0])
        nt.links.new(add.outputs[0], bsdf.inputs['Roughness'])
    height = img('disp', True) if os.path.exists(d + 'disp.jpg') else None
    if height and bump:
        b = nt.nodes.new('ShaderNodeBump')
        b.inputs['Strength'].default_value = min(1, bump)
        b.inputs['Distance'].default_value = 0.012 * size * bump
        nt.links.new(height.outputs['Color'], b.inputs['Height'])
        nt.links.new(b.outputs['Normal'], bsdf.inputs['Normal'])
    bsdf.inputs['Coat Weight'].default_value = coat
    bsdf.inputs['Coat Roughness'].default_value = 0.18
    return m


def plain(name, color, rough=0.5, metal=0.0, emit=None, strength=0.0, sheen=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Sheen Weight'].default_value = sheen
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = strength
    return m


# ---- geometry ----------------------------------------------------------------------------

def link(o, parent=None):
    bpy.context.scene.collection.objects.link(o)
    if parent:
        o.parent = parent
    return o


def mesh(name, verts, faces, mat, smooth=False, uvs=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    if uvs:
        layer = me.uv_layers.new()
        for poly in me.polygons:
            for li in poly.loop_indices:
                layer.data[li].uv = uvs[me.loops[li].vertex_index]
    me.update()
    if smooth:
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    if mat:
        me.materials.append(mat)
    return link(bpy.data.objects.new(name, me))


def box(name, lo, hi, mat, bevel=0.0):
    """An axis-aligned box from corner to corner."""
    c = [(a + b) / 2 for a, b in zip(lo, hi)]
    h = [abs(b - a) / 2 for a, b in zip(lo, hi)]
    v = [(x * h[0], y * h[1], z * h[2]) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    o = mesh(name, v, f, mat)
    o.location = c
    if bevel:
        b = o.modifiers.new('b', 'BEVEL')
        b.width = min(bevel, min(h) * 0.9)
        b.segments = 2
        b.limit_method = 'NONE'
    return o


def sweep(name, profile, path, mat, closed=False):
    """Run a moulding `profile` [(out, up)] along a floor-plan `path` [(x, y)] at z = 0, mitred at corners.
    'out' is to the left of the direction of travel."""
    pts = [Vector(p) for p in path]
    n = len(pts)
    verts, faces = [], []
    for i, p in enumerate(pts):
        a = (p - pts[i - 1]).normalized() if (i or closed) else (pts[1] - p).normalized()
        b = (pts[(i + 1) % n] - p).normalized() if (i < n - 1 or closed) else a
        na, nb = Vector((-a.y, a.x)), Vector((-b.y, b.x))
        m = (na + nb).normalized()
        m /= max(0.2, m.dot(na))
        verts += [(p.x + m.x * o, p.y + m.y * o, u) for o, u in profile]
    k = len(profile)
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        faces += [(i * k + q, j * k + q, j * k + q + 1, i * k + q + 1) for q in range(k - 1)]
    return mesh(name, verts, faces, mat)


def lathe(name, profile, mat, steps=40):
    v = [(r * math.cos(t * math.tau / steps), r * math.sin(t * math.tau / steps), z) for r, z in profile for t in range(steps)]
    f = [(i * steps + t, i * steps + (t + 1) % steps, (i + 1) * steps + (t + 1) % steps, (i + 1) * steps + t)
         for i in range(len(profile) - 1) for t in range(steps)]
    return mesh(name, v, f, mat, smooth=True)


_library = {}


def model(name, loc, turn=0.0, scale=1.0, only=None):
    """Place a photo-scanned model. Returns its mesh objects. `turn` is in degrees about Z."""
    if name not in _library:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=f'{ASSETS}/models/{name}/{name}.gltf')
        bpy.context.view_layer.update()
        parts = []
        for o in [o for o in bpy.data.objects if o not in before]:
            if o.type == 'MESH':
                parts.append((o.name, o.data, o.matrix_world.copy()))
        for o in [o for o in bpy.data.objects if o not in before]:
            bpy.data.objects.remove(o)
        for m in bpy.data.materials:  # painted flames and cloudy display glass: we make our own
            if m.name.endswith(('_flame', '_glass')) and not m.get('cleared'):
                m['cleared'] = True
                m.node_tree.nodes.clear()
                t = m.node_tree.nodes.new('ShaderNodeBsdfTransparent')
                m.node_tree.links.new(t.outputs[0], m.node_tree.nodes.new('ShaderNodeOutputMaterial').inputs[0])
        _library[name] = parts
    root = link(bpy.data.objects.new(name + '_at', None))
    root.location = loc
    root.rotation_euler = (0, 0, math.radians(turn))
    root.scale = (scale,) * 3
    out = []
    for i, (n, data, mw) in enumerate(_library[name]):
        if only is not None and i not in only:
            continue
        o = link(bpy.data.objects.new(n, data), root)
        o.matrix_local = mw
        out.append(o)
    return out


def drape(name, x0, x1, y, z0, z1, mat, folds=6, depth=0.085, seed=1):
    """A heavy hanging curtain: pinched pleats at the heading that open, wander and merge on the way down."""
    rnd = random.Random(seed)
    nx, nz = folds * 40, 110
    knots = [rnd.uniform(-0.30, 0.30) for _ in range(folds + 3)]
    fat = [rnd.uniform(0.55, 1.35) for _ in range(folds + 3)]
    slow = [rnd.uniform(0, math.tau) for _ in range(5)]

    def smooth(list_, k):
        c = max(0, min(len(list_) - 2, int(k)))
        f = k - c
        f = f * f * (3 - 2 * f)
        return list_[c] * (1 - f) + list_[c + 1] * f
    verts, faces, uvs = [], [], []
    H = z1 - z0
    for j in range(nz + 1):
        t = j / nz  # 0 at the hem, 1 at the pole
        down = 1 - t
        for i in range(nx + 1):
            s = i / nx
            k = s * folds
            wander = 0.10 * math.sin(2.3 * down + k * 1.3 + slow[0]) * down + 0.05 * math.sin(6.1 * down + k * 2.7 + slow[1]) * down
            a = math.tau * (k + smooth(knots, k + 1) * min(1, down * 2.2) + wander)
            amp = depth * smooth(fat, k + 1)
            wave = math.sin(a) + 0.42 * down * math.sin(a * 0.5 + slow[2]) + 0.16 * down * math.sin(a * 2.0 + slow[3] + 3 * down)
            # Pinch pleats: tight triple folds at the heading, released over the first 25 cm.
            head = max(0.0, 1 - down * H / 0.25)
            pinch = math.exp(-((k + 0.25) % 1 - 0.5) ** 2 * 60)
            d = amp * wave * (0.75 + 0.35 * down) * (1 - head) + head * depth * 0.55 * pinch * (1 + 0.5 * math.cos(((k + 0.25) % 1 - 0.5) * 60))
            break_ = 0.03 * max(0, 1 - t * 14) ** 2 * math.sin(a * 0.7 + slow[4])  # the hem breaks on the floor
            x = x0 + (x1 - x0) * s - 0.50 * d * math.cos(a) * (1 - head)
            verts.append((x, y - d * (1 if d > 0 else 0.7) - break_, z0 + H * t))
            uvs.append((s * folds * 0.30, t * H))
    w = nx + 1
    faces = [(j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i) for j in range(nz) for i in range(nx)]
    o = mesh(name, verts, faces, mat, smooth=True, uvs=uvs)
    m = o.modifiers.new('s', 'SOLIDIFY')
    m.thickness = 0.006
    return o


# ---- books -------------------------------------------------------------------------------

def book_materials(gold=True):
    """Leather and cloth whose colour comes from each book's own colour; page edges; gilt."""
    m = scanned('cover', 'brown_leather', 0.25, sat=0.0, value=2.2, rough=-0.12, bump=0.5)
    nt = m.node_tree
    oi = nt.nodes.new('ShaderNodeObjectInfo')
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.blend_type = 'MULTIPLY'
    mix.inputs['Factor'].default_value = 1
    b = nt.nodes['Principled BSDF']
    src = b.inputs['Base Color'].links[0].from_socket
    nt.links.new(src, mix.inputs['A'])
    nt.links.new(oi.outputs['Color'], mix.inputs['B'])
    nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
    pages = plain('pages', (0.62, 0.52, 0.36), 0.9)
    gilt = plain('gilt', (0.75, 0.50, 0.18), 0.32, 1.0)
    return m, pages, gilt


BOOK_TONES = [(.30, .07, .05), (.07, .13, .09), (.08, .09, .19), (.24, .13, .05), (.12, .06, .04), (.36, .24, .11), (.05, .05, .06), (.20, .04, .09), (.33, .30, .22), (.10, .16, .19)]


def make_book(t, h, d, mats, bands=4, rnd=random):
    """An upright book, spine towards -Y, standing on z = 0 with its left side at x = 0."""
    cover, pages, gilt = mats
    v, f, mi = [], [], []

    def quad_box(lo, hi, mat):
        b = len(v)
        v.extend((x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2]))
        f.extend(tuple(b + i for i in q) for q in [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        mi.extend([mat] * 6)

    def spine(z0, z1, out, mat):
        n = 8
        b = len(v)
        for z in (z0, z1):
            for i in range(n + 1):
                a = math.pi * i / n
                v.append((t / 2 - math.cos(a) * (t / 2 + out), 0.004 - math.sin(a) * (t * 0.22 + out), z))
        for i in range(n):
            f.append((b + i, b + i + 1, b + n + 2 + i, b + n + 1 + i))
            mi.append(mat)
        f.append(tuple(b + i for i in range(n, -1, -1)))
        f.append(tuple(b + n + 1 + i for i in range(n + 1)))
        mi.extend([mat, mat])
    c = 0.0028
    quad_box((0, 0.004, 0), (c, d, h), 0)
    quad_box((t - c, 0.004, 0), (t, d, h), 0)
    quad_box((c, 0.006, 0.004), (t - c, d - 0.005, h - 0.004), 1)
    spine(0, h, 0, 0)
    for k in range(bands):
        z = h * (0.14 + 0.72 * k / max(1, bands - 1))
        spine(z - 0.0028, z + 0.0028, 0.0022, 0)
        if rnd.random() < 0.75:
            spine(z + 0.0042, z + 0.0052, 0.0005, 2)
            spine(z - 0.0052, z - 0.0042, 0.0005, 2)
    if rnd.random() < 0.6 and bands > 2:  # a title label
        z = h * (0.14 + 0.72 * 1.5 / (bands - 1))
        spine(z - h * 0.055, z + h * 0.055, 0.0006, 2 if rnd.random() < 0.18 else 0)
        for q in (-0.02, 0.0, 0.02):
            spine(z + h * q - 0.0011, z + h * q + 0.0011, 0.0009, 2)
    me = bpy.data.meshes.new('book')
    me.from_pydata(v, [], f)
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set('material_index', mi)
    me.update()
    return me


def shelf_books(origin, turn, width, height, depth, mats, rnd, kinds=[]):
    """Fill one shelf. origin is its front left corner; books face -Y before `turn` (degrees)."""
    if not kinds:
        for _ in range(26):
            t = rnd.uniform(0.018, 0.055)
            h = rnd.uniform(0.19, 0.30)
            kinds.append((t, h, make_book(t, h, rnd.uniform(0.14, 0.2), mats, rnd.choice([0, 3, 4, 5, 5]), rnd)))
    fit = [k for k in kinds if k[1] < height - 0.025]
    base = Matrix.Translation(origin) @ Matrix.Rotation(math.radians(turn), 4, 'Z')
    x = 0.004
    run = 0
    tone = rnd.choice(BOOK_TONES)
    kind = None
    while x < width - 0.02:
        if run <= 0:  # sets of matching volumes, broken up by odd ones
            run = rnd.choice([1, 1, 1, 2, 3, 6])
            tone = rnd.choice(BOOK_TONES)
            kind = rnd.choice(fit)
            if rnd.random() < 0.05:
                x += rnd.uniform(0.03, 0.10)
        run -= 1
        t, h, me = kind
        if x + t > width:
            break
        o = link(bpy.data.objects.new('book', me))
        lean = rnd.uniform(-0.012, 0.012)
        o.matrix_world = base @ Matrix.Translation((x, 0.02 + rnd.uniform(0, 0.022), 0)) @ Euler((0, lean, 0)).to_matrix().to_4x4()
        k = rnd.uniform(0.75, 1.2)
        o.color = (*[c * k for c in tone], 1)
        x += t + rnd.uniform(0.0004, 0.002)


def flat_stack(loc, sizes, mats, rnd, turn=0):
    z = loc[2]
    for t, h, d in sizes:
        o = link(bpy.data.objects.new('stacked', make_book(t, h, d, mats, 4, rnd)))
        tone = rnd.choice(BOOK_TONES)
        o.color = (*tone, 1)
        m = Matrix.Translation((loc[0], loc[1], z)) @ Matrix.Rotation(math.radians(turn + rnd.uniform(-14, 14)), 4, 'Z')
        # Lie it on its back cover: thickness up, spine to the front.
        o.matrix_world = m @ Matrix(((0, 0, 1, -h / 2), (0, 1, 0, -d / 2), (-1, 0, 0, t), (0, 0, 0, 1)))
        z += t
    return z


# ---- light -------------------------------------------------------------------------------

def flame(loc, power=1.6, size=1.0, col=(1.0, 0.44, 0.13)):
    """A candle flame: a soft teardrop that the camera sees, and a small light that does the lighting."""
    prof = [(0.0001, 0), (0.0035, .003), (0.0058, .009), (0.0062, .015), (0.0050, .023), (0.0030, .031), (0.0012, .038), (0.0001, .043)]
    m = bpy.data.materials.get('flame')
    if not m:
        m = bpy.data.materials.new('flame')
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new('ShaderNodeOutputMaterial')
        em = nt.nodes.new('ShaderNodeEmission')
        tr = nt.nodes.new('ShaderNodeBsdfTransparent')
        mix = nt.nodes.new('ShaderNodeMixShader')
        co = nt.nodes.new('ShaderNodeTexCoord')
        sep = nt.nodes.new('ShaderNodeSeparateXYZ')
        ramp = nt.nodes.new('ShaderNodeValToRGB')
        e = ramp.color_ramp.elements
        e[0].position, e[0].color = 0.0, (0.10, 0.16, 0.5, 1)
        e[1].position, e[1].color = 1.0, (1, 0.36, 0.08, 1)
        for p, c in ((0.16, (0.7, 0.30, 0.10, 1)), (0.35, (1, 0.72, 0.34, 1)), (0.7, (1, 0.62, 0.22, 1))):
            q = e.new(p)
            q.color = c
        lw = nt.nodes.new('ShaderNodeLayerWeight')
        lw.inputs['Blend'].default_value = 0.35
        nt.links.new(co.outputs['Generated'], sep.inputs[0])
        nt.links.new(sep.outputs['Z'], ramp.inputs[0])
        nt.links.new(ramp.outputs['Color'], em.inputs['Color'])
        em.inputs['Strength'].default_value = 9
        nt.links.new(lw.outputs['Facing'], mix.inputs['Fac'])
        nt.links.new(em.outputs[0], mix.inputs[1])
        nt.links.new(tr.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs['Surface'])
    o = lathe('flame', [(r * size, z * size) for r, z in prof], m, 16)
    o.location = loc
    o.visible_diffuse = False
    o.visible_shadow = False
    l = bpy.data.lights.new('candle', 'POINT')
    l.energy = power
    l.color = col
    l.shadow_soft_size = 0.012 * size
    lo = link(bpy.data.objects.new('candle', l))
    lo.location = Vector(loc) + Vector((0, 0, 0.02 * size))
    lo.visible_camera = False
    lo['warm'] = True
    o['warm'] = True
    return lo


def wicks(objs, radius=0.03):
    """Tops of the candles in a placed model: the highest vertex of each cluster."""
    bpy.context.view_layer.update()
    tops = []
    for o in objs:
        flat = {i for i, m in enumerate(o.data.materials) if m and 'flame' in m.name}
        keep = {v for p in o.data.polygons if p.material_index not in flat for v in p.vertices}
        pts = sorted((o.matrix_world @ o.data.vertices[v].co for v in keep), key=lambda p: -p.z)
        zmax = pts[0].z
        for p in pts:
            if p.z < zmax - 0.10:
                break
            if all((p.xy - q.xy).length > radius for q in tops):
                tops.append(p.copy())
    return tops


# ---- gothic ------------------------------------------------------------------------------

def arch(half, spring, rise, n=14):
    """Points of a two-centred pointed arch from left springing to right, as (x, z)."""
    r = (half * half + rise * rise) / (2 * half)
    pts = []
    top = math.atan2(rise, r - half)
    for i in range(n + 1):
        t = top * i / n
        pts.append((-half + r - r * math.cos(t), spring + r * math.sin(t)))
    return pts + [(-x, z) for x, z in reversed(pts[:-1])]


def tube(name, lines, radius, mat, res=2, closed=False):
    """Mouldings along 3D polylines."""
    c = bpy.data.curves.new(name, 'CURVE')
    c.dimensions = '3D'
    c.bevel_depth, c.bevel_resolution = radius, res
    for pts in lines:
        s = c.splines.new('POLY')
        s.points.add(len(pts) - 1)
        for p, q in zip(s.points, pts):
            p.co = (*q, 1)
        s.use_cyclic_u = closed
    c.materials.append(mat)
    return link(bpy.data.objects.new(name, c))


def recentre(objs, at):
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    mid = Vector(((min(p.x for p in pts) + max(p.x for p in pts)) / 2, (min(p.y for p in pts) + max(p.y for p in pts)) / 2, min(p.z for p in pts)))
    objs[0].parent.location += Vector(at) - mid
    bpy.context.view_layer.update()
    return objs


def old_glass():
    """Clear leaded glass, every quarry a slightly different batch."""
    glass = bpy.data.materials.new('glass')
    glass.use_nodes = True
    nt = glass.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    mix = nt.nodes.new('ShaderNodeMixShader')
    mix.inputs[0].default_value = .07
    gl = nt.nodes.new('ShaderNodeBsdfGlossy')
    gl.inputs['Roughness'].default_value = .06
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    no = nt.nodes.new('ShaderNodeTexVoronoi')  # every quarry a slightly different glass
    no.inputs['Scale'].default_value = 9
    ramp = nt.nodes.new('ShaderNodeMix')
    ramp.data_type = 'RGBA'
    ramp.inputs['A'].default_value = (.50, .62, .60, 1)
    ramp.inputs['B'].default_value = (.92, .95, .86, 1)
    nt.links.new(no.outputs['Color'], ramp.inputs['Factor'])
    nt.links.new(ramp.outputs['Result'], tr.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(gl.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    return glass


def window_wall(m, place, u0, u1, zt, cx, half, sill, spring, rise, lights, deep=.55):
    """A wall panel from u0 to u1 with a traceried pointed window; `place(u, d, z)` maps wall space to the room,
    d measured outwards from the inner face."""
    a = arch(half, spring, rise)
    v, f = [], []

    def quad(*p):
        b = len(v)
        v.extend(place(*q) for q in p)
        f.append((b, b + 1, b + 2, b + 3))
    quad((u0, 0, 0), (cx - half, 0, 0), (cx - half, 0, zt), (u0, 0, zt))
    quad((cx + half, 0, 0), (u1, 0, 0), (u1, 0, zt), (cx + half, 0, zt))
    quad((cx - half, 0, 0), (cx + half, 0, 0), (cx + half, 0, sill), (cx - half, 0, sill))
    for (x, z), (x2, z2) in zip(a, a[1:]):
        quad((cx + x, 0, z), (cx + x2, 0, z2), (cx + x2, 0, zt), (cx + x, 0, zt))
    mesh('wall', v, f, m['stone'])
    v, f = [], []
    ring = [(-half, sill)] + a + [(half, sill)]
    for (x, z), (x2, z2) in zip(ring, ring[1:] + ring[:1]):  # splayed reveal
        quad((cx + x, 0, z), (cx + x2, 0, z2), (cx + x2 * .92, deep, z2 - (.0 if z2 > sill else -.10)), (cx + x * .92, deep, z - (.0 if z > sill else -.10)))
    mesh('reveal', v, f, m['dressed'])
    P = lambda u, z, d=deep - .1: tuple(place(cx + u, d, z))
    k = .93
    tube('hood', [[P(x * 1.03, z + .03, -.02) for x, z in ring]], .055, m['dressed'])
    lines = [[P(x * k, z) for x, z in ring]]
    lw = 2 * half * k / lights
    sub = spring - half * .10
    for i in range(1, lights):
        u = -half * k + i * lw
        lines.append([P(u, sill), P(u, sub)])
    heads = []
    for i in range(lights):
        c = -half * k + (i + .5) * lw
        heads.append([P(c + x, z) for x, z in arch(lw / 2, sub, lw * .72, 8)])
        # cusps
        for s in (-1, 1):
            heads.append([P(c + s * lw * .5, sub + lw * .10), P(c + s * lw * .30, sub + lw * .24), P(c + s * lw * .20, sub + lw * .42), P(c + s * lw * .27, sub + lw * .52)])
    # Panel tracery: the mullions carry on up into the head of the arch.
    def top(u):
        for (x, z), (x2, z2) in zip(a, a[1:]):
            if x * k <= u <= x2 * k:
                return z + (z2 - z) * (u / k - x) / max(1e-6, x2 - x)
        return spring
    for i in range(lights):
        c = -half * k + (i + .5) * lw
        if top(c) > sub + lw * .75 + .1:
            heads.append([P(c, sub + lw * .72), P(c, top(c))])
    for i in range(1, lights):
        u = -half * k + i * lw
        z = sub + lw * .72
        if top(u) > z + .25:
            q = lw * .23
            heads.append([P(u + q * math.sin(t * math.tau / 20) * (1 + .22 * math.cos(4 * t * math.tau / 20)), z + .02 + q * math.cos(t * math.tau / 20) * (1 + .22 * math.cos(4 * t * math.tau / 20))) for t in range(21)])
    tube('mullions', lines, .055, m['dressed'], 1)
    tube('tracery', heads, .034, m['dressed'], 1)
    g = [P(x * k, z) for x, z in ring]
    mesh('glass', g, [tuple(range(len(g)))], m['glass'])['pane'] = True
    came = []
    q = .15
    n = int((spring + rise - sill) / (q * 1.45)) + int(2 * half / q) + 2
    for sgn in (-1, 1):
        for i in range(-n, n):
            seg = []
            for t in range(61):
                u = -half * k + 2 * half * k * t / 60
                z = sill + (i * q + sgn * (u + half * k)) * 1.45
                if sill <= z <= top(u):
                    seg.append(P(u, z, deep - .103))
            if len(seg) > 1:
                came.append([seg[0], seg[-1]])
    tube('cames', came, .005, m['lead'], 0)
    bars = [[P(-half * k, z, deep - .13), P(half * k, z, deep - .13)] for z in [sill + .55 * j for j in range(1, int((sub - sill) / .55) + 1)]]
    tube('bars', bars, .008, m['iron'], 0)


def open_book(at, turn, paper, mats, rnd, tilt=0):
    """A book lying open: two curved blocks of pages with lines of writing, on a leather cover."""
    w, h = .19, .27
    m = bpy.data.materials.get('written')
    if not m:
        m = bpy.data.materials.new('written')
        m.use_nodes = True
        nt = m.node_tree
        b = nt.nodes['Principled BSDF']
        b.inputs['Roughness'].default_value = .85
        uv = nt.nodes.new('ShaderNodeTexCoord')
        im = nt.nodes.new('ShaderNodeTexImage')
        im.image = bpy.data.images.load(page_image())
        nt.links.new(uv.outputs['UV'], im.inputs[0])
        nt.links.new(im.outputs[0], b.inputs['Base Color'])
    v, f, uvs = [], [], []
    n = 14
    for s in (-1, 1):
        b0 = len(v)
        for i in range(n + 1):
            t = i / n
            z = .032 * (1 - t) ** .5 * min(1, t * 9 + .35) + .006
            for j in (0, 1):
                v.append((s * w * t, (j - .5) * h, z))
                uvs.append((.5 + s * .5 * t, j))
        f += [(b0 + 2 * i, b0 + 2 * i + 1, b0 + 2 * i + 3, b0 + 2 * i + 2) for i in range(n)]
    top = mesh('open', v, f, m, True, uvs)
    base = box('boards', (-w - .008, -h / 2 - .006, 0), (w + .008, h / 2 + .006, .005), mats[0], .001)
    base.color = (*rnd.choice(BOOK_TONES), 1)
    block = box('block', (-w, -h / 2 + .001, .005), (w, h / 2 - .001, .0075), paper)
    rot = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ Matrix.Rotation(math.radians(tilt), 4, 'X')
    for o in (top, base, block):
        o.matrix_world = rot @ Matrix.Translation(o.location)
    return top


def page_image():
    import os
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    path = os.environ.get('PLACE_TMP', '/tmp') + '/written.png'
    if os.path.exists(path):
        return path
    r = random.Random(2)
    im = Image.new('RGB', (1400, 1000), (178, 154, 112))
    d = ImageDraw.Draw(im)
    for side in (0, 1):
        x0 = 90 + side * 690
        for k in range(26):
            y = 90 + k * 32
            x = x0 + (70 if k in (0, 1, 2) and side == 0 else 0)
            end = x0 + 540 if k % 9 != 8 else x0 + r.randint(180, 420)
            while x < end:
                w = r.randint(14, 58)
                pts = [(x + i * 4, y + 9 * math.sin(i * 1.9 + r.random()) * (1.5 if r.random() < .12 else .6)) for i in range(w // 4 + 1)]
                d.line(pts, fill=(52, 34, 22), width=2)
                x += w + 12
        if side == 0:
            d.rectangle([x0, 74, x0 + 56, 160], fill=(120, 30, 22))
    g = np.random.default_rng(4)
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(.6))).astype('f4')
    stain = np.asarray(Image.fromarray((g.random((8, 11)) * 255).astype('u1')).resize((1400, 1000), Image.BICUBIC)).astype('f4')[..., None] / 255
    a *= .82 + .28 * stain
    a *= 1 - .45 * np.exp(-((np.arange(1400) - 700) / 45.) ** 2)[None, :, None]
    Image.fromarray(a.clip(0, 255).astype('u1')).save(path)
    return path
