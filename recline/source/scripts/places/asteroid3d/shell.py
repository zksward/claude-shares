"""The asteroid itself: the ground, its underside, boulders, the ring of stones with its fire, and the glowing crystals in their hollow."""
import importlib.util
import math
import os

import place
import m3
import numpy as np
from mathutils import Vector
from m3 import kit
from scipy.spatial import Delaunay

import ground
from camp_kit import Bag, noise, rock
from ground import RX, RY, height

FIRE = dict(p=[0, 2.6, .10], w=.85, h=.80)
BOX = dict(lo=[-60, -60, -60], hi=[60, 60, 60], glass=0)     # far off: what shines here mirrors the sky
WHOLE = ('shell_under', 'shell_boulders', 'shell_stones')      # fine enough already
CELLS = ((-12, -9), (12, 12))                                # split here, so that what is behind the reader is not drawn
CM = {'shell_ground': 3.6}
SPACE = True                                                 # lit by an open sky, not through windows
PANES, WINDOWS = [], []
KEEP = [(0, 1.2, 5.6), (-7.5, 3.6, 4.4), (8.8, -4, 4.2), (.6, 20, 2.6), (-1.5, -19, 3), (6.6, 8.4, 2.6), (4.5, -1, 3), (-4, 4.5, 3), (1, -2.4, 2.4)]   # no boulders here

ART = '/home/user/space/art'


def regolith(): return m3.tile('regolith', f'{ART}/regolith', 3.2, tint=(.40, .385, .37), sat=1.0, bump=1.25)                    # dust and pebbles
def bare(): return m3.tile('rock', 'worn_rock_natural_01', 2.6, tint=(.36, .345, .33), sat=.3, rough=.1, bump=1.2, vary=.3)      # boulders and the bare underside
def crystal(name, tint, emit): return m3.solid('crystal_' + name, tint, .12, emit=emit)


def field():
    """Corners for the ground: dense round the camp and the seats, looser towards the horizon."""
    r = np.random.default_rng(7)
    p = r.uniform((-RX, -RY), (RX, RY), (600000, 2))
    e = np.hypot(p[:, 0] / RX, p[:, 1] / RY)
    p = p[e < .985]
    near = np.min([np.hypot(p[:, 0] - x, p[:, 1] - y) - q * .8 for x, y, q in KEEP + [(-13.5, -7.5, 5)]], 0)
    want = np.clip(.16 + .035 * np.clip(near, 0, None), .16, .42)
    cell = {}
    keep = []
    for (x, y), s in zip(p.tolist(), want.tolist()):           # Poisson discs of changing size
        i, j = int(x // .42), int(y // .42)
        if any((x - a) ** 2 + (y - b) ** 2 < s * s for u in (-1, 0, 1) for v in (-1, 0, 1) for a, b in cell.get((i + u, j + v), ())):
            continue
        cell.setdefault((i, j), []).append((x, y)); keep.append((x, y))
    return np.array(keep)


def land():
    p = field()
    n = 220
    t = np.arange(n) * 2 * np.pi / n
    rim = np.stack([np.cos(t) * RX, np.sin(t) * RY], 1)
    q = np.vstack([p, rim])
    f = Delaunay(q).simplices
    a, b = q[f[:, 1]] - q[f[:, 0]], q[f[:, 2]] - q[f[:, 0]]
    up = a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]
    z = height(q[:, 0], q[:, 1])
    o = kit.mesh('shell_ground', np.c_[q, z].tolist(), np.where(up[:, None] > 0, f, f[:, ::-1]).tolist(), regolith(), True)
    o['top'] = 4.0
    # Below the rim: the rest of the lump, seen only from the edge.
    m = 14
    v = []
    for j in range(m + 1):
        a = j / m * math.pi / 2
        k = math.cos(a) ** .8
        d = 1 + .10 * np.sin(a * 2) * (1 + noise(np.cos(t) * 3, np.sin(t) * 3 + j * .35, 5, 1.0))
        x, y = rim[:, 0] * k * d, rim[:, 1] * k * d
        v.append(np.c_[x, y, height(rim[:, 0], rim[:, 1]) * k - 17 * math.sin(a) * (1 + .12 * noise(x * .15, y * .15, 9, 1.0) * k)])
    v = np.array(v)
    i = np.arange(n)
    f = [(j * n + b, j * n + a, (j + 1) * n + a, (j + 1) * n + b) for j in range(m) for a, b in zip(i, (i + 1) % n)]
    u = kit.mesh('shell_under', v.reshape(-1, 3).tolist(), f, bare(), True)
    u['lm'] = 'vert'
    return o


BIG = [(-14.5, 11.5, 4.6), (15.5, -8.5, 3.6), (-17, -1.5, 3.0), (12.5, 15, 4.0), (4, -27.5, 3.6), (-6.5, 26, 3.2), (8.5, 26.5, 2.4), (-10.5, -17, 2.8), (17.5, 5, 2.6)]   # x, y, metres across: dark shapes against the sky


def boulders():
    r = np.random.default_rng(21)
    b, small = Bag('shell_boulders', bare(), True), Bag('shell_stones', bare(), True)
    for i, (x, y, s) in enumerate(BIG):
        size = np.array([1, r.uniform(.6, .8), r.uniform(.75, 1.15)]) * s
        rock(b, (x, y, float(height(x, y)) + size[2] * .22), size, 40 + i, 17, 13, None, r.uniform(0, 360), .09, 20)
        for j in range(5):                                       # what broke off it
            a, d = r.uniform(0, math.tau), s * r.uniform(.5, .85)
            q = s * r.uniform(.07, .2); u, w = x + math.cos(a) * d, y + math.sin(a) * d
            rock(b, (u, w, float(height(u, w)) + q * .15), (q, q * .8, q * .7), 900 + i * 9 + j, 5, 9, None, r.uniform(0, 360), .06, 16)
    many = 0
    while many < 330:
        x, y = r.uniform(-RX, RX), r.uniform(-RY, RY)
        if math.hypot(x / RX, y / RY) > .96:
            continue
        s = min(.10 * (r.pareto(1.25) + 1), 1.9)
        gap = min(math.hypot(x - a, y - c) - q for a, c, q in KEEP)
        if gap < s * .7 or s > .9 and gap < 3:
            if not (s < .22 and gap > -2 and math.hypot(x, y - 2.6) > 1.6):
                continue
        n = 9 if s > 1.2 else 6 if s > .45 else 3 if s > .2 else 2
        size = np.array([1, r.uniform(.65, 1), r.uniform(.5, .85)]) * s
        rock(b if s > .45 else small, (x, y, float(height(x, y)) + size[2] * r.uniform(.12, .3)), size, 100 + many, n, 10, None, r.uniform(0, 360), .06, 18)
        many += 1
    b.done(); small.done()


def fireplace():
    """A ring of stones, and the manor's burning logs inside it."""
    b = Bag('shell_hearthring', bare(), True)
    r = np.random.default_rng(4)
    for i in range(13):
        a = i / 13 * math.tau + r.uniform(-.05, .05)
        s = r.uniform(.24, .33)
        x, y = FIRE['p'][0] + math.cos(a) * .66, FIRE['p'][1] + math.sin(a) * .66
        rock(b, (x, y, float(height(x, y)) + .07), (s, s * .8, s * .75), 700 + i, 7, 10, None, math.degrees(a) + 90, .06, 14)
    b.done()
    sp = importlib.util.spec_from_file_location('manor_shell', os.path.join(place.HERE, '..', 'manor3d', 'shell.py'))
    ms = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(ms)
    ms.F = -.24
    n = len(m3.LIGHTS)
    x, y = FIRE['p'][:2]
    ground = float(height(x, y))
    m3.group(m3.collect(ms.logs), (x, y, ground - .055), 25, 1.0)
    # the bed they lie in: a low heap of ash, with cinders all through it
    a, q = np.meshgrid(np.arange(40) * math.tau / 40, np.linspace(0, 1, 9))
    e = .47 * (1 + .10 * noise(np.cos(a) * 2, np.sin(a) * 2, 3, 1.0)) * q
    u, w = x + e * np.cos(a), y + e * np.sin(a)
    z = height(u, w) + .052 * (1 - q ** 2.2) + .012 * noise(u * 14, w * 14, 8, 1.0) * (1 - q ** 4) - .012 * q ** 8
    f = [(j * 40 + i, j * 40 + (i + 1) % 40, j * 40 + 40 + (i + 1) % 40, j * 40 + 40 + i) for j in range(8) for i in range(40)]
    kit.mesh('shell_ash', np.stack([u, w, z], -1).reshape(-1, 3).tolist(), [t[::-1] for t in f], m3.tile('ash', f'{ART}/regolith', .9, tint=(.030, .028, .027), sat=.6, bump=1.25), True)['lm'] = 'map'
    b = Bag('shell_cinders', m3.solid('cinder', (.030, .026, .024), .85), True)
    for i in range(46):
        t, k = r.uniform(0, math.tau), .47 * r.uniform(.25, 1.0) ** .6
        s = r.uniform(.012, .034)
        rock(b, (x + math.cos(t) * k, y + math.sin(t) * k, float(height(x, y)) + .05 * (1 - (k / .47) ** 2.2) + s * .3), (s, s * r.uniform(.6, 1), s * .7), 900 + i, 2, 7, None, r.uniform(0, 360), .08, 10)
    b.done()
    for l in m3.LIGHTS[n:]:
        l['p'] = [l['p'][0], FIRE['p'][1], .20 + l['p'][2]]
        l['w'] *= 1.5


COLORS = dict(teal=((.10, .62, .60), 1.5), violet=((.42, .22, .85), 1.8), rose=((.85, .28, .48), 1.2))


def crystals():
    """Six-sided prisms with pointed tips, in bursts that lean outwards from the hollow's walls and floor."""
    r = np.random.default_rng(12)
    cx, cy = 6.6, 9.4
    k_ = 0
    for k, (dx, dy, name, n, big) in enumerate(((.4, 1.5, 'teal', 13, 1.25), (1.7, .5, 'violet', 11, .95), (-1.6, 1.0, 'violet', 9, .7), (-.5, 2.35, 'rose', 7, .5), (2.3, -.7, 'teal', 7, .55), (-2.1, -.3, 'rose', 5, .35), (1.0, .2, 'teal', 4, .3),
            (-8.9, 14.6, 'teal', 9, .85), (-8.2, 13.9, 'violet', 6, .45), (-2.7, 14.2, 'rose', 7, .55), (-11.0, -33.2, 'violet', 9, .95), (-10.1, -33.7, 'teal', 6, .45), (-4.9, -32.7, 'rose', 6, .5))):  # the hollow; ahead of the bow; behind the stern
        x0, y0 = cx + dx, cy + dy
        z0 = float(height(x0, y0)) - .06
        v, f = [], []
        for i in range(n):
            a, lean = r.uniform(0, math.tau), r.uniform(.05, .85) * (i > 0)
            d = Vector((math.cos(a) * lean, math.sin(a) * lean, 1)).normalized()
            L = big * r.uniform(.35, .8) * (1.25 - .7 * lean) if i else big
            R = L * r.uniform(.09, .14)
            side = d.cross(Vector((.3, .2, .1))).normalized(); up = d.cross(side)
            base = Vector((x0, y0, z0)) + Vector((d.x, d.y, 0)) * big * .12
            o = len(v)
            w = [r.uniform(.8, 1.1) for _ in range(6)]
            for t, s in ((0, .82), (.80, 1), (1, 0)):
                if s == 0:
                    v.append(tuple(base + d * L + side * R * r.uniform(-.25, .25)))
                else:
                    v += [tuple(base + d * L * (t + r.uniform(-.03, .03) * (t > 0)) + (side * math.cos(q * math.pi / 3) + up * math.sin(q * math.pi / 3)) * R * s * w[q]) for q in range(6)]
            f += [(o + q, o + (q + 1) % 6, o + 6 + (q + 1) % 6, o + 6 + q) for q in range(6)] + [(o + 6 + q, o + 6 + (q + 1) % 6, o + 12) for q in range(6)]
        col, e = COLORS[name]
        c = kit.mesh('shell_crystals', v, f, crystal(name, col, e))
        c['lm'] = 'vert'
        stones = Bag('shell_rubble', bare(), True)  # what they pushed up as they grew
        for i in range(16):
            t, k = r.uniform(0, math.tau), big * r.uniform(.14, .42)
            s = r.uniform(.03, .11) * (.5 + big * .6)
            u, w = x0 + math.cos(t) * k, y0 + math.sin(t) * k
            rock(stones, (u, w, float(height(u, w)) + s * .15), (s, s * r.uniform(.6, 1), s * .7), 1200 + k_ * 20 + i, 2, 9, None, r.uniform(0, 360), .06, 14)
        stones.done()
        k_ += 1
        m3.LIGHTS.append(dict(p=[x0, y0, z0 + big * .75], w=9 * big, c=list(col), r=.12, group='lamp'))


def build():
    PANES.clear(); WINDOWS.clear()
    land(); boulders(); fireplace(); crystals()
