"""Real spacecraft from NASA's public domain models: opened, cleaned of specks and lettering, thinned out, unwrapped afresh and painted
as they are built (gold and silver foil, white paint, solar cells). First run fleet_undraco.mjs on the .glb files into GLB."""
from fleetkit import *
import bpy
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

GLB = '/home/user/space/fleet/glb/'


def read(name, scale, turn, drop=(), least=0.):
    """All triangles of a model as arrays: corners, picture coordinates, material. Loose bits smaller than `least` metres go."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=GLB + name + '.glb')
    R = turn[:3, :3] * scale
    out, pics, names = [], {}, []
    for o in list(bpy.context.scene.objects):
        if o.type != 'MESH' or not len(o.data.polygons):
            continue
        me = o.data
        me.calc_loop_triangles()
        n = len(me.loop_triangles)
        V, L, W = np.empty(len(me.vertices) * 3, 'f4'), np.empty(n * 3, 'i4'), np.empty(n * 3, 'i4')
        me.vertices.foreach_get('co', V); me.loop_triangles.foreach_get('vertices', L); me.loop_triangles.foreach_get('loops', W)
        mi = np.empty(n, 'i4'); me.loop_triangles.foreach_get('material_index', mi)
        M = np.array(o.matrix_world)
        V = (V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]) @ R.T
        uv = np.zeros((len(me.loops), 2), 'f4')
        if me.uv_layers:
            me.uv_layers[0].data.foreach_get('uv', uv.ravel())
            q = np.empty(len(me.loops) * 2, 'f4'); me.uv_layers[0].data.foreach_get('uv', q); uv = q.reshape(-1, 2)
        T = V[L].reshape(-1, 3, 3)
        if np.linalg.det(M[:3, :3]) < 0:
            T, W = T[:, ::-1], W.reshape(-1, 3)[:, ::-1].ravel()
        U = uv[W].reshape(-1, 3, 2)
        ids = np.zeros(n, 'i4')
        for k in np.unique(mi):
            m = me.materials[k] if k < len(me.materials) else None
            nm = m.name if m else 'none'
            if nm not in names:
                names.append(nm)
                pics[nm] = look(m)
            ids[mi == k] = names.index(nm)
        out.append((T, U, ids))
    T, U, ids = (np.concatenate(x) for x in zip(*out))
    keep = ~np.isin(ids, [i for i, n in enumerate(names) if any(d in n for d in drop)])
    keep &= np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) > 1e-10
    T, U, ids = T[keep], U[keep], ids[keep]
    if least:
        _, w = np.unique(np.round(T.reshape(-1, 3) / .004).astype('i8'), axis=0, return_inverse=True)
        w = w.reshape(-1, 3)
        n = w.max() + 1
        _, c = connected_components(coo_matrix((np.ones(len(w) * 2), (np.r_[w[:, 0], w[:, 1]], np.r_[w[:, 1], w[:, 2]])), (n, n)), directed=False)
        c = c[w[:, 0]]
        lo, hi = np.full((c.max() + 1, 3), 1e9), np.full((c.max() + 1, 3), -1e9)
        np.minimum.at(lo, c, T.min(1)); np.maximum.at(hi, c, T.max(1))
        keep = np.linalg.norm(hi - lo, axis=1)[c] > least
        T, U, ids = T[keep], U[keep], ids[keep]
    mid = (T.reshape(-1, 3).min(0) + T.reshape(-1, 3).max(0)) / 2
    print(name, len(T), 'triangles,', len(names), 'materials, size', np.round(np.ptp(T.reshape(-1, 3), axis=0), 2), flush=True)
    return T, U, ids, names, pics, mid


def look(m):
    """A material's plain colour and its picture as linear light."""
    col, pic = A(.8, .8, .8), None
    if m and m.use_nodes:
        for nd in m.node_tree.nodes:
            if nd.type == 'BSDF_PRINCIPLED':
                col = np.array(nd.inputs['Base Color'].default_value[:3])
                l = nd.inputs['Base Color'].links
                src = l[0].from_node if l else None
                while src and src.type != 'TEX_IMAGE':
                    src = next((i.links[0].from_node for i in src.inputs if i.links), None)
                if src and src.image:
                    im = src.image
                    w, h = im.size
                    a = np.empty(w * h * 4, 'f4'); im.pixels.foreach_get(a)
                    a = a.reshape(h, w, 4)[..., :3]
                    k = max(1, w // 1024)
                    a = a[:h // k * k, :w // k * k].reshape(h // k, k, w // k, k, 3).mean((1, 3))
                    pic = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
    return col, pic


def thin(T, U, ids, budget, weight=None):
    """Fewer triangles, shared out so that big plain parts and small busy ones both keep their shape."""
    if len(T) <= budget:
        return T, U, ids
    ks, n = np.unique(ids, return_counts=True)
    ar = np.array([np.linalg.norm(np.cross(T[ids == k][:, 1] - T[ids == k][:, 0], T[ids == k][:, 2] - T[ids == k][:, 0]), axis=1).sum() for k in ks])
    want = n ** .45 * ar ** .40 * np.array([(weight or {}).get(int(k), 1.) for k in ks])
    for _ in range(40):
        s = want / want.sum() * budget
        s = np.minimum(s, n)
        want = np.where(s >= n, n, want * (budget / max(s.sum(), 1)) ** .5)
    out = []
    for k, m in zip(ks, s):
        t, u = T[ids == k], U[ids == k]
        me = bpy.data.meshes.new('x')
        P, w = np.unique(np.round(t.reshape(-1, 3), 4), axis=0, return_inverse=True)
        w = w.reshape(-1, 3)
        ok = (w[:, 0] != w[:, 1]) & (w[:, 1] != w[:, 2]) & (w[:, 0] != w[:, 2])
        w, u = w[ok], u[ok]
        me.from_pydata(P.tolist(), [], w.tolist())
        me.uv_layers.new(name='UV')
        if len(me.loops) == len(w) * 3:
            me.uv_layers[0].data.foreach_set('uv', u.ravel())
        o = bpy.data.objects.new('x', me)
        bpy.context.scene.collection.objects.link(o)
        d = o.modifiers.new('d', 'DECIMATE')
        d.ratio = min(1, m / len(w))
        e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        e.calc_loop_triangles()
        q = len(e.loop_triangles)
        V, L, W, X = np.empty(len(e.vertices) * 3, 'f4'), np.empty(q * 3, 'i4'), np.empty(q * 3, 'i4'), np.empty(len(e.loops) * 2, 'f4')
        e.vertices.foreach_get('co', V); e.loop_triangles.foreach_get('vertices', L); e.loop_triangles.foreach_get('loops', W); e.uv_layers[0].data.foreach_get('uv', X)
        out.append((V.reshape(-1, 3)[L].reshape(-1, 3, 3), X.reshape(-1, 2)[W].reshape(-1, 3, 2), np.full(q, k)))
        bpy.data.objects.remove(o)
    return tuple(np.concatenate(x) for x in zip(*out))


def pieces(T):
    """Which connected piece each triangle belongs to, with every piece's area and size."""
    _, w = np.unique(np.round(T.reshape(-1, 3) / .004).astype('i8'), axis=0, return_inverse=True)
    w = w.reshape(-1, 3)
    n = w.max() + 1
    _, c = connected_components(coo_matrix((np.ones(len(w) * 2), (np.r_[w[:, 0], w[:, 1]], np.r_[w[:, 1], w[:, 2]])), (n, n)), directed=False)
    c = np.unique(c[w[:, 0]], return_inverse=True)[1]
    lo, hi = np.full((c.max() + 1, 3), 1e9), np.full((c.max() + 1, 3), -1e9)
    np.minimum.at(lo, c, T.min(1)); np.maximum.at(hi, c, T.max(1))
    return c, np.bincount(c, np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2), hi - lo


def thin_pieces(T, U, ids, budget):
    """For something as big and busy as a space station: small pieces go, plain ones stay as they are, only the crowded ones are thinned, one by one."""
    c, area, size = pieces(T)
    n = np.bincount(c)
    size = np.linalg.norm(size, axis=1)
    on = (area > 3.5) & (size > 2.4) | (size > 6) & (area > 1.)
    k = 85.
    for _ in range(30):
        want = np.where(on, np.minimum(n, np.maximum(k * np.sqrt(area), 12)), 0)
        want = np.where(on & (n < 110) & (area > 8), n, want)
        k *= (budget / want.sum()) ** .7
    order = np.argsort(c, kind='stable')
    at = np.searchsorted(c[order], np.arange(len(n) + 1))
    out = []
    for i in np.nonzero(on)[0]:
        q = order[at[i]:at[i + 1]]
        out.append(thin(T[q], U[q], np.full(len(q), ids[q[0]]), int(want[i])) if want[i] < n[i] else (T[q], U[q], ids[q]))
    return tuple(np.concatenate(x) for x in zip(*out))


class Probe(Ship):
    spread = 60

    """A ship whose shape is given and whose pattern Blender lays out."""
    def take(self, T, U, ids, names, pics, kinds, crease=35):
        self.T, self.U, self.ids, self.pics, self.names = T, U, ids, pics, names
        self.charts = [dict(mat=kinds(n), par={}, size=A(1, 1), name=n) for n in names]
        self.creaseof = crease

    def assemble(self):
        T = self.T
        P, w = np.unique(np.round(T.reshape(-1, 3), 4), axis=0, return_inverse=True)
        f = w.reshape(-1, 3)
        ok = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])
        f, self.U, self.ids = f[ok], self.U[ok], self.ids[ok]
        self.p, self.f = P.astype('f8'), f
        self.n = corner_normals(self.p, f, math.cos(math.radians(self.creaseof)))
        n = len(f)
        self.fc, self.fpart, self.fhue, self.fset, self.flamp = self.ids, np.zeros(n, int), np.zeros(n, int), np.zeros(n, int), np.zeros((n, 3), int)
        print(f'{self.name}: {n} triangles', flush=True)

    def pack(self, pad=3):
        me = bpy.data.meshes.new('u')
        me.from_pydata(self.p.tolist(), [], self.f.tolist())
        o = bpy.data.objects.new('u', me)
        bpy.context.scene.collection.objects.link(o)
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        me.uv_layers.new(name='UV')
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(self.spread), island_margin=0, area_weight=0)
        bpy.ops.object.mode_set(mode='OBJECT')
        X = np.empty(len(me.loops) * 2, 'f4')
        me.uv_layers[0].data.foreach_get('uv', X)
        assert len(X) == len(self.f) * 6, 'faces were lost'
        X = X.reshape(-1, 3, 2).astype('f8')
        # islands: triangles that share a corner and its place on the pattern; each is brought back to its true size and laid out by our own packer
        _, w = np.unique(np.column_stack([self.f.ravel(), np.round(X.reshape(-1, 2) * 1e5).astype('i8')]), axis=0, return_inverse=True)
        w = w.reshape(-1, 3)
        n = w.max() + 1
        _, c = connected_components(coo_matrix((np.ones(len(w) * 2), (np.r_[w[:, 0], w[:, 1]], np.r_[w[:, 1], w[:, 2]])), (n, n)), directed=False)
        c = c[w[:, 0]]
        m = c.max() + 1
        t = self.p[self.f]
        real = np.bincount(c, np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1), m)
        flat = np.bincount(c, np.abs((X[:, 1, 0] - X[:, 0, 0]) * (X[:, 2, 1] - X[:, 0, 1]) - (X[:, 1, 1] - X[:, 0, 1]) * (X[:, 2, 0] - X[:, 0, 0])), m)
        X *= np.sqrt(real / np.maximum(flat, 1e-14))[c][:, None, None]
        lo, hi = np.full((m, 2), 1e9), np.full((m, 2), -1e9)
        np.minimum.at(lo, c, X.min(1)); np.maximum.at(hi, c, X.max(1))
        size, pad = np.maximum(hi - lo, 1e-5), 1.5
        a, b, best = 0., self.res / math.sqrt((size[:, 0] * size[:, 1]).sum()), None
        for _ in range(16):
            k = (a + b) / 2
            wh = np.ceil(np.minimum(np.maximum(size * k, .6), self.res - 4) + pad * 2)
            turn = wh[:, 1] > wh[:, 0]
            wh[turn] = wh[turn][:, ::-1]
            at = shelves(wh.astype('i8'), self.res)
            if at is None:
                b = k
            else:
                a, best = k, (k, at, turn)
        k, at, turn = best
        q = (X - lo[c][:, None]) * np.minimum(k, (self.res - 4) / size.max(1))[c][:, None, None]
        q = np.where(turn[c][:, None, None], q[..., ::-1], q)
        self.tu = (at[c][:, None] + pad + q).astype('f4')
        print(f'  {m} islands, {k:.1f} texels a metre', flush=True)
        self.metre, self.turned = np.full((len(self.charts), 2), 1 / k), np.zeros(len(self.charts), bool)
        self.uv = self.U.reshape(-1, 2)

    def raster(self):
        f = self.f
        keep = self.uv
        self.uv = np.zeros((len(self.p), 2))
        super().raster()
        self.tst = self.texel(keep.reshape(-1, 3, 2))
        self.uv = keep


def picture(c):
    """The colour the source gives each texel: its picture, or its plain colour."""
    out = np.zeros((c.n, 3), 'f4')
    for k in np.unique(c.c):
        q = c.c == k
        col, pic = c.ship.pics[c.ship.names[k]]
        if pic is None:
            out[q] = col
        else:
            h, w = pic.shape[:2]
            x, y = (c.s[q] % 1) * w - .5, (c.t[q] % 1) * h - .5
            i, j = np.floor(x).astype(int), np.floor(y).astype(int)
            fx, fy = (x - i)[:, None], (y - j)[:, None]
            g = lambda a, b: pic[b % h, a % w]
            out[q] = (g(i, j) * (1 - fx) + g(i + 1, j) * fx) * (1 - fy) + (g(i, j + 1) * (1 - fx) + g(i + 1, j + 1) * fx) * fy
    return out


def foil(col, size=.22, rough=.22, deep=1., metal=.86):
    """Crumpled film: flat facets between sharp creases, each tilted its own way."""
    def f(c):
        P = c.P / size + noise(c.P, size * 2.5, 3)[:, None] * 1.4
        best, sec, who = np.full(c.n, 9., 'f4'), np.full(c.n, 9., 'f4'), np.zeros(c.n, 'f4')
        tilt = np.zeros((c.n, 2), 'f4')
        b = np.floor(P)
        for d in np.ndindex(3, 3, 3):
            q = b + np.array(d) - 1
            r = np.stack([rnd(q[:, 0], q[:, 1], q[:, 2], k) for k in range(3)], 1)
            e = np.linalg.norm(q + r - P, axis=1)
            near = e < best
            sec = np.where(near, best, np.minimum(sec, e))
            best = np.where(near, e, best)
            who = np.where(near, r[:, 0], who)
            tilt = np.where(near[:, None], r[:, 1:] - .5, tilt)
        crease = np.exp(-((sec - best) / .10) ** 2)
        fine = noise(c.P, size * .35, 3, .6)
        base = A(*col) * (.86 + .16 * who + .12 * (fine - .5))[:, None] * (1 - .30 * crease)[:, None]
        return dict(base=np.clip(base, 0, 1), rough=rough + .12 * who + .2 * crease, metal=metal, slope=tilt * .55 * deep, h=size * .10 * deep * fine)
    return f


def paint(rough=.55, metal=0., gain=1., tint=(1, 1, 1), blur=0.):
    def f(c):
        n = noise(c.P, .5, 4)
        b = picture(c) * gain * A(*tint)
        return dict(base=np.clip(b, 0, .82) * (.86 + .22 * n)[:, None], rough=rough + .15 * (n - .5), metal=metal, h=.002 * noise(c.P, .1, 2))
    return f


def solar(col=(.020, .026, .070), cell=.16, thread=(.30, .31, .33)):
    """Cells in rows with silver threads between them; a faint shimmer from cell to cell."""
    def f(c):
        ax = np.abs(c.N).argmax(1)
        a = np.where(ax == 0, c.y, c.x)
        b = np.where(ax == 2, c.y, c.z)
        d, r1, r2, _, _ = c.cells(cell, cell * .5, 0, a, b)
        k = c.line(d, cell * .04)
        base = mix(A(*col) * (.7 + .7 * r1)[:, None], thread, k)
        return dict(base=base, rough=.16 + .06 * r2, metal=.35 * (1 - k) + .8 * k, h=.0)
    return f


def photo(c):
    """Pictures of the real craft: what is golden in them is foil."""
    o = foil((1, 1, 1), .16, .26, .6)(c)
    b = np.clip(picture(c), 0, 1)
    sat = (b.max(1) - b.min(1)) / np.maximum(b.max(1), .02)
    gold = smooth(.45, .75, sat) * (b[:, 0] > b[:, 2])
    dark = smooth(.10, .02, b.mean(1))
    o['base'] = mix(b * .62, np.clip(b * A(1.5, 1.35, 1.1) + A(.16, .09, .02), 0, .9), gold) * (.6 + .5 * o['base'][:, :1]) + (dark * .02)[:, None]
    o['metal'] = np.maximum(gold, dark * .55)
    o['rough'] = np.where(np.maximum(gold, dark) > .3, o['rough'], .5)
    k = np.maximum(gold, dark)[:, None]
    o['slope'], o['h'] = o['slope'] * k, o['h'] * k[:, 0]
    return o


def film(gain, tint, metal=.55, rough=.30):
    """Foil whose creases come from a photograph of foil."""
    def f(c):
        b = picture(c)
        l = b.mean(1)
        o = foil((1, 1, 1), .10, rough, .35)(c)
        return dict(base=np.clip((b * gain + .015) * A(*tint), 0, .95), rough=rough + .25 * (.4 - l), metal=metal, slope=o['slope'], h=.012 * l)
    return f


def white(c):
    n = noise(c.P, .7, 4)
    return dict(base=np.clip(picture(c), .25, 1) * A(.70, .69, .66) * (.85 + .2 * n)[:, None], rough=.55, metal=0, h=.002 * noise(c.P, .15, 2))


def mirror(c):
    """Eighteen gold mirrors: smooth, each leaning a hair differently."""
    n = noise(c.P, 3.0, 2)
    return dict(base=np.repeat(A(.93, .66, .24)[None], c.n, 0) * (.92 + .12 * n)[:, None], rough=.10, metal=.62)


def shield(tint):
    """The sunshield's film: long soft folds that run from its spars to the middle."""
    def f(c):
        a, r = np.arctan2(c.x, c.y), np.hypot(c.x, c.y)
        q = np.column_stack([a * 9, r * .35, c.z])
        n = noise(q, 1., 4, .55, seed=2)
        fine = noise(np.column_stack([a * 34, r * .8, c.z]), 1., 3, seed=3)
        return dict(base=A(*tint) * (.80 + .3 * n)[:, None], rough=.20 + .12 * fine, metal=.72, h=.10 * n + .018 * fine)
    return f


GOLD, SILVER, BLACKF = (.86, .53, .17), (.72, .72, .73), (.060, .058, .062)
def module(c):
    """White cloth and plates with a quilted seam grid; worn a little yellow by the sun."""
    b = np.clip(picture(c), .04, .8)
    d, r1, r2, _, _ = c.cells(1.3, 1.1, .5, c.x + c.z * .3, c.y + c.z)
    k = c.line(d, .03)
    n = noise(c.P, 2.2, 4)
    return dict(base=b * .72 * (.80 + .25 * r1)[:, None] * mix((1, 1, 1), (1.05, .97, .84), smooth(.4, .7, n)) * (1 - .35 * k)[:, None], rough=.5, metal=0, h=-.02 * k)


PAINT = dict(realgold=film(1.5, (1.0, .86, .62)), realsilver=film(1.1, (1, 1, 1)), photo=photo, white=white, mirror=mirror, gold=foil(GOLD, .16), silver=foil(SILVER, .25, .2), black=foil(BLACKF, .25, .30, .8, .75), dark=paint(.5, .3), grey=paint(.45, .6, 1.2), plain=paint(.55),
             bronze=paint(.22, .75, .75, (1.1, .95, .8)), wrap=paint(.24, .85, 1.35), film=shield((.72, .70, .72)), pink=shield((.62, .44, .56)), solar=solar(), wing=solar((.060, .030, .034), 1.5, (.42, .27, .10)), cells=paint(.18, .3, .9), modules=module, boxes=foil((.55, .53, .50), .35, .4, .4, .3))


def craft(name, src, scale, turn, kinds, length, budget=25000, drop=(), least=0., weight=None, crease=35, lights=(), res=1024, res_n=512, reach=.6, quality=110, each=False, **k):
    """kinds: list of (piece of a material's name, painter); the first that fits is taken."""
    T, U, ids, names, pics, mid = read(src, scale, turn, drop, least)
    kind = [next(p for w, p in kinds if w in n) for n in names]
    if each:
        T = T - mid
        c, area, size = pieces(T)                               # the great wings keep a sharp picture; everywhere else lettering is blurred away
        wing = (np.sort(size, 1)[:, 1] < 6) & (size.max(1) > 18) & (np.sort(size, 1)[:, 0] < 2.5) & (area > 60)
        thick = np.sort(size, 1)[:, 0]
        cool = wing & (thick > .5) & (thick < 1)                 # the zigzag radiators
        ids = np.where(cool[c], ids + 2 * len(names), np.where(wing[c], ids + len(names), ids))
        names = names + ['wing ' + n for n in names] + ['radiator ' + n for n in names]
        for n in list(pics):
            col, pic = pics[n]
            pics['wing ' + n], pics['radiator ' + n] = (col, pic), (A(.8, .8, .8), None)
            if pic is not None and pic.shape[0] >= 32:
                f = max(1, pic.shape[0] // 32)
                pics[n] = (col, pic[:pic.shape[0] // f * f, :pic.shape[1] // f * f].reshape(pic.shape[0] // f, f, -1, f, 3).mean((1, 3)))
        kind = [next(p for w, p in kinds if w in n) for n in names]
        T, U, ids = thin_pieces(T, U, ids, budget)
    else:
        T, U, ids = thin(T - mid, U, ids, budget, {names.index(n): q for n in names for w, q in (weight or {}).items() if w in n})
    s = Probe(name, length, res=res, res_n=res_n)
    s.take(T, U, ids, names, pics, lambda n: kind[names.index(n)], crease)
    for p, size, col, kd, ph in lights:
        s.light(p, size, col, kd, ph)
    s.extra = dict(double=1)
    s.finish(PAINT, reach=reach, rays=24, quality=quality, **k)
    return s


def tip(a, b=0, c=0):
    """Turn about the upright first, then lean."""
    return mat(turn=(a, b, 0)) @ mat(turn=(0, 0, c))


def voyager():
    craft('voyager', 'voyager', 1, tip(62, 0, 100), [('tex_01', 'photo'), ('dark', 'dark'), ('AO', 'white'), ('', 'dark')], 17, res=2048, budget=16000, reach=.4)


def cassini():
    craft('cassini', 'cassini', 1, tip(66, 0, 20), [('foil_gold_2', 'gold'), ('foil_gold', 'realgold'), ('tex_01', 'photo'), ('dish', 'white'), ('plastic_white', 'white'), ('aluminum', 'grey'), ('krinkle', 'black'), ('', 'dark')], 13, budget=17000, res=2048, reach=.4)


def hubble():
    craft('hubble', 'hubbleA', 13.2 / 525.5, tip(-90), [('hbltel_1', 'wrap'), ('hbltel_3', 'bronze'), ('hbltel_4', 'wrap'), ('', 'plain')], 13.2, reach=.6, res=2048)


def juno():
    craft('juno', 'junoA', 1, tip(0), [('foil_silver', 'realsilver'), ('foil_gold', 'realgold'), ('foil_ant', 'white'), ('new', 'white'), ('krinkle', 'black'), ('solar', 'cells'), ('shiny', 'cells'), ('', 'photo')], 20, budget=13000, reach=.5, res=2048)


def webb():
    craft('webb', 'webb', 1, tip(0), [('TopReflector', 'mirror'), ('mirror', 'mirror'), ('PURPLEY', 'pink'), ('FoilLayer', 'film'), ('Default', 'film'), ('silverfoil', 'silver'), ('SolarPanel', 'solar'), ('gold', 'gold'), ('bronze', 'gold'), ('pmli', 'pink'), ('smli', 'silver'), ('white', 'plain'), ('silver', 'grey'), ('bracket', 'dark'), ('black', 'black'), ('', 'dark')], 21,
          budget=17000, res=2048, least=.05, reach=1.0, weight={'TopReflector': 2.5, 'FoilLayer': 1.5, 'Default': 1.5})


def iss():
    Probe.spread = 75
    craft('iss', 'iss', 10.8, tip(0), [('wing', 'wing'), ('radiator', 'plain'), ('MLI', 'boxes'), ('', 'modules')], 109, budget=17000, drop=('etter', 'GITAI'), least=1.0, reach=3, res=2048, res_n=512, crease=42, each=True)


if __name__ == '__main__':
    for n in sys.argv[1:]:
        globals()[n]()
