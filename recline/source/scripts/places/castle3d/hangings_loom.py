"""A painter that thinks like a weaver: every shape is swollen into a soft form, lit from the upper left, and shaded with a
handful of dyed wools joined by hatching. Design units are centimetres, y up. Everything drawn is our own invention."""
import math

import cv2
import numpy as np

DYES = {  # sRGB, dark to light
    'red': [(58, 14, 16), (88, 22, 22), (118, 34, 28), (146, 52, 38), (172, 80, 56)],
    'ground': [(84, 22, 22), (98, 27, 25), (108, 32, 28), (118, 38, 31), (128, 45, 35)],
    'blue': [(18, 24, 38), (28, 40, 60), (42, 60, 84), (66, 88, 110), (108, 128, 138)],
    'night': [(15, 20, 26), (19, 27, 33), (24, 34, 39), (31, 43, 46), (40, 54, 54)],
    'green': [(20, 28, 20), (34, 46, 30), (54, 68, 40), (84, 96, 54), (126, 130, 76)],
    'teal': [(16, 28, 30), (26, 44, 44), (40, 64, 60), (66, 92, 80), (106, 126, 100)],
    'olive': [(32, 30, 16), (54, 50, 26), (82, 76, 38), (114, 104, 54), (150, 136, 78)],
    'gold': [(62, 38, 16), (102, 66, 28), (142, 98, 44), (178, 134, 66), (208, 172, 104)],
    'ivory': [(84, 70, 54), (124, 106, 82), (160, 142, 112), (190, 174, 142), (212, 200, 170)],
    'white': [(92, 84, 74), (138, 126, 108), (174, 162, 138), (200, 190, 164), (220, 212, 188)],
    'fawn': [(48, 30, 18), (80, 50, 28), (114, 76, 44), (146, 106, 66), (178, 142, 96)],
    'brown': [(28, 20, 14), (46, 32, 20), (68, 48, 30), (94, 70, 44), (124, 98, 66)],
    'rose': [(84, 34, 32), (120, 54, 48), (154, 84, 70), (182, 118, 96), (206, 156, 130)],
    'skin': [(118, 78, 56), (152, 108, 80), (184, 142, 110), (204, 168, 134), (216, 186, 154)],
    'grey': [(40, 40, 38), (64, 64, 60), (92, 92, 84), (124, 122, 110), (158, 154, 136)],
    'sky': [(96, 100, 90), (118, 120, 104), (140, 138, 116), (160, 154, 128), (178, 170, 140)],
}
INK = (38, 27, 20)


def spline(p, n=12, closed=False):
    p = np.asarray(p, 'f8')
    q = np.vstack([p[-1:], p, p[:2]]) if closed else np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    t = np.linspace(0, 1, n, endpoint=False)[:, None]
    out = [.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(q, q[1:], q[2:], q[3:])]
    return np.vstack(out + ([] if closed else [p[-1:]]))


def limb(pts, widths, n=12):
    """A round-ended limb along pts, widths at each point: a list of discs close together."""
    p = spline(np.c_[np.asarray(pts, 'f8'), np.asarray(widths, 'f8')], n)
    return p


class Loom:
    def __init__(self, w, h, px, seed=1):
        self.w, self.h, self.px = w, h, px
        self.W, self.H = round(w * px), round(h * px)
        self.img = np.zeros((self.H, self.W, 3), 'f4')
        self.rng = np.random.default_rng(seed)
        # hatching: tall thin teeth of uneven length, .55 cm apart
        k = max(2, round(.42 * px)); n = self.W // k + 2
        r = self.rng
        comb = np.zeros((self.H, n), 'f4')
        L = max(4, round(3.2 * px)); m = self.H // L + 3
        a = r.uniform(-1, 1, (m, n)).astype('f4')
        for i in range(n):
            off = r.uniform(0, 1)
            y = np.arange(self.H) / L + off
            j = y.astype(int); f = y - j
            comb[:, i] = a[j, i] * (1 - f) + a[np.minimum(j + 1, m - 1), i] * f
        self.comb = np.repeat(comb, k, 1)[:, :self.W] * .5
        self.hatch, self.relief = 1.5, .72  # how far the wools reach into each other; how round things look

    def xy(self, p):
        p = np.asarray(p, 'f8')
        return np.c_[p[:, 0] * self.px, self.H - p[:, 1] * self.px]

    def ramp(self, dye, t, sl):
        c = np.array(DYES[dye] if isinstance(dye, str) else dye, 'f4')
        i = np.clip(np.round(t * (len(c) - 1) + self.comb[sl] * self.hatch), 0, len(c) - 1).astype(int)
        return c[i]

    def mask(self, polys=(), discs=(), pad=6, fillet=0):
        """8-bit mask in a tight window: polygons plus chains of discs [(x, y, width)]."""
        P = [self.xy(p) for p in polys]; D = [np.c_[self.xy(d[:, :2]), d[:, 2] * self.px / 2] for d in discs]
        lo = np.min([p.min(0) for p in P] + [(d[:, :2] - d[:, 2:]).min(0) for d in D], 0); hi = np.max([p.max(0) for p in P] + [(d[:, :2] + d[:, 2:]).max(0) for d in D], 0)
        pad = int(pad + fillet * self.px * 2)
        x0, y0 = np.maximum(0, np.floor(lo).astype(int) - pad); x1, y1 = np.minimum((self.W, self.H), np.ceil(hi).astype(int) + pad)
        if x1 - x0 < 2 or y1 - y0 < 2:
            return None, None
        m = np.zeros((y1 - y0, x1 - x0), 'u1'); o = np.array([x0, y0])
        for p in P:
            cv2.fillPoly(m, [np.round((p - o) * 16).astype('i4')], 255, cv2.LINE_AA, 4)
        for d in D:
            for a, b in zip(d, d[1:]):
                v = b[:2] - a[:2]; l = np.hypot(*v)
                if l > 1e-6:
                    n = np.array([-v[1], v[0]]) / l
                    cv2.fillPoly(m, [np.round((np.array([a[:2] + n * a[2], b[:2] + n * b[2], b[:2] - n * b[2], a[:2] - n * a[2]]) - o) * 16).astype('i4')], 255, cv2.LINE_AA, 4)
            for a in d:
                cv2.circle(m, tuple(int(v) for v in np.round((a[:2] - o) * 16)), int(max(.4, a[2]) * 16), 255, -1, cv2.LINE_AA, 4)
        if fillet:
            g = cv2.GaussianBlur(m.astype('f4') / 255, (0, 0), fillet * self.px)
            m = np.maximum(m, (np.clip((g - .5) * fillet * self.px * 2.5 + .5, 0, 1) * 255).astype('u1'))
        return m, (slice(y0, y1), slice(x0, x1))

    def put(self, m, sl, col, k=1.0):
        a = (m.astype('f4') / 255 * k)[..., None]
        self.img[sl] = self.img[sl] * (1 - a) + col * a

    def form(self, dye, polys=(), discs=(), r=3.0, base=.5, amp=.55, fillet=0, line=.22, ink=INK, light=(-.55, .75), wash=None, extra=None):
        """Draw one swollen form. r: how far from the rim it stays rounded; base and amp: tone; line: dark contour, cm."""
        m, sl = self.mask(polys, discs, fillet=fillet)
        if m is None:
            return
        hard = (m > 127).astype('u1')
        if line:
            k = max(1, round(line * self.px)); k = 2 * k + 1
            self.put(cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))), sl, np.array(ink, 'f4'))
        d = cv2.distanceTransform(hard, cv2.DIST_L2, 5); R = r * self.px
        q = np.clip(d / R, 0, 1); hgt = np.sqrt(np.clip(1 - (1 - q) ** 2, 0, 1)) * R
        hgt = cv2.GaussianBlur(hgt, (0, 0), max(.8, R * .16))
        gy, gx = np.gradient(hgt)
        nz = 1 / np.sqrt(1 + gx ** 2 + gy ** 2)
        t = base + amp * self.relief * (-(gx * light[0] - gy * light[1]) * nz)
        if extra is not None:
            yy, xx = np.mgrid[sl]
            t = t + extra(xx / self.px, (self.H - yy) / self.px)
        self.put(m, sl, self.ramp(dye, t, sl))

    def line(self, p, col, w, k=1.0):
        p = np.asarray(p, 'f8'); ww = np.broadcast_to(np.asarray(w, 'f8'), (len(p),))
        m, sl = self.mask((), [np.c_[p, ww]])
        if m is not None:
            self.put(m, sl, np.array(col, 'f4'), k)

    def tone(self, dye, i):
        return DYES[dye][i]


class Pose:
    """Local coordinates of a creature to the cloth: at, size, facing."""

    def __init__(self, L, at, s, flip=False, turn=0.0):
        self.L, self.at, self.s, self.f, self.c, self.n = L, at, s, -1 if flip else 1, math.cos(turn), math.sin(turn)

    def pt(self, p):
        p = np.asarray(p, 'f8'); x, y = p[:, 0] * self.c - p[:, 1] * self.n, p[:, 0] * self.n + p[:, 1] * self.c
        return np.c_[self.at[0] + x * self.s * self.f, self.at[1] + y * self.s]

    def limb(self, *q, n=10):  # q: (x, y, width)
        a = spline(np.asarray(q, 'f8'), n)
        return np.c_[self.pt(a[:, :2]), np.maximum(a[:, 2], .001) * self.s]

    def poly(self, *q, n=10):
        return self.pt(spline(q, n, True))

    def form(self, dye, limbs=(), polys=(), r=.12, fillet=.03, **k):
        k.setdefault('line', max(.10, min(.24, .010 * self.s)))
        self.L.form(dye, [self.poly(*p) for p in polys], [self.limb(*l) for l in limbs], r=r * self.s, fillet=fillet * self.s, **k)

    def line(self, q, col, w, n=10, k=1.0):
        self.L.line(self.pt(spline(q, n)), col, np.maximum(np.asarray(w) * self.s, .11), k)

    def dot(self, x, y, r, col):
        p = self.pt([(x, y), (x + 1e-3, y)]); self.L.line(p, col, max(.14, r * 2 * self.s))


# ---- creatures: size 1 is about the height at the shoulder, they face right ----------------------------------

def eye(P, x, y, r, col=INK):
    P.dot(x, y, r * 1.15, (176, 156, 118)); P.dot(x + r * .2, y, r * .85, col)


def stag(L, at, s, flip=False, dye='white', pose='stand', tines=(150, 116, 66)):
    P = Pose(L, at, s, flip); lim, hoof = P.limb, []
    slim = lambda l: [(x * .80 if x < 0 else x, y, w * (.86 if w > .2 else 1)) for x, y, w in l]
    P.limb = lambda *q, n=10: lim(*slim(q), n=n)
    far = dict(base=.26, amp=.4)
    if pose == 'leap':
        P.form(dye, [[(.42, .78, .20), (.72, .72, .12), (.98, .84, .075), (1.14, .70, .055), (1.17, .64, .05)], [(-.55, .74, .30), (-.80, .52, .15), (-1.08, .46, .075), (-1.28, .26, .055), (-1.36, .20, .05)]], **far)
        body = [[(-.62, .92, .40), (-.30, .90, .44), (.12, .90, .44), (.44, .98, .42)], [(.44, 1.02, .40), (.70, 1.24, .26), (.86, 1.46, .19)],
                [(.40, .82, .24), (.66, .58, .13), (.92, .64, .075), (1.10, .48, .055), (1.13, .41, .05)], [(-.60, .84, .36), (-.86, .66, .18), (-1.16, .66, .08), (-1.40, .50, .058), (-1.48, .45, .05)]]
        hx, hy = .88, 1.50
    elif pose == 'lie':
        P.form(dye, [[(.40, .30, .16), (.66, .16, .10), (.42, .07, .07), (.30, .06, .06)]], **far)
        body = [[(-.72, .26, .40), (-.40, .30, .46), (.05, .32, .44), (.38, .42, .42)], [(.38, .48, .40), (.60, .74, .27), (.70, 1.02, .19)],
                [(.42, .30, .20), (.78, .22, .11), (.98, .09, .075), (.74, .05, .06), (.66, .05, .055)], [(-.62, .24, .36), (-.34, .12, .16), (-.62, .055, .08), (-.24, .045, .06)]]
        hx, hy = .72, 1.06
    else:
        P.form(dye, [[(.46, .74, .20), (.60, .44, .10), (.56, .22, .065), (.62, .05, .055), (.67, .02, .06)], [(-.60, .74, .30), (-.52, .48, .15), (-.70, .30, .075), (-.60, .06, .055), (-.55, .02, .06)]], **far)
        body = [[(-.66, .88, .40), (-.30, .84, .44), (.14, .84, .43), (.46, .92, .42)], [(.46, .96, .40), (.68, 1.22, .26), (.80, 1.46, .19)],
                [(.44, .74, .24), (.40, .44, .12), (.30, .30, .075), (.26, .06, .055), (.31, .02, .065)], [(-.68, .82, .36), (-.76, .52, .17), (-1.0, .34, .08), (-.93, .06, .058), (-.87, .02, .065)]]
        hx, hy = .82, 1.50
    P.form(dye, [[(hx - .02, hy + .04, .05), (hx - .16, hy + .12, .085), (hx - .27, hy + .13, .02)]], base=.3, amp=.4)
    head = [[(hx - .02, hy, .20), (hx + .13, hy - .06, .155), (hx + .28, hy - .15, .10), (hx + .33, hy - .175, .085)]]
    P.form(dye, body + head, r=.17, fillet=.05, base=.56, amp=.62)
    if pose != 'lie':
        for l in body[-2:]:  # cloven hooves
            q = slim(l); P.line([q[-2][:2], q[-1][:2]], INK, .062); P.line([q[-2][:2], q[-1][:2]], L.tone('brown', 2), .044)
    if pose != 'lie':  # muscle, as weavers draw it: a few long curved strokes
        for q, i, w in (([(-.36, .74), (-.44, .92), (-.60, 1.04)], 1, .02), ([(-.28, .72), (-.38, .92), (-.52, 1.06)], 2, .03), ([(.34, .80), (.30, .94), (.38, 1.10)], 2, .03), ([(.26, .82), (.23, .96), (.30, 1.08)], 3, .02),
                        ([(-.22, .72), (.0, .69), (.22, .72)], 1, .03), ([(.0, .82), (.03, .92), (.01, 1.0)], 3, .016), ([(.10, .82), (.13, .92), (.11, 1.0)], 3, .016), ([(-.10, .82), (-.07, .92), (-.09, 1.0)], 3, .016), ([(.56, 1.0), (.68, 1.16), (.80, 1.34)], 2, .03)):
            P.line(q, L.tone(dye, i), w, k=.75)
    else:
        P.line([(-.22, .16), (-.24, .34), (-.36, .46)], L.tone(dye, 1), .016)
    P.line([(hx - .13, hy - .30), (hx + .02, hy - .13), (hx + .12, hy - .13)], L.tone(dye, 1), .012)  # jaw
    P.form(dye, [[(hx - .06, hy + .05, .05), (hx - .13, hy + .17, .10), (hx - .20, hy + .26, .02)]], base=.5, amp=.4)
    eye(P, hx + .07, hy + .005, .016); P.dot(hx + .345, hy - .165, .017, INK); P.line([(hx + .33, hy - .215), (hx + .24, hy - .185)], INK, .008)
    P.form(dye, [[(-.86, 1.00, .10), (-.94, .90, .09), (-.95, .82, .03)]] if pose != 'lie' else [[(-.92, .36, .10), (-1.0, .26, .09), (-1.0, .19, .03)]], base=.7, amp=.4)
    a = [(76, 50, 26), tines, (190, 158, 98)]
    for dx, c in ((.05, 0), (0, 1)):  # antlers, the far one first
        X, Y = hx - .005 + dx, hy + .09
        for q in ([(0, 0), (-.10, .16), (-.12, .34), (.02, .52), (.06, .66)], [(-.02, .05), (.10, .11), (.20, .22)], [(-.10, .19), (.04, .25), (.13, .37)], [(-.10, .38), (-.24, .47), (-.27, .60)], [(-.02, .47), (-.10, .58), (-.09, .70)], [(.01, .51), (.12, .58), (.16, .69)]):
            q = [(X + x, Y + y) for x, y in q]
            P.line(q, INK, np.linspace(.056, .032, len(q) * 10 - 9)); P.line(q, a[c], np.linspace(.036, .014, len(q) * 10 - 9))
    return P


def hound(L, at, s, flip=False, dye='ivory', run=True, spots=None, collar='red'):
    P = Pose(L, at, s, flip)
    if run:
        P.form(dye, [[(.5, .70, .22), (.80, .62, .10), (1.05, .70, .065), (1.17, .66, .055)], [(-.55, .72, .28), (-.86, .58, .13), (-1.10, .42, .065), (-1.28, .42, .05)]], base=.28, amp=.4)
        b = [[(-.62, .80, .30), (-.25, .82, .27), (.15, .74, .36), (.50, .80, .38)], [(.52, .86, .32), (.78, 1.04, .20), (.92, 1.14, .16)],
             [(.52, .72, .24), (.76, .46, .11), (1.02, .42, .065), (1.13, .36, .055)], [(-.62, .74, .32), (-.80, .46, .14), (-1.06, .28, .065), (-1.22, .30, .05)], [(-.72, .88, .10), (-1.0, 1.0, .06), (-1.22, 1.18, .035), (-1.26, 1.30, .015)]]
        hx, hy = .96, 1.17
    else:  # sitting
        P.form(dye, [[(.28, .62, .20), (.38, .30, .10), (.40, .05, .07), (.47, .03, .07)]], base=.28, amp=.4)
        b = [[(-.34, .26, .46), (-.16, .50, .44), (.10, .78, .40), (.22, .92, .32)], [(.22, .96, .28), (.32, 1.14, .20), (.38, 1.24, .16)],
             [(.20, .70, .24), (.26, .34, .11), (.26, .06, .075), (.34, .035, .075)], [(-.34, .24, .40), (-.06, .16, .18), (-.14, .05, .09), (.08, .04, .07)], [(-.54, .12, .09), (-.80, .06, .06), (-.98, .16, .03), (-.98, .22, .015)]]
        hx, hy = .42, 1.30
    P.form(dye, b + [[(hx - .02, hy, .21), (hx + .13, hy - .02, .15), (hx + .30, hy - .07, .10), (hx + .36, hy - .085, .085)]], r=.15, fillet=.045, base=.56, amp=.62)
    if spots:
        for x, y, w in (((-.45, .84, .26), (.18, .84, .20)) if run else ((-.30, .40, .26), (.10, .86, .18))):
            P.form(spots, polys=[[(x - w * .6, y), (x - w * .1, y + w * .36), (x + w * .6, y + .02), (x + w * .1, y - w * .4)]], line=0, base=.6, amp=.2, fillet=.01)
    P.form(spots or 'fawn', [[(hx - .06, hy + .06, .07), (hx - .14, hy - .05, .13), (hx - .13, hy - .17, .05)]], base=.45, amp=.5)
    eye(P, hx + .08, hy + .03, .016); P.dot(hx + .375, hy - .06, .02, INK); P.line([(hx + .36, hy - .125), (hx + .22, hy - .10)], INK, .008)
    n = [(hx - .22, hy - .05), (hx - .12, hy - .13), (hx - .02, hy - .19)] if run else [(hx - .20, hy - .20), (hx - .06, hy - .20), (hx + .07, hy - .16)]
    P.line(n, INK, .066); P.line(n, L.tone(collar, 3), .044)
    return P


def unicorn(L, at, s, flip=False, dye='white'):
    """Sitting upright, forelegs planted; the horn is a spiral of ivory."""
    P = Pose(L, at, s, flip)
    P.form(dye, [[(.30, .66, .24), (.50, .40, .13), (.50, .18, .075), (.56, .05, .06), (.62, .03, .09)]], base=.3, amp=.4)
    for k in range(3):  # tail, behind
        P.form(dye, [[(-.60, .30, .08), (-.90 - .05 * k, .30 + .10 * k, .10), (-1.02 - .03 * k, .66 + .07 * k, .10), (-.86 - .07 * k, .92 + .08 * k, .07), (-1.0 - .06 * k, 1.06 + .1 * k, .02)]], base=.45 + .08 * k, amp=.5, r=.05)
    b = [[(-.36, .30, .54), (-.16, .54, .52), (.08, .82, .46), (.22, .98, .40)], [(.20, 1.02, .40), (.34, 1.30, .28), (.42, 1.52, .20)],
         [(.20, .74, .30), (.34, .42, .14), (.28, .22, .085), (.29, .06, .065), (.36, .03, .10)], [(-.36, .28, .50), (.0, .22, .22), (-.16, .07, .10), (.14, .05, .08), (.21, .04, .09)]]
    hx, hy = .46, 1.60
    P.form(dye, [[(hx - .05, hy + .07, .04), (hx - .09, hy + .17, .07), (hx - .12, hy + .25, .015)]], base=.35, amp=.4)
    P.form(dye, b + [[(hx - .04, hy, .23), (hx + .12, hy - .09, .18), (hx + .27, hy - .23, .125), (hx + .32, hy - .29, .115)]], r=.18, fillet=.05, base=.56, amp=.62)
    P.line([(-.10, .50), (.06, .40), (.10, .26)], L.tone(dye, 1), .014); P.line([(-.02, .92), (.14, .74), (.18, .60)], L.tone(dye, 2), .016)
    for k in range(7):  # mane
        t = k / 6; x, y = hx - .14 - .16 * t, hy + .04 - .62 * t
        P.form(dye, [[(x + .04, y + .05, .05), (x - .07, y, .075), (x - .10, y - .12, .06), (x - .19, y - .17, .02)]], base=.62, amp=.5, r=.03)
    P.form(dye, [[(hx + .02, hy + .10, .05), (hx + .07, hy + .02, .06), (hx + .04, hy - .06, .015)]], base=.6, amp=.4, r=.03)
    eye(P, hx + .09, hy - .03, .018); P.dot(hx + .335, hy - .25, .013, INK); P.line([(hx + .345, hy - .33), (hx + .25, hy - .29)], INK, .009)
    for k in range(3): P.form(dye, [[(hx + .22, hy - .32, .04), (hx + .19 - .02 * k, hy - .41 - .02 * k, .035), (hx + .22 - .05 * k, hy - .50, .01)]], base=.5, amp=.4, r=.02)
    a, c = np.array([hx + .07, hy + .09]), np.array([hx + .40, hy + .96])
    P.line([a, (a + c) / 2, c], INK, np.linspace(.074, .02, 21)); P.line([a, (a + c) / 2, c], L.tone('ivory', 4), np.linspace(.052, .008, 21))
    for k in range(12):
        p = a + (c - a) * (k + .5) / 13; w = .03 * (1 - k / 14)
        P.line([p + (-w, -.005), p + (w, .022)], L.tone('fawn', 2), .010, 2)
    return P


def lion(L, at, s, flip=False, dye='gold'):
    P = Pose(L, at, s, flip)
    P.form(dye, [[(.26, .62, .24), (.42, .34, .14), (.44, .09, .10), (.55, .05, .11)]], base=.28, amp=.4)
    P.form(dye, [[(-.58, .16, .09), (-.92, .14, .075), (-1.06, .42, .06), (-.90, .72, .055), (-1.0, .94, .05)]], base=.45, amp=.5)
    P.form('fawn', [[(-1.0, .90, .06), (-1.06, 1.02, .13), (-.98, 1.17, .02)]], base=.5, amp=.5)
    b = [[(-.36, .28, .52), (-.18, .50, .48), (.06, .78, .46), (.16, .94, .42)], [(.16, .70, .30), (.26, .36, .17), (.26, .09, .115), (.37, .055, .125)], [(-.34, .28, .50), (.0, .20, .24), (-.14, .075, .13), (.10, .06, .12)]]
    P.form(dye, b, r=.17, fillet=.05, base=.55, amp=.62)
    hx, hy = .24, 1.24
    rnd = np.random.default_rng(5)
    for ring, n in ((.33, 21), (.25, 18), (.16, 13)):  # mane: flame-shaped locks, outer ones first
        for k in range(n):
            a = math.pi * (.42 + 1.36 * k / (n - 1)) + rnd.uniform(-.06, .06)
            c, d = math.cos(a), math.sin(a); u = ring * rnd.uniform(.95, 1.1) * (.80 if d > .55 else 1); g = .16
            drop = -.10 * (1 - d) * (ring > .25)
            P.form('fawn', [[(hx + c * u * .4, hy + d * u * .4, .07), (hx + c * u - d * .03, hy + d * u + drop * .5 + c * .03, .08), (hx + c * (u + g) + d * .05, hy + d * (u + g) + drop - c * .05, .015)]], base=.50 + .10 * (ring < .35), amp=.55, r=.04, line=.12)
    P.form(dye, [[(hx - .10, hy + .22, .10), (hx - .13, hy + .27, .07)]], base=.5, amp=.4, r=.04)
    P.form(dye, [[(hx + .02, hy + .05, .25), (hx + .09, hy + .02, .22), (hx + .18, hy - .04, .15), (hx + .225, hy - .055, .13)], [(hx + .09, hy - .09, .12), (hx + .15, hy - .125, .085)]], r=.07, fillet=.03, base=.62, amp=.6)
    P.line([(hx + .275, hy - .085), (hx + .21, hy - .115), (hx + .13, hy - .095)], INK, .010)
    P.form('fawn', polys=[[(hx + .265, hy + .015), (hx + .30, hy + .0), (hx + .285, hy - .04), (hx + .255, hy - .025)]], base=.1, amp=.2, r=.02, fillet=0, line=0)
    P.line([(hx + .20, hy + .03), (hx + .14, hy - .0), (hx + .13, hy - .05)], L.tone('fawn', 2), .012); P.line([(hx - .02, hy - .02), (hx + .03, hy - .10), (hx + .09, hy - .15)], L.tone('fawn', 2), .014)
    for k in range(3): P.dot(hx + .20 + .02 * k, hy - .07 + .005 * k, .005, L.tone('fawn', 0))
    eye(P, hx + .105, hy + .065, .014); P.line([(hx + .05, hy + .085), (hx + .10, hy + .098), (hx + .15, hy + .075)], L.tone('fawn', 1), .012)
    for k in range(5):  # forelock and chest curls over the face's edge
        P.form('fawn', [[(hx - .02 + .03 * k, hy + .15 - .012 * k, .05), (hx - .07 + .02 * k, hy + .21, .06), (hx - .02 + .035 * k, hy + .28 - .02 * k, .01)]], base=.62, amp=.5, r=.03, line=.1)
    for q in ([(-.30, .52), (-.12, .44), (-.02, .28)], [(-.22, .62), (-.02, .56), (.08, .42)], [(-.46, .42), (-.34, .52), (-.24, .60)]): P.line(q, L.tone('fawn', 2), .018, k=.8)
    for x in (.33, .37, .41): P.line([(x, .03), (x + .01, .07)], INK, .008)
    return P


def rabbit(L, at, s, flip=False, dye='ivory', up=False):
    P = Pose(L, at, s, flip)
    P.form(dye, [[(-.42, .22, .30), (-.10, .32, .42), (.22, .34, .34), (.38, .46, .26)], [(-.20, .14, .26), (.02, .06, .11)], [(.28, .20, .13), (.36, .05, .08), (.44, .04, .07)], [(.40, .56, .25), (.58, .54, .15)]], r=.12, fillet=.04, base=.55, amp=.6)
    for d in (0, .08): P.form(dye, [[(.34 - d, .64, .05), (.22 - d, .82, .10), (.16 - d, .98, .02)]], base=.5, amp=.4, r=.04)
    P.form('white', [[(-.56, .24, .12), (-.62, .28, .10)]], base=.9, amp=.2, r=.05)
    eye(P, .48, .59, .024); P.dot(.66, .55, .018, INK)


def bird(L, at, s, flip=False, dye='blue', wing='gold', tail=.7, legs=True, turn=0.0):
    P = Pose(L, at, s, flip, turn)
    if legs:
        for x in (-.02, .12): P.line([(x, .22), (x + .02, .0), (x + .10, -.02)], (96, 58, 36), .03)
    P.form(dye, [[(-.42, .34, .10), (-.42 - tail * .5, .20, .12), (-.42 - tail, .04, .07)]], base=.35, amp=.5, r=.05)
    P.form(dye, [[(-.36, .38, .20), (-.08, .44, .42), (.18, .56, .36), (.32, .78, .24)]], r=.14, fillet=.03, base=.55, amp=.6)
    P.form(wing, polys=[[(.16, .60), (-.10, .62), (-.50, .30), (-.62, .22), (-.24, .30), (.06, .36)]], base=.5, amp=.5, r=.06, fillet=.0)
    for k in range(3): P.line([(-.02 - .05 * k, .54 - .05 * k), (-.30 - .03 * k, .36 - .025 * k)], L.tone(wing, 0), .018)
    P.form('gold', polys=[[(.40, .84), (.60, .76), (.42, .74)]], base=.6, amp=.2, r=.05, fillet=0, line=.1); P.dot(.35, .82, .03, INK)


def lady(L, at, s, flip=False, gown='gold', under='red', veil='ivory', cloak=None):
    """About s tall. A long high-waisted gown, a tall veiled headdress, hands held before her."""
    P = Pose(L, at, s, flip)
    P.form(veil, polys=[[(-.092, 1.05), (-.15, .86), (-.20, .66), (-.25, .48), (-.17, .47), (-.10, .62), (-.05, .82), (-.045, .95)]], base=.42, amp=.5, r=.05)
    skirt = [(-.075, .62), (-.12, .45), (-.20, .22), (-.33, .03), (-.38, .0), (-.10, -.02), (.12, .0), (.26, .015), (.20, .20), (.12, .42), (.08, .61)]
    P.form(gown, polys=[skirt], base=.52, amp=.5, r=.10, fillet=0)
    for x0, x1, w, i in ((-.05, -.24, .020, 0), (-.03, -.14, .016, 1), (-.01, -.03, .020, 0), (.02, .06, .015, 1), (.045, .16, .018, 0)):  # folds
        P.line([(x0, .58), (x0 * .6 + x1 * .4, .32), (x1, .03)], L.tone(gown, i), np.linspace(.004, w, 21))
        P.line([(x0 + .012, .55), (x0 * .6 + x1 * .4 + .02, .32), (x1 + .028, .03)], L.tone(gown, 4), np.linspace(.003, w * .7, 21), k=.7)
    P.form(under, polys=[[(.045, .30), (.0, .10), (-.03, .0), (.09, -.012), (.21, .008), (.13, .16)]], base=.5, amp=.5, r=.05, fillet=0, line=.1)
    P.line([(.04, .30), (.0, .14), (-.03, .0)], L.tone('ivory', 3), .014); P.line([(.05, .30), (.13, .16), (.21, .01)], L.tone('ivory', 3), .014)
    P.form(gown, polys=[[(-.075, .62), (-.085, .72), (-.075, .785), (-.03, .81), (.03, .805), (.075, .77), (.075, .70), (.07, .61)]], base=.6, amp=.5, r=.05, fillet=0)
    P.line([(-.078, .635), (0, .622), (.075, .63)], INK, .034); P.line([(-.078, .635), (0, .622), (.075, .63)], L.tone(under, 3), .024)
    P.form('skin', polys=[[(-.035, .80), (.0, .73), (.045, .80), (.02, .86), (-.02, .86)]], base=.62, amp=.3, r=.03, fillet=0, line=.08)
    for q in ([(-.07, .765, .052), (-.10, .67, .058), (-.02, .615, .050), (.06, .635, .040)], [(.07, .76, .050), (.12, .68, .054), (.085, .625, .046), (.07, .64, .036)]):
        P.form(gown, [q], base=.5, amp=.55, r=.03, fillet=.004)
    P.form('skin', [[(.055, .637, .030), (.085, .655, .026), (.10, .67, .012)]], base=.65, amp=.3, r=.02, fillet=.002, line=.1)
    P.form('gold', polys=[[(-.045, .90), (-.052, .85), (-.075, .80), (-.05, .79), (-.028, .83), (-.02, .90)]], base=.5, amp=.4, r=.02, fillet=0, line=.08)
    P.form('skin', polys=[[(-.034, .895), (-.032, .862), (-.013, .830), (.010, .824), (.030, .850), (.037, .890), (.028, .930), (-.018, .932)]], base=.80, amp=.3, r=.03, fillet=0, line=.07)
    for x in (-.012, .019): P.line([(x - .008, .888), (x, .885), (x + .008, .888)], L.tone('brown', 1), .0042); P.line([(x - .009, .902), (x, .906), (x + .009, .902)], L.tone('skin', 0), .0025)
    P.line([(.008, .888), (.013, .869), (.007, .866)], L.tone('skin', 1), .003); P.line([(-.003, .851), (.005, .852), (.013, .851)], L.tone('red', 3), .0055); P.dot(-.018, .866, .006, L.tone('skin', 2))
    P.form(veil, polys=[[(-.044, .885), (-.05, .93), (-.095, 1.05), (-.075, 1.06), (-.02, .985), (.040, .940), (.036, .922), (.0, .938), (-.028, .915)]], base=.68, amp=.4, r=.03, fillet=0, line=.12)
    P.line([(-.040, .90), (-.022, .928), (.036, .930)], L.tone('gold', 3), .010)
    P.line([(-.02, .80), (.005, .775), (.032, .80)], L.tone('gold', 4), .008)
    return P


# ---- plants --------------------------------------------------------------------------------------------------

def leaf(L, at, ang, l, w, dye='green', base=.5, lobes=0, vein=True, line=.14):
    c, s = math.cos(ang), math.sin(ang); t = np.linspace(0, 1, 7 if not lobes else lobes * 6 + 1)
    e = np.sin(math.pi * t ** .8) ** .8
    if lobes:
        e = e * (.80 + .24 * np.cos(t * lobes * math.tau))
    bend = .10 * l * np.sin(t * math.pi)
    o = np.vstack([np.c_[t * l, e * w / 2 + bend], np.c_[t * l, -e * w / 2 + bend][::-1]])
    p = np.c_[at[0] + o[:, 0] * c - o[:, 1] * s, at[1] + o[:, 0] * s + o[:, 1] * c]
    L.form(dye, [p], r=w * .45, base=base, amp=.42, line=line)
    if vein:
        q = np.c_[t * l * .9, bend]; L.line(np.c_[at[0] + q[:, 0] * c - q[:, 1] * s, at[1] + q[:, 0] * s + q[:, 1] * c], L.tone(dye, 4 if base < .6 else 1), .13, .8)


def bloom(L, at, r, kind, rnd):
    a0 = rnd.uniform(0, 6.28)
    if kind == 'daisy':
        for k in range(9):
            a = a0 + k * math.tau / 9; leaf(L, (at[0] + math.cos(a) * r * .2, at[1] + math.sin(a) * r * .2), a, r * .85, r * .42, 'white', .72, vein=False, line=.10)
        L.form('gold', (), [np.array([[*at, r * .62], [at[0] + .01, at[1], r * .62]])], r=r * .3, base=.6, line=.08)
        return
    dye = {'rose': 'rose', 'pink': 'rose', 'violet': 'blue', 'gold': 'gold', 'red': 'red', 'white': 'white'}[kind]
    n = 5
    for k in range(n):
        a = a0 + k * math.tau / n; p = (at[0] + math.cos(a) * r * .52, at[1] + math.sin(a) * r * .52)
        L.form(dye, (), [np.array([[*p, r * .88], [p[0] + .01, p[1], r * .88]])], r=r * .4, base=.62, amp=.5, line=.10)
    L.form('gold' if dye != 'gold' else 'red', (), [np.array([[*at, r * .5], [at[0] + .01, at[1], r * .5]])], r=r * .25, base=.65, line=.08)


def plant(L, at, h, rnd, kind=None, greens=('green', 'teal', 'olive')):
    """A flowering tuft standing at `at`, h tall."""
    kind = kind or rnd.choice(['daisy', 'rose', 'violet', 'gold', 'white', 'red', 'bell', 'berry', 'fern', 'spike'])
    g = greens[int(rnd.integers(len(greens)))]; n = int(rnd.integers(3, 6)); x, y = at
    stem = L.tone(g, 3)
    for k in range(int(rnd.integers(4, 7))):  # leaves at the foot
        a = math.pi * (.06 + .88 * (k + rnd.uniform(.2, .8)) / 6); leaf(L, at, a, h * rnd.uniform(.32, .50), h * rnd.uniform(.11, .17), g, rnd.uniform(.4, .62), lobes=3 if kind in ('gold', 'berry') else 0)
    for k in range(n):
        a = math.radians(90 + (k - (n - 1) / 2) * 62 / n + rnd.uniform(-7, 7)); l = h * rnd.uniform(.70, 1.0)
        e = (x + math.cos(a) * l * .8, y + math.sin(a) * l); m = (x + math.cos(a) * l * .28, y + math.sin(a) * l * .55)
        c = spline([at, m, e], 8); L.line(c, INK, .55); L.line(c, stem, .30)
        for j in (6, 9, 12):
            if rnd.random() < .75 and j < len(c): leaf(L, c[j], a + rnd.choice([-1, 1]) * rnd.uniform(.6, 1.1), h * .17, h * .075, g, rnd.uniform(.45, .7), vein=False)
        r = h * .095
        if kind == 'bell':
            for j in range(4):
                q = c[-1 - j * 3]; sd = 1 if j % 2 else -1; leaf(L, q, -math.pi / 2 + sd * .7, r * 1.5, r * 1.0, 'blue', .72, vein=False, line=.1)
        elif kind == 'spike':
            for j in range(7):
                q = c[-1] + (c[-6] - c[-1]) * j / 6; w = r * (.55 + .09 * j)
                for sd in (-1, 1): L.form('rose' if n % 2 else 'gold', (), [np.array([[q[0] + sd * w * .5, q[1], w], [q[0] + sd * w * .5, q[1] + .01, w]])], r=w * .4, base=.62, line=.08)
        elif kind == 'berry':
            if k % 2: bloom(L, e, r * .8, 'white', rnd)
            else: leaf(L, e, -math.pi / 2 + rnd.uniform(-.4, .4), r * 1.7, r * 1.5, 'red', .74, vein=False, line=.1)
        elif kind == 'fern':
            for j in range(3, len(c)):
                for sd in (-1, 1): leaf(L, c[j], a + sd * 1.0, h * .10 * (1.2 - j / len(c)), h * .04, g, .62, vein=False, line=.08)
        else:
            bloom(L, e, r * rnd.uniform(.9, 1.2), kind, rnd)


def tree(L, foot, h, spread, rnd, dye='green', fruit=None, leaves=170, ll=7.0, lobes=0, trunk='brown', w=3.4, sky=0):
    """A small-crowned tapestry tree: every leaf is drawn. foot, h: ground to the middle of the crown."""
    x, y = foot; c = (x, y + h)
    st = [(x - w * .9, y - 1, w * .5), (x - w * .1, y + 4, w * 1.15), (x + w * .3, y + h * .35, w * .85), (x - w * .2, y + h * .7, w * .75), (x, y + h * .95, w * .5)]
    L.form(trunk, (), [limb([p[:2] for p in st], [p[2] for p in st]), limb([(x + w * .1, y + 5), (x + w * 1.1, y - 1)], [w * .9, w * .3])], r=w * .45, base=.55, amp=.6)
    for k in range(4):
        q = spline([(x + rnd.uniform(-.3, .3) * w, y + h * (.1 + .2 * k)), (x + rnd.uniform(-.2, .3) * w, y + h * (.2 + .2 * k))], 8); L.line(q, L.tone(trunk, 0), .22)
    ends = []
    for k in range(7):
        a = math.pi * (-.10 + 1.2 * k / 6); e = (c[0] + math.cos(a) * spread * .62, c[1] + math.sin(a) * spread * .62)
        q = spline([(x, y + h * .74), ((x + e[0]) / 2 + rnd.uniform(-1, 1), (y + h * .72 + e[1]) / 2), e], 8); L.line(q, INK, 1.2); L.line(q, L.tone(trunk, 3), .7); ends.append(e)
    P = []
    while len(P) < leaves:
        a, r = rnd.uniform(0, math.tau), math.sqrt(rnd.uniform(0, 1)); k = 1 + .13 * math.sin(5 * a + x) + .08 * math.sin(9 * a)
        P.append((c[0] + math.cos(a) * r * spread * k, c[1] + math.sin(a) * r * spread * .92 * k, a, r))
    P.sort(key=lambda p: -p[3] - .15 * math.sin(7 * p[2]))
    for i, (px, py, a, r) in enumerate(P):
        lit = .50 + .20 * math.cos(a - 2.2) * r + rnd.uniform(-.13, .13)
        leaf(L, (px, py), a + rnd.uniform(-.8, .8) if r > .3 else rnd.uniform(0, 6.28), ll * rnd.uniform(.8, 1.15), ll * (.55 if lobes else .42) * rnd.uniform(.85, 1.1), dye, lit, lobes=lobes, line=.18)
        if fruit and i % 9 == 4 and r > .15:
            q = np.array([[px, py, ll * .62], [px + .01, py, ll * .62]]); L.form(fruit, (), [q], r=ll * .28, base=.62, amp=.5, line=.18)


def scatter(rnd, area, gap, inside, tries=4000):
    """Poisson-ish places in (x0, y0, x1, y1) where inside(x, y)."""
    out = []
    for _ in range(tries):
        p = (rnd.uniform(area[0], area[2]), rnd.uniform(area[1], area[3]))
        if inside(*p) and all((p[0] - q[0]) ** 2 + ((p[1] - q[1]) * 1.0) ** 2 > gap ** 2 for q in out):
            out.append(p)
    return sorted(out, key=lambda p: -p[1])


def finish(L, size=1024, age=.16, seed=3, rib=.0):
    """Weave it: wool that varies from pass to pass, faded a little, squeezed onto a square. Returns sRGB and an OpenGL normal map."""
    r = np.random.default_rng(seed); im = L.img
    a = cv2.resize(im, (size, size), interpolation=cv2.INTER_AREA)
    h = size
    streak = cv2.GaussianBlur(r.standard_normal((h, h)).astype('f4'), (0, 0), .8, sigmaY=5) * 2.2; soft = cv2.GaussianBlur(r.standard_normal((h, h)).astype('f4'), (0, 0), 55); soft /= soft.std()
    grain = r.standard_normal((h, h)).astype('f4')
    a = a * (1 + .055 * streak + .045 * soft + .045 * grain)[..., None]
    y = a @ np.array([.3, .55, .15], 'f4')
    a = a + (y[..., None] * np.array([1.06, .99, .86], 'f4') - a) * age
    lum = cv2.GaussianBlur(y, (0, 0), 1.0) / 255
    x = np.arange(h)[None]; Y = np.arange(h)[:, None]
    ribs = .5 + .5 * np.sin(math.tau * Y / 4.0 + .0 * x)  # warps run across: fine horizontal ribs, broken by the slits between colours
    e = cv2.GaussianBlur(np.abs(lum - cv2.GaussianBlur(lum, (0, 0), 3)), (0, 0), 1)
    ht = ribs * (.55 + .25 * grain * .4) + .30 * streak - 5.0 * e + 1.4 * lum + .5 * cv2.GaussianBlur(soft, (0, 0), 8)
    ht = cv2.GaussianBlur(ht.astype('f4'), (0, 0), .7)
    gx = (np.roll(ht, -1, 1) - np.roll(ht, 1, 1)) / 2; gy = (np.roll(ht, 1, 0) - np.roll(ht, -1, 0)) / 2
    n = np.dstack([-gx * 1.1, -gy * 1.1, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    return a.clip(0, 255).round().astype('u1'), ((n * .5 + .5) * 255).round().astype('u1')


def save(name, a, n=None):
    cv2.imwrite(f'{name}.png', cv2.cvtColor(a, cv2.COLOR_RGB2BGR))
    if n is not None:
        cv2.imwrite(f'{name}_nor.png', cv2.cvtColor(n, cv2.COLOR_RGB2BGR))
