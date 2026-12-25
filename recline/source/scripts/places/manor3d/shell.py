"""The room itself: walls, windows, panelling, ceiling, chimneypiece, doors, drapes and the fire's bed of logs."""
import math
import random
import sys

import bpy
import numpy as np
from mathutils import Vector

import m3
import palette
from kit import drape, lathe, link, mesh, sweep, tube
from m3 import B, F, H, W

DADO = 1.18
WINS = (-2.9, .35, 3.6)      # tall windows in the right wall
SIDE = (-3.05, 3.05)         # the pair beside the fireplace
PANES, FIRE = [], dict(p=[0, F + .20, .16], w=1.05, h=.75)

left = lambda u, d, z: (-W - d, u, z)
right = lambda u, d, z: (W + d, u, z)
front = lambda u, d, z: (u, F + d, z)
back = lambda u, d, z: (u, B - d, z)


def stone(): return m3.tile('stone', 'plastered_wall_04', .9, tint=(.40, .37, .34), rough=.2, bump=.8)
def plaster(): return m3.tile('ceiling', 'plastered_wall_04', 1.8, tint=(.17, .125, .10), rough=.15, bump=.8)
def soot(): return m3.tile('soot', 'castle_brick_02_white', 1.5, tint=(.030, .023, .019), rough=.3, bump=1.0)
def floor(): return m3.tile('floor', 'herringbone_parquet', 1.9, tint=(.26, .19, .15), sat=.8, rough=-.16, bump=.4, coat=.25)
def lead(): return m3.solid('lead', (.03, .03, .032), .55, .6)


def box(name, lo, hi, mat, bevel=0.0, vert=False):
    c = [(a + b) / 2 for a, b in zip(lo, hi)]
    h = [abs(b - a) / 2 for a, b in zip(lo, hi)]
    v = [(x * h[0], y * h[1], z * h[2]) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    o = mesh('shell_' + name, v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], mat)
    o.location = c
    if bevel:
        b = o.modifiers.new('b', 'BEVEL')
        b.width, b.segments, b.limit_method = min(bevel, min(h) * .9), 1, 'NONE'
        b.harden_normals = True
    if vert:
        o['lm'] = 'vert'
    return o


def on(place, name, u0, u1, d0, d1, z0, z1, mat, bevel=0.0, vert=False):
    """A box in wall space: u along the wall, d outwards from the room, z up."""
    p, q = place(u0, d0, z0), place(u1, d1, z1)
    return box(name, [min(i, j) for i, j in zip(p, q)], [max(i, j) for i, j in zip(p, q)], mat, bevel, vert)


def inward(o, to=(0, 0, 2.4)):
    """Make every face of a wall look into the room."""
    me = o.data
    t = Vector(to) - o.location
    for p in me.polygons:
        if p.normal.dot(t - p.center) < 0:
            p.flip()
    me.update()
    return o


def wall(place, u0, u1, z0, z1, holes, mat):
    v, f = [], []

    def quad(a, b, c, d):
        if b - a > 1e-4 and d - c > 1e-4:
            k = len(v)
            v.extend((place(a, 0, c), place(b, 0, c), place(b, 0, d), place(a, 0, d)))
            f.append((k, k + 1, k + 2, k + 3))
    u = u0
    for a, b, c, d in sorted(holes):
        quad(u, a, z0, z1)
        quad(a, b, z0, c)
        quad(a, b, d, z1)
        u = b
    quad(u, u1, z0, z1)
    return inward(mesh('shell_wall', v, f, mat))


def window(place, cx, half, z0, z1, nx, bars, deep=.5):
    """A square-headed stone window: mullions, transoms and small leaded panes."""
    st = stone()
    g = deep - .12
    for s in (-1, 1):
        on(place, 'jamb', *sorted((cx + s * half, cx + s * (half + .06))), 0, deep + .1, z0 - .06, z1 + .06, st)
    on(place, 'head', cx - half, cx + half, 0, deep + .1, z1, z1 + .06, st)
    on(place, 'sill', cx - half - .06, cx + half + .06, -.05, deep + .1, z0 - .09, z0, st, .012)
    for s in (-1, 1):  # a moulded wooden architrave round the opening
        a, c = sorted((cx + s * half, cx + s * (half + .13)))
        on(place, 'casing', a, c, -.045, 0, z0, z1 + .13, palette.ebony(), .012)
    on(place, 'casing', cx - half, cx + half, -.045, 0, z1, z1 + .13, palette.ebony(), .012)
    lw = 2 * half / nx
    zs = [z0] + bars + [z1]
    for i in range(nx + 1):
        u = cx - half + i * lw
        on(place, 'mullion', u - .036, u + .036, g - .12, g + .08, z0, z1, st, .016, True)
        on(place, 'mullion', u - .060, u + .060, g - .05, g + .08, z0, z1, st, 0, True)
    for z in zs:
        on(place, 'transom', cx - half, cx + half, g - .116, g + .08, z - .032, z + .032, st, .014, True)
        on(place, 'transom', cx - half, cx + half, g - .052, g + .08, z - .055, z + .055, st, 0, True)
    cames = []
    for i in range(nx):
        u0, u1 = cx - half + i * lw + .05, cx - half + (i + 1) * lw - .05
        for a, c in zip(zs, zs[1:]):
            a, c = a + .05, c - .05
            PANES.append([place(u0, g, a), place(u1, g, a), place(u1, g, c), place(u0, g, c)])
            n, k = 3, max(2, round((c - a) / .19))
            cames += [[place(u0 + (u1 - u0) * j / n, g - .003, a), place(u0 + (u1 - u0) * j / n, g - .003, c)] for j in range(1, n)]
            cames += [[place(u0, g - .003, a + (c - a) * j / k), place(u1, g - .003, a + (c - a) * j / k)] for j in range(1, k)]
    o = tube('shell_cames', cames, .0055, lead(), 0)
    o['lm'] = 'vert'


def panelling(place, u0, u1, grain, z1=DADO):
    """Raised and fielded panels with a skirting and a cap."""
    wood = palette.ebony()
    n = max(1, round((u1 - u0) / .62))
    w = (u1 - u0) / n
    on(place, 'ground', u0, u1, -.012, .02, .15, z1, wood)
    for i in range(n + 1):
        u = u0 + i * w
        on(place, 'stile', max(u0, u - .05), min(u1, u + .05), -.040, -.012, .17, z1, wood, .006)
    for i in range(n):
        a, c = u0 + i * w + .05, u0 + (i + 1) * w - .05
        for z in (.22, z1 - .05):
            on(place, 'prail', a, c, -.038, -.012, z - .05, z + .05, wood, .006)
        b0, b1 = .27, z1 - .10
        ring = [(a, b0), (c, b0), (c, b1), (a, b1)]
        prof = [(0, .038), (.008, .040), (.016, .032), (.026, .022), (.030, .014)]  # inwards, proud of the wall
        v, f = [], []
        for q, d in prof:
            v += [place(u + q * (1 if u == a else -1), -d, z + q * (1 if z == b0 else -1)) for u, z in ring]
        for r in range(len(prof) - 1):
            f += [(r * 4 + j, r * 4 + (j + 1) % 4, r * 4 + 4 + (j + 1) % 4, r * 4 + 4 + j) for j in range(4)]
        o = inward(mesh('shell_mould', v, f, wood))
        o['lm'] = 'vert'
        v, f = [], []  # the field: raised in the middle with a wide chamfer
        for q, d in ((.032, .012), (.075, .013), (.092, .028)):
            v += [place(u + q * (1 if u == a else -1), -d, z + q * (1 if z == b0 else -1)) for u, z in ring]
        for r in range(2):
            f += [(r * 4 + j, r * 4 + (j + 1) % 4, r * 4 + 4 + (j + 1) % 4, r * 4 + 4 + j) for j in range(4)]
        f.append((8, 9, 10, 11))
        inward(mesh('shell_field', v, f, wood))
    on(place, 'skirting', u0, u1, -.05, .01, 0, .17, wood, .012)
    on(place, 'cap', u0, u1, -.07, .01, z1, z1 + .045, wood, .014)
    on(place, 'capbead', u0, u1, -.052, .01, z1 - .028, z1, wood, .010)


def ceiling():
    wood = palette.ebony()
    o = mesh('shell_ceil', [(-W, B, H), (W, B, H), (W, F, H), (-W, F, H)], [(3, 2, 1, 0)], plaster())
    loop = [(W, F), (-W, F), (-W, B), (W, B)]
    c = sweep('shell_cornice', [(0, 4.52), (.03, 4.52), (.04, 4.58), (.09, 4.61), (.10, 4.68), (.17, 4.74), (.24, 4.80), (.26, 4.87), (.32, 4.89), (.32, H)], loop, wood, closed=True)
    inward(c, (0, 0, 3.5))
    inward(sweep('shell_gilding', [(.092, 4.610), (.110, 4.622), (.110, 4.670), (.10, 4.68)], loop, palette.gilt(), closed=True), (0, 0, 3.5))['lm'] = 'vert'
    inward(sweep('shell_picturerail', [(0, 4.315), (.022, 4.322), (.030, 4.340), (.026, 4.355), (.034, 4.362), (.030, 4.378), (0, 4.382)], [(-W, F), (-W, B)], wood), (0, 0, 4.35))
    v, f = [], []

    def tooth(lo, hi):  # five faces: the back is in the wall
        k = len(v)
        v.extend((x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2]))
        f.extend(tuple(k + i for i in q) for q in [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4)])
    for k in range(int(2 * W / .16)):
        x = -W + .08 + k * .16
        tooth((x - .04, F - .07, 4.44), (x + .04, F, 4.52))
        tooth((x - .04, B, 4.44), (x + .04, B + .07, 4.52))
    for k in range(int((F - B) / .16)):
        y = B + .08 + k * .16
        tooth((W - .07, y - .04, 4.44), (W, y + .04, 4.52))
        tooth((-W, y - .04, 4.44), (-W + .07, y + .04, 4.52))
    mesh('shell_dentil', v, f, wood)['lm'] = 'vert'
    # Ribs in the Elizabethan manner: lozenges and quatrefoils, here in dark carved wood with gilt bosses.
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
            ribs.append([(cx + q * math.sin(t) * (1 + .33 * math.cos(4 * t)), cy + q * math.cos(t) * (1 + .33 * math.cos(4 * t)), H) for t in [math.tau * k / 32 for k in range(33)]])
            for a, b in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
                ribs.append([(cx + a * q * .48, cy + b * q * .48, H), (cx + a * h * .5, cy + b * h * .5, H)])
            if B + .3 < cy < F - .3:
                o = lathe('shell_boss', [(.0, -.11), (.016, -.10), (.022, -.085), (.012, -.07), (.035, -.05), (.075, -.02), (.085, 0)], palette.gilt(), 12)
                o.location, o['lm'] = (cx, cy, H - .03), 'vert'
    ribs = [[(x, max(B, min(F, y)), z) for x, y, z in r] for r in ribs]
    prof = [(-.075, 0), (-.068, -.024), (-.036, -.032), (-.026, -.060), (.026, -.060), (.036, -.032), (.068, -.024), (.075, 0)]
    v, f = [], []
    for r in ribs:
        pts = [Vector(p) for p in r]
        k0 = len(v)
        shut = (pts[0] - pts[-1]).length < 1e-6
        for i, p in enumerate(pts):
            a = (p - pts[i - 1]) if i else (pts[-1] - pts[-2]) if shut else pts[1] - p
            b = (pts[i + 1] - p) if i < len(pts) - 1 else (pts[1] - pts[0]) if shut else a
            if a.length < 1e-6: a = b
            if b.length < 1e-6: b = a
            a, b = a.normalized(), b.normalized()
            n = Vector((-(a.y + b.y), a.x + b.x, 0)).normalized()
            n = n / max(.5, n.dot(Vector((-a.y, a.x, 0))))
            v += [(p.x + n.x * o_, p.y + n.y * o_, H + z) for o_, z in prof]
        m = len(prof)
        f += [(k0 + i * m + q, k0 + i * m + q + 1, k0 + (i + 1) * m + q + 1, k0 + (i + 1) * m + q) for i in range(len(pts) - 1) for q in range(m - 1)]
    o = mesh('shell_ribs', v, f, wood)
    import bmesh  # noqa
    for p in o.data.polygons:
        if p.normal.z > 0:
            p.flip()
    o['lm'] = 'vert'


def logs():
    """Split logs, charred and still burning underneath, on a bed of coals. The headset draws the flames and the glow."""
    char = m3.tile('charlog', 'pine_bark', .35, tint=(.034, .027, .023), sat=.4, rough=.2, bump=1.4)
    coal = m3.solid('ember', (.05, .035, .03), .9)
    x0, y0, z0 = 0, F + .24, .04
    r = random.Random(4)
    v, f = [], []
    for i in range(170):  # coals: rough little lumps
        a, q = r.uniform(0, math.tau), r.random() ** .6
        s = r.uniform(.014, .040)
        c = Vector((x0 + math.cos(a) * q * .40, y0 + math.sin(a) * q * .17, z0 + .015 + .07 * (1 - q) + r.uniform(0, .02)))
        k = len(v)
        for d in ((1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1), (0, 0, -.6)):
            v.append(tuple(c + Vector(d) * s * r.uniform(.7, 1.25) + Vector([r.uniform(-.3, .3) * s for _ in range(3)])))
        f += [(k, k + 1, k + 4), (k + 1, k + 2, k + 4), (k + 2, k + 3, k + 4), (k + 3, k, k + 4), (k + 1, k, k + 5), (k + 2, k + 1, k + 5), (k + 3, k + 2, k + 5), (k, k + 3, k + 5)]
    mesh('shell_coals', v, f, coal)['lm'] = 'vert'
    n, k = 22, 20
    for (dx, dy, dz, L, R, yaw, roll) in ((0, .09, .15, .78, .062, 3, 0), (.02, -.07, .14, .72, .055, -5, 2), (-.03, .01, .245, .66, .052, 12, -5), (.10, .02, .31, .50, .040, -22, 9)):
        v, uv = [], []
        for i in range(n + 1):
            for j in range(k):
                t = math.tau * j / k
                rr = R * (1 + .10 * math.sin(3 * t + i * .3 + dx * 40) + .05 * math.sin(7 * t + i * .7) + r.uniform(-.04, .04))
                v.append(((i / n - .5) * L, math.cos(t) * rr, math.sin(t) * rr + .012 * math.sin(i * .35 + dz * 20)))
        q = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(n) for j in range(k)]
        q = [tuple(reversed(p)) for p in q] + [tuple(range(k)), tuple(n * k + j for j in reversed(range(k)))]
        o = mesh('shell_log', v, q, char, True)
        c = Vector((0, 0, 0))
        for p in o.data.polygons:
            if len(p.vertices) == 4 and p.normal.y * p.center.y + p.normal.z * p.center.z < 0 or len(p.vertices) > 4 and p.normal.x * p.center.x < 0:
                p.flip()
        o.location, o.rotation_euler, o['lm'] = (x0 + dx, y0 + dy, z0 + dz), (r.uniform(0, 1), math.radians(roll), math.radians(yaw)), 'vert'
    for x, z, w in ((-.17, .22, 55), (.17, .20, 55), (0, .38, 70)):
        m3.LIGHTS.append(dict(p=[x0 + x, y0 - .10, z0 + z], w=w, c=[1, .36, .09], r=.11, group='fire'))


def chimneypiece():
    black, white, gilt, iron, so = palette.black_marble(), palette.white_marble(), palette.gilt(), palette.iron(), soot()
    fw, fh, d = .82, 1.22, .34
    for s in (-1, 1):
        a, c = sorted((s * fw, s * (fw + .44)))
        box('plinth', (a - .02, F - d - .05, 0), (c + .02, F, .20), black, .012)
        box('pier', (a, F - d + .06, .20), (c, F, 1.34), black, .006)
        box('inlay', (a + .11, F - d + .046, .30), (c - .11, F - d + .062, 1.10), white, .006)
        x = s * (fw + .22)
        for sx in (-.135, .135):
            o = lathe('shell_column', [(.062, .20), (.062, .225), (.070, .235), (.070, .25), (.056, .27), (.052, .29), (.054, .6), (.046, 1.13), (.052, 1.14), (.052, 1.155), (.045, 1.165), (.050, 1.20), (.072, 1.235), (.072, 1.26)], white, 24)
            o.location = (x + sx, F - d + .015, 0)
            o['lm'] = 'vert'
        box('cap', (a - .015, F - d - .06, 1.26), (c + .015, F, 1.34), black, .012)
        box('cheek', (min(s * fw, s * (fw + .02)), F, 0), (max(s * fw, s * (fw + .02)), F + .62, fh), so)
        box('dog', (s * .36 - .02, F - .05, .02), (s * .36 + .02, F + .42, .055), iron, .006, True)
        o = lathe('shell_andiron', [(.05, .0), (.045, .03), (.018, .05), (.015, .16), (.034, .19), (.034, .22), (.015, .25), (.013, .40), (.030, .43), (.046, .47), (.046, .50), (.028, .54), (.008, .57), (.0, .59)], palette.brass(), 20)
        o.location, o['lm'] = (s * .42, F - .09, .035), 'vert'
    box('fireback', (-fw, F + .60, 0), (fw, F + .64, fh + .2), so)
    box('hood', (-fw, F, fh), (fw, F + .62, fh + .03), so)
    box('hearth', (-fw, F, -.02), (fw, F + .62, .02), so)
    box('lintel', (-fw - .02, F - d + .06, fh), (fw + .02, F + .02, 1.34), black, .006)
    box('entab', (-fw - .46, F - d + .02, 1.34), (fw + .46, F, 1.62), black, .010)
    box('tablet', (-.62, F - d + .004, 1.385), (.62, F - d + .022, 1.575), white, .008)
    sc, leaves = [], []
    for s in (-1, 1):  # a running vine: one waving stem, and at every wave a tendril curling back into the hollow
        wave = lambda u: 1.48 + .040 * math.sin(u / .098 * math.pi)
        sc.append([(s * (.085 + i / 60 * .49), F - d - .002, wave(i / 60 * .49)) for i in range(61)])
        for k in range(5):
            u, up = .049 + k * .098, 1 if k % 2 == 0 else -1
            c, z = .085 + u, 1.48 - up * .012
            sc.append([(s * (c + .034 * (1 - t / 30) * math.cos(-up * (t * .30 - .4) + math.pi)), F - d - .003, z + .034 * (1 - t / 30) * math.sin(-up * (t * .30 - .4) + math.pi)) for t in range(26)])
            leaves += [((s * (c + .040), 1.48 + up * .036), (s * .7, up * .75), .034), ((s * (c - .046), 1.48 - up * .052), (-s * .8, -up * .5), .024)]
    sc.append([(.052 * (1 - t / 60) * math.sin(t * .28), F - d - .004, 1.448 + .070 * t / 46 + .022 * math.cos(t * .28)) for t in range(46)])
    v, f = [], []
    for (x, z), (dx, dz), l in leaves:  # small pointed leaves, raised along the vein
        q, n = math.hypot(dx, dz), len(v)
        dx, dz = dx / q, dz / q
        v += [(x + dx * l * a - dz * l * w, F - d + .004 - h, z + dz * l * a + dx * l * w) for a, w, h in ((-.5, 0, .004), (-.1, .30, .003), (.5, 0, .002), (-.1, -.30, .003), (-.05, 0, .011))]
        for i in range(4):
            t = (n + i, n + (i + 1) % 4, n + 4)
            a, b, c = (Vector(v[j]) for j in t)
            f.append(t if (b - a).cross(c - a).y < 0 else t[::-1])
    mesh('shell_leaves', v, f, white)['lm'] = 'vert'
    tube('shell_scrolls', sc, .0062, white, 1)['lm'] = 'vert'
    for o, z0, z1 in ((.04, 1.62, 1.66), (.09, 1.66, 1.69), (.13, 1.69, 1.745)):
        box('mantel', (-fw - .46 - o, F - d + .02 - o, z0), (fw + .46 + o, F, z1), black, .013)
    box('hearthstone', (-1.55, F - 1.05, 0), (1.55, F, .035), black, .012)
    # a pierced brass fender, and the irons standing by
    y = F - .98
    v = []
    for a, b in (((-1.42, F - .42), (-1.42, y)), ((-1.42, y), (1.42, y)), ((1.42, y), (1.42, F - .42))):
        n = max(2, round(math.dist(a, b) / .055))
        for i in range(n + 1):
            p = [a[k] + (b[k] - a[k]) * i / n for k in (0, 1)]
            v.append([(p[0], p[1], .06), (p[0], p[1], .165)])
    tube('shell_fenderbars', v, .0045, palette.brass(), 0)['lm'] = 'vert'
    path = [(-1.42, F - .42), (-1.42, y), (1.42, y), (1.42, F - .42)]
    tube('shell_fenderrail', [[(p[0], p[1], .172) for p in path], [(p[0], p[1], .055) for p in path]], .012, palette.brass(), 2)['lm'] = 'vert'
    sx, sy = 1.22, F - .62
    lathe('shell_ironstand', [(.0001, .035), (.09, .035), (.092, .05), (.03, .065), (.009, .08), (.009, .66), (.02, .68), (.022, .70), (.0001, .73)], palette.brass(), 16).location = (sx, sy, 0)
    irons = []
    for k, a in enumerate((.3, 2.4, 4.5)):
        x, yy = sx + .055 * math.cos(a), sy + .055 * math.sin(a)
        irons.append([(x, yy, .10), (x, yy, .62)])
        lathe('shell_irontop', [(.006, .60), (.014, .63), (.016, .66), (.007, .69), (.0001, .70)], palette.brass(), 10).location = (x, yy, 0)
        box('irontip', (x - (.045 if k == 1 else .012), yy - .008, .06), (x + (.045 if k == 1 else .012), yy + .008, .15), iron, .004, True)
    irons.append([(sx + .06 * math.cos(t), sy + .06 * math.sin(t), .56) for t in np.linspace(0, math.tau, 17)])
    tube('shell_irons', irons, .0055, iron, 1)['lm'] = 'vert'


def doors():
    wood, gilt = palette.ebony(), palette.gilt()
    for s in (-1, 1):
        a, c = sorted((s * .0015, s * 1.0))
        box('leaf', (a, B - .06, 0), (c, B - .01, 3.0), wood, .004)
        for z0, z1 in ((.18, .95), (1.08, 2.05), (2.18, 2.86)):
            box('dpanel', (a + .13, B - .02, z0), (c - .13, B + .012, z1), wood, .022)
            tube('shell_dbead', [[(a + .11, B - .008, z0 - .02), (c - .11, B - .008, z0 - .02), (c - .11, B - .008, z1 + .02), (a + .11, B - .008, z1 + .02), (a + .11, B - .008, z0 - .02)]], .009, gilt, 1)['lm'] = 'vert'
        o = lathe('shell_knob', [(.0001, .055), (.02, .052), (.031, .038), (.030, .022), (.012, .012), (.012, .003), (.034, .002), (.034, -.004)], palette.brass(), 16)
        o.rotation_euler, o.location, o['lm'] = (-math.pi / 2, 0, 0), (s * .075, B - .01, 1.05), 'vert'
        a, c = sorted((s * 1.0, s * 1.16))
        box('architrave', (a, B - .05, 0), (c, B + .07, 3.16), wood, .014)
    box('overdoor', (-1.16, B - .05, 3.0), (1.16, B + .07, 3.16), wood, .014)
    box('overcap', (-1.28, B - .05, 3.16), (1.28, B + .15, 3.24), wood, .016)
    # a carved pediment: two scrolls and a shell between them
    lines = []
    for s in (-1, 1):
        lines.append([(s * (1.12 - 1.0 * t), B + .05, 3.27 + .36 * t ** 1.6) for t in np.linspace(0, .82, 10)] + [(s * (.30 + .10 * (1 - q / 26) * math.cos(q * .32 + .9) - .03), B + .05, 3.53 + .10 * (1 - q / 26) * math.sin(q * .32 + .9)) for q in range(22)])
    tube('shell_pediment', lines, .026, wood, 2)['lm'] = 'vert'
    tube('shell_shell', [[(0, B + .05, 3.26), (.17 * math.sin(a), B + .05 + .02, 3.26 + .24 * math.cos(a))] for a in np.linspace(-1.1, 1.1, 9)], .016, gilt, 1)['lm'] = 'vert'


def curtains():
    vel, gilt, brass = palette.green_velvet(), palette.gilt(), palette.brass()

    def hang(place, c, half, seed, side):
        for s in (-1, 1):
            a, b = sorted((s * (half - .06), s * (half + .44)))
            o = drape('tmp', a, b, 0, .012, 4.36, vel, 5, .07, seed=seed + s)
            nx, nz, k = 200, 110, (5, 5)  # keep every fifth thread: the folds stay, the weight goes
            P = np.array([v.co for v in o.data.vertices]).reshape(nz + 1, nx + 1, 3)[::k[1], ::k[0]]
            h = np.linspace(0, 1, P.shape[0])[:, None]
            pull = np.exp(-((h * 4.36 - 1.35) / .55) ** 2) * .55 + np.clip(1 - h * 4.36 / 1.35, 0, 1) * .28  # gathered by a tie-back
            edge = (a if s < 0 else b) - s * .06
            P[..., 0] = P[..., 0] * (1 - pull) + edge * pull
            P[..., 1] *= 1 - .35 * pull
            bpy.data.objects.remove(o)
            m, n = P.shape[:2]
            uv = [(i / (n - 1) * 1.5, j / (m - 1) * 4.36) for j in range(m) for i in range(n)]
            o = mesh('shell_curtain', [tuple(p) for p in P.reshape(-1, 3)], [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(m - 1) for i in range(n - 1)], vel, True, uv)
            o['lm'] = 'vert'
            if side:
                o.rotation_euler, o.location = (0, 0, -math.pi / 2), (W - .17, c, 0)
            else:
                o.location = (c, F - .17, 0)
            u = c + (-1 if side else 1) * (edge - s * .02)
            loop = [place(u + .10 * math.cos(t), -.17 - .085 * math.sin(t), 1.35 - .05 * math.cos(t) * (1 if side else -1) * s) for t in np.linspace(0, math.tau, 25)]
            tube('shell_tieback', [loop], .012, m3.solid('gold_cord', (.42, .27, .09), .55, sheen=.4), 2)['lm'] = 'vert'
        # a swagged pelmet hides the pole
        n, m = 48, 9
        u0, u1 = c - half - .56, c + half + .56
        v, uv = [], []
        for i in range(n + 1):
            t = i / n
            drop = .20 + .20 * abs(math.sin(t * math.pi * 3)) ** .8 * (1 if True else 0)
            for j in range(m):
                q = j / (m - 1)
                v.append(place(u0 + (u1 - u0) * t, -.27 - .035 * math.sin(q * math.pi * 3 + math.sin(t * math.pi * 3) * 2) * q - .02 * abs(math.sin(t * math.pi * 3)), 4.46 - drop * q))
                uv.append((t * 2.6, q * .5))
        o = inward(mesh('shell_pelmet', v, [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(n) for j in range(m - 1)], vel, True, uv), (0, 0, 4.2))
        o['lm'] = 'vert'
        for u in (u0, u1):
            on(place, 'pelmetend', min(u, u + (.02 if u == u1 else -.02)), max(u, u + (.02 if u == u1 else -.02)), -.27, 0, 4.24, 4.46, vel, 0, True)
        on(place, 'cornicebox', u0 - .05, u1 + .05, -.33, 0, 4.44, 4.50, gilt, .016, True)
        hem = [v[i * m + m - 1] for i in range(n + 1)]
        lines = []
        for i in range(n):  # bullion fringe
            for k in (0, .5):
                p = [hem[i][q] + (hem[i + 1][q] - hem[i][q]) * k for q in range(3)]
                lines.append([(p[0], p[1], p[2] + .005), (p[0], p[1], p[2] - .055)])
        tube('shell_fringe', lines, .008, m3.solid('gold_cord', (.42, .27, .09), .55, sheen=.4), 0)['lm'] = 'vert'
    for i, c in enumerate(WINS):
        hang(right, c, .98, 10 * i, True)
    for i, c in enumerate(SIDE):
        hang(front, c, .70, 50 + 10 * i, False)


def build():
    dam = palette.damask()
    mesh('shell_floor', [(-W, B, 0), (W, B, 0), (W, F, 0), (-W, F, 0)], [(0, 1, 2, 3)], floor())
    z = (.62, 4.35)
    wall(right, B, F, .3, 4.55, [(c - .98, c + .98, *z) for c in WINS], dam)
    wall(left, B, F, .3, 4.55, [], dam)
    wall(front, -W, W, .3, 4.55, [(-.84, .84, .3, 1.3)] + [(c - .70, c + .70, *z) for c in SIDE], dam)
    wall(back, -W, W, .3, 4.55, [(-1.0, 1.0, .3, 3.0)], dam)
    for c in WINS:
        window(right, c, .98, *z, 3, [2.15, 3.3])
    for c in SIDE:
        window(front, c, .70, *z, 2, [2.15, 3.3])
    panelling(left, .80, F, 'x')
    ed = [B] + [c + s * 1.12 for c in WINS for s in (-1, 1)] + [F]
    for a, c in zip(ed[::2], ed[1::2]):
        panelling(right, a, c, 'x')
    for c in WINS:
        panelling(right, c - 1.12, c + 1.12, 'x', .48)
    for s in (-1, 1):
        for a, c, z1 in ((1.26, 2.22, DADO), (2.22, 3.88, .48), (3.88, W, DADO)):
            panelling(front, *sorted((s * a, s * c)), 'y', z1)
    panelling(back, 1.16, W, 'y')
    panelling(back, -2.98, -1.16, 'y')
    ceiling()
    chimneypiece()
    logs()
    doors()
    curtains()


if __name__ == '__main__':
    m3.start()
    build()
    print(m3.tris())
