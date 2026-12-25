"""Step 2: lightmap charts, texture coordinates, and the meshes that get baked and shipped."""
import json, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
W = 'work/'; R = np.load(W + 'raw.npz'); J = json.load(open(W + 'raw.json')); O, M = J['objs'], J['mats']
P, N, UV, MAT, OBJ = (R[k] for k in ('P', 'N', 'UV', 'MAT', 'OBJ'))
P = P.reshape(-1, 3, 3); N = N.reshape(-1, 3, 3); UV = UV.reshape(-1, 3, 2)
name = np.array([o['name'] for o in O]); ismap = np.array([o['light'] == 'map' for o in O]); scan = np.array([o['scan'] for o in O])
g = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); area = np.linalg.norm(g, axis=1) / 2; g /= 2 * area[:, None] + 1e-12
c = P.mean(1)
# faces nobody can see: outside the shell, undersides on the floor, slivers
keep = area > 1e-9
nm = name[OBJ]
keep &= ~((nm == 'floor') & (g[:, 2] < .5)) & ~((nm == 'back') & (g[:, 1] < .5)) & ~((nm == 'pier') & (np.abs(c[:, 0]) > 4.81))
keep &= ~((c[:, 2] < .003) & (g[:, 2] < -.5))
P, N, UV, MAT, OBJ, g, area, c, nm = (a[keep] for a in (P, N, UV, MAT, OBJ, g, area, c, nm))
# the single-sided shell must face the reader
for n, f in (('wall', None), ('ceil', None), ('reveal', None), ('desk', None)):
    q = nm == n
    if n == 'desk': continue
    to = np.array([0, 6, 2.5]) - c[q] if n != 'reveal' else None
    if n == 'reveal':  # face the middle of its own window
        ob = OBJ[q]; mid = np.zeros((len(O), 3)); cnt = np.bincount(ob, minlength=len(O))[:, None] + 1e-9
        for k in range(3): mid[:, k] = np.bincount(ob, c[q][:, k], len(O))
        to = (mid / cnt)[ob] - c[q]
    flip = np.where(q)[0][(g[q] * to).sum(1) < 0]
    P[flip] = P[flip][:, ::-1]; g[flip] *= -1; UV[flip] = UV[flip][:, ::-1]
    N[q] = g[q][:, None]
q = np.where((nm == 'open') & (g[:, 2] < 0))[0]; P[q] = P[q][:, ::-1]; UV[q] = UV[q][:, ::-1]; N[q] = -N[q][:, ::-1]; g[q] *= -1
smap = ismap[OBJ]
# grain follows the longest side of each piece of wood; everything else is projected from its own axis
long = np.array([o['long'] for o in O]); rnd = np.array([o['rand'] for o in O])
size = dict(oak_h=1.15, oak_x=1.15, oak_y=1.15, beam=1.7, panel=1.6, stone=2.6, dressed=.9, floor=2.4, cover=.25, paper=1, iron=1, giltwork=1, lead=1, pages=.3, gilt=1, written=1)
ax = np.argmax(np.abs(np.where(smap[:, None], g, N.mean(1))), 1)
uv0 = UV.copy()
for i in range(len(M)):
    s = size.get(M[i]);
    if s is None or M[i] == 'written': continue
    q = np.where(MAT == i)[0]
    for a in range(3):
        k = q[ax[q] == a]; b, d = [x for x in range(3) if x != a]
        if M[i].startswith('oak') or M[i] == 'beam':
            L_ = long[OBJ[k]]
            u = np.where((L_ == d)[:, None], P[k][:, :, d], P[k][:, :, b]); v = np.where((L_ == d)[:, None], P[k][:, :, b], P[k][:, :, d])
        elif M[i] == 'floor': u, v = P[k][:, :, 1], P[k][:, :, 0]
        else: u, v = P[k][:, :, b], P[k][:, :, d]
        off = (rnd[OBJ[k]] * 7.3 % 1, rnd[OBJ[k]] * 11.9 % 1) if (M[i].startswith('oak') or M[i] == 'beam' or M[i] == 'dressed') else (np.zeros(len(k)),) * 2
        uv0[k, :, 0] = u / s + off[0][:, None]; uv0[k, :, 1] = v / s + off[1][:, None]
# charts
idx = np.where(smap)[0]
sg = np.argmax(np.abs(g[idx]), 1); sg = sg * 2 + (g[idx, sg] > 0)
key = np.concatenate([np.repeat(OBJ[idx], 3)[:, None], np.repeat(sg, 3)[:, None], np.round(P[idx].reshape(-1, 3) * 2000).astype('i8')], 1)
_, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.reshape(-1, 3)
e = np.concatenate([inv[:, :2], inv[:, 1:]]); nv = inv.max() + 1
_, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (nv, nv)), False)
chart = lab[inv[:, 0]]; nc = chart.max() + 1
cm = dict(floor=2.0, wall=3.2, back=5, pier=5, ceil=5, shelf=3.6, upright=4, middle=9, end=1.5, desk=2.0, top=1.1, truss=3.6, reveal=3, post=3, tie=5, strut=5, bench=1.6, lip=2.5, cornice=2.5, frame=1.5, list=1.4, stacked=1.6, boards=1, block=1, open=.8, apron=2)
dens = np.array([cm.get(o['name'], 3.0) for o in O])
ccm = np.zeros(nc); ccm[chart] = dens[OBJ[idx]]
far = np.zeros(nc); far[chart] = np.maximum(0, np.abs(c[idx, 1] - 4) - 6) / 10
ccm *= 1 + np.clip(far, 0, .6)
A = sg // 2; b = np.where(A == 0, 1, 0); d = np.where(A == 2, 1, 2)
q2 = np.stack([np.take_along_axis(P[idx], b[:, None, None].repeat(3, 1), 2)[..., 0], np.take_along_axis(P[idx], d[:, None, None].repeat(3, 1), 2)[..., 0]], -1)
S = 2048
def pack(scale):
    t = q2 * 100 / (ccm[chart] * scale)[:, None, None]
    lo = np.full((nc, 2), 1e9); hi = np.full((nc, 2), -1e9)
    for k in range(3): np.minimum.at(lo, chart, t[:, k]); np.maximum.at(hi, chart, t[:, k])
    wh = np.ceil(np.maximum(hi - lo, .5)).astype(int) + 2  # half a texel inside, one texel of skin
    rot = wh[:, 1] > wh[:, 0]; w = np.where(rot, wh[:, 1], wh[:, 0]); h = np.where(rot, wh[:, 0], wh[:, 1])
    if w.max() > S: return None
    order = np.lexsort((-w, -h)); pos = np.zeros((nc, 2), int); x = y = rowh = 0
    for i in order:
        if x + w[i] > S: x = 0; y += rowh; rowh = 0
        if rowh == 0: rowh = h[i]
        if y + h[i] > S: return None
        pos[i] = x, y; x += w[i]
    return t, lo, hi, wh, rot, pos, y + rowh
s = .6
while (r := pack(s)) is None: s *= 1.03
t, lo, hi, wh, rot, pos, used = r
print('charts', nc, 'scale', round(s, 2), 'rows used', used, 'area fill', (wh.prod(1)).sum() / S / S)
f = t - lo[chart][:, None] + ((wh - 0 - (hi - lo)) / 2)[chart][:, None]
f = np.where(rot[chart][:, None, None], f[..., ::-1], f)
uv1 = np.zeros((len(P), 3, 2)); uv1[idx] = (f + pos[chart][:, None]) / S
np.savez(W + 'mesh.npz', P=P.astype('f4'), N=N.astype('f4'), uv0=uv0.astype('f4'), uv1=uv1.astype('f4'), MAT=MAT, OBJ=OBJ, smap=smap, books=R['books'])
print('map tris', smap.sum(), 'vertex tris', (~smap).sum())
