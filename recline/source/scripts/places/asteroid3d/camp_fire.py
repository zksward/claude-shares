"""Round the fire: carpet, armchair, cushions against a boulder, tea table, the blanket for looking up; and the line of lanterns."""
from camp_kit import *  # noqa: F401,F403
from camp_kit import V, T, TAU, H

RUG = (.30, .60, 4.0)                                  # x, y, turn
CHAIR = (2.18, 1.66)
TABLE = (2.52, 2.46)
SEAT = (-2.0, 1.5)


def carpet():
    x, y, t = RUG; w, d = 2.9, 2.0; z = lay('camp_rug', rug(), w, d, (x, y), t, 30, 22, .012, uv=lambda u, v: np.stack([u * .5 + .5, v * .5 + .5], -1), wave=.003, seed=3, edge=wool('madder', (.20, .05, .045)))
    a = math.radians(t); c, s = math.cos(a), math.sin(a); P = lambda u, v: (x + u * c - v * s, y + u * s + v * c); b = Bag('camp_rug_fringe', wool('ecru', (.62, .54, .41)))
    for e in (-1, 1): tassels(b, P(e * w / 2, -d / 2 + .01), P(e * w / 2, d / 2 - .01), lambda q, r: H(q, r) + .012, 38, (e * c, e * s), .075, 5 + e, .0036)
    b.done(); return z


def armchair():
    x, y = CHAIR; f = math.degrees(math.atan2(2.6 - y, -x)); turn = f + 90                      # it looks at the fire
    with dressed(leather=leather, walnut=boxed): put('armchair', seating.old_leather, (x, y, high(x, y, .40) - .023), turn)
    def soft():
        cushion('chair_cushion', (.03, .070, .645), (-.10, -1, .34), (0, .3, 1), .42, .40, .15, 'bouquet', None, 21, sag=.05, rot=-6, chop=.15)
        prof = sk.rolled(.36, .60, .078, .235, .004); seating.throw('camp_throw', 1, .290, -.16, .235, prof, .030, knit())
    put('armchair_soft', soft, (x, y, high(x, y, .40) - .023), turn)


def table():
    x, y = TABLE; z = low(x, y, .16); w = Wood('camp_table', oak(), 'map'); t = z + .560; R = .275
    with w.at(np.array([[1, 0, 0, x], [0, 0, 1, y], [0, -1, 0, t], [0, 0, 0, 1.]])): w.plate([(R * math.cos(TAU * k / 40), R * math.sin(TAU * k / 40)) for k in range(40)], 0, .024, .006, grain='x')
    w.done(); g = Geo('camp_table_leg'); m = boxed()
    g.lathe([(.030, .15), (.042, .165), (.046, .185), (.034, .205), (.026, .225), (.034, .29), (.046, .35), (.044, .385), (.028, .43), (.024, .455), (.040, .47), (.044, .490), (.060, .510), (.090, .530), (.095, .537), (0, .537)], m, 18, at=(x, y, z))
    for i in range(3):
        a = TAU * i / 3 + .5; e = V((math.cos(a), math.sin(a), 0)); o = V((x, y, z)); q = o + e * .235; foot = H(q.x, q.y) - z
        g.tube([p for p in smooth([o + e * .020 + V((0, 0, .215)), o + e * .085 + V((0, 0, .205)), o + e * .150 + V((0, 0, .125)), o + e * .205 + V((0, 0, .035 + foot)), o + e * .262 + V((0, 0, .015 + foot))], 4)], lambda s: .021 - .008 * s + .006 * max(0, s - .8) * 5, m, 8, squash=.72)
    ring(g, .2765, t - .012, .003, dull(), 36, 4, (x, y)); g.done(); t += .001
    storm_lantern(T((x + .075, y + .135, t), 30), .82, 7, hung=False)
    g = Geo('camp_tea_things'); teapot(g, T((x - .080, y + .105, t), 205), glaze(), .82); cup(g, T((x - .075, y - .105, t), 250), china()); g.lathe([(.0035, 0), (.0035, .004), (0, .004)], brass(), 6, at=(x - .15, y - .02, t)); g.done()
    pile((x + .120, y - .095, t), (12, 26, 5), 5)


def nest():
    """The heap of cushions: seats on the ground, backs and a pelt against the boulder."""
    sx, sy = SEAT; f = V((-sx, 2.6 - sy, 0)).normalized(); l = V((-f.y, f.x, 0)); turn = math.degrees(math.atan2(f.y, f.x)); W = lambda a, b, c=0: V((sx, sy, 0)) + f * a + l * b + V((0, 0, c)); P = lambda a, b: H(W(a, b).x, W(a, b).y)
    b = Bag('camp_boulder', stone(), False); c = W(-.86, .05); rock(b, (c.x, c.y, H(c.x, c.y) + .10), (1.0, 2.35, 1.20), 14, 13, 11, .64, turn, .04); top = H(c.x, c.y) + .10 + .60 * .625
    for k, (u, v, s) in enumerate(((-.48, 1.12, .34), (-.30, -1.20, .42), (-1.25, 1.2, .5), (-.05, 1.36, .20), (.10, -1.42, .18))): q = W(u, v); rock(b, (q.x, q.y, H(q.x, q.y) + s * .16), (s * 1.2, s, s * .75), 30 + k, 8 if s > .3 else 5, 9, turn=k * 50)
    b.done()
    g0 = P(0, 0)
    lay('camp_nest_blanket', wool('teal', (.050, .165, .165)), 1.12, 1.9, (W(-.10, .12).x, W(-.10, .12).y), turn, 18, 26, .010, wave=.010, seed=7, edge=wool('ecru', (.62, .54, .41)), shape=lambda X, Y: (X * (1 + .04 * np.sin(Y * 3)), Y * (1 + .03 * np.sin(X * 4 + 1))))
    for i, (u, v, a, w, d, h, m, sd, z) in enumerate(((.0, .02, 4, .50, .43, .10, ochre(), 3, 0), (.03, -.05, -14, .43, .39, .075, winered(), 9, .138))):
        o = m3.collect(lambda: fs.squab('camp_floor_cushion', w * .82, d, 0, h, m, gold(), sd, 18, 14, .075, .070, ((-.04, .0, .20), (.25, .2, .12)), .13, tufts=(2, 2), vert=True)); p = W(u, v); m3.group(o, (p.x, p.y, g0 + .014 + z), turn + a)
    zf = g0 + .27
    F, UP = np.array((*f.xy, .42)), np.array((*(-f.xy * .38), 1.0)); at = lambda a, b, z: tuple(W(a, b, z))
    cushion('nest_comet', at(-.42, .24, zf + .225), F + np.array(l) * -.10, UP, .52, .50, .20, 'vine', None, 4, sag=.05, rot=5, bend=.06)
    cushion('nest_blue', at(-.44, -.27, zf + .205), F + np.array(l) * .16, UP, .50, .48, .21, None, blue(), 6, tassels='low', sag=.06, rot=-7, chop=.4)
    cushion('nest_star', at(-.21, -.35, zf + .155), F * (1, 1, 1.5) + np.array(l) * .35, UP, .40, .29, .15, 'trellis', None, 12, cord=blue(), sag=.05, rot=9)
    cushion('nest_side', at(.10, .70, g0 + .125), (*(f.xy * .3), 1.0), np.array(l), .50, .50, .19, 'bouquet', None, 15, sag=.0, rot=24)
    cushion('nest_flame', at(-.13, .64, g0 + .285), F + np.array(l) * -.7 + np.array((0, 0, .5)), UP, .42, .28, .15, 'flame', None, 17, cord=winered(), sag=.04, rot=-14)
    cushion('nest_ochre', at(-.30, .86, g0 + .30 - 0), F + np.array(l) * -.9, UP, .46, .44, .20, None, ochre(), 19, tassels='low', sag=.06, rot=12, chop=.3); cushion('nest_low', at(-.02, -.86, g0 + .135), (*(f.xy * .5 + l.xy * .5), .9), np.array(f), .52, .50, .20, 'trellis', None, 22, cord=winered(), rot=-31); q = W(.32, -.30); folded('nest_throw', (q.x, q.y, g0 + .012), turn + 62, .44, .30, 3, knit(), .026, None, 8)
    # a pelt thrown over the boulder, hanging a little down its face
    path = line([tuple(W(-1.22, -.52, top - g0 + g0 - .10)), tuple(W(-1.02, -.53, top + .022)), tuple(W(-.74, -.55, top + .024)), tuple(W(-.545, -.57, top - .035)), tuple(W(-.440, -.58, top - .19))]); L = np.array(l)
    half = lambda v: .30 * np.clip(np.sin(np.pi * np.clip(np.asarray(v) * .9 + .05, 0, 1)), 0, 1) ** .35 * (1 + .10 * np.sin(np.asarray(v) * 9)); fs.pelt('camp_pelt', lambda x, v: path(v) + np.asarray(x)[..., None] * L - np.stack([0 * x, 0 * x, .10 * np.asarray(x) ** 2], -1), half, fur(), 700, .072, .018, 3, 10, 18, lean=(14, 36))
    # on its flat top
    q = W(-.86, .32); r = W(-.84, .62); storm_lantern(T((r.x, r.y, top - .006), 40), .95, 8, hung=False); z = pile((q.x, q.y, top - .008), (turn + 80, turn + 95), 9); g = Geo('camp_mug'); s = W(-.72, .05); mug(g, T((s.x, s.y, top - .008), 80), enamel_solid()); g.done()


def stargazing():
    """The blanket for lying on: head on the pillow at (1.0, -2.45), feet to the fire."""
    x, y = 1.0, -2.0; w = wool('night', (.105, .140, .300)); sh = lambda X, Y: (X * (1 + .02 * np.sin(Y * 5)), Y + .02 * np.sin(X * 4)); z = lay('camp_blanket', w, 1.55, 2.10, (x, y), -7, 26, 32, .012, wave=.009, seed=11, edge=None, shape=sh); e = wool('ecru', (.62, .54, .41)); b = Bag('camp_blanket_fringe', w)
    a = math.radians(-7); c, s = math.cos(a), math.sin(a); P = lambda u, v: (x + u * c - v * s, y + u * s + v * c)
    for q in (-1, 1): tassels(b, P(-.77, q * 1.05), P(.77, q * 1.05), lambda p, r: H(p, r) + .016, 26, (-s * q, c * q), .070, 8 + q, .004)
    b.done(); st = Bag('camp_blanket_stripe', e, False)
    for v in (-.93, -.87, .87, .93):
        n = 40; u = np.linspace(-.773, .773, n + 1); rows = []
        for o in (-.012, .012): X, Y = sh(u, 0 * u + v + o); q = np.array([P(i, j) for i, j in zip(X, Y)]); rows.append(np.column_stack([q, [z(*k) + .0026 for k in q]]))
        st.grid(np.stack(rows, 1), inside=rows[0][:, None] - (0, 0, 1))
    st.done()
    p = P(.0, -.62); cushion('pillow', (*p, z(*p) + .075), (.02, .10, 1), (0, 1, 0), .62, .42, .19, None, wool('cream', (.66, .59, .47), .3), 25, cord=wool('ecru', (.62, .54, .41)), sag=0)
    p = P(-.02, -.60); cushion('pillow_small', (*p, z(*p) + .185), (.03, .24, 1), (0, 1, 0), .44, .32, .13, 'trellis', None, 27, cord=blue(), rot=4)
    q = P(.52, .72); folded('spare_blanket', (*q, z(*q) + .001), 78, .46, .34, 4, knit(), .026, seed=3)
    q = P(-.52, -.10); open_book((*q, z(*q) + .001), -24, seed=3, skin=9); g = Geo('camp_spyglass'); q = P(.50, -.28); spyglass(g, T((*q, z(*q) + .001), 66)); g.done()


def hearth_things():
    kettle((.86, 2.30, low(.86, 2.30, .08)), 190); x, y = 1.34, 3.42; z = low(x, y, .20); g = Geo('camp_wood_basket'); tk.basket(g, T((x, y, z), 35), .235, .175, .20, 4, 7, 17); r = random.Random(6); g.done()
    w = Wood('camp_logs', grey_oak(), seed=4); w.g = np.random.default_rng(4)
    def billet(M, l, s, k):                             # a split log: bark-worn round back, two riven faces
        n = 7; a = np.linspace(.3, math.pi - .3, n); rr = s * (1 + .07 * np.sin(a * 5 + k)); sec = np.vstack([np.c_[rr * np.cos(a), rr * np.sin(a) * .9], [(-s * .1, -s * .62)]])
        with w.at(np.array(M)): w.run([(0, -l / 2, 0), (.006, 0, .004), (0, l / 2, 0)], (0, 0, 1), sec)
    for i in range(9): u, v, zz = ((-.10, 0, .10), (0, .02, .09), (.10, -.01, .10), (-.05, .01, .185), (.06, 0, .19), (-.12, .0, .20), (.125, .02, .21), (.0, .0, .275), (.07, .02, .28))[i]; billet(T((x, y, z + zz), 35 + 90 + r.uniform(-7, 7)) @ Matrix.Translation((0, u, 0)) @ Matrix.Rotation(math.pi / 2 + r.uniform(-.05, .05), 4, 'Z') @ Matrix.Rotation(r.uniform(-1.2, 1.2) + (math.pi if i % 3 == 0 else 0), 4, 'Y'), r.uniform(.32, .40) if zz > .12 else .30, r.uniform(.045, .058), i)
    w.done()


DOME_LINE = ((-1.75, 3.95, 2.02), (-3.35, 4.75, 1.90), (-4.75, 4.95, 2.05)); ROCKET_LINE = ((3.35, .10, 1.95), (5.05, -1.35, 2.05), (7.15, -1.75, 1.92))


def lantern_line():
    """Three posts to the dome, three to the rocket; between them a slack cord with felt pennants and small brass stars."""
    felt = [teal(), winered(), ochre(), blue()]; k = 0
    for L in (DOME_LINE, ROCKET_LINE):
        tops = []
        for i, (x, y, h) in enumerate(L):
            a, b = L[max(0, i - 1)], L[min(2, i + 1)]; d = math.atan2(b[1] - a[1], b[0] - a[0]); tip, top = hook_post(x, y, h, math.degrees(d) + (90 if L is ROCKET_LINE else -90), .30, 40 + k); paper_lantern(Matrix.Translation(tip + V((0, 0, -.004))), 1.12, 10, k); tops.append(top); k += 1
        g = Geo('camp_garland')
        for a, b in zip(tops, tops[1:]):
            n = 26; p = hang(a, b, .20, n); g.tube(p, .0032, rope(), 4); D = (b - a); D.z = 0; D.normalize(); side = V((-D.y, D.x, 0)); m = max(4, round((b - a).length / .19))
            for j in range(1, m):
                t = j / m * n; q = p[int(t)].lerp(p[min(n, int(t) + 1)], t % 1); rd = random.Random(j * 7 + k); sw = side * rd.uniform(-.03, .03)
                if j % 3 == 0: star_shape(g, Matrix.Translation(q - V((0, 0, .085))) @ Matrix.Rotation(math.atan2(D.y, D.x) + rd.uniform(-.6, .6), 4, 'Z'), .038, brass(), 5, .42, .18); g.tube([q, q - V((0, 0, .050))], .0012, rope(), 3)
                else:
                    f = felt[(j + k) % 4]; w, h = .052, .125; v = [q - D * w, q + D * w, q - D * w * .55 - V((0, 0, h * .5)) + sw * .5, q + D * w * .55 - V((0, 0, h * .5)) + sw * .7, q - V((0, 0, h)) + sw]; e = side * .0022
                    g.add([c + e for c in v] + [c - e for c in v], [(0, 1, 3, 2), (2, 3, 4), (6, 5, 7, 8), (8, 7, 9), (0, 2, 7, 5), (2, 4, 9, 7), (4, 3, 8, 9), (3, 1, 6, 8)], f, crease=60)
        g.done()


def build():
    carpet(); armchair(); table(); nest(); stargazing(); hearth_things(); lantern_line()
