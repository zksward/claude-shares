"""The courier: a quick little two-seater, enamel red and cream with chrome, two pilots under a glass bubble."""
from fleetkit import *

RED, CREAM, CHROME, TEAL = A(.30, .012, .010), A(.56, .47, .33), A(.80, .78, .74), A(.02, .16, .17)
Y0, Y1 = -5.4, 6.6


def width(y):
    t = np.clip((y - Y0) / (Y1 - Y0), 0, 1)
    return 1.75 * np.sin(np.clip(t ** .80, 0, 1) * math.pi) ** .62 * (1 - .10 * t) + .42 * (1 - t) ** 3


def body_pt(y, a):
    """a: 0 below, .25 right, .5 on top."""
    w = width(y)
    th = a * TAU
    x, z = 1.16 * w * math.sin(th), -w * math.cos(th) * (.86 if a < .25 or a > .75 else .92)
    return A(x, y, z)


CY, CX, CL = 2.35, .92, 1.75                                    # the open cockpit: an ellipse on the back


def back(x, y):
    w = width(y)
    return w * .92 * math.sqrt(max(1 - (x / 1.16 / w) ** 2, 0))


def rim(k=1., n=48):
    return [(CX * k * math.cos(q), CY + CL * k * math.sin(q), back(CX * k * math.cos(q), CY + CL * k * math.sin(q))) for q in np.linspace(0, TAU, n + 1)]


def enamel(c, col, gloss=.13):
    n = noise(c.P, 1.2, 4, seed=1)
    peel = noise(c.P, .06, 2, seed=2)
    st = noise(np.column_stack([c.y, c.x * 6, c.z * 6]), (3.2, .8, .8), 4, seed=3)
    b = col * (.95 + .10 * n)[:, None]
    grime = smooth(.55, .85, st) * .35
    return dict(base=mix(b, (.10, .07, .05), grime), rough=gloss + .10 * n + .5 * grime, metal=np.zeros(c.n, 'f4'), h=.0004 * peel)


def chrome(c):
    n = noise(c.P, .5, 5, seed=3)
    return dict(base=CHROME * (.80 + .2 * n)[:, None], rough=.08 + .22 * smooth(.5, .8, n), metal=1)


def chip(c, o, d, amount=.80):
    """Paint worn off along seams and edges, down to bright metal."""
    k = c.fill((noise(c.P, .16, 4, .7, seed=9) + .16 * np.exp(-(d / .03) ** 2) - amount) * .25)
    o['base'] = mix(o['base'], (.22, .20, .18), k)
    o['metal'] = np.maximum(o['metal'], k * .4)
    o['rough'] = o['rough'] * (1 - k) + .45 * k
    o['h'] = o['h'] - .002 * k
    return o


def seams(c, o, ys, extra=None):
    d = np.min([np.abs(c.y - y) for y in ys], 0)
    if extra is not None:
        d = np.minimum(d, extra)
    k = c.line(d, .010)
    o['base'] = o['base'] * (1 - .8 * k)[:, None]
    o['h'] = o['h'] - .010 * k
    o['rough'] = o['rough'] + .3 * k
    u = (c.s / .16) % 1 - .5
    r = np.hypot(u * .16, d - .055)
    q = c.fill(.014 - r)
    o['base'] = mix(o['base'], CHROME * .7, q)
    o['metal'] = np.maximum(o['metal'], q)
    o['h'] = o['h'] + .004 * q
    return chip(c, o, d)


def skin(c):
    """Red above, cream below, parted by a chrome-edged wave that sweeps up to the tail; a small swallow on the nose."""
    zz = c.z - (.10 + .75 * smooth(1.0, -5.0, c.y) - .25 * smooth(3, 6.4, c.y))
    o = enamel(c, mix(CREAM, RED, c.fill(zz)))
    band = c.fill(.085 - np.abs(zz + .22))
    o['base'] = mix(o['base'], TEAL, band)
    o = seams(c, o, [-3.9, -1.9, .35, 4.45, 5.6])
    line = c.fill(.032 - np.abs(zz))
    o['base'], o['metal'], o['rough'], o['h'] = mix(o['base'], CHROME, line), np.maximum(o['metal'] * (1 - line), line), o['rough'] * (1 - line) + .1 * line, o['h'] + .012 * line
    # portholes along the cabin
    dots = np.full(c.n, 9., 'f4')
    for y in (-2.9, -2.25, -1.6, -.95, -.3):
        dots = np.minimum(dots, np.hypot(c.y - y, c.z - .20 - .06 * (y < 9)))
    side = np.abs(c.N[:, 0]) > .5
    fr, pane = c.fill(.20 - dots) * side, c.fill(.145 - dots) * side
    o['base'] = mix(mix(o['base'], CHROME, fr), (1., .78, .48), pane)
    o['metal'], o['rough'], o['h'] = np.maximum(o['metal'], fr), o['rough'] * (1 - fr) + .12 * fr, o['h'] + .02 * fr - .03 * pane
    o['e'] = pane * .75
    # a crescent moon and three small stars in cream on both cheeks
    u, v = c.y - 4.95, c.z - .30
    moon = np.minimum(.24 - np.hypot(u, v), np.hypot(u + .10, v - .05) - .19)
    for k, (a, b, q) in enumerate(((-.42, .06, .055), (-.66, .10, .042), (-.86, .15, .032))):
        t = np.arctan2(v - b, u - a)
        moon = np.maximum(moon, q * (.62 + .38 * np.cos(t * 4)) * 1.35 - np.hypot(u - a, v - b))
    k = c.fill(moon) * side
    o['base'], o['metal'] = mix(o['base'], CREAM * 1.1, k), o['metal'] * (1 - k)
    return o


def plain(col):
    def f(c):
        o = enamel(c, col)
        return chip(c, o, c.edge, .80)
    return f


def fin(c):
    o = enamel(c, mix(RED, CREAM, c.fill(np.abs(c.t / c.h - .62) * -1 * c.h + .09 * c.h)))
    k = c.line(np.abs(c.t / c.h - .12) * c.h, .008)
    o['base'] = o['base'] * (1 - .7 * k)[:, None]
    return chip(c, o, c.edge, .80)


def glow(c):
    r = np.hypot(c.s - c.w / 2, c.t - c.h / 2) / (c.w / 2)
    v = .5 + .5 * np.cos(np.arctan2(c.t - c.h / 2, c.s - c.w / 2) * 16)
    return dict(base=mix((1, 1, 1), (.62, .80, 1.), smooth(0, 1, r)), rough=.4, metal=1, e=(1 - .45 * smooth(.3, 1, r)) * (1 - .35 * v * (r > .35)))


def dark(c):
    n = noise(c.P, .2, 4)
    return dict(base=(.045, .042, .04) * (.7 + .6 * n)[:, None], rough=.5, metal=.6, h=.002 * n)


def one(col, rough=.6, metal=0., e=0.):
    return lambda c: dict(base=A(*col) * (.8 + .4 * noise(c.P, .06, 3))[:, None], rough=rough, metal=metal, e=e, h=.002 * noise(c.P, .03, 3))


def heat(c):
    k = np.clip(c.t / c.h, 0, 1)
    n = noise(c.P, .3, 4)
    b = mix(mix((.55, .52, .50), (.50, .36, .20), smooth(.2, .55, k + .3 * (n - .5))), (.16, .17, .30), smooth(.6, .95, k + .3 * (n - .5)))
    return dict(base=b, rough=.22 + .2 * n, metal=1, h=.001 * n - .006 * c.line(((c.t / .22) % 1 - .5) * .22, .012))


def leather(c):
    quilt = np.abs(np.sin(c.s * 9)) * np.abs(np.sin(c.t * 14))
    return dict(base=A(.14, .055, .025) * (.6 + .6 * quilt)[:, None], rough=.5, metal=0, h=.02 * quilt)


PAINT = dict(leather=leather, skin=skin, red=plain(RED), cream=plain(CREAM), chrome=chrome, fin=fin, glow=glow, dark=dark, heat=heat, suit=one((.30, .17, .07)), suit2=one((.05, .12, .15)), helm=one((.75, .66, .5), .25), helm2=one((.62, .20, .05), .25), face=one((.50, .27, .17), .55), scarf=one((.62, .05, .03), .8), goggle=one((.75, .55, .25), .15, 1.), wood=one((.26, .12, .05), .4), dial=one((1., .75, .4), .3, 1., .6), glass=lambda c: dict(base=(.5, .5, .5)))


def pilot(s, x, y, z, k, turn, suit, helm):
    with s.at(at=(x, y, z), turn=(0, 0, turn), size=k):
        s.lathe([(.18, -.45), (.24, -.15), (.23, .02), (.09, .13), (.075, .20)], suit, seg=10, crease=70)
        s.tube([(.09 * math.cos(a), .09 * math.sin(a), .16 + .02 * math.sin(a * 2)) for a in np.linspace(0, TAU, 9)], .05, 'scarf', seg=6, closed=True)
        s.tube(curve([(.05, -.10, .15), (.14, -.32, .19), (.10, -.55, .27)], 5), [.05, .055, .05, .045, .02], 'scarf', seg=5)
        with s.at(at=(0, 0, .33)):
            s.ball(.125, 'face', seg=12, rings=7)
            with s.at(at=(0, -.018, .012)):
                s.ball(.150, helm, seg=14, rings=7, a=-12)
            for sx in (1, -1):
                with s.at(frame((sx * .05, .10, .055), (sx * .06, .2, .06))):
                    s.lathe([(.042, 0), (.042, .035), (.030, .04), (0, .036)], 'goggle', seg=9, crease=40)
                with s.at(at=(sx * .14, -.01, -.02), turn=(0, 90 * sx, 0)):
                    s.lathe([(.05, 0), (.045, .03), (0, .035)], 'goggle', seg=8)
        for sx in (1, -1):
            s.tube(curve([(sx * .20, 0, .02), (sx * .27, .14, -.16), (sx * .13, .36, -.12)], 6), [.075, .07, .062, .055, .05, .04], suit, seg=7, caps=True)


def courier():
    s = Ship('courier', 14, res=2048, res_n=1024)
    ys = np.r_[np.linspace(Y0, .3, 16), np.linspace(.3, 4.4, 24)[1:], np.linspace(4.4, Y1, 11)[1:]]
    for a0, a1, m in ((0, .25, 8), (.25, .5, 18)):
        for sx in (1, -1):
            G = np.array([[body_pt(y, a) * A(sx, 1, 1) for y in ys] for a in np.linspace(a0, a1, m + 1)])
            n_, m_ = G.shape[:2]
            P, uv = G.reshape(-1, 3), np.stack([G[..., 1] - Y0, np.repeat(np.linspace(a0, a1, m + 1)[:, None], m_, 1) * 9.5], -1).reshape(-1, 2)
            e = 1 - ((P[:, 1] - CY) / CL) ** 2 - (P[:, 0] / CX) ** 2
            e[P[:, 2] < 0] = -9
            for i in np.nonzero((e > 0) & (e < .30))[0]:             # corners just inside the opening move out to its edge
                k = 1 / math.sqrt(1 - e[i])
                x, y = P[i, 0] * k, CY + (P[i, 1] - CY) * k
                P[i] = x, y, back(x, y)
            i = np.arange((n_ - 1) * m_).reshape(n_ - 1, m_)[:, :-1].ravel()
            F = np.vstack([np.column_stack([i, i + 1, i + m_ + 1]), np.column_stack([i, i + m_ + 1, i + m_])])
            s.patch(P, F[~(e[F] > 0).all(1)], uv, 'skin', flip=sx < 0, crease=45, dens=1.1)
    # the cockpit's leather tub and its chrome sill
    R0 = np.array(rim())
    mid = lambda k, z: np.column_stack([R0[:, 0] * k, CY + (R0[:, 1] - CY) * k, np.full(len(R0), z)])
    s.grid([R0, mid(.93, .70), mid(.80, .46), mid(.02, .42)], 'leather', crease=70, flip=False, dens=.7)
    s.tube(R0 + A(0, 0, .015), .045, 'chrome', seg=7, closed=True)
    # nose: a chrome cone with a slender probe
    w = width(Y1)
    with s.at(frame((0, Y1 - .55, 0), (0, 9, 0))):
        r = width(Y1 - .55)
        s.lathe([(r * 1.10, -.05), (r * 1.16, .05), (r * 1.0, .16), (r * .62, .55), (r * .30, .80), (.09, .92), (.05, 1.0), (.035, 1.7), (.07, 1.76), (.07, 1.86), (0, 1.92)], 'chrome', seg=24, crease=35)
        s.light((0, .1, 1.62), .22, (.5, .30, .12))
    # glass bubble and its frame
    def dome(q, h, k=1.):                                       # q round the sill, h from the sill (0) to the top (90 degrees)
        x, y = CX * math.cos(q) * math.cos(h), CY + CL * math.sin(q) * math.cos(h)
        z = back(CX * math.cos(q), CY + CL * math.sin(q))
        return A(x, y, z + (2.18 - z) * math.sin(h) ** .9) * k + A(0, CY, 1.1) * (1 - k)
    with s.tag(set=1):
        s.grid([[dome(q, h) for q in np.linspace(0, TAU, 33)] for h in np.linspace(0, math.pi / 2, 10)], 'glass', dens=.05, crease=80)
    arch = np.linspace(0, math.pi / 2, 9)
    for q in (.62, -.62):
        s.tube([dome(q, h, 1.01) for h in arch] + [dome(math.pi - q, h, 1.01) for h in arch[::-1][1:]], .026, 'chrome', seg=5)
    s.tube([dome(math.pi / 2, h, 1.01) for h in arch] + [dome(-math.pi / 2, h, 1.01) for h in arch[::-1][1:]], .022, 'chrome', seg=5)
    # seats, dashboard, stick, pilots: one a little taller than the other
    for y in (1.55, 2.75):
        s.box((.62, .14, .80), 'wood', at=(0, y - .28, .75))
        s.tube([(-.31, y - .28, 1.15), (.31, y - .28, 1.15)], .08, 'suit', seg=6, caps=True)
    s.box((1.0, .10, .34), 'wood', at=(0, 3.62, .88))
    for x in (-.28, 0, .28):
        with s.at(frame((x, 3.565, .92), (x, 3.0, .98))):
            s.disc(.085, 0, 'dial', seg=10)
    s.shed((0, 3.40, 1.0), .012); s.shed((0, 1.9, .65), .012)
    pilot(s, 0, 2.78, 1.08, 1.12, 0, 'suit', 'helm')
    pilot(s, 0, 1.58, 1.20, 1.0, -28, 'suit2', 'helm2')
    # stub wings, engines in long pods at their tips
    for sx in (1, -1):
        for f in (1, -1):
            rows = []
            for u in np.linspace(0, 1, 6):
                x = 1.35 + 2.05 * u
                yb, yf = -3.6 - .55 * u, .55 - 2.1 * u
                th = .17 * (1 - .45 * u)
                rows.append([(sx * x, yb + (yf - yb) * q, -.28 + .20 * u + f * th * math.sqrt(max(q * (1 - q), 0)) * 2 * (1.15 - .5 * q)) for q in (0, .06, .25, .5, .75, .94, 1)])
            s.grid(rows, 'fin', flip=(f > 0) == (sx > 0), crease=60)
        with s.at(at=(sx * 3.55, -4.9, -.08)), s.at(frame((0, 0, 0), (0, 1, 0))):
            with s.same('pod'):
                s.lathe(np.vstack([[(.40, .55), (.50, .9)], curve([(.52, .95), (.60, 1.8), (.56, 3.0), (.42, 4.0)], 9)]), 'red', seg=20, crease=40)
                s.lathe([(.54, .85), (.57, .92), (.52, 1.0)], 'chrome', seg=20)
                s.lathe([(.43, 3.96), (.47, 4.05), (.44, 4.16), (.36, 4.18), (.34, 3.95)], 'chrome', seg=20, crease=50)
                s.lathe([(.35, 4.0), (.30, 4.2), (.20, 4.42), (.08, 4.72), (0, 4.95)], 'chrome', seg=16, crease=60)
                s.lathe([(.44, -.02), (.47, .02), (.42, .35), (.40, .58)], 'heat', seg=20, crease=50)
                with s.tag(hue=3):
                    s.lathe([(.44, -.02), (.36, .28), (.27, .42)][::-1], 'dark', seg=20, flip=False)
                    s.disc(.28, .40, 'glow', seg=16, down=True)
                for k in range(3):
                    with s.at(turn=(0, 0, 90 + 120 * k)):
                        P = [(.46, 0, .75), (1.02, 0, -.05), (.98, 0, .55), (.55, 0, 2.0)]
                        for f in (1, -1):
                            s.patch([np.array(p) + A(0, .03 * f * (1 if i in (0, 3) else .3), 0) for i, p in enumerate(P)], [(0, 1, 2), (0, 2, 3)], [(p[0], p[2]) for p in P], 'cream', flip=f < 0)
            s.light((0, 0, .1), .62, (.36, .66, 1.), kind=4, to=(0, 0, -3.4))
            s.light((0, 0, .02), .9, (.30, .55, 1.), kind=0, to=(0, 0, -1))
            s.shed((0, 0, -.2), .05)
        s.light((sx * 4.05, -3.2, -.08), .55, (.2, 1., .45) if sx > 0 else (1., .14, .06), kind=1, phase=.25 * sx)
        s.light((sx * .555, 5.88, -.41), .55, (1., .80, .55), to=(0, 1, 0))
        with s.at(frame((sx * .55, 5.75, -.40), (sx * .62, 7, -.45))):
            with s.same('headlamp'):
                s.lathe([(.05, -.35), (.17, -.12), (.19, .06), (.16, .08)], 'chrome', seg=12)
                s.disc(.165, .075, 'dial', seg=12)
    # a tall swept tail with a lamp on top, and the main nozzle
    for f in (1, -1):
        rows = []
        for u in np.linspace(0, 1, 7):
            z = .62 + 2.35 * u ** .95
            yb, yf = -5.1 - 1.0 * u ** 1.4, -1.7 - 3.0 * u ** .8
            th = .13 * (1 - .6 * u)
            rows.append([(f * th * 2 * math.sqrt(max(q * (1 - q), 0)) * (1.15 - .5 * q), yb + (yf - yb) * q, z) for q in (0, .06, .25, .5, .75, .94, 1)])
        s.grid(rows, 'fin', flip=f < 0, crease=60)
    with s.at(at=(0, -5.75, 3.0)):
        s.ball(.09, 'chrome', seg=8, rings=5)
    s.light((0, -5.9, 3.05), .8, (1., .55, .2), kind=1, phase=.5)
    with s.at(frame((0, Y0 + .1, 0), (0, Y0 - 2, 0))):
        r = width(Y0)
        s.lathe([(r * 1.05, -.3), (r * 1.16, -.1), (r * 1.10, .05), (r * .82, .15), (r * .74, .45), (r * .80, .75)], 'heat', seg=24, crease=35)
        with s.tag(hue=3):
            s.lathe([(r * .80, .75), (r * .60, .3)], 'dark', seg=24)
            s.disc(r * .62, .32, 'glow', seg=16)
        s.light((0, 0, .5), .42, (.36, .66, 1.), kind=4, to=(0, 0, 2.2))
    # small things: door handle rail, aerials, a mail sack strapped behind the canopy
    s.tube(curve([(-.40, -.2, 1.62), (-.40, -.9, 1.78), (-.36, -1.9, 1.60)], 7), .022, 'chrome', seg=4)
    s.tube(curve([(.40, -.2, 1.62), (.40, -.9, 1.78), (.36, -1.9, 1.60)], 7), .022, 'chrome', seg=4)
    s.rod((0, -.6, 1.4), (.0, -1.5, 3.0), [.03, .008], 'chrome', seg=5)
    s.light((0, -1.5, 3.0), .35, (1., .16, .07), kind=1, phase=.1)
    s.extra = dict(gain=3)
    s.finish(PAINT, reach=.7, rays=32, quality=170, rdo=5)


if __name__ == '__main__':
    courier()
