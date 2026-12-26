"""Where the knights go and how they move. Feet are planned step by step and stay where they land; the swing of legs, hips, chest and arms comes from a real walk (gait.py).
acts() gives, for each act and man, 30 times a second: where his hips are, and how every bone is turned in the room. x right, y to the hearth, z up; degrees anticlockwise from +Y.
Run: python march.py OUT.jpg ACT MAN t,t,t  to see him at those seconds."""
import math

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d, minimum_filter1d

import knights
from knights import BONES

FPS = 30
G = dict(np.load('/home/user/castle/art/gait.npz'))
K = len(G['bob'])
STEP, BEAT, LIFT = .60, .66, .62          # metres and seconds per step; the part of a stride that a foot stays down
AT = {b: np.array(d['at'], float) for b, d in BONES.items()}
curve = lambda k, ph: np.interp(np.asarray(ph) % 1, np.arange(K + 1) / K, np.r_[G[k], G[k][0]])
ahead = lambda yaw: np.stack([-np.sin(np.radians(yaw)), np.cos(np.radians(yaw))], -1)
aside = lambda yaw: np.stack([np.cos(np.radians(yaw)), np.sin(np.radians(yaw))], -1)
ease = lambda t: (lambda x: x * x * (3 - 2 * x))(np.clip(t, 0, 1))
unit = lambda a: a / np.linalg.norm(a, axis=-1, keepdims=True)


def rot(x=0, y=0, z=0):
    x, y, z = np.broadcast_arrays(*(np.radians(np.asarray(q, float)) for q in (x, y, z)))
    c, s = np.cos, np.sin
    R = np.empty(x.shape + (3, 3))
    R[..., 0, 0] = c(z) * c(y); R[..., 0, 1] = c(z) * s(y) * s(x) - s(z) * c(x); R[..., 0, 2] = c(z) * s(y) * c(x) + s(z) * s(x)
    R[..., 1, 0] = s(z) * c(y); R[..., 1, 1] = s(z) * s(y) * s(x) + c(z) * c(x); R[..., 1, 2] = s(z) * s(y) * c(x) - c(z) * s(x)
    R[..., 2, 0] = -s(y); R[..., 2, 1] = c(y) * s(x); R[..., 2, 2] = c(y) * c(x)
    return R


def smooth_path(pts, r=.75):
    """A walked line: corners cut as a person would. Returns points every centimetre and their headings."""
    p = np.array(pts, float)
    fine = np.concatenate([np.linspace(a, b, max(2, int(np.linalg.norm(b - a) / .01)), endpoint=False) for a, b in zip(p, p[1:])] + [p[-1:]])
    s = int(r / .01 / 1.6)
    ends = lambda q: np.concatenate([2 * q[0] - q[1:4 * s + 1][::-1], q, 2 * q[-1] - q[-4 * s - 1:-1][::-1]]) if len(q) > 4 * s + 1 else None
    s = min(s, (len(fine) - 2) // 4)
    fine = gaussian_filter1d(ends(fine), s, axis=0)[4 * s:-4 * s]
    d = np.gradient(fine, axis=0)
    return fine, np.degrees(np.unwrap(np.arctan2(-d[:, 0], d[:, 1])))


class Man:
    def __init__(self, k, at, yaw, start):
        self.k, self.t, self.c, self.yaw = k, start, np.array(at, float), float(yaw)
        self.steps = []                   # foot 0 left, 1 right; time it lands; place; heading; how much of a stride
        self.feet = [(self.c - aside(yaw) * .10, yaw), (self.c + aside(yaw) * .10, yaw)]
        self.home = list(self.feet)
        self.keys = [(0, *self.c, yaw), (start, *self.c, yaw)]
        self.next, self.moves, self.looks, self.stands, self.begin = 0, [], [], [], start
        self.phase = [(start, .5)]        # .5 = right foot has just landed

    def _step(self, foot, at, yaw, big, beat):
        self.t += beat
        self.feet[foot] = (np.array(at), yaw)
        self.steps.append((foot, self.t, np.array(at), yaw, big, beat))
        a, b = self.feet
        m = (a[0] + b[0]) / 2
        self.keys.append((self.t, *m, (a[1] + b[1]) / 2))
        self.next = 1 - foot
        p = self.phase[-1][1] + .5
        if (p % 1 == 0) != (foot == 0):
            p += .5
            self.phase.append((self.t - beat, p - .5))
        self.phase.append((self.t, p))

    def walk(self, *pts, step=STEP, beat=BEAT):
        p, y = smooth_path([self.c, *pts])
        y = y + 360 * round((self.yaw - y[0]) / 360)
        n = max(2, round(len(p) * .01 / step))
        for i in range(1, n + 1):
            j = min(len(p) - 1, round(i / n * (len(p) - 1)))
            f = self.next
            self._step(f, p[j] + aside(y[j]) * (f * 2 - 1) * (.085 if i < n else .10), y[j] + (f * 2 - 1) * -4, 1, beat * (1.12 if i in (1, n) else 1))
        f = self.next
        self._step(f, p[-1] + aside(y[-1]) * (f * 2 - 1) * .10, y[-1] + (f * 2 - 1) * -7, .5, beat * 1.05)
        self.c, self.yaw = p[-1], y[-1]
        return self

    def turn(self, to, beat=.62):
        d = (to - self.yaw + 180) % 360 - 180
        n = max(1, math.ceil(abs(d) / 42))
        self.next = 1 if d < 0 else 0     # the outer foot of the turn can wait
        y0 = self.yaw
        for i in range(1, n + 1):
            for _ in (0, 1):
                f = self.next
                y = y0 + d * i / n
                self._step(f, self.c + aside(y) * (f * 2 - 1) * .11, y + (f * 2 - 1) * -7, .28, beat)
        self.yaw = y0 + d
        return self

    def stand(self, seconds, *doing):
        """doing: (from, to, what, how much) in seconds from now; what: warm, nod, bow, reach; or 'look' with a place (x, y, z)."""
        t = self.t
        self.stands.append((t, t + seconds))
        for a, b, what, much in doing:
            (self.looks if what == 'look' else self.moves).append((t + a, t + b, what, much))
        self.t += seconds
        self.keys.append((self.t, *self.c, self.yaw)); self.phase.append((self.t, self.phase[-1][1]))
        return self

    def look(self, a, b, at):
        self.looks.append((self.t + a, self.t + b, 'look', at)); return self

    def solve(self, frames):
        t = np.arange(frames) / FPS
        T = len(t)
        key = np.array(self.keys); key = key[np.r_[True, np.diff(key[:, 0]) > 1e-6]]
        t0 = np.clip(t, key[0, 0], key[-1, 0])
        root = PchipInterpolator(key[:, 0], key[:, 1:])(t0)
        root = gaussian_filter1d(root, .10 * FPS, axis=0, mode='nearest')
        yaw = root[:, 2]
        # how much of a stride he is in: 1 walking, 0 standing
        w = np.zeros(T)
        for f, land, at, y, big, beat in self.steps:
            w = np.maximum(w, big * (t > land - beat) * (t < land + beat * .25))
        W = gaussian_filter1d(w, .20 * FPS, mode='nearest')
        ph = np.array(self.phase); ph = ph[np.r_[True, np.diff(ph[:, 0]) > 1e-6]]
        phi = np.interp(t, ph[:, 0], ph[:, 1])
        idle = 1 - np.clip(W, 0, 1)
        rng = np.random.default_rng(40 + self.k)
        drift = lambda f, seed: sum(np.sin(t * math.tau * f * q + rng.uniform(0, 6.3)) * a for q, a in ((1, .6), (1.7, .3), (2.9, .15)))
        breath = np.sin(t * math.tau * .23 + self.k * 2.1)
        does = {k: np.zeros(T) for k in ('warm', 'nod', 'bow')}
        for a, b, what, much in self.moves:
            r = {'nod': .35, 'bow': .7}.get(what, 1.0)
            does[what] = np.maximum(does[what], much * ease((t - a) / r) * ease((b - t) / r))

        # ---- feet
        ankle0 = {f: AT['foot_' + s] for f, s in ((0, 'L'), (1, 'R'))}
        feet = {}
        for f in (0, 1):
            mine = [s for s in self.steps if s[0] == f]
            lands = [(-1e3, self.home[f][0], self.home[f][1], 0, BEAT)] + [(s[1], s[2], s[3], s[4], s[5]) for s in mine]
            pos, pit, fy, toe = np.zeros((T, 3)), np.zeros(T), np.zeros(T), np.zeros(T)

            def planted(p, y, pitch):
                """Where the ankle is when the foot stands here and tips about its heel (toes up) or its ball (heel up)."""
                piv = np.where(pitch > 0, -.075, .15)
                R = rot(pitch, 0, 0)
                v = np.stack([np.zeros_like(piv), -piv, np.full_like(piv, ankle0[f][2])], -1)
                q = np.einsum('tij,tj->ti', R, v) + np.stack([np.zeros_like(piv), piv, np.zeros_like(piv)], -1)
                o = np.einsum('tij,tj->ti', rot(0, 0, np.broadcast_to(y, piv.shape)), q)
                return o + np.array([p[0], p[1], 0])
            tip = lambda ph_, big: curve('pitch', ph_) * np.where(curve('pitch', ph_) > 0, .52, .74) * min(1, big * 1.1)
            for i, (land, p, y, big, beat) in enumerate(lands):
                nxt = lands[i + 1] if i + 1 < len(lands) else None
                lift = nxt[0] - (1 - LIFT) * 2 * nxt[4] if nxt else 1e9
                m = (t >= land) & (t < lift)
                a = np.minimum(.3, (t[m] - land) / (2 * beat))
                pa = tip(a, big) * (1 - ease((a - .22) / .08))
                if nxt:
                    b = np.maximum(.3, LIFT - (lift - t[m]) / (2 * nxt[4])); pa = np.where(b > .3, tip(b, nxt[3]) * ease((b - .3) / .08), pa)
                pos[m], pit[m], fy[m], toe[m] = planted(p, y, pa), pa, y, np.maximum(0, -pa)
                if nxt:
                    m = (t >= lift) & (t < nxt[0]); u = (t[m] - lift) / (nxt[0] - lift)
                    q = LIFT + (1 - LIFT) * u
                    go = lambda x: curve('fwd', np.minimum(x, .9999)) + G['stride'][0] * x
                    e = np.clip((go(q) - go(LIFT)) / (go(.9999) - go(LIFT)), 0, 1)
                    P0, P1 = planted(p, y, np.array([tip(LIFT, nxt[3])]))[0], planted(nxt[1], nxt[2], np.array([tip(.9999, nxt[3])]))[0]
                    pa = tip(np.minimum(q, .9999), nxt[3])
                    pos[m] = P0 + (P1 - P0) * e[:, None]
                    pos[m, 2] += np.sin(math.pi * u) ** 1.3 * (.035 + .02 * (1 - nxt[3]))
                    out = np.sin(math.pi * u) * .012 * (f * 2 - 1)
                    pos[m, :2] += aside(y + (nxt[2] - y) * ease(u)) * out[:, None]
                    pit[m], fy[m], toe[m] = pa, y + (nxt[2] - y) * ease(u), np.maximum(0, -tip(LIFT, nxt[3])) * (1 - ease(u * 2.5))
            feet[f] = (pos, pit, fy, toe)

        # ---- hips
        sway = curve('sway', phi) * W * 1.05 + drift(.055, 1) * .022 * idle
        R = {}
        prow = lambda k_: curve(k_, phi) * W
        lean = -4.0 * W - 1.0 + prow('lean') * .8
        R['hips'] = rot(0, 0, yaw) @ rot(lean * .4 - does['bow'] * 8, -prow('pelvisroll') * .55 - drift(.055, 1) * idle * 1.0, prow('pelvisyaw') * .8)
        hip = np.zeros((T, 3)); hip[:, :2] = root[:, :2] + aside(yaw) * sway[:, None] - ahead(yaw) * (does['bow'] * .05)[:, None]
        want = AT['hips'][2] - .014 - .012 * W + prow('bob') * .85 - .006 * does['bow']
        room = np.full(T, 9.0)
        reach = .8485
        for f, s in ((0, 'L'), (1, 'R')):
            o = np.einsum('tij,j->ti', R['hips'], AT['upleg_' + s] - AT['hips'])
            flat = np.linalg.norm((hip + o - feet[f][0])[:, :2], axis=1)
            room = np.minimum(room, feet[f][0][:, 2] + np.sqrt(np.maximum(.3, reach ** 2 - flat ** 2)) - o[:, 2])
        z = np.minimum(want, room); hip[:, 2] = np.minimum(gaussian_filter1d(minimum_filter1d(z, 3), 1.3, mode='nearest'), room + .002)

        # ---- the rest of him
        P = {'hips': hip}
        J = lambda b: P[BONES[b]['parent']] + np.einsum('tij,j->ti', R[BONES[b]['parent']], AT[b] - AT[BONES[b]['parent']])

        def put(b, r, world=False):
            P[b] = J(b); R[b] = r if world else R[BONES[b]['parent']] @ r
        dy, dr = (curve('chestyaw', phi) * .9 - curve('pelvisyaw', phi) * .8) * W, (curve('chestroll', phi) * .5 - curve('pelvisroll', phi) * .55) * W
        put('spine', rot(lean * .3 - does['bow'] * 8 + breath * .3, -dr / 2, dy / 2))
        put('chest', rot(lean * .3 - does['bow'] * 9 - does['warm'] * 3 + breath * .5 * idle, -dr / 2, dy / 2 + drift(.07, 2) * 1.6 * idle))
        chest_yaw = yaw + curve('chestyaw', phi) * .9 * W
        # looking: at a place in the room, or ahead
        ly, lp = drift(.09, 3) * 5, drift(.08, 4) * 2.0 - 2
        for a, b, _, at in self.looks:
            v = np.array(at) - np.stack([root[:, 0], root[:, 1], np.full(T, 1.65)], 1)
            ty = (np.degrees(np.arctan2(-v[:, 0], v[:, 1])) - chest_yaw + 180) % 360 - 180; tp = np.degrees(np.arctan2(v[:, 2], np.hypot(v[:, 0], v[:, 1])))
            m = ease((t - a) / .8) * ease((b - t) / .8)
            ly = ly * (1 - m) + np.clip(ty, -52, 52) * m; lp = lp * (1 - m) + np.clip(tp, -22, 12) * m
        lp = lp - does['nod'] * 17 - does['bow'] * 10 - lean * .5
        put('neck', rot(lp * .35, 0, ly * .35)); put('head', rot(lp * .65, -ly * .04, ly * .65 - dy * .5))
        swing = {0: phi, 1: phi + .5}
        for f, s in ((0, 'L'), (1, 'R')):
            sg = 1 if f == 0 else -1      # turning about Y, + swings the left arm out
            hold = knights.HOLD[self.k]; ua, la = np.array(hold['uparm_' + s], float), np.array(hold['lowarm_' + s], float)
            if self.k == 0 and s == 'R':
                sh, el, out, tw = ua[0] + curve('arm', swing[f]) * .10 * W, la[0] + 0 * t, ua[1] - 1.5 + 0 * t, 0 * t
            else:
                sh = ua[0] * (1 - W) + (curve('arm', swing[f]) * .80 + 5) * W + drift(.06, 7 + f) * 1.5 * idle
                el = la[0] * (1 - W) + (curve('elbow', swing[f]) * .75 + 2) * W + drift(.07, 9 + f) * 2 * idle
                out = np.full(T, sg * 6.0); tw = np.zeros(T)
                warm = does['warm']
                sh = sh + warm * (34 - sh + drift(.10, 5) * 3); el = el + warm * (58 - el + drift(.12, 6) * 4); out = out + warm * (sg * -3 - out); tw = warm * -sg * 62
            put('uparm_' + s, rot(sh, out, 0)); put('pauldron_' + s, rot(sh * .5, out * .5, 0))
            put('lowarm_' + s, rot(el, 0, 0)); put('hand_' + s, rot(does['warm'] * (0 if self.k == 0 and s == 'R' else 14), 0, tw))
            # legs reach for the feet
            pos, pit, fy, toe = feet[f]
            H = J('upleg_' + s); v = pos - H; L = np.linalg.norm(v, axis=1)
            d1, d2 = AT['lowleg_' + s] - AT['upleg_' + s], AT['foot_' + s] - AT['lowleg_' + s]; l1, l2 = np.linalg.norm(d1), np.linalg.norm(d2)
            Lc = np.minimum(L, l1 + l2 - 1e-4); v = v / L[:, None]
            fw = np.r_['1', ahead(yaw * .5 + fy * .5), np.zeros((T, 1))]
            x = unit(np.cross(fw, -v)); n = unit(np.cross(-v, x))      # n: forward, square to the line from hip to ankle
            ca = np.clip((l1 ** 2 + Lc ** 2 - l2 ** 2) / (2 * l1 * Lc), -1, 1); sa = np.sqrt(1 - ca ** 2)
            knee = H + l1 * (v * ca[:, None] + n * sa[:, None])
            for b, a_, b_, d in (('upleg_', H, knee, d1), ('lowleg_', knee, H + v * Lc[:, None], d2)):
                zt = unit(a_ - b_); xt = unit(x - zt * (x * zt).sum(1, keepdims=True)); yt = np.cross(zt, xt)
                z0 = -d / np.linalg.norm(d); x0 = unit(np.array([1, 0, 0]) - z0 * z0[0]); y0 = np.cross(z0, x0)
                put(b + s, np.stack([xt, yt, zt], -1) @ np.stack([x0, y0, z0], -1).T, True)
            put('foot_' + s, rot(0, 0, fy) @ rot(pit, 0, 0), True); put('toe_' + s, rot(np.minimum(toe, 38), 0, 0))
            th = R['hips'].transpose(0, 2, 1) @ R['upleg_' + s]
            put('tasset_' + s, rot(np.maximum(0, np.degrees(np.arctan2(th[:, 2, 1], th[:, 1, 1]))) * .97, 0, 0))
        put('plume', rot(-6 + 5 * W * np.sin(phi * 2 * math.tau + 1.2) + drift(.3, 11) * 1.2, 2 * W * np.sin(phi * math.tau), 0))
        put('scabbard', rot(4 * W * np.sin(phi * math.tau + .6) + 3 * W, -2 * W + 1.5 * W * np.sin(phi * 2 * math.tau), 0))
        P['prop'] = J('prop')
        if self.k == 0:                   # the halberd: its foot on the floor when he stands, a hand above it when he walks
            up = .10 * ease(W * 1.4)
            for _ in range(6):
                gap = P['prop'][:, 2] - knights.BUTT - up
                for b, amount in (('lowarm_R', gap),):
                    q = R['uparm_R'].transpose(0, 2, 1) @ R[b]; el = np.degrees(np.arctan2(q[:, 2, 1], q[:, 1, 1])) - np.degrees(amount / .30)
                    put('lowarm_R', rot(el, 0, 0)); put('hand_R', np.eye(3)[None]); P['prop'] = J('prop')
            R['prop'] = rot(0, 0, yaw) @ rot(-2.5 * W + 1.2 * W * np.sin(phi * 2 * math.tau), 1.5 * W + .8 * W * np.sin(phi * math.tau), 0)
        else:
            R['prop'] = R['hand_R']
        self.P, self.R, self.W = P, R, W
        steps = [(s[1] - (.02 if s[4] < 1 else 0), s[2], 1.0 if s[4] == 1 else .55) for s in self.steps]
        if self.k == 0:
            steps += [(a + .22, P['prop'][min(T - 1, int(a * FPS))][:2], 9) for a, _ in self.stands]
        return dict(at=hip, turn=quats(np.stack([R[b] for b in BONES], 1)), steps=sorted(steps, key=lambda s: s[0]))


def quats(R):
    """Turns as x, y, z, w in the headset's axes (y up), without sudden changes of sign."""
    m = R; t = np.stack([m[..., 0, 0] - m[..., 1, 1] - m[..., 2, 2], m[..., 1, 1] - m[..., 0, 0] - m[..., 2, 2], m[..., 2, 2] - m[..., 0, 0] - m[..., 1, 1], np.trace(m, axis1=-2, axis2=-1)], -1)
    s = np.stack([m[..., 2, 1] - m[..., 1, 2], m[..., 0, 2] - m[..., 2, 0], m[..., 1, 0] - m[..., 0, 1]], -1); a = np.stack([m[..., 1, 0] + m[..., 0, 1], m[..., 2, 0] + m[..., 0, 2], m[..., 2, 1] + m[..., 1, 2]], -1)
    all4 = np.stack([np.stack([1 + t[..., 0], a[..., 0], a[..., 1], s[..., 0]], -1), np.stack([a[..., 0], 1 + t[..., 1], a[..., 2], s[..., 1]], -1), np.stack([a[..., 1], a[..., 2], 1 + t[..., 2], s[..., 2]], -1), np.stack([s[..., 0], s[..., 1], s[..., 2], 1 + t[..., 3]], -1)], -2)
    q = unit(np.take_along_axis(all4, t.argmax(-1)[..., None, None], -2)[..., 0, :])
    flip = np.where((q[1:] * q[:-1]).sum(-1) < 0, -1, 1); q[1:] *= np.cumprod(flip, 0)[..., None]
    return np.stack([q[..., 0], q[..., 2], -q[..., 1], q[..., 3]], -1)


FIRE, READER = (0, 5.7, .75), (.6, 1.8, 1.2)
BACK_IN = [(-4.7, -8.55), (-3.75, -8.1), (-3.68, -6.6)]
FRONT_OUT = [(-3.68, 6.2), (-3.75, 7.7), (-4.7, 8.15), (-7.1, 8.15)]


def acts():
    """Two little scenes. The first comes from the passage by the great doors, warms itself, and leaves beside the hearth; the second goes the other way."""
    a = Man(0, (-7.1, -8.55), -90, .3)
    a.look(9, 12, READER)
    a.walk(*BACK_IN, (-3.62, 1.6), (-3.1, 3.4), (-1.6, 3.95), (.05, 4.28)).turn(2)
    a.look(-2.5, 6, FIRE)
    a.stand(15.5, (6.2, 10.2, 'look', READER), (7.4, 8.5, 'nod', 1), (10.6, 13.4, 'look', (-1.12, 4.3, 1.6)), (11.4, 12.2, 'nod', .7))
    a.turn(92).walk((-1.6, 3.95), (-3.0, 4.3), *FRONT_OUT)
    b = Man(1, (-7.1, -8.55), -90, 2.6)
    b.look(12, 14.5, (1.4, -2.4, 1.0))
    b.walk(*BACK_IN, (-3.70, 1.6), (-3.2, 3.3), (-2.2, 4.05), (-1.12, 4.30), beat=.68).turn(-10)
    b.look(-2, 5.5, FIRE)
    b.stand(12.2, (.7, 9.6, 'warm', 1), (5.6, 8.6, 'look', (.05, 4.2, 1.65)), (9.2, 11.8, 'look', READER))
    b.turn(88).walk((-1.9, 4.1), (-3.1, 4.4), *FRONT_OUT, beat=.68)
    one = [a, b]
    c = Man(1, (-7.1, 8.15), -90, .3)
    IN = [(-4.7, 8.15), (-3.75, 7.7), (-3.68, 6.2)]; OUT = [(-3.68, -6.6), (-3.75, -8.1), (-4.7, -8.55), (-7.1, -8.55)]
    c.look(5.5, 8.5, FIRE)
    c.walk(*IN, (-3.6, 2.0), (-3.55, -4.4), beat=.68).turn(-60)
    c.stand(5.6, (.3, 2.9, 'look', (-3.5, -.3, 1.6)), (3.1, 5.4, 'look', (3.5, -5.8, 1.6)))
    c.turn(180).walk(*OUT, beat=.68)
    d = Man(0, (-7.1, 8.15), -90, 3.0)
    d.look(7, 9, FIRE)
    d.walk(*IN, (-3.7, 2.2), (-3.5, .9)).turn(-88)
    d.stand(9.4, (.2, 5.8, 'look', READER), (6.2, 8.8, 'look', (2.4, 5.0, 1.8)), (1.8, 4.0, 'bow', 1))
    d.turn(180).walk((-3.65, -2.5), *OUT)
    two = [d, c]
    out = []
    for men in (one, two):
        n = int((max(m.t for m in men) + .6) * FPS)
        solved = [m.solve(n) for m in men]
        gap = np.linalg.norm(solved[0]['at'][:, :2] - solved[1]['at'][:, :2], axis=1)[int(4 * FPS):-int(4 * FPS)]
        out.append(dict(frames=n, men=solved, made=men, gap=float(gap.min())))
    return out


def check():
    for i, act in enumerate(acts()):
        print('act', i + 1, 'seconds', act['frames'] / FPS, 'closest', round(act['gap'], 2))
        for m in act['made']:
            slip = 0
            for f, s in ((0, 'L'), (1, 'R')):
                v = np.linalg.norm(np.diff(m.P['toe_' + s][:, :2], axis=0), axis=1) * FPS
                mine = [q for q in m.steps if q[0] == f]; tt = np.arange(1, len(v) + 1) / FPS
                down = np.zeros(len(v), bool)
                for q, n in zip(mine, mine[1:]):
                    down |= (tt > q[1] + .2) & (tt < n[1] - (1 - LIFT) * 2 * n[5] - .02)
                slip = max(slip, float(v[down].max()))
            miss = max(float(np.linalg.norm(m.P['lowleg_' + s] + np.einsum('tij,j->ti', m.R['lowleg_' + s], AT['foot_' + s] - AT['lowleg_' + s]) - m.P['foot_' + s], axis=1).max()) for s in 'LR')
            jerk = float(np.abs(np.diff(m.P['head'], 2, axis=0)).max() * FPS ** 2)
            print(' man', m.k, 'ends', round(m.t, 1), 'foot slip m/s', round(slip, 3), 'ankle miss', round(miss, 4), 'head accel', round(jerk, 1), 'stands', [tuple(round(x, 1) for x in q) for q in m.stands])


def look(out, act, k, times):
    import subprocess
    import place  # noqa: F401
    import m3
    import bpy
    a = acts()[act]; m = next(q for q in a['made'] if q.k == k)
    m3.start()
    objs = knights.build_knight(k)
    m3.finish = lambda: None
    base = {o.name: np.array([v.co for v in o.data.vertices]) for o in objs}
    files = []
    for j, tm in enumerate(times):
        i = min(a['frames'] - 1, int(tm * FPS)); c = np.r_[m.P['hips'][i, :2], 0]
        turn = rot(0, 0, -math.degrees(math.atan2(-m.R['hips'][i][0, 1], m.R['hips'][i][1, 1])))
        M = {b: (turn @ m.R[b][i], turn @ (m.P[b][i] - c)) for b in BONES}
        for o in objs:
            v = base[o.name]; q = np.zeros_like(v)
            if o.get('bone'):
                r, p = M[o['bone']]; q = (v - AT[o['bone']]) @ r.T + p
            else:
                names = [g.name for g in o.vertex_groups]
                for n, x in enumerate(o.data.vertices):
                    for g in x.groups:
                        r, p = M[names[g.group]]; q[n] += g.weight * (r @ (v[n] - AT[names[g.group]]) + p)
            o.data.vertices.foreach_set('co', q.astype('f4').ravel()); o.data.update()
        if j == 0:
            m3.LIGHTS.append(dict(p=[-2, 3, 2.4], w=260, c=[1, .8, .6], r=.4, group='candle')); m3.LIGHTS.append(dict(p=[3, 1, 2.6], w=160, c=[.7, .8, 1], r=.4, group='candle'))
        f = f'{out}.{j}.jpg'; files.append(f)
        if j == 1:
            m3.LIGHTS.clear()
        m3.look(f, (2.9, 2.3, 1.35), (0, 0, 1.0), 40, samples=10, exposure=1, fill=.6, size=(420, 560))
    subprocess.run(['montage', *files, '-tile', f'{min(6, len(files))}x', '-geometry', '+2+2', out])


if __name__ == '__main__':
    import sys
    check()
    if len(sys.argv) > 1:
        look(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), [float(x) for x in sys.argv[4].split(',')])
