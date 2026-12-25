"""Ski chalet: a timber living room under a steep roof, with a wall of glass in the gable, a stone hearth and wool blankets."""
import math
import random

import bpy
from mathutils import Euler, Matrix, Vector

from dark_manor import fire
from kit import *
from witch_cottage import fit, pillar, wisp

EYE = (0, 0, 1.2)
W, F, B = 3.9, 3.9, -4.4               # half width, glass gable, back wall
EAVE, RIDGE = 2.35, 5.3
rnd = random.Random(41)


def fur(o, count, length, colors, seed=1):
    """Real strands on a sheepskin, thick and a little matted."""
    m = o.modifiers.new('fur', 'PARTICLE_SYSTEM')
    s = m.particle_system.settings
    m.particle_system.seed = seed
    s.type, s.count, s.hair_length = 'HAIR', count, length
    s.child_type = 'INTERPOLATED'
    s.rendered_child_count, s.child_length = 26, 1
    s.clump_factor, s.clump_shape = .55, -.2
    s.roughness_1, s.roughness_1_size, s.roughness_2, s.roughness_endpoint = .012, .06, .012, .02
    s.brownian_factor, s.normal_factor = .012, .012
    s.root_radius, s.tip_radius, s.radius_scale = .55, .10, .0011
    s.material = 2
    h = bpy.data.materials.new('hair%d' % seed)
    h.use_nodes = True
    b = h.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*colors, 1)
    b.inputs['Roughness'].default_value = .55
    b.inputs['Sheen Weight'].default_value = .3
    o.data.materials.append(h)


def hide(at, turn, L, Wd, skin, colors, seed, z=lambda x, y: 0, hair=.045, count=5200):
    """A sheepskin: a ragged oval that follows whatever it lies on."""
    r = random.Random(seed)
    ph = [r.uniform(0, 6.28) for _ in range(4)]
    v, f = [(0, 0, 0)], []
    n, rings = 48, 14
    for i in range(1, rings + 1):
        for j in range(n):
            a = math.tau * j / n
            q = i / rings * (1 + .07 * math.sin(3 * a + ph[0]) + .05 * math.sin(5 * a + ph[1]) + .10 * math.cos(4 * a + .8))
            v.append((math.cos(a) * q * Wd / 2, math.sin(a) * q * L / 2, 0))
    m = Matrix.Rotation(math.radians(turn), 3, 'Z')
    v = [m @ Vector(p) for p in v]
    v = [(p.x + at[0], p.y + at[1], at[2] + z(p.x, p.y) + .004) for p in v]
    f = [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)] + [(1 + i * n + j, 1 + (i + 1) * n + j, 1 + (i + 1) * n + (j + 1) % n, 1 + i * n + (j + 1) % n) for i in range(rings - 1) for j in range(n)]
    o = mesh('hide', v, f, skin, True)
    fur(o, count, hair, colors, seed)
    return o


def cloth(name, pts, mat, nu, nv, thick=.012):
    """A blanket over furniture: `pts(u, v)` gives a point for u, v in 0..1."""
    v = [pts(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]
    f = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)]
    o = mesh(name, v, f, mat, True, [(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)])
    s = o.modifiers.new('s', 'SOLIDIFY')
    s.thickness, s.offset = thick, 1
    return o


def plaid(name, scale, dark, mid, light):
    """Woven tartan, drawn in the weave's own coordinates."""
    m = scanned(name, 'wool_boucle', size=.35, sat=0, value=1.3, rough=.2, bump=1.2)
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    old = b.inputs['Base Color'].links[0].from_socket
    uv, sep = nt.nodes.new('ShaderNodeTexCoord'), nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(uv.outputs['UV'], sep.inputs[0])
    ramps = []
    for axis, k in (('X', scale[0]), ('Y', scale[1])):
        mul, fr, ra = nt.nodes.new('ShaderNodeMath'), nt.nodes.new('ShaderNodeMath'), nt.nodes.new('ShaderNodeValToRGB')
        mul.operation, fr.operation = 'MULTIPLY', 'FRACT'
        mul.inputs[1].default_value = k
        ra.color_ramp.interpolation = 'CONSTANT'
        e = ra.color_ramp.elements
        e[0].position, e[0].color = 0, (*mid, 1)
        e[1].position, e[1].color = .42, (*dark, 1)
        for p, c in ((.56, mid), (.60, dark), (.70, light), (.725, dark), (.85, mid)):
            e.new(p).color = (*c, 1)
        nt.links.new(sep.outputs[axis], mul.inputs[0])
        nt.links.new(mul.outputs[0], fr.inputs[0])
        nt.links.new(fr.outputs[0], ra.inputs[0])
        ramps.append(ra)
    a, c = nt.nodes.new('ShaderNodeMix'), nt.nodes.new('ShaderNodeMix')
    a.data_type = c.data_type = 'RGBA'
    a.inputs['Factor'].default_value = .5
    nt.links.new(ramps[0].outputs[0], a.inputs['A'])
    nt.links.new(ramps[1].outputs[0], a.inputs['B'])
    c.blend_type, c.inputs['Factor'].default_value = 'MULTIPLY', .8
    nt.links.new(a.outputs['Result'], c.inputs['A'])
    nt.links.new(old, c.inputs['B'])
    nt.links.new(c.outputs['Result'], b.inputs['Base Color'])
    return m


def roof(x):
    return RIDGE - (RIDGE - EAVE) * abs(x) / W


def build():
    sc = reset()
    g = random.Random(6)
    pine = dict(size=1.6, value=.80, sat=.55, rough=.12, bump=.7, vary=.10)
    plank = {k: scanned('plank_' + k, 'wood_planks', grain=k, **pine) for k in 'xy'}
    beam = scanned('beam', 'dark_wood', size=1.8, value=.62, sat=.45, rough=.15, bump=.9, vary=.15)
    beam_x = scanned('beam_x', 'dark_wood', size=1.8, value=.62, sat=.45, rough=.15, bump=.9, vary=.15, grain='x')
    log = scanned('log', 'rough_wood', size=1.5, tint=(.80, .62, .44), value=1.0, sat=.5, rough=.15, bump=1.0, vary=.12, grain='y')
    board = scanned('floor', 'old_wood_floor', size=2.2, value=.55, sat=.8, rough=-.04, bump=.5, coat=.08)
    stone = scanned('stone', 'old_stone_wall', size=2.0, tint=(.72, .67, .62), rough=.15, bump=1.2)
    slab = scanned('slab', 'slate_floor_02', size=1.6, tint=(.62, .58, .54), rough=.1, bump=.8)
    soot = scanned('soot', 'old_stone_wall', size=1.5, tint=(.10, .09, .08), rough=.3, bump=1)
    iron = plain('iron', (.03, .029, .028), .5, .85)
    brass = plain('brass', (.62, .42, .17), .3, 1)
    plain('char', (.01, .009, .008), .9)
    wax = plain('wax', (.80, .72, .58), .42)
    wax.node_tree.nodes['Principled BSDF'].inputs['Subsurface Weight'].default_value = .5
    wax.node_tree.nodes['Principled BSDF'].inputs['Subsurface Scale'].default_value = .012
    mats = book_materials()

    glass = bpy.data.materials.new('pane')
    glass.use_nodes = True
    nt = glass.node_tree
    nt.nodes.clear()
    out, mix = nt.nodes.new('ShaderNodeOutputMaterial'), nt.nodes.new('ShaderNodeMixShader')
    mix.inputs[0].default_value = .06
    gl = nt.nodes.new('ShaderNodeBsdfGlossy')
    gl.inputs['Roughness'].default_value = .02
    nt.links.new(nt.nodes.new('ShaderNodeBsdfTransparent').outputs[0], mix.inputs[1])
    nt.links.new(gl.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])

    # -- floor, and log walls at the sides and back
    box('floor', (-W - .3, B - .3, -.1), (W + .3, F + .2, 0), board)
    R = .125

    def course(axis, at, a, b, z):
        n, k = 24, 18
        ph = g.uniform(0, 9)
        v = []
        for i in range(n + 1):
            u = a + (b - a) * i / n
            r = R * (1.03 + .025 * math.sin(i * .7 + ph))
            for j in range(k):
                t = math.tau * j / k
                p, q = r * math.cos(t), r * math.sin(t)
                v.append((u, p, q))
        o = mesh('logwall', v, [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(n) for j in range(k)], log, True)
        o.location = (0, at, z) if axis == 'x' else (at, 0, z)
        if axis == 'y':
            o.rotation_euler = (0, 0, math.pi / 2)
    z = R * .9
    i = 0
    while z < RIDGE - .1:
        reach = W if z < EAVE else W * (RIDGE - z) / (RIDGE - EAVE)
        course('x', B - .03, -reach - .1, reach + .1, z)
        if z < EAVE + .1:
            for s in (-1, 1):
                course('y', s * (W + .03), B - .2, F + .1, z)
        z += R * 1.88
        i += 1
    for s in (-1, 1):
        box('chink', (s * (W + .05) - .04, B, 0), (s * (W + .05) + .04, F, EAVE + .1), plain('chink', (.30, .25, .18), .95) if s < 0 else bpy.data.materials['chink'])
    mesh('chink', [(-W, B - .06, 0), (W, B - .06, 0), (W, B - .06, EAVE), (0, B - .06, RIDGE), (-W, B - .06, EAVE)], [(0, 1, 2, 3, 4)], bpy.data.materials['chink'])

    # -- the roof: boards on rafters, a ridge beam, tie beams with king posts
    slope = math.atan2(RIDGE - EAVE, W)
    span = math.hypot(W, RIDGE - EAVE) + .25
    for s in (-1, 1):
        k = 24
        for j in range(k):
            a, b_ = span * j / k, span * (j + 1) / k - .004
            o = box('board', (0, B - .2, 0), (b_ - a, F + .5, .03), plank['y'], .003)
            o.matrix_world = Matrix.Translation((0, 0, RIDGE)) @ Matrix.Rotation(slope if s > 0 else math.pi - slope, 4, 'Y') @ Matrix.Translation((a, 0, 0 if s > 0 else -.03)) @ o.matrix_world
        for y in (B + .12, -2.2, 0, 2.0, F - .10):
            o = box('rafter', (0, -.07, -.20), (span, .07, 0), beam, .012)
            m_ = Matrix.Translation((0, y, RIDGE)) @ Matrix.Rotation(slope if s > 0 else math.pi - slope, 4, 'Y')
            o.matrix_world = m_ @ (Matrix.Identity(4) if s > 0 else Matrix.Rotation(math.pi, 4, 'X')) @ o.matrix_world
    box('ridge', (-.09, B, RIDGE - .34), (.09, F + .4, RIDGE - .06), beam, .015).name = 'ridge'
    for y in (-2.2, 2.0):
        box('tie', (-W - .1, y - .09, EAVE + .02), (W + .1, y + .09, EAVE + .24), beam, .02)
        box('king', (-.08, y - .08, EAVE + .24), (.08, y + .08, RIDGE - .2), beam_x, .012)
        for s in (-1, 1):
            o = box('strut', (-.05, -.05, 0), (.05, .05, 1.25), beam_x, .008)
            o.matrix_world = Matrix.Translation((s * .05, y, EAVE + .30)) @ Matrix.Rotation(s * math.radians(48), 4, 'Y') @ o.matrix_world

    # -- the gable: glass from the floor to the roof, in heavy timbers
    xs = [-W + .06, -2.25, -.78, .78, 2.25, W - .06]
    for x in xs:
        top = roof(x) - .05
        box('mullion', (x - .065, F - .07, 0), (x + .065, F + .09, top), beam_x, .010)
    for z_ in (.07, EAVE + .02):
        box('transom', (-W, F - .06, z_ - .07), (W, F + .08, z_ + .07), beam, .010)
    for a, b_ in zip(xs, xs[1:]):
        mesh('glass', [(a, F + .02, .1), (b_, F + .02, .1), (b_, F + .02, EAVE), (a, F + .02, EAVE)], [(0, 1, 2, 3)], glass)['pane'] = True
        pts = [(a, EAVE), (b_, EAVE), (b_, roof(b_) - .02)] + ([(0, RIDGE - .05)] if a < 0 < b_ else []) + [(a, roof(a) - .02)]
        mesh('glass', [(x, F + .02, z_) for x, z_ in pts], [tuple(range(len(pts)))], glass)['pane'] = True

    # -- the hearth: a boulder chimney on the right, up through the roof
    HX, HY, HW = W - .13, 1.05, 1.15   # face, middle, half width
    snow_ = random.Random(14)
    for a, b_, z0, z1 in ((HY - HW, HY - .58, 0, 1.02), (HY + .58, HY + HW, 0, 1.02), (HY - HW, HY + HW, 1.02, 1.42)):
        box('hearth', (HX - .62, a, z0), (HX + .3, b_, z1), stone, .03)
    box('breast', (HX - .46, HY - HW + .14, 1.42), (HX + .3, HY + HW - .14, 4.4), stone, .03)
    box('back', (HX + .0, HY - .6, 0), (HX + .3, HY + .6, 1.1), soot)
    box('lid', (HX - .6, HY - .6, .99), (HX + .1, HY + .6, 1.03), soot)
    box('mantel', (HX - .80, HY - HW - .08, 1.42), (HX - .30, HY + HW + .08, 1.54), beam, .02)
    box('hearthstone', (HX - 1.15, HY - HW - .1, 0), (HX + .02, HY + HW + .1, .13), slab, .02)
    before = set(bpy.data.objects)
    fire((0, 0, 0), .62)
    root = link(bpy.data.objects.new('hearthfire', None))
    for o in set(bpy.data.objects) - before - {root}:
        if o.parent is None:
            o.parent = root
    root.rotation_euler, root.location = (0, 0, -math.pi / 2), (HX - .34, HY, .15)
    logs = scanned('billet', 'pine_bark', size=.5, value=.42, sat=.7, rough=.2, bump=1.3)
    cut = scanned('cut', 'wood_planks', size=.4, value=1.0, rough=.2)
    for y0 in (HY + HW + .12, HY - HW - .74):
        for row in range(9):
            for i in range(5):
                r_ = g.uniform(.048, .062)
                o = lathe('billet', [(0, 0), (r_, 0), (r_ * 1.02, .2), (r_, .42), (0, .42)], logs, 13)
                o.data.materials.append(cut)
                for p in o.data.polygons:
                    if abs(p.normal.z) > .9:
                        p.material_index = 1
                o.location, o.rotation_euler = (HX - .55 + g.uniform(-.02, .02), y0 + .065 + i * .118 + (row % 2) * .05, .07 + row * .102), (g.uniform(0, .05), math.pi / 2, 0)

    flames = []

    def group(at, sizes, power=1.4):
        for dx, dy, rad, hh in sizes:
            flames.append((pillar((at[0] + dx, at[1] + dy, at[2]), rad, hh, wax, g), power))
    group((HX - .52, HY - .85, 1.54), ((0, 0, .040, .20), (.0, .11, .036, .13), (-.09, .05, .030, .08)))
    group((HX - .52, HY + .80, 1.54), ((0, 0, .040, .15), (.0, -.10, .034, .22)))
    fit('mantel_clock_01', (HX - .50, HY + .1, 1.54), -90, .27)
    # a pair of old skis and their poles, crossed on the chimney
    ski = scanned('ski', 'oak_veneer_01', size=.6, tint=(.75, .30, .13), rough=.0, coat=.2)
    for s in (-1, 1):
        v, n = [], 40
        for i in range(n + 1):
            q = i / n
            L = q * 1.95
            wd = .038 * (1 + .18 * math.cos(q * math.tau)) * min(1, (1 - q) * 9 + .02)
            up = .16 * max(0, (q - .86) / .14) ** 2
            v += [(-wd, L, up), (wd, L, up), (wd, L, up + .012), (-wd, L, up + .012)]
        o = mesh('ski', v, [(i * 4 + a, i * 4 + (a + 1) % 4, i * 4 + 4 + (a + 1) % 4, i * 4 + 4 + a) for i in range(n) for a in range(4)] + [(0, 1, 2, 3)], ski)
        o.matrix_world = Matrix.Translation((HX - .49 - .02 * (s + 1), HY - s * .34, 1.95)) @ Matrix.Rotation(math.radians(s * 20), 4, 'X') @ Matrix((( 0, 0, -1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
        tube('pole', [[(HX - .53, HY + s * .52, 1.9), (HX - .53, HY - s * .10, 3.1)]], .008, scanned('cane', 'oak_veneer_01', size=.5) if s < 0 else bpy.data.materials['cane'], 2)
        tube('basket', [[(HX - .53 + .05 * math.sin(t), HY + s * .50 + .05 * math.cos(t), 1.98 + .012 * math.cos(t)) for t in (math.tau * i / 20 for i in range(21))]], .004, iron, 1)

    # -- where people sit: sofa facing the hearth and the snow, a chair, sheepskins, blankets
    fit('sofa_03', (-1.75, .55, 0), 74)
    fit('mid_century_lounge_chair', (1.15, 2.75, 0), -32)
    # the table is a slice of a great larch, on three stub legs
    T = .40
    v, n = [], 72
    for z_, k in ((T - .075, .985), (T - .06, 1), (T - .012, 1), (T, .988)):
        v += [((.56 + .02 * math.sin(3 * a + 1) + .012 * math.sin(7 * a)) * k * math.cos(a) + .35, (.56 + .02 * math.sin(3 * a + 1) + .012 * math.sin(7 * a)) * k * math.sin(a) + 1.15, z_) for a in (math.tau * i / n for i in range(n))]
    slice_ = scanned('slice', 'wood_planks', size=1.3, value=.62, sat=.6, rough=-.02, bump=.4, coat=.12)
    t_ = mesh('table', v, [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(3) for j in range(n)] + [tuple(range(3 * n, 4 * n)), tuple(reversed(range(n)))], slice_)
    t_.data.materials.append(scanned('bark_', 'pine_bark', size=.5, value=.5, sat=.7, bump=1.2))
    for p in t_.data.polygons:
        p.material_index = 1 if abs(p.normal.z) < .5 else 0
    for k in range(3):
        a = k * math.tau / 3 + .4
        lathe('stub', [(0, 0), (.055, 0), (.065, T - .07), (0, T - .07)], beam_x, 14).location = (.35 + .33 * math.cos(a), 1.15 + .33 * math.sin(a), 0)
    skin = plain('skin', (.55, .48, .38), .9)
    hide((.9, .15, .008), 70, 1.9, 1.15, skin, (.80, .74, .64), 3)
    hide((1.75, 1.2, .008), 10, 1.35, .85, skin, (.62, .50, .38), 5, count=4200)
    red = plaid('tartan', (3, 4), (.16, .012, .014), (.34, .030, .026), (.70, .60, .42))
    knit = scanned('knit', 'knitted_fleece', size=.42, tint=(.82, .76, .64), sat=.3, value=1.4, rough=.2, bump=1.6)
    # one thrown over a log basket, one folded on the hearthstone bench
    for i in range(5):
        cloth('fold', lambda u, v, i=i: (-3.35 + .46 * u, -1.35 + .62 * v + .01 * math.sin(i), .50 + i * .036 + .004 * math.sin(u * 9 + i) * math.sin(v * 7)), red if i % 2 else knit, 24, 24, .03)
    bench = scanned('bench', 'dark_wood', size=1.2, value=.8, sat=.5, rough=.05, bump=.6, coat=.05)
    box('bench', (-3.62, -2.3, .43), (-3.02, .15, .49), bench, .008)
    for y in (-2.15, 0):
        box('benchleg', (-3.58, y - .04, 0), (-3.06, y + .04, .43), bench, .006)
    rug = scanned('rug', 'wool_boucle', size=.55, tint=(.50, .42, .34), sat=.4, value=1.1, rough=.2, bump=1.2)
    box('rug', (-1.35, -.9, 0), (2.35, 2.6, .010), rug)

    # -- on the table: cocoa, a book, candles, pine cones in a bowl
    mug = plain('mug', (.48, .10, .07), .25)
    mug.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value = .5
    cream = plain('cream', (.85, .78, .66), .7)
    cocoa = plain('cocoa', (.10, .035, .014), .12)

    def cup(x, y, z_, a):
        lathe('mug', [(0, .004), (.036, .003), (.040, .008), (.042, .05), (.042, .094), (.0395, .096), (.038, .09), (.037, .012), (0, .010)], mug, 44).location = (x, y, z_)
        lathe('cocoa', [(0, .080), (.0378, .080)], cocoa, 40).location = (x, y, z_)
        tube('ear', [[(x + math.cos(a) * (.040 + .030 * math.sin(t)), y + math.sin(a) * (.040 + .030 * math.sin(t)), z_ + .050 + .028 * math.cos(t)) for t in (math.pi * i / 16 for i in range(17))]], .0052, mug, 3)
        for i in range(6):
            q, w = g.uniform(0, 6.3), g.uniform(.004, .024)
            o = lathe('mallow', [(0, 0), (.008, .0005), (.0092, .003), (.0092, .010), (.008, .0125), (0, .013)], cream, 18)
            o.location, o.rotation_euler = (x + w * math.cos(q), y + w * math.sin(q), z_ + .076), (g.uniform(-.4, .4), g.uniform(-.4, .4), 0)
        for i in range(2):
            wisp((x + .01 * (2 * i - 1), y, z_ + .09), .24, .06, .24, 'steam', a + i * 2)
    cup(.18, .82, T, -2.2)
    cup(.72, 1.42, T, .4)
    group((.36, 1.30, T), ((0, 0, .036, .12), (.10, -.03, .032, .07), (.03, -.10, .028, .17)))
    open_book((.02, 1.22, T + .002), 64, plain('paper', (.66, .56, .40), .9), mats, rnd)
    flat_stack((.62, .92, T), [(.045, .25, .18), (.03, .22, .16)], mats, g, 35)
    fit('wooden_bowl_01', (-3.32, -.35, .49), 0, .09)
    cone = scanned('cone', 'pine_bark', size=.08, value=.5, sat=.7, rough=.2, bump=1.2)
    for dx, dy, dz in ((-.05, .03, .045), (.05, .04, .05), (0, -.055, .045), (.01, .01, .10)):
        prof = [(0, 0)] + [((.026 * math.sin(math.pi * min(1, (i + 2) / 13)) ** .7) * (1 if i % 2 else .74), .006 * i) for i in range(1, 12)] + [(0, .07)]
        o = lathe('pinecone', prof, cone, 11)
        o.location, o.rotation_euler = (-3.32 + dx, -.35 + dy, .49 + dz), (g.uniform(-1.4, 1.4), g.uniform(-1.4, 1.4), g.uniform(0, 6))

    # -- the back of the room: books, a lamp, the door out to the boot room
    x0, x1 = -3.45, -1.55
    for z_ in (.08, .46, .84, 1.20, 1.54, 1.88):
        box('shelf', (x0, B + .10, z_ - .03), (x1, B + .42, z_), bench, .004)
    for x in (x0, (x0 + x1) / 2, x1):
        box('side', (x - .018, B + .09, 0), (x + .018, B + .43, 1.96), bench, .006)
    for z_, top in ((.08, .43), (.46, .81), (.84, 1.17), (1.20, 1.51)):
        for a in (x1 - .02, (x0 + x1) / 2 - .02):
            shelf_books((a, B + .41, z_), 180, (x1 - x0) / 2 - .04, top - z_, .22, mats, g)
    fit('vintage_oil_lamp', (-2.0, B + .27, 1.54), 0, .32)
    flames.append(((-2.0, B + .27, 1.54 + .17), 2.2))
    fit('wicker_basket_01', (-2.9, B + .27, 1.54), 10, .14)
    fit('large_castle_door', (1.0, B + .16, 0), 180, 2.12)
    fit('fancy_picture_frame_01', (2.75, B + .14, 1.5), 180, .72)
    fit('ClassicConsole_01', (2.75, B + .42, 0), 180, .82)
    group((2.45, B + .40, .82), ((0, 0, .036, .18), (.10, .03, .030, .10)))
    fit('jug_01', (3.05, B + .40, .82), 30, .22)
    fit('treasure_chest', (W - .45, -1.9, 0), -90, .50)
    fit('potted_plant_01', (-W + .50, F - .55, 0), 30, 1.45)
    fit('wooden_axe', (HX - .38, HY + HW + .85, 0), 60)
    # lanterns: on the floor by the glass, and three hung from the tie beams
    for x, y, h_ in ((-2.95, F - .42, .42), (-2.62, F - .30, .30), (2.75, F - .36, .40)):
        fit('wooden_lantern_01', (x, y, 0), 20 * x, h_)
        flames.append(((x, y, h_ * .30), 2.0))
    for x, y, d in ((-1.5, 2.0, .55), (1.6, 2.0, .42), (-1.2, -2.2, .50), (1.3, -2.2, .38)):
        z_ = EAVE - d
        fit('brass_diya_lantern', (x, y, z_ - .34), 15, .34)
        flames.append(((x, y, z_ - .34 + .08), 2.0))
        tube('chain', [[(x, y, z_ - .01), (x, y, EAVE + .03)]], .0035, iron, 1)
    # small lights strung along the ties, as every chalet has
    bulb = plain('bulb', (.9, .7, .4), .4, emit=(1, .56, .20), strength=22)
    for y in (2.0, -2.2):
        pts = [(-W + .2 + q * (2 * W - .4) / 90, y - .11, EAVE + .03 - .09 * abs(math.sin(q / 90 * math.pi * 6))) for q in range(91)]
        tube('wire', [pts], .0016, iron, 0)
        for p in pts[1::3]:
            o = lathe('bulb', [(0, -.013), (.005, -.009), (.006, -.003), (.003, .003), (0, .004)], bulb, 10)
            o.location = p
            o['warm'] = True

    # -- outside: snow heaped against the glass
    snow = plain('snow', (.86, .88, .92), .6)
    snow.node_tree.nodes['Principled BSDF'].inputs['Subsurface Weight'].default_value = .3
    v, nx, ny = [], 90, 16
    for j in range(ny + 1):
        for i in range(nx + 1):
            x, y = -7 + 14 * i / nx, F + .10 + 2.6 * j / ny
            v.append((x, y, .20 + .10 * math.sin(x * 1.1 + 1) + .05 * math.sin(x * 2.9) + .16 * math.exp(-(y - F - .1) * 2.4) - .34 * j / ny if j else -.4))  # the first row goes down behind the glass, so nobody sees under the bank
    mesh('snow', v, [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)], snow, True)

    l = bpy.data.lights.new('fill', 'AREA')
    l.energy, l.color, l.size, l.size_y, l.shape = 16, (1, .58, .30), 6, 7, 'RECTANGLE'
    lo = link(bpy.data.objects.new('fill', l))
    lo.location = (0, 0, EAVE + .8)
    lo.visible_camera = lo.visible_glossy = False
    lo['warm'] = True
    for p, w in flames:
        flame(p, w)
    return sc


OUTSIDE = dict(hdri='approaching_storm', turn=60, strength=.05, tint=(.40, .56, 1.0))
LIGHT = dict(warm=.8, ambient=.9, flash=0, day=.42, views=dict(sunny='alp-sunny', dusk='alp-dusk', fog='alp-snow', snow='alp-snow'))
SUN = dict(turn=-24, height=30)
SEATS = [
    (0, -.35, 1.2, 0, 'Middle of the room'),
    (-1.55, .60, 1.05, 52, 'On the sofa'),
    (1.10, 2.65, 1.05, 128, 'In the armchair, by the fire'),
    (1.55, .95, .72, 78, 'On the sheepskin'),
    (0, 1.75, 1.15, 0, 'At the great window'),
    (-2.6, -1.75, 1.22, 20, 'On the bench'),
]
