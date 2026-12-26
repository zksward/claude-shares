"""Pictures of the knights to judge them by. python knights_look.py NAME ... (see VIEWS), or `sheet`."""
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

import place  # noqa: F401
import kit
import m3
import knights as kn

OUT = '/home/user/castle/out/knights/'
STRIDE = {'move': (0, 0, -.03), 'hips': (0, 0, -5), 'spine': (3, 0, 6), 'chest': (0, 0, 6), 'upleg_L': (30, 0, 4), 'lowleg_L': (-10, 0, 0), 'foot_L': (4, 0, 0), 'upleg_R': (-18, 0, 4), 'lowleg_R': (-22, 0, 0), 'foot_R': (0, 0, 0), 'toe_R': (22, 0, 0),
          'tasset_L': (30, 0, 0), 'uparm_L': (-22, 2, 0), 'lowarm_L': (16, 0, 0), 'pauldron_L': (-11, 1, 0), 'uparm_R': (20, -2, 0), 'lowarm_R': (35, 0, 0), 'pauldron_R': (10, -1, 0), 'plume': (-6, 0, 0), 'scabbard': (6, 0, 0), 'head': (-3, 0, -6)}
KNEE = {'spine': (-3, 0, 0), 'chest': (0, 0, -10), 'upleg_L': (35, 0, 0), 'lowleg_L': (-70, 0, 0), 'foot_L': (-8, 0, 0), 'tasset_L': (35, 0, 0), 'upleg_R': (-4, 0, 0), 'lowleg_R': (-4, 0, 0), 'uparm_R': (25, 0, 0), 'lowarm_R': (80, 0, 0), 'pauldron_R': (12, 0, 0), 'uparm_L': (10, 3, 0), 'lowarm_L': (80, 0, 0), 'pauldron_L': (5, 1, 0)}
BOW = {'hips': (-14, 0, 0), 'spine': (-12, 0, 0), 'chest': (-10, 0, 0), 'neck': (-10, 0, 0), 'head': (-10, 0, 0), 'upleg_L': (14, 0, 0), 'upleg_R': (14, 0, 0), 'uparm_L': (28, 2, 0), 'uparm_R': (28, -2, 0), 'lowarm_L': (30, 0, 0), 'lowarm_R': (40, 0, 0), 'pauldron_L': (14, 1, 0), 'pauldron_R': (14, -1, 0)}


def with_prop(p, k):
    """The halberd stays upright: carry it a bit higher or lower with the hand."""
    return dict(turns=p, free={'prop': (0, 0, 0)} if k == 0 else {})


def cull():
    """See what the headset sees: nothing from behind."""
    for m in bpy.data.materials:
        if m.name.startswith('knight_') and 'plume' not in m.name and m.node_tree and 'cull' not in m:
            m['cull'] = 1; nt = m.node_tree
            out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); src = out.inputs[0].links[0].from_socket
            mix, tr, ge, lp = (nt.nodes.new(t) for t in ('ShaderNodeMixShader', 'ShaderNodeBsdfTransparent', 'ShaderNodeNewGeometry', 'ShaderNodeLightPath'))
            mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'
            nt.links.new(ge.outputs['Backfacing'], mu.inputs[0]); mu.inputs[1].default_value = 1
            nt.links.new(mu.outputs[0], mix.inputs[0]); nt.links.new(src, mix.inputs[1]); nt.links.new(tr.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs[0])


def surroundings():
    """A dim hall for the steel to mirror: a fire, candles, cold windows, pale stone."""
    st = m3.solid('look_stone', (.42, .39, .35), .8); fl = m3.solid('look_floor', (.12, .085, .06), .5); dk = m3.solid('look_dark', (.05, .03, .02), .7)
    kit.box('lk', (-5, -6, -.05), (5, 6, -.0015), fl); kit.box('lk', (-5, -6, 5), (5, 6, 5.1), st)
    for x in (-5, 5):
        kit.box('lk', (x - .05, -6, 0), (x + .05, 6, 5), st)
        for y in (-4.5, -1.5, 1.5, 4.5):
            kit.box('lk', (x - .3, y - .25, 0), (x + .3, y + .25, 5), dk if y > 0 else st)
    for y in (-6, 6):
        kit.box('lk', (-5, y - .05, 0), (5, y + .05, 5), st)
    f = m3.solid('look_fire', (1, .36, .09), .9, emit=14); c = m3.solid('look_candle', (1, .68, .38), .9, emit=45); wi = m3.solid('look_window', (.25, .4, .8), .9, emit=.8)
    kit.box('lk', (-4.0, 4.6, .3), (-2.4, 4.7, 1.2), f)
    for x, y, z in ((3.2, 3.6, 2.2), (4.6, -1, 2.0), (-4.6, -2.2, 2.1), (-1.0, -5.6, 2.1), (2.2, -4.5, 1.6)):
        kit.box('lk', (x - .07, y - .07, z), (x + .07, y + .07, z + .24), c)
    for i in range(10):
        a = i * .628; kit.box('lk', (.6 * np.cos(a) - .02 + .3, .6 * np.sin(a) - .02 + 1.4, 3.2), (.6 * np.cos(a) + .02 + .3, .6 * np.sin(a) + .02 + 1.4, 3.3), c)
    for y in (-3, 0, 3):
        kit.box('lk', (4.9, y - .4, 1.4), (4.94, y + .4, 3.6), wi)
    m3.LIGHTS.append(dict(p=[-2.6, 3.9, 1.3], w=170, c=[1, .62, .36], r=.35, group='s')); m3.LIGHTS.append(dict(p=[2.6, 2.6, 2.4], w=85, c=[1, .78, .55], r=.15, group='s')); m3.LIGHTS.append(dict(p=[1.5, -3.4, 2.3], w=70, c=[1, .74, .50], r=.15, group='s'))


def panorama():
    """The hall once as a picture all round, so that every later look is quick."""
    p = OUT + 'hall.exr'
    if not os.path.exists(p):
        m3.start(); surroundings(); m3.finish(); _lights()
        sc = bpy.context.scene; cam = kit.link(bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))); sc.camera = cam
        cam.data.type = 'PANO'; cam.data.panorama_type = 'EQUIRECTANGULAR'; cam.location = (0, 0, 1.3); cam.rotation_euler = (np.pi / 2, 0, 0)
        sc.render.engine = 'CYCLES'; sc.cycles.samples, sc.cycles.use_denoising = 64, True
        sc.render.resolution_x, sc.render.resolution_y = 1536, 768
        sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.filepath = p; bpy.ops.render.render(write_still=True)
    return p


def _lights():
    for l in m3.LIGHTS:
        d = bpy.data.lights.new('l', 'POINT'); d.energy, d.color, d.shadow_soft_size = l['w'], l['c'], l['r']
        q = kit.link(bpy.data.objects.new('l', d)); q.location = l['p']


def shots(names, samples=24, size=None):
    """Pictures that share knights and pose share one scene."""
    pano = panorama(); groups = {}
    for n in names:
        groups.setdefault(repr(VIEWS[n][0]), []).append(n)
    for g in groups.values():
        m3.start()
        for k, p, at, turn in VIEWS[g[0]][0]:
            q = dict(kn.HOLD[k]) if p is None else p
            kn.pose(kn.build_knight(k), kn.BONES, q, {'prop': (0, 0, 0)} if k == 0 else {}, at, turn)
        kit.box('lk', (-7, -7, -.05), (7, 7, -.0015), m3.solid('look_floor', (.12, .09, .07), .5))
        m3.LIGHTS.append(dict(p=[-2.6, 3.9, 1.3], w=110, c=[1, .62, .36], r=.35)); m3.LIGHTS.append(dict(p=[2.6, 2.6, 2.4], w=60, c=[1, .78, .55], r=.15)); m3.LIGHTS.append(dict(p=[1.5, -3.4, 2.3], w=60, c=[1, .74, .50], r=.15))
        m3.finish(); os.environ.get('NOCULL') or cull(); _lights()
        sc = bpy.context.scene; w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree
        t = nt.nodes.new('ShaderNodeTexEnvironment'); t.image = bpy.data.images.load(pano); mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord')
        nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], t.inputs[0]); nt.links.new(t.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = .9
        cam = kit.link(bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))); sc.camera = cam; cam.data.clip_start = .02
        sc.render.engine = 'CYCLES'; c = sc.cycles; c.samples, c.use_denoising, c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transparent_max_bounces, c.sample_clamp_indirect = samples, True, 3, 1, 3, 24, 4
        c.use_adaptive_sampling, c.adaptive_threshold = True, .04; sc.render.use_persistent_data = True
        sc.view_settings.view_transform, sc.view_settings.exposure = 'AgX', .55
        sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 93
        for n in g:
            _, eye, to, fov, *z = VIEWS[n]; z = z[0] if z else (640, 960)
            cam.data.angle = np.radians(fov); cam.location = eye; cam.rotation_euler = (Vector(to) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
            sc.render.resolution_x, sc.render.resolution_y = z; sc.render.filepath = OUT + n + '.jpg'; bpy.ops.render.render(write_still=True)


o = (0, 0, 0)
VIEWS = {}
for k in (0, 1):
    VIEWS.update({
        f'front{k}': ([(k, None, o, 0)], (0, 3.4, 1.35), (0, 0, .95), 40), f'back{k}': ([(k, None, o, 0)], (0, -3.4, 1.35), (0, 0, .95), 40), f'quarter{k}': ([(k, None, o, 0)], (-2.1, 2.5, 1.5), (0, 0, .95), 40),
        f'side{k}': ([(k, None, o, 0)], (-3.4, .2, 1.3), (0, 0, .95), 40), f'right{k}': ([(k, None, o, 0)], (3.0, 1.4, 1.5), (0, 0, .95), 40),
        f'helm{k}': ([(k, None, o, 0)], (-.62, .95, 1.72), (0, 0, 1.66), 34, (900, 900)), f'helmback{k}': ([(k, None, o, 0)], (.8, -.9, 1.8), (0, 0, 1.64), 36, (900, 900)),
        f'hands{k}': ([(k, None, o, 0)], (-1.0, .55, 1.05), (-.24, .06, .95), 32, (900, 900)), f'fist{k}': ([(k, None, o, 0)], (.95, 1.0, 1.35), (.25, .24, 1.13), 32, (900, 900)),
        f'chest{k}': ([(k, None, o, 0)], (.35, 1.5, 1.5), (0, 0, 1.25), 36, (900, 900)), f'legs{k}': ([(k, None, o, 0)], (-.9, 1.35, .7), (0, 0, .36), 38, (900, 900)),
        f'elbow{k}': ([(k, None, o, 0)], (-1.0, -.55, 1.45), (-.24, 0, 1.2), 28, (900, 900)), f'elbowin{k}': ([(k, None, o, 0)], (.95, 1.0, 1.4), (.24, .05, 1.2), 30, (900, 900)), f'feet{k}': ([(k, None, o, 0)], (-.95, .45, .55), (-.05, .02, .1), 30, (900, 900)), f'waist{k}': ([(k, None, o, 0)], (-.6, -1.3, 1.3), (0, 0, 1.1), 36, (900, 900)),
        f'plume{k}': ([(k, None, o, 0)], (-.75, .75, 1.95), (0, -.06, 1.93), 34, (900, 900)), f'plumeback{k}': ([(k, None, o, 0)], (.7, -1.0, 1.8), (0, -.08, 1.93), 34, (900, 900)), f'axe{k}': ([(k, None, o, 0)], (1.1, 1.2, 1.9), (.25, .36, 1.95), 40, (900, 900)),
        f'stride{k}': ([(k, STRIDE, o, 0)], (-2.6, 2.0, 1.4), (0, 0, .92), 40), f'strideback{k}': ([(k, STRIDE, o, 0)], (1.9, -2.6, 1.4), (0, 0, .92), 40), f'near{k}': ([(k, STRIDE, o, 0)], (-1.35, .65, 1.5), (0, 0, 1.15), 55),
        f'knee{k}': ([(k, KNEE, o, 0)], (-2.7, 1.6, 1.2), (0, .1, .92), 40), f'kneeback{k}': ([(k, KNEE, o, 0)], (-1.5, -1.6, 1.2), (0, .1, .9), 50), f'bow{k}': ([(k, BOW, o, 0)], (-2.9, .9, 1.4), (0, .2, .92), 40), f'bowback{k}': ([(k, BOW, o, 0)], (1.5, -2.3, 1.5), (0, .1, .92), 42)})


def sheet():
    from PIL import Image
    rows = [[f'{v}{k}' for v in ('front', 'quarter', 'back', 'stride', 'strideback', 'knee')] for k in (0, 1)]
    small = [f'{v}{k}' for k in (0, 1) for v in ('helm', 'hands', 'fist' if k == 0 else 'chest')]
    H = 720; W = 480
    im = Image.new('RGB', (W * 6, H * 2 + W), (0, 0, 0))
    for j, r in enumerate(rows):
        for i, n in enumerate(r):
            im.paste(Image.open(OUT + n + '.jpg').resize((W, H), Image.LANCZOS), (i * W, j * H))
    for i, n in enumerate(small):
        im.paste(Image.open(OUT + n + '.jpg').resize((W, W), Image.LANCZOS), (i * W, H * 2))
    im.save(OUT + 'sheet.jpg', quality=90)


if __name__ == '__main__':
    if sys.argv[1] == 'tris':
        for k in (0, 1):
            m3.start(); kn.build_knight(k, True); print(k, *m3.tris())
    elif sys.argv[1] == 'sheet':
        sheet()
    else:
        shots(sys.argv[1:])
