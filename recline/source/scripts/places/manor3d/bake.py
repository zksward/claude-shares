"""Step 2: work out the light alone, with no colour of the surfaces in it, for each kind of light.
Run: python bake.py WORKDIR SAMPLES [kind:layer,...] ; add GPU=1 for the graphics card. Needs only bpy, mesh.npz and raw.json.
Kinds: map (the painted picture), vert and glass (one value per corner). Layers: fire, candle, sky, sun, ao."""
import json
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Vector

W = sys.argv[1].rstrip('/') + '/'
SPP = int(sys.argv[2])
WHAT = sys.argv[3].split(',') if len(sys.argv) > 3 else [f'{k}:{l}' for k in ('map', 'vert', 'glass') for l in ('fire', 'candle', 'sky', 'sun', 'ao')]
RES = int(os.environ.get('RES', 2048))
D, J = np.load(W + 'mesh.npz'), json.load(open(W + 'raw.json'))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
BASIS = [(math.sqrt(2 / 3), 0, 1 / math.sqrt(3)), (-1 / math.sqrt(6), 1 / math.sqrt(2), 1 / math.sqrt(3)), (-1 / math.sqrt(6), -1 / math.sqrt(2), 1 / math.sqrt(3))]

# A white surface whose normal can be tipped three ways in a frame that the headset's shader rebuilds.
m = bpy.data.materials.new('m'); m.use_nodes = True
nt = m.node_tree; nt.nodes.clear(); n, l = nt.nodes.new, nt.links.new
out = n('ShaderNodeOutputMaterial'); bs = n('ShaderNodeBsdfDiffuse'); l(bs.outputs[0], out.inputs[0])
a = n('ShaderNodeAttribute'); a.attribute_name = 'alb'; l(a.outputs['Color'], bs.inputs['Color'])
geo = n('ShaderNodeNewGeometry')


def vm(op, *i):
    q = n('ShaderNodeVectorMath'); q.operation = op
    for k, v in enumerate(i):
        if hasattr(v, 'links'):
            l(v, q.inputs[k])
        else:
            q.inputs[k].default_value = v
    return q


ab = vm('ABSOLUTE', geo.outputs['Normal']); sp = n('ShaderNodeSeparateXYZ'); l(ab.outputs[0], sp.inputs[0])
mx = n('ShaderNodeMath'); mx.operation = 'MAXIMUM'; l(sp.outputs[0], mx.inputs[0]); l(sp.outputs[1], mx.inputs[1])
up = n('ShaderNodeMath'); up.operation = 'GREATER_THAN'; l(sp.outputs[2], up.inputs[0]); l(mx.outputs[0], up.inputs[1])
ref = n('ShaderNodeMix'); ref.data_type = 'VECTOR'; l(up.outputs[0], ref.inputs['Factor']); ref.inputs[4].default_value = (0, 0, 1); ref.inputs[5].default_value = (0, 1, 0)
T = vm('NORMALIZE', vm('CROSS_PRODUCT', ref.outputs[1], geo.outputs['Normal']).outputs[0]); Bt = vm('CROSS_PRODUCT', geo.outputs['Normal'], T.outputs[0])
s = [n('ShaderNodeVectorMath') for _ in range(3)]
for q, v in zip(s, (T.outputs[0], Bt.outputs[0], geo.outputs['Normal'])):
    q.operation = 'SCALE'; l(v, q.inputs[0])
nn = vm('ADD', vm('ADD', s[0].outputs[0], s[1].outputs[0]).outputs[0], s[2].outputs[0])
lp = n('ShaderNodeLightPath'); mix = n('ShaderNodeMix'); mix.data_type = 'VECTOR'
l(lp.outputs['Is Camera Ray'], mix.inputs['Factor']); l(geo.outputs['Normal'], mix.inputs[4]); l(nn.outputs[0], mix.inputs[5]); l(mix.outputs[1], bs.inputs['Normal'])
img = n('ShaderNodeTexImage'); nt.nodes.active = img


def tilt(i):
    for q, x in zip(s, (0, 0, 1) if i is None else BASIS[i]):
        q.inputs['Scale'].default_value = x


def make(name, P, N, idx, uv, alb):
    t = len(idx) // 3
    me = bpy.data.meshes.new(name); me.vertices.add(len(P)); me.vertices.foreach_set('co', P.astype('f4').ravel())
    me.loops.add(len(idx)); me.loops.foreach_set('vertex_index', idx.astype('i4')); me.polygons.add(t)
    me.polygons.foreach_set('loop_start', np.arange(0, 3 * t, 3, dtype='i4')); me.update(calc_edges=True)
    if uv is not None:
        me.uv_layers.new(name='lm').data.foreach_set('uv', uv.ravel().astype('f4'))
    c = me.color_attributes.new('alb', 'FLOAT_COLOR', 'POINT'); c.data.foreach_set('color', np.c_[alb, np.ones(len(P))].astype('f4').ravel())
    me.materials.append(m); me.polygons.foreach_set('use_smooth', np.ones(t, bool)); me.normals_split_custom_set_from_vertices(N.astype('f4'))
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    return o


alb = np.array([J['albedo'][k] for k in J['names']])[D['MAT']]
emits = np.array([J['mats'][k]['emit'] > 0 for k in J['names']])[D['MAT']]
flat = lambda a, q: a[q].reshape(-1, a.shape[-1])
obj, corner = {}, {}
for k, name in enumerate(('map', 'vert', 'glass')):
    q = (D['kind'] == k)
    if not q.any():
        continue
    P, N, C = flat(D['P'], q), flat(D['N'], q), np.repeat(alb[q], 3, 0)
    if name == 'map':
        obj[name] = make(name, P, N, np.arange(len(P)), flat(D['uv1'], q), C)
    else:  # corners that share a place and a direction share their light
        key = np.c_[np.round(P * 5000), np.round(N * 60), np.repeat(D['MAT'][q], 3)].astype('i4')
        _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
        glow = np.repeat(emits[q], 3)
        tri = inv.reshape(-1, 3); ok = (tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])
        _, one = np.unique(np.sort(tri, 1), axis=0, return_index=True)
        ok[np.setdiff1d(np.arange(len(tri)), one)] = False  # no slivers, no face twice
        obj[name] = make(name, P[first], N[first], tri[ok].ravel(), None, C[first])
        np.save(W + f'inv_{name}.npy', inv.ravel().astype('i4'))
        if name == 'vert' and glow.any():  # silk and stained glass let light through: they must not shade their own lamps
            me = obj[name].data
            m2 = m.copy(); m2.name = 'silk'
            t2 = m2.node_tree; tr = t2.nodes.new('ShaderNodeBsdfTransparent'); mm = t2.nodes.new('ShaderNodeMixShader'); lp2 = t2.nodes.new('ShaderNodeLightPath')
            bs2 = next(x for x in t2.nodes if x.type == 'BSDF_DIFFUSE'); o2 = next(x for x in t2.nodes if x.type == 'OUTPUT_MATERIAL')
            t2.links.new(lp2.outputs['Is Camera Ray'], mm.inputs[0]); t2.links.new(tr.outputs[0], mm.inputs[1]); t2.links.new(bs2.outputs[0], mm.inputs[2]); t2.links.new(mm.outputs[0], o2.inputs[0])
            me.materials.append(m2)
            me.polygons.foreach_set('material_index', emits[q][ok].astype('i4')); me.update()

lights = dict(fire=[], candle=[], sky=[], sun=[], ao=[])


def lamp(kind, d, o_at, rot=None):
    o = bpy.data.objects.new(kind, d); o.location = o_at
    if rot:
        o.rotation_euler = rot
    sc.collection.objects.link(o); lights[kind].append(o)


for L in J['lights']:
    d = bpy.data.lights.new('l', 'POINT'); d.energy, d.color, d.shadow_soft_size = L['w'], L['c'], max(.015, L['r'])
    lamp('fire' if L['group'] == 'fire' else 'candle', d, L['p'])
pan = np.array(J['panes'])
side = [('x', c) for c in (-2.9, .35, 3.6)] + [('y', c) for c in (-3.05, 3.05)]
for ax, c0 in [] if J.get('space') else [('x', w) for w in J['windows']] if J.get('windows') else side:  # one sheet of sky per window, just outside
    mid = pan.mean(1)
    q = np.array(c0).reshape(-1, 3) if J.get('windows') else pan[(np.abs(mid[:, 1] - c0) < 1) & (mid[:, 0] > 4.7) if ax == 'x' else (np.abs(mid[:, 0] - c0) < 1) & (mid[:, 1] > 5.6)].reshape(-1, 3)
    lo, hi = q.min(0), q.max(0); c = (lo + hi) / 2; o_ = Vector((1, 0, 0) if ax == 'x' else (0, 1, 0))
    d = bpy.data.lights.new('p', 'AREA'); d.shape = 'RECTANGLE'; d.size, d.size_y = max(hi[0] - lo[0], hi[1] - lo[1]), hi[2] - lo[2]
    d.energy = d.size * d.size_y * 4
    lamp('sky', d, Vector(c) + o_ * .15, o_.to_track_quat('Z', 'Y').to_euler())
d = bpy.data.lights.new('sun', 'SUN'); d.energy, d.angle = 3.14159, .03
lamp('sun', d, (0, 0, 0), Vector(J['sun']).to_track_quat('Z', 'Y').to_euler())
sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True; sc.world.node_tree.nodes['Background'].inputs[1].default_value = 0
sc.world.light_settings.distance = 1.2
sc.render.engine = 'CYCLES'; c = sc.cycles
c.use_adaptive_sampling = False; c.max_bounces = c.diffuse_bounces = 6; c.transparent_max_bounces = 16; c.sample_clamp_indirect = 3; c.use_denoising = False
sc.render.bake.margin = 0; sc.render.use_persistent_data = True
if os.environ.get('GPU'):
    pr = bpy.context.preferences.addons['cycles'].preferences
    for t in ('HIP', 'OPTIX', 'CUDA'):
        try:
            pr.compute_device_type = t
        except TypeError:
            continue
        pr.get_devices()
        if any(x.type == t for x in pr.devices):
            for x in pr.devices:
                x.use = x.type == t
            c.device = 'GPU'
            print('device', t, [x.name for x in pr.devices if x.use], flush=True)
            break


def bake(name, layer, d, spp):
    o = obj[name]
    path = f'{W}b_{name}_{layer}_{d}.npy'
    if os.path.exists(path):
        return
    for k, v in lights.items():
        for x in v:
            x.hide_render = k != layer
    if J.get('space'):  # an open sky, the same on every side
        sc.world.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1); sc.world.node_tree.nodes['Background'].inputs[1].default_value = float(layer == 'sky')
    if 'glass' in obj:
        obj['glass'].hide_render = name != 'glass'  # crystal casts no dark shadow
    tilt(d); c.samples = spp; t = time.time()
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    kw = dict(type='AO', use_clear=True, margin=0) if layer == 'ao' else dict(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'} if layer != 'sun' else {'DIRECT'}, use_clear=True, margin=0)
    if name == 'map':
        im = bpy.data.images.new('t', RES, RES, float_buffer=True, alpha=True); im.generated_color = (0, 0, 0, 0); img.image = im
        bpy.ops.object.bake(target='IMAGE_TEXTURES', **kw); a = np.empty(RES * RES * 4, 'f4'); im.pixels.foreach_get(a); a = a.reshape(RES, RES, 4); bpy.data.images.remove(im)
    else:
        me = o.data; at = me.color_attributes.get('lit') or me.color_attributes.new('lit', 'FLOAT_COLOR', 'POINT'); me.color_attributes.active_color = me.color_attributes['lit']
        bpy.ops.object.bake(target='VERTEX_COLORS', **kw); a = np.empty(len(me.vertices) * 4, 'f4'); me.color_attributes['lit'].data.foreach_get('color', a); a = a.reshape(-1, 4)
    np.save(path + '.part.npy', a[..., :3].astype('f2' if name == 'map' else 'f4')); os.replace(path + '.part.npy', path)
    print('BAKED', name, layer, d, round(time.time() - t, 1), 's  mean', float(a[..., :3].mean()), flush=True)


for w in WHAT:
    name, layer = w.split(':')
    if name not in obj:
        continue
    for d in (0, 1, 2) if layer in ('candle', 'sky') and name != 'glass' else (None,):
        bake(name, layer, d, SPP * (2 if name != 'map' else 1) // (4 if layer in ('ao', 'sun') else 1))
print('ALL DONE', flush=True)
