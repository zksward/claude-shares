"""Castle library: a medieval college library after dark, in the manner of Duke Humfrey's Library, Oxford."""
import math
import random

import bpy
from mathutils import Matrix, Vector

from kit import *

EYE = (0, 0, 1.25)
W, Y0, Y1 = 4.8, -5.6, 17.6       # half width, back wall, far wall
EAVES, RIDGE = 5.3, 8.2
AISLE = 1.75
PITCH = 2.7
CASES = [-1.35 + PITCH * i for i in range(-1, 7)]  # centre line of each pair of bookcases
CASE_H = 3.35
rnd = random.Random(23)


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


def build():
    reset()
    oak = dict(size=1.15, value=0.40, sat=0.75, vary=0.25, rough=0.12, bump=0.45, coat=0.08, hue=0.505)
    oak_h = scanned('oak_h', 'dark_wood', **oak)
    oak_x = scanned('oak_x', 'dark_wood', grain='x', **oak)
    oak_y = scanned('oak_y', 'dark_wood', grain='y', **oak)
    beam = scanned('beam', 'dark_wood', size=1.7, value=0.30, sat=0.65, rough=0.3, bump=0.9, vary=0.2)
    panel_m = scanned('panel', 'dark_paneled_wood', size=1.6, value=0.55, sat=0.8, rough=0.2, bump=0.6)
    stone = scanned('stone', 'castle_brick_02_white', size=2.6, tint=(.66, .58, .46), rough=0.15, bump=0.8)
    dressed = scanned('dressed', 'plastered_wall_04', size=0.9, tint=(.60, .54, .45), rough=0.25, bump=0.8, vary=0.1)
    floor = scanned('floor', 'old_wood_floor', size=2.4, value=0.42, sat=0.8, rough=-0.02, bump=0.6, coat=0.08)
    gilt = plain('giltwork', (.72, .47, .17), 0.36, 1.0)
    iron = plain('iron', (.035, .034, .034), 0.5, 0.9)
    paper = plain('paper', (.56, .46, .30), 0.9)
    lead = plain('lead', (.03, .03, .032), 0.65)
    mats = book_materials()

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

    # -- shell
    box('floor', (-W, Y0, -.1), (W, Y1, 0), floor)

    def wall_with_window(place, u0, u1, zt, cx, half, sill, spring, rise, lights, deep=.55):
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
        mesh('wall', v, f, stone)
        v, f = [], []
        ring = [(-half, sill)] + a + [(half, sill)]
        for (x, z), (x2, z2) in zip(ring, ring[1:] + ring[:1]):  # splayed reveal
            quad((cx + x, 0, z), (cx + x2, 0, z2), (cx + x2 * .92, deep, z2 - (.0 if z2 > sill else -.10)), (cx + x * .92, deep, z - (.0 if z > sill else -.10)))
        mesh('reveal', v, f, dressed)
        P = lambda u, z, d=deep - .1: tuple(place(cx + u, d, z))
        k = .93
        tube('hood', [[P(x * 1.03, z + .03, -.02) for x, z in ring]], .055, dressed)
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
        tube('mullions', lines, .055, dressed, 1)
        tube('tracery', heads, .034, dressed, 1)
        g = [P(x * k, z) for x, z in ring]
        mesh('glass', g, [tuple(range(len(g)))], glass)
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
        tube('cames', came, .005, lead, 0)
        bars = [[P(-half * k, z, deep - .13), P(half * k, z, deep - .13)] for z in [sill + .55 * j for j in range(1, int((sub - sill) / .55) + 1)]]
        tube('bars', bars, .008, iron, 0)

    edges = [Y0] + [y for y in CASES if y > Y0 + 1] + [Y1]
    for a, b in zip(edges, edges[1:]):
        for s in (-1, 1):
            half = min(.72, (b - a) / 2 - .4)
            if b - a < 1.6:
                box('pier', (s * W, a, 0), (s * (W + .5), b, EAVES), stone)
            else:
                wall_with_window(lambda u, d, z, s=s: (s * (W + d), u, z), a, b, EAVES, (a + b) / 2, half, 1.75, 3.35, half * 1.68, 2)
    wall_with_window(lambda u, d, z: (u, Y1 + d, z), -W, W, RIDGE + .3, 0, 2.1, 1.9, 3.9, 3.25, 5, .7)
    box('back', (-W, Y0 - .3, 0), (W, Y0, RIDGE + .3), stone)
    recentre(model('large_castle_door', (0, 0, 0), 180, .92), (0, Y0 + .10, 0))

    # -- roof: arched braces, purlins, and boarded panels with gilded bosses
    slope = Vector((W, 0, EAVES - RIDGE))
    for s in (-1, 1):
        mesh('ceil', [(s * (W + .3), Y0 - .2, EAVES - .18), (0, Y0 - .2, RIDGE), (0, Y1 + .4, RIDGE), (s * (W + .3), Y1 + .4, EAVES - .18)], [(0, 1, 2, 3)], panel_m)
        nx = 6
        for i in range(nx + 1):
            t = i / nx
            x, z = s * W * (1 - t), EAVES + (RIDGE - EAVES) * t
            tube('purlin', [[(x, Y0, z - .03), (x, Y1, z - .03)]], .085 if i % 3 == 0 else .040, beam, 1)
        y = Y0
        while y < Y1:
            tube('rafter', [[(s * W, y, EAVES - .03), (0, y, RIDGE - .03)]], .040, beam, 1)
            for i in range(1, nx):
                t = i / nx
                o = bpy.data.objects.get('bossmesh')
                b = lathe('bossmesh', [(.0, -.06), (.035, -.055), (.05, -.03), (.075, -.015), (.08, .0)], gilt, 10) if not o else link(bpy.data.objects.new('boss', o.data))
                b.location = (s * W * (1 - t), y, EAVES + (RIDGE - EAVES) * t - .06)
            y += PITCH / 3
    for y in CASES:
        ring = arch(W - .25, 2.6, 4.7, 22)
        for w, dz, d in ((.13, 0, .22), (.075, -.17, .15)):
            v, f = [], []
            for x, z in ring:
                n = Vector((x, 0, z - 2.6)).normalized()
                for a_, b_ in ((-w, 0), (w, 0), (w, d), (-w, d)):
                    p = Vector((x, y + a_, z + dz)) + n * b_
                    v.append(p[:])
            for i in range(len(ring) - 1):
                f += [(i * 4 + q, i * 4 + (q + 1) % 4, i * 4 + 4 + (q + 1) % 4, i * 4 + 4 + q) for q in range(4)]
            mesh('truss', v, f, beam)
        box('tie', (-1.7, y - .10, RIDGE - 1.02), (1.7, y + .10, RIDGE - .82), beam, .015)
        for s in (-1, 1):  # pierced spandrels
            for i in range(1, 7):
                t = i / 7.5
                x = s * W * (1 - t) * .98
                z1 = EAVES + (RIDGE - EAVES) * t - .05
                z0 = min(z for q, z in ring if abs(q - x) < .35)
                if z1 - z0 > .15:
                    box('strut', (x - .035, y - .05, z0), (x + .035, y + .05, z1), beam, .008)
            box('post', (s * (W - .24), y - .14, 0), (s * W, y + .14, 2.7), beam, .012)
            lathe('corbel', [(.0, 0), (.06, .02), (.10, .10), (.16, .2), (.17, .28), (0, .28)], dressed, 12).location = (s * (W - .20), y, 2.35)

    # -- bookcases, two to a stand, back to back
    depth = .30
    levels = [.10, .50, 1.14, 1.50, 1.84, 2.17, 2.49, 2.79]
    for y in CASES:
        if y < Y0 + .6:
            continue
        for s in (-1, 1):
            xa, xb = s * AISLE, s * (W - .26)
            lo, hi = min(xa, xb), max(xa, xb)
            nb = 3
            bw = (hi - lo) / nb
            box('middle', (lo, y - .012, 0), (hi, y + .012, CASE_H), oak_y)
            for z in levels + [3.09]:
                box('shelf', (lo, y - depth, z - .026), (hi, y + depth, z), oak_h, .003)
            for i in range(nb + 1):
                x = lo + i * bw
                box('upright', (x - .025, y - depth - .012, 0), (x + .025, y + depth + .012, 3.12), oak_x, .004)
            for t in (-1, 1):
                for i in range(nb):
                    for a_, z in enumerate(levels):
                        top = (levels + [3.09])[a_ + 1] - .026
                        if a_ == 1:
                            top = 1.0
                        ox = lo + i * bw + .028 if t < 0 else lo + (i + 1) * bw - .028
                        near = abs(y) < 4.5 or (t < 0)  # rows that can never be seen are left empty
                        if near:
                            shelf_books((ox, y + t * depth * .985, z), 0 if t < 0 else 180, bw - .056, top - z, .2, mats, rnd)
                # the sloping desk, and the rod that once held the chains
                v = [(lo, y + t * depth, 1.13), (hi, y + t * depth, 1.13), (hi, y + t * (depth + .40), .98), (lo, y + t * (depth + .40), .98)]
                d = mesh('desk', v, [(0, 1, 2, 3)], oak_h)
                m = d.modifiers.new('s', 'SOLIDIFY')
                m.thickness, m.offset = .03, 0
                box('lip', (lo, y + t * (depth + .39), .955), (hi, y + t * (depth + .42), 1.01), oak_h, .006)
                tube('rod', [[(lo, y + t * (depth + .03), 1.20), (hi, y + t * (depth + .03), 1.20)]], .008, iron, 1)
                for i in range(nb + 1):
                    x = lo + i * bw
                    box('leg', (x - .03, y + t * (depth + .30), 0), (x + .03, y + t * (depth + .36), .99), oak_x, .006)
                sweep('cornice', [(0, 3.09), (.02, 3.09), (.03, 3.14), (.07, 3.18), (.10, 3.24), (.13, 3.26), (.13, 3.31), (0, 3.31)], [(hi, y + t * depth), (lo, y + t * depth)] if t > 0 else [(lo, y - depth), (hi, y - depth)], oak_h).scale = (1, 1, 1)
            # The end of the stand faces the aisle: a traceried panel, a shelf-list in a frame, cresting along the top.
            x0 = xa
            e = lambda d: x0 - s * d
            box('end', (e(0), y - depth - .05, 0), (e(-.03), y + depth + .05, 3.34), oak_x, .006)
            for (za, zb) in ((.12, 1.02), (1.92, 2.98)):
                for a_ in (-1, 1):
                    ya, yb = y + a_ * .02, y + a_ * (depth + .01)
                    c, h = (ya + yb) / 2, abs(yb - ya) / 2 - .02
                    tube('blind', [[(e(.012), c + u, z) for u, z in [(-h, za)] + arch(h, zb - .28, .22, 8) + [(h, za), (-h, za)]]], .013, oak_h, 1)
                    tube('cusp', [[(e(.012), c + h * .42 * math.sin(q / 12 * math.tau) * (1 + .25 * math.cos(q / 3 * math.tau)), zb - .27 + h * .42 * math.cos(q / 12 * math.tau) * (1 + .25 * math.cos(q / 3 * math.tau))) for q in range(13)]], .008, oak_h, 1)
            for z in (.06, 1.10, 1.86, 3.06):
                box('rail', (e(.026), y - depth - .055, z - .035), (e(-.005), y + depth + .055, z + .035), oak_h, .009)
            box('frame', (e(.022), y - .17, 1.24), (e(0), y + .17, 1.74), oak_h, .006)
            box('list', (e(.026), y - .14, 1.27), (e(.02), y + .14, 1.71), paper)
            for q in range(15):
                box('ink', (e(.0268), y - .115, 1.30 + q * .025), (e(.026), y - .115 + rnd.uniform(.12, .22), 1.304 + q * .025), iron)
            for q in range(7):
                yy = y - depth + .01 + q * (2 * depth - .02) / 6
                tube('crest', [[(e(-.01), yy + u, z) for u, z in ((-.045, 3.34), (-.04, 3.40), (0, 3.47), (.04, 3.40), (.045, 3.34))]], .012, oak_h, 1)

    flames = []
    # -- lanterns on the stand ends
    for y in CASES:
        if y < Y0 + .6:
            continue
        for s in (-1, 1):
            x = s * (AISLE - .17)
            tube('bracket', [[(s * AISLE, y, 2.62), (s * (AISLE - .05), y, 2.66), (x, y, 2.63), (x, y, 2.56)], [(s * AISLE, y, 2.44), (s * (AISLE - .09), y, 2.50), (s * (AISLE - .13), y, 2.63)]], .008, iron, 1)
            objs = model('wooden_lantern_01', (x, y, 2.17), 90, .95)
            flames.append(((x - .01 * s, y, 2.16), 8.0))

    # -- the long table in the aisle, with what someone was reading
    ty0, ty1 = 2.35, 5.0
    box('top', (-.50, ty0, .735), (.50, ty1, .785), oak_h, .008)
    box('apron', (-.42, ty0 + .10, .64), (.42, ty1 - .10, .735), oak_h, .005)
    for x in (-.37, .37):
        for y in (ty0 + .16, ty1 - .16):
            lathe('leg', [(.05, 0), (.05, .06), (.03, .08), (.045, .12), (.062, .22), (.066, .30), (.045, .40), (.03, .44), (.045, .47), (.045, .64)], oak_x, 24).location = (x, y, 0)
        box('stretch', (x - .03, ty0 + .16, .07), (x + .03, ty1 - .16, .12), oak_h, .006)
    for s in (-1, 1):
        x = s * .82
        box('bench', (x - .16, ty0 + .1, .43), (x + .16, ty1 - .1, .47), oak_h, .008)
        for y in (ty0 + .4, ty1 - .4):
            box('foot', (x - .13, y - .03, 0), (x + .13, y + .03, .43), oak_x, .006)
    z = .785
    flat_stack((-.30, 2.75, z), [(.06, .33, .24), (.05, .29, .21), (.045, .26, .19), (.03, .22, .16)], mats, rnd, 14)
    flat_stack((.32, 3.3, z), [(.055, .30, .22), (.04, .26, .19)], mats, rnd, -20)
    open_book((.18, 2.72, z), -9, paper, mats, rnd)
    open_book((-.12, 3.75, z), 160, paper, mats, rnd)
    c = recentre(model('brass_candleholders', (0, 0, 0), 20, 1.15, only=[1]), (-.02, 3.18, z))
    flames += [(p, 2.6) for p in wicks(c)]
    for x, y, k in ((.33, 2.98, .95), (-.33, 4.25, 1.1), (.3, 4.5, 1.0)):
        c = recentre(model('wooden_candlestick', (0, 0, 0), 30 * k, k), (x, y, z))
        flames += [(p, 1.8) for p in wicks(c)[:1]]
    model('round_spectacles', (.02, 2.50, z + .012), 185)

    # -- hanging lanterns down the middle, and odds and ends
    for y in (6.3, 9.0, 11.7, 14.4, -2.7):
        model('lantern_chandelier_01', (0, y, 5.0), 20 * y, 1.25)
        tube('chain', [[(0, y, 5.0), (0, y, RIDGE - 1.0)]], .012, iron, 1)
        flames.append(((0, y, 3.72), 22.0))
    for y, s in ((.55, 1), (.1, -1)):
        x = s * 2.35
        for i in range(3):
            flat_stack((x + s * .33 * i, y - .1 * i, 0), [(rnd.uniform(.03, .06), rnd.uniform(.24, .32), rnd.uniform(.18, .23)) for _ in range(3 + 2 * i)], mats, rnd, 25 * i)
    ladder(oak_x, oak_h, Vector((-2.15, .18, 0)), Vector((-2.25, 1.02, 3.2)))
    for y in CASES[2:5]:  # books left open on the desks
        for s in (-1, 1):
            if rnd.random() < .8:
                open_book((s * rnd.uniform(2.1, 2.8), y - depth - .20, 1.075), 0, paper, mats, rnd, tilt=20)
    for y in CASES[1:7]:  # a candle burning at some of the desks
        for s in (-1, 1):
            if rnd.random() < .6:
                at = (s * rnd.uniform(2.3, 3.9), y - depth - .06, 1.125)
                box('stand', (at[0] - .05, at[1] - .05, 1.10), (at[0] + .05, at[1] + .04, at[2]), oak_h, .004)
                c = recentre(model('wooden_candlestick', (0, 0, 0), 77 * y, .85), at)
                flames += [(p, 3.0) for p in wicks(c)[:1]]
    c = recentre(model('marble_bust_01', (0, 0, 0), 90, 1.0), (-1.98, CASES[1] + .0, CASE_H - .02))
    c = recentre(model('marble_bust_01', (0, 0, 0), -90, 1.0), (1.98, CASES[2] + .0, CASE_H - .02))
    for p, w in flames:
        flame(p, w)
    return bpy.context.scene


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


def ladder(side, rung, foot, top):
    d = top - foot
    across = Vector((1, 0, 0)) * .21
    for s in (-1, 1):
        tube('rail', [[tuple(foot + across * s), tuple(top + across * s * .85)]], .024, side, 2)
    for i in range(1, 10):
        p = foot + d * (i / 10)
        tube('rung', [[tuple(p - across), tuple(p + across)]], .015, rung, 2)


def recentre(objs, at):
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    mid = Vector(((min(p.x for p in pts) + max(p.x for p in pts)) / 2, (min(p.y for p in pts) + max(p.y for p in pts)) / 2, min(p.z for p in pts)))
    objs[0].parent.location += Vector(at) - mid
    bpy.context.view_layer.update()
    return objs


OUTSIDE = dict(hdri='approaching_storm', turn=150, strength=0.05, tint=(.42, .60, 1.0), seen=0.10)
LIGHT = dict(warm=.85, ambient=.8, flash=0)
