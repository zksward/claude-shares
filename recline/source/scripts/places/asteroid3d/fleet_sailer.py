"""The star sailer: a wooden ship under vast sails of gold film, lanterns along the rail, a heron at the bow."""
from fleetkit import *

GOLD, BRASS, OAK = A(.80, .50, .18), A(.62, .38, .14), A(.120, .056, .023)


def wood(c, base, w=.32, l=4.2, gloss=.42, seam=.012, dark=.35):
    d, r1, r2, u, v = c.cells(l, w, stagger='x')
    g = noise(np.column_stack([c.s + 40 * r1, c.t, c.c * 3.1]), (1.6, .05, 1), 4, .6)
    wave = noise(np.column_stack([c.s + 40 * r1, c.t + 9 * r2, c.c]), (3.2, .30, 1), 3)
    stain = noise(c.P, 3.1, 4, seed=2)
    k = c.line(np.minimum(v, w - v), seam)
    e = c.line(np.minimum(u, l - u), seam)
    k = np.maximum(k, e * .8)
    b = base * (.62 + .55 * r1)[:, None] * (.72 + .56 * g)[:, None] * (.8 + .4 * wave)[:, None]
    b = mix(b, b * A(1.25, 1.02, .75), r2) * (1.15 - dark * smooth(.4, .7, stain))[:, None]
    b *= (1 - .7 * k)[:, None]
    nail = c.fill(.022 - np.hypot(np.minimum(u, l - u) - .12, np.abs(v - w / 2) - w * .28)) * (c.tx < .05)
    return dict(base=mix(b, BRASS * .7, nail), h=-.012 * k + .003 * g + .006 * r1, rough=gloss + .22 * (g - .5) + .15 * (stain - .5), metal=nail)


def gild(c, tone=GOLD, rough=.26):
    n = noise(c.P, .35, 4, seed=3)
    return dict(base=tone * (.72 + .5 * n)[:, None], rough=rough + .25 * (n - .4), metal=1, h=.004 * n)


def hullside(c):
    """Planks, brass straps, a painted frieze of waves and moons between two gilded rails, and copper below."""
    o = wood(c, OAK * A(1.1, 1, .95))
    v = c.par('v0') + (c.par('v1') - c.par('v0')) * c.t / c.h    # 0 at the keel, 1 at the rail
    y = c.y
    under = v < .40
    # copper plates below, gone green at their seams
    d, r1, r2, _, _ = c.cells(1.3, .62)
    pat = smooth(.42, .72, noise(c.P, 1.1, 5, seed=6) + .25 * np.exp(-(d / .10) ** 2))
    cop = mix(A(.60, .27, .15) * (.7 + .5 * r1)[:, None], (.12, .30, .25), pat * .75)
    k = c.line(d, .012)
    for key, val in (('base', cop * (1 - .6 * k)[:, None]), ('h', -.008 * k + .01 * r2), ('rough', .30 + .4 * pat), ('metal', 1 - .8 * pat)):
        o[key] = np.where(under[:, None] if np.ndim(val) == 2 else under, val, o[key])
    # the frieze
    a, b = .72, .86
    m = c.fill((np.minimum(v - a, b - v)) * 9)
    u, w = y / 1.7, (v - a) / (b - a) * 2 - 1
    blue = mix((.010, .040, .085), (.016, .085, .12), noise(c.P, 1.2))
    f = u - np.floor(u) - .5
    curl = np.abs(np.hypot(f * 1.7, (w + .15) * 1.0) - .55 - .16 * np.arctan2(w + .15, f * 1.7) / math.pi)
    dots = np.hypot(f * 1.7 + .02, (w + .12)) - .16
    crest = np.abs(w - .78) ; foot = np.abs(w + .78)
    line = np.maximum.reduce([c.fill((.075 - curl) * .8), c.fill(-dots * .8), c.fill((.05 - crest) * .8), c.fill((.05 - foot) * .8)])
    fr = mix(blue, GOLD, line)
    o['base'] = mix(o['base'], fr, m)
    o['metal'] = o['metal'] * (1 - m) + line * m
    o['rough'] = o['rough'] * (1 - m) + (.32 - .06 * line) * m
    o['h'] = o['h'] * (1 - m) + .02 * line * m
    # brass ribs round the hull
    rib = np.abs(((y + 30) / 5.2) % 1 - .5) * 5.2
    q = c.fill(.13 - rib) * (v < .70)
    g = gild(c, BRASS)
    riv = np.hypot(rib - .0, ((c.t / .34) % 1 - .5) * .34) < .035
    o['base'] = mix(o['base'], g['base'] * (1 - .4 * riv)[:, None], q)
    o['metal'] = np.maximum(o['metal'], q)
    o['rough'] = o['rough'] * (1 - q) + g['rough'] * q
    o['h'] = o['h'] + .03 * q + .012 * riv * q
    # a row of round lit ports
    p = ((y + 31.7) / 2.6) % 1 - .5
    vv = (v - .605) / .4 * c.h * .4 / np.maximum(c.par('v1') - c.par('v0'), .1)
    r = np.hypot(p * 2.6, vv)
    on = (y > -17) & (y < 15)
    ring, pane = c.fill(.36 - r) * on, c.fill(.25 - r) * on
    o['base'] = mix(mix(o['base'], BRASS, ring), (.9, .74, .5), pane)
    o['metal'] = np.maximum(o['metal'], ring) * (1 - pane)
    o['rough'] = o['rough'] * (1 - pane) + .15 * pane
    o['h'] = o['h'] + .04 * ring - .06 * pane
    o['e'] = pane * (.55 + .4 * rnd(np.floor((y + 31.7) / 2.6), 3)) * (1 - .5 * c.line(p * 2.6, .02))
    return o


def deck(c):
    return wood(c, OAK * A(1.9, 2.1, 2.2), w=.24, l=5, gloss=.55, dark=.5)


def plain(c):
    return wood(c, OAK * 1.1, w=.6, l=6, gloss=.4)


def cabin(c):
    """Panelled walls with tall leaded windows."""
    o = wood(c, OAK * A(1.25, 1.1, 1), w=.22, l=2.4)
    n = np.maximum(np.round(c.w / 1.15), 1)
    u = (c.s / c.w * n) % 1 - .5
    x, z = u * c.w / n, c.t / c.h
    H = c.h
    arch = np.where(z > .62, np.hypot(x / .34, (z - .62) / .24) - 1, np.maximum(np.abs(x) / .34 - 1, (.24 - z) * 6)) * .34
    g = gild(c, GOLD)
    fr, pane = c.fill(.10 - arch) * (c.h > 1), c.fill(-arch) * (c.h > 1)
    lead = np.maximum(c.line(((x + z * H * .6) / .26 % 1 - .5) * .26, .013), c.line(((x - z * H * .6) / .26 % 1 - .5) * .26, .013)) * pane
    rail = c.fill(.07 - np.minimum(c.t, c.h - c.t))
    k = np.maximum(fr, rail)
    o['base'] = mix(o['base'], g['base'], k)
    o['base'] = mix(mix(o['base'], (.95, .74, .46), pane), (.04, .03, .02), lead * .9)
    o['metal'] = k * (1 - pane)
    o['rough'] = np.where(pane > .5, .15, o['rough'] * (1 - k) + g['rough'] * k)
    o['h'] = o['h'] + .05 * k - .05 * pane
    o['e'] = pane * (1 - lead) * (.72 + .25 * noise(c.P, 1.0)) * (.75 + .25 * z)
    return o


def feather(c):
    u, v = c.s / .22, c.t / .30
    row = np.floor(v)
    f = (u + .5 * (row % 2)) % 1 - .5
    g = v - row
    q = g - 1.6 * f * f
    g2 = gild(c, GOLD * A(1.05, 1.02, 1.0), .22)
    k = smooth(0, .3, q)
    g2['base'] = g2['base'] * (.55 + .5 * k)[:, None]
    g2['h'] = .03 * k
    return g2


def lamp(c):
    return dict(base=np.repeat(A([1., .80, .52]), c.n, 0), rough=.2, metal=1, e=.95)


def film(c):
    """Gold film in long gores, seams and battens; e says how much light it lets through, metal how solid it is."""
    n = np.maximum(np.round(c.w / 1.9), 1)
    u = c.s / c.w * n
    f = (u % 1 - .5) * c.w / n
    v = (c.t / 2.3) % 1 * 2.3
    k = c.line(np.abs(f) - c.w / n / 2, .022)
    k2 = c.line(np.minimum(v, 2.3 - v), .014)
    hem = c.fill(.16 - c.edge)
    P2 = np.column_stack([c.s, c.t, c.c])
    wr = noise(P2, (2.6, 6.5, 1), 3, .5, seed=1)
    cr = 1 - np.abs(noise(np.column_stack([c.s + .25 * c.t, c.t, c.c]), (.7, 3.4, 1), 3, .5, seed=5) - .5) * 2      # long fine creases
    panel = rnd(np.floor(u), np.floor(c.t / 2.3), c.c)
    b = mix((.86, .50, .15), (.92, .60, .23), panel) * (.72 + .5 * wr)[:, None]
    # a great pale sun and its rays, woven into the middle of the film
    x, z = c.s - c.w / 2, c.t - c.h * .52
    R = np.minimum(c.w, c.h) * .26
    r, a = np.hypot(x, z), np.arctan2(z, x)
    sun = c.par('sun')
    disc = np.maximum(c.fill(R * .46 - r), c.fill(np.minimum(r - R * .56, R * (.80 + .20 * (np.floor((a / TAU * 24)) % 2)) - r)) * c.fill((.24 - np.abs((a / TAU * 24) % 1 - .5)) * r * .26)) * sun
    b = mix(b, (.62, .24, .07), disc * .75)
    tr = (.10 + .75 * wr * wr + .22 * panel) * (1 - .35 * disc) * (1 - .65 * np.maximum(k, k2 * .7)) * (1 - .8 * hem)
    b = mix(b * (1 - .35 * np.maximum(k, k2))[:, None], (.55, .33, .12), hem)
    return dict(base=b, e=tr, metal=np.clip(.80 + .2 * np.maximum(np.maximum(k, k2), hem), 0, 1), rough=.30 + .25 * (wr - .5) + .1 * panel, h=.10 * wr + .012 * smooth(.88, 1, cr) + .012 * k + .02 * np.cos(f / (c.w / n) * TAU))


PAINT = dict(hull=hullside, deck=deck, plain=plain, cabin=cabin, gild=gild, brass=lambda c: gild(c, BRASS, .3), feather=feather, lamp=lamp, film=film, spar=lambda c: wood(c, OAK * A(1.5, 1.35, 1.2), w=.5, l=9), rope=lambda c: dict(base=(.32, .23, .13), rough=.8, metal=0))
WARM = (1., .58, .22)


# ---------- the hull's lines ----------
Y0, Y1 = -21.5, 20.0


def beam_at(y):                                                 # half the width at the rail
    t = (y - Y0) / (Y1 - Y0)
    return 5.0 * np.clip(1 - np.clip((t - .55) / .45, 0, 1) ** 2.4, 0, 1) ** .62 * (.80 + .20 * smooth(0, .3, t)) + .06


def rail_at(y):
    t = (y - Y0) / (Y1 - Y0)
    return 1.1 + 3.3 * np.clip((.42 - t) / .42, 0, 1) ** 1.8 + 2.6 * np.clip((t - .55) / .45, 0, 1) ** 2.0


def keel_at(y):
    t = (y - Y0) / (Y1 - Y0)
    return -4.9 + 2.1 * np.clip((.30 - t) / .30, 0, 1) ** 1.6 + 6.6 * np.clip((t - .70) / .30, 0, 1) ** 2.6


def side(y, v):
    """A point of the hull: v runs from the keel (0) to the rail (1)."""
    b, r, k = beam_at(y), rail_at(y), keel_at(y)
    x = b * (np.sin(np.clip(v / .62, 0, 1) * math.pi / 2) ** .78) * (1 - .13 * smooth(.62, 1, v))
    z = k + (r - k) * v ** 1.12
    return x, z


def hull(s):
    ys = np.r_[np.linspace(Y0, 12, 30), np.linspace(12, Y1, 14)[1:]]
    for sx in (1, -1):
        for v0, v1, m in ((0, .5, 7), (.5, 1, 7)):
            vs = np.linspace(v0, v1, m + 1)
            G = np.array([[(lambda q: (sx * q[0], y, q[1]))(side(y, v)) for y in ys] for v in vs])
            s.grid(G, 'hull', flip=sx < 0, v0=v0, v1=v1, dens=2)
        # rail, wales and gilded mouldings follow the same lines
        for v, r, m, q in ((1.0, .20, 'gild', 8), (.86, .12, 'gild', 6), (.72, .12, 'gild', 6), (.50, .16, 'plain', 6)):
            path = [(lambda q: (sx * (q[0] + .02), y, q[1]))(side(y, v)) for y in ys]
            s.tube(path, r, m, seg=q, dens=.7)
        # open rail above: posts and a brass handrail
        up = [(sx * side(y, 1)[0], y, side(y, 1)[1] + .95) for y in ys[:-2]]
        s.tube(up, .085, 'brass', seg=6, dens=.6)
        for j, y in enumerate(np.linspace(Y0 + .6, 17.5, 34)):
            x, z = side(y, 1)
            with s.same('post'), s.at(at=(sx * x, y, z)):
                s.lathe([(.06, 0), (.10, .3), (.05, .55), (.05, .95)], 'gild', seg=5, dens=.8)
    # keel, stem and rudder
    k = [(0, y, keel_at(y) - .12) for y in ys]
    s.tube(k, .26, 'brass', seg=6, dens=.6)
    st = curve([(0, 19.4, 1.4), (0, 20.4, 3.0), (0, 21.6, 4.3), (0, 23.4, 5.0)], 8)
    s.tube(st, np.linspace(.42, .30, 8), 'gild', seg=8)
    # decks: main, fore and after
    def floor(y0, y1, z, mat='deck', n=12, inset=.12):
        yy = np.linspace(y0, y1, n)
        G = np.array([[(x * (max(beam_at(y) * .92 - inset, .04)), y, z(y) if callable(z) else z) for x in np.linspace(-1, 1, 5)] for y in yy])
        s.grid(np.swapaxes(G, 0, 1), mat, flip=True)
    floor(-11.5, 11, .35)
    floor(11, 19.2, lambda y: min(rail_at(y) - .35, 9), n=9)
    floor(Y0 + .1, -11.5, lambda y: 1.95 + .02 * (-11.5 - y) * 8, n=7)
    s.box((8.6, .12, 1.7), 'cabin', at=(0, -11.5, 1.15), sides='Y', dens=1.3)
    s.box((5.6, .12, 1.1), 'plain', at=(0, 11, .85), sides='y')
    # the stern: a tall carved face with two rows of windows
    zb = keel_at(Y0)
    for z0, z1, w0, w1, lean in ((.2, 2.35, .83, .86, .5), (2.45, rail_at(Y0) + .9, .86, .74, .75)):
        w = beam_at(Y0)
        G = np.array([[(x * w * a, Y0 - .15 - lean * k - .5 * (1 - x * x), z0 + (z1 - z0) * k) for x in np.linspace(1, -1, 9)] for k, a in ((0, w0), (1, w1))])
        s.grid(G, 'cabin', dens=1.6, flip=True)
    lowface = np.array([[(x * side(Y0, v)[0], Y0 - .12 * (1 - x * x) * v, side(Y0, v)[1]) for x in np.linspace(1, -1, 7)] for v in np.linspace(.0, .78, 6)])
    s.grid(lowface, 'plain', flip=True)
    for z, w, y in ((.15, .86, -.72), (2.40, .90, -1.15), (rail_at(Y0) + .95, .80, -1.35)):
        W = beam_at(Y0) * w
        s.tube([(x * W, Y0 + y * (1 - .55 * abs(x) ** 2), z + .35 * (1 - x * x) * (z > 4)) for x in np.linspace(-1, 1, 11)], .17, 'gild', seg=6, caps=True, dens=.8)
    # a gilded sunburst over the stern
    with s.at(frame((0, Y0 - 1.6, rail_at(Y0) + 1.55), (0, Y0 - 2.6, rail_at(Y0) + 1.75))):
        s.ball(.42, 'gild', seg=12, rings=4, a=0, squash=.5)
        for k in range(13):
            with s.same('ray'), s.at(turn=(0, 0, k * 15)):
                l = 1.0 if k % 2 else 1.45
                s.patch([(.42, -.09, 0), (.42, .09, 0), (.42 + l, 0, 0), (.42, 0, .12)], [(0, 2, 3), (3, 2, 1), (0, 1, 2)][:2] + [(0, 1, 2)], [(0, 0), (.18, 0), (.09, l), (.09, 0)], 'gild')
    # stern lanterns
    for x, z, k in ((0, 7.3, 1.25), (-3.0, 6.4, 1), (3.0, 6.4, 1)):
        lantern(s, (x, Y0 - 1.9 - (.4 if x == 0 else 0), z), k, post=(x * .95, Y0 - .6, z - 1.7))
    for sx in (1, -1):
        for y in np.linspace(-9.5, 15, 8):
            x, z = side(y, 1)
            lantern(s, (sx * (x + .28), y, z + 1.25), .42)
    # deck house, hatch and wheel
    s.box((3.4, 4.6, 1.9), 'cabin', at=(0, 6.2, 1.3), sides='xXyY')
    roof = [[(x * 1.95, y, 2.25 + .55 * (1 - x * x)) for x in np.linspace(-1, 1, 7)] for y in (3.6, 8.8)]
    s.grid(roof, 'plain')
    s.box((2.4, 2.4, .4), 'plain', at=(0, -3.6, .55), sides='xXyYZ')
    with s.at(at=(0, -13.2, 3.1), turn=(90, 0, 0)):
        s.tube([(math.cos(a) * .55, math.sin(a) * .55, 0) for a in np.linspace(0, TAU, 17)], .05, 'brass', seg=5, closed=True)
        for k in range(4):
            a = k * math.pi / 4
            s.rod((-.75 * math.cos(a), -.75 * math.sin(a), 0), (.75 * math.cos(a), .75 * math.sin(a), 0), .03, 'plain', seg=4)
    s.rod((0, -13.2, 1.9), (0, -13.2, 3.1), .12, 'gild')
    # boats and barrels of a long voyage
    for x, y in ((-2.7, 1.0), (-2.2, .1), (2.7, -6), (2.9, 1.8), (2.1, 2.5)):
        with s.same('cask'), s.at(at=(x, y, .35)):
            s.lathe([(.36, 0), (.46, .5), (.36, 1.0), (0, 1.0)], 'plain', seg=9, crease=60)


def lantern(s, at, k, post=None):
    with s.at(at=at, size=k):
        with s.same('lantern'):
            s.lathe([(0, -.72), (.12, -.66), (.36, -.55), (.40, -.5)], 'gild', seg=8, crease=30)
            s.lathe([(.36, -.5), (.44, .35)], 'lamp', seg=8, crease=5, dens=.4)
            s.lathe([(.52, .35), (.40, .52), (.16, .78), (.07, .98), (0, 1.05)], 'gild', seg=8, crease=30)
        for j in range(4):
            with s.same('lantrib'), s.at(turn=(0, 0, 45 + 90 * j)):
                s.rod((.39, 0, -.52), (.48, 0, .38), .035, 'gild', seg=3)
        s.light((0, 0, -.05), 2.6 if k > .9 else 3.4, WARM, kind=2, phase=float(rnd(at[0], at[1])))
        s.shed((0, 0, -.05), 1.1 * k * k + .3)
    if post:
        s.tube(curve([post, (A(*post) + A(*at)) / 2 + A(0, .5, -.6), A(*at) - A(0, 0, .7 * k)], 6), .09, 'gild', seg=5)


def heron(s):
    """The figurehead: a heron leaning into the way ahead, neck drawn in an S, wings laid back along the bow."""
    with s.at(at=(0, 22.2, 4.5), turn=(-14, 0, 0), size=1.25):
        body = curve([(0, -1.5, -.6), (0, -.6, -.15), (0, .3, .2), (0, .95, .65), (0, 1.15, 1.25), (0, .85, 1.85), (0, 1.0, 2.4), (0, 1.45, 2.68)], 22)
        r = np.interp(np.linspace(0, 1, 22), [0, .16, .3, .45, .6, .8, .93, 1], [.08, .42, .50, .30, .17, .13, .17, .13])
        s.tube(body, r, 'feather', seg=12, caps=True, dens=1.5)
        s.tube(curve([(0, 1.35, 2.68), (0, 1.8, 2.70), (0, 2.75, 2.52)], 5), [.13, .085, .05, .03, .008], 'gild', seg=8)
        s.tube(curve([(0, 1.3, 2.80), (0, .9, 2.95), (0, .3, 2.80), (0, -.1, 2.5)], 7), [.05, .045, .04, .035, .03, .02, .005], 'gild', seg=5)       # crest
        for sx in (1, -1):
            for j in range(6):                                  # long flight feathers
                a = j / 5
                p = curve([(sx * .32, .35 - .1 * a, .45 - .10 * a), (sx * (.75 + .25 * a), -.6, .95 - .5 * a), (sx * (.95 + .25 * a), -2.0 + .3 * a, 1.05 - 1.1 * a), (sx * (.9 + .1 * a), -3.3 + .8 * a, .95 - 1.5 * a)], 7)
                w = np.array([.10, .26, .32, .32, .28, .18, .02])
                side_ = A(0, .25, 1.) / 1.03
                G = np.stack([p - side_ * w[:, None] * .5, p + A(sx * .05, 0, 0), p + side_ * w[:, None] * .5], 1)
                s.grid(G, 'feather', dens=1.2)
                s.grid(G - A(sx * .03, 0, 0), 'feather', dens=.6, flip=True)



# ---------- masts, sails and ropes ----------
def sail(s, a, b, c, d, belly, mat='film', n=11, m=9, sun=0, dirv=(0, 1, 0), hollow=.10):
    """Film between four corners: head left, head right, foot right, foot left; it fills towards dirv. Loose in the middle, held at the corners."""
    a, b, c, d = (A(*q) for q in (a, b, c, d))
    U, V = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m))
    U_, V_ = U[..., None], V[..., None]
    P = (d * (1 - U_) + c * U_) * (1 - V_) + (a * (1 - U_) + b * U_) * V_
    f = 4 * U * (1 - U) * (.30 + .70 * np.sin(np.pi * np.clip(V * .86 + .06, 0, 1)))
    P = P + A(*dirv) * (belly * f)[..., None]
    P[..., 2] += hollow * np.linalg.norm(c - d) * (4 * U * (1 - U)) * (1 - V) ** 2.2                # the foot is cut hollow
    ends = np.linalg.norm(P - (P[:, :1] * (1 - U_) + P[:, -1:] * U_), axis=-1)
    loose = np.clip(4 * U * (1 - U) * (1 - V ** 3) * 200, 0, 255).astype(int)
    w, h = np.linalg.norm(P[m // 2, -1] - P[m // 2, 0]) , np.linalg.norm(P[-1, n // 2] - P[0, n // 2])
    with s.tag(set=2):
        s.grid(P, mat, uv=np.stack([U * w, V * h], -1), lamp=loose, crease=80, sun=sun, dens=.75)


def rig(s):
    masts = [(-11.5, 1.9, 23.5, .84), (0.6, .3, 31.0, 1.0), (11.8, .8, 25.5, .88)]
    for i, (y, z0, top, k) in enumerate(masts):
        rake = -.035 * (1 - i)
        at = lambda z: (0, y + (z - z0) * rake, z)
        zs = np.linspace(z0, top + 2.6, 12)
        s.tube([at(z) for z in zs], np.linspace(.46, .10, 12) * k ** .3, 'spar', seg=10, dens=.7)
        for z in np.linspace(z0 + 2.5, top - 1, 6):
            with s.at(at=at(z)):
                s.lathe([(.50, -.15), (.54, 0), (.50, .15)], 'brass', seg=10, dens=.6) if z < top * .5 else None
        with s.at(at=at(top + 2.6)):
            s.ball(.26, 'gild', seg=8, rings=5)
        s.light(at(top + 3.0), 1.7, WARM, kind=2, phase=i * .3)
        # yards: each wider than the ship by far
        lv = [z0 + 3.6 * k, z0 + 12.6 * k, z0 + 20.0 * k, top + .6]
        half = [15.5 * k, 14.2 * k, 11.2 * k, 7.2 * k]
        for j in range(4):
            z, w = lv[j], half[j]
            ya = at(z)[1] + .55
            s.tube([(x * w, ya - .5 * abs(x) ** 2, z + .55 * x * x) for x in np.linspace(-1, 1, 9)], .20 * (1 - .75 * np.abs(np.linspace(-1, 1, 9)) ** 2) + .02, 'spar', seg=6, caps=False, dens=.6)
            for sx in (1, -1):
                with s.at(at=(sx * w, ya - .5, z + .55)):
                    with s.same('yardend'):
                        s.ball(.17, 'gild', seg=6, rings=4)
                if j == 0:
                    s.light((sx * (w + .1), ya - .5, z + .35), 1.1, WARM, kind=2, phase=i * .2 + sx * .1)
            if j:
                w0, z_ = half[j - 1], lv[j - 1]
                y0 = at(z_)[1] + .5
                sail(s, (-w * .97, ya - .45, z + .35), (w * .97, ya - .45, z + .35), (w0 * .97, y0 - .45, z_ + .75), (-w0 * .97, y0 - .45, z_ + .75), 3.4 * k * (1.1 - .2 * j), sun=float(j == 1 and i == 1 or j == 2 and i != 1), n=13)

        for j in range(4):
            for sx in (1, -1):
                s.rod(at(min(lv[j] + 5.0 * k, top + 2)), (sx * half[j] * .96, at(lv[j])[1] + .1, lv[j] + .55), .035, 'rope', seg=3, dens=.05)
        # shrouds with ratlines down to the rail
        for sx in (1, -1):
            foot = []
            for q in range(4):
                yy = y - 1.8 + q * 1.05
                xx, zz = side(np.clip(yy, Y0, Y1 - 1), 1)
                foot.append(A(sx * (xx + .1), yy, zz + .1))
                s.rod(foot[-1], at(z0 + 12.2 * k), .045, 'rope', seg=3, dens=.05)
            tip = A(*at(z0 + 12.2 * k))
            for h in np.linspace(.12, .86, 11):
                s.rod(foot[0] * (1 - h) + tip * h, foot[-1] * (1 - h) + tip * h, .03, 'rope', seg=3, dens=.05)
    # stays from mast to mast and out along the bowsprit
    tip = (0, 34.5, 10.2)
    s.tube([(0, 17.5, 4.7), (0, 26, 7.3), tip], [.42, .30, .10], 'spar', seg=8, dens=.7)
    with s.at(at=tip):
        s.ball(.22, 'gild', seg=8, rings=5)
    s.light(tip, 1.5, WARM, kind=2, phase=.7)
    for a, b in (((0, 11.8, 26), tip), ((0, 11.8, 18), (0, 27, 7.7)), ((0, .6, 32), (0, 11.8, 24)), ((0, .6, 20), (0, 11.8, 3)), ((0, -11.7, 25), (0, .6, 27)), ((0, -12.3, 25), (0, Y0 - .5, 6.2)), (tip, (0, 20.2, 2.5))):
        s.rod(a, b, .045, 'rope', seg=3, dens=.05)
    # three-cornered headsails
    for a, b, c, q in (((0, 14.0, 23.3), (0, 33.2, 10.6), (.1, 16.5, 8.9), 2.0), ((0, 13.2, 17.6), (0, 26.2, 8.0), (.1, 14.6, 6.0), 1.4)):
        U, V = np.meshgrid(np.linspace(0, 1, 9), np.linspace(0, 1, 9))
        P = A(*a) * V[..., None] + (1 - V[..., None]) * (A(*c) * (1 - U[..., None]) + A(*b) * U[..., None])
        P[..., 0] += q * 4 * U * (1 - U) * (1 - V) * np.sqrt(V + .1) * 1.3
        w, h = np.linalg.norm(A(*b) - A(*c)), a[2] - c[2]
        with s.tag(set=2):
            s.grid(P, 'film', uv=np.stack([w * (.5 + (U - .5) * (1 - V * .96)), V * h], -1), lamp=np.clip(27 * U * (1 - U) * (1 - V) * V * 160, 0, 255).astype(int), crease=80, dens=.75)
    # the aftermost sail on its own boom
    s.tube([(0, -12.0, 5.0), (0, -26.5, 6.6)], [.24, .10], 'spar', seg=6)
    s.tube([(0, -12.1, 16.5), (0, -23.5, 22.5)], [.20, .08], 'spar', seg=6)
    sail(s, (0, -12.6, 16.3), (0, -23.2, 22.0), (0, -26.0, 7.0), (0, -12.6, 5.6), 1.5, dirv=(1, 0, 0), sun=1, hollow=.02)
    # wings of film out to both sides below: she sails on light, not on water
    for sx in (1, -1):
        root = [(sx * 4.6, 6.5, -1.6), (sx * 4.7, -7.5, -1.6)]
        spars = [(root[0], (sx * 21, 1.5, -10.5)), ((sx * 4.8, 1.8, -1.7), (sx * 23, -5.2, -11.2)), ((sx * 4.8, -2.8, -1.7), (sx * 21.5, -11.8, -10.6)), (root[1], (sx * 16.5, -17, -8.6))]
        for a, b in spars:
            s.tube(curve([a, (A(*a) + A(*b)) / 2 + A(0, 0, 1.3), b], 7), np.linspace(.26, .07, 7), 'spar', seg=6, dens=.6)
            with s.at(at=b):
                with s.same('yardend'):
                    s.ball(.17, 'gild', seg=6, rings=4)
        for q in range(3):
            (a, b), (c, d) = spars[q], spars[q + 1]
            U, V = np.meshgrid(np.linspace(0, 1, 7), np.linspace(.04, .97, 9))
            pa, pc = (curve([m, (A(*m) + A(*n)) / 2 + A(0, 0, 1.3), n], 9) for m, n in ((a, b), (c, d)))
            vv = np.linspace(.04, .97, 9)
            f = lambda p: np.stack([np.interp(vv, np.linspace(0, 1, 9), p[:, i]) for i in range(3)], 1)
            P = f(pa)[:, None] * (1 - U[..., None]) + f(pc)[:, None] * U[..., None]
            sag = 4 * U * (1 - U)
            P[..., 2] -= 1.0 * sag * V
            P[..., :2] -= (P[..., :2] - P[0, 3, :2]) * (.10 * sag * V ** 3)[..., None]
            w, h = np.linalg.norm(P[5, -1] - P[5, 0]), np.linalg.norm(P[-1, 3] - P[0, 3])
            with s.tag(set=2):
                s.grid(P, 'film', uv=np.stack([w / 2 + (U - .5) * np.linalg.norm(P[:, -1:] - P[:, :1], axis=-1), V * h], -1), lamp=np.clip(sag * V * 190, 0, 255).astype(int), crease=80, dens=.75)


def sailer():
    s = Ship('sailer', 70, res=2048, res_n=768)
    hull(s)
    heron(s)
    rig(s)
    s.extra = dict(gain=3.2)
    s.finish(PAINT, reach=2.0, rays=24, quality=110, rdo=9)


if __name__ == '__main__':
    sailer()
