"""Seats and soft things of the live manor: sofa, wingback, tub chair, chaise, worn leather chair, footstool.
Each piece is modelled round the origin facing -Y (the chaise lies along Y, its head at -Y) and then placed."""
import math
import sys

import numpy as np

import m3
import palette
from m3 import kit
from seating_kit import (TAU, Bag, band, bump, buttoned, cabriole, cushion, facing, frame, fringe, gold_thread, knit, line, loose_cushion,
                         nails, needlework, noise, on_sheet, one, rolled, smooth, turned)

def unplaced(prefix):
    """The objects of this name that have not been put in place yet."""
    import bpy
    out = [o for o in bpy.data.objects if o.name.startswith(prefix) and not o.get('put')]
    for o in out: o['put'] = True
    return out


RIM = [(-.030, -.040), (-.030, .020), (-.024, .032), (-.014, .034), (-.007, .025), (.004, .023), (.012, .030), (.022, .028), (.028, .016), (.028, -.040)]


def arm(name, side, xi, y0, y1, prof, mat, buttons=None, tufts=None, ny=16, wrinkle=.004, seed=1, flare=0.0):
    """One rolled arm: padded inside and roll (buttoned if tufts = (nx, ny, k, D, y1)), plain outside, padded front."""
    top, low, c = prof; f, g = line(top), line(low)
    X = lambda u, v, q: side * (xi + q[..., 0] + flare * (1 - u) ** 2)

    def base(u, v):
        q = f(v); return np.stack([X(u, v, q), y0 + (y1 - y0) * u, q[..., 1]], -1)
    core = lambda u, v: np.stack([side * (xi + c[0] + flare * (1 - u) ** 2), y0 + (y1 - y0) * u, 0 * u + c[1]], -1)
    if tufts:
        nx, nv, k, D, last = tufts
        buttoned(name, base, nx, nv, (y1 - y0) / nx, f.length / nv, mat, core, D, k, y0=1, y1=last, seed=seed, edge=(.03, .05, .05, .03), buttons=buttons)
    else:
        u, v = np.meshgrid(np.linspace(0, 1, ny + 1), np.linspace(0, 1, 23), indexing='ij'); P = base(u, v); C = core(u, v); d = P - C; d /= np.linalg.norm(d, axis=-1, keepdims=True)
        # pulls where the cloth is drawn round the roll, and a slack place where hands rest
        s = f.length * v; w = wrinkle * (np.sin(u * 23 + 4 * np.sin(v * 5 + seed)) * bump(v, .28, .13) + 1.3 * noise(u * .7, s, seed, .22)) - .007 * bump(u, .35, .22) * bump(v, .52, .16)
        w = w + .010 * np.clip(1 - (2 * u - 1) ** 6, 0, 1) * smooth(v, 0, .2)
        w = w * np.clip((1 - u) * 9, 0, 1) - .001
        one(name, P + d * w[..., None], mat, C, vert=False)
    u, v = np.meshgrid(np.linspace(0, 1, 9), np.linspace(0, 1, 6), indexing='ij'); q = g(v)
    one(name + '_outside', np.stack([X(u, v, q) + side * .006 * np.sin(np.pi * u) * np.sin(np.pi * v), y0 + (y1 - y0) * u, q[..., 1]], -1), mat, (side * xi * .6, (y0 + y1) / 2, .4), vert=False)
    b = Bag(name + '_front', mat, True); whole = np.vstack([f(np.linspace(0, 1, 60)), g(np.linspace(0, 1, 20)), [(0, low[-1][1])]])
    whole = np.vstack([whole, np.linspace(whole[-1], (0, top[0][1]), 5)])
    facing(b, whole, lambda a, z, p: np.stack([side * (xi + a + flare), y0 - p, z], -1), np.array([side * (xi + .05), y0 + .3, .5]))
    e = np.vstack([f(np.linspace(0, 1, 27)), g(np.linspace(.03, 1, 6))]); b.tube(np.column_stack([side * (xi + flare + e[:, 0]), 0 * e[:, 0] + y0 - .002, e[:, 1]]), .0055, 5)
    facing(b, whole, lambda a, z, p: np.stack([side * (xi + a), 0 * a + y1 + p * .4, z], -1), np.array([side * (xi + .05), y1 - .3, .5]), 12, 2)
    b.done()
    return whole


def scroll_front(wood, side, xi, y, prof, zb, r=.017):
    """The show-wood on an arm front: a carved stile that rises from the leg and curls round the roll."""
    top, low, c = prof; R = c[1] and (top[:, 1].max() - c[1]); cx = c[0]
    lead = line([(cx * 1.05, zb), (cx * 1.02, zb + (c[1] - R - zb) * .35), (cx * .62, zb + (c[1] - R - zb) * .85), (cx - R * .80, c[1] - R * .55)], 9)
    L = np.column_stack([side * (xi + lead[:, 0]), 0 * lead[:, 0] + y, lead[:, 1]])
    at = (side * (xi + cx), y, c[1])
    wood.volute(at, (-side, 0, 0), (0, 0, 1), R * .90, R * .20, 1.55, r, r * .45, start=-.05, sides=7, n=26, lead=L, zs=-side)
    o = (0, -1, 0)
    wood.leaf((side * (xi + cx * 1.03), y - r * .75, zb + (c[1] - R - zb) * .12), (side * -.12, 0, 1), o, (c[1] - R - zb) * .85, r * 1.45, .12, 8, 4, 3.5, .5)
    wood.leaf((side * (xi + cx - R * .8), y - r * .6, c[1] - R * .55), (-side * .05, 0, 1), o, R * .95, r * .9, .12, 6, 2, 2.5, .5, side=side * .35)


def crest(b, x, y, z, s=1.0):
    """Carved top: a scallop held between two scrolls, a jewel at its foot, leaves running out along the rail."""
    o = (0, -1, 0); b.shell((x, y + .012, z + .006 * s), (0, 0, 1), o, .072 * s, 100, 7, .018 * s)
    b.lathe([(.022 * s, -.012), (.022 * s, .004), (.018 * s, .008), (.0185 * s, .012), (.014 * s, .021), (.0002, .026)], (x, y - .008, z + .004), 12, (1, 0, 0), (0, 0, 1))
    for e in (-1, 1):
        c = np.array([x + e * .088 * s, y, z + .010 * s])
        b.volute(c, (-e, 0, 0), (0, 0, 1), .030 * s, .007 * s, 1.35, .0105 * s, .005 * s, start=.0, n=18, zs=-e, lead=[(x + e * .020 * s, y - .002, z - .026 * s), (x + e * .042 * s, y - .002, z - .022 * s), (x + e * .054 * s, y - .001, z - .010 * s)])
        b.leaf((x + e * .012 * s, y - .010, z - .012 * s), (e, 0, -.35), o, .10 * s, .017 * s, .16, 8, 4, 3.5, .5, side=e * .10)
        for q in (o, (0, 1, 0)): b.leaf((x + e * .070 * s, y + .006 * q[1], z + .034 * s), (e, 0, .5), q, .055 * s, .012 * s, .02, 6, 2, 2.5, .5, side=-e * .2 * (1 if q is o else -1))


def rail(b, p0, p1, out, zt, low, n=8, bulge=.012, t=.03):
    """A shaped seat rail from p0 to p1 (x, y); low(s) is its lower edge, s along 0..1."""
    s = np.linspace(0, 1, n + 1); p = np.outer(1 - s, p0) + np.outer(s, p1); o = np.asarray(out, 'f8'); zl = low(s)
    rows = [(-t, 0, 0), (0, 0, 0), (.004, 0, .006), (.0055, 0, .013), (.001, 0, .017), (bulge * .8, .30, 0), (bulge, .6, 0), (bulge * .5, .90, 0), (0.004, 1, 0), (-.004, 1, -.004), (-t, 1, -.002)]
    P = np.stack([np.column_stack([p + o * a, zt - (zt - zl) * f - dz]) for a, f, dz in rows], 1)
    b.grid(P, inside=np.column_stack([p - o * t * .5, (zt + zl) / 2])[:, None], wv=True)
    if n > 1:
        for i, k in ((0, 1), (-1, -2)): b.fan(P[i], P[i].mean(0), inside=P[k].mean(0))


def throw(name, side, xi, y0, y1, prof, lift, mat):
    """A knitted blanket, folded in two, thrown over an arm."""
    top, low, c = prof; path = np.vstack([[(-.21, top[0][1] + .085), (-.12, top[0][1] + .080), (-.035, top[0][1] + .098)], line(top)(np.linspace(.17, 1, 12)), line(low)(np.array([.25, .55, .74]))])
    f = line(path); L = f.length; y0_, y1_ = y0, y1
    for k, (a, b, e, off, sd) in enumerate(((.0, 1.0, (0, 0), lift, 3), (.035, .94, (.022, -.012), lift + .013, 8))):
        u, v = np.meshgrid(np.linspace(0, 1, 15), np.linspace(a, b, 33), indexing='ij'); q = f(v); d = np.gradient(q, axis=1); d /= np.linalg.norm(d, axis=-1, keepdims=True); n = np.stack([-d[..., 1], d[..., 0]], -1)
        # round the two long edges over, so it reads as thick wool; let it ripple more where it hangs
        t = 2 * u - 1; edge = np.clip(1 - np.abs(t) ** 7, 0, 1) ** .5; hang = smooth(v, .62, 1) + .5 * smooth(v, .3, 0)
        rip = .010 * np.sin(u * 9 + 2.4 * np.sin(v * 4 + sd) + sd) * (.35 + hang) + .006 * noise(u * .4, v * L, sd, .2)
        h = off - .012 + .012 * edge + np.maximum(rip, -.004) + .030 * hang * bump(u, .5 + .15 * math.sin(sd), .5) * (v > .5)
        y = y0 + e[0] + (y1 - y0 + e[1] - e[0]) * u + .022 * np.sin(v * 5 + sd) * (1 - .3 * u) + .03 * t * hang * .5
        P = np.stack([side * (xi + q[..., 0] + n[..., 0] * h), y, q[..., 1] + n[..., 1] * h], -1)
        B = Bag(name, mat); C = np.stack([side * (xi + q[..., 0] - n[..., 0] * .2), y, q[..., 1] - n[..., 1] * .2], -1)
        B.grid(P, inside=C, uv=np.stack([y / .42 + .13 * k, v * L / .42], -1))
        if k == 0:  # knotted yarn ends
            g = np.random.default_rng(4)
            for i in range(17):
                p = P[0, -1] + (P[-1, -1] - P[0, -1]) * (i + .5) / 17; j = min(13, int((i + .5) / 17 * 14)); p = P[j, -1] * (1 - ((i + .5) / 17 * 14 - j)) + P[j + 1, -1] * ((i + .5) / 17 * 14 - j)
                w = g.normal(0, .008, 2); B.tube([p + (0, 0, .004), p + (side * .003, 0, -.014), p + (side * (.002 + w[0] * .4), w[1] * .5, -.035), p + (side * w[0], w[1], -.072)], [.003, .0062, .0042, .0060], 5)
                B.uv[-1][:] = (.375, .4)
                for z in (-3, -2): B.uv[z][:] = (.375, .4)
        B.done()


# ---- the pieces --------------------------------------------------------------------------

def sofa():
    vel, wood = palette.green_velvet(), Bag('seating_sofa_carving', palette.walnut()); btn = Bag('seating_sofa_buttons', vel); trim = Bag('seating_sofa_gimp', needlework(), False)
    xi, zr = .865, .272
    top = lambda x: .815 + .165 * np.exp(-(np.abs(x) / .30) ** 2.2) + .085 * np.exp(-(np.abs(np.abs(x) - .70) / .22) ** 2.4) - .10 * smooth(np.abs(x), .84, 1.0)
    W = .975

    def back(u, v):
        x = (2 * u - 1) * W; z = .40 + v * (top(x) - .40)
        return np.stack([x, .245 + .165 * v - .030 * np.sin(np.pi * v) - .02 * smooth(np.abs(x), .55, .90) + .055 * np.maximum(smooth(v, .88, 1), smooth(np.abs(x), .915, W) * smooth(v, .3, .6)), z], -1)
    buttoned('seating_sofa_back', back, 22, 6, 2 * W / 22, .082, vel, lambda u, v: np.stack([(2 * u - 1) * W, 0 * u + .9, 0 * u + .55], -1), .040, 5, y0=1, y1=5, x0=1, x1=21, seed=2, edge=(.03, .03, .05, .035), buttons=btn)
    # outside back, and the carved rim that runs up over it
    u, v = np.meshgrid(np.linspace(-1, 1, 25), np.linspace(0, 1, 5), indexing='ij'); x = u * W
    one('seating_sofa_outback', np.stack([x, .435 + .035 * v + .010 * np.sin(np.pi * v), zr + v * (top(x) - zr)], -1), vel, (0, 0, .5), vert=False)
    x = np.concatenate([np.linspace(-W, W, 61)]); P = np.column_stack([x, .438 + 0 * x, top(x) + .006])
    side = lambda s: np.array([(s * (W + .014), .44, z) for z in (.70, .60, .45, .28)])
    P = np.vstack([side(-1)[::-1], P, side(1)]); wood.mould(line(P, 66), (0, -1, 0), RIM, .92)
    crest(wood, 0, .402, top(0) + .012, 1.0)
    for s in (-1, 1):
        o = (0, -1, 0); yy = .398
        rl = lambda q: (s * q, yy, float(top(q)) + .010)
        wood.volute((s * .185, yy, top(.185) + .036), (-s, 0, 0), (0, 0, -1), .034, .008, 1.4, .0095, .005, start=.2, n=18, zs=s, lead=[rl(.42), rl(.35), rl(.28), (s * .225, yy, top(.225) + .008)])
        for q, L, w in ((.25, .11, .020), (.36, .12, .018), (.47, .11, .015)):
            a, b = np.array(rl(q)), np.array(rl(q + .06)); wood.leaf(a + (0, -.004, .002), b - a, o, L, w, .12, 8, 4, 3.5, .5, side=.0)
        for q, L in ((.70, .10), (.70, -.10)):
            a, b = np.array(rl(q)), np.array(rl(q + math.copysign(.05, L))); wood.leaf(a + (0, -.004, .002), b - a, o, abs(L), .017, .12, 7, 4, 3, .5)
        wood.lathe([(.015, -.002), (.015, .006), (.009, .012), (.0002, .015)], np.array(rl(.70)) + (0, -.002, .002), 9, (1, 0, 0), (0, 0, 1))
        wood.leaf((s * .955, yy, .775), (s * .12, 0, -1), o, .13, .020, .10, 8, 4, 3.5, .5)
    # arms
    prof = rolled(.40, .695, .088, zr, .010)
    for s in (-1, 1):
        arm('seating_sofa_arm', s, xi, -.43, .35, prof, vel, btn, (8, 6, 5, .032, 2), seed=4 + s)
        scroll_front(wood, s, xi, -.447, prof, zr)
    btn.done()
    # a sprung deck, and three down cushions on it, each sat in differently
    u, v = np.meshgrid(np.linspace(-1, 1, 17), np.linspace(0, 1, 6), indexing='ij'); f = line([(-.10, .352), (-.36, .352), (-.425, .345), (-.442, .325), (-.440, zr)]); q = f(v)
    one('seating_sofa_deck', np.stack([u * xi, q[..., 0] - .004 * np.sin(u * 30) * bump(v, .8, .1), q[..., 1]], -1), vel, (0, 0, .1), vert=False)
    w = xi * 2 / 3
    for i, (sd, sag, dent, dy, da) in enumerate(((3, .034, (.02, -.06, .19), .0, .4), (11, .024, (-.05, -.10, .17), -.006, -.5), (17, .036, (-.02, -.04, .20), .003, .3))):
        h = w / 2 - .004; q = [(-h, .27), (-h, .0), (-h, -.25), (-h + .012, -.325), (-h * .5, -.338), (0, -.341), (h * .5, -.338), (h - .012, -.325), (h, -.25), (h, .0), (h, .27), (0, .285)]
        loose_cushion('seating_sofa_cushion', q, .345, .098, vel, sd, .034, sag, dents=(dent,), rings=7)
        for o in unplaced('seating_sofa_cushion'): o.location, o.rotation_euler = ((i - 1) * w, -.125 + dy, 0), (0, 0, math.radians(da))
    # rails, gimp and legs
    e = .985; low = lambda s: .205 - .055 * bump(s, .5, .10) - .050 * (bump(s, 0, .09) + bump(s, 1, .09)) + .010 * np.cos((s - .5) * TAU * 2)
    rail(wood, (-e, -.452), (e, -.452), (0, -1), zr, low, 34)
    for s in (-1, 1): rail(wood, (s * e, -.452), (s * e, .455), (s, 0), zr, lambda t: .205 - .045 * (bump(t, 0, .16) + bump(t, 1, .16)), 8)
    rail(wood, (-e, .455), (e, .455), (0, 1), zr, lambda t: .21 + 0 * t, 2)
    band(trim, [(x, -.4565, zr + .006) for x in np.linspace(-e, e, 9)], (0, -1, 0), h=.015)
    for s in (-1, 1): band(trim, [(s * (xi + .1156 + .0), y, zr + .006) for y in np.linspace(-.44, .45, 4)], (s, 0, 0), h=.015, lift=.003)
    band(trim, [(x, .437, zr + .006) for x in np.linspace(-e, e, 3)], (0, 1, 0), h=.015, lift=.003)
    trim.done()
    o = (0, -1, 0); y = -.466
    for a in np.radians([180, 140, 220, 100, 260]):  # apron cartouche
        wood.leaf((math.sin(a) * .008, y, .222 + math.cos(a) * .010), (math.sin(a), 0, math.cos(a)), o, .062 if a == math.pi else .075, .015, .12, 6, 4, 2.5, .5)
    wood.lathe([(.016, -.003), (.016, .006), (.010, .013), (.0002, .016)], (0, y, .226), 10, (1, 0, 0), (0, 0, 1))
    for s in (-1, 1):
        wood.volute((s * .30, y, .232), (-s, 0, 0), (0, 0, 1), .020, .005, 1.3, .0065, .0035, n=15, zs=-s, lead=[(s * .09, y, .222), (s * .15, y, .213), (s * .22, y, .214), (s * .27, y, .222)])
        for q in (.18, .36, .47): wood.leaf((s * q, y + .001, .226 if q > .3 else .215), (s, 0, -.12 if q > .3 else .05), o, .10, .013, .1, 7, 2, 3, .5)
        cabriole(wood, (s * .945, -.415), (s * .6, -1), .235, .040); cabriole(wood, (s * .945, .42), (s * .5, 1), .235, .034, .85, leaf=False, back=True)
    cabriole(wood, (0, -.425), (0, -1), .215, .034, .9)
    wood.done()
    # what lies on it
    cushion('seating_cushion_bouquet', (-.655, .085, .685), (.42, -1, .34), (0, .25, 1), .47, .46, .17, needlework(), 'bouquet', 2, 14, cord=gold_thread(), rot=-4, sag=.04, bend=.10)
    cushion('seating_cushion_plum', (-.42, -.035, .655), (.20, -1, .50), (-.10, .4, 1), .42, .41, .20, palette.plum_velvet(), None, 5, 14, cord=gold_thread(), tassels='low', chop=.55, sag=.07, rot=9)
    cushion('seating_cushion_trellis', (.66, .095, .69), (-.38, -1, .32), (0, .25, 1), .46, .46, .17, needlework(), 'trellis', 7, 14, cord=palette.navy_velvet(), rot=5, sag=.05, bend=.10)
    cushion('seating_cushion_burgundy', (.45, -.03, .65), (-.26, -1, .50), (.12, .4, 1), .40, .40, .20, palette.burgundy_velvet(), None, 9, 14, cord=gold_thread(), tassels='low', chop=.40, sag=.05, rot=-12)
    cushion('seating_cushion_flame', (.10, .125, .612), (.05, -1, .42), (0, .3, 1), .40, .27, .14, needlework(), 'flame', 12, 13, cord=palette.burgundy_velvet(), sag=.05, rot=3)
    throw('seating_throw', -1, xi, -.35, .07, prof, .036, knit())


def wingback():
    vel, wood = palette.burgundy_velvet(), Bag('seating_wingback_legs', palette.walnut()); brass = Bag('seating_wingback_nails', palette.brass()); btn = Bag('seating_wingback_buttons', vel); trim = Bag('seating_wingback_piping', vel)
    f = line([(.175, .40), (.180, .55), (.215, .75), (.265, .95), (.300, 1.09), (.325, 1.145), (.360, 1.158), (.392, 1.135)])
    top = lambda x: .050 * np.cos(np.clip(x / .34, -1, 1) * np.pi) + .0

    def back(u, v):
        q = f(v); x = (2 * u - 1) * (.325 + .015 * v); return np.stack([x, q[..., 0] - .035 * (np.abs(2 * u - 1) ** 3) * (1 - smooth(v, .75, 1)), q[..., 1] + top(x) * smooth(v, .3, .9)], -1)
    buttoned('seating_wingback_back', back, 6, 8, .11, f.length / 8, vel, (0, .9, .7), .030, 5, x0=1, x1=5, y0=2, y1=6, seed=3, edge=(.03, .03, .05, .13), buttons=btn, lift=.3)
    btn.done()
    u, v = np.meshgrid(np.linspace(-1, 1, 11), np.linspace(0, 1, 9), indexing='ij'); x = u * .364; yb = lambda z: np.interp(z, [.24, .6, .75, .95, 1.11, 1.2], [.326, .331, .355, .380, .386, .388])  # lies on the back edges of the wings
    zt = 1.150 + top(x); one('seating_wingback_outback', np.stack([x, yb(.24 + v * (zt - .24)) + .014 * np.sin(np.pi * v) * (1 - u ** 2), .24 + v * (zt - .24)], -1), vel, (0, 0, .6), vert=False)
    # wings
    q = line([(-.060, .600), (-.085, .72), (-.125, .87), (-.115, .985), (-.035, 1.055), (.10, 1.085), (.24, 1.115), (.335, 1.135), (.392, 1.110), (.385, .95), (.360, .75), (.335, .600), (.14, .585)], 40, True); c = np.array([.15, .85])
    for s in (-1, 1):
        L = []
        for sgn in (1, -1):
            for r in ((0.0, .45, .75, .92, .985) if sgn == 1 else (1, .985, .92, .75, .45, 0.0)):
                p = c + (q - c) * r; th = .031 * (1 - r ** 7) ** .5; a = np.arange(40) * TAU / 40
                x = .352 + .050 * smooth(.18 - p[:, 0], 0, .32) + sgn * -(th + .010 * noise(p[:, 0], p[:, 1], 5 + s, .3) * (1 - r ** 4)) - .012 * smooth(p[:, 1], .95, 1.12)
                L.append(np.column_stack([s * x, p]))
        P = np.stack(L); b = Bag('seating_wingback_wing', vel); b.grid(P, inside=np.array([s * .37, .15, .85]), wv=True); b.done()
        e = P[5]; trim.tube(e, .0055, 5, closed=True)
    prof = rolled(.38, .655, .064, .24, .006)
    for s in (-1, 1):
        w = arm('seating_wingback_arm', s, .295, -.375, .32, prof, vel, seed=12 + s, flare=.02)
        f2, g2 = line(prof[0]), line(prof[1]); e = np.vstack([f2(np.linspace(.10, 1, 40)), g2(np.linspace(.05, .97, 12))]); d = np.gradient(e, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); e = e + np.stack([d[:, 1], -d[:, 0]], -1) * .013
        nails(brass, np.column_stack([s * (.315 + e[:, 0]), 0 * e[:, 0] - .3865, e[:, 1]]), (0, -1, 0))
        xo = .295 + prof[1][-1][0] + .001; nails(brass, [(s * (xo + .018 * (1 - t) ** 2), -.36 + .67 * t, .252) for t in (0, .33, .66, 1)], (s, 0, 0))
        nails(brass, [(s * .350, yb(.26 + .84 * t) + .002, .26 + .84 * t) for t in np.linspace(0, 1, 12)], (0, 1, 0), step=.028)
    # cushion, front, legs
    loose_cushion('seating_wingback_cushion', [(-.285, .16), (-.29, -.10), (-.292, -.30), (-.285, -.395), (-.15, -.412), (.15, -.412), (.285, -.395), (.292, -.30), (.29, -.10), (.285, .16), (.15, .175), (-.15, .175)], .345, .105, vel, 5, .030, .022, dents=((0, -.05, .17),))
    u, v = np.meshgrid(np.linspace(-1, 1, 11), np.linspace(0, 1, 7), indexing='ij'); one('seating_wingback_front', np.stack([u * .322, -.368 - .014 * np.sin(np.pi * v) ** .5, .235 + v * .125], -1), vel, (0, 0, .3), vert=False)
    nails(brass, [(x, -.3765, .252) for x in np.linspace(-.29, .29, 5)], (0, -1, 0)); brass.done(); trim.done()
    rail(wood, (-.425, -.372), (.425, -.372), (0, -1), .238, lambda s: .205 - .030 * bump(s, .5, .16) - .02 * (bump(s, 0, .1) + bump(s, 1, .1)), 24, .006)
    for s in (-1, 1): rail(wood, (s * .390, -.35), (s * .372, .34), (s, 0), .238, lambda t: .207 + 0 * t, 2, .005)
    wood.leaf((0, -.380, .220), (1, 0, 0), (0, -1, 0), .09, .014, .1, 7, 4, 3, .5); wood.leaf((0, -.380, .220), (-1, 0, 0), (0, -1, 0), .09, .014, .1, 7, 4, 3, .5); wood.leaf((0, -.381, .222), (0, 0, -1), (0, -1, 0), .05, .014, .1, 6, 4, 2.5, .5)
    for s in (-1, 1):
        cabriole(wood, (s * .375, -.325), (s * .7, -1), .212, .036, .95); cabriole(wood, (s * .335, .30), (s * .3, 1), .212, .026, .85, leaf=False, back=True)
    wood.done()
    cushion('seating_cushion_vine', (.0, .055, .635), (.06, -1, .30), (0, .22, 1), .41, .36, .14, needlework(), 'vine', 21, 14, cord=gold_thread(), chop=.30, sag=.05, rot=-5)


def tub():
    vel = palette.plum_velvet(); wood, metal = Bag('seating_tub_legs', palette.walnut()), Bag('seating_tub_casters', palette.brass()); btn = Bag('seating_tub_buttons', vel); trim = Bag('seating_tub_gimp', needlework(), False)
    R = .064; a = np.linspace(0, np.pi, 13)[1:-1]
    path = line([(-.300, -.330), (-.302, -.20), (-.300, -.05)] + [(-.300 * math.cos(q), .02 + .235 * math.sin(q)) for q in a] + [(.300, -.05), (.302, -.20), (.300, -.330)])
    prof, low, c = rolled(.385, .70, R, .235, .030); pf, lf = line(prof), line(low); L, M = path.length, pf.length

    def ring(u, q):
        p = path(u); e = 1e-3; d = path(np.clip(u + e, 0, 1)) - path(np.clip(u - e, 0, 1)); d /= np.linalg.norm(d, axis=-1, keepdims=True); n = np.stack([-d[..., 1], d[..., 0]], -1)  # to the left of travel is outside
        rise = .115 * np.clip(np.sin(np.pi * u), 0, 1) ** 2.2; k = smooth(q[..., 1], .40, .66); lean = .045 * np.sin(np.pi * u) ** 2 * k
        return np.stack([p[..., 0] + n[..., 0] * (q[..., 0] + lean), p[..., 1] + n[..., 1] * (q[..., 0] + lean), q[..., 1] + rise * k], -1)
    assert ring(np.array(.5), np.array([.1, .5]))[1] > ring(np.array(.5), np.array([.0, .5]))[1]
    core = lambda u, v: ring(u, np.broadcast_to(c, (*np.shape(u), 2)))
    n = 20; buttoned('seating_tub_back', lambda u, v: ring(u, pf(v)), n, 6, L / n, M / 6, vel, core, .036, 5, y0=1, y1=3, x0=1, x1=n - 1, seed=6, edge=(.025, .025, .04, .03), buttons=btn, pow_=2.6); btn.done()
    u, v = np.meshgrid(np.linspace(0, 1, 41), np.linspace(0, 1, 6), indexing='ij'); one('seating_tub_outside', ring(u, lf(v)), vel, (0, -.05, .4), vert=False)
    b = Bag('seating_tub_front', vel); whole = np.vstack([pf(np.linspace(0, 1, 60)), lf(np.linspace(0, 1, 16)), [(0, .235)], [(0, .30)], [(0, .385)]])
    for s in (-1, 1):
        facing(b, whole, lambda x, z, p: np.stack([s * (.300 + x), -.332 - p, z], -1), np.array([s * .35, 0, .5]), rows=12, cols=4)
        e = np.vstack([pf(np.linspace(.05, 1, 30)), lf(np.linspace(.05, 1, 6))]); b.tube(np.column_stack([s * (.300 + e[:, 0]), 0 * e[:, 0] - .334, e[:, 1]]), .0055, 5)
        # gathered rosette on the end of the roll
        t = np.arange(48) * TAU / 48; P = []
        for r, h in ((1.0, .004), (.80, .016), (.55, .019), (.30, .013), (.14, .006)):
            rr = R * .93 * r * (1 + 0 * t); hh = h * (1 + .30 * np.cos(t * 12) * (r < 1)); P.append(np.stack([s * (.300 + c[0]) + rr * np.cos(t), -.340 - hh, c[1] + rr * np.sin(t)], -1))
        b.grid(np.stack(P), inside=np.array([s * (.3 + c[0]), 0, c[1]]), wv=True); b.lathe([(.0125, 0), (.012, .005), (.007, .010), (.0002, .0115)], (s * (.300 + c[0]), -.345, c[1]), 9, (1, 0, 0), (0, 0, 1))
    b.done()
    q = [(-.290, -.355), (-.294, -.20), (-.290, .0), (-.23, .15), (-.12, .225), (0, .245), (.12, .225), (.23, .15), (.290, .0), (.294, -.20), (.290, -.355), (.15, -.385), (0, -.392), (-.15, -.385)]
    loose_cushion('seating_tub_cushion', q, .335, .10, vel, 8, .035, .020, dents=((0, -.06, .17),))
    u, v = np.meshgrid(np.linspace(-1, 1, 17), np.linspace(0, 1, 6), indexing='ij'); one('seating_tub_apron', np.stack([u * .335, -.336 - .030 * (1 - u ** 2) - .008 * np.sin(np.pi * v), .222 + v * .125], -1), vel, (0, 0, .3), vert=False)
    x = np.linspace(-1, 1, 17); band(trim, np.column_stack([x * .335, -.336 - .030 * (1 - x ** 2), 0 * x + .236]), (0, -1, 0), h=.016, lift=.006)
    t = np.linspace(0, 1, 41); p = ring(t, np.broadcast_to((low[-1][0], .246), (41, 2))); q = ring(t, np.broadcast_to((low[-1][0] - .1, .246), (41, 2))); d = p - q; d /= np.linalg.norm(d, axis=1, keepdims=True); band(trim, p, d, h=.016, lift=.004); trim.done()
    bs = Bag('seating_tub_frame', palette.walnut()); w = np.vstack([p, np.column_stack([x * .335, -.340 - .030 * (1 - x ** 2), 0 * x])[::-1][1:-1]]); w[:, 2] = .222; bs.mould(line(w, 56, True), (0, 0, 1), [(-.040, -.018), (-.040, .012), (.006, .012), (.010, .004), (.006, -.008), (.002, -.018)], closed=True); bs.done()
    for s in (-1, 1): turned(wood, metal, (s * .315, -.305), .208, .029); turned(wood, metal, (s * .235, .225), .208, .026, (s * .10, .16))
    wood.done(); metal.done()


def chaise():
    vel = palette.navy_velvet(); wood, metal = Bag('seating_chaise_carving', palette.walnut()), Bag('seating_chaise_casters', palette.brass()); btn = Bag('seating_chaise_buttons', vel); trim = Bag('seating_chaise_fringe', needlework(), False)
    # local x is the room's x: the low back stands along +x, towards the window; the head is at -y
    yh, yf, hw = -.66, .98, .350; R = .075; zt, ze = .455, .285
    ix, y1, y0 = hw - R, yf - R, yh + .02; drop = R * math.pi / 2 + (zt - ze - R); full = ix + drop; Lx = 2 * full; Ly = y1 - y0 + drop

    def top(u, v):
        x = (2 * u - 1) * full; y = y0 + v * Ly; ex = np.clip(np.abs(x) - ix, 0, None); ey = np.clip(y - y1, 0, None); e = np.maximum(ex, ey); h = np.maximum(np.hypot(ex, ey), 1e-9)
        a = np.clip(e / R, 0, math.pi / 2); lat = R * np.sin(a) + .010 * np.sin(np.clip(e - R * math.pi / 2, 0, 1) / (zt - ze - R) * np.pi); dz = R * (1 - np.cos(a)) + np.clip(e - R * math.pi / 2, 0, None)
        X = np.sign(x) * (np.minimum(np.abs(x), ix) + lat * ex / h); Y = np.minimum(y, y1) + lat * ey / h
        return np.stack([X, Y, zt - dz + .022 * (1 - (x / full) ** 2) * (1 - bump(y, -.05, .30) * .9) - .012 * bump(y, .62, .2) * bump(x, 0, .2)], -1)
    buttoned('seating_chaise_seat', top, 10, 16, Lx / 10, Ly / 16, vel, (0, .1, .1), .036, 5, x0=2, x1=8, y0=1, y1=14, seed=8, edge=(.02, .02, 0, .02), buttons=btn)
    # rolled head
    H = [(-.500, .40), (-.560, .50), (-.625, .62), (-.672, .715)]; c = (-.775, .735); r = .098; a = np.radians(np.linspace(168, -62, 11)) ; H += [(c[0] - r * math.cos(q), c[1] + r * math.sin(q)) for q in a]; f = line(H)

    def head(u, v):
        q = f(v); return np.stack([(2 * u - 1) * .362, q[..., 0], q[..., 1]], -1)
    nv = 8; core = lambda u, v: np.stack([(2 * u - 1) * .362, 0 * u + c[0] - .02, 0 * u + c[1] - .05], -1)
    buttoned('seating_chaise_head', head, 8, nv, .724 / 8, f.length / nv, vel, core, .036, 5, x0=1, x1=7, y0=1, y1=4, seed=9, edge=(.025, .025, .04, .02), buttons=btn)
    end = H[-1]; g = line([(end[0] + .002, end[1] + .004), (end[0] + .035, .58), (-.735, .45), (-.715, ze)]); u, v = np.meshgrid(np.linspace(-1, 1, 11), np.linspace(0, 1, 8), indexing='ij'); q = g(v)
    one('seating_chaise_outhead', np.stack([u * .362, q[..., 0] - .006 * np.sin(np.pi * v) * (1 - u ** 2), q[..., 1]], -1), vel, (0, 0, .5), vert=False)
    whole = np.vstack([f(np.linspace(0, 1, 60)), g(np.linspace(0, 1, 20)), [(-.50, ze)], [(-.50, .40)]]); b = Bag('seating_chaise_headside', vel)
    for s in (-1, 1):
        facing(b, whole, lambda y, z, p: np.stack([s * (.362 + p), y, z], -1), np.array([0, -.7, .5]), rows=14, cols=5)
        e = np.vstack([f(np.linspace(.0, 1, 34)), g(np.linspace(.03, 1, 8))]); b.tube(np.column_stack([0 * e[:, 0] + s * .364, e]), .0055, 5)
        lead = line([(-.62, ze), (-.635, .38), (-.655, .50), (-.690, .625)], 9); wx = s * .376
        wood.volute((wx, c[0], c[1]), (0, 1, 0), (0, 0, 1), r * .88, r * .2, 1.55, .016, .0075, start=-.35, sides=7, n=26, zs=s, lead=np.column_stack([0 * lead[:, 0] + wx, lead]) if s < 0 else None)
        if s < 0: wood.leaf((wx + s * .012, -.63, .32), (0, -.10, 1), (s, 0, 0), .26, .024, .1, 8, 4, 3.5, .5)
    b.done()
    # the low back sweeps down from the head to the seat
    ya, yb = -.70, .36; Z = lambda t: .845 - .02 * bump(t, 0, .2) - (.845 - .50) * smooth(t, .12, .95) ** .85 + .025 * bump(t, .97, .07)

    def side(u, v):
        z = .42 + v * (Z(u) - .42); return np.stack([.318 + .050 * v - .018 * np.sin(np.pi * v), ya + (yb - ya) * u, z], -1)
    buttoned('seating_chaise_back', side, 11, 3, (yb - ya) / 11, .10, vel, lambda u, v: np.stack([0 * u + 1, ya + (yb - ya) * u, 0 * u + .6], -1), .030, 5, x0=2, x1=7, y0=1, y1=2, seed=10, edge=(.03, .06, .04, .03), buttons=btn); btn.done()
    u, v = np.meshgrid(np.linspace(0, 1, 23), np.linspace(0, 1, 4), indexing='ij'); one('seating_chaise_outback', np.stack([np.where(u == 0, .350, .393 + .020 * np.clip(v * 8, 0, 1)), ya + (yb - ya) * u, ze + v * (Z(u) - ze)], -1), vel, (0, 0, .5), vert=False)
    t = np.linspace(0, 1, 40); P = np.column_stack([0 * t + .376, ya + (yb - ya) * t, Z(t) + .006]); P = np.vstack([P, [(.376, yb + .022, Z(1) - .03), (.376, yb + .026, .40), (.376, yb + .020, ze)]])
    wood.mould(line(P, 54), (-1, 0, 0), [(x * .8, y * .75) for x, y in RIM])
    wood.volute((.366, yb + .005, Z(1) + .012), (0, -1, 0), (0, 0, 1), .030, .008, 1.3, .010, .005, start=.6, n=16, zs=1)
    for q, L in ((.30, .13), (.42, .13), (.54, .13), (.66, .13)):
        a, d = np.array([.345, ya + (yb - ya) * q, Z(q) + .008]), np.array([.345, ya + (yb - ya) * (q + .05), Z(q + .05) + .008]); wood.leaf(a, d - a, (-1, 0, .15), L, .018, .1, 8, 4, 3.5, .5)
    # rail, fringe, legs
    e = .372; lo = lambda s: .225 - .02 * (bump(s, 0, .08) + bump(s, 1, .08)); wy = -.715
    for s in (-1, 1): rail(wood, (s * e, wy), (s * e, .94), (s, 0), ze, lo, 14, .008, .07)
    rail(wood, (-e + .02, yf + .012), (e - .02, yf + .012), (0, 1), ze, lo, 8, .008, .07); rail(wood, (-e, wy), (e, wy), (0, -1), ze, lo, 6, .008)
    for s in (-1, 1):
        k = np.radians(np.linspace(0, 90, 6)); p = np.column_stack([s * (e - .055 + .055 * np.cos(k)), yf + .012 - .072 + .072 * np.sin(k)])
        for i in range(5): d = (p[i] + p[i + 1]) / 2 - (s * (e - .055), yf - .06); rail(wood, p[i], p[i + 1], d / np.linalg.norm(d), ze, lambda t: .205 + 0 * t, 1, .008, .07)
    k = np.radians(np.linspace(0, 90, 5)); right = [(e + .010, y) for y in np.linspace(wy + .02, .90, 5)]; arc = [(e + .010 - .06 + .06 * math.cos(q), yf - .055 + .072 * math.sin(q) + .010) for q in k]
    p = right + arc + [(-x, y) for x, y in arc[::-1]] + [(-x, y) for x, y in right[::-1]]; F = line([(x, y, ze - .004) for x, y in p]); Q = F(np.linspace(0, 1, 60)); T = np.gradient(Q, axis=0); O = np.column_stack([T[:, 1], -T[:, 0], 0 * T[:, 0]]); fringe(trim, Q, O, .075); trim.done()
    for s in (-1, 1): turned(wood, metal, (s * .315, .90), .225, .032); turned(wood, metal, (s * .320, -.655), .225, .032)
    wood.done(); metal.done()
    cushion('seating_cushion_chaise', (-.045, -.505, .690), (.10, 1, .62), (0, -.6, 1), .45, .43, .16, needlework(), 'trellis', 31, 14, cord=gold_thread(), tassels=True, chop=.45, sag=.05, rot=6)
    open_book((-.05, .47, .507), 200)


def open_book(at, turn):
    """An old leather book left open, face up, a ribbon between the pages."""
    w, h, n = .135, .205, 10; page = Bag('seating_book_pages', needlework()); edge = Bag('seating_book_edges', m3.solid('seating_paper', (.50, .40, .26), .9)); cover = Bag('seating_book_cover', palette.leather()); rib = Bag('seating_book_ribbon', m3.solid('seating_ribbon', (.20, .02, .03), .5, sheen=.2))
    t = np.linspace(0, 1, n + 1); a = math.radians(turn); c, s_ = math.cos(a), math.sin(a)

    def put(p):
        p = np.asarray(p, 'f8'); return np.stack([at[0] + p[..., 0] * c - p[..., 1] * s_, at[1] + p[..., 0] * s_ + p[..., 1] * c, at[2] + p[..., 2] + .05 * np.abs(p[..., 0]) * 0], -1)
    for s, k in ((-1, .021), (1, .015)):
        z = .006 + k * (np.sin(np.pi * np.clip(t * .8 + .16, 0, 1)) ** .7 * .9 + .1) * (1 - .35 * t); z[0] = .008; x = s * w * t
        P = np.stack([np.stack([x, 0 * t + y, z + (.003 * t ** 3 if y > 0 else 0)], -1) for y in (-h / 2, h / 2)], 1); u = t if s > 0 else 1 - t
        page.grid(put(P), inside=put(np.array([0, 0, -1.])), uv=np.stack([on_sheet('page', u, 0 * t), on_sheet('page', u, 0 * t + 1)], 1))
        for y in (-h / 2, h / 2): edge.grid(put(np.stack([np.stack([x, 0 * t + y, 0 * t + .005], -1), P[:, 0 if y < 0 else 1]], 1)), inside=put(np.array([0, 0, .01])))
        edge.grid(put(np.array([[(s * w, -h / 2, .005), (s * w, -h / 2, z[-1])], [(s * w, h / 2, .005), (s * w, h / 2, z[-1] + .003)]])), inside=put(np.array([0, 0, .01])))
        W, H, T = w + .006, h / 2 + .006, .005
        cover.mould(put(np.array([(s * .002, 0, .0025), (s * W, 0, .0025)])), (0, 0, 1), [(-H, -.0025), (-H, .0015), (-H + .001, .0025), (H - .001, .0025), (H, .0015), (H, -.0025)])
    y = np.linspace(h / 2, -h / 2 - .07, 12); z = np.where(y > -h / 2, .013, .004 - .0 * y); x = .010 * np.sin(y * 18) + .004
    rib.grid(put(np.stack([np.stack([x + e, y, z + .0015], -1) for e in (-.003, .003)], 1)), inside=put(np.array([0, 0, -1.])))
    for b in (page, edge, cover, rib): b.done()


def old_leather():
    """The reading chair in the tapestry corner: low, broad, sat in for eighty years."""
    lea = palette.leather(); wood, metal = Bag('seating_leather_legs', palette.walnut()), Bag('seating_leather_casters', palette.brass()); brass = Bag('seating_leather_nails', palette.brass()); trim = Bag('seating_leather_piping', lea)
    R = .066; c = (.330, .815); H = [(.150, .38), (.165, .50), (.205, .64), (.255, .765)] + [(c[0] - R * math.cos(q), c[1] + R * math.sin(q)) for q in np.radians(np.linspace(18, 232, 10))]; f = line(H); g = line([(H[-1][0] - .010, H[-1][1] + .014), (.385, .70), (.375, .5), (.350, .235)])
    u, v = np.meshgrid(np.linspace(-1, 1, 33), np.linspace(0, 1, 31), indexing='ij'); q = f(v); x = u * (.300 + .042 * smooth(v, .12, .30)); C = np.stack([x, 0 * x + .36, 0 * x + .62], -1)
    P = np.stack([x, q[..., 0] - .035 * np.abs(u) ** 3 * (1 - smooth(v, .10, .25)), q[..., 1] + .018 * np.cos(u * np.pi / 2) * smooth(v, .3, .7) * (1 - smooth(v, .78, .97))], -1); N = P - C; N /= np.linalg.norm(N, axis=-1, keepdims=True)
    s = v * f.length; fold = lambda c0, w, d, k: -d * np.exp(-((s - c0 - .012 * np.sin(x * k + c0 * 40) - .02 * x ** 2) / w) ** 2)
    hgt = .034 * np.clip(1 - u ** 6, 0, 1) * np.sin(np.pi * np.clip(v * 1.15, 0, 1)) ** .6 + fold(.17, .010, .011, 9) + fold(.215, .007, .006, 13) + fold(.10, .008, .005, 11) - .012 * bump(x, 0, .13) * bump(s, .30, .10) + .006 * noise(x, s, 4, .22) + .004 * np.sin(x * 48 + 5 * s) * bump(s, .44, .06)
    one('seating_leather_back', P + N * hgt[..., None], lea, C)
    u, v = np.meshgrid(np.linspace(-1, 1, 11), np.linspace(0, 1, 7), indexing='ij'); q = g(v); one('seating_leather_outback', np.stack([u * .352, q[..., 0] + .010 * np.sin(np.pi * v) * (1 - u ** 2), q[..., 1]], -1), lea, (0, 0, .5), vert=False)
    whole = np.vstack([f(np.linspace(.20, 1, 50)), g(np.linspace(0, .98, 12)), [(.20, .25)], [(.15, .37)]]); b = Bag('seating_leather_ends', lea)
    for s in (-1, 1):
        facing(b, whole, lambda y, z, p: np.stack([s * (.342 + p), y, z], -1), np.array([0, .33, .7]), 14, 3, .010)
        e = f(np.linspace(.2, 1, 30)); trim.tube(np.column_stack([0 * e[:, 0] + s * .344, e[:, 0], e[:, 1] + .001]), .0055, 5)
    b.done()
    prof = rolled(.36, .60, .078, .235, .004)
    for s in (-1, 1):
        arm('seating_leather_arm', s, .290, -.40, .340, prof, lea, seed=22 + s, wrinkle=.007, ny=18, flare=.015)
        f2, g2 = line(prof[0]), line(prof[1]); e = np.vstack([f2(np.linspace(.08, 1, 40)), g2(np.linspace(.05, .97, 12))]); d = np.gradient(e, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); e = e + np.stack([d[:, 1], -d[:, 0]], -1) * .013
        nails(brass, np.column_stack([s * (.305 + e[:, 0]), 0 * e[:, 0] - .4115, e[:, 1]]), (0, -1, 0))
        xo = .290 + prof[1][-1][0] + .001; nails(brass, [(s * (xo + .014 * (1 - t) ** 2), -.385 + .70 * t, .248) for t in (0, .33, .66, 1)], (s, 0, 0), .026)
    loose_cushion('seating_leather_cushion', [(-.280, .15), (-.284, -.10), (-.286, -.32), (-.278, -.425), (-.14, -.446), (.14, -.446), (.278, -.425), (.286, -.32), (.284, -.10), (.280, .15), (.15, .165), (-.15, .165)], .320, .115, lea, 15, .042, .055, dents=((.015, -.08, .17),), rings=9, vert=True)
    u, v = np.meshgrid(np.linspace(-1, 1, 11), np.linspace(0, 1, 6), indexing='ij'); one('seating_leather_front', np.stack([u * .312, -.392 - .014 * np.sin(np.pi * v) ** .5, .230 + v * .105], -1), lea, (0, 0, .3), vert=False)
    nails(brass, [(x, -.4015, .247) for x in np.linspace(-.285, .285, 5)], (0, -1, 0)); brass.done(); trim.done()
    y = np.array([(-.44, -.385), (.44, -.385), (.375, .345), (-.375, .345)]); P = np.vstack([np.linspace(y[i], y[(i + 1) % 4], 4, endpoint=False) for i in range(4)])
    wood.mould(np.column_stack([P, 0 * P[:, 0] + .215]), (0, 0, 1), [(-.055, -.018), (-.055, .018), (.008, .018), (.011, .006), (.006, -.006), (.003, -.018)], closed=True)
    for s in (-1, 1): turned(wood, metal, (s * .375, -.345), .200, .031); turned(wood, metal, (s * .325, .295), .200, .027, (0, .16))
    wood.done(); metal.done()


def footstool():
    """Round stool: needlework top, velvet band, bullion fringe, bun feet."""
    R, n = .285, 48; a = np.arange(n) * TAU / n; vel = palette.burgundy_velvet(); top = Bag('seating_stool_top', needlework(), True); ca, sa = np.cos(a), np.sin(a); L, uv = [], []
    for r in (.12, .3, .5, .7, .86, .95, 1.0):
        x, y = R * r * ca, R * r * sa; z = .395 - .085 * r ** 3.2 - .012 * bump(x, .05, .1) * bump(y, -.02, .1) + .003 * noise(x, y, 3, .2) + .0025 * np.sin(a * 19) * smooth(r, .6, .95) * (r < 1)
        L.append(np.stack([x, y, z], -1)); uv.append(on_sheet('bouquet', .5 + .49 * r * ca, .5 + .49 * r * sa))
    top.grid(np.stack(L), inside=(0, 0, 0), wv=True, uv=np.stack(uv)); mid = (0, 0, .3955)
    V = np.vstack([L[0], [mid]]); top.tri(V, [(i, (i + 1) % n, n) for i in range(n)], np.vstack([uv[0], on_sheet('bouquet', np.array([.5]), np.array([.5]))])); top.done()
    t = np.linspace(0, 1, n + 1); C = np.column_stack([np.cos(t * TAU), np.sin(t * TAU), 0 * t]); b = Bag('seating_stool_band', vel); b.tube(np.column_stack([R * ca, R * sa, 0 * a + .311]), .0075, 6, closed=True)
    P = np.stack([np.column_stack([R * q * ca, R * q * sa, 0 * a + z]) for q, z in ((1.0, .305), (1.035, .285), (1.04, .255), (1.01, .215), (.98, .205), (.90, .205))]); b.grid(P, inside=(0, 0, .25), wv=True); b.done()
    tr = Bag('seating_stool_fringe', needlework(), False); fringe(tr, C * R * 1.030 + (0, 0, .250), C, .135, 5); tr.done()
    w = Bag('seating_stool_feet', palette.walnut())
    for i in range(4): q = i * TAU / 4 + .5; w.lathe([(.018, 0), (.034, .008), (.043, .030), (.040, .050), (.026, .066), (.024, .074), (.034, .080), (.034, .21)], (.205 * math.cos(q), .205 * math.sin(q), 0), 14)
    w.done()


PIECES = dict(sofa=(sofa, (-2.05, 3.05, 0), 90), wingback=(wingback, (1.95, 3.45, 0), -98), tub=(tub, (2.0, 2.05, 0), -110),
              chaise=(chaise, (3.35, .35 - .10, 0), 0), leather=(old_leather, (3.75, -3.95, 0), 217), stool=(footstool, (.62, 4.12, 0), 24))


def build(only=None):
    for k, (fn, at, turn) in PIECES.items():
        if only is None or k in only:
            m3.group(m3.collect(fn), at, turn)


if __name__ == '__main__':  # python seating.py piece [view ...]   |   python seating.py room [view ...]
    OUT = '/home/user/manor/out/seating'
    what = sys.argv[1]
    VIEWS = dict(sofa=dict(front=((.9, -2.3, 1.35), (0, 0, .5), 50), near=((-1.35, -1.0, 1.15), (-.45, .15, .6), 50), crest=((.25, -.9, 1.05), (.0, .4, .85), 45), back=((1.6, 2.2, 1.3), (0, .3, .5), 50)),
                 wingback=dict(front=((-1.1, -1.6, 1.2), (0, 0, .58), 50), side=((1.6, -.5, 1.1), (0, 0, .6), 50), back=((1.0, 1.7, 1.2), (0, 0, .6), 50)),
                 tub=dict(front=((-.9, -1.5, 1.25), (0, 0, .48), 50), back=((-1.1, 1.4, 1.2), (0, 0, .5), 50), near=((-.7, -.9, 1.1), (.15, .1, .6), 45)),
                 chaise=dict(front=((-2.2, 1.3, 1.45), (0, .1, .45), 50), near=((-.75, .9, 1.15), (0, -.1, .5), 55), back=((1.5, -1.9, 1.3), (0, -.1, .5), 50)),
                 leather=dict(front=((-1.0, -1.6, 1.2), (0, 0, .48), 50), side=((1.4, .9, 1.2), (0, 0, .5), 50)),
                 stool=dict(front=((-.6, -.9, .95), (0, 0, .22), 45)))
    if what == 'room':  # all in place, by firelight
        SEATS = dict(sofafire=((-1.95, 3.0, 1.12), (-1.1, 5.2, .5), 85), wingarm=((1.85, 3.43, 1.15), (1.0, 4.3, .45), 85), sofa=((-1.95, 3.0, 1.15), (1.2, 3.4, .75), 85), wingback=((1.85, 3.43, 1.18), (-1.6, 3.6, .55), 85), chaise=((3.32, -.25, 1.12), (1.2, 2.9, .45), 90), door=((.4, -1.6, 1.6), (.1, 3.2, .5), 70), corner=((2.0, -2.2, 1.4), (3.8, -4.0, .5), 55))
        for v in sys.argv[2:] or SEATS:
            m3.start(); build(); print(m3.tris())
            kit.box('floor', (-4.7, -5.4, -.05), (4.7, 5.6, 0), m3.tile('t_floor', 'old_wood_floor', 1.5, tint=(.35, .26, .2)))
            for n, lo, hi in (('a', (-4.75, -5.4, 0), (-4.7, 5.6, 5)), ('b', (4.7, -5.4, 0), (4.75, 5.6, 5)), ('c', (-4.7, 5.6, 0), (4.7, 5.65, 5)), ('d', (-4.7, -5.45, 0), (4.7, -5.4, 5)), ('e', (-4.7, -5.4, 5), (4.7, 5.6, 5.05))): kit.box('wall' + n, lo, hi, m3.solid('t_wall', (.05, .06, .05), .8))
            for p, w, r in (((0, 5.2, .45), 260, .25), ((0, .95, 3.0), 170, .5), ((-1.4, 5.3, 1.95), 25, .1), ((1.4, 5.3, 1.95), 25, .1), ((3.0, -4.9, 1.4), 45, .15)): m3.LIGHTS.append(dict(p=list(p), w=w, c=[1, .55, .25], r=r, group='stage'))
            eye, to, fov = SEATS[v]; m3.look(f'{OUT}/room_{v}.jpg', eye, to, fov, (960, 640), 40, fill=.05, exposure=.7)
    elif what == 'count':
        tot = 0
        for k, (fn, at, turn) in PIECES.items():
            m3.start(); m3.group(m3.collect(fn), at, turn); n, by = m3.tris(); tot += n; print(k, n, by)
        print('ALL', tot)
    else:
        for v in sys.argv[2:] or VIEWS[what]:
            m3.start(); PIECES[what][0](); print(what, m3.tris())
            eye, to, fov = VIEWS[what][v]; import os
            if os.environ.get('CHECK'):  # magenta where a back face shows
                import bpy
                for m in bpy.data.materials:
                    if m.use_nodes and 'Principled BSDF' in m.node_tree.nodes:
                        nt = m.node_tree; g = nt.nodes.new('ShaderNodeNewGeometry'); nt.links.new(g.outputs['Backfacing'], nt.nodes['Principled BSDF'].inputs['Emission Strength']); nt.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (1, 0, 1, 1)
            m3.look(f'{OUT}/{what}_{v}.jpg', eye, to, fov, (960, 720), int(os.environ.get('N', 32)), fill=.12, stage=True, exposure=.6)
