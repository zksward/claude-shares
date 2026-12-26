"""Two men in full plate, about 1450 and 1480, for the live castle chamber.

build_knight(0): Milanese harness with a halberd. build_knight(1): German Gothic harness with a livery coat.
Each stands at the origin in the rest pose, facing +Y, feet on z = 0. Rigid pieces carry o['bone']; soft ones have vertex groups named after bones.
HOLD[k] is a natural standing pose (bone -> degrees about X, Y, Z of the room at rest; X > 0 swings a hanging limb forward).
The right fist of knight 0 grips along its own Y, so the halberd is upright in it when shoulder + elbow + wrist add up to 90 degrees about X."""
import math

import numpy as np

import place  # noqa: F401
import m3
from knights_kit import A, TAU, Knight, bump, curve, ease, matrices, mid, pose, prune, ridge, rot, unit  # noqa: F401

ART = '/home/user/castle/art/knights/'
W = A([-.285, .02, .90])                 # left wrist
HD, HB, HC = unit(A([0, .04, -1.])), unit(A([0, 1., .04])), A([-1., 0, 0])  # the hand's own directions: to the fingers, to the thumb, out of its back
GRIP = (.078, -.031)                     # middle of the closed fist: along the hand, and (minus) into the palm

BONES = {'hips': dict(at=(0, 0, 1.0), parent=None), 'spine': dict(at=(0, 0, 1.12), parent='hips'), 'chest': dict(at=(0, 0, 1.30), parent='spine'),
         'neck': dict(at=(0, 0, 1.54), parent='chest'), 'head': dict(at=(0, .02, 1.62), parent='neck')}
for _s, _x in (('L', 1), ('R', -1)):
    BONES.update({
        'uparm_' + _s: dict(at=(-.205 * _x, 0, 1.47), parent='chest'), 'lowarm_' + _s: dict(at=(-.255 * _x, 0, 1.17), parent='uparm_' + _s), 'hand_' + _s: dict(at=(-.285 * _x, .02, .90), parent='lowarm_' + _s),
        'upleg_' + _s: dict(at=(-.095 * _x, 0, .95), parent='hips'), 'lowleg_' + _s: dict(at=(-.10 * _x, 0, .51), parent='upleg_' + _s),
        'foot_' + _s: dict(at=(-.105 * _x, -.02, .10), parent='lowleg_' + _s), 'toe_' + _s: dict(at=(-.11 * _x, .13, .03), parent='foot_' + _s),
        'pauldron_' + _s: dict(at=(-.205 * _x, 0, 1.47), parent='chest'), 'tasset_' + _s: dict(at=(-.10 * _x, .11, .93), parent='hips')})
_g = (W + HD * GRIP[0] + HC * GRIP[1]) * [-1, 1, 1]
BONES.update(plume=dict(at=(0, -.030, 1.822), parent='head'), scabbard=dict(at=(-.214, .055, 1.005), parent='hips'), prop=dict(at=tuple(float(round(q, 4)) for q in _g), parent='hand_R'))
HOLD = [{'uparm_R': (14, -4, 0), 'lowarm_R': (76, 0, 0), 'pauldron_R': (7, -2, 0), 'uparm_L': (-3, 3, 0), 'lowarm_L': (14, 0, 0), 'pauldron_L': (-1, 1, 0)},
        {'uparm_L': (-3, 3, 0), 'lowarm_L': (16, 0, 0), 'uparm_R': (-2, -3, 0), 'lowarm_R': (12, 0, 0)}]
_up = {'prop': (0, 0, 0)}
_walk = lambda a, kn, el, tw, nod: {'spine': (nod, 0, tw), 'chest': (0, 0, tw), 'head': (nod, 0, -2 * tw), 'upleg_L': (a, 0, 0), 'upleg_R': (-.6 * a, 0, 0), 'lowleg_L': (-kn if a > 0 else -.4 * kn, 0, 0), 'lowleg_R': (-.4 * kn if a > 0 else -kn, 0, 0),
                                    'foot_L': (.3 * a, 0, 0), 'foot_R': (-.3 * a, 0, 0), 'toe_L': (0 if a > 0 else 25, 0, 0), 'toe_R': (25 if a > 0 else 0, 0, 0), 'tasset_L': (max(0, a * .9), 0, 0), 'tasset_R': (max(0, -a * .5), 0, 0),
                                    'uparm_L': (-.7 * a, 2, 0), 'uparm_R': (.7 * a, -2, 0), 'lowarm_L': (el, 0, 0), 'lowarm_R': (el if a > 0 else 85, 0, 0), 'pauldron_L': (-.35 * a, 1, 0), 'pauldron_R': (.35 * a, -1, 0), 'scabbard': (.2 * a, 0, 0), 'plume': (-6, 0, 0)}
# every way he may stand, for finding the faces that never show
POSES = [[(HOLD[k], _up), ({}, _up), (_walk(36, 12, 15, 5, 3), _up), (_walk(-34, 40, 25, -5, 0), _up), (_walk(35, 72, 85, 5, -8), _up), (_walk(-10, 72, 55, 3, -14), _up), (_walk(8, 5, 5, -9, 8), _up)] for k in (0, 1)]
BUTT = 1.155                             # from the halberd's foot up to the fist


# ---- stuff ----------------------------------------------------------------------------------
def steel(k):
    return m3.tile(f'knight_steel{k}', ART.rstrip('/'), tint=[(.93, .95, .98), (.82, .855, .91)][k], uv='uv', metal=1.0, bump=.7)


def edge(k): return m3.tile(f'knight_edge{k}', ART.rstrip('/'), tint=[(1.06, 1.08, 1.10), (1.0, 1.03, 1.08)][k], uv='uv', metal=1.0, bump=.4, rough=-.05)   # worn bright rims
def brass(): return m3.tile('knight_brass', ART.rstrip('/'), tint=(.98, .62, .24), uv='uv', metal=1.0, bump=.5, rough=.03)
def mail(): return m3.image('knight_mail', ART + 'mail_diff.png', nor=ART + 'mail_nor.png', rough=.42, metal=1.0, tint=(.62, .60, .58), size=.12)
def leather(): return m3.tile('knight_leather', 'brown_leather', uv='uv', tint=(.46, .29, .19), rough=-.04, bump=.8)
def glove(): return m3.tile('knight_glove', 'brown_leather', uv='uv', tint=(.27, .17, .115), rough=.02, bump=.8)
def hose(k): return m3.tile(f'knight_hose{k}', 'wool_boucle', uv='uv', tint=[(.17, .030, .030), (.035, .045, .085)][k], sat=0, bump=.35, sheen=.15)
def ash(): return m3.tile('knight_ash', 'oak_h', uv='uv', tint=(.42, .27, .16), sat=.8, bump=.6, coat=.15)
def dark(): return m3.solid('knight_dark', (.004, .004, .004), .95)
def livery(): return m3.image('knight_livery', ART + 'livery.png', rough=.88, sheen=.2)
def lining(): return m3.tile('knight_lining', 'wool_boucle', uv='uv', tint=(.20, .030, .030), sat=0, bump=.5)
def ostrich(c): return m3.image(f'knight_plume_{"red" if c else "white"}', ART + 'livery.png', rough=.85, tint=(.33, .014, .020) if c else (.95, .90, .80), sheen=.4)


MS, FS = .12, .3                         # metres that one mail picture / one cloth picture covers
LIP = ('lip', .002, .009)


def hand(a, b, c):
    a, b, c = np.broadcast_arrays(a, b, c)
    return W + a[..., None] * HD + b[..., None] * HB + c[..., None] * HC


# ---- body sections: z, centre x, centre y, half width, front, back ----------------------------
TORSO = [(1.10, 0, 0, .140, .120, .098), (1.135, 0, 0, .132, .113, .094), (1.20, 0, 0, .150, .136, .106), (1.28, 0, 0, .167, .154, .120), (1.34, 0, 0, .169, .157, .126), (1.40, 0, 0, .166, .147, .130),
         (1.45, 0, 0, .152, .124, .126), (1.485, 0, 0, .130, .098, .112), (1.51, 0, 0, .108, .078, .095)]
FAULD = [(1.16, 0, 0, .125, .105, .088), (1.12, 0, 0, .138, .118, .100), (1.06, 0, 0, .162, .138, .121), (.98, 0, 0, .186, .155, .143), (.88, 0, 0, .200, .165, .156), (.70, 0, .0, .208, .160, .150)]
THIGH = [(.93, -.100, .000, .088, .092, .092), (.80, -.100, .005, .087, .097, .090), (.70, -.100, .008, .081, .091, .082), (.62, -.100, .008, .071, .081, .071), (.565, -.100, .004, .064, .074, .063)]
SHIN = [(.475, -.100, -.004, .055, .058, .058), (.42, -.100, -.008, .058, .055, .066), (.36, -.101, -.012, .060, .051, .071), (.28, -.102, -.016, .054, .047, .062), (.20, -.103, -.019, .045, .043, .048),
        (.135, -.104, -.020, .041, .045, .043), (.09, -.105, -.020, .043, .053, .049), (.05, -.105, -.020, .043, .060, .050)]
UPARM = [(1.40, -.217, 0, .045, .047, .051), (1.30, -.234, 0, .047, .049, .053), (1.21, -.249, 0, .046, .047, .050)]
LOWARM = [(1.14, -.257, .001, .045, .045, .049), (1.07, -.266, .007, .046, .047, .048), (.99, -.275, .013, .040, .042, .042), (.92, -.283, .019, .033, .036, .035), (.89, -.285, .020, .032, .035, .034)]


# ---- pieces ----------------------------------------------------------------------------------
def torso(K, k):
    s, e, br, le = steel(k), edge(k), brass(), leather()
    g = k == 1
    neck = lambda a: 1.470 + .024 * bump(np.abs(a - 90), 38, 17) - .150 * ease(np.abs(a - 90), 48, 88)
    keel = lambda a, v, z: (.0055 if g else .0035) * np.clip(1 - np.abs(a - 90) / 7, 0, 1)
    us = mid([.5], 21 if g else 27, d=.022)
    P, N = K.tube('chest', TORSO, s, phi=(-2, 182), lo=1.205, hi=neck, us=us, nv=9 if g else 12, disp=keel, rims={'v1': ('roll', .0048, e), 'u0': LIP, 'u1': LIP})
    back = lambda a: 1.478 + .010 * bump(np.abs(a - 270), 38, 17) - .150 * ease(np.abs(a - 270), 48, 88)
    fl = [.5, .36, .64, .22, .78] if g else [.5]
    spread = lambda a, v, z: (.004 if g else -.003) * ridge((a - 180) / 180, fl, .014 if g else .05) * (1 if not g else ease(v, 0, .3))
    P2, N2 = K.tube('chest', TORSO, s, phi=(180, 360), lo=1.205, hi=back, us=mid(fl, 19, d=.014 if g else .05), nv=8, disp=lambda a, v, z: spread(a, v, z) + .0035, rims={'v1': ('roll', .0042, e), 'u0': LIP, 'u1': LIP})
    # the lower half: plackart in front, garde-reins behind
    top = lambda a: 1.238 + (.150 if not g else .165) * np.clip(1 - np.abs(a - 90) / 74, 0, 1) ** (1.5 if not g else 2.2)
    pf = [.5, .40, .60, .30, .70, .20, .80] if g else [.5]
    pd = lambda a, v, z: .0072 + (.0045 * ridge((a + 2) / 184, pf, .014) * ease(v, .05, .35) if g else keel(a, v, z)) + .006 * ease(z, 1.15, 1.118)
    Pp, Np = K.tube('spine', TORSO, s, phi=(-2, 182), lo=1.118, hi=top, us=mid(pf, 23, d=.014) if g else us, nv=8, disp=pd, rims={'v1': ('roll', .0040, e if not g else br), 'v0': ('roll', .0045, e), 'u0': LIP, 'u1': LIP})
    btop = lambda a: 1.225 + .085 * np.clip(1 - np.abs(a - 270) / 70, 0, 1) ** 1.6
    K.tube('spine', TORSO, s, phi=(180, 360), lo=1.118, hi=btop, us=mid(fl, 17, d=.014 if g else .05), nv=5, disp=lambda a, v, z: spread(a, v, z) + .0095 + .006 * ease(z, 1.15, 1.118), rims={'v1': ('roll', .0036, e if not g else br), 'v0': ('roll', .0042, e), 'u0': LIP, 'u1': LIP})
    if not g:   # the strap that carries the plackart
        z = np.linspace(1.375, 1.446, 5); c = K.sect(TORSO, np.full(5, 90.), z, .0125 - .006 * np.linspace(0, 1, 5))
        K.ribbon('spine', c[::-1], (1, 0, 0), .021, .003, le)
        buckle(K, 'spine', c[2] + [0, .0045, 0], (1, 0, 0), unit(c[3] - c[1]), .031, .026)
        for q in (c[0], c[4]):
            K.rivet('spine', q + [0, .003, 0], (0, 1, .2), .0045, br)
    for sd in (-1, 1):      # side straps and buckles, breast to back
        with K.side(sd):
            for z in (1.165, 1.30) if not g else (1.165,):
                a = np.linspace(155, 206, 6); c = K.sect(TORSO, a, z, .0190 if z < 1.2 else .0130 if not g else .0150)
                K.ribbon('spine' if z < 1.2 else 'chest', c, (0, 0, -1), .02, .003, le)
                n = unit(c[2] * [1, 1, 0]); buckle(K, 'spine' if z < 1.2 else 'chest', c[2] + n * .004, unit(c[3] - c[1]), (0, 0, 1), .026, .028)
            for a, z in ((162, 1.235), (150, 1.255), (198, 1.235), (214, 1.255)):
                q = K.sect(TORSO, a, z, .0095); K.rivet('spine', q - [0, 0, .022], unit(q * [1, 1, 0]), .0036, br)
    # fauld: hoops that ride over each other, the lowest beaded
    n = 4; zs = np.linspace(1.150, .895, n + 1)
    for i in range(n):
        lo, hi = zs[i + 1] - .002, zs[i] + (.016 if i else 0)
        fz = [.0, .25, .5, .75, .125, .375, .625, .875] if g else []
        cut = (lambda a, lo=lo: lo - .010 * np.abs(np.cos(np.radians((a - 90) * 4))) ** 6) if g else (lambda a, lo=lo, i=i: lo - (0 if i < 3 else .012 * bump(np.abs((a % 360) - 90), 0, 30)))
        off = lambda a, v, z: .0040 * (1 - v) ** 1.5 - .0035 * v + (.0035 * ridge(((a - 90) / 360) % 1, fz, .012) * (1 - v) if g else 0)
        kw = dict(us=((mid(fz[:0], 33)[:-1]))) if not g else dict(us=np.linspace(0, 1, 41)[:-1])
        P, N = K.tube('hips', FAULD, s, lo=cut, hi=hi, vs=[0, .4, 1], disp=off, rims={'v0': ('roll', .0034, e) if i == n - 1 else LIP}, **kw)
        for a in (45, 135, 225, 315):
            q = K.sect(FAULD, a, hi - .022, .0008); K.rivet('hips', q, unit(q * [1, 1, 0]), .0036, br)
    # what shows at the armpits and the neck: mail
    mm = mail()
    for sd in (-1, 1):
        with K.side(sd):
            K.tube('chest', TORSO, mm, phi=(122, 238), lo=1.26, hi=lambda a: 1.50 - .03 * bump(a, 180, 40), nu=9, nv=5, disp=lambda a, v, z: -.007 + 0 * a, size=MS)
    NK = [(1.44, 0, 0, .134, .098, .108), (1.485, 0, 0, .108, .080, .092), (1.52, 0, .004, .080, .072, .074), (1.58, 0, .012, .068, .068, .066), (1.625, 0, .018, .067, .072, .066)]
    z = np.linspace(1.44, 1.625, 6)[None].repeat(16, 0); h = ease(z, 1.50, 1.55); q = ease(z, 1.56, 1.62)
    P = K.sect(NK, np.linspace(0, 360, 16, endpoint=False)[:, None], z)
    lowp = z < 1.555
    K.shell('neckmail', P, mm, closed=True, size=MS, core=(0, 0, 1.53), w={'chest': np.where(lowp, 1 - h, 0), 'neck': np.where(lowp, h, 1 - q), 'head': np.where(lowp, 0, q)})
    # gorget
    G = [(1.462, 0, 0, .136, .108, .117), (1.492, 0, .002, .108, .096, .098), (1.532, 0, .008, .090, .094, .084), (1.552, 0, .010, .089, .096, .083)]
    K.tube('chest', G, s, nu=28, nv=4, rims={'v1': ('roll', .0035, e)})


def buckle(K, bone, c, a, b, w, h, r=.0021):
    """A brass frame round a strap, with its tongue. a: across... along the strap; b: the strap's width."""
    a, b = unit(A(a, 'f8')), unit(A(b, 'f8')); br = brass(); n = np.cross(a, b); c = A(c, 'f8')
    if K.s * 0 + np.dot(n, c * [1, 1, 0]) < 0:
        n = -n
    p = [c + a * x * w / 2 + b * y * h / 2 for x, y in ((-.8, -1), (.8, -1), (1, -.7), (1, .7), (.8, 1), (-.8, 1), (-.8, -1))]
    K.rod(bone, p, r, br, 4, up=n)
    K.rod(bone, [c - a * w * .4, c + n * r * 1.2, c + a * w * .52 + n * r], r * .7, br, 4, up=n)


def tassets(K, k):
    s, e, br, le = steel(k), edge(k), brass(), leather(); g = k == 1
    for sd in (-1, 1):
        with K.side(sd):
            ns = 4 if g else 1
            zt, zb = .945, .705 if not g else .745
            nu = 15
            u = np.linspace(-1, 1, nu) if not g else mid([-.5, 0, .5], 11, -1, 1, .07)
            for i in range(ns):
                z1 = zt - (zt - zb) * i / ns + (.014 if i else 0); z0 = zt - (zt - zb) * (i + 1) / ns
                v = np.linspace(0, 1, 9 if not g else 3)
                zz = z1 + (z0 - z1) * v[None]
                T = (zt - zz) / (zt - zb)
                last = ease(T, .50, 1.0) if not g else ease(T, .55, 1.0) * .8
                half = 31 * (1 + .05 * np.sin(T * 3)) * np.sqrt(np.clip(1 - (last * .93) ** 2.4, 0.02, 1)) if not g else 31 * (1 - .25 * T) * (1 - .55 * last ** 1.5)
                a = 131 - 2 * T + u[:, None] * half
                zz = zz - (.018 * (1 - u[:, None] ** 2) * ease(T, .75, 1) if not g else .016 * (1 - np.abs(u[:, None])) * v[None])
                off = .0085 + .010 * T * 0 + .010 * (1 - u[:, None] ** 2) * np.sin(np.clip(T, 0, 1) * 2.6) + .0055 * np.clip(1 - np.abs(u[:, None]) / .13, 0, 1) * (1 if not g else 0)
                if g:
                    off = off + .0045 * ridge(u, [-.5, 0, .5], .07)[:, None] + .003 * v[None]
                P = K.sect(FAULD, a, zz, off)
                r = {'v1': ('roll', .0040, e) if not g or i == ns - 1 else LIP, 'u0': ('roll', .0036, e) if not g else LIP, 'u1': ('roll', .0036, e) if not g else LIP}
                if i == 0:
                    r['v0'] = ('roll', .0034, e)
                Pp, N = K.shell('tasset_*', P, s, rims=r, core=(0, 0, .85))
                if not g:
                    K.shell('tasset_*', (P * [.992, .985, 1])[::2, ::2], glove(), out=-1, core=(0, 0, .85), size=FS)
                if g:
                    K.rivets('tasset_*', Pp, N, [(.07, .3), (.93, .3)], br, .0034)
            for da in (-17, 17):   # hanging straps
                z = A([.968, .945, .925, .900]); c = K.sect(FAULD, 131 + da, z, A([.008, .014, .019, .0185]))
                K.ribbon('tasset_*', c[::-1], unit(np.cross([0, 0, 1], c[0] * [1, 1, 0])) * (-1), .024, .003, le)
                q = K.sect(FAULD, 131 + da, .925, .0235)
                n = unit(q * [1, 1, 0]); buckle(K, 'tasset_*', q, (0, 0, -1), np.cross(n, [0, 0, 1]), .024, .032)
                q = K.sect(FAULD, 131 + da, .905, .0225); K.rivet('tasset_*', q, n, .004, br)


def soft_legs(K, k):
    h = hose(k); mm = mail()
    L = [(.40, -.100, -.006, .050, .046, .056), (.47, -.100, -.004, .050, .050, .052), (.51, -.100, 0, .053, .056, .050), (.56, -.100, .002, .057, .057, .058), (.62, -.100, .008, .068, .076, .068), (.70, -.100, .008, .078, .086, .080), (.80, -.099, .004, .085, .091, .088), (.90, -.095, 0, .086, .090, .092)]
    for sd in (-1, 1):
        with K.side(sd):
            z = A([.42, .465, .495, .525, .56, .62, .70, .79, .90])[None].repeat(14, 0); q = ease(z, .465, .56)
            K.shell('hose', K.sect(L, np.linspace(0, 360, 14, endpoint=False)[:, None], z), h, closed=True, size=.13, core=(-.1, 0, .65), w={'upleg_*': q, 'lowleg_*': 1 - q})
    # mail skirt, its hem in points
    n = 40; a = np.linspace(0, 360, n, endpoint=False)[:, None]; v = np.linspace(0, 1, 6)[None]
    z = .955 - (.955 - (.735 if k == 0 else .70)) * v - .022 * (np.arange(n)[:, None] % 4 == 0) * v ** 4 + .010 * (np.arange(n)[:, None] % 4 == 2) * v ** 4
    SK = [(.96, 0, 0, .172, .140, .130), (.88, 0, 0, .187, .140, .135), (.80, 0, 0, .204, .120, .134), (.66, 0, 0, .211, .108, .136)]
    P = K.sect(SK, a, z, .004 * np.abs(np.sin(np.radians(a * 4.5))) * v + .003 * np.abs(np.sin(np.radians(a * 2.5 + 40))) * v, pw=2.7)
    skirt(K, 'mailskirt', P, mm, closed=True, size=MS, core=(0, 0, .85), rims={'v1': ('lip', .003, .012)})


def leg_weights(P, z0=.93, z1=.72, most=.92):
    x, z = P[..., 0], P[..., 2]
    w = ease(np.abs(x), .004, .085) * ease(z, z0, z1) * most
    return {'hips': 1 - w, 'upleg_L': np.where(x < 0, w, 0), 'upleg_R': np.where(x >= 0, w, 0)}


def skirt(K, bone, P, mat, **k):
    K.shell(bone, P, mat, w=leg_weights(P), **k)


def leg(K, k):
    s, e, br, le = steel(k), edge(k), brass(), leather(); g = k == 1
    for sd in (-1, 1):
        with K.side(sd):
            c = (-.100, 0, .51)
            # cuisse
            hi = lambda a: .815 - .035 * g + .055 * ease(a, 70, 165) - .03 * ease(a, 215, 262)
            fl = [.30, .42, .54] if g else []
            d = lambda a, v, z: .004 + (.0045 * ridge((a - 28) / 236, fl, .016) * ease(v, .12, .4) if g else .004 * np.clip(1 - np.abs(a - 95) / 8, 0, 1)) + .0015 * ease(v, .1, 0)
            P, N = K.tube('upleg_*', THIGH, s, phi=(28, 264), lo=lambda a: .572 - .022 * bump(a, 95, 60), hi=hi, us=mid(fl, 17, d=.016) if g else mid([.284], 19, d=.034), nv=6, disp=d, rims={'v1': ('roll', .0044, e), 'u0': LIP, 'u1': LIP})
            K.rivets('upleg_*', P, N, [(.05, .15), (.05, .8), (.95, .15), (.95, .8)] + ([] if g else [(.30, .93), (.45, .94), (.6, .945), (.75, .945)]), br)
            for z in (.63, .745):    # straps round the back of the thigh
                a = np.linspace(258, 392, 8); q = K.sect(THIGH, a, z, .0065); K.ribbon('upleg_*', q, (0, 0, -1), .021, .003, le)
                n = unit((q[1] - [-.1, 0, z]) * [1, 1, 0]); buckle(K, 'upleg_*', q[1] + n * .0045, unit(q[2] - q[0]), (0, 0, 1), .026, .030)
            # knee
            kr = [(-90, .070), (-55, .074), (-15, .083), (0, .085), (20, .081), (55, .076), (90, .078)]
            box = lambda p, l: ((.007 if g else .0045) * np.clip(1 - np.abs(l) / (9 if g else 14), 0, 1) * bump(p, 0, 42))
            ps = lambda t: [(a, r - t) for a, r in kr]
            vs = mid([.5], 11, d=.055)
            lam = (-86, 74)
            K.cup('upleg_*', c, ps(.0045), .0600, s, (28, 58), lam, nu=3, vs=vs, disp=box, rims={'v0': LIP, 'v1': LIP})
            P, N = K.cup('upleg_*', c, ps(0), .0645, s, (-36, 43), lam, nu=9 if not g else 10, vs=vs, disp=lambda p, l: box(p, l) + .0045 * bump(l, 0, 34) * bump(p, 2, 24) + (.004 * ridge(p, [0], 9) if g else 0), rims={'u0': ('roll', .0034, e), 'u1': ('roll', .0034, e)})
            K.cup('upleg_*', c, ps(.0015), .0630, glove(), (-35, 42), (-84, 72), nu=5, nv=6, out=-1, size=FS)
            K.cup('upleg_*', c, ps(.0045), .0600, s, (-64, -28), lam, nu=3, vs=vs, disp=lambda p, l: box(p, l) + .002 * ease(p, -40, -64), rims={'u0': LIP})
            K.cup('lowleg_*', c, ps(.0090), .0560, s, (-88, 22), lam, nu=6, vs=vs, disp=lambda p, l: .5 * box(p, l) + .003 * ease(p, -50, -88), rims={'u0': LIP})
            wing(K, 'upleg_*', (-.100, 0, .51), 180, 262, .0645, .0700, (.030, .062 if not g else .058), s, e, g)
            for z in (.51,):
                K.rivet('upleg_*', (-.100 + .0615 * math.cos(math.radians(12)), .010, z), (1, .1, 0), .006, br)
            # greave
            lo = lambda a: .072 + .062 * bump((a % 360), 90, 34) - .012 * bump(a % 360, 270, 50)
            ht = lambda a: .462 - .022 * bump(a % 360, 270, 60)
            fg = [.125, .25, .375] if g else [.25]
            shin = lambda a, v, z: .003 + (.0042 if g else .0045) * ridge((a / 360) % 1, fg, .018 if g else .035) * (ease(v, 0, .2) if g else 1)
            gu = mid(fg, 19, 0, 1, .018 if g else .035); gu = gu[gu < .999]
            P, N = K.tube('lowleg_*', SHIN, s, lo=lo, hi=ht, us=gu, nv=9, disp=shin, rims={'v0': ('roll', .0036, e), 'v1': ('roll', .0032, e)})
            for z in (.40, .155):   # hinge plates outside, buckles inside
                q = K.sect(SHIN, 180, z, .0045)
                K.prism('lowleg_*', [(-.011, -.008), (.011, -.008), (.014, 0), (.011, .008), (-.011, .008), (-.014, 0)], q, (0, -1, 0), (0, 0, 1), (-.0016, 0, 0), br, .0012)
                q = K.sect(SHIN, 8, z, .0055); buckle(K, 'lowleg_*', q, (0, 1, 0), (0, 0, 1), .020, .018)
            seam = lambda a0: [K.sect(SHIN, a0, z, .0033) for z in np.linspace(.085, .45, 6)]
            for a0 in (180, 3):
                K.rod('lowleg_*', seam(a0), .0016, e, 3, up=(1, 0, 0), caps=False)
            foot(K, k, s, e, br, le)


def wing(K, bone, c, a0, a1, r0, r1, h, s, e, g, big=1.0):
    """The heart-shaped side wing of a knee or elbow: starts as a neck of half height h[0] at angle a0, opens to h[1] at a1."""
    n = 10
    u = np.linspace(0, 1, n)[:, None]; v = mid([.5], 7, d=.06)[None] * 2 - 1
    hh = (h[0] + (h[1] * big - h[0]) * np.sin(ease(u) * 1.85) / math.sin(1.85)) * np.sqrt(np.clip(1 - np.clip((u - .52) / .50, 0, 1) ** 2.6, .0, 1))
    hh = hh * (1 - .0 * u)
    notch = .16 * (1 - v ** 2) ** 3 * ease(u, .55, 1) if not g else -.05 * (1 - np.abs(v)) * ease(u, .6, 1)
    a = np.radians(a0 + (a1 - a0) * (u - notch))
    r = r0 + (r1 - r0) * u + .004 + .010 * np.sin(u * math.pi) * (1 - .6 * v ** 2) + .010 * u * np.abs(v) ** 1.5 - .0065 * np.clip(1 - np.abs(v) / .22, 0, 1) * ease(u, 0, .4) * (1 if not g else -1)
    if g:
        r = r + .004 * np.clip(1 - np.abs(np.abs(v) - .55) / .14, 0, 1) * ease(u, .05, .4)
    P = np.stack([np.broadcast_to(c[0] + r * np.cos(a), hh.shape[:1] + v.shape[1:]), np.broadcast_to(c[1] + r * np.sin(a), hh.shape[:1] + v.shape[1:]), c[2] + hh * v], -1)
    K.shell(bone, P, s, rims={'v0': ('roll', .0032, e), 'v1': ('roll', .0032, e)}, core=c)
    # its inside, seen from behind
    K.shell(bone, P * 1 + (A(c) - P) * [.03, .03, 0], s, out=-1, core=c)


def foot(K, k, s, e, br, le):
    g = k == 1
    F = [(-.075, .030, .075), (-.02, .040, .118), (.02, .0425, .112), (.05, .0445, .095), (.09, .0475, .076), (.13, .0485, .060), (.17, .0455, .048)] + ([(.20, .035, .037), (.222, .023, .028), (.236, .0008, .013)] if not g else [(.22, .031, .034), (.28, .0135, .019), (.335, .0015, .008)])
    cx = lambda y: -.105 - .055 * (np.asarray(y) + .02) * (1 if g else 1.1)

    def arch(y, u, off):
        q = curve(F, y); t = np.radians(u)
        co, si = np.cos(t), np.sin(t); pw = 2.35; m = (np.abs(co) ** pw + np.abs(si) ** pw) ** (-1 / pw)
        return np.stack([cx(y) + (q[..., 0] + off) * co * m, y, .007 + (q[..., 1] - .007 + off) * si * m], -1)
    end = .236 if not g else .335
    cuts = [(-.016, .050, 'foot_*'), (.040, .080, 'foot_*'), (.070, .108, 'foot_*'), (.098, .136, 'foot_*'), (.124, .166, 'toe_*'), (.154, end, 'toe_*')]
    us = mid([.5], 9, d=.055) * 180
    for i, (y0, y1, b) in enumerate(cuts):
        last = i == len(cuts) - 1
        yy = np.linspace(y0, y1, 3 if not last else 7)[None]
        if last:
            yy = y0 + (y1 - y0) * A([0, .25, .5, .7, .85, .95, 1] if g else [0, .25, .5, .68, .82, .93, 1])[None]
        y, u = np.broadcast_arrays(yy, us[:, None])
        off = .001 + (.0035 * ease(y, y0, y1) if not last else .002) + (.004 if g else .003) * np.clip(1 - np.abs(u - 90) / 11, 0, 1) * (1 - ease(y, end - .03, end))
        y = y + (.007 * np.sin(np.radians(u)) if not last else 0) * ease(y, y0, y1)
        P, N = K.shell(b, arch(y, u, off), s, core=(-.11, (y0 + y1) / 2, .0), rims={} if last else {'v1': LIP})
        if not last:
            K.rivets(b, P, N, [(.12, .6), (.88, .6)], br, .0028)
    # heel, sole
    a = np.linspace(152, 388, 13)[:, None]; z = A([.007, .035, .07, .105])[None]
    HE = [(0, -.105, -.028, .041, .05, .057), (.05, -.105, -.024, .0405, .05, .050), (.11, -.105, -.021, .037, .05, .042)]
    K.shell('foot_*', K.sect(HE, a, z, 0), s, core=(-.105, -.02, .05), rims={'u0': LIP, 'u1': LIP})
    ys = lambda q: [(cx(y) + sg * (curve(F, y)[0] + .003), y) for y, sg in q]
    o1 = ys([(.133, -1), (.05, -1), (.0, -1)]) + [(-.140, -.045), (-.122, -.084), (-.105, -.089), (-.088, -.084), (-.070, -.045)] + ys([(.0, 1), (.05, 1), (.133, 1)])
    t = [(.128, 1), (.17, 1), (.20, 1), (end - .012, 1), (end - .012, -1), (.20, -1), (.17, -1), (.128, -1)]
    K.prism('foot_*', o1, (0, 0, .0045), (1, 0, 0), (0, 1, 0), (0, 0, .0045), le, .002)
    K.prism('toe_*', ys(t), (0, 0, .0045), (1, 0, 0), (0, 1, 0), (0, 0, .0045), le, .002)
    # rowel spur
    ang = np.linspace(178, 362, 9); q = K.sect(HE, ang, .062 + .006 * np.abs(np.cos(np.radians(ang))), .004)
    K.ribbon('foot_*', q, (0, 0, -1), .011, .003, br)
    p = A([[-.105, -.078, .064], [-.105, -.096, .069], [-.105, -.116, .076]])
    K.rod('foot_*', p, [.005, .0038, .0045], br, 6, up=(1, 0, 0))
    r = [(m * math.cos(t), m * math.sin(t)) for i, t in enumerate(np.arange(16) * TAU / 16) for m in [(.017, .0075)[i % 2]]]
    K.prism('foot_*', r, (-.105, -.126, .080), (0, 1, 0), (0, 0, 1), (.0014, 0, 0), e, .001)


def arm(K, k):
    s, e, br, le = steel(k), edge(k), brass(), leather(); g = k == 1
    mm = mail()
    for sd in (-1, 1):
        with K.side(sd):
            c = (-.255, 0, 1.17); big = 1.0 if g else (1.22 if sd == -1 else 1.0)
            # sleeve underneath
            SL = [(1.05, -.268, .008, .036, .037, .038), (1.13, -.257, .001, .037, .037, .040), (1.17, -.255, 0, .037, .037, .041), (1.21, -.249, 0, .037, .038, .040), (1.30, -.234, 0, .043, .045, .047), (1.40, -.214, 0, .047, .053, .053), (1.47, -.190, 0, .050, .058, .058)]
            z = A([1.075, 1.12, 1.15, 1.18, 1.21, 1.27, 1.34, 1.41, 1.47])[None].repeat(12, 0); q = ease(z, 1.125, 1.215); q2 = ease(z, 1.36, 1.50)
            low = z < 1.30
            K.shell('sleeve', K.sect(SL, np.linspace(0, 360, 12, endpoint=False)[:, None], z), mm, closed=True, size=MS, core=(-.24, 0, 1.25), w={'lowarm_*': np.where(low, 1 - q, 0), 'uparm_*': np.where(low, q, 1 - q2), 'chest': np.where(low, 0, q2)})
            # upper cannon
            fu = [.5, .625, .375, .75, .25] if g else []
            gu = mid(fu, 15 if g else 19, 0, 1, .016); gu = gu[gu < .999]
            K.tube('uparm_*', UPARM, s, lo=lambda a: 1.203 + .032 * bump(a % 360, 90, 55), hi=1.375, us=gu, nv=4, disp=lambda a, v, z: .0035 * ridge((a / 360) % 1, fu, .016) * ease(v, .02, .3), rims={'v0': LIP})
            # elbow: bends forward, so the plates wrap the back
            er = [(80, .056), (120, .060), (160, .068), (185, .071), (215, .067), (250, .060), (290, .055)]
            ps = lambda t: [(a, r - t) for a, r in er]
            vs = mid([.5], 9, d=.07); lam = (-86, 80)
            pt = lambda p, l: (.009 if g else .005) * bump(l, 0, 20) * bump(p, 184, 22) + (.004 if g else .003) * np.clip(1 - np.abs(l) / 12, 0, 1)
            K.cup('uparm_*', c, ps(.0048), .0500, s, (112, 152), lam, nu=3, vs=vs, disp=lambda p, l: .5 * pt(p, l) + .001 * ease(p, 130, 112), rims={'u0': LIP})
            P, N = K.cup('uparm_*', c, ps(0), .0545, s, (142, 236), lam, nu=9, vs=vs, disp=pt, rims={'u0': ('roll', .0032, e), 'u1': ('roll', .0032, e)})
            K.cup('uparm_*', c, ps(.0015), .0530, glove(), (143, 235), (-84, 78), nu=5, nv=6, out=-1, size=FS)
            K.cup('uparm_*', c, ps(.0045), .0500, s, (226, 262), lam, nu=3, vs=vs, disp=lambda p, l: .5 * pt(p, l) + .001 * ease(p, 240, 262), rims={'u1': LIP})
            K.cup('lowarm_*', c, ps(.0088), .0460, s, (158, 276), lam, nu=6, vs=vs, disp=lambda p, l: .3 * pt(p, l) + .0015 * ease(p, 250, 276), rims={'u1': LIP})
            wing(K, 'uparm_*', c, 188, 122, .0545, .062, (.026, .054), s, e, g, big)
            K.rivet('uparm_*', (-.255 + .054, -.006, 1.17), (1, 0, 0), .0055, br)
            # lower cannon
            fl = [.5, .62, .38] if g else []
            gu = mid(fl, 17, 0, 1, .016); gu = gu[gu < .999]
            K.tube('lowarm_*', LOWARM, s, lo=.915, hi=lambda a: 1.135 - .036 * bump(a % 360, 90, 62), us=gu, nv=6, disp=lambda a, v, z: .0035 * ridge((a / 360) % 1, fl, .016) * ease(v, .9, .5), rims={'v1': ('roll', .0030, e)})
            for z in (1.075, .985):
                for da in (-7, 7):
                    q = K.sect(LOWARM, 180 + da, z, .0004); K.rivet('lowarm_*', q, unit(q - [-.27, .008, z]), .0032, br)
                q = K.sect(LOWARM, 8, z, .004); buckle(K, 'lowarm_*', q, (0, 1, 0), (0, 0, 1), .018, .016)
            gauntlet(K, k, sd, fist=(k == 0 and sd == 1))


def path_at(P, t):
    """Point and forward direction at fraction t of a polyline P (n,2)."""
    P = A(P, 'f8'); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); L /= L[-1]
    f = lambda q: np.stack([np.interp(q, L, P[:, 0]), np.interp(q, L, P[:, 1])], -1)
    t = np.asarray(t, 'f8'); return f(t), unit(f(np.clip(t + .06, 0, 1)) - f(np.clip(t - .06, 0, 1)))


def gauntlet(K, k, sd, fist):
    s, e, br, gl = steel(k), edge(k), brass(), glove(); g = k == 1; b = 'hand_*'
    # cuff, flaring up the forearm; pointed at the back of the arm on the Gothic one
    CF = [(.872, -.286, .021, .033, .040, .040), (.895, -.285, .020, .0365, .0395, .0385), (.93, -.283, .018, .042, .044, .043), (.99, -.277, .013, .053, .055, .054), (1.03, -.273, .010, .058, .060, .059)]
    top = (lambda a: .972 + .050 * np.clip(1 - np.abs((a % 360) - 180) / 75, 0, 1) ** 1.3) if g else (lambda a: .975 + .020 * bump(a % 360, 180, 70))
    fl = [.5, .42, .58, .34, .66] if g else [.5]
    gu = mid(fl, 15 if g else 19, 0, 1, .014 if g else .03); gu = gu[gu < .999]
    P, N = K.tube(b, CF, s, lo=.884, hi=top, us=gu, nv=5, disp=lambda a, v, z: (.0036 if g else .002) * ridge((a / 360) % 1, fl, .014 if g else .03) * ease(v, 0, .3), rims={'v1': ('roll', .0036, br if g else e), 'v0': LIP})
    K.rivets(b, P, N, [(x, .88) for x in np.linspace(.04, .96, 9)], br, .0028)
    K.tube(b, CF, gl, lo=.900, hi=lambda a: top(a) - .003, nu=12, nv=3, disp=lambda a, v, z: -.0022 + 0 * a, out=-1, size=FS)
    # the hand itself, in its glove
    a = np.linspace(-.018, .092, 6)[None]; t = np.radians(np.linspace(0, 360, 12, endpoint=False))[:, None]
    wb = curve([(-.018, .027), (.02, .031), (.06, .039), (.092, .038)], a)[..., 0]; wc = curve([(-.018, .023), (.03, .0165), (.07, .015), (.092, .011)], a)[..., 0]
    ends = 1
    K.shell(b, hand(a, wb * np.cos(t) * ends, wc * np.sin(t) * ends - .002), gl, closed=True, core=hand(.04, 0, 0), size=FS)
    # fingers: a line in the plane (along the hand, out of its back)
    ang = np.radians(np.linspace(72, -118, 7))
    curl = {}
    for i, (y, L, x) in enumerate(((.0300, 1.0, 0), (.0100, 1.08, 4), (-.0100, 1.02, 9), (-.0290, .84, 15))):
        if fist:
            p = np.stack([GRIP[0] + .0285 * np.cos(ang), GRIP[1] + .0285 * np.sin(ang)], 1); p = np.concatenate([[(.080, .001)], p])
        else:
            p = [(.086, 0.0)]; d = 14 + x * .9
            for l, q in ((.040, 4), (.010, 16), (.024, 16), (.008, 12), (.018, 10)):
                d += q; p.append((p[-1][0] + l * L * math.cos(math.radians(d)), p[-1][1] - l * L * math.sin(math.radians(d))))
        p = A(p); curl[y] = p
        r = np.full(len(p), .0098); r[-1] = .0055; r[-2] = .0092
        sp = y * (1 + .0 * np.arange(len(p))) - (0 if fist else np.arange(len(p)) * (.0006 - .0002 * i))
        K.rod(b, hand(p[:, 0], sp, p[:, 1]), r, gl, 5, up=HB, size=FS)
        if g:   # a row of scales down every finger
            for m, (t0, t1) in enumerate(((.02, .36), (.31, .56), (.51, .74), (.69, .97))):
                q, d = path_at(p, np.linspace(t0, t1, 3)); n = np.stack([-d[:, 1], d[:, 0]], 1)
                th = np.radians(np.linspace(-98, 98, 6))[:, None]; rr = .0125 + .0016 * np.linspace(0, 1, 3)[None] + .0022 * np.clip(1 - np.abs(th) / .5, 0, 1)
                pp = hand(q[None, :, 0] + rr * np.cos(th) * n[None, :, 0], np.interp(np.linspace(t0, t1, 3), np.linspace(0, 1, len(p)), sp)[None] + rr * .88 * np.sin(th), q[None, :, 1] + rr * np.cos(th) * n[None, :, 1])
                K.shell(b, pp, s, core=hand(*A([q[1, 0], y, q[1, 1]])), rims={'v1': ('lip', .0012, .004)})
    # back of the hand: two plates and a knuckle ridge
    knuck = (lambda u: .006 * np.abs(np.cos(u * math.pi * 2)) ** 1.5) if g else (lambda u: 0 * u)
    for a0, a1 in ((-.012, .034), (.026, .088)):
        a = np.linspace(a0, a1, 4)[None]; u = np.linspace(-1, 1, 17 if g and a1 > .05 else 13)[:, None]; th = u * 1.75
        wb = curve([(-.012, .036), (.03, .040), (.088, .0465)], a)[..., 0]; wc = curve([(-.012, .0275), (.03, .024), (.088, .0225)], a)[..., 0]
        lift = (.0035 * ease(a, a1 - .02, a1)) + (knuck(u) * ease(a, .05, .088) if a1 > .05 else 0)
        rd = .0025 * np.clip(1 - np.abs(u) / .1, 0, 1)
        P, N = K.shell(b, hand(a, wb * np.sign(np.sin(th)) * np.abs(np.sin(th)) ** .85, (wc + lift + rd) * np.sign(np.cos(th)) * np.abs(np.cos(th)) ** .7 - .001), s, core=hand(.04, 0, -.01), rims={'v1': LIP if g or a1 < .05 else ('roll', .0022, e)})
        K.rivets(b, P, N, [(.14, .3), (.86, .3)], br, .0026)
    if not g:   # mitten plates over all four fingers
        if fist:
            an = np.radians(np.linspace(88, -92, 12)); p = np.stack([GRIP[0] + .0285 * np.cos(an), GRIP[1] + .0285 * np.sin(an)], 1)
        else:
            p = curl[.0100]
        for t0, t1 in ((.02, .40), (.35, .68), (.63, .97)):
            tt = np.linspace(t0, t1, 4); q, d = path_at(p, tt); n = np.stack([-d[:, 1], d[:, 0]], 1)
            u = np.linspace(-1, 1, 13)[:, None]; th = u * 1.72
            h = .0128 + .0020 * np.linspace(0, 1, 4)[None]; bb = (.0455 - .005 * tt)[None]
            ct = np.sign(np.cos(th)) * np.abs(np.cos(th)) ** .5; st = np.sign(np.sin(th)) * np.abs(np.sin(th)) ** .8
            h = h + .0013 * np.cos(u * math.pi * 4) * (np.abs(u) < .9)
            K.shell(b, hand(q[None, :, 0] + h * ct * n[None, :, 0], bb * st, q[None, :, 1] + h * ct * n[None, :, 1]), s, core=hand(q[1, 0] - n[1, 0] * .01, 0, q[1, 1] - n[1, 1] * .01), rims={'v1': LIP})
    # thumb
    p = A([(.022, .026, -.012), (.040, .044, -.034), (.060, .046, -.0565), (.086, .045, -.0610)]) if fist else A([(.016, .024, -.010), (.040, .040, -.021), (.066, .046, -.030), (.088, .045, -.036)])
    P = hand(p[:, 0], p[:, 1], p[:, 2]); K.rod(b, P, [.013, .0122, .0112, .007], gl, 7, up=HC, size=FS)
    nout = unit(HC * .45 + HB * .8 + HD * -.2) if not fist else unit(HB * .85 - HC * .35 - HD * .3)
    for t0, t1 in ((.10, .48), (.42, .74), (.68, .98)):
        tt = np.linspace(t0, t1, 3); i = tt * 3
        c = np.stack([np.interp(i, range(4), P[:, j]) for j in range(3)], 1); d = unit(np.gradient(c, axis=0)); nn = unit(nout - (d @ nout)[:, None] * d); bb = np.cross(d, nn)
        th = np.linspace(-1.75, 1.75, 7)[:, None, None]; r = (.0152 - .003 * tt + .0016 * np.linspace(0, 1, 3))[None, :, None]
        K.shell(b, c[None] + r * (np.cos(th) * nn[None] + np.sin(th) * bb[None]), s, core=c[1], rims={'v1': ('lip', .0012, .004)})


def pauldron(K, k):
    s, e, br, le = steel(k), edge(k), brass(), leather(); g = k == 1
    for sd in (-1, 1):
        with K.side(sd):
            big = 0 if g else (1 if sd == -1 else .35)
            #      s    x      z      tilt  up    front         back          reach front, back (degrees from the top)
            S = [(0, -.098, 1.440, 82, .083, .088, .092, 84, 84), (.15, -.128, 1.440, 76, .088, .112 + .006 * big, .118, 112 + 10 * big, 114), (.32, -.163, 1.436, 63, .089, .119 + .010 * big, .124, 120 + 13 * big, 120 + 4 * big),
                 (.50, -.196, 1.422, 42, .084, .101 + .006 * big, .108, 112 + 14 * big, 114), (.66, -.214, 1.392, 20, .076, .085, .090, 104, 106), (.82, -.224, 1.352, 9, .068, .073, .077, 100, 102), (1.0, -.236, 1.300, 6, .062, .064, .067, 98, 100)]
            if g:
                S = [(a, b_, c_, d_, e_, f_ * (.97 if .1 < a < .6 else 1), g_ * (.98 if .1 < a < .6 else 1), h_ - (6 if .1 < a < .6 else 0), i_) for a, b_, c_, d_, e_, f_, g_, h_, i_ in S]

            def sheet(s0, s1, us, ns, off=0.0, flare=.004, disp=None, fr=1.0, bk=1.0, ex=0):
                v = np.linspace(0, 1, ns)
                q = curve(S, s0 + (s1 - s0) * v)[None]
                u = np.asarray(us)[:, None]
                al = np.radians(np.where(u > 0, u * q[..., 6] * fr, u * q[..., 7] * bk))
                x, z, th = q[..., 0], q[..., 1], np.radians(q[..., 2])
                o = off + flare * ease(v, .3, 1)[None] + (0 if disp is None else disp(u, v[None]))
                rn, ry = q[..., 3] + o, np.where(u > 0, q[..., 4], q[..., 5]) + o
                c, sn = np.cos(al), np.sin(al)
                c = np.where(c < 0, c * 1.15, c)
                pw = 2.25; m = (np.abs(np.cos(al)) ** pw + np.abs(sn) ** pw) ** (-1 / pw); c, sn = c * m, sn * m
                return np.stack([x - np.cos(th) * rn * c * np.where(c < 0, .45, 1), ry * sn, z + np.sin(th) * np.where(c < 0, 1, 1) * rn * c * np.where((c < 0) & (th < .6), .8 / np.maximum(np.sin(th), .3), 1)], -1)
            fl = [-.62, -.40, -.20, 0, .20, .40, .62] if g else []
            us = mid(fl, 13, -1, 1, .030) if g else np.linspace(-1, 1, 25)
            dg = (lambda u, v: .0055 * ridge(u, fl, .030) * ease(v, .12, .6)) if g else None
            for i, (s0, s1) in enumerate(((.76, .97), (.62, .82), (.46, .68)) if not g else ((.80, .97), (.68, .85), (.56, .74), (.44, .62))):   # lames, lowest first
                P, N = K.shell('pauldron_*', sheet(s0, s1, us[::1] if g else np.linspace(-1, 1, 19), 3, -.002, .005, (lambda u, v: .003 * ridge(u, fl, .030)) if g else None, .94, .94), s, core=(-.2, 0, 1.38),
                               rims={'v1': ('roll', .0030, e) if i == 0 else LIP, 'u0': LIP, 'u1': LIP})
                K.rivets('pauldron_*', P, N, [(.06, .45), (.94, .45)], br)
            P, N = K.shell('pauldron_*', sheet(0, .54, us, 7 if not g else 6, .0025, .004, dg), s, core=(-.17, 0, 1.40),
                           rims={'v0': ('roll', .0040, e), 'v1': ('roll', .0040, br if g else e), 'u0': ('roll', .0042, e), 'u1': ('roll', .0042, e)})
            K.shell('pauldron_*', sheet(0.005, .535, np.linspace(-.99, .99, 11), 4, .0002, .004), glove(), out=-1, core=(-.17, 0, 1.40), size=FS)
            K.rivets('pauldron_*', P, N, [(t, .93) for t in np.linspace(.08, .92, 9)] + [(.45, .07), (.55, .07)], br)
            if not g:   # reinforcing plate (gardbrace), larger on the left, with its upright neck guard
                u = np.linspace(-.42 - .1 * big, .97, 21)
                P, N = K.shell('pauldron_*', sheet(.10, .455, u, 6, .0105, .0045, lambda u, v: .003 * np.sin(np.clip(v, 0, 1) * math.pi) * 1.4, fr=.93), s, core=(-.17, 0, 1.40),
                               rims={'v1': ('roll', .0046, e), 'u0': ('roll', .0042, e), 'u1': ('roll', .0042, e), 'v0': ('roll', .0040, e)})
                q = P[:, 0]; w = np.clip(1 - np.abs(u - .22) / .52, 0, 1) ** .8 * (.030 + .022 * big)     # neck guard stands up from the inner edge
                up = q[:, None] + (unit(A([.05, 0, 1.])) * w[:, None])[:, None] * A([0, .55, 1])[None, :, None] + A([-.006, 0, 0]) * A([0, .3, 1])[None, :, None]
                m = w > .002; m[1:] |= m[:-1].copy(); m[:-1] |= m[1:].copy()
                up = up[m]; K.shell('pauldron_*', up, s, core=(-.4, 0, 1.52), rims={'v1': ('roll', .0040, e)}); K.shell('pauldron_*', up - [.0015, 0, 0], s, core=(.2, 0, 1.52), out=1)
                i, j = 12, 3; n = N[i, j]; p = P[i, j]
                K.lathe('pauldron_*', p, n, [(.0075, 0), (.0070, .003), (.0035, .0042), (.0035, .010), (.0062, .011), (.0062, .015), (.0001, .017)], br, 8)
            else:       # besagew: a fluted disc on a strap before the armpit
                c = A([-.170, .142, 1.345]); n = unit(A([-.35, 1, .02]))
                f = lambda t: 1 + 0 * t
                K.lathe('chest', c, n, [(.044, -.004), (.0465, -.002), (.0465, .0015), (.043, .003), (.030, .007), (.016, .010), (.010, .0105), (.0085, .016), (.0001, .021)], s, 20)
                K.lathe('chest', c, n, [(.0465, .0008), (.0478, .0024), (.0455, .0040), (.0440, .0028)], br, 20)
                K.ribbon('chest', [c + [.004, -.004, .035], c + [.018, -.012, .075], c + [.034, -.040, .115]][::-1], (1, .3, 0), .016, .003, le)


# ---- heads ------------------------------------------------------------------------------------
def armet(K):
    s, e, br = steel(0), edge(0), brass(); b = 'head'
    c = (0, .026, 1.692)
    sk = [(20, .1195), (28, .121), (45, .124), (70, .1275), (95, .130), (125, .131), (150, .127), (180, .1195), (205, .110), (225, .104), (245, .100)]
    comb = lambda p, l: .0105 * np.clip(1 - np.abs(l) / 6.5, 0, 1) ** .8 * ease(p, 28, 60) * ease(p, 232, 190)
    vs = mid([.5], 23, d=.024)
    P, N = K.cup(b, c, sk, .1030, s, (31, 236), (-87, 87), nu=21, vs=vs, sharp=.86, disp=comb, rims={'u1': LIP})
    # reinforce over the brow
    K.cup(b, c, [(a, r + .003) for a, r in sk], .1055, s, (23, 62), (-76, 76), nu=6, vs=mid([.5], 19, d=.03), sharp=.86, disp=lambda p, l: comb(p, l) * .8, rims={'u0': ('roll', .0036, e), 'u1': LIP})
    # cheek pieces, chin and collar
    CH = [(1.512, 0, .010, .110, .120, .108), (1.530, 0, .012, .090, .110, .092), (1.550, 0, .012, .0735, .097, .077), (1.572, 0, .017, .0755, .108, .079), (1.592, 0, .022, .084, .121, .088), (1.625, 0, .026, .0935, .126, .100), (1.665, 0, .027, .0985, .118, .108), (1.695, 0, .027, .1005, .108, .112)]
    K.tube(b, CH, s, us=np.linspace(0, 1, 33)[:-1], vs=[0, .09, .19, .31, .45, .62, .82, 1], disp=lambda a, v, z: .004 * np.clip(1 - np.abs(a - 90) / 12, 0, 1), rims={'v0': ('roll', .0046, br)})
    for a in np.arange(0, 360, 24) + 12:
        q = K.sect(CH, a, 1.530, .0005); K.rivet(b, q, unit((q - [0, .012, 1.50]) * [1, 1, .8]), .0034, br)
    # the dark inside, behind the sight
    K.cup(b, c, [(-10, .110), (40, .112), (60, .118)], .092, dark(), (0, 48), (-80, 80), nu=4, nv=9, sharp=.86)
    # visor: a smooth prow, its upper edge standing proud of the brow so that he looks out between them
    vp = [(-60, .118), (-46, .127), (-32, .138), (-20, .152), (-10, .1650), (-4, .1690), (3, .1615), (10, .1500), (16, .1440)]
    prow = lambda p, l: .0045 * np.clip(1 - np.abs(l) / 9, 0, 1) * bump(p, -10, 22)
    P, N = K.cup(b, c, vp, .1080, s, (-60, 15.5), (-86, 86), us=[0, .10, .22, .34, .45, .53, .60, .66, .73, .82, .91, 1], vs=mid([.5], 23, d=.03), sharp=1.12, disp=prow, rims={'u0': ('roll', .0034, e), 'u1': ('roll', .0038, e)})
    for sx in (-1, 1):   # pivots
        K.lathe(b, (sx * .1030, .026, 1.692), (sx, 0, 0), [(.017, -.004), (.0175, .004), (.0165, .0065), (.0085, .0075), (.0078, .0115), (.0045, .0135), (.0001, .014)], s, 14)
        K.lathe(b, (sx * .1030, .026, 1.692), (sx, 0, 0), [(.0174, .003), (.0186, .0045), (.0165, .0068), (.0150, .0066)], br, 14)
    K.lathe(b, (.066, .1230, 1.672), unit(A([.75, 1, .1])), [(.0042, -.012), (.0036, .010), (.0062, .011), (.0065, .015), (.0001, .017)], br, 8)     # lifting peg
    # rondel on its stem behind the neck
    n = unit(A([0, -1, -.12])); p = A([0, -.074, 1.606])
    K.lathe(b, p, n, [(.0045, -.01), (.0040, .026), (.026, .028), (.0275, .0295), (.0265, .0315), (.018, .034), (.006, .0365), (.0055, .040), (.0001, .042)], s, 18)
    # chin strap round the collar
    a = np.linspace(-28, 208, 17); K.ribbon(b, K.sect(CH, a, 1.557 - .004 * np.sin(np.radians(a)), .0045 + .004 * bump(a, 90, 12)), (0, 0, -1), .015, .0028, leather())
    q = K.sect(CH, 152, 1.555, .009); buckle(K, b, q, unit(A([-.5, -.8, 0])), (0, 0, 1), .022, .021)
    # plume holder
    K.lathe(b, (0, -.030, 1.8165), unit(A([0, -.25, 1])), [(.0125, -.004), (.011, .004), (.0065, .009), (.0070, .024), (.0085, .026), (.0060, .028)], br, 10)


def plume(K):
    """Ostrich feathers, red and white: a quill, and barbs that fan out, droop and curl at the tips."""
    r = np.random.default_rng(7); base = A([0, -.036, 1.837])
    #        way it leaves (x, y, z), length, droop, colour
    FE = [((.03, -.22, 1), .36, 1.7, 1), ((-.26, -.40, .95), .33, 1.9, 0), ((.28, -.42, .92), .32, 1.9, 0), ((-.04, -.80, .80), .36, 1.55, 1)]
    for fi, (d, L, dr, col) in enumerate(FE):
        m = ostrich(col); d = unit(A(d)); n = 12; t = np.linspace(0, 1, n)
        p = [base + d * .004]; v = d.copy()
        for i in range(1, n):
            v = unit(v + A([d[0] * .25, -.075, -.150]) * dr * (i / n) ** 1.3); p.append(p[-1] + v * L / (n - 1))
        p = A(p); T = unit(np.gradient(p, axis=0)); X = unit(np.cross(T, unit(A([d[0], -.02, 1.2])) if d[1] < -.6 else [d[0] * 1.5, 1, .1])); X = X * np.cumprod(np.r_[np.sign(X[0, 0] + 1e-9), np.sign((X[1:] * X[:-1]).sum(1))])[:, None]
        U = np.cross(X, T); U = U * np.cumprod(np.r_[np.sign(U[2] @ [0, .5, 1.] + 1e-9), np.sign((U[1:] * U[:-1]).sum(1))])[:, None]     # U: the upper, outer side of the feather
        w = .062 * np.sin(np.clip(t * .86 + .14, 0, 1) * math.pi) ** .55
        vtx = lambda x: .858 + .134 * np.abs(x)                                     # where the barbs are on the picture
        dome = lambda x, ww: -U * (np.abs(x) ** 2.2 * ww[:, None] * .55) - A([0, 0, 1.]) * (np.abs(x) ** 2.6 * ww[:, None] * .22)
        ru = r.random(); ul = ru + t * L / .20
        for flip in (1, -1):    # the vane: domed, its edges hanging
            if flip < 0:
                q = Pv - Nv * .0011; K.shell('plume', q, m, out=-1, core=p[n // 2] - U[n // 2] * .06, uvs=uvv); break
            xs = A([-1, -.62, 0, .62, 1]); ww = [w * (1 + .10 * np.sin(np.arange(n) * 2.1 + k * 2)) for k in range(5)]
            q = np.stack([p + X * (x * wk[:, None] * .80) + dome(x * .8, wk) + T * (abs(x) * .018) for x, wk in zip(xs, ww)], 0)
            uvv = np.stack([np.broadcast_to(ul, (5, n)), np.broadcast_to(vtx(xs)[:, None], (5, n))], -1)
            Pv, Nv = K.shell('plume', q, m, core=p[n // 2] - U[n // 2] * .06, uvs=uvv)
        f = lambda tt, a: A([np.interp(tt, t, a[:, j]) for j in range(3)])
        nb = 42
        for i in range(nb):     # loose barbs along the edge, by turns showing their upper and their lower side
            for sg in (-1, 1):
                tt = float(np.clip(.02 + .98 * (i + r.uniform(-.45, .45)) / nb, .02, .995))
                P0, Ti, Xi, Ui, wi = f(tt, p), unit(f(tt, T)), unit(f(tt, X)), unit(f(tt, U)), np.interp(tt, t, w)
                ln = wi * r.uniform(.16, .46); th = .35 + .9 * tt ** 6; dn = unit(Xi * sg * math.cos(th) + Ti * math.sin(th) * 1.0)
                E1, E0 = f(tt, Pv[4 if sg > 0 else 0]), f(tt, Pv[3 if sg > 0 else 1]); go = unit(E1 - E0); e0 = E1 - go * .0015; e1 = e0 + unit(go + dn * .5) * ln * .62 + Ti * .003; e2 = e1 + dn * ln * .30 - Ui * ln * .45 - A([0, 0, ln * .45]) + Ti * r.uniform(-.006, .006)
                wd = A([.0052, .0036]) * r.uniform(.8, 1.3)
                v = [e0 - Ti * wd[0], e0 + Ti * wd[0], e1 - Ti * wd[1], e1 + Ti * wd[1], e2]; fc = [(0, 1, 3, 2), (2, 3, 4)]
                a = np.cross(v[1] - v[0], v[2] - v[0]) @ Ui
                if (a < 0) == (r.random() < .56):
                    fc = [q_[::-1] for q_ in fc]
                u0 = r.random(); K.add('plume', v, fc, A([(u0, .94), (u0 + .05, .94), (u0 + .005, .97), (u0 + .045, .97), (u0 + .025, .985)]), m)


def sallet(K):
    s, e, br = steel(1), edge(1), brass(); b = 'head'
    n = 56; a = np.linspace(0, 360, n, endpoint=False)
    c = A([0, .012])
    R = curve([(0, .104), (40, .112), (90, .131), (140, .112), (180, .104), (225, .118), (270, .136), (315, .118), (360, .104)], a)[:, 0]
    back = bump(np.abs(a - 270), 0, 30) + .30 * bump(np.abs(a - 270), 0, 62)
    back = back / back.max(); front = bump(np.abs(a - 90), 0, 58)
    rim = 1.640 + .056 * front - .062 * back                                       # brow high, tail low
    sv = A([0, .05, .13, .23, .34, .46, .58, .70, .80, .885, .95, 1.0])
    ztop = 1.848
    co, si = np.cos(np.radians(a))[:, None], np.sin(np.radians(a))[:, None]
    q = sv[None]
    prof = np.where(q < .30, 1 + .03 * (1 - q / .30), np.sqrt(np.clip(1 - np.clip((q - .30) / .70, 0, 1) ** 2.25, 0, 1)))
    r = R[:, None] * prof + .088 * back[:, None] * np.clip(1 - q / .62, 0, 1) ** 2.0
    z = rim[:, None] + (ztop - rim[:, None]) * np.where(q < .30, q, q)
    P = np.stack([c[0] + r * co, c[1] + r * si, z], -1)
    keel = np.maximum(np.clip(1 - np.abs(P[..., 0]) / .013, 0, 1) * ease(q, .02, .30), ease(q, .84, .97))
    radial = np.stack(np.broadcast_arrays(co * 0, si * (1 - ease(q, .5, .95)), .25 + ease(q, .3, .9)), -1)
    P = P + radial * (keel * .0062)[..., None]
    lob = .0032 * np.clip(1 - np.abs(((a[:, None] - 270) + 11) % 22 - 11) / 4.5, 0, 1) * ease(q, .72, .45) * ease(q, 0, .12) * (np.abs(a[:, None] - 270) < 62)     # flutes run out into the tail
    P[..., :2] += lob[..., None] * np.concatenate([co, si], 1)[:, None]
    K.shell(b, P, s, closed=True, core=(0, 0, 1.70), rims={'v0': ('roll', .0040, e)})
    i = [j for j, x in enumerate(a) if 196 <= x <= 344]; L = P[i][:, [0, 2, 4, 5]] * 1; L[..., :2] = (L[..., :2] - c) * .965 + c     # the leather inside its tail
    K.shell(b, L, glove(), out=-1, core=(0, 0, 1.75), size=FS)
    for i in range(0, n, 3):
        j = 2; nn = unit(A([co[i, 0], si[i, 0], .12])); K.rivet(b, P[i, j], nn, .0036, br)
    hc = (0, .018, 1.700)
    K.cup(b, hc, [(-20, .110), (60, .110)], .092, dark(), (-30, 45), (-82, 82), nu=6, nv=9)
    # visor in two bands with the sight between, joined at the sides
    vr = [(-8, .1500), (3, .1475), (12, .1440), (22, .1440), (34, .1462), (48, .1440)]
    vv = mid([.5], 19, d=.03); vk = lambda p, l: .0058 * np.clip(1 - np.abs(l) / 6, 0, 1)
    K.cup(b, hc, vr, .1125, s, (11.5, 34), (-84, 84), nu=5, vs=vv, sharp=.97, disp=lambda p, l: vk(p, l) + .0045 * ease(p, 15, 11.5), rims={'u1': LIP, 'u0': ('lip', .0024, .012)})
    P, N = K.cup(b, hc, vr, .1125, s, (-9, 7.2), (-84, 84), nu=5, vs=vv, sharp=.97, disp=lambda p, l: vk(p, l) + .0075 * ease(p, 3, 7.2), rims={'u0': ('roll', .0036, e), 'u1': ('lip', .0024, .020)})
    for l in ((-84, -62), (62, 84)):
        K.cup(b, hc, vr, .1125, s, (6, 13), l, nu=2, nv=4, sharp=.97, disp=lambda p, l: .004 + 0 * p)
    for sx in (-1, 1):
        K.lathe(b, (sx * .1075, .018, 1.700), (sx, 0, 0), [(.0165, -.004), (.0170, .0055), (.0150, .0085), (.0075, .0095), (.0068, .0125), (.0001, .0145)], br, 14)
    # bevor: chin and throat, pointed breast plate below; goes with the neck a little, so it hangs on the chest
    BV = [(1.440, 0, .004, .118, .176, .10), (1.475, 0, .006, .108, .150, .10), (1.515, 0, .010, .090, .114, .10), (1.550, 0, .014, .089, .110, .10), (1.578, 0, .017, .094, .124, .10), (1.605, 0, .019, .101, .140, .10), (1.645, 0, .020, .104, .139, .10), (1.690, 0, .020, .103, .128, .10)]
    kb = lambda a, v, z: .010 * np.clip(1 - np.abs(a - 90) / 9, 0, 1)
    fb = [.5]
    lowe = lambda a: 1.470 - .055 * np.clip(1 - np.abs(a - 90) / 52, 0, 1)
    P, N = K.tube('neck', BV, s, phi=(-12, 192), lo=1.560, hi=lambda a: 1.684 - .048 * ease(np.abs(a - 90), 45, 100), us=mid(fb, 21, d=.04), nv=6, disp=lambda a, v, z: kb(a, v, z) + .001, rims={'v1': ('roll', .0040, e), 'v0': LIP, 'u0': LIP, 'u1': LIP})
    K.rivets('neck', P, N, [(.12, .12), (.88, .12), (.3, .12), (.7, .12)], br)
    K.tube('neck', BV, s, phi=(-12, 192), lo=1.522, hi=1.575, us=mid(fb, 19, d=.04), nv=3, disp=lambda a, v, z: kb(a, v, z) - .0028 + .002 * (1 - v), rims={'v0': LIP})
    P, N = K.tube('chest', BV, s, phi=(-12, 192), lo=lambda a: lowe(a) + .028, hi=1.548, us=mid([.5, .40, .60, .30, .70], 15, d=.016), nv=6, disp=lambda a, v, z: kb(a, v, z) * .9 - .0045 + .004 * ridge((a + 12) / 204, [.4, .6, .3, .7], .016) * ease(v, .95, .5) + .0075 * ease(v, .5, 0),
                  rims={'v0': ('roll', .0036, br)})


# ---- arms at their side -------------------------------------------------------------------------
def sword(K, k):
    s, e, br, le = steel(k), edge(k), brass(), glove(); g = k == 1; b = 'scabbard'
    o = A(BONES['scabbard']['at']) - [0, 0, .0]; d = unit(A([-.015, -.52, -.80])); L = .80 if not g else .90     # d: towards the point
    w = unit(np.cross([1, 0, 0], d)); n = np.cross(d, w)                                                          # w: the blade's width, n: its flat
    m = o - d * .055                                                                                                # the scabbard's mouth
    sh = A([(0, .0255, .0098), (.02, .0255, .0098), (L * .5, .0215, .0085), (L * .88, .0165, .0072), (L * .97, .010, .0055), (L, .003, .003)])
    t = np.arange(8) * TAU / 8 + TAU / 16
    sec = lambda q, x: m + d * q[0] + (np.cos(t)[:, None] * w * (q[1] + x) + np.sin(t)[:, None] * n * (q[2] + x))
    P = np.stack([sec(q, 0) for q in sh], 1); K.shell(b, P, le, closed=True, core=m + d * L * .5, size=FS)
    for z0, z1 in ((-.002, .055), (.150, .185), (L * .86, L)):    # locket, band, chape
        zz = np.linspace(z0, z1, 3 if z1 < L * .8 else 5); q = np.concatenate([zz[:, None], curve(sh, np.clip(zz, 0, L))], 1)
        P = np.stack([sec(x, .0018) for x in q], 1); K.shell(b, P, br if g else s, closed=True, core=m + d * (z0 + z1) / 2, rims={'v0': ('lip', .0015, .002), **({'v1': ('lip', .0015, .002)} if z1 < L * .8 else {})})
    K.lathe(b, m + d * (L - .004), d, [(.0045, 0), (.0062, .005), (.0045, .011), (.0001, .013)], br if g else s, 8)
    # hilt
    gl = .105 if not g else .195
    q = m - d * .006
    c = [q + w * x * .108 + d * (.020 * abs(x) ** 2.2) for x in (-1, -.72, -.4, -.12, .12, .4, .72, 1)] if not g else [q + w * x * .118 + d * .010 * math.sin(x * 3.0) + n * .0 for x in (-1, -.72, -.4, -.12, .12, .4, .72, 1)]
    K.rod(b, c, [.0075, .0056, .0056, .0075, .0075, .0056, .0056, .0075], s, 6, up=n, flat=1.05)
    for x in (0, -1):
        K.lathe(b, c[x], (c[x] - c[1 if x == 0 else -2]), [(.0072, -.003), (.0092, .002), (.0078, .008), (.0001, .011)], e, 7)
    h0 = q - d * .007
    tw = [(.0122 + .0014 * math.sin(i / 14 * math.pi) - (.003 * i / 14 if g else 0) + (.0011 if i % 2 else -.0004), i / 14 * gl) for i in range(15)]
    K.lathe(b, h0, -d, tw, leather(), 8, squash=(1, .8), twist=.35, size=FS)
    for z in (0, gl * .5, gl) if g else (0, gl):
        K.lathe(b, h0 - d * (z - .003), -d, [(.0120, 0), (.0150, .001), (.0150, .005), (.0120, .006)], br, 9, squash=(1, .85))
    pc = h0 - d * (gl + .0275)
    if not g:    # wheel pommel
        for sg in (1, -1):
            K.lathe(b, pc, n * sg, [(.0262, 0), (.0262, .0050), (.0235, .0082), (.0150, .0090), (.0140, .0125), (.0110, .0135), (.0001, .0138)], s, 16)
            K.lathe(b, pc, n * sg, [(.0112, .0132), (.0085, .0150), (.0001, .0155)], br, 10)
    else:        # scent-stopper pommel, faceted
        K.lathe(b, pc + d * .026, -d, [(.0095, 0), (.0110, .004), (.0165, .030), (.0205, .046), (.0175, .056), (.0080, .062), (.0060, .066), (.0001, .068)], br, 10)
    # belt low on the hips, and the slings
    a = np.linspace(0, 360, 33); BZ = lambda a: 1.020 - .028 * np.cos(np.radians(a)) * -1 + .012 * np.sin(np.radians(a))
    soft = .0085 if not g else .0215
    P = K.sect(FAULD, a, BZ(a), soft + (0 if not g else .004 * np.sin(np.radians(a * 2)) ** 2)); P[-1] = P[0]
    tn = np.gradient(P, axis=0); wd = unit(np.cross(unit(P * [1, 1, 0]), tn)); K.ribbon('hips', P, wd * (-1 if (wd[:, 2].mean() > 0) else 1), .029, .0036, leather())
    q = K.sect(FAULD, 104, BZ(104), soft + .006); buckle(K, 'hips', q, (1, 0, 0), (0, 0, 1), .034, .042, .0028)
    for x in np.concatenate([np.arange(20, 92, 14), np.arange(118, 356, 17)]):
        z = BZ(x); q = K.sect(FAULD, x, z, soft + .0035); K.rivet('hips', q, unit(q * [1, 1, 0]), .0075, br, .45, 8)
    for ah, dz in ((158, .03), (196, .165)):
        z = BZ(ah); p = K.sect(FAULD, ah, z, soft + .004); r = m + d * dz + n * (.011 if n[0] < 0 else -.011)
        mdl = (p + r) / 2 + A([-.004, 0, -.004]); K.ribbon(b, [p, mdl, r], unit(A([.0, 1, -.35])), .018, .003, leather())


def halberd(K):
    """On the bone `prop`, upright through the right fist: BUTT metres from its foot to the fist, 2.2 m in all. The blade faces forward."""
    s, e, br, wd = steel(0), edge(0), brass(), ash(); b = 'prop'
    c = A(BONES['prop']['at']); f = c - [0, 0, BUTT]; Z = A([0, 0, 1.])
    at = lambda z: f + Z * z
    K.lathe(b, at(0), Z, [(.0001, .000), (.0050, .002), (.0100, .030), (.0150, .060), (.0162, .062), (.0162, .085), (.0150, .086)], s, 8)
    K.lathe(b, at(.080), Z, [(.0150, 0), (.0156, .35), (.0160, .9), (.0156, 1.3), (.0148, 1.62)], wd, 8, size=1.0, squash=(1, 1.0))
    z0 = 1.66
    for sx in (-1, 1):       # langets
        K.prism(b, [(-.0085, -.42), (0, -.440), (.0085, -.42), (.0095, .02), (-.0095, .02)], at(z0) + [sx * .0158, 0, 0], (0, 1, 0), Z, (.0018 * (1), 0, 0), s, .0015)
        for z in (-.39, -.27, -.15, -.04):
            K.rivet(b, at(z0 + z) + [sx * .0176, 0, 0], (sx, 0, 0), .0048, e, .7)
    K.lathe(b, at(z0 - .012), Z, [(.0165, 0), (.0195, .002), (.0195, .010), (.0175, .013), (.0168, .085), (.0190, .089), (.0190, .097), (.0140, .104)], s, 8, twist=0)
    # axe: concave back into the socket, straight slanting edge; two bevels
    axe = [(.012, .020), (.030, .012), (.052, -.004), (.078, -.030), (.100, -.048), (.118, -.040), (.134, .030), (.139, .100), (.132, .165), (.112, .160), (.080, .128), (.050, .108), (.030, .100), (.012, .094)]
    solid2(K, b, axe[::-1][::-1], at(z0), (0, 1, 0), Z, .0050, s, e, edge_idx=(4, 9))
    beak = [(-.012, .092), (-.030, .092), (-.060, .086), (-.092, .060), (-.116, .022), (-.082, .040), (-.055, .038), (-.030, .022), (-.012, .022)]
    solid2(K, b, beak, at(z0), (0, 1, 0), Z, .0055, s, e, edge_idx=(3, 5))
    # spike, square in section, waisted at the foot
    L = 2.2 - z0 - .095
    K.lathe(b, at(z0 + .095), Z, [(.0125, 0), (.0105, .012), (.0135, .040), (.0112, .15), (.0070, L - .05), (.0001, L)], s, 4)


def solid2(K, b, poly, o, a, up, th, mat, emat, edge_idx):
    """A forged blade: thick along its middle, running out to a thin rim. poly runs round; first and last points sit in the socket."""
    o, a, up = A(o), A(a, 'f8'), A(up, 'f8'); p = A(poly, 'f8'); n = len(p)
    area = .5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
    if area < 0:
        p = p[::-1]
    nxt, prv = np.roll(p, -1, 0), np.roll(p, 1, 0); t = unit(nxt - prv); inn = np.stack([-t[:, 1], t[:, 0]], 1)
    ed = np.abs(p[:, 0]) > np.abs(p[:, 0]).max() * .80
    ins = p + inn * np.where(ed, .020, .006)[:, None]
    root = np.abs(p[:, 0]) < .0125; ins[root] = p[root]
    nn = np.cross(a, up); w3 = lambda q, z: o + q[:, :1] * a + q[:, 1:] * up + nn * np.asarray(z)[..., None]
    hz = np.where(ed, th * .55, th * .75); hz = np.where(root, th * 1.3, hz)
    uv = lambda q: q / .5
    import mathutils
    for sg in (1, -1):
        v = np.concatenate([w3(p, sg * np.where(root, th * 1.3, .0009)), w3(ins, sg * hz)])
        bev = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n) if not (root[i] and root[(i + 1) % n])]
        tri = mathutils.geometry.tessellate_polygon([[mathutils.Vector((x, y, 0)) for x, y in ins]])
        fix = []
        for x, y, z in tri:
            q = ins[[x, y, z]]; ar = np.cross(np.append(q[1] - q[0], 0), np.append(q[2] - q[0], 0))[2]
            fix.append((n + x, n + y, n + z) if ar > 0 else (n + z, n + y, n + x))
        if sg < 0:
            bev = [q[::-1] for q in bev]; fix = [q[::-1] for q in fix]
        u = np.concatenate([uv(p), uv(ins)])
        K.add(b, v, bev, u, emat, flat=False); K.add(b, v, fix, u, mat, flat=True)
    v = np.concatenate([w3(p, .0009 * np.ones(n)), w3(p, -.0009 * np.ones(n))])
    K.add(b, v, [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n) if not (root[i] and root[(i + 1) % n])], np.concatenate([uv(p), uv(p)]), emat)


def coat(K):
    """The livery coat: a front and a back, open at the sides, belted; the skirts hang in folds."""
    lv, ln = livery(), lining()
    TB = [(.70, 0, 0, .232, .178, .172), (.88, 0, 0, .216, .178, .170), (.98, 0, 0, .202, .170, .160), (1.06, 0, 0, .181, .155, .139), (1.115, 0, 0, .162, .140, .122), (1.17, 0, 0, .163, .149, .123), (1.24, 0, 0, .180, .168, .134), (1.34, 0, 0, .184, .172, .140), (1.40, 0, 0, .180, .163, .143), (1.45, 0, 0, .165, .140, .139), (1.487, 0, 0, .142, .112, .126), (1.51, 0, 0, .118, .094, .110)]
    zv = np.concatenate([np.linspace(1.488, 1.17, 9), [1.135, 1.105, 1.07, 1.02], np.linspace(.96, .735, 6)])
    n = 29; u = np.linspace(-1, 1, n)[:, None]; r = np.random.default_rng(3)
    for face, c0 in ((1, 90), (-1, 270)):
        z = zv[None].repeat(n, 0).copy()
        half = curve([(.70, 74), (.90, 72), (1.10, 66), (1.25, 62), (1.36, 55), (1.44, 48), (1.488, 50)], z)[..., 0]
        z[:, 0] -= .030 * bump(u[:, 0], 0, .45) * (1 if face > 0 else .4)       # neckline dips
        dn = ease(z, 1.10, .74)
        ph = r.uniform(0, TAU, 5)
        fold = (.013 * np.sin(u * 13.5 + ph[0] + .5 * np.sin(u * 4 + ph[1])) + .006 * np.sin(u * 25 + ph[2])) * dn + (.0022 * np.sin(u * 27 + ph[3]) + .0015 * np.sin(u * 41 + ph[4])) * bump(z, 1.115, .055)
        blouse = .008 * bump(z, 1.165, .022) + .006 * bump(z, 1.075, .02)
        z = z + (.006 * np.sin(u * 7 + ph[2]) * ease(z, .82, .735))
        P = K.sect(TB, c0 - u * half * face, z, fold + blouse)
        P[..., 1] += face * .012 * ease(z, .95, .735)
        zz = P[..., 2]
        chest = ease(zz, 1.20, 1.34); hips = ease(zz, 1.13, 1.05)
        lw = leg_weights(P, .98, .74, .90)
        up = zz > 1.13; low = zz < 1.05
        w = {'chest': np.where(up, chest, 0), 'spine': np.where(up, 1 - chest, np.where(low, 0, 1 - hips)), 'hips': np.where(up, 0, np.where(low, lw['hips'], hips)), 'upleg_L': np.where(low, lw['upleg_L'], 0), 'upleg_R': np.where(low, lw['upleg_R'], 0)}
        V = (zz - .735) / (1.488 - .735)
        uv = np.stack([np.broadcast_to((u + 1) / 2, zz.shape), .003 + V * .845], -1)
        K.shell('coat', P, lv, uvs=uv, w=w, core=(0, 0, 1.1), rims={'v1': ('lip', .0035, .02), 'u0': ('lip', .0035, .02), 'u1': ('lip', .0035, .02), 'v0': ('lip', .003, .008)})
        q = [10, 13, 15, 17, 18]; st = slice(None)
        K.shell('coat', (P * [.965, .955, 1])[:, q], ln, size=FS, out=-1, w={a: b[:, q] for a, b in w.items()}, core=(0, 0, 1.0))
    a = np.linspace(0, 360, 33); P = K.sect(TB, a, 1.112 + 0 * a, .0095); P[-1] = P[0]     # waist belt
    K.ribbon('spine', P, (0, 0, -1), .026, .0034, leather())
    q = K.sect(TB, 84, 1.112, .016); buckle(K, 'spine', q, (1, 0, 0), (0, 0, 1), .032, .036, .0026)


def build_knight(k, log=False):
    K = Knight(f'knight{k}', 11 + k)
    torso(K, k); k or tassets(K, k); soft_legs(K, k); leg(K, k); arm(K, k); pauldron(K, k)
    if k == 0:
        sword(K, k); armet(K); plume(K); halberd(K)
    else:
        sallet(K)
        ang = lambda v: np.degrees(np.arctan2(v[:, 1], v[:, 0])) % 360

        def under(v):   # what the coat always covers
            a, z = ang(v), v[:, 2]; a = np.where(a > 180, a - 180, a)
            return (np.abs(a - 90) < np.where(z > 1.36, 40, 50)) & (z < 1.455) & (z > .80) & (np.hypot(v[:, 0], v[:, 1]) < np.where(z < 1.09, .215, .185))
        K.drop(['chest', 'spine', 'hips'], under)
        coat(K); sword(K, k)
    return prune(K.finish(), BONES, POSES[k], ART + f'seen{k}.npz', log)
