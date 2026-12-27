"""The saucer and the three little scouts: brushed metal turned on a lathe, a ring of lamps, a glowing dome."""
from fleetkit import *

STEEL = A(.60, .60, .585)


def turned(c, base=STEEL, rough=.27, seams=True, sectors=12, R=5.5):
    """Metal brushed round and round, with hair-fine seams between its plates."""
    st = np.column_stack([c.s, c.t + c.c * 2.3])
    fine = noise(st, (.7, .007, 1), 3, .75)
    broad = noise(c.P, 1.1, 4, seed=3)
    smear = noise(st, (1.6, .22, 1), 3, seed=8)
    b = np.repeat(base[None].astype('f4'), c.n, 0) * (.93 + .14 * fine)[:, None]
    r = rough + .16 * (fine - .5) + .14 * (smear - .45) + .05 * (broad - .5)
    h = .0006 * fine
    if seams:
        rad = np.hypot(c.x, c.y)
        a = (np.arctan2(c.y, c.x) / TAU * sectors) % 1
        arc = rad * TAU / sectors
        d = np.minimum(a, 1 - a) * arc
        ring = np.full(c.n, 9., 'f4')
        for q in c.ship.seams:
            ring = np.minimum(ring, np.abs(rad - q))
        d = np.minimum(np.where(rad < c.ship.seams[-1], d, 9), ring)
        k = c.line(d, .004)
        soft = np.exp(-(d / .03) ** 2)
        h = h - .004 * k
        b = b * (1 - .75 * k - .10 * soft)[:, None]
        r = r + .3 * k + .06 * soft
        # little flush fasteners beside every ring seam
        n = np.round(rad * TAU / .17 / sectors) * sectors
        f = (np.arctan2(c.y, c.x) / TAU * n) % 1 - .5
        dot = np.hypot(f * rad * TAU / np.maximum(n, 1), ring - .045)
        k = c.fill(.009 - dot) * c.fill(dot - .005)
        b *= (1 - .5 * k)[:, None]
        h -= .001 * k
        plate = rnd(np.floor(np.arctan2(c.y, c.x) / TAU * sectors) % 2, np.searchsorted(np.sort(c.ship.seams), rad))
        b *= (.94 + .12 * plate)[:, None] * mix((1, 1, 1), (1.03, .985, .93), plate)
    # specks and faint scuffs from years between the stars
    speck = noise(c.P, .035, 2, seed=5)
    k = smooth(.80, .86, speck)
    b *= (1 - .35 * k)[:, None]
    r += .2 * k
    return dict(base=b, rough=r, metal=1, h=h)


def top(c):
    o = turned(c)
    rad = np.hypot(c.x, c.y)
    # an inlaid ring of deep teal enamel with a chain of small brass moons
    ring = c.fill(.085 - np.abs(rad - 4.62))
    lip = c.line(np.abs(rad - 4.62) - .10, .010)
    n = 48
    a = (np.arctan2(c.y, c.x) / TAU * n) % 1 - .5
    phase = np.abs(((np.arctan2(c.y, c.x) / TAU * n) // 1) % 4 - 2) / 2         # full moon to half and back
    u, v = a * TAU * 4.62 / n, rad - 4.62
    moon = c.fill(.050 - np.hypot(u, v)) * (1 - c.fill(.050 - np.hypot(u - .085 * phase - .012, v)) * (phase < .95))
    enamel = ring * (1 - moon)
    o['base'] = mix(o['base'], (.012, .085, .095), enamel)
    o['base'] = mix(o['base'], (.80, .56, .25), np.maximum(moon * ring, lip))
    o['metal'] = 1 - enamel
    o['rough'] = o['rough'] * (1 - enamel) + .16 * enamel
    o['h'] = o['h'] - .002 * enamel
    return o


def brass(c):
    n = noise(np.column_stack([c.s, c.t]), (.5, .01, 1), 3)
    d = noise(c.P, .5, 4, seed=4)
    return dict(base=mix((.72, .47, .19), (.42, .25, .10), smooth(.45, .75, d)) * (.85 + .3 * n)[:, None], rough=.24 + .2 * d, metal=1, h=.0005 * n)


def dark(c):
    n = noise(c.P, .2, 4)
    return dict(base=(.03, .032, .036) * (.7 + .6 * n)[:, None], rough=.45, metal=.6, h=.001 * n)


def lens(c):
    d = np.minimum(np.hypot((c.s - c.w / 2) / c.w * 2, (c.t - c.h / 2) / c.h * 2), 1)
    return dict(base=np.repeat(A([.95, .95, .95]), c.n, 0), rough=.12, metal=1, e=(1 - .7 * d ** 2) * .75)      # metal: takes no colour from the sun, only its own light


def belly(c):
    """Rings of vents and a softly lit ring under the ship."""
    o = turned(c, STEEL * .9, .32)
    return o


def ringlight(c):
    a = (c.s / (TAU * 3.0) * 96) % 1
    k = c.fill(.44 - np.abs(a - .5))
    return dict(base=mix((.05, .05, .05), (.95, .95, .95), k), rough=.2, metal=0, e=.75 * k)


def emitter(c):
    r = np.hypot(c.x, c.y)
    k = .5 + .5 * np.cos(r / .95 * TAU * 5)
    return dict(base=np.repeat(A([.92, .95, .95]), c.n, 0) * (.75 + .25 * k)[:, None], rough=.1, metal=1, e=(.25 + .3 * k) * (1 - .4 * r), h=.012 * k)


def vents(c):
    a = (np.arctan2(c.y, c.x) / TAU * 72) % 1 - .5
    k = c.fill(.27 - np.abs(a)) * c.fill(np.minimum(c.t, c.h - c.t) - .05)
    o = turned(c, STEEL * .8, .33, seams=False)
    o['base'] = mix(o['base'], (.015, .016, .018), k)
    o['h'] = o['h'] - .02 * k
    return o


PAINT = dict(top=top, brass=brass, dark=dark, lens=lens, belly=belly, ringlight=ringlight, emitter=emitter, vents=vents)


def saucer():
    s = Ship('saucer', 11, res=2048, res_n=1024)
    s.seams = [2.32, 3.30, 4.28, 4.96, 5.38]
    n = 24                                                      # lamps round the rim
    parts = 12
    prof_top = curve([(5.44, .165), (5.15, .235), (4.4, .385), (3.5, .60), (2.8, .86), (2.42, 1.10), (2.27, 1.31)], 15)
    prof_low = curve([(3.06, -.80), (3.6, -.70), (4.3, -.53), (4.95, -.34), (5.44, -.165)], 9)
    for k in range(parts):                                      # one twelfth is painted, twelve are built
        with s.same('wedge'), s.at(turn=(0, 0, 30 * k)):
            s.lathe(prof_top, 'top', seg=8, a1=30)
            s.lathe(prof_low, 'belly', seg=8, a1=30)
            with s.tag(hue=1):
                i = 1 + (np.floor(np.linspace(0, 1.99, 9)) + k * 2)
                for prof, m in (([(5.36, .115), (5.40, .150), (5.44, .165)], 'brass'), ([(5.44, -.165), (5.40, -.150), (5.36, -.115)], 'brass'), ([(5.36, -.115), (5.33, -.10), (5.33, .10), (5.36, .115)], 'dark')):
                    s.lathe(prof, m, seg=8, a1=30, lamp=np.tile(i, len(prof)), dens=.8)
        with s.same('lamps'), s.at(turn=(0, 0, 30 * k)):
            for j in range(2):
                a = 15 * j + 7.5
                with s.tag(hue=1, lamp=1 + k * 2 + j), s.at(turn=(0, 0, a)):
                    U, V = np.meshgrid(np.sin(np.radians(np.linspace(-90, 90, 13))), np.linspace(-1, 1, 5))
                    x, z = U * .36, V * .085 * np.clip(1 - np.abs(U) ** 5, 0, 1) ** .4
                    y = 5.33 - np.sqrt(5.33 ** 2 - x ** 2)
                    P = np.stack([5.335 - y + .085 * np.sqrt(np.clip(1 - np.abs(U) ** 4, 0, 1)) * np.sqrt(np.clip(1 - V * V, 0, 1)), x, z], -1)
                    s.grid(P, 'lens', uv=np.stack([U * .36 + .36, V * .085 + .085], -1), crease=80, dens=.6)
                    s.light((5.40, 0, 0), .50, (1, 1, 1), kind=3, lamp=1 + k * 2 + j, to=(1, 0, 0))
                    s.shed((5.62, 0, 0), .035)
    # collar under the dome, belly rings and the light below
    s.lathe([(2.27, 1.31), (2.24, 1.36), (2.16, 1.385), (2.10, 1.375), (2.06, 1.43), (1.98, 1.455), (1.90, 1.44)], 'brass', seg=72, crease=50)

    with s.tag(hue=1):
        for k in range(parts):
            with s.same('ring'), s.at(turn=(0, 0, 30 * k)):
                s.lathe([(2.70, -.735), (3.00, -.7351)], 'ringlight', seg=8, a1=30)
    s.lathe([(2.98, -.735), (3.0, -.80), (3.06, -.80)][::-1], 'brass', seg=96, flip=True)
    for k in range(parts):
        with s.same('vents'), s.at(turn=(0, 0, 30 * k)):
            s.lathe([(1.55, -1.13), (2.0, -1.07), (2.45, -.93), (2.66, -.80), (2.70, -.735)], 'vents', seg=8, a1=30, crease=60)
    s.lathe([(1.02, -1.10), (1.08, -1.17), (1.20, -1.19), (1.45, -1.17), (1.55, -1.13)], 'brass', seg=72, crease=60)
    with s.tag(hue=1):
        s.lathe([(0, -1.20), (.35, -1.19), (.7, -1.155), (1.02, -1.10)], 'emitter', seg=48, crease=60)
    with s.tag(set=3):
        s.lathe(np.column_stack([1.92 * np.cos(np.radians(np.linspace(0, 90, 17))), 1.43 + 1.42 * np.sin(np.radians(np.linspace(0, 90, 17)))]), 'lens', seg=64, dens=.02, crease=80)
    s.shed((0, 0, -1.9), .25)
    for k in range(8):
        a = k / 8 * TAU
        s.shed((1.9 * math.cos(a), 1.9 * math.sin(a), 1.85), .018)
        s.shed((2.85 * math.cos(a), 2.85 * math.sin(a), -.98), .02)
    s.extra = dict(dome=[1.43, 1.92, 1.42], beam=[-1.2, 1.0], turned=1)
    s.finish(PAINT, reach=.6, rays=32, quality=150, rdo=4)


def scout():
    s = Ship('scout', 1.6, res=512)
    s.seams = [.33, .60, .74]
    T = lambda f: lambda c: {**f(c)}
    R = .8

    def small(c):
        o = turned(c, STEEL * A(1.02, .97, .88), .26, sectors=6)
        r = np.hypot(c.x, c.y)
        k = c.fill(.03 - np.abs(r - .53))
        o['base'] = mix(o['base'], (.62, .085, .035), k)          # an enamel band
        o['metal'] = 1 - k
        return o

    with s.at():
        s.lathe(curve([(.785, .03), (.66, .062), (.48, .115), (.36, .17), (.315, .225)], 9), 'small', seg=40)
        s.lathe(curve([(.30, -.13), (.45, -.115), (.62, -.075), (.785, -.03)], 7), 'small', seg=40)
        s.lathe([(.315, .225), (.30, .245), (.27, .24)], 'brass', seg=40, crease=60)
        s.lathe([(.785, -.03), (.80, 0), (.785, .03)], 'brass', seg=40, crease=70)
        with s.tag(hue=1):
            s.lathe([(0, -.165), (.12, -.16), (.24, -.14), (.30, -.13)], 'emitter', seg=24, crease=70)
            for k in range(8):
                with s.same('l'), s.tag(lamp=1 + k * 3), s.at(turn=(0, 0, k * 45)), s.at(frame((.775, 0, .0), (1, 0, 0))):
                    s.ball(.032, 'lens', seg=8, rings=3, a=0)
                    s.light((0, 0, .03), .10, (1, 1, 1), kind=3, lamp=1 + k * 3, to=(0, 0, 1))
        with s.tag(set=3):
            s.lathe(np.column_stack([.275 * np.cos(np.radians(np.linspace(0, 90, 9))), .235 + .23 * np.sin(np.radians(np.linspace(0, 90, 9)))]), 'lens', seg=28, dens=.02, crease=80)
    s.shed((0, 0, -.35), .02)
    s.extra = dict(dome=[.235, .275, .23], flock=3, turned=1)
    s.finish(dict(PAINT, small=small, emitter=lambda c: dict(base=np.repeat(A([.92, .95, .95]), c.n, 0), rough=.1, metal=1, e=.5)), reach=.1, quality=128)


if __name__ == '__main__':
    for n in sys.argv[1:] or ['saucer', 'scout']:
        globals()[n]()
