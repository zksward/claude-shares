"""Textiles and arms of the castle chamber: three tapestries, four banners, carpet, matting, and the armoury on the left wall.
Everything on a wall is modelled facing -Y with the wall at y = 0 (u to the right, z up), then turned to its wall.
Pictures come from hangings_art.py. Run: python hangings.py view[,view] [samples] [exposure]"""
import math
import os
import random
import sys

import place  # noqa: F401
import numpy as np
from mathutils import Matrix, Vector

import kit
import m3
import palette
from curios_geo import Geo, aim, smooth

A = os.path.join(m3.OWN, 'hangings')
V = Vector
N = 1024
SHEET = {'horn': (768, 0, 896, 256), 'wood': (896, 0, 1024, 256), 'steel': (512, 768, 768, 1024), 'banner0': (0, 0, 256, 512), 'banner1': (256, 0, 512, 512), 'banner2': (512, 0, 768, 512),
         'shield6': (768, 256, 1024, 512), **{f'shield{i}': (256 * (i % 4), 512 + 256 * (i // 4), 256 * (i % 4) + 256, 768 + 256 * (i // 4)) for i in range(6)}}


def wall(name):
    """Room frame of a wall: u runs to the right as you face it, -y comes out into the room."""
    ex, ey, o = {'left': ((0, 1, 0), (-1, 0, 0), (-5.2, 0, 0)), 'front': ((1, 0, 0), (0, 1, 0), (0, 6.2, 0)), 'back': ((-1, 0, 0), (0, -1, 0), (0, -6.6, 0)), 'right': ((0, -1, 0), (1, 0, 0), (5.2, 0, 0))}[name]
    return Matrix(((ex[0], ey[0], 0, o[0]), (ex[1], ey[1], 0, o[1]), (0, 0, 1, 0), (0, 0, 0, 1)))


def at(x, y, z): return Matrix.Translation((x, y, z))


def uv(cell, u, v, e=2.5):
    """u, v 0..1 (v up) inside one part of the heraldry sheet."""
    x0, y0, x1, y1 = SHEET[cell]
    return ((x0 + e + u * (x1 - x0 - 2 * e)) / N, 1 - (y1 - e - v * (y1 - y0 - 2 * e)) / N)


# ---- materials -------------------------------------------------------------------------------------------------

def woven(n): return m3.image(f'hangings_{n}', f'{A}/{n}.png', nor=f'{A}/{n}_nor.png', rough=.94, sheen=.08, bump=.9)
def estate(): return m3.image('hangings_estate', f'{A}/estate.png', nor=f'{A}/estate_nor.png', rough=.72, sheen=.25, bump=.8)
def painted(): return m3.image('hangings_heraldry', f'{A}/heraldry.png', nor=f'{A}/heraldry_nor.png', rough=.62, bump=.9)
def cloth(): return m3.image('hangings_banner', f'{A}/heraldry.png', nor=f'{A}/heraldry_nor.png', rough=.88, sheen=.12, bump=.9)
def rushes(): return m3.tile('hangings_rush', f'{A}/rushes', .64, rough=.82, bump=1.0)
def thread(): return m3.solid('hangings_gold_thread', (.34, .205, .075), .55, sheen=.2)
def wool(): return m3.solid('hangings_warp', (.24, .185, .115), .95)
def red_wool(): return m3.solid('hangings_red_wool', (.17, .026, .022), .92, sheen=.15)
def leather(): return m3.solid('hangings_strap', (.075, .038, .020), .55)
def blade(): return m3.image('hangings_blade', f'{A}/heraldry.png', nor=f'{A}/heraldry_nor.png', rough=.36, metal=1.0, tint=(1.55, 1.52, 1.45), bump=.9)
def on_steel(pts, k=0.0):
    """Lay points (x across, z along) on the forged corner of the sheet."""
    x0, x1, z0, z1 = min(p[0] for p in pts), max(p[0] for p in pts), min(p[2] for p in pts), max(p[2] for p in pts)
    return [uv('steel', k + (1 - k) * (p[0] - x0) / max(.05, x1 - x0) if k < .6 else (p[0] - x0) / max(.08, x1 - x0), (p[2] - z0) / max(.12, z1 - z0)) for p in pts]


def binding(): return m3.solid('hangings_binding', (.070, .045, .028), .9)


# ---- cloth -----------------------------------------------------------------------------------------------------

def grid(g, P, mat, T=None, flip=False):
    """P[i][j] with i to the right and j upward faces the reader (-Y)."""
    nu, nv = len(P), len(P[0])
    f = [(i * nv + j, (i + 1) * nv + j, (i + 1) * nv + j + 1, i * nv + j + 1) for i in range(nu - 1) for j in range(nv - 1)]
    g.add([p for r in P for p in r], [q[::-1] for q in f] if flip else f, mat, [t for r in T for t in r] if T else None, crease=75)


def fringe(g, edge, mat, rnd, l=.07, gap=.010, w=.0032, twist=True):
    """Bunches of thread under `edge`, a function of 0..1 along the hem; each hangs plumb and a little askew."""
    pts = [V(edge(i / 60)) for i in range(61)]
    L = sum((b - a).length for a, b in zip(pts, pts[1:])); n = int(L / gap)
    for k in range(n):
        p = V(edge((k + rnd.uniform(.2, .8)) / n)); q = l * rnd.uniform(.82, 1.08); s = rnd.gauss(0, .10); d = rnd.uniform(-.004, .004)
        t = (V(edge(min(1, (k + 1) / n))) - V(edge(k / n))).normalized()
        c = [p + V((0, 0, .003)), p + t * (s * q * .5) + V((0, -.002 + d, -q * .5)), p + t * (s * q + d) + V((0, d, -q))]
        r = [w * .55, w, w * .75]
        v = [c[i] + o * r[i] for i in range(3) for o in (-t, V((0, -1, 0)) * .8, t)]
        g.add(v, [(0, 1, 4, 3), (1, 2, 5, 4), (3, 4, 7, 6), (4, 5, 8, 7)], mat, crease=170)


def pole(M, u0, u1, z, out, mat, r=.017, brackets=(.12, .12), finial=True):
    """An iron or oak pole on two wall brackets, with a spearhead bud at each end."""
    iron = palette.iron()
    g = Geo('hangings_pole')
    with g.at(M):
        n = 10
        g.tube([(u0 + (u1 - u0) * i / 8, -out, z + (.0 if mat is iron else .002 * math.sin(i * 1.3))) for i in range(9)], r, mat, n)
        for u, s in ((u0, -1), (u1, 1)):
            if finial:
                with g.at(at(u, -out, z) @ Matrix.Rotation(s * math.pi / 2, 4, 'Y')):
                    g.lathe([(r, 0), (r * 1.7, .004), (r * 1.7, .014), (r * .9, .022), (r * 1.1, .03), (r * 1.95, .055), (r * 1.5, .080), (r * .5, .105), (0, .118)], iron, 10)
        for u in (u0 + brackets[0], u1 - brackets[1]):
            g.box((u - .022, -.008, z - .11), (u + .022, 0, z + .05), iron, .002, 'Y')
            g.tube(smooth([(u, -.004, z - .085), (u, -out * .55, z - .07), (u, -out, z - r - .012), (u, -out - r - .010, z - .004), (u, -out - r - .006, z + .016)], 4), lambda t: .0085 - .003 * t, iron, 6)
            for q in (-.095, .035):
                with g.at(aim((u, -.008, z + q), (0, -1, 0))): g.lathe([(.008, 0), (.0055, .004), (0, .0055)], iron, 6)
    return g.done()


def hanging(name, M, u0, u1, z0, z1, mat, seed, tabs=15, out=.075, folds=1.0, T=lambda s, t: (s, t), poles=None, ring=False, fr=None, tab_mat=None, nx=None, nz=16, pole_r=.017, trim=None):
    """A heavy cloth hung from a pole by loops: long soft folds that start at the loops, slack between them, edges that fall back to the wall.
    T maps (s, t) 0..1, t upward, to the picture."""
    rnd = random.Random(seed); w, h = u1 - u0, z1 - z0; nx = nx or (tabs - 1) * 4
    ph = [rnd.uniform(0, math.tau) for _ in range(8)]; load = [rnd.uniform(.6, 1.4) for _ in range(tabs)]

    def C(s, t):
        d = 1 - t; k = s * (tabs - 1); i = min(tabs - 2, int(k)); f = k - i
        slack = math.sin(math.pi * f) ** 2 * (load[i] + load[i + 1]) / 2
        wv = .50 * math.sin(s * w * 4.1 + ph[0] + .5 * d * math.sin(ph[1])) + .42 * math.sin(s * w * 8.7 + ph[2] - .8 * d) + .36 * math.sin(s * w * 15.5 + ph[3] + 1.1 * d) * (.55 + .45 * math.sin(s * w * 2.9 + ph[6]))
        y = folds * (.020 * wv * (.45 + .75 * d) + .016 * slack * math.exp(-d * 5)) + .012 * d * d
        e = max(0, abs(2 * s - 1) - .93) / .07
        y -= .016 * e * e * (.35 + d) + .006 * math.exp(-t * 18) * math.sin(s * w * 9 + ph[4])
        z = z0 + t * h - .013 * slack * math.exp(-d * 9) * folds + (.007 * math.sin(s * w * 2.3 + ph[5]) + .003 * math.sin(s * w * 11 + ph[6])) * d
        u = u0 + s * w + (.006 * math.sin(t * 5 + ph[7]) + .004 * math.sin(t * 11 + ph[1])) * (2 * s - 1) - .008 * (2 * s - 1) * d
        return V((u, -out + .010 - y, z))
    S = [i / nx for i in range(nx + 1)]
    R = sorted({round(1 - (j / nz) ** 1.25, 5) for j in range(nz + 1)})
    g = Geo(name, vert=False)
    with g.at(M): grid(g, [[C(s, t) for t in R] for s in S], mat, [[T(s, t) for t in R] for s in S])
    g.done()
    g = Geo(name + '_edge'); th = V((0, .007, 0))
    with g.at(M):  # the edges turn back: a cloth as thick as a finger is wide has sides
        for a, sd in ((0, 0), (1, 1)):
            P = [[C(a, t) + th, C(a, t)] for t in R] if not sd else [[C(a, t), C(a, t) + th] for t in R]
            v = [p for r in P for p in r]; f = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(R) - 1)]
            g.add(v, f, trim or mat, None if trim else [T(abs(a - .004), t) for t in R for _ in (0, 1)], crease=75)
        for t0, up in ((0, 0), (1, 1)):
            v = [p for s in S for p in (C(s, t0), C(s, t0) + th)]; f = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(S) - 1)]
            g.add(v, [q[::-1] for q in f] if up else f, trim or mat, None if trim else [T(s, abs(t0 - .004)) for s in S for _ in (0, 1)], crease=75)
    g.done()
    if trim:  # a woven braid sewn on, right at the edge
        g = Geo(name + '_braid'); f3 = V((0, -.0035, 0)); b = .026; q = [b / w, b / h]
        runs = [([(a, t) for t in R], [(abs(a - q[0]), t) for t in R], a > .5) for a in (0, 1)] + [([(s, a) for s in S], [(s, abs(a - q[1])) for s in S], a < .5) for a in (0, 1)]
        with g.at(M):
            for o_, i_, fl in runs:
                lift = f3 if o_[0][0] == o_[-1][0] else f3 * 1.5
                v = [p for a, c in zip(o_, i_) for p in (C(*a) + lift, C(*c) + lift)]; ff = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(len(o_) - 1)]
                g.add(v, ff if fl else [k[::-1] for k in ff], trim, crease=75)
        g.done()
    pz, pm = z1 + (.052 if ring else .062), poles or palette.iron()
    pole(M, u0 - .075, u1 + .075, pz, out, pm, pole_r)
    g = Geo(name + '_loops')
    with g.at(M):
        for i in range(tabs):
            s = i / (tabs - 1); s = min(1 - .022 / w, max(.022 / w, s)); p = C(s, 1); tw = rnd.uniform(-.004, .004)
            if ring:
                r0 = .030; c = V((p.x, -out, pz + pole_r - r0 + .004)); a0 = rnd.uniform(-.25, .25)
                g.tube([c + V((math.sin(a0) * math.cos(q) * r0, math.cos(q) * r0, math.sin(q) * r0)) for q in np.linspace(0, math.tau, 13)[:-1]], .0028, palette.brass(), 4, closed=True)
                g.tube([p + V((0, .003, -.006)), p + V((0, -.001, .012)), c + V((0, 0, -r0 - .001))], .0022, thread(), 4)
            else:
                hw = .021; r1 = pole_r + .004
                path = [(p.y - .003, p.z - .035), (p.y - .004, p.z + .004), (-out - r1, pz - .008)] + [(-out - r1 * math.cos(q), pz + r1 * math.sin(q)) for q in np.linspace(.2, math.pi - .2, 6)] + [(-out + r1, pz - .008), (p.y + .008, p.z + .002)]
                v = [(p.x + tw * k + sd * hw * (1 - .10 * math.sin(k)), y, z) for k, (y, z) in enumerate(path) for sd in (-1, 1)]
                f = [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(len(path) - 1)]
                g.add(v, f, tab_mat or red_wool(), crease=80); g.add([V(q) + V((0, .003, 0)) for q in v], [q[::-1] for q in f], tab_mat or red_wool(), crease=80)
    g.done()
    if fr:
        g = Geo(name + '_fringe')
        with g.at(M): fringe(g, lambda s: C(s, 0) + V((0, .002, 0)), fr[0], rnd, *fr[1:])
        g.done()
    return C


def tapestries():
    hanging('hangings_big', wall('left'), 2.42, 5.70, .96, 3.24, woven('big'), 3, tabs=16, poles=palette.oak_carved(), pole_r=.021, folds=2.8, out=.115, fr=(wool(), .045, .0095, .0028))
    hanging('hangings_front', wall('front'), 2.32, 4.77, .96, 3.24, woven('front'), 11, tabs=13, folds=2.7, out=.112, poles=palette.iron(), tab_mat=m3.solid('hangings_blue_tab', (.03, .045, .085), .92), fr=(wool(), .045, .0095, .0028))
    w, h = 1.86, 2.50
    hanging('hangings_estate', wall('back'), -3.5 - w / 2, -3.5 + w / 2, .98, .98 + h, estate(), 5, tabs=13, folds=3.0, out=.118, T=lambda s, t: ((s - .5) * w / .62, (t - .56) * h / .93), poles=palette.iron(), ring=True,
            fr=(thread(), .080, .0050, .0025), trim=thread())


def banner(M, u, z1, w, h, art, seed, tail=False, out=.415):
    """A gonfalon on its own cross-bar, held off the shaft (which stands out .22) by a wrought bracket."""
    rnd = random.Random(seed); iron = palette.iron(); ph = [rnd.uniform(0, 6.28) for _ in range(6)]
    nx, nz = 16, 18

    def C(s, t):
        d = 1 - t; q = 2 * s - 1
        y = .038 * math.sin(s * 9.5 + ph[0] + .5 * d) * (.25 + .9 * d) + .022 * math.sin(s * 17 + ph[1] - 1.2 * d) * (.4 + .6 * d) + .010 * math.sin(d * 5 + ph[2]) * d
        up = 0
        if tail and d > .72: up = (d - .72) / .28 * h * .24 * (1 - abs(q)) ** 1.0
        return V((u + q * w / 2 * (1 - .035 * d - .015 * math.sin(d * 4 + ph[3])), -out - y - .010 * d, z1 - d * h + up - .006 * math.sin(math.pi * ((s * 6) % 1)) * math.exp(-d * 12)))

    def tx(s, t):
        d = 1 - t
        if tail and d > .72: d -= (d - .72) / .28 * .24 * (1 - abs(2 * s - 1))
        return uv(f'banner{art}', s, 1 - d)
    S = [i / nx for i in range(nx + 1)]; R = [j / nz for j in range(nz + 1)]
    P = [[C(s, t) for t in R] for s in S]; T = [[tx(s, t) for t in R] for s in S]
    g = Geo('hangings_banner', vert=False)
    with g.at(M): grid(g, P, cloth(), T)
    g.done()
    g = Geo('hangings_banner_back')
    with g.at(M):
        grid(g, [[p + V((0, .004, 0)) for p in r] for r in P], cloth(), T, flip=True)
        # hems: a cord along both sides and the foot, a sleeve over the bar
        gold = thread()
        for s in (0, 1): g.tube([C(s, t) + V((0, .002, 0)) for t in R[::2]], .0048, gold, 5)
        g.tube([C(s, 0) + V((0, .002, 0)) for s in S], .0048, gold, 5)
        for i in range(6):
            s = (i + .5) / 6; c = C(s, 1); bz = z1 + .034
            v = []; pth = [(-out - .003, c.z - .03), (-out - .016, bz - .006)] + [(-out - .0165 * math.cos(q), bz + .0165 * math.sin(q)) for q in np.linspace(.4, math.pi - .4, 5)] + [(-out + .016, bz - .006), (-out + .005, c.z - .03)]
            for y, z in pth: v += [(c.x - .026, y, z), (c.x + .026, y, z)]
            f = [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(len(pth) - 1)]
            m = (red_wool(), m3.solid('hangings_blue_tab', (.03, .045, .085), .92), m3.solid('hangings_green_tab', (.035, .06, .025), .92))[art]
            g.add(v, f, m, crease=80); g.add([V(p) + V((0, .002, 0)) for p in v], [q[::-1] for q in f], m, crease=80)
    g.done()
    g = Geo('hangings_banner_iron')
    with g.at(M):
        bz = z1 + .034
        g.tube([(u - w / 2 - .06, -out, bz), (u + w / 2 + .06, -out, bz)], .0115, iron, 8)
        for s in (-1, 1):
            with g.at(at(u + s * (w / 2 + .06), -out, bz) @ Matrix.Rotation(s * math.pi / 2, 4, 'Y')): g.lathe([(.0115, 0), (.018, .003), (.018, .010), (.010, .015), (.020, .034), (.013, .056), (0, .078)], iron, 8)
        g.box((u - .03, -.232, bz - .30), (u + .03, -.2195, bz + .09), iron, .002, 'Y')  # plate on the shaft
        for q in (-.26, .05):
            with g.at(aim((u, -.232, bz + q), (0, -1, 0))): g.lathe([(.011, 0), (.008, .005), (0, .007)], iron, 6)
        g.tube([(u, -.225, bz + .012), (u, -out - .012, bz + .022)], .010, iron, 6)  # arm, strut and curl
        g.tube(smooth([(u, -.23, bz - .24), (u, -.29, bz - .19), (u, -.36, bz - .07), (u, -.39, bz + .012)], 4), .0075, iron, 6)
        c = V((u, -.285, bz - .055)); g.tube([c + V((0, math.cos(a) * r, math.sin(a) * r)) for a, r in zip(np.linspace(-.6, 7.5, 20), np.linspace(.048, .010, 20))], .0045, iron, 5)
    g.done()
    g = Geo('hangings_banner_tassel')
    with g.at(M):
        gold = thread()
        for s in (-1, 1):  # a cord from each end of the bar with its tassel, and one at each lower corner
            a = V((u + s * (w / 2 + .035), -out, z1 + .034)); dr = .30 + .05 * rnd.random()
            g.tube([a + V((0, -.013, .004)), a + V((s * .003, -.016, -.05)), a + V((s * .006, -.012, -dr))], .0032, gold, 5)
            tassel(g, a + V((s * .006, -.012, -dr)), .085, gold, red_wool() if art == 0 else palette_tab(art))
            tassel(g, C(max(0, s), 0) + V((0, .002, .002)), .075, gold, gold)
        if tail is False: fringe(g, lambda s: C(s, 0) + V((0, .002, -.003)), gold, rnd, .050, .0085, .0036)
    g.done()


def palette_tab(a): return m3.solid('hangings_blue_tab', (.03, .045, .085), .92) if a == 1 else m3.solid('hangings_green_tab', (.035, .06, .025), .92)


def tassel(g, p, l, top, skirt):
    x, y, z = p
    g.lathe([(0, -.030), (.010, -.026), (.0135, -.015), (.009, -.004), (.003, .002), (0, .003)], top, 8, (x, y, z))
    g.lathe([(0, -l), (.017, -l), (.0175, -l * .8), (.013, -.045), (.008, -.029)], skirt, 10, (x, y, z), flute=.10)
    g.lathe([(.0095, -.034), (.0115, -.031), (.0095, -.028)], top, 8, (x, y, z))


def banners():
    L, R = wall('left'), wall('right')
    banner(L, 1.93, 4.00, .70, 1.32, 0, 1); banner(L, -2.33, 4.00, .70, 1.32, 1, 2)
    banner(R, -1.93, 4.00, .70, 1.40, 2, 3, tail=True); banner(R, 2.33, 4.00, .70, 1.40, 0, 4)


# ---- floor -----------------------------------------------------------------------------------------------------

def flat(name, M, hw, hh, z, mat, T, seed, edge_mat, wob=.004, step=.35, fr=None, bind=0.0):
    """Something thin on the floor, half sizes hw, hh: one clean face, edges that are not quite straight, sides."""
    rnd = random.Random(seed); ph = [rnd.uniform(0, 6.28) for _ in range(4)]
    W = lambda s, k: wob * (.6 * math.sin(s * 2.1 + ph[k]) + .4 * math.sin(s * 5.3 + ph[(k + 1) % 4]))
    nx, ny = max(2, round(2 * hw / step)), max(2, round(2 * hh / step)); q = []
    for i in range(nx): x = -hw + 2 * hw * i / nx; q.append((x, -hh + W(x, 0) * (i > 0)))
    for i in range(ny): y = -hh + 2 * hh * i / ny; q.append((hw + W(y, 1) * (i > 0), y))
    for i in range(nx): x = hw - 2 * hw * i / nx; q.append((x, hh + W(x, 2) * (i > 0)))
    for i in range(ny): y = hh - 2 * hh * i / ny; q.append((-hw + W(y, 3) * (i > 0), y))
    tx = (lambda x, y: T((x / hw + 1) / 2, (y / hh + 1) / 2)) if T else None
    g = Geo(name, vert=False)
    with g.at(M): g.add([(x, y, z) for x, y in q], [tuple(range(len(q)))], mat, [tx(min(hw, max(-hw, x)), min(hh, max(-hh, y))) for x, y in q] if T else None, flat=True)
    g.done()
    g = Geo(name + '_rim'); n = len(q); b = bind or .004
    with g.at(M):
        ox = [((x + b * (1 if x > hw - .02 else -1 if x < -hw + .02 else 0)), (y + b * (1 if y > hh - .02 else -1 if y < -hh + .02 else 0))) for x, y in q]
        v = [(x, y, z) for x, y in q] + [(x, y, z * (.9 if bind else .5)) for x, y in ox] + [(x + (x - a) * .15, y + (y - c) * .15, .0005) for (x, y), (a, c) in zip(ox, q)]
        g.add(v, [(i, k * n + i + n, k * n + (i + 1) % n + n, (i + 1) % n) if k == 0 else (n + i, 2 * n + i, 2 * n + (i + 1) % n, n + (i + 1) % n) for k in (0, 1) for i in range(n)], edge_mat, crease=80)
        if fr:
            mat2, l, gap = fr
            for s in (-1, 1):
                y = -hh + .01
                while y < hh - .01:
                    a = rnd.gauss(0, .16) + .25 * math.sin(y * 6 + s); ln = l * rnd.uniform(.75, 1.1)
                    for e in (-1, 1):
                        t = a + e * rnd.uniform(.03, .14); x0 = s * (hw + .001); pts = [(x0, y, z * .75), (x0 + s * ln * .45 * math.cos(t), y + ln * .45 * math.sin(t), .0045), (x0 + s * ln * math.cos(t * 1.4), y + ln * math.sin(t * 1.4), .0022)]
                        v = [(px, py + d * .0026 * (1, 1.1, .7)[k], pz) for k, (px, py, pz) in enumerate(pts) for d in (-1, 1)]
                        f = [(0, 1, 3, 2), (2, 3, 5, 4)]; g.add(v, [c[::-1] for c in f] if s > 0 else f, mat2, crease=170)
                    y += gap * rnd.uniform(.8, 1.25)
    return g.done()


def floors():
    flat('hangings_rug', at(.45, 1.9, 0) @ Matrix.Rotation(math.radians(-.7), 4, 'Z'), 1.7, 1.4, .0085, m3.image('hangings_rug', f'{A}/rug.png', nor=f'{A}/rug_nor.png', rough=.94, sheen=.12, bump=.9), lambda s, t: (.002 + s * .996, .002 + t * .996), 4,
         m3.solid('hangings_rug_edge', (.085, .016, .014), .95), fr=(wool(), .062, .0125))
    for k, (y0, y1, tw) in enumerate(((-6.05, -.35, .25), (-.12, 5.55, -.2))):
        flat(f'hangings_mat{k}', at(-3.6 + .012 * (k * 2 - 1), (y0 + y1) / 2, 0) @ Matrix.Rotation(math.radians(tw), 4, 'Z'), .575, (y1 - y0) / 2, .0078, rushes(), None, 9 + k, binding(), wob=.007, step=.45, bind=.020)
    # the runner that climbs the dais
    path = [(-5.66, .1875), (-5.40, .1872), (-5.225, .188), (-5.198, .185), (-5.187, .172), (-5.184, .10), (-5.180, .030), (-5.168, .012), (-5.14, .0082), (-4.70, .0076), (-4.05, .0076)]
    L = [0]
    for a, b in zip(path, path[1:]): L.append(L[-1] + math.dist(a, b))
    g = Geo('hangings_runner', vert=False); hw = .36; e = estate(); gold = thread()
    f = [(4 * i + k, 4 * i + k + 4, 4 * i + k + 5, 4 * i + k + 1) for i in range(len(path) - 1) for k in (0,)]
    wv = lambda i, s: s * (hw + .004 * math.sin(i * 1.7 + s))
    for lo, hi, m in ((-1, 1, e),):
        v = [(3.5 + wv(i, s), y, z) for i, (y, z) in enumerate(path) for s in (lo, hi)]; g.add(v, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(path) - 1)], m, [((s * hw) / .62 * 1.0, -l / .93) for l in L for s in (lo, hi)], crease=60)
    g.done()
    g = Geo('hangings_runner_braid')
    for s in (-1, 1):
        v = [(3.5 + wv(i, s) + s * d, y + (0 if k < 2 else .004 * (4 < i < 8) * -1), z + dz) for i, (y, z) in enumerate(path) for k, (d, dz) in enumerate(((0, .0004), (.014, .0014), (.030, .0004), (.031, -.0066)))]
        fc = [(4 * i + k, 4 * i + k + 1, 4 * i + k + 5, 4 * i + k + 4) for i in range(len(path) - 1) for k in range(3)]
        g.add(v, fc if s > 0 else [q[::-1] for q in fc], gold, crease=60)
    rnd = random.Random(3); y0 = path[-1][0]; x = 3.5 - hw - .02
    while x < 3.5 + hw + .02:
        t = rnd.gauss(0, .15); l = rnd.uniform(.045, .06); g.add([(x - .003, y0 - .003, .0072), (x + .003, y0 - .003, .0072), (x - .003 + l * math.sin(t), y0 + l, .0026), (x + .003 + l * math.sin(t), y0 + l, .0026)], [(0, 1, 3, 2)], gold, flat=True); x += .0072
    g.done()


# ---- arms ------------------------------------------------------------------------------------------------------

def plate(g, out, t, bev, mat, y=0.0, dull=0.0):
    """A forged blade: outline [(x, z)] anticlockwise seen from -Y, `t` thick in the middle, ground to an edge over `bev`."""
    n = len(out); P = [V((x, z)) for x, z in out]; ins = []
    for i in range(n):
        a, b = (P[i] - P[i - 1]).normalized(), (P[(i + 1) % n] - P[i]).normalized()
        na, nb = V((-a.y, a.x)), V((-b.y, b.x)); m = na + nb; m = m / max(.55, m.length_squared / 2) if m.length > .2 else na
        ins.append(P[i] + m * bev)
    v = [(p.x, y - t / 2, p.y) for p in ins] + [(p.x, y - dull / 2, p.y) for p in P] + [(p.x, y + dull / 2, p.y) for p in P] + [(p.x, y + t / 2, p.y) for p in ins]
    f = [tuple(range(n)), tuple(3 * n + i for i in range(n - 1, -1, -1))]
    for k in ((0, 1, 2) if dull else (0, 2)): f += [(k * n + i, (k + 1) * n + i, (k + 1) * n + (i + 1) % n, k * n + (i + 1) % n) for i in range(n)]
    if not dull: f = f[:2] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)] + [(n + i, 3 * n + i, 3 * n + (i + 1) % n, n + (i + 1) % n) for i in range(n)]
    g.add(v, f, mat, on_steel(v), flat=True)


def shaft(g, l, r, wood, iron, rnd):
    bow = rnd.uniform(-.004, .004)
    g.tube([(bow * math.sin(math.pi * k / 6), 0, .10 + (l - .10) * k / 6) for k in range(7)], lambda t: r * (1.04 - .10 * t), wood, 8)
    g.lathe([(0, 0), (.006, .012), (r * 1.12, .055), (r * 1.14, .13), (r * 1.02, .135)], iron, 8)


def langets(g, z, r, iron, l=.34):
    for s in (-1, 1):
        g.box((-.010, s * (r + .003) - .003, z - l), (.010, s * (r + .003) + .003, z), iron, .0015)
        for k in range(3):
            with g.at(aim((0, s * (r + .006), z - l * (.12 + .36 * k)), (0, s, 0))): g.lathe([(.005, 0), (.0035, .003), (0, .004)], iron, 5)


def socket(g, z, r, mat, l=.10): g.lathe([(r * 1.02, z - .012), (r * 1.20, z - .008), (r * 1.20, z + .004), (r * 1.12, z + .01), (r * .95, z + l * .8), (r * .62, z + l), (0, z + l + .002)], mat, 10)


def spike(g, z, l, w, mat):
    """A four-edged thrusting point."""
    v = [(-w * .7, 0, z), (0, -w * .7, z), (w * .7, 0, z), (0, w * .7, z), (-w, 0, z + l * .12), (0, -w * .9, z + l * .12), (w, 0, z + l * .12), (0, w * .9, z + l * .12), (0, 0, z + l)]
    g.add(v, [(k, (k + 1) % 4, 4 + (k + 1) % 4, 4 + k) for k in range(4)] + [(4 + k, 4 + (k + 1) % 4, 8) for k in range(4)], mat, on_steel(v), flat=True)


arc = lambda pts, n=5: [(p.x, p.z) for p in smooth([(x, 0, z) for x, z in pts], n)]


def halberd(g, rnd, l=2.02, kind=0):
    s, i = blade(), palette.iron(); r = .0175
    langets(g, l, r, i); socket(g, l, r, i, .16)
    z = l + .05
    if kind == 0:  # crescent axe, beak behind
        plate(g, [(.012, z - .035), (.05, z - .045)] + arc([(.075, z - .058), (.120, z - .100), (.158, z - .165)]) + arc([(.186, z - .115), (.206, z - .045), (.211, z + .02), (.202, z + .09), (.180, z + .155), (.150, z + .200)], 3) + arc([(.126, z + .125), (.095, z + .075), (.07, z + .055)])[:-1] + [(.05, z + .045), (.012, z + .045)], .011, .012, s)
        plate(g, [(-.012, z + .035), (-.05, z + .03)] + arc([(-.07, z + .032), (-.13, z + .012), (-.185, z - .06)])[:-1] + [(-.187, z - .068)] + arc([(-.175, z - .045), (-.12, z - .022), (-.06, z - .028)])[1:] + [(-.012, z - .03)], .010, .007, s)
    else:  # straight, slanting edge and a square lug
        plate(g, [(.012, z - .05), (.06, z - .06), (.10, z - .115), (.170, z - .165), (.178, z - .15), (.150, z + .10), (.143, z + .115), (.09, z + .075), (.05, z + .06), (.012, z + .06)], .011, .012, s)
        plate(g, [(-.012, z + .03), (-.06, z + .03), (-.10, z + .045), (-.155, z + .005), (-.10, z - .012), (-.06, z - .03), (-.012, z - .03)], .010, .007, s)
    for dz in (-.02, .025):
        for q in (-1, 1):
            with g.at(aim((.045, q * .0055, z + dz), (0, q, 0))): g.lathe([(.006, 0), (.004, .003), (0, .004)], i, 5)
    spike(g, l + .15, .34, .013, s)
    shaft(g, l, r, palette.oak_carved(), i, rnd)


def glaive(g, rnd, l=1.92, L=.52, hook=True):
    s, i = blade(), palette.iron(); r = .0175; langets(g, l, r, i, .28); socket(g, l, r, i, .09)
    z = l + .075
    o = [(-.016, z), (.018, z), (.030, z + .02)] + arc([(.040, z + .04), (.058, z + L * .45), (.052, z + L * .75), (-.020, z + L)], 6)
    o += arc([(-.022, z + L * .97), (-.012, z + L * .72), (-.018, z + L * .42)], 4) + ([(-.050, z + L * .40), (-.056, z + L * .385), (-.024, z + L * .30)] if hook else []) + [(-.022, z + .05)]
    plate(g, o, .010, .010, s); shaft(g, l, r, palette.oak_carved(), i, rnd)
    g.lathe([(.020, z - .012), (.026, z - .006), (.026, z + .004), (.012, z + .010)], i, 10)


def pike(g, rnd, l=2.72):
    s, i = blade(), palette.iron(); r = .0165; langets(g, l, r, i, .40); socket(g, l, r, i, .11); z = l + .10; w = .026; h = .25
    v = [(-.007, 0, z), (0, -.006, z), (.007, 0, z), (0, .006, z), (-w, 0, z + h * .28), (0, -.0075, z + h * .28), (w, 0, z + h * .28), (0, .0075, z + h * .28), (0, 0, z + h)]
    g.add(v, [(k, (k + 1) % 4, 4 + (k + 1) % 4, 4 + k) for k in range(4)] + [(4 + k, 4 + (k + 1) % 4, 8) for k in range(4)], s, on_steel(v), flat=True); shaft(g, l, r, palette.oak_carved(), i, rnd)


def tassel_ring(g, l, r, mat, rnd):
    """A band of wool under the head, against the rain."""
    g.lathe([(r * 1.0, l - .135), (r * 1.9, l - .13), (r * 1.7, l - .09), (r * 1.25, l - .055), (r * 1.0, l - .05)], mat, 14, flute=.13)


def sword(g, rnd, L=.93, pom=0, sheath=False, grip=None):
    """Hand and a half. The middle of the cross is the origin, the blade points down (-Z), its flat faces -Y."""
    s, brass_ = blade(), palette.steel() if pom != 1 else palette.brass()
    W = lambda t: .0265 * (1 - .42 * t ** 1.2) if t < .93 else .0265 * .60 * max(0, (1 - t) / .07) ** .6
    if not sheath:
        v, f = [], []; ts = [0, .1, .25, .45, .65, .8, .93, .97]
        for t in ts:
            w = W(t); th = .0033 * (1 - .4 * t); ful = .0009 if t < .62 else 0; z = -t * L; q = [(-w, 0), (-w * .62, -th), (-w * .22, -th + ful * 1.8), (w * .22, -th + ful * 1.8), (w * .62, -th), (w, 0)]
            v += [(x, y, z) for x, y in q] + [(x, -y, z) for x, y in q[-2:0:-1]]
        n = 10
        for i in range(len(ts) - 1): f += [((i + 1) * n + k, (i + 1) * n + (k + 1) % n, i * n + (k + 1) % n, i * n + k) for k in range(n)]
        v.append((0, 0, -L)); f += [((len(ts) - 1) * n + (k + 1) % n, (len(ts) - 1) * n + k, len(v) - 1) for k in range(n)]
        g.add(v, [q[::-1] if len(q) == 3 else q for q in f], s, on_steel(v), crease=14)
    else:
        lt = leather(); prof = [(-t * (L + .02), .031 * (1 - .32 * t), .0095 * (1 - .25 * t)) for t in np.linspace(0, 1, 7)]
        def ov(ps, m, n=12):
            v = [(w * math.cos(a), d * math.sin(a), z) for z, w, d in ps for a in np.arange(n) * math.tau / n]
            g.add(v, [((i + 1) * n + k, (i + 1) * n + (k + 1) % n, i * n + (k + 1) % n, i * n + k) for i in range(len(ps) - 1) for k in range(n)] + [tuple((len(ps) - 1) * n + k for k in range(n - 1, -1, -1))], m, crease=50)
        ov(prof, lt)
        for z0, z1 in ((-.002, -.055), (-.24, -.262), (-L + .10, -L - .028)):
            k0, k1 = -z0 / (L + .02), -z1 / (L + .02); ov([(z0, .0335 * (1 - .32 * k0), .0118 * (1 - .25 * k0)), ((z0 + z1) / 2, .0338 * (1 - .32 * (k0 + k1) / 2), .012 * (1 - .25 * (k0 + k1) / 2)), (z1, .0335 * (1 - .32 * k1) * (1 if z1 > -.8 else .7), .0118 * (1 - .25 * k1))], palette.brass())
    # cross: straight and swelling, or drooping towards the blade
    d = (0, .022, .012)[pom]; c = [(x, 0, -d * abs(x / .11) ** 2 + .006) for x in np.linspace(-.112, .112, 9)]
    g.tube(c, lambda t: .0062 + .0032 * abs(2 * t - 1) ** 3, brass_, 6)
    g.box((-.017, -.0095, -.010), (.017, .0095, .018), brass_, .003)
    lg = .215; gm = grip or leather(); m = 15; prof = []
    for k in range(m + 1):
        t = k / m; prof.append(((.0128 + .0035 * math.exp(-((t - .42) / .16) ** 2)) * (1 - .22 * t) + (.0011 if k % 2 else 0), .016 + t * lg))
    g.lathe(prof, gm, 9, squash=.78); z = .016 + lg
    for q in (.0, .47): g.lathe([(.0125, .018 + q * lg), (.0168 * (1 - .15 * q), .021 + q * lg), (.0168 * (1 - .15 * q), .026 + q * lg), (.0125, .029 + q * lg)], brass_, 9, squash=.8)
    if pom == 0:  # wheel
        with g.at(at(0, 0, z + .024) @ Matrix.Rotation(math.pi / 2, 4, 'X')): g.lathe([(0, -.0145), (.012, -.0145), (.0145, -.010), (.024, -.0085), (.027, -.004), (.027, .004), (.024, .0085), (.0145, .010), (.012, .0145), (0, .0145)], brass_, 18)
    elif pom == 1: g.lathe([(.009, z - .002), (.015, z + .006), (.0215, z + .026), (.019, z + .046), (.009, z + .056), (.006, z + .062), (0, z + .063)], brass_, 8, flat=True)
    else: g.lathe([(.009, z - .002), (.013, z + .004), (.022, z + .018), (.0245, z + .030), (.020, z + .043), (.008, z + .050), (0, z + .052)], brass_, 14)


def mace(g, rnd):
    i, s = palette.iron(), blade()
    g.tube([(0, 0, -.60), (0, 0, -.40), (0, 0, 0)], .0095, i, 8); g.lathe([(0, -.625), (.012, -.62), (.017, -.605), (.012, -.592), (.0095, -.59)], i, 10)
    g.lathe([(.0105, -.585), (.0135, -.57), (.0140, -.50), (.0135, -.43), (.0105, -.42)], leather(), 9); g.lathe([(.0095, -.415), (.020, -.41), (.020, -.402), (.0095, -.398)], i, 10)
    g.lathe([(.0095, -.02), (.016, -.012), (.016, .13), (.010, .145), (.013, .155), (.006, .175), (0, .19)], palette.steel(), 10)
    for k in range(7):
        with g.at(Matrix.Rotation(k * math.tau / 7 + .2, 4, 'Z')): plate(g, [(.014, .0), (.026, .008), (.040, .045), (.056, .066), (.040, .092), (.027, .122), (.014, .130)], .006, .004, s)


def half(y):
    """Half width of a heater shield at y, 0 at the top and 1 at the point (as in hangings_art)."""
    if y < .30: return 1.0
    q = (y - .30) / .70
    return math.sqrt(max(0, 1 - q * q)) * .55 + .45 * (1 - q ** 1.5)


def shield(M, k, w=.54, h=.66, seed=0, rim='leather', straps=True):
    """A painted lime-wood board, bent like a roof tile, gessoed and rimmed; hung so that its top leans out a little."""
    g = Geo('hangings_shield'); rnd = random.Random(seed); R = .62; mat = painted()
    ph = [rnd.uniform(0, 6.28) for _ in range(3)]
    ys = [0, .08, .18, .30, .42, .54, .66, .77, .87, .94, .985]; nx = 10

    def S(x, y, d=0.0):  # x -1..1 of the full width, y 0..1 downward
        a = x * w / 2 / R; dent = .0018 * math.sin(x * 5 + ph[0]) * math.sin(y * 7 + ph[1])
        return V(((R - d) * math.sin(a), -((R - d) * math.cos(a) - R * math.cos(w / 2 / R)) - .016 + dent, -y * h))
    top = lambda x: -.030 * (1 - abs(x)) ** 2 * 0 + .018 * (1 - x * x)
    P = lambda x, y, d=0.0: S(x, y, d) + V((0, 0, top(x) * max(0, 1 - y / .3)))
    c = f'shield{k}'
    with g.at(M):
        for d, fl in ((0.0, False), (.013, True)):
            v, t, f = [], [], []
            for y in ys:
                for i in range(nx + 1):
                    x = (2 * i / nx - 1) * half(y); v.append(P(x, y, d)); t.append(uv(c, (x + 1) / 2, 1 - y) if not fl else uv('wood', (x + 1) / 2, 1 - y))
            v.append(P(0, 1, d)); t.append(uv(c, .5, .002) if not fl else uv('wood', .5, 0)); n = nx + 1
            for j in range(len(ys) - 1): f += [((j + 1) * n + i, (j + 1) * n + i + 1, j * n + i + 1, j * n + i) for i in range(nx)]
            f += [(len(v) - 1, (len(ys) - 1) * n + i + 1, (len(ys) - 1) * n + i) for i in range(nx)]
            g.add(v, [q[::-1] for q in f] if fl else f, mat, t, crease=75)
        ring = [(2 * i / 10 - 1, 0) for i in range(10)] + [(half(y), y) for y in (0, .1, .2, .3, .4, .5, .6, .7, .79, .87, .93, .975)] + [(0, 1.003)] + [(-half(y), y) for y in (.975, .93, .87, .79, .7, .6, .5, .4, .3, .2, .1)]
        Q = [P(x, y, .0065) for x, y in ring]; rm = leather() if rim == 'leather' else palette.iron()
        n = len(Q); v, f = [], []
        for i, p in enumerate(Q):
            t = (Q[(i + 1) % n] - Q[i - 1]).normalized(); x, y = ring[i]; a = x * w / 2 / R; nn = V((math.sin(a), -math.cos(a), 0)); o = t.cross(nn).normalized(); o = o if o.dot(p - V((0, p.y, -h * .42))) > 0 else -o
            q = 1 + .10 * math.sin(i * 2.3 + ph[2]); v += [p - o * .017 * q - nn * -.0072, p - o * .015 * q + nn * .0102, p + o * .003 + nn * .0098, p + o * .0058 + nn * .003, p + o * .0055 - nn * .006, p - o * .010 - nn * .0095]
        m = 6
        for i in range(n): f += [(i * m + j, i * m + j + 1, ((i + 1) % n) * m + j + 1, ((i + 1) % n) * m + j) for j in range(m - 1)]
        cc = sum((V(v[q]) for q in f[1]), V()) / 4; nr = (V(v[f[1][1]]) - V(v[f[1][0]])).cross(V(v[f[1][2]]) - V(v[f[1][0]]))
        g.add(v, f if nr.y < 0 else [q[::-1] for q in f], rm, crease=50)
        for i in range(n):  # nails
            for e in ((0, .5) if i not in (9,) else (0,)):
                a, b = Q[i], Q[(i + 1) % n]; p = a.lerp(b, e); x = ring[i][0] + (ring[(i + 1) % n][0] - ring[i][0]) * e; an = x * w / 2 / R; nn = V((math.sin(an), -math.cos(an), 0)); inn = (V((0, p.y, -h * .42)) - p).normalized()
                with g.at(aim(p + nn * .0100 + inn * .0065, nn)): g.lathe([(.0042, 0), (.0028, .0022), (0, .0030)], palette.brass() if rim == 'leather' else palette.iron(), 5)
        if straps:  # hung by its own guige from an iron peg
            iron = palette.iron(); pz = .105; a, b = P(-.42, 0, .012), P(.42, 0, .012)
            for q in (a, b):
                g.tube([q + V((0, .006, -.05)), q + V((0, .006, .012)), q.lerp(V((0, -.030, pz)), .5) + V((0, .006, -.004)), V((math.copysign(.006, q.x), -.030, pz + .006))], .0058, leather(), 5, squash=.35)
            with g.at(aim((0, 0, pz), (0, -1, .12))): g.lathe([(.013, 0), (.013, .004), (.006, .008), (.006, .052), (.011, .056), (.011, .061), (0, .064)], iron, 7)
    return g.done()


def horn(M, seed=1, L=.52, r=.034, turn=1):
    """An ox horn for the hunt: brass at mouth, waist and tip, on a tooled strap over a peg."""
    g = Geo('hangings_horn'); br, lt, mat = palette.brass(), leather(), painted()
    n, m = 18, 12; ts = np.linspace(0, 1, n + 1); R = lambda t: .0065 + (r - .0065) * (1 - t) ** 1.15
    pts = [V((turn * (.23 * math.cos(math.pi * (1.02 - .98 * t)) + .02 * t), -.045 - .014 * math.sin(t * 3), -.20 * math.sin(math.pi * (.98 * t + .0)) ** .9 + .045 * t)) for t in ts]
    frames = []
    for i in range(n + 1):
        d = (pts[min(n, i + 1)] - pts[max(0, i - 1)]).normalized(); x = d.cross(V((0, 1, 0))).normalized(); frames.append((pts[i], x, d.cross(x), d))
    def rings(sel, rr, material, tx=None):
        v = [p + (x * math.cos(a) + y * math.sin(a)) * q for (p, x, y, d), q in zip(sel, rr) for a in np.linspace(0, math.tau, m + 1)]
        f = [(i * (m + 1) + k, i * (m + 1) + k + 1, (i + 1) * (m + 1) + k + 1, (i + 1) * (m + 1) + k) for i in range(len(sel) - 1) for k in range(m)]
        g.add(v, f, material, tx, crease=60)
    with g.at(M):
        rings(frames, [R(t) for t in ts], mat, [uv('horn', k / m, .02 + .96 * t) for t in ts for k in range(m + 1)])
        p, x, y, d = frames[0]
        band = lambda i, l, e: [(frames[i][0] + frames[i][3] * q, frames[i][1], frames[i][2], frames[i][3]) for q in l]
        rings(band(0, (.03, -.004, -.010, -.010, .012, .05), 0), [R(.05) + .0022, R(0) + .003, R(0) + .003, R(0) - .003, R(0) - .005, .001], br)
        for i in (5, 11): rings(band(i, (-.011, -.009, .009, .011), 0), [R(ts[i]) * .9, R(ts[i]) + .0032, R(ts[i]) + .0024, R(ts[i]) * .85], br)
        rings(band(n, (-.03, -.028, .006, .010, .016, .022, .022), 0), [.004, .0098, .0072, .0072, .0115, .0115, .001], br)
        peg = V((turn * .02, -.036, .30))
        for i, s in ((5, -1), (11, 1)):
            q = frames[i][0]; g.tube([q + V((0, 0, R(ts[i]) + .001)), q.lerp(peg, .5) + V((0, .010, -.012)), peg + V((s * turn * .006, 0, .008))], .007, lt, 5, squash=.28)
        with g.at(aim((peg.x, 0, peg.z), (0, -1, .12))): g.lathe([(.014, 0), (.014, .004), (.006, .008), (.006, .056), (.011, .060), (.011, .065), (0, .068)], palette.iron(), 7)
    return g.done()


def rack(M):
    """Oak: a footboard with sockets for the butts, two turned-down posts, and a scalloped rail that the shafts lean in."""
    o, i = palette.oak(), palette.iron(); u0, u1 = -6.08, -4.34
    def part(name, *boxes):
        g = Geo(name)
        with g.at(M):
            for lo, hi, b in boxes: g.box(lo, hi, o, b)
        return g.done()
    part('hangings_rack_foot', ((u0, -.36, .05), (u1, -.10, .095), .006), ((u0 + .10, -.375, .095), (u1 - .10, -.345, .165), .005), ((u0 + .10, -.115, .095), (u1 - .10, -.09, .165), .005))
    part('hangings_rack_sill', ((u0 - .03, -.40, 0), (u0 + .09, -.05, .052), .008), ((u1 - .09, -.40, 0), (u1 + .03, -.05, .052), .008))
    for u in (u0 + .045, u1 - .045):
        g = Geo('hangings_rack_post')
        with g.at(M):
            g.box((u - .040, -.150, .095), (u + .040, -.070, 1.50), o, .010)
            g.lathe([(.036, 1.50), (.046, 1.505), (.046, 1.520), (.026, 1.532), (.022, 1.548), (.040, 1.570), (.044, 1.592), (.034, 1.616), (.012, 1.632), (0, 1.636)], o, 14, (u, -.11, 0))
        g.done()
        g = Geo('hangings_rack_brace')
        with g.at(M): g.tube([(u, -.34, .10), (u, -.235, .30), (u, -.13, .55)], .017, o, 6)
        g.done()
    slots = [u0 + .225 + k * (u1 - u0 - .45) / 7 for k in range(8)]
    for z, nm in ((1.28, 'top'),):  # rails cut with half-round notches
        g = Geo('hangings_rack_rail'); out = [(u0 + .02, z - .055)]; r = .027
        out += [(u1 - .02, z - .055), (u1 - .02, z + .05)]
        for u in slots[::-1]: out += [(u + r + .010, z + .05), (u + r, z + .040)] + [(u + r * math.cos(a), z + .022 - r * math.sin(a)) for a in np.linspace(0, math.pi, 7)] + [(u - r, z + .040), (u - r - .010, z + .05)]
        out.append((u0 + .02, z + .05))
        n = len(out)
        with g.at(M):
            v = [(x, -.165 - (w_ - z), zz) for x, w_ in out for zz in (z - .022, z + .022)]
            g.add(v, [(2 * k, 2 * ((k + 1) % n), 2 * ((k + 1) % n) + 1, 2 * k + 1) for k in range(n)], o, crease=30)
            g.add([(x, -.165 - (w_ - z), z + .022) for x, w_ in out], [tuple(range(n - 1, -1, -1))], o, flat=True); g.add([(x, -.165 - (w_ - z), z - .022) for x, w_ in out], [tuple(range(n))], o, flat=True)
        g.done()
        g = Geo('hangings_rack_straps')
        with g.at(M):
            for u in (u0 + .045, u1 - .045):
                g.box((u - .045, -.158, z - .075), (u + .045, -.149, z - .025), i, .0015)
                for q in (-.03, .03):
                    with g.at(aim((u + q, -.158, z - .05), (0, -1, 0))): g.lathe([(.007, 0), (.005, .004), (0, .005)], i, 6)
        g.done()
    # the arms themselves, each leaning its own way
    kinds = [lambda g, r: glaive(g, r, 1.90, .50), lambda g, r: halberd(g, r, 1.90, 0), lambda g, r: pike(g, r, 2.62), lambda g, r: halberd(g, r, 1.86, 1), lambda g, r: glaive(g, r, 1.84, .56, False), lambda g, r: pike(g, r, 2.70), lambda g, r: halberd(g, r, 1.92, 0), None]
    for k, (u, fn) in enumerate(zip(slots, kinds)):
        if not fn: continue
        rnd = random.Random(50 + k); g = Geo('hangings_polearm')
        foot = V((u + rnd.uniform(-.01, .01), -.262, .096)); rest = V((u, -.194, 1.28)); d = rest - foot
        tw = {0: .35, 1: .25, 3: -.2, 4: .5, 6: .3}.get(k, 0)
        up = d.normalized(); x = (V((1, 0, 0)) - up * up.x).normalized(); y = up.cross(x)
        F = Matrix(((x.x, y.x, up.x, foot.x), (x.y, y.y, up.y, foot.y), (x.z, y.z, up.z, foot.z), (0, 0, 0, 1))) @ Matrix.Rotation(tw, 4, 'Z')
        with g.at(M @ F):
            fn(g, rnd)
            if k in (1, 6): tassel_ring(g, (1.90, 1.92)[k == 6] - .32, .0175, red_wool(), rnd)
        g.done()


def rail(M):
    """A second board, at breast height, for swords, a mace and a horn."""
    o, i = palette.oak(), palette.iron(); u0, u1, z = -4.16, -2.70, 1.43
    g = Geo('hangings_rail')
    with g.at(M):
        g.box((u0, -.034, z - .065), (u1, -.002, z + .065), o, .008, 'Y')
        for u in (u0 + .07, (u0 + u1) / 2, u1 - .07):
            with g.at(aim((u, -.034, z), (0, -1, 0))): g.lathe([(.016, 0), (.013, .005), (.004, .009), (0, .0095)], i, 8)
    g.done()
    rnd = random.Random(77)
    for u, kw, tilt in ((-3.99, dict(L=.95, pom=0), 1.2), (-3.72, dict(L=.90, pom=1, sheath=True), -1.0), (-3.45, dict(L=.97, pom=2, grip=m3.solid('hangings_red_grip', (.12, .018, .016), .6)), .7)):
        g = Geo('hangings_sword')
        with g.at(M @ at(u, -.095, z + .035) @ Matrix.Rotation(math.radians(tilt), 4, 'Y') @ Matrix.Rotation(math.radians(-1.6), 4, 'X')): sword(g, rnd, **kw)
        with g.at(M):  # two forged hooks under the cross
            for s in (-1, 1): g.tube(smooth([(u + s * .052, -.030, z + .005), (u + s * .052, -.070, z + .008), (u + s * .052, -.112, z + .016), (u + s * .052, -.122, z + .038)], 3), .0055, i, 5)
        g.done()
    g = Geo('hangings_mace')
    with g.at(M @ at(-3.23, -.085, z + .05) @ Matrix.Rotation(math.radians(-1.5), 4, 'Y')): mace(g, rnd)
    with g.at(M):
        for s in (-1, 1): g.tube(smooth([(-3.23 + s * .022, -.030, z + .0), (-3.23 + s * .022, -.070, z + .008), (-3.23 + s * .022, -.105, z + .028), (-3.23 + s * .022, -.112, z + .045)], 3), .005, i, 5)
    g.done()


def arms():
    M = wall('left')
    rack(M); rail(M)
    lean = lambda u, z, k, tilt=0, **kw: shield(M @ at(u, -.012, z) @ Matrix.Rotation(math.radians(tilt), 4, 'Y') @ Matrix.Rotation(math.radians(-4), 4, 'X'), k, seed=k + 3, **kw)
    lean(-5.86, 3.24, 1, 1.2); lean(-4.62, 3.24, 0, -1.0, rim='iron'); lean(-3.90, 3.24, 2, .8); lean(-3.18, 3.24, 3, -1.5, rim='iron')
    lean(-3.86, 2.42, 5, -1.2); lean(-3.14, 2.42, 4, 1.4)
    horn(M @ at(-2.95, -.030, 1.13), 1, r=.036, turn=-1)
    # over the archway on the hearth wall: two swords crossed behind a shield
    F = wall('front') @ at(-3.7, 0, 3.52); rnd = random.Random(5); i = palette.iron()
    g = Geo('hangings_crossed')
    for s in (-1, 1):
        a = math.radians(s * 52)
        with g.at(F @ at(0, -.030 - .014 * (s > 0), -.07) @ Matrix.Rotation(a, 4, 'Y') @ at(0, 0, .42)): sword(g, rnd, L=.98, pom=0 if s > 0 else 2)
        with g.at(F):
            for q, up in ((-.32, -1), (.36, 1)):
                p = V((math.sin(a) * q, 0, -.07 + math.cos(a) * q)); g.tube([p + V((0, 0, -.030)), p + V((0, -.058, -.030)), p + V((0, -.066, -.012))], .0045, i, 5)
    g.done()
    shield(F @ at(0, -.075, .27) @ Matrix.Rotation(math.radians(-3), 4, 'X'), 6, w=.52, h=.64, seed=12, rim='iron')


def build():
    tapestries(); banners(); floors(); arms()


# ---- judging ---------------------------------------------------------------------------------------------------

VIEWS = {  # eye, look at, field of view
    'big': ((-2.2, 3.4, 1.35), (-5.2, 4.05, 2.0), 72), 'bigclose': ((-3.7, 4.2, 1.6), (-5.2, 4.3, 1.75), 60), 'front': ((2.35, 2.75, 1.25), (3.4, 6.2, 2.0), 62), 'estate': ((3.2, -2.6, 1.5), (3.5, -6.6, 1.9), 60),
    'banner': ((-1.2, 1.4, 1.3), (-5.0, 1.93, 3.2), 45), 'bannerR': ((1.5, 1.4, 1.3), (5.0, 1.93, 3.2), 45), 'bannerB': ((-1.0, -2.0, 1.3), (-5.0, -2.33, 3.2), 45), 'rug': ((-1.2, 1.7, 1.15), (.9, 2.0, 0), 75), 'rugdown': ((.45, .2, 1.5), (.45, 1.6, 0), 70),
    'arms': ((-1.7, -4.4, 1.5), (-5.2, -4.4, 1.75), 78), 'armsclose': ((-3.6, -5.0, 1.6), (-5.2, -5.15, 1.75), 62), 'rail': ((-3.6, -3.4, 1.6), (-5.2, -3.5, 1.85), 66), 'mat': ((-3.3, -1.0, 1.6), (-3.6, 1.6, 0), 70), 'arch': ((-2.2, 2.9, 1.5), (-3.7, 6.2, 3.3), 42), 'dais': ((2.5, -3.4, 1.4), (3.5, -5.3, .1), 55), 'room': ((.9, -5.6, 1.6), (-.6, 3.0, 1.6), 95), 'horn': ((-4.1, -2.9, 1.35), (-5.2, -2.95, 1.05), 46), 'edge': ((-4.75, 1.75, 1.55), (-5.12, 2.6, 1.75), 60), 'edge2': ((3.6, 5.2, 1.5), (4.8, 6.1, 1.4), 60), 'rake': ((-4.5, 1.4, 1.5), (-5.15, 4.0, 2.0), 60), 'arms2': ((-3.9, -5.4, 2.0), (-5.2, -5.2, 2.35), 55),
}


def stage():
    """Stand-in walls, until the real shell is there."""
    st, fl = palette.ashlar(), m3.tile('stage_floor', 'large_grey_tiles', 1.6, tint=(.55, .45, .36), rough=.1)
    q = lambda n, lo, hi, m: kit.box(n, lo, hi, m)
    q('stage_floor', (-5.2, -6.6, -.05), (5.2, 6.2, 0), fl); q('stage_left', (-5.4, -6.6, 0), (-5.2, 6.2, 6), st); q('stage_right', (5.2, -6.6, 0), (5.4, 6.2, 6), st); q('stage_front', (-5.2, 6.2, 0), (5.2, 6.4, 6), st); q('stage_back', (-5.2, -6.8, 0), (5.2, -6.6, 6), st); q('stage_ceil', (-5.2, -6.6, 6), (5.2, 6.2, 6.1), palette.dressed())
    q('stage_dais', (2.3, -6.6, 0), (4.7, -5.2, .18), fl)
    for x in (-5.2, 5.2):
        for y in (6.2, 1.93, -2.33, -6.6): q('stage_shaft', (min(x, x - math.copysign(.22, x)), y - .22, 0), (max(x, x - math.copysign(.22, x)), y + .22, 6), palette.dressed())
    m3.LIGHTS.append(dict(p=[0, 5.3, .6], w=230, c=[1, .42, .13], r=.35, group='fire'))
    for x, y in ((.45, 1.9), (1.2, -2.4)):
        for k in range(6): a = k * math.pi / 3; m3.LIGHTS.append(dict(p=[x + .6 * math.cos(a), y + .6 * math.sin(a), 3.1], w=9, c=[1, .46, .15], r=.03, group='candle'))
    for p in ((-4.8, 1.93), (-4.8, -2.33), (-2.05, 5.85), (2.05, 5.85), (-.9, -6.25), (2.05, -6.25)): m3.torch((*p, 2.05), 26)


if __name__ == '__main__':
    import bpy
    names = sys.argv[1].split(','); spp = int(sys.argv[2]) if len(sys.argv) > 2 else 24; ev = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
    m3.start(); build(); print(m3.tris(), {m['a'] for m in m3.MATS.values() if m['a']}); stage()
    O = '/home/user/castle/out/hangings/'; sz = (720, 540)
    for k, n in enumerate(names):
        e, t, f = VIEWS[n]
        if k == 0: m3.look(f'{O}{n}.jpg', e, t, f, sz, spp, fill=.12, exposure=ev); continue
        c = bpy.context.scene.camera; c.location, c.data.angle = e, math.radians(f); c.rotation_euler = (V(t) - V(e)).to_track_quat('-Z', 'Y').to_euler(); bpy.context.scene.render.filepath = f'{O}{n}.jpg'; bpy.ops.render.render(write_still=True)
