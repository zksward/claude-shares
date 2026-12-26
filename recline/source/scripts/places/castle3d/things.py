"""Lights, metalwork and small things of the castle chamber: chandeliers, torches, candelabra, the supper, the chest, the lectern's
psalter, the chained books, the hearth's irons. Shapes are in things_kit.py, the painted sheets in things_art.py.
python things.py [view ...] makes the pictures, python things.py count the numbers."""
import math
import os
import random
import sys

import place  # noqa: F401
import bpy
import m3
import kit
import palette
from things_kit import *  # noqa: F401,F403
from things_kit import V, T, TAU, Geo, Matrix
import things_kit as tk

# ---- where the others' furniture stands: change these if it moves -----------------------------------------------------------------
CHANDELIERS = ((.45, 1.9), (1.2, -2.4)); RING_Z, VAULT_Z = 3.0, 6.1
TORCH_Z = 2.05                                                   # where every torch flame begins
TORCHES = ((-4.98, 1.93, 90), (-4.98, -2.33, 90), (-1.84, 6.2, 0), (1.84, 6.2, 0), (-.9, -6.6, 180), (2.42, -6.6, 180))  # wall point, and the turn that faces it out into the room
CANDELABRA = ((-1.5, .55, 7), (2.35, -4.96, 6))                  # x, y, candles
LECTERN = dict(at=(-1.900, -1.400, 0), turn=-12, mid=(0, -.010, 1.150), slope=33, back=-.033, lip=(-.250, -.281, .037))   # desk centre; how far up the slope the book lies; the lip that holds it: its two sides and its height
PRESS = dict(at=(-4.905, -.200, 0), X=1.650, bays=3, uw=.045, y0=-.080, y1=.262, tops=(.165, 1.065, 1.465), clear=(.690, 1.431, 1.861))  # as in furniture.py: its rods hang .016 before and .020 below each shelf
CHEST = (.5, 1.75, .450); STRAPS = .454                          # its lid, and the top of the iron straps across it at y 1.415, 1.75, 2.085
TABLE = (1.5, -2.4, .7605)
SIDE_TABLE = (4.38, -5.92, .820)
LANTERNS = ((4.98, 1.93, -90), (4.98, -2.33, -90)); LANTERN_Z = 1.98   # they hang on the window wall's shafts, below the banners
HEARTH = 0.0                                                     # top of the hearthstone and floor beside it


# ---- chandeliers ---------------------------------------------------------------------------------------------------------------------
def chandelier(x, y, seed):
    rnd = random.Random(seed)
    g = Geo('things_chandelier')
    g.M = T((x, y, RING_Z), 7 if seed == 1 else 19)
    m, w = iron(), worn_iron()
    R, n = .60, 42
    # the hoop: an upright band between two beads, beaten by eye
    b = len(g.v)
    g.lathe([(R - .004, -.024), (R + .004, -.024), (R + .004, .024), (R - .004, .024), (R - .004, -.024)], m, n)
    for z in (-.025, .025):
        g.tube([(R * math.cos(TAU * i / n), R * math.sin(TAU * i / n), z) for i in range(n)], .0066, m, 4, closed=True)
    for i in range(b, len(g.v)):
        p = g.M.inverted() @ g.v[i]
        a = math.atan2(p.y, p.x)
        k = 1 + .006 * math.sin(2 * a + seed) + .003 * math.sin(7 * a)
        g.v[i] = g.M @ V((p.x * k, p.y * k, p.z + .004 * math.sin(3 * a + seed)))
    top = .72
    g.lathe([(.148, top - .016), (.156, top - .016), (.156, top + .016), (.148, top + .016), (.148, top - .016)], m, 28)
    for i in range(6):  # six twisted bars rise to the crown, a scroll at the foot of each
        a = TAU * (i + .5) / 6
        with g.at(Matrix.Rotation(a, 4, 'Z')):
            twisted(g, smooth([(R - .008, 0, -.02), (R - .012, 0, .09), (R - .10, 0, .25), (.27, 0, .42), (.17, 0, .58), (.158, 0, top + .03)], 5), .0125, 6, m, step=4)
            g.tube(spiral((R - .064, 0, .062), .046, .010, 0, -1.35, 12), lambda t: .0056 - .002 * t, m, 4, squash=1.3)
            g.tube(spiral((.222, 0, top - .035), .040, .009, math.pi, 1.3, 11), lambda t: .005 - .002 * t, m, 4, squash=1.3)
            g.box((R - .018, -.011, -.030), (R + .010, .011, -.012), m, .003)
            fleur(g, Matrix.Translation((.152, 0, top + .014)) @ Matrix.Rotation(math.pi / 2, 4, 'Z'), .105, m, False)
            # the spokes and what hangs beneath
            g.tube([(R - .004, 0, -.012), (R * .55, 0, -.020), (.045, 0, -.030)], .008, m, 4, squash=.6)
            g.tube(spiral((.30, 0, -.052), .030, .007, math.pi / 2, 1.2, 9), .0040, m, 4)
            # the three hanging rods
            if i % 2 == 0:
                g.tube([(.152, 0, top), (.090, 0, top + .20), (.016, 0, top + .335)], .0055, m, 6)
                rivet(g, (.157, 0, top), (1, 0, 0), .009, w)
    g.lathe([(0, -.125), (.008, -.118), (.014, -.104), (.009, -.092), (.020, -.080), (.036, -.058), (.038, -.044), (.050, -.036), (.050, -.022), (.018, -.016), (.012, .02), (0, .022)], m, 12)
    for i in range(12):  # the candles, on brackets outside the hoop, a fleur between each two
        a = TAU * (i + .25) / 12
        with g.at(Matrix.Rotation(a, 4, 'Z')):
            e = R + .088
            g.tube(smooth([(R + .002, 0, -.014), (R + .040, 0, -.040), (R + .080, 0, -.030), (e, 0, .012)], 2), lambda t: .0085 - .002 * t, m, 4, squash=.75)
            g.tube(spiral((R + .034, 0, .006), .022, .005, -math.pi / 2, 1.2, 8), .0036, m, 3)
            rivet(g, (R + .004, 0, -.010), (1, 0, 0), .0085, w)
            p = pan(g, (e, 0, .026), .047, m, 9, rnd.choice([0, 1, 1, 2, 3]), rnd, far=True)
            candle(g, p, rnd.choice([.075, .10, .125, .14, .155, .17]) * rnd.uniform(.9, 1.1), .0135, runs=rnd.choice([1, 2, 2]), n=8)
        with g.at(Matrix.Rotation(a + TAU / 24, 4, 'Z')):
            fleur(g, Matrix.Translation((R, 0, .026)) @ Matrix.Rotation(math.pi / 2, 4, 'Z'), .115, m, False)
    # a ring, the chain, and the staple in the vault
    z = top + .350
    g.tube([(0, .034 * math.cos(TAU * i / 14), z + .022 + .034 * math.sin(TAU * i / 14)) for i in range(14)], .0068, m, 6, closed=True)
    g.lathe([(0, z - .034), (.017, z - .026), (.020, z - .014), (.012, z - .004), (0, z - .002)], m, 10)
    H = VAULT_Z - RING_Z
    chain(g, (0, 0, z + .046), (0, 0, H - .03), .082, .0062, m, .56, (6, 3), roll=.4)
    g.lathe([(0, H - .035), (.03, H - .030), (.075, H - .008), (.085, H + .02)], m, 12)
    g.done()


# ---- torches ------------------------------------------------------------------------------------------------------------------------------
def torch(x, y, turn, seed):
    rnd = random.Random(seed)
    g = Geo('things_torch')
    g.M = T((x, y, TORCH_Z), turn)
    m, w = iron(), worn_iron()
    # the strap on the wall
    g.box((-.030, -.012, -.60), (.030, .001, -.20), m, .004, 'Y')
    fleur(g, T((0, -.006, -.205)), .13, m)
    fleur(g, T((0, -.006, -.595)) @ Matrix.Rotation(math.pi, 4, 'Y'), .11, m, False)
    for z in (-.56, -.40, -.24):
        rivet(g, (rnd.uniform(-.003, .003), -.012, z), (0, -1, 0), .012, w)
    # two arms with rings; the shaft leans out through them
    d = V((0, -.20, 1)).normalized()                 # the way the torch leans
    foot = V((0, -.112, -.60))
    ring = lambda s: foot + d * s
    for s, r in ((.10, .028), (.335, .034)):
        c = ring(s)
        with g.at(aim(c, d)):
            g.lathe([(r - .003, -.014), (r + .004, -.014), (r + .004, .014), (r - .003, .014), (r - .003, -.014)], m, 14)
        k = c - V((0, 0, 0))
        twisted(g, [(0, -.006, k.z - .02), (0, k.y + r, k.z)], .015, 1.6, m)
    a, b = V((0, -.012, -.545)), ring(.335) + V((0, .034, -.012))
    g.tube(smooth([a, a + V((0, -.035, -.03)), a + V((0, -.075, .03)), b + V((0, .015, -.07)), b], 3), lambda t: .0075 - .002 * t, m, 5, squash=1.3)
    g.tube([V((0, -.040, -.330)) + V((0, math.cos(q), math.sin(q))) * (.026 - .0022 * i) for i, q in enumerate([i * .8 for i in range(10)])], .0042, m, 4)
    # ash shaft, bound head
    with g.at(aim(foot, d, .5)):
        g.lathe([(0, -.075), (.013, -.070), (.0165, -.05), (.0175, .10), (.0195, .30), (.021, .42)], palette.oak_carved(), 9)
        H = .585
        pr = [(.021, .395), (.034, .405), (.047, .425), (.052, .455), (.0505, .485), (.054, .515), (.051, .545), (.052, .565), (.043, .582), (.026, .590), (0, .592)]
        q = len(g.v)
        g.lathe(pr[:-1], pitch(), 12)
        inv = g.M.inverted()
        for i in range(q, len(g.v)):
            p = inv @ g.v[i]; t = math.atan2(p.y, p.x)
            k = 1 + .06 * math.sin(3 * t + p.z * 60 + seed) + .05 * math.sin(5 * t - p.z * 110)
            g.v[i] = g.M @ V((p.x * k, p.y * k, p.z))
        g.tube([(.0535 * math.cos(u * .55), .0535 * math.sin(u * .55), .418 + .135 * u / 40) for u in range(0, 41, 3)], .0034, cord(), 3)  # tarred cord
        g.lathe([(.043, H - .006), (.040, H + .004), (.022, H + .012), (0, H + .010)], ember(), 10)
        for i in range(6):  # the cresset: six straps, their tips curling out
            with g.at(Matrix.Rotation(TAU * i / 6, 4, 'Z')):
                g.tube(smooth([(.020, 0, .355), (.040, 0, .385), (.064, 0, .43), (.066, 0, .53), (.069, 0, .598), (.084, 0, .632), (.098, 0, .628)], 2), lambda t: .0072 - .0030 * t, m, 4, squash=.55)
        for r, z in ((.0665, .452), (.0685, .562)):
            g.tube([(r * math.cos(TAU * i / 20), r * math.sin(TAU * i / 20), z) for i in range(18)], .0050, m, 4, closed=True, squash=1.4)
        g.lathe([(.022, .345), (.0265, .350), (.0265, .372), (.022, .377)], m, 12)
        p = g.M @ V((0, 0, H + .008))
    g.done()
    m3.torch(p, 30, 1.0)


# ---- standing candelabra ----------------------------------------------------------------------------------------------------------------------
def candelabrum(x, y, n, seed):
    rnd = random.Random(seed)
    g = Geo('things_candelabrum')
    g.M = T((x, y, 0), rnd.uniform(0, 60))
    m, w = iron(), worn_iron()
    for i in range(3):
        with g.at(Matrix.Rotation(TAU * i / 3, 4, 'Z')):
            g.tube(smooth([(.012, 0, .30), (.040, 0, .20), (.100, 0, .125), (.150, 0, .060), (.170, 0, .012), (.188, 0, .010), (.194, 0, .028), (.182, 0, .036)], 3), lambda t: .0115 - .004 * t, m, 5, squash=.75)
            g.tube(spiral((.056, 0, .094), .040, .008, 1.0, -1.3, 14), .0052, m, 5)
            g.box((.090, -.010, .108), (.112, .010, .130), m, .003)
    g.tube([(.066 * math.cos(TAU * i / 18), .066 * math.sin(TAU * i / 18), .150) for i in range(18)], .005, m, 5, closed=True)
    twisted(g, [(0, 0, .16), (0, 0, .70)], .021, 6, m)
    g.lathe([(.014, .68), (.026, .690), (.034, .712), (.036, .728), (.026, .748), (.015, .758)], w, 12)
    twisted(g, [(0, 0, .75), (0, 0, 1.30)], .018, 7, m)
    g.lathe([(.011, 1.14), (.030, 1.150), (.034, 1.166), (.022, 1.182), (.012, 1.19)], w, 12)
    g.lathe([(.024, .285), (.028, .29), (.028, .315), (.024, .32)], m, 10)
    arms = n - 1
    for i in range(arms):
        with g.at(Matrix.Rotation(TAU * i / arms, 4, 'Z')):
            r, z = .205, 1.30 + (.0 if i % 2 else .045)
            g.tube(smooth([(.012, 0, 1.165), (.060, 0, 1.115), (.130, 0, 1.115), (.190, 0, 1.175), (r, 0, z - .012)], 3), lambda t: .0088 - .0022 * t, m, 5, squash=.8)
            g.tube(spiral((.086, 0, 1.160), .034, .007, -math.pi / 2, 1.3, 11), .0045, m, 4)
            g.tube(spiral((.158, 0, 1.176), .020, .005, -math.pi / 2, -1.2, 9), .0036, m, 3)
            p = pan(g, (r, 0, z), .043, m, 12, rnd.choice([1, 2, 3, 4]), rnd, far=True)
            stub = (i * 7 + seed) % 3 == 0
            candle(g, p, rnd.uniform(.030, .055) if stub else rnd.uniform(.10, .19), rnd.uniform(.014, .018), runs=rnd.choice([3, 4, 5]))
    p = pan(g, (0, 0, 1.385), .052, m, 14, 3, rnd)
    g.lathe([(.012, 1.29), (.022, 1.30), (.012, 1.315), (.011, 1.376)], m, 10)
    candle(g, p, .165, .0185, runs=5)
    g.done()


# ---- small lights ---------------------------------------------------------------------------------------------------------------------------------
def pricket(at, h, tall, mat=None, r=.0145, seed=1, foot=.055, g=None):
    """A turned table candlestick; h: height of the pan"""
    own = g is None
    g = g or Geo('things_pricket')
    mat = mat or brass()
    with g.at(T(at)):
        g.lathe([(foot, 0), (foot * 1.02, .006), (foot * .90, .013), (foot * .55, .022), (foot * .30, h * .24), (foot * .24, h * .36), (foot * .36, h * .41), (foot * .40, h * .45), (foot * .34, h * .49), (foot * .20, h * .54), (foot * .18, h * .80), (foot * .28, h * .88), (foot * .20, h * .94), (foot * .2, h - .005)], mat, 18)
        p = pan(g, (0, 0, h), foot * .78, mat, 16, seed % 3 + 1, random.Random(seed))
        candle(g, p, tall, r)
    if own:
        g.done()


def floor_pricket(at, h=1.28):
    """The reader's light beside the lectern"""
    g = Geo('things_floorlight')
    m = iron()
    with g.at(T(at, 15)):
        for i in range(3):
            with g.at(Matrix.Rotation(TAU * i / 3, 4, 'Z')):
                g.tube(smooth([(.008, 0, .20), (.05, 0, .13), (.11, 0, .07), (.135, 0, .010), (.150, 0, .010), (.152, 0, .026)], 4), lambda t: .010 - .004 * t, m, 5, squash=.8)
        twisted(g, [(0, 0, .16), (0, 0, h - .02)], .016, 11, m)
        for z in (.19, h * .62, h - .06):
            g.lathe([(.010, z - .014), (.022, z - .006), (.025, z + .002), (.018, z + .012), (.010, z + .018)], worn_iron(), 10)
        p = pan(g, (0, 0, h), .058, m, 16, 3, random.Random(2))
        candle(g, p, .17, .019, runs=5)
    g.done()


def lantern(x, y, turn, seed):
    """An iron candle lantern with a pierced cone for its roof, hung from a scrolled bracket"""
    g = Geo('things_lantern')
    m = iron()
    with g.at(T((x, y, LANTERN_Z), turn)):
        g.box((-.022, -.010, -.28), (.022, .001, .10), m, .004, 'Y')
        fleur(g, T((0, -.005, .098)), .10, m); fleur(g, T((0, -.005, -.278)) @ Matrix.Rotation(math.pi, 4, 'Y'), .09, m)
        for zz in (-.24, .06):
            rivet(g, (0, -.010, zz), (0, -1, 0), .010, worn_iron())
        twisted(g, [(0, -.006, .02), (0, -.245, .02)], .013, 4, m)
        g.tube(smooth([(0, -.245, .02), (0, -.272, .026), (0, -.280, .048), (0, -.262, .058), (0, -.252, .044)], 3), lambda t: .0075 - .004 * t, m, 5)
        g.tube(smooth([(0, -.010, -.225), (0, -.050, -.215), (0, -.120, -.100), (0, -.190, .004)], 4), .0070, m, 5)
        g.tube(spiral((0, -.062, -.052), .038, .008, 0, 1.3, 13, ((0, 1, 0), (0, 0, 1))), .0045, m, 4)
        g.tube([(.022 * math.cos(q), -.222, -.002 + .022 * math.sin(q)) for q in (TAU * i / 12 for i in range(12))], .0032, m, 4, closed=True)
    k = 1.22
    with g.at(T((x, y, LANTERN_Z), turn) @ Matrix.Translation((0, -.222, -.020 - .380 * k)) @ Matrix.Rotation(.5 + seed, 4, 'Z') @ Matrix.Scale(k, 4)):
        s = .066
        g.box((-s - .010, -s - .010, .004), (s + .010, s + .010, .018), m, .003)
        for a in (-1, 1):
            for b in (-1, 1):
                g.box((a * s - .005, b * s - .005, .016), (a * s + .005, b * s + .005, .212), m, .0015)
                g.lathe([(0, 0), (.009, 0), (.010, .003), (.006, .006)], m, 7, at=(a * s, b * s, -.001))
        for k in range(4):
            with g.at(Matrix.Rotation(k * math.pi / 2, 4, 'Z')):
                for z in (.078, .148):
                    g.tube([(-s, -s, z), (s, -s, z)], .0024, m, 4)
                g.tube([(0, -s, .018), (0, -s, .208)], .0024, m, 4)
        g.box((-s - .012, -s - .012, .206), (s + .012, s + .012, .216), m, .003)
        g.lathe([(s * .9, .2145), (s * 1.38, .214), (s * 1.30, .222), (s * .52, .290), (s * .46, .302), (s * .60, .306), (s * .56, .316), (s * .2, .334), (0, .337)], m, 16, flute=.012)
        for i in range(8):  # holes for the smoke, seen as dark lozenges
            a = TAU * (i + .5) / 8
            c = V((math.cos(a) * s * .90, math.sin(a) * s * .90, .2575))
            n_ = V((math.cos(a) * .66, math.sin(a) * .66, .75)); u = V((-math.sin(a), math.cos(a), 0)); w = n_.cross(u)
            g.add([c + n_ * .0022 + u * p + w * q for p, q in ((-.007, 0), (0, -.012), (.007, 0), (0, .012))], [(3, 2, 1, 0)], pitch(), flat=True)
        g.tube([(.030 * math.cos(q), 0, .352 + .030 * math.sin(q)) for q in (TAU * i / 16 for i in range(16))], .0034, m, 5, closed=True)
        p = pan(g, (0, 0, .034), .034, m, 12, 0)
        candle(g, p, .085 + .02 * (seed % 2), .0145, runs=3)
    g.done()


# ---- the chest by the fire ------------------------------------------------------------------------------------------------------------------------
def chessman(g, x, y, kind, mat, turn=0, k=1.0):
    P = dict(p=(.0115, .029), r=(.0135, .036), n=(.0135, .041), b=(.0130, .047), q=(.0145, .056), k=(.0150, .062))[kind]
    r, h = P[0] * k, P[1] * k
    base = [(r, 0), (r * 1.02, h * .06), (r * .86, h * .13), (r * .50, h * .22)]
    with g.at(T((x, y, 0), turn)):
        if kind == 'p':
            g.lathe(base + [(r * .36, h * .48), (r * .60, h * .55), (r * .34, h * .61), (r * .52, h * .78), (r * .36, h * .94), (0, h)], mat, 8)
        elif kind == 'r':
            g.lathe(base + [(r * .55, h * .62), (r * .80, h * .70), (r * .80, h * .98), (r * .55, h * .98), (r * .5, h * .84), (0, h * .84)], mat, 12, flute=.05)
        elif kind == 'n':
            g.lathe(base + [(r * .5, h * .34), (0, h * .36)], mat, 10)
            g.tube(smooth([(-r * .15, 0, h * .26), (-r * .30, 0, h * .58), (0, 0, h * .84), (r * .50, 0, h * .80), (r * .92, 0, h * .62)], 3), lambda t: r * (.56 - .26 * t), mat, 7, squash=.62)
            for s in (-1, 1):
                g.lathe([(r * .14, 0), (0, h * .16)], mat, 4, at=(-r * .02, s * r * .2, h * .92))
        else:
            head = dict(b=[(r * .30, h * .60), (r * .58, h * .66), (r * .32, h * .70), (r * .46, h * .80), (r * .28, h * .93), (r * .12, h * .955), (0, h)],
                        q=[(r * .30, h * .62), (r * .56, h * .67), (r * .34, h * .70), (r * .66, h * .90), (r * .52, h * .92), (r * .22, h * .93), (0, h)],
                        k=[(r * .32, h * .60), (r * .58, h * .65), (r * .36, h * .68), (r * .60, h * .84), (r * .30, h * .88), (0, h * .89)])[kind]
            g.lathe(base + head, mat, 10, flute=.04 if kind == 'q' else 0)
            if kind == 'k':
                g.box((-r * .10, -r * .10, h * .86), (r * .10, r * .10, h), mat, .0006); g.box((-r * .30, -r * .09, h * .92), (r * .30, r * .09, h * .96), mat, .0006)


def chest():
    x, y, z = CHEST
    z += .0005
    # the board: its players sit east and west
    g = Geo('things_chess')
    with g.at(T((x + .01, y + .315, STRAPS), 90)):
        q, s = .0345, .0345 * 4
        g.box((-s - .022, -s - .022, 0), (s + .022, s + .022, .020), palette.oak_carved(), .003, 'z')
        for i in range(8):
            for j in range(8):
                a, b = (i - 4) * q, (j - 4) * q
                g.add([(a, b, .0204), (a + q, b, .0204), (a + q, b + q, .0204), (a, b + q, .0204)], [(0, 1, 2, 3)], bone() if (i + j) % 2 else ebony(), flat=True)
        with g.at(Matrix.Translation((0, 0, .0205))):
            men = '....r.k./ppp..ppp/..n..n../..b.p.../..B.P.../..NP.N../PPP..PPP/R...K..R'.split('/')
            rnd = random.Random(3)
            for j, row in enumerate(men):
                for i, c in enumerate(row):
                    if c != '.':
                        chessman(g, (i - 3.5) * q + rnd.uniform(-.003, .003), (3.5 - j) * q + rnd.uniform(-.003, .003), c.lower(), ebony() if c.islower() else bone(), (-90 if c.islower() else 90) + rnd.uniform(-20, 20))
    for i, (c, a, b) in enumerate((('p', .165, .215), ('p', .172, .245), ('n', .190, .228), ('p', -.178, .40), ('b', -.170, .432), ('q', .185, .275))):  # taken
        with g.at(T((x + a, y + b, z))):
            chessman(g, 0, 0, c, bone() if a > 0 else ebony(), i * 50)
    g.done()
    g = Geo('things_chest_ware')
    jug(g, T((x - .125, y + .002, STRAPS), 200), pewter(), .95)
    goblet(g, T((x + .150, y + .068, z)), gilt(), .150, .039, .55)
    goblet(g, T((x - .185, y + .140, z)), gilt(), .150, .039, .30)
    pricket((x + .050, y - .088, z), .135, .120, brass(), seed=4, g=g)
    fruit(g, T((x + .185, y - .068, z), 30), 'apple', .034, 2)
    # an apple core's knife, and a book of hours left open for whoever has the eastern chair
    g.done()
    g, l = Geo('things_chest_book'), Geo('things_chest_pages', vert=False)
    c = pcell('book')
    g.M = l.M = T((x + .035, y - .345, STRAPS), 82)
    open_book(g, Matrix.Identity(4), .165, .235, (.020, .028), (papers(), c), (papers(), c), 5, 13, 6, 5, leaves=l)
    g.tube([(.010, .115, .048), (.014, .02, .040), (.022, -.112, .036), (.028, -.125, .012), (.034, -.150, .003), (.040, -.185, .002)], .0022, ribbon(), 4, squash=.4)
    g.done(); l.done()


# ---- supper at the long table ------------------------------------------------------------------------------------------------------------------------
def loaf(g, M, r, h, seed, cut=None):
    """A round loaf, slashed before the oven. cut: sliced off beyond x = cut (of the radius)."""
    rnd = random.Random(seed); ph = [rnd.uniform(0, 6) for _ in range(4)]
    n, k = 26, 9
    c = fcell('crust')

    def P(a, t):  # t: 0 at the crown, 1 at the foot
        q = r * (math.sin(min(1, t * 1.10) * math.pi / 2) ** .85 - .10 * max(0, t - .85) / .15) * (1 + .035 * math.sin(2 * a + ph[0]) + .02 * math.sin(5 * a + ph[1]))
        z = h * (max(0, math.cos(min(1, t * 1.02) * math.pi / 2)) ** .80 * (1 + .03 * math.sin(3 * a + ph[2])))
        return V((q * math.cos(a), q * math.sin(a) * .94, z))
    v = [P(0, 0)] + [P(TAU * i / n, j / k) for j in range(1, k + 1) for i in range(n)]
    uv = [polar(c, 1, 0, 0, 1)] + [polar(c, math.cos(TAU * i / n), math.sin(TAU * i / n), j / k, 1.0) for j in range(1, k + 1) for i in range(n)]
    f = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)] + [(1 + j * n + i, 1 + (j + 1) * n + i, 1 + (j + 1) * n + (i + 1) % n, 1 + j * n + (i + 1) % n) for j in range(k - 1) for i in range(n)]
    with g.at(M):
        if cut is not None:
            X = cut * r
            f = [q for q in f if min(v[i].x for i in q) < X]
            for i, p in enumerate(v):
                if p.x > X:
                    v[i] = V((X, p.y, p.z))
            face = [V((X, y, z)) for y, z in crosscut(P, X, r)]
            cc = fcell('crumb')
            g.add(face, [tuple(range(len(face)))[::-1]], food(), [inside(cc, .5 + p.y / r / 2.1, .02 + .94 * p.z / h) for p in face], flat=True)
        g.add(v, f, food(), uv, crease=75)
        for b in (-.42, 0, .40):  # the slashes have opened, pale and rough
            m = 9; w = []
            for i in range(m + 1):
                t = i / m
                x = r * (-.62 + 1.24 * t) * (1 - .25 * abs(b)); e = .020 * math.sin(math.pi * t) ** .8 * r / .11
                if cut is not None and x > cut * r - .004:
                    break
                for s in (-1, 1):
                    y = b * r + s * e + .10 * r * (t - .5)
                    q = min(1, math.hypot(x, y / .94) / r)
                    z = h * max(0, math.cos(math.asin(min(1, q ** (1 / .85))) / 1.10 * 1.02)) ** .80
                    w.append((x, y, z + (.0032 if s < 0 else .0010)))
            q = len(w) // 2
            if q > 2:
                cc = fcell('crumb')
                g.add(w, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(q - 1)], food(), [inside(cc, .1 + .8 * (i // 2) / q, .3 + .2 * (i % 2)) for i in range(2 * q)], crease=80)


def crosscut(P, X, r):
    """Where the loaf's skin meets the plane x = X, as (y, z) from side to side"""
    ys, pts = [i / 10 for i in range(-10, 11)], []
    a_max = math.acos(max(-1, min(1, X / r)))
    for y in ys:
        yy = y * r * math.sin(a_max) * .94
        d = math.hypot(X, yy / .94) / r
        lo, hi = 0.0, 1.0
        for _ in range(22):
            m = (lo + hi) / 2
            q = P(math.atan2(yy / .94, X), m)
            if math.hypot(q.x, q.y / .94) / r < d:
                lo = m
            else:
                hi = m
        pts.append((yy, max(0.0, P(math.atan2(yy / .94, X), lo).z)))
    return [(pts[0][0], 0)] + pts + [(pts[-1][0], 0)]


def slice_(g, M, w, h, t):
    """A slice of the loaf, lying flat"""
    n = 14
    o = [(w / 2 * math.cos(math.pi * i / n), h * math.sin(math.pi * i / n) ** .7) for i in range(n + 1)]
    cc, cr = fcell('crumb'), fcell('crust')
    with g.at(M):
        g.add([(x, y - h / 2, t) for x, y in o], [tuple(range(n + 1))], food(), [inside(cc, .5 + x / w * .96, .02 + .96 * y / h) for x, y in o], flat=True)
        v = [(x, y - h / 2, z) for x, y in o for z in (0, t)]
        g.add(v, [(2 * i, 2 * ((i + 1) % (n + 1)), 2 * ((i + 1) % (n + 1)) + 1, 2 * i + 1) for i in range(n + 1)], food(), [inside(cr, i / n, .8 + .1 * k) for i in range(n + 1) for k in (0, 1)])


def pie(g, M, r=.128, h=.066):
    a0, a1 = .55, .55 + TAU - .88
    c, fl = fcell('pie'), fcell('filling')
    prof = [(0, h * 1.30), (r * .30, h * 1.27), (r * .60, h * 1.15), (r * .84, h * .99), (r * .93, h * .95), (r * 1.0, h * 1.03), (r * 1.05, h * .98), (r * 1.03, h * .90), (r * .97, h * .82), (r * .92, h * .4), (r * .88, 0)]

    def crimp(a, q, z):
        return (q * (1 + (.022 * math.sin(a * 26) if q > r * .99 else 0)), z + (.0045 * math.sin(a * 26) if q > r * .98 and z > h * .85 else 0))
    with g.at(M):
        sector(g, prof, a0, a1, 104, food(), c, wave=crimp)
        for a, s in ((a0, 1), (a1, -1)):  # the cut: a crust above and below, the filling between, a little slumped
            d = V((math.cos(a), math.sin(a), 0)); o = V((d.y, -d.x, 0)) * s
            top = [(q, z - .006) for q, z in prof[:5]] + [(r * .90, h * .5), (r * .85, .006)]
            pts = [V((d.x * q, d.y * q, z)) + o * .004 for q, z in top] + [d * .0 + V((0, 0, .006)) + o * .002]
            g.add(pts, [tuple(range(len(pts)))[::-s]], food(), [inside(fl, .04 + .92 * q / r, min(1, .05 + .9 * z / h / 1.3)) for q, z in top] + [inside(fl, .04, .05)], flat=True)
            rim = [V((d.x * q, d.y * q, z)) for q, z in prof] + [V((0, 0, 0))]
            inner = [V((d.x * q, d.y * q, z)) for q, z in [(0, h * 1.30 - .006)] + top[1:5] + [top[4]] * 3 + [(r * .90, h * .75), top[5], top[6]]] + [V((0, 0, .006))]
            k = len(rim)
            g.add(rim + inner, [(i, i + 1, k + i + 1, k + i)[::-s] for i in range(k - 1)], food(), [inside(c, .2 + .3 * i / k, .3) for i in range(k)] + [inside(c, .2 + .3 * i / k, .36) for i in range(k)], flat=True)
        for i in range(5):  # pastry leaves round a rosette
            a = a0 + .5 + (a1 - a0 - 1.0) * i / 4
            z0 = h * 1.265
            with g.at(Matrix.Rotation(a, 4, 'Z')):
                v, uv = [], []
                for j in range(7):
                    t = j / 6; q = r * (.20 + .46 * t); w = .017 * math.sin(math.pi * min(1, .10 + .90 * t)) ** .8
                    zz = h * (1.30 - .16 * (q / r / .6) ** 2 if q < r * .6 else 1.15 - (q / r - .6) * .66)
                    for s, l in ((-1, .0008), (-.55, .0042), (0, .0026), (.55, .0042), (1, .0008)):
                        v.append((q, s * w, zz + l + .0008)); uv.append(inside(c, .55 + .35 * t, .5 + .1 * s))
                g.add(v, [(5 * j + s, 5 * j + 5 + s, 5 * j + 6 + s, 5 * j + 1 + s) for j in range(6) for s in range(4)], food(), uv)
        g.lathe([(.020, h * 1.27), (.021, h * 1.33), (.013, h * 1.40), (.0075, h * 1.38), (0, h * 1.36)], food(), 12, cell=(*inside(c, .3, .5), *inside(c, .7, .7)), flute=.05)
    return a0, a1


def pie_slice(g, M, r=.128, h=.066):
    c, fl = fcell('pie'), fcell('filling')
    prof = [(0, h * 1.26), (r * .60, h * 1.13), (r * .92, h * .96), (r * 1.0, h * 1.02), (r * 1.04, h * .95), (r * .97, h * .82), (r * .88, 0)]
    with g.at(M):
        sector(g, prof, -.40, .40, 14, food(), c, cutcell=fl)


def cheese(g, M, r=.105, h=.070):
    ch, rd = fcell('cheese'), fcell('rind')
    prof = [(0, h), (r * .5, h * 1.0), (r * .95, h * .985), (r, h * .93), (r * 1.01, h * .5), (r, h * .07), (r * .96, 0)]
    with g.at(M):
        sector(g, prof, .35, TAU - .55, 34, food(), rd, cutcell=ch)
        with g.at(T((r * .62, .018, 0), 24)):
            sector(g, [(0, h), (r * .95, h * .985), (r, h * .93), (r * 1.01, h * .5), (r * .96, 0)], -.26, .26, 7, food(), rd, cutcell=ch)
        for i, (a, b) in enumerate(((.150, -.035), (.128, -.058), (.158, -.066))):  # crumbs
            with g.at(T((a, b, 0), i * 70)):
                g.box((-.006, -.005, 0), (.006, .004, .006 - .001 * i), palette.wax(), .0015)


def branched(g, at, turn):
    """A pewter candlestick with two arms"""
    m = cast()
    with g.at(T(at, turn)):
        g.lathe([(.078, 0), (.080, .008), (.070, .017), (.044, .026), (.022, .044), (.015, .075), (.026, .088), (.028, .098), (.016, .112), (.013, .180), (.024, .194), (.020, .208), (.011, .22), (.010, .285)], m, 22)
        for s in (-1, 1):
            g.tube(smooth([(s * .010, 0, .200), (s * .060, 0, .165), (s * .115, 0, .180), (s * .132, 0, .232)], 5), lambda t: .0085 - .0025 * t, m, 7)
            g.tube(spiral((s * .058, 0, .196), .021, .005, -math.pi / 2, 1.2 * s, 12), .0036, m, 5)
            p = pan(g, (s * .132, 0, .240), .038, m, 15, 2, random.Random(s))
            candle(g, p, .115 + .025 * s, .0125)
        p = pan(g, (0, 0, .292), .038, m, 15, 1, random.Random(5))
        candle(g, p, .13, .0125)


def chart(x, y, z, turn, w=.66, h=.4125):
    """The map, spread out and held down; two of its corners will not lie flat"""
    g = Geo('things_map', vert=False)
    M = T((x, y, z), turn)
    nx, ny = 22, 14
    c = pcell('map')

    def P(u, v):
        cr = lambda a, b, s: max(0, 1 - math.hypot((u - a) * w, (v - b) * h) / s) ** 2
        lift = .050 * cr(1, 1, .15) + .030 * cr(0, 0, .11) + .0035 * (1 + math.sin(u * 9 + v * 4)) * min(1, 4 * min(u, 1 - u, v, 1 - v) + .3) + .008 * max(0, abs(u - .5) - .42) / .08 * (1 + math.sin(v * 7))
        pull = .035 * cr(1, 1, .15)
        return ((u - .5) * w - pull, (v - .5) * h - pull, lift + .0014)
    vv = [P(i / nx, j / ny) for j in range(ny + 1) for i in range(nx + 1)]
    k = nx + 1
    f = [(j * k + i, j * k + i + 1, (j + 1) * k + i + 1, (j + 1) * k + i) for j in range(ny) for i in range(nx)]
    with g.at(M):
        g.add(vv, f, papers(), [inside(c, i / nx, j / ny) for j in range(ny + 1) for i in range(nx + 1)], crease=80)
        b = pcell('blank')
        edge = [q for q in f if any((q[0] % k < 2, q[0] % k > nx - 5, q[0] // k < 2, q[0] // k > ny - 5))]
        g.add([(p[0], p[1], p[2] - .0007) for p in vv], [q[::-1] for q in edge], papers(), [inside(b, i / nx, j / ny) for j in range(ny + 1) for i in range(nx + 1)], crease=80)
    g.done()
    return lambda u, v: M @ V(P(u, v))


def letter(g, M, seed=1, sealed=True):
    c = pcell('letter'); b = pcell('blank')
    w, h = .115, .078
    with g.at(M):
        qbox(g, (-w / 2, -h / 2, 0), (w / 2, h / 2, .0040), papers(), lambda ax, a, d: inside(b, .1 + .6 * a, .1 + .6 * d), 'zZ')
        F = lambda pts, z, uv: g.add([(x * w / 2, y * h / 2, z + abs(x) * abs(y) * -.0) for x, y in pts], [tuple(range(len(pts)))], papers(), uv, flat=True)
        F([(-1, -1), (1, -1), (1, 1), (-1, 1)], .0040, [inside(b, .1, .1), inside(b, .8, .1), inside(b, .8, .8), inside(b, .1, .8)])
        F([(-1, -1), (1, -1), (.06, .10), (-.06, .10)], .0047, [inside(b, .15, .1), inside(b, .9, .15), inside(b, .5, .6), inside(b, .45, .6)])
        v = [(-w / 2, h / 2, .0043), (0, -.12 * h, .0066), (w / 2, h / 2, .0043), (0, h / 2, .0050)]
        g.add(v, [(0, 1, 3), (3, 1, 2)], papers(), [inside(b, .2, .9), inside(b, .5, .25), inside(b, .85, .9), inside(b, .5, .9)], flat=True)
        if sealed:
            with g.at(T((0, -.10 * h, .0058), seed * 40)):
                g.lathe([(.0145, -.002), (.0140, .0015), (.0118, .0030), (.0100, .0022), (.0092, .0014), (.004, .0014), (0, .0024)], seal(), 14, flute=.045)
                for i in range(5):
                    a = TAU * i / 5
                    g.lathe([(.0022, .0012), (0, .0030)], seal(), 5, at=(.0055 * math.cos(a), .0055 * math.sin(a), 0))


def quill(g, M, l=.24):
    """Its nib at the origin, leaning away along +X"""
    with g.at(M):
        p = smooth([(0, 0, 0), (l * .22, 0, l * .36), (l * .42, .004, l * .66), (l * .70, .012, l * .93)], 5)
        g.tube(p, lambda t: .0021 - .0012 * t, bone(), 5)
        n = len(p); a = int(n * .30)
        for s, wd in ((-1, .019), (1, .011)):
            v = []
            for i in range(a, n):
                t = (i - a) / (n - 1 - a)
                w = wd * min(1, t * 5 + .12) * (1 - max(0, t - .72) / .28 * .85) * (1 - .10 * (i % 3 == 0))
                d = (p[min(n - 1, i + 1)] - p[i - 1]).normalized()
                v += [p[i], p[i] + V((0, s, 0)) * w + d * w * .55 + V((0, 0, -.12 * w))]
            f = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n - a - 1)]
            g.add(v, f, feather()); g.add([V(q) + V((.0004, 0, -.0004)) for q in v], [q[::-1] for q in f], feather())


def table():
    x, y, z = TABLE
    z += .0005
    A = lambda dx, dy, turn=0, dz=0: T((x + dx, y + dy, z + dz), turn)
    g = Geo('things_supper')
    pw, bt = cast(), pewter()
    # the pie on its charger, with the server's first slice gone
    plate(g, A(-.03, -.42), .185, pw, 36)
    pie(g, A(-.03, -.42, -35, .0068))
    # places laid and left: the near bench (+X), and two opposite
    plate(g, A(.30, .03), .120, pw)
    with g.at(A(.30, .03, 0, .0075)):
        pie_slice(g, T((.045, .035, 0), 215), .118, .060)
        slice_(g, T((-.015, -.062, .001), 40), .098, .062, .013)
    knife(g, A(.33, -.155, -168))
    tankard(g, A(.22, .235, 200), bt, lid=True)
    plate(g, A(-.32, -.02), .118, pw)
    with g.at(A(-.32, -.02, 0, .0075)):
        for i, (a, b, t) in enumerate(((.02, .02, 10), (-.035, -.01, 80))):
            with g.at(T((a, b, 0), t)):
                sector(g, [(0, .020), (.055, .020), (.060, .017), (.058, 0)], -.3, .3, 5, food(), fcell('rind'), cutcell=fcell('cheese'))
        grapes(g, T((-.02, -.055, 0), 20), 11, .0095, .055, 7)
    knife(g, A(-.20, .10, 75))
    tankard(g, A(-.27, -.22, 20), bt, lid=False)
    plate(g, A(-.30, -1.02), .118, pw)
    with g.at(A(-.30, -1.02, 0, .0075)):
        slice_(g, T((.01, .01, 0), 100), .102, .064, .014)
        fruit(g, T((-.045, -.050, 0), 40), 'apple', .030, 9)
    goblet(g, A(-.16, -.86), gilt(), .150, .039, .5)
    plate(g, A(.30, -.93), .118, pw)
    knife(g, A(.27, -.915, 118, .021))
    goblet(g, A(.14, -.80), gilt(), .150, .039, .4)
    jug(g, A(-.02, -1.24, 150), bt, 1.12)
    branched(g, (x + .02, y + .02, z), 78)
    g.done()
    # bread and cheese, each on its board
    g = Geo('things_bread')
    for dx, dy, turn, w, d in ((-.10, .52, 12, .185, .118), (.24, .50, -20, .125, .125)):
        with g.at(A(dx, dy, turn)):
            if w > d:
                g.box((-w, -d, 0), (w, d, .020), palette.oak(), .005)
                g.tube(smooth([(w, 0, .010), (w + .05, 0, .010), (w + .075, 0, .010)], 2), lambda t: .017 - .003 * t, palette.oak(), 8, squash=.6)
            else:
                g.lathe([(w * .97, 0), (w, .004), (w, .016), (w * .97, .020), (0, .020)], palette.oak(), 30)
    loaf(g, A(-.14, .50, 12, .0205), .108, .088, 3, cut=.42)
    slice_(g, A(-.018, .505, 12, .0205) @ Matrix.Rotation(math.radians(14), 4, 'Y'), .150, .084, .014)
    slice_(g, A(.015, .555, 60, .0205), .150, .084, .014)
    knife(g, A(.02, .635, 196, .0205), .26)
    cheese(g, A(.24, .50, -20, .0205))
    loaf(g, A(-.36, .345, 70), .080, .064, 8)
    napkin(g, A(-.36, .345 - .235, 25), .17, .15, 4)
    napkin(g, A(.38, -.33, 80), .20, .15, 2)
    g.done()
    # fruit
    g = Geo('things_fruit')
    with g.at(A(.20, -.62 + .02)):
        g.lathe([(.055, 0), (.062, .004), (.060, .014), (.095, .030), (.134, .060), (.142, .078), (.136, .080), (.126, .062), (.088, .038), (.040, .026), (0, .024)], palette.oak_carved(), 30)
        for k, (a, b, c, s, t, l) in enumerate((('apple', -.055, .045, .036, 40, .038), ('apple', .055, .050, .038, 160, .040), ('pear', .062, -.040, .033, 80, .040), ('apple', -.050, -.050, .035, 250, .038), ('pear', .002, .0, .034, 10, .062))):
            fruit(g, T((b, c, l), t, 1, (-1) ** k * 16 if a == 'apple' else 62), a, s, k)
        with g.at(T((-.030, .010, .070), 215)):
            grapes(g, T(), 46, .0108, .135, 3)
    fruit(g, A(.385, .30, 60), 'apple', .034, 21)
    with g.at(A(.05, -1.05, 200, .030)):
        fruit(g, T((0, 0, 0), 0, 1, 74), 'pear', .031, 5)
    grapes(g, A(.36, -.72, 100), 26, .0105, .10, 11)
    g.done()
    # the far end: somebody has been planning a journey
    vase((x - .37, y + .72, z))
    P = chart(x + .02, y + 1.18, z, 90)
    g = Geo('things_desk')
    for u, v in ((.035, .93), (.95, .06)):  # leads
        p = P(u, v)
        g.lathe([(.024, 0), (.025, .003), (.025, .016), (.020, .021), (.008, .023), (.006, .032), (.010, .038), (.007, .044), (0, .045)], brass(), 18, at=(p.x, p.y, p.z - .001))
    p = P(.50, .06); knife(g, T((p.x, p.y - .06, p.z + .001), 80), .19)
    ip = (x - .33, y + .98, z)
    g.lathe([(.030, 0), (.034, .004), (.036, .020), (.030, .036), (.017, .044), (.016, .052), (.021, .056), (.012, .056), (.011, .046), (0, .046)], pw, 16, at=ip)
    g.lathe([(.0115, .0475), (0, .0475)], ink(), 10, at=ip)
    quill(g, T((ip[0] + .003, ip[1], ip[2] + .030), 150), .23)
    letter(g, A(-.36, 1.15, 72), 1); letter(g, A(-.345, 1.17, 100, .0072), 2); letter(g, A(.395, 1.42, 20), 3)
    scroll(g, A(-.405, 1.285, 84), .28, .017); scroll(g, A(-.350, 1.30, 95), .25, .014)
    with g.at(T((x - .30, y + .875, z + .0062), 22) @ Matrix.Rotation(math.pi / 2, 4, 'Y')):
        g.lathe([(0, -.028), (.0062, -.028), (.0062, .026), (.0048, .030), (0, .029)], seal(), 9)
    pricket((x + .40, y + .86, z), .115, .10, brass(), seed=8, g=g, foot=.050)
    g.done()


# ---- the lectern's book --------------------------------------------------------------------------------------------------------------------------------
def lectern():
    x, y, _ = LECTERN['at']
    g, l = Geo('things_psalter'), Geo('things_psalter_pages', vert=False)
    g.M = l.M = T((x, y, 0), LECTERN['turn']) @ T(LECTERN['mid'], 0, 1, LECTERN['slope']) @ Matrix.Translation((0, LECTERN['back'], .0008))
    W, H = .288, .411
    open_book(g, Matrix.Identity(4), W, H, (.038, .050), (psalter('l'), (.004, .004, .996, .996)), (psalter('r'), (.004, .004, .996, .996)), 2, 22, 16, 4, leaves=l)
    # a red ribbon down the gutter and out over the tail
    a, b, t = LECTERN['lip']; a -= LECTERN['back'] - .004; b -= LECTERN['back'] + .004
    dn = V((0, -math.sin(math.radians(LECTERN['slope'])), -math.cos(math.radians(LECTERN['slope'])))); o = V((.055, b, t - .006))
    p = smooth([(.012, H * .505, .040), (.010, H * .3, .028), (.012, 0, .028), (.026, -H * .3, .046), (.040, -H * .46, .066), (.046, -H * .515, .056), (.050, a, t + .003), (.053, b, t + .001), o + dn * .03, o + dn * .085 + V((.006, 0, 0)), o + dn * .15 + V((.001, .004, 0))], 4)
    v = []
    for i, q in enumerate(p):
        d = (p[min(len(p) - 1, i + 1)] - p[max(0, i - 1)]).normalized(); s = V((1, .08 * math.sin(i * .5), 0)); s = (s - d * s.dot(d)).normalized() * .0065
        v += [q - s, q + s]
    n = len(p); f = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n - 1)]
    g.add(v, f, ribbon()); g.add([q + V((0, .0005, -.0005)) for q in v], [q[::-1] for q in f], ribbon())
    # the clasps' straps, thrown open over the edge of the desk
    for yy in (-.115, .125):
        g.tube(smooth([(-W - .008, yy, .006), (-W - .035, yy + .002, .017), (-W - .064, yy + .004, .015), (-W - .073, yy + .004, -.020), (-W - .070, yy - .004, -.060)], 4), .013, ribbon(), 4, squash=.16)
        g.box((-W - .0745, yy - .017, -.084), (-W - .0675, yy + .009, -.056), brass(), .001)
    g.done(); l.done()
    floor_pricket((x + .56, y + .16, 0))


# ---- the chained books ------------------------------------------------------------------------------------------------------------------------------------
def armillary(g, M, r=.115):
    m = brass()
    with g.at(M):
        g.lathe([(r * .62, 0), (r * .64, .006), (r * .5, .014), (r * .2, .026), (r * .11, .05), (r * .2, .066), (r * .1, .082), (r * .08, .13)], m, 18)
        c = .13 + r
        with g.at(Matrix.Translation((0, 0, c)) @ Matrix.Rotation(math.radians(23), 4, 'Y')):
            C = lambda R, M2, w: _ring(g, M2, R, w, m)
            C(r, Matrix.Rotation(math.pi / 2, 4, 'X'), .0045); C(r * .97, Matrix.Rotation(math.pi / 2, 4, 'Y'), .0036); C(r * .97, Matrix.Identity(4), .0060)
            C(r * .90, Matrix.Rotation(math.radians(23.5), 4, 'X'), .0095)
            for s in (-1, 1):
                C(r * .885, Matrix.Translation((0, 0, s * r * .40)), .0030); C(r * .40, Matrix.Translation((0, 0, s * r * .90)), .0026)
            g.tube([(0, 0, -r * 1.12), (0, 0, r * 1.12)], .0018, m, 5)
            g.lathe([(0, -.017), (.012, -.012), (.017, 0), (.012, .012), (0, .017)], gilt(), 10)
        _ring(g, Matrix.Translation((0, 0, c)), r * 1.10, .0085, m)
        for i in range(4):
            a = TAU * (i + .5) / 4
            g.tube(smooth([(0, 0, .115), (r * .7 * math.cos(a), r * .7 * math.sin(a), .13), (r * 1.09 * math.cos(a), r * 1.09 * math.sin(a), c)], 5), .0032, m, 5)


def _ring(g, M, R, w, m, n=22):
    with g.at(M):
        g.lathe([(R - .0016, -w / 2), (R + .0016, -w / 2), (R + .0016, w / 2), (R - .0016, w / 2), (R - .0016, -w / 2)], m, n)


def press():
    """Nine compartments, three to a shelf, filled from left to right as you face them (that is, along +Y)"""
    rnd = random.Random(12)
    q = PRESS; X, Y = q['at'][0] - q['y0'], q['at'][1]
    us = [-q['X'] + q['uw'] / 2 + (2 * q['X'] - q['uw']) * k / q['bays'] for k in range(q['bays'] + 1)]
    deep = q['y1'] - q['y0'] - .012
    other = {(0, 0): (.52, .94, 'flat'), (0, 2): (.05, .40, 'scrolls'), (1, 1): (.33, .68, 'armillary'), (1, 2): (.58, .98, 'flat'), (2, 0): (.03, .32, 'scrolls'), (2, 1): (.60, 1.0, 'flat')}
    count = 0
    for s, (z, zt) in enumerate(zip(q['tops'], q['clear'])):
        g = Geo('things_books', sharp=45); ch = Geo('things_bookchains'); w = worn_iron()
        for k in range(q['bays']):
            a, e = us[k] + q['uw'] / 2, us[k + 1] - q['uw'] / 2
            g.M = ch.M = T((X, Y + a, z + .0005), 90)  # x along the shelf, -y towards the room
            L, room = e - a, zt - z - .022
            rz, ry = -.0205, -.016                     # the rod
            spare = other.get((s, k))
            x, run, skin, fore = .006, 0, 0, False
            while x < L - .03:
                if spare and spare[0] - .035 < x < spare[1]:
                    x = spare[1] + .004
                    continue
                edge = spare[0] if spare and spare[0] >= x else L - .003
                if run <= 0:
                    run = rnd.choice([1, 1, 2, 3]); skin = rnd.randrange(12); fore = rnd.random() < .30
                run -= 1
                wd = rnd.uniform(.040, .085) if rnd.random() < .85 else rnd.uniform(.085, .105)
                h = min(room, rnd.uniform(.70, 1.02) * min(room, .42)); d = min(deep - .014, h * rnd.uniform(.68, .78))
                if x + wd > edge:
                    if edge - x > .040:
                        wd = edge - x - .001
                    else:
                        x = edge if spare and edge == spare[0] else L
                        continue
                lean = rnd.uniform(.08, .15) if edge - x - wd < .09 and edge - x - wd > .035 and x + wd + h * .16 < edge + .005 else 0
                back = rnd.uniform(.006, min(.045, deep - d))
                i = skin if rnd.random() < .5 else rnd.randrange(12)
                if lean:   # it has slid against its neighbour on the left
                    M = Matrix.Translation((x + h * math.sin(lean), back, 0)) @ Matrix.Rotation(-lean, 4, 'Y')
                else:
                    M = Matrix.Translation((x, back, 0)) @ Matrix.Rotation(rnd.uniform(-.02, .02), 4, 'Z')
                if fore:
                    M = M @ Matrix.Translation((wd, d, 0)) @ Matrix.Rotation(math.pi, 4, 'Z')
                book(g, M, i, wd, h, d, clasps=fore, rnd=rnd, fore=fore); count += 1
                if rnd.random() < (.46 if fore else .14):  # the chain, from the board's edge down to its ring on the rod
                    p = M @ (V((wd * .92, d + .001, h * .62)) if fore else V((.004, .0, h - .012)))
                    with ch.at(Matrix.Translation(p)):
                        ch.box((-.006, -.004, -.011), (.006, .004, .011), w, .0015, 'Y')
                    rx = min(max(x + wd / 2 + rnd.uniform(-.03, .03), .04), L - .04)
                    A, B = p + V((0, -.004, -.010)), V((rx, ry - .008, rz - .006))
                    mid = V(((A.x + B.x) / 2, min(ry - .022, A.y - .03), max(B.z + .02, (A.z + B.z) / 2 - rnd.uniform(.02, .07))))
                    links(ch, smooth([A, V((A.x, min(A.y - .015, ry - .014), A.z - (A.z - B.z) * .25)), mid, B + V((0, -.010, -.018)), B], 4), .040, .0024, w)
                    ch.tube([(rx, ry + .0125 * math.cos(TAU * t / 7), rz + .0125 * math.sin(TAU * t / 7)) for t in range(7)], .0022, w, 3, closed=True)
                x += wd * math.cos(lean) + h * math.sin(lean) + rnd.uniform(.001, .005)
            if not spare:
                continue
            a, b, what = spare; c = (a + b) / 2
            if what == 'flat':
                top = 0
                for n in range(4 if s == 0 else 3):
                    bw, bd = rnd.uniform(.055, .085), .285 - .018 * n
                    top = lying(g, (c, .165, top), 90 + rnd.uniform(-6, 6), rnd.choice([0, 3, 4, 7, 8, 9]), bw, bd * 1.32, bd, bosses=n == (3 if s == 0 else 2), rnd=rnd); count += 1
                scroll(g, T((c - .12, .13, top + .011), 20), .22, .016) if s < 2 and top + .05 < room else None
            elif what == 'scrolls':
                r = .025; n0 = int((b - a) / (2.06 * r))
                for row in range(3):
                    for n in range(n0 - row):
                        scroll(g, T((a + r + row * r * 1.03 + n * r * 2.06, .020 + rnd.uniform(-.012, .02), row * r * 1.70), 90 + rnd.uniform(-2, 2)), .29, r * rnd.uniform(.78, 1.0), tie=rnd.random() < .5, n=9, both=False)
            else:
                armillary(g, T((c, .155, 0), 20), .098)
        g.done(); ch.done()
    print('@ books', count)


def links(g, pts, l, r, mat):
    """A light chain: flat little links, turned one across the next"""
    L = [0]
    for p, q in zip(pts, pts[1:]):
        L.append(L[-1] + (q - p).length)
    n = max(2, round(L[-1] / (l - 2 * r)))

    def at(s):
        i = 0
        while i < len(pts) - 2 and L[i + 1] < s:
            i += 1
        return pts[i].lerp(pts[i + 1], (s - L[i]) / max(1e-6, L[i + 1] - L[i]))
    for i in range(n):
        a, b = at(L[-1] * i / n), at(L[-1] * (i + 1) / n)
        with g.at(aim((a + b) / 2, b - a, (i % 2) * math.pi / 2 + .5)):
            w = l * .24
            g.tube([(-w, 0, -l * .30), (w * .2, 0, -l * .5), (w, 0, l * .30), (-w * .2, 0, l * .5)], r, mat, 3, closed=True)


# ---- by the hearth ----------------------------------------------------------------------------------------------------------------------------------------------
def andiron(x, y, s):
    g = Geo('things_andiron')
    m, w = iron(), worn_iron()
    with g.at(T((x, y, HEARTH + .002), 0, 1.15)):
        for a in (-1, 1):
            g.tube(smooth([(a * .008, 0, .24), (a * .045, -.004, .19), (a * .095, -.006, .11), (a * .110, -.010, .035), (a * .135, -.016, .008), (a * .158, -.020, .016), (a * .156, -.020, .036)], 3), lambda t: .0155 - .005 * t, m, 6, squash=.85)
            g.tube(spiral((a * .042, -.004, .125), .032, .007, math.pi / 2, a * 1.3, 13), .0052, m, 5)
        g.box((-.030, -.014, .205), (.030, .014, .262), m, .005)
        twisted(g, [(0, 0, .25), (0, 0, .66)], .027, 4.5, m)
        g.lathe([(.016, .400), (.030, .410), (.036, .428), (.030, .446), (.016, .456)], w, 14)
        g.lathe([(.016, .640), (.034, .650), (.040, .668), (.030, .684), (.018, .692)], w, 14)
        for i in range(8):  # the cup, where a bowl of something could be kept warm
            with g.at(Matrix.Rotation(TAU * i / 8, 4, 'Z')):
                g.tube(smooth([(.012, 0, .688), (.038, 0, .700), (.064, 0, .738), (.070, 0, .790), (.078, 0, .812), (.090, 0, .810)], 3), lambda t: .0068 - .002 * t, m, 5, squash=.65)
        for r, z in ((.0665, .748), (.0725, .795)):
            g.tube([(r * math.cos(TAU * i / 22), r * math.sin(TAU * i / 22), z) for i in range(20)], .0052, m, 4, closed=True)
        for z in (.34, .54):  # hooks for the spit
            g.tube(smooth([(0, -.012, z), (0, -.050, z - .010), (0, -.066, z + .012), (0, -.060, z + .034)], 3), .0066, m, 6)
        g.tube(smooth([(0, .010, .215), (0, .10, .200), (0, .34, .165), (0, .50, .150), (0, .515, .10), (0, .520, .0)], 3), .0135, m, 5)
    g.done()


def cauldron(x, y):
    g = Geo('things_cauldron')
    m, w = iron(), worn_iron()
    with g.at(T((x, y, HEARTH + .0045), 25)):
        for i in range(3):
            with g.at(Matrix.Rotation(TAU * i / 3, 4, 'Z')):
                g.tube(smooth([(.128, 0, .148), (.140, 0, .10), (.150, 0, .012), (.172, 0, .006), (.178, 0, .022)], 3), lambda t: .010 - .003 * t, m, 6)
                g.tube([(.128, 0, .146), (.03, 0, .146)], .007, m, 4)
        g.tube([(.130 * math.cos(TAU * i / 26), .130 * math.sin(TAU * i / 26), .150) for i in range(26)], .0085, m, 6, closed=True)
        z = .165
        g.lathe([(0, z), (.055, z + .003), (.105, z + .022), (.142, z + .065), (.152, z + .110), (.143, z + .155), (.122, z + .188), (.116, z + .200), (.132, z + .216), (.137, z + .222), (.130, z + .224), (.110, z + .202), (.113, z + .186), (.120, z + .150), (0, z + .148)], m, 24)
        g.lathe([(.119, z + .165), (.05, z + .167), (0, z + .1665)], tk.pitch(), 16)
        for zz in (z + .085, z + .135):
            r = .1485 if zz < z + .1 else .1495
            g.tube([(r * math.cos(TAU * i / 30), r * math.sin(TAU * i / 30), zz) for i in range(30)], .0035, m, 4, closed=True)
        for s in (-1, 1):
            g.tube([(s * (.128 + .018 * math.sin(math.pi * i / 8)), 0, z + .168 + .044 * i / 8) for i in range(9)], .0055, m, 5)
        ca, sa = math.cos(math.radians(62)), math.sin(math.radians(62))  # the bail has fallen to one side
        g.tube([(.146 * math.cos(math.pi * i / 18), -.150 * math.sin(math.pi * i / 18) * sa, z + .200 + .150 * math.sin(math.pi * i / 18) * ca) for i in range(19)], .0055, w, 6)
        # a ladle left in it
        g.tube(smooth([(.03, .02, z + .16), (.07, .05, z + .25), (.12, .10, z + .40), (.125, .105, z + .425), (.115, .098, z + .435)], 3), .0055, w, 6)
    g.done()


def kettle(x, y):
    g = Geo('things_kettle')
    m = copper()
    with g.at(T((x, y, HEARTH), 205)):
        g.lathe([(0, 0), (.088, 0), (.100, .006), (.112, .040), (.110, .085), (.088, .122), (.060, .138), (.055, .146), (.062, .150), (.058, .156), (.030, .170), (.012, .176), (.009, .184), (.015, .192), (.011, .202), (0, .205)], m, 28)
        g.tube(smooth([(.094, 0, .050), (.135, 0, .066), (.150, 0, .108), (.172, 0, .142), (.190, 0, .146)], 4), lambda t: .021 - .0115 * t, m, 10)
        for s in (-1, 1):
            g.box((s * .070 - .008, -.012, .118), (s * .070 + .008, .012, .142), brass(), .003)
        g.tube(smooth([(-.070, 0, .135), (-.082, 0, .20), (-.050, 0, .255), (0, 0, .272), (.050, 0, .255), (.082, 0, .20), (.070, 0, .135)], 4), .0065, iron(), 7)
        g.tube(smooth([(-.034, 0, .264), (0, 0, .273), (.034, 0, .264)], 4), .0115, palette.oak_carved(), 8)
    g.done()


def irons(x, y):
    """Poker, tongs' long cousin the fork, and a shovel on a stand"""
    g = Geo('things_firetools')
    m, w = iron(), worn_iron()
    with g.at(T((x, y, HEARTH), 10)):
        for i in range(3):
            with g.at(Matrix.Rotation(TAU * i / 3 + .5, 4, 'Z')):
                g.tube(smooth([(.008, 0, .10), (.05, 0, .07), (.10, 0, .012), (.118, 0, .010), (.120, 0, .024)], 3), lambda t: .009 - .003 * t, m, 5)
        twisted(g, [(0, 0, .07), (0, 0, .80)], .015, 7, m)
        fleur(g, T((0, 0, .80)), .11, m)
        for i in range(4):
            a = TAU * i / 4 + .3
            with g.at(Matrix.Rotation(a, 4, 'Z')):
                g.tube(smooth([(0, 0, .74), (.050, 0, .725), (.074, 0, .735), (.078, 0, .755)], 3), .0050, m, 5)
                if i == 3:
                    continue
                top = .905
                with g.at(Matrix.Translation((.066, 0, 0))):
                    g.tube([(0, 0, .12 if i else .06), (0, 0, .52), (0, 0, top - .07)], .0052, m, 6)
                    twisted(g, [(0, 0, top - .16), (0, 0, top - .02)], .012, 2.5, w)
                    g.tube([(0, .017 * math.cos(TAU * q / 12), top - .004 + .017 * math.sin(TAU * q / 12)) for q in range(12)], .0036, w, 5, closed=True)
                    g.tube([(-.006, -.012, .742), (-.006, .012, .742)], .004, m, 4)
                    if i == 0:
                        g.tube(smooth([(0, 0, .20), (.004, 0, .16), (.030, 0, .165), (.036, 0, .185)], 3), .0050, m, 5)
                    elif i == 1:
                        with g.at(Matrix.Rotation(-math.pi / 2, 4, 'Z')):
                            g.slab([(-.040, .035), (.040, .035), (.046, .130), (.012, .150), (-.012, .150), (-.046, .130)], -.003, .003, m); g.slab([(.040, .035), (-.040, .035), (-.046, .130), (-.012, .150), (.012, .150), (.046, .130)], .003, -.003, m)
                    else:
                        for s in (-1, 1):
                            g.tube(smooth([(0, 0, .16), (0, s * .022, .14), (0, s * .024, .10), (0, s * .020, .045)], 3), lambda t: .0052 - .003 * t, m, 5)
    g.done()


def firewood():
    """Right of the hearth: riven oak stacked against the wall, and a basket of kindling-sized pieces"""
    rnd = random.Random(8)
    g = Geo('things_logs')
    lo, hi, y, lying_ = 1.76, 2.66, 5.86, []   # each log is dropped where the pile is lowest
    for i in range(24):
        kind = rnd.choice([0, 0, 1, 1, 2]) if i > 4 else 0
        q = rnd.uniform(.058, .076) * (1, 1.18, 1.42)[kind]
        rad, cz = q * (.97, .74, .62)[kind], q * (.95, .52, .58)[kind]   # the round it packs as, and how high its middle lies
        best = None
        for k in range(40):
            x = lo + rad + (hi - lo - 2 * rad) * k / 39
            z = HEARTH + cz
            for X, Z, r in lying_:
                if abs(x - X) < r + rad:
                    z = max(z, Z + math.sqrt((r + rad) ** 2 - (x - X) ** 2) * .93)
            if best is None or z < best[0] - .002:
                best = (z, x)
        z, x = best
        lying_.append((x, z, rad))
        M = T((x, y + rnd.uniform(-.035, .035), z), rnd.uniform(-3, 3)) @ Matrix.Rotation(rnd.uniform(-.25, .25) + (math.pi if kind and i % 3 == 0 and z > .2 else 0), 4, 'Y') @ Matrix.Translation((0, 0, -cz))
        log(g, M, rnd.uniform(.44, .52), q, kind, rnd)
    g.done()
    bx, by = 2.18, 5.20
    g = Geo('things_basket'); basket(g, T((bx, by, HEARTH), 20), .235, .19, .19, 3); g.done()
    g = Geo('things_logs')
    for i, (a, b, t, tl) in enumerate(KINDLING):
        M = T((bx + a, by + b, HEARTH + .05), t) @ Matrix.Rotation(math.radians(tl), 4, 'X')
        log(g, M @ Matrix.Translation((0, .175, 0)), .42, .052 * (1.3 if i % 2 else 1), (i % 2) * 2, rnd)
    g.done()


KINDLING = ((-.07, -.03, 0, 68), (.06, .02, 30, 72), (0, .07, 100, 74), (.03, -.09, 200, 70), (-.05, .05, 260, 76))


def heather(g, M, h, spread, n, seed):
    """Dried lavender and heather standing in something"""
    rnd = random.Random(seed)
    hc, sc, gc = fcell('heather'), fcell('stem'), fcell('green')
    with g.at(M):
        for i in range(n):
            a, q = rnd.uniform(0, TAU), rnd.random() ** .6
            l = h * rnd.uniform(.72, 1.08)
            e = V((math.cos(a) * q * spread, math.sin(a) * q * spread, l * (1 - .28 * q)))
            p = smooth([(math.cos(a) * q * .012, math.sin(a) * q * .012, 0), (e.x * .42, e.y * .42, e.z * .62), e], 2)
            b = len(g.uv)
            g.tube(p, .0010, food(), 3, ends=False)
            g.uv[b:] = [inside(sc, .3 + .1 * (k % 3), .4) for k in range(len(g.uv) - b)]
            d = (p[-1] - p[-2]).normalized(); hl = rnd.uniform(.030, .060)
            with g.at(aim(p[-1] - d * hl * .3, d, a)):
                u = rnd.uniform(0, .5)
                pr = [(0, 0)] + [(w * rnd.uniform(.8, 1.2), hl * t) for w, t in ((.0044, .10), (.0026, .24), (.0053, .40), (.0028, .55), (.0044, .74))] + [(0, hl)]
                g.lathe(pr, food(), 5, cell=(*inside(hc, u, u), *inside(hc, u + .5, u + .5)), a0=a)
            if i % 3 == 0:
                k = len(p) // 2
                g.leaf([p[k], p[k].lerp(p[k + 1], .7) + V((math.cos(a + 1) * .010, math.sin(a + 1) * .010, .008)), p[k + 1] + V((math.cos(a + 1) * .024, math.sin(a + 1) * .024, .012))], .0028, (math.cos(a), math.sin(a), .5), food(), cell=(*inside(gc, .2, .2), *inside(gc, .6, .6)))


def vase(at):
    g = Geo('things_vase'); s = 1.05
    st = palette.dressed()
    with g.at(T(at, 30, s)):
        g.lathe([(0, 0), (.046, 0), (.050, .005), (.049, .014), (.042, .020), (.050, .045), (.062, .085), (.068, .112), (.069, .120), (.060, .121), (.056, .110), (.048, .080), (0, .070)], st, 22)
        for i in range(4):
            with g.at(Matrix.Rotation(TAU * i / 4, 4, 'Z')):
                g.box((.058, -.010, .088), (.080, .010, .117), st, .003, 'x')
        heather(g, T((0, 0, .072)), .27, .105, 31, 4)
    g.done()


def corner():
    """A cask and a basket in the corner beyond the hearth"""
    x, y = 4.74, 5.76
    g = Geo('things_barrel')
    R, H, n = .27, .82, 22
    b = lambda t: R * (.80 + .20 * math.sin(math.pi * t) ** .9)
    ts = [0, .06, .16, .30, .5, .70, .84, .94, 1]
    v, f = [], []
    rnd = random.Random(2); off = [rnd.uniform(-.0022, .0022) for _ in range(n)]; tt = [0] * n
    with g.at(T((x, y, HEARTH), 8)):
        for i in range(n):  # staves
            base = len(v)
            for t in ts:
                for q, d in ((.03, -.0035), (.12, .0), (.88, .0), (.97, -.0035)):
                    a = TAU * (i + q) / n
                    r = b(t) + off[i] + d
                    v.append((r * math.cos(a), r * math.sin(a), H * t + tt[i] * (t == 1)))
            for j in range(len(ts) - 1):
                f += [(base + j * 4 + k, base + j * 4 + k + 1, base + j * 4 + k + 5, base + j * 4 + k + 4) for k in range(3)]
                nx = ((i + 1) % n) * len(ts) * 4
                f.append((base + j * 4 + 3, nx + j * 4, nx + j * 4 + 4, base + j * 4 + 7))
        g.add(v, f, palette.oak())
        r = b(1)
        g.lathe([(r + .0010, H - .004), (r - .002, H + .0012), (r - .022, H - .001), (r - .024, H - .040), (0, H - .0405)], palette.oak(), n * 2)
        for i in range(6):  # the head's boards
            a, c = -1 + 2 * i / 6, -1 + 2 * (i + 1) / 6
            q = r - .024
            w = [(q * p, -q * math.sqrt(max(0, 1 - p * p))) for p in (a, (a + c) / 2, c)] + [(q * p, q * math.sqrt(max(0, 1 - p * p))) for p in (c, (a + c) / 2, a)]
            g.add([(X, Y, H - .038 - .0008 * (i % 2)) for X, Y in w], [tuple(range(6))], palette.oak(), flat=True)
        o = g.done(); o['lm'] = 'vert'
        g = Geo('things_hoops')
        g.M = T((x, y, HEARTH), 8)
        for t0, t1 in ((.012, .062), (.17, .215), (.33, .37), (.63, .67), (.785, .83), (.938, .988)):
            g.lathe([(b(t0) - .002, H * t0), (b(t0) + .0045, H * t0 + .001), (b(t1) + .0045, H * t1 - .001), (b(t1) - .002, H * t1)], iron(), 30)
            tm = (t0 + t1) / 2; a = 4 + t0 * 9
            for q in (0, .05):
                rivet(g, ((b(tm) + .004) * math.cos(a + q), (b(tm) + .004) * math.sin(a + q), H * tm), (math.cos(a + q), math.sin(a + q), 0), .008, worn_iron())
        z = H - .036
        pricket((0, 0, z), .10, .001, brass(), g=g) if False else None
    g.done()
    g = Geo('things_basket'); basket(g, T((4.20, 5.84, HEARTH), 130), .20, .155, .15, 5, 7); g.done()
    g = Geo('things_mending')  # a length of blue wool and a clean cloth, waiting to be hemmed
    with g.at(T((4.22, 5.86, HEARTH + .055), 40)):
        napkin(g, T((0, .01, 0), 8), .30, .22, 11, 12, .085, palette.blue_wool())
        napkin(g, T((.055, -.03, .045), 50), .17, .15, 3, 9, .055)
    g.done()


def high_seat():
    x, y, z = SIDE_TABLE
    z += .0005
    pricket((x + .06, y - .09, z), .16, .13, brass(), seed=5)
    g = Geo('things_highseat')
    goblet(g, T((x - .075, y + .045, z)), gilt(), .165, .042, .6)
    lying(g, (x + .055, y + .085, z), 165, 4, .040, .165, .120, rnd=random.Random(1))
    g.done()


def lights():
    for i, (x, y) in enumerate(CHANDELIERS):
        chandelier(x, y, i + 1)
    for i, t in enumerate(TORCHES):
        torch(*t, i + 1)
    for i, c in enumerate(CANDELABRA):
        candelabrum(*c, i + 1)
    for i, c in enumerate(LANTERNS):
        lantern(*c, i + 1)


def hearth():
    for s in (-1, 1):
        andiron(s * .74, 5.36, s)
    cauldron(-1.96, 5.12)
    kettle(-2.36, 5.02)
    irons(-2.30, 5.78)
    firewood()


def build():
    lights()
    hearth()
    chest()
    table()
    lectern()
    press()
    high_seat()
    corner()


# ---- pictures to judge by ----------------------------------------------------------------------------------------------------------------------------------------
VIEWS = dict(  # what to build, eye, target, field of view
    chandelier=(lambda: chandelier(*CHANDELIERS[0], 1), (2.3, 2.7, 1.2), (.45, 1.9, 3.35), 52),
    chandelier_near=(lambda: chandelier(*CHANDELIERS[0], 1), (1.35, 1.2, 2.75), (.45, 1.9, 3.15), 50),
    torch=(lambda: torch(*TORCHES[3], 4), (1.2, 4.7, 1.55), (1.84, 6.2, 1.85), 34),
    candelabrum=(lambda: candelabrum(*CANDELABRA[0], 1), (-.55, -.75, 1.25), (-1.5, .55, .85), 62),
    candelabrum_near=(lambda: candelabrum(*CANDELABRA[0], 1), (-.95, -.15, 1.45), (-1.5, .55, 1.25), 46),
    chest=(chest, (1.55, 1.55, 1.18), (.48, 1.75, .52), 52),
    chest_west=(chest, (-.75, 1.75, 1.18), (.5, 1.78, .52), 50),
    table=(table, (2.45, -2.4, 1.22), (1.45, -2.45, .80), 78),
    table_near=(table, (2.05, -2.05, 1.20), (1.42, -2.60, .80), 56),
    table_map=(table, (2.15, -1.25, 1.35), (1.45, -1.30, .78), 60),
    table_end=(table, (1.8, -4.4, 1.35), (1.45, -3.1, .80), 58),
    lectern=(lectern, (-1.9, -2.02, 1.66), (-1.9, -1.40, 1.15), 58),
    lectern_side=(lectern, (-1.1, -1.95, 1.50), (-1.95, -1.35, 1.12), 50),
    press=(press, (-2.5, -.2, 1.35), (-4.9, -.2, 1.02), 74),
    press_near=(press, (-3.5, .55, 1.45), (-4.8, .25, 1.25), 50),
    hearth=(hearth, (.4, 3.0, 1.0), (.1, 5.6, .45), 80),
    hearth_left=(hearth, (-1.7, 3.7, .95), (-2.1, 5.4, .35), 50),
    hearth_right=(hearth, (1.6, 3.7, .95), (2.15, 5.5, .28), 50),
    corner=(corner, (3.6, 4.2, 1.2), (4.55, 5.8, .40), 50),
    high=(high_seat, (3.75, -5.6, 1.35), (4.45, -6.0, .90), 40),
    lantern=(lambda: lantern(*LANTERNS[0], 1), (3.7, 1.5, 1.45), (4.85, 1.93, 1.80), 36))


ROOM = dict(chest=('chest', 'settle'), table=('table', 'bench_right', 'bench_left'), lectern=('lectern',), press=('press',), high=('sidetable',), candelabrum=('settle',))


def stage(name):
    """Stand-ins for the others' pieces, and enough light"""
    st = m3.tile('stage_stone', 'plastered_wall_04', 1.2, tint=(.40, .34, .27), sat=.6, rough=.15)
    ok = palette.oak()
    B = lambda n, lo, hi, m, b=.006: kit.box('stage_' + n, lo, hi, m, b)
    B('floor', (-5.3, -6.7, -.05), (6.2, 6.3, 0), m3.tile('stage_floor', 'large_grey_tiles', 1.6, tint=(.34, .29, .23), sat=.5), 0)
    B('left', (-5.3, -6.7, 0), (-5.2, 6.3, 6), st, 0); B('front1', (-5.3, 6.2, 0), (-1.1, 6.3, 6), st, 0); B('front2', (1.1, 6.2, 0), (5.3, 6.3, 6), st, 0); B('front3', (-1.1, 6.2, 1.55), (1.1, 6.3, 6), st, 0)
    B('back', (-5.3, -6.7, 0), (5.3, -6.6, 6), st, 0); B('roof', (-5.3, -6.7, 6.2), (6.3, 6.3, 6.3), st, 0)
    B('right', (6.15, -6.7, 0), (6.25, 6.3, 6), st, 0); B('seat', (5.2, -6.7, 0), (6.2, 6.3, .55), st, 0)
    B('fireback', (-1.1, 6.9, 0), (1.1, 7.0, 2), st, 0)
    for s in (-1, 1):
        B('jamb', (min(s * 1.12, s * 1.55), 5.5, 0), (max(s * 1.12, s * 1.55), 6.2, 1.6), st)
    B('shaft', (4.98, 1.71, 0), (5.2, 2.15, 6), st)
    if '-room' in sys.argv:
        import furniture
        furniture.build([k for k in ('chest', 'table', 'lectern', 'press', 'sidetable', 'bench_right', 'bench_left', 'settle') if k in ROOM.get(name.split('_')[0], ())])
    else:
        x, y, z = CHEST; B('chest', (x - .275, y - .57, 0), (x + .275, y + .57, z), ok)
        x, y, z = TABLE; B('table', (x - .475, y - 1.6, z - .06), (x + .475, y + 1.6, z), ok)
        x, y, z = SIDE_TABLE; B('side', (x - .2, y - .2, 0), (x + .2, y + .2, z), ok)
    m3.lamp((0, 5.95, .40), 170, (1, .42, .13), .22)
    if name[:4] in ('hear', 'corn', 'wind', 'high'):
        m3.lamp((1.2, 2.4, 2.6), 120, (1, .55, .26), .5); m3.lamp((3.4, -3.4, 2.6), 90, (1, .55, .26), .5)
    if not name.startswith('chandelier'):
        for x, y in CHANDELIERS:
            m3.lamp((x, y, 3.1), 34, (1, .50, .20), .4)
    if not name.startswith('press'):
        pass
    else:
        m3.lamp((-4.70, 1.93, 2.2), 30, (1, .44, .14), .06); m3.lamp((-4.70, -2.33, 2.2), 30, (1, .44, .14), .06)


if __name__ == '__main__':
    out = '/home/user/castle/out/things'
    os.makedirs(out, exist_ok=True)
    args = [a for a in sys.argv[1:] if a[0] != '-']
    if args == ['count']:
        import collections
        m3.start(); build()
        c = collections.Counter()
        for o in bpy.data.objects:
            if o.type == 'MESH':
                c[o.name.split('.')[0]] += sum(len(p.vertices) - 2 for p in o.data.polygons)
        print('@ triangles', sum(c.values()), 'candles', len([f for f in m3.FLAMES if not f.get('torch')]), 'torches', len([f for f in m3.FLAMES if f.get('torch')]), 'objects', len(bpy.data.objects))
        for q in c.most_common(): print('@', *q)
        print('@ pictures', len(s := sorted({d['a'] for d in m3.MATS.values() if d['a']})), s)
        sys.exit()
    for n in args or list(VIEWS):
        fn, eye, to, fov = VIEWS[n]
        m3.start(); fn(); print('@', n, m3.tris()[0], flush=True); stage(n)
        if '-back' in sys.argv:  # faces that are turned the wrong way come out magenta
            for m in bpy.data.materials:
                if m.use_nodes and 'Principled BSDF' in m.node_tree.nodes:
                    nt = m.node_tree; o = next(q for q in nt.nodes if q.type == 'OUTPUT_MATERIAL'); mx = nt.nodes.new('ShaderNodeMixShader'); e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (1, 0, 1, 1)
                    nt.links.new(nt.nodes.new('ShaderNodeNewGeometry').outputs['Backfacing'], mx.inputs[0]); nt.links.new(nt.nodes['Principled BSDF'].outputs[0], mx.inputs[1]); nt.links.new(e.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o.inputs[0])
        m3.look(f'{out}/{n}{"_back" if "-back" in sys.argv else ""}.jpg', eye, to, fov, (720, 900) if n in ('chandelier', 'torch', 'candelabrum') else (720, 480) if '-q' in sys.argv else (960, 640), 12 if '-back' in sys.argv else 16 if '-q' in sys.argv else 30, exposure=1.7)
