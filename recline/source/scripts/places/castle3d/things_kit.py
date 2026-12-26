"""Shapes that the castle's small things are made of: forged bars, chains, candles, books, bread. All of it goes into curios_geo.Geo."""
import math
import random

import place  # noqa: F401
import m3
import palette
from curios_geo import Geo, T, aim, hang, smooth, spiral  # noqa: F401
from mathutils import Matrix, Vector
from things_art import BANDS, BOARDS, FOOD, OUT, PAPER

V, TAU = Vector, math.tau
METAL = f'{OUT}/metal'


# ---- surfaces: every hammered metal shares one picture ---------------------------------------------------------------------------
def iron(): return m3.tile('things_iron', METAL, .22, tint=(.060, .055, .051), metal=.85, rough=.02)
def worn_iron(): return m3.tile('things_worn_iron', METAL, .16, tint=(.15, .135, .12), metal=.95, rough=-.06)
def pewter(): return m3.tile('things_pewter', METAL, .42, tint=(.42, .40, .365), metal=1.0, rough=-.08)
def cast(): return m3.solid('things_cast', (.36, .345, .315), .33, 1.0)
def copper(): return m3.tile('things_copper', METAL, .26, tint=(.52, .20, .085), metal=1.0, rough=-.10)
def brass(): return palette.brass()
def gilt(): return m3.solid('things_gilt', (.74, .52, .21), .27, 1.0)
def cloth(): return m3.solid('things_cloth', (.50, .435, .34), .92, sheen=.25)
def food(): return m3.image('things_food', f'{OUT}/food/diff.png', nor=f'{OUT}/food/nor.png', r=f'{OUT}/food/rough.png')
def papers(): return m3.image('things_papers', f'{OUT}/papers/diff.png', nor=f'{OUT}/papers/nor.png', rough=.78)
def skins(): return m3.image('things_books', f'{OUT}/books/diff.png', nor=f'{OUT}/books/nor.png', arm=f'{OUT}/books/arm.png', rough=0)
def psalter(s): return m3.image('things_psalter_' + s, f'{OUT}/psalter_{s}/diff.png', nor=f'{OUT}/psalter_{s}/nor.png', arm=f'{OUT}/psalter_{s}/arm.png', rough=0)
def bark(): return m3.tile('things_bark', 'jolcham_oak_bark_01', .42, tint=(.62, .50, .40), sat=.75, bump=1.3)
def wicker(): return m3.tile('things_wicker', 'oak_h', 1.0, tint=(.36, .235, .125), sat=.75, rough=.12, bump=.8)
def wine(): return m3.solid('things_wine', (.055, .004, .008), .08)
def ribbon(): return m3.solid('things_ribbon', (.36, .018, .016), .5, sheen=.3)
def seal(): return m3.solid('things_seal', (.30, .018, .012), .34, coat=.3)
def cord(): return m3.solid('things_cord', (.22, .145, .075), .9)
def pitch(): return m3.solid('things_pitch', (.020, .014, .010), .55)
def ember(): return m3.solid('things_ember', (1.0, .20, .025), .9, emit=3.0)
def bone(): return m3.solid('things_bone', (.58, .47, .31), .38, coat=.2)
def ebony(): return m3.solid('things_ebony', (.030, .019, .013), .35, coat=.3)
def ink(): return m3.solid('things_ink', (.006, .006, .010), .12)
def feather(): return m3.solid('things_feather', (.62, .58, .50), .8)
def wick(): return m3.solid('wick', (.02, .015, .012), .9)


def cell(box, m=1.5):
    x0, y0, x1, y1 = box
    return (x0 + m) / 1024, 1 - (y1 - m) / 1024, (x1 - m) / 1024, 1 - (y0 + m) / 1024


def fcell(n): return cell(FOOD[n], 3)
def pcell(n): return cell(PAPER[n], 2)


def inside(c, u, v): return c[0] + (c[2] - c[0]) * u, c[1] + (c[3] - c[1]) * v


# ---- the smith's work ---------------------------------------------------------------------------------------------------------------
def twisted(g, pts, w, turns, mat, taper=None, step=4.5):
    """A square bar along pts, twisted hot; its ends stay straight."""
    pts = [V(p) for p in pts]
    L = [0]
    for a, b in zip(pts, pts[1:]):
        L.append(L[-1] + (b - a).length)
    n = max(4, int(turns * step) + 4)

    def at(s):
        i = 0
        while i < len(pts) - 2 and L[i + 1] < s:
            i += 1
        return pts[i].lerp(pts[i + 1], (s - L[i]) / max(1e-6, L[i + 1] - L[i]))
    q = [at(L[-1] * i / n) for i in range(n + 1)]
    v, f = [], []
    x = None
    for i, p in enumerate(q):
        t = i / n
        d = (q[min(n, i + 1)] - q[max(0, i - 1)]).normalized()
        x = d.orthogonal().normalized() if x is None else (x - d * x.dot(d)).normalized()
        y = d.cross(x)
        a = TAU * turns * min(1, max(0, (t - .08) / .84))
        k = w * .7071 * (taper(t) if taper else 1)
        v += [p + (x * math.cos(a + math.pi / 4 + j * math.pi / 2) + y * math.sin(a + math.pi / 4 + j * math.pi / 2)) * k for j in range(4)]
    f = [(i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j) for i in range(n) for j in range(4)]
    f += [(3, 2, 1, 0), tuple(n * 4 + j for j in range(4))]
    g.add(v, f, mat, crease=50)


def bar(g, pts, w, h, mat, n=4, k=4):
    """A flat forged strap along a smooth line."""
    g.tube(smooth(pts, k) if k else pts, w / 2 * 1.2, mat, n, squash=h / w)


def fleur(g, M, s, mat, barbs=True):
    """A forged fleur standing on local z = 0, about s high, flat in x and z."""
    with g.at(M @ Matrix.Diagonal((s, s, s, 1))):
        g.lathe([(0, -.02), (.05, 0), (.045, .27), (.15, .62), (.09, .82), (0, 1.0)], mat, 6, squash=.5)
        for a in (-1, 1):
            g.tube(smooth([(a * .03, 0, .24), (a * .13, 0, .42), (a * .27, 0, .60), (a * .40, 0, .56), (a * .40, 0, .40)], 2), lambda t: .035 + .055 * math.sin(math.pi * min(1, t * .9 + .1)) ** 1.5, mat, 4, squash=.6)
            if barbs:
                g.tube([(a * .04, 0, .20), (a * .15, 0, .09), (a * .22, 0, .16)], lambda t: .04 - .018 * t, mat, 3, squash=.7)
        g.lathe([(.02, .18), (.19, .188), (.19, .247), (.02, .255)], mat, 4, a0=math.pi / 4, squash=.55, flat=True)


def rivet(g, p, d, r, mat): 
    with g.at(aim(p, d)):
        g.lathe([(r, -.001), (r * .8, r * .55), (0, r * .85)], mat, 6)


def chain(g, a, b, l, r, mat, wide=.55, seg=(8, 4), sag=0, roll=0):
    """Links from a to b; l = one link's length outside, r = the wire."""
    pitch = l - 2.2 * r
    pts = hang(a, b, sag, 40) if sag else [V(a), V(b)]
    L = [0]
    for p, q in zip(pts, pts[1:]):
        L.append(L[-1] + (q - p).length)
    n = max(1, round(L[-1] / pitch))

    def at(s):
        s = min(max(s, 0), L[-1]); i = 0
        while i < len(pts) - 2 and L[i + 1] < s:
            i += 1
        return pts[i].lerp(pts[i + 1], (s - L[i]) / max(1e-6, L[i + 1] - L[i]))
    for i in range(n):
        c = at(L[-1] * (i + .5) / n)
        d = at(L[-1] * (i + 1) / n) - at(L[-1] * i / n)
        with g.at(aim(c, d, roll + (i % 2) * math.pi / 2 + .12 * math.sin(i * 1.7))):
            e = []
            m, n_ = seg
            for k in range(m):
                t = TAU * (k + .5) / m
                x, z = math.cos(t), math.sin(t)
                e.append(((abs(x) ** .8) * math.copysign(1, x) * (l * wide / 2 - r), 0, (abs(z) ** .8) * math.copysign(1, z) * (l / 2 - r)))
            g.tube(e, r, mat, n_, closed=True)


# ---- beeswax ---------------------------------------------------------------------------------------------------------------------------
def candle(g, p, h, r=.012, power=2.6, lit=True, runs=None, n=10):
    m = palette.wax()
    at = g.M @ V(p)
    rnd = random.Random(repr([round(q, 3) for q in at]))
    a0 = rnd.uniform(0, 6)
    # the rim has burnt lower on one side; a shallow pool inside it
    low = rnd.uniform(.12, .35) * r * 2
    prof = [(r * 1.04, 0), (r * .99, h - r * .7), (r * .93, h), (r * .66, h - r * .30), (0, h - r * .42)]
    b = len(g.v)
    g.lathe(prof, m, n, at=p, a0=a0)
    for i in range(b, len(g.v)):
        q = g.v[i]
        t = (q - at)
        if t.z > h - r * .8 and math.hypot(t.x, t.y) > r * .5:
            g.v[i] = q - V((0, 0, low * max(0, math.cos(math.atan2(t.y, t.x) - a0))))
    k = rnd.randrange(2, 5) if runs is None else runs
    for i in range(k):
        a = a0 + rnd.gauss(0, .9) if i else a0
        z = h * rnd.uniform(.05, .6) if i % 2 else h * rnd.uniform(-.02, .3)
        q = V(p) + V((math.cos(a) * r * .95, math.sin(a) * r * .95, 0)); w = r * rnd.uniform(.16, .30)
        g.lathe([(0, z - w), (w * 1.35, z), (w * .9, z + w * 2.5), (w * .55, h - r * .5), (0, h - r * .35)], m, 4, at=q)
    if h < r * 5 or rnd.random() < .35:  # what ran down has set round the foot
        g.lathe([(r * 2.0, 0), (r * 1.7, r * .22), (r * 1.1, r * .42), (r * .9, r * 1.0)], m, 9, at=p, a0=a0, flute=.12)
    g.lathe([(.0011, h - r * .5), (.0009, h + .006), (0, h + .008)], wick(), 3, at=p)
    if lit:
        m3.candle(g.M @ V((p[0], p[1], p[2] + h + .003)), power, 1.0)


def pan(g, p, r, mat, n=14, drips=0, rnd=random, far=False):
    """A forged drip pan with a socket; returns where the candle stands."""
    if far:
        g.lathe([(0, -.012), (.010, -.0115), (r * .62, -.004), (r, .013), (r * .93, .012), (.017, .001), (.0165, .024), (0, .022)], mat, n, at=p, flute=.018)
    else:
        g.lathe([(0, -.012), (.012, -.010), (r * .62, -.004), (r * .97, .010), (r, .014), (r * .95, .013), (r * .58, .002), (.016, .001), (.0155, .020), (.018, .024), (.0135, .024), (0, .012)], mat, n, at=p, flute=.018)
    for _ in range(drips):
        a = rnd.uniform(0, TAU); l = rnd.uniform(.008, .034)
        d = V((math.cos(a), math.sin(a), 0)); o = V(p)  # out of the pool, over the rim and down
        g.tube([o + d * r * .45 + V((0, 0, .001)), o + d * r * .90 + V((0, 0, .0125)), o + d * r * 1.03 + V((0, 0, .008)), o + d * r * 1.02 + V((0, 0, -l))], lambda t: .0036 - .0021 * t, palette.wax(), 3)
    if drips:  # a skin of set wax in the pan
        g.lathe([(r * .80, .0045), (r * .60, .0070), (.016, .0085)], palette.wax(), 10, at=p, flute=.08, a0=rnd.uniform(0, 1))
    return p[0], p[1], p[2] + .012


# ---- turned vessels ------------------------------------------------------------------------------------------------------------------------
def goblet(g, M, mat, h=.155, r=.040, fill=.7, n=16):
    with g.at(M):
        z = h * .52
        g.lathe([(r * .92, 0), (r * .95, .003), (r * .80, .008), (r * .42, .014), (r * .22, h * .16), (r * .17, h * .26), (r * .34, h * .30), (r * .38, h * .33), (r * .32, h * .36), (r * .17, h * .40), (r * .26, h * .46),
                 (r * .72, z), (r * .96, h * .64), (r * 1.02, h * .80), (r * 1.0, h * .97), (r * 1.03, h), (r * .97, h * .995), (r * .95, h * .78), (r * .88, h * .63), (r * .5, h * .55), (0, h * .53)], mat, n)
        if fill:
            zf = h * (.60 + .36 * fill)
            g.lathe([(r * .955, zf + .0008), (r * .90, zf), (0, zf)], wine(), n)


def loft(g, prof, mat, n, bend=None, M=None, caps=False, cell_=None):
    """A lathe whose points then go through `bend`."""
    b = len(g.v)
    old, g.M = g.M, Matrix.Identity(4)
    g.lathe(prof, mat, n, cell=cell_)
    g.M = old
    M = g.M @ (M or Matrix.Identity(4))
    for i in range(b, len(g.v)):
        g.v[i] = M @ V(bend(g.v[i]) if bend else g.v[i])


def jug(g, M, mat, s=1.0):
    """A pear-bellied wine jug with a pinched lip."""
    def lip(p):
        a = math.atan2(p.y, p.x); k = max(0, p.z / s - .215) / .045 * .62
        q = max(0, math.cos(a)) ** 6 * k
        return p + V((q * .026 * s, 0, q * .010 * s)) - V((0, p.y * .22 * min(1, k) * max(0, math.cos(a)), 0))
    pr = [(.050, 0), (.052, .004), (.046, .012), (.062, .035), (.078, .070), (.080, .095), (.070, .130), (.050, .165), (.038, .195), (.036, .215), (.042, .245), (.047, .260), (.044, .261), (.038, .245), (.031, .215), (.032, .19), (0, .18)]
    loft(g, [(r * s, z * s) for r, z in pr], mat, 21, lip, M)
    with g.at(M @ Matrix.Scale(s, 4)):
        g.tube(smooth([(-.040, 0, .238), (-.075, 0, .250), (-.112, 0, .215), (-.112, 0, .150), (-.076, 0, .095)], 4), lambda t: .0085 - .0025 * t, mat, 7, squash=.62)
        g.tube(spiral((-.090, 0, .083), .011, .003, .8, 1.1, 8), .0035, mat, 5)
        for z in (.112, .168):
            r = .0765 if z < .15 else .0495
            g.tube([(r * math.cos(TAU * i / 24), r * math.sin(TAU * i / 24), z) for i in range(24)], .0022, mat, 4, closed=True)


def tankard(g, M, mat, h=.145, r=.047, lid=True, ale=True):
    with g.at(M):
        g.lathe([(r * 1.16, 0), (r * 1.18, .006), (r * 1.04, .014), (r * 1.01, .03), (r * .97, h * .5), (r * 1.02, h * .52), (r * .96, h * .55), (r * .90, h * .94), (r * .97, h * .97), (r * .95, h), (r * .86, h), (r * .86, h * .8), (0, h * .8)], mat, 18)
        g.tube(smooth([(-r * .92, 0, h * .90), (-r * 1.5, 0, h * .95), (-r * 1.95, 0, h * .70), (-r * 1.75, 0, h * .35), (-r * 1.0, 0, h * .20)], 4), .0062, mat, 6, squash=1.5)
        if lid:
            with g.at(Matrix.Translation((-r * .95, 0, h * 1.0)) @ Matrix.Rotation(math.radians(-104), 4, 'Y')):
                g.lathe([(r * .97, 0), (r, .003), (r * .9, .008), (r * .5, .015), (r * .2, .018), (r * .14, .026), (0, .030)], mat, 14, at=(r * .98, 0, 0))
                g.lathe([(0, .0005), (r * .97, 0)], mat, 14, at=(r * .98, 0, 0))


def plate(g, M, r=.118, mat=None, n=24):
    with g.at(M):
        g.lathe([(r * .60, 0), (r * .66, .003), (r * .72, .011), (r * .98, .017), (r, .019), (r * .985, .0205), (r * .72, .0145), (r * .64, .007), (r * .30, .006), (0, .0065)], mat or cast(), n)


# ---- books ----------------------------------------------------------------------------------------------------------------------------------
def qbox(g, lo, hi, mat, uv, skip=''):
    """A plain box whose six sides take their picture from uv(axis, a, b), with a and b running 0..1 over that side."""
    for ax in range(3):
        i, j = [(1, 2), (0, 2), (0, 1)][ax]
        for s, q in ((0, 'xyz'[ax]), (1, 'XYZ'[ax])):
            if q in skip:
                continue
            v, t = [], []
            for a, b in ((0, 0), (1, 0), (1, 1), (0, 1)):
                p = [0, 0, 0]
                p[ax] = (lo, hi)[s][ax]; p[i] = (lo, hi)[a][i]; p[j] = (lo, hi)[b][j]
                v.append(p); t.append(uv(ax, a, b))
            f = (0, 1, 2, 3) if (s == 1) != (ax == 1) else (3, 2, 1, 0)
            g.add(v, [f], mat, t, flat=True)


def board_cell(k): return cell((round(k * 1024 / 6), 512, round((k + 1) * 1024 / 6), 800), 2.5)


def edge_cell(k): return cell((k * 256, 800, (k + 1) * 256, 1024), 3)


def book(g, M, i, w, h, d, chained=None, clasps=True, bosses=False, metal=None, rnd=random, end=False, fore=False):
    """Standing on its tail, spine towards -Y, left board at x = 0. i: which skin (0..11). end: leaves showing at the tail too."""
    m = skins(); metal = metal or brass()
    skin = cell((i * 1024 / 12, 0, (i + 1) * 1024 / 12, 512), 2.5)
    bc = board_cell(BOARDS.index(i)) if i in BOARDS else None
    c, e = .0055 + .02 * w * .5, .006                       # thick boards, and how far they stand out past the leaves
    plain = lambda ax, a, b: inside(skin, .25 + .45 * a, .02 + .10 * b)
    cover = lambda ax, a, b: inside(bc, a, b) if ax == 0 and bc else inside(skin, .12 + .76 * a, .02 + .96 * b) if ax == 0 else plain(ax, a, b)
    ec = edge_cell(rnd.choice([0, 0, 1, 1, 2])); hc = edge_cell(3)
    q0 = rnd.uniform(0, .5)
    with g.at(M):
        for x in (0, w - c):
            qbox(g, (x, .004, 0), (x + c, d, h), m, cover, '' if end else 'z')
        # leaves
        def pg(ax, a, b):
            return inside(ec, q0 + .5 * a, b) if ax == 1 else inside(hc, q0 + .5 * a, b)
        qbox(g, (c, .008, e), (w - c, d - e, h - e), m, pg, 'xXy' if end else 'xXyz')
        # the rounded spine and its raised bands
        zs = [(0, 0)]
        for z in BANDS:
            zs += [(z - .017, 0), (z, .0040), (z + .017, 0)]
        zs += [(1, 0)]
        if fore:
            zs = [(0, 0), (1, 0)]
        n, bulge = 2 if fore else 4, min(.016, .22 * w)
        v, uv = [], []
        for z, o in zs:
            for k in range(n + 1):
                a = math.pi * k / n
                v.append((w / 2 - (w / 2 + o * .4) * math.cos(a), .004 - (bulge + o * 1.3) * math.sin(a) ** .8 if 0 < k < n else .004, z * h))
                uv.append(inside(skin, k / n, z))
        r = n + 1
        g.add(v, [(j * r + k, j * r + k + 1, (j + 1) * r + k + 1, (j + 1) * r + k) for j in range(len(zs) - 1) for k in range(n)], m, uv)
        top = (len(zs) - 1) * r
        g.add([v[top + k] for k in range(r)] + [(w - c, .010, h - .0005), (c, .010, h - .0005)], [tuple(range(r + 2))], m, [inside(skin, .2 + .1 * k, .01) for k in range(r + 2)], flat=True)
        g.add([(c, .010, h - e - .001), (w - c, .010, h - e - .001), (w - c, .010, h), (c, .010, h)], [(3, 2, 1, 0)], m, [inside(skin, .3, .01)] * 4, flat=True)
        if end:
            g.add([v[k] for k in range(r)] + [(w - c, .010, .0005), (c, .010, .0005)], [tuple(range(r + 2))[::-1]], m, [inside(skin, .2 + .1 * k, .01) for k in range(r + 2)], flat=True)
        if clasps:  # two straps over the fore-edge, brass at both ends
            for z in (.26, .74):
                t = .008
                qbox(g, (-.0012, d - .030, h * z - t), (w + .0012, d + .0028, h * z + t), m, lambda ax, a, b: inside(cell((85 * 4 + 8, 0, 85 * 5 - 8, 512), 2), .3 + .3 * a, .30 + .05 * b))
                g.box((w * .5 - .009, d, h * z - t * 1.2), (w * .5 + .009, d + .0052, h * z + t * 1.2), metal, .0012, 'y')
        if bosses:
            for a, b in ((.14, .12), (.86, .12), (.5, .5), (.14, .88), (.86, .88)):
                with g.at(aim((w - .0005, .004 + (d - .004) * a, h * b), (1, 0, 0))):
                    g.lathe([(.013, 0), (.0125, .002), (.0075, .003), (.0065, .006), (.004, .009), (0, .010)], metal, 10)
        if chained:  # a plate and ring on the front board, then the chain to the rod
            p = (w + .002, d * .72, h - .02) if chained[0] == 'side' else (w * .5, d + .002, h * .06)
            g.box((p[0] - .006, p[1] - .006, p[2] - .012), (p[0] + .003, p[1] + .006, p[2] + .012), worn_iron(), .001)
    return M


LYING = Matrix(((0, 1, 0, 0), (0, 0, 1, 0), (1, 0, 0, 0), (0, 0, 0, 1)))  # spine towards -X, front board up, head towards +Y


def lying(g, at, turn, i, w, h, d, **k):
    """On its back with the middle of its board over `at`; returns the height of its top"""
    book(g, T(at, turn) @ Matrix.Translation((-d / 2, -h / 2, 0)) @ LYING, i, w, h, d, end=True, **k)
    return at[2] + w


def open_book(g, M, w, h, T_, left, right, seed=1, nx=14, ny=8, skin=4, leaves=None):
    """Lying open, its middle at the origin and its head towards +Y. left, right: (material, cell) of the two pages; T_: how thick each half is."""
    rnd = random.Random(seed)
    ph = [rnd.uniform(0, 6) for _ in range(8)]
    m = skins()
    for s, (mat, c), tk in ((-1, left, T_[0]), (1, right, T_[1])):
        def P(t, v, k=1.0, out=0.0, lift=0.0):
            """t: gutter to fore-edge, v: tail to head, k: which leaf of the block (1 = the top one)"""
            x = w * t * (1 + out)
            z = tk * k * (1 - math.exp(-t * 7.5)) * (1 - .16 * t) + .05 * w * math.sin(math.pi * min(1, t * 1.05)) ** 1.2 * k
            cockle = (.0030 * math.sin(v * 7 + ph[0] + 3 * t) + .0020 * math.sin(v * 13 + ph[1] - 4 * t)) * t * k
            curl = (max(0, t - .72) / .28) ** 2.2 * (.010 + .012 * max(0, math.sin(v * 3.0 + ph[2] + s)) + .034 * max(0, (.22 - v) / .22) ** 1.5 * (s > 0) + .030 * max(0, (v - .80) / .20) ** 1.6 * (s < 0)) * (h / .42) * k ** 3
            return V((s * (x - curl * .5), (v - .5) * h, .013 + z + cockle + curl + lift + .010 * (1 - t) ** 8))
        ts = [0, .015, .04, .075, .12, .18] + [.18 + .82 * i / (nx - 5) for i in range(1, nx - 4)]
        nt = len(ts)
        v = [P(t, j / ny) for j in range(ny + 1) for t in ts]
        uv = [inside(c, .5 + s * t * .5 if c[2] - c[0] > 0 and left[0] is right[0] else (t if s > 0 else 1 - t), j / ny) for j in range(ny + 1) for t in ts]
        f = [(j * nt + i, j * nt + i + 1, (j + 1) * nt + i + 1, (j + 1) * nt + i) for j in range(ny) for i in range(nt - 1)]
        leaves_ = leaves or g
        leaves_.add(v, f if s > 0 else [q[::-1] for q in f], mat, uv, crease=80)
        ec, hc = edge_cell(0), edge_cell(3)
        rows = [(1, 0), (.9, .010), (.72, -.004), (.5, .012), (.28, .002), (0, .010)]  # the fore-edge, not quite even
        v = [P(1, j / ny, k, o) if k else V((s * w * 1.004, (j / ny - .5) * h, .011)) for k, o in rows for j in range(ny + 1)]
        uv = [inside(ec, .10 + .5 * a / 5, j / ny) for a in range(len(rows)) for j in range(ny + 1)]
        f = [(a * (ny + 1) + j, (a + 1) * (ny + 1) + j, (a + 1) * (ny + 1) + j + 1, a * (ny + 1) + j + 1) for a in range(len(rows) - 1) for j in range(ny)]
        g.add(v, f if s > 0 else [q[::-1] for q in f], m, uv, crease=80)
        for vv in (0, 1):  # head and tail
            v = [p for t in ts for p in (P(t, vv), V((s * w * t, (vv - .5) * h, .011)))]
            uv = [q for t, p in zip(ts, v[::2]) for q in (inside(hc, min(1, (p.z - .011) * 16), t), inside(hc, 0, t))]
            f = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(nt - 1)]
            g.add(v, f if (s > 0) == (vv == 0) else [q[::-1] for q in f], m, uv, flat=True)
        # the board under it
        bc = cell((skin * 1024 / 12, 0, (skin + 1) * 1024 / 12, 512), 2.5)
        x0, x1 = sorted((s * .006, s * (w + .012)))
        qbox(g, (x0, -h / 2 - .010, 0), (x1, h / 2 + .010, .011), m, lambda ax, a, b: inside(bc, .2 + .5 * a, .02 + .1 * b), 'z')
        for y in (-1, 1):
            g.box((s * (w - .030) if s > 0 else s * (w + .0145), y * (h / 2 - .008) - .020, -.0004), (s * (w + .0145) if s > 0 else s * (w - .030), y * (h / 2 - .008) + .020, .0122), brass(), .0015)


# ---- the table ---------------------------------------------------------------------------------------------------------------------------------
def polar(c, x, y, l, L):
    a = math.atan2(y, x); q = .5 * min(1, l / L)
    return inside(c, .5 + q * math.cos(a), .5 + q * math.sin(a))


def sector(g, prof, a0, a1, n, mat, c, cut=None, cutcell=None, wave=None):
    """Part of a round thing (pie, cheese) from angle a0 to a1; prof from the middle of its top down to its foot. The two cut faces show `cutcell`."""
    L = [0]
    for (r, z), (q, y) in zip(prof, prof[1:]):
        L.append(L[-1] + math.hypot(q - r, y - z))
    v, uv, k = [], [], len(prof)
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        for (r, z), l in zip(prof, L):
            r2, z2 = (r, z) if not wave else wave(a, r, z)
            v.append((r2 * math.cos(a), r2 * math.sin(a), z2)); uv.append(polar(c, math.cos(a), math.sin(a), l, L[-1]))
    g.add(v, [(i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j) for i in range(n) for j in range(k - 1)], mat, uv)
    if cutcell:
        R, H = max(r for r, z in prof), max(z for r, z in prof)
        for i, s in ((0, 1), (n, -1)):
            p = v[i * k:(i + 1) * k] + [(0, 0, 0)]
            g.add(p, [tuple(range(k + 1))[::-s]], mat, [inside(cutcell, .03 + .94 * math.hypot(q[0], q[1]) / R, .04 + .92 * q[2] / H) for q in p], flat=True)


def fruit(g, M, kind, r, seed=0, stalk=True):
    """An apple or a pear, its eye down"""
    rnd = random.Random(seed); lop = rnd.uniform(-.07, .07); ph = rnd.uniform(0, 6)
    if kind == 'apple':
        pr = [(0, .16), (.16, .06), (.34, .03), (.62, .16), (.86, .46), (.98, .84), (.98, 1.16), (.84, 1.50), (.56, 1.72), (.28, 1.74), (.12, 1.62), (0, 1.48)]
        f = lambda p: V((p.x * (1 + .03 * math.cos(3 * math.atan2(p.y, p.x) + ph)), p.y, p.z * (1 + lop * p.x / r)))
    else:
        pr = [(0, .10), (.14, .04), (.40, .05), (.78, .30), (.95, .72), (.88, 1.15), (.62, 1.62), (.42, 2.02), (.36, 2.32), (.24, 2.50), (0, 2.54)]
        f = lambda p: V((p.x + .10 * r * (p.z / r / 2.5) ** 2 * math.cos(ph), p.y + .16 * r * (p.z / r / 2.5) ** 2 * math.sin(ph), p.z))
    loft(g, [(a * r, z * r) for a, z in pr], food(), 14, f, M, cell_=fcell(kind))
    if stalk:
        z = 1.5 if kind == 'apple' else 2.5
        with g.at(M):
            e = V((.12 * r * math.cos(ph), .16 * r * math.sin(ph), 0)) if kind == 'pear' else V()
            g.tube([V((0, 0, z * r)) + e, V((.05 * r, .02 * r, (z + .28) * r)) + e, V((.20 * r, .10 * r, (z + .55) * r)) + e], .0016, cord(), 4)


def grapes(g, M, n=44, r=.0105, l=.13, seed=1, floor=0.0):
    """A bunch lying with its stalk at the origin and trailing along +X"""
    rnd = random.Random(seed); n = int(n * .85); c = fcell('grape'); put = []
    with g.at(M):
        for _ in range(4000):
            if len(put) >= n:
                break
            t = rnd.random(); w = .040 * math.sin(math.pi * min(1, .22 + .78 * t)) ** .8 + .004
            p = V((t * l, rnd.uniform(-w, w), floor + r + rnd.uniform(0, w * 1.15)))
            if all((p - q).length > r * 1.55 for q in put):
                put.append(p)
                a = rnd.uniform(0, .5)
                g.lathe([(0, -r * 1.08), (r * .72, -r * .74), (r, 0), (r * .72, r * .74), (0, r * 1.08)], food(), 6, at=p, a0=a, cell=(*inside(c, a, a), *inside(c, a + .5, a + .5)))
        g.tube(smooth([(l * .4, 0, floor + .03), (.0, .004, floor + .036), (-.030, .010, floor + .024)], 3), .0021, cord(), 4)


def napkin(g, M, w, d, seed=1, n=15, h=.036, mat=None):
    mat = mat or cloth()
    rnd = random.Random(seed); ph = [rnd.uniform(0, 6) for _ in range(8)]
    v = []
    for j in range(n + 1):
        for i in range(n + 1):
            x, y = i / n - .5, j / n - .5
            z = .5 + .28 * math.sin(9 * x + 4 * y + ph[0]) + .22 * math.sin(-6 * x + 11 * y + ph[1]) + .24 * math.sin(19 * x + 9 * y + ph[2])
            e = min(1, (.5 - max(abs(x), abs(y))) * 5 + .12)
            v.append((w * (x + .05 * math.sin(7 * y + ph[3])), d * (y + .05 * math.sin(8 * x + ph[4])), .0015 + h * max(0, z) ** 1.5 * e))
    k = n + 1
    with g.at(M):
        g.add(v, [(j * k + i, j * k + i + 1, (j + 1) * k + i + 1, (j + 1) * k + i) for j in range(n) for i in range(n)], mat, crease=85)
        ring = [j for j in range(k)] + [j * k + n for j in range(1, k)] + [n * k + i for i in range(n - 1, -1, -1)] + [j * k for j in range(n - 1, 0, -1)]
        m = len(ring)
        g.add([v[q] for q in ring] + [(v[q][0], v[q][1], 0) for q in ring], [(i, m + i, m + (i + 1) % m, (i + 1) % m) for i in range(m)], mat)


def knife(g, M, l=.21):
    with g.at(M):  # lying flat, along +X
        g.add([(0, -.008, .0035), (l * .5, -.0095, .0030), (l * .60, .002, .0028), (0, .0075, .0045), (0, -.008, .001), (l * .5, -.0095, .001), (l * .60, .002, .001), (0, .0075, .001)],
              [(0, 1, 2, 3), (4, 5, 1, 0), (5, 6, 2, 1), (6, 7, 3, 2)], palette.steel(), flat=True)
        g.box((-.012, -.0095, 0), (.002, .0095, .0075), brass(), .001)
        g.tube(smooth([(-.012, 0, .0055), (-.055, 0, .0062), (-.095, -.003, .0070)], 3), lambda t: .0058 + .0022 * t, bone(), 7)


def scroll(g, M, l, r, tie=True, n=12, both=True):
    """A rolled parchment along +X, lying on z = 0"""
    p = papers(); uv = pcell('blank')
    with g.at(M @ Matrix.Translation((0, 0, r)) @ Matrix.Rotation(math.pi / 2, 4, 'Y')):
        g.lathe([(r, 0), (r * 1.02, l * .5), (r, l)], p, n, cell=uv)
        for z, s in ((0, 1), (l, -1))[:2 if both else 1]:
            g.lathe([(0, z + s * .015), (r * .38, z + s * .010), (r * .46, z), (r * .64, z + s * .004), (r, z)][::s], p, n, cell=(uv[0], uv[1], uv[2], uv[1] + .02))
        if tie:
            g.tube([(r * 1.06 * math.cos(TAU * i / n), r * 1.06 * math.sin(TAU * i / n), l * .5 + .003 * math.sin(i)) for i in range(n)], .0022, ribbon(), 4, closed=True)


def log(g, M, l, r, split, rnd):
    """Along +Y, resting on z = 0: a round billet (split 0), or one riven with an axe into a half (1) or a quarter (2)"""
    n, rows = 12, 4
    ph = [rnd.uniform(0, 6) for _ in range(5)]
    span = (TAU, math.pi, math.pi * .62)[split]; a0 = -span / 2 + math.pi / 2
    k = n + 1 if split else n
    R = lambda a, t: r * (1 + .07 * math.sin(2 * a + ph[0]) + .05 * math.sin(3 * a + ph[1] + t * 2) + .035 * math.sin(7 * a + ph[2] + t * 5))
    v = []
    lift = r * (.95 if not split else .05)
    for j in range(rows + 1):
        t = j / rows
        off = .035 * l * math.sin(t * 3 + ph[3])
        for i in range(k):
            a = a0 + span * i / n
            q = R(a, t)
            v.append((q * math.cos(a) + off, l * (t - .5) + .006 * math.sin(3 * a + ph[4]) * (j in (0, rows)), q * math.sin(a) + lift))
    if split == 2:
        v = [(x, y, z - r * .0) for x, y, z in v]
    e, sp = fcell('end'), fcell('split')
    with g.at(M):
        f = [(j * k + (i + 1) % k, j * k + i, (j + 1) * k + i, (j + 1) * k + (i + 1) % k) for j in range(rows) for i in range(n)]
        g.add(v, f, bark())
        for j, s in ((0, 1), (rows, -1)):
            p = [V(q) for q in v[j * k:(j + 1) * k]]
            c = V((.035 * l * math.sin(j / rows * 3 + ph[3]), l * (j / rows - .5), lift))
            ring = p + ([c] if split else [])
            uv = [inside(e, .52 + .47 * (q.x - c.x) / r / 1.2, .53 + .47 * (q.z - lift) / r / 1.2) for q in ring]
            if split:
                g.add(ring, [tuple(range(len(ring)))[::s]], food(), uv, flat=True)
            else:
                g.add(ring + [c], [((i + 1) % n, n, i)[::s] for i in range(n)], food(), uv + [inside(e, .52, .53)], flat=True)
        if split:
            u0 = rnd.uniform(0, .3)
            for i, s in ((0, 1), (n, -1)):
                for j in range(rows):
                    a, b = V(v[j * k + i]), V(v[(j + 1) * k + i])
                    c0, c1 = V((.035 * l * math.sin(j / rows * 3 + ph[3]), l * (j / rows - .5), lift)), V((.035 * l * math.sin((j + 1) / rows * 3 + ph[3]), l * ((j + 1) / rows - .5), lift))
                    q = [a, c0, c1, b]
                    g.add(q, [(0, 1, 2, 3)[::s]], food(), [inside(sp, u0 + .65 * (j + d) / rows, y) for d, y in ((0, .05), (0, .95), (1, .95), (1, .05))], flat=True)


def basket(g, M, a=.21, b=.16, h=.17, seed=1, rows=9, stakes=21):
    """An oval willow basket: weavers passing in front of and behind the stakes, a plaited rim, two handles"""
    m, rnd = wicker(), random.Random(seed)
    flare = lambda t: .84 + .16 * t ** .8 + .03 * math.sin(math.pi * t)
    with g.at(M):
        v = [(a * .97 * flare(t) * math.cos(TAU * i / 20), b * .97 * flare(t) * math.sin(TAU * i / 20), .008 + (h - .012) * t) for t in (0, .5, 1) for i in range(20)]
        f = [(j * 20 + i, j * 20 + (i + 1) % 20, j * 20 + 20 + (i + 1) % 20, j * 20 + 20 + i) for j in range(2) for i in range(20)]
        g.add(v, f, m); g.add([(p[0] * .985, p[1] * .985, p[2]) for p in v], [q[::-1] for q in f] + [tuple(range(20))], m)  # what closes the gaps
        for i in range(stakes):
            t = TAU * i / stakes
            g.tube([(a * flare(z) * math.cos(t), b * flare(z) * math.sin(t), .004 + h * z) for z in (0, .5, 1)], .0036, m, 4, ends=False)
        n = stakes * 2
        for r in range(rows):
            z = (r + .5) / rows; k = flare(z)
            pts = []
            for i in range(n):
                t = TAU * i / n; o = .0052 * (1 if (i // 2 + r) % 2 else -1) * (1 if i % 2 == 0 else 0) + rnd.uniform(-.0008, .0008)
                pts.append(((a * k + o) * math.cos(t), (b * k + o) * math.sin(t), .006 + h * z + rnd.uniform(-.0015, .0015)))
            g.tube(pts, h / rows * .44, m, 3, closed=True)
        for s in (0, 1):
            g.tube([((a * flare(1) + .005 * math.cos(i * 1.4 + s * math.pi)) * math.cos(TAU * i / 40), (b * flare(1) + .005 * math.cos(i * 1.4 + s * math.pi)) * math.sin(TAU * i / 40), h + .006 + .005 * math.sin(i * 1.4 + s * math.pi)) for i in range(40)], .0062, m, 4, closed=True)
        for s in (-1, 1):
            g.tube([(s * (a * 1.0 + .012 * math.sin(q)), .062 * math.cos(q), h + .002 + .058 * math.sin(q)) for q in (math.pi * i / 10 for i in range(11))], .0062, m, 5)
