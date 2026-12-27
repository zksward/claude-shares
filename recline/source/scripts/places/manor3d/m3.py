"""The workshop for the live 3D manor: materials, placing, light and quick looks.

Every material is written down once, as pictures plus numbers, and used twice: Blender shows it while we model, and the
headset draws the very same pictures. So never build shader nodes by hand; use tile(), image(), solid() and scan().

Blender axes: metres, Z up, +Y from the door towards the fireplace, +X towards the tall windows.
"""
import math
import os
import random
import sys
import zlib

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import kit  # noqa: E402  (box, lathe, tube, sweep, mesh, drape, recentre, wicks, arch)

ASSETS = kit.ASSETS
OWN = os.environ.get('MANOR_ART', '/home/user/manor/art')  # pictures we make ourselves or fetch from Commons
W, F, B, H = 4.7, 5.6, -5.4, 5.0  # half width, fireplace wall, door wall, ceiling

MATS = {}     # name -> everything the headset needs to know
LIGHTS = []   # dict(p, w, c, r, group, size): group is 'fire', 'candle' or 'lamp'
FLAMES = []   # dict(p, s): candle flames to draw, s = 1 for an ordinary candle
EMPTY = Matrix.Identity(4)


def _new(name, **o):
    assert name not in MATS or MATS[name]['own'] == o, f'material {name} is defined twice, differently'
    if name in MATS:
        return bpy.data.materials[name]
    d = dict(a=None, n=None, r=None, arm=None, disp=None, uv='box', size=1.0, tint=(1, 1, 1), value=1.0, sat=1.0, rough=0.0, metal=0.0, bump=1.0,
             sheen=0.0, wax=0.0, emit=0.0, coat=0.0, grain=False, vary=0.0, kind='solid', own=dict(o))
    d.update(o)
    MATS[name] = d
    m = bpy.data.materials.new(name)
    assert m.name == name, f'{name} is taken'
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    uv = nt.nodes.new('ShaderNodeUVMap')
    uv.uv_map = 'uv'

    def tex(path, data):
        n = nt.nodes.new('ShaderNodeTexImage')
        n.image = bpy.data.images.load(path, check_existing=True)
        if data:
            n.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(uv.outputs[0], n.inputs[0])
        return n.outputs[0]

    def math_(op, a, v):
        n = nt.nodes.new('ShaderNodeMath')
        n.operation, n.use_clamp = op, True
        nt.links.new(a, n.inputs[0])
        n.inputs[1].default_value = v
        return n.outputs[0]
    tint = [c * d['value'] for c in d['tint']]
    if d['a']:
        hsv = nt.nodes.new('ShaderNodeHueSaturation')
        hsv.inputs['Saturation'].default_value = d['sat']
        nt.links.new(tex(d['a'], False), hsv.inputs['Color'])
        mix = nt.nodes.new('ShaderNodeMix')
        mix.data_type, mix.blend_type = 'RGBA', 'MULTIPLY'
        mix.inputs['Factor'].default_value = 1
        nt.links.new(hsv.outputs[0], mix.inputs['A'])
        mix.inputs['B'].default_value = (*tint, 1)
        col = mix.outputs['Result']
        nt.links.new(col, b.inputs['Base Color'])
    else:
        col = None
        b.inputs['Base Color'].default_value = (*tint, 1)
    if d['arm']:
        sep = nt.nodes.new('ShaderNodeSeparateColor')
        nt.links.new(tex(d['arm'], True), sep.inputs[0])
        nt.links.new(math_('ADD', sep.outputs[1], d['rough']), b.inputs['Roughness'])
        nt.links.new(sep.outputs[2], b.inputs['Metallic'])
    elif d['r']:
        nt.links.new(math_('ADD', tex(d['r'], True), d['rough']), b.inputs['Roughness'])
        b.inputs['Metallic'].default_value = d['metal']
    else:
        b.inputs['Roughness'].default_value, b.inputs['Metallic'].default_value = d['rough'], d['metal']
    if d['n']:
        nm = nt.nodes.new('ShaderNodeNormalMap')
        nm.uv_map = 'uv'
        nm.inputs['Strength'].default_value = d['bump']
        nt.links.new(tex(d['n'], True), nm.inputs['Color'])
        nt.links.new(nm.outputs[0], b.inputs['Normal'])
    b.inputs['Sheen Weight'].default_value = d['sheen']
    b.inputs['Coat Weight'].default_value = d['coat']
    b.inputs['Coat Roughness'].default_value = .12
    b.inputs['Subsurface Weight'].default_value = d['wax'] * .6
    if d['emit']:
        if col:
            nt.links.new(col, b.inputs['Emission Color'])
        else:
            b.inputs['Emission Color'].default_value = (*tint, 1)
        b.inputs['Emission Strength'].default_value = d['emit']
    if d['kind'] == 'glass':
        b.inputs['Transmission Weight'].default_value = 1
        b.inputs['IOR'].default_value = 1.5
    return m


def tile(name, tex, size=1.0, tint=(1, 1, 1), value=1.0, sat=1.0, rough=0.0, bump=1.0, grain=False, vary=0.0, **k):
    """A photo-scanned surface that repeats every `size` metres (a folder of ASSETS/tex, or a path to a folder holding
    diff/nor/rough .jpg or .png). It wraps itself round each object. `grain`: the picture's grain runs along the
    longest side of every piece. `vary`: how much separate pieces differ in brightness, and each starts elsewhere in the picture.
    `rough` is added to the scan's own roughness."""
    d = tex if os.path.isabs(tex) else f'{ASSETS}/tex/{tex}'
    f = {q: next((p for e in ('.jpg', '.png') if os.path.exists(p := f'{d}/{q}{e}')), None) for q in ('diff', 'nor', 'rough')}
    return _new(name, a=f['diff'], n=f['nor'], r=f['rough'], size=size, tint=tuple(tint), value=value, sat=sat, rough=rough, bump=bump, grain=grain, vary=vary, **k)


def image(name, path, nor=None, r=None, rough=.6, **k):
    """A picture laid on with the mesh's own UVs: a painting, a carpet, a clock face."""
    return _new(name, a=path, n=nor, r=r, rough=0 if r else rough, uv='uv', **k)


def solid(name, color, rough=.5, metal=0.0, **k):
    """Plain colour (linear, 0 to 1). Extras: sheen (velvet), wax (light soaks in), emit (glows), coat (varnish),
    kind='glass' for clear glass and crystal, which the headset draws with sparkle instead of see-through bending."""
    return _new(name, tint=tuple(color), rough=rough, metal=metal, **k)


_scans = {}


def scan(name, at, turn=0.0, scale=1.0, tris=None, only=None, **look):
    """Place a Poly Haven model (ASSETS/models) with its feet at `at`, facing `turn` degrees. `tris` caps its triangles, which
    you must set for anything above about 5000. `look` changes all its materials: tint, value, sat, rough, sheen, coat.
    Returns the mesh objects."""
    key = (name, tris, tuple(only) if only is not None else None, tuple(sorted(look.items())))
    if key not in _scans:
        before, mb = set(bpy.data.objects), set(bpy.data.materials)
        bpy.ops.import_scene.gltf(filepath=f'{ASSETS}/models/{name}/{name}.gltf')
        bpy.context.view_layer.update()
        new = [o for o in bpy.data.objects if o not in before]
        swap = {}
        for m in [m for m in bpy.data.materials if m not in mb]:
            base = m.name.split('.')[0]
            m.name = 'imported ' + base  # leave the plain name free for ours
            pics = {}
            for n in (m.node_tree.nodes if m.node_tree else []):
                if n.type == 'TEX_IMAGE' and n.image:
                    p = bpy.path.abspath(n.image.filepath)
                    low = os.path.basename(p).lower()
                    pics['a' if 'diff' in low or 'col' in low else 'n' if 'nor' in low else 'arm' if 'arm' in low else 'r' if 'rough' in low else 'x'] = p
            tag = base + ('' if not look else '_%04x' % (zlib.crc32(repr(sorted(look.items())).encode()) & 0xffff))
            if base.endswith('_flame'):
                swap[m] = None
            elif base.endswith('_glass'):
                swap[m] = solid('scanglass', (.9, .95, .92), .06, kind='glass')
            elif 'a' in pics:
                swap[m] = _new(tag, a=pics['a'], n=pics.get('n'), arm=pics.get('arm'), r=pics.get('r'), uv='uv', **({'rough': .0} | look) if pics.get('arm') or pics.get('r') else {'rough': .6} | look)
            else:
                b = m.node_tree.nodes.get('Principled BSDF')
                swap[m] = _new(tag, tint=tuple(b.inputs['Base Color'].default_value[:3]), rough=b.inputs['Roughness'].default_value, metal=b.inputs['Metallic'].default_value)
        parts = []
        meshes = [o for o in new if o.type == 'MESH']
        total = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for i, o in enumerate(meshes) if only is None or i in only)
        for i, o in enumerate(meshes):
            if only is not None and i not in only:
                continue
            me = o.data
            if me.uv_layers:
                me.uv_layers.active.name = 'uv'
            drop = [k for k, m in enumerate(me.materials) if swap.get(m, 1) is None]
            for k, m in enumerate(me.materials):
                me.materials[k] = swap.get(m) or next(x for x in swap.values() if x)
            if drop:
                import bmesh
                bm = bmesh.new()
                bm.from_mesh(me)
                bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in drop], context='FACES')
                bm.to_mesh(me)
                bm.free()
            if tris and total > tris:
                md = o.modifiers.new('d', 'DECIMATE')
                md.ratio = tris / total
                me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            me.name = o.name
            parts.append((o.name, me, o.matrix_world.copy()))
        for o in new:
            bpy.data.objects.remove(o)
        _scans[key] = parts
    root = kit.link(bpy.data.objects.new(name + '_at', None))
    root.rotation_euler, root.scale = (0, 0, math.radians(turn)), (scale,) * 3
    out = []
    for n, me, mw in _scans[key]:
        o = kit.link(bpy.data.objects.new(n, me), root)
        o.matrix_local = mw
        o['scan'] = True
        out.append(o)
    return kit.recentre(out, at)


def top_of(objs):
    bpy.context.view_layer.update()
    return max((o.matrix_world @ Vector(c)).z for o in objs for c in o.bound_box)


def group(objs, at=(0, 0, 0), turn=0.0, scale=1.0):
    """Build a piece round the origin, then stand it where it belongs."""
    root = kit.link(bpy.data.objects.new('group', None))
    for o in objs:
        top = o
        while top.parent and top.parent is not root:
            top = top.parent
        top.parent = root
    root.location, root.rotation_euler, root.scale = at, (0, 0, math.radians(turn)), (scale,) * 3
    bpy.context.view_layer.update()
    return root


def collect(fn, *a, **k):
    """Run fn and return the objects that it made: collect(chair) then group(..., at, turn)."""
    before = set(bpy.data.objects)
    lights, flames = len(LIGHTS), len(FLAMES)
    fn(*a, **k)
    objs = [o for o in bpy.data.objects if o not in before]
    return objs


def candle(p, power=2.6, size=1.0, flame=True):
    """A lit candle: p is the tip of the wax. Watts as Blender counts them. Call after the thing it stands on is in place."""
    p = Vector(p)
    if flame:
        FLAMES.append(dict(p=list(p), s=size))
    LIGHTS.append(dict(p=[p.x, p.y, p.z + .022 * size], w=power, c=[1, .44, .13], r=.012, group='candle'))


def lamp(p, power=8, color=(1, .52, .2), radius=.05):
    """A shaded lamp or lantern: light without a bare flame."""
    LIGHTS.append(dict(p=list(p), w=power, c=list(color), r=radius, group='candle'))


def torch(p, power=30, size=1.0):
    """A burning torch or cresset: p is where the flame begins."""
    p = Vector(p)
    FLAMES.append(dict(p=list(p), s=size, torch=True))
    LIGHTS.append(dict(p=[p.x, p.y, p.z + .13 * size], w=power, c=[1, .42, .12], r=.05 * size, group='candle'))


def wax(at, h, r=.011, mat=None, power=2.6, lean=0):
    """A candle standing at `at`, with its wick, lit."""
    mat = mat or solid('wax', (.80, .68, .48), .42, wax=1.0)
    rnd = random.Random(repr(at))
    prof = [(r * 1.02, 0), (r, .01), (r * .98, h * .96), (r * .90, h), (r * .55, h - .003), (.0001, h - .005)]
    kit.lathe('wax', prof, mat, 14).location = at
    for _ in range(rnd.randrange(1, 4)):  # it has run a little
        a, z = rnd.uniform(0, 6.28), h * rnd.uniform(.45, .85)
        kit.lathe('drip', [(.0001, -.004), (.0022, 0), (.0016, .01), (.0012, h - z), (.0001, h - z)], mat, 6).location = (at[0] + math.cos(a) * r, at[1] + math.sin(a) * r, at[2] + z)
    kit.lathe('wick', [(.0009, 0), (.0008, .009), (.0001, .010)], solid('wick', (.02, .015, .012), .9), 5).location = (at[0], at[1], at[2] + h - .005)
    candle((at[0], at[1], at[2] + h + .002), power)


def start(seed=5):
    kit.reset(seed)
    MATS.clear(); LIGHTS.clear(); FLAMES.clear(); _scans.clear()


def finish():
    """Turn every object into a plain mesh whose 'uv' layer holds exactly what the headset will use. Returns the objects."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    out, shared = [], {}
    for o in list(bpy.data.objects):
        if o.type not in ('MESH', 'CURVE') or o.get('done'):
            continue
        s = np.array(o.matrix_world.to_scale())
        k = zlib.crc32(o.name.encode())
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        if not len(me.polygons):
            continue
        me.name = o.name
        nl, npoly = len(me.loops), len(me.polygons)
        co = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3) * s
        vi = np.empty(nl, 'i4'); me.loops.foreach_get('vertex_index', vi)
        nor = np.empty(npoly * 3, 'f4'); me.polygons.foreach_get('normal', nor); nor = np.abs(nor.reshape(-1, 3) / np.maximum(s, 1e-6))
        ls = np.empty(npoly, 'i4'); me.polygons.foreach_get('loop_total', ls)
        mi = np.empty(npoly, 'i4'); me.polygons.foreach_get('material_index', mi)
        src = me.uv_layers.get('uv') or (me.uv_layers.active if me.uv_layers else None)
        uv = np.zeros((nl, 2), 'f4')
        if src:
            u = np.empty(nl * 2, 'f4'); src.data.foreach_get('uv', u); uv = u.reshape(-1, 2).copy()
        if o.get('top'): nor[:, 2] *= o['top']  # open ground keeps one way up, so that its picture has no seams
        ax = np.repeat(np.argmax(nor, 1), ls); lm = np.repeat(mi, ls); p = co[vi]
        ext = p.max(0) - p.min(0); long = int(np.argmax(ext))
        for j, m in enumerate(me.materials):
            d = MATS.get(m.name) if m else None
            assert d, f'{o.name} uses material {m and m.name}, which was not made with tile(), image(), solid() or scan()'
            if d['uv'] != 'box':
                continue
            q = lm == j
            for a in range(3):
                e = q & (ax == a); b, c = [x for x in range(3) if x != a]
                if d['grain'] and long == c:
                    b, c = c, b
                off = ((k * .137) % 1, (k * .311) % 1) if d['vary'] else (0, 0)
                uv[e, 0] = p[e, b] / d['size'] + off[0]; uv[e, 1] = p[e, c] / d['size'] + off[1]
        for l in list(me.uv_layers):
            me.uv_layers.remove(l)
        me.uv_layers.new(name='uv').data.foreach_set('uv', uv.ravel())
        mw = o.matrix_world.copy()
        q = bpy.data.objects.new(o.name, me)
        for key in o.keys():
            if isinstance(o[key], (int, float, str, bool)):
                q[key] = o[key]
        q['done'] = True
        q.color = o.color
        kit.link(q)
        q.matrix_world = mw
        out.append(q)
    for o in list(bpy.data.objects):
        if o.type in ('MESH', 'CURVE') and not o.get('done'):
            bpy.data.objects.remove(o)
    return out


def tris():
    """Triangles so far, by object name: check your part against its budget."""
    import collections
    c = collections.Counter()
    dg = bpy.context.evaluated_depsgraph_get()
    for o in bpy.data.objects:
        if o.type in ('MESH', 'CURVE'):
            e = o.evaluated_get(dg); m = e.to_mesh(); c[o.name.split('.')[0]] += sum(len(p.vertices) - 2 for p in m.polygons); e.to_mesh_clear()
    return sum(c.values()), c.most_common(12)


def look(path, eye, to, fov=60, size=(960, 640), samples=40, fill=0.0, exposure=0.0, stage=False):
    """A quick path-traced picture. `stage` adds a dark floor, wall and soft key light, for judging one piece by itself."""
    sc = bpy.context.scene
    if stage:
        kit.box('stagefloor', (-6, -6, -.05), (6, 6, -.001), solid('stage_f', (.06, .045, .035), .35))
        kit.box('stagewall', (-6, 3, 0), (6, 3.05, 5), solid('stage_w', (.05, .055, .05), .8))
        for p, w in (((-2.2, -2.6, 2.8), 130), ((2.6, -1.2, 1.6), 45)):
            LIGHTS.append(dict(p=list(p), w=w, c=[1, .62, .34], r=.3, group='stage'))
    finish()
    for l in LIGHTS:
        d = bpy.data.lights.new('l', 'POINT')
        d.energy, d.color, d.shadow_soft_size = l['w'], l['c'], l['r']
        o = kit.link(bpy.data.objects.new('l', d))
        o.location = l['p']
        o.visible_camera = False
    fl = bpy.data.materials.new('flamepreview')
    fl.use_nodes = True
    b = fl.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value, b.inputs['Emission Strength'].default_value = (1, .55, .18, 1), 14
    for f in FLAMES:
        o = kit.lathe('fl', [(.0001, 0), (.0058, .012), (.003, .03), (.0001, .043)], fl, 8)
        o.location, o.scale = f['p'], (f['s'] * (6 if f.get('torch') else 1),) * 3
        o.visible_shadow = o.visible_diffuse = False
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (.35, .45, .7, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = fill
    cam = kit.link(bpy.data.objects.new('cam', bpy.data.cameras.new('cam')))
    cam.data.angle, cam.data.clip_start = math.radians(fov), .02
    cam.location = eye
    cam.rotation_euler = (Vector(to) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = cam
    sc.render.engine = 'CYCLES'
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces, sc.cycles.sample_clamp_indirect = samples, True, 6, 4
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.view_settings.view_transform, sc.view_settings.exposure = 'AgX', exposure
    sc.render.image_settings.file_format = 'JPEG'
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
