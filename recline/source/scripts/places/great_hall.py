"""Great hall: a medieval college dining hall at night, in the manner of Christ Church, Oxford, with candles that float."""
import math
import random

import bpy
from mathutils import Matrix, Vector

from kit import *

EYE = (0, 0, 1.25)
W, Y0, Y1 = 6.2, -8.7, 26.1
BAY = 4.35
EAVES, RIDGE = 9.4, 14.8
rnd = random.Random(31)
FRAMES = [Y0 + BAY * i for i in range(9)]


def build():
    reset()
    oak = dict(size=.95, value=0.16, sat=0.95, vary=0.18, rough=0.12, bump=0.3, coat=0.06, hue=0.482)
    oak_h = scanned('oak_h', 'oak_h', **oak)
    oak_x = scanned('oak_x', 'oak_h', grain='x', **oak)
    oak_y = scanned('oak_y', 'oak_h', grain='y', **oak)
    beam = scanned('beam', 'dark_wood', size=1.9, value=0.34, sat=0.6, rough=0.25, bump=0.9, vary=0.2)
    stone = scanned('stone', 'castle_brick_02_white', size=3.0, tint=(.72, .63, .50), rough=0.15, bump=0.7)
    dressed = scanned('dressed', 'plastered_wall_04', size=0.9, tint=(.66, .59, .49), rough=0.25, bump=0.8, vary=0.1)
    floor = scanned('floor', 'large_grey_tiles', size=2.8, value=0.50, sat=0.9, rough=-0.05, bump=0.6, tint=(1, .93, .82))
    gold = plain('gold', (.80, .52, .20), 0.26, 1.0)
    iron = plain('iron', (.035, .034, .034), 0.5, 0.9)
    lead = plain('lead', (.03, .03, .032), 0.65)
    wax = plain('wax', (.80, .70, .52), 0.45)
    wax.node_tree.nodes['Principled BSDF'].inputs['Subsurface Weight'].default_value = .3
    wax.node_tree.nodes['Principled BSDF'].inputs['Subsurface Radius'].default_value = (.03, .015, .006)
    mats = book_materials()
    gothic = dict(stone=stone, dressed=dressed, glass=old_glass(), lead=lead, iron=iron)

    # -- shell
    box('floor', (-W, Y0, -.1), (W, Y1, 0), floor)
    for a, b in zip(FRAMES, FRAMES[1:]):
        for s in (-1, 1):
            window_wall(gothic, lambda u, d, z, s=s: (s * (W + d), u, z), a, b, EAVES + .3, (a + b) / 2, 1.28, 4.95, 7.15, 1.75, 3)
    window_wall(gothic, lambda u, d, z: (u, Y1 + d, z), -W, W, RIDGE + .4, 0, 3.1, 4.7, 8.5, 3.7, 7, .7)
    window_wall(gothic, lambda u, d, z: (u, Y0 - d, z), -W, W, RIDGE + .4, 0, 2.4, 6.0, 8.7, 3.2, 5, .7)
    recentre(model('large_castle_door', (0, 0, 0), 180, 1.05), (0, Y0 + .1, 0))

    # -- wainscot, with a rail of portraits above it
    def wainscot(o, u, n, length, vert):
        o, u, n = Vector(o), Vector(u), Vector(n)
        count = round(length / .62)
        w = length / count

        def b(name, a0, a1, z0, z1, d, mat, bev):
            p, q = o + u * a0, o + u * a1 + n * d
            box(name, (min(p.x, q.x), min(p.y, q.y), z0), (max(p.x, q.x), max(p.y, q.y), z1), mat, bev)
        for z0, z1 in ((.0, .22), (1.05, 1.15), (2.1, 2.2), (3.05, 3.2)):
            b('rail', 0, length, z0, z1, .05, oak_h, .008)
        b('top', 0, length, 3.2, 3.27, .13, oak_h, .02)
        b('dentil', 0, length, 3.13, 3.2, .085, oak_h, .02)
        for i in range(count + 1):
            b('stile', max(0, i * w - .05), min(length, i * w + .05), .22, 3.05, .045, vert, .006)
        for i in range(count):
            for z0, z1 in ((.22, 1.05), (1.15, 2.1), (2.2, 3.05)):
                b('field', i * w + .05, (i + 1) * w - .05, z0, z1, .010, vert, 0)
                b('raised', i * w + .10, (i + 1) * w - .10, z0 + .06, z1 - .06, .026, vert, .012)
    for s in (-1, 1):
        wainscot((s * W, Y0, 0), (0, 1, 0), (-s, 0, 0), Y1 - Y0, oak_x)
        wainscot((s * W, Y0, 0), (-s, 0, 0), (0, 1, 0), W - 1.35, oak_y)
    wainscot((-W, Y1, 0), (1, 0, 0), (0, -1, 0), 2 * W, oak_y)
    for s in (-1, 1):
        y = Y0 + .8
        k = 0
        while y < Y1 - .8:
            big = 1.35 + .35 * rnd.random()
            model('fancy_picture_frame_01' if k % 3 else 'fancy_picture_frame_02', (s * (W - .06), y, 4.02 + rnd.uniform(-.06, .06)), -90 * s, big)
            y += 1.28
            k += 1

    for m in bpy.data.materials:  # three hundred years of candle smoke on the varnish
        if m.name.startswith('fancy_picture_frame') and m.name.endswith('canvas'):
            nt = m.node_tree
            b = nt.nodes['Principled BSDF']
            link_ = b.inputs['Base Color'].links
            if link_:
                src = link_[0].from_socket
                hsv = nt.nodes.new('ShaderNodeHueSaturation')
                hsv.inputs['Saturation'].default_value, hsv.inputs['Value'].default_value = .7, .16
                nt.links.new(src, hsv.inputs['Color'])
                nt.links.new(hsv.outputs[0], b.inputs['Base Color'])

    # -- hammerbeam roof, open to a night sky that is not quite the real one
    def rib(pts, y, w, d, mat, centre):
        v, f = [], []
        for x, z in pts:
            n = (Vector((x, 0, z)) - Vector((centre[0], 0, centre[1]))).normalized()
            for a_, b_ in ((-w, 0), (w, 0), (w, d), (-w, d)):
                v.append((Vector((x, y + a_, z)) + n * b_)[:])
        for i in range(len(pts) - 1):
            f += [(i * 4 + q, i * 4 + (q + 1) % 4, i * 4 + 4 + (q + 1) % 4, i * 4 + 4 + q) for q in range(4)]
        mesh('rib', v, f, mat)

    def bar(p, q, w, h, mat):
        """A squared timber from p to q."""
        p, q = Vector(p), Vector(q)
        d = q - p
        o = box('timber', (-w / 2, -h / 2, 0), (w / 2, h / 2, d.length), mat, .012)
        o.matrix_world = Matrix.Translation((p + q) / 2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()

    HX, HZ, CZ = 3.3, 9.7, 12.9
    for y in FRAMES[1:-1] + [Y0 + .25, Y1 - .25]:
        for s in (-1, 1):
            lathe('corbel', [(0, 0), (.08, .03), (.12, .14), (.22, .3), (.27, .44), (.27, .52), (0, .52)], dressed, 16).location = (s * (W - .18), y, 5.95)
            bar((s * (W - .16), y, 6.45), (s * (W - .16), y, HZ), .30, .30, beam)
            box('hammer', (min(s * HX, s * W) - (.22 if s > 0 else 0), y - .17, HZ - .19), (max(s * HX, s * W) + (.22 if s < 0 else 0), y + .17, HZ + .19), beam, .02)
            n = 12
            rib([(s * (W - .3 - (W - .3 - HX - .1) * (1 - math.cos(t / n * math.pi / 2))), 6.6 + (HZ - .25 - 6.6) * math.sin(t / n * math.pi / 2)) for t in range(n + 1)], y, .11, .24, beam, (s * HX, 6.6))
            zr = lambda x: EAVES + (RIDGE - EAVES) * (1 - abs(x) / W)
            bar((s * HX, y, HZ + .1), (s * HX, y, zr(HX) - .05), .24, .24, beam)
            rib([(s * HX * math.cos(t / n * math.pi / 2) * .97, HZ + .3 + (CZ - .2 - HZ - .3) * math.sin(t / n * math.pi / 2)) for t in range(n + 1)], y, .11, .22, beam, (0, HZ + .3))
            bar((s * W, y, EAVES), (0, y, RIDGE), .28, .34, beam)
            for i in range(1, 7):  # tracery filling the spandrels
                x = s * (HX + (W - HX) * i / 7)
                bar((x, y, HZ + .19), (x, y, zr(x) - .15), .06, .09, beam)
                x = s * HX * i / 7
                bar((x, y, CZ), (x, y, zr(x) - .15), .06, .09, beam)
            pend = lathe('pendant', [(0, -.55), (.05, -.5), (.09, -.42), (.05, -.34), (.13, -.22), (.17, -.05), (.17, .02)], beam, 16)
            pend.location = (s * (HX + .02), y, HZ - .19)
            boss = lathe('gilt', [(0, -.60), (.03, -.585), (.035, -.55), (0, -.52)], gold, 12)
            boss.location = (s * (HX + .02), y, HZ - .19)
        box('collar', (-HX * .62, y - .14, CZ - .16), (HX * .62, y + .14, CZ + .16), beam, .02)
    for s in (-1, 1):
        for t in (0, .27, .53, .78, .97):
            bar((s * W * (1 - t), Y0, EAVES + (RIDGE - EAVES) * t), (s * W * (1 - t), Y1, EAVES + (RIDGE - EAVES) * t), .20, .22, beam)
        y = Y0 + BAY / 3
        while y < Y1:
            bar((s * W, y, EAVES + .08), (0, y, RIDGE + .08), .12, .15, beam)
            y += BAY / 3
    star = plain('star', (0, 0, 0), 1, 0, (.8, .88, 1.0), 1.0)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1)
    seed = bpy.context.object
    seed.data.materials.append(star)
    for i in range(1500):
        a, e = rnd.uniform(0, math.tau), math.asin(rnd.uniform(.25, 1))
        o = link(bpy.data.objects.new('star', seed.data))
        o.location = (90 * math.cos(a) * math.cos(e), 90 * math.sin(a) * math.cos(e), 90 * math.sin(e))
        o.scale = (.028 + .10 * rnd.random() ** 9,) * 3
        o.visible_diffuse = o.visible_glossy = o.visible_shadow = False
    bpy.data.objects.remove(seed)

    flames = []
    # -- four long tables, laid for a feast
    plate = lathe('plate', [(0, .004), (.085, .004), (.095, .012), (.135, .020), (.137, .017), (.10, .006), (.08, 0), (0, 0)], gold, 40)
    bowl = lathe('bowl', [(0, .02), (.05, .02), (.07, .05), (.13, .09), (.16, .15), (.165, .15), (.14, .085), (.07, .03), (.045, 0), (0, 0)], gold, 40)
    fruit = [plain('apple', (.30, .03, .02), .3), plain('pear', (.30, .24, .05), .4), plain('grape', (.06, .01, .05), .25)]
    TABLES = (-4.35, -1.72, 1.72, 4.35)
    ta, tb = -6.6, 20.4
    for x in TABLES:
        box('board', (x - .44, ta, .715), (x + .44, tb, .775), oak_y, .012)
        box('apron', (x - .36, ta + .1, .60), (x + .36, tb - .1, .715), oak_y, .006)
        y = ta + .6
        while y < tb:
            for q in (-.27, .27):
                lathe('leg', [(.06, 0), (.06, .07), (.035, .09), (.055, .13), (.075, .24), (.08, .32), (.05, .42), (.036, .45), (.055, .48), (.055, .60)], oak_x, 20).location = (x + q, y, 0)
            box('foot', (x - .34, y - .05, .05), (x + .34, y + .05, .12), oak_h, .01)
            y += 2.6
        for s in (-1, 1):
            box('bench', (x + s * .78 - .17, ta, .42), (x + s * .78 + .17, tb, .465), oak_y, .01)
            y = ta + .5
            while y < tb:
                box('benchleg', (x + s * .78 - .13, y - .04, 0), (x + s * .78 + .13, y + .04, .42), oak_x, .008)
                y += 2.6
        y = ta + .35
        i = 0
        while y < tb - .3:
            near = -7 < y < 12
            for s in (-1, 1):
                if near or i % 2:
                    o = link(bpy.data.objects.new('plate', plate.data))
                    o.location = (x + s * .27 + rnd.uniform(-.01, .01), y + rnd.uniform(-.02, .02), .775)
                    if near:
                        for m_, dy in (('fork', -.17), ('knife', .17)):
                            box(m_, (x + s * .27 - .10, y + dy - .006, .776), (x + s * .27 + .10, y + dy + .006, .780), gold, .002)
                    which = (i + (s > 0)) % 2
                    for part in model('brass_goblets', (x + s * .12, y + .20, .775), rnd.uniform(0, 360), .68, only=[which]):
                        part.matrix_local.translation = (0, 0, 0)
            if i % 5 == 2:
                o = link(bpy.data.objects.new('bowl', bowl.data))
                o.location = (x, y + .3, .775)
                for q in range(9):
                    f = fruit[0 if q < 5 else 1]
                    r = rnd.uniform(.034, .042)
                    b = lathe('fruit', [(max(.0001, r * math.sin(t * math.pi / 10)), -r * math.cos(t * math.pi / 10)) for t in range(11)], f, 16)
                    b.location = (x + rnd.uniform(-.07, .07), y + .3 + rnd.uniform(-.07, .07), .775 + rnd.uniform(.12, .19))
            if i % 5 == 0:
                c = recentre(model('brass_candleholders', (0, 0, 0), 90 + rnd.uniform(-9, 9), 1.15, only=[1]), (x, y + .3, .775))
                flames += [(p, 1.6, 1.0) for p in wicks(c)]
            y += .64
            i += 1
    bpy.data.objects.remove(plate)
    bpy.data.objects.remove(bowl)

    # -- the high table on its dais
    for i in range(3):
        box('step', (-W, 21.6 + i * .32, 0), (W, Y1, .15 * (i + 1)), floor, .012)
    box('high', (-4.3, 23.3, 1.17), (4.3, 24.2, 1.24), oak_h, .012)
    cloth = scanned('cloth', 'velour_velvet', size=.5, sat=.8, value=.22, rough=.2, bump=.5)
    box('cloth', (-4.32, 23.28, .62), (4.32, 24.22, 1.246), cloth, .02)
    for i in range(9):
        x = -4 + i
        k = 1.35 if i == 4 else 1.0
        against(model('ArmChair_01', (0, 0, 0), 0, k), x, 24.35)
        for o in [o for o in bpy.data.objects if o.name.startswith('ArmChair_01_at')][-1:]:
            o.location.z += .45
    for x in (-3.2, -1.1, 1.1, 3.2):
        c = recentre(model('brass_candleholders', (0, 0, 0), 0, 1.3, only=[1]), (x, 23.75, 1.246))
        flames += [(p, 2.4, 1.2) for p in wicks(c)]

    # -- standing torches along the walls
    for y in FRAMES[1:-1]:
        for s in (-1, 1):
            x = s * (W - .42)
            lathe('cresset', [(0, 2.42), (.03, 2.44), (.05, 2.52), (.15, 2.66), (.19, 2.80), (.20, 2.80), (.17, 2.66), (.06, 2.48), (.03, 2.36), (0, 2.34)], iron, 20).location = (x, y, 0)
            bar((x, y, 2.40), (s * W, y, 2.12), .035, .035, iron)
            for q in range(5):
                a = q * math.tau / 5
                flames.append(((x + .06 * math.cos(a), y + .06 * math.sin(a), 2.72), 3.2, 3.2 + rnd.uniform(-.6, .8)))

    # -- house colours hanging from the hammerbeams
    colours = [((.20, .012, .012), (.62, .38, .10)), ((.010, .085, .045), (.42, .44, .45)), ((.012, .03, .14), (.40, .24, .11)), ((.42, .27, .03), (.03, .028, .025))]
    for k, y in enumerate(FRAMES[1:-1]):
        for s in (-1, 1):
            ground, trim = colours[(k * 2 + (s > 0)) % 4]
            for part, (half, z1, dz, off, colour) in enumerate(((.46, HZ - .30, 2.5, 0, ground), (.40, HZ - .42, 2.28, -.006, trim), (.36, HZ - .46, 2.19, -.012, ground))):
                m = bpy.data.materials.get(f'cloth{colour}') or scanned(f'cloth{colour}', 'velour_velvet', size=.5, tint=tuple(min(1, c * 5) for c in colour), sat=0, value=.55, rough=.2, bump=.5, box=False)
                v, f, uv = [], [], []
                nx, nz = 16, 40
                for j in range(nz + 1):
                    for i in range(nx + 1):
                        t, q = j / nz, i / nx * 2 - 1
                        tail = .32 * (1 - abs(q)) * min(1, max(0, (t - .6) / .4))
                        v.append((s * (HX + .28) + half * q, y + off - .25 + .035 * t * math.sin(q * 5 + k + 2.2 * t), z1 - dz * t * .9 - tail))
                        uv.append((q * half, t * dz))
                f = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(nz) for i in range(nx)]
                mesh('banner', v, f, m, True, uv)

    # -- candles that hang on nothing
    stick = lathe('candle', [(0, 0), (.015, .001), (.017, .012), (.0165, .20), (.013, .212), (.008, .206), (0, .204)], wax, 14)
    drip = lathe('candle2', [(0, 0), (.013, .002), (.016, .02), (.019, .12), (.0165, .15), (.017, .27), (.012, .285), (.008, .276), (0, .274)], wax, 14)
    placed = []
    while len(placed) < 460:
        p = Vector((rnd.uniform(-5.2, 5.2), rnd.uniform(Y0 + .8, Y1 - 1.5), rnd.uniform(4.0, 7.6)))
        if p.xy.length < 1.3 or any((p - q).length < .42 for q in placed[-160:]):
            continue
        placed.append(p)
        src, h = (stick, .204) if rnd.random() < .5 else (drip, .274)
        k = rnd.uniform(1.1, 1.6)
        o = link(bpy.data.objects.new('candle', src.data))
        o.location, o.scale = p, (k,) * 3
        flames.append(((p.x, p.y, p.z + h * k + .004), 1.15, 1.45))
    bpy.data.objects.remove(stick)
    bpy.data.objects.remove(drip)
    for p, w, k in flames:
        flame(p, w, k)
    return bpy.context.scene


def against(objs, x, y):
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    objs[0].parent.location += Vector((x - (min(p.x for p in pts) + max(p.x for p in pts)) / 2, y - min(p.y for p in pts), -min(p.z for p in pts)))
    return objs


OUTSIDE = dict(hdri='approaching_storm', turn=150, strength=0.011, tint=(.30, .46, 1.0))
LIGHT = dict(warm=.45, day=.09, ambient=.9, flash=0)
SUN = dict(turn=62, height=38)  # where the sun stands in the bright moods: degrees right of straight ahead, and up
SEATS = [
    (0, 0, 1.25, 0, 'Center aisle'),
    (.94, 4.2, 1.2, 28, 'On a bench at the feast'),
    (-5.55, 7.5, 1.25, 38, 'By the left wall'),
    (0, 12.2, .95, 0, 'On the floor, under the candles'),
    (0, 22.6, 1.72, 180, 'Looking back from the high table'),
    (0, -7.4, 1.6, 0, 'By the doors'),
]
