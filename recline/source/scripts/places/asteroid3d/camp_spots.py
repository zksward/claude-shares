"""The three places to be alone: a bench on the prow, a deck chair at the stern, a cushioned stone in the crystal hollow."""
from camp_kit import *  # noqa: F401,F403
from camp_kit import V, T, TAU, H
from camp_rocket import crate


def prow():
    """A plain bench of three old planks on two sawn ends, a pelt thrown over it, a ship's lantern on a hooked post."""
    x, y = .60, 19.52; z = low(x, y, .6) ; L, S = 1.62, .455; w = Wood('camp_bench', grey_oak(), 'map', seed=12); M = np.array(T((x, y, z), 2))
    with w.at(M):
        for i, (a, b) in enumerate(((-.205, -.072), (-.066, .068), (.074, .205))): w.box((-L / 2 + .012 * (i == 1), a, S - .038), (L / 2 - .010 * (i == 2), b, S + .001 * i), .006, wob=.0016)
        for s in (-1, 1):
            X = s * .60; out = [(-.17, -.06), (-.045, -.06), (-.030, .10), (.030, .10), (.045, -.06), (.17, -.06), (.150, S - .10), (.175, S - .038), (-.175, S - .038), (-.150, S - .10)]
            with w.at(np.array(((0, 1, 0, X), (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1.)))): w.plate(out, -.021, .021, .004)
            w.box((X - .038, -.155, S - .075), (X + .038, .155, S - .037), .004)
        w.box((-.68, -.017, .185), (.68, .017, .255), .004)
        for s in (-1, 1): w.box((s * .665 - .009, -.012, .17), (s * .665 + .009, .012, .275), .002, taper=(-.003, 0))
        for X in (-.60, .60):
            for yy in (-.14, 0, .14): w.turned([(.0075, S - .004), (.0070, S + .0025), (0, S + .003)], (X + .006 * math.sin(yy * 40), yy, 0), 7)
    w.done()
    # the pelt: across the middle, down in front and behind
    P = lambda a, b, c: np.array(M[:3, :3] @ np.array((a, b, c)) + M[:3, 3]); path = line([P(.02, -.262, S - .24), P(.02, -.243, S - .10), P(.02, -.214, S + .004), P(.02, -.12, S + .017), P(.02, .10, S + .016), P(.02, .212, S + .003), P(.02, .243, S - .09), P(.02, .255, S - .17)]); half = lambda v: .40 * np.clip(np.sin(np.pi * np.clip(np.asarray(v) * .92 + .04, 0, 1)), 0, 1) ** .30 * (1 + .08 * np.sin(np.asarray(v) * 11 + 1))
    fs.pelt('camp_bench_pelt', lambda a, v: path(v) + np.asarray(a)[..., None] * M[:3, 0], half, fur(), 950, .070, .0180, 5, 14, 22, lean=(14, 34), flow=lambda k, v: (k * .7, np.where(np.asarray(v) > .5, 1.0, -1.0)))
    cushion('bench_cushion', tuple(P(-.60, .02, S + .085)), (.25, .10, 1), (.1, 1, 0), .40, .38, .16, 'vine', None, 41, rot=18); folded('bench_blanket', tuple(P(.60, .0, S + .002)), 4, .36, .34, 3, knit(), .030, seed=5)
    g = Geo('camp_prow_things'); spyglass(g, T(P(.565, -.015, S + .002 + .086), 196), .92); g.done()
    tip, _ = hook_post(1.86, 19.72, 2.02, 165, .36, 71); storm_lantern(Matrix.Translation(tip - V((0, 0, .440 * 1.15))) @ Matrix.Rotation(.5, 4, "Z"), 1.15, 24)


def stern():
    """A folding canvas chair that looks back the way we came."""
    x, y = -1.5, -18.78; z = low(x, y, .5) - .010; w = Wood('camp_deckchair', oak(), seed=3); g = Geo('camp_deckchair_brass'); M = np.array(T((x, y, z), 4)); W = .30                   # built facing -Y
    with w.at(M):
        g.M = Matrix(M); bar = [(-.017, -.013), (.017, -.013), (.017, .009), (.012, .013), (-.012, .013), (-.017, .009)]
        long_, prop = ((-.66, .035), (.52, .92)), ((.50, .012), (-.42, .385))                     # (y, z): the frame that carries the canvas; the one it leans on
        A, B = [np.array(p) for p in long_]; C, D = [np.array(p) for p in prop]
        for s in (-1, 1): w.run([(s * W, *A), (s * W, *B)], (0, -.6, .8), bar); w.run([(s * (W - .040), *C), (s * (W - .040), *D)], (0, .4, .9), bar)
        for q, r in ((A, W), (B, W), (D, W - .040), (C, W - .040)): w.turned([(.0135, -r), (.0135, r)], (0, *q), 10, (0, 1, 0), (0, 0, 1))
        S0, S1 = (.30, .55), (-.62, .055); pr0, pr1 = np.array((.62, .010)), np.array(B * .52 + A * .48)      # the notched strut behind
        for s in (-1, 1): w.run([(s * (W + .040), *pr0), (s * (W + .040), *pr1)], (0, .8, .3), bar)
        w.turned([(.012, -(W + .04)), (.012, W + .04)], (0, *pr0), 10, (0, 1, 0), (0, 0, 1))
        for s in (-1, 1):                                    # arms
            p1 = B * .60 + A * .40; w.box((s * (W + .065) - .030, p1[0] - .52, .560), (s * (W + .065) + .030, p1[0] + .03, .582), .007, grain='y'); w.box((s * (W + .062) - .013, p1[0] - .46, .24), (s * (W + .062) + .013, p1[0] - .425, .562), .004, grain='z')
            for q in (pr1, A * .57 + B * .43, np.array((p1[0] - .44, .30))): rivets(g, [((s * (W + .0545 + .001), *q), (s, 0, 0))], brass(), .011)
    w.done()
    # the sling: from the top bar down in one long sag to the front bar, striped
    cut = [(.5, .925), (.455, .80), (.30, .575), (.08, .385), (-.12, .315), (-.30, .325), (-.405, .385)]; f = line([(b, c + .004) for b, c in [(.535, .925), (.505, .905)] + cut[1:] + [(-.432, .398)]]); n = 26; t = np.linspace(0, 1, n + 1); q = f(t); d = np.gradient(q, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); N = np.stack([d[:, 1], -d[:, 0]], -1); N *= np.sign(N[:, 1:]) + (N[:, 1:] == 0)
    mats = [canvas(), canvas('teal', (.10, .36, .36))]; edges = [-.262, -.215, -.165, -.135, -.05, .05, .135, .165, .215, .262]; bags = [Bag('camp_sling', m, False) for m in mats]; sag = lambda u: .030 * (1 - (u / .262) ** 2) * np.sin(np.pi * np.clip(t, 0, 1)) + .004 * np.sin(u * 30 + t * 5) * np.sin(np.pi * t)
    for k in range(9):
        us = np.linspace(edges[k], edges[k + 1], 4 if edges[k + 1] - edges[k] > .06 else 2)
        for o, sg in ((.0016, 1), (-.0016, -1)): G = np.array([[(u * (1 - .03 * math.sin(math.pi * t[i])), *(q[i] - N[i] * (sag(u)[i] - o))) for i in range(n + 1)] for u in us]); G2 = G @ M[:3, :3].T + M[:3, 3]; c = np.array([[(u, *(q[i] - N[i] * (sag(u)[i] + sg * .3))) for i in range(n + 1)] for u in us]) @ M[:3, :3].T + M[:3, 3]; bags[k % 2].grid(G2, inside=c, uv=np.stack([G[..., 0], np.broadcast_to(t * f.length, G.shape[:2])], -1))
    for b in bags: b.done()
    e = Bag('camp_sling_hem', canvas('teal', (.10, .36, .36)))
    for u in (-.262, .262): e.tube(np.array([(u * (1 - .03 * math.sin(math.pi * t[i])), *(q[i] - N[i] * sag(u)[i])) for i in range(n + 1)]) @ M[:3, :3].T + M[:3, 3], .0042, 5)
    e.done(); g.done(); P = lambda a, b, c: M[:3, :3] @ np.array((a, b, c)) + M[:3, 3]
    cushion('deck_pillow', tuple(P(0, .355, .770)), tuple(M[:3, :3] @ np.array((0, -.75, .62))), tuple(M[:3, :3] @ np.array((0, .5, .85))), .44, .27, .13, 'trellis', None, 45, cord=blue(), rot=2)
    fur_ = line([P(.02, -.41, .435), P(.02, -.30, .322), P(.02, -.12, .306), P(.02, .06, .370), P(.02, .20, .478)]); fs.pelt('camp_deck_pelt', lambda a, v: fur_(v) + np.asarray(a)[..., None] * M[:3, 0] + np.stack([0 * a, 0 * a, .25 * np.asarray(a) ** 2 - 0 * a], -1), lambda v: .215 * np.clip(np.sin(np.pi * np.clip(np.asarray(v) * .9 + .05, 0, 1)), 0, 1) ** .3, fur('brown'), 740, .050, .0145, 7, 10, 16, lean=(12, 30))
    Mc, zc = crate(-2.33, -18.98, 14, .52, .40, .36, 13); q = lambda a, b: Mc @ V((a, b, zc - Mc.translation.z + .0006)); storm_lantern(T(q(-.13, .07), 40), 1.05, 13, hung=False); g = Geo('camp_stern_things'); mug(g, T(q(.13, -.10), 215), enamel_solid_teal()); g.done(); pile(tuple(q(.07, .06)), (20, 34), 77)
    b = Bag('camp_stern_stones', stone()); [rock(b, (u, v, H(u, v) + s * .15), (s, s * .8, s * .66), 80 + i, 5, 9, turn=50 * i) for i, (u, v, s) in enumerate(((-.55, -19.35, .24), (-.36, -19.12, .15), (-2.9, -18.35, .46)))]; b.done()


def hollow():
    """A flat stone in the crater to sit on, with a cushion, a fleece-soft pelt over its edge, a lantern and a book."""
    x, y = 6.60, 7.92; z = H(x, y); top = z + .14; b = Bag('camp_hollow_stone', stone(), False); rock(b, (x, y, top - .42 * .80 + .10), (1.45, 1.10, .84), 91, 12, 10, .54, 12, .035, 20); b.done(); top = z + .14 + .10 - .336 + .42 * .54
    b = Bag('camp_hollow_stones', stone()); [rock(b, (x + u, y + v, H(x + u, y + v) + s * .14), (s, s * .85, s * .7), 95 + i, 5, 9, turn=i * 64) for i, (u, v, s) in enumerate(((-.86, .20, .34), (-.92, -.22, .20), (.82, -.40, .40), (.95, .02, .18)))]; b.done()
    o = m3.collect(lambda: fs.squab('camp_hollow_cushion', .27, .25, 0, .085, velvet('plum', (.150, .045, .150)), gold(), 7, 18, 14, .045, .030, ((0, 0, .2),), .07, tufts=(2, 2), tassels=(-1, 1), vert=True)); m3.group(o, (x + .02, y + .03, top - .008), 8)
    cushion('hollow_back', (x - .40, y - .12, top + .055), (.35, .15, 1), (.2, 1, 0), .38, .36, .15, 'bouquet', None, 51, rot=20)
    storm_lantern(T((x + .52, y - .05, top - .012), 25), .85, 9, hung=False); open_book((x + .33, y + .33, top - .010), 28, .125, .180, 6, 1)


def build():
    prow(); stern(); hollow()
