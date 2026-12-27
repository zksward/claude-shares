"""The observatory: a round low wall of fitted stones, a glass dome on brass ribs, and everything someone who watches stars keeps close."""
from camp_kit import *  # noqa: F401,F403
from camp_kit import V, T, TAU, H
from things import quill

CX, CY = -7.5, 3.6
R0, R1 = 2.28, 2.60                                     # inner and outer face of the wall
GR, ZW = 2.44, .72                                     # radius of the glass at the wall, top of the wall above the floor's ground
TOP = 3.42                                             # crown of the glass
DOOR = math.radians(13)                                # half the gap, seen from the middle
F = max(H(CX + r * math.cos(a), CY + r * math.sin(a)) for r in (0, .6, 1.2, 1.8, 2.25) for a in np.arange(16) * TAU / 16) + .045     # the floor
G0 = min(H(CX + 2.45 * math.cos(a), CY + 2.45 * math.sin(a)) for a in np.arange(24) * TAU / 24)
at = lambda deg, r, z=0.0: V((CX + r * math.cos(math.radians(deg)), CY + r * math.sin(math.radians(deg)), F + z))
radius = lambda z: GR * math.sqrt(max(0, 1 - ((z - ZW) / (TOP - ZW)) ** 2))   # of the glass, z above F


def wall():
    b = Bag('camp_dome_wall', wallstone()); g = np.random.default_rng(3); z = G0 - .10; top = F + ZW - .055; k = 0; hs = np.array([.27, .22, .19, .17]); hs = hs / hs.sum() * (top - z); D = ball(3)
    for c, h in enumerate(hs):
        a0, a1 = DOOR * .98, TAU - DOOR * .98; n = [27, 33, 31, 38][c]; w = g.uniform(.5, 1.6, n); e = a0 + (a1 - a0) * np.concatenate([[0], np.cumsum(w) / w.sum()])
        for i in range(n):
            l, r = e[i], e[i + 1]; m, s = (l + r) / 2, (r - l) / 2; p = 12 if min(i, n - 1 - i) == 0 else g.uniform(7, 11); q = D / (np.abs(D) ** p).sum(-1, keepdims=True) ** (1 / p)      # a squarish lump
            q = q * (1 + .05 * noise(q[..., 0] * 1.0 + k, q[..., 1] + q[..., 2], k, 1.6))[..., None]; gap = .0035 / R0; th = m + q[..., 0] * (s - gap) * g.uniform(.99, 1.03); d = (R1 - R0) / 2 + .02 * g.uniform(-.6, 1.0); rr = (R0 + R1) / 2 + q[..., 1] * d; Z = z + h / 2 + q[..., 2] * (h / 2 + .002) 
            closed(b, np.stack([CX + rr * np.cos(th), CY + rr * np.sin(th), Z], -1)[:, ::-1]); k += 1  # turned about, or the stones would be inside out
        z += h
    b.done()
    # a dark core that no light passes, and the coping the glass stands on
    m = Bag('camp_dome_core', stone_dark()); a = np.linspace(DOOR * 1.15, TAU - DOOR * 1.15, 60); sec = [(R0 + .06, G0 - .1), (R1 - .06, G0 - .1), (R1 - .06, top - .01), (R0 + .06, top - .01)]
    m.grid(np.array([[(CX + r * math.cos(t), CY + r * math.sin(t), h) for r, h in sec] for t in a]), inside=np.array([[(CX + 2.44 * math.cos(t), CY + 2.44 * math.sin(t), F + .3)] for t in a]), wv=True); m.done()
    w = Wood('camp_dome_coping', oak()); a = np.linspace(DOOR, TAU - DOOR, 73)
    w.run(np.stack([CX + 2.44 * np.cos(a), CY + 2.44 * np.sin(a), 0 * a + F + ZW - .055], -1), (0, 0, 1), [(-.20, 0), (.20, 0), (.20, .035), (.185, .048), (-.185, .048), (-.20, .035)]); w.done()


def stone_dark(): return m3.solid('camp_mortar', (.09, .083, .075), .95)


def floor():
    w = Wood('camp_dome_floor', oak(), 'map'); R = R0 + .015; b = .148; y = -R; k = 0
    while y < R - .01:
        y1 = min(y + b, R - .001); f = lambda q: math.sqrt(max(1e-6, R * R - q * q)); n = 4 if abs((y + y1) / 2) > R * .6 else 2; ys = np.linspace(y + .0018, y1 - .0018, n + 1); right = [(f(q), q) for q in ys]; left = [(-f(q), q) for q in ys[::-1]]
        joint = (-.7, .4, -.1, .9, -1.2)[k % 5]; out = right + left; fl = f((y + y1) / 2)
        for part in ((lambda p: [(max(x, joint + .001), q) for x, q in p]), (lambda p: [(min(x, joint - .001), q) for x, q in p])) if abs(joint) < fl - .3 else (lambda p: p,):
            with w.at(np.array([[1, 0, 0, CX], [0, 1, 0, CY], [0, 0, 1, F], [0, 0, 0, 1.]]) @ np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1.]])): w.plate([(x, q) for x, q in part(out)][::1], 0, 0 + .02, .0028, grain='x', back=False)
        y = y1; k += 1
    w.done()
    # threshold: a worn slab outside, a brass strip, and a coir mat
    b = Bag('camp_dome_step', stone()); x, y = CX + 2.92, CY; rock(b, (x, y, H(x, y) - .02), (.66, 1.12, .30), 77, 9, 8, .72, 3, .02, 24); b.done(); t = Geo('camp_dome_threshold'); t.box((CX + R0 - .06, CY - .52, F - .10), (CX + R1 + .02, CY + .52, F + .008), boxed(), .006); t.box((CX + R0 - .02, CY - .52, F + .008), (CX + R0 + .02, CY + .52, F + .013), brass(), .002); t.done()


def round_carpet():
    n, m = 64, 9; R = 1.22; cx, cy = CX + .08, CY + .12; b = Bag('camp_dome_rug', round_rug(), False); a = np.arange(n) * TAU / n; r = np.linspace(0, 1, m + 1)[1:]; P, U = [], []
    for q in r: P.append(np.stack([cx + R * q * np.cos(a), cy + R * q * np.sin(a), 0 * a + F + .010 + .0025 * noise(R * q * np.cos(a), R * q * np.sin(a), 4, .4) * (q < 1)], -1)); U.append(np.stack([.5 + .488 * q * np.cos(a), .5 + .488 * q * np.sin(a)], -1))
    P.append(P[-1] * (1, 1, 0) + (0, 0, F - .002)); U.append(U[-1]); i0 = np.array([cx, cy, F - 5]); n1 = n + 1; Pw = [np.vstack([p, p[:1]]) for p in P]; Uw = [np.vstack([p, p[:1]]) for p in U]; b.grid(np.stack(Pw), inside=i0, uv=np.stack(Uw)); V_ = np.vstack([P[0], [(cx, cy, F + .010)]]); b.tri(V_, [(i, (i + 1) % n, n) for i in range(n)], np.vstack([U[0], [(.5, .5)]])); b.done()
    e = Bag('camp_dome_rug_edge', wool('madder', (.20, .05, .045))); e.tube(P[m - 1] + (0, 0, .0005), .0060, 5, closed=True); e.done()


# ---- brass and glass -------------------------------------------------------------------------------------------------------------------------
NB = 20; ANG = [DOOR + (TAU - 2 * DOOR) * i / NB for i in range(NB + 1)]; RZ = [ZW, 1.22, 1.72, 2.18, 2.62, 2.98, 3.24, 3.385]; ZD = 2.18
P3 = lambda a, z, o=0.0: V((CX + (radius(z) + o) * math.cos(a), CY + (radius(z) + o) * math.sin(a), F + z))


def dome():
    g = Geo('camp_dome_brass'); br = dull(); c = Geo('camp_dome_glass'); gl = pane(); zs = [ZW + (3.385 - ZW) * math.sin(math.pi / 2 * i / 9) for i in range(10)]
    for a in ANG: g.tube([P3(a, z) for z in zs], lambda t: .020 - .007 * t, br, 5)
    a = 0; g.tube([P3(a, ZD + (3.385 - ZD) * math.sin(math.pi / 2 * i / 6)) for i in range(7)], .010, br, 6)
    for z in RZ:
        pts = [P3(q, z) for q in np.linspace(DOOR, TAU - DOOR, 2 * NB + 1)]
        if z >= ZD - .01: pts = [P3(q, z) for q in np.linspace(DOOR, TAU + DOOR, 2 * NB + 5)[:-1]]
        t = .026 if z == ZW else .012 if z not in (ZD, 3.385) else .018
        if z >= ZD - .01: g.tube(pts, t, br, 5, closed=True)
        else: g.tube(pts, t, br, 5)
    r = radius(3.385); g.lathe([(r + .012, 3.372), (r + .02, 3.392), (r * .82, 3.425), (r * .42, 3.450), (.10, 3.465), (.07, 3.49), (.09, 3.51), (.05, 3.54), (.022, 3.56), (.018, 3.72), (0, 3.73)], br, 24, at=(CX, CY, F)); g.lathe([(0, 3.40), (r * .6, 3.392), (r + .012, 3.372)], br, 24, at=(CX, CY, F))
    # a weathervane: a star that looks ahead, a crescent behind it
    with g.at(Matrix.Translation((CX, CY, F + 3.80)) @ Matrix.Rotation(math.radians(82), 4, 'Z')):
        g.tube([(-.30, 0, 0), (.32, 0, 0)], .008, br, 6); g.lathe([(0, -.03), (.024, -.012), (.026, .008), (0, .03)], br, 10); star_shape(g, Matrix.Translation((.40, 0, 0)), .125, brass(), 8, .38, .14); q = [(-.36 - .125 * math.cos(t), .125 * math.sin(t)) for t in np.linspace(-2.0, 2.0, 15)] + [(-.325 - .105 * math.cos(t), .100 * math.sin(t)) for t in np.linspace(1.95, -1.95, 15)]
        g.slab(q[::-1], -.008, .008, brass()); n = len(q); g.add([(x, .008, z) for x, z in q], [tuple(range(n))], brass(), flat=True)
    # panes, two faces each, every one set a hair differently
    rnd = random.Random(5)
    for i in range(NB + 1):
        a0, a1 = (ANG[i], ANG[i + 1]) if i < NB else (TAU - DOOR, TAU + DOOR)
        for z0, z1 in list(zip(RZ, RZ[1:])):
            if i == NB and z1 <= ZD + .01: continue
            for o in (.003, -.003):
                j = rnd.uniform(-.002, .002); q = [P3(a, z, o + j) for a, z in ((a0, z0), (a1, z0), (a1, z1), (a0, z1))]; c.add(q, [(0, 1, 2, 3) if o > 0 else (3, 2, 1, 0)], gl, flat=True)
    # the doorway: a round-headed frame standing out from the glass, a short glazed roof between
    x = CX + 2.60; w, zs_ = .52, 1.66; arc = [(-w, 0)] + [(-w, zs_)] + [(-w * math.cos(t), zs_ + w * math.sin(t)) for t in np.linspace(0, math.pi, 17)[1:-1]] + [(w, zs_), (w, 0)]; A = [V((x, CY + y, F + z)) for y, z in arc]
    fr = Wood('camp_dome_door', oak()); d = np.array(A); fr.run(np.vstack([d[:1] - (0, 0, .02), d[1:-1], d[-1:] - (0, 0, .02)]), (1, 0, 0), [(-.045, -.055), (.045, -.055), (.045, .045), (.036, .055), (-.036, .055), (-.045, .045)]); fr.done()
    zz = [0] + [zs_] + [min(ZD, zs_ + (ZD - zs_) * k / 5) for k in range(1, 6)]; B = []
    for y, z in arc:
        zb = min(ZD, max(ZW, z)); t = z / (zs_ + w)
        if z <= zs_: B.append(P3(DOOR if y > 0 else -DOOR, zb))
        else: ang = math.atan2(z - zs_, abs(y)) / (math.pi / 2); zt = zs_ + (ZD - zs_) * min(1, ang * 1.7); s = min(1, max(0, (ang - .25) / .75)); B.append(P3(math.copysign(DOOR * (1 - s) , y) if abs(y) > 1e-6 else 0, zt))
    A[0].z = A[-1].z = F + ZW; n = len(A)
    for i in range(n - 1):
        for o in (0, .005):
            e = V((0, 0, 0)); m_ = (A[i] + A[i + 1]) / 2 - V((x, CY, F + 1.2)); m_.x = 0; m_.normalize(); q = [p + m_ * (o - .0025) for p in (A[i], A[i + 1], B[i + 1], B[i])]; c.add(q, [(0, 1, 2, 3) if o else (3, 2, 1, 0)], gl, flat=True)
    for i in (1, 5, 9, 13, n - 2): g.tube([A[i], B[i]], .010, br, 6)
    g.tube([A[0] + V((-.03, 0, .01)), B[0]], .014, br, 6); g.tube([A[-1] + V((-.03, 0, .01)), B[-1]], .014, br, 6)
    # rivets where rib and ring meet
    rv = [(P3(a, z, .016), P3(a, z, 1) - P3(a, z)) for a in ANG for z in RZ[1:4]]; rivets(g, rv, br, .011)
    # a small bell by the door
    p = V((x + .06, CY + w + .02, F + 1.62)); g.tube(smooth([p, p + V((.10, 0, .035)), p + V((.15, 0, .01)), p + V((.15, 0, -.02))], 3), .006, br, 5); g.lathe([(.044, 0), (.041, .004), (.030, .025), (.026, .052), (.012, .066), (0, .068)], brass(), 16, at=p + V((.15, 0, -.095))); g.lathe([(0, 0), (.008, .004), (.006, .016), (0, .02)], br, 6, at=p + V((.15, 0, -.112))); g.tube([p + V((.15, 0, -.11)), p + V((.152, .004, -.24))], .003, winered(), 4)
    g.done(); c.done()


# ---- furniture --------------------------------------------------------------------------------------------------------------------------------
S0, S1 = 124, 214                                      # the bookshelf's ends, in degrees
SR = 2.255; SD = .275; SZ = (.075, .40, .735)            # its back, depth; heights of its boards


def arc_pts(d0, d1, r, z, n): return np.array([tuple(at(d, r, z)) for d in np.linspace(d0, d1, n)])


def bookshelf():
    w = Wood('camp_shelf', oak()); mid = SR - SD / 2; n = 25
    for k, z in enumerate(SZ): w.run(arc_pts(S0, S1, mid, z, n), (0, 0, 1), [(-SD / 2, -.024), (SD / 2, -.024), (SD / 2, -.004), (SD / 2 - .004, 0), (-SD / 2 + .004, 0), (-SD / 2, -.004)] if k < 2 else [(-SD / 2 - .02, -.028), (SD / 2 + .0, -.028), (SD / 2, -.006), (SD / 2 - .006, 0), (-SD / 2 - .012, 0), (-SD / 2 - .02, -.008)])
    w.run(arc_pts(S0, S1, SR - .006, .39, n), (0, 0, 1), [(-.006, -.33), (.006, -.33), (.006, .33), (-.006, .33)])      # back boards
    w.run(arc_pts(S0, S1, SR - SD + .022, .030, n), (0, 0, 1), [(-.012, -.030), (.012, -.030), (.012, .024), (-.012, .024)])  # plinth
    ups = np.linspace(S0, S1, 5)
    for d in ups:
        a = math.radians(d); p = at(d, mid); M = np.array(T(p, d + 90))
        with w.at(M): w.box((-.013, -SD / 2 - .004, 0), (.013, SD / 2, SZ[2] - .026), .004, grain='z')
    w.done(); r = random.Random(21); g = Geo('camp_shelf_books', sharp=50); rin = SR - SD + .012                                    # books stand with their spines .012 behind the shelf's edge
    for lev, (z, room) in enumerate(((SZ[0], .295), (SZ[1], .300))):
        for b in range(4):
            d = ups[b] + math.degrees(.018 / rin); end = ups[b + 1] - math.degrees(.018 / rin); gap = {(0, 1): (.42, .62), (1, 0): (.0, .30), (1, 2): (.55, .86), (0, 3): (.70, 1.0)}.get((lev, b)); d0, span = d, end - d
            lean = 0
            while d < end:
                t = (d - d0) / span
                if gap and gap[0] <= t < gap[1]: d = d0 + span * gap[1] + .01; continue
                bw = r.uniform(.027, .055); h = min(room - .02, r.uniform(.17, .285)); dp = min(SD - .05, h * r.uniform(.66, .80)); step = math.degrees((bw * 1.045 + .0008) / rin)
                if d + step > end or (gap and t < gap[0] and d + step > d0 + span * gap[0]): d = d0 + span * gap[1] + .01 if gap and t < gap[0] else end; continue
                q = at(d + step / 2, rin + r.uniform(.0, .014), z + .0006); M = T(q, d + step / 2 - 90) ; tilt = 0
                tk.book(g, M @ Matrix.Translation((-bw / 2, 0, 0)), r.randrange(12), bw, h, dp, clasps=False, rnd=r, fore=lev == 0 or r.random() < .4); d += step
    g.done()
    # what sits in the gaps
    p = lambda b, t, lev, r_=mid: at(ups[b] + (ups[b + 1] - ups[b]) * t, r_, SZ[lev] + .0008)
    g = Geo('camp_shelf_charts')
    for i in range(7): u = (.72 + .042 * (i % 5 + .5 * (i > 4))) ; q = p(3, u + .04, 0) + V((0, 0, .026 + .046 * (i > 4))); D = (V((CX, CY, q.z)) - q).normalized(); rolled(g, q - D * .115, D, .235 - .02 * (i % 3), .0225, 'blank' if i % 3 else 'orbits')
    g.done(); pile(tuple(p(0, .16, 1)), (ups[0] + 100, ups[0] + 80, ups[0] + 96), 31, 'camp_shelf_pile'); curios_shell(p(1, .52, 0)); put('jar', lambda: jar(), p(2, .70, 1), 40)


def curios_shell(q):
    """A cut geode, lying open: crystals in a grey rind."""
    b = Bag('camp_geode', stone()); D = ball(7); P = D * (1 + .05 * noise(D[..., 0], D[..., 1] + D[..., 2], 4, .8))[..., None] * .075; P[..., 2] = np.minimum(P[..., 2], .030 + .004 * noise(P[..., 0] * 9, P[..., 1] * 9, 2)); closed(b, P + (q.x, q.y, q.z + .072)); b.done(); g = Geo('camp_geode_crystal'); r = random.Random(2)
    for i in range(34): a, s = r.uniform(0, TAU), .055 * r.random() ** .5; g.gem((q.x + s * math.cos(a), q.y + s * math.sin(a), q.z + .101 + r.uniform(.010, .024)), .03, [(1, .30), (1, 1.0)], .016, m3.solid('camp_amethyst', (.30, .16, .52), .10, coat=.6), r.uniform(0, 3), 6, 1)
    g.done()


def jar():
    """A stoppered jar of collected star sand"""
    g, c = Geo('camp_jar_sand'), Geo('camp_jar_glass'); g.lathe([(0, .004), (.036, .004), (.037, .055), (.02, .064), (0, .066)], m3.solid('camp_sand', (.62, .42, .19), .7, sheen=.3), 14); g.lathe([(.020, .118), (.022, .122), (.022, .134), (.012, .140), (0, .140)], boxed(), 12); c.lathe([(0, 0), (.038, 0), (.041, .006), (.041, .085), (.034, .104), (.022, .112), (.022, .120), (.025, .124)], pane(), 14); g.done(); c.done()


def shelf_top():
    z = SZ[2] + .001; m = SR - SD / 2
    g = Geo('camp_globe'); p = at(136, m, z); r = .125; br = dull(); wd = boxed(); zz = .20                             # a globe of the heavens
    with g.at(T(p, 20)):
        g.lathe([(0, 0), (.075, 0), (.080, .008), (.070, .018), (.030, .028), (.016, .042), (.022, .054), (.012, .062), (0, .064)], wd, 18)
        with g.at(Matrix.Translation((0, 0, zz)) @ Matrix.Rotation(math.radians(23), 4, 'Y')):
            g.lathe([(r * math.cos(a) if abs(a) < 1.5 else 0, r * math.sin(a)) for a in (math.pi * (i / 14 - .5) for i in range(15))], charts(), 28, cell=cell('globe')); g.tube([(r * 1.09 * math.cos(q), 0, r * 1.09 * math.sin(q)) for q in (math.pi * (i / 18 - .5) for i in range(19))], .0045, br, 6, squash=1.6)
            for s in (-1, 1): g.lathe([(0, 0), (.006, .002), (.006, .012), (0, .016)], br, 8, at=(0, 0, s * r * 1.09 - .008))
        g.tube([(0, 0, .060), (.012, 0, zz - r * 1.09 - .004)], .008, br, 6)
    g.done(); pile(tuple(at(150, m + .01, z)), (150 + 85, 150 + 98, 150 + 78), 41, 'camp_shelf_pile'); q = at(159, m - .02, z); g = Geo('camp_top_things'); mug(g, T(q, 200), enamel_solid_teal())
    q = at(176, m, z); g.lathe([(0, 0), (.044, 0), (.046, .004), (.046, .105), (.044, .108), (.0475, .110), (.0475, .128), (.040, .134), (.012, .136), (.010, .146), (0, .148)], charts(), 20, at=q, cell=cell('tin', 3)); g.done()
    broadleaf(tuple(at(206, m - .01, z)), .085, .15, 9, .30, 5, glaze()); storm_lantern(T(at(189, m - .01, z), 12), .92, 10, hung=False); sheet('camp_postcard', 'sketch', T(at(181.5, m - .04, z), 181.5 - 90 + 180) @ Matrix.Translation((0, 0, .0)) @ Matrix.Rotation(0, 4, 'X'), .11, .11, .008, 5, 5, 2)


def desk():
    """A chart table that follows the wall in front of the reader's chair, under the glass."""
    d0, d1 = 74, 120; r = 2.03; D = .50; z = .76; w = Wood('camp_desk', oak()); n = 13; w.run(arc_pts(d0, d1, r, z, n), (0, 0, 1), [(-D / 2, -.030), (D / 2 - .02, -.030), (D / 2 - .02, -.005), (D / 2 - .026, 0), (-D / 2 + .008, 0), (-D / 2, -.008)])
    w.run(arc_pts(d0 + 2, d1 - 2, r - D / 2 + .040, z - .030 - .045, n), (0, 0, 1), [(-.010, -.045), (.010, -.045), (.010, .045), (-.010, .045)])
    for d in (d0 + 2.5, d1 - 2.5):
        for o in (-D / 2 + .045, D / 2 - .06): w.turned([(.016, 0), (.020, .01), (.017, .05), (.024, .34), (.026, .45), (.018, .50), (.028, .53), (.028, z - .031)], tuple(at(d, r + o)), 12)
        w.run([tuple(at(d, r - D / 2 + .05, .16)), tuple(at(d, r + D / 2 - .065, .16))], (0, 0, 1), [(-.011, -.014), (.011, -.014), (.011, .014), (-.011, .014)])
    w.done(); t = z + .0006; b = np.array(at(98, r - .015, t)); sheet('camp_planisphere', 'chart', T(at(100, r - .02, t), 100 - 90), .46, .46, .016, 14, 14, 3)
    sheet('camp_orbits', 'orbits', T(at(86.5, r - .03, t + .0035), 80 - 90 + 7), .27, .27, .022, 8, 8, 6)
    g = Geo('camp_desk_things'); q = at(100, r - .01, t + .003)                                                              # dividers left standing half open on the chart
    with g.at(T(q, 60)):
        for s in (-1, 1): g.tube([(s * .040, 0, .003), (s * .030, 0, .030), (0, 0, .034)], lambda u: .0014 + .0026 * u, brass(), 6)
        g.lathe([(0, 0), (.009, 0), (.009, .008), (0, .010)], brass(), 10, at=(0, 0, .029))
    q = at(110.5, r - .14, t); g.lathe([(0, 0), (.026, 0), (.028, .004), (.026, .034), (.014, .040), (.014, .046), (.018, .048), (.012, .049), (.011, .036), (0, .034)], glaze(), 16, at=q); quill(g, T(q + V((0, 0, .036)), 160), .20)
    q = at(86, r + .13, t); rolled(g, q + V((0, 0, .022)), at(93, r + .13) - at(82, r + .13), .34, .020, 'orbits'); q = at(114.5, r + .10, t); g.done()
    pile(tuple(q), (112, 128), 51, 'camp_desk_books'); p = at(78.5, r + .03, t)
    put('desk_lamp', lambda: curios.silk_lamp((0, 0, 0), 0, .92, 0), p, 20); m3.LIGHTS.pop(); m3.lamp(p + V((0, 0, .33)), 11, radius=.05)


def orrery():
    """Six planets on brass arms round a gilt sun, driven by a train of wheels under a dial. On its own stand by the chair."""
    q = V((CX - 1.18, CY + .32, F)); g = Geo('camp_orrery'); br = brass(); m = boxed(); h = .60
    with g.at(T(q)):
        g.lathe([(0, h - .022), (.170, h - .022), (.184, h - .016), (.184, h - .004), (.176, h), (0, h)], m, 32); g.lathe([(.022, .14), (.034, .16), (.024, .19), (.020, .30), (.034, .38), (.026, .44), (.030, h - .05), (.070, h - .024), (0, h - .024)], m, 14)
        for i in range(3): a = TAU * i / 3; e = V((math.cos(a), math.sin(a), 0)); g.tube(smooth([e * .018 + V((0, 0, .18)), e * .10 + V((0, 0, .14)), e * .165 + V((0, 0, .03)), e * .205 + V((0, 0, .013))], 4), .0145, m, 7)
    with g.at(T(q + V((0, 0, h + .0005)))):
        g.lathe([(0, 0), (.105, 0), (.112, .006), (.104, .012), (.050, .017), (.022, .024), (0, .024)], br, 30); c = cell('dial', 6); g.add([(.086 * math.cos(TAU * i / 28), .086 * math.sin(TAU * i / 28), .0165) for i in range(28)], [tuple(range(28))], charts(), [((c[0] + c[2]) / 2 + (c[2] - c[0]) / 2 * math.cos(TAU * i / 28), (c[1] + c[3]) / 2 + (c[3] - c[1]) / 2 * math.sin(TAU * i / 28)) for i in range(28)], flat=True)
        g.tube([(0, 0, .016), (0, 0, .25)], .0055, br, 8)
        def wheel(x, y, z, r, n):
            v = []
            for i in range(2 * n): a = TAU * i / 2 / n; k = r * (1.0 if i % 2 else .93); v.append((x + k * math.cos(a), y + k * math.sin(a)))
            g.add([(a, b, z + s) for s in (-.0022, .0022) for a, b in v], [tuple(range(2 * n))[::-1], tuple(range(2 * n, 4 * n))] + [(i, (i + 1) % (2 * n), 2 * n + (i + 1) % (2 * n), 2 * n + i) for i in range(2 * n)], br, flat=True)
        wheel(0, 0, .050, .040, 26); wheel(.055, .012, .050, .018, 12); wheel(0, 0, .066, .028, 18); wheel(-.046, .010, .066, .020, 13); wheel(0, 0, .082, .034, 22); wheel(.020, -.045, .082, .016, 11)
        for x, y in ((.055, .012), (-.046, .010), (.020, -.045)): g.tube([(x, y, .016), (x, y, .095)], .0028, br, 5)
        g.lathe([(0, .222), (.016, .226), (.027, .238), (.031, .253), (.027, .268), (.016, .280), (0, .284)], m3.solid('camp_gilt', (.86, .58, .20), .20, 1.0), 18)
        P = [(.062, .8, .0075, (.42, .30, .20)), (.090, 2.6, .011, (.62, .44, .22)), (.122, 4.3, .012, (.05, .17, .26)), (.152, 5.7, .0095, (.36, .10, .05)), (.196, 1.7, .023, (.52, .36, .22)), (.240, 3.5, .018, (.55, .45, .26))]
        for k, (R, a, r, col) in enumerate(P):
            z = .100 + .0135 * (5 - k); e = V((math.cos(a), math.sin(a), 0)); g.lathe([(.0075, z - .004), (.011, z - .003), (.011, z + .003), (.0075, z + .004)], br, 10); g.tube([e * .008 + V((0, 0, z)), e * (R - .012) + V((0, 0, z)), e * R + V((0, 0, z + .012)), e * R + V((0, 0, .253 - r * .9))], .0024, br, 5); m_ = m3.solid(f'camp_planet_{k}', col, .22, coat=.5); c = e * R + V((0, 0, .253)); s = 12 if r > .012 else 8
            g.lathe([(0, -r)] + [(r * math.cos(t), r * math.sin(t)) for t in np.linspace(-1.15, 1.15, 7)] + [(0, r)], m_, s, at=c)
            if k == 5:
                with g.at(Matrix.Translation(c) @ Matrix.Rotation(.42, 4, 'X')): g.lathe([(r * 1.35, -.0008), (r * 2.0, -.0008), (r * 2.0, .0008), (r * 1.35, .0008), (r * 1.35, -.0008)], brass(), 26)
            if k in (2, 4): f = V((math.cos(a + 1.5), math.sin(a + 1.5), 0)); g.tube([c - V((0, 0, r)), c - V((0, 0, r)) + f * r * 1.6, c + f * r * 2.0], .0012, br, 4); g.bead(c + f * r * 2.0 + V((0, 0, .003)), .0038, china(), 8)
        ring(g, .272, .080, .0032, br, 40)
        for i in range(4): a = TAU * (i + .5) / 4; g.tube(smooth([(.10 * math.cos(a), .10 * math.sin(a), .012), (.20 * math.cos(a), .20 * math.sin(a), .030), (.272 * math.cos(a), .272 * math.sin(a), .080)], 3), .0036, br, 5)
    g.done()


def telescope():
    """A brass refractor, 1.5 m long, on an oak tripod, looking up and ahead."""
    q = V((CX + .62, CY + .86, F)); hz = 1.42; w = Wood('camp_tripod', oak()); g = Geo('camp_telescope'); br, le = brass(), leather(); az, el = math.radians(96), math.radians(48)
    head = q + V((0, 0, hz))
    for i in range(3):
        a = az + math.pi / 3 + TAU * i / 3; e = V((math.cos(a), math.sin(a), 0)); s = V((-e.y, e.x, 0)); foot = q + e * .56; top = q + e * .055 + V((0, 0, hz - .10)); mid = foot.lerp(top, .46); X = np.array(e)
        for k in (-1, 1): w.run([tuple(mid.lerp(top, -.10) + s * k * .022), tuple(top + s * k * .034)], tuple(e), [(-.009, -.016), (.009, -.016), (.009, .016), (-.009, .016)])
        w.run([tuple(foot + V((0, 0, .055)) + (top - foot) * .02), tuple(foot.lerp(top, .56))], tuple(e), [(-.0125, -.015), (.0125, -.015), (.0125, .015), (-.0125, .015)]); d = (top - foot).normalized()
        with g.at(aim(foot, d)): g.lathe([(0, 0), (.004, .004), (.013, .040), (.021, .046), (.021, .088), (.016, .092)], br, 10)
        for t in (.42, .53): p = foot.lerp(top, t); g.tube([p - s * .036, p + s * .036], .006, br, 6)
        p = foot.lerp(top, .30); g.tube([p, q + V((0, 0, p.z - F))], .0045, br, 5); g.tube([top - s * .045, top + s * .045], .008, br, 6)
    g.lathe([(0, .30 * (hz - .10) - .016), (.034, .30 * (hz - .10) - .012), (.034, .30 * (hz - .10) + .008), (0, .30 * (hz - .10) + .012)], br, 14, at=q); w.done()
    g.lathe([(0, hz - .175), (.030, hz - .17), (.050, hz - .13), (.078, hz - .115), (.082, hz - .095), (.060, hz - .080), (.036, hz - .070), (.032, hz - .02), (.040, hz - .01), (.040, hz + .015), (0, hz + .017)], br, 20, at=q)
    d = V((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))); s = V((-math.sin(az), math.cos(az), 0)); side = d.cross(V((0, 0, 1))).normalized(); piv = head + V((0, 0, .115))
    for k in (-1, 1): g.tube(smooth([head + V((0, 0, .006)), head + side * k * .066 + V((0, 0, .022)), head + side * k * .080 + V((0, 0, .07)), piv + side * k * .079], 4), .0115, br, 8)
    for k in (-1, 1):
        with g.at(aim(piv + side * k * .068, side * k)): g.lathe([(.026, 0), (.026, .020), (.018, .026), (.012, .036), (.018, .042), (.018, .054), (0, .056)], br, 14)
    with g.at(aim(piv - d * .78, d)):
        g.lathe([(0, .012), (.012, .010), (.016, .004), (.022, .006), (.023, .020), (.017, .028), (.017, .070), (.023, .072), (.023, .080), (.0205, .082), (.0205, .200), (.030, .206), (.034, .214), (.034, .235), (.0275, .240), (.0275, .330), (.044, .340), (.050, .350), (.050, .385), (.046, .390)], br, 24)
        g.lathe([(.0462, .388), (.0480, .75), (.0500, 1.12)], le, 24); g.lathe([(.0505, 1.115), (.054, 1.120), (.054, 1.140), (.0515, 1.145), (.0525, 1.30), (.060, 1.306), (.061, 1.318), (.061, 1.455), (.064, 1.460), (.064, 1.474), (.058, 1.476), (.057, 1.35), (.050, 1.34)], br, 26); g.lathe([(.052, 1.345), (0, 1.349)], m3.solid('camp_lens', (.045, .075, .110), .05, coat=1.0), 20)
        for z in (.392, .70, .86, 1.112): g.lathe([(.0475, z - .008), (.0535, z - .006), (.0535, z + .006), (.0475, z + .008)], br, 24)
        with g.at(Matrix.Translation((0, .0, 0)) @ Matrix.Rotation(-math.pi / 2, 4, 'Z')):                       # finder, and the focusing knobs
            g.lathe([(0, .30), (.008, .298), (.012, .302), (.010, .320), (.010, .60), (.016, .608), (.016, .70), (.013, .702), (.013, .69), (0, .688)], br, 12, at=(-.075, 0, 0))
            for z in (.40, .565): g.tube([(-.046, 0, z), (-.066, 0, z)], .005, br, 6); g.lathe([(.0125, z - .006), (.0155, z - .004), (.0155, z + .004), (.0125, z + .006)], br, 12, at=(-.075, 0, 0))
        g.tube([(0, -.052, .285), (0, .052, .285)], .005, br, 6)
        for k in (-1, 1):
            with g.at(aim((0, k * .050, .285), (0, k, 0))): g.lathe([(.013, 0), (.0145, .003), (.0145, .013), (.012, .016), (0, .017)], br, 12, flute=.03)
    g.done()


def chair():
    p = V((-8.10, 2.86, F + .010)); turn = 180 - 10
    with dressed(burgundy_velvet=lambda: velvet('chair', (.075, .125, .30)), walnut=boxed): o = put('wingchair', seating.wingback, p, turn)
    for q in o.children:
        if len(q.data.polygons) > 300: q['lm'] = 'map'  # read close by, right behind the head
    def soft(): seating.throw('camp_throw', -1, .295, -.20, .12, sk.rolled(.38, .655, .064, .24, .006), .030, knit())
    put('wingchair_throw', soft, p, turn)
    with dressed(burgundy_velvet=winered, walnut=boxed): put('footstool', seating.footstool, (-7.93, 4.02, F + .012), 12, .92)
    # a small round table at the right hand
    x, y = -7.36, 2.52; g = Geo('camp_side_table'); m = boxed(); h = .54; g.lathe([(0, h - .020), (.205, h - .020), (.214, h - .014), (.214, h - .004), (.206, h), (0, h)], m, 32, at=(x, y, F)); g.lathe([(.022, .12), (.034, .145), (.022, .17), (.018, .24), (.030, .33), (.020, .40), (.024, h - .045), (.060, h - .021), (0, h - .021)], m, 14, at=(x, y, F))
    for i in range(3): a = TAU * i / 3 + .9; e = V((math.cos(a), math.sin(a), 0)); o = V((x, y, F)); g.tube(smooth([o + e * .016 + V((0, 0, .16)), o + e * .10 + V((0, 0, .13)), o + e * .165 + V((0, 0, .03)), o + e * .205 + V((0, 0, .012))], 4), .014, m, 7)
    cup(g, T((x - .085, y + .075, F + h + .001), 130), china()); g.lathe([(0, 0), (.052, 0), (.078, .010), (.080, .013), (.052, .004), (0, .003)], glaze(), 20, at=(x + .10, y + .09, F + h + .001))
    for i in range(4): a = i * 1.7; g.lathe([(0, 0), (.021, .001), (.024, .006), (.020, .011), (0, .012)], m3.solid('camp_biscuit', (.40, .215, .085), .85), 12, at=(x + .10 + .026 * math.cos(a), y + .09 + .026 * math.sin(a), F + h + .005 + .0085 * (i // 2)))
    g.done(); pile((x + .035, y - .085, F + h + .001), (170, 158), 61, 'camp_side_books')


def plants():
    fern(tuple(at(318, 1.92)), .165, .27, 21, .52, 3); broadleaf(tuple(at(295, 1.98)), .13, .22, 11, .46, 8, glaze()); fern(tuple(at(38, 1.98)), .14, .24, 18, .44, 9); broadleaf(tuple(at(334, 2.03)), .085, .13, 8, .24, 12, china()); fern(tuple(at(230, 2.0)), .15, .30, 14, .46, 15, glaze())
    # ivy that has found the ribs by the door
    paths = []
    for a, z1, s in ((ANG[-2], 1.9, 0), (ANG[-3], 1.35, 1), (ANG[1], 1.6, 2)):
        rd = random.Random(s); pts = [at(math.degrees(a) + 3, 2.12, .30)] + [at(math.degrees(a) + rd.uniform(-1.4, 1.4), radius(max(ZW, z)) - (.045 if z > ZW else .20), z) for z in np.linspace(ZW + .03, z1, 7)]; inw = V((-math.cos(a), -math.sin(a), .15)); paths.append((pts, lambda t, i=inw: i))
    paths.append(([at(d, 2.255 + .02 * math.sin(d), ZW + .012) for d in np.linspace(math.degrees(ANG[-2]) + 2, 292, 9)], lambda t: V((0, 0, 1)))); n = set(bpy.data.objects); curios.ivy(paths, 6, .052)
    for o in set(bpy.data.objects) - n: o.name = 'camp_ivy'


def basket_of_charts():
    p = at(62, 1.86); g = Geo('camp_chart_basket'); tk.basket(g, T(p, 20), .135, .135, .30, 3, 8, 9); r = random.Random(4)
    for i in range(6): a = i * 1.05; o = V((math.cos(a), math.sin(a), 0)); d = (o * .16 + V((r.uniform(-.05, .05), r.uniform(-.05, .05), 1))).normalized(); rolled(g, p + o * .045 + V((0, 0, .02)), d, r.uniform(.50, .68), .021, ('blank', 'orbits', 'blank')[i % 3])
    g.done()


def build():
    wall(); floor(); round_carpet(); dome(); bookshelf(); shelf_top(); desk(); orrery(); telescope(); chair(); plants(); basket_of_charts()
    g = Geo('camp_crown_star'); star_shape(g, Matrix.Translation((CX, CY, F + 2.98)) @ Matrix.Rotation(.4, 4, 'Z'), .10, brass(), 8, .4, .3); g.tube([(CX, CY, F + 3.07), (CX, CY, F + 3.40)], .002, brass(), 4); g.done()
