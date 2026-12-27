"""The liner: pearl and brass, a long hull under a glass-roofed garden, pipes rising like an organ towards the stern, a slowly turning ring."""
from fleetkit import *

PEARL, BRASS, NAVY = A(.27, .255, .23), A(.74, .49, .20), A(.018, .035, .075)
Y0, Y1 = -78., 95.


def shape(y):
    """Half width, height above and depth below the middle line."""
    t = (y - Y0) / (Y1 - Y0)
    nose = np.clip(1 - np.clip((t - .62) / .38, 0, 1) ** 2.3, 0, 1) ** .72
    tail = .62 + .38 * smooth(0, .30, t)
    w = 8.6 * nose * tail + .05
    up = (8.4 * nose * tail + .05) * (1 - .10 * smooth(.5, .9, t))
    dn = 7.4 * nose ** .9 * (.70 + .30 * smooth(0, .22, t)) + .05
    return w, up, dn


def ring_pt(y, a):
    """A hull with a flat-sided, ship-like section: a runs round from the keel (0) by the right side (.25) to the back (.5)."""
    w, u, d = shape(y)
    th = a * TAU
    s, c = np.sin(th), -np.cos(th)
    p = 2.7
    k = (np.abs(s) ** p + np.abs(c) ** p) ** (-1 / p)
    return np.array([w * k * s, y, (u if c > 0 else d) * k * c + 3.2 * smooth(30, 95, y)])


def pearl(c, base=PEARL, scale=1.):
    """Enamel plates with hair seams, nacre sheen, streaks along the way it flies."""
    d, r1, r2, u, v = c.cells(5.2 * scale, 2.1 * scale)
    fine = c.line(d, .025 * scale)
    n = noise(c.P, 6, 4, seed=1)
    st = noise(np.column_stack([c.y, c.x * 5, c.z * 5]), (14, 2.2, 2.2), 4, seed=2)
    b = base * (.74 + .30 * r1 + .20 * (n - .5))[:, None] * mix((1.03, 1., .96), (.95, .99, 1.05), smooth(.3, .7, noise(c.P, 9, 3, seed=5)))
    b = b * (1 - .55 * fine)[:, None] * (1 - .30 * smooth(.52, .85, st))[:, None]
    chip = c.fill((noise(c.P, .7, 4, .7, seed=9) - .80) * .6) * np.exp(-(d / .25) ** 2)
    b = mix(b, (.30, .28, .25), chip * .8)
    return dict(base=b, rough=.27 + .16 * r2 + .2 * (st - .4) + .3 * fine, metal=.0 + .7 * chip, h=-.03 * fine + .006 * r1)


def brass(c):
    n = noise(c.P, 1.6, 5, seed=3)
    s = noise(np.column_stack([c.s, c.t, c.c]), (.25, 7, 1), 3, seed=4)
    j = c.line(((c.t / 3.1) % 1 - .5) * 3.1, .03)
    return dict(base=mix(BRASS, (.45, .25, .11), smooth(.45, .85, n) * .7) * (.80 + .35 * s)[:, None] * (1 - .5 * j)[:, None], rough=.20 + .28 * n + .12 * (s - .5), metal=1, h=-.02 * j)


def windows(c, o, mask, s, t, pitch, w, h, seed=0, arch=True, fr=.07, lit=.86):
    """Cuts a row of warm windows into what is already painted. s along the row, t from the row's middle."""
    i = np.floor(s / pitch)
    x = (s / pitch - i - .5) * pitch
    if arch:
        d = np.where(t > h / 2 - w / 2, np.hypot(x, t - h / 2 + w / 2) - w / 2, np.maximum(np.abs(x) - w / 2, -t - h / 2))
    else:
        d = np.maximum(np.abs(x) - w / 2, np.abs(t) - h / 2)
    r1, r2 = rnd(i, seed), rnd(i, seed + 5)
    pane, frame_ = c.fill(-d) * mask, c.fill(fr - d) * mask
    o['base'] = mix(mix(o['base'], BRASS * .9, frame_), mix((.25, .19, .115), (.25, .165, .085), r2), pane)
    o['metal'] = np.maximum(o['metal'], frame_) * (1 - pane)
    o['rough'] = o['rough'] * (1 - pane) + .14 * pane
    o['h'] = o['h'] + .05 * frame_ - .10 * pane
    curtain = .72 + .28 * np.cos(np.clip(t / h + .5, 0, 1) * 2.2)
    o['e'] = np.maximum(o.get('e', np.zeros(c.n, 'f4')), pane * np.where(r1 < lit, .28 + .62 * r2 ** 1.5, .03) * curtain)
    return o


def hullskin(c):
    o = pearl(c)
    y, z = c.y, c.z - 3.2 * smooth(30, 95, c.y)
    wid = shape(y)[0]
    sidey = np.abs(c.N[:, 0]) > .5
    # navy boot below, a brass line, and a long brass comet along the side
    low = c.fill(-5.0 - z)
    o['base'] = mix(o['base'], NAVY * (.7 + .5 * noise(c.P, 3))[:, None], low * .97)
    for z0, w in ((-4.8, .20), (6.25, .16), (-.62, .07), (3.9, .07)):
        k = c.fill(w - np.abs(z - z0)) * (np.abs(c.N[:, 2]) < .97)
        b = brass(c)
        o['base'], o['metal'], o['rough'], o['h'] = mix(o['base'], b['base'], k), np.maximum(o['metal'] * (1 - k), k), o['rough'] * (1 - k) + b['rough'] * k, o['h'] + .05 * k
    # rows of cabins, larger windows on the promenade row, small ports low down
    on = sidey & (wid > 3.2)
    for z0, p, w, h, y0, y1, sd in ((5.05, 1.75, .70, 1.25, -66, 66, 1), (2.75, 1.55, .62, .95, -70, 74, 2), (.75, 1.55, .62, .95, -72, 78, 3), (-1.55, 1.95, .55, .55, -74, 80, 4), (-3.3, 2.6, .46, .46, -70, 74, 5)):
        gap = (np.floor(y / 11.2) % 6 != sd % 6)
        o = windows(c, o, (on & (y > y0) & (y < y1) & gap).astype('f4'), y + .13, z - z0, p, w, h, sd)
    # a blind arcade between the ribs: pointed arches in brass, midnight blue above them
    bay = ((y / 11.2) % 1 - .5) * 2
    tall = 6.1 - 3.6 * np.abs(bay) ** 1.7
    on2 = (np.abs(c.N[:, 2]) < .985) & (z > .2) & (y < 84)
    over = c.fill((z - tall) * .9) * c.fill(6.2 - z) * on2
    o['base'] = mix(o['base'], NAVY * 1.6 * (.8 + .4 * noise(c.P, 2))[:, None], over)
    star = c.fill(.17 - np.hypot(np.abs(bay) * 5.6 - 4.75, z - 5.35)) * on2
    k = np.maximum(c.fill(.13 - np.abs(z - tall) * .7) * on2 * (z < 6.2), star)
    o['base'], o['metal'], o['rough'], o['h'] = mix(o['base'], BRASS, k), np.maximum(o['metal'], k), o['rough'] * (1 - k) + .24 * k, o['h'] + .05 * k
    o['e'] = o['e'] * (1 - np.maximum(over, k))
    # vertical brass ribs, as on a nave
    r = np.abs((y / 11.2) % 1 - .5) * 11.2
    r = 5.6 - r
    k = c.fill(.17 - r) * (z > -4.8)
    o['base'], o['metal'], o['h'] = mix(o['base'], BRASS * .9, k), np.maximum(o['metal'], k), o['h'] + .08 * k
    o['e'] = o['e'] * (1 - k)
    # the ship's sign near the bow: a gilded star with a long tail
    u, v = y - 70, z - 1.9
    a, q = np.arctan2(v, u), np.hypot(u, v)
    star = 1.55 * (.36 + .64 * (np.abs(((a / TAU * 8) % 1) - .5) * 2) ** 2.4) - q
    tail = .42 * np.clip((u + 24) / 23, 0, 1) - np.abs(v)
    k = np.maximum(c.fill(star), c.fill(tail) * ((u < -.8) & (u > -24)) * (np.abs(((v / .28) % 1) - .5) > .18)) * sidey
    o['base'], o['metal'], o['rough'], o['e'] = mix(o['base'], BRASS * A(1.05, 1.1, 1.2), k), np.maximum(o['metal'], k), o['rough'] * (1 - k) + .22 * k, o['e'] * (1 - k)
    return o


def deckhouse(c):
    o = pearl(c, scale=.6)
    n = np.maximum(np.round(c.h / 2.3), 1)
    if c.n:
        t = (c.t / c.h * n) % 1 - .5
        o = windows(c, o, (c.h > 1.6).astype('f4') * (np.minimum(c.s, c.w - c.s) > .4), c.s + .3, t * c.h / n, 1.25, .62, 1.25, 7)
    k = c.fill(.10 - np.minimum(c.t, c.h - c.t))
    o['base'], o['metal'] = mix(o['base'], BRASS, k), np.maximum(o['metal'], k)
    return o


def garden(c):
    """Seen through the promenade's glass: treetops, lawns, a winding path and lamps."""
    n1 = noise(c.P, 1.3, 5, .6, seed=1)
    n2 = noise(c.P, .35, 4, .6, seed=2)
    g = mix((.012, .030, .008), (.055, .085, .020), smooth(.3, .72, n1 * .6 + n2 * .4))
    bloom = smooth(.70, .78, noise(c.P, .45, 3, seed=7))
    g = mix(g, mix((.55, .16, .20), (.62, .46, .16), smooth(.4, .6, noise(c.P, 3, 2, seed=9))), bloom * .8)
    path = c.fill(.75 - np.abs(c.x - 1.6 * np.sin(c.y * .22))) * (c.N[:, 2] > .97)
    g = mix(g, (.42, .34, .24), path)
    return dict(base=g, rough=.85, metal=0, h=.12 * n2, e=.05 * (1 + path))


def ringskin(c):
    o = pearl(c, scale=.8)
    ang = np.arctan2(c.z, c.x)
    R = np.hypot(c.x, c.z)
    side = np.abs(c.N[:, 1]) > .6
    arc = ang * 27
    o = windows(c, o, (side & (np.abs(R - 27) < 2.0)).astype('f4'), arc, R - 27.6, TAU * 27 / 96, .95, 1.5, 11, lit=.9)
    out = (np.abs(c.N[:, 1]) < .4)
    o = windows(c, o, (out & (R > 27)).astype('f4'), arc, c.y - 34. - 1.5, TAU * 27 / 72, .9, .9, 12, arch=False)
    o = windows(c, o, (out & (R > 27)).astype('f4'), arc, c.y - 34. + 1.5, TAU * 27 / 72, .9, .9, 13, arch=False)
    for q in (np.abs(np.abs(c.y - 34) - 2.95), np.where(side, np.abs(R - 25.2), 9)):
        k = c.fill(.13 - q)
        o['base'], o['metal'], o['h'] = mix(o['base'], BRASS, k), np.maximum(o['metal'], k), o['h'] + .05 * k
    k = c.fill(.42 - np.abs(((arc / (TAU * 27 / 12)) % 1 - .5) * TAU * 27 / 12)) * out
    o['base'] = mix(o['base'], NAVY, k)
    o['e'] = o['e'] * (1 - k)
    return o


def glow(c):
    r = np.hypot(c.s - c.w / 2, c.t - c.h / 2) / (c.w / 2)
    return dict(base=mix((1, 1, 1), (.55, .75, 1.), smooth(0, 1, r)), rough=.4, metal=1, e=.35 - .2 * smooth(.2, 1, r))


def dark(c):
    n = noise(c.P, 1.0, 4)
    return dict(base=(.05, .048, .05) * (.7 + .6 * n)[:, None], rough=.5, metal=.7, h=.01 * n)


def roof(c):
    o = pearl(c, A(.10, .14, .17), .5)
    o['base'] = mix(o['base'], (.16, .10, .055), c.fill(1.1 - np.abs(np.abs(c.x) - .55 * np.abs(c.x).max())) * (noise(c.P, (.12, 3, 1), 3) * .6 + .4))
    return o


PAINT = dict(roof=roof, hull=hullskin, pearl=pearl, brass=brass, house=deckhouse, garden=garden, ring=ringskin, glow=glow, dark=dark, tree=garden, glass=lambda c: dict(base=(.5, .5, .5)))
WARM, BLUE = (1., .62, .28), (.30, .58, 1.)


def pipe(s, x, y0, y1, z, r, mouth=True, seg=12):
    """One organ pipe lying along the ship: narrow foot in front, mouth with its lip, open end behind."""
    with s.at(frame((x, y1, z), (x, y0, z))):
        L = y1 - y0
        s.lathe([(r * .30, 0), (r * .42, .3 * r), (r, 4.2 * r), (r, 4.6 * r), (r, L * .5), (r, L - .25), (r * 1.12, L - .2), (r * 1.12, L), (r * .84, L), (r * .84, L - 1.0)], 'brass', seg=seg, crease=30, dens=.7)
        with s.same('mouth%.2f' % r):
            s.disc(r * .86, L - .9, 'dark', seg=seg, dens=.4)
        if mouth:
            with s.same('lip%.2f' % r):
                s.box((r * 1.1, .28 * r, 1.0 * r), 'dark', at=(0, r * .92, 5.4 * r), sides='YzZxX', dens=.6)


def liner():
    s = Ship('liner', 190, res=2048, res_n=768)
    ys = np.r_[np.linspace(Y0, 40, 34), np.linspace(40, 86, 18)[1:], np.linspace(86, Y1, 9)[1:]]
    # the hull in six long strips, so that each lies flat on the sheet
    for a0, a1, m in ((0, .125, 4), (.125, .375, 9), (.375, .5, 4)):
        for sx in (1, -1):
            G = np.array([[ring_pt(y, a) * A(sx, 1, 1) for y in ys] for a in np.linspace(a0, a1, m + 1)])
            s.grid(G, 'hull', flip=sx < 0, dens=1.35 if m == 9 else .8, crease=50)
    # the bow ends in a long gilded spire with a lamp
    z1 = 3.2
    with s.at(frame((0, 93.2, z1), (0, 112, z1))):
        s.lathe([(1.15, 0), (.95, .8), (.62, 1.4), (.75, 1.8), (.45, 2.4), (.22, 6), (.30, 6.3), (.14, 6.7), (.05, 13), (0, 13.2)], 'brass', seg=12, crease=30)
        s.light((0, 0, 13.6), 3.2, WARM, kind=0)
    # terraces on the back, and on them the promenade
    def house(y0, y1, w, z, h, taper=2.5):
        pts = [(w, y0), (w, y1 - taper), (w * .55, y1), (-w * .55, y1), (-w, y1 - taper), (-w, y0)]
        for (xa, ya), (xb, yb) in zip(pts, pts[1:] + pts[:1]):
            n = max(1, int(abs(yb - ya) / 9))
            G = [[(xa + (xb - xa) * u, ya + (yb - ya) * u, zz) for u in np.linspace(0, 1, n + 1)] for zz in (z, z + .4, z + h * .5, z + h - .35, z + h)]
            s.grid(G, 'house', dens=1.25)
        yy = np.r_[y0 + .25, np.linspace(y0 + 1.5, y1 - taper, 6), y1 - .25]              # a roof with points of its own, clear of the brass edge
        s.grid([[(x * (np.interp(yy_, [y1 - taper, y1], [w, w * .55]) - .25), yy_, z + h + .12 + .25 * (1 - x * x)) for x in np.linspace(-1, 1, 5)] for yy_ in yy], 'roof', dens=.8)
        for x, yy_ in ((-.4, .3), (.35, .7)):                                             # skylights and vents
            q = y0 + (y1 - taper - y0) * yy_
            with s.same('vent'):
                s.box((1.4, 2.6, .7), 'pearl', at=(x * w, q, z + h + .5), sides='xXyYZ')
        s.tube([(x, y, z + h) for x, y in pts + pts[:1]], .13, 'brass', seg=5, dens=.5)
    house(-46, 62, 6.4, 7.0, 2.6, 7)
    house(-42, 6, 5.0, 9.6, 2.5, 3)
    house(-40, -10, 3.8, 12.1, 2.5, 3)
    house(50, 58, 3.4, 9.6, 2.2, 3)
    # a lounge hung under the keel, with bay windows looking down
    with s.at(at=(0, 0, -6.3), turn=(0, 180, 0)):
        house(-30, 24, 4.6, 0, 3.0, 8)
        house(-24, 10, 3.0, 3.0, 2.0, 5)
    # glass-roofed promenade with its garden
    y0, y1, W, H, zf = 8, 48, 5.2, 5.0, 9.65
    s.grid([[(x, y, zf + .25) for x in np.linspace(-W, W, 6)] for y in np.linspace(y0, y1, 14)], 'garden', dens=1.1)
    rng = np.random.default_rng(4)
    for k in range(34):
        x, y, r = rng.uniform(-3.9, 3.9), y0 + 1.6 + (y1 - y0 - 3.2) * (k + rng.random()) / 34, rng.uniform(.55, 1.35)
        if abs(x - 1.6 * math.sin(y * .22)) < r + .5:
            x = 1.6 * math.sin(y * .22) + (r + .7) * (1 if x > 0 else -1)
        x = float(np.clip(x, -4.2, 4.2))
        zt = zf + r * (.9 + rng.random()) * (1 - .04 * x * x) + .3
        with s.same(f'tree{k % 7}'), s.at(at=(x, y, zt), size=r):
            tall = 1.9 if k % 7 in (2, 5) else .85
            t, a = np.meshgrid(np.radians(np.linspace(-90, 90, 7)), np.linspace(0, TAU, 10))
            rr = 1 + .22 * np.sin(a * 3 + k * 2 + 2 * t) * np.cos(t) + .12 * np.sin(a * 5 + t * 4 + k)
            G = np.stack([np.cos(t) * np.cos(a), np.cos(t) * np.sin(a), np.sin(t) * tall], -1) * rr[..., None] * (.62 if tall > 1 else 1)
            G[-1] = G[0]
            s.grid(np.swapaxes(G, 0, 1), 'tree', crease=80)
        s.rod((x, y, zf + .2), (x, y, zt), .10, 'dark', seg=4, dens=.2)
        if k % 3 == 0:
            q = (1.6 * math.sin((y + .5) * .22) + .9, y + .5, zf + 1.5)
            s.light(q, 1.5, WARM); s.shed(q, .5)
    arc = np.linspace(0, math.pi, 11)
    vault = lambda y, k=1.: [(W * k * math.cos(a), y, zf + H * k * math.sin(a) ** .9) for a in arc]
    with s.tag(set=1):
        s.grid([vault(y) for y in np.linspace(y0, y1, 9)], 'glass', dens=.05, crease=70, flip=True)
    for i, y in enumerate(np.linspace(y0, y1, 13)):
        s.tube(vault(y, 1.012), .17 if i % 3 == 0 else .10, 'brass', seg=5, dens=.5)
    for a in arc[1:-1:2]:
        s.tube([(W * 1.01 * math.cos(a), y, zf + H * 1.01 * math.sin(a) ** .9) for y in (y0, y1)], .08, 'brass', seg=4, dens=.3)
    for y, f in ((y0, False), (y1, True)):
        P = [(0, y, zf)] + vault(y)
        s.patch(P, [(0, i, i + 1) for i in range(1, 11)], [(x, z) for x, _, z in P], 'pearl', flip=f, dens=.7)
    # the organ: ranks of pipes, longest in the middle, climbing towards the stern
    for x in np.arange(-6, 7):
        a = abs(x)
        pipe(s, x * 1.12, -84 + .9 * a, -26 - 2.6 * a, 15.7 - .16 * a * a + (0 if x % 2 else .55), .53)
    for x in np.arange(-4, 5):
        a = abs(x)
        pipe(s, x * 1.35, -90 + 1.2 * a, -46 - 2.2 * a, 18.0 - .14 * a * a, .66)
    for x in np.arange(-2, 3):
        a = abs(x)
        pipe(s, x * 1.75, -96 + 1.8 * a, -62 - 2 * a, 20.7 - .2 * a * a, .85)
    for y, w, z0, z1 in ((-46, 7.6, 11, 16.9), (-62, 7.9, 9, 19.4), (-76, 7.6, 6, 22.2)):   # gothic arches that hold the ranks
        for dy in (0,):
            pts = curve([(-w, y, 5.5), (-w * 1.02, y, z0), (-w * .72, y, z1 - 1), (0, y, z1 + 1.6), (w * .72, y, z1 - 1), (w * 1.02, y, z0), (w, y, 5.5)], 25)
            s.tube(pts, .42, 'pearl', seg=8, dens=.8)
            s.tube(pts + A(0, .42, 0), .12, 'brass', seg=5, dens=.5)
            with s.at(at=(0, y, z1 + 1.6)):
                with s.same('finial'):
                    s.lathe([(.5, 0), (.22, .8), (.42, 1.2), (.18, 1.6), (.05, 4.4), (0, 4.5)], 'brass', seg=8, crease=35)
            s.light((0, y, z1 + 6.3), 2.4, (1., .16, .07) if y == -76 else WARM, kind=1 if y == -76 else 0)
    s.box((9.4, 36, 2.4), 'pearl', at=(0, -58, 12.6), n=6)
    # side ranks, lying along the hull towards the engines
    for sx in (1, -1):
        for j in range(5):
            y1_ = -30 - 5.5 * j
            pipe(s, sx * (8.4 - .28 * j), -82 + 1.6 * j, y1_, -3.0 + 2.0 * j, .72)
    # engines: three great bells with a cool blue heart
    for x, z, r in ((0, .8, 4.0), (-5.4, -2.4, 2.4), (5.4, -2.4, 2.4)):
        with s.at(frame((x, -76, z), (x, -96, z))):
            s.lathe([(r * .75, 0), (r * .80, 2), (r * .62, 3.2), (r * .70, 4.4), (r * .95, 8), (r * 1.08, 11), (r * 1.12, 11.2), (r * 1.06, 11.3)], 'brass', seg=24, crease=30, cut=[3])
            with s.tag(hue=3):
                s.lathe([(r * 1.06, 11.3), (r * .92, 8.4), (r * .66, 5.2), (r * .52, 4.6)], 'dark', seg=24, crease=50)
                s.disc(r * .54, 4.7, 'glow', seg=20)
            s.light((0, 0, 9.5), r * 1.5, BLUE, kind=4, to=(0, 0, r * 9))
            s.light((0, 0, 9), r * 1.1, (.18, .36, .7), kind=0, to=(0, 0, 1))
            for k in range(8):
                with s.same('fin%.1f' % r), s.at(turn=(0, 0, k * 45)):
                    s.box((r * .22, r * .06, 5.5), 'pearl', at=(r * .86, 0, 5), sides='XyYZ', dens=.6)
    w, u, d = shape(Y0)
    rim = [ring_pt(Y0, a) for a in np.linspace(0, 1, 33)]
    s.patch([(0, Y0, 0)] + rim, [(0, i, i + 1) for i in range(1, 33)], [(0, 0)] + [(p[0], p[2]) for p in rim], 'pearl', dens=.6)
    # the turning ring: two storeys of cabins on six spokes, round a brass collar
    ry = 34.
    with s.tag(part=1):
        sec = curve([(24.9, -2.2), (24.8, 0), (24.9, 2.2), (25.6, 3.0), (27.0, 3.1), (28.4, 2.9), (29.3, 2.0), (29.6, 0), (29.3, -2.0), (28.4, -2.9), (27.0, -3.1), (25.6, -3.0), (24.9, -2.2)], 21)
        n = 72
        quarter = n // 4
        th = np.linspace(0, TAU, n + 1)
        for q in range(4):
            t = th[q * quarter:(q + 1) * quarter + 1]
            for a, b in ((0, 7), (7, 13), (13, 20)):
                G = np.array([[(r * math.cos(x), ry + yy, r * math.sin(x)) for x in t] for r, yy in sec[a:b + 1]])
                s.grid(G, 'ring', crease=50, dens=1.15)
        for k in range(6):
            a = k * TAU / 6 + .2
            u = A(math.cos(a), 0, math.sin(a))
            with s.same('spoke'), s.at(turn=(0, -math.degrees(a), 0)):
                s.tube([(11.6, ry, 0), (18, ry, 0), (25, ry, 0)], [.85, .62, .95], 'pearl', seg=10, dens=.8)
                for r in (13.2, 18.2, 23.4):
                    s.tube([(r - .2, ry, 0), (r + .2, ry, 0)], .98 if r != 18.2 else .78, 'brass', seg=10, caps=True, dens=.5)
            for d_ in (-1.9, 1.9):
                b = a + TAU / 12
                s.rod(u * 12 + A(0, ry + d_ * .6, 0), A(math.cos(b) * 25, ry + d_, math.sin(b) * 25), .10, 'brass', seg=4, dens=.3)
                s.rod(A(math.cos(a - TAU / 12) * 25, ry + d_, math.sin(a - TAU / 12) * 25), u * 12 + A(0, ry + d_ * .6, 0), .10, 'brass', seg=4, dens=.3)
            s.light(u * 30.0 + A(0, ry, 0), 1.1, WARM, to=u)
        with s.at(frame((0, ry - 2.4, 0), (0, ry + 2.4, 0))):
            s.lathe([(11.2, 0), (12.0, .3), (12.0, 1.3), (11.6, 1.5), (11.6, 3.3), (12.0, 3.5), (12.0, 4.5), (11.2, 4.8), (10.9, 4.8), (10.9, 0), (11.2, 0)], 'brass', seg=48, crease=30, dens=.7)
    # two still collars that carry it
    for y in (ry - 3.4, ry + 3.4):
        s.tube([(10.6 * math.cos(a), y, 10.6 * math.sin(a) + .6) for a in np.linspace(0, TAU, 41)], .55, 'pearl', seg=8, closed=True, dens=.7)
        for k in range(8):
            a = k * TAU / 8 + .39
            s.rod((7.0 * math.cos(a), y, 6.6 * math.sin(a) + 1.0), (10.6 * math.cos(a), y, 10.6 * math.sin(a) + .6), .28, 'brass', seg=6, dens=.5)
    # fins like a cathedral's buttresses under the stern, boats along the side, antennas
    for sx in (1, -1):
        P = [(sx * 6.5, -48, -4.5), (sx * 21, -72, -9), (sx * 21, -80, -9.2), (sx * 6.5, -70, -4.5)]
        T = A(0, 0, .55)
        for f, q in ((1, .5), (-1, -.5)):
            s.patch([A(*p) + T * q * (1 if i in (0, 3) else .3) for i, p in enumerate(P)], [(0, 1, 2), (0, 2, 3)], [(p[1], p[0] * sx) for p in P], 'pearl', flip=(f > 0) == (sx > 0), dens=.8)
        s.tube([P[0], P[1], P[2]], .30, 'brass', seg=6, dens=.5)
        s.light(P[2], 2.6, (1., .16, .07) if sx < 0 else (.2, 1., .45), kind=1, phase=.5)
        for k in range(9):
            y = -34 + k * 7.6
            with s.same('boat'), s.at(at=(sx * 7.6, y, 7.9)):
                t = np.linspace(-1, 1, 8)
                s.tube(np.column_stack([np.zeros_like(t), t * 2.3, t * t * .25]), .82 * (1 - np.abs(t) ** 2.6) ** .5 + .02, 'pearl', seg=8, dens=.9)
            s.rod((sx * 6.4, y, 9.6), (sx * 7.9, y, 8.6), .09, 'brass', seg=4, dens=.3)
    for x, y, z, h in ((0, 54, 11.8, 7), (-2, -24, 14.6, 6), (2, -28, 14.6, 8)):
        s.tube([(x, y, z), (x, y, z + h)], [.16, .05], 'brass', seg=5)
        s.light((x, y, z + h), 1.8, (1., .16, .07), kind=1, phase=y * .01)
    for y in (-30, -5, 20):
        s.shed((9.5, y, 9), 1.3); s.shed((-9.5, y, 9), 1.3)
    s.extra = dict(gain=12, parts=[dict(at=[0, 0, -34], axis=[0, 0, 1], turn=.045)])
    s.finish(PAINT, reach=5, rays=24, quality=100, rdo=9)


if __name__ == '__main__':
    liner()
