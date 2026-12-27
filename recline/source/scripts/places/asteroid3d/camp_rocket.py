"""The reader's own little rocket: riveted enamel in cream and deep teal, brass bands, three fins, a hatch left open on a warm cabin."""
from camp_kit import *  # noqa: F401,F403
from camp_kit import V, T, TAU, H

CX, CY = 8.8, -4.0
FOOT = 1.46                                             # how far out the fins stand
FINS = [math.radians(a) for a in (90, 210, 330)]
G0 = min(H(CX + FOOT * math.cos(a), CY + FOOT * math.sin(a)) for a in FINS) - .01
AZ = math.radians(150)                                 # the hatch looks at the fire
PR = line([(.40, .62), (.52, .74), (.66, 1.02), (.795, 1.50), (.865, 2.05), (.880, 2.45), (.850, 2.95), (.755, 3.50), (.600, 4.02), (.395, 4.52), (.185, 4.90), (.030, 5.12)], None)
_t = np.linspace(0, 1, 900); _q = PR(_t)
R = lambda z: np.interp(z, _q[:, 1], _q[:, 0])
dR = lambda z: (R(np.asarray(z) + .01) - R(np.asarray(z) - .01)) / .02
P = lambda a, z, o=0.0: np.stack([CX + (R(z) + o) * np.cos(a), CY + (R(z) + o) * np.sin(a), G0 + z + 0 * a], -1)
SEAM = 3.18                                            # cream below, teal nose above
HATCH = dict(z=1.98, w=.335, h=.62, p=5.0); PORTS = (dict(a=AZ, z=2.93, r=.150), dict(a=AZ + math.radians(105), z=2.62, r=.165), dict(a=AZ - math.radians(100), z=2.62, r=.165))


def normal(a, z):
    s = dR(z); n = np.stack([np.cos(a), np.sin(a), -s + 0 * a], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True)


def outline(a0, z0, w, h, p, n):
    """A rounded opening on the hull as angles and heights; its first point lies to the right."""
    t = np.arange(n) * TAU / n; c, s = np.cos(t), np.sin(t); r = (np.abs(c) ** p + np.abs(s) ** p) ** (-1 / p); x, z = r * c * w, r * s * h; return a0 + x / R(z0 + z), z0 + z


def hull():
    """The skin, with real openings: the grid is cut round each and drawn in to its outline."""
    cuts = [(AZ, HATCH['z'], HATCH['w'], HATCH['h'], HATCH['p'], 48, 0)] + [(q['a'], q['z'], q['r'], q['r'], 2, 24, 1) for q in PORTS]; NA, zs = 72, np.unique(np.round(np.concatenate([np.linspace(.62, SEAM, 24), np.linspace(SEAM, 5.10, 20)]), 5)); A = AZ + np.arange(NA) * TAU / NA + TAU / NA / 2
    a, z = np.meshgrid(np.append(A, A[0] + TAU), zs, indexing='ij'); mid_a, mid_z = (a[:-1, :-1] + a[1:, 1:]) / 2, (z[:-1, :-1] + z[1:, 1:]) / 2; keep = np.ones(mid_a.shape, bool); wrap = lambda q: (q + math.pi) % TAU - math.pi; todo = []
    for (a0, z0, w, h, p, n, port) in cuts:
        x = np.abs(wrap(mid_a - a0)) * R(z0); hit = (x < w + .055) & (np.abs(mid_z - z0) < h + .05); keep &= ~hit; todo.append((a0, z0, w, h, p, n, hit))
    lo, hi = Wood('camp_rocket_hull', enamel('cream'), 'map', crease=80), Wood('camp_rocket_nose', enamel('teal'), 'map', crease=80); uv = lambda a, z: np.stack([wrap(a - AZ - math.pi * .999) * .80 + 3, z], -1)
    idx = np.arange(a.size).reshape(a.shape)
    for w_, sel in ((lo, mid_z < SEAM), (hi, mid_z > SEAM)):
        k = keep & sel; f = np.stack([idx[:-1, :-1][k], idx[1:, :-1][k], idx[1:, 1:][k], idx[:-1, 1:][k]], -1); used, inv = np.unique(f, return_inverse=True); U = np.stack([(a - AZ) * .80, z], -1).reshape(-1, 2); w_.add(P(a, z).reshape(-1, 3)[used], inv.reshape(-1, 4).tolist(), U[used], normal(a, z).reshape(-1, 3)[used])
    for (a0, z0, w, h, p, n, hit) in todo:                 # from the ragged hole in the grid to the smooth outline
        i, j = np.where(hit); order = np.unique(((mid_a[:, 0] - a0 + math.pi) % TAU)[np.unique(i)]); ia = sorted(np.unique(i), key=lambda q: wrap(mid_a[q, 0] - a0)); j0, j1 = j.min(), j.max(); e = [wrap(a[ia[0], 0] - a0)] + [wrap(a[q + 1, 0] - a0) if q + 1 < a.shape[0] else 0 for q in ia]; Z = zs[j0:j1 + 2]
        ringp = [(e[-1], q) for q in Z] + [(q, Z[-1]) for q in e[::-1][1:]] + [(e[0], q) for q in Z[::-1][1:]] + [(q, Z[0]) for q in e[1:-1]]; B = np.array(ringp); r0 = float(R(z0)); ang = np.arctan2((B[:, 1] - z0) / h, B[:, 0] * r0 / w); order = np.argsort(ang); B, ang = B[order], ang[order]
        t = ang; c, s = np.cos(t), np.sin(t); q = (np.abs(c) ** p + np.abs(s) ** p) ** (-1 / p); oz = z0 + q * s * h; oa = q * c * w / R(oz); m = len(B); aa = np.concatenate([B[:, 0], oa]) + a0; zz = np.concatenate([B[:, 1], oz]); (lo if z0 < SEAM else hi).add(P(aa, zz), [(k, (k + 1) % m, m + (k + 1) % m, m + k) for k in range(m)], np.stack([(aa - AZ) * .80, zz], -1), normal(aa, zz))
    lo.done(); hi.done()


def band(g, z, w, t, mat, n=72):
    """A flat hoop round the hull, standing t proud."""
    zz = [z - w / 2, z - w / 2, z - w / 2 + t * .6, z + w / 2 - t * .6, z + w / 2, z + w / 2]; o = [-.004, t * .5, t, t, t * .5, -.004]; g.lathe([(float(R(a)) + b, a) for a, b in zip(zz, o)], mat, n, at=(CX, CY, G0))


def frame(g, a0, z0, w, h, p, n, sec, mat):
    """A brass surround that lies on the hull. sec: [(outwards from the opening, proud of the hull)]"""
    t = np.arange(n) * TAU / n; rows = []
    for o, d in sec:
        c, s = np.cos(t), np.sin(t); q = (np.abs(c) ** p + np.abs(s) ** p) ** (-1 / p); x, z = q * c * w, q * s * h; nx, nz = np.sign(c) * np.abs(c) ** (p - 1) / w ** 0, np.sign(s) * np.abs(s) ** (p - 1); l = np.hypot(nx, nz); x, z = x + o * nx / l, z0 + z + o * nz / l; aa = a0 + x / R(z); rows.append(P(aa, z) + normal(aa, z) * d)
    k = len(rows); v = np.concatenate(rows); f = [((i) * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(k - 1) for j in range(n)]; F_ = f[(k // 2 - 1) * n]; x = np.cross(v[F_[1]] - v[F_[0]], v[F_[3]] - v[F_[0]])
    if x @ normal(np.array(a0), np.array(z0)) < 0: f = [q[::-1] for q in f]
    g.add([tuple(q) for q in v], f, mat, crease=40); return rows


def trim():
    g = Geo('camp_rocket_brass'); b, d = brass(), dull(); r = random.Random(3)
    band(g, SEAM, .070, .012, b); band(g, 1.16, .050, .010, d); band(g, 4.42, .040, .009, b, 48)
    rv = []
    for z, n, o in ((SEAM + .022, 48, .012), (SEAM - .022, 48, .012), (1.16, 40, .010), (4.42, 26, .009)): rv += [(P(q, z, o), normal(np.array(q), np.array(z))) for q in np.arange(n) * TAU / n]
    hit = lambda q, z: any(math.hypot(((q - c['a'] + math.pi) % TAU - math.pi) * R(z), z - c['z']) < c['r'] + .085 for c in PORTS) or (abs((q - AZ + math.pi) % TAU - math.pi) * R(z) < HATCH['w'] + .13 and abs(z - HATCH['z']) < HATCH['h'] + .11)
    for m in (dict(k='camp_rivets_cream', c=enamel_flat('cream'), rows=[(2.30, 48)], seams=(1.22, SEAM - .06)), dict(k='camp_rivets_teal', c=enamel_flat('teal'), rows=[(3.82, 34)], seams=(SEAM + .06, 4.38))):
        h = Geo(m['k']); q = []
        for z, n in m['rows']: q += [(P(a, z), normal(np.array(a), np.array(z))) for a in np.arange(n) * TAU / n if not hit(a, z)]
        for k in range(6):
            a = AZ + math.radians(38) + k * TAU / 6 + (TAU / 12 if m['k'].endswith('teal') else 0); q += [(P(a + s * .014 / 1, z), normal(np.array(a), np.array(z))) for s in (0,) for z in np.arange(m['seams'][0], m['seams'][1], .10) if not hit(a, z)]
        rivets(h, q, m['c'], .0082); h.done()
    # portholes: a stout ring with bolts, thick glass
    c = Geo('camp_rocket_glass'); hinge = Geo('camp_hatch')
    for p in PORTS:
        s = [(-.012, -.055), (-.012, .010), (-.004, .020), (.010, .024), (.040, .024), (.052, .014), (.052, -.006)]; frame(g, p['a'], p['z'], p['r'], p['r'], 2, 36 if p['a'] == AZ else 24, s, b); rv += [(P(p['a'] + (p['r'] + .026) * math.cos(t) / R(p['z']), p['z'] + (p['r'] + .026) * math.sin(t), .023), normal(np.array(p['a']), np.array(p['z']))) for t in (np.arange(8) + .5) * TAU / 8]
        M = Matrix.Translation(V(P(p['a'], p['z'], -.018))) @ V(normal(np.array(p['a']), np.array(p['z']))).to_track_quat('Z', 'Y').to_matrix().to_4x4()
        with c.at(M): c.lathe([(p['r'] + .002, 0), (p['r'] * .7, .012), (0, .018)], pane(), 24); c.lathe([(0, .004), (p['r'] * .7, -.002), (p['r'] + .002, -.012)], pane(), 24)
        for k in (-.5, .5): g.tube([M @ V((k * p['r'], -p['r'] * .86, .014)), M @ V((k * p['r'], p['r'] * .86, .014))], .0055, b, 6)
    c.done(); s = [(-.012, -.060), (-.012, .012), (-.004, .020), (.050, .020), (.060, .010), (.060, -.006)]; frame(g, AZ, HATCH['z'], HATCH['w'], HATCH['h'], HATCH['p'], 56, s, b); t = np.arange(26) * TAU / 26; cs, sn = np.cos(t), np.sin(t); q = (np.abs(cs) ** 5 + np.abs(sn) ** 5) ** -.2; zz = HATCH['z'] + q * sn * (HATCH['h'] + .028); rv += [(P(a, z, .019), normal(np.array(a), np.array(z))) for a, z in zip(AZ + q * cs * (HATCH['w'] + .028) / R(zz), zz)]
    rivets(g, rv, d, .0085)
    # the nose: brass cap and a star
    g.lathe([(float(R(4.90)) + .004, 4.895), (float(R(4.90)) + .012, 4.90), (float(R(4.93)) + .012, 4.93), (float(R(5.02)) + .004, 5.02), (.030, 5.12), (.034, 5.135), (.030, 5.15), (.012, 5.17), (.010, 5.40), (0, 5.41)], b, 24, at=(CX, CY, G0)); star_shape(g, Matrix.Translation((CX, CY, G0 + 5.50)) @ Matrix.Rotation(AZ + math.pi / 2, 4, 'Z'), .115, b, 8, .38, .16); ring(g, .034, G0 + 5.26, .006, b, 14, 5, (CX, CY))
    # below: skirt, bell and pipes
    g.lathe([(.30, .60), (.40, .60), (.425, .625), (.42, .66), (.41, .70)], d, 40, at=(CX, CY, G0)); g.lathe([(.265, .19), (.285, .19), (.290, .205), (.255, .30), (.195, .42), (.155, .50), (.150, .56), (.20, .62)], copper(), 26, at=(CX, CY, G0)); g.lathe([(.14, .60), (.140, .50), (.18, .42), (.24, .30), (.262, .20)], dark(), 22, at=(CX, CY, G0))
    for z, k in ((.50, .160), (.42, .200), (.33, .243)): ring(g, k, G0 + z, .009, d, 24, 4, (CX, CY))
    for i in range(6): a = TAU * (i + .5) / 6; e = V((math.cos(a), math.sin(a), 0)); o = V((CX, CY, G0)); g.tube(smooth([o + e * .34 + V((0, 0, .625)), o + e * .345 + V((0, 0, .54)), o + e * .29 + V((0, 0, .46)), o + e * .205 + V((0, 0, .43))], 4), .016, copper(), 7); g.lathe([(.022, 0), (.022, .012), (.016, .016)], d, 8, at=o + e * .34 + V((0, 0, .60)))
    # handholds beside the hatch
    for s in (-1, 1):
        a = AZ + s * (HATCH['w'] + .155) / R(1.98); n = V(normal(np.array(a), np.array(1.98))); p0, p1 = V(P(a, 1.74)), V(P(a, 2.22)); g.tube(smooth([p0, p0 + n * .055 + V((0, 0, .02)), p1 + n * .055 - V((0, 0, .02)), p1], 5), .0095, b, 7)
        for p in (p0, p1):
            with g.at(aim(p, n)): g.lathe([(.024, 0), (.023, .006), (.012, .010)], b, 12)
    g.done()


def enamel_flat(k): return m3.solid('camp_enamel_plain_' + k, dict(cream=(.66, .57, .42), teal=(.028, .135, .145))[k], .32, coat=.3)


def fins():
    w = Wood('camp_rocket_fins', enamel('teal'), 'map', crease=50); g = Geo('camp_rocket_shoes'); b = brass()
    lead = line([(.80, 2.28), (.99, 1.98), (1.18, 1.52), (1.33, 1.00), (1.42, .50), (1.455, .10)], 18); trail = line([(.44, .80), (.70, .74), (.93, .62), (1.10, .42), (1.235, .20), (1.30, .10)], 18); lead[0, 0] = float(R(lead[0, 1])) - .02
    for a in FINS:
        e = np.array([math.cos(a), math.sin(a), 0]); s = np.array([-e[1], e[0], 0]); c = np.array([CX, CY, G0]); m = 7; j = np.linspace(0, 1, m); Q = lead[:, None] * (1 - j[None, :, None]) + trail[:, None] * j[None, :, None]
        th = .050 * (np.sin(np.pi * (.12 + .76 * j)) ** .6)[None] * np.linspace(1.15, .75, 18)[:, None]
        for k in (-1, 1): X = c + Q[..., :1] * e + Q[..., 1:] * np.array([0, 0, 1.]) + k * th[..., None] * s; w.grid(X, np.stack([Q[..., 0] + (k > 0) * .7, Q[..., 1]], -1), inside=X - k * s)
        for ed, k in ((lead, 0), (trail, -1)): g.tube([V(c + p[0] * e + p[1] * np.array([0, 0, 1.])) for p in ed], .026 if k == 0 else .023, b if k == 0 else dull(), 6)
        rv = []
        for i in range(2, 17, 2):
            for f in (.17, .80): p = lead[i] * (1 - f) + trail[i] * f; t = .050 * math.sin(math.pi * (.12 + .76 * f)) ** .6 * (1.15 - .4 * i / 17); rv += [(V(c + p[0] * e + p[1] * np.array([0, 0, 1.]) + k * s * (t - .001)), V(k * s)) for k in (-1, 1)]
        rivets(g, rv, dull(), .0085); p = c + 1.378 * e; z = H(p[0], p[1]) - G0
        g.lathe([(0, z - .03), (.165, z - .03), (.172, z - .012), (.168, z + .012), (.120, z + .026), (.075, z + .034), (.058, z + .060), (.066, z + .080), (.052, z + .115), (0, z + .13)], b, 24, at=(p[0], p[1], G0)); ring(g, .150, G0 + z + .018, .0045, dull(), 24, 4, (p[0], p[1]))
    w.done(); g.done()


def cabin():
    """What the open hatch and the portholes show: lined walls, a padded bunk seat, gauges, a shelf, a lamp."""
    rin = lambda z: np.minimum(R(z) - .055, .80); zf, zc = 1.345, 3.30; w = Wood('camp_cabin_wall', enamel('cream'), 'vert', crease=80); a = np.linspace(0, TAU, 49); zs = np.linspace(zf, zc, 15); A, Z = np.meshgrid(a, zs, indexing='ij'); X = np.stack([CX + rin(Z) * np.cos(A), CY + rin(Z) * np.sin(A), G0 + Z], -1)
    mid_a, mid_z = (A[:-1, :-1] + A[1:, 1:]) / 2, (Z[:-1, :-1] + Z[1:, 1:]) / 2; wr = lambda q: (q + math.pi) % TAU - math.pi; keep = ~((np.abs(wr(mid_a - AZ)) * .8 < HATCH['w'] + .045) & (np.abs(mid_z - HATCH['z']) < HATCH['h'] + .05))
    for p in PORTS: keep &= ~(np.hypot(wr(mid_a - p['a']) * .8, mid_z - p['z']) < p['r'] + .06)
    i = np.arange(A.size).reshape(A.shape); f = np.stack([i[:-1, :-1][keep], i[:-1, 1:][keep], i[1:, 1:][keep], i[1:, :-1][keep]], -1); w.add(X.reshape(-1, 3), f.tolist(), np.stack([A * .8, Z], -1).reshape(-1, 2), np.stack([-np.cos(A), -np.sin(A), 0 * A], -1).reshape(-1, 3)); w.done()
    g = Geo('camp_cabin'); g.lathe([(0, zf), (float(rin(zf)), zf)][::-1], m3.solid('camp_cabin_floor', (.10, .055, .030), .5), 40, at=(CX, CY, G0)); g.lathe([(float(rin(zc)) + .02, zc), (.5, zc + .10), (0, zc + .16)][::1], enamel_flat('cream'), 32, at=(CX, CY, G0))
    # lining between the skin and the cabin, all the way round the hatch and the ports
    for (a0, z0, w_, h, p, n) in [(AZ, HATCH['z'], HATCH['w'], HATCH['h'], HATCH['p'], 48)] + [(q['a'], q['z'], q['r'], q['r'], 2, 28) for q in PORTS]:
        t = np.arange(n) * TAU / n; c, s = np.cos(t), np.sin(t); q = (np.abs(c) ** p + np.abs(s) ** p) ** (-1 / p); wide = 1.0
        def loop(o, d): x, z = q * c * (w_ + o), z0 + q * s * (h + o); aa = a0 + x / R(z); return P(aa, z) - normal(aa, z) * d
        rows = [loop(-.010, .010), loop(-.004, .055), loop(.02, .075), loop(.12, .085)]; v = np.concatenate(rows); F_ = [(r * n + j, (r + 1) * n + j, (r + 1) * n + (j + 1) % n, r * n + (j + 1) % n) for r in range(3) for j in range(n)]; x = np.cross(v[F_[0][1]] - v[F_[0][0]], v[F_[0][3]] - v[F_[0][0]]); inw = P(np.array(a0), np.array(z0)) - v[0]
        g.add([tuple(u) for u in v], F_ if x @ inw > 0 else [u[::-1] for u in F_], boxed(), crease=50)
    e = V((math.cos(AZ), math.sin(AZ), 0)); s = V((-e.y, e.x, 0)); O = V((CX, CY, G0)); W = lambda x, y, z: O + s * x + e * y + V((0, 0, z)); back = lambda x: -math.sqrt(max(.01, .70 ** 2 - x * x)); M = Matrix.Translation(O) @ Matrix((( s.x, e.x, 0, 0), (s.y, e.y, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))
    # bunk seat across the back
    with g.at(M):
        n = 14; xs = np.linspace(-.60, .60, n + 1); front = -.17; out = [(x, back(x) + .02) for x in xs]; v = [(x, y, 1.70) for x, y in out] + [(x, front, 1.70) for x in xs[::-1]]; g.add(v, [tuple(range(len(v)))][::1], boxed(), flat=True); g.box((-.62, front - .012, zf), (.62, front + .012, 1.715), boxed(), .005)
        for x in (-.30, 0, .30): g.box((x - .115, front + .012, 1.41), (x + .115, front + .020, 1.65), boxed(), .004); g.bead((x, front + .030, 1.60), .012, brass(), 8)
        for z in (2.36,):                                    # shelf with a fiddle rail
            v = [(x, back(x) + .005, z) for x in xs] + [(x, back(x) * .72, z) for x in xs[::-1]]; nn = len(v); g.add(v + [(a_, b_, c_ - .018) for a_, b_, c_ in v], [tuple(range(nn)), tuple(range(2 * nn - 1, nn - 1, -1))] + [(q, nn + q, nn + (q + 1) % nn, (q + 1) % nn) for q in range(nn)], boxed(), flat=True); g.tube([(x, back(x) * .72, z + .045) for x in xs], .005, brass(), 5)
        for sx, nm, z in ((-.40, 'dial', 2.72), (-.14, 'dial2', 2.78), (.14, 'dial', 2.78), (.40, 'dial2', 2.72), (-.27, 'dial2', 2.98), (.27, 'dial', 2.98), (0, 'dial', 3.04)):
            r_ = .068 if z < 2.75 or sx == 0 else .056; fr = Matrix.Translation((sx, back(sx) + .012, z)) @ V((-sx, -back(sx), 0)).to_track_quat('Z', 'Y').to_matrix().to_4x4(); c = cell(nm, 5)
            with g.at(fr): g.lathe([(r_, 0), (r_ + .012, .004), (r_ + .012, .022), (r_ + .002, .028), (r_ - .002, .018)], brass(), 20); g.add([(r_ * math.cos(TAU * q / 20), r_ * math.sin(TAU * q / 20), .016) for q in range(20)], [tuple(range(20))], charts(), [((c[0] + c[2]) / 2 + (c[2] - c[0]) / 2 * math.cos(TAU * q / 20), (c[1] + c[3]) / 2 + (c[3] - c[1]) / 2 * math.sin(TAU * q / 20)) for q in range(20)], flat=True)
        for x in (-.52, -.27, 0, .27, .52): g.tube([(x, back(x) + .010, 2.42), (x, back(x) + .010, 3.12)], .009, copper(), 6)
    g.done()
    def seat():
        w_, d_ = .56, .20; fs.squab('camp_bunk', w_, d_, 0, .085, teal(), gold(), 5, 18, 8, .028, .018, ((.1, 0, .2),), .05, tufts=(4, 1), vert=True)
    deg = math.degrees(AZ) - 90 + 180 - 180; o = m3.collect(seat); m3.group(o, W(0, -.385, 1.706), deg)
    f_ = np.array((*e.xy, .30)); cushion('bunk_cushion', tuple(W(-.27, -.40, 1.99)), f_ + np.array(s) * .35, (*(-e.xy * .3), 1), .36, .34, .14, 'bouquet', None, 33, rot=6, sag=.04); cushion('bunk_cushion_red', tuple(W(.25, -.42, 1.985)), f_ - np.array(s) * .3, (*(-e.xy * .3), 1), .35, .33, .15, None, winered(), 35, rot=-9, sag=.05)
    b = Geo('camp_cabin_books', sharp=50); r = random.Random(8); x = -.42
    while x < .12: bw = r.uniform(.030, .050); yb = back(x + bw / 2) * .745; tk.book(b, M @ Matrix.Translation((x + bw, yb, 2.3605)) @ Matrix.Rotation(math.pi, 4, 'Z'), r.randrange(12), bw, r.uniform(.17, .23), min(.15, .97 * -(back(x) - yb)), clasps=False, rnd=r, fore=True); x += bw + .001
    mug(b, T(W(.24, back(.24) * .83, 2.3605), 40), enamel_solid_teal()); b.done()
    paper_lantern(Matrix.Translation(W(.0, .16, 3.38)), .80, 18, 3)


def door_and_ladder():
    e = V((math.cos(AZ), math.sin(AZ), 0)); s = V((-e.y, e.x, 0)); n0 = 40; w, h, p = HATCH['w'] + .018, HATCH['h'] + .018, HATCH['p']; g = Geo('camp_hatch'); d = Wood('camp_hatch_skin', enamel('cream'), 'vert', crease=60)
    # the door keeps the hull's curve; it has swung wide on its left hinges
    t = np.arange(n0) * TAU / n0; c, sn = np.cos(t), np.sin(t); q = (np.abs(c) ** p + np.abs(sn) ** p) ** (-1 / p); hinge = V(P(AZ + (HATCH['w'] + .085) / R(1.98), 1.98, .030)); az = AZ + (HATCH['w'] + .085) / R(1.98); swing = math.radians(118); Mz = Matrix.Translation(hinge) @ Matrix.Rotation(swing, 4, 'Z') @ Matrix.Translation(-hinge)
    def loop(k, o): x, z = q * c * w * k, HATCH['z'] + q * sn * h * k; a = AZ + x / R(z); return np.array([tuple(Mz @ V(v)) for v in P(a, z) + normal(a, z) * o])
    uv = lambda k: np.stack([q * c * w * k + .3, HATCH['z'] + q * sn * h * k], -1)
    for o, sg in ((.036, 1), (-.004, -1)):
        rows = [loop(k, o) for k in (1.0, .75, .5, .25)]; v = np.concatenate(rows + [loop(0, o)[:1]]); U = np.concatenate([uv(k) for k in (1.0, .75, .5, .25)] + [uv(0)[:1]]); f = [(r * n0 + j, r * n0 + (j + 1) % n0, (r + 1) * n0 + (j + 1) % n0, (r + 1) * n0 + j) for r in range(3) for j in range(n0)] + [(3 * n0 + j, 3 * n0 + (j + 1) % n0, 4 * n0) for j in range(n0)]; N = np.array(Mz)[:3, :3] @ np.array((e.x, e.y, 0)); x = np.cross(v[f[0][1]] - v[f[0][0]], v[f[0][3]] - v[f[0][0]]); f = f if (x @ N) * sg > 0 else [u[::-1] for u in f]; d.add(v, f, U, np.tile(N * sg, (len(v), 1)))
    d.done(); rows = [loop(.985, -.008), loop(1.0, -.004), loop(1.012, .004), loop(1.012, .030), loop(1.0, .040), loop(.955, .042), loop(.945, .034)]; v = np.concatenate(rows); f = [(r * n0 + j, r * n0 + (j + 1) % n0, (r + 1) * n0 + (j + 1) % n0, (r + 1) * n0 + j) for r in range(6) for j in range(n0)]; F_ = f[2 * n0]; x = np.cross(v[F_[1]] - v[F_[0]], v[F_[3]] - v[F_[0]]); cc = v.mean(0); f = f if x @ (v[F_[0]] - cc) > 0 else [u[::-1] for u in f]; g.add([tuple(u) for u in v], f, brass(), crease=40)
    IN = lambda x, z, o: Mz @ V(P(np.array(AZ + x / R(z)), np.array(z), o)); rv = []; q2 = lambda k: [(IN(a_ * w * k, HATCH['z'] + b_ * h * k, -.004)) for a_, b_ in zip(q * c, q * sn)]
    ring_pts = q2(.80); g.tube(ring_pts, .010, dull(), 6, closed=True); hub = IN(0, HATCH['z'], -.012); N = (Mz.to_3x3() @ -e).normalized()
    with g.at(aim(hub, N)):                                      # the wheel that dogs it shut
        g.lathe([(.034, -.012), (.034, .004), (.018, .012), (.016, .045), (.024, .050), (.022, .064), (0, .068)], brass(), 16); g.tube([(.115 * math.cos(TAU * i / 24), .115 * math.sin(TAU * i / 24), .055) for i in range(24)], .010, brass(), 6, closed=True)
        for i in range(4): a = TAU * i / 4 + .3; g.tube([(.018 * math.cos(a), .018 * math.sin(a), .055), (.115 * math.cos(a), .115 * math.sin(a), .055)], .007, brass(), 6)
        for i in range(2): a = math.pi / 2 + i * math.pi; g.tube([(.03 * math.cos(a), .03 * math.sin(a), .006), (0, (h - .05) * math.sin(a), .006)], .010, dull(), 6)
    for z in (1.60, 2.36):                                       # hinges
        a = az; b0 = V(P(np.array(a), np.array(z), .004)); g.tube([b0 + V((0, 0, -.05)) + e * .02, b0 + V((0, 0, .05)) + e * .02], .016, brass(), 10); g.tube([b0 + e * .015 - s * .0, V(P(np.array(AZ + (HATCH['w'] + .02) / R(z)), np.array(z), .022))], .010, brass(), 6); g.tube([b0 + e * .02, IN(w * .80, z, .044)], .011, brass(), 6)
    g.done()
    # ladder: oak rungs, brass strings, hooked over the sill, its feet on the ground
    g = Geo('camp_ladder'); top_z = HATCH['z'] - HATCH['h'] + .035; o = V((CX, CY, G0)); r_t = float(R(top_z)); r_b = r_t + .46; b = brass(); W = .165
    foot = [o + e * r_b + s * k * (W + .025) for k in (-1, 1)]; gz = [H(f.x, f.y) - .012 for f in foot]
    for k, f, z in zip((-1, 1), foot, gz):
        tp = o + e * (r_t + .050) + s * k * W + V((0, 0, top_z + .02)); bt = V((f.x, f.y, z)); g.tube([bt, tp, tp + V((0, 0, .045)) - e * .010, tp + V((0, 0, .062)) - e * .045, tp + V((0, 0, .040)) - e * .085], .0135, b, 8); g.lathe([(0, -.004), (.034, -.004), (.036, .006), (.020, .020), (.015, .050)], dull(), 12, at=bt)
    w_ = Wood('camp_ladder_rungs', oak()); n = 5; e3 = np.array(tuple(e))
    for i in range(n):
        t = (i + .7) / (n + .15); pp = [(V((f.x, f.y, z))).lerp(o + e * (r_t + .050) + s * k * W + V((0, 0, top_z + .02)), t) for k, f, z in zip((-1, 1), foot, gz)]; w_.run([tuple(pp[0] - s * .022), tuple(pp[1] + s * .022)], (0, 0, 1), [(-.034, -.011), (.034, -.011), (.034, .007), (.028, .012), (-.028, .012), (-.034, .007)])
        for q_, k in zip(pp, (-1, 1)):
            with g.at(aim(q_ + s * k * .020, s * k)): g.lathe([(.012, 0), (.011, .005), (0, .008)], dull(), 8)
    w_.done(); g.done()


def crate(x, y, turn, l, d, h, seed, open_=False, z=None, name='camp_crate'):
    """A slatted packing case with iron corners."""
    w = Wood(name, grey_oak(), seed=seed); r = random.Random(seed); z = low(x, y, min(l, d) * .5) if z is None else z; n = max(2, round(h / .115)); b = h / n; t = .016; g = Geo(name + '_iron'); M = T((x, y, z), turn); g.M = M; strap = lambda lo, hi: tk.qbox(g, lo, hi, iron(), lambda *q: (0, 0))
    with w.at(np.array(M)):
        for i in range(n):
            j = lambda: r.uniform(-.0025, .0025)
            for s in (-1, 1): w.box((-l / 2 + j(), s * d / 2 - t / 2 * (1 + s), i * b + .003), (l / 2 + j(), s * d / 2 + t / 2 * (1 - s), (i + 1) * b - .003), .0025, wob=.0010); w.box((s * l / 2 - t / 2 * (1 + s), -d / 2 + t, i * b + .003), (s * l / 2 + t / 2 * (1 - s), d / 2 - t, (i + 1) * b - .003), .0025, wob=.0010)
        for sx in (-1, 1):
            for sy in (-1, 1): w.box((sx * (l / 2 - t) - .032 * (sx > 0), sy * (d / 2 - t) - .032 * (sy > 0), 0), (sx * (l / 2 - t) + .032 * (sx < 0), sy * (d / 2 - t) + .032 * (sy < 0), h - .004), .003, grain='z')
        m = max(3, round(d / .115))
        if not open_:
            for i in range(m): w.box((-l / 2 - .008, -d / 2 + i * d / m + .002, h), (l / 2 + .008, -d / 2 + (i + 1) * d / m - .002, h + t), .003, wob=.0012)
        w.box((-l / 2 + t, -d / 2 + t, .01), (l / 2 - t, d / 2 - t, .024), .002)
    w.done(); top = h + (0 if open_ else t); rv = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for zz in (.028, h - .028): strap((sx * (l / 2 + .0015) - (.055 if sx > 0 else 0), sy * (d / 2 + .0015) - .0015 * (sy > 0) - .0015 * (sy < 0) * 0, zz - .016), (sx * (l / 2 + .0015) + (.055 if sx < 0 else 0), sy * (d / 2 + .0015) + .0015, zz + .016)); strap((sx * (l / 2 + .0015) - .0015, sy * (d / 2 + .0015) - (.055 if sy > 0 else 0), zz - .016), (sx * (l / 2 + .0015) + .0015, sy * (d / 2 + .0015) + (.055 if sy < 0 else 0), zz + .016)); rv += [((sx * (l / 2 - .040), sy * (d / 2 + .003), zz), (0, sy, 0)), ((sx * (l / 2 + .003), sy * (d / 2 - .040), zz), (sx, 0, 0))]
    rivets(g, rv, iron(), .0055); g.done(); return M, z + top


def beside():
    """Luggage at the foot: two crates, a carpet bag's worth of things, a coil of rope over the lot."""
    M, z = crate(7.72, -5.28, 24, .74, .50, .44, 3); M2, z2 = crate(7.02, -5.55, -12, .52, .42, .32, 7, open_=True); m, z3 = crate(7.80, -5.24, 40, .46, .34, .26, 9, z=z + .001)
    storm_lantern(T((7.86, -5.18, z3), 10), 1.0, 9, hung=False); q = lambda x, y, zz=0: M2 @ V((x, y, zz))
    g = Geo('camp_crate_charts'); r = random.Random(4)
    for i, (x, y) in enumerate(((-.14, .08), (-.05, .10), (-.15, -.02), (-.06, .0), (-.10, .055))): rolled(g, q(x, y, .03), (r.uniform(-.13, .13) - .05, r.uniform(-.1, .1), 1), r.uniform(.44, .60), .022, 'orbits' if i % 2 else 'blank')
    g.done(); a = math.radians(-12); folded('crate_blanket', tuple(q(.10, 0, .20)), -12, .26, .32, 4, wool('teal', (.050, .165, .165)), .030, None, 6)
    # rope, coiled by the ladder's foot
    x, y = 7.28, -2.35; rope_coil((x, y, high(x, y, .22) - .004), .235, 5, .0140, 2, 5, [(x + .30, y - .02, H(x + .30, y - .02) + .010), (x + .52, y + .10, H(x + .52, y + .10) + .010), (x + .60, y + .32, H(x + .60, y + .32) + .008)])
    x, y = 10.05, -2.75; b = Bag('camp_rocket_stones', stone()); [rock(b, (x + u, y + v, H(x + u, y + v) + s * .15), (s, s * .85, s * .7), 60 + i, 5, 9, turn=i * 70) for i, (u, v, s) in enumerate(((0, 0, .5), (.42, .15, .26), (-.30, .26, .19)))]; b.done()


def build():
    hull(); trim(); fins(); cabin(); door_and_ladder(); beside()
