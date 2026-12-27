"""What the whole camp is made with: its surfaces, stones, cloth that lies on uneven ground, lanterns, tea things, books, pots.
The makers come from the manor and the castle; here they are dressed in the camp's own pictures (camp_art.py)."""
import contextlib
import math
import random

import place  # noqa: F401
import bpy
import ground
import m3
import numpy as np
import palette
from mathutils import Matrix, Vector

import curios
import furniture_kit as fk
import furniture_soft as fs
import seating
import seating_kit as sk
import things_kit as tk
from camp_art import ART, RECT, SHEET
from curios_geo import Geo, T, aim, hang, smooth, spiral  # noqa: F401
from furniture_kit import Wood  # noqa: F401
from seating_kit import Bag, bump, line, noise  # noqa: F401

V, TAU = Vector, math.tau
ss = sk.smooth                                       # smooth step (curios_geo.smooth draws curves)
H = lambda x, y: float(ground.height(x, y))


# ---- surfaces: 26 pictures in all --------------------------------------------------------------------------------------------------
def oak(): return m3.tile('camp_oak', f'{ART}/oak', 1.0, tint=(.40, .275, .185), sat=.8, rough=.46, bump=.8, uv='uv', coat=.08)                      # boards: grain laid by the maker
def grey_oak(): return m3.tile('camp_grey_oak', f'{ART}/oak', 1.0, tint=(.46, .40, .34), sat=.45, rough=.66, bump=1.1, uv='uv')                       # weathered: bench, crates, posts
def boxed(): return m3.tile('camp_turned', f'{ART}/oak', 1.0, tint=(.27, .175, .115), sat=.8, rough=.38, bump=.6, grain=True, coat=.2)                # turned and carved
def wicker(): return m3.tile('camp_wicker', f'{ART}/oak', 1.0, tint=(.46, .31, .17), sat=.75, rough=.62, bump=.6)
def stone(): return m3.tile('camp_stone', f'{ART}/stone', 1.5, tint=(.60, .585, .57), sat=.55, rough=.82, bump=1.2, vary=.25)
def wallstone(): return m3.tile('camp_wallstone', f'{ART}/stone', .9, tint=(.70, .66, .62), sat=.6, rough=.80, bump=1.2, vary=.2)
def velvet(name, tint): return m3.tile('camp_velvet_' + name, f'{ART}/velvet', .5, tint=tint, sat=0, rough=.62, bump=.5, sheen=.18)
def blue(): return velvet('blue', (.040, .070, .185))
def winered(): return velvet('red', (.230, .032, .036))
def teal(): return velvet('teal', (.022, .125, .128))
def ochre(): return velvet('ochre', (.370, .190, .040))
def leather(): return m3.tile('camp_leather', f'{ART}/leather', .6, tint=(.74, .43, .27), rough=.44, bump=.8)
def wool(name, tint, size=.4): return m3.tile('camp_wool_' + name, f'{ART}/boucle', size, tint=tint, sat=.2, rough=.9, bump=.8, sheen=.12)
def canvas(name='cream', tint=(1.25, 1.08, .82)): return m3.tile('camp_canvas_' + name, f'{ART}/boucle', .11, tint=tint, sat=.3, rough=.85, bump=.35)
def needle(): return m3.image('camp_needle', f'{ART}/needle/diff.png', nor=f'{ART}/needle/nor.png', rough=.86, bump=.8, sheen=.08)
def knit(): return m3.image('camp_knit', f'{ART}/knit/diff.png', nor=f'{ART}/knit/nor.png', rough=.88, bump=1.0, tint=(.92, .84, .72))
def fur(k='grey'): return m3.tile('camp_fur_' + k, f'{ART}/fur', .35, tint=dict(grey=(.78, .76, .74), brown=(.95, .80, .62))[k], sat=.8, rough=.75, bump=.8, uv='uv', sheen=.12)
def rug(): return m3.image('camp_rug', f'{ART}/rug/diff.png', nor=f'{ART}/rug/nor.png', rough=.90, bump=.8)
def round_rug(): return m3.image('camp_round_rug', f'{ART}/rug/round.png', nor=f'{ART}/rug/nor.png', rough=.90, bump=.8)
def charts(): return m3.image('camp_charts', f'{ART}/charts.png', rough=.72)
def glow(): return m3.image('camp_glow', f'{ART}/charts.png', rough=.8, emit=1.5)
def bindings(): return m3.image('camp_books', f'{ART}/books/diff.png', nor=f'{ART}/books/nor.png', arm=f'{ART}/books/arm.png', rough=0)
def flora(): return m3.image('camp_flora', f'{ART}/flora/diff.png', rough=.62, sheen=.1)
def enamel(k): return m3.tile('camp_enamel_' + k, f'{ART}/enamel', 1.6, tint=dict(cream=(.80, .70, .52), teal=(.030, .155, .165), red=(.36, .050, .035))[k], bump=0, uv='uv', arm=f'{ART}/enamel/arm.png', coat=.35)
def brass(): return palette.brass()
def dull(): return m3.solid('camp_old_brass', (.38, .245, .095), .38, 1.0)
def iron(): return m3.solid('camp_iron', (.045, .042, .040), .5, .9)
def copper(): return m3.solid('camp_copper', (.50, .20, .095), .30, 1.0)
def china(): return m3.solid('camp_china', (.66, .60, .49), .22, coat=.5)
def glaze(): return m3.solid('camp_glaze', (.030, .13, .14), .24, coat=.5)
def terra(): return m3.solid('camp_terracotta', (.34, .135, .068), .85)
def tea_(): return m3.solid('camp_tea', (.10, .028, .008), .06)
def soil(): return m3.solid('camp_soil', (.035, .022, .014), .95)
def rope(): return m3.solid('camp_rope', (.40, .295, .165), .92)
def dark(): return m3.solid('camp_dark', (.012, .011, .011), .6)
def gold(): return m3.solid('camp_gold_thread', (.40, .25, .085), .60, sheen=.2)
def enamel_solid(): return m3.solid('camp_tin', (.62, .55, .43), .30, coat=.4)
def enamel_solid_teal(): return m3.solid('camp_tin_teal', (.035, .16, .17), .28, coat=.4)
def pane(): return palette.crystal()


def cell(name, m=2):
    x0, y0, x1, y1 = SHEET[name]; return (x0 + m) / 1024, 1 - (y1 - m) / 1024, (x1 - m) / 1024, 1 - (y0 + m) / 1024


# the borrowed makers now paint with these
seating.nails = lambda bag, pts, n, step=.0235, r=.0064: sk.nails(bag, pts, n, step * 1.6, r * 1.25)
sk.needlework = seating.needlework = needle; sk.knit = seating.knit = knit; sk.gold_thread = seating.gold_thread = gold
tk.skins, tk.brass, tk.copper, tk.wicker, tk.iron, tk.worn_iron, tk.papers, tk.cord, tk.pcell = bindings, dull, copper, wicker, iron, iron, charts, rope, cell
curios.flora, curios.silk, curios.paper, curios.fringe, curios.old_brass, curios.cell = flora, glow, charts, gold, dull, lambda n: cell('lantern' if n == 'silk' else n)


@contextlib.contextmanager
def dressed(**k):
    """While this lasts, palette.<name>() gives these surfaces instead: dressed(leather=leather)."""
    old = {n: getattr(palette, n) for n in k}
    for n, f in k.items(): setattr(palette, n, f)
    try: yield
    finally:
        for n, f in old.items(): setattr(palette, n, f)


def put(name, fn, at, turn=0.0, scale=1.0, k=None):
    """Make a borrowed piece, name it camp_<name>..., stand it where it belongs."""
    o = m3.collect(fn)
    for q in o: q.name = f'camp_{name}'
    return m3.group(o, at, turn, scale)


def low(x, y, r):
    """The ground under something about 2 r wide that must not float: a hair below its lowest bit."""
    return min(H(x + r * math.cos(a), y + r * math.sin(a)) for a in np.arange(8) * TAU / 8) - .008


def high(x, y, r): return max([H(x, y)] + [H(x + q * math.cos(a), y + q * math.sin(a)) for a in np.arange(10) * TAU / 10 for q in (r, r / 2)])


# ---- stone ---------------------------------------------------------------------------------------------------------------------------
def ball(n):
    """A cube's faces blown up into a sphere: directions (6, n+1, n+1, 3), evenly spread."""
    t = np.tan(np.linspace(-1, 1, n + 1) * math.pi / 4); a, b = np.meshgrid(t, t, indexing='ij'); o = np.ones_like(a); out = []
    for ax in range(3):
        for s in (-1, 1):
            p = np.empty((*a.shape, 3)); p[..., ax] = s * o; p[..., (ax + 1) % 3] = a * s; p[..., (ax + 2) % 3] = b; out.append(p / np.linalg.norm(p, axis=-1, keepdims=True))
    return np.array(out)


def closed(bag, P):
    """Six patches that share their borders become one smooth skin."""
    n = P.shape[1]; q = P.reshape(-1, 3); _, first, inv = np.unique(np.round(q * 1e5).astype('i8'), axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); f = []
    i = np.arange(len(q)).reshape(P.shape[:3]); a, b, c, d = (inv[k].reshape(-1) for k in (i[:, :-1, :-1], i[:, 1:, :-1], i[:, 1:, 1:], i[:, :-1, 1:]))
    f = np.stack([a, b, c, d], -1); bag.tri(q[first], f.tolist())


def rock(bag, at, size, seed, n=8, cuts=9, flat=None, turn=0.0, rough=.05, sharp=16):
    """A boulder: a lump planed by `cuts` random planes, its arrises worn round. flat: cut level at this height (0..1 of its size)."""
    g = np.random.default_rng(seed); D = ball(n); N = g.normal(size=(cuts, 3)); N /= np.linalg.norm(N, axis=1, keepdims=True); d = g.uniform(.66, .95, cuts)
    if flat is not None: N = np.vstack([N, [0.02, .03, 1]]); d = np.append(d, flat)
    q = np.clip(D @ N.T, 1e-3, None) / d; r = 1 / (1 + (q ** sharp).sum(-1)) ** (1 / sharp)
    r = r * (1 + rough * noise(D[..., 0] + D[..., 2] * .7, D[..., 1] - D[..., 2] * .5, seed, .8) + rough * .5 * noise(D[..., 0] - D[..., 2], D[..., 1] + D[..., 2], seed + 1, .3))
    P = D * r[..., None] * np.asarray(size) / 2; a = math.radians(turn); c, s = math.cos(a), math.sin(a); closed(bag, np.stack([at[0] + P[..., 0] * c - P[..., 1] * s, at[1] + P[..., 0] * s + P[..., 1] * c, at[2] + P[..., 2]], -1))


# ---- cloth -----------------------------------------------------------------------------------------------------------------------------
def lay(name, mat, w, d, at, turn=0.0, nx=20, ny=14, thick=.012, uv=None, over=None, wave=.004, seed=1, edge=None, vert=False, drop=.05, shape=None):
    """Cloth spread on the ground: a top, and an edge that goes down into it. over(x, y): how much higher it lies there.
    shape(u, v): moves the outline. Returns z(x, y) of its top at a place."""
    f = lambda n: np.sin(np.linspace(-1, 1, n + 1) * np.pi / 2) * .35 + np.linspace(-1, 1, n + 1) * .65; u, v = np.meshgrid(f(nx), f(ny), indexing='ij'); X, Y = u * w / 2, v * d / 2
    if shape: X, Y = shape(X, Y)
    a = math.radians(turn); c, s = math.cos(a), math.sin(a); x, y = at[0] + X * c - Y * s, at[1] + X * s + Y * c; e = np.maximum(np.abs(u), np.abs(v))
    lift = lambda x, y, X, Y: ground.height(x, y) + thick + wave * (1 + noise(X, Y, seed, .5)) + (over(X, Y) if over else 0); z = lift(x, y, X, Y) - thick * .55 * ss(e, .985, 1); UV = uv(u, v) if uv else np.stack([X, Y], -1)
    b = Bag(name, mat, vert); P = np.stack([x, y, z], -1); mid = P[nx // 2, ny // 2] - (0, 0, 9); b.grid(P, inside=mid, uv=UV)
    ring = lambda A: np.concatenate([A[:-1, 0], A[-1, :-1], A[:0:-1, -1], A[0, :0:-1]]); R, U = ring(P), ring(UV); R2 = R - (0, 0, drop); b.grid(np.stack([R, R2]), inside=np.array([at[0], at[1], z.min() - .02]), uv=np.stack([U, U * .995]), wv=True); b.done()
    if edge: q = Bag(name + '_edge', edge); q.tube(R + (0, 0, .001), .0055, 3, closed=True); q.done()
    return lambda px, py: float(lift(np.float64(px), np.float64(py), (px - at[0]) * c + (py - at[1]) * s, -(px - at[0]) * s + (py - at[1]) * c))


def tassels(bag, a, b, z, n, out, l=.07, seed=1, r=.0042):
    """Knotted ends of the warp, lying on the ground from a to b."""
    g = np.random.default_rng(seed); a, b, out = np.asarray(a, 'f8'), np.asarray(b, 'f8'), np.asarray(out, 'f8')
    for i in range(n):
        p = a + (b - a) * (i + .5) / n; o = out + g.normal(0, .25, 2); q = [p - out * .006, p + o * l * .3, p + o * l * .7 + g.normal(0, .004, 2), p + o * l * g.uniform(.85, 1.1)]
        bag.tube([(x, y, z(x, y) + dz) for (x, y), dz in zip(q, (.004, .002, -.003, -.007))], [r * .8, r * 1.35, r * .8, r * 1.3], 4)


def cushion(name, at, face, up, w, h, t, part=None, mat=None, seed=1, cord=None, **k): return sk.cushion('camp_' + name, at, face, up, w, h, t, mat or needle(), part, seed, 12, cord=cord or gold(), **k)


def folded(name, at, turn, w, d, layers, mat, t=.022, uv=None, seed=1):
    """A blanket folded and laid down: soft layers with round folds on one long side."""
    M = T(at, turn); g = np.random.default_rng(seed); b = Bag('camp_' + name, mat)
    for i in range(layers):
        u, v = np.meshgrid(np.linspace(-1, 1, 9), np.linspace(0, 1, 17), indexing='ij'); a = v * TAU; ox, oy, k = *g.uniform(-.008, .008, 2), g.uniform(.96, 1.02); sq = lambda x, p: np.sign(x) * np.abs(x) ** p
        y = sq(np.cos(a), .28) * d / 2 * k + oy; z = (sq(np.sin(a), .55) * .5 + .5) * t * 1.05 + i * t * .93 + .004 * noise(u * w, y, seed + i, .3) - .012 * bump(u, 0, .6) * bump(y, 0, d * .3) * (i / max(1, layers - 1)); x = u * w / 2 * k * (1 - .012 * np.abs(np.sin(a * .5 + i))) + ox
        P = np.stack([x, y, z], -1); W = np.array(M); P = P @ W[:3, :3].T + W[:3, 3]; c = P.mean(1, keepdims=True); U = np.stack([x / .42 + i * .21, v * d * 2 / .42], -1); b.grid(P, inside=c, uv=U)
        for e in (0, -1): b.fan(P[e][:-1], c[e, 0], inside=c[4, 0]); b.uv[-1][:] = (.375, .4)
    b.done(); return at[2] + layers * t * .93


# ---- light -----------------------------------------------------------------------------------------------------------------------------
def ring(g, r, z, t, mat, n=16, k=4, at=(0, 0)): g.tube([(at[0] + r * math.cos(TAU * i / n), at[1] + r * math.sin(TAU * i / n), z) for i in range(n)], t, mat, k, closed=True)


def paper_lantern(M, s=1.0, power=9, seed=0, light=True):
    """A melon of oiled paper in a brass cage, hanging from M's origin; about .40 tall."""
    g, p = Geo('camp_lantern_cage'), Geo('camp_lantern_paper', sharp=60); g.M = p.M = M @ Matrix.Rotation(seed * 1.3, 4, 'Z') @ Matrix.Scale(s, 4); br = dull(); c = cell('lantern'); n, m = 14, 7
    z0, h, R = -.345, .235, .118; prof = [(R * (.44 + .56 * math.sin(math.pi * (.10 + .80 * j / m)) ** .75), z0 + h * j / m) for j in range(m + 1)]
    q = [(r * (1 - .055 * (i % 2 == 0)) * math.cos(TAU * i / n / 1), r * (1 - .055 * (i % 2 == 0)) * math.sin(TAU * i / n), z) for r, z in prof for i in range(n + 1)]
    uv = [(c[0] + (c[2] - c[0]) * i / n, c[1] + (c[3] - c[1]) * j / m) for j in range(m + 1) for i in range(n + 1)]; f = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(m) for i in range(n)]; p.add(q, f, glow(), uv, crease=80)
    for i in range(0, n, 2): a = TAU * i / n; g.tube([(r * .965 * math.cos(a), r * .965 * math.sin(a), z) for r, z in prof], .0026, br, 3)
    r0 = prof[0][0]; g.lathe([(0, z0 - .034), (.006, z0 - .030), (.012, z0 - .020), (.008, z0 - .012), (r0 * .7, z0 - .010), (r0 * 1.10, z0 - .006), (r0 * 1.12, z0 + .008), (r0 * .98, z0 + .012)], br, 12)
    r1, z1 = prof[-1]; g.lathe([(r1 * .98, z1 - .010), (r1 * 1.12, z1 - .006), (r1 * 1.16, z1 + .006), (r1 * .74, z1 + .024), (r1 * .66, z1 + .040), (r1 * .80, z1 + .046), (r1 * .70, z1 + .056), (.010, z1 + .076), (0, z1 + .088)], br, 12)
    for i in range(6): a = TAU * i / 6; g.add([(math.cos(a + o) * r1 * k, math.sin(a + o) * r1 * k, z1 + z) for o, k, z in ((0, .93, .017), (.13, .86, .0205), (0, .79, .0245), (-.13, .86, .0205))], [(0, 1, 2, 3)], dark(), flat=True)
    e = r1 * 1.0; g.tube(smooth([(-e, 0, z1 + .012), (-e * .95, 0, z1 + .06), (-.030, 0, -.012), (0, 0, 0), (.030, 0, -.012), (e * .95, 0, z1 + .06), (e, 0, z1 + .012)], 3), .0028, br, 4)
    for i in range(3): g.lathe([(0, 0), (.0045, .003), (.0035, .010), (0, .013)], br, 6, at=(0, 0, z0 - .030 - .012 * (i + 1)))
    g.tube([(0, 0, z0 - .064), (0, 0, z0 - .115)], lambda t: .0045 + .004 * t, gold(), 6); g.done(); p.done()
    if light: m3.lamp(g.M @ V((0, 0, z0 + h * .5)), power, radius=.06)


def storm_lantern(M, s=1.0, power=9, hung=True):
    """A ship's lantern: brass font and chimney, clear barrel glass behind wire guards, a flame inside. Stands on M, .34 tall and a bail."""
    g, c = Geo('camp_ship_lantern'), Geo('camp_ship_lantern_glass'); g.M = c.M = M @ Matrix.Scale(s, 4); br = brass()
    g.lathe([(0, 0), (.070, 0), (.078, .004), (.080, .014), (.074, .020), (.072, .052), (.060, .062), (.054, .068), (.064, .076), (.064, .084), (.050, .084), (.016, .080), (.014, .100), (0, .104)], br, 14)
    c.lathe([(.054, .084), (.066, .115), (.070, .150), (.062, .190), (.050, .215)], pane(), 16)
    g.lathe([(.046, .213), (.062, .213), (.066, .220), (.060, .228), (.052, .232), (.046, .262), (.054, .272), (.076, .284), (.074, .290), (.044, .302), (.036, .322), (0, .336)], br, 14)
    for z, r in ((.118, .0745), (.150, .0775), (.184, .0725)): ring(g, r, z, .0018, br, 16, 3)
    for i in range(4):
        a = TAU * (i + .5) / 4; g.tube([(.066 * math.cos(a), .066 * math.sin(a), .080), (.0755 * math.cos(a), .0755 * math.sin(a), .118), (.079 * math.cos(a), .079 * math.sin(a), .150), (.0735 * math.cos(a), .0735 * math.sin(a), .186), (.062 * math.cos(a), .062 * math.sin(a), .218)], .0021, br, 4)
    for i in range(8): a = TAU * i / 8; g.add([(math.cos(a + o) * .0532, math.sin(a + o) * .0532, z) for o, z in ((-.13, .238), (.13, .238), (.13, .256), (-.13, .256))], [(0, 1, 2, 3)], dark(), flat=True)
    g.tube([(.078, 0, .040), (.094, 0, .044)], .0035, br, 5)
    q = smooth([(-.066, 0, .224), (-.100, 0, .27), (-.088, 0, .37), (-.030, 0, .425), (0, 0, .432), (.030, 0, .425), (.088, 0, .37), (.100, 0, .27), (.066, 0, .224)], 3)
    if not hung: q = [(x, (z - .224) * .95, .224 + (z - .224) * -.16 + .004) for x, _, z in q]
    g.tube(q, .0030, br, 5); g.tube(q[len(q) // 2 - 3:len(q) // 2 + 4], .0060, boxed(), 6); g.done(); c.done(); p = g.M @ V((0, 0, .104)); m3.FLAMES.append(dict(p=list(p), s=1.25 * s)); m3.lamp(g.M @ V((0, 0, -.045 if hung else .150)), power, radius=.03)   # hung high, its own foot would black out all below


def star_shape(g, M, r, mat, n=5, inner=.42, t=.10):
    """A small beaten star, thicker in its middle, standing in local x and z."""
    p = [(r * (1 if i % 2 == 0 else inner) * math.sin(TAU * i / n / 2), 0, r * (1 if i % 2 == 0 else inner) * math.cos(TAU * i / n / 2)) for i in range(2 * n)]; m = 2 * n
    with g.at(M): g.add(p + [(0, -r * t, 0), (0, r * t, 0)], [(i, m, (i + 1) % m) for i in range(m)] + [((i + 1) % m, m + 1, i) for i in range(m)], mat, flat=True)


def hook_post(x, y, h, turn, reach=.34, seed=1, stones=True):
    """A grey post wedged in by stones, with a curled iron arm. Returns where a lantern hangs, and the top of the post."""
    z = low(x, y, .06); r = random.Random(seed); w = Wood('camp_post', grey_oak(), seed=seed); lean = (r.uniform(-1.6, 1.6), r.uniform(-1.6, 1.6)); M = np.array(T((x, y, z), turn)); tilt = fk.T((0, 0, 0), 0, *lean); W = M @ tilt
    prof = [(.047, -.12), (.046, .10), (.042, h * .4), (.040, h * .8), (.040, h - .03), (.030, h), (0, h + .004)]
    with w.at(W): w.turned(prof, n=9)
    w.done(); g = Geo('camp_post_iron'); g.M = Matrix(W); i = iron()
    for zz in (h - .10, h - .42): g.lathe([(.0405, zz - .014), (.0455, zz - .012), (.0455, zz + .012), (.0405, zz + .014)], i, 12)
    e = V((reach, 0, h - .02)); g.tube(smooth([(.040, 0, h - .42), (.10, 0, h - .30), (reach * .55, 0, h - .06), (reach * .9, 0, h + .045), (reach + .055, 0, h + .02), (reach + .045, 0, h - .035), (reach, 0, h - .030)], 4), lambda t: .0092 - .0036 * t, i, 5)
    g.tube(smooth([(.040, 0, h - .10), (reach * .28, 0, h - .115), (reach * .60, 0, h - .030)], 3), .0062, i, 5); g.tube(spiral((reach * .30, 0, h - .185), .050, .010, 1.2, 1.25, 14), .0046, i, 3); tip = g.M @ V((reach, 0, h - .030 + .0055))
    star_shape(g, Matrix.Translation((0, 0, h + .075)), .052, brass(), 8, .40, .16); g.tube([(0, 0, h - .01), (0, 0, h + .04)], .005, brass(), 5); g.done()
    if stones:
        b = Bag('camp_post_stones', stone())
        for k in range(5): a = k * TAU / 5 + r.uniform(-.3, .3); s = r.uniform(.13, .22); q = .085 + s * .36; X, Y = x + q * math.cos(a), y + q * math.sin(a); rock(b, (X, Y, H(X, Y) + s * .16), (s, s * r.uniform(.7, .95), s * r.uniform(.55, .8)), seed * 10 + k, 3, 7, turn=math.degrees(a))
        b.done()
    return tip, g.M @ V((0, 0, h - .03))


# ---- tea and books ------------------------------------------------------------------------------------------------------------------------
def cup(g, M, mat, tea=True, saucer=True, r=.040, h=.062):
    with g.at(M):
        z = .008 if saucer else 0
        if saucer: g.lathe([(0, 0), (.036, 0), (.040, .003), (.066, .012), (.072, .017), (.070, .0185), (.040, .0065), (0, .006)], mat, 22)
        g.lathe([(0, z), (r * .55, z), (r * .56, z + .005), (r * .72, z + .010), (r * .94, z + h * .45), (r, z + h * .8), (r * 1.06, z + h), (r * 1.01, z + h * 1.004), (r * .95, z + h * .8), (r * .88, z + h * .45), (r * .60, z + .013), (0, z + .012)], mat, 22)
        g.tube(smooth([(r * .98, 0, z + h * .80), (r * 1.42, 0, z + h * .84), (r * 1.62, 0, z + h * .60), (r * 1.38, 0, z + h * .34), (r * .90, 0, z + h * .30)], 3), .0036, mat, 6)
        if tea: g.lathe([(r * .965, z + h * .775), (0, z + h * .775)], tea_(), 18)


def mug(g, M, mat, r=.041, h=.088):
    with g.at(M):
        g.lathe([(0, 0), (r * .92, 0), (r * .98, .005), (r, .02), (r, h * .95), (r * .98, h), (r * .92, h), (r * .90, h * .8), (0, h * .8)], mat, 16); g.lathe([(r * .905, h * .815), (0, h * .815)], tea_(), 16); ring(g, r * 1.004, h * .985, .0022, iron(), 18)
        g.tube(smooth([(r * .97, 0, h * .82), (r * 1.55, 0, h * .84), (r * 1.72, 0, h * .52), (r * 1.5, 0, h * .22), (r * .97, 0, h * .20)], 3), .0046, mat, 6, squash=1.4)


def teapot(g, M, mat, s=1.0):
    with g.at(M @ Matrix.Scale(s, 4)):
        g.lathe([(0, 0), (.044, 0), (.046, .005), (.042, .010), (.066, .030), (.080, .060), (.078, .088), (.060, .112), (.042, .120), (.042, .125), (.046, .127), (.040, .133), (.020, .142), (.008, .146), (.007, .152), (.013, .159), (.011, .168), (0, .172)], mat, 28)
        g.tube(smooth([(.068, 0, .042), (.104, 0, .056), (.118, 0, .092), (.138, 0, .120), (.150, 0, .124)], 4), lambda t: .0165 - .0085 * t, mat, 9); g.tube(smooth([(-.070, 0, .092), (-.108, 0, .108), (-.132, 0, .080), (-.118, 0, .046), (-.074, 0, .038)], 4), .0062, mat, 7)
        for z, r in ((.030, .0672), (.098, .0725)): ring(g, r, z, .0016, brass(), 26)


def kettle(at, turn):
    g = Geo('camp_kettle'); m = copper(); g.M = T(at, turn)
    g.lathe([(0, 0), (.088, 0), (.100, .006), (.112, .040), (.110, .085), (.088, .122), (.060, .138), (.055, .146), (.062, .150), (.058, .156), (.030, .170), (.012, .176), (.009, .184), (.015, .192), (.011, .202), (0, .205)], m, 28)
    g.tube(smooth([(.094, 0, .050), (.135, 0, .066), (.150, 0, .108), (.172, 0, .142), (.190, 0, .146)], 4), lambda t: .021 - .0115 * t, m, 10)
    for s in (-1, 1): g.box((s * .070 - .008, -.012, .118), (s * .070 + .008, .012, .142), dull(), .003)
    g.tube(smooth([(-.070, 0, .135), (-.082, 0, .20), (-.050, 0, .255), (0, 0, .272), (.050, 0, .255), (.082, 0, .20), (.070, 0, .135)], 4), .0065, iron(), 7); g.tube(smooth([(-.034, 0, .264), (0, 0, .273), (.034, 0, .264)], 4), .0115, boxed(), 8); g.done()


def pile(at, turns, seed=1, name='camp_books'):
    """Books lying on each other, big ones below; returns the height of the top."""
    r = random.Random(seed); g = Geo(name, sharp=50); z = at[2]
    for k, t in enumerate(turns):
        i = r.choice(tk.BOARDS); d = r.uniform(.16, .19) * (1 - .06 * k); tk.lying(g, (at[0] + r.uniform(-.008, .008), at[1] + r.uniform(-.008, .008), z), t, i, w := r.uniform(.028, .046), d * r.uniform(1.32, 1.42), d, clasps=False, rnd=r); z += w
    g.done(); return z


def open_book(at, turn, w=.150, h=.215, seed=1, skin=4, tilt=0):
    g = Geo('camp_open_book', sharp=60); p = charts(); c = cell('book', 3); tk.open_book(g, T(at, turn, 1, tilt), w, h, (.017, .013), (p, c), (p, c), seed, 12, 6, skin); g.tube([(.010, h / 2 - .01, .034), (.012, 0, .036), (.02, -h / 2, .030), (.03, -h / 2 - .02, .012), (.034, -h / 2 - .06, .003)], .0022, winered(), 4); g.done()


def sheet(name, part, M, w, h, curl=.02, nx=12, ny=8, seed=1, hold=()):
    """A loose chart lying on a table: its corners will not lie flat."""
    c = cell(part, 3); g = Geo(name, sharp=80, vert=max(w, h) < .3); ph = random.Random(seed).uniform(0, 6)
    def P(u, v):
        e = lambda a, b: max(0, 1 - math.hypot((u - a) * w, (v - b) * h) / (.32 * min(w, h))) ** 2; return ((u - .5) * w, (v - .5) * h, .0016 + curl * (e(1, 1) + .7 * e(0, 0) + .45 * e(1, 0) + .2 * e(0, 1)) + .0016 * (1 + math.sin(u * 8 + v * 5 + ph)))
    q = [P(i / nx, j / ny) for j in range(ny + 1) for i in range(nx + 1)]; k = nx + 1; f = [(j * k + i, j * k + i + 1, (j + 1) * k + i + 1, (j + 1) * k + i) for j in range(ny) for i in range(nx)]; b = cell('blank', 3)
    with g.at(M): g.add(q, f, charts(), [(c[0] + (c[2] - c[0]) * i / nx, c[1] + (c[3] - c[1]) * j / ny) for j in range(ny + 1) for i in range(nx + 1)]); g.add([(x, y, z - .0009) for x, y, z in q], [t[::-1] for t in f], charts(), [(b[0] + (b[2] - b[0]) * i / nx, b[1] + (b[3] - b[1]) * j / ny) for j in range(ny + 1) for i in range(nx + 1)])
    g.done()


def rolled(g, p, d, l, r, part='blank'):
    """A rolled chart from p along d, tied with a cord."""
    c = cell(part, 3)
    with g.at(aim(p, d)):
        g.lathe([(r, 0), (r * 1.03, l * .5), (r, l)], charts(), 9, cell=c)
        for z, s in ((0, 1), (l, -1)): g.lathe([(0, z + s * .02), (r * .40, z + s * .012), (r * .5, z), (r * .68, z + s * .005), (r, z)][::s], charts(), 9, cell=(c[0], c[1], c[2], c[1] + .02))
        ring(g, r * 1.05, l * .45, .0024, winered(), 9, 3)


def spyglass(g, M, s=1.0):
    """Lying along +X on z = 0"""
    with g.at(M @ Matrix.Translation((0, 0, .026 * s)) @ Matrix.Rotation(math.pi / 2, 4, 'Y') @ Matrix.Scale(s, 4)): b = brass(); g.lathe([(0, .004), (.012, 0), (.017, .002), (.017, .012), (.013, .016), (.013, .075), (.0175, .077), (.0175, .087), (.0165, .089), (.0165, .155), (.0215, .157), (.0215, .170), (.021, .172)], b, 16); g.lathe([(.0212, .172), (.0212, .300)], leather(), 16); g.lathe([(.022, .300), (.0255, .304), (.0255, .330), (.0225, .332), (.0225, .322), (0, .323)], b, 16)


# ---- green things ---------------------------------------------------------------------------------------------------------------------------
def pot(g, M, r, h, mat=None):
    with g.at(M):
        m = mat or terra(); g.lathe([(0, 0), (r * .66, 0), (r * .69, h * .03), (r * .92, h * .78), (r * 1.04, h * .80), (r * 1.07, h * .84), (r * 1.06, h * .97), (r * 1.02, h), (r * .94, h), (r * .91, h * .86), (r * .90, h * .84)], m, 22); g.lathe([(r * .92, h * .87), (r * .5, h * .91), (0, h * .92)], soil(), 12, flute=.05)


def fern(at, r, h, n, l, seed, mat=None, saucer=True):
    """A pot with a full, arching fern."""
    g = Geo('camp_fern'); d = random.Random(seed); pot(g, T(at), r, h, mat)
    if saucer: g.lathe([(0, .0005), (r * .9, .0005), (r * 1.02, .012), (r * .98, .013), (r * .86, .004), (0, .004)], mat or terra(), 20, at=at)
    for i in range(n):
        a = i * 2.39996 + d.uniform(-.2, .2); t = (i + .5) / n; e = V((math.cos(a), math.sin(a), 1.55 - 1.45 * t + d.uniform(-.1, .1))); curios.frond(g, V(at) + V((math.cos(a), math.sin(a), 0)) * r * .35 * t + V((0, 0, h * .9)), e, l * d.uniform(.75, 1.1) * (.8 + .25 * t), d, 9, d.uniform(.45, .75))
    g.done()


def broadleaf(at, r, h, n, l, seed, mat=None):
    """A pot with long stalks and broad ribbed leaves."""
    g = Geo('camp_broadleaf'); d = random.Random(seed); pot(g, T(at), r, h, mat); st = curios.leafcell('stem')
    for i in range(n):
        a = i * 2.39996 + d.uniform(-.2, .2); t = (i + .5) / n; e = V((math.cos(a), math.sin(a), 0)); o = V(at) + V((0, 0, h * .88)) + e * r * .3; tip = o + e * l * (.25 + .55 * t) + V((0, 0, l * (1.15 - .75 * t))); mid = o.lerp(tip, .5) + V((0, 0, l * .10)) - e * l * .05; b = len(g.uv)
        g.tube(smooth([o, mid, tip], 3), lambda q: .0048 - .0022 * q, flora(), 4); g.uv[b:] = [((st[0] + st[2]) / 2, (st[1] + st[3]) / 2)] * (len(g.uv) - b); f = (e + V((d.uniform(-.3, .3), d.uniform(-.3, .3), -.25))).normalized(); L = l * d.uniform(.42, .60); W = L * .26
        g.leaf([tip, tip + f * L * .25 + V((0, 0, L * .07)), tip + f * L * .52 + V((0, 0, L * .05)), tip + f * L * .78 - V((0, 0, L * .06)), tip + f * L * .96 - V((0, 0, L * .22))], lambda q: W * (.10 + math.sin(math.pi * (q * .86 + .10)) ** .7) if q < .99 else .0005, V((0, 0, 1)) + e * .3, flora(), .22, cell=curios.leafcell(('leaf0', 'leaf1')[i % 2]))
    g.done()


def rope_coil(at, r, turns, t=.011, layers=2, seed=1, tail=None):
    """A coil of laid rope lying on the ground."""
    b = Bag('camp_rope', rope()); d = np.random.default_rng(seed); n = 26 * turns * layers; a = np.linspace(0, turns * layers * TAU, n); k = a / TAU; lay_ = np.floor(k / turns); q = (k / turns) % 1; R = r * (.62 + .38 * np.where(lay_ % 2 == 0, q, 1 - q)) + .006 * np.sin(a * 1.7)
    p = np.stack([at[0] + R * np.cos(a), at[1] + R * np.sin(a), at[2] + t * .8 + lay_ * t * 1.75 + .004 * np.sin(a * 2.3) + .0], -1)
    if tail is not None: p = np.vstack([p, line([p[-1], *tail], 26)[1:]])
    f = line(p); m = int(f.length / .058); p = f(np.linspace(0, 1, m)); b.tube(p, t, 5); b.done()


def rivets(g, pts, mat, r=.0085):
    """Domed heads: pts [(place, the way it faces)]"""
    for p, d in pts:
        with g.at(aim(p, d)): g.lathe([(r, -.001), (r * .78, r * .50), (0, r * .78)], mat, 5)
