"""The hauler: a long open truss with its load of coloured containers, round tanks, a lit cabin in front and four swinging engines."""
from fleetkit import *

STEEL, WARN = A(.34, .33, .31), A(.62, .30, .03)
COLORS = [(.36, .070, .035), (.035, .13, .22), (.50, .30, .05), (.055, .19, .14), (.42, .40, .36), (.46, .15, .035), (.10, .10, .115), (.20, .28, .30)]


def rust(c, amount=.62, seed=0):
    return c.fill((noise(c.P + seed, 1.1, 5, .66) + .22 * np.exp(-(c.edge / .16) ** 2) - amount) * .9)


def box(c):
    """A container: ribbed steel sides, corner castings, doors, faded paint, plain painted marks."""
    col = c.par('col', (.3, .3, .3))
    d = c.par('door')
    ribs = np.clip(np.sin(c.s / .42 * TAU) * 2.2, -1, 1) * (c.edge > .22)
    n = noise(c.P, 2.4, 4)
    streak = noise(np.column_stack([c.s, c.t * .12, c.c]), .5, 4)
    b = col * (.70 + .50 * n)[:, None] * (1 - .35 * smooth(.5, .8, streak))[:, None]
    k = c.fill(.17 - c.edge)
    b = mix(b, col * .55, k)
    r1, r2 = rnd(c.c, 3), rnd(c.c, 8)                            # some carry a pale band, some a ring, some a pair of chevrons
    u, v = c.s - c.w * (.25 + .5 * r2), c.t - c.h * .5
    ring = c.fill(.13 - np.abs(np.hypot(u, v) - .62)) * (r1 < .35)
    band = c.fill(.22 - np.abs(u)) * ((r1 > .35) & (r1 < .6))
    chev = c.fill(.14 - np.abs(((u + np.abs(v)) / .8) % 1 - .5) * .8) * (np.abs(u) < 1.4) * (np.abs(v) < .8) * ((r1 > .6) & (r1 < .78))
    mark = np.maximum(np.maximum(ring, band), chev) * (c.w > 4) * (1 - k) * (noise(c.P, .35, 3) > .33)
    b = mix(b, (.55, .52, .45), mark * .85)
    dd = np.minimum(np.abs(c.s - c.w / 2), np.minimum(np.abs(c.s - c.w * .28), np.abs(c.s - c.w * .72)) + .03)
    bar = c.fill(.05 - dd) * d
    b = mix(b, (.30, .29, .27), bar)
    q = rust(c, .66)
    b = mix(b, (.13, .055, .025), q)
    return dict(base=b, rough=.48 + .3 * q + .1 * n, metal=.25 * bar, h=.035 * ribs * (1 - d) + .05 * k + .03 * bar - .01 * q)


def steel(c):
    n = noise(c.P, 1.5, 4)
    q = rust(c, .72)
    return dict(base=mix(STEEL * (.65 + .6 * n)[:, None], (.12, .055, .03), q), rough=.42 + .3 * q, metal=.8 * (1 - q), h=-.006 * q)


def plate(c):
    """Cream painted plates with seams, hatches and hazard edges."""
    d, r1, r2, u, v = c.cells(2.2, 1.4)
    k = c.line(d, .02)
    n = noise(c.P, 1.8, 4)
    st = noise(np.column_stack([c.y * .3, c.x * 2, c.z * 2]), 1.2, 4, seed=3)
    b = A(.27, .235, .175) * (.72 + .30 * r1 + .2 * (n - .5))[:, None] * (1 - .4 * smooth(.5, .8, st))[:, None] * (1 - .6 * k)[:, None]
    hz = c.par('hazard') * c.fill(.32 - np.minimum(c.t, c.h - c.t))
    b = mix(b, mix((.03, .03, .03), WARN, (((c.s + c.t) / .7) % 1 > .5).astype('f4')), hz)
    q = rust(c, .74)
    b = mix(b, (.13, .06, .03), q)
    vent = (r2 > .86) * (np.abs((v / .16) % 1 - .5) < .25) * (d > .22)
    b = b * (1 - .75 * vent)[:, None]
    o = dict(base=b, rough=.45 + .3 * q, metal=0., h=-.02 * k + .012 * r1 - .03 * vent)
    if c.par('win').max() > 0:
        p = 1.5
        x, z = (c.s / p % 1 - .5) * p, c.t - c.h * .60
        e = np.maximum(np.abs(x) - .48, np.abs(z) - .52) * -1
        w = c.par('win') * (np.minimum(c.s, c.w - c.s) > .45)
        pane, fr = c.fill(e) * w, c.fill(e + .13) * w
        lit = rnd(np.floor(c.s / p), c.c) > .22
        o['base'] = mix(mix(o['base'], STEEL * .6, fr), (.15, .09, .045), pane)
        o['e'], o['rough'], o['h'] = pane * np.where(lit, .75, .08), o['rough'] * (1 - pane) + .12 * pane, o['h'] + .05 * fr - .08 * pane
    return o


def tank(c):
    o = plate(c)
    u = c.t / c.h
    band = c.fill((.10 - np.abs(u - .5)) * c.h)
    o['base'] = mix(o['base'] * A(1.15, 1.15, 1.15), A(*COLORS[5]) * (.8 + .4 * noise(c.P, 1.5))[:, None], band)
    o['base'] = mix(o['base'], (.62, .62, .60), (np.abs(u - .82) < .1) * smooth(.45, .6, noise(c.P, .9, 4)) * .8)      # frost
    return o


def radiator(c):
    k = c.line((c.s / .55 % 1 - .5) * .55, .035)
    n = noise(c.P, 1.2, 4)
    return dict(base=A(.42, .40, .37) * (.75 + .4 * n)[:, None] * (1 - .55 * k)[:, None], rough=.4, metal=.2, h=.03 * k)


def heat(c):
    k = c.t / c.h
    n = noise(c.P, .8, 4)
    return dict(base=mix(mix((.42, .39, .36), (.40, .25, .13), smooth(.2, .5, k + .3 * (n - .5))), (.12, .12, .20), smooth(.6, .95, k + .3 * (n - .5))), rough=.3 + .2 * n, metal=.95, h=-.012 * c.line(((c.t / .5) % 1 - .5) * .5, .02))


def glow(c):
    r = np.hypot(c.s - c.w / 2, c.t - c.h / 2) / (c.w / 2)
    return dict(base=mix((1, 1, 1), (.75, .82, 1.), smooth(0, 1, r)), rough=.4, metal=1, e=.20 - .12 * smooth(.3, 1, r))


PAINT = dict(box=box, steel=steel, plate=plate, tank=tank, radiator=radiator, heat=heat, glow=glow, dark=lambda c: dict(base=(.03, .03, .032), rough=.55, metal=.5), pipe=lambda c: dict(base=mix((.45, .16, .05), (.3, .3, .29), (rnd(c.c) > .5).astype('f4')) * (.7 + .5 * noise(c.P, 1., 3))[:, None], rough=.4, metal=.3))
WARM, AMBER = (1., .66, .34), (1., .45, .08)


def hauler():
    s = Ship('hauler', 120, res=2048, res_n=768)
    a, y0, y1, n = 1.9, -40., 38., 13                            # half width of the truss, its ends, its bays
    L = (y1 - y0) / n
    for x in (-a, a):
        for z in (-a, a):
            s.tube([(x, y, z) for y in np.linspace(y0, y1, n + 1)], .24, 'steel', seg=6, dens=.6)
    for i in range(n + 1):
        y = y0 + L * i
        with s.same('frame'):
            for p, q in (((-a, -a), (a, -a)), ((a, -a), (a, a)), ((a, a), (-a, a)), ((-a, a), (-a, -a))):
                s.rod((p[0], y, p[1]), (q[0], y, q[1]), .17, 'steel', seg=5, dens=.5)
        if i < n:
            with s.same(f'web{i % 2}'):
                f = 1 if i % 2 else -1
                for x in (-a, a):
                    s.rod((x, y, -a * f), (x, y + L, a * f), .13, 'steel', seg=5, dens=.5)
                for z in (-a, a):
                    s.rod((-a * f, y, z), (a * f, y + L, z), .13, 'steel', seg=5, dens=.5)
    for x, z, r in ((-.7, .5, .32), (.5, -.6, .24), (.8, .7, .16)):
        s.tube([(x, y, z) for y in np.linspace(y0, y1, 5)], r, 'pipe', seg=7, dens=.6)
    # containers: two high and in four stacks round the truss, with gaps where some were left behind
    rng = np.random.default_rng(11)
    W, H, D = 2.9, 2.9, 11.3
    for b, y in enumerate(np.linspace(-26, 30, 5)):
        s.box((9.6, .5, .5), 'steel', at=(0, y + 5.95, -a - .3), dens=.5)
        s.box((.5, .5, 9.6), 'steel', at=(a + .3, y + 5.95, 0), dens=.5)
        s.box((9.6, .5, .5), 'steel', at=(0, y + 5.95, a + .3), dens=.5)
        s.box((.5, .5, 9.6), 'steel', at=(-a - .3, y + 5.95, 0), dens=.5)
        for sideno in range(4):
            for i in range(3):
                for j in range(2):
                    if rng.random() < (.16 if j == 0 else .42):
                        continue
                    k = int(rng.integers(len(COLORS)))
                    half = rng.random() < .22
                    with s.at(turn=(0, 90 * sideno, 0)), s.at(at=((i - 1) * (W + .16), y + (rng.random() - .5) * .25, a + .75 + H / 2 + j * (H + .14))):
                        for q in ((-1, 1) if half else (0,)):
                            kk = int(rng.integers(len(COLORS))) if half else k
                            for f in 'xXyYZz':
                                s.box((W, D / 2 - .1 if half else D, H), 'box', at=(0, q * D / 4, 0), sides=f, col=COLORS[kk], door=float(f == 'y'), dens=.62 if f in 'zZ' else .8, n=2)
        for x, z in ((1, 1), (-1, -1)):
            p = (x * 5.2, y + 6.1, z * (a + .3))
            s.light(p, 1.5, AMBER, kind=1, phase=b * .2 + .1 * x)
    # the cabin: a stepped block with two rows of windows and a slanted bridge
    with s.at(at=(0, 45.5, 0)):
        def hexa(y0, y1, w0, w1, h0, h1, win, z=0.):
            P = lambda y, w, h: [(w, y, -h * .55 + z), (w, y, h * .45 + z), (w * .62, y, h + z), (-w * .62, y, h + z), (-w, y, h * .45 + z), (-w, y, -h * .55 + z), (-w * .7, y, -h + z), (w * .7, y, -h + z)]
            A0, A1 = P(y0, w0, h0), P(y1, w1, h1)
            for i in range(8):
                j = (i + 1) % 8
                G = [[A(*A1[i]) * (1 - v) + A(*A1[j]) * v, A(*A0[i]) * (1 - v) + A(*A0[j]) * v] for v in (0, .1, .9, 1)]
                s.grid(G, 'plate', flip=True, win=float(win and i in (0, 4)), hazard=float(i in (2, 6)))
            for y, Q, f in ((y0, A0, True), (y1, A1, False)):
                s.patch([(0, y, z)] + Q, [(0, i + 1, (i + 1) % 8 + 1) for i in range(8)], [(0, 0)] + [(q[0], q[2]) for q in Q], 'plate', flip=not f, dens=.8)
        hexa(-7.5, 3.5, 4.6, 4.6, 4.4, 4.4, True)
        hexa(3.5, 6.5, 4.0, 2.9, 3.7, 2.6, False)
        hexa(-4.5, 1.5, 2.9, 2.5, 1.7, 1.4, True, z=5.7)
        s.grid([[(x * 2.35, 1.62 + .5 * (1 - x * x) + .55 * (1 - v), 5.15 + 1.6 * v) for x in np.linspace(1, -1, 7)] for v in (0, 1)], 'plate', win=1., dens=1.4)
        s.light((0, 6.7, -1.2), 1.4, WARM, to=(0, 1, 0)); s.light((1.5, 6.7, -1.2), 1.2, WARM, to=(0, 1, 0)); s.light((-1.5, 6.7, -1.2), 1.2, WARM, to=(0, 1, 0))
        for x, z, h in ((-1.6, 7.2, 3.6), (1.3, 7.2, 5.2)):
            s.rod((x, -2.5, z - .3), (x, -2.5, z + h), [.13, .04], 'steel', seg=5)
            s.light((x, -2.5, z + h), 1.6, (1., .15, .06), kind=1, phase=.3 * x)
        with s.at(frame((3.2, -5, 3.6), (4.6, -6, 6.2))):
            s.rod((0, 0, 0), (0, 0, 1.4), .14, 'steel')
            t = np.linspace(0, 1.9, 7)
            s.lathe(np.column_stack([t, 1.4 + .24 * t ** 2]), 'plate', seg=18, flip=True); s.lathe(np.column_stack([t, 1.36 + .24 * t ** 2])[::-1], 'plate', seg=18, flip=True, dens=.5)
        for x in (4.9, -4.9):
            s.shed((x, -1, 1.2), .35)
    # round tanks behind the load, each in its cradle
    for y in (-37.5,):
        for sx in (1, -1):
            for sz in (1, -1):
                with s.at(at=(sx * 5.0, y, sz * 4.4)), s.same('tank'):
                    s.ball(3.5, 'tank', seg=22, rings=13)
                    s.tube([(3.58 * math.cos(q), 0, 3.58 * math.sin(q)) for q in np.linspace(0, TAU, 25)], .16, 'steel', seg=5, closed=True, dens=.5)
                s.rod((sx * a, y, sz * a), (sx * 3.4, y, sz * 3.1), .3, 'steel', seg=6)
    # engine block, radiators and four engines that swing a little
    s.box((9.5, 9, 8.6), 'plate', at=(0, -48.5, 0), n=3, hazard=1.)
    s.box((5.5, 5, 11.4), 'plate', at=(0, -48.5, 0), n=2)
    for sx in (1, -1):
        for q in range(2):
            G = [[(sx * (4.8 + 11.5 * u), -52.2 + 7 * v, (1.2 if q else -1.2) + (2.2 if q else -2.2) * u) for u in np.linspace(0, 1, 5)] for v in (0, 1)]
            s.grid(G, 'radiator', flip=sx > 0, dens=.8); s.grid(A(0, 0, .12) + np.array(G), 'radiator', flip=sx < 0, dens=.8)
            for v in (0, 1):
                s.tube([G[v][0], G[v][-1]], .15, 'steel', seg=5)
        s.light((sx * 16.4, -48.7, 3.4), 1.8, (.2, 1., .45) if sx > 0 else (1., .15, .06), kind=1, phase=.4)
    parts = []
    for i, (x, z) in enumerate(((2.7, 2.5), (-2.7, 2.5), (-2.7, -2.5), (2.7, -2.5))):
        with s.tag(part=i + 1), s.at(frame((x, -53, z), (x, -60, z))):
            s.ball(.95, 'steel', seg=12, rings=6)
            with s.same('bell'):
                t = np.linspace(0, 1, 9)
                pr = np.column_stack([.62 + 1.65 * t ** .62, .6 + 4.9 * t])
                s.lathe(pr, 'heat', seg=22, crease=70)
                with s.tag(hue=3):
                    s.lathe((pr - A(.09, 0))[::-1], 'dark', seg=22, crease=70)
                    s.disc(.75, 1.0, 'glow', seg=14)
                s.tube([(2.27 * math.cos(q), 2.27 * math.sin(q), 5.5) for q in np.linspace(0, TAU, 23)], .09, 'steel', seg=5, closed=True)
            for k in range(3):
                q = k * TAU / 3
                s.rod((1.7 * math.cos(q), 1.7 * math.sin(q), 0), (1.45 * math.cos(q), 1.45 * math.sin(q), 2.4), .13, 'pipe', seg=5)
            s.light((0, 0, 4.6), 2.5, (.50, .66, 1.), kind=4, to=(0, 0, 15))
            s.light((0, 0, 4.4), 2.6, (.40, .52, .85), kind=0, to=(0, 0, 1))
        parts.append(dict(at=[x, z, 53], axis=[1, 0, 0] if i % 2 else [0, 1, 0], sway=.07, rate=.35 + .06 * i))
    s.extra = dict(gain=20, parts=parts)
    s.finish(PAINT, reach=3, rays=24, quality=95, rdo=9)


if __name__ == '__main__':
    hauler()
