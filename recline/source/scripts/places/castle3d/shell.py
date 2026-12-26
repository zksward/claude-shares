"""The chamber itself: walls, vault, windows, archways and the passages behind them, the great hearth, the doors and the dais."""
import importlib.util
import math
import os
import random

import place
import m3
import numpy as np
import palette
from bpy import data  # noqa: F401
from mathutils import Vector
from m3 import kit
from kit import arch, lathe, mesh, tube
from curios_geo import Geo

W, F, B = 5.2, 6.2, -6.6
ZS, RISE = 3.4, 2.8                       # where the vault springs, and how far it climbs
BAYS = [F, F - 12.8 / 3, F - 25.6 / 3, B]
HB = 12.8 / 6                             # half a bay
WINS = (4.07, -.2, -4.47)
GLASS = 6.15
BOX = dict(lo=[-W, B, 0], hi=[W, F, ZS + RISE], glass=GLASS)
FIRE = dict(p=[0, 5.74, .20], w=1.30, h=.95)
PANES = []
WINDOWS = []                              # one list of panes per window, for the sky that comes in

right = lambda u, d, z: (W + d, u, z)     # u along the wall, d outwards from the room, z up
left = lambda u, d, z: (-W - d, u, z)
front = lambda u, d, z: (u, F + d, z)
back = lambda u, d, z: (u, B - d, z)


def web(): return m3.image('web', f'{m3.ASSETS}/tex/white_sandstone_bricks_03/diff.jpg', f'{m3.ASSETS}/tex/white_sandstone_bricks_03/nor.jpg', f'{m3.ASSETS}/tex/white_sandstone_bricks_03/rough.jpg', tint=(.60, .52, .43), sat=.6)
def flags(): return m3.tile('floor', 'large_grey_tiles', 2.6, tint=(.50, .42, .34), sat=.35, rough=-.12, bump=.9)
def soot(): return m3.tile('soot', 'white_sandstone_bricks_03', 1.3, tint=(.0085, .0072, .0066), sat=.15, rough=.2)


def h(t):
    """The curve of every vault in the room: nearly round, with a hint of a point."""
    t = min(1.0, abs(t))
    return RISE * (.86 * math.sqrt(max(0.0, 1 - t ** 2.2)) + .14 * (1 - t))


def box(name, lo, hi, mat, bevel=0.0, vert=False):
    o = kit.box('shell_' + name, lo, hi, mat, 0)
    if bevel:
        b = o.modifiers.new('b', 'BEVEL')
        b.width, b.segments, b.limit_method = bevel, 1, 'NONE'
        b.harden_normals = True
    if vert:
        o['lm'] = 'vert'
    return o


def face(name, v, f, mat, to, uv=None, smooth=False, vert=False):
    """A sheet of faces that all look towards the point `to` (or along the direction to(centre))."""
    v = [Vector(p) for p in v]
    out = []
    for q in f:
        c = sum((v[i] for i in q), Vector()) / len(q)
        n = Vector()
        for i in range(len(q)):
            a, b = v[q[i]], v[q[(i + 1) % len(q)]]
            n += a.cross(b)
        if n.length < 1e-9:
            continue
        t = to(c) if callable(to) else Vector(to) - c
        out.append(tuple(q) if n.dot(Vector(t)) > 0 else tuple(reversed(q)))
    o = mesh('shell_' + name, [tuple(p) for p in v], out, mat, smooth, uv)
    if vert:
        o['lm'] = 'vert'
    return o


def topof(pts):
    """Height of an arch's line above u."""
    xs, zs = [p[0] for p in pts], [p[1] for p in pts]
    return lambda u: float(np.interp(u, xs, zs))


def wall(place_, u0, u1, top, holes, us, to):
    """Upright strips from the floor to top(u). holes: (from, to, sill, height(u), breaks)."""
    cuts = sorted({round(x, 5) for x in [u0, u1, *us] + [x for q in holes for x in (q[0], q[1], *q[4])] if u0 - 1e-6 <= x <= u1 + 1e-6})
    v, f = [], []

    def quad(a, b, z):
        if max(z[2] - z[1], z[3] - z[0]) < 1e-4:
            return
        k = len(v)
        v.extend((place_(a, 0, z[0]), place_(b, 0, z[1]), place_(b, 0, z[2]), place_(a, 0, z[3])))
        f.append((k, k + 1, k + 2, k + 3))
    for a, b in zip(cuts, cuts[1:]):
        q = next((q for q in holes if q[0] - 1e-6 <= a and b <= q[1] + 1e-6), None)
        e = 1e-7
        if q:
            quad(a, b, (0, 0, q[2], q[2]))
            quad(a, b, (q[3](a + e), q[3](b - e), top(b), top(a)))
        else:
            quad(a, b, (0, 0, top(b), top(a)))
    face('wall', v, f, palette.ashlar(), to)


def bar(name, pts, inn, prof, mat, closed=False, vert=True, smooth=True):
    """Runs a moulding along a line. prof: (sideways, inwards) pairs, a closed outline; inn(i, p, t): the inward direction there."""
    P = [Vector(p) for p in pts]
    n, k = len(P), len(prof)
    v = []
    for i, p in enumerate(P):
        a, b = P[(i - 1) % n if closed else max(0, i - 1)], P[(i + 1) % n if closed else min(n - 1, i + 1)]
        t = (b - a).normalized()
        d = Vector(inn(i, p, t) if callable(inn) else inn)
        d = (d - t * d.dot(t)).normalized()
        s = t.cross(d)
        q = 1.0
        if 0 < i < n - 1 or closed:
            q = 1 / max(.55, math.sqrt((1 + (p - a).normalized().dot((b - p).normalized())) / 2))
        v += [p + s * x * q + d * y for x, y in prof]
    f = [(i * k + j, i * k + (j + 1) % k, ((i + 1) % n) * k + (j + 1) % k, ((i + 1) % n) * k + j) for i in range(n if closed else n - 1) for j in range(k)]
    o = mesh('shell_' + name, [tuple(p) for p in v], f, mat, smooth)
    c = [sum((v[i * k + j] for j in range(k)), Vector()) / k for i in range(n)]
    for p in o.data.polygons:
        if p.normal.dot(Vector(p.center) - c[min(p.vertices) // k]) < 0:
            p.flip()
    if smooth:
        import bpy
        bpy.context.view_layer.objects.active = o
        o.data.set_sharp_from_angle(angle=math.radians(38))
    if vert:
        o['lm'] = 'vert'
    return o


ROLL = lambda w, d: [(-w, 0), (-w, d * .45), (-w * .62, d * .52), (-w * .50, d * .70), (-w * .42, d * .92), (0, d * 1.06), (w * .42, d * .92), (w * .50, d * .70), (w * .62, d * .52), (w, d * .45), (w, 0)]
CHAMFER = lambda w, d: [(-w, 0), (-w, d * .4), (-w * .42, d), (w * .42, d), (w, d * .4), (w, 0)]


def vault():
    m, st = web(), palette.dressed()
    n = 14
    T = [math.sin(i / n * math.pi / 2) for i in range(n + 1)]
    L = [0.0]
    for a, b in zip(T, T[1:]):
        L.append(L[-1] + math.hypot((b - a), (h(b) - h(a)) / 3.3))
    for c in [(p + q) / 2 for p, q in zip(BAYS, BAYS[1:])]:
        for s in (-1, 1):
            for along in (True, False):
                v, uv, idx = [], [], []
                a, b = (W, HB) if along else (HB, W)
                for q in (-1, 1):  # two flanks of each cell meet at its ridge
                    k0 = len(v)
                    for t, l in zip(T, L):
                        for e in (t, 1.0):
                            p = (s * a * e, q * b * t) if along else (q * b * t, s * a * e)
                            v.append((p[0], c + p[1], ZS + h(t)))
                            uv.append((a * e / 1.9, q * l * b / 1.9 + (.31 if along else 0)))
                    idx += [(k0 + 2 * i, k0 + 2 * i + 1, k0 + 2 * i + 3, k0 + 2 * i + 2) for i in range(n)]
                face('web', v, idx, m, lambda p, c=c: Vector((0, c, 1.5)) - p, uv, True)
        tt = [math.sin(x * math.pi / 2) for x in np.linspace(-1, 1, 33)]
        for s in (-1, 1):
            bar('rib', [(W * t, c + s * HB * t, ZS + h(t) + (.03 if abs(t) < .98 else -.08)) for t in tt], lambda i, p, t: (0, 0, -1) if abs(t.z) < .98 else (-p.x, 0, 0), ROLL(.12, .24), st)
        # carved bosses where the ribs meet
        g = Geo('shell_boss')
        o = Vector((0, c, ZS + RISE - .16))
        g.lathe([(.0001, -.17), (.05, -.165), (.085, -.135), (.095, -.10), (.13, -.075), (.20, -.06), (.23, -.02), (.21, .06), (.15, .10)], st, 18, at=o)
        for i in range(8):
            a = i * math.tau / 8 + .2
            d = Vector((math.cos(a), math.sin(a), 0))
            g.leaf([o + d * .07 + Vector((0, 0, -.125)), o + d * .14 + Vector((0, 0, -.135)), o + d * .21 + Vector((0, 0, -.10)), o + d * .27 + Vector((0, 0, -.03))], .055, (0, 0, -1), st, .4, lobes=3)
        g.done()['lm'] = 'vert'
        for s in (-1, 1):  # ribs against the walls
            bar('wallrib', [(s * W, c + HB * t, ZS + h(t)) for t in tt], lambda i, p, t, s=s: (-s, 0, 0), CHAMFER(.09, .13), st)
    tt = [math.sin(x * math.pi / 2) for x in np.linspace(-1, 1, 41)]
    for y in BAYS[1:-1]:
        bar('rib', [(W * t, y, ZS + h(t) + (.02 if abs(t) < .98 else -.08)) for t in tt], lambda i, p, t: (0, 0, -1) if abs(t.z) < .98 else (-p.x, 0, 0), ROLL(.17, .30), st)
    for y, s in ((F, -1), (B, 1)):
        bar('wallrib', [(W * t, y, ZS + h(t)) for t in tt], (0, s, 0), CHAMFER(.10, .14), st)
    bar('ridge', [(0, B + (F - B) * i / 24, ZS + RISE + .03) for i in range(25)], (0, 0, -1), CHAMFER(.09, .13), st)


def shafts():
    st = palette.dressed()
    cap = [(1.0, 2.96), (1.25, 2.965), (1.3, 2.985), (1.22, 3.01), (1.02, 3.02), (1.03, 3.08), (1.15, 3.17), (1.45, 3.25), (1.62, 3.275)]
    foot = [(1.85, .16), (1.85, .22), (1.72, .245), (1.42, .27), (1.32, .30), (1.42, .33), (1.28, .355), (1.0, .37)]
    for s in (-1, 1):
        for y in BAYS:
            end = y in (F, B)
            for dy, r, out in ((0, .082, .135), (-.135, .055, .07), (.135, .055, .07)):
                if end and dy * (1 if y == F else -1) > 0:
                    continue
                yy = y + dy - (0 if not end else (.135 if y == F else -.135) if dy == 0 else 0)
                g = Geo('shell_shaft')
                at = (s * (W - out), yy, 0)
                g.lathe([(k * r, z) for k, z in foot] + [(r, 1.7)] + [(k * r, z) for k, z in cap], st, 14 if r > .06 else 10, at=at)
                for i in range(6 if r > .06 else 4):  # stiff leaves under the slab
                    a = i * math.tau / (6 if r > .06 else 4) + .4
                    d = Vector((math.cos(a), math.sin(a), 0))
                    if d.x * s > .55:
                        continue
                    o = Vector(at)
                    g.leaf([o + d * r * 1.02 + Vector((0, 0, 3.03)), o + d * r * 1.12 + Vector((0, 0, 3.12)), o + d * r * 1.5 + Vector((0, 0, 3.215)), o + d * r * 1.95 + Vector((0, 0, 3.225)), o + d * r * 1.9 + Vector((0, 0, 3.19))], r * .55, d, st, .35)
                g.done()['lm'] = 'vert'
            e0, e1 = (y - .31, y) if y == F else (y, y + .31) if y == B else (y - .235, y + .235)
            box('abacus', (min(s * W, s * (W - .26)), e0, 3.275), (max(s * W, s * (W - .26)), e1, 3.40), st, .018, True)
            box('plinth', (min(s * W, s * (W - .27)), e0 - (.0 if y != F else .01), 0), (max(s * W, s * (W - .27)), e1, .16), st, .016, True)


def reveal(place_, pts, d0, d1, k0, k1, mat, mid):
    """The inside of an opening: pts (u, z) from foot to foot; k scales it sideways about `mid` as it goes deeper."""
    v, f = [], []
    for u, z in pts:
        v += [place_(mid + (u - mid) * k0, d0, z), place_(mid + (u - mid) * k1, d1, z)]
    f = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(pts) - 1)]
    return face('reveal', v, f, mat, place_(mid, (d0 + d1) / 2, min(p[1] for p in pts) * .5 + max(p[1] for p in pts) * .5 - .3), None, True)


def outline(c, half, z0, spring, rise, n=9):
    a = arch(half, spring, rise, n)
    return [(c - half, z0)] + [(c + x, z) for x, z in a] + [(c + half, z0)]


def window(c):
    st, lead = palette.dressed(), m3.solid('lead', (.03, .03, .032), .55, .6)
    pl = lambda u, d, z: right(c + u, d, z)
    line = outline(0, 1.0, .55, 2.4, 1.5)
    ks = .84
    reveal(pl, line, 0, GLASS - W, 1.0, ks, st, 0)
    face('sill', [pl(-1, 0, .55), pl(1, 0, .55), pl(ks, GLASS - W, .55), pl(-ks, GLASS - W, .55)], [(0, 1, 2, 3)], st, lambda p: (0, 0, 1))
    box('sillnose', (W - .05, c - 1.08, .47), (W + .02, c + 1.08, .55), st, .014)
    # a moulded arch round the opening
    bar('hoodmould', [pl(x * 1.07, 0, z if z < 2.4 else 2.4 + (z - 2.4) * 1.05) for x, z in line], (-1, 0, 0), ROLL(.075, .085), st)
    # the parapet under the glass, then two lights with a quatrefoil over them
    d = GLASS - W
    face('parapet', [pl(-ks, d, .55), pl(ks, d, .55), pl(ks, d, .98), pl(-ks, d, .98)], [(0, 1, 2, 3)], palette.ashlar(), lambda p: (-1, 0, 0))
    box('innersill', (GLASS - .10, c - ks, .95), (GLASS + .02, c + ks, 1.02), st, .012)
    P = lambda pts, e=0: [pl(x, d - e, z) for x, z in pts]
    big = [(x * ks, z) for x, z in line]
    w = CHAMFER(.055, .10)
    face_in = (-1, 0, 0)
    bar('tracery', P([(big[0][0], 1.0)] + big[1:-1] + [(big[-1][0], 1.0)]), face_in, CHAMFER(.07, .11), st)
    hw = ks / 2
    for s in (-1, 1):
        q = arch(hw, 2.25, .62, 7)
        bar('tracery', P([(s * hw + x, z) for x, z in q]), face_in, w, st)
    bar('tracery', P([(0, 1.0), (0, 1.6), (0, 2.46)]), face_in, CHAMFER(.065, .13), st)
    o = Vector((0, 3.12))
    bar('tracery', P([(o.x + .33 * math.cos(a), o.y + .33 * math.sin(a)) for a in np.linspace(0, math.tau, 33)[:-1]]), face_in, w, st, True)
    foil = []
    for i in range(4):
        a0 = i * math.pi / 2
        m_ = o + Vector((math.cos(a0), math.sin(a0))) * .155
        foil += [(m_.x + .135 * math.cos(a0 + t), m_.y + .135 * math.sin(a0 + t)) for t in np.linspace(-2.05, 2.05, 9)]
    bar('cusp', P(foil), face_in, CHAMFER(.022, .07), st, True)
    # small leaded quarries, and iron bars to stiffen them
    top = topof(big[1:-1])
    lines = []
    for k in range(-40, 60):
        for s in (-1, 1):
            pts = [(x, 1.0 + k * .165 + s * x * 1.35) for x in np.linspace(-ks, ks, 601)]
            run = [p for p in pts if .99 < p[1] < top(p[0]) + .02]
            if len(run) > 1:
                lines.append([pl(run[0][0], d + .02, run[0][1]), pl(run[-1][0], d + .02, run[-1][1])])
    tube('shell_cames', lines, .0042, lead, 0)['lm'] = 'vert'
    tube('shell_saddle', [[pl(-ks, d - .02, z), pl(ks, d - .02, z)] for z in (1.42, 1.84, 2.26)], .0075, palette.iron(), 1)['lm'] = 'vert'
    p = [list(pl(x, d + .03, z)) for x, z in ((-ks, 1.0), (ks, 1.0), (ks, 3.9), (-ks, 3.9))]
    PANES.append(p)
    WINDOWS.append([p])


def archway(place_, c, s):
    """A pointed archway with a passage behind it that bends away to the left; s is +1 beyond the hearth wall and -1 beyond the doors."""
    st, wl = palette.dressed(), palette.ashlar()
    line = outline(c, .75, 0, 1.75, 1.0)
    reveal(place_, line, 0, .55, 1, 1, st, c)
    inn = (0, -s, 0)
    for k, w, dd in ((1.0, .05, .06), (1.17, .085, .095)):
        bar('archmould', [place_(c + (x - c) * k, 0, z if z < 1.75 else 1.75 + (z - 1.75) * k) for x, z in line], inn, ROLL(w, dd), st)
    x0, x1, d0, d1, hh = c - .95, c + .95, .55, 2.85, 3.0
    y = lambda d: place_(0, d, 0)[1]
    mid = Vector((c, y(1.7), 1.5))
    # the passage: near wall round the arch, right wall, end wall, and the opening on the left
    a = topof(line[1:-1])
    us = [x0] + [p[0] for p in line[1:-1]] + [x1]
    v, f = [], []
    for u, w in zip(us, us[1:]):
        k = len(v)
        ina = u >= c - .751 and w <= c + .751
        lo = (a(u), a(w)) if ina else (0, 0)
        v += [place_(u, d0, lo[0]), place_(w, d0, lo[1]), place_(w, d0, hh), place_(u, d0, hh)]
        f.append((k, k + 1, k + 2, k + 3))
    face('passage', v, f, wl, mid)
    q = lambda *p: face('passage', p, [(0, 1, 2, 3)], wl, mid)
    q((x1, y(d0), 0), (x1, y(d1), 0), (x1, y(d1), hh), (x1, y(d0), hh))
    far = -7.6
    q((far, y(d1), 0), (x1, y(d1), 0), (x1, y(d1), hh), (far, y(d1), hh))
    e = 1.15
    q((x0, y(d0), 0), (x0, y(e), 0), (x0, y(e), hh), (x0, y(d0), hh))
    q((far, y(e), 0), (x0, y(e), 0), (x0, y(e), hh), (far, y(e), hh))
    face('passage', [(far, y(e), 0), (far, y(d1), 0), (far, y(d1), hh), (far, y(e), hh)], [(0, 1, 2, 3)], wl, mid)
    up = lambda p: (0, 0, 1)
    dn = lambda p: (0, 0, -1)
    for z, dr, mt in ((0, up, flags()), (hh, dn, st)):
        L = [((x0, d0), (x1, d1)), ((far, e), (x0, d1))] + ([((c - .75, 0), (c + .75, d0))] if z == 0 else [])
        for (xa, da), (xb, db) in L:
            face('floor' if z == 0 else 'passage', [(xa, y(da), z), (xb, y(da), z), (xb, y(db), z), (xa, y(db), z)], [(0, 1, 2, 3)], mt, dr)
    # a torch on the end wall, to walk towards
    p = place_(c + .25, d1, 0)
    g = Geo('shell_cresset')
    iron = palette.iron()
    t = Vector((p[0], p[1] - s * .20, 1.86))
    g.tube([(p[0], p[1], 1.62), (p[0], p[1] - s * .10, 1.60), (p[0], p[1] - s * .19, 1.68), tuple(t)], .013, iron, 6)
    g.lathe([(.012, -.02), (.05, .0), (.075, .05), (.088, .13), (.080, .135), (.0001, .09)], iron, 10, at=tuple(t))
    g.done()['lm'] = 'vert'
    m3.torch((t.x, t.y, t.z + .10), 26)


def doors():
    c, st, wood, iron = .9, palette.dressed(), palette.planks(), palette.iron()
    line = outline(c, 1.3, 0, 1.9, 1.6)
    reveal(back, line, 0, .34, 1, 1, st, c)
    for k, w, dd in ((1.0, .055, .06), (1.10, .08, .10), (1.20, .05, .055)):
        bar('archmould', [back(c + (x - c) * k, 0, z if z < 1.9 else 1.9 + (z - 1.9) * k) for x, z in line], (0, 1, 0), ROLL(w, dd), st)
    a = topof(line[1:-1])
    us = [p[0] for p in line[1:-1]]
    v, f = [], []
    for u, w in zip(us, us[1:]):
        k = len(v)
        v += [back(u, .30, 0), back(w, .30, 0), back(w, .30, a(w) + .02), back(u, .30, a(u) + .02)]
        f.append((k, k + 1, k + 2, k + 3))
    face('door', v, f, wood, lambda p: (0, 1, 0))
    box('meeting', (c - .05, B - .30, 0), (c + .05, B - .262, a(c) - .01), wood, .01, True)
    for i in range(9):
        kit.box('shell_meetstud', (c - .016, B - .264, .25 + i * .34), (c + .016, B - .254, .282 + i * .34), iron, 0)['lm'] = 'vert'
    g = Geo('shell_hinge')
    for s in (-1, 1):
        for z in (.55, 1.30, 2.05):
            u0, u1 = c + s * 1.27, c + s * .22
            g.box((min(u0, u1), B - .298, z - .030), (max(u0, u1), B - .285, z + .030), iron, .004)
            for i in range(5):
                u = u0 + (u1 - u0) * (i + .5) / 5
                g.bead((u, B - .283, z), .012, iron, 6)
            for e, l in ((-1, .085), (0, .115), (1, .085)):  # each strap ends in a forged trefoil
                t0 = Vector((u1, B - .290, z)); d = Vector((-s * math.cos(e * .85), 0, math.sin(e * .85)))
                g.leaf([t0 - Vector((-s * .02, 0, 0)), t0 + d * l * .4 + Vector((0, .006, 0)), t0 + d * l * .75 + Vector((0, .006, 0)), t0 + d * l], .042, (0, 1, 0), iron, .3)
            g.bead((u1, B - .284, z), .016, iron, 6)
        g.tube([(c + s * .17 + .075 * math.cos(t), B - .262 + .012 * math.sin(t), 1.17 + .075 * math.sin(t)) for t in np.linspace(0, math.tau, 17)], .009, iron, 6)
        g.lathe([(.0001, .02), (.028, .016), (.036, 0)], iron, 10, at=(c + s * .17, B - .27, 1.245))
    g.done()['lm'] = 'vert'
    face('floor', [back(c - 1.3, 0, 0), back(c + 1.3, 0, 0), back(c + 1.3, .34, 0), back(c - 1.3, .34, 0)], [(0, 1, 2, 3)], flags(), lambda p: (0, 0, 1))
    # the great bar, drawn back and leaning by the door
    box('drawbar', (c + 1.72, B + .02, 0), (c + 1.84, B + .14, 2.35), palette.oak(), .012, True)


def hearth():
    st, so = palette.dressed(), soot()
    y1, yb = 5.46, F + .62
    # the fire's own room, narrowing to the back
    hw, bw, oh = 1.10, .82, 1.55
    q = lambda *p: face('firebox', p, [(0, 1, 2, 3)], so, (0, 5.4, .7))
    q((-bw, yb, 0), (bw, yb, 0), (bw, yb, 2.3), (-bw, yb, 2.3))
    for s in (-1, 1):
        q((s * hw, F - .02, 0), (s * bw, yb, 0), (s * bw, yb, 2.3), (s * hw, F - .02, 2.3))
        q((s * hw, y1 + .25, 1.62), (s * hw, F, 1.62), (s * hw, F, 2.3), (s * hw, y1 + .25, 2.3))
    q((-hw, y1 + .25, 1.62), (hw, y1 + .25, 1.62), (hw, y1 + .25, 2.3), (-hw, y1 + .25, 2.3))
    face('firebox', [(-hw, y1 + .25, 2.3), (hw, y1 + .25, 2.3), (hw, yb, 2.3), (-hw, yb, 2.3)], [(0, 1, 2, 3)], so, lambda p: (0, 0, -1))
    face('firebox', [(-hw, F, .001), (hw, F, .001), (bw, yb, .001), (-bw, yb, .001)], [(0, 1, 2, 3)], so, lambda p: (0, 0, 1))
    xs = [-1.75, -1.02, -.38, .30, 1.06, 1.75]
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        for c, e in (((4.75, 5.30 + .1 * (i % 2)), (5.30 + .1 * (i % 2), F))):
            box('hearthstone', (a + .003, c + .003, -.03), (b - .003, e - .003, .014), st, .006)
    for s in (-1, 1):
        a, b = sorted((s * hw, s * 1.53))
        box('jamb', (a, y1 + .16, 0), (b, F, 1.36), st, .012)
        for dx in (-.13, .13):  # a pair of colonnettes on each side
            r, x = .062, s * (hw + .215) + dx
            g = Geo('shell_colonnette')
            g.lathe([(r * k, z) for k, z in ((1.9, .10), (1.9, .15), (1.6, .175), (1.3, .20), (1.45, .225), (1.0, .25), (1.0, .75), (1.0, 1.10), (1.25, 1.105), (1.25, 1.125), (1.02, 1.135), (1.1, 1.20), (1.5, 1.28), (1.75, 1.30))], st, 14, at=(x, y1 + .11, 0))
            for i in range(6):
                t = i * math.tau / 6 + .5
                d = Vector((math.cos(t), math.sin(t), 0))
                o = Vector((x, y1 + .11, 0))
                g.leaf([o + d * r * 1.05 + Vector((0, 0, 1.15)), o + d * r * 1.25 + Vector((0, 0, 1.22)), o + d * r * 1.85 + Vector((0, 0, 1.275)), o + d * r * 1.8 + Vector((0, 0, 1.245))], r * .55, d, st, .35)
            g.done()['lm'] = 'vert'
        box('jambfoot', (a - .02, y1 - .03, 0), (b + .02, y1 + .20, .10), st, .012, True)
        box('jambcap', (a - .03, y1 - .02, 1.30), (b + .03, F, 1.40), st, .016)
        # a carved bracket carries the beam
        box('corbel', (a + .02, y1 - .01, 1.40), (b - .02, F, 1.56), st, .02)
    # the beam: seven stones locked together, with a shallow carved vine along it
    xs = [-1.60, -1.10, -.72, -.30, .30, .72, 1.10, 1.60]
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        box('beam', (a + .0015, y1 + (.003 if i % 2 else 0), 1.55), (b - .0015, y1 + .25, 1.93), st, .007)
    g = Geo('shell_vine')
    ring = lambda x, z, r, w, a0=0.0, a1=math.tau, n=20: g.tube([(x + r * math.cos(t), y1 - .002, z + r * math.sin(t)) for t in np.linspace(a0, a1, n)], w, st, 6)
    for s in (-1, 1):  # a quatrefoil in a ring on every stone, with a rose at its heart
        for x, r in ((1.35, .145), (.91, .135), (.51, .125)):
            x *= s
            ring(x, 1.742, r, .013, n=25)
            for i in range(4):
                a = i * math.pi / 2 + math.pi / 4
                ring(x + r * .47 * math.cos(a), 1.742 + r * .47 * math.sin(a), r * .40, .009, a - 2.25, a + 2.25, 13)
            for i in range(6):
                a = i * math.pi / 3
                g.bead((x + .024 * math.cos(a), y1 - .008, 1.742 + .024 * math.sin(a)), .0135, st, 7)
            g.bead((x, y1 - .014, 1.742), .014, st, 7)
    # and a shield in the middle
    out = [(-.125, 1.875), (.125, 1.875), (.125, 1.76), (.098, 1.675), (.055, 1.625), (0, 1.595), (-.055, 1.625), (-.098, 1.675), (-.125, 1.76)]
    g.slab(out, y1 - .026, y1 + .01, st)
    g.tube([(x, y1 - .026, z) for x, z in out + out[:2]], .011, st, 6)
    for z in (1.70, 1.755):
        g.tube([(-.098, y1 - .027, z - .025), (0, y1 - .030, z + .055), (.098, y1 - .027, z - .025)], .013, st, 6)
    g.done()['lm'] = 'vert'
    for o, z0, z1 in ((.03, 1.93, 1.97), (.075, 1.97, 2.00), (.12, 2.00, 2.06)):
        box('mantel', (-1.60 - o, y1 - o, z0), (1.60 + o, F, z1), st, .012)
    # the hood leans back to the wall as it climbs
    lo = [(-1.56, F, 2.06), (-1.56, y1 + .03, 2.06), (1.56, y1 + .03, 2.06), (1.56, F, 2.06)]
    hi = [(-.74, F, 5.35), (-.74, F - .20, 5.35), (.74, F - .20, 5.35), (.74, F, 5.35)]
    face('hood', lo + hi, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (4, 5, 6, 7)], palette.ashlar(), lambda p: (p.x, p.y - F, .3))
    L = lambda t, e=0: [tuple(Vector(a).lerp(Vector(b), t) + Vector((math.copysign(e, a[0]), -e if a[1] < F else 0, 0))) for a, b in zip(lo, hi)]
    for t, w in ((.0, .05), (.52, .045), (.985, .06)):
        bar('hoodband', L(t), lambda i, p, tt: (p.x, 0, 0) if i in (0, 3) else (p.x * .3, -1, 0), ROLL(w, w * 1.3), st)
    for s in (1, 2):
        bar('hoodedge', [L(t)[s] for t in np.linspace(0, .98, 7)], lambda i, p, tt: (p.x, -1, 0), ROLL(.035, .045), st)


def fire():
    """The manor's burning logs, on a bigger scale."""
    sp = importlib.util.spec_from_file_location('manor_shell', os.path.join(place.HERE, '..', 'manor3d', 'shell.py'))
    ms = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(ms)
    ms.F = -.24
    n = len(m3.LIGHTS)
    m3.group(m3.collect(ms.logs), (FIRE['p'][0], FIRE['p'][1], .02), 0, 1.28)
    for l in m3.LIGHTS[n:]:
        l['p'] = [l['p'][0] * 1.28, FIRE['p'][1] - .12, l['p'][2] * 1.28]
        l['w'] *= 1.75


def build():
    PANES.clear(); WINDOWS.clear()
    fl = flags()
    face('floor', [(-W, B, 0), (W, B, 0), (W, F, 0), (-W, F, 0)], [(0, 1, 2, 3)], fl, lambda p: (0, 0, 1))
    T = [math.sin(i / 14 * math.pi / 2) for i in range(15)]
    side = lambda u: ZS + h((u - (BAYS[min(2, int((F - u) / (2 * HB)))] - HB)) / HB)
    us = [b - HB + s * HB * t for b in BAYS[:3] for t in T for s in (-1, 1)] + BAYS
    wall(left, B, F, side, [], us, lambda p: (1, 0, 0))
    A = [(x, z) for x, z in arch(1.0, 2.4, 1.5, 9)]
    wall(right, B, F, side, [(c - 1, c + 1, .55, topof([(c + x, z) for x, z in A]), [c + x for x, _ in A]) for c in WINS], us, lambda p: (-1, 0, 0))
    ends = lambda u: ZS + h(u / W)
    ue = [s * W * t for t in T for s in (-1, 1)]
    P = arch(.75, 1.75, 1.0, 9)
    door = (-3.7 - .75, -3.7 + .75, 0, topof([(-3.7 + x, z) for x, z in P]), [-3.7 + x for x, _ in P])
    wall(front, -W, W, ends, [door, (-1.1, 1.1, 0, lambda u: 2.3, [])], ue, lambda p: (0, -1, 0))
    G = arch(1.3, 1.9, 1.6, 9)
    wall(back, -W, W, ends, [door, (-.4, 2.2, 0, topof([(.9 + x, z) for x, z in G]), [.9 + x for x, _ in G])], ue, lambda p: (0, 1, 0))
    vault(); shafts()
    for c in WINS:
        window(c)
    archway(front, -3.7, 1)
    archway(back, -3.7, -1)
    doors(); hearth(); fire()
    box('dais', (2.3, B, 0), (4.7, -5.2, .18), palette.dressed(), .014)


def probes():
    """Tiny cubes along the knights' way. Only their light is kept, to light the knights by."""
    m = m3.solid('probe', (.5, .5, .5), .9)
    at = [(-3.6, y) for y in np.arange(-5.9, 5.8, .9)] + [(x, 4.1) for x in (-2.7, -1.8, -.9, 0, .9)] + [(-3.7, s * d + (F if s > 0 else B)) for s in (-1, 1) for d in (.3, 1.2, 2.0)] + [(x, s * 2.0 + (F if s > 0 else B)) for s in (-1, 1) for x in (-5.2, -6.6)]
    for x, y in at:
        for z in (.35, 1.05, 1.75):
            o = kit.box('probe', (x - .012, y - .012, z - .012), (x + .012, y + .012, z + .012), m, 0)
            o['lm'] = 'vert'


if __name__ == '__main__':
    m3.start()
    build()
    print(m3.tris())
