"""Step 3: bake light only (no colour) from the lamps and from the night sky, along three tilted directions."""
import sys, json, math, time, numpy as np, bpy
W = '/home/user/lab/library/work/'
SPP = int(sys.argv[1]); WHAT = sys.argv[2].split(','); RES = int(sys.argv[3]) if len(sys.argv) > 3 else 2048
D = np.load(W + 'mesh.npz'); J = json.load(open(W + 'raw.json')); ALB = json.load(open(W + 'albedo.json')); O, M = J['objs'], J['mats']
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
B = [(math.sqrt(2/3), 0, 1/math.sqrt(3)), (-1/math.sqrt(6), 1/math.sqrt(2), 1/math.sqrt(3)), (-1/math.sqrt(6), -1/math.sqrt(2), 1/math.sqrt(3))]
allmats = []
def material(name, attr=False, col=(.3,)*3):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); n, l = nt.nodes.new, nt.links.new
    out = n('ShaderNodeOutputMaterial'); bs = n('ShaderNodeBsdfDiffuse'); l(bs.outputs[0], out.inputs[0])
    a = n('ShaderNodeAttribute'); a.attribute_name = 'alb'; l(a.outputs['Color'], bs.inputs['Color'])
    geo = n('ShaderNodeNewGeometry')
    def vm(op, *i):
        q = n('ShaderNodeVectorMath'); q.operation = op
        for k, v in enumerate(i):
            if hasattr(v, 'links'): l(v, q.inputs[k])
            else: q.inputs[k].default_value = v
        return q
    ab = vm('ABSOLUTE', geo.outputs['Normal']); sp = n('ShaderNodeSeparateXYZ'); l(ab.outputs[0], sp.inputs[0])
    mx = n('ShaderNodeMath'); mx.operation = 'MAXIMUM'; l(sp.outputs[0], mx.inputs[0]); l(sp.outputs[1], mx.inputs[1])
    up = n('ShaderNodeMath'); up.operation = 'GREATER_THAN'; l(sp.outputs[2], up.inputs[0]); l(mx.outputs[0], up.inputs[1])
    ref = n('ShaderNodeMix'); ref.data_type = 'VECTOR'; l(up.outputs[0], ref.inputs['Factor']); ref.inputs[4].default_value = (0, 0, 1); ref.inputs[5].default_value = (0, 1, 0)
    T = vm('NORMALIZE', vm('CROSS_PRODUCT', ref.outputs[1], geo.outputs['Normal']).outputs[0]); Bt = vm('CROSS_PRODUCT', geo.outputs['Normal'], T.outputs[0])
    s = [n('ShaderNodeVectorMath') for _ in range(3)]
    for q, v in zip(s, (T.outputs[0], Bt.outputs[0], geo.outputs['Normal'])): q.operation = 'SCALE'; l(v, q.inputs[0])
    nn = vm('ADD', vm('ADD', s[0].outputs[0], s[1].outputs[0]).outputs[0], s[2].outputs[0])
    lp = n('ShaderNodeLightPath'); mix = n('ShaderNodeMix'); mix.data_type = 'VECTOR'
    l(lp.outputs['Is Camera Ray'], mix.inputs['Factor']); l(geo.outputs['Normal'], mix.inputs[4]); l(nn.outputs[0], mix.inputs[5]); l(mix.outputs[1], bs.inputs['Normal'])
    img = n('ShaderNodeTexImage'); nt.nodes.active = img
    allmats.append((s, img)); return m
def tilt(i):
    v = (0, 0, 1) if i is None else B[i]
    for s, _ in allmats:
        for q, x in zip(s, v): q.inputs['Scale'].default_value = x
def make(name, P, N, uv, alb, mat):
    n = len(P); me = bpy.data.meshes.new(name); me.vertices.add(n); me.vertices.foreach_set('co', P.ravel())
    t = n // 3; me.loops.add(n); me.loops.foreach_set('vertex_index', np.arange(n, dtype='i4')); me.polygons.add(t)
    me.polygons.foreach_set('loop_start', np.arange(0, n, 3, dtype='i4')); me.update(calc_edges=True)
    if uv is not None: u = me.uv_layers.new(name='lm'); u.data.foreach_set('uv', uv.ravel().astype('f4'))
    a = me.color_attributes.new('alb', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[alb, np.ones(n)].astype('f4').ravel())
    me.materials.append(mat); me.polygons.foreach_set('use_smooth', np.ones(t, bool)); me.normals_split_custom_set_from_vertices(N.astype('f4'))
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o
alb = np.array([[ALB.get(M_, [.35, .25, .12] if 'brass' in M_ else [.2, .14, .09])[k] for k in range(3)] for M_ in M])
oc = np.array([o['color'] for o in O]); fa = alb[D['MAT']] * oc[D['OBJ']]
sm = D['smap']; mat = material('m')
S = lambda a, q: a[q].reshape(-1, a.shape[-1])
omap = make('map', S(D['P'], sm), S(D['N'], sm), S(D['uv1'], sm), np.repeat(fa[sm], 3, 0), mat)
v = ~sm; key = np.round(np.c_[S(D['P'], v) * 5000, S(D['N'], v) * 60]).astype('i4'); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
P, N = S(D['P'], v), S(D['N'], v)
overt = make('vert', P, N, None, np.repeat(fa[v], 3, 0), mat)
np.savez(W + 'vweld.npz', first=first, inv=inv.ravel())
# books: a rounded spine, top and sides; each spine owns a 4 x 4 block of the book light map
bk = D['books']; nb = len(bk); SEG = 6
def book_unit():
    a = np.pi * np.arange(SEG + 1) / SEG; x = .5 - np.cos(a) / 2; y = -np.sin(a) * .22; nx, ny = -np.cos(a), -np.sin(a)
    tri, nor, uv = [], [], []
    for i in range(SEG):
        q = [(x[i], y[i], 0), (x[i+1], y[i+1], 0), (x[i+1], y[i+1], 1), (x[i], y[i], 1)]; m = [(nx[i], ny[i], 0), (nx[i+1], ny[i+1], 0)] ; m = [m[0], m[1], m[1], m[0]]; u = [(i/SEG, 0), ((i+1)/SEG, 0), ((i+1)/SEG, 1), (i/SEG, 1)]
        for k in (0, 1, 2, 0, 2, 3): tri.append(q[k]); nor.append(m[k]); uv.append(u[k])
    for q, m in (([(0,0,1),(1,0,1),(1,9,1),(0,9,1)], (0,0,1)), ([(0,9,0),(0,0,0),(0,0,1),(0,9,1)], (-1,0,0)), ([(1,0,0),(1,9,0),(1,9,1),(1,0,1)], (1,0,0))):
        for k in (0, 1, 2, 0, 2, 3): tri.append(q[k]); nor.append(m); uv.append((-1, -1))
    return np.array(tri, 'f4'), np.array(nor, 'f4'), np.array(uv, 'f4')
ut, un, uu = book_unit(); th, hh, dd = bk[:, 5], bk[:, 6], bk[:, 7]
X = ut[None, :, 0] * th[:, None]; Y = np.where(ut[None, :, 1] == 9, dd[:, None], np.where(ut[None, :, 1] < 0, ut[None, :, 1] * th[:, None], 0)); Z = ut[None, :, 2] * hh[:, None]
X = X + np.sin(bk[:, 4])[:, None] * Z; sgn = np.where(bk[:, 3] > 90, -1, 1)[:, None]
bp = np.stack([bk[:, :1] + X * sgn, bk[:, 1:2] + Y * sgn, bk[:, 2:3] + Z], -1); bn = np.repeat(un[None], nb, 0) * np.stack([sgn, sgn, np.ones_like(sgn)], -1)
BW = 512; per = BW // 4; blk = np.stack([np.arange(nb) % per, np.arange(nb) // per], -1); BH = 640
buv = (blk[:, None] * 4 + uu[None] * 4) / np.array([BW, BH]); hide = uu[None, :, 0] < 0
sp = np.repeat(~hide, nb, 0); 
obook = make('books', bp[sp].reshape(-1, 3), bn[sp].reshape(-1, 3), buv[sp].reshape(-1, 2), np.repeat(bk[:, 8:11], sp[0].sum(), 0), mat)
orest = make('bookrest', bp[~sp].reshape(-1, 3), bn[~sp].reshape(-1, 3), None, np.tile([.3, .24, .16], ((~sp).sum(), 1)), mat)
# probes: tiny quads floating in the air, six ways round, to light whatever drifts by
gx, gy, gz = np.linspace(-4.5, 4.5, 10), np.linspace(-5, 17, 23), np.linspace(.3, 7.5, 9)
G = np.stack(np.meshgrid(gx, gy, gz, indexing='ij'), -1).reshape(-1, 3); q, qn, qu = [], [], []
k = 0; PW = 256
for d in range(6):
    a = d // 2; s = 1 - 2 * (d % 2); n = np.zeros(3); n[a] = s; t = np.zeros(3); t[(a + 1) % 3] = 1; b = np.cross(n, t)
    c = np.stack([-t - b, t - b, t + b, -t - b, t + b, -t + b]) * .001 + n * .003
    q.append(G[:, None] + c[None]); qn.append(np.broadcast_to(n, (len(G), 6, 3)))
    i = np.arange(len(G)) + d * len(G); cell = np.stack([i % (PW // 2), i // (PW // 2)], -1) * 2
    qu.append((cell[:, None] + np.array([(0,0),(2,0),(2,2),(0,0),(2,2),(0,2)])[None]) / PW)
opro = make('probes', np.concatenate(q).reshape(-1, 3), np.concatenate(qn).reshape(-1, 3), np.concatenate(qu).reshape(-1, 2), np.full((len(G) * 36, 3), .2), mat)
warm, sky = [], []
for i, L in enumerate(J['lights']):
    l = bpy.data.lights.new('c', 'POINT'); l.energy = L['w']; l.color = L['c']; l.shadow_soft_size = .02; o = bpy.data.objects.new('c', l); o.location = L['p']; sc.collection.objects.link(o); warm.append(o)
from mathutils import Vector
for p in J['panes']:
    p = np.array(p); lo, hi = p.min(0), p.max(0); c = (lo + hi) / 2; out = Vector((np.sign(c[0]), 0, 0)) if abs(c[0]) > 4 else Vector((0, 1, 0))
    l = bpy.data.lights.new('p', 'AREA'); l.shape = 'RECTANGLE'; l.size = max(hi[0] - lo[0], hi[1] - lo[1]); l.size_y = hi[2] - lo[2]; l.energy = l.size * l.size_y * 1.2; l.color = (.34, .55, 1)
    o = bpy.data.objects.new('p', l); o.location = Vector(c) + out * .12; o.rotation_euler = out.to_track_quat('Z', 'Y').to_euler(); sc.collection.objects.link(o); sky.append(o)
l = bpy.data.lights.new('moon', 'SUN'); l.energy = 2.2; l.angle = .012; l.color = (.55, .72, 1); o = bpy.data.objects.new('moon', l)
MOON = Vector((math.cos(math.radians(36)) * .96, math.cos(math.radians(36)) * .28, math.sin(math.radians(36)))); o.rotation_euler = MOON.to_track_quat('Z', 'Y').to_euler(); sc.collection.objects.link(o); sky.append(o)
sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True; sc.world.node_tree.nodes['Background'].inputs[1].default_value = 0
sc.render.engine = 'CYCLES'; c = sc.cycles; c.samples = SPP; c.use_adaptive_sampling = False; c.max_bounces = c.diffuse_bounces = 4; c.sample_clamp_indirect = 3; c.use_denoising = False
sc.render.bake.margin = 0; sc.render.use_persistent_data = True
def bake(o, w, h, layer, d, spp):
    for x in warm: x.hide_render = layer != 'warm'
    for x in sky: x.hide_render = layer != 'sky'
    tilt(d); c.samples = spp; t = time.time()
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    kw = dict(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, use_clear=True, margin=0)
    if w:
        im = bpy.data.images.new('t', w, h, float_buffer=True, alpha=True); im.generated_color = (0, 0, 0, 0)
        for _, n in allmats: n.image = im
        bpy.ops.object.bake(target='IMAGE_TEXTURES', **kw); a = np.empty(w * h * 4, 'f4'); im.pixels.foreach_get(a); a = a.reshape(h, w, 4); bpy.data.images.remove(im)
    else:
        me = o.data; at = me.color_attributes.get('lit') or me.color_attributes.new('lit', 'FLOAT_COLOR', 'POINT'); me.color_attributes.active_color = me.color_attributes['lit']
        bpy.ops.object.bake(target='VERTEX_COLORS', **kw); a = np.empty(len(me.vertices) * 4, 'f4'); me.color_attributes['lit'].data.foreach_get('color', a); a = a.reshape(-1, 4)
    np.save(f'{W}b_{o.name}_{layer}_{d}.npy', a[..., :3].astype('f4')); print('BAKED', o.name, layer, d, round(time.time() - t, 1), 's mean', a[..., :3].mean(), flush=True)
for w in WHAT:
    n, layer = w.split(':')
    if n == 'map':
        for d in (0, 1, 2): bake(omap, RES, RES, layer, d, SPP)
    if n == 'books': bake(obook, BW, BH, layer, None, SPP)
    if n == 'vert': bake(overt, 0, 0, layer, None, SPP)
    if n == 'probes': bake(opro, PW, PW, layer, None, SPP * 8)
