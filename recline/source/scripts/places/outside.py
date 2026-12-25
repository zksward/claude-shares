"""Renders a modeled place out of doors into pictures like the photographed ones: python outside.py redwoods OUT --seats all --gpu

For each seat, two pictures: s0.exr under a bright overcast sky, and s0-sun.exr with sunlight through the leaves. Each keeps how
much open sky there is and how far off things are. `pack` turns them into web pictures: python outside.py redwoods OUT --pack DIR
"""
import argparse
import importlib
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('place')
ap.add_argument('out')
ap.add_argument('--seats', default='all')
ap.add_argument('--light', default='sky,sun')
ap.add_argument('--width', type=int, default=6144)
ap.add_argument('--samples', type=int, default=64)
ap.add_argument('--gpu', action='store_true')
ap.add_argument('--look', help='yaw,pitch,fov: an ordinary view instead of the whole sphere')
ap.add_argument('--pack')
a = ap.parse_args()
a.out = os.path.abspath(a.out)
os.makedirs(a.out, exist_ok=True)
FAR = 300.0


def blue_sky():
    """A photographed sky, sun at the middle column, scaled so that clear blue is a comfortable brightness."""
    from kit import ASSETS
    im = bpy.data.images.load(f'{ASSETS}/hdri/kloofendal_48d_partly_cloudy_puresky.hdr')
    im.colorspace_settings.name = 'Non-Color'
    w, h = im.size
    s = np.empty(w * h * im.channels, 'f4')
    im.pixels.foreach_get(s)
    s = s.reshape(h, w, im.channels)[::-1, :, :3]
    lum = s.sum(2)
    s = np.roll(s, w // 2 - int(np.argmax(lum[: h // 2].max(0))), 1)
    s = s / np.median(s[h // 6: h // 2] @ np.array([.2126, .7152, .0722], 'f4')) * .30
    grey = s.mean(2, keepdims=True)
    s = np.maximum(grey + (s - grey) * 1.35, 0)
    return s / (1 + s * .45)


def pack():
    import OpenEXR
    from PIL import Image
    place = importlib.import_module(a.place)
    clear = blue_sky()
    os.makedirs(a.pack, exist_ok=True)
    for f in sorted(os.listdir(a.out)):
        if not f.endswith('.exr') or 'part' in f:
            continue
        ch = {}
        for p in OpenEXR.File(f'{a.out}/{f}', separate_channels=True).parts:
            ch.update({k: v.pixels for k, v in p.channels.items()})

        def get(tail):
            return next(v for k, v in ch.items() if k.endswith(tail)).astype('f4')
        rgb = np.dstack([get('Combined.' + c) for c in 'RGB'])
        al = np.clip(get('Combined.A'), 0, 1)
        mist = next(v for k, v in ch.items() if 'Mist' in k).astype('f4')
        w = rgb.shape[1]
        lat = np.radians(90 - (np.arange(w // 2) + .5) * 360 / w)[:, None]
        hit = np.clip((mist - (1 - al)) / np.maximum(al, 1e-3), 0, 1) * FAR
        sun = '-sun' in f
        # Everything is measured against the ground, so that each seat comes out equally bright.
        lum = rgb @ np.array([.2126, .7152, .0722], 'f4')
        low = slice(w // 4, w * 3 // 8)
        seen = lum[low][al[low] > .9]
        land = max(np.median(seen), getattr(place, 'BRIGHT', .22) * np.percentile(seen, 98))  # from inside a hollow tree, set by the light outside
        up = np.clip(np.sin(lat), 0, 1)[..., None]
        air = land * np.array((1.9, 2.05, 1.85) if not sun else (3.6, 3.5, 2.6), 'f4') * (1 + .5 * up)  # far trunks fade into the light between them
        thin = np.exp(-(np.maximum(hit - 8, 0) / 135) ** 1.15)[..., None]
        rgb = rgb * thin + air * al[..., None] * (1 - thin)
        sky = land * np.array((.72, .86, 1.0), 'f4') * (15 if sun else 11) * (1 + .4 * np.exp(-np.maximum(lat, 0) * 3))[..., None]
        x = (rgb + sky * (1 - al)[..., None]) / land * .045
        if sun:   # the sunny mood shows this picture's own sky
            turn = place.SEATS[int(f[1:].split('-')[0])][3]
            az = turn + (np.arange(w) + .5) / w * 360 - 180 - place.SUN['turn']
            u = ((az / 360 + .5) % 1 * clear.shape[1]).astype(int)
            v = ((np.arange(w // 2) + .5) / (w // 2) * clear.shape[0]).astype(int)
            x = rgb / land * .031 + clear[v][:, u] * (1 - al)[..., None]
        x = np.clip(x, 0, 3) * 10
        e = (x / (1 + x)) ** (1 / 2.2) * 255
        g = np.random.default_rng(1).uniform(-.5, .5, e.shape)
        out = np.dstack([e + g, 255 - (1 - al) * 225]).round().clip(0, 255).astype('u1')
        out = np.roll(out, w // 4, 1)  # where the reader takes ahead to be
        name = f'{a.pack}/{f[:-4]}.webp'
        Image.fromarray(out).save(name, quality=84, method=4, alpha_quality=80)
        print(f, os.path.getsize(name) // 1024, 'KB', flush=True)


if a.pack:
    pack()
    sys.exit()

place = importlib.import_module(a.place)
t = time.time()
sc = place.build()
print('built', round(time.time() - t, 1), 's', len(bpy.data.objects), 'objects', flush=True)
cam = bpy.data.cameras.new('eye')
eye = bpy.data.objects.new('eye', cam)
sc.collection.objects.link(eye)
sc.camera = eye
cam.clip_start, cam.clip_end = .02, 1000
r = sc.render
r.engine = 'CYCLES'
r.film_transparent = True
r.use_persistent_data = True
look = tuple(map(float, a.look.split(','))) if a.look else None
if look:
    r.resolution_x, r.resolution_y = a.width, a.width * 3 // 4
    cam.angle = math.radians(look[2])
else:
    cam.type, cam.panorama_type = 'PANO', 'EQUIRECTANGULAR'
    r.resolution_x, r.resolution_y = a.width, a.width // 2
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
        if [d for d in prefs.devices if d.type == kind]:
            for d in prefs.devices:
                d.use = d.type == kind
            c.device = 'GPU'
            break
    else:
        sys.exit('no graphics card that Cycles can use')
c.use_adaptive_sampling, c.adaptive_threshold = True, .03
c.use_denoising, c.denoiser = True, 'OPENIMAGEDENOISE'
c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = 7, 5, 2, 6, 24
c.sample_clamp_indirect, c.sample_clamp_direct = 6, 14
c.caustics_reflective = c.caustics_refractive = False
vl = sc.view_layers[0]
vl.use_pass_mist = True
w = bpy.data.worlds.new('sky')
sc.world = w
w.mist_settings.start, w.mist_settings.depth, w.mist_settings.falloff = 0, FAR, 'LINEAR'
w.use_nodes = True
nt = w.node_tree
bg = nt.nodes['Background']
geo, sep, rng, mix = (nt.nodes.new(n) for n in ('ShaderNodeTexCoord', 'ShaderNodeSeparateXYZ', 'ShaderNodeMapRange', 'ShaderNodeMix'))
mix.data_type = 'RGBA'
nt.links.new(geo.outputs['Generated'], sep.inputs[0])
nt.links.new(sep.outputs['Z'], rng.inputs[0])
rng.inputs[1].default_value, rng.inputs[2].default_value = 0, .9
nt.links.new(rng.outputs[0], mix.inputs['Factor'])
nt.links.new(mix.outputs['Result'], bg.inputs[0])
l = bpy.data.lights.new('sun', 'SUN')
l.energy, l.angle, l.color = 9, math.radians(.7), (1, .86, .66)
sun = bpy.data.objects.new('sun', l)
sun.rotation_euler = (math.radians(90 - place.SUN['height']), 0, math.radians(180 - place.SUN['turn']))
sc.collection.objects.link(sun)
s = r.image_settings
try:
    s.media_type = 'MULTI_LAYER_IMAGE'
except (AttributeError, TypeError):
    pass
s.file_format = 'OPEN_EXR_MULTILAYER' if not look else s.file_format
if look:
    s.media_type = 'IMAGE'
    s.file_format = 'JPEG'
    r.film_transparent = False
    sc.view_settings.exposure = getattr(place, 'EXPOSURE', 1.6)
else:
    s.color_depth = '16'
lamps = [x for x in bpy.data.objects if x.get('lamp')]   # lit when it is dull, out in the sun
seats = range(len(place.SEATS)) if a.seats == 'all' else map(int, a.seats.split(','))
for k in seats:
    x, y, z, turn, _ = place.SEATS[k]
    eye.location = (x, y, z)
    eye.rotation_euler = (math.pi / 2 + math.radians(look[1] if look else 0), 0, -math.radians(turn + (look[0] if look else 0)))
    for light in a.light.split(','):
        name = f'{a.out}/s{k}' + ('-sun' if light == 'sun' else '')
        if not look and os.path.exists(name + '.exr'):
            continue
        sunny = light == 'sun'
        sun.hide_render = not sunny
        for x_ in lamps:
            x_.hide_render = sunny
        mix.inputs['A'].default_value = (.75, .86, 1.0, 1) if sunny else (.8, .88, 1.0, 1)
        mix.inputs['B'].default_value = (.32, .52, 1.0, 1) if sunny else (.92, .97, 1.0, 1)
        bg.inputs[1].default_value = .8 if sunny else 1.3
        t = time.time()
        r.filepath = name + '-part'
        bpy.ops.render.render(write_still=True)
        ext = '.jpg' if look else '.exr'
        os.replace(name + '-part' + ext, name + ext)
        print(name, round(time.time() - t, 1), 's', flush=True)
