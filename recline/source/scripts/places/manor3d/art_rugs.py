"""Persian carpets, drawn. A sheet holds one quarter of each design and the mesh mirrors it. Writes art/rugs/{big,small}.png and their pile."""
import math
import os
import random

import cv2
import numpy as np

from art_draw import Pen, curve, ellipse, flower, frame, noise, normals, ribbon, spiral

OUT = os.path.join(os.environ.get('MANOR_ART', '/home/user/manor/art'), 'rugs')
RED, DEEP, NAVY, PLUM = (104, 23, 26), (72, 15, 20), (24, 28, 50), (60, 24, 42)
GOLD, IVORY, TEAL, ROSE, SKY, INK = (146, 104, 52), (178, 156, 118), (42, 60, 52), (138, 68, 58), (84, 100, 112), (22, 14, 16)
SOFT = {RED: ((134, 52, 40), (66, 20, 26), (128, 78, 50)), NAVY: ((52, 58, 80), (72, 44, 52), (66, 72, 70)), DEEP: ((108, 42, 36), (104, 66, 44), (50, 20, 34)),
        PLUM: ((94, 48, 62), (92, 62, 54), (46, 30, 56))}  # quiet tones for the growth behind
Q4 = ((1, 1), (-1, 1), (1, -1), (-1, -1))


def turned(p, at, ang, s=1.0):
    p = np.asarray(p, 'f8') * s
    c, k = math.cos(ang), math.sin(ang)
    return np.c_[at[0] + p[:, 0] * c - p[:, 1] * k, at[1] + p[:, 0] * k + p[:, 1] * c]


def palmette(p, at, ang, s, a, b, c, line=IVORY):
    """A Shah Abbas palmette of size s, opening towards ang."""
    def T(q): return turned(q, at, ang - math.pi / 2, s)
    n = 90
    u = np.linspace(-1, 1, n)

    def shell(w, h, lobes, cut, base=-.35):
        th = u * math.pi * .86
        r = 1 - cut + cut * np.abs(np.cos(u * lobes * math.pi / 2)) ** .5
        return np.c_[w * np.sin(th) * r, base + h * (.5 + .5 * np.cos(th)) * r]
    for m in (-1, 1):  # sepals
        p.leaf(T([(0, -.38), (m * .30, -.42), (m * .58, -.22), (m * .66, .06)]), .13 * s, c, line, .012 * s, lobes=4)
    p.fill(T(shell(.62, 1.30, 9, .20)), line)
    p.fill(T(shell(.56, 1.19, 9, .20, -.31)), a, 0)
    p.fill(T(shell(.42, .93, 7, .22, -.28)), line, 0)
    p.fill(T(shell(.37, .84, 7, .22, -.25)), b, 0)
    for k in (-.5, -.17, .17, .5):
        p.stroke(T([(k * .10, -.12), (k * .5, .16), (k * .8, .38)]), .035 * s, line, 0)
    p.fill(T(shell(.20, .44, 5, .25, -.24)), c, 0)
    p.fill(T(ellipse((0, -.08), .06, .08)), line, 0)
    p.fill(T([(-.13, -.44), (.13, -.44), (.09, -.33), (-.09, -.33)]), GOLD)


def rosette(p, at, r, a, b, c, n=8, line=IVORY, turn=0.0):
    p.fill(flower(at, r, n, turn, .22), line)
    p.fill(flower(at, r * .87, n, turn, .22), a, 0)
    for k in range(n):
        d = np.array([math.cos(turn + k * math.tau / n), math.sin(turn + k * math.tau / n)])
        p.fill(ellipse(np.asarray(at) + d * r * .58, r * .17, r * .09, math.atan2(d[1], d[0])), line, 0)
    p.fill(flower(at, r * .40, 6, turn, .2), b, 0)
    p.fill(ellipse(at, r * .17, r * .17), c, 0)


def bud(p, at, ang, s, a, line=IVORY):
    for k in (-.7, 0, .7):
        d = ang + k
        p.fill(ellipse((at[0] + math.cos(d) * s * .55, at[1] + math.sin(d) * s * .55), s * .55, s * .24, d, 20), a if k else line, .10 * s)


def vine(p, c, w, col, rnd, blooms, step=.075, size=.026, leafcol=(TEAL, GOLD)):
    """A vine along c with little leaves and buds to both sides."""
    p.stroke(c, w, col, w * .5)
    t, n = frame(c)
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]
    side = 1
    d = step * .6
    while d < L[-1] - step * .3:
        i = min(len(c) - 1, int(np.searchsorted(L, d)))
        side = -side
        dirv = t[i] * .7 + n[i] * side
        a = math.atan2(dirv[1], dirv[0])
        k = rnd.random()
        e = c[i] + dirv * size * 1.1
        if k < .55:
            q = c[i]
            f = np.array([math.cos(a + side * .5), math.sin(a + side * .5)])
            p.leaf([q, q + dirv * size * .9, q + dirv * size * 1.5 + f * size * .5, q + dirv * size * 1.7 + f * size * 1.2], size * .42, leafcol[rnd.random() < .5], None, gap=w * .6)
        else:
            p.stroke(np.array([c[i], e]), w * .8, col, 0)
            bud(p, e, a, size * .8, rnd.choice(blooms))
        d += step * rnd.uniform(.8, 1.2)


def growth(p, inside, area, rnd, r, ground, w=.0035):
    """The fine tangle behind the big flowers, close in tone to the ground."""
    a, b, c = SOFT[ground]
    spots = []
    for _ in range(9000):
        x, y = rnd.uniform(*area[0]), rnd.uniform(*area[1])
        if inside(x, y) and all(abs(x - q) + abs(y - z) > r * 1.9 for q, z in spots):
            spots.append((x, y))
    g, p.gap = p.gap, 0
    for x, y in spots:
        t = rnd.uniform(0, 6.28)
        k = curve([(x + r * u * math.cos(t) + r * .5 * v * math.sin(t), y + r * u * math.sin(t) - r * .5 * v * math.cos(t)) for u, v in ((-1.3, .3), (-.6, 1), (0, 0), (.6, -1), (1.3, -.2))], 40)
        vine(p, k, w, a, rnd, (b, c, a), step=r * .42, size=r * .24, leafcol=(b, c))
        if rnd.random() < .6:
            p.fill(flower((x, y), r * .24, rnd.choice([5, 6, 8]), t, .3), c)
            p.fill(ellipse((x, y), r * .08, r * .08), b, 0)
    p.gap = g


def scrolls(p, inside, area, rnd, r, col, blooms, count=60, size=.026, w=.006, heads=True):
    """Fill a region with spiralling vines, each ending in a flower."""
    spots = []
    for _ in range(4000):
        x, y = rnd.uniform(*area[0]), rnd.uniform(*area[1])
        if inside(x, y) and all(math.hypot(x - a, y - b) > r * 1.72 for a, b in spots):
            spots.append((x, y))
            if len(spots) >= count:
                break
    ends = []
    for i, at in enumerate(spots):
        s = 1 if (round(at[0] * 7) + round(at[1] * 7)) % 2 else -1
        c = spiral((0, 0), r * 1.12, rnd.uniform(0, 6.28), 1.25, 70, .30)
        c[:, 1] *= s
        vine(p, c + at, w, col, rnd, blooms, size=size)
        ends.append(at)
    if heads:
        for i, at in enumerate(ends):
            if i % 3 == 0:
                palmette(p, at, rnd.uniform(0, 6.28), r * .60, blooms[i % len(blooms)], PLUM, GOLD)
            else:
                rosette(p, at, r * rnd.uniform(.36, .46), blooms[i % len(blooms)], (GOLD, NAVY, IVORY)[i % 3], INK, rnd.choice([6, 8, 8, 10]))


def rect(hx, hy, r=0.0, n=8):
    if r <= 0:
        return np.array([(hx, hy), (-hx, hy), (-hx, -hy), (hx, -hy)], 'f8')
    a = np.linspace(0, math.pi / 2, n)
    return np.vstack([np.c_[cx + r * np.cos(a + k * math.pi / 2), cy + r * np.sin(a + k * math.pi / 2)] for k, (cx, cy) in
                      enumerate([(hx - r, hy - r), (r - hx, hy - r), (r - hx, r - hy), (hx - r, r - hy)])])


def edge(hx, hy, r, step):
    """Evenly spaced places along a quarter of a border line, symmetric about both axes: (point, tangent angle, s, total)."""
    lx, ly = hx - r, hy - r
    arc = r * math.pi / 2
    tot = lx + arc + ly
    n = max(1, round(tot / step))
    for i in range(n + 1):
        s = tot * i / n
        if s <= lx:
            yield np.array([s, hy]), 0.0, i, n
        elif s < lx + arc:
            a = math.pi / 2 - (s - lx) / max(r, 1e-9)
            yield np.array([hx - r + r * math.cos(a), hy - r + r * math.sin(a)]), a - math.pi / 2, i, n
        else:
            yield np.array([hx, hy - r - (s - lx - arc)]), -math.pi / 2, i, n


def guard(p, hx, hy, r, w, ground, a, b, step, kind):
    """A narrow border whose centre line is the rounded rectangle hx, hy."""
    p.fill(rect(hx + w / 2, hy + w / 2, max(0, r + w / 2)), IVORY, 0)
    p.fill(rect(hx + w * .42, hy + w * .42, max(0, r + w * .42)), ground, 0)
    prev = None
    for at, ang, i, n in edge(hx, hy, max(r, w * .5), step):
        t = np.array([math.cos(ang), math.sin(ang)]); o = np.array([-t[1], t[0]])
        if kind == 'flower':
            if i % 2 == 0:
                rosette(p, at, w * .30, a, b, INK, 6)
            else:
                for m in (-1, 1):
                    p.leaf([at - t * w * .42, at + o * m * w * .16, at + t * w * .42], w * .10, b, None)
            if prev is not None:
                s = 1 if i % 2 else -1
                m = (at + prev) / 2
                p.stroke(curve([prev + o * 0, m + o * s * w * .27, at], 14), w * .055, IVORY, 0)
        elif kind == 'key':  # reciprocal trefoils
            q = [(-.5, -.42), (-.28, -.42), (-.28, -.05), (-.42, .12), (-.22, .22), (0, .44), (.22, .22), (.42, .12), (.28, -.05), (.28, -.42), (.5, -.42)]
            p.fill(at + np.array([t * x * step + o * y * w * .92 for x, y in q]), a, 0)
        else:
            p.fill(at + np.array([t * step * .42, o * w * .28, -t * step * .42, -o * w * .28]), a if i % 2 else b, 0)
        prev = at


def border(p, hx, hy, r, w, ground, rnd, step, tones):
    """The main border: palmettes facing in and out, rosettes between, a double vine weaving through."""
    p.fill(rect(hx + w / 2, hy + w / 2, max(0, r + w / 2)), ground, 0)
    pts = list(edge(hx, hy, max(r, w * .55), step))
    k, z = w / 2 - .02, .0
    growth(p, lambda x, y: (abs(x - hx) < k and y < hy + k) or (abs(y - hy) < k and x < hx + k), ((0, hx + k), (0, hy + k)), rnd, w * .24, ground)
    n = pts[0][3]
    lines = [[], []]
    for at, ang, i, _ in edge(hx, hy, max(r, w * .55), step / 14):
        o = np.array([-math.sin(ang), math.cos(ang)])
        ph = math.pi * n * i / _
        for k in (0, 1):
            lines[k].append(at + o * w * .30 * math.sin(ph + math.pi / 2 + k * math.pi))
    for k, col in ((0, GOLD), (1, SKY)):
        vine(p, np.array(lines[k]), w * .022, col, rnd, (ROSE, IVORY, RED), step=w * .26, size=w * .115, leafcol=(TEAL, GOLD))
    for at, ang, i, _ in pts:
        out = ang + math.pi / 2
        if i % 2 == 0:
            palmette(p, at, out + (math.pi if (i // 2) % 2 else 0), w * .54, tones[(i // 2) % len(tones)], (GOLD, ROSE, SKY)[(i // 2) % 3], PLUM)
        else:
            rosette(p, at, w * .25, (IVORY, GOLD)[i // 2 % 2], RED, NAVY, 8, line=INK)


def star(rx, ry, lobes, cut, n=720, power=.6):
    a = np.linspace(0, math.tau, n, endpoint=False)
    k = 1 - cut + cut * np.abs(np.cos(a * lobes / 2)) ** power
    return np.c_[rx * k * np.cos(a), ry * k * np.sin(a)]


def inside_of(poly):
    q = np.asarray(poly, 'f4').reshape(-1, 1, 2)
    return lambda x, y, m=0.0: cv2.pointPolygonTest(q, (float(x), float(y)), True) > m


def over(img, scale, origin, shape, draw):
    """Draw a layer and lay it down only inside the shape."""
    lay = img.copy()
    p = Pen(lay, scale, origin, gap=.0035, ground=INK); p.mirror = Q4
    draw(p)
    m = np.zeros(img.shape[:2], 'u1')
    q = Pen(m, scale, origin); q.mirror = Q4
    q.fill(shape, 255)
    m = (m.astype('f4') / 255)[..., None]
    img[:] = (img * (1 - m) + lay * m).round().astype('u1')


def carpet(hx, hy, r, seed, scheme, scale=1600):
    """One quarter (x, y >= 0) of a carpet hx x hy (half sizes). Returns a picture, x to the right, y up."""
    rnd = random.Random(seed)
    img = np.zeros((round(hy * scale), round(hx * scale), 3), 'u1')
    o = (0, img.shape[0])
    p = Pen(img, scale, o, gap=.0035, ground=INK); p.mirror = Q4
    f = scheme
    m = f['main']
    p.fill(rect(hx + .05, hy + .05), f['edge'], 0)
    d = .035
    seq = [(f['g1'], PLUM, GOLD, ROSE, .055, 'key'), (f['g2'], f['guard'], ROSE, GOLD, .062, 'flower')]
    for w, g, a, b, st, kind in seq:
        guard(p, hx - d - w / 2, hy - d - w / 2, max(0, r - d - w / 2), w, g, a, b, st, kind)
        d += w + .006
    border(p, hx - d - m / 2, hy - d - m / 2, max(0, r - d - m / 2), m, f['border'], rnd, f['step'], f['tones'])
    d += m
    for w, g, a, b, st, kind in [(f['g2'], f['guard'], NAVY, RED, .062, 'flower'), (f['g1'] * .8, INK, GOLD, IVORY, .040, 'bead')]:
        guard(p, hx - d - w / 2, hy - d - w / 2, max(0, r - d - w / 2), w, g, a, b, st, kind)
        d += w + .004
    fx, fy = hx - d, hy - d
    fr = max(0, r - d)
    field = rect(fx, fy, fr)
    mx, my = f['med']
    med = star(mx, my, f['lobes'], .15)
    sp = star(mx * f['corner'], my * f['corner'], f['lobes'], .13) + 0
    # field
    inm = inside_of(med)

    def corner(x, y, k=1.0):
        q = ((abs(x) - fx) / (mx * f['corner'] * k)), ((abs(y) - fy) / (my * f['corner'] * k))
        return math.hypot(*q) < 1

    def draw_field(q):
        q.fill(rect(fx + .1, fy + .1), f['field'], 0)
        growth(q, lambda x, y: True, ((-.02, fx + .05), (-.02, fy + .05)), rnd, .085, f['field'])
        scrolls(q, lambda x, y: True, ((-.02, fx + .05), (-.02, fy + .05)), rnd, .112, GOLD, (ROSE, NAVY, IVORY, SKY), 120, .023, .0045)
    over(img, scale, o, field, draw_field)
    # corner pieces: a quarter of the medallion set in each corner
    for grow, col in ((.030, IVORY), (.022, f['line']), (.008, INK), (0, f['spandrel'])):
        k = 1 + grow / (my * f['corner'])
        over(img, scale, o, field, lambda q, k=k, c=col: q.fill(sp * k + (fx, fy), c, 0))
    lay = img.copy()
    q = Pen(lay, scale, o, gap=.003, ground=INK); q.mirror = Q4
    growth(q, lambda x, y: corner(x, y, 1.05), ((fx - mx, fx + .05), (fy - my, fy + .05)), rnd, .07, f['spandrel'])
    scrolls(q, lambda x, y: corner(x, y, 1.05), ((fx - mx, fx + .05), (fy - my, fy + .05)), rnd, .092, SKY, (ROSE, GOLD, IVORY, RED), 60, .020, .004)
    msk = np.zeros(img.shape[:2], 'u1')
    q = Pen(msk, scale, o); q.mirror = ((1, 1),)
    q.fill(sp + (fx, fy), 255)
    box = np.zeros_like(msk)
    q = Pen(box, scale, o); q.mirror = Q4
    q.fill(field, 255)
    k = (msk.astype('f4') * box / 65025)[..., None]
    img[:] = (img * (1 - k) + lay * k).astype('u1')
    p = Pen(img, scale, o, gap=.0035, ground=INK); p.mirror = Q4
    rosette(p, (fx - mx * .20, fy - my * .20), .085, GOLD, RED, INK, 10)
    # pendants on the long axis
    if f['pend']:
        for axis in (0, 1):
            L = (mx, my)[axis]
            room = (fx, fy)[axis] - L
            if room < .2:
                continue
            e = np.array([1, 0]) if axis == 0 else np.array([0, 1])
            s = min(.17, room * .28)
            at = e * (L + s * 1.0)
            p.stroke(np.array([e * (L - .03), at]), .012, IVORY)
            p.fill(ellipse(at, s * (.95 if axis == 0 else .62), s * (.62 if axis == 0 else .95)), IVORY)
            p.fill(ellipse(at, s * (.88 if axis == 0 else .55), s * (.55 if axis == 0 else .88)), PLUM, 0)
            palmette(p, at - e * s * .08, axis * math.pi / 2, s * .72, RED, GOLD, NAVY)
            palmette(p, at + e * s * 1.42, axis * math.pi / 2, s * .50, ROSE, NAVY, GOLD)
    # the medallion, ring by ring
    for grow, col in ((.036, IVORY), (.027, f['line']), (.009, INK), (0, f['medal'])):
        p.fill(med * (1 + grow / my), col, 0)
    over(img, scale, o, med * .985, lambda q: growth(q, lambda x, y: inm(x, y, -.02), ((0, mx), (0, my)), rnd, .07, f['medal']))
    over(img, scale, o, med * .985, lambda q: scrolls(q, lambda x, y: inm(x, y, -.02), ((0, mx), (0, my)), rnd, .092, GOLD, (ROSE, IVORY, SKY, RED), 40, .023, .005))
    for i in range(f['lobes']):  # a palmette in every lobe
        a = (i + .0) * math.tau / f['lobes']
        if -.01 <= a <= math.pi / 2 + .01:
            palmette(p, (mx * .80 * math.cos(a), my * .80 * math.sin(a)), math.atan2(my * math.sin(a), mx * math.cos(a)), .092, RED, GOLD, PLUM)
    m2 = star(mx * .60, my * .60, f['lobes'], .17)
    for grow, col in ((.026, IVORY), (.018, GOLD), (.007, INK), (0, f['heart'])):
        p.fill(m2 * (1 + grow / my / .6), col, 0)
    in2 = inside_of(m2)
    over(img, scale, o, m2 * .98, lambda q: growth(q, lambda x, y: in2(x, y, -.02), ((0, mx), (0, my)), rnd, .055, f['heart'], .003))
    over(img, scale, o, m2 * .98, lambda q: scrolls(q, lambda x, y: in2(x, y, -.02), ((0, mx), (0, my)), rnd, .082, IVORY, (GOLD, ROSE, SKY), 20, .019, .004))
    m3_ = star(mx * .27, my * .27, 8, .2)
    for grow, col in ((.02, IVORY), (.013, INK), (0, f['core'])):
        p.fill(m3_ * (1 + grow / my / .27), col, 0)
    rosette(p, (0, 0), my * .20, RED, GOLD, NAVY, 12)
    return img


def runner(hx, hy, seed, scale=1600):
    """A quarter of a narrow long rug: x across, y along; a chain of small medallions."""
    rnd = random.Random(seed)
    img = np.zeros((round(hy * scale), round(hx * scale), 3), 'u1')
    o = (0, img.shape[0])
    p = Pen(img, scale, o, gap=.003, ground=INK); p.mirror = Q4
    p.fill(rect(hx + .05, hy + .05), DEEP, 0)
    d = .022
    for w, g, a, b, st, kind in [(.036, PLUM, GOLD, ROSE, .046, 'key')]:
        guard(p, hx - d - w / 2, hy - d - w / 2, 0, w, g, a, b, st, kind); d += w + .004
    border(p, hx - d - .055, hy - d - .055, 0, .11, NAVY, rnd, .125, (RED, GOLD, ROSE)); d += .11
    guard(p, hx - d - .014, hy - d - .014, 0, .028, INK, GOLD, IVORY, .034, 'bead'); d += .03
    fx, fy = hx - d, hy - d

    def field(q):
        q.fill(rect(fx + .1, fy + .1), RED, 0)
        growth(q, lambda x, y: True, ((0, fx + .03), (0, fy + .03)), rnd, .05, RED, .003)
        scrolls(q, lambda x, y: True, ((0, fx + .03), (0, fy + .03)), rnd, .085, GOLD, (ROSE, NAVY, IVORY, SKY), 90, .020, .0042)
    over(img, scale, o, rect(fx, fy), field)

    def chain(q):
        step = fy / 3.5
        for i in range(0, 5):
            at = np.array([0, i * step])
            s = star(fx * .92, step * .43, 8, .18) + at
            for k, c in ((1.10, IVORY), (1.06, GOLD), (1.015, INK), (1, NAVY if i % 2 == 0 else PLUM)):
                q.fill((s - at) * k + at, c, 0)
            body = inside_of(s)
            growth(q, lambda x, y: body(x, y, .012), ((0, fx), (at[1] - step * .45, at[1] + step * .45)), rnd, .042, NAVY if i % 2 == 0 else PLUM, .003)
            for a in range(8):
                t = a * math.tau / 8
                palmette(q, at + (fx * .62 * math.cos(t), step * .29 * math.sin(t)), t, .048, (RED, ROSE)[a % 2], GOLD, TEAL)
            rosette(q, at, .062, RED if i % 2 == 0 else GOLD, IVORY, NAVY, 10)
            palmette(q, at + (0, step * .5), math.pi / 2, .040, GOLD, NAVY, PLUM)
    over(img, scale, o, rect(fx, fy), chain)
    return img


def weave(img, w, h, mw, mh, seed, across):
    """From drawing to wool at w x h pixels, mw x mh metres: knots, uneven dye in bands, wear, and its pile as height."""
    rng = np.random.default_rng(seed)
    a = cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA).astype('f4') / 255
    a = .94 * a + .06 * a.mean((0, 1)) + .25 * (a - cv2.GaussianBlur(a, (0, 0), 1.2))
    lin = np.clip(a, 0, 1) ** 2.2
    px, py = w / mw, h / mh
    knot = rng.standard_normal((h, w)).astype('f4')
    band = noise(h, w, 8 if across == 'y' else 300, 300 if across == 'y' else 8, rng) * .6 + noise(h, w, 34 if across == 'y' else 400, 400 if across == 'y' else 34, rng)
    cloud = noise(h, w, .16 * py, .16 * px, rng)
    lum = lin.mean(2, keepdims=True)
    warm = np.array([1.07, 1.0, .90])
    lin = lin * (1 + .15 * knot[..., None].clip(-2, 2) * .8) * (1 + .20 * band[..., None] * np.array([1, .85, .6]))
    wear = (cloud * .8 - .05 + .25 * knot + .25 * band).clip(0, 1)[..., None] * .62
    base = np.array([.115, .072, .048])
    lin = lin * (1 - wear) + (base * .7 + lin * .5) * wear
    lin = lin * warm * .92 + .004
    dust = noise(h, w, .5 * py, .5 * px, rng)[..., None]
    lin *= 1 + .08 * dust
    out = (np.clip(lin, 0, 1) ** (1 / 2.2) * 255).round().astype('u1')
    # pile: outlines are clipped lower, rows of knots, soft lie of the wool
    dark = 1 - np.clip(lum[..., 0] * 9, 0, 1)
    rows = np.sin(np.arange(h) * math.pi)[:, None] * 0
    height = -.55 * cv2.GaussianBlur(dark, (0, 0), .8) + .30 * cv2.GaussianBlur(knot, (0, 0), .7) + .9 * cloud * .3 + rows
    return out, normals(height, .8)


BIG = dict(edge=DEEP, border=NAVY, field=RED, spandrel=NAVY, medal=NAVY, heart=PLUM, core=IVORY, line=GOLD, guard=(96, 60, 40), tones=(RED, GOLD, ROSE),
           main=.29, g1=.050, g2=.066, step=.245, med=(.98, .74), lobes=16, corner=.86, pend=True)
SMALL = dict(edge=NAVY, border=DEEP, field=NAVY, spandrel=PLUM, medal=RED, heart=NAVY, core=GOLD, line=GOLD, guard=TEAL, tones=(NAVY, GOLD, TEAL),
             main=.20, g1=.040, g2=.052, step=.175, med=(.60, .50), lobes=12, corner=.80, pend=True)
HALF = dict(big=(2.55, 1.75), small=(1.70, 1.10), runner=(.42, 2.40))
SPLIT = 704  # small.png: the second rug left of this column, the runner right of it


def make():
    os.makedirs(OUT, exist_ok=True)
    a, n = weave(carpet(*HALF['big'], 0, 3, BIG), 1024, 1024, *HALF['big'], 1, 'x')
    cv2.imwrite(f'{OUT}/big.png', a[..., ::-1]); cv2.imwrite(f'{OUT}/big_nor.png', n[..., ::-1])
    s = carpet(*HALF['small'], .16, 8, SMALL)
    s = np.rot90(s, 1)[:, ::-1]  # its long side runs up the sheet
    s = s[:, ::1]
    e = 6  # spare pixels at the seam between the two
    sm, sn = weave(s, SPLIT - e, 1024, HALF['small'][1], HALF['small'][0], 2, 'y')
    ru, rn = weave(runner(*HALF['runner'], 5), 1024 - SPLIT - e, 1024, *HALF['runner'], 4, 'y')
    pad = lambda l, r: np.hstack([l, np.repeat(l[:, -1:], e, 1), r, np.repeat(r[:, -1:], e, 1)])
    cv2.imwrite(f'{OUT}/small.png', pad(sm, ru)[..., ::-1]); cv2.imwrite(f'{OUT}/small_nor.png', pad(sn, rn)[..., ::-1])


if __name__ == '__main__':
    make()
    a = cv2.imread(f'{OUT}/big.png'); b = cv2.imread(f'{OUT}/small.png')
    full = lambda q, w, h: cv2.resize(np.vstack([np.hstack([q[:, ::-1], q]), np.hstack([q[:, ::-1], q])[::-1]]), (w, h), interpolation=cv2.INTER_AREA)
    d = '/home/user/manor/out/art'
    cv2.imwrite(f'{d}/rug_big.jpg', full(a, 1530, 1050))
    cv2.imwrite(f'{d}/rug_small.jpg', np.hstack([full(b[:, :SPLIT - 6], 880, 1360), full(b[:, SPLIT:1018], 238, 1360)]))
