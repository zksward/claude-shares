"""Step 1: build the room and boil it down to plain arrays; lay out the painted light; write what the bake needs.
Run: python extract.py WORKDIR [part,part]"""
import json
import math
import sys

import bpy
import numpy as np
from PIL import Image
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

import m3
import room
import shell

OUT = sys.argv[1].rstrip('/') + '/'
S = 2048
room.build(*sys.argv[2:3])
if hasattr(shell, 'probes'):
    shell.probes()
objs = m3.finish()
mats = list(m3.MATS)
P, N, UV, MAT, OBJ, info = [], [], [], [], [], []
for o in objs:
    me = o.data
    me.calc_loop_triangles()
    T = len(me.loop_triangles)
    get = lambda c, k, n, t: (lambda a: (c.foreach_get(k, a), a)[1])(np.empty(len(c) * n, t))
    co = get(me.vertices, 'co', 3, 'f4').reshape(-1, 3)
    vi, li = get(me.loop_triangles, 'vertices', 3, 'i4'), get(me.loop_triangles, 'loops', 3, 'i4')
    mi = get(me.loop_triangles, 'material_index', 1, 'i4')
    cn = get(me.corner_normals, 'vector', 3, 'f4').reshape(-1, 3)[li]
    uv = get(me.uv_layers['uv'].data, 'uv', 2, 'f4').reshape(-1, 2)[li]
    M = np.array(o.matrix_world)
    p = (co[vi] @ M[:3, :3].T + M[:3, 3]).reshape(-1, 3, 3)
    n = cn @ np.linalg.inv(M[:3, :3])
    n = (n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9)).reshape(-1, 3, 3)
    uv = uv.reshape(-1, 3, 2)
    if np.linalg.det(M[:3, :3]) < 0:
        p, n, uv = p[:, ::-1], n[:, ::-1], uv[:, ::-1]
    names = [m.name for m in me.materials]
    area = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1) / 2
    for k, s in enumerate(names):
        q = (mi == k) & (area > 1e-9)
        if not q.any():
            continue
        glass = m3.MATS[s]['kind'] == 'glass'
        a = float(area[q].sum())
        vert = glass or o.get('lm') == 'vert' or bool(o.get('scan')) or a < .02 or q.sum() / a > 6000
        pp, nn, uu = p[q], n[q], uv[q]
        if vert and not glass and o.name.split('.')[0] not in getattr(shell, 'WHOLE', ()):  # long pieces get corners along the way, so that light can change along them
            for _ in range(4):
                e = np.linalg.norm(pp - np.roll(pp, -1, 1), axis=2)
                w = e.argmax(1)
                big = e.max(1) > .45
                if not big.any():
                    break
                r = np.arange(len(pp))[big]
                a0, b0, c0 = w[big], (w[big] + 1) % 3, (w[big] + 2) % 3
                def cut(z):
                    x, y, t = z[r, a0], z[r, b0], z[r, c0]
                    m = (x + y) / 2
                    return np.concatenate([z[~big], np.stack([x, m, t], 1), np.stack([m, y, t], 1)])
                pp, nn, uu = cut(pp), cut(nn), cut(uu)
            nn = nn / (np.linalg.norm(nn, axis=2, keepdims=True) + 1e-9)
        P.append(pp); N.append(nn); UV.append(uu)
        MAT.append(np.full(len(pp), mats.index(s))); OBJ.append(np.full(len(pp), len(info)))
        info.append(dict(name=o.name.split('.')[0], mat=s, kind='glass' if glass else 'vert' if vert else 'map', rand=(m3.zlib.crc32(o.name.encode()) % 1009) / 1009))
P, N, UV, MAT, OBJ = (np.concatenate(a) for a in (P, N, UV, MAT, OBJ))
g = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); g /= np.linalg.norm(g, axis=1, keepdims=True) + 1e-12
# nobody sees what faces down onto the floor or out through a wall
c = P.mean(1)
hide = np.zeros(len(c), bool) if hasattr(shell, 'SPACE') else (c[:, 2] < .004) & (g[:, 2] < -.5) if hasattr(shell, 'BOX') else (c[:, 2] < .004) & (g[:, 2] < -.5) | (c[:, 0] < -4.695) & (g[:, 0] < -.5) | (c[:, 1] < -5.395) & (g[:, 1] < -.5) & (np.abs(c[:, 0]) > 1.2) | (c[:, 2] > 4.995) & (g[:, 2] > .5)
P, N, UV, MAT, OBJ, g, c = (a[~hide] for a in (P, N, UV, MAT, OBJ, g, c))
kind = np.array([o['kind'] for o in info])[OBJ]
smap = kind == 'map'

# ---- the painted light: every map surface gets its own patch of one square picture
idx = np.where(smap)[0]
sg = np.argmax(np.abs(g[idx]), 1); sg = sg * 2 + (g[idx, sg] > 0)
key = np.concatenate([np.repeat(OBJ[idx], 3)[:, None], np.repeat(sg, 3)[:, None], np.round(P[idx].reshape(-1, 3) * 4000).astype('i8')], 1)
_, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.reshape(-1, 3)
e = np.concatenate([inv[:, :2], inv[:, 1:]]); nv = inv.max() + 1
_, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (nv, nv)), False)
_, chart = np.unique(lab[inv[:, 0]], return_inverse=True); nc = chart.max() + 1
CM = {'shell_web': 4, 'shell_passage': 5, 'shell_firebox': 2.6, 'shell_reveal': 2.6, 'shell_hood': 2.4, 'shell_floor': 1.5, 'shell_wall': 1.8, 'shell_ceil': 3.2, 'shell_ground': 3, 'shell_field': 2.4} | getattr(shell, 'CM', {})  # centimetres of wall per dot
dens = np.array([CM.get(o['name'], 1.4 if o['name'].startswith(('seating', 'bar_counter', 'bar_top')) else 1.9) for o in info])
ccm = np.zeros(nc); ccm[chart] = dens[OBJ[idx]]
A = sg // 2; b = np.where(A == 0, 1, 0); d = np.where(A == 2, 1, 2)
q2 = np.stack([np.take_along_axis(P[idx], b[:, None, None].repeat(3, 1), 2)[..., 0], np.take_along_axis(P[idx], d[:, None, None].repeat(3, 1), 2)[..., 0]], -1)


def pack(scale):
    t = q2 * 100 / (ccm[chart] * scale)[:, None, None]
    lo = np.full((nc, 2), 1e9); hi = np.full((nc, 2), -1e9)
    for k in range(3):
        np.minimum.at(lo, chart, t[:, k]); np.maximum.at(hi, chart, t[:, k])
    wh = np.ceil(np.maximum(hi - lo, .5)).astype(int) + 2
    rot = wh[:, 1] > wh[:, 0]; w = np.where(rot, wh[:, 1], wh[:, 0]); h = np.where(rot, wh[:, 0], wh[:, 1])
    if w.max() > S:
        return None
    pos = np.zeros((nc, 2), int); x = y = rowh = 0
    for i in np.lexsort((-w, -h)):
        if x + w[i] > S:
            x, y, rowh = 0, y + rowh, 0
        rowh = rowh or h[i]
        if y + h[i] > S:
            return None
        pos[i] = x, y; x += w[i]
    return t, lo, hi, wh, rot, pos, y + rowh


s = .5
while (r := pack(s)) is None:
    s *= 1.03
t, lo, hi, wh, rot, pos, used = r
f = t - lo[chart][:, None] + ((wh - (hi - lo)) / 2)[chart][:, None]
f = np.where(rot[chart][:, None, None], f[..., ::-1], f)
uv1 = np.zeros((len(P), 3, 2)); uv1[idx] = (f + pos[chart][:, None]) / S

# ---- the average colour of every material, for the light that bounces off it
lin = lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
alb = {}
for m in mats:
    q = m3.MATS[m]
    col = np.array(q['tint'], 'f8') * q['value']
    if q['a']:
        im = Image.open(q['a']); al = np.asarray(im.convert('RGBA').resize((64, 64), Image.BOX)) / 255.
        x = lin(al[..., :3]).reshape(-1, 3).mean(0); y = x @ [.3, .55, .15]
        col = col * (y + (x - y) * q['sat'])
    alb[m] = [float(min(.85, max(.004, v))) for v in col]
turn, height = math.radians(70), math.radians(33)
np.savez(OUT + 'mesh.npz', P=P.astype('f4'), N=N.astype('f4'), uv0=UV.astype('f4'), uv1=uv1.astype('f4'), MAT=MAT, OBJ=OBJ, kind=np.select([kind == 'map', kind == 'vert'], [0, 1], 2))
json.dump(dict(mats={m: {k: v for k, v in q.items() if k != 'own'} for m, q in m3.MATS.items()}, names=mats, objs=info, albedo=alb, lights=m3.LIGHTS, flames=m3.FLAMES, fire=shell.FIRE, panes=[[list(map(float, p)) for p in q] for q in shell.PANES],
               box=getattr(shell, 'BOX', None), space=hasattr(shell, 'SPACE'), cells=getattr(shell, 'CELLS', None), windows=[[[list(map(float, p)) for p in q] for q in w] for w in getattr(shell, 'WINDOWS', [])],
               sun=[math.sin(turn) * math.cos(height), math.cos(turn) * math.cos(height), math.sin(height)]), open(OUT + 'raw.json', 'w'))
print('triangles', len(P), {k: int((kind == k).sum()) for k in ('map', 'vert', 'glass')}, 'charts', nc, 'dot size x', round(s, 2), 'rows', used, 'filled', round(wh.prod(1).sum() / S / S, 2))
pics = {(q['a'], q['n'], q['r'], q['arm']) for q in m3.MATS.values() if q['a']}
print('materials', len(mats), 'pictures', len(pics), 'lights', len(m3.LIGHTS), 'flames', len(m3.FLAMES), 'panes', len(shell.PANES))
