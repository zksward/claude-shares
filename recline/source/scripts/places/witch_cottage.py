"""Witch cottage: one low-beamed room in an old cob cottage. A cauldron on the hearth, herbs drying overhead, tea poured."""
import math
import random

import bpy
from mathutils import Euler, Matrix, Vector

from dark_manor import fire, tall_window, wall_with_holes
from kit import *

EYE = (0, 0, 1.2)
W, F, B, H = 3.1, 3.0, -2.9, 2.62      # half width, window wall, door wall, ceiling boards
rnd = random.Random(12)


def clear_glass(name, tint=(.93, .97, .94)):
    """Blown glass for jars and bottles: see-through, with a skin of reflections. Lets candlelight pass."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out, mix = nt.nodes.new('ShaderNodeOutputMaterial'), nt.nodes.new('ShaderNodeMixShader')
    tr, gl = nt.nodes.new('ShaderNodeBsdfTransparent'), nt.nodes.new('ShaderNodeBsdfGlossy')
    fr = nt.nodes.new('ShaderNodeLayerWeight')
    fr.inputs['Blend'].default_value = .28
    tr.inputs[0].default_value = (*tint, 1)
    gl.inputs['Roughness'].default_value = .04
    nt.links.new(fr.outputs['Facing'], mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(gl.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    return m


def smoke(points, width, alpha, name):
    """A thread of rising smoke or steam: a thin veil that widens and fades."""
    m = bpy.data.materials.get(name)
    if not m:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out, mix = nt.nodes.new('ShaderNodeOutputMaterial'), nt.nodes.new('ShaderNodeMixShader')
        tr, df = nt.nodes.new('ShaderNodeBsdfTransparent'), nt.nodes.new('ShaderNodeBsdfTranslucent')
        df.inputs[0].default_value = (.9, .9, .95, 1)
        uv, sep = nt.nodes.new('ShaderNodeTexCoord'), nt.nodes.new('ShaderNodeSeparateXYZ')
        nt.links.new(uv.outputs['UV'], sep.inputs[0])

        def op(kind, a, b=None, c=None):
            n = nt.nodes.new('ShaderNodeMath')
            n.operation = kind
            for i, x in enumerate((a, b, c)):
                if isinstance(x, (int, float)):
                    n.inputs[i].default_value = x
                elif x is not None:
                    nt.links.new(x, n.inputs[i])
            return n.outputs[0]
        edge = op('SUBTRACT', 1, op('ABSOLUTE', op('MULTIPLY_ADD', sep.outputs['X'], 2, -1)))
        fade = op('POWER', op('SUBTRACT', 1, sep.outputs['Y']), 1.2)
        nt.links.new(op('MULTIPLY', op('MULTIPLY', op('POWER', edge, 1.6), fade), alpha), mix.inputs[0])
        nt.links.new(tr.outputs[0], mix.inputs[1])
        nt.links.new(df.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs[0])
    v, uv = [], []
    n = len(points)
    for i, p in enumerate(points):
        q = i / (n - 1)
        a = q * 5
        w = width * (.12 + q)
        for k in range(5):
            s = k / 4 - .5
            v.append((p[0] + math.cos(a) * w * s, p[1] + math.sin(a) * w * s, p[2]))
            uv.append((k / 4, q))
    f = [(i * 5 + k, i * 5 + k + 1, i * 5 + 6 + k, i * 5 + 5 + k) for i in range(n - 1) for k in range(4)]
    o = mesh('smoke', v, f, m, True, uv)
    o.visible_shadow = False
    o['ghost'] = True


def wisp(at, height, width, alpha, name, seed=0):
    x, y, z = at
    smoke([(x + .035 * math.sin(q * 7 + seed) * q + .02 * math.sin(q * 17 + seed) * q * q, y + .03 * math.cos(q * 6 + seed) * q, z + q * height)
           for q in (i / 60 for i in range(61))], width, alpha, name)


def leafy(name, colors, rough=.8):
    """Dried leaves and flowers: each bunch takes its own shade."""
    m = plain(name, colors[0], rough)
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    geo, ramp = nt.nodes.new('ShaderNodeNewGeometry'), nt.nodes.new('ShaderNodeValToRGB')
    e = ramp.color_ramp.elements
    e[0].color, e[1].color = (*colors[0], 1), (*colors[-1], 1)
    for i, c in enumerate(colors[1:-1]):
        e.new((i + 1) / (len(colors) - 1)).color = (*c, 1)
    nt.links.new(geo.outputs['Random Per Island'], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], b.inputs['Base Color'])
    return m


def bunch(at, stem, leaf, twine, length=.42, spread=.13, stems=34, size=.022, flower=None, r=rnd):
    """Herbs tied by the stalks and hung head down."""
    x, y, z = at
    lines, v, f, fv, ff = [], [], [], [], []
    for _ in range(stems):
        a, q = r.uniform(0, math.tau), r.random() ** .5
        L = length * r.uniform(.72, 1.05)
        end = Vector((math.cos(a) * q * spread, math.sin(a) * q * spread, -L))
        up = Vector((math.cos(a) * q * -.03, math.sin(a) * q * -.03, .07))
        pts = []
        for i in range(8):
            t = i / 7
            pts.append(Vector((x, y, z)) + up * (1 - t) ** 2 * (1 if t < .3 else 0) + Vector((end.x * t ** 1.4, end.y * t ** 1.4, end.z * t)))
        pts[0] = Vector((x, y, z)) + up
        lines.append([tuple(p) for p in pts])
        for i in range(16):
            t = r.uniform(.28, 1)
            p = pts[min(6, int(t * 7))].lerp(pts[min(7, int(t * 7) + 1)], t * 7 % 1)
            bloom = flower and t > .72
            s = size * r.uniform(.6, 1.25) * (.55 if bloom else 1)
            m = Euler((r.uniform(0, 6.3), r.uniform(0, 6.3), r.uniform(0, 6.3))).to_matrix()
            vv, fc = (fv, ff) if bloom else (v, f)
            k = len(vv)
            for c in ((0, 0, 0), (s * .5, s * .26, s * .10), (s * 1.3, 0, 0), (s * .5, -s * .26, s * .10), (s * .55, 0, -s * .04)):
                vv.append(tuple(p + m @ Vector(c)))
            fc += [(k, k + 1, k + 4), (k + 1, k + 2, k + 4), (k + 2, k + 3, k + 4), (k + 3, k, k + 4)]
    tube('stems', lines, .0011, stem, 0)
    mesh('leaves', v, f, leaf)
    if fv:
        mesh('flowers', fv, ff, flower)
    tube('twine', [[(x + .017 * math.cos(q * .8), y + .017 * math.sin(q * .8), z - .02 + q * .0009) for q in range(40)], [(x, y, z), (x + .004, y, z + .10), (x, y, H)]], .0016, twine, 1)


def pillar(at, radius, height, wax, r=rnd):
    """A thick candle that has burnt a while: a softened rim, a pool, runs of wax down the side."""
    v, f = [], []
    n, rows = 36, 18
    runs = [(r.uniform(0, math.tau), r.uniform(.3, .95), r.uniform(.12, .24)) for _ in range(6)]
    for i in range(rows + 1):
        q = i / rows
        for j in range(n):
            a = math.tau * j / n
            rr = radius
            for c, l, w in runs:
                d = abs((a - c + math.pi) % math.tau - math.pi)
                if q > 1 - l:
                    rr += .0045 * math.exp(-(d / w) ** 2) * (1.5 if q < 1 - l + .12 else 1)
            rr -= .006 * max(0, (q - .94) / .06) ** 2
            v.append((rr * math.cos(a), rr * math.sin(a), q * height + (.004 * math.sin(a * 2 + runs[0][0]) if i == rows else 0)))
    for rr, z in ((radius * .82, height - .003), (radius * .70, height - .013), (.001, height - .015)):
        v += [(rr * math.cos(math.tau * j / n), rr * math.sin(math.tau * j / n), z) for j in range(n)]
    f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(rows + 3) for j in range(n)]
    o = mesh('pillar', v, f, wax, True)
    o.location = at
    tube('wick', [[(at[0], at[1], at[2] + height - .016), (at[0] + .002, at[1], at[2] + height + .002)]], .0011, bpy.data.materials['char'], 0)
    return (at[0], at[1], at[2] + height)


def jar(at, radius, height, glass, fill, cork, level=.7, label=None):
    r, h = radius, height
    o = lathe('jar', [(0, .003), (r * .94, .003), (r, .012), (r, h * .78), (r * .93, h * .86), (r * .72, h * .92), (r * .72, h), (r * .76, h + .004)], glass, 28)
    o.location, o['ghost'] = at, True
    if fill:
        o = lathe('fill', [(0, .006), (r * .92, .006), (r * .95, .014), (r * .95, h * .78 * level), (r * .6, h * .78 * level + .008), (0, h * .78 * level + .012)], fill, 22)
        o.location = at
        for p in o.data.vertices:
            p.co.z += rnd.uniform(-.004, .004) if p.co.z > h * .3 else 0
    lathe('cork', [(0, h - .015), (r * .69, h - .015), (r * .73, h + .022), (0, h + .024)], cork, 20).location = at
    if label:
        a0 = -math.pi / 2 + rnd.uniform(-.3, .3)
        v = [((r + .0008) * math.cos(a0 + (i / 8 - .5) * 1.3) + at[0], (r + .0008) * math.sin(a0 + (i / 8 - .5) * 1.3) + at[1], at[2] + z) for z in (h * .24, h * .56) for i in range(9)]
        mesh('label', v, [(i, i + 1, i + 10, i + 9) for i in range(8)], label, True)


def bottle(at, r, h, glass, cork, liquid=None):
    prof = [(0, .004), (r * .9, .003), (r, .014), (r, h * .52), (r * .82, h * .62), (r * .32, h * .74), (r * .28, h * .94), (r * .36, h * .95), (r * .36, h * .985), (r * .28, h)]
    o = lathe('bottle', prof, glass, 26)
    o.location, o['ghost'] = at, True
    if liquid:
        lathe('liquid', [(0, .007), (r * .9, .008), (r * .95, .016), (r * .95, h * .44), (0, h * .44)], liquid, 22).location = at
    lathe('cork', [(0, h * .94), (r * .25, h * .94), (r * .29, h + .018), (0, h + .02)], cork, 14).location = at


def crystals(at, scale, mat, n=17, r=rnd):
    v, f = [], []
    for i in range(n):
        a, q = r.uniform(0, math.tau), r.random() ** .6
        h, w = scale * r.uniform(.45, 1.0) * (1.15 - .6 * q), scale * r.uniform(.09, .17)
        m = Matrix.Translation((at[0] + math.cos(a) * q * scale * .36, at[1] + math.sin(a) * q * scale * .3, at[2] - .004)) @ Euler((-math.sin(a) * q * .75, math.cos(a) * q * .75, a)).to_matrix().to_4x4()
        k = len(v)
        for z in (0, h * .76):
            v += [tuple(m @ Vector((w * math.cos(j * math.pi / 3), w * math.sin(j * math.pi / 3), z))) for j in range(6)]
        v.append(tuple(m @ Vector((w * .15, 0, h))))
        f += [(k + j, k + (j + 1) % 6, k + 6 + (j + 1) % 6, k + 6 + j) for j in range(6)] + [(k + 6 + j, k + 6 + (j + 1) % 6, k + 12) for j in range(6)]
    mesh('crystals', v, f, mat)


def top_of(objs):
    bpy.context.view_layer.update()
    return max((o.matrix_world @ Vector(c)).z for o in objs for c in o.bound_box)


def fit(name, at, turn=0, height=None, scale=1, only=None):
    """Stand a scanned model on a spot, at a height we choose."""
    objs = model(name, (0, 0, 0), turn, scale, only)
    if height:
        bpy.context.view_layer.update()
        zs = [(o.matrix_world @ Vector(c)).z for o in objs for c in o.bound_box]
        objs[0].parent.scale = (scale * height / (max(zs) - min(zs)),) * 3
    return recentre(objs, at)


def build():
    sc = reset()
    beam = scanned('beam', 'dark_wood', size=1.7, value=.34, sat=.75, rough=.12, bump=1.0, vary=.2)
    beam_y = scanned('beam_y', 'dark_wood', size=1.7, value=.34, sat=.75, rough=.12, bump=1.0, vary=.2, grain='y')
    beam_x = scanned('beam_x', 'dark_wood', size=1.7, value=.34, sat=.75, rough=.12, bump=1.0, vary=.2, grain='x')
    board = scanned('board', 'dark_wood', size=1.4, value=.42, sat=.8, rough=.15, bump=.8, vary=.2)
    table = scanned('table', 'dark_wood', size=1.2, value=.75, sat=.9, rough=0, bump=.6, vary=.1, coat=.06)
    plaster = scanned('plaster', 'plastered_wall_04', size=1.9, tint=(.60, .50, .38), rough=.2, bump=1.3)
    stone = scanned('stone', 'old_stone_wall', size=1.7, tint=(.70, .62, .54), rough=.2, bump=1.0)
    soot = scanned('soot', 'old_stone_wall', size=1.5, tint=(.10, .085, .075), rough=.3, bump=1.0)
    slate = scanned('slate', 'cobblestone_floor_04', size=2.1, value=.48, sat=.8, rough=-.08, bump=.7)
    iron = plain('iron', (.03, .029, .028), .55, .85)
    brass = plain('brass', (.62, .42, .17), .32, 1)
    twine = plain('twine', (.42, .30, .17), .9)
    plain('char', (.01, .009, .008), .9)
    lead = plain('lead', (.03, .03, .032), .65)
    wax = [plain('wax%d' % i, c, .42) for i, c in enumerate(((.80, .70, .52), (.72, .56, .36), (.50, .34, .42), (.33, .40, .30)))]
    for w in wax:
        b = w.node_tree.nodes['Principled BSDF']
        b.inputs['Subsurface Weight'].default_value, b.inputs['Subsurface Scale'].default_value = .55, .012
    mats = book_materials()
    m = dict(stone=beam_x, reveal=plaster, lip=.004, glass=old_glass(), lead=lead)
    left = lambda u, d, z: (-W - d, u, z)
    right = lambda u, d, z: (W + d, u, z)
    front = lambda u, d, z: (u, F + d, z)
    back = lambda u, d, z: (u, B - d, z)

    # -- shell: thick plastered walls, stone floor, boards on heavy beams
    box('floor', (-W - 1.2, B, -.1), (W, F + .6, 0), slate)
    wins = ((.55, 1.16, .92, 2.08),)
    wall_with_holes(front, -W, W, 0, H, [(c - h, c + h, a, z) for c, h, a, z in wins], plaster)
    tall_window(m, front, .55, 1.16, .92, 2.08, 4, [1.54], deep=.46)
    wall_with_holes(right, B, F, 0, H, [(-1.75, -.95, 1.05, 1.95)], plaster)
    tall_window(m, right, -1.35, .40, 1.05, 1.95, 2, [], deep=.42)
    HY0, HY1, HZ, HD = -.15, 1.85, 1.62, .95
    wall_with_holes(left, B, F, 0, H, [(HY0, HY1, 0, HZ)], plaster)
    wall_with_holes(back, -W, W, 0, H, [], plaster)
    mesh('ceiling', [(-W, B, H), (W, B, H), (W, F, H), (-W, F, H)], [(0, 1, 2, 3)], board)
    for i in range(-10, 11):
        box('gap', (i * .30 - .004, B, H - .006), (i * .30 + .004, F, H - .001), plain('gap', (.004, .003, .003), 1) if i == -10 else bpy.data.materials['gap'])
    for y in (-2.25, -1.1, .05, 1.2, 2.35):
        o = box('beam', (-W, -.085, -.10), (W, .085, .10), beam, .018)
        o.location = (0, y, H - .10)
        o.rotation_euler = (rnd.uniform(-.03, .03), rnd.uniform(-.008, .008), 0)
    box('spine', (-.13, B, H - .30), (.13, F, H - .08), beam_y, .022).location.x = -1.05
    for x in (-W, W):
        for y in (B + .1, F - .1):
            box('post', (x - .10, y - .10, 0), (x + .10, y + .10, H), beam_x, .02)
    for a, c in (((-W, F - .05, 0), (W, F + .02, .14)), ((W - .035, B, 0), (W + .02, F, .14)), ((-W, B - .02, 0), (W, B + .035, .14))):
        box('skirting', a, c, beam, .006)

    # -- inglenook on the left: stone cheeks, an oak bressumer, a cauldron on a crane
    box('hearthback', (-W - HD - .3, HY0 - .4, 0), (-W - HD, HY1 + .4, 2.8), soot)
    for a, b_ in ((HY0 - .4, HY0), (HY1, HY1 + .4)):
        box('cheek', (-W - HD, a, 0), (-W + .01, b_, HZ + .1), stone, .02)
        box('flue', (-W - HD - .3, a, HZ), (-W - .34, b_, 2.8), soot)
    box('throat', (-W - HD - .3, HY0 - .4, 2.7), (-W + .01, HY1 + .4, 2.8), soot)
    box('breast', (-W - .34, HY0 - .4, HZ + .28), (-W - .02, HY1 + .4, 2.8), soot)
    box('bressumer', (-W - .34, HY0 - .38, HZ - .02), (-W + .10, HY1 + .38, HZ + .28), beam_y, .03)
    box('shelf', (-W - .02, HY0 - .30, HZ + .28), (-W + .24, HY1 + .30, HZ + .325), beam_y, .008)
    box('hearthstone', (-W - HD, HY0 - .1, 0), (-W + .42, HY1 + .1, .06), stone, .015)
    before = set(bpy.data.objects)
    fire((0, 0, 0), .70)
    root = link(bpy.data.objects.new('hearth', None))
    for o in set(bpy.data.objects) - before - {root}:
        if o.parent is None:
            o.parent = root
    root.rotation_euler = (0, 0, math.pi / 2)
    root.location = (-W - .52, .85, .08)
    tube('crane', [[(-W - .80, 1.62, .06), (-W - .80, 1.62, 1.30), (-W - .52, .85, 1.30)], [(-W - .80, 1.62, .85), (-W - .62, 1.12, 1.30)]], .016, iron, 3)
    tube('chain', [[(-W - .52 + .012 * math.cos(q * 1.6), .85 + .012 * math.sin(q * 1.6), 1.30 - q * .0085) for q in range(48)]], .0045, iron, 1)
    r_ = .235
    lathe('cauldron', [(0, 0), (r_ * .45, .012), (r_ * .82, .075), (r_, .18), (r_ * .97, .26), (r_ * .80, .33), (r_ * .78, .355), (r_ * .90, .38), (r_ * .90, .395), (r_ * .76, .385), (r_ * .74, .33), (r_ * .9, .25)], iron, 48).location = (-W - .52, .85, .50)
    lathe('brew', [(0, .315), (r_ * .80, .312)], plain('brew', (.03, .07, .025), .08), 40).location = (-W - .52, .85, .50)
    tube('bail', [[(-W - .52, .85 + r_ * .93 * math.cos(t), .85 + .19 * math.sin(t)) for t in (math.pi * i / 20 for i in range(21))]], .007, iron, 2)
    for i in range(5):
        wisp((-W - .52 + .07 * math.cos(i * 2.4), .85 + .09 * math.sin(i * 2.4), .82), .62, .16, .20, 'steam', i * 1.7)
    logs = scanned('logs', 'pine_bark', size=.5, value=.30, sat=.7, rough=.2, bump=1.3)
    cut = scanned('cut', 'wood_planks', size=.5, value=.8, rough=.2)
    g = random.Random(3)
    for row in range(4):
        for i in range(5 - row):
            R = g.uniform(.045, .062)
            o = lathe('faggot', [(0, 0), (R, 0), (R * 1.02, .2), (R, .40), (0, .40)], logs, 14)
            o.data.materials.append(cut)
            for p in o.data.polygons:
                if abs(p.normal.z) > .9:
                    p.material_index = 1
            o.location, o.rotation_euler = (-W + .02 - .42, 2.14 + i * .118 + row * .059, .058 + row * .10), (0, math.pi / 2, 0)
            o.location.x = -W + .06

    flames = []

    def candles(objs, power=1.5):
        flames.extend((p, power) for p in wicks(objs))

    def group(at, sizes, power=1.3):
        for dx, dy, rad, hh, k in sizes:
            flames.append((pillar((at[0] + dx, at[1] + dy, at[2]), rad, hh, wax[k]), power))

    herb = [leafy('sage', [(.17, .19, .12), (.25, .27, .17), (.12, .14, .08)]), leafy('bay', [(.10, .13, .04), (.18, .19, .07), (.22, .17, .07)]),
            leafy('rose', [(.13, .11, .05), (.20, .15, .07), (.09, .10, .05)])]
    bloom = [leafy('lavender', [(.20, .13, .34), (.30, .20, .44), (.16, .10, .24)]), leafy('petal', [(.42, .10, .11), (.55, .20, .19), (.30, .05, .07)]),
             leafy('yarrow', [(.60, .44, .14), (.72, .58, .25), (.48, .33, .10)])]
    stem = plain('stem', (.20, .17, .08), .85)
    # -- drying overhead, tied to a pole under the beams
    tube('pole', [[(-2.0, 1.9, H - .27), (2.7, 1.86, H - .285)], [(1.9, -2.6, H - .27), (1.93, 1.0, H - .28)]], .016, beam, 3)
    g = random.Random(9)
    for i, x in enumerate((-1.85, -1.55, -1.28, -.72, -.42, -.14, .30, .62, .92, 1.30, 1.58, 1.95, 2.25, 2.55)):
        k = g.randrange(3)
        bunch((x, 1.88, H - .33), stem, herb[k], twine, g.uniform(.26, .44), g.uniform(.09, .14), g.randrange(24, 38), g.uniform(.018, .03), bloom[g.randrange(3)] if g.random() < .62 else None, g)
    for y in (-2.3, -1.9, -1.55, -1.2, -.8, -.45, -.1, .3, .65):
        bunch((1.92, y, H - .33), stem, herb[g.randrange(3)], twine, g.uniform(.26, .42), g.uniform(.09, .13), g.randrange(24, 34), g.uniform(.018, .03), bloom[g.randrange(3)] if g.random() < .6 else None, g)

    # -- worktable under the window
    T = .80
    for i in range(5):
        box('plank', (-.62, F - .82 + i * .154, T - .045), (1.76, F - .82 + i * .154 + .151, T), table, .005)
    box('apron', (-.52, F - .76, T - .16), (1.66, F - .73, T - .045), table, .004)
    for x in (-.50, 1.64):
        for y in (F - .74, F - .14):
            box('leg', (x - .04, y - .04, 0), (x + .04, y + .04, T - .045), table, .008)
    glass, green, amber = clear_glass('jarglass'), clear_glass('greenglass', (.30, .55, .34)), clear_glass('amberglass', (.80, .42, .12))
    cork, paper = plain('cork', (.38, .24, .13), .9), plain('label', (.62, .52, .36), .9)
    fills = [plain('f%d' % i, c, .85) for i, c in enumerate(((.30, .17, .34), (.16, .20, .08), (.50, .16, .07), (.62, .46, .16), (.12, .07, .04), (.55, .50, .42), (.36, .06, .07), (.10, .16, .13)))]
    group((-.40, F - .28, T), ((0, 0, .038, .17, 0), (.095, -.05, .030, .10, 1), (.02, -.11, .034, .065, 0)))
    group((1.52, F - .26, T), ((0, 0, .036, .13, 1), (.09, -.07, .032, .08, 0), (-.06, -.09, .028, .19, 2)))
    crystals((1.20, F - .30, T), .13, clear_glass('amethyst', (.52, .30, .78)))
    crystals((-.17, F - .20, T), .085, clear_glass('quartz', (.93, .92, .97)), 11)
    ob = open_book((.62, F - .50, T + .002), 6, plain('paper', (.66, .56, .40), .9), mats, rnd)
    # a mortar with its pestle
    mort = plain('mortar', (.40, .38, .35), .6)
    lathe('mortar', [(0, 0), (.050, 0), (.052, .012), (.040, .022), (.058, .05), (.072, .095), (.075, .102), (.066, .102), (.050, .055), (0, .035)], mort, 40).location = (.20, F - .52, T)
    o = lathe('pestle', [(0, 0), (.016, .004), (.018, .018), (.010, .05), (.009, .12), (.013, .145), (0, .152)], mort, 20)
    o.location, o.rotation_euler = (.215, F - .52, T + .05), (0, .62, .7)
    # incense: a stick in a brass boat, its tip alight, and a cone on a dish
    lathe('boat', [(0, 0), (.055, 0), (.075, .010), (.078, .014), (.05, .010), (0, .008)], brass, 40).location = (1.02, F - .60, T)
    tip = Vector((1.075, F - .625, T + .205))
    tube('incense', [[(1.02, F - .60, T + .008), tuple(tip)]], .0014, plain('incense', (.20, .11, .06), .95), 1)
    glow = plain('glow', (.1, .02, .01), .9, emit=(1, .22, .04), strength=14)
    lathe('tip', [(0, -.002), (.0019, 0), (.0019, .007), (0, .0095)], glow, 10).location = tip
    wisp(tuple(tip), .85, .085, .34, 'incensesmoke', 2.0)
    # a cup of tea, poured and steaming, within reach
    china = plain('china', (.62, .58, .50), .18)
    china.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value = .5
    glaze = plain('glaze', (.10, .19, .18), .22)

    def cup(at, turn=0):
        x, y, z = at
        lathe('saucer', [(0, .004), (.030, .003), (.034, .006), (.070, .016), (.076, .020), (.070, .019), (.034, .010), (0, .008)], glaze, 48).location = at
        o = lathe('cup', [(0, .010), (.022, .010), (.024, .014), (.021, .017), (.034, .035), (.041, .062), (.043, .078), (.0405, .078), (.038, .060), (.031, .036), (0, .024)], glaze, 48)
        o.location = at
        lathe('tea', [(0, .068), (.0395, .068)], plain('tea', (.16, .045, .008), .04), 40).location = at
        a = math.radians(turn)
        tube('handle', [[(x + math.cos(a) * (.036 + .026 * math.sin(t)), y + math.sin(a) * (.036 + .026 * math.sin(t)), z + .048 + .020 * math.cos(t)) for t in (math.pi * i / 14 for i in range(15))]], .0036, glaze, 3)
        for i in range(2):
            wisp((x + .008 * (i * 2 - 1), y, z + .07), .24, .055, .26, 'teasteam', i * 2.6 + turn)
    cup((.05, F - .66, T), -30)
    fit('potted_plant_04', (-.55, F + .16, .92), 20, .24)
    for x, h_, gl, liq in ((-.18, .24, green, None), (.02, .19, amber, None), (.80, .27, clear_glass('blueglass', (.20, .35, .62)), None), (1.02, .17, green, None), (1.22, .22, glass, fills[6])):
        bottle((x, F + .17, .92), h_ * .17, h_, gl, cork, liq)
    fit('potted_plant_04', (1.42, F + .16, .92), 130, .20)
    fit('wooden_stool_01', (.35, F - 1.22, 0), 15)

    # -- the right-hand wall: shelves of jars and books over a cupboard
    fit('vintage_cabinet_01', (W - .36, 1.05, 0), -90, 2.1)
    for z in (1.42, 1.80, 2.16):
        box('shelf', (W - .24, -.62 + .02, z - .035), (W - .01, .02, z), table, .005)
    for n, z in enumerate((1.42, 1.80, 2.16)):
        y = -.55
        while y < -.05:
            r_ = g.uniform(.030, .050)
            jar((W - .12, y + r_, z), r_, g.uniform(.12, .20), glass, g.choice(fills), cork, g.uniform(.5, .95), paper if g.random() < .7 else None)
            y += 2 * r_ + g.uniform(.012, .035)
    # what stands on and in the dresser
    for y, rad, hh, f_ in ((.30, .055, .19, 0), (.44, .045, .15, 5), (1.62, .05, .22, 2), (1.75, .04, .14, 3)):
        jar((W - .52, y, .90), rad, hh, glass, fills[f_], cork, .8, paper)
    group((W - .55, .66, .90), ((0, 0, .036, .16, 0), (.02, .09, .030, .09, 1), (-.05, .04, .026, .06, 2)))
    fit('brass_pot_02', (W - .54, 1.22, .90), 40, .11)
    # books: a plain case beyond the little window
    y0, y1 = B + .06, -1.98
    for z in (.08, .44, .80, 1.14, 1.46, 1.78):
        box('shelf', (W - .30, y0, z - .028), (W - .01, y1, z), table, .004)
    for y in (y0, y1):
        box('side', (W - .31, y - .018, 0), (W - .005, y + .018, 1.86), table, .006)
    for z, z2 in ((.08, .41), (.44, .77), (.80, 1.11), (1.14, 1.43)):
        shelf_books((W - .29, y1 - .02, z), -90, y1 - y0 - .04, z2 - z, .22, mats, g)
    for y, rad, hh, f_ in ((-2.10, .045, .17, 1), (-2.23, .05, .14, 4), (-2.37, .04, .19, 6), (-2.50, .05, .12, 7), (-2.68, .045, .18, 3)):
        jar((W - .16, y, 1.46), rad, hh, glass, fills[f_], cork, .85, paper)
    fit('potted_plant_04', (W - .17, -2.3, 1.78), 0, .26)
    # little lanterns hung from the beams
    for x, y, d in ((1.15, .62, .20), (-.35, -1.1, .16), (.35, 2.35, .14)):
        o = fit('brass_diya_lantern', (x, y, H - .22 - d - .30), 20, .30)
        flames.append(((x, y, H - .22 - d - .30 + .07), 1.4))
        tube('hook', [[(x, y, H - .22 - d), (x, y, H - .20)]], .003, iron, 1)
    flat_stack((-2.35, -1.75, 0), [(.05, .30, .22), (.04, .27, .20), (.06, .25, .18), (.035, .22, .16)], mats, g, 20)
    flat_stack((1.50, F - .56, T), [(.045, .26, .19), (.035, .24, .17)], mats, g, -15)

    # -- by the fire: rocking chair, a stump for the tea, a worn rug
    fit('Rockingchair_01', (-1.70, 2.22, 0), 293)
    fit('round_wooden_table_01', (-.95, 2.35, 0), 0, .58)
    bpy.context.view_layer.update()
    cup((-.98, 2.30, .582), 160)
    group((-.80, 2.46, .58), ((0, 0, .034, .12, 0), (.075, .015, .026, .07, 3)))
    rug = scanned('rug', 'wool_boucle', size=.55, tint=(.42, .13, .09), sat=.5, value=1.2, rough=.2, bump=1.2)
    band = scanned('band', 'wool_boucle', size=.55, tint=(.60, .42, .22), sat=.5, value=1.2, rough=.2, bump=1.2)
    rx, ry = -.35, .95
    for i, (rad, mt) in enumerate(((1.32, band), (1.24, rug), (.92, band), (.86, rug), (.45, band), (.39, rug))):
        lathe('rug', [(0, .006 + i * .0022), (rad - .02, .006 + i * .0022), (rad, .001 + i * .0022)], mt, 90).location = (rx, ry, 0)
    fit('spinning_wheel_01', (-2.35, -1.05, 0), 60)
    fit('wooden_broom', (-W + .22, 2.62, 0), 0)
    fit('wicker_basket_02', (-1.62, 1.28, .016), 25)
    yarn = [scanned('yarn%d' % i, 'knitted_fleece', size=.16, tint=c, sat=.3, value=1.4, bump=1.2) for i, c in enumerate(((.45, .10, .12), (.60, .50, .34), (.14, .26, .24)))]
    for (dx, dy, dz, k) in ((-.07, .02, .12, 0), (.07, -.03, .13, 1), (.0, .08, .17, 2)):
        R = .072
        lathe('yarn', [(R * math.sin(math.pi * i / 16), R - R * math.cos(math.pi * i / 16)) for i in range(17)], yarn[k], 28).location = (-1.62 + dx, 1.28 + dy, dz - .02)

    # -- the mantel shelf
    z = HZ + .326
    group((-W + .11, HY0 - .12, z), ((0, 0, .033, .15, 0), (.0, .085, .028, .09, 1)))
    group((-W + .11, HY1 + .08, z), ((0, 0, .033, .10, 2), (.01, .085, .026, .16, 0)))
    fit('mantel_clock_01', (-W + .12, .85, z), 90, .27)
    for y, h_, gl in ((.15, .20, amber), (.27, .15, green), (1.38, .22, glass), (1.52, .14, amber)):
        bottle((-W + .12, y, z), h_ * .18, h_, gl, cork, g.choice(fills))
    fit('brass_pot_01', (-W + .22, -.42, 0), 0, .30)
    fit('brass_pan_01', (-W + .20, 2.05, 1.5), 90)

    # -- behind the reader: the door, a daybed heaped with cushions and a knitted throw
    fit('large_castle_door', (1.25, B + .08, 0), 180, 2.02)
    fit('vintage_day_bed', (-1.35, B + .52, 0), 180)
    fit('throw_pillows_01', (-1.95, B + .50, .50), 20, .42)
    fit('treasure_chest', (-.02, B + .34, 0), 180, .46)
    fl = fit('vintage_oil_lamp', (.05, B + .34, .46), 0, .46)
    flames.append(((.05, B + .34, .46 + .24), 2.4))
    fit('fancy_picture_frame_01', (-1.35, B + .05, 1.45), 180, .70)
    fit('potted_plant_01', (W - .38, 2.55, 0), 40, 1.15)
    # a sixpence moon-garland in brass, strung across the window
    moons = []
    for i in range(7):
        q = i / 6
        x, z = -.30 + 1.7 * q, 2.10 - .13 * math.sin(math.pi * q)
        moons.append((x, F - .03, z))
        R, cut_ = .043, (1, .55, .1, -1, .1, .55, 1)[i]
        v, n = [], 24
        if cut_ < 0:
            pts = [(R * math.cos(math.tau * k / 40), R * math.sin(math.tau * k / 40)) for k in range(40)]
        else:
            s = 1 if i < 3 else -1
            pts = [(s * R * math.sin(math.pi * k / n), R * math.cos(math.pi * k / n)) for k in range(n + 1)] + [(s * R * (.95 - .85 * (1 - cut_) if cut_ < 1 else .72) * math.sin(math.pi * k / n), -R * math.cos(math.pi * k / n)) for k in range(1, n)]
        o = mesh('moon', [(a, d, c) for d in (0, .003) for a, c in pts], [tuple(range(len(pts))), tuple(range(len(pts), 2 * len(pts)))], brass)
        o.location = (x, F - .035, z - .055)
    tube('string', [moons], .0012, twine, 1)

    l = bpy.data.lights.new('fill', 'AREA')
    l.energy, l.color, l.size, l.size_y, l.shape = 11, (1, .56, .28), 5, 5, 'RECTANGLE'
    lo = link(bpy.data.objects.new('fill', l))
    lo.location = (0, 0, H - .32)
    lo.visible_camera = lo.visible_glossy = False
    lo['warm'] = True
    l = bpy.data.lights.new('dayfill', 'AREA')
    l.energy, l.color, l.size, l.size_y, l.shape = 1.1, OUTSIDE['tint'], 5, 5, 'RECTANGLE'
    lo = link(bpy.data.objects.new('dayfill', l))
    lo.location = (0, 0, H - .32)
    lo.visible_camera = lo.visible_glossy = False
    lo['day'] = True
    for p, w in flames:
        flame(p, w)
    return sc


OUTSIDE = dict(hdri='approaching_storm', turn=60, strength=.05, tint=(.40, .56, 1.0))
LIGHT = dict(warm=.62, ambient=.9, flash=0, day=1.9, tune=dict(sunny=dict(warm=.4, sky=1.2)))
SUN = dict(turn=28, height=36)
SEATS = [
    (0, 0, 1.2, 0, 'Middle of the room'),
    (-1.76, 2.18, 1.12, -124, 'In the rocking chair'),
    (.35, 1.70, 1.1, 0, 'On the stool, at the worktable'),
    (-.95, .95, .78, -84, 'On the rug, by the fire'),
    (-1.1, -2.2, 1.0, 24, 'On the daybed'),
    (1.5, -1.6, 1.3, -32, 'Just inside the door'),
]
