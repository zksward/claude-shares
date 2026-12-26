"""One stride of a real person's unhurried walk (Carnegie Mellon motion capture database, free to use), boiled down to curves over a stride.
Run: python -I gait.py CMU-DATA-FOLDER OUT.npz. Phase 0 = left heel lands, 0.5 = right heel lands. x right, y forward, z up, in metres and degrees."""
import sys

import numpy as np

TAKES = ['007/07_04', '007/07_05', '008/08_04', '008/08_11']
K = 64


def load(path):
    L = open(path).read().split('\n')
    names, par, off, ch, i, cur = [], [], [], [], 0, -1
    while 'MOTION' not in L[i]:
        t = L[i].split(); i += 1
        if not t:
            continue
        if t[0] in ('ROOT', 'JOINT', 'End'):
            names.append(t[1] if t[0] != 'End' else names[cur] + '_end'); par.append(cur); cur = len(names) - 1; off.append(None); ch.append(0)
        elif t[0] == 'OFFSET':
            off[cur] = [float(x) for x in t[1:]]
        elif t[0] == 'CHANNELS':
            ch[cur] = int(t[1])
        elif t[0] == '}':
            cur = par[cur]
    n = int(L[i + 1].split()[1]); dt = float(L[i + 2].split()[-1])
    return names, par, np.array(off), ch, dt, np.array([[float(x) for x in l.split()] for l in L[i + 3:i + 3 + n]])


def turn(ax, a):
    a = np.radians(a); c, s = np.cos(a), np.sin(a)
    R = np.zeros((len(a), 3, 3)); k = 'XYZ'.index(ax); p, q = (k + 1) % 3, (k + 2) % 3
    R[:, k, k] = 1; R[:, p, p] = c; R[:, q, q] = c; R[:, q, p] = s; R[:, p, q] = -s
    return R


def world(path):
    names, par, off, ch, dt, M = load(path); R, P, k = {}, {}, 0
    for j in range(len(names)):
        r = None
        if ch[j] == 6:
            P[j] = M[:, k:k + 3]; r = M[:, k + 3:k + 6]; k += 6
        else:
            P[j] = P[par[j]] + np.einsum('tij,j->ti', R[par[j]], off[j])
            if ch[j] == 3:
                r = M[:, k:k + 3]; k += 3
        l = turn('Z', r[:, 0]) @ turn('Y', r[:, 1]) @ turn('X', r[:, 2]) if r is not None else np.eye(3)[None]
        R[j] = l if par[j] < 0 else R[par[j]] @ l
    return {n: P[j] for j, n in enumerate(names)}, dt


deg = lambda y, x: np.degrees(np.arctan2(y, x))
got = []
for take in TAKES:
    P, dt = world(sys.argv[1] + '/' + take + '.bvh')
    P = {k: v[5:] for k, v in P.items()}
    leg = sum(np.linalg.norm(P[a] - P[b], axis=1).mean() for a, b in (('LeftUpLeg', 'LeftLeg'), ('LeftLeg', 'LeftFoot')))
    f = P['Hips'][-1] - P['Hips'][0]; f[1] = 0; f /= np.linalg.norm(f); r = np.cross(f, [0, 1, 0])
    Q = {k: np.stack([v @ r, v @ f, v[:, 1]], 1) * .85 / leg for k, v in P.items()}
    hip = Q['Hips']; t = np.arange(len(hip)); go = np.polyfit(t, hip[:, 1], 1)
    lands = {s: [i for i in range(8, len(t) - 8) if (d := (Q[s + 'Foot'] - hip)[:, 1])[i] == d[i - 8:i + 9].max() and d[i] > .1] for s in ('Left', 'Right')}
    for a, b in zip(lands['Left'], lands['Left'][1:]):
        mid = [i for i in lands['Right'] if a < i < b]
        if len(mid) != 1:
            continue
        at = np.interp(np.arange(K) / K, [0, .5, 1], [a, mid[0], b])
        c = {}
        S = lambda v: np.stack([np.interp(at, t, v[:, k]) for k in range(v.shape[1])], 1)
        q = {k: S(v) for k, v in Q.items()}
        stride = (b - a) * go[0]
        for s in ('Left', 'Right'):
            c[s + 'fwd'] = q[s + 'Foot'][:, 1] - q['Hips'][:, 1]
            c[s + 'up'] = q[s + 'Foot'][:, 2] - Q[s + 'Foot'][:, 2].min()
            d = q[s + 'ToeBase'] - q[s + 'Foot']; e = Q[s + 'ToeBase'] - Q[s + 'Foot']; flat = np.median(deg(e[:, 2], e[:, 1])[Q[s + 'Foot'][:, 2] < Q[s + 'Foot'][:, 2].min() + .015])
            c[s + 'pitch'] = deg(d[:, 2], d[:, 1]) - flat
            u = q[s + 'ForeArm'] - q[s + 'Arm']; w = q[s + 'Hand'] - q[s + 'ForeArm']
            c[s + 'arm'] = deg(u[:, 1], -u[:, 2]); c[s + 'elbow'] = deg(w[:, 1], -w[:, 2]) - c[s + 'arm']
        z = q['Hips'][:, 2]; c['bob'] = z - z.mean()
        line = np.interp(at, [a, b], [Q['Hips'][a, 0], Q['Hips'][b, 0]]); x = q['Hips'][:, 0] - line; c['sway'] = x - x.mean()
        for n, l, rr in (('pelvis', 'LeftUpLeg', 'RightUpLeg'), ('chest', 'LeftArm', 'RightArm')):
            v = q[rr] - q[l]; c[n + 'yaw'] = deg(v[:, 1], v[:, 0]); c[n + 'roll'] = deg(v[:, 2], v[:, 0])
        v = q['Neck'] - q['Hips']; c['lean'] = -deg(v[:, 1], v[:, 2])
        c['stride'] = np.full(K, stride); c['time'] = np.full(K, (b - a) * dt)
        got.append(c); print(take, a, b, 'stride', round(stride, 2), 'time', round((b - a) * dt, 2))
out = {k: np.mean([g[k] for g in got], 0) for k in got[0]}
F = lambda v: np.fft.irfft(np.fft.rfft(v) * (np.arange(K // 2 + 1) < 9), K)
flip = {'bob': 1, 'sway': -1, 'pelvisyaw': -1, 'pelvisroll': -1, 'chestyaw': -1, 'chestroll': -1, 'lean': 1}
for k, s in flip.items():  # nobody's left and right are quite the same; a march is
    out[k] = F((out[k] + s * np.roll(out[k], K // 2)) / 2)
for k in ('fwd', 'up', 'pitch', 'arm', 'elbow'):
    m = F((out['Left' + k] + np.roll(out['Right' + k], K // 2)) / 2); out[k] = m; del out['Left' + k], out['Right' + k]
np.savez(sys.argv[2], **out)
for k, v in out.items():
    print(k, np.round(v[::6], 3))
