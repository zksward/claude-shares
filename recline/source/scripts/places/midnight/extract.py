"""Step 1: build the castle library and boil it down to plain arrays: surfaces, books, and lights."""
import sys, math, time, json, collections
sys.path.insert(0, '/home/user/zksward/claude-shares/recline/source/scripts/places')
import numpy as np, bpy
import castle_library as L, kit
from mathutils import Matrix, Euler
OUT = '/home/user/lab/library/work/'
import os; os.makedirs(OUT, exist_ok=True)

books = []  # position, turn, lean, (t, h, d), tone, kind
kinds = []
def shelf_books(origin, turn, width, height, depth, mats, rnd, _k=[]):
    if not kinds:
        for _ in range(40):
            kinds.append((rnd.uniform(.018, .055), rnd.uniform(.19, .30), rnd.uniform(.14, .2)))
    fit = [k for k in kinds if k[1] < height - .025]
    base = Matrix.Translation(origin) @ Matrix.Rotation(math.radians(turn), 4, 'Z')
    x, run = .004, 0
    while x < width - .02:
        if run <= 0:
            run = rnd.choice([1, 1, 2, 3, 4, 6, 8]); tone = rnd.randrange(len(kit.BOOK_TONES)); kind = rnd.choice(fit); art = rnd.randrange(32)
            if rnd.random() < .06: x += rnd.uniform(.03, .10)
        run -= 1
        t, h, d = kind
        if x + t > width: break
        p = base @ Matrix.Translation((x, .02 + rnd.uniform(0, .022), 0)).to_translation() if False else base @ Matrix.Translation((x, .02 + rnd.uniform(0, .022), 0)).translation
        k = rnd.uniform(.75, 1.2)
        books.append((*p, turn, rnd.uniform(-.012, .012), t, h, d, *[c * k for c in kit.BOOK_TONES[tone]], art))
        x += t + rnd.uniform(.0004, .002)
L.shelf_books = shelf_books
sc = L.build()
bpy.context.view_layer.update()

# thin out the scans that are far denser than a headset needs
want = {'wooden_candlestick': 1500, 'marble_bust_01': 7000, 'brass_candleholder_02': 5000, 'round_spectacles': 7000}
done = set()
for o in bpy.data.objects:
    n = o.name.split('.')[0]
    if n in want and o.data.name not in done:
        done.add(o.data.name)
        tris = sum(len(p.vertices) - 2 for p in o.data.polygons)
        if tris > want[n]:
            m = o.modifiers.new('d', 'DECIMATE'); m.ratio = want[n] / tris
            me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            old = o.data
            for q in bpy.data.objects:
                if q.type == 'MESH' and q.data == old: q.modifiers.clear(); q.data = me
            done.add(me.name)

dg = bpy.context.evaluated_depsgraph_get()
P, N, UV, MAT, OBJ, CLS, AX, COL = [], [], [], [], [], [], [], []
mats, objs = [], []
rng = np.random.default_rng(3)
SKIP = {'ink', 'flame', 'bossmesh', 'glass'}
VERTEX = {'boss', 'tracery', 'hood', 'mullions', 'blind', 'cusp', 'crest', 'cames', 'rod', 'bars', 'chain', 'bracket', 'rung', 'leg', 'corbel', 'purlin', 'rafter', 'rail'}
for o in list(bpy.data.objects):
    if o.type not in ('MESH', 'CURVE'): continue
    n = o.name.split('.')[0]
    if n in SKIP and not (n == 'bossmesh' and o.location.length > .1): continue
    e = o.evaluated_get(dg); m = e.to_mesh(); m.calc_loop_triangles(); T = len(m.loop_triangles)
    if not T: e.to_mesh_clear(); continue
    nv = len(m.vertices)
    co = np.empty(nv * 3, 'f4'); m.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    vi = np.empty(T * 3, 'i4'); m.loop_triangles.foreach_get('vertices', vi)
    li = np.empty(T * 3, 'i4'); m.loop_triangles.foreach_get('loops', li)
    mi = np.empty(T, 'i4'); m.loop_triangles.foreach_get('material_index', mi)
    cn = np.empty(len(m.loops) * 3, 'f4'); m.corner_normals.foreach_get('vector', cn); cn = cn.reshape(-1, 3)[li]
    uv = np.zeros((T * 3, 2), 'f4')
    if m.uv_layers.active:
        u = np.empty(len(m.loops) * 2, 'f4'); m.uv_layers.active.data.foreach_get('uv', u); uv = u.reshape(-1, 2)[li]
    M = np.array(o.matrix_world); p = co[vi] @ M[:3, :3].T + M[:3, 3]
    nm = cn @ np.linalg.inv(M[:3, :3]); nm /= np.linalg.norm(nm, axis=1, keepdims=True) + 1e-9
    if np.linalg.det(M[:3, :3]) < 0: p = p.reshape(-1, 3, 3)[:, ::-1].reshape(-1, 3); nm = nm.reshape(-1, 3, 3)[:, ::-1].reshape(-1, 3); uv = uv.reshape(-1, 3, 2)[:, ::-1].reshape(-1, 2)
    names = [s.name if s else '-' for s in o.data.materials] or ['-']
    e.to_mesh_clear()
    for k, s in enumerate(names):
        q = np.repeat(mi == k, 3) if len(names) > 1 else np.ones(T * 3, bool)
        if not q.any() or s.endswith(('_glass', '_flame', '_lamp')): continue
        s = s.split('.')[0]
        if s not in mats: mats.append(s)
        P.append(p[q]); N.append(nm[q]); UV.append(uv[q])
        c = q.sum() // 3
        MAT.append(np.full(c, mats.index(s))); OBJ.append(np.full(c, len(objs)))
        ext = p.max(0) - p.min(0)
        col = o.color[:3] if s == 'cover' else (1, 1, 1)
        scan = 'Principled BSDF' and o.parent is not None and o.parent.name.split('.')[0].endswith('_at')
        objs.append(dict(name=n, mat=s, light='vertex' if (n in VERTEX or scan) else 'map', scan=bool(scan), long=int(np.argmax(ext)), ext=[float(x) for x in ext], color=[float(x) for x in col], rand=float(rng.random())))
lights = [dict(p=list(o.matrix_world.translation), w=o.data.energy, c=list(o.data.color)) for o in bpy.data.objects if o.type == 'LIGHT']
panes = []
for o in bpy.data.objects:
    if o.name.split('.')[0] == 'glass':
        b = np.array([o.matrix_world @ v.co for v in o.data.vertices]); panes.append(b.tolist())
np.savez(OUT + 'raw.npz', P=np.concatenate(P), N=np.concatenate(N), UV=np.concatenate(UV), MAT=np.concatenate(MAT), OBJ=np.concatenate(OBJ), books=np.array(books, 'f4'))
json.dump(dict(mats=mats, objs=objs, lights=lights, panes=panes), open(OUT + 'raw.json', 'w'))
print('tris', sum(len(p) for p in P) // 3, 'books', len(books), 'mats', mats, 'lights', len(lights), 'panes', len(panes))
c = collections.Counter()
for m_, o_ in zip(MAT, OBJ): c[(objs[o_[0]]['name'], objs[o_[0]]['light'])] += len(m_)
print(c.most_common(30))
