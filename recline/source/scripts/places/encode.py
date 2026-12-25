"""Turns one place's rendered seats into web files: python encode.py great_hall OUT WEB

OUT/s0, OUT/s1 ... hold warm, sky, sun and mask EXRs. WEB gets the same folders with WebP pictures and depth.bin.
"""
import importlib
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from PIL import Image

name, src, web = sys.argv[1:4]
place = importlib.import_module(name)
GAIN = 10.0
DAY = 0.3  # daylight is stored as if from a neutral sky of this strength, so that bright moods have fine enough steps to work with
o = place.OUTSIDE
NIGHT = np.array([o['strength'] * c for c in o['tint']], 'f4')


def read(p):
    im = bpy.data.images.load(os.path.abspath(p))
    im.colorspace_settings.name = 'Non-Color'
    w, h = im.size
    a = np.empty(w * h * im.channels, 'f4')
    im.pixels.foreach_get(a)
    a = a.reshape(h, w, im.channels)[::-1, :, :3].copy()
    bpy.data.images.remove(im)
    return a


def encode(a):
    x = np.maximum(a, 0) * GAIN
    e = (x / (1 + x)) ** (1 / 2.2) * 255
    e += np.random.default_rng(0).random(e.shape[:2])[..., None] - 0.5  # hides steps in the shadows
    return Image.fromarray(e.round().clip(0, 255).astype('u1'))


seats = []
for k, (x, y, z, turn, label) in enumerate(place.SEATS):
    a, b = f'{src}/s{k}', f'{web}/s{k}'
    if not all(os.path.exists(f'{a}/{n}.exr') for n in ('warm', 'sky', 'sun', 'mask')):
        continue
    os.makedirs(b, exist_ok=True)
    for n, q in (('warm', 92), ('sky', 90), ('sun', 90)):
        layer = read(f'{a}/{n}.exr')
        if n == 'sky':
            layer = layer / NIGHT * DAY
        encode(layer).save(f'{b}/{n}.webp', quality=q, method=5)
    m = read(f'{a}/mask.exr')
    h, w = m.shape[:2]
    glass = m[..., 0].clip(0, 1)
    ys, xs = np.where(glass > 0.01)
    seat = {'dir': f's{k}', 'label': label, 'at': [x, z, -y], 'turn': turn}
    if len(xs):
        x0, x1 = max(0, xs.min() - 2), min(w, xs.max() + 3)
        y0, y1 = max(0, ys.min() - 2), min(h, ys.max() + 3)
        Image.fromarray((glass[y0:y1, x0:x1] * 255).astype('u1')).convert('RGB').save(f'{b}/mask.webp', quality=90)
        seat['mask'] = [x0 / w, 1 - y1 / h, (x1 - x0) / w, (y1 - y0) / h]
    dw, dh = 1024, 512
    d = np.asarray(Image.fromarray(m[..., 1].astype('f4')).resize((dw, dh), Image.BOX))
    ((1 / np.maximum(d, 0.063) - 1) * 4096).clip(0, 65535).astype('<u2').tofile(f'{b}/depth.bin')
    seats.append(seat)
meta = {'seats': seats, 'depth': [1024, 512], 'night': [round(float(v) / DAY, 5) for v in NIGHT], **place.LIGHT}
if hasattr(place, 'PANE'):
    p = place.PANE
    meta['pane'] = [-p['y'], p['half'], p['light'], p['inset']]
    meta['rows'] = [p['low'], p['transom'], p['high'], 0]
json.dump(meta, open(f'{web}/place.json', 'w'), indent=1)
print(name, len(seats), 'seats,', sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(web) for f in fs) // 1024, 'KB')
