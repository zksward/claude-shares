"""Dark manor: the drawing room of a great Elizabethan house at night, in the manner of Hardwick Hall, Derbyshire."""
import math
import os
import random

import bpy
from mathutils import Matrix, Vector

from kit import *

EYE = (0, 0, 1.25)
W, F, B, H = 4.7, 5.6, -5.4, 5.0       # half width, fireplace wall, door wall, ceiling
DADO = 1.18
rnd = random.Random(31)


def marble(name, base, vein, scale=1.6, rough=.16):
    """Polished stone with drifting veins."""
    m = plain(name, base, rough)
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    co = nt.nodes.new('ShaderNodeTexCoord')
    oi = nt.nodes.new('ShaderNodeObjectInfo')
    add = nt.nodes.new('ShaderNodeVectorMath')
    add.operation = 'MULTIPLY_ADD'
    add.inputs[1].default_value = (31, 17, 23)
    nt.links.new(oi.outputs['Random'], add.inputs[0])
    nt.links.new(co.outputs['Object'], add.inputs[2])
    warp = nt.nodes.new('ShaderNodeTexNoise')
    warp.inputs['Scale'].default_value, warp.inputs['Detail'].default_value = scale, 9
    nt.links.new(add.outputs[0], warp.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = .40, (*base, 1)
    e[1].position, e[1].color = .60, (*[c * .72 for c in base], 1)
    for p, k in ((.485, .15), (.500, .9), (.512, .12)):
        q = e.new(p)
        q.color = (*[x * (1 - k) + y * k for x, y in zip(base, vein)], 1)
    nt.links.new(warp.outputs[0], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], b.inputs['Base Color'])
    return m


def contrast(m, lo, hi, dark, light):
    """Re-weave a two-tone cloth in our own colours."""
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    im = next(n for n in nt.nodes if n.type == 'TEX_IMAGE' and 'diff' in n.image.filepath)
    bw = nt.nodes.new('ShaderNodeRGBToBW')
    ra = nt.nodes.new('ShaderNodeMapRange')
    ra.inputs['From Min'].default_value, ra.inputs['From Max'].default_value = lo, hi
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.inputs['A'].default_value, mix.inputs['B'].default_value = (*dark, 1), (*light, 1)
    nt.links.new(im.outputs[0], bw.inputs[0])
    nt.links.new(bw.outputs[0], ra.inputs['Value'])
    nt.links.new(ra.outputs[0], mix.inputs['Factor'])
    nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])


def tall_window(m, place, cx, half, z0, z1, nx, bars, deep=.5):
    """A square-headed stone window: mullions, transoms and small leaded panes. `place(u, d, z)`, d outwards."""
    def b(name, u0, u1, d0, d1, a, c, mat, bev=0.0):
        p, q = place(u0, d0, a), place(u1, d1, c)
        return box(name, [min(i, j) for i, j in zip(p, q)], [max(i, j) for i, j in zip(p, q)], mat, bev)
    g = deep - .12
    reveal, lip = m.get('reveal', m['stone']), m.get('lip', -.012)  # the surround stands proud of the wall, or hides just behind it
    for s in (-1, 1):
        b('jamb', cx + s * half, cx + s * (half + .3), lip, deep + .1, z0 - .3, z1 + .3, reveal)
    b('head', cx - half - .3, cx + half + .3, lip, deep + .1, z1, z1 + .3, reveal)
    b('sill', cx - half - .06, cx + half + .06, -.05, deep + .1, z0 - .09, z0, m['stone'], .012)
    lw = 2 * half / nx
    zs = [z0] + bars + [z1]
    for i in range(nx + 1):
        u = cx - half + i * lw
        for a, d in ((.062, .07), (.036, .12)):
            b('mullion', u - a, u + a, g - d, g + .08, z0, z1, m['stone'], .014)
    for z in zs:
        for a, d in ((.055, .068), (.032, .118)):
            b('transom', cx - half, cx + half, g - d, g + .08, z - a, z + a, m['stone'], .014)
    cames = []
    for i in range(nx):
        u0, u1 = cx - half + i * lw + .05, cx - half + (i + 1) * lw - .05
        for a, c in zip(zs, zs[1:]):
            a, c = a + .05, c - .05
            mesh('glass', [place(u0, g, a), place(u1, g, a), place(u1, g, c), place(u0, g, c)], [(0, 1, 2, 3)], m['glass'])['pane'] = True
            n, k = 3, max(2, round((c - a) / .19))
            for j in range(n + 1):
                u = u0 + (u1 - u0) * j / n
                cames.append([place(u, g - .003, a), place(u, g - .003, c)])
            for j in range(k + 1):
                z = a + (c - a) * j / k
                cames.append([place(u0, g - .003, z), place(u1, g - .003, z)])
    tube('cames', cames, .0055, m['lead'], 0)


def wall_with_holes(place, u0, u1, z0, z1, holes, mat):
    v, f = [], []

    def quad(a, b, c, d):
        if b - a > 1e-4 and d - c > 1e-4:
            k = len(v)
            v.extend((place(a, 0, c), place(b, 0, c), place(b, 0, d), place(a, 0, d)))
            f.append((k, k + 1, k + 2, k + 3))
    u = u0
    for a, b, c, d in sorted(holes):
        quad(u, a, z0, z1)
        quad(a, b, z0, max(z0, c))
        quad(a, b, min(z1, d), z1)
        u = b
    quad(u, u1, z0, z1)
    return mesh('wall', v, f, mat)


def fire(at, width=.62):
    """Split logs on iron dogs, a bed of embers, and the flames above them."""
    x0, y0, z0 = at
    bark = scanned('bark', 'pine_bark', size=.35, value=.16, sat=.6, rough=.2, bump=1.4)
    ember = bpy.data.materials.new('ember')
    ember.use_nodes = True
    nt = ember.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (.02, .016, .014, 1)
    no = nt.nodes.new('ShaderNodeTexNoise')
    no.inputs['Scale'].default_value, no.inputs['Detail'].default_value = 26, 5
    ra = nt.nodes.new('ShaderNodeValToRGB')
    e = ra.color_ramp.elements
    e[0].position, e[0].color = .46, (0, 0, 0, 1)
    e[1].position, e[1].color = .72, (1, .42, .08, 1)
    q = e.new(.56)
    q.color = (.8, .07, .008, 1)
    nt.links.new(no.outputs[0], ra.inputs[0])
    nt.links.new(ra.outputs[0], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = 3.2
    r = random.Random(4)
    for i in range(150):
        a, q = r.uniform(0, math.tau), r.random() ** .6
        s = r.uniform(.014, .042)
        o = box('coal', (-s, -s * r.uniform(.6, 1), -s * .7), (s, s, s * .7), ember, s * .4)
        o.location = (x0 + math.cos(a) * q * width * .55, y0 + math.sin(a) * q * .17, z0 + .02 + .07 * (1 - q) + r.uniform(0, .02))
        o.rotation_euler = [r.uniform(0, 3) for _ in range(3)]
    for (dx, dy, dz, L, R, yaw, roll) in ((0, .09, .15, .78, .062, 3, 0), (.02, -.07, .14, .72, .055, -5, 2), (-.03, .01, .245, .66, .052, 12, -5), (.10, .02, .31, .50, .040, -22, 9)):
        v, f = [], []
        n, k = 26, 22
        for i in range(n + 1):
            for j in range(k):
                t = math.tau * j / k
                rr = R * (1 + .10 * math.sin(3 * t + i * .3 + dx * 40) + .05 * math.sin(7 * t + i * .7) + r.uniform(-.03, .03))
                v.append(((i / n - .5) * L, math.cos(t) * rr, math.sin(t) * rr + .012 * math.sin(i * .35 + dz * 20)))
        f = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(n) for j in range(k)]
        f += [tuple(range(k)), tuple(n * k + j for j in range(k))]
        o = mesh('log', v, f, bark, True)
        o.data.materials.append(ember)
        for p in o.data.polygons:  # the undersides have caught
            c = p.center
            if c.z < -R * .35 and r.random() < .75 or (len(p.vertices) > 4):
                p.material_index = 1
        o.location = (x0 + dx, y0 + dy, z0 + dz)
        o.rotation_euler = (r.uniform(0, 1), math.radians(roll), math.radians(yaw))
    # tongues of flame: twisting sheets that thin towards the tip
    m = bpy.data.materials.new('blaze')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em, tr, mix = nt.nodes.new('ShaderNodeEmission'), nt.nodes.new('ShaderNodeBsdfTransparent'), nt.nodes.new('ShaderNodeMixShader')
    uv = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0, (1, .42, .10, 1)
    e[1].position, e[1].color = 1, (.8, .07, .005, 1)
    for p, c in ((.3, (1, .55, .17, 1)), (.6, (1, .30, .045, 1))):
        q = e.new(p)
        q.color = c
    def math_(op, a, b_=None, c=None):
        n = nt.nodes.new('ShaderNodeMath')
        n.operation = op
        for i, x in enumerate((a, b_, c)):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            else:
                nt.links.new(x, n.inputs[i])
        return n.outputs[0]
    nt.links.new(uv.outputs['UV'], sep.inputs[0])
    nt.links.new(sep.outputs['Y'], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], em.inputs[0])
    em.inputs['Strength'].default_value = 5
    edge = math_('SUBTRACT', 1, math_('ABSOLUTE', math_('MULTIPLY_ADD', sep.outputs['X'], 2, -1)))
    tip = math_('SUBTRACT', 1, sep.outputs['Y'])
    foot = math_('MINIMUM', 1, math_('MULTIPLY', sep.outputs['Y'], 7))
    str_ = nt.nodes.new('ShaderNodeTexNoise')
    str_.inputs['Scale'].default_value = 9
    nt.links.new(uv.outputs['Object'], str_.inputs['Vector'])
    al = math_('MULTIPLY', math_('MULTIPLY', math_('POWER', edge, 1.3), math_('POWER', tip, .8)), math_('MULTIPLY', foot, math_('MULTIPLY_ADD', str_.outputs[0], 1.6, -.15)))
    fac = math_('MINIMUM', .85, math_('MAXIMUM', 0, math_('MULTIPLY', al, 1.1)))
    nt.links.new(fac, mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    for i in range(34):
        t = r.uniform(-1, 1)
        h = (.50 - .30 * abs(t)) * r.uniform(.45, 1.15)
        w = r.uniform(.05, .11)
        ph, tw = r.uniform(0, 6), r.uniform(-1.2, 1.2)
        v, uvs = [], []
        n = 22
        for j in range(n + 1):
            q = j / n
            wid = w * (math.sin(math.pi * min(1, q * .8 + .18)) ** .8) * (1 - q) ** .55 + .001
            bend = .045 * math.sin(q * 5 + ph) * q + .02 * math.sin(q * 11 + ph)
            a = tw * q
            for k in range(7):
                s = k / 6 - .5
                v.append((bend + 2 * wid * s * math.cos(a), 2 * wid * s * math.sin(a) + .02 * math.cos(s * 3), q * h))
                uvs.append((k / 6, q))
        f = [(j * 7 + k, j * 7 + k + 1, j * 7 + 8 + k, j * 7 + 7 + k) for j in range(n) for k in range(6)]
        o = mesh('blaze', v, f, m, True, uvs)
        o.location = (x0 + t * width * .52, y0 + r.uniform(-.12, .12), z0 + .08 + .14 * r.random() * (1 - abs(t)))
        o.visible_shadow = o.visible_diffuse = False
        o['warm'] = True
    for x, z, p in ((-.17, .22, 55), (.17, .20, 55), (0, .38, 70)):
        l = bpy.data.lights.new('blaze', 'POINT')
        l.energy, l.color, l.shadow_soft_size = p, (1, .36, .09), .11
        lo = link(bpy.data.objects.new('blaze', l))
        lo.location = (x0 + x, y0 - .10, z0 + z)
        lo.visible_camera = lo.visible_glossy = False
        lo['warm'] = True
    for q in list(bpy.data.objects):  # nothing glows by daylight
        if q.name.startswith('coal'):
            q['warm'] = True


def build():
    sc = reset()
    tmp = os.environ.get('PLACE_TMP', '/tmp')
    wood = dict(size=1.0, value=.075, sat=.55, vary=.22, rough=.06, bump=.25, coat=.12, hue=.49)
    oak_h = scanned('oak_h', 'oak_h', **wood)
    oak_v = {'y': scanned('oak_vy', 'oak_h', grain='y', **wood), 'x': scanned('oak_vx', 'oak_h', grain='x', **wood)}
    damask = scanned('damask', 'floral_jacquard', size=1.15, sat=0, value=1, tint=(.62, .40, .60), rough=-.12, bump=.9)
    contrast(damask, .034, .062, (.016, .009, .018), (.135, .080, .125))
    damask.node_tree.nodes['Principled BSDF'].inputs['Sheen Weight'].default_value = .05
    floor = scanned('floor', 'herringbone_parquet', size=1.9, value=.17, sat=.75, rough=-.16, bump=.35, coat=.25)
    stone = scanned('stone', 'plastered_wall_04', size=.9, tint=(.42, .40, .38), rough=.2, bump=.8, vary=.1)
    ceiling = scanned('ceiling', 'plastered_wall_04', size=1.8, tint=(.42, .37, .33), rough=.2, bump=.5)
    velvet = scanned('velvet', 'velour_velvet', size=.5, tint=(.030, .095, .062), sat=0, value=.9, rough=.1, bump=.4, box=False)
    velvet.node_tree.nodes['Principled BSDF'].inputs['Sheen Weight'].default_value = .12
    black = marble('blackmarble', (.012, .012, .014), (.42, .40, .37), 1.3, .10)
    white = marble('whitemarble', (.50, .47, .43), (.16, .15, .15), 1.5, .20)
    gilt = plain('gilt', (.60, .39, .15), .34, 1.0)
    silver = plain('silver', (.55, .55, .54), .24, 1.0)
    iron = plain('iron', (.035, .034, .034), .5, .9)
    lead = plain('lead', (.03, .03, .032), .65)
    soot = scanned('soot', 'castle_brick_02_white', size=1.0, tint=(.07, .06, .055), rough=.3, bump=1.0)
    m = dict(stone=stone, glass=old_glass(), lead=lead)
    mats = book_materials()

    # -- shell
    box('floor', (-W, B, -.1), (W, F, 0), floor)
    left = lambda u, d, z: (-W - d, u, z)
    right = lambda u, d, z: (W + d, u, z)
    front = lambda u, d, z: (u, F + d, z)
    back = lambda u, d, z: (u, B - d, z)
    wins = (-2.9, .35, 3.6)
    for c in wins:
        tall_window(m, right, c, .98, .62, 4.35, 3, [2.15, 3.3])
    wall_with_holes(right, B, F, 0, H, [(c - .98, c + .98, .62, 4.35) for c in wins], damask)
    wall_with_holes(left, B, F, 0, H, [], damask)
    fw, fh = .82, 1.22
    wall_with_holes(front, -W, W, 0, H, [(-fw, fw, 0, fh), (-3.75, -2.35, .62, 4.35), (2.35, 3.75, .62, 4.35)], damask)
    for c in (-3.05, 3.05):
        tall_window(m, front, c, .70, .62, 4.35, 2, [2.15, 3.3])
    wall_with_holes(back, -W, W, 0, H, [(-1.0, 1.0, 0, 3.0)], damask)

    # -- low panelling between the windows
    def panels(place, u0, u1, axis, z1=DADO):
        n = max(1, round((u1 - u0) / .62))
        w = (u1 - u0) / n

        def b(name, a0, a1, d, c0, c1, mat, bev):
            p, q = place(a0, 0, c0), place(a1, -d, c1)
            box(name, [min(i, j) for i, j in zip(p, q)], [max(i, j) for i, j in zip(p, q)], mat, bev)
        b('ground', u0, u1, .012, 0, z1, oak_v[axis], 0)
        for i in range(n + 1):
            u = u0 + i * w
            b('stile', max(u0, u - .05), min(u1, u + .05), .038, .2, z1, oak_v[axis], .005)
        for i in range(n):
            a, c = u0 + i * w + .05, u0 + (i + 1) * w - .05
            for z in (.22, z1 - .05):
                b('rail', a, c, .036, z - .05, z + .05, oak_h, .005)
            for k, dd in ((0, .030), (.014, .021)):
                for p in ((a + k, a + k + .014, .27 + k, z1 - .10 - k), (c - k - .014, c - k, .27 + k, z1 - .10 - k), (a + k, c - k, .27 + k, .284 + k), (a + k, c - k, z1 - .114 - k, z1 - .10 - k)):
                    b('bead', p[0], p[1], dd, p[2], p[3], oak_v[axis], .004)
            b('raised', a + .075, c - .075, .026, .27 + .075, z1 - .175, oak_v[axis], .011)
        b('skirting', u0, u1, .05, 0, .17, oak_h, .008)
        b('cap', u0, u1, .07, z1, z1 + .045, oak_h, .012)
        b('capbead', u0, u1, .05, z1 - .025, z1, oak_h, .008)
    panels(left, B, F, 'x')
    ed = [B] + [c + s * 1.14 for c in wins for s in (-1, 1)] + [F]
    for a, c in zip(ed[::2], ed[1::2]):
        panels(right, a, c, 'x')
    for c in wins:
        panels(right, c - 1.14, c + 1.14, 'x', .48)
    for s in (-1, 1):
        a, c = sorted((s * 1.42, s * 2.20))
        panels(front, a, c, 'y')
        a, c = sorted((s * 2.20, s * 3.90))
        panels(front, a, c, 'y', .48)
        a, c = sorted((s * 3.90, s * W))
        panels(front, a, c, 'y')
        a, c = sorted((s * 1.16, s * W))
        panels(back, a, c, 'y')
    loop = [(W, F), (-W, F), (-W, B), (W, B)]
    sweep('cornice', [(0, 4.52), (.03, 4.52), (.04, 4.58), (.09, 4.61), (.10, 4.68), (.17, 4.74), (.24, 4.80), (.26, 4.87), (.32, 4.89), (.32, H)], loop, oak_h, closed=True)
    sweep('gilding', [(.095, 4.615), (.108, 4.625), (.108, 4.668), (.10, 4.68)], loop, gilt, closed=True)
    # a carved frieze of dentils
    v = []
    for k in range(int(2 * W / .16)):
        for y, s in ((F, -1), (B, 1)):
            x = -W + .08 + k * .16
            box('dentil', (x - .04, y, 4.44), (x + .04, y + s * .07, 4.52), oak_h, .008)
    for k in range(int((F - B) / .16)):
        for x, s in ((W, -1), (-W, 1)):
            y = B + .08 + k * .16
            box('dentil', (x, y - .04, 4.44), (x + s * .07, y + .04, 4.52), oak_h, .008)

    # -- ceiling: ribbed plaster in the Elizabethan manner, lozenges and quatrefoils with pendants
    box('ceil', (-W, B, H), (W, F, H + .1), ceiling)
    ribs = []
    P = 1.567
    nx, ny = 6, 7
    y0 = (F + B) / 2 - ny * P / 2
    for i in range(nx):
        for j in range(ny):
            cx, cy = -W + P * (i + .5), y0 + P * (j + .5)
            h = P / 2
            ribs.append([(cx + h * a, cy + h * b, H) for a, b in ((1, 0), (0, 1), (-1, 0), (0, -1), (1, 0))])
            q = h * .42
            ribs.append([(cx + q * math.sin(t) * (1 + .33 * math.cos(4 * t)), cy + q * math.cos(t) * (1 + .33 * math.cos(4 * t)), H) for t in [math.tau * k / 48 for k in range(49)]])
            for a, b in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
                ribs.append([(cx + a * q * .48, cy + b * q * .48, H), (cx + a * h * .5, cy + b * h * .5, H)])
            lathe('boss', [(.0, -.11), (.016, -.10), (.022, -.085), (.012, -.07), (.035, -.05), (.075, -.02), (.085, 0)], ceiling, 16).location = (cx, cy, H)
    ribs = [[(x, max(B, min(F, y)), z) for x, y, z in r] for r in ribs]
    tube('ribs', ribs, .040, ceiling, 2)
    tube('ribs', ribs, .075, ceiling, 1).location.z = .045

    # -- the chimneypiece: black marble with white, and a great gilt mirror above
    d = .34
    for s in (-1, 1):
        a, c = sorted((s * fw, s * (fw + .44)))
        box('plinth', (a - .02, F - d - .05, 0), (c + .02, F, .20), black, .01)
        box('pier', (a, F - d + .06, .20), (c, F, 1.34), black, .006)
        box('inlay', (a + .11, F - d + .046, .30), (c - .11, F - d + .065, 1.10), white, .006)
        x = s * (fw + .22)
        for sx in (-.135, .135):
            lathe('column', [(.062, .20), (.062, .225), (.070, .235), (.070, .25), (.056, .27), (.052, .29), (.054, .6), (.046, 1.13), (.052, 1.14), (.052, 1.155), (.045, 1.165), (.050, 1.20), (.072, 1.235), (.072, 1.26)], white, 32).location = (x + sx, F - d + .015, 0)
        box('cap', (a - .015, F - d - .06, 1.26), (c + .015, F, 1.34), black, .012)
        box('cheek', (min(s * fw, s * (fw + .02)), F, 0), (max(s * fw, s * (fw + .02)), F + .62, fh), soot)
        box('dog', (s * .36 - .02, F - .05, .02), (s * .36 + .02, F + .42, .055), iron, .006)
        lathe('andiron', [(.05, .0), (.045, .03), (.018, .05), (.015, .16), (.034, .19), (.034, .22), (.015, .25), (.013, .40), (.030, .43), (.046, .47), (.046, .50), (.028, .54), (.008, .57), (.0, .59)], gilt, 24).location = (s * .42, F - .09, .055)
    box('fireback', (-fw, F + .60, 0), (fw, F + .64, fh + .2), soot)
    box('hood', (-fw, F, fh), (fw, F + .62, fh + .03), soot)
    box('hearth', (-fw, F, -.02), (fw, F + .62, .02), soot)
    box('lintel', (-fw - .02, F - d + .06, fh), (fw + .02, F + .02, 1.62), black, .006)
    box('entab', (-fw - .46, F - d + .02, 1.34), (fw + .46, F, 1.62), black, .008)
    box('tablet', (-.62, F - d + .004, 1.385), (.62, F - d + .03, 1.575), white, .008)
    sc_ = []
    for s in (-1, 1):  # scrolling leaves on the tablet, meeting at a coiled serpent
        for k in range(3):
            c0 = s * (.17 + k * .17)
            sc_.append([(c0 + s * .062 * (1 - t / 34) * math.cos(t * .33 + k), F - d - .002, 1.48 + .062 * (1 - t / 34) * math.sin(t * .33 + k) * (-1) ** k) for t in range(30)])
    sc_.append([(.062 * (1 - t / 60) * math.sin(t * .28), F - d - .004, 1.445 + .075 * t / 46 + .025 * math.cos(t * .28)) for t in range(46)])
    tube('carving', sc_, .0095, white, 2)
    for k, (o, z0, z1) in enumerate(((.04, 1.62, 1.66), (.09, 1.66, 1.69), (.13, 1.69, 1.745))):
        box('mantel', (-fw - .46 - o, F - d + .02 - o, z0), (fw + .46 + o, F, z1), black, .012)
    box('hearthstone', (-1.55, F - 1.05, 0), (1.55, F, .035), black, .012)
    fire((0, F + .24, .04))
    # mirror
    mz0, mz1, mw = 1.93, 3.85, .82
    glass = plain('mirror', (.62, .62, .60), .035, 1.0)
    mesh('mirror', [(-mw, F - .05, mz0), (mw, F - .05, mz0), (mw, F - .02, mz1), (-mw, F - .02, mz1)], [(0, 1, 2, 3)], glass)
    ring = [(-mw, mz0), (mw, mz0), (mw, mz1), (-mw, mz1)]
    fr = [[(x * k, F - .06 - dd, (z - 2.89) * (1 + (k - 1) * .85) + 2.89) for x, z in ring + ring[:1]] for k, dd in ((1, .0), (1.045, .02), (1.13, .01))]
    for p, r in zip(fr, (.016, .036, .022)):
        tube('frame', [p + p[1:2]], r, gilt, 3)
    box('frameback', (-mw * 1.16, F - .05, mz0 - .13), (mw * 1.16, F - .005, mz1 + .13), oak_h, .01)
    leaf = []
    r_ = random.Random(2)
    for q in range(60):  # carved acanthus running round the frame
        t = q / 60 * 4
        i, fz = int(t), t % 1
        (xa, za), (xb, zb) = ring[i], ring[(i + 1) % 4]
        x, z = xa + (xb - xa) * fz, za + (zb - za) * fz
        x, z = x * 1.085, (z - 2.89) * 1.07 + 2.89
        a = math.atan2(zb - za, xb - xa) + (.7 if q % 2 else -.7)
        leaf.append([(x + .058 * (u / 12) * math.cos(a + u * .14 * (1 if q % 2 else -1)), F - .085 - .012 * math.sin(u / 12 * math.pi), z + .058 * (u / 12) * math.sin(a + u * .14 * (1 if q % 2 else -1))) for u in range(13)])
    for s in (-1, 1):  # and the cresting
        for k in range(4):
            c0, rr = .12 + k * .17, .115 - .014 * k
            leaf.append([(s * (c0 + rr * (1 - t / 40) * math.cos(t * .28 + 2.4)), F - .08, mz1 + .17 + rr * .5 + rr * (1 - t / 40) * math.sin(t * .28 + 2.4)) for t in range(34)])
    leaf.append([(.10 * math.cos(t), F - .08, mz1 + .29 + .13 * math.sin(t)) for t in [math.tau * k / 24 for k in range(25)]])
    tube('acanthus', leaf, .0125, gilt, 2)

    # -- curtains
    pelmet = []
    def curtains(place, c, half, seed, turn):
        for s in (-1, 1):
            a, b = sorted((s * (half - .10), s * (half + .42)))
            o = drape('curtain', a, b, 0, .012, 4.36, velvet, 5, .07, seed=seed + s)
            if turn:
                o.rotation_euler = (0, 0, -math.pi / 2)
                o.location = (W - .16, c, 0)
            else:
                o.location = (c, F - .16, 0)
        p = [place(c - half - .55, -.16, 4.39), place(c + half + .55, -.16, 4.39)]
        tube('pole', [p], .022, gilt, 3)
        for q in p:
            bpy.ops.mesh.primitive_uv_sphere_add(radius=.045, location=q)
            bpy.context.object.data.materials.append(gilt)
    for i, c in enumerate(wins):
        curtains(right, c, .98, 10 * i, True)
    for i, c in enumerate((-3.05, 3.05)):
        curtains(front, c, .70, 50 + 10 * i, False)

    # -- doors at the back
    for s in (-1, 1):
        a, c = sorted((s * .0015, s * 1.0))
        box('leaf', (a, B - .06, 0), (c, B - .01, 3.0), oak_v['y'], .004)
        for z0, z1 in ((.18, .95), (1.08, 2.05), (2.18, 2.86)):
            box('dpanel', (a + .13, B - .02, z0), (c - .13, B + .012, z1), oak_v['y'], .02)
            tube('dbead', [[(a + .11, B, z0 - .02), (c - .11, B, z0 - .02), (c - .11, B, z1 + .02), (a + .11, B, z1 + .02), (a + .11, B, z0 - .02)]], .009, gilt, 1)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.032, location=(s * .075, B + .045, 1.05))
        bpy.context.object.data.materials.append(silver)
        a, c = sorted((s * 1.0, s * 1.16))
        box('architrave', (a, B - .05, 0), (c, B + .07, 3.16), oak_v['y'], .012)
    box('overdoor', (-1.16, B - .05, 3.0), (1.16, B + .07, 3.16), oak_h, .012)
    box('overcap', (-1.28, B - .05, 3.16), (1.28, B + .15, 3.24), oak_h, .014)

    # -- portraits: dark, varnished, gilt-framed, hung close along the left wall
    for z, u, k in ((2.75, -4.35, 2.1), (2.55, -2.95, 1.55), (2.75, -1.35, 2.2), (2.5, .1, 1.5), (2.75, 1.62, 2.15), (2.55, 3.1, 1.55), (2.75, 4.45, 1.9)):
        nme = 'fancy_picture_frame_0%d' % (1 if k > 1.6 else 2)
        recentre(model(nme, (0, 0, 0), 90, k), (-W + .05, u, z - .45 * k * .8))
    for x in (-3.0, 3.0):
        recentre(model('fancy_picture_frame_01', (0, 0, 0), 180, 2.1), (x, B + .05, 2.0))
    for mm in bpy.data.materials:
        if mm.name.startswith('fancy_picture_frame') and mm.name.endswith('canvas'):
            nt = mm.node_tree
            b = nt.nodes['Principled BSDF']
            l = b.inputs['Base Color'].links
            if l:
                hsv = nt.nodes.new('ShaderNodeHueSaturation')
                hsv.inputs['Saturation'].default_value, hsv.inputs['Value'].default_value = .75, .36
                nt.links.new(l[0].from_socket, hsv.inputs['Color'])
                nt.links.new(hsv.outputs[0], b.inputs['Base Color'])

    # -- furniture round the fire
    flames = []

    def top_of(objs):
        bpy.context.view_layer.update()
        return max((o.matrix_world @ Vector(c)).z for o in objs for c in o.bound_box)

    def candelabrum(at, turn, k, p):
        c = recentre(model('brass_candleholders', (0, 0, 0), turn, k, only=[1]), at)
        flames.extend((q, p) for q in wicks(c))
    recentre(model('Sofa_01', (0, 0, 0), 90, 1.18), (-2.05, 3.05, 0))
    recentre(model('ArmChair_01', (0, 0, 0), -62, 1.05), (1.95, 3.45, 0))
    recentre(model('ArmChair_01', (0, 0, 0), -108, 1.05), (2.0, 2.05, 0))
    t = recentre(model('gothic_coffee_table', (0, 0, 0), 0, .80), (0, 2.85, 0))
    z = top_of(t)
    recentre(model('chess_set', (0, 0, 0), 20, .72), (-.18, 2.70, z))
    candelabrum((.32, 3.12, z), 25, .85, 2.4)
    recentre(model('ornate_medieval_dagger', (0, 0, 0), 0, 1), (0, 0, -5))
    flat_stack((.30, 2.62, z), [(.045, .26, .19), (.035, .23, .165)], mats, rnd, 20)
    # consoles under the portraits
    for y, kind in ((-1.35, 0), (1.62, 1)):
        c = recentre(model('ClassicConsole_01', (0, 0, 0), 90, 1.0), (-W + .36, y, 0))
        z = top_of(c)
        if kind:
            candelabrum((-W + .34, y - .5, z), 75, 1.05, 3.4)
            candelabrum((-W + .34, y + .5, z), 105, 1.05, 3.4)
            recentre(model('mantel_clock_01', (0, 0, 0), 90, 1.0), (-W + .30, y, z))
        else:
            candelabrum((-W + .34, y + .48, z), 90, 1.05, 3.4)
            recentre(model('marble_bust_01', (0, 0, 0), 90, .95), (-W + .32, y - .1, z))
            recentre(model('antique_ceramic_vase_01', (0, 0, 0), 30, .9), (-W + .32, y - .55, z))
    for s in (-1, 1):  # on the mantel
        candelabrum((s * 1.05, F - .22, 1.745), 180 + 10 * s, .95, 2.8)
    recentre(model('horse_statue_01', (0, 0, 0), 160, 1.2), (-.48, F - .24, 1.745))
    recentre(model('antique_ceramic_vase_01', (0, 0, 0), 60, .52), (.50, F - .23, 1.745))
    s_ = recentre(model('side_table_tall_01', (0, 0, 0), 0, .85), (2.62, 2.75, 0))
    z = top_of(s_)
    recentre(model('wine_bottles_01', (0, 0, 0), 0, 1, only=None), (2.70, 2.80, -9))
    c = recentre(model('wooden_candlestick', (0, 0, 0), 0, 1.0), (2.60, 2.84, z))
    flames.extend((p, 2.4) for p in wicks(c)[:1])
    flat_stack((2.60, 2.66, z), [(.04, .21, .15), (.03, .19, .14)], mats, rnd, 80)

    # -- the long table behind, where nobody sits for long
    tb = -3.3
    box('ttop', (-2.3, tb - .55, .74), (2.3, tb + .55, .80), oak_h, .012)
    box('tapron', (-2.15, tb - .45, .63), (2.15, tb + .45, .74), oak_h, .006)
    for x in (-1.95, 0, 1.95):
        for y in (-.36, .36):
            lathe('tleg', [(.07, 0), (.07, .07), (.035, .10), (.05, .15), (.085, .28), (.088, .36), (.05, .46), (.035, .49), (.06, .53), (.06, .64)], oak_v['x'], 28).location = (x, tb + y, 0)
        box('tstretch', (x - .04, tb - .4, .07), (x + .04, tb + .4, .12), oak_h, .008)
    box('tstretch', (-2.0, tb - .035, .07), (2.0, tb + .035, .12), oak_h, .008)
    for x, a in ((-1.2, 0), (0, 14), (1.2, 40)):
        candelabrum((x, tb, .80), a, 1.1, 3.4)
    flat_stack((.62, tb - .1, .80), [(.06, .31, .23), (.05, .28, .2), (.04, .24, .17)], mats, rnd, 12)
    # -- the chandelier
    for y in (.95,):
        c = model('Chandelier_01', (0, y, 0), 15, 2.0)
        bpy.context.view_layer.update()
        hi = top_of(c)
        c[0].parent.location.z += 3.98 - hi
        bpy.context.view_layer.update()
        tube('chain', [[(0, y, 3.95), (0, y, H)]], .012, gilt, 1)
        globals()['_chand'] = c
        pts = lamp_tips(c)
        print('chandelier lights', len(pts))
        flames.extend((p, 4.2) for p in pts)

    # -- carpet
    path = tmp + '/rug4.jpg'
    if not os.path.exists(path):
        import storm_window
        storm_window.rug_image(path)
    ru = scanned('rugm', 'velour_velvet', size=.4, box=False, bump=.8, rough=.3)
    nt = ru.node_tree
    im = nt.nodes.new('ShaderNodeTexImage')
    im.image = bpy.data.images.load(path)
    hsv = nt.nodes.new('ShaderNodeHueSaturation')
    hsv.inputs['Hue'].default_value, hsv.inputs['Saturation'].default_value, hsv.inputs['Value'].default_value = .87, .55, .62
    nt.links.new(im.outputs[0], hsv.inputs['Color'])
    nt.links.new(hsv.outputs[0], nt.nodes['Principled BSDF'].inputs['Base Color'])
    x, y = 2.55, 1.75
    mesh('rug', [(-x, -y, .012), (x, -y, .012), (x, y, .012), (-x, y, .012)], [(0, 1, 2, 3)], ru, False, [(0, 0), (0, 1), (1, 1), (1, 0)]).location = (0, 2.55, 0)
    box('rugedge', (-x, 2.55 - y, 0), (x, 2.55 + y, .0115), velvet)

    # -- the seats are covered in a dark stuff, not the scan's pale linen: only the bright part of the scan is dyed
    for mm in bpy.data.materials:
        if mm.name in ('Sofa_01', 'Armchair_01'):
            nt = mm.node_tree
            b = nt.nodes['Principled BSDF']
            src = b.inputs['Base Color'].links[0].from_socket
            bw = nt.nodes.new('ShaderNodeRGBToBW')
            step = nt.nodes.new('ShaderNodeMapRange')
            step.inputs['From Min'].default_value, step.inputs['From Max'].default_value = .10, .20
            dye = nt.nodes.new('ShaderNodeMix')
            dye.data_type, dye.blend_type = 'RGBA', 'MULTIPLY'
            dye.inputs['Factor'].default_value = 1
            dye.inputs['B'].default_value = (.045, .115, .085, 1)
            mix = nt.nodes.new('ShaderNodeMix')
            mix.data_type = 'RGBA'
            nt.links.new(src, bw.inputs[0])
            nt.links.new(bw.outputs[0], step.inputs['Value'])
            nt.links.new(src, dye.inputs['A'])
            nt.links.new(step.outputs[0], mix.inputs['Factor'])
            nt.links.new(src, mix.inputs['A'])
            nt.links.new(dye.outputs['Result'], mix.inputs['B'])
            nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
            b.inputs['Sheen Weight'].default_value = .15

    # -- the grounds: a clipped yew hedge with topiary, black against the sky
    yew = plain('yew', (.004, .006, .005), 1.0)
    for a, b_ in (((W + 9, -40, -1), (W + 10, 40, 2.3)), ((-40, F + 9, -1), (40, F + 10, 2.3))):
        box('hedge', a, b_, yew)
    g = random.Random(8)
    for k in range(-6, 7):
        for x, y in ((W + 9.3, k * 3.1), (k * 3.1, F + 9.3)):
            q = g.uniform(.8, 1.2)
            lathe('topiary', [(.62, 0), (.66 * q, 2.2), (.80, 2.6), (.62, 3.3), (.36, 4.0 * q), (.12, 4.6 * q), (0, 4.75 * q)], yew, 18).location = (x, y, 0)
    # What the walls pass back and forth beyond the bounces we trace.
    l = bpy.data.lights.new('fill', 'AREA')
    l.energy, l.color, l.size, l.size_y, l.shape = 26, (1, .56, .28), 7.5, 9, 'RECTANGLE'
    lo = link(bpy.data.objects.new('fill', l))
    lo.location = (0, 0, H - .3)
    lo.visible_camera = lo.visible_glossy = False
    lo['warm'] = True
    for p, w in flames:
        flame(p, w)
    return sc


def lamp_tips(objs):
    """Where the candles of the chandelier end: the highest point of each separate cluster around the ring."""
    tops = []
    for o in objs:
        lit = [i for i, m in enumerate(o.data.materials) if m and 'lamps' in m.name]
        ids = {v for p in o.data.polygons if p.material_index in lit for v in p.vertices}
        pts = sorted((o.matrix_world @ o.data.vertices[v].co for v in ids), key=lambda p: -p.z)
        for p in pts:
            if all((p.xy - q.xy).length > .09 for q in tops):
                tops.append(p.copy())
    return tops


OUTSIDE = dict(hdri='approaching_storm', turn=60, strength=0.05, tint=(.40, .56, 1.0))
LIGHT = dict(warm=.8, ambient=.9, flash=0)
SUN = dict(turn=70, height=33)  # where the sun stands in the bright moods: degrees right of straight ahead, and up
SEATS = [
    (0, 0, 1.25, 0, 'Middle of the carpet'),
    (-1.95, 3.0, 1.12, 42, 'On the sofa'),
    (1.85, 3.4, 1.15, -42, 'In the fireside chair'),
    (.95, 4.35, .8, -24, 'On the hearth rug'),
    (3.55, .35, 1.2, 60, 'By the tall windows'),
    (-1.0, -2.35, 1.25, 8, 'At the long table'),
]
