"""Storm window: a panelled reading room in an old house, with a wide mullioned window onto a thunderstorm."""
import math
import os
import random

import bpy
from mathutils import Matrix, Vector

from kit import *

EYE = (0, 0, 1.25)
R, F, B, H = 3.1, 3.1, -2.7, 3.05        # room: half width, front, back, ceiling
WX, WZ0, WZ1, DEEP = 2.13, 0.52, 2.62, 0.62  # window opening and the depth of its recess
rnd = random.Random(11)


def rug_image(path):
    """A worn Persian-style rug, drawn once and used as a texture."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    W, Hh = 1200, 1800
    red, navy, cream, gold, rust = (82, 26, 20), (26, 27, 36), (138, 116, 84), (112, 78, 42), (98, 46, 30)
    im = Image.new('RGB', (W, Hh), red)
    d = ImageDraw.Draw(im)
    r = random.Random(3)

    def rosette(x, y, s, a, b, c, n=8):
        for ring, col in ((1, a), (0.72, b), (0.42, c)):
            for k in range(n):
                t = math.tau * k / n + (0 if ring != 0.72 else math.pi / n)
                q = s * ring
                d.ellipse([x + math.cos(t) * q * .55 - q * .33, y + math.sin(t) * q * .55 - q * .33, x + math.cos(t) * q * .55 + q * .33, y + math.sin(t) * q * .55 + q * .33], fill=col)
        d.ellipse([x - s * .18, y - s * .18, x + s * .18, y + s * .18], fill=gold)

    for q, col in ((0, navy), (26, cream), (34, navy), (150, cream), (158, rust), (196, gold), (202, red)):
        d.rectangle([q, q, W - q, Hh - q], fill=col)
    for i in range(9):
        x = 92 + i * (W - 184) / 8
        for y in (92, Hh - 92):
            rosette(x, y, 44, rust, cream, navy)
    for i in range(1, 13):
        y = 92 + i * (Hh - 184) / 13
        for x in (92, W - 92):
            rosette(x, y, 44, rust, cream, navy)
    for x0 in range(230, W - 220, 74):
        for y0 in range(230, Hh - 220, 74):
            j = ((x0 // 74) + (y0 // 74)) % 2
            rosette(x0 + 10, y0 + 10, 17 if j else 11, navy if j else rust, gold if j else cream, red, 6)
    cx, cy = W / 2, Hh / 2
    for s, col in ((1, navy), (.93, gold), (.90, navy), (.62, cream), (.585, rust), (.3, navy)):
        pts = []
        for k in range(240):
            t = math.tau * k / 240
            q = s * (1 + .07 * abs(math.sin(8 * t)))
            pts.append((cx + math.cos(t) * 330 * q, cy + math.sin(t) * 500 * q))
        d.polygon(pts, fill=col)
    for k in range(16):
        t = math.tau * k / 16
        rosette(cx + math.cos(t) * 245, cy + math.sin(t) * 385, 34, rust, cream, gold, 6)
    for k in range(8):
        t = math.tau * k / 8 + .2
        rosette(cx + math.cos(t) * 140, cy + math.sin(t) * 215, 40, navy, gold, cream, 7)
    rosette(cx, cy, 95, gold, cream, rust, 10)
    # Fill the field and border with small sprigs, none quite alike.
    for _ in range(420):
        x, y = r.uniform(216, W / 2 - 8), r.uniform(216, Hh / 2 - 8)
        base = im.getpixel((int(x), int(y)))
        if base not in (red, navy, rust):
            continue
        c = r.choice([gold, rust if base != rust else navy, cream, navy if base != navy else rust])
        c = tuple(int(v * r.uniform(.55, .9)) for v in c)
        if r.random() < .45:
            rosette(x, y, r.uniform(7, 12), c, r.choice([cream, gold]), base, 5)
            continue
        t, q = r.uniform(0, math.tau), r.uniform(8, 17)  # a curled stem with paired leaves
        pts = [(x + math.cos(t + i * .16) * q * i / 3, y + math.sin(t + i * .16) * q * i / 3) for i in range(7)]
        d.line(pts, fill=c, width=2)
        for i, (px, py) in enumerate(pts[1:]):
            o = t + i * .16 + (1.2 if i % 2 else -1.2)
            lx, ly = px + math.cos(o) * 6, py + math.sin(o) * 6
            d.ellipse([lx - 4, ly - 3, lx + 4, ly + 3], fill=c)
    def scroll(x, y, t, q, col):  # a spiralling stem with buds, the backbone of the pattern
        pts = [(x + math.cos(t + i * .23) * q * (1 - i / 30), y + math.sin(t + i * .23) * q * (1 - i / 30)) for i in range(28)]
        d.line(pts, fill=col, width=4)
        for i in range(2, 28, 4):
            d.ellipse([pts[i][0] - 6, pts[i][1] - 6, pts[i][0] + 6, pts[i][1] + 6], fill=cream if i % 8 == 2 else gold)
    for i in range(7):
        scroll(270 + i * 47, 262 + (i % 2) * 40, i * 2.1, 44, gold if i % 2 else navy)
        scroll(262 + (i % 2) * 40, 300 + i * 88, i * 1.7, 46, navy if i % 2 else gold)
    for i in range(26):
        for q in (170, 14):
            d.ellipse([q, 40 + i * 36, q + 9, 49 + i * 36], fill=navy if q > 100 else gold)
            d.ellipse([40 + i * 24, q, 49 + i * 24, q + 9], fill=navy if q > 100 else gold)
    quarter = im.crop((0, 0, W // 2, Hh // 2))
    im.paste(quarter.transpose(Image.FLIP_LEFT_RIGHT), (W // 2, 0))
    im.paste(im.crop((0, 0, W, Hh // 2)).transpose(Image.FLIP_TOP_BOTTOM), (0, Hh // 2))
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(1.1))).astype('f4')
    g = np.random.default_rng(1)
    # Hand-knotted lines are never straight, and dyes shift from one batch of wool to the next.
    yy, xx = np.mgrid[0:Hh, 0:W]
    xx = xx + 2.5 * np.sin(yy / 97) + np.sin(yy / 31 + xx / 200)
    yy = yy + 2.5 * np.sin(xx / 113 + 1) + np.sin(xx / 37)
    a = a[yy.astype(int).clip(0, Hh - 1), xx.astype(int).clip(0, W - 1)]
    a *= (1 + .16 * np.sin(np.arange(Hh) / 71 + 2 * np.sin(np.arange(Hh) / 190)))[:, None, None]
    a = a * .80 + a.mean(-1, keepdims=True) * .20
    a *= 1 + .10 * g.standard_normal((Hh, 1, 1)) * .6 + .10 * g.standard_normal((Hh, W, 1)) * .8
    fade = np.asarray(Image.fromarray((g.random((9, 6)) * 255).astype('u1')).resize((W, Hh), Image.BICUBIC)).astype('f4')[..., None] / 255
    a = a * (.72 + .5 * fade)
    Image.fromarray(a.clip(0, 255).astype('u1')).save(path, quality=92)


def build():
    sc = reset()
    tmp = os.environ.get('PLACE_TMP', '/tmp')
    wood = dict(size=.95, value=0.150, sat=0.95, vary=0.16, rough=0.16, bump=0.25, coat=0.04, hue=0.482)
    oak_h = scanned('oak_h', 'oak_h', **wood)
    oak_v = {'y': scanned('oak_vy', 'oak_h', grain='y', **wood), 'x': scanned('oak_vx', 'oak_h', grain='x', **wood)}
    beam = scanned('beam', 'dark_wood', size=1.6, value=0.26, sat=0.6, rough=0.3, bump=0.9, vary=0.2)
    stone = scanned('stone', 'plastered_wall_04', size=0.9, tint=(.60, .56, .49), rough=0.25, bump=0.8, vary=0.12)
    plaster = scanned('plaster', 'plastered_wall_04', size=2.2, tint=(.78, .66, .50), rough=0.2, bump=0.5)
    floor = scanned('floor', 'herringbone_parquet', size=1.5, value=0.36, sat=0.9, rough=0.02, bump=0.5, coat=0.10)
    velvet = scanned('velvet', 'velour_velvet', size=0.5, tint=(.075, .120, .100), sat=0.0, value=0.7, rough=0.2, bump=0.4, box=False)
    velvet.node_tree.nodes['Principled BSDF'].inputs['Sheen Weight'].default_value = 0.10
    velvet.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .12
    seat = scanned('seat', 'velour_velvet', size=0.5, sat=0.95, value=0.22, rough=0.2, bump=0.5)
    seat.node_tree.nodes['Principled BSDF'].inputs['Sheen Weight'].default_value = 0.04
    pillow = scanned('pillow', 'quatrefoil_jacquard_fabric', size=.35, tint=(.75, .55, .30), sat=.35, value=.75, rough=.1, bump=1.0)
    lead = plain('lead', (.010, .010, .011), 0.7)
    lead.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .08
    wet = scanned('wet', 'castle_brick_02_white', size=1.1, tint=(.008, .009, .010), sat=.3, rough=.3, bump=.8)
    wet.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .05
    brass = plain('brass', (.62, .42, .17), 0.30, 1.0)
    iron = plain('iron', (.03, .03, .032), 0.5, 0.9)

    yg = F + DEEP - .10

    # -- shell
    box('floor', (-R, B, -.1), (R, F + .02, 0), floor)
    box('ceil', (-R, B, H), (R, F, H + .1), plaster)
    box('wallL', (-R - .1, B, 0), (-R, F, H), plaster)
    box('wallR', (R, B, 0), (R + .1, F, H), plaster)
    box('wallB', (-R, B - .1, 0), (R, B, H), plaster)
    for s in (-1, 1):
        box('jamb', (s * WX, F, 0), (s * (R + .1), yg, H), stone)
        box('jambout', (s * WX, yg, 0), (s * (R + .1), F + DEEP + .2, H), wet)
    box('under', (-WX, F, 0), (WX, yg, WZ0 - .04), stone)
    box('underout', (-WX, yg, 0), (WX, F + DEEP + .2, WZ0 - .04), wet)
    box('over', (-WX, F, WZ1), (WX, yg, H), stone)
    box('overout', (-WX, yg, WZ1), (WX, F + DEEP + .2, H), wet)

    framed = set()

    # -- panelling: frame, bead and a raised field in every panel
    def panel(o, u, n, x0, x1, z0, z1, axis):
        """One framed panel on a wall through o with in-plane direction u and normal n (into the room)."""
        def b(name, a0, a1, c0, c1, d0, d1, mat, bev):
            p, q = o + u * a0 + n * d0, o + u * a1 + n * d1
            lo = (min(p.x, q.x), min(p.y, q.y), c0)
            hi = (max(p.x, q.x), max(p.y, q.y), c1)
            return box(name, lo, hi, mat, bev)
        st = .048
        v = oak_v[axis]
        key = tuple(round(k, 3) for k in (*o, *u))
        for a in ('stile', x0), ('rail', z0), ('rail', z1):  # neighbours share their framing
            k = (*key, a[0], round(a[1], 3), round(z0 if a[0] == 'stile' else x0, 3))
            if k in framed:
                continue
            framed.add(k)
            if a[0] == 'stile':
                b('stile', x0 - st, x0 + st, z0 + st, z1 + st, 0, .034, v, .004)
            else:
                b('rail', x0 - st, x1 - st, a[1] - st, a[1] + st, 0, .032, oak_h, .004)
        i = st
        for k, (w, d) in enumerate(((.012, .026), (.010, .018))):
            for a0, a1, c0, c1 in ((x0 + i, x0 + i + w, z0 + i, z1 - i), (x1 - i - w, x1 - i, z0 + i, z1 - i), (x0 + i, x1 - i, z1 - i - w, z1 - i), (x0 + i, x1 - i, z0 + i, z0 + i + w)):
                b('bead', a0, a1, c0, c1, 0, d, v, .004)
            i += w
        b('field', x0 + i, x1 - i, z0 + i, z1 - i, 0, .008, v, 0)
        g = i + .038
        if x1 - x0 > .3 and z1 - z0 > .3:
            b('raised', x0 + g, x1 - g, z0 + g, z1 - g, 0, .019, v, .011)

    def wall(o, u, n, length, nx, axis, rows=((.20, .80), (.80, 1.52), (1.52, 2.32))):
        o, u, n = Vector(o), Vector(u), Vector(n)
        w = (length - .1) / nx
        for i in range(nx):
            for z0, z1 in rows:
                panel(o, u, n, .05 + i * w, .05 + (i + 1) * w, z0, z1, axis)
        p, q = o + u * (length - .002), o + u * (length - .10) + n * .034
        box('stile', (min(p.x, q.x), min(p.y, q.y), .15), (max(p.x, q.x), max(p.y, q.y), 2.37), oak_v[axis], .004)
    wall((R, B, 0), (0, 1, 0), (-1, 0, 0), F - B, 9, 'x')
    wall((-R, B, 0), (0, 1, 0), (1, 0, 0), 2.35, 4, 'x')
    wall((-R, B, 0), (1, 0, 0), (0, 1, 0), 2 * R, 10, 'y')
    for x0 in (-R, WX):
        wall((x0, F, 0), (1, 0, 0), (0, -1, 0), R - WX, 1, 'y')
    loop = [(R, F), (-R, F), (-R, B), (R, B)]
    open_loop = [(-WX, F), (-R, F), (-R, B), (R, B), (R, F), (WX, F)]
    sweep('skirt', [(0, .19), (.02, .19), (.03, .175), (.042, .16), (.042, .012), (.05, 0)], open_loop, oak_h)
    sweep('dado', [(0, 2.335), (.04, 2.335), (.05, 2.35), (.05, 2.365), (.085, 2.385), (.085, 2.405), (0, 2.405)], open_loop, oak_h)
    sweep('cornice', [(0, 2.80), (.03, 2.80), (.035, 2.84), (.07, 2.87), (.10, 2.93), (.16, 2.965), (.17, 3.0), (.21, 3.01), (.21, H)], loop, oak_h, closed=True)
    for y in (-1.95, -.55, .85, 2.25):
        box('beam', (-R, y - .1, H - .2), (R, y + .1, H + .02), beam, .014)
    for x in (-1.55, 0, 1.55):
        box('joist', (x - .06, B, H - .13), (x + .06, F, H + .02), beam, .01)

    # -- the window: stone mullions, a transom, leaded diamonds
    n = 6
    lw = 2 * WX / n
    zt = 1.98
    for i in range(n + 1):
        x = -WX + i * lw
        for a, y0 in ((.062, yg - .055), (.040, yg - .095)):
            box('mullion', (x - a, y0, WZ0), (x + a, yg - .004, WZ1), stone, .018)
        box('mullout', (x - .055, yg + .006, WZ0), (x + .055, yg + .11, WZ1), wet, .02)
    for a, y0 in ((.058, yg - .052), (.037, yg - .091)):
        box('transom', (-WX, y0, zt - a), (WX, yg - .003, zt + a), stone, .018)
        box('headrail', (-WX, y0, WZ1 - a), (WX, yg - .003, WZ1 + .02), stone, .018)
        box('sill', (-WX, y0, WZ0 - .02), (WX, yg - .003, WZ0 + a + .03), stone, .018)
    box('transout', (-WX, yg + .006, zt - .05), (WX, yg + .11, zt + .05), wet, .02)

    glass = bpy.data.materials.new('glass')
    glass.use_nodes = True
    nt = glass.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    mix = nt.nodes.new('ShaderNodeMixShader')
    fr = nt.nodes.new('ShaderNodeFresnel')
    dim = nt.nodes.new('ShaderNodeMath')
    dim.operation, dim.inputs[1].default_value = 'MULTIPLY', .5
    nt.links.new(fr.outputs[0], dim.inputs[0])
    gl = nt.nodes.new('ShaderNodeBsdfGlossy')
    gl.inputs['Roughness'].default_value = .02
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    tr.inputs[0].default_value = (.93, .96, .94, 1)
    no = nt.nodes.new('ShaderNodeTexNoise')
    no.inputs['Scale'].default_value = 9
    bp = nt.nodes.new('ShaderNodeBump')
    bp.inputs['Strength'].default_value = .25
    bp.inputs['Distance'].default_value = .01
    nt.links.new(no.outputs[0], bp.inputs['Height'])
    nt.links.new(bp.outputs[0], gl.inputs['Normal'])
    nt.links.new(dim.outputs[0], mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(gl.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])

    v, f = [], []

    def came(a, b, w=.0042, d=.005):
        a, b = Vector(a), Vector(b)
        t = (b - a).normalized()
        s = Vector((-t.y, t.x)) * w
        k = len(v)
        for p in (a, b):
            for q, y in ((-1, 0), (-.8, -.6 * d), (-.35, -d), (.35, -d), (.8, -.6 * d), (1, 0)):
                v.append((p.x + s.x * q, yg + y, p.y + s.y * q))
        f.extend((k + i, k + (i + 1) % 6, k + 6 + (i + 1) % 6, k + 6 + i) for i in range(6))
    for i in range(n):
        x0, x1 = -WX + i * lw + .055, -WX + (i + 1) * lw - .055
        for z0, z1 in ((WZ0 + .07, zt - .05), (zt + .05, WZ1 - .05)):
            p = mesh('pane', [(x0, yg, z0), (x1, yg, z0), (x1, yg, z1), (x0, yg, z1)], [(0, 1, 2, 3)], glass)
            p['pane'] = True
            for e in (((x0, z0), (x1, z0)), ((x1, z0), (x1, z1)), ((x1, z1), (x0, z1)), ((x0, z1), (x0, z0))):
                came(*e, w=.009, d=.007)
            dx = (x1 - x0) / 4
            dz = dx * 1.42
            for sgn in (1, -1):
                k = -40
                while k < 60:
                    # z = z0 + sgn * dz/dx * (x - x0) + k * dz, clipped to the light
                    g = sgn * dz / dx * (x1 - x0)
                    c0 = k * dz
                    # solve 0 <= c0 + g t <= h
                    h = z1 - z0
                    t0, t1 = sorted(((0 - c0) / g, (h - c0) / g))
                    lo, hi = max(0.0, t0), min(1.0, t1)
                    if hi - lo > .004:
                        came((x0 + (x1 - x0) * lo, z0 + c0 + g * lo), (x0 + (x1 - x0) * hi, z0 + c0 + g * hi))
                    k += 1
    mesh('cames', v, f, lead)
    for i in (1, 4):  # casement catches
        x = -WX + i * lw + .075
        box('catch', (x, yg - .035, 1.18), (x + .018, yg - .008, 1.30), iron, .004)
        lathe('knob', [(.0, 0), (.011, .002), (.013, .012), (.009, .022), (0, .026)], iron).location = (x + .009, yg - .05, 1.235)

    # -- window seat
    box('seatfront', (-WX, F - .02, 0), (WX, F + .02, WZ0 - .06), oak_h, .004)
    for i in range(6):
        panel(Vector((-WX, F - .02, 0)), Vector((1, 0, 0)), Vector((0, -1, 0)), .05 + i * (2 * WX - .1) / 6, .05 + (i + 1) * (2 * WX - .1) / 6, .12, .40, 'y')
    box('seattop', (-WX, F - .06, WZ0 - .06), (WX, F + DEEP - .15, WZ0 - .02), oak_h, .012)
    box('ledge', (-WX, F + DEEP - .275, WZ0 - .03), (WX, F + DEEP - .15, WZ0 + .105), oak_h, .008)
    tx = bpy.data.textures.new('lump', 'CLOUDS')
    tx.noise_scale = .30
    for i in range(3):
        x0, x1 = -WX + .02 + i * (2 * WX - .04) / 3 + .006, -WX + .02 + (i + 1) * (2 * WX - .04) / 3 - .006
        y0, y1, z0, z1 = F - .05, F + DEEP - .285, WZ0 - .02, WZ0 + .085
        cu = box('cushion', (x0, y0, z0), (x1, y1, z1), seat)
        b = cu.modifiers.new('b', 'BEVEL')
        b.width, b.segments, b.limit_method = .030, 5, 'NONE'
        ss = cu.modifiers.new('s', 'SUBSURF')
        ss.subdivision_type = 'SIMPLE'
        ss.levels = ss.render_levels = 5
        ds = cu.modifiers.new('d', 'DISPLACE')
        ds.texture, ds.strength, ds.mid_level, ds.texture_coords = tx, .030, .5, 'GLOBAL'
        cu.data.polygons.foreach_set('use_smooth', [True] * len(cu.data.polygons))
        for z in (z0 + .012, z1 - .012):
            q = .008
            loop = [(x0 + q, y0 + q, z), (x1 - q, y0 + q, z), (x1 - q, y1 - q, z), (x0 + q, y1 - q, z)]
            c = bpy.data.curves.new('piping', 'CURVE')
            c.dimensions, c.bevel_depth, c.bevel_resolution = '3D', .0055, 2
            sp = c.splines.new('POLY')
            sp.points.add(3)
            for p, w_ in zip(sp.points, loop):
                p.co = (*w_, 1)
            sp.use_cyclic_u = True
            c.materials.append(pillow)
            link(bpy.data.objects.new('piping', c))
    for px, turn in ((-1.72, 38), (1.70, -140)):
        for o in model('throw_pillows_01', (px, F + .16, WZ0 + .075), turn, .78):
            o.data = o.data.copy()
            o.data.materials.clear()
            o.data.materials.append(pillow)

    # -- curtains on a brass pole
    for s in (-1, 1):
        xs = sorted((s * (WX - .10), s * (R - .12)))
        drape('curtain', xs[0], xs[1], F - .17, .012, 2.665, velvet, 5, .075, seed=3 + s)
    pole = lathe('pole', [(.016, -2.95), (.016, 2.95)], brass, 20)
    pole.rotation_euler = (0, math.pi / 2, 0)
    pole.location = (0, F - .17, 2.715)
    for s in (-1, 1):
        for i in range(8):
            bpy.ops.mesh.primitive_torus_add(major_radius=.028, minor_radius=.0035, location=(s * (WX - .06 + i * .125), F - .17, 2.703), rotation=(0, math.pi / 2, rnd.uniform(-.25, .25)))
            bpy.context.object.data.materials.append(brass)
        lathe('finial', [(0, 0), (.02, .004), (.022, .02), (.014, .03), (.032, .055), (.030, .08), (.012, .10), (0, .11)], brass).matrix_world = Matrix.Translation((s * 2.95, F - .17, 2.715)) @ Matrix.Rotation(s * math.pi / 2, 4, 'Y')

    # -- bookcase along the left wall
    mats = book_materials()
    y0, y1, bd, bh = -.30, F - .32, .30, 2.40
    nb = 3
    bw = (y1 - y0) / nb
    v = oak_v['x']
    for i in range(nb + 1):
        y = y0 + i * bw
        box('upright', (-R, y - .024, 0), (-R + bd + .012, y + .024, bh), v, .004)
        for q in (-.012, 0, .012):
            box('flute', (-R + bd, y + q - .003, .2), (-R + bd + .017, y + q + .003, bh - .1), v, .002)
    levels = [.12, .52, .88, 1.22, 1.54, 1.86, 2.16]
    for z in levels + [bh]:
        box('shelf', (-R, y0, z - .024), (-R + bd, y1, z), oak_h, .003)
    box('plinth', (-R, y0 - .02, 0), (-R + bd + .02, y1 + .02, .11), oak_h, .006)
    sweep('crown', [(0, 0), (.0, 0), (.02, .0), (.03, .03), (.06, .05), (.075, .09), (.0, .09)], [(-R + bd, y1 + .03), (-R + bd, y0 - .03), (-R, y0 - .03)], oak_h).location = (0, 0, bh)
    for i in range(nb):
        for a, z in enumerate(levels[:-1]):
            top = levels[a + 1] - .024
            shelf_books((-R + bd - .012, y0 + i * bw + .028, z), 90, bw - .056, top - z, .2, mats, rnd)
        shelf_books((-R + bd - .012, y0 + i * bw + .028, levels[-1]), 90, bw - .056, bh - .024 - levels[-1], .2, mats, rnd)

    # -- furniture
    model('ArmChair_01', (-1.62, 1.95, 0), 38, 1.02)
    model('Ottoman_01', (1.75, -.95, 0), 65, .9)
    against(model('GothicCabinet_01', (0, 0, 0), 180, 1.0), .75, B + .05)
    model('vintage_grandfather_clock_01', (R - .27, .35, 0), -90)
    model('round_wooden_table_01', (-2.12, 1.08, 0), 70, .56)
    t = model('round_wooden_table_01', (1.86, 1.86, 0), 25, .80)
    bpy.context.view_layer.update()
    top = max((o.matrix_world @ Vector(c)).z for o in t for c in o.bound_box)
    for y, nme, z in ((-1.0, 'fancy_picture_frame_01', 1.58), (1.55, 'fancy_picture_frame_02', 1.62)):
        model(nme, (R - .05, y, z), -90, 1.15)

    # -- on the round table: candelabra, tea, books, spectacles
    tx_, ty_ = 1.86, 1.86
    flames = []
    c = model('brass_candleholders', (tx_ + .12, ty_ + .18, top), 15, .62, only=[1])
    c = recentre(c, (tx_ + .16, ty_ + .16, top))
    flames += [(p, 2.2) for p in wicks(c)]
    te = model('tea_set_01', (tx_ - .02, ty_ - .16, top), 150, .9, only=[0, 1, 2, 3])
    z = flat_stack((tx_ - .28, ty_ + .10, top), [(.045, .25, .18), (.036, .23, .165), (.03, .2, .14)], mats, rnd, 24)
    model('round_spectacles', (tx_ - .28, ty_ + .02, z + .012), 200)

    # -- a candelabrum in the back corner, so the clock and cabinet are not lost in the dark
    corner = model('round_wooden_table_01', (2.42, -1.95, 0), 10, .62)
    bpy.context.view_layer.update()
    ct = max((o.matrix_world @ Vector(c)).z for o in corner for c in o.bound_box)
    c = recentre(model('brass_candleholders', (0, 0, 0), 60, 1.0, only=[1]), (2.46, -1.98, ct))
    flames += [(p, 2.3) for p in wicks(c)]
    flat_stack((2.25, -1.80, ct), [(.04, .24, .17), (.05, .26, .19), (.03, .2, .14)], mats, rnd, 60)

    # -- on the side table and the sill
    sz = 1.01 * .56
    z = flat_stack((-2.24, 1.20, sz), [(.05, .26, .19), (.032, .22, .16)], mats, rnd, -10)
    c = recentre(model('wooden_candlestick', (0, 0, 0), 0, 1.15), (-2.06, 1.02, sz))
    flames += [(p, 2.0) for p in wicks(c)[:1]]
    for x, s_ in ((-1.02, 1.0), (1.16, .9)):
        c = recentre(model('wooden_candlestick', (0, 0, 0), 40 * s_, s_), (x, F + DEEP - .215, WZ0 + .105))
        flames += [(p, 1.7) for p in wicks(c)[:1]]
    c = recentre(model('brass_candleholders', (0, 0, 0), 180, .8, only=[1]), (.55, B + .40, 2.36))
    flames += [(p, 2.0) for p in wicks(c)]
    model('marble_bust_01', (1.1, B + .42, 2.36), 170, .8)
    flat_stack((.98, 3.26, WZ0 + .09), [(.04, .24, .17), (.03, .22, .15)], mats, rnd, 30)
    # A chest under the pictures at the back, with its own candelabrum.
    against(model('GothicCommode_01', (0, 0, 0), 180, 1.0), -1.75, B + .05)
    bpy.context.view_layer.update()
    top = max((o.matrix_world @ Vector(q)).z for o in bpy.data.objects if o.parent and o.parent.name.startswith('GothicCommode') for q in o.bound_box)
    c = recentre(model('brass_candleholders', (0, 0, 0), 175, 1.05, only=[1]), (-1.30, B + .36, top))
    recentre(model('mantel_clock_01', (0, 0, 0), 180, 1.0), (-1.75, B + .24, top))
    flames += [(p, 3.0) for p in wicks(c)]
    flat_stack((-2.18, B + .32, top), [(.05, .28, .2), (.045, .25, .18), (.03, .22, .15)], mats, rnd, 170)
    for p, w in flames:
        flame(p, w)
    # What so much panelling and plaster passes back and forth beyond the bounces we trace: a faint, shadowless warmth.
    l = bpy.data.lights.new('fill', 'AREA')
    l.energy, l.color, l.size, l.size_y, l.shape = 5, (1, .55, .27), 5.0, 4.6, 'RECTANGLE'
    lo = link(bpy.data.objects.new('fill', l))
    lo.location = (0, .1, H - .25)
    lo.visible_camera = lo.visible_glossy = False
    lo['warm'] = True

    # -- rug
    path = tmp + '/rug4.jpg'
    if not os.path.exists(path):
        rug_image(path)
    m = scanned('rugm', 'velour_velvet', size=.4, box=False, bump=.8, rough=.3)
    nt = m.node_tree
    im = nt.nodes.new('ShaderNodeTexImage')
    im.image = bpy.data.images.load(path)
    nt.links.new(im.outputs[0], nt.nodes['Principled BSDF'].inputs['Base Color'])
    nx, ny = 60, 90
    vs = [((i / nx - .5) * 3.4 * 1, (j / ny - .5) * 2.35 , .008 + .0035 * math.sin(i * .37 + j * .11) * math.sin(j * .23)) for j in range(ny + 1) for i in range(nx + 1)]
    fs = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]
    ru = mesh('rug', vs, fs, m, True, [(j / ny, i / nx) for j in range(ny + 1) for i in range(nx + 1)])
    so = ru.modifiers.new('s', 'SOLIDIFY')
    so.thickness = .008
    ru.location = (0, 1.15, 0)
    wool = plain('fringe', (.42, .35, .25), .95)
    vf, ff = [], []
    for s_ in (-1, 1):
        for i in range(230):
            y = 1.15 - 1.165 + i * 2.33 / 229
            pts = [(1.70 + .017 * k, y + rnd.uniform(-.004, .004) * k, .010 - .0022 * k) for k in range(5)]
            for (xa, ya, za), (xb, yb, zb) in zip(pts, pts[1:]):
                k = len(vf)
                vf += [(s_ * xa, ya - .0028, za), (s_ * xa, ya + .0028, za), (s_ * xb, yb + .0024, zb), (s_ * xb, yb - .0024, zb)]
                ff.append((k, k + 1, k + 2, k + 3))
    mesh('fringe', vf, ff, wool)
    return sc


def against(objs, x, y, z=0):
    """Stand a model at height z, centred on x, with its back on the plane y."""
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    objs[0].parent.location += Vector((x - (min(p.x for p in pts) + max(p.x for p in pts)) / 2, y - min(p.y for p in pts), z - min(p.z for p in pts)))
    return objs


def recentre(objs, at):
    """Stand a model's own middle on a spot (some scans sit off their origin)."""
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    mid = Vector(((min(p.x for p in pts) + max(p.x for p in pts)) / 2, (min(p.y for p in pts) + max(p.y for p in pts)) / 2, min(p.z for p in pts)))
    objs[0].parent.location += Vector(at) - mid
    bpy.context.view_layer.update()
    return objs


OUTSIDE = dict(hdri='approaching_storm', turn=222, strength=0.10, tint=(.42, .60, 1.0))
PANE = dict(y=F + DEEP - .10, half=WX, light=2 * WX / 6, inset=.055, low=WZ0 + .07, transom=1.98, high=1.98 + .05)
LIGHT = dict(warm=.85, ambient=.55, flash=7)
SUN = dict(turn=24, height=30)  # where the sun stands in the bright moods: degrees right of straight ahead, and up
SEATS = [
    (0, 0, 1.25, 0, 'Middle of the room'),
    (-1.22, 3.05, 1.28, 62, 'On the window seat'),
    (0, 1.55, .85, 0, 'On the rug by the window'),
    (-1.55, 1.75, 1.18, 40, 'In the armchair'),
    (-2.15, -1.0, 1.25, 28, 'Beside the bookcase'),
    (1.75, -1.75, 1.3, -24, 'Back corner, by the candles'),
]
