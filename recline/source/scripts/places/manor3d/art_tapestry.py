"""The family tree tapestry, our own design: an old tree, small oval portraits of nobody, blank ribbons, birds. Writes art/tapestry/{diff,nor}.png."""
import math
import os
import random

import cv2
import numpy as np

from art_draw import Pen, curve, ellipse, flower, frame, noise, normals, spiral

OUT = os.path.join(os.environ.get('MANOR_ART', '/home/user/manor/art'), 'tapestry')
WIDE = 1.12  # width over height
S = 3072
GROUND = (27, 37, 28)
GOLD, OCHRE, BARK, DARK = (168, 132, 74), (132, 92, 46), (112, 80, 46), (17, 19, 14)
SAGE, MOSS, OLIVE, BLUE = (96, 106, 68), (62, 78, 50), (112, 100, 54), (72, 88, 88)
CREAM, ROSE, WINE = (186, 164, 118), (138, 76, 62), (96, 34, 36)


def mix(a, b, t):
    return tuple(int(x + (y - x) * t) for x, y in zip(a, b))


def grow(goals, start, rnd, step=.013, reach=.30, kill=.018, up=(0, 1), limit=900, pull=.15):
    """Branches that grow towards the goals and share them out (space colonisation). Returns nodes, parents."""
    nodes, par = [np.array(start, 'f8')], [-1]
    goals = np.array(goals, 'f8')
    alive = np.ones(len(goals), bool)
    for _ in range(limit):
        if not alive.any():
            break
        N = np.array(nodes)
        G = goals[alive]
        d = np.linalg.norm(G[:, None] - N[None], axis=2)
        j, m = d.argmin(1), d.min(1)
        ok = m < reach
        if not ok.any():
            ok = m == m.min()
        new = []
        for i in np.unique(j[ok]):
            v = G[ok & (j == i)] - N[i]
            v = (v / np.linalg.norm(v, axis=1, keepdims=True)).sum(0)
            v = v / (np.linalg.norm(v) + 1e-9) + np.array(up) * pull + np.array([rnd.gauss(0, .22), rnd.gauss(0, .22)])
            q = N[i] + v / np.linalg.norm(v) * step
            if np.linalg.norm(N - q, axis=1).min() > step * .35:
                new.append((q, i))
        if not new:
            break
        for q, i in new:
            nodes.append(q); par.append(int(i))
        N = np.array(nodes)
        alive &= np.linalg.norm(goals[:, None] - N[None], axis=2).min(1) > kill
    return np.array(nodes), par


def limbs(nodes, par, tip, power):
    """Widths from the tips down, and runs of nodes from each tip to where it joins something thicker."""
    n = len(nodes)
    kids = [[] for _ in range(n)]
    for i, q in enumerate(par):
        if q >= 0:
            kids[q].append(i)
    w = np.zeros(n)
    for i in range(n - 1, -1, -1):
        w[i] = tip if not kids[i] else sum(w[k] ** power for k in kids[i]) ** (1 / power) + .00004
    runs, stack = [], [(0, [0])]
    while stack:
        i, run = stack.pop()
        while kids[i]:
            ks = sorted(kids[i], key=lambda k: -w[k])
            stack += [(k, [i, k]) for k in ks[1:]]
            i = ks[0]; run.append(i)
        runs.append(run)
    return w, sorted(runs, key=lambda r: -w[r[1]] if len(r) > 1 else 0), kids


def bird(p, at, s, flip, a, b, wing=False):
    f = lambda q: np.array([(at[0] + flip * x * s, at[1] + y * s) for x, y in q])
    p.fill(f(curve([(-1.0, -.32), (-.55, -.02), (-.2, .22), (.12, .34), (.30, .56), (.50, .58), (.62, .46), (.60, .28), (.52, .02), (.28, -.22), (-.10, -.28), (-.5, -.22), (-1.02, -.44)], 60)), a)
    p.fill(f([(.60, .50), (.80, .43), (.60, .38)]), GOLD, 0)
    if wing:
        p.fill(f(curve([(.22, .12), (.0, .55), (-.34, .98), (-.50, 1.0), (-.44, .55), (-.32, .14), (-.05, -.06), (.22, .12)], 40)), b)
        for k in (.25, .5, .75):
            p.line(f([(.05 - .28 * k, .05 + .04 * k), (-.18 - .25 * k, .75 - .25 * k)]), DARK, .035 * s)
    else:
        p.fill(f(curve([(.26, .10), (.02, .20), (-.38, .02), (-.72, -.20), (-.30, -.17), (.08, -.10), (.26, .10)], 40)), b, .03 * s)
        p.line(f([(.12, .06), (-.3, -.04), (-.55, -.14)]), DARK, .035 * s)
    p.fill(ellipse(f([(.47, .46)])[0], .045 * s, .045 * s), DARK, 0)
    for x in (.02, .14):
        p.line(f([(x, -.22), (x + .03, -.44)]), OCHRE, .04 * s)


def portrait(p, at, r, rnd, k):
    """An oval likeness of nobody: a bust against a dark ground, in a braided frame."""
    x, y = at
    ry = r * 1.27
    p.fill(ellipse(at, r * 1.24, ry * 1.20), DARK, .003)
    p.fill(ellipse(at, r * 1.20, ry * 1.16), OCHRE, 0)
    p.fill(ellipse(at, r * 1.13, ry * 1.10), GOLD, 0)
    for i in range(26):
        a = i * math.tau / 26
        p.fill(ellipse((x + math.cos(a) * r * 1.10, y + math.sin(a) * ry * 1.075), r * .055, r * .10, a + .7, 14), DARK, 0)
    ground = [(52, 40, 28), (34, 46, 42), (58, 34, 30), (40, 40, 52)][k % 4]
    p.fill(ellipse(at, r * 1.0, ry * 1.0), DARK, 0)
    p.fill(ellipse(at, r * .96, ry * .96), ground, 0)
    p.fill(ellipse((x - r * .12, y + ry * .12), r * .62, ry * .66), mix(ground, OCHRE, .28), 0)
    f = lambda q: [(x + a * r, y + b * r) for a, b in q]
    skin, shade = (156, 116, 80), (104, 72, 50)
    coat = [WINE, (36, 42, 58), (44, 58, 42), (60, 40, 28), (72, 46, 62), (30, 28, 28)][k % 6]
    hair = [(48, 30, 20), (92, 58, 30), (150, 136, 110), (28, 22, 20), (112, 70, 36)][(k * 3 + 1) % 5]
    lady = k % 2 == 0
    t = rnd.uniform(-.06, .06)
    lower = [q for q in ellipse((0, 0), .95, 1.21, 0, 80)]
    hem = [q for q in lower if q[1] < -.55]
    if lady and k % 4 == 0:  # hair falls behind the shoulders
        p.fill(f(ellipse((t, .16), .40, .58)), hair, 0)
    sh = curve([(-.86, -.62), (-.66, -.40), (-.24, -.24), (0, -.22), (.24, -.24), (.66, -.40), (.86, -.62)], 40)
    p.fill(f(list(sh) + sorted(hem, key=lambda q: -q[0])), coat, .004)
    p.fill(f([(t - .13, .05), (t + .13, .05), (.17, -.30), (0, -.42), (-.17, -.30)]), shade, 0)
    if lady:
        p.fill(f(curve([(-.40, -.32), (-.18, -.52), (0, -.60), (.18, -.52), (.40, -.32), (.16, -.26), (-.16, -.26), (-.40, -.32)], 40)), skin, 0)
        for i in range(-3, 4):
            p.fill(ellipse(f([(i * .075, -.32 - .06 * (1 - (i / 3.2) ** 2))])[0], r * .030, r * .030), CREAM, 0)
    else:
        p.fill(f([(-.17, -.24), (0, -.62), (.17, -.24)]), CREAM, 0)
        p.fill(f([(-.10, -.26), (.10, -.26), (.04, -.36), (.07, -.60), (-.07, -.60), (-.04, -.36)]), DARK, 0)
    p.fill(f(ellipse((t, .24), .265, .37)), skin, .003)
    p.fill(f(ellipse((t + .13, .20), .135, .30, -.1)), mix(skin, shade, .55), 0)
    p.fill(f(ellipse((t - .10, .29), .055, .022)), DARK, 0); p.fill(f(ellipse((t + .10, .29), .055, .022)), DARK, 0)
    p.line(f([(t - .02, .28), (t + .015, .15), (t - .03, .13)]), shade, r * .035)
    p.line(f([(t - .07, .04), (t, .03), (t + .07, .045)]), WINE, r * .035)
    if lady:
        p.fill(f(curve([(t - .29, .16), (t - .34, .42), (t - .18, .68), (t + .06, .72), (t + .30, .56), (t + .30, .18), (t + .22, .40), (t + .02, .52), (t - .18, .42), (t - .29, .16)], 50)), hair, 0)
        if k % 4 == 2:
            p.fill(f(ellipse((t + .02, .78), .20, .15)), hair, .003)
            p.fill(f(ellipse((t + .02, .67), .22, .035)), GOLD, 0)
        elif k % 8 == 0:
            p.fill(f(flower((t - .26, .50), .11, 6, 0)), ROSE, .002)
    else:
        p.fill(f(curve([(t - .28, .22), (t - .30, .50), (t - .10, .66), (t + .16, .65), (t + .31, .46), (t + .28, .20), (t + .22, .42), (t + .06, .50), (t - .16, .47), (t - .28, .22)], 50)), hair, 0)
        if k % 3 == 1:
            p.fill(f(curve([(t - .24, .12), (t - .20, -.10), (t, -.24), (t + .20, -.10), (t + .24, .12), (t + .11, .07), (t, .09), (t - .11, .07), (t - .24, .12)], 50)), hair, 0)
        if k % 5 == 3:  # a hat
            p.fill(f(ellipse((t, .56), .46, .085, .06)), DARK, .002)
            p.fill(f([(t - .25, .56), (t - .21, .88), (t + .22, .90), (t + .26, .58)]), DARK, 0)


def banner(p, at, w, h, rnd):
    """A ribbon with the ghost of writing: strokes that never make a letter."""
    x, y = at
    bow = rnd.choice((-1, 1)) * h * .28
    u = np.linspace(-1, 1, 30)
    mid = np.c_[x + u * w / 2, y + bow * (1 - u ** 2)]
    for s in (-1, 1):
        e = np.array([x + s * w / 2, y])
        p.fill([e + (-s * h * .5, h * .15), e + (s * h * .9, -h * .05), e + (s * h * .55, -h * .45), e + (s * h * .95, -h * .90), e + (-s * h * .5, -h * .75)], mix(CREAM, OCHRE, .72), .002)
    p.fill(np.vstack([mid + (0, h / 2), mid[::-1] - (0, h / 2)]), mix(CREAM, OCHRE, .30), .002)
    q = x - w * .38
    while q < x + w * .36:
        l = rnd.uniform(.012, .026)
        yy = y + bow * (1 - ((q - x) / w * 2) ** 2)
        p.line(np.array([(q + l * i / 7, yy + h * .13 * math.sin(i * 2.4 + rnd.random()) + h * .05) for i in range(8)]), mix(CREAM, OCHRE, .85), h * .085)
        q += l + .008


def leafy(p, at, ang, s, a, b, rnd):
    d = np.array([math.cos(ang), math.sin(ang)]); n = np.array([-d[1], d[0]])
    c = rnd.uniform(-.25, .25)
    p.leaf([at, at + d * s * .5 + n * s * c * .5, at + d * s + n * s * c], s * .30, a, b, s * .05, lobes=rnd.choice([0, 3, 4]), cut=.35, peak=.38)


def design():
    rnd = random.Random(21)
    rng = np.random.default_rng(2)
    W = round(S * WIDE)
    img = np.zeros((S, W, 3), 'u1'); img[:] = GROUND
    p = Pen(img, S, (W / 2, S), gap=.0022, ground=DARK)
    hx = WIDE / 2
    # the dim undergrowth of the ground
    p.gap = 0
    for _ in range(2600):
        at = np.array([rnd.uniform(-hx, hx), rnd.uniform(0, 1)])
        t = rnd.random()
        leafy(p, at, rnd.uniform(0, 6.28), rnd.uniform(.014, .034), mix(GROUND, rnd.choice((MOSS, BLUE, OLIVE, MOSS)), .16 + .26 * t), mix(GROUND, DARK, .6), rnd)
    for _ in range(300):
        at = (rnd.uniform(-hx, hx), rnd.uniform(.06, .94))
        p.fill(flower(at, rnd.uniform(.005, .009), rnd.choice((5, 6)), rnd.random(), .35), mix(GROUND, rnd.choice((ROSE, GOLD, CREAM, BLUE)), .42))
    p.gap = .0022
    b = .092  # the border's width
    ix, iy0, iy1 = hx - b, b, 1 - b
    # a hill under the tree
    hill = curve([(-ix, .185), (-.30, .235), (0, .262), (.30, .23), (ix, .19)], 60)
    p.fill(np.vstack([hill, [(ix, 0), (-ix, 0)]]), (38, 46, 30))
    for _ in range(620):
        x = rnd.uniform(-ix, ix); y = rnd.uniform(b, .255 - .3 * x * x)
        if rnd.random() < .7:
            for k in (-.35, 0, .35):
                leafy(p, np.array([x, y]), math.pi / 2 + k + rnd.uniform(-.2, .2), rnd.uniform(.016, .034), mix(rnd.choice((MOSS, SAGE, OLIVE)), GROUND, rnd.uniform(.2, .6)), DARK, rnd)
        else:
            p.fill(flower((x, y), rnd.uniform(.006, .011), rnd.choice((5, 6, 8)), rnd.random(), .35), mix(rnd.choice((ROSE, CREAM, GOLD, BLUE)), GROUND, .25), .0015)
            p.fill(ellipse((x, y), .0025, .0025), OCHRE, 0)
    # where the likenesses hang: generations, widening
    rows = [(.838, (-.27, -.092, .095, .272), .0265), (.725, (-.385, -.19, .005, .185, .375), .0285), (.600, (-.395, -.225, .215, .39), .0305), (.470, (-.375, -.20, .205, .385), .0325), (.345, (-.34, .345), .035)]
    faces = []
    for y, xs, r in rows:
        for x in xs:
            faces.append((x + rnd.uniform(-.014, .014), y + rnd.uniform(-.016, .016), r))
    free = lambda x, y, m=1.0: all(((x - a) / (r * 1.45 * m)) ** 2 + ((y - c - r * -.35) / (r * 2.0 * m)) ** 2 > 1 for a, c, r in faces)
    goals = [(a, c + r * 1.5) for a, c, r in faces]
    while len(goals) < 900:
        x, y = rnd.uniform(-ix + .02, ix - .02), rnd.uniform(.30, iy1 - .015)
        if free(x, y) and (abs(x) > .10 or y > .52) and ((x / (ix * 1.03)) ** 2 + ((y - .62) / .36) ** 2 < 1 or rnd.random() < .12):
            goals.append((x, y))
    trunk = [(0, .24 + i * .013) for i in range(17)]
    N, P = grow(goals, trunk[-1], rnd, reach=.5)
    tw = [(math.sin(i * .5) * .006, q[1]) for i, q in enumerate(trunk)]
    N = np.vstack([tw[:-1], N]); P = [i - 1 for i in range(len(tw) - 1)] + [q + len(tw) - 1 if q >= 0 else len(tw) - 2 for q in P]
    w, runs, kids = limbs(N, P, .0030, 2.05)
    w = np.minimum(w, .080) * (1 + .75 * np.exp(-(N[:, 1] - .24) / .045) * (np.abs(N[:, 0]) < .06))
    # roots
    rg = [(rnd.uniform(-.36, .36), rnd.uniform(.108, .235)) for _ in range(330)]
    rg = [g for g in rg if g[1] < .245 - abs(g[0]) * .22]
    R, RP = grow(rg, (0, .25), rnd, reach=.4, up=(0, -1), pull=.05)
    rw, rruns, _ = limbs(R, RP, .0042, 1.75)
    rw = np.minimum(rw, .062)

    def limb(pts, ww):
        c = curve(pts, max(6, len(pts) * 5)) if len(pts) > 2 else np.asarray(pts)
        ws = np.interp(np.linspace(0, 1, len(c)), np.linspace(0, 1, len(ww)), ww)
        if len(ws) > 9:
            k = np.ones(9) / 9
            ws = np.convolve(np.pad(ws, 4, 'edge'), k, 'valid')
        return c, ws
    for pass_ in (0, 1):  # dark outline first, so that limbs run into one another
        for nn, ww, rr in ((R, rw, rruns), (N, w, runs)):
            for run in rr:
                if len(run) < 2:
                    continue
                c, ws = limb(nn[run], np.r_[min(ww[run[0]], ww[run[1]] * 1.5), ww[run[1:]]])
                if pass_ == 0:
                    p.stroke(c, ws + .007, DARK, 0)
                else:
                    t, n = frame(c)
                    p.stroke(c, ws, BARK, 0)
                    p.stroke(c + n * (ws * .21 * (n @ (-.75, .66)))[:, None], ws * .58, mix(BARK, GOLD, .60), 0)
                    p.stroke(c + n * (ws * .32 * (n @ (-.75, .66)))[:, None], ws * .22, mix(GOLD, CREAM, .35), 0)
                    if ws.max() > .022:  # bark
                        for k in np.arange(-.40, .41, .115 if ws.max() > .05 else .26):
                            wob = np.sin(np.arange(len(c)) * .23 + k * 31) * .05
                            sel = np.where(ws > .020)[0]
                            for s0 in range(sel[0], sel[-1], 16):
                                e0 = min(sel[-1], s0 + rnd.randrange(7, 15))
                                if e0 - s0 > 3:
                                    p.line((c + n * (ws * (k + wob))[:, None])[s0:e0], mix(BARK, DARK, .62), .0022)
    # leaves along the thin wood, birds, fruit
    flat = [i for i in range(len(N)) if w[i] < .0085]
    t = N - N[np.maximum(P, 0)]
    for i in flat:
        if rnd.random() < (.95 if not kids[i] else .50) and free(*N[i], .92):
            a = math.atan2(t[i][1], t[i][0])
            for s in rnd.sample((-1, 1), rnd.choice((1, 1, 2))):
                col = rnd.choice((SAGE, SAGE, OLIVE, MOSS, GOLD, OCHRE, BLUE))
                leafy(p, N[i], a + s * rnd.uniform(.5, 1.2), rnd.uniform(.020, .032), mix(col, GROUND, rnd.uniform(0, .28)), DARK, rnd)
    for i in rnd.sample(flat, 34):
        if free(*N[i], 1.0):
            p.fill(ellipse(N[i] + (0, -.007), .0062, .0070), rnd.choice((WINE, ROSE, GOLD)))
            p.fill(ellipse(N[i] + (-.002, -.005), .0016, .0018), CREAM, 0)
    for k, (x, y, r) in enumerate(faces):
        p.stroke(curve([(x, y + r * 1.42), (x + .003, y + r * 1.65), (x, y + r * 1.95)], 8), .0035, GOLD)
        portrait(p, (x, y), r, rnd, k * 7 % 23)
        x0, x1 = int(W / 2 + (x - r) * S), int(W / 2 + (x + r) * S); y0, y1 = int(S - (y + r * 1.27) * S), int(S - (y - r * 1.27) * S)
        cut = img[y0:y1, x0:x1].astype('f4')  # the likeness itself is soft and dim, a painter's three strokes gone over by time
        soft = cv2.GaussianBlur(cut, (0, 0), r * S * .060)
        gy, gx = np.mgrid[-1:1:complex(0, y1 - y0), -1:1:complex(0, x1 - x0)]
        d = np.hypot(gx, gy)
        soft = (soft * 1.12 + soft.mean((0, 1)) * .12) * (1.12 - .62 * np.clip(d, 0, 1) ** 2 - .16 * gx)[..., None]
        soft += rng.normal(0, 5, soft.shape[:2])[..., None]
        k_ = np.clip((.965 - d) / .05, 0, 1)[..., None]
        img[y0:y1, x0:x1] = (cut * (1 - k_) + soft * k_).clip(0, 255)
        p.fill(flower((x, y + r * 1.50), r * .17, 6, .3), GOLD, .0015)
        banner(p, (x, y - r * 1.82), r * 2.7, r * .50, rnd)
    for x, y, s, f, a, c, wing in ((-.105, .70, .030, 1, BLUE, CREAM, False), (.095, .575, .029, -1, ROSE, OCHRE, False), (-.29, .555, .026, 1, OCHRE, CREAM, False), (.30, .815, .025, -1, CREAM, OCHRE, False),
                                   (-.42, .335, .038, 1, CREAM, BLUE, True), (.415, .30, .034, -1, BLUE, CREAM, True), (-.17, .245, .034, 1, OCHRE, ROSE, False), (.20, .24, .036, -1, CREAM, BLUE, False), (.0, .955 - b * .55, .024, 1, BLUE, GOLD, True)):
        bird(p, (x, y), s, f, a, c, wing)
    # border: a dark band between gold cords, with a wandering vine, fruit and flowers
    bg = (30, 24, 24)
    for lo, hi in (((-hx, 0), (hx, b)), ((-hx, 1 - b), (hx, 1)), ((-hx, 0), (-ix, 1)), ((ix, 0), (hx, 1))):
        p.fill([(lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1])], bg, 0)
    c1, c2 = np.array([hx - b / 2 - .004, .5 - b / 2 - .004]), np.array([0, .5])
    per = [(-c1[0], c2[1] - c1[1]), (c1[0], c2[1] - c1[1]), (c1[0], c2[1] + c1[1]), (-c1[0], c2[1] + c1[1])]
    for i in range(4):
        a, e = np.array(per[i]), np.array(per[(i + 1) % 4])
        L = np.linalg.norm(e - a); d = (e - a) / L; n = np.array([-d[1], d[0]])
        m = round(L / .118)
        u = np.linspace(0, L, 40 * m)
        c = a + np.outer(u, d) + np.outer(np.sin(u / L * m * math.pi) * b * .23, n)
        p.stroke(c, .0052, OLIVE)
        for j in range(m * 7):
            q = c[int((j + .5) / (m * 7) * len(c))]
            s = 1 if j % 2 else -1
            leafy(p, q, math.atan2(d[1], d[0]) + s * rnd.uniform(.6, 1.3), rnd.uniform(.020, .031), rnd.choice((SAGE, OLIVE, GOLD, OCHRE, BLUE)), DARK, rnd)
        for j in range(m):
            q = a + d * (j + .5) * L / m - n * (1 if j % 2 == 0 else -1) * b * .10
            if j % 3 == 2:
                for z in range(9):
                    p.fill(ellipse(q + (rnd.uniform(-.012, .012), rnd.uniform(-.015, .012)), .0058, .0064), mix(WINE, BLUE, rnd.random() * .5), .0012)
            else:
                col = (ROSE, CREAM)[j % 2]
                p.fill(flower(q, .021, 6, rnd.random(), .28), col)
                p.fill(flower(q, .013, 6, rnd.random(), .28), mix(col, WINE, .45), .001)
                p.fill(ellipse(q, .0055, .0055), GOLD, .001)
    for x, y in per:  # corners
        p.fill(ellipse((x, y), .040, .040), GOLD); p.fill(ellipse((x, y), .034, .034), bg, 0)
        p.fill(flower((x, y), .031, 8, 0, .25), OCHRE, 0); p.fill(flower((x, y), .020, 8, .4, .25), CREAM, .001); p.fill(ellipse((x, y), .008, .008), WINE, .001)
    for o, wd, col in ((b, .011, DARK), (b, .0075, GOLD), (.013, .011, DARK), (.013, .0075, OCHRE)):
        q = [(-hx + o, o), (hx - o, o), (hx - o, 1 - o), (-hx + o, 1 - o), (-hx + o, o)]
        for a, e in zip(q, q[1:]):
            p.stroke(np.array([a, e]), wd, col, 0)
    for o in (b, .013):  # cord twist
        for s in np.arange(0, 1, .0085):
            for a, e in (((-hx + o, o), (hx - o, o)), ((hx - o, o), (hx - o, 1 - o)), ((hx - o, 1 - o), (-hx + o, 1 - o)), ((-hx + o, 1 - o), (-hx + o, o))):
                a, e = np.array(a), np.array(e); d = (e - a) / np.linalg.norm(e - a); n = np.array([-d[1], d[0]])
                q = a + (e - a) * s
                p.line([q - n * .0036, q + n * .0036 + d * .004], mix(OCHRE, DARK, .6), .0016)
    return img


def make():
    os.makedirs(OUT, exist_ok=True)
    n = 1024
    a = cv2.resize(design(), (n, n), interpolation=cv2.INTER_AREA).astype('f4') / 255
    rng = np.random.default_rng(6)
    a += .5 * (a - cv2.GaussianBlur(a, (0, 0), 1.3))
    lin = np.clip(a, .004, 1) ** 2.2
    # woven: each weft thread is its own batch of wool, upright ribs of the warp, hatching where colours meet
    jit = (rng.integers(-1, 2, (n, 1)) + np.arange(n)[None]).clip(0, n - 1)
    lin = lin * .5 + np.take_along_axis(lin, jit[..., None].repeat(3, 2), 1) * .5
    thread = rng.standard_normal((n, 1)) * .6 + noise(n, n, .5, 14, rng)
    ribs = np.where(np.arange(n)[None] % 3 == 0, -1., .5)
    slow = noise(n, n, 130, 150, rng); patch = noise(n, n, 34, 46, rng)
    lum = lin.mean(2, keepdims=True)
    lin = lum * np.array([1.12, 1.0, .72]) * .30 + lin * .70  # a century or two of daylight
    lin *= (1 + .15 * thread + .10 * ribs + .20 * slow)[..., None]
    yy, xx = np.mgrid[:n, :n] / (n - 1)
    worn = np.clip(patch - .55 + .5 * slow + .5 * np.clip(.35 - (1 - yy), 0, 1), 0, 1)[..., None] * .8
    lin = lin * (1 - worn) + (np.array([.085, .066, .040]) * (1 + .3 * ribs[..., None] + .25 * thread[..., None])) * worn
    e = np.minimum(np.minimum(xx, 1 - xx), np.minimum(yy, 1 - yy))
    lin *= (.66 + .34 * np.clip(e / .05, 0, 1) ** .6)[..., None]
    lin = lin * 1.12 + .0035
    cv2.imwrite(f'{OUT}/diff.png', (np.clip(lin, 0, 1) ** (1 / 2.2) * 255).round().astype('u1')[..., ::-1])
    h = lum[..., 0] ** .5 * 1.6 + ribs * .22 + thread * .16
    cv2.imwrite(f'{OUT}/nor.png', normals(cv2.GaussianBlur(h, (0, 0), .6), 1.0)[..., ::-1])


if __name__ == '__main__':
    make()
    a = cv2.imread(f'{OUT}/diff.png')
    cv2.imwrite('/home/user/manor/out/art/tapestry_flat.jpg', cv2.resize(a, (1232, 1100), interpolation=cv2.INTER_AREA))
