"""Step 5: clean up the light, and write the files that the headset downloads. Run: python pack.py WORKDIR OUTDIR"""
import gzip
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt, gaussian_filter
import pyoidn

W, OUT = sys.argv[1].rstrip('/') + '/', sys.argv[2].rstrip('/') + '/'
os.makedirs(OUT, exist_ok=True)
D, J, LAY = np.load(W + 'mesh.npz'), json.load(open(W + 'raw.json')), json.load(open(W + 'layers.json'))
P, N, uv0, uv1, MAT, OBJ, K = (D[k] for k in ('P', 'N', 'uv0', 'uv1', 'MAT', 'OBJ', 'kind'))
names, info = J['names'], J['objs']
load = lambda n, l, d=None: np.load(f'{W}b_{n}_{l}_{d}.npy').astype('f4')
lum = lambda a: a @ np.array([.3, .5, .2], 'f4')
enc = lambda a, top: (np.clip(a / top, 0, 1) ** (1 / 3) * 255 + .5).astype('u1')
js = lambda a: np.stack([a[..., 0], a[..., 2], -a[..., 1]], -1)
SHARES = lambda E: (lambda l: l / (l.sum(-1, keepdims=True) + 1e-7))(np.stack([lum(e) for e in E], -1))

# ---- per corner light
V = {}
for n, k in (('vert', 1), ('glass', 2)):
    inv = np.load(W + f'inv_{n}.npy')
    r = {}
    for l in ('fire', 'candle', 'sky', 'sun', 'ao'):
        E = [load(n, l, d) for d in (0, 1, 2)] if l in ('candle', 'sky') and n == 'vert' else [load(n, l)]
        r[l] = (sum(E) / len(E))[inv].reshape(-1, 3, 3)
        if l in ('candle', 'sky'):
            r[l + '_d'] = (SHARES(E) if len(E) == 3 else np.full((len(E[0]), 3), 1 / 3, 'f4'))[inv].reshape(-1, 3, 3)
    if J.get('windows') and len(inv):  # no sun above the heads of the windows: what is there leaked in behind the stones
        q_ = P[K == k]; r['sun'][(q_[..., 2] > max(p[2] for w in J['windows'] for l in w for p in l) - .3) & (q_[..., 0] < J['box']['hi'][0])] = 0
    V[k] = r

# ---- painted light
RES = load('map', 'fire').shape[0]
mk = Image.new('L', (RES * 2, RES * 2)); dr = ImageDraw.Draw(mk)
for t in uv1[K == 0] * RES * 2:
    dr.polygon([tuple(x) for x in t], fill=255)
mask = np.asarray(mk.resize((RES, RES), Image.BOX)) > 120
near = distance_transform_edt(~mask, return_distances=False, return_indices=True)
fill = lambda a: a[near[0], near[1]]


def clean(a):
    return fill(np.maximum(pyoidn.denoise(np.ascontiguousarray(fill(a)), hdr=True, filter_type='RTLightmap'), 0))


M = {l: [clean(load('map', l, d)) for d in ((0, 1, 2) if l in ('candle', 'sky') else (None,))] for l in ('fire', 'candle', 'sky', 'sun', 'ao')}
top = {}
for l in ('fire', 'candle', 'sky'):
    c = sum(M[l]) / len(M[l])
    a = np.concatenate([c[mask].max(1), V[1][l].reshape(-1, 3).max(1)])
    top[l] = float(np.clip(np.percentile(a, 99.8), .2, 12))
    print(l, 'median', float(np.median(a)), 'p95', float(np.percentile(a, 95)), 'top', top[l])
    Image.fromarray(enc(c, top[l])[::-1]).save(OUT + f'lm_{l}.webp', quality=93, method=4)
small = lambda a: a.reshape(1024, RES // 1024, 1024, RES // 1024, -1).mean((1, 3)) if RES > 1024 else a
for l, third in (('candle', M['ao'][0][..., 0]), ('sky', None)):
    s = np.sqrt(np.clip(small(SHARES(M[l])), 0, 1))
    b = np.clip(small(third[..., None])[..., 0], 0, 1) if third is not None else np.clip(small(M['sun'][0][..., :1])[..., 0] / 4, 0, 1) ** (1 / 3)
    Image.fromarray((np.dstack([s[..., 0], s[..., 1], b]) * 255 + .5).astype('u1')[::-1]).save(OUT + f'ld_{l}.webp', lossless=True, method=4)

# ---- surfaces
q = [J['mats'][m] for m in names]
use = [LAY['used'].get(m, dict(layer=0, gain=1)) for m in names]
emits = sorted({m['emit'] for m in q if m['emit']})
CODE = {'shell_logs': 3, 'charlog': 3, 'ember': 3, 'floor': 4, 'bar_mirror': 6}
code = np.array([CODE.get(m, 7 if m.startswith('crystal_') else 8 if m == 'regolith' else 1 if d['wax'] else 2 if d['emit'] else 0) for m, d in zip(names, q)])
tint = np.array([[t * d['value'] * u['gain'] for t in d['tint']] for d, u in zip(q, use)])
over = tint.max(1) > 2
if over.any():
    print('too bright, clipped:', [names[i] for i in np.where(over)[0]])
hasr = np.array([bool(d['r'] or d['arm']) for d in q])
rough = np.array([d['rough'] for d in q]) - np.where(hasr, 0, 128 / 255) - np.array([d['coat'] for d in q]) * .3
ta = np.where(code == 2, [emits.index(d['emit']) if d['emit'] else 0 for d in q], np.clip(np.round((rough / 2 + .5) * 255), 0, 255))
rnd = np.array([o['rand'] for o in info]); vary = np.array([d['vary'] for d in q])
kt = tint[MAT] * (1 + vary[MAT] * (2 * rnd[OBJ] - 1))[:, None]
T4 = np.c_[np.round(np.sqrt(np.clip(kt / 2, 0, 1)) * 255), ta[MAT]].astype('u1')
M4 = np.c_[np.array([u['layer'] for u in use])[MAT], np.array([d['metal'] for d in q])[MAT] * 255, np.clip(np.array([d['sheen'] for d in q])[MAT], 0, 1) * 255, code[MAT]].astype('u1')

c = P.mean(1)
own = np.array([o['name'].startswith('shell') and not o['name'].startswith(('shell_curtain', 'shell_pelmet', 'shell_fringe', 'shell_tieback', 'shell_log', 'shell_coals')) for o in info])[OBJ]
mid = np.zeros((len(info), 3)); cnt = np.bincount(OBJ, minlength=len(info))[:, None] + 1e-9
for k in range(3):
    mid[:, k] = np.bincount(OBJ, c[:, k], len(info))
mid = (mid / cnt)[OBJ]
BX = J.get('box') or dict(lo=[-4.7, -5.4, 0], hi=[4.7, 5.6, 5])
(X0, Y0), (X1, Y1) = J.get('cells') or (BX['lo'][:2], BX['hi'][:2])
cell = lambda p, nx, ny: np.clip(((p[:, 0] - X0) / (X1 - X0) * nx).astype(int), 0, nx - 1) * ny + np.clip(((p[:, 1] - Y0) / (Y1 - Y0) * ny).astype(int), 0, ny - 1)
grp = np.where(own, 100 + cell(c, 2, 2), cell(mid, 2, 4))
blob, chunks, verts = bytearray(), [], 0


def add(a):
    o = len(blob); blob.extend(a.tobytes()); blob.extend(b'\0' * (-len(blob) % 4))
    return o


isp = np.array([o['name'] == 'probe' for o in info])[OBJ]
for k, kind in enumerate(('map', 'vert', 'glass')):
    row = np.full(len(P), -1); row[K == k] = np.arange((K == k).sum())
    g_ = np.where(own, 100, cell(mid, 2, 2)) if kind == 'map' else cell(mid, 1, 2) if kind == 'glass' else grp
    for g in np.unique(g_[(K == k) & ~isp]):
        t = np.where((K == k) & (g_ == g) & ~isp)[0]
        rep = lambda a: np.repeat(a[t], 3, 0)
        cols = dict(pos=js(P[t].reshape(-1, 3)).astype('f4'), nor=np.c_[np.round(js(N[t].reshape(-1, 3)) * 127), np.zeros(3 * len(t))].astype('i1'),
                    uv=np.stack([uv0[t][..., 0], 1 - uv0[t][..., 1]], -1).reshape(-1, 2).astype('f4'), tint=rep(T4), mat=rep(M4))
        if kind == 'map':
            cols['lm'] = np.round(np.stack([uv1[t][..., 0], 1 - uv1[t][..., 1]], -1).reshape(-1, 2) * 65535).astype('u2')
        else:
            r = {a: b[row[t]].reshape(-1, 3) for a, b in V[k].items()}
            sun = enc(r['sun'][:, :1], 4)
            cols['l0'] = np.c_[enc(r['fire'], top['fire']), np.clip(r['ao'][:, :1], 0, 1) * 255].astype('u1')
            cols['l1'] = np.c_[enc(r['candle'], top['candle']), np.full(3 * len(t), 255)].astype('u1')
            cols['l2'] = np.c_[enc(r['sky'], top['sky']), sun].astype('u1')
            cols['dir'] = np.round(np.sqrt(np.c_[r['candle_d'][:, :2], r['sky_d'][:, :2]]) * 255).astype('u1')
        raw = np.concatenate([np.ascontiguousarray(a).view('u1').reshape(len(a), -1) for a in cols.values()], 1)
        _, first, inv = np.unique(np.ascontiguousarray(raw).view(f'V{raw.shape[1]}').ravel(), return_index=True, return_inverse=True)
        order = np.argsort(first); rank = np.empty_like(order); rank[order] = np.arange(len(order)); first = first[order]
        idx = rank[inv.ravel()].astype('u4'); verts += len(first)
        chunks.append(dict(kind=kind, group='shell' if g >= 100 else f'part{g}', count=len(idx), verts=len(first), index=add(idx), attrs={a: add(b[first]) for a, b in cols.items()}))
v = lambda p: [round(float(x), 5) for x in (p[0], p[2], -p[1])]
extra = {}
if isp.any():  # little cubes that were lit along the way that people walk: six directions of light at each
    t = np.where(isp)[0]
    row = np.full(len(P), -1); row[K == 1] = np.arange((K == 1).sum())
    ids = OBJ[t]; pr = []
    for i in np.unique(ids):
        q_ = t[ids == i]; n_ = js(N[q_].mean(1)); a = np.abs(n_).argmax(1); d_ = a * 2 + (np.take_along_axis(n_, a[:, None], 1)[:, 0] < 0)
        pr.append(dict(p=v(P[q_].reshape(-1, 3).mean(0)), **{l: [[round(float(x), 4) for x in V[1][l][row[q_[d_ == j]]].reshape(-1, 3).mean(0)] for j in range(6)] for l in ('fire', 'candle', 'sky')}))
    extra['probes'] = pr
if J.get('box'):
    a_, b_ = v(BX['lo']), v(BX['hi'])
    extra['box'] = dict(lo=[min(x) for x in zip(a_, b_)], hi=[max(x) for x in zip(a_, b_)], glass=BX['glass'])
json.dump(dict(**extra, layers=LAY['count'], top=top, chunks=chunks, emit=emits, lights=[dict(p=v(l['p']), w=l['w'], group=l['group']) for l in J['lights']], flames=[dict(p=v(f['p']), s=f['s'], **({'t': 1} if f.get('torch') else {})) for f in J['flames']],
               fire=dict(p=v(J['fire']['p']), w=J['fire']['w'], h=J['fire']['h']), panes=[[v(p) for p in q_] for q_ in J['panes']], sun=v(J['sun'])), open(OUT + 'scene.json', 'w'))
open(OUT + 'geo.pack', 'wb').write(gzip.compress(bytes(blob), 6))
print('chunks', len(chunks), 'corners', verts, 'triangles', sum(c['count'] for c in chunks) // 3, 'MB raw', round(len(blob) / 1e6, 1))
os.system(f'ls -la {OUT}')
