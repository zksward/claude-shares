"""Lights and curiosities: chandelier, sconces, bookcase, clock, lamps, and everything that stands on the tables.
python curios.py [view ...] makes the pictures; geometry helpers are in curios_geo.py, the painted sheets in curios_art.py."""
import math
import random
import sys

import bpy
from mathutils import Matrix, Vector

import m3
import kit
import palette
from curios_art import CELL, FLORA, ROWS
from curios_geo import Geo, T, aim, hang, smooth, spiral

V = Vector
TAU = math.tau


# ---- surfaces --------------------------------------------------------------------------------------------------------------
def old_brass(): return m3.solid('old_brass', (.40, .255, .095), .36, 1.0)
def bookskin(): return m3.image('curios_books', f'{m3.OWN}/curios_books/diff.png', nor=f'{m3.OWN}/curios_books/nor.png', rough=0, arm=f'{m3.OWN}/curios_books/arm.png')
def paper(): return m3.image('curios_paper', f'{m3.OWN}/curios_paper/diff.png', rough=.75)
def silk(): return m3.image('curios_silk', f'{m3.OWN}/curios_paper/diff.png', rough=.8, emit=1.5)
def flora(): return m3.image('curios_flora', f'{m3.OWN}/curios_flora/diff.png', rough=.62, sheen=.1)
def mirror(): return m3.solid('curios_mirror', (.52, .50, .46), .06, 1.0)
def wine(): return m3.solid('curios_wine', (.07, .004, .010), .06)
def fringe(): return m3.solid('curios_fringe', (.46, .25, .075), .55, sheen=.4)
def dark(): return m3.solid('curios_dark', (.012, .010, .009), .7)


def cell(name):
    x0, y0, x1, y1 = CELL[name]
    return (x0 + 1.5) / 1024, 1 - (y1 - 1.5) / 1024, (x1 - 1.5) / 1024, 1 - (y0 + 1.5) / 1024


def leafcell(name):
    y, x = divmod(FLORA.index(name), 4)
    return x / 4 + .006, 1 - (y + 1) / 4 + .006, (x + 1) / 4 - .006, 1 - y / 4 - .006


def wax(g, p, h, r=.0105, power=2.6):
    """As m3.wax, at a third of its triangles and as part of what holds it."""
    m = palette.wax()
    at = g.M @ V(p)
    rnd = random.Random(repr([round(q, 4) for q in at]))
    g.lathe([(r * 1.02, 0), (r * .98, h * .95), (r * .84, h), (0, h - .004)], m, 11, at=p)
    for _ in range(rnd.randrange(1, 4)):  # it has run a little
        a, z = rnd.uniform(0, TAU), h * rnd.uniform(.45, .85)
        q = V(p) + V((math.cos(a) * r * .97, math.sin(a) * r * .97, 0))
        g.lathe([(0, z - .004), (.0023, z + .001), (.0014, z + .012), (.0010, h * .97)], m, 5, at=q)
    g.lathe([(.0010, h - .005), (.0008, h + .005), (0, h + .006)], m3.solid('wick', (.02, .015, .012), .9), 4, at=p)
    m3.candle(g.M @ V((p[0], p[1], p[2] + h + .002)), power)


def holder(g, p, mat, n=10, s=1.0):
    """Drip pan and nozzle on top of an arm that ends at p. Returns where the candle stands."""
    g.lathe([(r * s, z * s) for r, z in [(0, -.014), (.013, -.007), (.008, .0), (.034, .005), (.040, .013), (.033, .011), (.011, .010), (.015, .022), (.0145, .043), (.0185, .047), (.0125, .047), (0, .040)]], mat, n, at=p)
    return p[0], p[1], p[2] + .040 * s


# ---- chandelier --------------------------------------------------------------------------------------------------------------
def chandelier(at=(0, .95), ceiling=5.0):
    r = random.Random(7)
    b, c = Geo('curios_chandelier'), Geo('curios_crystal')
    br, cr = old_brass(), palette.crystal()
    b.M = c.M = T((*at, 0), 9)
    # ceiling cup, chain, crown
    b.lathe([(0, -.085), (.012, -.08), (.016, -.06), (.03, -.05), (.062, -.02), (.075, 0)], br, 14, at=(0, 0, ceiling))
    z, k = ceiling - .078, 0
    while z > 4.47:  # links, turned a quarter each
        a = k * math.pi / 2 + .2
        b.tube([(math.cos(a) * .013 * math.cos(q), math.sin(a) * .013 * math.cos(q), z - .024 + .024 * math.sin(q)) for q in (TAU * i / 8 for i in range(8))], .0034, br, 4, closed=True)
        z -= .038; k += 1
    crown_z, band_z, band_r = 4.29, 3.38, .205
    b.lathe([(0, 2.955), (.02, 2.96), (.034, 2.985), (.03, 3.0), (.012, 3.02), (.012, 3.24), (.035, 3.27), (.05, 3.33), (.055, 3.40), (.03, 3.44), (.016, 3.48), (.014, 3.60), (.030, 3.64), (.046, 3.70), (.046, 3.76), (.022, 3.80), (.013, 3.84), (.013, 4.05),
             (.028, 4.10), (.034, 4.15), (.016, 4.21), (.016, 4.27), (.05, 4.285), (.05, 4.30), (.018, 4.32), (.024, 4.36), (.018, 4.40), (.007, 4.425), (.006, 4.46), (0, 4.465)], br, 10)
    for q in range(5):  # spokes holding crown and band
        a = TAU * q / 5
        b.tube([(.03 * math.cos(a), .03 * math.sin(a), crown_z + .003), (.115 * math.cos(a), .115 * math.sin(a), crown_z)], .004, br, 4, ends=False)
        b.tube([(.045 * math.cos(a), .045 * math.sin(a), band_z), (band_r * math.cos(a), band_r * math.sin(a), band_z)], .006, br, 4, ends=False)
    b.lathe([(.112, crown_z - .010), (.122, crown_z - .010), (.126, crown_z), (.120, crown_z + .013), (.112, crown_z + .013), (.112, crown_z - .010)], br, 24)
    b.lathe([(band_r - .008, band_z - .022), (band_r + .004, band_z - .022), (band_r + .010, band_z - .014), (band_r + .003, band_z - .006), (band_r + .003, band_z + .010), (band_r + .010, band_z + .018), (band_r, band_z + .024), (band_r - .008, band_z + .024), (band_r - .008, band_z - .022)], br, 30)
    for q in range(10):  # palmettes standing on the crown
        a = TAU * q / 10
        d = V((math.cos(a), math.sin(a), 0))
        b.leaf([d * .118 + V((0, 0, crown_z + .008)), d * .130 + V((0, 0, crown_z + .035)), d * .140 + V((0, 0, crown_z + .070)), d * .158 + V((0, 0, crown_z + .090))], .013, d, br, .3)
    # arms
    tips = []
    for tier, (n, path, h, cn) in enumerate(((10, [(.20, 3.375), (.27, 3.30), (.38, 3.255), (.50, 3.30), (.575, 3.40), (.590, 3.50)], .115, 6), (6, [(.03, 3.735), (.09, 3.68), (.18, 3.655), (.27, 3.71), (.325, 3.80), (.335, 3.885)], .10, 5))):
        line = smooth(path, 3)
        for q in range(n):
            a = TAU * (q + .5 * tier) / n
            d, side = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
            droop = V((0, 0, r.uniform(-.006, .004)))
            P = lambda u, z: d * u + V((0, 0, z)) + droop
            b.tube([P(u, z) for u, z in line], lambda t: .0088 - .0028 * t, br, 5, ends=False)
            b.tube([P(u, z) for u, z in spiral_rz((path[3][0] - .055, path[3][1] + .052), .044, .010, -1.15, 1.15, 11)], lambda t: .0055 - .002 * t, br, 4)
            b.leaf([P(path[2][0] - .06, path[2][1] + .012), P(path[2][0], path[2][1] + .020), P(path[3][0] - .03, path[3][1] - .002), P(path[3][0] + .012, path[3][1] + .038)], .021, (0, 0, 1), br, .35, lobes=1)
            tip = P(*path[-1])
            s = holder(b, tip, br, 9)
            wax(b, s, h * r.uniform(.72, 1.05), .0105, 4.0)
            tips.append((tier, tip, d))
            for k in range(cn):  # icicles round every pan
                e = a + TAU * (k + .5) / cn
                p = tip + V((.037 * math.cos(e), .037 * math.sin(e), .004))
                c.prism(p, .082 if tier == 0 else .068, .013, cr, e + math.pi / 2)
    low, up = [t for t in tips if t[0] == 0], [t for t in tips if t[0] == 1]
    for q in range(14):  # the tent and the basket below it
        a = TAU * (q + .5) / 14
        d = V((math.cos(a), math.sin(a), 0))
        c.string(smooth([d * .118 + V((0, 0, crown_z - .012)), d * .112 + V((0, 0, 4.0)), d * .140 + V((0, 0, 3.68)), d * band_r + V((0, 0, band_z + .026))], 4), .034, .0125, cr, lambda t: .72 + .5 * t)
        c.string(smooth([d * band_r + V((0, 0, band_z - .026)), d * .188 + V((0, 0, 3.22)), d * .115 + V((0, 0, 3.07)), d * .03 + V((0, 0, 2.985))], 4), .034, .0140, cr, lambda t: 1.1 - .45 * t)
    for q in range(28):
        a = TAU * q / 28
        c.prism(V((math.cos(a), math.sin(a), 0)) * (band_r + .014) + V((0, 0, band_z - .012)), .115, .020, cr, a + math.pi / 2)
    for ring, sag, n, size in ((low, .085, 10, .0098), (up, .065, 6, .0092)):
        for q in range(n):
            a_, b_ = ring[q][1] + ring[q][2] * .012, ring[(q + 1) % n][1] + ring[(q + 1) % n][2] * .012
            p = hang(a_, b_, sag, 10)
            c.string(p, .0235, size, cr, lambda t: .8 + .45 * math.sin(math.pi * t))
            c.pear(p[5] - V((0, 0, .008)), .055, .024, cr, math.atan2(ring[q][2].y, ring[q][2].x) + TAU / n / 2 + math.pi / 2)
    for q in range(10):  # long swags from the crown out to the arms
        t = low[q]
        c.string(hang(t[2] * .124 + V((0, 0, crown_z)), t[1] - t[2] * .030 + V((0, 0, .02)), .13, 12), .040, .0098, cr, lambda t: .75 + .45 * t)
    # the great cut ball and its drop
    br_ = lambda z: math.sqrt(max(0, 1 - z * z))
    c.lathe([(0, 2.853)] + [(.052 * br_(s), 2.905 + .052 * s) for s in (-.85, -.52, -.17, .17, .52, .85)] + [(0, 2.957)], cr, 11, flat=True)
    c.gem((0, 0, 2.856), .106, [(.35, .16), (1, .62)], .030, cr, 0, 6, 1)
    b.done(); c.done()


def spiral_rz(c, r0, r1, a0, turns, n):
    return [(c[0] + (r0 + (r1 - r0) * i / n) * math.cos(a0 + turns * TAU * i / n), c[1] + (r0 + (r1 - r0) * i / n) * math.sin(a0 + turns * TAU * i / n)) for i in range(n + 1)]


# ---- sconces and candelabra ------------------------------------------------------------------------------------------------------
def sconce(at, turn, power=2.6):
    """Against a wall; the room is towards its own -Y. `at` is the middle of its looking-glass."""
    g = Geo('curios_sconce')
    g.M = T(at, turn)
    gi, a, b = palette.gilt(), .092, .155
    oval = lambda k, n=24, y=0: [(a * k * math.cos(TAU * i / n), y, b * k * math.sin(TAU * i / n)) for i in range(n)]
    g.slab([(x, z) for x, _, z in oval(1.22)], -.014, 0, gi)
    v = [(x, -.0165 - .020 * (1 - (k / 1.02) ** 2), z) for k in (1.02, .8, .55, .3) for x, _, z in oval(k)] + [(0, -.0365, 0)]  # a bulging glass, to gather the whole room
    g.add(v, [(r * 24 + i, r * 24 + (i + 1) % 24, r * 24 + 24 + (i + 1) % 24, r * 24 + 24 + i) for r in range(3) for i in range(24)] + [(72 + i, 72 + (i + 1) % 24, 96) for i in range(24)], mirror())
    g.tube(oval(1.06, 24, -.018), .0105, gi, 5, closed=True)
    g.tube(oval(1.24, 24, -.010), .0075, gi, 4, closed=True)
    for sd in (-1, 1):  # laurel climbs both sides from the tail to the crest, every leaf lapping the next
        for i in range(12):
            t = -math.pi / 2 + sd * (.16 + i * .235)
            ring = lambda u, k: V((a * k * math.cos(u), 0, b * k * math.sin(u)))
            o = 1 if i % 2 else -1
            y = V((0, -1, 0))
            g.leaf([ring(t, 1.17) + y * .012, ring(t + sd * .11, 1.18 + .05 * o) + y * .024, ring(t + sd * .21, 1.20 + .11 * o) + y * .022, ring(t + sd * .30, 1.20 + .19 * o) + y * .014], .0125, (0, -1, 0), gi, .5)
        g.tube(spiral((sd * .047, -.016, b * 1.24 + .022), .027, .006, -math.pi / 2, sd * 1.35, 16), lambda t: .0068 - .003 * t, gi, 5)
        g.tube(spiral((sd * .036, -.016, -b * 1.24 - .016), .022, .005, math.pi / 2, -sd * 1.3, 14), lambda t: .0060 - .003 * t, gi, 5)
        with g.at(aim((sd * .047, -.016, b * 1.24 + .022), (0, -1, 0))):
            g.lathe([(.009, 0), (.008, .007), (0, .010)], gi, 7)
    top = V((0, -.016, b * 1.24 + .012))
    for i in range(7):  # a shell of slender lobes on top
        q = (i - 3) * .36
        d, l = V((math.sin(q), 0, math.cos(q))), .082 - .008 * abs(i - 3)
        g.leaf([top + d * .012, top + d * l * .45 + V((0, -.010, 0)), top + d * l * .82 + V((0, -.012, 0)), top + d * l + V((0, -.020, 0))], lambda t: .0035 + .0085 * math.sin(math.pi * min(.93, t * .8 + .1)), (0, -1, 0), gi, .5)
    with g.at(aim(top + V((0, -.004, .004)), (0, -1, 0))):
        g.lathe([(.017, 0), (.015, .009), (.008, .014), (0, .016)], gi, 10)
    for i in range(3):  # and a husk below
        l = .078 - .022 * abs(i - 1)
        d = V(((i - 1) * .40, 0, -1)).normalized()
        q = V((0, -.016, -b * 1.24 - .010))
        g.leaf([q, q + d * l * .4 + V((0, -.010, 0)), q + d * l * .8 + V((0, -.010, 0)), q + d * l], .0105, (0, -1, 0), gi, .5)
    z0 = -b * 1.12
    with g.at(aim((0, -.012, z0), (0, -1, 0))):
        g.lathe([(.034, 0), (.036, .007), (.022, .014), (.020, .024), (.010, .034), (0, .036)], gi, 10)
    for s in (-1, 1):
        line = smooth([(0, -.030, z0), (s * .035, -.075, z0 - .034), (s * .085, -.112, z0 - .020), (s * .112, -.128, z0 + .030), (s * .116, -.130, z0 + .072)], 4)
        g.tube(line, lambda t: .0080 - .002 * t, gi, 6, ends=False)
        g.tube(spiral((s * .062, -.104, z0 + .012), .030, .006, -math.pi / 2, s * 1.1, 11, ((.86, -.5, 0), (0, 0, 1)) if s > 0 else ((.86, .5, 0), (0, 0, 1))), lambda t: .005 - .002 * t, gi, 4)
        q = holder(g, (s * .116, -.130, z0 + .072), gi, 10)
        wax(g, q, .125 + .012 * s, .0108, power)
    g.done()


def candelabrum(at, turn, h=.34, power=2.6, mat=None, arms=2, reach=.115, seed=1):
    g = Geo('curios_candelabrum')
    g.M = T(at, turn)
    mat = mat or old_brass()
    k = h / .34
    g.lathe([(r, z * k) for r, z in [(0, 0), (.060, 0), (.064, .006), (.060, .014), (.046, .020), (.030, .034), (.014, .048), (.020, .060), (.011, .072), (.010, .095), (.019, .125), (.024, .155), (.013, .180), (.010, .20), (.020, .212), (.020, .226), (.010, .238), (.009, .285), (.012, .300)]], mat, 12)
    top = (0, 0, .30 * k + .012)
    rnd = random.Random(seed)
    wax(g, holder(g, top, mat, 11), rnd.uniform(.10, .15), .0108, power)
    for i in range(arms):
        a = TAU * i / arms
        d = V((math.cos(a), math.sin(a), 0))
        P = lambda u, z: d * u + V((0, 0, z * k))
        line = smooth([P(.012, .22), P(.042, .185), P(.082, .190), P(reach - .004, .222), P(reach, .258)], 4)
        g.tube(line, lambda t: .0068 - .0016 * t, mat, 5, ends=False)
        g.tube([d * u + V((0, 0, z)) for u, z in spiral_rz((.058, .222 * k), .026, .006, -1.4, 1.2, 12)], lambda t: .0046 - .002 * t, mat, 4)
        g.leaf([P(.04, .192), P(.07, .194), P(.095, .212), P(.100, .238)], .012, (0, 0, 1), mat, .35, lobes=1)
        wax(g, holder(g, P(reach, .258), mat, 11), rnd.uniform(.08, .14), .0108, power)
    g.done()


def chamberstick(at, turn, h=.09, power=2.4):
    g = Geo('curios_chamberstick')
    g.M = T(at, turn)
    m = old_brass()
    g.lathe([(0, 0), (.044, 0), (.066, .010), (.070, .016), (.064, .014), (.040, .005), (.014, .007), (.012, .020), (.017, .030), (.014, .050), (.019, .054), (.0125, .054), (0, .046)], m, 18)
    g.tube([(.066 + .018 - .018 * math.cos(q), 0, .016 + .016 * math.sin(q)) for q in (TAU * i / 10 for i in range(10))], .0032, m, 5, closed=True)
    wax(g, (0, 0, .046), h, .0112, power)
    g.done()


# ---- books --------------------------------------------------------------------------------------------------------------------
def spinecell(i):
    for top, n in ROWS:
        if i < n:
            return (i + .015) / n, 1 - (top + 254) / 1024, (i + .985) / n, 1 - (top + 2) / 1024
        i -= n


def book(M, i, w, h, d, full=False, cover=False):
    """Spine towards -Y, standing on its tail with its left board at x = 0. full: also what shows when it lies on a table."""
    g = Geo('curios_book', sharp=50)
    g.M = M
    m = bookskin()
    u0, v0, u1, v1 = spinecell(i)
    n, c, e = 4, .0026, .0035
    x = [w / 2 - w / 2 * math.cos(math.pi * k / n) for k in range(n + 1)]
    y = [.003 - .2 * w * math.sin(math.pi * k / n) for k in range(n + 1)]
    uu = [u0 + (u1 - u0) * k / n for k in range(n + 1)]
    g.add([(x[k], y[k], z) for z in (0, h) for k in range(n + 1)], [(k, k + 1, n + 2 + k, n + 1 + k) for k in range(n)], m, [(q, t) for t in (v0, v1) for q in uu])
    su, sv = u0 + (u1 - u0) * .05, v0 + (v1 - v0) * .93
    P = lambda a, b: (su + a * .004, sv + b * .010)
    plain = [P(0, 0), P(1, 0), P(1, 1), P(0, 1)]
    pg = lambda a, b: ((4 + 118 * a) / 1024, (4 + 248 * b) / 1024)
    g.add([(x[k], y[k], h) for k in range(n + 1)] + [(w, .010, h), (0, .010, h)], [tuple(range(n + 3))], m, [P(k / (n + 2), k % 2) for k in range(n + 3)], flat=True)
    if cover and i < 5:
        a, b = (144 + 176 * i) / 1024, (144 + 176 * (i + 1)) / 1024
        side = [(a, 0), (b, 0), (b, .25), (a, .25)]
    else:
        side = plain
    g.add([(0, d, 0), (0, .003, 0), (0, .003, h), (0, d, h)], [(0, 1, 2, 3)], m, [side[1], side[0], side[3], side[2]], flat=True)
    g.add([(w, .003, 0), (w, d, 0), (w, d, h), (w, .003, h)], [(0, 1, 2, 3)], m, side, flat=True)
    for a in (0, w - c):
        g.add([(a, .003, h), (a + c, .003, h), (a + c, d, h), (a, d, h)], [(0, 1, 2, 3)], m, plain, flat=True)
        q = a + c if a == 0 else a
        f = [(q, .003, h - e), (q, .003, h), (q, d, h), (q, d, h - e)]
        g.add(f if a == 0 else f[::-1], [(3, 2, 1, 0)], m, plain, flat=True)
    g.add([(c, .003, h - e), (w - c, .003, h - e), (w - c, d - e, h - e), (c, d - e, h - e)], [(0, 1, 2, 3)], m, [pg(0, 0), pg(1, 0), pg(1, 1), pg(0, 1)], flat=True)
    if full:
        g.add([(w - c, d - e, 0), (c, d - e, 0), (c, d - e, h - e), (w - c, d - e, h - e)], [(0, 1, 2, 3)], m, [pg(0, 0), pg(1, 0), pg(1, 1), pg(0, 1)], flat=True)
        g.add([(c, .003, e), (w - c, .003, e), (w - c, d - e, e), (c, d - e, e)], [(3, 2, 1, 0)], m, [pg(0, 0), pg(1, 0), pg(1, 1), pg(0, 1)], flat=True)
        g.add([(x[k], y[k], 0) for k in range(n + 1)] + [(w, .010, 0), (0, .010, 0)], [tuple(range(n + 2, -1, -1))], m, [P(k / (n + 2), k % 2) for k in range(n + 3)], flat=True)
        for a in (0, w - c):
            g.add([(a, d, 0), (a, d, h), (a + c, d, h), (a + c, d, 0)], [(0, 1, 2, 3)], m, plain, flat=True)
            g.add([(a, .003, 0), (a, d, 0), (a + c, d, 0), (a + c, .003, 0)], [(0, 1, 2, 3)], m, plain, flat=True)
            q = a + c if a == 0 else a
            f = [(q, d - e, 0), (q, d, 0), (q, d, h), (q, d - e, h)]
            g.add(f if a else f[::-1], [(0, 1, 2, 3)], m, plain, flat=True)
    return g.done()


LYING = Matrix(((0, 1, 0, 0), (0, 0, 1, 0), (1, 0, 0, 0), (0, 0, 0, 1)))  # spine towards -X, front board up, head towards +Y


def lying(at, turn, i, w, h, d, cover=True):
    """A book on its back: returns the height of its top. The middle of the cover is over `at`."""
    book(T(at, turn) @ Matrix.Translation((-d / 2, -h / 2, 0)) @ LYING, i, w, h, d, True, cover)
    return at[2] + w


def open_book(at, turn, w=.155, h=.225, i=0):
    g = Geo('curios_openbook')
    g.M = T(at, turn)
    p, m = paper(), bookskin()
    c = cell('book')
    n = 7
    prof = [(t / n, .024 * (1 - t / n) ** .55 * min(1, .45 + 2.4 * t / n) + .008) for t in range(n + 1)]
    for s in (-1, 1):
        v = [(s * w * t, y * h / 2, z) for t, z in prof for y in (-1, 1)]
        uv = [((c[0] + c[2]) / 2 + s * (c[2] - c[0]) / 2 * t, c[1] if y < 0 else c[3]) for t, z in prof for y in (-1, 1)]
        f = [(2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1) for k in range(n)]
        g.add(v, f if s > 0 else [q[::-1] for q in f], p, uv)
        for y in (-1, 1):  # the thickness of the leaves
            v = [(s * w * t, y * h / 2, q) for t, z in prof for q in (z, .004)]
            f = [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(n)]
            g.add(v, f if s * y < 0 else [q[::-1] for q in f], m, [((4 + 118 * (q / .032)) / 1024, .02 + .2 * t) for t, z in prof for q in (z, .004)], flat=True)
        x = s * w
        q = [(x, -h / 2, .004), (x, h / 2, .004), (x, h / 2, .008), (x, -h / 2, .008)]
        g.add(q if s > 0 else q[::-1], [(0, 1, 2, 3)], p, [(c[0] + .01, c[1] + .01)] * 4, flat=True)
    u0, v0, u1, v1 = spinecell(i)
    b = len(g.uv)
    g.box((-w - .006, -h / 2 - .005, 0), (w + .006, h / 2 + .005, .004), m, .001, 'z')
    g.uv[b:] = [(u0 + .004, v0 + (v1 - v0) * .93)] * (len(g.uv) - b)
    g.tube([(.012, h / 2 - .01, .030), (.014, 0, .034), (.02, -h / 2, .026), (.03, -h / 2 - .02, .006), (.034, -h / 2 - .06, .002)], .0022, palette.burgundy_velvet(), 4)
    g.done()


def shelf(M, width, height, rnd, spare=(), sets=.25):
    """Fill one shelf, left to right, leaving the spans in `spare` [(from, to)] free. M: its front left corner, books facing -Y."""
    x, prev, run = .003, 0, 0
    while x < width - .016:
        hit = next((s for s in spare if s[0] - .03 < x < s[1]), None)
        if hit:
            x, prev, run = hit[1], 0, 0
            continue
        if run <= 0:
            run = rnd.choice([3, 4, 6]) if rnd.random() < sets else rnd.choice([1, 1, 2])
            i = rnd.randrange(54)
            w = rnd.uniform(.034, .052) if i < 14 else rnd.uniform(.019, .036)
            h = min(height - .03, rnd.uniform(.66, .97) * min(height, .31)); d = min(.215, h * rnd.uniform(.66, .78))
        run -= 1
        edge = min([s[0] for s in spare if s[0] >= x] + [width])
        if x + w > edge:
            if edge == width:
                break
            x = edge - .02
            continue
        last = edge - (x + w) < .03
        th = 0
        if prev > h * .75 and rnd.random() < .055 and x + w + h * .2 < edge:  # leans on its neighbour
            th = rnd.uniform(.10, .20)
            run = 0
        elif not last:
            th = rnd.uniform(-.004, .004)
        b = x + (h * math.sin(th) if th > .05 else .0012)
        book(M @ Matrix.Translation((b, .012 + rnd.uniform(0, .016) + (.02 if w < .03 and rnd.random() < .1 else 0), .0005)) @ Matrix.Rotation(-max(0, th) if th > .05 else th, 4, 'Y'), i, w * rnd.uniform(.97, 1.03), h, d)
        x = b + w * math.cos(th) + rnd.uniform(.0004, .0018)
        prev = 0 if th > .05 else h


# ---- bookcase -------------------------------------------------------------------------------------------------------------------
def bookcase(at=(-m3.W, -.35, 0), turn=90):
    """Its back is on the wall at its own y = 0 and it looks towards -Y."""
    M = T(at, turn)
    e, eh = palette.ebony(), palette.ebony()
    up, ac, cv = Geo('curios_case_upright', False), Geo('curios_case_across', False), Geo('curios_case_carving')
    fl = Geo('curios_case_gilding')
    for g in (up, ac, cv, fl):
        g.M = M
    gi = palette.gilt()
    HW, D0, D1, Z1, TOP = 1.10, -.375, -.335, .93, 2.98
    ac.box((-HW, D0 - .005, 0), (HW, 0, .11), eh, .008, 'zY')
    ac.box((-HW + .012, D0 + .008, .11), (HW - .012, 0, .135), eh, .010, 'zZY')
    ac.box((-HW + .01, D0 + .012, .87), (HW - .01, 0, .893), eh, .006, 'YZ')
    ac.box((-HW - .012, D0 - .015, .893), (HW + .012, 0, Z1), eh, .010, 'Y')
    posts = (-1.065, -.355, .355, 1.065)
    for x in posts:
        up.box((x - .035, D0 + .02, .135), (x + .035, 0 if abs(x) > 1 else D0 + .1, .87), e, .006, 'zZY')
        up.box((x - .030, D1 + .012, Z1), (x + .030, 0 if abs(x) > 1 else -.09, TOP), e, .004, 'zZY')
    ac.add([(-HW + .04, -.09, Z1), (HW - .04, -.09, Z1), (HW - .04, -.09, TOP), (-HW + .04, -.09, TOP)], [(0, 1, 2, 3)], eh)  # the back
    levels = [Z1, 1.335, 1.715, 2.075, 2.415]
    for b in range(3):
        c = (-.71, 0, .71)[b]
        h = .32
        for z in levels[1:]:
            ac.box((c - h - .004, D1 + .034, z - .022), (c + h + .004, -.09, z), eh, .004, 'xXY')
            fl.tube([(c - h, D1 + .034, z - .011), (c + h, D1 + .034, z - .011)], .0026, gi, 4, ends=False)
        # lower doors: a sunk field, a frame, two lancets and a quatrefoil
        ac.add([(c - h, D0 + .045, .135), (c + h, D0 + .045, .135), (c + h, D0 + .045, .87), (c - h, D0 + .045, .87)], [(0, 1, 2, 3)], eh)
        for s in (-1, 1):
            up.box((c + s * (h - .034) - .032, D0 + .028, .14), (c + s * (h - .034) + .032, D0 + .05, .865), e, .005, 'Y')
        for z in (.172, .833):
            ac.box((c - h + .066, D0 + .030, z - .032), (c + h - .066, D0 + .05, z + .032), eh, .005, 'xXY')
        y, w = D0 + .036, .125
        for s in (-1, 1):
            a = [(c + s * w + q * 1, y, z) for q, z in kit.arch(w * .94, .52, .20, 6)]
            cv.tube([(a[0][0], y, .206)] + a + [(a[-1][0], y, .206)], .010, e, 5, ends=False)
            a = [(c + s * w + q * 1, y + .003, z) for q, z in kit.arch(w * .72, .50, .13, 5)]
            cv.tube([(a[0][0], y + .003, .206)] + a + [(a[-1][0], y + .003, .206)], .0055, e, 4, ends=False)
            x = c + s * w  # a carved lily growing up the light
            cv.leaf([(x, y + .006, .225), (x, y - .003, .30), (x, y - .006, .38), (x, y + .004, .47)], lambda t: .004 + .021 * math.sin(math.pi * min(.97, t * .75 + .22)) ** 1.5, (0, -1, 0), e, .4)
            for t in (-1, 1):
                cv.leaf([(x + t * .006, y + .006, .245), (x + t * .024, y - .002, .315), (x + t * .050, y - .004, .368), (x + t * .066, y + .001, .372), (x + t * .076, y + .004, .352)], lambda t_: .016 * math.sin(math.pi * min(1, t_ * .80 + .20)) ** .8 if t_ < .99 else .0004, (0, -1, 0), e, .4)
            cv.box((x - .026, y - .003, .288), (x + .026, y + .010, .302), e, .004, 'Y')
        cv.tube([(c + .062 * math.cos(q) * (1 + .26 * math.cos(4 * q)), y, .728 + .062 * math.sin(q) * (1 + .26 * math.cos(4 * q))) for q in (TAU * i / 24 for i in range(24))], .0075, e, 5, closed=True)
        with cv.at(aim((c, y + .008, .728), (0, -1, 0))):
            cv.lathe([(.022, 0), (.020, .008), (.010, .014), (0, .016)], e, 8)
        with fl.at(aim((c + (h - .034) * (1 if b < 1 else -1), D0 + .028, .53), (0, -1, 0))):
            fl.lathe([(.012, 0), (.013, .003), (.005, .006), (.005, .014), (.012, .020), (.012, .026), (0, .031)], old_brass(), 9)
        # the arched heads
        arc = [(c + x, z) for x, z in kit.arch(h, 2.50, .43, 8)]
        k = len(arc) // 2
        up.slab([(c - h, 2.50)] + arc[1:k + 1] + [(c, TOP), (c - h, TOP)], D1 + .02, D1 + .05, e, flat=False)
        up.slab([(c, TOP)] + arc[k:-1] + [(c + h, 2.50), (c + h, TOP)], D1 + .02, D1 + .05, e, flat=False)
        cv.tube([(x, D1 + .014, z) for x, z in arc], .015, e, 6, ends=False)
        fl.tube([(c + (x - c) * .955, D1 + .016, 2.50 + (z - 2.50) * .955) for x, z in arc], .0045, gi, 4, ends=False)
        for s in (-1, 1):  # cusps, and a trefoil in every spandrel
            pt = lambda i, k: (c + s * (arc[-1 - i][0] - c + (0 - (arc[-1 - i][0] - c)) * k), D1 + .022, arc[-1 - i][1] + (2.52 - arc[-1 - i][1]) * k)
            for q in ([pt(0, .02), pt(1, .13), pt(2, .19), pt(3, .25), (pt(4, .30))], [pt(4, .30), pt(5, .16), pt(6, .12), pt(7, .10), pt(8, .12)]):
                cv.tube(smooth(q, 2), .0085, e, 5)
            with cv.at(aim((pt(4, .30)[0], D1 + .018, pt(4, .30)[2]), (0, -1, 0))):
                cv.lathe([(.016, 0), (.014, .006), (0, .011)], e, 7)
            q0 = c + s * .247
            cv.tube([(q0 + .044 * math.cos(q) * (1 + .3 * math.cos(3 * q)), D1 + .017, 2.880 + .044 * math.sin(q) * (1 + .3 * math.cos(3 * q))) for q in (TAU * i / 18 + math.pi / 2 for i in range(18))], .0055, e, 4, closed=True)
    # clustered shafts, cornice, cresting and pinnacles
    for x in posts:
        for dx, rr, y in ((0, .015, D1 - .006), (-.022, .009, D1 + .005), (.022, .009, D1 + .005)):
            cv.lathe([(rr * 1.7, Z1), (rr * 1.7, Z1 + .05), (rr * 1.15, Z1 + .065), (rr, Z1 + .08), (rr, 1.76), (rr * 1.35, 1.775), (rr * 1.35, 1.79), (rr, 1.805), (rr, 2.42), (rr * 1.2, 2.435), (rr * 1.7, 2.485), (rr * 1.8, 2.50), (rr, 2.51), (rr, TOP)], e, 7, at=(x, y, 0))
        cv.lathe([(.011, .14), (.017, .16), (.011, .18), (.011, .82), (.018, .84), (.018, .87)], e, 7, at=(x, D0 + .016, 0))
    for z0, z1, o in ((TOP, TOP + .035, .0), (TOP + .035, TOP + .06, .018), (TOP + .11, TOP + .135, .030), (TOP + .135, TOP + .165, .046)):
        ac.box((-HW - o, D1 - .008 - o, z0), (HW + o, 0, z1), eh, .009, 'Y')
    ac.box((-HW + .004, D1 + .004, TOP + .06), (HW - .004, 0, TOP + .11), eh, .001, 'YzZ')
    for i in range(23):  # a run of carved leaves in the hollow of the cornice
        x = -HW + .05 + i * (2 * HW - .1) / 22
        cv.leaf([(x, D1 + .003, TOP + .062), (x + .004, D1 - .014, TOP + .085), (x, D1 - .012, TOP + .108)], .034, (0, -1, 0), e, .3)
    zt = TOP + .165
    for i, x in enumerate((-1.07, -.355, .355, 1.07)):
        q = (x, D1 + .012, 0)
        cv.box((x - .030, D1 - .018, zt), (x + .030, D1 + .042, zt + .075), e, .004, 'z')
        cv.lathe([(.046, zt + .075), (.046, zt + .086), (.030, zt + .092), (.007, zt + .195), (.012, zt + .203), (.017, zt + .214), (.011, zt + .226), (.004, zt + .240), (0, zt + .252)], e, 8, at=q)
        for lv in range(3):
            for a in range(4):
                d = V((math.cos(a * math.pi / 2 + math.pi / 4), math.sin(a * math.pi / 2 + math.pi / 4), 0))
                r0, z = .029 - .0075 * lv, zt + .100 + .031 * lv
                cv.leaf([V(q) + d * (r0 - .003) + V((0, 0, z)), V(q) + d * (r0 + .012) + V((0, 0, z + .010)), V(q) + d * (r0 + .016) + V((0, 0, z + .022))], .008, d + V((0, 0, .5)), e, .3)
    for b in range(3):
        c = (-.7125, 0, .7125)[b]
        for j in range(5):
            x = c + (j - 2) * .127
            a = [(x + q, D1 + .010, z) for q, z in kit.arch(.0635, zt + .010, .070, 4)]
            cv.tube(a, .0065, e, 4, ends=False)
            cv.leaf([(x, D1 + .010, zt + .078), (x + .002, D1 + .004, zt + .098), (x, D1 + .010, zt + .120)], .013, (0, -1, 0), e, .3)
    ac.box((-HW + .04, D1 - .002, zt), (HW - .04, D1 + .022, zt + .012), eh, .003, 'z')
    for g in (up, ac, cv, fl):
        g.done()
    # what stands in it
    rnd = random.Random(23)
    at_ = lambda x, y, z, t=0: M @ T((x, y, z), t)
    spare = {(0, 1): [(.17, .43)], (1, 2): [(.33, .60)], (2, 0): [(.02, .34)], (3, 1): [(.06, .27)], (3, 2): [(.40, .62)], (4, 0): [(.42, .62)], (1, 0): [(.42, .625)], (0, 2): [(.02, .24)], (4, 2): [(.10, .26)]}
    for lv, z in enumerate(levels):
        for b, c in enumerate((-.71, 0, .71)):
            shelf(at_(c - .318, D1 + .045, z), .636, (levels + [2.79])[lv + 1] - .022 - z, rnd, spare.get((lv, b), ()))
    y = D1 + .125
    belljar(at_(-.318 + .30, y - .005, levels[0]))
    globe(at_(.71 - .318 + .465, y, levels[1], 25), .078)
    telescope(at_(-.71 - .318 + .18, y, levels[2], 0))
    armillary(at_(-.318 + .165, y, levels[3], 30))
    miniature(at_(.71 - .318 + .51, y + .02, levels[3], -8), .085)
    for (x, z, s) in ((.71 - .318 + .13, levels[0], 3), (-.71 - .318 + .52, levels[1], 2), (-.71 - .318 + .52, levels[4], 2)):  # small lying piles
        zz = z
        for q in range(s):
            i, w, l, d = rnd.choice([0, 1, 2, 3, 4, 14, 20, 29]), rnd.uniform(.026, .042), rnd.uniform(.190, .20), rnd.uniform(.135, .16)
            # spine to the room: turned so that it faces -Y
            book(at_(x + l / 2, y - .065 + rnd.uniform(0, .012), zz, rnd.uniform(-3, 3)) @ Matrix(((0, 0, -1, 0), (0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 0, 1))), i, w, l, d, True)
            zz += w
        if s == 3:
            shell(at_(x, y + .01, zz, 40))
        elif z < 2:
            inkwell(at_(x, y + .01, zz, 10))
    vase_small(at_(.71 - .318 + .18, y, levels[4]))


# ---- small treasures: each takes the frame it stands in ---------------------------------------------------------------------------
def belljar(M):
    g, c = Geo('curios_belljar'), Geo('curios_belljar_glass')
    g.M = c.M = M
    g.lathe([(0, 0), (.098, 0), (.102, .008), (.096, .018), (.086, .024), (.086, .028), (0, .028)], palette.ebony(), 20)
    rnd = random.Random(3)
    n, k = 12, 4
    v = [(0, 0, .058)] + [(math.cos(TAU * i / n) * .078 * q / k * rnd.uniform(.94, 1.03), math.sin(TAU * i / n) * .078 * q / k * rnd.uniform(.94, 1.03), .026 + .032 * (1 - (q / k) ** 2.2) + rnd.uniform(0, .007) * (q < k)) for q in range(1, k + 1) for i in range(n)]
    f = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)] + [(1 + q * n + i, 1 + (q + 1) * n + i, 1 + (q + 1) * n + (i + 1) % n, 1 + q * n + (i + 1) % n) for q in range(k - 1) for i in range(n)]
    mo = leafcell('moss')
    g.add(v, f, flora(), [(mo[0] + (mo[2] - mo[0]) * (.5 + x / .165), mo[1] + (mo[3] - mo[1]) * (.5 + y / .165)) for x, y, z in v])
    st = leafcell('stem')
    b = len(g.uv)
    twig = smooth([(-.020, .01, .05), (-.012, 0, .10), (.012, -.004, .15), (.006, 0, .205)], 3)
    g.tube(twig, lambda t: .0042 - .0026 * t, flora(), 5)
    g.tube(smooth([(.004, -.003, .135), (.030, -.008, .160), (.040, -.004, .185)], 2), lambda t: .0026 - .0014 * t, flora(), 4)
    g.uv[b:] = [((st[0] + st[2]) / 2 + .02 * (i % 3), (st[1] + st[3]) / 2) for i in range(len(g.uv) - b)]
    w = cell('moth')
    with g.at(Matrix.Translation((.006, -.014, .158)) @ Matrix.Rotation(.25, 4, 'X')):  # the moth, wings spread, facing us
        for s in (-1, 1):
            for tip, lo, hi in (((.052, -.007, .024), (.044, -.005, -.004), (.018, 0, .015)), ((.031, -.004, -.034), (.012, 0, -.028), (.036, -.003, -.010))):
                p = [(0, 0, 0), (s * lo[0], lo[1], lo[2]), (s * tip[0], tip[1], tip[2]), (s * hi[0], hi[1], hi[2])]
                g.add(p, [(0, 1, 2, 3), (3, 2, 1, 0)][:1] if s > 0 else [(3, 2, 1, 0)], paper(), [(w[0], (w[1] + w[3]) / 2), (w[2] - .02, w[1]), (w[2], (w[1] + w[3]) / 2), (w[2] - .05, w[3])], flat=True)
        g.lathe([(0, -.020), (.0042, -.010), (.0050, .002), (.0040, .010), (0, .015)], m3.solid('curios_fur', (.20, .13, .075), .9, sheen=.5), 6, at=(0, -.003, 0))
    for i in range(6):  # little ferns in the moss
        a = i * 2.4
        d = V((math.cos(a), math.sin(a), 0))
        g.leaf([d * .035 + V((0, 0, .045)), d * .046 + V((0, 0, .068)), d * .062 + V((0, 0, .078))], .009, (0, 0, 1), flora(), .3, cell=leafcell('fern'))
    c.lathe([(.085, .028), (.087, .031), (.084, .036), (.084, .20), (.076, .236), (.052, .266), (.020, .280), (.008, .283), (.008, .288), (.014, .296), (.012, .306), (0, .311)], palette.crystal(), 16)
    g.done(); c.done()


def globe(M, r=.08):
    g = Geo('curios_globe')
    g.M = M
    w, br = palette.walnut(), old_brass()
    z = r * 1.12 + .085
    g.lathe([(0, 0), (.058, 0), (.062, .007), (.054, .015), (.024, .024), (.012, .034), (.018, .050), (.010, .062), (.008, .080)], w, 14)
    with g.at(Matrix.Translation((0, 0, z)) @ Matrix.Rotation(math.radians(23), 4, 'Y')):
        g.lathe([(r * math.cos(a), r * math.sin(a)) if abs(a) < 1.5 else (0, r * math.sin(a)) for a in (math.pi * (i / 10 - .5) for i in range(11))], paper(), 18, cell=cell('globe'))
        g.tube([(r * 1.1 * math.cos(q), 0, r * 1.1 * math.sin(q)) for q in (math.pi * (i / 14 - .5) for i in range(15))], .0032, br, 4)
        for s in (-1, 1):
            g.lathe([(0, 0), (.004, .002), (.004, .010), (0, .013)], br, 6, at=(0, 0, s * r * 1.1 - .006))
    g.tube([(r * 1.16 * math.cos(q), r * 1.16 * math.sin(q), z) for q in (TAU * i / 24 for i in range(24))], .0036, w, 5, closed=True)
    for q in range(4):
        a = TAU * q / 4 + .5
        g.tube(smooth([(.008 * math.cos(a), .008 * math.sin(a), .072), (r * .85 * math.cos(a), r * .85 * math.sin(a), z - r * .72), (r * 1.16 * math.cos(a), r * 1.16 * math.sin(a), z)], 3), .0036, br, 4)
    g.done()


def telescope(M):
    g = Geo('curios_telescope')
    g.M = M
    br, le = palette.brass(), m3.solid('curios_blackleather', (.022, .016, .014), .5)
    for q in range(3):
        a = TAU * q / 3 + .4
        d = V((math.cos(a), math.sin(a), 0))
        g.tube(smooth([(0, 0, .085), d * .030 + V((0, 0, .060)), d * .052 + V((0, 0, .015)), d * .070 + V((0, 0, .005))], 3), lambda t: .006 - .002 * t, br, 5)
    g.lathe([(0, .07), (.010, .072), (.008, .090), (.006, .115), (.011, .122), (.011, .135)], br, 9)
    with g.at(aim((-.145, .02, .115), (1, -.12, .22))):
        g.lathe([(0, 0), (.011, 0), (.012, .010), (.009, .014), (.009, .060), (.013, .062), (.013, .068), (.0125, .070), (.0125, .128), (.0165, .130), (.0165, .137)], br, 12)
        g.lathe([(.016, .137), (.016, .255)], le, 12)
        g.lathe([(.017, .255), (.0215, .262), (.0215, .292), (.0185, .292), (.0185, .284)], br, 12)
        g.lathe([(.0185, .284), (0, .286)], palette.crystal(), 12)
    g.done()


def armillary(M):
    g = Geo('curios_armillary')
    g.M = M
    br = old_brass()
    g.lathe([(0, 0), (.046, 0), (.050, .006), (.040, .014), (.016, .022), (.008, .036), (.014, .052), (.007, .066), (.006, .090)], br, 12)
    c, r = V((0, 0, .168)), .078
    for ax, k, t in (((0, 0, 1), 1, .0034), ((1, 0, 0), .96, .0030), ((.35, .2, 1), .92, .0030), ((0, 1, .1), .88, .0024), ((.5, -.7, .4), .84, .0024)):
        F = aim(c, ax)
        g.tube([F @ V((r * k * math.cos(q), r * k * math.sin(q), 0)) for q in (TAU * i / 18 for i in range(18))], t, br, 4, closed=True, squash=2.0 if ax == (.35, .2, 1) else 1)
    d = V((.35, .2, 1)).normalized()
    g.tube([c - d * r * 1.1, c + d * r * 1.12], .0016, br, 4)
    g.lathe([(0, -.014), (.010, -.010), (.014, 0), (.010, .010), (0, .014)], palette.gilt(), 9, at=c)
    g.done()


def miniature(M, w=.085):
    """A cut-paper profile in a small gilt frame, leaning back on its strut."""
    g = Geo('curios_miniature')
    h = w * 1.32
    g.M = M @ Matrix.Rotation(-.16, 4, 'X')
    gi = palette.gilt()
    g.box((-w / 2, -.004, 0), (w / 2, .006, h), palette.ebony(), .002)
    n, a, b, z = 18, w * .33, h * .37, h / 2
    c = cell('mini')
    ring = [(math.cos(TAU * i / n), math.sin(TAU * i / n)) for i in range(n)]
    g.add([(a * x, -.0055, z + b * y) for x, y in ring], [tuple(range(n))], paper(), [((c[0] + c[2]) / 2 + (c[2] - c[0]) * .48 * x, (c[1] + c[3]) / 2 + (c[3] - c[1]) * .48 * y) for x, y in ring], flat=True)
    g.tube([(a * x * 1.05, -.006, z + b * y * 1.05) for x, y in ring], .0036, gi, 4, closed=True)
    t = .006
    for lo, hi in (((-w / 2 - t, -.010, -t), (w / 2 + t, .002, t)), ((-w / 2 - t, -.010, h - t), (w / 2 + t, .002, h + t)), ((-w / 2 - t, -.0094, -t + .001), (-w / 2 + t, .0015, h + t - .001)), ((w / 2 - t, -.0094, -t + .001), (w / 2 + t, .0015, h + t - .001))):
        g.box(lo, hi, gi, .003, 'Y')
    g.tube([(0, .008, h * .7), (0, h * .42, h * .06)], .0035, palette.ebony(), 4)
    g.done()


def shell(M):
    g = Geo('curios_shell')
    g.M = M
    m = m3.solid('curios_shell', (.52, .40, .29), .32, coat=.3)
    n, pts, rad = 24, [], []
    for i in range(n + 1):
        t = i / n
        a, q = t * TAU * 2.6, .004 + .030 * t ** 1.5
        pts.append(V((q * math.cos(a), q * math.sin(a), .058 - .040 * t))); rad.append(.004 + .021 * t ** 1.4)
    g.tube(pts, lambda t: rad[min(n, round(t * n))], m, 8)
    g.done()


def inkwell(M):
    g, c = Geo('curios_inkwell'), Geo('curios_inkwell_glass')
    g.M = c.M = M
    s = palette.silver()
    g.lathe([(0, 0), (.046, 0), (.050, .004), (.042, .008), (0, .008)], s, 14)
    c.lathe([(.024, .008), (.028, .014), (.028, .034), (.020, .042), (.012, .043)], palette.crystal(), 8, flat=True)
    g.lathe([(.013, .042), (.015, .046), (.012, .054), (0, .058)], s, 10)
    q = smooth([(.030, 0, .010), (.050, .008, .055), (.066, .012, .100), (.074, .010, .150)], 3)
    g.leaf(q, lambda t: .001 + .013 * max(0, math.sin(math.pi * max(0, t * 1.25 - .25))) ** .7, (0, -1, .1), m3.solid('curios_quill', (.36, .33, .28), .7, sheen=.2), .3)
    g.done(); c.done()


def vase_small(M, s=1.0, mat=None):
    g = Geo('curios_smallvase')
    g.M = M @ Matrix.Scale(s, 4)
    g.lathe([(0, 0), (.026, 0), (.028, .005), (.020, .012), (.030, .030), (.044, .062), (.046, .085), (.034, .112), (.016, .132), (.014, .150), (.022, .164), (.018, .163), (.010, .150)], mat or m3.solid('curios_bluegreen', (.022, .070, .078), .18, coat=.6), 16)
    g.done()


def carriage_clock(M):
    """All brass and glass, with a handle to travel by."""
    g, c = Geo('curios_carriageclock'), Geo('curios_carriageclock_glass')
    g.M = c.M = M
    br, W2, D2, H = palette.brass(), .046, .038, .118
    g.box((-W2 - .008, -D2 - .008, 0), (W2 + .008, D2 + .008, .009), br, .003, 'z')
    g.box((-W2 - .003, -D2 - .003, .009), (W2 + .003, D2 + .003, .017), br, .003, 'z')
    g.box((-W2 - .003, -D2 - .003, H), (W2 + .003, D2 + .003, H + .008), br, .003)
    g.box((-W2 - .007, -D2 - .007, H + .008), (W2 + .007, D2 + .007, H + .016), br, .003)
    for x in (-1, 1):
        for y in (-1, 1):
            g.lathe([(.0052, .017), (.0066, .022), (.0045, .027), (.0045, H - .008), (.0066, H - .004), (.0052, H)], br, 7, at=(x * W2 * .95, y * D2 * .95, 0))
    g.box((-W2 * .8, -D2 * .35, .018), (W2 * .8, D2 * .75, H - .002), dark(), .002)
    d = cell('dial')
    q, z = .036, .072
    g.add([(-q, -D2 * .8, z - q), (q, -D2 * .8, z - q), (q, -D2 * .8, z + q), (-q, -D2 * .8, z + q)], [(0, 1, 2, 3)], paper(), [(d[0], d[1]), (d[2], d[1]), (d[2], d[3]), (d[0], d[3])], flat=True)
    g.box((-W2 * .9, -D2 * .78, .017), (W2 * .9, -D2 * .6, H), old_brass(), .001)
    g.tube(smooth([(-.030, 0, H + .014), (-.033, 0, H + .030), (-.018, 0, H + .042), (.018, 0, H + .042), (.033, 0, H + .030), (.030, 0, H + .014)], 3), .0034, br, 6)
    for s in (-1, 1):
        x = s * W2 * .97
        p = [(x, -D2 * .8, .02), (x, D2 * .8, .02), (x, D2 * .8, H), (x, -D2 * .8, H)]
        c.add(p if s > 0 else p[::-1], [(0, 1, 2, 3)], palette.crystal(), flat=True)
    g.done(); c.done()


def spectacles(M):
    g = Geo('curios_spectacles')
    g.M = M
    br = palette.brass()
    for s in (-1, 1):
        g.tube([(s * .033 + .021 * math.cos(q), .004, .021 + .019 * math.sin(q)) for q in (TAU * i / 16 for i in range(16))], .0011, br, 4, closed=True)
        g.tube(smooth([(s * .054, .004, .026), (s * .056, .010, .026), (s * .050 + (.006 if s > 0 else 0), .070, .016), (s * .044 + (.008 if s > 0 else 0), .118, .003)], 3), .0011, br, 4)
    g.tube(smooth([(-.012, .004, .024), (0, .002, .030), (.012, .004, .024)], 3), .0012, br, 4)
    g.done()


def goblet(M, fill=.4, s=1.0):
    g, c = Geo('curios_wine'), Geo('curios_wineglass')
    g.M = c.M = M @ Matrix.Scale(s, 4)
    R = [(.004, .078), (.022, .086), (.034, .104), (.037, .126), (.034, .150), (.031, .166)]
    c.lathe([(.036, 0), (.036, .002), (.010, .006), (.004, .014), (.0035, .040), (.0065, .046), (.0035, .052)] + R, palette.crystal(), 14)
    i = 3
    g.lathe([(0, .080), (.020, .087), (.0325, .104), (.0352, .124), (0, .124)], wine(), 14)
    g.done(); c.done()


def decanter(M):
    g, c = Geo('curios_decanter_wine'), Geo('curios_decanter')
    g.M = c.M = M
    g.lathe([(0, .006), (.045, .006), (.047, .05), (.040, .075), (0, .075)], wine(), 12)
    c.lathe([(0, 0), (.050, 0), (.053, .010), (.053, .070), (.044, .100), (.020, .135), (.014, .150), (.014, .185), (.021, .194), (.017, .196)], palette.crystal(), 12, flat=True)
    c.lathe([(.009, .190), (.012, .200), (.024, .218), (.020, .240), (0, .252)], palette.crystal(), 8, flat=True)
    g.done(); c.done()


def bowl(M, r=.12, h=.075, mat=None, n=24):
    g = Geo('curios_bowl')
    g.M = M
    k, q = r / .12, h / .075
    g.lathe([(a * k, z * q) for a, z in [(0, 0), (.045, 0), (.048, .005), (.034, .010), (.030, .018), (.062, .026), (.098, .044), (.113, .064), (.122, .075), (.116, .074), (.092, .048), (.04, .034), (0, .032)]], mat or palette.silver(), n, flute=.018)
    g.done()


def letters(M):
    g = Geo('curios_letters')
    g.M = M
    c, p = cell('letter'), cell('paper')
    for i, (x, y, a) in enumerate(((0, 0, 0), (.02, .012, 14), (-.012, .02, -22))):
        with g.at(T((x, y, .0015 + .0022 * i), a)):
            k = len(g.uv)
            g.box((-.062, -.042, -.001), (.062, .042, .001), paper(), .0004, 'zZ')
            g.uv[k:] = [((p[0] + p[2]) / 2, (p[1] + p[3]) / 2)] * (len(g.uv) - k)
            g.add([(-.0616, -.0416, .001), (.0616, -.0416, .001), (.0616, .0416, .001), (-.0616, .0416, .001)], [(0, 1, 2, 3)], paper(), [(c[0], c[1]), (c[2], c[1]), (c[2], c[3]), (c[0], c[3])], flat=True)
    g.done()


def music(M):
    g = Geo('curios_music')
    g.M = M
    c = cell('music')
    n = 5
    v = [((i / n - .5) * .30, y * .095, .003 + .010 * (i / n) ** 3) for i in range(n + 1) for y in (-1, 1)]
    g.add(v, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)], paper(), [(c[0] + (c[2] - c[0]) * i / n, c[1] if y < 0 else c[3]) for i in range(n + 1) for y in (-1, 1)])
    g.done()


# ---- flowers -----------------------------------------------------------------------------------------------------------------------
def hydrangea(g, c, d, r, kinds, rnd, n=54):
    """A mop of four-petalled florets on a dark heart."""
    F, m = aim(c, d), flora()
    he = leafcell('heart')
    with g.at(F):
        g.lathe([(0, -r * .72), (r * .55, -r * .5), (r * .78, 0), (r * .5, r * .55), (0, r * .74)], m, 7, cell=he)
        for i in range(n):
            z = 1 - 1.42 * (i + .5) / n
            a, q = i * 2.39996 + rnd.uniform(-.15, .15), math.sqrt(1 - z * z)
            p = V((q * math.cos(a), q * math.sin(a), z * .86))
            E = aim(p * r * rnd.uniform(.88, 1.03), p + V([rnd.uniform(-.28, .28) for _ in 'xyz']), rnd.uniform(0, 1.6))
            L = leafcell(rnd.choice(kinds))
            s = r * rnd.uniform(.27, .335)
            u = rnd.uniform(.25, .75)
            v, uv, f = [], [], []
            for k in range(4):
                b = k * math.pi / 2
                C = lambda x, y, zz: (x * math.cos(b) - y * math.sin(b), x * math.sin(b) + y * math.cos(b), zz)
                j = len(v)
                lift = rnd.uniform(-.05, .25)
                v += [C(.03 * s, 0, 0), C(.46 * s, -.37 * s, .10 * s), C(.93 * s, -.25 * s, lift * s), C(.93 * s, .25 * s, (lift + .06) * s), C(.46 * s, .37 * s, .13 * s)]
                w = lambda a_, b_: (L[0] + (L[2] - L[0]) * a_, L[1] + (L[3] - L[1]) * b_)
                uv += [w(u, .02), w(u - .20, .5), w(u - .14, .97), w(u + .14, .97), w(u + .20, .5)]
                f.append((j, j + 1, j + 2, j + 3, j + 4))
            g.add([E @ V(q) for q in v], f, m, uv, flat=True)


def rose(g, c, d, r, kind, rnd):
    F, m, L = aim(c, d, rnd.uniform(0, 6)), flora(), leafcell(kind)
    with g.at(F):
        for lay, (n, open_, top) in enumerate(((3, .17, 1.0), (4, .36, .98), (5, .60, .86), (5, .86, .62))):
            for k in range(n):
                a = TAU * (k + .5 * (lay % 2)) / n + rnd.uniform(-.15, .15)
                half = 3.6 / n
                h = top * r * rnd.uniform(.92, 1.06)
                v, uv = [], []
                for j, (q, z, wd) in enumerate(((.25, -.35, .45), (1.0, .35, 1.0), (.92 + .30 * (lay > 1), 1.0, .82))):
                    for i in (-1, 0, 1):
                        b = a + i * half * wd * 1.12
                        R = r * (open_ * q + .05) * (1 if i else 1.03)
                        zz = r * -.45 + (h + r * .45) * (z * .74 + .26) if j else -r * .45
                        zz -= (abs(i) * .12 + .0) * r * (j == 2)
                        v.append((R * math.cos(b), R * math.sin(b), zz)); uv.append((L[0] + (L[2] - L[0]) * (.5 + .42 * i * wd), L[1] + (L[3] - L[1]) * (.04, .5, .97)[j]))
                f = [(j * 3 + i, j * 3 + i + 1, j * 3 + i + 4, j * 3 + i + 3) for j in range(2) for i in range(2)]
                g.add(v, f, m, uv, crease=80)


def frond(g, p, d, l, rnd, n=11, droop=.5, name='fern'):
    """A fern frond: a drooping rib with narrowing pinnae."""
    p, d = V(p), V(d).normalized()
    L, m = leafcell(name), flora()
    line = [p + d * l * t - V((0, 0, droop * l * t * t)) for t in (i / 7 for i in range(8))]
    b = len(g.uv)
    g.tube(line, lambda t: .0022 * (1 - .8 * t), m, 3, ends=False)
    g.uv[b:] = [((L[0] + L[2]) / 2, (L[1] + L[3]) / 2)] * (len(g.uv) - b)
    side = d.cross(V((0, 0, 1))).normalized()
    for i in range(n):
        t = .14 + .84 * i / n
        k = t * 7
        q = line[int(k)].lerp(line[min(7, int(k) + 1)], k % 1)
        e = (line[min(7, int(k) + 1)] - line[int(k)]).normalized()
        up = side.cross(e)
        w = l * .20 * (1 - t) ** .75 * min(1, .45 + t * 2.2) + .004
        for s in (-1, 1):
            tip = q + side * s * w + e * w * .42 - up * w * rnd.uniform(.05, .35)
            hw = l * .84 / n * .50
            mid = q + side * s * w * .42 + e * w * .14 + up * .002
            v = [q, mid - e * hw, tip, mid + e * hw]
            uv = [((L[0] + L[2]) / 2, L[1]), (L[0] + .06, L[1] + .1), ((L[0] + L[2]) / 2, L[3]), (L[2] - .06, L[1] + .1)]
            g.add(v if s > 0 else v[::-1], [(0, 1, 2, 3)], m, uv if s > 0 else uv[::-1], flat=True)


def leaf_at(g, p, d, l, w, rnd, name):
    d = V(d).normalized()
    s = V((rnd.uniform(-.2, .2), rnd.uniform(-.2, .2), 1))
    p = V(p)
    g.leaf([p, p + d * l * .33 + V((0, 0, l * .08)), p + d * l * .7 + V((0, 0, l * .03)), p + d * l - V((0, 0, l * .16))], lambda t: w * (.12 + math.sin(math.pi * (t * .86 + .10)) ** .8) if t < .99 else .0005, s, flora(), .28, cell=leafcell(name))


def bouquet(at, R=.17, rise=.10, seed=4, heads=7, roses=6, ferns=9, leaves=12, n=54, hr=.074):
    """A loose dome of flowers whose stems meet at `at`, the mouth of the bowl."""
    g = Geo('curios_flowers')
    rnd = random.Random(seed)
    at = V(at)
    dome = lambda a, t: V((math.cos(a) * math.sin(t), math.sin(a) * math.sin(t), math.cos(t) * .82))
    pts = []
    for i in range(heads):
        a, t = (0, .12) if i == 0 else (TAU * i / (heads - 1) + rnd.uniform(-.2, .2), rnd.uniform(.88, 1.15))
        d = dome(a, t)
        c = at + V((0, 0, rise * .55)) + d * R * rnd.uniform(.82, 1.0)
        kinds = rnd.choice([['hyd0', 'hyd4', 'hyd0'], ['hyd1', 'hyd3'], ['hyd3', 'hyd0'], ['hyd2', 'hyd2', 'hyd4'], ['hyd1', 'hyd1', 'hyd2']])
        hydrangea(g, c, d, hr * rnd.uniform(.86, 1.1), kinds, rnd, n)
        pts.append(c)
    for i in range(roses):
        d = dome(TAU * (i + .5) / roses + rnd.uniform(-.25, .25), rnd.uniform(.45, .95))
        c = at + V((0, 0, rise * .6)) + d * R * rnd.uniform(1.04, 1.2)
        rose(g, c, d, rnd.uniform(.030, .038), ['rose0', 'rose1', 'rose0', 'rose2'][i % 4], rnd)
    for i in range(ferns):
        a = TAU * i / ferns + rnd.uniform(-.25, .25)
        d = V((math.cos(a), math.sin(a), rnd.uniform(.25, .95)))
        frond(g, at + V((math.cos(a), math.sin(a), 0)) * R * .3 + V((0, 0, .01)), d, R * rnd.uniform(1.35, 1.8), rnd, droop=rnd.uniform(.35, .7))
    for i in range(leaves):
        a = TAU * i * .618 + rnd.uniform(-.2, .2)
        d = V((math.cos(a), math.sin(a), rnd.uniform(-.25, .35)))
        leaf_at(g, at + V((math.cos(a), math.sin(a), 0)) * R * .55 + V((0, 0, rise * .22)), d, R * rnd.uniform(.55, .8), R * .20, rnd, rnd.choice(['leaf0', 'leaf0', 'leaf1']))
    g.done()


IVY = [(0, 0), (.34, -.10), (.62, .12), (.36, .30), (.40, .62), (.14, .56), (0, 1.0), (-.14, .56), (-.40, .62), (-.36, .30), (-.62, .12), (-.34, -.10)]


def ivy(paths, seed=6, size=.036):
    """Trails of ivy: paths [(points, the way the leaves look)]."""
    g = Geo('curios_ivy')
    rnd = random.Random(seed)
    m, L, st = flora(), leafcell('ivy'), leafcell('stem')
    for pts, face in paths:
        line = smooth(pts, 4)
        b = len(g.uv)
        g.tube(line, lambda t: .0024 - .0012 * t, m, 3)
        g.uv[b:] = [((st[0] + st[2]) / 2, (st[1] + st[3]) / 2)] * (len(g.uv) - b)
        n = len(line)
        for i in range(1, n):
            t = i / (n - 1)
            for _ in range(2 if rnd.random() < .5 else 3):
                p = line[i].lerp(line[i - 1], rnd.random())
                f = (V(face(t)) + V([rnd.uniform(-.45, .45) for _ in 'xyz'])).normalized()
                e = V((rnd.uniform(-1, 1), rnd.uniform(-.1, .1), rnd.uniform(-1.1, .15)) if abs(face(t)[2]) < .5 else (rnd.uniform(-1, 1), rnd.uniform(-1, .3), 0))
                e = (e - f * e.dot(f)).normalized()
                x = e.cross(f)
                s = size * rnd.uniform(.6, 1.15) * (1 - .4 * t)
                q = p + f * rnd.uniform(.004, .014)
                v = [q + x * u * s + e * w * s - f * (abs(u) * .35 + max(0, w) ** 2 * .22) * s for u, w in IVY]
                uv = [((L[0] + L[2]) / 2 + (L[2] - L[0]) * .72 * u, L[1] + (L[3] - L[1]) * (.12 + .84 * w)) for u, w in IVY]
                g.add(v, [(0, k, k + 1) for k in range(1, 11)], m, uv)
    g.done()


# ---- lamps ---------------------------------------------------------------------------------------------------------------------------
def silk_lamp(at, turn=0, s=1.0, power=8):
    """A turned brass lamp under a bell of pleated silk with a scalloped hem and a deep fringe."""
    g, sh = Geo('curios_lamp'), Geo('curios_lampshade')
    g.M = sh.M = T(at, turn, s)
    br = old_brass()
    g.lathe([(0, 0), (.066, 0), (.070, .007), (.062, .015), (.044, .022), (.022, .034), (.014, .050), (.024, .066), (.036, .095), (.038, .120), (.024, .155), (.012, .175), (.018, .186), (.010, .198), (.009, .270), (.016, .276), (.014, .292), (0, .294)], br, 16)
    g.tube([(0, 0, .29), (0, 0, .455)], .003, br, 4)
    g.lathe([(0, .452), (.010, .455), (.006, .464), (.009, .474), (0, .488)], br, 8)
    n, z0 = 48, .262
    prof = [(.155, 0), (.150, .022), (.133, .062), (.106, .105), (.080, .140), (.062, .168), (.055, .182)]
    c = cell('silk')
    v, uv, edge = [], [], []
    for j, (r, z) in enumerate(prof):
        for i in range(n + 1):
            a = TAU * i / n
            lobe = abs(math.sin(a * 4))  # eight gores
            q = r * (1 + (.045 * lobe - .02) * (1 - j / 8)) * (1 + .006 * (-1) ** (i % n))
            zz = z0 + z - (.020 * lobe if j == 0 else 0)
            v.append((q * math.cos(a), q * math.sin(a), zz)); uv.append((c[0] + (c[2] - c[0]) * ((i / n * 2) % 1.0001), c[1] + (c[3] - c[1]) * z / .182))
            if j == 0 and i < n:
                edge.append(V(v[-1]))
    f = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(len(prof) - 1) for i in range(n)]
    sh.add(v, f, silk(), uv)
    k = 1 - .012
    sh.add([(x * k, y * k, z) for x, y, z in v[:n + 1] + v[3 * (n + 1):4 * (n + 1)] + v[-n - 1:]], [(j * (n + 1) + i, (j + 1) * (n + 1) + i, (j + 1) * (n + 1) + i + 1, j * (n + 1) + i + 1) for j in range(2) for i in range(n)], silk(), uv[:n + 1] + uv[3 * (n + 1):4 * (n + 1)] + uv[-n - 1:])
    fr = fringe()
    g.tube([p + V((p.x, p.y, 0)) * .012 for p in edge[::2]], .0046, fr, 4, closed=True)
    g.tube([(.057 * math.cos(TAU * i / 20), .057 * math.sin(TAU * i / 20), z0 + .183) for i in range(20)], .0045, fr, 4, closed=True)
    rnd = random.Random(repr(at))
    for i in range(96):  # the fringe
        p = edge[i // 2].lerp(edge[(i // 2 + 1) % n], (i % 2) / 2)
        d = V((p.x, p.y, 0)).normalized()
        t = V((-d.y, d.x, 0))
        l = rnd.uniform(.042, .050)
        o = t * rnd.uniform(-.003, .003) + d * rnd.uniform(-.001, .004)
        a, b = p + V((0, 0, -.002)) + d * .003, p + o + V((0, 0, -l)) + d * .002
        g.add([a - t * .0022, a + d * .003, a + t * .0022, b - t * .0040, b + d * .004, b + t * .0040], [(3, 4, 1, 0), (4, 5, 2, 1)], fr)
    g.done()
    sh.done()
    m3.lamp(g.M @ V((0, 0, .36)), power)


# ---- the rooms' corners -------------------------------------------------------------------------------------------------------------
def scan(name, at, turn, scale, tris, **k):
    o = m3.scan(name, at, turn, scale, tris, **k)
    for q in o:
        q.name = 'curios_' + name
        q['lm'] = 'vert'
    return o


def surface(objs, x, y):
    """How high the top is under (x, y): some have a raised rim, so their highest point won't do."""
    bpy.context.view_layer.update()
    best = 0
    for o in objs:
        q = o.matrix_world.inverted()
        a, b = q @ V((x, y, 3)), q @ V((x, y, 0))
        hit, p, _, _ = o.ray_cast(a, (b - a).normalized())
        if hit:
            best = max(best, (o.matrix_world @ p).z)
    return best + .0006


def tea(places):
    """The tea set comes as one spread: places [(pieces that stay together, x, y, z, turn)] gives each piece its own spot."""
    parts = m3.scan('tea_set_01', (0, 0, 0), 0, 1, 5600, tint=(.86, .80, .70))
    bpy.context.view_layer.update()
    for names, x, y, z, turn in places:
        objs = [next(o for o in parts if o.name.split('.')[0] == 'tea_set_01_' + n) for n in names.split()]
        co = [objs[0].matrix_world @ v.co for v in objs[0].data.vertices]
        mid = V([(min(p[i] for p in co) + max(p[i] for p in co)) / 2 for i in (0, 1)] + [min(p.z for p in co)])
        for o in objs:
            q = kit.link(bpy.data.objects.new('curios_tea', o.data))
            q.matrix_world = T((x, y, z), turn) @ Matrix.Translation(-mid) @ o.matrix_world
            q['lm'] = 'vert'
    root = parts[0].parent
    for o in parts:
        bpy.data.objects.remove(o)
    bpy.data.objects.remove(root)


def cup(x, y, z, turn):
    return [('saucer_circular_03', x, y, z, turn), ('cup_small_01', x, y, z + .005, turn)]


def sconces():
    for s in (-1, 1):
        sconce((s * 1.62, m3.F - .002, 2.06), 0)
    sconce((-1.45, m3.B + .002, 1.98), 180)


def longcase():
    scan('vintage_grandfather_clock_01', (1.32, -5.12, 0), 180, .92, 5000, value=.72)


def tapestry_corner():
    z = surface(scan('ClassicConsole_01', (3.0, -5.09, 0), 180, 1.0, 3200), 3.0, -5.09)
    y = -5.12
    silk_lamp((2.42, y, z), 10, 1.0)
    silk_lamp((3.60, y - .01, z), 55, 1.0)
    miniature(T((3.14, y - .06, z), 172), .125)
    q = lying((2.80, y + .03, z), 96, 2, .036, .225, .155)
    q = lying((2.802, y + .035, q), 84, 0, .030, .20, .14)
    vase_small(T((2.80, y + .03, q)), .62)
    bowl(T((3.17, y + .15, z)), .085, .055, old_brass(), 20)
    letters(T((3.36, y + .16, z), 165))


def salon_console():
    x = -4.35
    z = surface(scan('ClassicConsole_01', (x, 2.9, 0), 90, 1.0, 3200), x, 2.9)
    scan('marble_bust_01', (x - .05, 2.96, z), 100, .82, 3300, value=.62)
    candelabrum((x + .04, 2.42, z), 78, .38, 3.2, arms=4, reach=.125, seed=3)
    scan('antique_ceramic_vase_01', (x - .02, 3.42, z), 30, .74, 1900, value=.42)
    g = Geo('curios_dried')  # dried hydrangea in the vase
    rnd = random.Random(9)
    top = V((x - .02, 3.42, z + .325))
    for i, (a, t, l) in enumerate(((0, .1, .13), (1.2, .7, .10), (3.0, .75, .11), (4.6, .7, .10))):
        d = V((math.cos(a) * math.sin(t), math.sin(a) * math.sin(t), math.cos(t)))
        hydrangea(g, top + d * l, d, .064, ['dry', 'dry', 'hyd2'], rnd, 34)
        leaf_at(g, top, (math.cos(a + .6), math.sin(a + .6), .3), .11, .028, rnd, 'leaf1')
    g.done()
    q = lying((x + .10, 2.70, z), 4, 3, .030, .20, .14)
    spectacles(T((x + .11, 2.70, q), 60))


def low_table():
    o = scan('gothic_coffee_table', (0, 2.85, 0), 0, .80, 5200)
    z = surface(o, -.30, 2.62)
    open_book((-.30, 2.62, z), 28)
    tray = Geo('curios_tray')
    tray.lathe([(0, 0), (.165, 0), (.180, .004), (.192, .014), (.188, .015), (.176, .007), (0, .005)], palette.silver(), 28, at=(.26, 2.92, z))
    tray.done()
    t = z + .0055
    tea([('teapot_01 teapot_01_lid', .22, 3.00, t, 200)] + cup(.20, 2.82, t, 20) + cup(.365, 2.89, t, 130))
    chamberstick((-.06, 3.10, z), 60)
    bowl(T((-.30, 3.08, z)), .085, .062)
    bouquet((-.30, 3.08, z + .050), .092, .05, 12, 5, 0, 0, 8, 34, .050)


def side_tables():
    # by the far arm of the sofa
    a = (-2.12, 4.38)
    z = surface(scan('side_table_tall_01', (*a, 0), 0, .92, 1500), *a)
    chamberstick((a[0] - .06, a[1] + .06, z), 200, .11)
    q = lying((a[0] + .05, a[1] - .06, z), 100, 0, .030, .17, .118)
    spectacles(T((a[0] + .05, a[1] - .09, q), 115))
    # between the two chairs
    a = (2.28, 2.76)
    z = surface(scan('side_table_tall_01', (*a, 0), 40, .88, 1500), *a)
    chamberstick((a[0] + .075, a[1] + .045, z), -40, .075)
    goblet(T((a[0] - .055, a[1] + .085, z)))
    q = lying((a[0] - .015, a[1] - .065, z), 78, 4, .026, .165, .115)
    lying((a[0] - .013, a[1] - .063, q), 92, 2, .020, .150, .105)


def middle_table():
    x, y = 1.75, -2.1
    z = surface(scan('round_wooden_table_01', (x, y, 0), 25, .76, 3000, value=.55), x, y)
    bowl(T((x, y, z)), .165, .115, None, 28)
    bouquet((x, y, z + .115), .200, .12, 4, 8, 7, 11, 12, 44, .078)
    music(T((x - .33, y - .10, z), 60))
    q = lying((x + .12, y - .36, z), 20, 1, .034, .21, .15)
    lying((x + .12, y - .355, q), 34, 0, .026, .185, .13)
    g = Geo('curios_fallen')  # a few petals have dropped
    r, L = random.Random(2), leafcell('rose0')
    for _ in range(7):
        a, d = r.uniform(3, 6.5), r.uniform(.22, .40)
        with g.at(T((x + d * math.cos(a), y + d * math.sin(a), z + .001), r.uniform(0, 360))):
            g.add([(-.010, 0, 0), (0, -.009, .004), (.012, 0, .002), (0, .009, .005)], [(0, 1, 2, 3)], flora(), [(L[0] + .1, L[1]), (L[0] + .02, L[1] + .1), (L[0] + .1, L[3]), (L[2] - .02, L[1] + .1)], flat=True)
    g.done()


def nook_table():
    x, y = 2.45, .95
    z = surface(scan('round_wooden_table_01', (x, y, 0), 70, .54, 2200, value=.55), x, y)
    silk_lamp((x - .06, y + .15, z), 20, .86, 7)
    tea(cup(x + .17, y - .02, z, 250))
    q = lying((x - .12, y - .17, z), 50, 1, .030, .19, .135)
    letters(T((x + .10, y - .24, z), -30))


def mantel():
    y, z = m3.F - .22, 1.7455
    for s in (-1, 1):
        candelabrum((s * 1.05, y, z), 8 * s, .34, 2.8, seed=5 + s)
    carriage_clock(T((.10, y - .02, z), 6, 1.18))
    miniature(T((-.27, y + .06, z), 10), .125)
    miniature(T((-.155, y - .01, z), -6), .080)
    armillary(T((.36, y + .03, z), 30, .95))
    q = lying((.60, y - .01, z), 92, 3, .030, .19, .13)
    q = lying((.603, y - .008, q), 84, 0, .022, .165, .115)
    shell(T((.60, y - .01, q), 200))
    vase_small(T((.80, y + .03, z)), .95, palette.silver())
    vx, vy, top = -.62, y + .03, z + .19
    vase_small(T((vx, vy, z)), 1.22)
    g = Geo('curios_mantelroses')
    rnd = random.Random(12)
    for i, (dx, dy, dz) in enumerate(((-.030, -.020, .030), (.032, -.026, .022), (.004, .012, .058), (.040, .022, .036), (-.046, .020, .024))):
        d = V((dx, dy, dz * 1.2))
        rose(g, V((vx, vy, top)) + d * 1.15, d, .034 - .002 * (i % 3), ['rose0', 'rose1', 'rose2', 'rose0', 'rose1'][i], rnd)
        leaf_at(g, (vx, vy, top - .005), (math.cos(i * 1.3), math.sin(i * 1.3), .2), .085, .020, rnd, 'leaf1')
    g.done()
    e = m3.F - .45 - .014  # just before the front edge of the shelf
    face = lambda k: lambda t: (0, -1, .3) if t > k else (0, -.35, 1)
    m = (vx, vy, top - .004)
    ivy([([m, (-.68, y - .03, z + .15), (-.71, y - .10, z + .05), (-.78, y - .15, z + .010), (-.84, y - .20, z + .010), (-.88, e, z - .02), (-.91, e - .006, z - .12), (-.88, e - .008, z - .21)], face(.55)),
         ([m, (-.57, y - .04, z + .14), (-.54, y - .11, z + .04), (-.46, y - .17, z + .010), (-.36, y - .20, z + .010), (-.29, e, z - .012), (-.27, e - .006, z - .08), (-.30, e - .008, z - .13)], face(.58)),
         ([m, (-.62, y - .06, z + .13), (-.61, y - .14, z + .03), (-.62, y - .21, z + .008), (-.64, e, z - .02), (-.67, e - .007, z - .13), (-.64, e - .010, z - .22), (-.67, e - .010, z - .31)], face(.42)),
         ([(.86, y - .16, z + .010), (.94, y - .19, z + .010), (1.02, y - .21, z + .010), (1.08, e, z - .015), (1.11, e - .006, z - .10), (1.08, e - .008, z - .17)], face(.4))], size=.034)


def build():
    chandelier()
    sconces()
    bookcase()
    longcase()
    tapestry_corner()
    salon_console()
    low_table()
    side_tables()
    middle_table()
    nook_table()
    mantel()


VIEWS = dict(  # name: (pieces to build, eye, target, field of view, extra room parts)
    chandelier=(lambda: chandelier(), (0, -1.6, 1.7), (0, .95, 3.65), 42),
    chandelier_near=(lambda: chandelier(), (.3, -.35, 2.9), (0, .95, 3.45), 46),
    bookcase=(lambda: bookcase(), (-1.6, -.55, 1.45), (-4.7, -.35, 1.75), 66),
    bookcase_near=(lambda: bookcase(), (-3.1, -.1, 1.6), (-4.6, -.30, 1.62), 50),
    corner=(lambda: (tapestry_corner(), longcase(), sconces()), (2.3, -2.5, 1.45), (2.3, -5.3, 1.15), 62),
    corner_near=(lambda: tapestry_corner(), (2.95, -3.85, 1.4), (3.0, -5.1, 1.10), 56),
    salon=(lambda: salon_console(), (-2.7, 2.7, 1.45), (-4.5, 2.92, 1.12), 56),
    low=(lambda: (low_table(), side_tables()), (-.75, 1.75, 1.15), (0, 2.88, .45), 48),
    sides=(lambda: side_tables(), (1.55, 2.2, 1.05), (2.28, 2.76, .62), 42),
    middle=(lambda: middle_table(), (.75, -3.2, 1.45), (1.75, -2.1, .95), 46),
    nook=(lambda: nook_table(), (1.5, .1, 1.15), (2.45, .95, .66), 48),
    mantel=(lambda: (mantel(), sconces()), (-.3, 3.7, 1.75), (-.1, 5.4, 1.80), 66),
    mantel_near=(lambda: mantel(), (-.35, 4.35, 1.85), (-.25, 5.35, 1.80), 56),
    bookcase_top=(lambda: bookcase(), (-2.6, .3, 2.0), (-4.5, -.1, 2.9), 48),
    bookcase_base=(lambda: bookcase(), (-3.2, -.2, 1.0), (-4.4, -.15, .55), 60),
    sconce=(lambda: sconces(), (1.35, 4.5, 1.9), (1.62, 5.6, 2.05), 34))


def room(name):
    """Just enough of a room to judge by: dark walls, floor, a chimneypiece, some firelight."""
    wall, wood = m3.tile('stage_wall', 'floral_jacquard', 1.15, tint=(.10, .16, .13), sat=0, bump=.8), palette.ebony()
    kit.box('stage_floor', (-m3.W, m3.B, -.05), (m3.W, m3.F, 0), palette.walnut())
    kit.box('stage_l', (-m3.W - .05, m3.B, 0), (-m3.W, m3.F, 5), wall)
    kit.box('stage_f', (-m3.W, m3.F, 0), (m3.W, m3.F + .05, 5), wall)
    kit.box('stage_b', (-m3.W, m3.B - .05, 0), (m3.W, m3.B, 5), wall)
    kit.box('stage_c', (-m3.W, m3.B, 5), (m3.W, m3.F, 5.05), m3.solid('stage_ceiling', (.10, .075, .055), .8))
    kit.box('stage_r', (m3.W, m3.B, 0), (m3.W + .05, m3.F, 5), wall)
    if 'mantel' in name:
        kit.box('stage_shelf', (-1.4, 5.15, 1.70), (1.4, 5.6, 1.745), palette.black_marble(), .008)
        kit.box('stage_chim', (-1.3, 5.25, 0), (1.3, 5.6, 1.70), palette.black_marble(), .008)
    m3.lamp((0, 4.7, .6), 150, (1, .40, .12), .2)
    if 'case_' in name:
        m3.lamp((-2.4, 1.4, 2.3), 60, (1, .60, .30), .2)
    if name == 'middle':
        m3.lamp((.4, -3.0, 2.2), 40, (1, .62, .32), .2)
    if 'chandelier' not in name:
        m3.lamp((0, .95, 3.5), 64, (1, .50, .18), .35)


if __name__ == '__main__':
    import os
    os.makedirs('/home/user/manor/out/curios', exist_ok=True)
    names = sys.argv[1:] or list(VIEWS)
    if names == ['count']:
        m3.start(); build()
        n, top = m3.tris()
        import collections
        c = collections.Counter()
        for o in bpy.data.objects:
            if o.type == 'MESH':
                c[o.name.split('.')[0]] += sum(len(p.vertices) - 2 for p in o.data.polygons)
        print('@ triangles', n, 'candles', len(m3.FLAMES), 'lights', len(m3.LIGHTS), 'objects', len(bpy.data.objects))
        print('@', c.most_common(60)); print('@ pictures', sorted({d['a'] for d in m3.MATS.values() if d['a']}))
        sys.exit()
    for n in names:
        fn, eye, to, fov = VIEWS[n]
        m3.start(); fn(); print('@', n, m3.tris()[0]); room(n)
        m3.look(f'/home/user/manor/out/curios/{n}.jpg', eye, to, fov, (600, 750) if n.startswith('chand') or n == 'sconce' else (800, 600), 28, exposure=1.8)
