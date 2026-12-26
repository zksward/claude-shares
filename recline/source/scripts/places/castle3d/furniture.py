"""The castle chamber's furniture: settle, two armchairs, iron-bound chest, furs, trestle table with its seats, canopied high seat,
book press, lectern, window squabs. Each piece is modelled round the origin facing -Y, standing on z = 0, and then placed (PIECES).
python furniture.py PIECE [view ...] | room [view ...] | count | shelves (prints the shelf boxes)"""
import math
import os
import sys

import place  # noqa: F401
import numpy as np
import bpy

import m3
import palette
from m3 import kit
import furniture_kit as fk
from furniture_kit import TAU, T, Wood, arch, axes, cusped, foil, line, ogee, ring
from furniture_soft import pelt, squab
from seating_kit import cushion as _cushion

UP = (0, 0, 1)
NOSE = [(-.030, -.016), (-.030, .012), (.004, .012), (.012, .006), (.012, -.002), (.004, -.006), (.002, -.016)]          # moulded edge of a seat: +x is outward
CORNICE = [(-.020, -.040), (.004, -.040), (.006, -.028), (.014, -.022), (.018, -.006), (.034, .006), (.040, .010), (.040, .024), (.034, .030), (-.020, .030)]
CAP = [(-.036, 0), (-.037, .010), (-.030, .020), (-.012, .026), (.012, .026), (.030, .020), (.037, .010), (.036, 0)]     # rounded top of an arm


def side(s, x): return axes((x, 0, 0), (0, s, 0), (-s, 0, 0), (0, 0, 1))          # a board standing along Y; its good face looks to s * x
def facing(turn, at=(0, 0, 0)): return T(at, turn)


def light(x0, x1, z0, zs, tall=1.6, plain=False):
    """One pierced light with a trefoiled head, springing at zs, as a closed outline."""
    w = (x1 - x0) / 2; c = (x0 + x1) / 2
    L = [(-1, 0), (-.93, .34), (-.70, .60), (-.40, .66), (-.50, .92), (-.36, 1.22), (0, tall)] if not plain else [(-1, 0), (-.92, .42), (-.66, .84), (-.34, 1.18), (0, 1.45)]
    q = [(c + a * w, zs + h * w) for a, h in L]; return [(x0, z0), (x1, z0)] + [(2 * c - x, z) for x, z in q[:-1]] + q[::-1][:1] + q[:-1][::-1]


def window(w, x0, x1, z0, z1, y, d=.012, lights=2, both=False, wd=.014, ch=None):
    """Gothic window tracery sawn out of one board and bevelled, as joiners did it: trefoiled lights, quatrefoils between their heads,
    small trefoils in the corners. Blind (its back against a panel at y) or, with `both`, open and good from both sides."""
    W = x1 - x0; r = ((W - wd) / lights - wd) / 2; p = 2 * r + wd; H = []; m = min(wd * .8, .4 * r)
    room = z1 - z0 - 2 * m; rows = 2 if lights == 3 and room > 4.3 * r + r else 1; head = (2.62 if lights > 1 else 1.72) * r + (1.30 * r if rows == 2 else 0); zs = z1 - m - head; cs = [x0 + wd + r + i * p for i in range(lights)]
    for c in cs: H.append(light(c - r, c + r, z0 + m, zs))
    c0 = (x0 + x1) / 2; ze = zs + 1.96 * r
    if lights == 1:
        for e in (-1, 1): H.append(foil(c0 + e * r * .74, zs + 1.42 * r, r * .20, 3, 1))
    else:
        for c in (np.array(cs[:-1]) + p / 2): H.append(foil(c, ze, r * .62, 4, 4))
        for e in (-1, 1): H.append(foil(c0 + e * (W / 2 - wd - r * .46), zs + 2.12 * r, r * .44, 3, 3, 0 if rows == 1 else .2 * e))
        if rows == 2:
            H.append(foil(c0, ze + 1.24 * r, r * .64, 4, 4))
            for e in (-1, 1): H.append(foil(c0 + e * p * .92, ze + 1.22 * r, r * .48, 3, 3))
    w.plate([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], y - (d / 2 if both else d), y + (d / 2 if both else 0), min(d * .42, wd * .30) if ch is None else ch, H, back=both)


def arcade(w, x0, x1, z0, z1, y, n, d=.010, wd=.013, back=False, hang=False):
    """A row of blind trefoiled lights sawn out of one board."""
    p = (x1 - x0 - wd) / n; r = (p - wd) / 2; ch = min(d * .42, wd * .3); zt = z1 - wd * .7 - 1.6 * ch; H = [light(x0 + wd + i * p, x0 + wd + i * p + 2 * r, z0 + wd * .7, zt - 1.6 * r) for i in range(n)]
    if r > .03: H += [foil(x0 + wd / 2 + i * p, zt - r * .32, r * .23, 3, 1) for i in range(1, n)]
    out = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    if hang: L = [light(x0 + wd + i * p, x0 + wd + i * p + 2 * r, z0, zt - 1.6 * r) for i in range(n)]; out[1:1] = [q for l in L for q in (l[0], *l[:1:-1], l[1])]; H = H[n:]     # open below, like a fringe
    w.plate(out, y - d, y, ch, H, back=back)


FLEURON = np.array([(-.020, 0), (-.012, .010), (-.024, .014), (-.031, .028), (-.022, .038), (-.012, .033), (-.010, .046), (0, .064), (.010, .046), (.012, .033), (.022, .038), (.031, .028), (.024, .014), (.012, .010), (.020, 0)])


def cresting(w, x0, x1, z, y, n, s=1.0, th=.012):
    """Brattishing: a row of carved leaves along the top of a cornice, no two quite alike."""
    for i in range(n):
        x = x0 + (i + .5) * (x1 - x0) / n; k = s * w.g.uniform(.94, 1.06)
        with w.at((x, y, z - .002), lean=w.g.normal(0, 1.5)): w.plate(FLEURON[::-1] * k, -th / 2, th / 2, .003)


def frame(w, xs, z0, z1, y, th, stile=.055, bot=.06, top=.055, ch=.005):
    """Rails and stiles round panels whose edges are at xs. Returns the panel openings."""
    w.box((xs[0], y, z0), (xs[-1], y + th, z0 + bot), ch, 'x'); w.box((xs[0], y, z1 - top), (xs[-1], y + th, z1), ch, 'x'); out = []
    for i, x in enumerate(xs):
        a, b = (x, x + stile) if i == 0 else (x - stile, x) if i == len(xs) - 1 else (x - stile / 2, x + stile / 2)
        w.box((a, y + .001, z0 + bot), (b, y + th - .001, z1 - top), ch * .8, 'z', skip='zZ'); out.append((a, b))
    return [(out[i][1], out[i + 1][0]) for i in range(len(xs) - 1)], z0 + bot, z1 - top


def pegs(w, pts, y, r=.0055):
    """Oak pins standing a hair proud of the joints."""
    for x, z in pts: w.turned([(r, -.001), (r * .9, .0022), (0, .0030)], (x + w.g.normal(0, .001), y, z), 6, (1, 0, 0), (0, 0, 1), rot=w.g.uniform(0, 1))


def cushion(name, at, face, up, w, h, th, part=None, mat=None, seed=1, cord=None, n=12, **k):
    _cushion(name, at, face, up, w, h, th, mat or fk.covers(), None, seed, n, cord=cord or fk.gold(), **k) if part is None else _cushion_on(name, at, face, up, w, h, th, part, seed, n, cord or fk.gold(), **k)


def _cushion_on(name, at, face, up, w, h, th, part, seed, n, cord, **k):
    import seating_kit as sk
    old = sk.on_sheet; sk.on_sheet = fk.on_cover
    try: _cushion(name, at, face, up, w, h, th, fk.covers(), part, seed, n, cord=cord, **k)
    finally: sk.on_sheet = old


# ---- fireside ----------------------------------------------------------------------------------

def settle():
    """High-backed: linenfold below and behind, blind tracery along the head, leafy poppy-heads on the ends."""
    b, c = Wood('furniture_settle', fk.oak(), 'map'), Wood('furniture_settle_carving', fk.carved()); X = .835
    # front
    xs = np.linspace(-X, X, 6); op, z0, z1 = frame(b, xs, .015, .405, -.285, .045, .06, .085, .05)
    for x0, x1 in op: c.linenfold(x0 - .004, x1 + .004, z0 - .004, z1 + .004, -.258, 2, .016)
    c.run([(-X, -.285, .092), (X, -.285, .092)], UP, [(-.004, -.010), (-.004, .012), (.004, .008), (.012, -.002), (.013, -.010)], caps=False); pegs(b, [(x, z) for x in xs[1:-1] for z in (.060, .380)], -.285)
    b.box((-X, -.300, .405), (X, .20, .432), .004, 'x', skip='xXZ'); c.run([(-X, -.300, .419), (X, -.300, .419)], UP, NOSE, caps=False)
    # back
    b.box((-X, .232, .004), (X, .250, 1.44), .002, 'z', skip='xXzZ')
    for z, h in ((.41, .075), (.965, .085), (1.375, .075)): b.box((-X, .200, z), (X, .262, z + h), .005, 'x', skip='xX')
    b.box((-X, .235, .006), (X, .262, .10), .005, 'x', skip='xXz')
    for i, x in enumerate(xs):
        q = np.clip(x, -X + .03, X - .03)
        b.box((q - .03, .201, .485), (q + .03, .261, .965), .004, 'z', skip='zZ'); b.box((q - .03, .201, 1.05), (q + .03, .261, 1.375), .004, 'z', skip='zZ')
        if 0 < i < 5: c.run([(q, .201, 1.052), (q, .201, 1.372)], (0, -1, 0), [(-.010, 0), (-.006, .008), (0, .012), (.006, .008), (.010, 0)], caps=False)
    for i in range(5):
        a, e = max(xs[i] + .03, -X + .06), min(xs[i + 1] - .03, X - .06); c.linenfold(a - .004, e + .004, .48, .969, .230, 2, .018)
        window(c, a - .002, e + .002, 1.048, 1.377, .2325, .017, 2, wd=.017)
    pegs(b, [(x, z) for x in xs[1:-1] for z in (.45, .99, 1.025, 1.41)], .200)
    c.run([(-.885, .275, 1.462), (-.885, .185, 1.462), (.885, .185, 1.462), (.885, .275, 1.462)], UP, [(-p, q) for p, q in CORNICE], caps=False); b.box((-.88, .19, 1.45), (.88, .275, 1.490), .003, 'x', skip='yz')
    cresting(c, -.80, .80, 1.490, .180, 23, 1.2)
    # ends
    out = [(-.300, .0), (-.200, .0), (-.185, .035), (-.10, .062), (0, .072), (.10, .062), (.185, .035), (.20, 0), (.285, 0), (.285, 1.50), (.180, 1.50)] + line([(.180, 1.32), (.172, 1.15), (.135, .97), (.060, .845), (-.050, .775), (-.170, .745), (-.300, .735)])(np.linspace(0, 1, 17)).tolist()
    for s in (-1, 1):
        o = [(y * s, z) for y, z in out]
        with b.at(side(s, s * .890)): b.plate(o, 0, .055, .005)
        with c.at(side(s, s * .8905)):
            m = lambda p: [(y * s, z) for y, z in p]
            x0, x1 = sorted((s * -.235, s * .150)); window(c, x0, x1, .165, .665, 0, .013, 2, wd=.018)
            c.rib([(x0 - .012, .145), (x1 + .012, .145)], .014, .010); c.rib([(s * .225, .15), (s * .225, 1.36)], .013, .009); c.rib(foil(s * .222, 1.425, .034, 4, 3), .009, .009, True)
        p = np.array(out[10:]); P = np.c_[np.full(len(p), s * .8625), p[:, 0], p[:, 1] - .004]; n = np.gradient(P, axis=0); n = np.cross(n, (1, 0, 0)); n *= np.sign(n[:, 2:] + 1e-9) ; n[0] = n[1]
        c.run(P, np.where(np.abs(n) < 1e-6, 0, n), [(x * .86, z * .8) for x, z in CAP])
        c.volute((s * .8625, -.292, .722), (0, -1, 0), (0, 0, 1), .030, .009, 1.3, .013, .007, start=1.2, sides=6, n=15)
        b.box((s * .8625 - .036, -.330, 0), (s * .8625 + .036, -.262, .15), .006, 'z'); b.box((s * .8625 - .028, -.322, .15), (s * .8625 + .028, -.262, .665), .006, 'z'); c.run([(s * .8625 + e * .036, -.262 - .068 * (f > 0), .15) for e, f in ((-1, 0), (-1, 1), (1, 1), (1, 0))], UP, [(-.012 * 1, 0), (.004, 0), (.004, .008), (-.012, .022)], caps=False)
        c.form(fk.poppy(1300), (s * .8625, .232, 1.500), scale=1.16)
        b.box((s * .8625 - .036, .185, 1.495), (s * .8625 + .036, .280, 1.506), .004)
    b.done(); c.done()
    red = palette.red_velvet()
    squab('furniture_settle_squab', .822, .235, .430, .078, red, fk.gold(), 4, 30, 10, .034, .026, ((-.42, -.04, .19), (.40, -.02, .20), (0, .02, .10)), tassels=(-1,))
    for o in bpy.data.objects:
        if o.name.startswith('furniture_settle_squab'): o.location.y = -.042
    cushion('furniture_settle_fleurs', (-.585, .070, .715), (.40, -1, .36), (0, .25, 1), .43, .42, .19, 'fleurs', seed=2, sag=.05, bend=.10, rot=-5, tassels='low')
    cushion('furniture_settle_green', (-.330, -.030, .680), (.12, -1, .50), (-.10, .4, 1), .38, .37, .22, mat=fk.green(), seed=5, sag=.09, rot=8, chop=.55, n=14, cord=fk.gold())
    cushion('furniture_settle_pome', (.590, .075, .715), (-.40, -1, .34), (0, .25, 1), .43, .42, .19, 'pome', seed=9, sag=.05, bend=.10, rot=4, tassels='low')


def armchair(kind):
    """A box-seated Gothic great chair. 'velvet': gabled head with tracery you can see the fire through; 'fur': square head between poppy-heads, a pelt thrown over."""
    N = 'furniture_chair_' + kind; b, c = Wood(N, fk.oak(), 'map'), Wood(N + '_carving', fk.carved()); X = .315; H = 1.20 if kind == 'fur' else 1.14
    for s in (-1, 1):
        x = s * X
        b.box((x - .036, -.300, 0), (x + .036, -.232, .712), .007, 'z', wob=.0006); b.box((x - .036, .215, 0), (x + .036, .285, H + .04), .007, 'z', wob=.0006)
        c.run([(x + e * .036, -.232 if f == 0 else -.300, .012) for e, f in ((-1, 0), (-1, 1), (1, 1), (1, 0))], UP, [(-.012, 0), (.009, 0), (.009, .030), (-.0, .046), (-.012, .046)], caps=False)
        # side: seat panel with arches, pierced board beneath the arm
        with b.at(side(s, s * (X + .012))):
            b.box((-.235, .003, .02), (.235, .026, .100), .004, 'x', skip='xX'); b.box((-.235, .003, .375), (.235, .026, .440), .004, 'x', skip='xX'); b.box((-.235, .012, .095), (.235, .020, .38), .001, 'z', skip='xXzZ')
        with c.at(side(s, s * (X + .012))): arcade(c, -.225, .215, .100, .372, .012, 3, .011, .014)
        hol = [arch(q - .050, q + .050, .475, .570, .066, 5) for q in (-.155, -.025, .105)]
        with b.at(side(s, s * (X + .012))):
            b.plate([(-.233, .436), (.216, .436), (.216, .672), (-.233, .672)], 0, .024, .005, [[(s * y, z) for y, z in h] for h in hol] if s > 0 else [[(-y, z) for y, z in h] for h in hol]) if s > 0 else b.plate([(-.216, .436), (.233, .436), (.233, .672), (-.216, .672)], 0, .024, .005, [[(-y, z) for y, z in h] for h in hol])
        for h in hol:
            q = [(y, z) for y, z in h]; a, e = q[0][0] + .003, q[-1][0] - .003
            with c.at(side(s, x)): c.rib([(s * y, z) for y, z in cusped(a, e, .570, .058, 3)], .009, .010, both=True)
        A = line([(x, .220, .700), (x, .10, .692), (x, -.06, .686), (x, -.20, .694), (x, -.292, .700)])(np.linspace(0, 1, 9)); c.run(A, UP, [(p * 1.04, z) for p, z in CAP], caps=True)
        c.volute((x, -.300, .698), (0, -1, 0), (0, 0, 1), .030, .008, 1.35, .0145, .007, start=1.35, sides=7, n=17)
        for e in (-1, 1): c.turned([(.020, 0), (.022, .006), (.015, .010), (.017, .014), (0, .020)], (x + e * .034, -.268, .640), 8, (0, 1, 0), (0, 0, e))
    # front of the box, seat
    f = .285; b.box((-X + .03, -.292, .02), (X - .03, -.262, .100), .005, 'x', skip='xX'); b.box((-X + .03, -.292, .370), (X - .03, -.262, .430), .005, 'x', skip='xX'); b.box((-.026, -.291, .100), (.026, -.262, .370), .004, 'z', skip='zZ')
    for e in (-1, 1): c.linenfold(*sorted((e * .026, e * (X - .032))), .098, .372, -.270, 2, .016)
    b.box((-X + .01, -.285, .425), (X - .01, .225, .450), .004, 'x', skip='xX'); c.run([(-X + .034, -.292, .438), (X - .034, -.292, .438)], UP, NOSE, caps=False)
    # back
    w = X - .034; b.box((-w, .228, .44), (w, .272, .520), .005, 'x', skip='xX'); b.box((-w, .228, .690), (w, .272, .745), .005, 'x', skip='xX'); b.box((-w, .228, H - .075), (w, .272, H), .005, 'x', skip='xX'); b.box((-w, .245, .02), (w, .269, .455), .003, 'z', skip='xXzZ')
    b.box((-w, .250, .515), (w, .262, .695), .001, 'z', skip='xXzZ')
    for e in (-1, 1): c.linenfold(*sorted((e * .022, e * w)), .518, .693, .250, 2, .015)
    b.box((-.022, .230, .52), (.022, .270, .692), .004, 'z', skip='zZ')
    if kind == 'velvet':
        window(c, -w - .002, w + .002, .743, H - .073, .250, .026, 3, both=True, wd=.019)
        g = [(-X - .02, H), (X + .02, H)]; top = ogee(-X - .010, X + .010, H, H + .035, .235, 7, legs=False); body = [(-X - .010, H - .003)] + top + [(X + .010, H - .003)]
        c.plate(body[::-1], .232, .268, .006, [foil(0, H + .105, .052, 4, 3)])
        for y, m in ((.231, 1), (.269, -1)):
            with c.at(axes((0, y, 0), (m, 0, 0), (0, m, 0), (0, 0, 1))):
                c.rib([(x * .955, z - .013) for x, z in top], .022, .011); c.rib(ring(0, H + .105, .064, 14), .012, .010, True)
                for e in (-1, 1): c.rib(foil(e * .165, H + .042, .024, 3, 2), .008, .009, True)
        for x, z in top[2:-2:2]:                               # crockets creeping up the gable
            if abs(x) > .03: 
                with c.at((x, .250, z - .006), lean=np.sign(x) * 38): c.plate(FLEURON[::-1] * .72, -.008, .008, .003)
        c.form(fk.poppy(900), (0, .250, H + .255), scale=.78)
        for s in (-1, 1):
            c.turned([(.030, 0), (.034, .006), (.034, .014), (.024, .020), (.024, .026), (.030, .032), (.0, .125)], (s * X, .25, H + .04), 4, rot=math.pi / 4, flat=True); c.turned([(.006, 0), (.014, .010), (.012, .020), (0, .030)], (s * X, .25, H + .150), 7)
    else:
        window(c, -w - .002, w + .002, .743, H - .073, .250, .026, 3, both=True, wd=.019)
        c.run([(-X - .036, .29, H + .012), (-X - .036, .212, H + .012), (X + .036, .212, H + .012), (X + .036, .29, H + .012)], UP, [(-p * .55, q * .6) for p, q in CORNICE], caps=False); b.box((-X - .036, .214, H), (X + .036, .288, H + .030), .004, 'x')
        for s in (-1, 1): c.form(fk.poppy(900), (s * X, .250, H + .030), scale=.92)
    b.done(); c.done()
    if kind == 'velvet':
        squab(N + '_squab', .268, .245, .450, .080, palette.red_velvet(), fk.gold(), 7, 14, 12, .034, .024, ((0, -.03, .16),), tassels=(-1,))
        for o in bpy.data.objects:
            if o.name.startswith(N + '_squab'): o.location.y = -.030
        cushion(N + '_cushion', (.015, .120, .720), (.06, -1, .26), (0, .22, 1), .42, .38, .18, 'roses', seed=21, sag=.05, rot=-5, bend=.06)
    else:                                                       # the pelt: down the back, over the seat, off its front edge
        q = line([(.302, .800), (.312, 1.00), (.310, 1.18), (.285, 1.256), (.235, 1.258), (.205, 1.18), (.196, .95), (.190, .70), (.176, .540), (.120, .482), (-.02, .468), (-.20, .474), (-.302, .470), (-.340, .435), (-.346, .33), (-.340, .225)]); Lq = q.length

        def surf(x, v):
            p = q(np.clip(v, 0, 1)); on = np.clip((v * Lq - .55) / .3, 0, 1) * np.clip((1.45 - v * Lq) / .2, 0, 1); y = p[..., 0] - .030 * (np.abs(x) / .28) ** 2 * (v * Lq > .5) * np.clip((1.05 - v * Lq) / .1, 0, 1) ; z = p[..., 1] - .016 * np.exp(-(x / .16) ** 2) * on + .012 * np.sin(x * 14 + 5 * v) * (1 - on) * (p[..., 1] < .43)
            return np.stack([x + .015 * np.sin(v * 7), y, z], -1)
        half = lambda v: np.interp(v * Lq, [0, .06, .2, .38, .50, .62, .95, 1.15, 1.30, 1.46, 1.58, 1.70, 1.85, 1.92], [.05, .13, .20, .25, .262, .25, .245, .262, .268, .268, .275, .235, .13, .04])
        hide = Wood(N + '_hide', palette.leather()); hide.g = np.random.default_rng(1)
        pelt(N + '_pelt', surf, half, fk.fur('grey'), 2600, .082, .017, 5, 14, 40, flow=lambda k, v: (k * .45, np.tanh((v * Lq - .49) / .05)), lean=(5, 17), thick=.014, edge=.24, scale=.34, under=hide); hide.done()


def chest():
    """Low oak chest bound in iron, broad and flat enough to serve as the fireside table. Its lock faces the settle. Top z .450."""
    b, lid, i, c = Wood('furniture_chest', fk.oak(), 'map'), Wood('furniture_chest_lid', fk.worn(), 'map'), Wood('furniture_chest_iron', palette.iron()), Wood('furniture_chest_carving', fk.carved()); L, D = .545, .255
    for s in (-1, 1):                                            # planks, with stiles that run down to make the feet
        y0, y1 = sorted((s * D, s * (D - .030)))
        b.box((-L + .10, y0 + .003, .090), (L - .10, y1 - .003, .236), .005, 'x', skip='xX', wob=.001); b.box((-L + .10, y0 + .003, .239), (L - .10, y1 - .003, .395), .005, 'x', skip='xX', wob=.001)
        for e in (-1, 1):
            x0, x1 = sorted((e * L, e * (L - .115))); b.box((x0, y0, 0), (x1, y1, .398), .007, 'z', wob=.001)
            x0, x1 = sorted((e * (L - .004), e * (L - .030))); b.box((x0, -D + .022, .09), (x1, D - .022, .396), .004, 'y', skip='yY') if s > 0 else None
    b.box((-L + .03, -D + .03, .09), (L - .03, D - .03, .10), .002, skip='xXyYZ')
    ws = [(-.272, -.092), (-.089, .096), (.099, .272)]
    for k, (y0, y1) in enumerate(ws): e = (.004, -.003, .002)[k]; lid.box((-.501, y0, .402), (.501, y1, .450), .0045, 'x', skip='z')
    for s in (-1, 1): x0, x1 = sorted((s * .5015, s * .575)); lid.box((x0, -.276, .401), (x1, .276, .4495), .004, 'y', wob=.0008)
    lid.box((-.5, -.262, .398), (.5, .262, .403), .001, 'x', skip='xXyYZ')
    # iron: straps over the lid and down both faces, ending in a split leaf
    def stud(at, x, y, r=.0085): i.turned([(r, -.001), (r * .8, r * .42), (0, r * .62)], at, 6, x, y, rot=i.g.uniform(0, 1))
    t = .0035
    for x, wd in ((-.335, .042), (0, .050), (.335, .042)):
        h = wd / 2; i.box((x - h, -.279, .450), (x + h, .279, .450 + t), .0014, 'y', skip='z', wob=.0004)
        for s in (-1, 1):
            z = [(x - h, .4535), (x + h, .4535), (x + h, .397), (x - h, .397)]
            i.box((x - h, s * .2765 - t / 2, .398), (x + h, s * .2765 + t / 2 + 0, .4535), .0012, 'z')
            tip = [(x - h, .385), (x - h, .185), (x - h * 1.9, .165), (x - h * 2.0, .135), (x - h * 1.1, .128), (x - h * .55, .150), (x, .100), (x + h * .55, .150), (x + h * 1.1, .128), (x + h * 2.0, .135), (x + h * 1.9, .165), (x + h, .185), (x + h, .385)]
            with i.at(T(turn=0 if s < 0 else 180)):
                sx = 1 if s < 0 else -1; i.plate([(sx * a, zz) for a, zz in tip], -D - t, -D + .0032, .0012, back=False)
                for zz in ((.350, .265, .195, .142) if x else (.150, .195)): stud((sx * x + i.g.normal(0, .001), -D - t, zz), (1, 0, 0), (0, 0, 1))
            pass
        for y in (-.235, -.12, 0, .12, .235): stud((x + i.g.normal(0, .001), y, .450 + t), (1, 0, 0), (0, 1, 0), .008)
        with i.at((x, .272, .402)): i.tube([(-h, 0, 0), (h, 0, 0)], .010, 8)
    # lock, hasp, end handles, corner irons
    lk = [(-.062, .378), (-.070, .300), (-.055, .262), (-.018, .250), (0, .225), (.018, .250), (.055, .262), (.070, .300), (.062, .378)]
    i.plate(lk, -D - t * 2, -D + .001, .0014, back=False); i.box((-.017, -D - .014, .285), (.017, -D - t * 2, .398), .002, 'z', skip='Y'); i.tube([(-.010, -D - .012, .330), (-.010, -D - .026, .330), (.010, -D - .026, .330), (.010, -D - .012, .330)], .0035, 5)
    for x, zz in ((-.052, .365), (.052, .365), (-.055, .290), (.055, .290)): stud((x, -D - t * 2, zz), (1, 0, 0), (0, 0, 1), .006)
    for s in (-1, 1):
        with i.at(T((s * L, 0, 0), 90 * s)):
            i.plate(foil(0, .300, .046, 4, 2), -t, .001, .0012, back=False); i.tube([(0, -.002, .312), (0, -.018, .314), (0, -.018, .298), (0, -.002, .296)], .005, 5)
            a = np.linspace(-1.25, 1.25, 11) + math.pi; i.tube([(.056 * math.sin(q), -.018 - .010 * (1 - math.cos(q - math.pi)), .250 + .056 * -math.cos(q) * 1.0) for q in a][::1] + [], [.0045 + .0025 * math.cos(q - math.pi) for q in a], 6); i.tube([(-.053, -.022, .267), (0, -.014, .3055), (.053, -.022, .267)], .0045, 5)
        for f in (-1, 1):
            for z in (.045, .360):
                x0, x1 = sorted((s * (L + t), s * (L - .062))); i.box((x0, *sorted((f * (D + t), f * (D - .002)))[:1], z - .017), (x1, sorted((f * (D + t), f * (D - .002)))[1], z + .017), .0012, 'x'); y0, y1 = sorted((f * (D + t), f * (D - .060))); i.box((*sorted((s * (L + t), s * (L - .002)))[:1], y0, z - .017), (sorted((s * (L + t), s * (L - .002)))[1], y1, z + .017), .0012, 'y')
                if f < 0: stud((s * (L - .044), -D - t, z), (1, 0, 0), (0, 0, 1), .007)
    for e in (-1, 1):                                             # chip-carved roundels
        x = e * .168; z = .243; c.rib(ring(x, z, .082, 22), .012, .009, True, y=-D + .003); c.rib(ring(x, z, .068, 18), .005, .005, True, y=-D + .003)
        for k in range(6):
            a = k * TAU / 6 + .26; r = .064; u = np.linspace(0, 1, 7); hw = .0165 * np.sin(np.pi * u); d = np.array([math.cos(a), math.sin(a)]); n = np.array([-d[1], d[0]])
            c.rib([tuple(np.array([x, z]) + d * r * t_ + n * w_) for t_, w_ in zip(u, hw)] + [tuple(np.array([x, z]) + d * r * t_ - n * w_) for t_, w_ in list(zip(u, hw))[-2:0:-1]], .005, .007, True, y=-D + .003)
        c.turned([(.011, 0), (.008, .007), (0, .010)], (x, -D + .002, z), 8, (1, 0, 0), (0, 0, 1))
    for o in (b, lid, i, c): o.done()


def joint_stool():
    """A small carved stool between the armchairs, for a cup. Top z .520."""
    b, c = Wood('furniture_stool', fk.oak(), 'map'), Wood('furniture_stool_carving', fk.carved()); t = Wood('furniture_stool_top', fk.worn(), 'map'); t.box((-.205, -.150, .488), (.205, .150, .520), .008, 'x'); t.done()
    for s in (-1, 1):
        o = [(-.125, 0), (-.060, 0), (-.045, .05), (0, .115), (.045, .05), (.060, 0), (.125, 0), (.105, .25), (.120, .490), (-.120, .490), (-.105, .25)]
        with b.at(side(s, s * .165) @ T((0, 0, 0), tilt=0)): b.plate(o, 0, .026, .005, [foil(0, .300, .036, 4, 3)])
        y = s * .128
        with b.at(T(turn=0 if s < 0 else 180)): b.plate([(-.195, .488), (-.195, .440), (-.165, .405)] + [(x, .405 + .040 * math.cos(x / .165 * math.pi * 2.5) ** 2 * (abs(x) < .16)) for x in np.linspace(-.14, .14, 25)] + [(.165, .405), (.195, .440), (.195, .488)], -.140, -.118, .004, grain='x')
    b.box((-.142, -.012, .16), (.142, .012, .215), .004, 'x'); b.done()
    for f in (0, 180):
        with c.at(T(turn=f)): c.rib([(-.18, .474), (.18, .474)], .008, .006, y=-.140)
    c.done()


def furs():
    """Two hides before the hearth, brown under pale: in room coordinates. All below z .04 apart from a few hairs."""
    def hide(cx, cy, turn, L, W, z, legs, wob):
        a = math.radians(turn); half = lambda v: W * (np.clip(np.sin(np.pi * np.clip(np.asarray(v) * .94 + .03, 0, 1)), 0, 1) ** .42 * (.80 + .08 * np.cos(np.asarray(v) * 9 + wob)) + legs * (np.exp(-((v - .16) / .055) ** 2) + 1.05 * np.exp(-((v - .84) / .060) ** 2)) - .50 * np.exp(-(np.asarray(v) / .05) ** 2) - .2 * np.exp(-((1 - np.asarray(v)) / .05) ** 2)).clip(.10)

        def surf(x, v):
            y = (.5 - v) * L + .045 * np.sin(x * 7 + wob) + .05 * np.sin(v * 4 + wob) * 0; x = x + .04 * np.sin(v * 5 + wob) + .10 * np.sign(x) * 0; return np.stack([cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a), z(cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a)) + 0 * x], -1)
        return surf, half
    s, h = hide(1.10, 2.930, 82, 1.42, .44, lambda x, y: 0 * x + .003, .16, 1.0)
    pelt('furniture_fur_brown', s, h, fk.fur('brown'), 2780, .080, .020, 11, 14, 34, flow=lambda k, v: (k * .55, 1 + 0 * k), lean=(5, 16), thick=.012, edge=.24, scale=.36)
    rise = lambda x, y: .003 + .020 * np.clip(np.maximum((x - .22) / .10, (3.02 - y) / .12), 0, 1)
    s, h = hide(.16, 2.98, 104, 1.02, .36, rise, .13, 2.4)
    pelt('furniture_fur_pale', s, h, fk.fleece(), 2450, .062, .0155, 12, 12, 24, flow=lambda k, v: (k * .7, .8 + 0 * k), lean=(8, 24), thick=.013, edge=.26, curl=.22, scale=.30)
    s, h = hide(.0, 2.665, 63, .84, .30, lambda x, y: 0 * x + .003, .12, 4.0)
    pelt('furniture_fur_pale2', s, h, fk.fleece(), 1700, .060, .0155, 13, 10, 20, flow=lambda k, v: (k * .7, .8 + 0 * k), lean=(8, 24), thick=.013, edge=.26, curl=.22, scale=.30)


# ---- the long table ----------------------------------------------------------------------------

def plank(w, x0, x1, y0, y1, z0, z1, n=12, wear=.006, r=.012, seed=1):
    """A thick old board along Y: flat on top, its long edges worn into slow hollows."""
    g = np.random.default_rng(seed); y = np.linspace(y0, y1, n + 1); a, b = (fk.noise(y, 0 * y, seed + k, .8) * wear * .5 - wear * .4 * (k == 9) for k in (1, 2)); e = [g.uniform(.6, 1.7, n + 1) * r for _ in range(2)]
    X0, X1 = x0 - a, x1 + b; S = [(X0, z0 + .004), (X0, z1 - e[0]), (X0 + e[0] * .35, z1 - e[0] * .35), (X0 + e[0], 0 * y + z1), (X1 - e[1], 0 * y + z1), (X1 - e[1] * .35, z1 - e[1] * .35), (X1, z1 - e[1]), (X1, z0 + .004), (X1 - .004, 0 * y + z0), (X0 + .004, 0 * y + z0)]
    P = np.stack([np.stack([x + 0 * y, y + (0 if i in (0, 7, 8, 9) else 0), z + 0 * y], -1) for i, (x, z) in enumerate(S)], 1); c = np.array([(x0 + x1) / 2, 0, (z0 + z1) / 2]); o = w.off(); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.array([[q[0][0] if np.ndim(q[0]) else q[0], q[1][0] if np.ndim(q[1]) else q[1]] for q in S]), axis=0).T))])
    ang = {0: (-1, 0), 1: (-1, .15), 2: (-.7, .7), 3: (0, 1), 4: (0, 1), 5: (.7, .7), 6: (1, .15), 7: (1, 0), 8: (0, -1), 9: (0, -1)}; N = np.stack([np.broadcast_to((ang[i][0], 0, ang[i][1]), (n + 1, 3)) for i in range(10)], 1).astype('f8'); uv = np.stack(np.broadcast_arrays(y[:, None] + o[0], s[None] + o[1]), -1)
    P2 = np.concatenate([P, P[:, :1]], 1); N2 = np.concatenate([N, N[:, :1]], 1); uv2 = np.concatenate([uv, uv[:, :1] + (0, .3)], 1); w.grid(P2, uv2, inside=np.stack([0 * y + c[0], y, 0 * y + c[2]], -1)[:, None], normals=N2)
    for k, d in ((0, -1), (-1, 1)):
        V = P[k]; f = [(0, i, i + 1) for i in range(1, 9)]; m = np.cross(V[4] - V[1], V[6] - V[1])[1]; w.add(V, f if m * d > 0 else [q[::-1] for q in f], V[:, [0, 2]] * (1.0, 1.0) * (.4, 1) + o, np.tile((0, d, 0), (10, 1)))


def trestle_table():
    """3.2 by .95, along Y, top z .760: three thick planks on two sawn trestles, one long rail wedged through both."""
    t, b = Wood('furniture_table_top', fk.worn(), 'map'), Wood('furniture_table', fk.oak(), 'map'); c = Wood('furniture_table_pins', fk.carved())
    for k, (x0, x1, y0, y1) in enumerate(((-.475, -.158, -1.592, 1.600), (-.155, .176, -1.604, 1.590), (.179, .475, -1.596, 1.603))): plank(t, x0, x1, y0, y1, .698, .760, 14, .007, .011, 31 + k)
    half = [(.0, .100), (.055, .100), (.100, .130), (.118, .180), (.105, .240), (.075, .300), (.078, .360), (.130, .430), (.235, .500), (.330, .560), (.375, .625)]
    leg = [(-.36, .085), (-.34, .100)] ; prof = line([(.330, .095), (.240, .125), (.165, .190), (.130, .280), (.135, .370), (.185, .455), (.275, .530), (.350, .590), (.375, .635)])(np.linspace(0, 1, 15)).tolist()
    out = prof + [(-x, z) for x, z in prof[::-1]]
    for s in (-1, 1):
        y = s * 1.12
        with b.at((0, y, 0)):
            b.plate(out, -.036, .036, .009, [foil(0, .500, .062, 4, 3)]); b.box((-.415, -.050, .012), (.415, .050, .100), .010, 'x', wob=.0015)
            for e in (-1, 1): b.box((e * .36 - .055, -.054, 0), (e * .36 + .055, .054, .016), .004, 'x')
            b.box((-.430, -.045, .632), (.430, .045, .697), .009, 'x', skip='Z', wob=.001)
        for x in (-.32, -.02, .32):                                      # pins through the top, worn flush
            c.turned([(.010, 0), (.009, .0012), (0, .0014)], (x, y + c.g.normal(0, .006), .760), 8, rot=c.g.uniform(0, 1))
        b.box((-.018, y + s * .040, .225), (.018, y + s * .062, .385), .004, 'z', taper=(.0, .0))      # wedge
    b.box((-.024, -1.250, .265), (.024, 1.250, .345), .007, 'y', wob=.001); t.done(); b.done(); c.done()


def bench(L, name, seed):
    """Long side along Y, seat z .460, .29 wide."""
    t, b = Wood(name + '_top', fk.worn(), 'map'), Wood(name, fk.oak(), 'map'); plank(t, -.145, .145, -L / 2, L / 2, .418, .460, 10, .007, .010, seed); y = L / 2 - .24
    o = [(-.135, 0), (-.070, 0), (-.052, .055), (0, .135), (.052, .055), (.070, 0), (.135, 0), (.105, .20), (.118, .417), (-.118, .417), (-.105, .20)]
    for s in (-1, 1):
        with b.at((0, s * y, 0), tilt=0): b.plate(o, -.021, .021, .006)
        x = s * .100
        with b.at(side(s, x)):
            q = [(-y - .10, .417), (-y - .10, .370), (-y - .03, .335), (-y + .10, .322), (y - .10, .322), (y + .03, .335), (y + .10, .370), (y + .10, .417)]; b.plate(q, 0, .022, .005, grain='x', front=True)
    b.box((-.020, -y - .055, .175), (.020, y + .055, .225), .005, 'y'); c = Wood(name + '_pins', fk.carved())
    for s in (-1, 1):
        for x in (-.07, .07): c.turned([(.009, 0), (.008, .001), (0, .0012)], (x, s * y, .460), 7)
    t.done(); b.done(); c.done()


def round_stool(name, seed):
    """Turner's work: three raking legs wedged through a thick dished seat. Top z .470."""
    g = np.random.default_rng(seed); t, c = Wood(name + '_top', fk.worn(), 'map'), Wood(name, fk.carved()); n = 24; a = np.arange(n) * TAU / n; R = .168; o = t.off()
    rows = [(.0, .4585), (.5, .4600), (.80, .466), (.93, .4695), (1.0, .4640), (1.02, .450), (1.0, .432), (.93, .426), (.70, .426)]; P = np.stack([np.c_[R * r * np.cos(a) * 1.02, R * r * np.sin(a) * (1 + .015 * np.sin(2 * a + seed)), 0 * a + z] for r, z in rows]); t.grid(P, P[..., [0, 1]] + np.stack([0 * P[..., 2], P[..., 2]], -1) + o, wv=True, inside=np.array([0, 0, .445])); t.done()
    for i in range(3):
        q = i * TAU / 3 + .4; d = np.array([math.cos(q), math.sin(q), 0]); p0, p1 = d * .205, d * .098 + (0, 0, .434); z = p1 - p0; L = np.linalg.norm(z); z = z / L; x = np.cross((0, 0, 1), d); y = np.cross(z, x)
        c.turned([(r, h * L) for r, h in ((.014, 0), (.017, .03), (.019, .16), (.013, .20), (.021, .225), (.021, .25), (.013, .275), (.0195, .45), (.0215, .60), (.015, .72), (.021, .745), (.021, .765), (.014, .79), (.017, 1.0))], p0, 10, x, y)
    for i in range(3):
        q0, q1 = (k * TAU / 3 + .4 for k in (i, i + 1)); h = .13 + .03 * i; r = .205 - .107 * h / .434; c.tube([np.array([r * math.cos(q0), r * math.sin(q0), h]), np.array([(r * math.cos(q0) + r * math.cos(q1)) / 2, (r * math.sin(q0) + r * math.sin(q1)) / 2, h]), np.array([r * math.cos(q1), r * math.sin(q1), h])], [.007, .0105, .007], 7, caps=False)
    c.done()


# ---- the high seat -----------------------------------------------------------------------------

def high_seat():
    """On the dais, 1.0 wide: lions on the arms, a traceried back on blue, and a carved canopy. Heights from the dais."""
    b, c = Wood('furniture_throne', fk.oak(), 'map'), Wood('furniture_throne_carving', fk.carved()); g = Wood('furniture_throne_gilt', palette.gilt()); X, H = .445, 2.078
    b.box((-X - .06, -.350, 0), (X + .06, .285, .055), .008, 'x', skip='z')
    for s in (-1, 1):
        x = s * X; b.box((x - .042, .195, .055), (x + .042, .280, H), .008, 'z', skip='zZ'); b.box((x - .042, -.325, .055), (x + .042, -.245, .735), .008, 'z', skip='z')
        for y in (-.325, .195): c.run([(x + e * .042, y + (0 if f else .08), .057) for e, f in ((-1, 0), (-1, 1), (1, 1), (1, 0))], UP, [(-.012, 0), (.010, 0), (.010, .034), (0, .052), (-.012, .052)], caps=False)
        with b.at(side(s, s * (X + .016))):
            b.box((-.250, .003, .055), (.250, .030, .130), .004, 'x', skip='xX'); b.box((-.250, .003, .400), (.250, .030, .470), .004, 'x', skip='xX'); b.box((-.250, .013, .125), (.250, .022, .405), .001, 'z', skip='xXzZ')
            m = lambda p: [(s * y, z) for y, z in p]; hol = [arch(q - .054, q + .054, .505, .610, .072, 5) for q in (-.165, -.025, .115)]
            b.plate(m([(-.247, .466), (.197, .466), (.197, .722), (-.247, .722)]) if s > 0 else [(-.197, .466), (.247, .466), (.247, .722), (-.197, .722)], 0, .028, .005, [m(h) for h in hol])
        with c.at(side(s, s * (X + .016))): arcade(c, -.238, .188, .130, .398, .013, 3, .012, .015)
        for h in hol:
            with c.at(side(s, x)): c.rib(m(cusped(h[0][0] + .003, h[-1][0] - .003, .610, .064, 3)), .010, .011, both=True)
        c.run([(x, .200, .726), (x, .05, .726), (x, -.345, .726)], UP, [(p * 1.35, z * 1.0) for p, z in CAP]); c.form(fk.lion(2400), (x, -.165, .747), turn=s * -4, scale=1.02)
        # corner of the canopy: a hanging post with its pendant, a pinnacle above
        b.box((x - .034, -.330, 1.800), (x + .034, -.262, 2.170), .006, 'z'); c.turned([(0, -.090), (.012, -.080), (.020, -.062), (.015, -.045), (.030, -.030), (.034, -.012), (.030, 0)], (x, -.296, 1.800), 8)
        for y, zt in ((-.296, 2.17), (.238, 2.17)):
            c.turned([(.040, 0), (.040, .012), (.028, .022), (.028, .060), (.036, .068), (.034, .078), (0, .235)], (x, y, zt), 4, rot=math.pi / 4, flat=True); c.turned([(.006, 0), (.015, .010), (.013, .021), (0, .034)], (x, y, zt + .222), 7)
        with c.at(side(s, s * (X + .034))): arcade(c, -.260, .200, 1.860, 2.060, .012, 3, .011, .014, True, True)
        with b.at(side(s, s * (X + .034))): b.box((-.262, .012, 1.965), (.262, .030, 2.085), .003, 'x', skip='xX'); b.plate([(-.262, 1.985)] + [(q, 1.860 + .105 * abs(math.sin((q + .262) / .524 * math.pi * 3)) ** .7) for q in np.linspace(-.262, .262, 19)] + [(.262, 1.985)], .013, .028, .003, grain='x')
    # front of the box and seat
    op, z0, z1 = frame(b, np.linspace(-X + .035, X - .035, 4), .055, .455, -.312, .035, .05, .075, .055)
    for x0, x1 in op: c.linenfold(x0 - .004, x1 + .004, z0 - .004, z1 + .004, -.290, 2, .017)
    b.box((-X + .02, -.315, .452), (X - .02, .22, .478), .004, 'x', skip='xX'); c.run([(-X + .04, -.315, .466), (X - .04, -.315, .466)], UP, NOSE, caps=False)
    # the back
    w = X - .040; b.box((-w, .236, .055), (w, .262, H), .003, 'z', skip='xXzZ')
    for z, h in ((.47, .075), (1.005, .070), (1.740, .070)): b.box((-w, .205, z), (w, .240, z + h), .005, 'x', skip='xXY')
    for e in (-1, 0, 1): c.linenfold(e * w * .667 - w * .333 + .018, e * w * .667 + w * .333 - .018, .543, 1.007, .234, 2, .018)
    for e in (-1, 1): b.box((e * w * .333 - .020, .208, .545), (e * w * .333 + .020, .238, 1.005), .004, 'z', skip='zZY')
    cl = Wood('furniture_throne_cloth', fk.blue(), 'map'); cl.box((-w, .2275, 1.074), (w, .234, 1.742), .0005, skip='xXzZY'); cl.done()
    window(c, -w, w, 1.073, 1.742, .2285, .022, 3, wd=.030)
    for x, z, r in ((-w * .667, 1.24, .034), (0, 1.24, .034), (w * .667, 1.24, .034)):      # gilt fleurs on the blue
        for s in (-1, 1): g.leaf((x + s * .003, .226, z - .010), (s * .9, 0, .75), (0, -1, 0), .046, .011, .3, 5, 2, 1, side=s * -.5)
        g.leaf((x, .225, z - .012), (0, 0, 1), (0, -1, 0), .070, .0135, .05, 5, 2, 1); g.leaf((x, .226, z - .016), (0, 0, -1), (0, -1, 0), .040, .010, .2, 4, 2, 1); g.box((x - .021, .217, z - .018), (x + .021, .227, z - .009), .002)
    for x in (-w * .97, w * .97): g.run([(x, .2275, 1.08), (x, .2275, 1.73)], (0, -1, 0), [(-.004, 0), (-.002, .005), (.002, .005), (.004, 0)], caps=False)
    # canopy
    b.box((-X - .02, -.310, 2.075), (X + .02, .270, 2.110), .004, 'x'); fr = -.318
    b.box((-X + .03, -.310, 1.965), (X - .03, -.288, 2.085), .003, 'x', skip='xX'); b.plate([(-X + .03, 1.985)] + [(q, 1.845 + .120 * abs(math.sin((q + X - .03) / (2 * X - .06) * math.pi * 4)) ** .7) for q in np.linspace(-X + .03, X - .03, 33)] + [(X - .03, 1.985)], -.309, -.289, .003, grain='x')
    arcade(c, -X + .034, X - .034, 1.850, 2.060, -.310, 4, .013, .016, True, True)
    e = X + .040; c.run([(-e, .275, 2.120), (-e, -.335, 2.120), (e, -.335, 2.120), (e, .275, 2.120)], UP, [(-p * 1.1, q * 1.1) for p, q in CORNICE], caps=False); cresting(c, -X + .02, X - .02, 2.152, -.335, 11, 1.15)
    for s in (-1, 1):
        with c.at(side(s, s * (e - .003))): cresting(c, -.25, .21, 2.152, 0, 6, 1.1)
    c.form(fk.poppy(900), (0, -.330, 2.150), scale=1.0)
    for i in range(3): b.box((-.30 + i * .30 - .012, -.285, 2.050), (-.30 + i * .30 + .012, .23, 2.076), .003, 'y', skip='yYZ')
    b.done(); c.done(); g.done()
    squab('furniture_throne_squab', .385, .245, .478, .095, palette.red_velvet(), fk.gold(), 11, 16, 11, .036, .020, ((0, -.02, .18),), tassels=(-1,))
    for o in bpy.data.objects:
        if o.name.startswith('furniture_throne_squab'): o.location.y = -.052
    cushion('furniture_throne_cushion', (0, .110, .800), (0, -1, .24), (0, .2, 1), .50, .42, .18, 'lozenge', seed=31, sag=.04, rot=2, bend=.05)
    # footstool
    f = Wood('furniture_footstool', fk.oak(), 'map'); fc = Wood('furniture_footstool_carving', fk.carved())
    with f.at((0, -.640, 0)), fc.at((0, -.640, 0)):
        for s in (-1, 1):
            with f.at(side(s, s * .215)): f.plate([(-.13, 0), (-.075, 0), (-.05, .045), (0, .06), (.05, .045), (.075, 0), (.13, 0), (.13, .125), (-.13, .125)], 0, .024, .005)
            with f.at(T(turn=0 if s < 0 else 180)): f.box((-.195, -.122, .045), (.195, -.104, .125), .003, 'x', skip='xX')
            with fc.at(T(turn=0 if s < 0 else 180)): arcade(fc, -.186, .186, .050, .120, -.122, 6, .008, .009)
        f.box((-.235, -.150, .125), (.235, .150, .146), .005, 'x')
    f.done(); fc.done(); squab('furniture_footstool_squab', .205, .128, .146, .062, palette.red_velvet(), fk.gold(), 13, 10, 7, .028, .012, ((0, 0, .1),), tassels=(-1, 1))
    for o in bpy.data.objects:
        if o.name.startswith('furniture_footstool_squab'): o.location.y = -.640


def side_table():
    """Eight-sided, on one carved pillar. Top z .640 above the dais (.820 above the floor)."""
    t, c = Wood('furniture_sidetable_top', fk.worn(), 'map'), Wood('furniture_sidetable', fk.carved()); R = .232; o = [(R * math.cos(i * TAU / 8 + TAU / 16), R * math.sin(i * TAU / 8 + TAU / 16)) for i in range(8)]
    with t.at(axes((0, 0, 0), (1, 0, 0), (0, 0, -1), (0, 1, 0))): t.plate(o, -.640, -.612, .006, grain='x')
    t.done(); c.run([(x * .93, y * .93, .600) for x, y in o], UP, [(-.03, -.022), (.0, -.022), (.006, -.012), (.016, -.004), (.016, .012), (-.03, .012)], closed=True); c.turned([(.060, .10), (.062, .125), (.040, .150), (.036, .300), (.050, .310), (.052, .330), (.038, .342), (.036, .480), (.052, .520), (.095, .560), (.150, .582)], n=8, flat=True, rot=TAU / 16)
    for i in range(4):
        with c.at(T(turn=45 + 90 * i)):
            c.plate([(.03, .03), (.215, 0), (.250, 0), (.258, .022), (.225, .050), (.150, .072), (.090, .120), (.045, .200), (.03, .200)][::1], -.019, .019, .005, grain='x')
            c.plate([(.03, .44), (.050, .44), (.075, .500), (.125, .545), (.175, .580), (.175, .590), (.03, .590)], -.012, .012, .004)
    c.done()


# ---- the scholar's corner ----------------------------------------------------------------------

PRESS = dict(at=(-4.905, -.200, 0), turn=90, X=1.650, bays=3, th=.034, uw=.045, y0=-.080, y1=.262, tops=(.165, 1.065, 1.465), clear=(.690, 1.431, 1.861))


def press():
    """The chained-book press: three bays, a sloping desk to read at, an iron rod before each shelf."""
    q = PRESS; b, c, i = Wood('furniture_press', fk.oak(), 'map'), Wood('furniture_press_carving', fk.carved()), Wood('furniture_press_iron', palette.iron()); X, y0, y1 = q['X'], q['y0'], q['y1']; H = 2.02
    b.box((-X, .264, .02), (X, .278, H), .002, 'z', skip='xXzZY'); us = np.linspace(-X + q['uw'] / 2, X - q['uw'] / 2, q['bays'] + 1)
    out = [(y1 + .004, 0), (y1 + .004, H), (y0, H), (y0, 1.02), (y0 - .03, .985), (-.335, .800), (-.335, .765), (-.300, .745)] + line([(-.23, .735), (-.16, .690), (-.115, .60), (y0 - .015, .47)])(np.linspace(0, 1, 7)).tolist() + [(y0 - .015, .10), (y0 - .040, .085), (y0 - .040, 0)]
    for k, x in enumerate(us):
        s = -1 if k == 0 else 1
        with b.at(side(s, x + s * q['uw'] / 2)): b.plate([(s * y, z) for y, z in out], 0, q['uw'], .005)
        c.run([(x, y0 - .001, 1.04), (x, y0 - .001, H - .05)], (0, -1, 0), [(-.0225, 0), (-.020, .006), (-.012, .008), (-.008, .003), (0, .010), (.008, .003), (.012, .008), (.020, .006), (.0225, 0)], caps=False)
    for s in (-1, 1):
        with c.at(side(s, s * X)): x0, x1 = sorted((s * -.055, s * .235)); window(c, x0, x1, 1.05, 1.96, 0, .010, 2, wd=.016); window(c, x0, x1, .16, .92, 0, .010, 2, wd=.016)
    for k in range(q['bays']):
        a, e = us[k] + q['uw'] / 2 - .003, us[k + 1] - q['uw'] / 2 + .003
        for z in (*q['tops'], q['clear'][2] + q['th']): b.box((a, y0 + .004, z - q['th']), (e, y1 + .004, z), .004, 'x', skip='xXY')
        b.box((a, y0 - .005, .02), (e, y0 + .02, q['tops'][0] - q['th'] + .002), .004, 'x', skip='xXz'); b.box((a, y0 + .004, .690), (e, y1 + .004, .718), .004, 'x', skip='xXY')
        # desk: from (y0, 1.012) down to (-.322, .805)
        n = np.array([0, -(1.012 - .805), .242]); n /= np.linalg.norm(n); d = np.array([0, -.242, -.207]); L = np.linalg.norm(d); d /= L
        with b.at(axes((0, y0, 1.012), (1, 0, 0), -d, n)): b.box((a, -L, -.024), (e, .0, 0), .005, 'x', skip='xX')
        with c.at(axes((0, y0, 1.012), (1, 0, 0), -d, n)): c.run([(a, -L, .006), (e, -L, .006)], UP, [(-.012, -.034), (-.012, .014), (-.004, .020), (.006, .016), (.010, .004), (.010, -.034)][::1], caps=False)
        with c.at((0, 0, 0)): c.run([(a, y0 + .004, q['clear'][2] + q['th'] + .004), (e, y0 + .004, q['clear'][2] + q['th'] + .004)], UP, [(-.01, 0), (.010, 0), (.012, .012), (.004, .026), (-.01, .026)], caps=False)
        b.box((a, y0 + .002, .965), (e, y0 + .022, q['tops'][1] - q['th'] + .002), .003, 'x', skip='xXzZ')
        b.box((a, y0 + .002, q['clear'][2] + q['th'] - .003), (e, y0 + .020, H), .002, 'x', skip='xXzZ')              # frieze: a running row of little arches
        arcade(c, a + .003, e - .003, q['clear'][2] + q['th'] + .026, H - .008, y0 + .003, 11, .009, .011)
        for z in (q['tops'][0] + .0, q['tops'][1], q['tops'][2]):                # rods for the chains, just under each shelf's edge
            i.tube([(a, y0 - .016, z - .020), ((a + e) / 2, y0 - .016, z - .021), (e, y0 - .016, z - .020)], .0062, 7, caps=False)
            for x in (a + .02, (a + e) / 2, e - .02): i.tube([(x, y0 + .006, z - .012), (x, y0 - .014, z - .010), (x, y0 - .026, z - .021), (x, y0 - .012, z - .031), (x, y0 + .006, z - .029)], .0036, 5, caps=False)
    c.run([(-X - .004, .28, H + .035), (-X - .004, y0 - .012, H + .035), (X + .004, y0 - .012, H + .035), (X + .004, .28, H + .035)], UP, [(-p * 1.2, z * 1.2) for p, z in CORNICE], caps=False); b.box((-X - .02, y0 - .02, H - .01), (X + .02, .278, H + .070), .004, 'x', skip='Y'); cresting(c, -X + .02, X - .02, H + .070, y0 - .030, 27, 1.2)
    for x in us[1:3]:                                                       # hasps that lock the rods
        i.plate([(x - .017, z) for z in (1.035, 1.075)] + [(x + .017, z) for z in (1.075, 1.035)], y0 - .012, y0, .0015, back=False)
    b.done(); c.done(); i.done()


def shelf_boxes():
    """World boxes for the books: (shelf, bay, x range, y range, top of the board, height that is free)."""
    q = PRESS; us = np.linspace(-q['X'] + q['uw'] / 2, q['X'] - q['uw'] / 2, q['bays'] + 1); out = []
    for s, (z, t) in enumerate(zip(q['tops'], q['clear'])):
        for k in range(q['bays']): a, e = us[k] + q['uw'] / 2, us[k + 1] - q['uw'] / 2; out.append((s, k, (q['at'][0] - q['y1'], q['at'][0] - q['y0']), (q['at'][1] + a, q['at'][1] + e), z, round(t - z, 3)))
    return out


LECTERN = dict(at=(-1.900, -1.400, 0), turn=-12, mid=(0, -.010, 1.150), tilt=33, hx=.330, hy=.250)


def lectern():
    """Standing desk on an eight-sided pillar with buttressed feet; the reader stands on its -Y side, facing the fire."""
    q = LECTERN; b, c = Wood('furniture_lectern', fk.oak(), 'map'), Wood('furniture_lectern_carving', fk.carved())
    c.turned([(.085, .13), (.088, .150), (.070, .172), (.052, .182), (.047, .200), (.043, .520), (.056, .530), (.060, .545), (.056, .560), (.043, .572), (.041, .900), (.050, .912), (.058, .930), (.070, .960), (.085, .985)], (0, .02, 0), 8, flat=True, rot=TAU / 16)
    for k in range(4):
        with c.at(T((0, .02, 0), 45 + 90 * k)):
            c.plate([(.03, .042), (.270, .042), (.300, 0), (.345, 0), (.350, .035), (.300, .075), (.200, .098), (.130, .150), (.090, .240), (.060, .330), (.03, .330)], -.024, .024, .006, [[(.085, .085), (.18, .080), (.12, .115), (.085, .17)]], grain='x')
            c.plate([(.03, .74), (.045, .74), (.060, .800), (.095, .870), (.150, .930), (.150, .955), (.03, .985)], -.013, .013, .004)
        a = TAU / 4 * k
    with b.at((0, .02, 0)): b.box((-.115, -.100, .980), (.115, .100, 1.005), .006, 'x')
    for s in (-1, 1):                                                        # cheeks that carry the slope
        with b.at(side(s, s * .118)): b.plate([(s * y, z) for y, z in ((-.105, 1.003), (.150, 1.003), (.185, 1.03), (.185, 1.245), (-.150, 1.030))], 0, .024, .005)
    n = np.array([0, -math.sin(math.radians(q['tilt'])), math.cos(math.radians(q['tilt']))]); u = np.array([0, n[2], -n[1]]); M = axes(q['mid'], (1, 0, 0), u, n); hx, hy = q['hx'], q['hy']
    with b.at(M):
        for k in range(3): e = hy * 2 / 3; b.box((-hx, -hy + k * e + .0008, -.024), (hx, -hy + (k + 1) * e - .0008, 0), .004, 'x')
    with c.at(M):
        c.box((-hx - .005, -hy - .030, -.030), (hx + .005, -hy - .002, .034), .007, 'x'); c.run([(hx + .004, -hy, 0), (hx + .004, hy + .006, 0), (-hx - .004, hy + .006, 0), (-hx - .004, -hy, 0)], UP, [(-.014, -.030), (-.014, .007), (.004, .009), (.012, .002), (.012, -.014), (.004, -.030)], caps=True)
    with c.at(M @ T((0, -hy - .030, .002))):
        for z in (-.018, .018): c.rib([(-hx + .01, z), (hx - .01, z)], .006, .003)
    b.done(); c.done()


# ---- window seats --------------------------------------------------------------------------------

def windows():
    """In room coordinates. A long squab in each embrasure, with cushions set in the corners of the reveals."""
    for k, (y, mat, cord) in enumerate(((4.07, fk.green(), fk.gold()), (-.2, palette.red_velvet(), fk.gold()), (-4.47, fk.blue(), fk.gold()))):
        N = f'furniture_window{k}'; before = set(bpy.data.objects); squab(N + '_squab', .345, .865, .552, .078, mat, cord, 41 + k, 8, 18, .030, .020, (((.05, -.30, .22), (0, .35, .2)), ((-.02, .05, .24), (.05, -.45, .16)), ((0, .25, .24),))[k], tassels=(-1, 1))
        for o in set(bpy.data.objects) - before: o.location = (5.615, y, 0)
        P = ((('roses', .50, .47, 1), (None, .38, .36, -1)), (('pome', .50, .47, 1), ('fleurs', .48, .45, -1), (None, .36, .34, -.62)), (('lozenge', .50, .47, -1), (None, .40, .38, 1)))[k]
        for j, (part, w, h, s) in enumerate(P):
            e = math.copysign(1, s); inner = abs(s) < 1; at = (5.62 + (.10 if j == 1 else -.02) - .06 * inner, y + (s * .735 if not inner else s * .86), .855 - .025 * inner)
            cushion(f'{N}_cushion{j}', at, (-.42 + .1 * j, -e, .34 + .16 * inner), (0, e * .28, 1), w, h, .19, part, None if part else (fk.blue() if k == 0 else fk.green() if k == 1 else palette.red_velvet()), 50 + 7 * k + j, sag=.05, rot=(-4, 6, 10)[j], bend=.05, tassels='low' if part and j == 0 else False, n=10)


PIECES = dict(settle=(settle, (-1.55, 1.75, 0), 90), chair_velvet=(lambda: armchair('velvet'), (2.35, 2.75, 0), -97), chair_fur=(lambda: armchair('fur'), (2.45, 1.25, 0), -104), chest=(chest, (.50, 1.75, 0), -91), stool=(joint_stool, (2.62, 2.02, 0), 84), furs=(furs, (0, 0, 0), 0),
              table=(trestle_table, (1.5, -2.4, 0), 0), bench_right=(lambda: bench(2.7, 'furniture_bench_right', 61), (2.30, -2.40, 0), .6), bench_left=(lambda: bench(1.55, 'furniture_bench_left', 62), (.76, -1.72, 0), -1.5), stool1=(lambda: round_stool('furniture_stool1', 1), (.70, -2.98, 0), 20), stool2=(lambda: round_stool('furniture_stool2', 2), (.62, -3.62, 0), 75),
              throne=(high_seat, (3.5, -6.14, .18), 180), sidetable=(side_table, (4.38, -5.92, .18), 8), press=(press, PRESS['at'], PRESS['turn']), lectern=(lectern, LECTERN['at'], LECTERN['turn']), windows=(windows, (0, 0, 0), 0))


def build(only=None):
    for k, (fn, at, turn) in PIECES.items():
        if only is None or k in only: m3.group(m3.collect(fn), at, turn)


# ---- looking -------------------------------------------------------------------------------------

def check():
    """Magenta where the back of a face shows."""
    for m in bpy.data.materials:
        if m.use_nodes and 'Principled BSDF' in m.node_tree.nodes:
            nt = m.node_tree; g = nt.nodes.new('ShaderNodeNewGeometry'); nt.links.new(g.outputs['Backfacing'], nt.nodes['Principled BSDF'].inputs['Emission Strength']); nt.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (1, 0, 1, 1)


def stage(room):
    L = lambda p, w, r: m3.LIGHTS.append(dict(p=list(p), w=w, c=[1, .55, .25], r=r, group='stage'))
    st = m3.tile('t_stone', 'plastered_wall_04', .9, tint=(.52, .46, .38), sat=.6, rough=.15); fl = m3.tile('t_floor', 'large_grey_tiles', 2.4, tint=(.55, .47, .38), sat=.6)
    if not room:
        kit.box('floor', (-4, -4, -.05), (4, 4, 0), fl); kit.box('wall', (-4, 1.6, 0), (4, 1.65, 4), st); L((-1.9, -2.0, 1.3), 95, .3); L((1.5, -1.3, 2.6), 60, .12); L((-1.0, 1.0, 2.4), 25, .1); return
    for n, lo, hi in (('floor', (-5.2, -6.6, -.05), (5.2, 6.2, 0)), ('wa', (-5.25, -6.6, 0), (-5.2, 6.2, 5)), ('wb', (6.15, -6.6, 0), (6.2, 6.2, 5)), ('wc', (-5.2, 6.2, 0), (6.2, 6.25, 5)), ('wd', (-5.2, -6.65, 0), (6.2, -6.6, 5)), ('we', (-5.2, -6.6, 5), (6.2, 6.2, 5.05)), ('dais', (2.3, -6.6, 0), (4.7, -5.2, .18)),
                      ('rug', (-1.1, .4, 0), (2.0, 3.4, .006)), *((f'pier{i}', (5.2, a, 0), (6.15, b, 5)) for i, (a, b) in enumerate(((-6.6, -5.47), (-3.47, -1.2), (.8, 3.07), (5.07, 6.2)))), *((f'sill{i}', (5.2, y - 1, 0), (6.15, y + 1, .55)) for i, y in enumerate((4.07, -.2, -4.47)))):
        kit.box(n, lo, hi, fl if n == 'floor' else m3.solid('t_rug', (.16, .03, .025), .9) if n == 'rug' else st)
    L((0, 5.75, .55), 260, .28)
    for x, y in ((.45, 1.9), (1.2, -2.4)):
        for k in range(6): L((x + .5 * math.cos(k * TAU / 6), y + .5 * math.sin(k * TAU / 6), 3.05), 16, .03)
    for p in ((-5.0, 1.93, 2.15), (-5.0, -2.33, 2.15), (2.05, 6.0, 2.15), (-2.05, 6.0, 2.15), (2.05, -6.4, 2.15), (-1.5, .55, 1.6), (2.35, -5.0, 1.6)): L(p, 26, .05)


VIEWS = dict(settle=dict(front=((1.1, -2.2, 1.25), (0, .0, .82), 58), near=((-.25, -1.15, 1.15), (-.60, .10, .85), 55), end=((1.9, -.85, 1.1), (.75, 0, .7), 45), back=((-1.6, 1.3, 1.5), (0, .2, .7), 60)),
             chair_velvet=dict(front=((-.9, -1.9, 1.15), (0, 0, .76), 55), near=((.55, -.95, 1.2), (.05, .1, .80), 58), back=((.9, 1.3, 1.3), (0, .1, .75), 55)), chair_fur=dict(front=((-.9, -1.9, 1.15), (0, 0, .72), 55), near=((.45, -.95, 1.15), (0, .1, .65), 58), back=((.9, 1.3, 1.3), (0, .1, .75), 55)),
             chest=dict(front=((.55, -1.1, .95), (0, 0, .22), 52), end=((1.15, -.55, .8), (.2, 0, .22), 50)), stool=dict(front=((.45, -.8, .8), (0, 0, .28), 40)), furs=dict(seat=((.9, 2.0, .9), (.7, 2.95, 0), 70), low=((.2, 1.6, .55), (.6, 2.9, .02), 60), top=((.6, 2.4, 2.0), (.6, 2.85, 0), 60)),
             table=dict(front=((1.6, -1.9, 1.35), (0, 0, .55), 60), near=((.85, .2, 1.15), (0, .9, .70), 60)), bench_left=dict(front=((1.1, -.9, 1.0), (0, 0, .25), 55)), stool1=dict(front=((.5, -.7, .85), (0, 0, .25), 40)),
             throne=dict(front=((-1.0, -2.6, 1.35), (0, 0, 1.2), 62), lions=((-.25, -1.15, 1.15), (.12, -.1, .72), 55), side=((1.7, -1.0, 1.4), (0, 0, 1.1), 65), up=((.3, -1.2, 1.2), (0, 0, 1.8), 60)), sidetable=dict(front=((.6, -.9, 1.1), (0, 0, .35), 45)),
             press=dict(front=((.9, -2.4, 1.5), (0, 0, 1.0), 68), near=((-.9, -1.2, 1.5), (-.2, 0, 1.1), 62)), lectern=dict(front=((.8, -1.4, 1.5), (0, 0, .7), 55), back=((-.9, 1.3, 1.4), (0, 0, .75), 52)))
SEATS = dict(settle=((-1.55, 1.75, 1.18), (1.6, 2.3, .55), 85), chair=((2.35, 2.75, 1.2), (-1.0, 1.7, .6), 85), furs=((.9, 3.0, .8), (-1.2, 1.4, .55), 90), furs2=((.4, 3.3, .8), (2.4, 1.6, .6), 85), window=((5.4, -.2, 1.25), (1.6, .8, .6), 90), bench=((2.35, -2.4, 1.2), (.9, .2, .6), 90), high=((3.5, -6.0, 1.45), (1.2, -.5, .7), 85), lectern=((-1.9, -1.9, 1.6), (.4, 2.5, .6), 85), doors=((.9, -6.0, 1.6), (.2, 0, .8), 85), dais=((1.5, -2.6, 1.3), (3.6, -6.2, 1.1), 65), press=((-2.2, 1.2, 1.55), (-4.9, -.5, 1.0), 80), sills=((3.2, .9, 1.3), (5.7, -.4, .7), 70), over=((-2.0, 4.6, 2.6), (1.0, 1.0, .3), 85))

if __name__ == '__main__':
    OUT = '/home/user/castle/out/furniture'; what = sys.argv[1]
    if what == 'count':
        tot = 0
        for k, (fn, at, turn) in PIECES.items(): m3.start(); m3.group(m3.collect(fn), at, turn); n, by = m3.tris(); tot += n; print(k, n, by)
        print('ALL', tot)
    elif what == 'shelves':
        for r in shelf_boxes(): print(r)
    else:
        n = int(os.environ.get('N', 28))
        for v in sys.argv[2:] or (SEATS if what == 'room' else VIEWS[what]):
            m3.start(); (build() if what == 'room' else PIECES[what][0]()); print(what, v, m3.tris()[0]); stage(what == 'room' or what == 'furs')
            if os.environ.get('CHECK'): check()
            eye, to, fov = (SEATS if what == 'room' else VIEWS[what])[v]; m3.look(f'{OUT}/{what}_{v}.jpg', eye, to, fov, (960, 640), n, fill=.10, exposure=1.1)
