"""The two knights, boiled down for the headset: one mesh each with its bones, how much sky each corner sees, and everything they do (march.py)."""
import gzip
import json
import math
import os
import sys

import numpy as np

import place  # noqa: F401
import m3
import knights
import march

SKIN = list(knights.BONES)


def arrays(k):
    """One knight at rest: corners with place, normal, picture coordinates, material and up to two bones."""
    P, N, U, M, B, X = [], [], [], [], [], []
    for o in knights.build_knight(k):
        me = o.data; me.calc_loop_triangles(); T = len(me.loop_triangles)
        get = lambda c, key, n, t: (lambda a: (c.foreach_get(key, a), a)[1])(np.empty(len(c) * n, t))
        vi, li = get(me.loop_triangles, 'vertices', 3, 'i4'), get(me.loop_triangles, 'loops', 3, 'i4')
        P.append(get(me.vertices, 'co', 3, 'f4').reshape(-1, 3)[vi]); N.append(get(me.corner_normals, 'vector', 3, 'f4').reshape(-1, 3)[li]); U.append(get(me.uv_layers['uv'].data, 'uv', 2, 'f4').reshape(-1, 2)[li])
        names = [m.name for m in me.materials]; mi = get(me.loop_triangles, 'material_index', 1, 'i4')
        M.append(np.repeat(np.array([names[i] for i in mi], object), 3))
        b = np.zeros((len(me.vertices), 2), int); w = np.zeros(len(me.vertices)); w[:] = 1
        if o.get('bone'):
            b[:] = SKIN.index(o['bone'])
        else:
            g = [SKIN.index(q.name) for q in o.vertex_groups]
            for i, v in enumerate(me.vertices):
                q = sorted(((e.weight, g[e.group]) for e in v.groups), reverse=True)[:2]
                b[i] = q[0][1], q[-1][1]; w[i] = q[0][0] / sum(e[0] for e in q) if len(q) > 1 else 1
        B.append(b[vi]); X.append(w[vi])
    return [np.concatenate(a) for a in (P, N, U, M, B, X)]


def open_sky(P, N, n=48):
    """How much of the room each corner sees past his own body."""
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    key, inv = np.unique(np.round(np.c_[P * 2000, N * 8]).astype(int), axis=0, return_inverse=True); inv = inv.ravel()
    first = np.zeros(len(key), int); first[inv] = np.arange(len(P))
    tree = BVHTree.FromPolygons([tuple(p) for p in P], [(i, i + 1, i + 2) for i in range(0, len(P), 3)])
    i = np.arange(n) + .5; ph = i * math.pi * (3 - 5 ** .5); z = np.sqrt(1 - i / n); r = np.sqrt(i / n)
    out = np.zeros(len(key))
    for j, f in enumerate(first):
        nn = N[f] / (np.linalg.norm(N[f]) + 1e-9); t = np.cross(nn, [0, 0, 1.] if abs(nn[2]) < .9 else [1., 0, 0]); t /= np.linalg.norm(t); b = np.cross(nn, t)
        d = (r * np.cos(ph))[:, None] * t + (r * np.sin(ph))[:, None] * b + z[:, None] * nn; o = Vector(P[f] + nn * .004)
        out[j] = np.mean([tree.ray_cast(o, Vector(q), .7)[0] is None for q in d])
    return out[inv]


def extract(work):
    work = work.rstrip('/') + '/'
    m3.start(); out = {}
    for k in (0, 1):
        P, N, U, M, B, X = arrays(k)
        cache = f'{work}knight_ao{k}.npz'
        ao = np.load(cache)['ao'] if os.path.exists(cache) and len(np.load(cache)['ao']) == len(P) else open_sky(P, N)
        np.savez(cache, ao=ao)
        out |= {f'P{k}': P, f'N{k}': N, f'U{k}': U, f'M{k}': M.astype(str), f'B{k}': B, f'X{k}': X, f'ao{k}': ao}
        print('knight', k, 'triangles', len(P) // 3, 'openness', round(float(ao.mean()), 2))
    np.savez(work + 'knights.npz', **out)
    J = json.load(open(work + 'raw.json'))
    use = sorted(set(out['M0']) | set(out['M1']))
    J['extra'] = use
    J['mats'] |= {m: {a: b for a, b in m3.MATS[m].items() if a != 'own'} for m in use}
    json.dump(J, open(work + 'raw.json', 'w'))
    print('knight materials', use)


def pack(work, out):
    work, out = work.rstrip('/') + '/', out.rstrip('/') + '/'
    D, J, LAY = np.load(work + 'knights.npz'), json.load(open(work + 'raw.json')), json.load(open(work + 'layers.json'))
    blob, meta = bytearray(), dict(bones=[dict(name=b, parent=SKIN.index(d['parent']) if d['parent'] else -1, at=[round(d['at'][0], 5), round(d['at'][2], 5), round(-d['at'][1], 5)]) for b, d in knights.BONES.items()], men=[])

    def add(a):
        o = len(blob); blob.extend(np.ascontiguousarray(a).tobytes()); blob.extend(b'\0' * (-len(blob) % 4))
        return o
    js = lambda a: np.stack([a[..., 0], a[..., 2], -a[..., 1]], -1)
    for k in (0, 1):
        P, N, U, M, B, X, ao = (D[f'{c}{k}'] for c in ('P', 'N', 'U', 'M', 'B', 'X', 'ao'))
        names, mi = np.unique(M, return_inverse=True); q = [J['mats'][n] for n in names]; u = [LAY['used'][n] for n in names]
        tint = np.array([[t * d['value'] * w['gain'] for t in d['tint']] for d, w in zip(q, u)])
        rough = np.array([d['rough'] - (0 if d['r'] or d['arm'] else 128 / 255) - d['coat'] * .3 for d in q])
        T4 = np.c_[np.round(np.sqrt(np.clip(tint / 2, 0, 1)) * 255), np.clip(np.round((rough / 2 + .5) * 255), 0, 255)].astype('u1')[mi]
        M4 = np.c_[[w['layer'] for w in u], [d['metal'] * 255 for d in q], [min(1, d['sheen']) * 255 for d in q], np.zeros(len(q))].astype('u1')[mi]
        cols = dict(pos=js(P).astype('f4'), nor=np.c_[np.round(js(N) * 127), np.round(ao * 127)].astype('i1'), uv=np.stack([U[:, 0], 1 - U[:, 1]], -1).astype('f4'), tint=T4, mat=M4, bone=np.c_[B, np.round(X * 255), np.zeros(len(P))].astype('u1'))
        raw = np.concatenate([np.ascontiguousarray(a).view('u1').reshape(len(a), -1) for a in cols.values()], 1)
        _, first, inv = np.unique(np.ascontiguousarray(raw).view(f'V{raw.shape[1]}').ravel(), return_index=True, return_inverse=True)
        order = np.argsort(first); rank = np.empty_like(order); rank[order] = np.arange(len(order)); first = first[order]
        meta['men'].append(dict(verts=len(first), count=len(P), index=add(rank[inv.ravel()].astype('u4')), attrs={a: add(b[first]) for a, b in cols.items()}))
    meta['acts'] = []
    for act in march.acts():
        men = []
        for m in act['men']:
            men.append(dict(at=add(np.round(js(m["at"]) * 3000).astype('i2')), turn=add(np.round(m['turn'] * 32767).astype('i2')), steps=[[round(t, 3), *[round(float(x), 2) for x in p], round(v, 2)] for t, p, v in m['steps']]))
        meta['acts'].append(dict(frames=act['frames'], fps=march.FPS, men=men))
    json.dump(meta, open(out + 'knights.json', 'w'), separators=(',', ':'))
    open(out + 'knights.pack', 'wb').write(gzip.compress(bytes(blob), 7))
    print('knights: MB', round(os.path.getsize(out + 'knights.pack') / 1e6, 2), [(a['frames'] / march.FPS) for a in meta['acts']])


if __name__ == '__main__':
    dict(extract=extract, pack=pack)[sys.argv[1]](*sys.argv[2:])
