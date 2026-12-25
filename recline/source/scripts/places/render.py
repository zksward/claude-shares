"""Path-traces a place into the layers the reader blends live.

    python render.py storm_window OUTDIR --width 2048 --samples 32 [--view]

Layers: warm.exr (candles and lamps), sky.exr (light from outside), mask.exr (glass), depth.exr (metres from the eye).
`pack.py` turns the layers into web files.
"""
import argparse
import importlib
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy

ap = argparse.ArgumentParser()
ap.add_argument('place')
ap.add_argument('out')
ap.add_argument('--width', type=int, default=2048)
ap.add_argument('--samples', type=int, default=32)
ap.add_argument('--layers', default='warm,sky,mask')
ap.add_argument('--crop', help='x0,x1,y0,y1 as fractions, y up: render only this part')
ap.add_argument('--strips', type=int, default=0, help='render in this many upright strips, skipping any already on disk, so that a stopped render can carry on')
ap.add_argument('--seats', help='which of the place\'s SEATS to render, as 0,1,4 or all; each goes to its own folder OUT/s0, OUT/s1 ...')
ap.add_argument('--gpu', action='store_true', help='render on the graphics card')
a = ap.parse_args()
a.out = os.path.abspath(a.out)  # Blender on Windows takes a relative path from the root of the drive
os.makedirs(a.out, exist_ok=True)
place = importlib.import_module(a.place)
t = time.time()
sc = place.build()
print('built', round(time.time() - t, 1), 's', len(bpy.data.objects), 'objects', flush=True)

cam = bpy.data.cameras.new('eye')
cam.type = 'PANO'
cam.panorama_type = 'EQUIRECTANGULAR'
cam.clip_start = 0.02
eye = bpy.data.objects.new('eye', cam)
sc.collection.objects.link(eye)
eye.location = place.EYE
eye.rotation_euler = (math.pi / 2, 0, 0)
SEATS = None
if a.seats:
    SEATS = range(len(place.SEATS)) if a.seats == 'all' else [int(k) for k in a.seats.split(',')]
sc.camera = eye

r = sc.render
r.engine = 'CYCLES'
r.resolution_x, r.resolution_y = a.width, a.width // 2
r.image_settings.file_format = 'OPEN_EXR'
r.image_settings.color_depth = '16'
r.use_persistent_data = True
if a.crop:
    r.use_border = True
    r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = map(float, a.crop.split(','))
c = sc.cycles
c.samples = a.samples
if a.gpu:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        prefs.get_devices()
        cards = [d for d in prefs.devices if d.type == kind]
        if cards:
            for d in prefs.devices:
                d.use = d.type == kind
            break
    else:
        sys.exit('no graphics card that Cycles can use')
    c.device = 'GPU'
    c.denoising_use_gpu = True
    print('rendering on', kind, [d.name for d in cards], flush=True)
c.use_adaptive_sampling = True
c.adaptive_threshold = 0.02
c.use_denoising = True
c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
c.max_bounces = 7
c.diffuse_bounces = 4
c.glossy_bounces = 4
c.transparent_max_bounces = 12
c.sample_clamp_indirect = 4
c.caustics_reflective = c.caustics_refractive = False
c.blur_glossy = 0.5

o = place.OUTSIDE
w = bpy.data.worlds.new('w')
sc.world = w
w.use_nodes = True
nt = w.node_tree
bg = nt.nodes['Background']
env = nt.nodes.new('ShaderNodeTexEnvironment')
from kit import ASSETS
env.image = bpy.data.images.load(f"{ASSETS}/hdri/{o['hdri']}.hdr")
co = nt.nodes.new('ShaderNodeTexCoord')
mp = nt.nodes.new('ShaderNodeMapping')
mp.inputs['Rotation'].default_value = (0, 0, math.radians(o['turn']))
nt.links.new(co.outputs['Generated'], mp.inputs[0])
nt.links.new(mp.outputs[0], env.inputs[0])
bw = nt.nodes.new('ShaderNodeRGBToBW')
nt.links.new(env.outputs[0], bw.inputs[0])
tint = nt.nodes.new('ShaderNodeMix')
tint.data_type = 'RGBA'
tint.blend_type = 'MULTIPLY'
tint.inputs['Factor'].default_value = 1
tint.inputs['B'].default_value = (*o['tint'], 1)
nt.links.new(bw.outputs[0], tint.inputs['A'])
nt.links.new(tint.outputs['Result'], bg.inputs[0])
lp = nt.nodes.new('ShaderNodeLightPath')  # the view through the glass is drawn live, so the camera sees black there
k = nt.nodes.new('ShaderNodeMath')
k.operation = 'SUBTRACT'
k.inputs[0].default_value = 1
seen = nt.nodes.new('ShaderNodeMath')  # places without a live view keep the sky, dimmed to suit a night photograph
seen.operation = 'MULTIPLY'
seen.inputs[1].default_value = 1 - o.get('seen', 0)
nt.links.new(lp.outputs['Is Camera Ray'], seen.inputs[0])
nt.links.new(seen.outputs[0], k.inputs[1])
gain = nt.nodes.new('ShaderNodeMath')
gain.operation = 'MULTIPLY'
nt.links.new(k.outputs[0], gain.inputs[0])
nt.links.new(gain.outputs[0], bg.inputs[1])


def portal():
    """Aim samples at the window: far less noise in the light from outside."""
    if not hasattr(place, 'WX'):
        return []
    l = bpy.data.lights.new('portal', 'AREA')
    l.shape = 'RECTANGLE'
    l.size, l.size_y = 2 * place.WX, place.WZ1 - place.WZ0
    l.cycles.is_portal = True
    p = bpy.data.objects.new('portal', l)
    p.location = (0, place.F + place.DEEP + .1, (place.WZ0 + place.WZ1) / 2)
    p.rotation_euler = (-math.pi / 2, 0, 0)
    sc.collection.objects.link(p)
    return [p]


portals = portal()
warm = [x for x in bpy.data.objects if x.get('warm')]
day = [x for x in bpy.data.objects if x.get('day')]  # daylight that bounces further than we trace: only in the sky layer
for x in day:
    x.hide_render = True
vl = sc.view_layers[0]


def read_exr(OpenEXR, path):
    import numpy as np
    ch = OpenEXR.File(path).channels()
    if 'RGB' in ch or 'RGBA' in ch:
        return ch['RGB' if 'RGB' in ch else 'RGBA'].pixels[..., :3].astype('f4')
    return np.stack([ch[c].pixels for c in 'RGB'], -1).astype('f4')


def shoot(name):
    if SEATS is None:
        return shoot_to(a.out, name)
    for k in SEATS:
        x, y, z, turn, _ = place.SEATS[k]
        out = f'{a.out}/s{k}'
        if os.path.exists(f'{out}/{name}.exr'):
            continue
        os.makedirs(out, exist_ok=True)
        eye.location = (x, y, z)
        eye.rotation_euler = (math.pi / 2, 0, -math.radians(turn))
        shoot_to(out, name)


def shoot_to(folder, name):
    t = time.time()
    if a.strips:
        import numpy as np
        import OpenEXR
        whole = np.zeros((a.width // 2, a.width, 3), 'f4')
        pad = 48 / a.width  # the denoiser needs to see past the edge of a strip
        r.use_border, r.use_crop_to_border = True, True
        r.border_min_y, r.border_max_y = 0, 1
        for i in range(a.strips):
            f = f'{folder}/{name}-{a.width}-{i}.exr'
            x0, x1 = max(0, i / a.strips - pad), min(1, (i + 1) / a.strips + pad)
            if not os.path.exists(f):
                r.border_min_x, r.border_max_x = x0, x1
                r.filepath = f'{folder}/part.exr'
                bpy.ops.render.render(write_still=True)
                os.replace(r.filepath, f)
                print(name, i + 1, 'of', a.strips, round(time.time() - t, 1), 's', flush=True)
            part = read_exr(OpenEXR, f)
            lo, hi = round(i / a.strips * a.width), round((i + 1) / a.strips * a.width)
            at = lo - round(x0 * a.width)
            whole[:, lo:hi] = part[:, at:at + hi - lo]
        OpenEXR.File({'compression': OpenEXR.ZIP_COMPRESSION, 'type': OpenEXR.scanlineimage}, {'RGB': OpenEXR.Channel(whole)}).write(f'{folder}/{name}.exr')
        return
    r.filepath = f'{folder}/{name}-part.exr'
    bpy.ops.render.render(write_still=True)
    os.replace(r.filepath, f'{folder}/{name}.exr')  # a file under its final name is always whole
    print(name, round(time.time() - t, 1), 's', flush=True)


layers = a.layers.split(',')
if 'warm' in layers:
    gain.inputs[1].default_value = 0
    for p in portals:
        p.hide_render = True
    shoot('warm')
if 'sky' in layers:
    gain.inputs[1].default_value = o['strength'] * 10
    for x in warm:
        x.hide_render = True
    for p in portals:
        p.hide_render = False
    for x in day:
        x.hide_render = False
    shoot('sky')
    for x in day:
        x.hide_render = True
if 'sun' in layers:
    # White sunlight alone; the reader colors it to suit the mood.
    gain.inputs[1].default_value = 0
    for x in warm + portals:
        x.hide_render = True
    l = bpy.data.lights.new('sun', 'SUN')
    l.energy, l.angle = 4, math.radians(.6)
    lo = bpy.data.objects.new('sun', l)
    s = place.SUN
    lo.rotation_euler = (math.radians(90 - s['height']), 0, math.radians(180 - s['turn']))
    sc.collection.objects.link(lo)
    shoot('sun')
    lo.hide_render = True
if 'mask' in layers:
    # Open sky counts as glass: whatever is out there is drawn live.
    nt.links.remove(bg.inputs[0].links[0])
    nt.links.remove(bg.inputs[1].links[0])
    bg.inputs[0].default_value, bg.inputs[1].default_value = (1, 0, 0, 1), 1
    # Red: glass. Green and blue: nothing. Depth comes from the same pass, as 1/(1+metres) so that it averages well.
    gain.inputs[1].default_value = 0
    for x in warm:
        x.hide_render = True
    m = bpy.data.materials.new('mask')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission')
    com = nt.nodes.new('ShaderNodeCombineColor')
    oi = nt.nodes.new('ShaderNodeObjectInfo')
    lp = nt.nodes.new('ShaderNodeLightPath')
    add = nt.nodes.new('ShaderNodeMath')
    add.inputs[1].default_value = 1
    div = nt.nodes.new('ShaderNodeMath')
    div.operation = 'DIVIDE'
    div.inputs[0].default_value = 1
    nt.links.new(oi.outputs['Object Index'], com.inputs[0])
    nt.links.new(lp.outputs['Ray Length'], add.inputs[0])
    nt.links.new(add.outputs[0], div.inputs[1])
    nt.links.new(div.outputs[0], com.inputs[1])
    nt.links.new(com.outputs[0], em.inputs[0])
    nt.links.new(em.outputs[0], out.inputs[0])
    for x in bpy.data.objects:
        x.pass_index = 1 if x.get('pane') else 0
        if x.get('ghost'):  # smoke and blown glass: what lies beyond them is what counts
            x.hide_render = True
    vl.material_override = m
    c.use_denoising = False
    c.use_adaptive_sampling = False
    c.samples = 16
    r.image_settings.color_depth = '32'
    shoot('mask')
