"""The bar in the back left corner: counter, canopy, dragon column, back bar, three stools; and the drinks trolley.
python bar.py [view ...] makes the pictures we judge by."""
import math
import os
import random
import sys

import bpy
import numpy as np

import m3
import kit
import palette
from bar_kit import (G, Path, TAU, ball, block, chain, dome, flip, foil, frame, leaf, move, pipe, quad, ribbon, ring, run, spiral, sub, turned, up)
import bar_sheet

OUT = '/home/user/manor/out/bar'
P = Path(-2.92, -5.39, -2.75, 1.05, -4.22)    # the counter's front face
PC = Path(-2.92, -5.39, -2.75, 1.05, -4.685)  # the canopy runs on to the wall
MID = -3.45                                   # the reader's stool, and the middle of the back bar
TOP = 1.10                                    # counter top
SOF, CEIL, CROWN = 2.24, 2.68, 2.90           # canopy: underside, ceiling within, top of the cornice
XB = -4.44                                    # face of the back bar's upper part


def blue(): return m3.tile('bar_blue', 'oak_h', .9, tint=(.030, .125, .315), sat=.30, rough=-.04, bump=.40, grain=True, vary=.12, coat=.15)
def dark_walnut(): return m3.tile('bar_walnut', 'walnut_veneer', 1.1, tint=(.30, .215, .17), sat=.8, rough=-.02, bump=.5, grain=True, vary=.12, coat=.35)
def old_gold(): return m3.solid('bar_old_gold', (.60, .365, .115), .40, .80)
def gold_ground(): return m3.solid('bar_gold_ground', (.026, .015, .007), .7)
def night(): return m3.solid('bar_night', (.006, .010, .014), .6)
def stained(): return m3.image('bar_stained', bar_sheet.OUT, rough=.18, emit=1.5)
def printed(): return m3.image('bar_printed', bar_sheet.OUT, rough=.62)
def mirror(): return m3.solid('bar_mirror', (.62, .62, .58), .06, 1.0)
def shade(): return m3.solid('bar_shade', (.52, .185, .030), .8, emit=.34)
def paper(): return m3.solid('bar_pages', (.42, .33, .20), .85)


# ---- tracery -----------------------------------------------------------------------------

def tracery(g, cx, z0, w, h, m, style=0, z=.002):
    """Gilt gothic tracery in a panel opening whose lower edge is z0."""
    b, x0 = w / 4, cx - w / 2
    A = lambda *a, **k: g.add(ribbon(*a, z=z, **k), m)
    if style == 0:
        zs, rise = z0 + h * .40, b * 2.25
        for i in (1, 2, 3):
            A([(x0 + i * b, z0), (x0 + i * b, zs)], .0140, .015, top=0)
        for i in range(5):  # interlacing arches, each over two lights
            a = [(x0 + i * b + x, q) for x, q in kit.arch(b, zs, rise, 6)]
            a = a[6:] if i == 0 else a[:7] if i == 4 else a
            A(a, .0120, .0140 + .0008 * (i % 2), top=0)
        for i in range(4):
            c = x0 + (i + .5) * b
            A([(c + x, q) for x, q in kit.arch(b / 2, z0 + h * .155, b * .78, 4)], .0090, .0115)   # low heads
            for s in (-1, 1):  # cusps make each light a trefoil
                A([(c + s * b * .5, zs + b * .02), (c + s * b * .19, zs + b * .26), (c + s * b * .30, zs + b * .74)], .0080, .0105)
        zq = z0 + h - b * .54
        for i in range(4):
            c = x0 + (i + .5) * b
            A(ring(c, zq, b * .50, 14), .0094, .0140, closed=True)
            A(foil(c, zq, b * .40, 4), .0070, .0105, closed=True)
        for i in (1, 2, 3):
            A(foil(x0 + i * b, zs + rise * .60, b * .30, 4, 2), .0066, .0105, closed=True)
        zt = zs + rise
        for i in (1, 2, 3):
            A([(x0 + i * b, zt - .004), (x0 + i * b, zq - b * .30)], .0092, .0125)
        for i in range(4):
            c = x0 + (i + .5) * b
            A(foil(c, zt - b * .22, b * .27, 3, 1, math.pi), .0066, .0105, closed=True)
    else:  # two great lights under a rose
        c2 = w / 4
        zs, rise = z0 + h * .42, w * .36
        A([(cx, z0), (cx, zs)], .0150, .0155, top=0)
        for s in (-1, 1):
            c = cx + s * c2
            A([(c + x, q) for x, q in kit.arch(c2, zs, rise, 7)], .0140, .0155, top=0)
            A([(c, z0), (c, zs + rise * .30)], .0092, .0120)
            for e in (-1, 1):
                k = c + e * c2 / 2
                A([(k + x, q) for x, q in kit.arch(c2 / 2, zs - .02, c2 * .85, 4)], .0090, .0120)
                A(foil(k, zs - .02 + c2 * .22, c2 * .27, 3, 2), .0066, .0100, closed=True)
                if h > .5:
                    A([(k + x, q) for x, q in kit.arch(c2 / 2, z0 + h * .155, c2 * .39, 4)], .0090, .0115)
            A(foil(c, zs + rise * .60, c2 * .32, 4), .0072, .0110, closed=True)
        R = min(w * .30, (z0 + h - zs - rise * .62) / 2)
        zr = z0 + h - R - .010
        A(ring(cx, zr, R, 22), .0135, .0160, closed=True, top=0)
        A(foil(cx, zr, R * .84, 8, 2), .0078, .0125, closed=True)
        for i in range(8):
            a = TAU * i / 8
            A([(cx + R * .26 * math.cos(a), zr + R * .26 * math.sin(a)), (cx + R * .56 * math.cos(a), zr + R * .56 * math.sin(a))], .0068, .0115)
        g.add(dome(R * .27, R * .27, .016, 8, 2, (cx, zr, z)), m)
        for s in (-1, 1):
            A(foil(cx + s * w * .392, z0 + h - w * .108, w * .098, 3, 3), .0078, .0115, closed=True)


def grille(g, cx, cz, w, h, m, style, z=.0):
    """Pierced gilt work for the canopy."""
    A = lambda *a, **k: g.add(ribbon(*a, z=z, **k), m)
    x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cz - h / 2, cz + h / 2
    if style == 0:  # interlaced circles either side of a quatrefoil roundel
        r = h * .5
        A(ring(cx, cz, r * .96, 16), .0110, .015, closed=True)
        A(foil(cx, cz, r * .82, 4, 3), .0090, .013, closed=True)
        A(foil(cx, cz, r * .42, 4, 2), .0070, .011, closed=True)
        g.add(dome(r * .16, r * .16, .014, 8, 2, (cx, cz, z)), m)
        n = 3
        side = w / 2 - r * .96
        for s in (-1, 1):
            for i in range(n):
                c = cx + s * (r * .96 + side * (i + .5) / n)
                for q in (-1, 1):
                    A(ring(c, cz + q * h * .245, h * .24, 8), .0075, .012, closed=True)
                    g.add(dome(h * .06, h * .06, .010, 5, 1, (c, cz + q * h * .245, z)), m)
                A([(c, y0), (c, y1)], .005, .008)
            A([(cx + s * r * .96, cz), (cx + s * w / 2, cz)], .006, .010)
    else:  # lozenges with little roses
        n = 5
        p = w / n
        for i in range(n):
            c = x0 + (i + .5) * p
            A([(c - p / 2, cz), (c, y1), (c + p / 2, cz), (c, y0)], .0092, .013, closed=True)
            A(foil(c, cz, p * .29, 4, 2), .0070, .011, closed=True)
            g.add(dome(p * .085, p * .085, .013, 5, 1, (c, cz, z)), m)
        for i in range(n + 1):
            c = x0 + i * p
            for q in (-1, 1):
                e = cz + q * h * .29
                if 0 < i < n:
                    A(foil(c, e, p * .20, 3, 1, 0 if q > 0 else math.pi), .006, .009, closed=True)


def moulded(g, x0, y0, x1, y1, prof, m, nx=1):
    """frame(), with its long sides jointed so it can follow the turn."""
    if nx == 1:
        return g.add(frame(x0, y0, x1, y1, prof), m)
    k = len(prof)
    v, f = [], []
    ctl = [(x0 + (x1 - x0) * i / nx, y0, 0, 1, i in (0, nx) and (1 if i == 0 else -1)) for i in range(nx + 1)]
    ctl += [(x1 + (x0 - x1) * i / nx, y1, 0, -1, i in (0, nx) and (-1 if i == 0 else 1)) for i in range(nx + 1)]
    for x, y, _, sy, sx in ctl:
        v += [(x + (sx or 0) * i, y + sy * i, h) for i, h in prof]
    n = len(ctl)
    for a in range(n):
        b = (a + 1) % n
        f += [(a * k + q, b * k + q, b * k + q + 1, a * k + q + 1) for q in range(k - 1)]
    g.add((v, f), m)



def scroll_bracket(g, w, h, thick, m, leafy=True):
    """A pierced scroll filling the corner under a beam: corner at the origin, w along x, h downwards."""
    a = spiral((w * .74, -h * .20), h * .15, 1.3, math.radians(100), 13, -1)
    b = spiral((w * .22, -h * .76), h * .135, 1.3, math.radians(-10), 13, 1)
    c = []
    for i in range(7):
        t = i / 6
        p0, p1, p2, p3 = np.array(b[0]), np.array((w * .40, -h * .55)), np.array((w * .45, -h * .10)), np.array(a[0])
        c.append(tuple(p0 * (1 - t) ** 3 + 3 * p1 * t * (1 - t) ** 2 + 3 * p2 * t * t * (1 - t) + p3 * t ** 3))
    line = b[::-1] + c[1:-1] + a
    n = len(line)
    r = [thick * (.55 + .75 * math.sin(math.pi * i / (n - 1))) for i in range(n)]
    g.add(pipe([(x, y, 0) for x, y in line], r, 6, axis=(0, 0, 1)), m)
    for q in (a[-1], b[-1]):
        g.add(ball(thick * 1.25, 6, 4, (*q, 0)), m)
    if leafy:
        for x, y, tn, l in ((w * .27, -h * .60, 4, .36),):
            for s in (1, -1):
                k = move((0, 0, 0), tn)
                g.add(leaf(h * l, h * .17, .45, 4), chain(lambda p, s=s: (p[0] * s, p[1], p[2] * s), k, lambda p: (p[0] + x, p[1] + y, p[2]), m))


# ---- the counter -------------------------------------------------------------------------

def bays():
    out = [(P.l1 * i / 5, P.l1 * (i + 1) / 5) for i in range(5)] + [(P.l1 + P.l2 * i / 3, P.l1 + P.l2 * (i + 1) / 3) for i in range(3)]
    return out


def colonette(n=12):
    """A fluted gothic shaft, base at 0, .76 high."""
    pr = [(.030, 0), (.031, .010), (.024, .022), (.029, .036), (.0205, .058), (.0205, .062), (.0205, .33), (.0205, .332), (.029, .350), (.0195, .378), (.018, .655), (.0245, .668), (.0195, .682), (.033, .735), (.034, .76)]
    return turned(pr, n, (n // 2, .30, .061, .331))


def counter():
    B, W, GD, N, BR = blue(), dark_walnut(), old_gold(), night(), palette.brass()
    c = P.cuts(0, P.length, 18)
    body = G('bar_counter', B, 30, None)
    # plinth, body, frieze: one long moulding
    body.add(run([(.045, 0), (.045, .115), (.038, .128), (.022, .134), (.012, .148), (0, .152), (0, .185)], c), P.m)
    body.add(run([(0, .185), (0, .905)], c), P.m)
    body.add(run([(0, .905), (.010, .912), (.014, .924), (.008, .934), (.004, .938), (.004, .992), (.018, .998), (.030, 1.014), (.040, 1.022), (.040, 1.045), (.02, 1.046)], c), P.m)
    body.add((lambda vf: (vf[0], [q[::-1] for q in vf[1]]))(run([(-.52, .0), (-.52, 1.05)], c)), P.m)
    body.make()
    top = G('bar_counter_top', W, 30, None)
    top.add(run([(.079, 1.0975), (-.575, 1.0975)], c), P.m)
    top.make()
    edge = G('bar_top_edge', W, 32)
    edge.add(run([(.02, 1.044), (.052, 1.044), (.060, 1.047), (.064, 1.054), (.066, 1.060), (.074, 1.062), (.086, 1.066), (.094, 1.074), (.096, 1.082), (.092, 1.091), (.085, 1.0962), (.079, 1.0975)], c), P.m)
    edge.add(run([(-.575, 1.0975), (-.586, 1.092), (-.590, 1.08), (-.586, 1.060), (-.575, 1.050), (-.52, 1.049)], c), P.m)
    edge.make()

    trim, gold, dark = G('bar_counter_trim', B, 32), G('bar_tracery', GD, 25), G('bar_panel_ground', gold_ground(), 30)
    gl = G('bar_gilt_lines', GD, 50)
    for i, (a, b) in enumerate(bays()):
        m, n = (a + b) / 2, 4 if i > 4 else 1
        w, z0, z1 = .428, .192, .895
        x0, x1 = m - w / 2, m + w / 2
        moulded(trim, x0, z0, x1, z1, [(0, 0), (.003, .012), (.010, .018), (.020, .017), (.026, .010), (.040, .010)], P.m, n)
        moulded(gl, x0 + .040, z0 + .040, x1 - .040, z1 - .040, [(0, .010), (.003, .018), (.009, .0185), (.013, .002)], P.m, n)
        q = .053
        dark.add(quad(x0 + q, z0 + q, x1 - q, z1 - q, .002, n), P.m)
        tracery(gold, m, z0 + q, w - 2 * q, z1 - z0 - 2 * q, P.m, (0, 1, 0, 1, 0, 1, 0, 1)[i])
    # the last short length by the pier: a plain lifting flap with its own small panel
    s0 = P.l1 + P.l2
    moulded(trim, s0 + .055, .192, P.length - .03, .895, [(0, 0), (.003, .012), (.010, .018), (.020, .017), (.026, .010), (.034, .010), (.040, .001)], P.m)
    for i in range(9):
        s = P.l1 * i / 5 if i < 6 else P.l1 + P.l2 * (i - 5) / 3
        s = max(s, .04)
        f = lambda p, s=s: P.m((s + p[0], .152 + p[2], .026 - p[1]))
        G('bar_colonettes', B, 40).add(colonette(), f).make()
        for z in (.905,):
            trim.add(block((s - .036, z, -.002), (s + .036, z + .10, .058), .006), P.m)
        trim.add(block((s - .036, .134, -.002), (s + .036, .154, .060), skip='zy'), P.m)
        gl.add(turned([(.0222, 0), (.0245, .004), (.0222, .008)], 10), lambda p, s=s: P.m((s + p[0], .152 + .052 + p[2], .026 - p[1])))
        gl.add(turned([(.0205, 0), (.0225, .003), (.0205, .006)], 10), lambda p, s=s: P.m((s + p[0], .152 + .672 + p[2], .026 - p[1])))
        gl.add(dome(.013, .013, .008, 8, 2, (s, .955, .058)), P.m)
    # small dentils under the top
    n = int(P.length / .050)
    for i in range(n):
        s = (i + .5) * P.length / n
        trim.add(block((s - .0138, .998, .012), (s + .0138, 1.018, .036), skip='z'), P.m)
    gl.add(run([(.004, .9395), (.0075, .941), (.0075, .944), (.004, .9455)], c), P.m)
    for g in (trim, gold, dark, gl):
        g.make()
    # foot rail
    rail = G('bar_foot_rail', BR, 56)
    cr = P.cuts(.03, P.length - .10, 14)
    rail.add(pipe([P.m((s, .195, .185)) for s in cr], .019, 8), None)
    for s in (cr[0], cr[-1]):
        rail.add(ball(.027, 10, 6, P.m((s, .195, .185))))
    for i in range(9):
        s = .07 if i == 0 else P.l1 * i / 5 if i < 6 else P.l1 + P.l2 * (i - 5) / 3
        s = min(s, P.length - .30) if i == 8 else s
        rail.add(turned([(.036, 0), (.036, .004), (.026, .010), (.010, .022), (.0095, .055), (.015, .066), (.0095, .078), (.0095, .150), (.0165, .176)], 7), lambda p, s=s: P.m((s + p[0], p[2], .185 - p[1])))
        rail.add(pipe([P.m((s, .195, .185)), P.m((s, .200, .11)), P.m((s, .200, .0))], [.009, .008, .008], 5))
        rail.add(turned([(.022, 0), (.021, .004), (.011, .009)], 7), lambda p, s=s: P.m((s + p[0], .200 + p[1], p[2])))
    rail.make()
    # the lifting flap: a fine seam across the top, and its hinges
    seam = G('bar_flap_seam', N)
    for s in (s0 - .52, P.length - .02):
        seam.add(quad(s - .0011, -.575, s + .0011, .0795, 0), lambda p: P.m((p[0], 1.0979, p[1])) )
    seam.f = [q[::-1] for q in seam.f]
    seam.make()
    h = G('bar_flap_hinges', BR)
    for d in (-.05, -.42):
        s = P.length - .02
        h.add(block((s - .030, 1.0978, d - .022), (s + .012, 1.1000, d + .022), .0009), P.m)
        h.add(pipe([(s, 1.1005, d - .022), (s, 1.1005, d + .022)], .0035, 6), P.m)
    h.make()


# ---- the canopy --------------------------------------------------------------------------

def egg_dart(g, gg, s0, s1, z, d, h, m):
    """Egg-and-dart along the cornice: eggs in their shells with a dart between."""
    n = round((s1 - s0) / (h * 1.12))
    p = (s1 - s0) / n
    for i in range(n):
        c = s0 + (i + .5) * p
        gg.add(dome(p * .27, h * .40, h * .30, 6, 2, (c, z + h * .50, d)), m)
        U = [(c - p * .40, z + h * .98), (c - p * .37, z + h * .40), (c, z + h * .03), (c + p * .37, z + h * .40), (c + p * .40, z + h * .98)]
        g.add(ribbon(U, h * .13, h * .20, z=d), m)
        e = c + p / 2
        g.add(([(e, z + h * .98, d + h * .2), (e - p * .07, z + h * .98, d), (e + p * .07, z + h * .98, d), (e, z + h * .02, d + h * .05), (e - p * .09, z + h * .22, d), (e + p * .09, z + h * .22, d), (e, z + h * .24, d + h * .18)],
               [(0, 1, 4, 6), (2, 0, 6, 5), (4, 3, 6), (3, 5, 6)]), m)


def canopy():
    B, GD, N = blue(), old_gold(), night()
    L = PC.length
    c = PC.cuts(0, L, 18)
    m = PC.m
    body = G('bar_canopy', B, 30, None)
    zg0, zg1 = SOF + .075, SOF + .335
    body.add(run([(.0, SOF + .036), (.0, CEIL)], c), m)
    body.make()
    sof = G('bar_canopy_soffit', B, 30, None)
    sof.add(run([(-.42, SOF), (-.012, SOF)], c), m)
    sof.add(run([(-.42, CEIL), (-.42, SOF)], c), m)
    sof.make()
    mo = G('bar_canopy_mouldings', B, 32)
    mo.add(run([(-.012, SOF), (.002, SOF - .010), (.016, SOF - .006), (.022, SOF + .006), (.018, SOF + .018), (.010, SOF + .022), (.010, SOF + .032), (0, SOF + .036)], c), m)
    zc = CEIL - .055   # the cornice, in tiers
    mo.add(run([(0, zc), (.010, zc + .004), (.014, zc + .014), (.022, zc + .018), (.022, zc + .052)], c), m)
    mo.add(run([(.022, zc + .052), (.040, zc + .058), (.046, zc + .066), (.046, zc + .118), (.060, zc + .122), (.085, zc + .128), (.112, zc + .142), (.112, zc + .172), (.118, zc + .176), (.124, zc + .190), (.140, zc + .210), (.156, zc + .220), (.160, zc + .236), (.152, zc + .243), (.06, zc + .246)], c), m)
    n = int(L / .062)
    for i in range(n):  # dentils
        s = (i + .5) * L / n
        mo.add(block((s - .017, zc + .020, .018), (s + .017, zc + .050, .040), skip='zY'), m)
    gold = G('bar_canopy_gilt', GD, 40)
    egg_dart(mo, gold, .02, L - .0, zc + .066, .046, .052, m)
    gold.add(run([(.112, zc + .1445), (.1155, zc + .147), (.1155, zc + .152), (.112, zc + .1545)], c), m)
    gold.add(run([(-.4185, SOF + .012), (-.424, SOF + .014), (-.424, SOF + .020), (-.4185, SOF + .022)][::-1], c), m)
    gold.add(run([(.002, SOF + .0375), (.006, SOF + .040), (.006, SOF + .045), (.002, SOF + .0475)], c), m)
    dark, gr = G('bar_grille_ground', gold_ground()), G('bar_grilles', GD, 25)
    corb = G('bar_corbels', B, 40)
    bs = bays() + [(P.l1 + P.l2, L)]
    for i, (a, b) in enumerate(bs):
        mm, nn = (a + b) / 2, 4 if 4 < i < 8 else 1
        w = b - a - .115
        x0, x1 = mm - w / 2, mm + w / 2
        z0, z1 = zg0 - .012, zg1 - .012
        moulded(mo, x0, z0, x1, z1, [(0, 0), (.003, .010), (.009, .015), (.017, .013), (.021, .007), (.027, .007)], m, nn)
        moulded(gold, x0 + .027, z0 + .027, x1 - .027, z1 - .027, [(0, .007), (.002, .013), (.006, .015), (.010, .011), (.012, .002)], m, nn)
        q = .039
        dark.add(quad(x0 + q, z0 + q, x1 - q, z1 - q, .002, nn), m)
        grille(gr, mm, (z0 + z1) / 2, w - 2 * q, z1 - z0 - 2 * q, m, i % 2, .002)
    # corbels between the grilles: a scroll with a leaf laid down it
    for i in range(10):
        s = P.l1 * i / 5 if i < 6 else P.l1 + P.l2 * (i - 5) / 3
        s = max(s, .036) if i < 9 else L - .03
        zt = CEIL - .052
        prof = [(.002, zt - .285), (.012, zt - .292), (.024, zt - .282), (.027, zt - .262), (.018, zt - .238), (.014, zt - .20), (.018, zt - .15), (.034, zt - .105), (.048, zt - .070), (.053, zt - .038), (.046, zt - .010), (.050, zt - .008), (.050, zt)]
        k = len(prof)
        hw = .024
        if hw:
            v = [(s + e * hw, z, d) for e in (-1, 1) for d, z in prof]
            f = [(q, k + q, k + q + 1, q + 1) for q in range(k - 1)]
            back = [(s + e * hw, z, 0) for e in (-1, 1) for d, z in prof]
            v += back
            f += [(2 * k + q, q, q + 1, 2 * k + q + 1) for q in range(k - 1)] + [(k + q, 3 * k + q, 3 * k + q + 1, k + q + 1) for q in range(k - 1)]
            corb.add((v, f), m)
        for q, r_ in ((.090, .0160), (.128, .0130), (.160, .0100)):   # husks hanging down it
            d_ = np.interp(q, [.038, .070, .105, .15, .20], [.053, .048, .034, .018, .014])
            gold.add(dome(r_, r_ * 1.45, r_ * .75, 6, 2, (s, zt - q, d_ - .001)), m)
        gold.add(dome(.012, .012, .010, 8, 2, (s, zt - .265, .026)), m)
    for g in (mo, gold, dark, gr, corb):
        g.make()
    # ceiling within, with ribs
    v = [m((s, CEIL, -.42)) for s in c]
    y0 = -5.39
    poly = [v[0], (-4.685, y0, CEIL), (-4.685, v[-1][1], CEIL)] + [q for q in v[::-1] if q[1] > y0 + .01]
    ce = G('bar_canopy_ceiling', B, 30, None)
    ce.add((poly, [tuple(range(len(poly)))]))
    if np.cross(np.array(poly[1]) - poly[0], np.array(poly[2]) - poly[1])[2] > 0:
        ce.f = [q[::-1] for q in ce.f]
    ce.make()
    rib = G('bar_ceiling_ribs', dark_walnut(), 30)
    for y in np.arange(-4.95, -2.2, .50):
        rib.add(block((-4.66, y - .022, CEIL - .035), (-3.335 - max(0, (y + 2.75) * .55), y + .022, CEIL), .006))
    rib.add(block((-4.02, -5.38, CEIL - .030), (-3.97, -2.14, CEIL), .006))
    rib.make()
    # the top, unseen, keeps light and dust out
    v = [m((s, CROWN - .03, .06)) for s in c]
    lid = G('bar_canopy_lid', N, 30, None)
    lid.add(([(-4.69, y0, CROWN - .032)] + v, [tuple(range(len(v) + 1))]))
    lid.make()


def column():
    """The quiet partner of the dragon: a cluster of gothic shafts with a leafy capital."""
    B, GD = blue(), old_gold()
    x, y = P.m((.94, 0, -.24))[:2]
    g, gg = G('bar_column', B, 40), G('bar_column_gilt', GD, 45)
    H = SOF - TOP
    M = move((x, y, TOP - .0025))
    g.add(block((-.098, -.098, 0), (.098, .098, .040), .007), M)
    g.add(turned([(.094, .040), (.096, .050), (.086, .064), (.070, .070), (.074, .082), (.066, .094), (.050, .100)], 20), M)
    for i in range(4):
        a = TAU * (i + .5) / 4
        c = (.038 * math.cos(a), .038 * math.sin(a), 0)
        g.add(turned([(.026, .098), (.0255, .106), (.0225, .114), (.0225, .53), (.029, .538), (.029, .562), (.0225, .570), (.0215, H - .215), (.026, H - .208)], 10), chain(lambda p, c=c: (p[0] + c[0], p[1] + c[1], p[2]), M))
        a = TAU * i / 4
        c = (.050 * math.cos(a), .050 * math.sin(a), 0)
        gg.add(turned([(.0085, .100), (.0085, H - .21)], 6), chain(lambda p, c=c: (p[0] + c[0], p[1] + c[1], p[2]), M))
    gg.add(turned([(.066, H - .222), (.074, H - .214), (.066, H - .204)], 20), M)
    g.add(turned([(.056, H - .206), (.054, H - .15), (.066, H - .09), (.092, H - .045), (.092, H - .040)], 16), M)
    capital(gg, H - .200, .058, M)
    g.add(block((-.112, -.112, H - .042), (.112, .112, H - .018), .006), M)
    g.add(block((-.100, -.100, H - .020), (.100, .100, H), .004), M)
    g.make(); gg.make()


def capital(gg, z, r, M, l=.155):
    """Two tiers of eight broad leaves: a lobed cup whose rim rises at each leaf's tip and rolls outwards."""
    n = 32
    for L, turn, r0, out in ((l * .62, 0, r + .002, .030), (l * .97, .5, r - .001, .040)):
        v = []
        rows = [(0, 0), (.30, .10), (.62, .30), (.86, .62), (.97, .92), (.93, 1.12)]
        for h, o in rows:
            for t in range(n):
                a = TAU * t / n
                p = abs(math.cos(4 * (a - turn * TAU / 8)))   # 1 along a leaf, 0 between two
                k = r0 + out * o * (.45 + .55 * p) + .0065 * p * min(1, h * 3)
                q = L * h * (.70 + .30 * p ** .7 if h > .3 else 1)
                v.append((k * math.cos(a), k * math.sin(a), z + q))
        m = len(rows)
        gg.add((v, [(i * n + t, i * n + (t + 1) % n, (i + 1) * n + (t + 1) % n, (i + 1) * n + t) for i in range(m - 1) for t in range(n)]), M)


def brackets():
    """Pierced scrolls in the corners where the posts meet the canopy, and the posts by the walls."""
    B, GD = blue(), old_gold()
    g = G('bar_scroll_brackets', GD, 50)
    for s0, sg, w, h in ((.94 - .115, -1, .30, .27), (.94 + .115, 1, .30, .27), (P.l1 + .26 - .125, -1, .30, .27), (P.l1 + .26 + .125, 1, .30, .27), (P.length + .015, -1, .25, .23)):
        def f(p, s0=s0, sg=sg):
            return P.m((min(P.length + .4, max(0, s0 + sg * p[0])), SOF + p[1], -.24 + p[2]))
        n = len(g.f)
        scroll_bracket(g, w, h, .0115, f)
        if sg < 0:
            g.f[n:] = [q[::-1] for q in g.f[n:]]
    g.make()
    # half post against the back wall
    p = G('bar_wall_post', B, 32, None)
    p.add(block((P.x - .32, -5.395, TOP - .002), (P.x - .10, -5.33, SOF + .01), .008))
    p.make()


def pier():
    """The closed end by the bookcase: panels below, gilt lattice above."""
    B, GD, N = blue(), old_gold(), night()
    x0, x1, y0, y1 = -4.69, -4.215, -1.80, -1.705
    b = G('bar_pier', B, 30, None)
    b.add(block((x0, y0, .0), (x1, y1, SOF + .03), .006))
    b.make()
    t, gg, d = G('bar_pier_trim', B, 32), G('bar_pier_gilt', GD, 35), G('bar_pier_ground', gold_ground())
    out = lambda p: (-p[0], y1 + p[2], p[1])      # the face towards the fireside: local x runs to -X
    inn = lambda p: (p[0], y0 - p[2], p[1])       # the face behind the counter
    fr = [(0, 0), (.003, .010), (.009, .015), (.017, .013), (.021, .007), (.028, .007)]
    fi = [(0, .007), (.002, .013), (.006, .015), (.010, .011), (.012, .002)]
    for z0, z1, st in ((.20, .98, None), (1.18, 1.64, 1), (1.70, 2.16, 0)):
        for f, a, b_ in ((out, 4.265, 4.64), (inn, -4.40, -4.235))[:1 if st is None else 2]:
            if f is inn and st is None:
                continue
            t.add(frame(a, z0, b_, z1, fr), f)
            gg.add(frame(a + .028, z0 + .028, b_ - .028, z1 - .028, fi), f)
            if st is None:
                continue
            q = .040
            d.add(quad(a + q, z0 + q, b_ - q, z1 - q, .002), f)
            w, h = b_ - a - 2 * q, z1 - z0 - 2 * q
            cx, cz = (a + b_) / 2, (z0 + z1) / 2
            nx, nz = max(2, round(w / .085)), max(2, round(h / .085))
            px, pz = w / nx, h / nz
            for i in range(nx):
                for j in range(nz):
                    X, Z = a + q + (i + .5) * px, z0 + q + (j + .5) * pz
                    gg.add(ribbon([(X - px / 2, Z), (X, Z + pz / 2), (X + px / 2, Z), (X, Z - pz / 2)], .007, .010, True, z=.002), f)
                    gg.add(dome(px * .13, px * .13, .010, 6, 2, (X, Z, .002)), f)
    t.add(run([(0, 1.05), (.012, 1.056), (.018, 1.07), (.030, 1.078), (.030, 1.095), (.012, 1.105), (0, 1.108)], [4.215, 4.69]), out)
    t.add(run([(.02, 0), (.02, .12), (.012, .135), (0, .148)], [4.215, 4.69]), out)
    for g in (t, gg, d):
        g.make()


# ---- the back bar ------------------------------------------------------------------------

BB = lambda p: (XB + p[2], p[0], p[1])   # along y, up, out from the upper face


def arch_board(g, gg, x0, x1, zs, rise, zt, m, z=0.0, deep=.022, n=9, line=.012):
    """A flat board from x0 to x1 up to zt with a pointed arch cut in it, its edge gilded."""
    c, h = (x0 + x1) / 2, (x1 - x0) / 2
    a = [(c + x, q) for x, q in kit.arch(h, zs, rise, n)]
    v, f = [], []
    for (x, q), (X, Q) in zip(a, a[1:]):
        b = len(v)
        v += [(x, q, z), (X, Q, z), (X, zt, z), (x, zt, z)]
        f.append((b, b + 1, b + 2, b + 3))
        b = len(v)
        v += [(x, q, z - deep), (X, Q, z - deep), (X, Q, z), (x, q, z)]
        f.append((b, b + 1, b + 2, b + 3))
    g.add((v, f), m)
    if line:
        gg.add(ribbon([(x, q + line * .3) for x, q in a], line, .009, z=z), m)
    return a


def end_wall():
    """Panelling on the door wall between the back bar and the counter, with two blind gothic lights."""
    y = -5.392
    F = lambda p: (-p[0], y + p[2], p[1])
    b, t, gg, d = G('bar_end_board', blue(), 30, None), G('bar_end_trim', blue(), 32), G('bar_end_gilt', old_gold(), 30), G('bar_end_ground', gold_ground())
    b.add(quad(3.24, .0, 4.45, CEIL, 0), F)
    for x0, x1 in ((3.34, 3.80), (3.86, 4.24)):
        t.add(frame(x0, 1.02, x1, 2.44, [(0, 0), (.003, .012), (.010, .018), (.020, .017), (.026, .010), (.040, .010)]), F)
        gg.add(frame(x0 + .040, 1.06, x1 - .040, 2.40, [(0, .010), (.002, .017), (.007, .0195), (.011, .015), (.013, .002)]), F)
        d.add(quad(x0 + .053, 1.073, x1 - .053, 2.387, .002), F)
        if x0 < 3.5:
            tracery(gg, (x0 + x1) / 2, 1.55, x1 - x0 - .106, 2.387 - 1.55, F, 1)
        else:
            for e in (-1, 1):
                gg.add(ribbon([((x0 + x1) / 2 + e * (x1 - x0 - .106) / 4 + X, Z) for X, Z in kit.arch((x1 - x0 - .106) / 4, 2.10, .15, 6)], .012, .013, z=.002), F)
            gg.add(ribbon(foil((x0 + x1) / 2, 2.305, .062, 4, 4), .010, .012, True, z=.002), F)
            gg.add(ribbon([((x0 + x1) / 2, 1.55), ((x0 + x1) / 2, 2.10)], .012, .013, z=.002), F)
        c, w = (x0 + x1) / 2, x1 - x0 - .106
        for q in (-1, 0, 1):
            gg.add(ribbon([(c + q * w / 4, 1.073), (c + q * w / 4, 1.55)], .012, .013, z=.002), F)
        gg.add(ribbon([(x0 + .053, 1.55), (x1 - .053, 1.55)], .014, .0145, z=.002), F)
    for g in (b, t, gg, d):
        g.make()


def back_bar():
    B, W, GD, N, BR = blue(), dark_walnut(), old_gold(), night(), palette.brass()
    z0, zt, xw = .985, 2.44, -4.685
    # below: cupboards, seen only over the counter
    low = G('bar_back_cupboards', B, 30, None)
    low.add(block((xw, -5.39, 0), (-4.27, -1.80, .95), skip='xYyz'))
    low.make()
    t, gg = G('bar_back_trim', B, 32), G('bar_back_gilt', GD, 35)
    lo = lambda p: (-4.27 + p[2], p[0], p[1])
    for i in range(6):
        a = -5.05 + i * .54
        t.add(frame(a + .03, .16, a + .51, .86, [(0, 0), (.003, .012), (.014, .018), (.030, .008), (.036, 0)]), lo)
    slab = G('bar_back_top', W, 30, None)
    slab.add(block((xw, -5.39, .948), (-4.245, -1.80, z0), .007))
    slab.make()
    # the back: one dark board; mirrors stand just before it
    bk = G('bar_back_board', B, 30, None)
    bk.add(quad(-5.39, z0, -1.80, CEIL, xw - XB + .003), BB)
    bk.make()
    # uprights
    H = [(-1.94, -1.60)] + [(-1.26, -1.18), (-.70, -.60), (.60, .70), (1.18, 1.26), (1.58, 1.655)]
    for a, b in H:
        G('bar_back_uprights', B, 30, None).add(block((xw, MID + a, z0), (XB, MID + b, zt + .02), .004)).make()
    # slender gilt-ringed shafts on the uprights
    for c in (-1.62, -1.22, -.65, .65, 1.22, 1.62):
        r = .020 if abs(c) == .65 else .015
        f = lambda p, c=c: BB((MID + c + p[0], p[2], -p[1] * .9))
        G('bar_back_shafts', B, 45).add(turned([(r * 1.6, z0), (r * 1.6, z0 + .03), (r, z0 + .05), (r, 1.72), (r * 1.35, 1.735), (r * 1.35, 1.765), (r, 1.78), (r * .95, 2.36), (r * 1.7, 2.42), (r * 1.7, zt)], 12, half=True), f).make()
        for z in (z0 + .052, 1.772):
            gg.add(turned([(r * 1.02, z), (r * 1.32, z + .004), (r * 1.02, z + .008)], 10, half=True), f)
        gg.add(ball(r * 1.5, 8, 6, sz=1.2), lambda p, c=c: BB((MID + c + p[0], zt + .045 + p[2], .025 - p[1])))
    # frieze and cornice above, with pierced work
    fz = G('bar_back_frieze', B, 30, None)
    fz.add(quad(-5.39, zt, -1.80, CEIL, .012), BB)
    fz.make()
    t.add(run([(-.01, zt - .002), (.012, zt - .002), (.026, zt + .004), (.030, zt + .014), (.022, zt + .024), (.012, zt + .028)], [-5.39, -1.80]), BB)
    t.add(run([(.012, CEIL - .055), (.020, CEIL - .050), (.026, CEIL - .038), (.050, CEIL - .020), (.060, CEIL - .012), (.060, CEIL)], [-5.39, -1.80]), BB)
    fr = G('bar_back_fretwork', GD, 25)
    dk = G('bar_back_ground', gold_ground())
    for a, b in ((-1.565, -1.235), (-1.165, -.705), (-.595, .595), (.705, 1.165), (1.235, 1.565)):
        x0, x1 = MID + a, MID + b
        zz0, zz1 = zt + .038, CEIL - .062
        dk.add(quad(x0, zz0, x1, zz1, .014), BB)
        gg.add(frame(x0 - .008, zz0 - .008, x1 + .008, zz1 + .008, [(0, .012), (.002, .021), (.006, .023), (.010, .014)]), BB)
        n = max(3, round((x1 - x0) / .150))
        p = (x1 - x0) / n
        for i in range(n):
            c = x0 + (i + .5) * p
            zc = (zz0 + zz1) / 2
            hh = (zz1 - zz0) / 2
            fr.add(ribbon(ring(c, zc, hh * .98, 10), .0085, .011, True, z=.014), BB)
            fr.add(ribbon(foil(c, zc, hh * .76, 4, 2), .0075, .010, True, z=.014), BB)
    # the arches
    ab = G('bar_back_arches', B, 30)
    c = MID
    a = arch_board(ab, gg, c - .60, c + .60, 1.88, .50, zt, BB, 0, .03, 12, .016)
    for s in (-1, 1):
        arch_board(ab, gg, c + s * .94 - .24, c + s * .94 + .24, 2.18, .20, zt, BB, 0, .022, 7)
        arch_board(ab, gg, c + s * 1.42 - .16, c + s * 1.42 + .16, 2.18, .22, zt, BB, 0, .022, 7)
        # a trefoil roundel and two darts in each spandrel of the great arch
        x, z = c + s * .505, 2.335
        gg.add(ribbon(ring(x, z, .062, 16), .010, .011, True), BB)
        gg.add(ribbon(foil(x, z, .050, 3, 3), .0075, .010, True), BB)
        gg.add(ribbon([(x + s * .055, z - .05), (x + s * .066, z - .13), (x + s * .070, z - .24), (x + s * .052, z - .15), (x + s * .030, z - .075)], .008, .010, True), BB)
        gg.add(ribbon([(x - s * .055, z + .045), (x - s * .14, z + .066), (x - s * .24, z + .078), (x - s * .15, z + .040), (x - s * .072, z + .012)], .008, .010, True), BB)
    ab.make()
    # the great mirror: a traceried head of gilt bars over old silver
    mi = G('bar_mirror', mirror(), 30, None)
    zm = xw - XB + .012
    mi.add(quad(c - .60, z0 + .06, c + .60, zt, zm), BB)
    for s in (-1, 1):
        mi.add(quad(c + s * .94 - .24, z0, c + s * .94 + .24, zt, zm), BB)
    mi.make()
    bars = []
    zb = -.030
    for x in (-.20, .20):
        bars.append(([(c + x, z0 + .06), (c + x, 1.88)], .014))
    for q in (-.40, 0, .40):
        bars.append(([(c + q + x, z) for x, z in kit.arch(.20, 1.80, .235, 6)], .012))
        for s in (-1, 1):
            bars.append(([(c + q + s * x, z) for x, z in ((.198, 1.800), (.150, 1.806), (.108, 1.832), (.083, 1.872), (.078, 1.915), (.088, 1.955), (.110, 1.985))], .008))
    bars.append((foil(c, 2.17, .135, 4, 5), .010))
    bars.append((ring(c, 2.17, .145, 24), .013))
    bars.append((foil(c, 2.17, .052, 4, 2), .007))
    for s in (-1, 1):
        bars.append((foil(c + s * .235, 2.055, .066, 3, 4), .009))
    for pts, w in bars:
        g_ = len(pts) in (24, 12, 15) and pts[0][1] != 1.80
        fr.add(ribbon(pts, w, .012, g_, z=zb), BB)
    fr.add(ribbon([(c - .592, 1.90), (c - .592, z0 + .068), (c + .592, z0 + .068), (c + .592, 1.90)], .020, .014, z=-.045), BB)
    end_wall()
    # shelves
    sv = G('bar_shelves', W, 30, None)
    for s in (-1, 1):
        for z in (1.40, 1.76, 2.085):
            sv.add(block((xw + .012, c + s * .94 - .24, z), (XB - .004, c + s * .94 + .24, z + .018), .003))
            gg.add(run([(-.004, z + .003), (.001, z + .005), (.001, z + .013), (-.004, z + .015)], [c + s * .94 - .24, c + s * .94 + .24]), BB)
        sv.add(block((xw + .012, c + s * 1.42 - .16, 1.40), (XB - .004, c + s * 1.42 + .16, 1.418), .003))
        gg.add(run([(-.004, 1.403), (.001, 1.405), (.001, 1.413), (-.004, 1.415)], [c + s * 1.42 - .16, c + s * 1.42 + .16]), BB)
    sv.add(block((xw + .012, c - .585, z0), (xw + .135, c + .585, z0 + .075), .004))   # the bottle step under the mirror
    sv.make()
    # leaded windows, lit from behind
    st = G('bar_leaded_windows', stained(), 30)
    for s, k in ((-1, 'lily'), (1, 'fruit')):
        x0, x1 = c + s * 1.42 - .16, c + s * 1.42 + .16
        u0, v0, u1, v1 = bar_sheet.uv(bar_sheet.BOX[k])
        st.add(quad(x0, 1.50, x1, 2.405, -.05), BB, [(u0, v0), (u0, v1), (u1, v0), (u1, v1)])
        gg.add(ribbon([(x0 + .006, 2.19), (x0 + .006, 1.506), (x1 - .006, 1.506), (x1 - .006, 2.19)], .014, .012, z=-.05), BB)
        t.add(block((x0, 1.418, -.23), (x1, 1.50, -.052), skip='xXz'), BB)
        t.add(quad(x0, 2.40, x1, zt, -.052), BB)
        m3.lamp((XB + .10, (x0 + x1) / 2, 2.0), .55, (.75, .62, .55), .10)
    st.make()
    for g in (t, gg, fr, dk):
        g.make()


# ---- bottles and glasses -----------------------------------------------------------------

LIQ = dict(amber=(.21, .055, .007), ruby=(.070, .004, .006), gold=(.27, .115, .018), moss=(.045, .085, .012), plum=(.040, .006, .018), tea=(.085, .024, .006), pale=(.24, .165, .070))
GLS = dict(green=(.010, .038, .016), brown=(.050, .017, .005), black=(.007, .008, .008), cobalt=(.006, .016, .095), oxblood=(.055, .006, .008))


class Bar:
    """All the glassware of one group, one heap per material."""

    def __init__(self, tag, rnd):
        self.tag, self.r, self.h = tag, rnd, {}

    def g(self, k):
        if k not in self.h:
            if k in LIQ:
                mt = m3.solid('bar_drink_' + k, LIQ[k], .10, coat=.5, emit=.12)
            elif k in GLS:
                mt = m3.solid('bar_glass_' + k, GLS[k], .09, coat=1.0)
            else:
                mt = dict(crystal=palette.crystal, brass=palette.brass, silver=palette.silver, label=printed, cork=lambda: m3.solid('bar_cork', (.20, .11, .05), .85), wax=lambda: m3.solid('bar_seal', (.20, .014, .014), .38),
                          foil=palette.gilt, stone=lambda: m3.solid('bar_stoneware', (.22, .13, .065), .42, coat=.4), cream=lambda: m3.solid('bar_cream', (.42, .33, .22), .35, coat=.4), dark=night)[k]()
            self.h[k] = G(f'bar_{self.tag}_{k}', mt, 42)
        return self.h[k]

    def make(self):
        for g in self.h.values():
            g.make()

    def lab(self, r, z0, z1, M, face, i=None, wide=1.25):
        """A paper label round the belly, facing `face` radians."""
        x0, y0, x1, y1 = bar_sheet.uv(bar_sheet.LABELS[self.r.randrange(12) if i is None else i], 1)
        face += self.r.uniform(-.35, .35)
        n = 4
        v, uv = [], []
        for k in range(n + 1):
            a = face - wide / 2 + wide * k / n
            for z, q in ((z0, y0), (z1, y1)):
                v.append(((r + .0012) * math.cos(a), (r + .0012) * math.sin(a), z))
                uv.append((x0 + (x1 - x0) * k / n, q))
        self.g('label').add((v, [(2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1) for k in range(n)]), M, uv)

    def bottle(self, kind, at, face=0.0, glass=None, drink=None, s=1.0, n=12):
        r = self.r
        M = move(at, r.uniform(0, 30), s)
        tn = lambda pr, k=n: turned(pr, k)
        n = 9
        glass = glass or r.choice(['green', 'green', 'brown', 'black', 'black', 'oxblood'])
        if kind == 'claret':
            self.g(glass).add(tn([(.034, 0), (.0375, .006), (.0375, .185), (.034, .203), (.018, .226), (.0135, .242), (.0130, .272)]), M)
            self.g('wax' if r.random() < .5 else 'foil').add(tn([(.0142, .254), (.0145, .29), (.0160, .292), (.0155, .303), (.0001, .3035)], 8), M)
            self.lab(.0375, .045, .125, M, face)
        elif kind == 'burgundy':
            self.g(glass).add(tn([(.038, 0), (.042, .006), (.042, .130), (.037, .165), (.023, .205), (.0145, .238), (.0135, .270)]), M)
            self.g('foil' if r.random() < .6 else 'wax').add(tn([(.0150, .238), (.0146, .288), (.0165, .290), (.0160, .300), (.0001, .3005)], 8), M)
            self.lab(.042, .035, .110, M, face)
        elif kind == 'fizz':
            self.g('green' if r.random() < .6 else 'black').add(tn([(.041, 0), (.0445, .008), (.0445, .150), (.038, .185), (.022, .225), (.016, .25)]), M)
            self.g('foil').add(tn([(.0205, .222), (.0162, .255), (.0162, .285), (.0195, .290), (.0205, .302), (.015, .312), (.0001, .314)], 8), M)
            self.lab(.0445, .040, .120, M, face)
        elif kind == 'spirit':   # clear, square-shouldered, showing its contents
            d = drink or r.choice(['amber', 'amber', 'tea', 'gold', 'pale'])
            h = r.uniform(.72, 1.0)
            self.g('crystal').add(tn([(.038, 0), (.041, .005), (.041, .170), (.035, .190), (.0145, .206), (.0140, .245), (.0175, .256)]), M)
            self.g(d).add(tn([(.036, .008), (.0385, .012), (.0385, .168 * h), (.037 * .98, .170 * h), (.0001, .170 * h)], 10), M)
            self.g('cork').add(turned([(.0125, .250), (.0135, .272), (.0001, .273)], 8), M)
            self.lab(.041, .035, .115, M, face)
        elif kind == 'flask':   # squat and round, a wax seal
            self.g(glass).add(tn([(.040, 0), (.055, .014), (.061, .045), (.057, .080), (.040, .110), (.020, .130), (.0150, .150), (.0145, .185), (.019, .188), (.019, .198)]), M)
            self.g('wax').add(tn([(.0165, .186), (.0160, .206), (.0001, .212)], 8), M)
            self.lab(.0605, .030, .066, M, face, wide=.9)
        elif kind == 'tall':   # a slim liqueur
            d = drink or r.choice(['moss', 'ruby', 'plum', 'gold'])
            self.g('crystal').add(tn([(.026, 0), (.029, .006), (.029, .215), (.020, .245), (.011, .270), (.011, .315), (.0145, .318), (.0145, .326)], 10), M)
            self.g(d).add(tn([(.0265, .008), (.0265, .213), (.0185, .242), (.0085, .268), (.0085, .280), (.0001, .280)], 8), M)
            self.g('cork').add(turned([(.0105, .318), (.0115, .345), (.0001, .346)], 8), M)
            self.lab(.029, .060, .130, M, face, wide=1.3)
        elif kind == 'square':
            sq = lambda b, z: [(b * x, b * y, z) for x, y in ((1, .72), (.72, 1), (-.72, 1), (-1, .72), (-1, -.72), (-.72, -1), (.72, -1), (1, -.72))]
            v = sum((sq(b, z) for b, z in ((.034, 0), (.037, .005), (.037, .160), (.031, .176))), [])
            f = [(i * 8 + t, i * 8 + (t + 1) % 8, i * 8 + 8 + (t + 1) % 8, i * 8 + 8 + t) for i in range(3) for t in range(8)]
            M = move(at, math.degrees(face) + r.uniform(-9, 9), s)
            self.g(glass).add((v, f), M).add(turned([(.032, .1755), (.0165, .188), (.0150, .220), (.019, .223), (.019, .232)], 10), M)
            self.g('cork').add(turned([(.0145, .230), (.021, .234), (.021, .252), (.0001, .253)], 10), M)
            b = bar_sheet.uv(bar_sheet.LABELS[r.randrange(12)], 1)
            self.g('label').add(([(.0378, -.024, .035), (.0378, .024, .035), (.0378, .024, .12), (.0378, -.024, .12)], [(0, 1, 2, 3)]), M, [(b[0], b[1]), (b[2], b[1]), (b[2], b[3]), (b[0], b[3])])
        elif kind == 'crock':   # salt-glazed stoneware
            self.g('stone').add(tn([(.043, 0), (.046, .008), (.046, .125), (.040, .150), (.022, .172), (.018, .195), (.022, .200), (.022, .212), (.013, .214)]), M)
            self.g('cork').add(turned([(.0135, .208), (.0145, .232), (.0001, .233)], 8), M)
            self.g('stone').add(pipe([(.018, 0, .192), (.036, 0, .194), (.046, 0, .175), (.043, 0, .145)], .0055, 6), M)
        elif kind == 'siphon':
            self.g('crystal').add(turned([(.040, 0), (.044, .008), (.044, .170), (.036, .200), (.020, .218)], 16, (8, .05, .01, .18)), M)
            self.g('pale').add(turned([(.039, .01), (.039, .15), (.0001, .15)], 8), M)
            self.g('silver').add(turned([(.021, .214), (.022, .240), (.016, .252), (.014, .280), (.018, .284), (.017, .300), (.0001, .306)], 10), M)
            self.g('silver').add(pipe([(.0, 0, .272), (.030, 0, .276), (.046, 0, .262), (.050, 0, .235)], [.008, .007, .006, .005], 6), M)
            self.g('silver').add(pipe([(-.0, 0, .295), (-.030, 0, .306), (-.052, 0, .288)], [.005, .006, .004], 5), M)

    def facets(self, pr, n, M, k='cut', ph0=0.0):
        """Cut crystal: rings turned half a step against each other make lozenges, shaded flat."""
        v = []
        for i, (r, z) in enumerate(pr):
            v += [(r * math.cos(TAU * (t + (i % 2) / 2) / n + ph0), r * math.sin(TAU * (t + (i % 2) / 2) / n + ph0), z) for t in range(n)]
        f = []
        for i in range(len(pr) - 1):
            for t in range(n):
                a, b, c, d = i * n + t, i * n + (t + 1) % n, (i + 1) * n + t, (i + 1) * n + (t + 1) % n
                f += [(a, b, c), (b, d, c)] if i % 2 == 0 else [(a, d, c), (a, b, d)]
        if 'cut' not in self.h:
            self.h['cut'] = G(f'bar_{self.tag}_cut', palette.crystal(), 9)
        self.h['cut'].add((v, f), M)

    def decanter(self, at, kind=0, drink='amber', s=1.0):
        M = move(at, self.r.uniform(0, 60), s)
        if kind == 0:  # square-shouldered, deeply cut
            self.facets([(.044, 0), (.050, .010), (.050, .042), (.050, .074), (.050, .106), (.044, .128), (.026, .150), (.0165, .164)], 9, M)
            self.g(drink).add(turned([(.042, .010), (.044, .016), (.044, .095), (.0001, .0955)], 9), M)
            self.g('crystal').add(turned([(.0165, .162), (.0150, .180), (.024, .192), (.024, .196)], 10), M)
            self.facets([(.010, .194), (.013, .203), (.024, .222), (.020, .240), (.0008, .254)], 7, M)
        elif kind == 1:  # ship's decanter, broad and low
            self.facets([(.070, 0), (.078, .010), (.066, .038), (.046, .070), (.028, .102), (.0190, .130)], 10, M)
            self.g(drink).add(turned([(.066, .008), (.069, .013), (.057, .040), (.044, .060), (.0001, .0605)], 10), M)
            self.g('crystal').add(turned([(.0190, .128), (.022, .140), (.0165, .147), (.0215, .156), (.0160, .163), (.0155, .180), (.028, .192), (.028, .196)], 12), M)
            self.g('crystal').add(ball(.022, 9, 6, (0, 0, .218)), M)
        else:  # a slender claret jug with silver
            self.facets([(.034, .012), (.052, .045), (.055, .080), (.045, .120), (.028, .155), (.018, .185)], 9, M)
            self.g(drink).add(turned([(.030, .016), (.047, .046), (.049, .080), (.043, .105), (.0001, .1055)], 9), M)
            self.g('silver').add(turned([(.036, 0), (.037, .004), (.024, .010), (.032, .016)], 12), M)
            self.g('silver').add(turned([(.0185, .182), (.0200, .190), (.0170, .215), (.0230, .245), (.0200, .252), (.008, .266), (.010, .276), (.0001, .286)], 10), M)
            self.g('silver').add(pipe([(-.018, 0, .240), (-.050, 0, .250), (-.072, 0, .215), (-.066, 0, .150), (-.052, 0, .100)], [.004, .005, .0055, .005, .003], 6), M)

    def coupe(self, at, s=1.0, drink=None, n=14, shell=True):
        M = move(at, 0, s)
        g = self.g('crystal')
        g.add(turned([(.033, 0), (.032, .0025), (.008, .006), (.0036, .014), (.0034, .070), (.008, .080), (.034, .092), (.046, .110), (.0485, .128)], n), M)
        if shell:
            g.add(flip(turned([(.0001, .086), (.032, .095), (.044, .111), (.0472, .128)], n)), M)
        if drink:
            self.g(drink).add(turned([(.030, .0955), (.0435, .1125), (.0001, .1127)], n), M)

    def wine(self, at, s=1.0, drink=None, n=12):
        M = move(at, 0, s)
        g = self.g('crystal')
        g.add(turned([(.034, 0), (.033, .0025), (.007, .006), (.0035, .015), (.0035, .082), (.010, .090), (.031, .110), (.037, .138), (.034, .170), (.0305, .188)], n), M)
        g.add(flip(turned([(.0001, .094), (.028, .112), (.0355, .138), (.0325, .170), (.0293, .188)], n)), M)
        if drink:
            self.g(drink).add(turned([(.024, .110), (.0335, .132), (.0345, .140), (.0001, .1402)], n), M)

    def tumbler(self, at, s=1.0, drink=None):
        M = move(at, self.r.uniform(0, 40), s)
        self.facets([(.034, 0), (.038, .012), (.0385, .034), (.0395, .056), (.0405, .066)], 9, M)
        self.g('crystal').add(turned([(.0405, .066), (.0415, .086)], 12), M)
        self.g('crystal').add(flip(turned([(.030, .014), (.0395, .086)], 12)), M)
        if drink:
            self.g(drink).add(turned([(.030, .014), (.034, .040), (.0001, .0403)], 10), M)


def stock():
    """Everything that stands on the back bar."""
    r = random.Random(12)
    b = Bar('stock', r)
    y = lambda q: MID + q
    X = -4.56
    # middle: a back row on the step, decanters before it
    for q, k, kw in ((-.50, 'tall', dict(drink='moss')), (-.415, 'claret', {}), (-.31, 'fizz', {}), (-.205, 'spirit', dict(drink='amber')), (-.105, 'burgundy', {}), (0.0, 'square', dict(glass='cobalt')),
                     (.105, 'claret', {}), (.21, 'spirit', dict(drink='tea')), (.315, 'tall', dict(drink='ruby')), (.41, 'flask', dict(glass='brown')), (.515, 'claret', {})):
        b.bottle(k, (-4.612 + r.uniform(-.004, .008), y(q + r.uniform(-.008, .008)), 1.0605), **kw)
    b.decanter((-4.45, y(-.255), .9855), 1, 'ruby')
    b.decanter((-4.44, y(.20), .9855), 0, 'amber')
    b.decanter((-4.46, y(.325), .9855), 0, 'gold', .92)
    b.decanter((-4.45, y(-.085), .9855), 2, 'plum')
    for q in (.02, .10):
        b.tumbler((-4.40 + r.uniform(-.02, .02), y(q), .9855))
    for q in (-.44, -.36):
        b.coupe((-4.44 + .05 * (q > -.4), y(q), .9855))
    # shelf bays: fullest and tallest at the bottom
    low = ['claret', 'fizz', 'spirit', 'burgundy', 'tall', 'square', 'claret', 'crock', 'siphon']
    for s in (-1, 1):
        c = y(s * .94)
        for z, kinds in ((.9855, ['siphon', 'spirit', 'crock', 'claret', 'fizz'] if s < 0 else ['burgundy', 'square', 'spirit', 'flask']),
                         (1.4185, ['spirit', 'claret', 'tall', 'square', 'burgundy'] if s < 0 else ['tall', 'claret', 'crock', 'spirit', 'claret']),
                         (1.7785, ['flask', 'spirit', 'claret', 'burgundy'] if s < 0 else ['square', 'fizz', 'spirit', 'square', 'claret'])):
            n = len(kinds)
            for i, k in enumerate(kinds):
                q = -.19 + .38 * i / (n - 1) + r.uniform(-.008, .008)
                b.bottle(k, (X - .02 + r.uniform(-.025, .035), c + q, z), s=r.uniform(.93, 1.0) if z > 1.7 else 1, face=0)
        for i in range(3):  # up in the arch: coupes
            b.coupe((X + (.045 if i % 2 else -.035), c - .11 + .11 * i, 2.1035), .98, n=10, shell=False)
    # beneath the windows: tumblers and wine glasses
    for s in (-1, 1):
        c = y(s * 1.42)
        for i in range(3):
            if s < 0:
                b.wine((X + (.03 if i % 2 else -.03), c - .095 + .095 * i, .9855), 1.05)
            else:
                b.tumbler((X + (.03 if i % 2 else -.03), c - .095 + .095 * i, .9855))
    b.make()


def shade_lamp(at, h=.40, glow=7.0, mat=None):
    """A small brass lamp with a pleated silk shade and a bead fringe."""
    x, y, z = at
    M = move(at)
    br = G('bar_lamp_brass', palette.brass(), 45)
    br.add(turned([(.052, 0), (.053, .006), (.046, .012), (.024, .020), (.012, .030), (.010, .045), (.020, .062), (.030, .085), (.032, .105), (.022, .130), (.010, .145), (.008, .16), (.013, .168), (.007, .178), (.006, h - .13)], 12), M)
    br.add(turned([(.004, h - .02), (.009, h - .008), (.005, h + .006), (.007, h + .014), (.0001, h + .026)], 8), M)
    for i in range(3):
        a = TAU * i / 3
        br.add(pipe([(0, 0, h - .018), (.034 * math.cos(a), .034 * math.sin(a), h - .016)], .0014, 4), M)
    br.make()
    sh = G('bar_lamp_shade', mat or shade(), 60)
    n = 24
    pr = [(.088, h - .150), (.080, h - .125), (.066, h - .085), (.050, h - .045), (.038, h - .014)]
    sh.add(turned(pr, n, (n // 2, .055, 0, 9)), M)
    sh.add(flip(turned([(r * .925, q) for r, q in pr], n // 2)), M)
    sh.make()
    tr = G('bar_lamp_trim', old_gold(), 45)
    tr.add(pipe([(.0885 * math.cos(TAU * i / 24), .0885 * math.sin(TAU * i / 24), h - .150) for i in range(24)], .0028, 4, closed=True), M)
    tr.add(pipe([(.038 * math.cos(TAU * i / 16), .038 * math.sin(TAU * i / 16), h - .014) for i in range(16)], .0022, 4, closed=True), M)
    fr = G('bar_lamp_fringe', m3.solid('bar_fringe', (.30, .13, .035), .6), 60)
    for i in range(30):
        a = TAU * i / 30
        c = (.0885 * math.cos(a), .0885 * math.sin(a))
        fr.add(([(c[0], c[1], h - .151), (c[0] + .002, c[1], h - .172), (c[0] - .001, c[1] + .0017, h - .172), (c[0] - .001, c[1] - .0017, h - .172), (c[0], c[1], h - .180)], [(0, 1, 2), (0, 2, 3), (0, 3, 1), (4, 2, 1), (4, 3, 2), (4, 1, 3)]), M)
    tr.make(); fr.make()
    m3.lamp((x, y, z + h - .085), glow, (1, .50, .19), .025)


def candlestick(g, at, h):
    """Brass, turned; returns where the candle stands."""
    k = h / .2
    g.add(turned([(.042, 0), (.043, .005), (.036, .010), (.020, .016), (.010, .026), (.009, .045), (.015, .055 * k), (.017, .070 * k), (.008, .088 * k), (.0075, .150 * k), (.013, .160 * k), (.009, h - .030), (.013, h - .022), (.025, h - .016), (.025, h - .012), (.0125, h - .010), (.0135, h), (.0105, h), (.0105, h - .008), (.0001, h - .008)], 9), move(at))
    return at[0], at[1], at[2] + h - .008


def lights():
    br = G('bar_candlesticks', palette.brass(), 45)
    c = []
    c.append((candlestick(br, (-4.385, MID - .50, .9855), .20), .150))
    c.append((candlestick(br, (-4.375, MID + .475, .9855), .16), .185))
    x, y = P.m((.42, 0, -.30))[:2]
    c.append((candlestick(br, (x, y, 1.0977), .15), .12))
    c.append((candlestick(br, (x - .085, y + .085, 1.0977), .22), .16))
    br.make()
    for p, h in c:
        m3.wax(p, h, .0105, power=2.4)
    shade_lamp((-4.335, MID - .80, .9855), .40, 7)
    shade_lamp((-4.335, MID + .80, .9855), .40, 7)
    lantern((-3.92, MID, CEIL - .03))


def lantern(at):
    """A little eight-sided lantern of amber glass, hung over the well of the bar."""
    x, y, z = at
    br, gl = G('bar_lantern_brass', palette.brass(), 35), G('bar_lantern_glass', stained(), 20)
    n = 6
    zt, zb, r = z - .13, z - .34, .080
    M = move((x, y, 0))
    pt = lambda i, q, h: (q * math.cos(TAU * i / n), q * math.sin(TAU * i / n), h)
    for i in range(n):
        u0, v0, u1, v1 = bar_sheet.uv(bar_sheet.BOX['lantern' if i % 2 else 'lantern2'])
        gl.add(([pt(i, r * .72, zb), pt(i + 1, r * .72, zb), pt(i + 1, r, zt), pt(i, r, zt)], [(0, 1, 2, 3)]), M, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
        br.add(pipe([pt(i, r * .74, zb - .008), pt(i, r * 1.03, zt)], .0045, 5), M)
        br.add(leaf(.055, .030, .45, 4), chain(lambda p, i=i: ((r + p[2]) * math.cos(TAU * i / n) - p[0] * math.sin(TAU * i / n), (r + p[2]) * math.sin(TAU * i / n) + p[0] * math.cos(TAU * i / n), zt + p[1]), M))
    hexa = lambda pr: turned(pr, n)
    br.add(hexa([(r * .62, zb - .012), (r * .80, zb - .010), (r * .80, zb + .004), (r * .70, zb + .006)]), M)
    br.add(turned([(.0001, zb - .050), (.007, zb - .043), (.004, zb - .034), (.018, zb - .024), (r * .62, zb - .012)], 12), M)
    br.add(hexa([(r * 1.0, zt - .004), (r * 1.13, zt - .002), (r * 1.13, zt + .008), (r * .9, zt + .016), (r * .55, zt + .050), (r * .22, zt + .070), (.008, zt + .076)]), M)
    br.add(turned([(.008, zt + .074), (.012, zt + .080), (.006, zt + .088), (.0001, zt + .090)], 8), M)
    for i in range(4):  # chain
        q = zt + .094 + i * .011
        pts = [((.004 * math.cos(a)) * (i % 2), (.004 * math.cos(a)) * (1 - i % 2), q + .0075 * math.sin(a)) for a in np.linspace(0, TAU, 9)[:-1]]
        br.add(pipe(pts, .0013, 4, closed=True), M)
    br.add(turned([(.006, z - .008), (.030, z - .004), (.030, z)], 12), M)
    br.make(); gl.make()
    m3.lamp((x, y, zb - .10), 7, (1, .54, .22), .06)


def counter_things():
    """What people have left on the counter: kept clear in front of the reader."""
    r = random.Random(3)
    b = Bar('counter', r)
    at = lambda s, d: P.m((s, 1.0980, d))
    b.coupe(at(1.68, -.12), 1, 'gold', 18)
    b.coupe(at(3.25, -.10), 1, 'ruby', 16)
    # tray with a decanter
    c = at(1.36, -.33)
    tray = G('bar_tray', palette.silver(), 40)
    tray.add(turned([(.118, 0), (.120, .004), (.130, .012), (.133, .016), (.130, .017), (.118, .008), (.0001, .0075)], 20), move(c))
    tray.make()
    b.decanter((c[0] - .02, c[1] - .035, c[2] + .008), 0, 'amber', 1.05)
    b.tumbler((c[0] + .035, c[1] + .055, c[2] + .008), 1, 'amber')
    b.tumbler((c[0] - .055, c[1] + .062, c[2] + .008), 1)
    b.make()
    # books
    s = G('bar_book_covers', palette.leather(), 40)
    s2 = G('bar_book_blue', blue(), 40)
    pg, gd = G('bar_book_pages', paper(), 30), G('bar_book_gilt', old_gold(), 40)
    z = 1.0980
    x, y = at(.60, -.25)[:2]
    x, y = P.m((.17, 0, -.22))[:2]
    for i, (w, d, h, tn, g) in enumerate(((.165, .235, .036, 8, s), (.150, .215, .029, -7, s2), (.128, .190, .034, 16, s))):
        M = move((x, y, z), tn)
        g.add(block((-w / 2, -d / 2, 0), (w / 2, d / 2, .0035), .001), M)
        g.add(block((-w / 2, -d / 2, h - .0035), (w / 2, d / 2, h), .001), M)
        n = 6
        sp = [(w / 2 - .004 + .011 * math.cos(a), h / 2 + h / 2 * math.sin(a)) for a in np.linspace(-math.pi / 2, math.pi / 2, n + 1)]
        g.add(([(X, Y, Z) for Y in (-d / 2, d / 2) for X, Z in sp], [(q, n + 1 + q, n + 2 + q, q + 1) for q in range(n)] + [tuple(range(n + 1)), tuple(range(n + 1, 2 * n + 2))[::-1]]), M)
        pg.add(block((-w / 2 + .005, -d / 2 + .004, .003), (w / 2 - .003, d / 2 - .004, h - .003), skip='zZX'), M)
        for q in (-.34, -.12, .12, .34):
            gd.add(([(X + .0008, Y, Z) for Y in (q * d - .0015, q * d + .0015) for X, Z in sp], [(e, n + 1 + e, n + 2 + e, e + 1) for e in range(n)]), M)
        z += h
    for g in (s, s2, pg, gd):
        g.make()
    # a silver-footed bowl of clementines and dark cherries
    c = at(3.62, -.30)
    bw = G('bar_fruit_bowl', palette.brass(), 45)
    M = move(c)
    bw.add(turned([(.055, 0), (.056, .005), (.030, .012), (.014, .024), (.018, .036), (.050, .046), (.092, .066), (.118, .095), (.126, .100), (.122, .102)], 18), M)
    bw.add(flip(turned([(.0001, .054), (.050, .056), (.088, .072), (.112, .097), (.122, .102)], 18)), M)
    bw.make()
    fr, st = G('bar_clementines', m3.solid('bar_orange', (.62, .19, .018), .42, coat=.15), 70), G('bar_fruit_leaves', m3.solid('bar_leaf', (.022, .060, .014), .42), 60)
    n = 0
    for x_, y_, z_ in ((.050, 0, .098), (-.026, .046, .098), (-.030, -.043, .098), (.004, .002, .145), (-.075, .004, .118), (.045, -.062, .118)):
        q = .031 + .0025 * r.random()
        fr.add(ball(q, 9, 5, sz=.90), move((c[0] + x_, c[1] + y_, c[2] + z_), r.uniform(0, 90), 1, r.uniform(-.5, .5), r.uniform(-.5, .5)))
    for x_, y_, z_, tn in ((.02, .012, .170, 20), (.0, .01, .170, 160), (-.08, -.01, .142, 80)):
        st.add(leaf(.062, .028, .20, 4, .3, 0), chain(lambda p: (p[0], p[1], p[2]), move((c[0] + x_, c[1] + y_, c[2] + z_), tn, 1, r.uniform(0, .4))))
    fr.make(); st.make()


# ---- stools ------------------------------------------------------------------------------

def stool(at, turn, velvet, seed):
    """A round buttoned seat on four splayed turned legs, with a brass kick ring."""
    r = random.Random(seed)
    W, BR = dark_walnut(), palette.brass()
    M = move(at, turn)
    H, R = .775, .188
    # tufted top: polar grid, sunk at the buttons and along the pleats between them
    sect = 32
    bt = [(0, 0)] + [(.088 * math.cos(TAU * (i + .5) / 8), .088 * math.sin(TAU * (i + .5) / 8)) for i in range(8)]
    pleats = []
    for i in range(8):
        a, b = bt[1 + i], bt[1 + (i + 1) % 8]
        pleats += [((0, 0), a), (a, b), (a, (a[0] * 2.05, a[1] * 2.05))]

    def top(x, y):
        q = math.hypot(x, y) / R
        z = .050 * (1 - q ** 4.5) + .006
        e = 0
        for (ax, ay), (bx, by) in pleats:
            dx, dy = bx - ax, by - ay
            t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
            e = max(e, math.exp(-(math.hypot(x - ax - t * dx, y - ay - t * dy) / .0125) ** 1.4) * .017)
        for bx, by in bt:
            e = max(e, .026 * math.exp(-(math.hypot(x - bx, y - by) / .019) ** 1.5))
        return z - e * (1 - q ** 6)
    v, f = [(0, 0, top(0, 0))], []
    rr = [.10, .22, .35, .468, .59, .72, .86, .96, 1.0]
    for i, q in enumerate(rr):
        for t in range(sect):
            a = TAU * (t + .0) / sect
            v.append((R * q * math.cos(a), R * q * math.sin(a), top(R * q * math.cos(a), R * q * math.sin(a)) if q < 1 else -.004))
    f += [(0, 1 + t, 1 + (t + 1) % sect) for t in range(sect)]
    for i in range(len(rr) - 1):
        f += [(1 + i * sect + t, 1 + (i + 1) * sect + t, 1 + (i + 1) * sect + (t + 1) % sect, 1 + i * sect + (t + 1) % sect) for t in range(sect)]
    T = chain(lambda p: (p[0], p[1], p[2] + H - .066), M)
    seat, br = G('bar_stool_seat', velvet, 80), G('bar_stool_brass', BR, 50)
    seat.add((v, f), T)
    seat.add(turned([(R * .985, H - .112), (R * 1.012, H - .100), (R * 1.012, H - .078), (R, H - .070)], sect), M)
    for bx, by in bt:
        br.add(dome(.0088, .0088, .0055, 6, 2, (bx, by, top(bx, by))), T)
    seat.make()
    n = 26
    for i in range(n):  # upholstery nails
        a = TAU * i / n
        br.add(dome(.0068, .0068, .0040, 5, 1, (0, 0, 0)), chain(lambda p, a=a: ((R * 1.012 + p[2]) * math.cos(a) - p[0] * math.sin(a), (R * 1.012 + p[2]) * math.sin(a) + p[0] * math.cos(a), H - .104 + p[1]), M))
    wd = G('bar_stool_wood', W, 50)
    wd.add(turned([(.13, H - .158), (.156, H - .150), (.158, H - .134), (R * 1.0, H - .122), (R * .97, H - .110)], 24), M)
    ln = H - .15
    pr = [(.012, 0), (.017, .030), (.012, .046), (.0205, .185), (.0135, .212), (.0235, .234), (.0135, .256), (.0265, .39), (.0235, .47), (.0145, .492), (.0245, .513), (.019, .532), (.023, .56), (.023, ln)]
    ha, hb = .185, .118
    for i in range(4):
        a = TAU * (i + .5) / 4
        def leg(p, a=a):
            t = p[2] / ln
            q = ha + (hb - ha) * t
            return q * math.cos(a) + p[0], q * math.sin(a) + p[1], p[2]
        wd.add(turned(pr, 8), chain(leg, M))
        br.add(turned([(.013, 0), (.0182, .010), (.0182, .028)], 8), chain(leg, M))
        b = a + TAU / 4   # stretchers above the ring
        z = .41
        q = ha + (hb - ha) * z / ln
        A, C = np.array((q * math.cos(a), q * math.sin(a), z)), np.array((q * math.cos(b), q * math.sin(b), z))
        wd.add(pipe([A + (C - A) * t for t in (0, .40, .5, .60, 1)], [.0085, .0085, .0155, .0085, .0085], 7, False), M)
    z = .234
    q = ha + (hb - ha) * z / ln + .024
    br.add(pipe([(q * math.cos(TAU * i / 24), q * math.sin(TAU * i / 24), z) for i in range(24)], .0098, 6, closed=True), M)
    br.make(); wd.make()


def stools():
    stool((-2.40, -4.30, 0), 7, palette.burgundy_velvet(), 1)
    stool((-2.40, -3.45, 0), 45, palette.burgundy_velvet(), 2)
    stool((-2.37, -2.58, 0), -14, palette.burgundy_velvet(), 3)


# ---- the trolley -------------------------------------------------------------------------

def cart(at=(-4.36, 1.40, 0), turn=96):
    """The drinks trolley, near black: two D-shaped trays with spindle galleries between caned scroll sides, on spoked wheels.
    Built with its handle at -x and its round end at +x, .46 wide."""
    from bar_cart import trolley
    trolley(at, turn, Bar)


def dragon():
    import bar_dragon
    x, y = P.m((P.l1 + .26, 0, -.24))[:2]
    a = P.at(P.l1 + .26)
    bar_dragon.place((x, y, TOP - .0025), math.degrees(math.atan2(a[3], a[2])), SOF - TOP + .0025)


def build():
    if not os.path.exists(bar_sheet.OUT):
        bar_sheet.make()
    counter(); canopy(); column(); brackets(); pier(); back_bar(); stock(); lights(); counter_things(); stools()
    dragon()
    cart()


# ---- pictures ----------------------------------------------------------------------------

VIEWS = dict(seat=((-2.4, -3.45, 1.35), (-4.4, -3.45, 1.62), 88), seatup=((-2.4, -3.45, 1.35), (-3.9, -3.45, 2.35), 80), left=((-2.4, -3.45, 1.35), (-3.3, -4.6, 1.45), 75), right=((-2.4, -3.45, 1.35), (-3.3, -2.5, 1.6), 75),
             fire=((.3, 2.0, 1.25), (-3.4, -3.0, 1.35), 42), front=((.4, -2.6, 1.5), (-3.2, -3.2, 1.3), 58), dragon=((-1.95, -2.05, 1.55), (-3.2, -2.5, 1.68), 48), panel=((-1.5, -3.0, .95), (-2.9, -3.1, .6), 50),
             shelf=((-3.5, -3.3, 1.55), (-4.6, -4.35, 1.55), 60), cart=((-2.3, 2.7, 1.2), (-4.35, 1.42, .55), 40), stools=((-1.2, -2.2, 1.25), (-2.5, -3.3, .6), 60), crown=((-1.6, -1.6, 1.6), (-3.2, -2.8, 2.5), 50))


def room():
    """Bare stand-ins for the room, for these pictures only."""
    k = lambda n, c, r: m3.solid('stage_' + n, c, r)
    kit.box('stage_floor', (-4.7, -5.4, -.05), (4.7, 5.6, 0), k('floor', (.050, .026, .014), .28))
    kit.box('stage_left', (-4.75, -5.4, 0), (-4.7, 5.6, 5), k('wall', (.030, .028, .034), .7))
    kit.box('stage_back', (-4.7, -5.45, 0), (4.7, -5.4, 5), k('wall', (.030, .028, .034), .7))
    kit.box('stage_case', (-4.7, -1.45, 0), (-4.32, .75, 3.4), k('case', (.020, .013, .009), .5))
    kit.box('stage_right', (4.7, -5.4, 0), (4.75, 5.6, 5), k('wall', (.030, .028, .034), .7))
    kit.box('stage_ceiling', (-4.7, -5.4, 5), (4.7, 5.6, 5.05), k('ceil', (.10, .08, .06), .8))
    for p, w, c, r in (((0, 5.2, .5), 260, (1, .42, .14), .3), ((0, .95, 3.1), 190, (1, .56, .26), .35), ((3.0, -5.0, 1.6), 25, (1, .52, .2), .1), ((1.8, -2.1, 1.3), 14, (1, .48, .16), .05), ((-3.6, 2.4, 1.6), 12, (1, .5, .2), .05)):
        m3.LIGHTS.append(dict(p=list(p), w=w, c=list(c), r=r, group='stage'))


if __name__ == '__main__':
    names = sys.argv[1:] or ['seat', 'fire', 'front']
    m3.start()
    build()
    import collections
    cnt = collections.Counter()
    for o in bpy.data.objects:
        if o.type == 'MESH':
            cnt[o.name.split('.')[0]] += sum(len(p.vertices) - 2 for p in o.data.polygons)
    print('TRIANGLES', m3.tris()[0], cnt.most_common(70))
    room()
    first = True
    for v in names:
        eye, to, fov = VIEWS[v]
        if first:
            m3.look(f'{OUT}/{v}.jpg', eye, to, fov, (960, 720), 32, exposure=1.2)
            first = False
        else:  # same scene, another place to stand
            from mathutils import Vector
            sc = bpy.context.scene
            cam = sc.camera
            cam.data.angle = math.radians(fov)
            cam.location = eye
            cam.rotation_euler = (Vector(to) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
            sc.render.filepath = f'{OUT}/{v}.jpg'
            bpy.ops.render.render(write_still=True)
