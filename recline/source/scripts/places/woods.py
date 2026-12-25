"""Photographed places, from CC0 360-degree photographs on polyhaven.com: python woods.py ../../public/places

Writes <place>/<photo>.webp: color as the rendered rooms store it, and in alpha how much of each pixel is sky, so
that a mood can change the sky behind the leaves.
"""
import json
import math
import os
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from PIL import Image

from kit import ASSETS

GAIN = 10.0
W = 6144
PHOTOS = {
    'pines': ('forest_slope', 'misty_pines', 'sunset_forest', 'snowy_forest'),
    'mossy-wood': ('mossy_forest', 'whipple_creek_regional_park_04', 'rainforest_trail', 'monks_forest', 'woods', 'epping_forest_01'),
    'snowy-wood': ('snowy_forest_path_01', 'snowy_forest_path_02', 'snowy_hillside'),
    'dark-forest': ('forest_grove', 'dark_autumn_forest', 'xanderklinge', 'felsenlabyrinth', 'muddy_autumn_forest'),
    'castle-courts': ('historic_cloister_passage', 'cambridge', 'bellapais_abbey_cloister', 'zavelstein', 'cobblestone_parish_road'),
    'london': ('leadenhall_market', 'roof_garden', 'canary_wharf', 'greenwich_park'),
}

SKY = {'canary_wharf': .85, 'greenwich_park': .16}  # what counts as sky, against its brightest part: more by glass towers, less under blue
LOW = {'xanderklinge': 24}  # no sky below this many degrees up: a waterfall is as bright


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'recline-asset-fetch/0.1'}), timeout=300).read()


def fetch(name):
    path = f'{ASSETS}/hdri8k/{name}.hdr'
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        data = get(json.loads(get('https://api.polyhaven.com/files/' + name))['hdri']['8k']['hdr']['url'])
        open(path + '.part', 'wb').write(data)
        os.replace(path + '.part', path)
    return path


def convert(place, name, out):
    im = bpy.data.images.load(fetch(name))
    im.colorspace_settings.name = 'Non-Color'
    im.scale(W, W // 2)
    a = np.empty(W * (W // 2) * im.channels, 'f4')
    im.pixels.foreach_get(a)
    a = a.reshape(W // 2, W, im.channels)[::-1, :, :3].copy()
    bpy.data.images.remove(im)
    lum = a @ np.array([.2126, .7152, .0722], 'f4')
    up = lum[: W // 4]
    sky = np.percentile(up, 90)
    land = np.percentile(lum[W // 4: W * 3 // 8], 50)
    lat = 90 - (np.arange(W // 2) + .5) * 360 / W
    t = np.clip((np.log(lum + 1e-6) - math.log(max(sky * SKY.get(name, .5), land * 1.5))) / math.log(1.9), 0, 1)
    # Sunlit leaves are green or gold; open sky is white or blue.
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    t *= np.clip((b / np.maximum(np.maximum(r, g), 1e-6) - .55) / .25, 0, 1)
    t *= np.clip((lat - LOW.get(name, -1)) / 4, 0, 1)[:, None]
    a = a / land * .045
    x = np.clip(a, 0, 3) * GAIN
    e = (x / (1 + x)) ** (1 / 2.2) * 255
    rgba = np.dstack([e, 255 - t * 225]).round().clip(0, 255).astype('u1')
    os.makedirs(f'{out}/{place}', exist_ok=True)
    f = f'{out}/{place}/{name}.webp'
    Image.fromarray(rgba).save(f, quality=84, method=4, alpha_quality=80)
    print(place, name, os.path.getsize(f) // 1024, 'KB', 'sky/land', round(float(sky / land), 1), flush=True)


if __name__ == '__main__':
    todo = [(p, n) for p, names in PHOTOS.items() for n in names]
    with ThreadPoolExecutor(3) as pool:
        for (p, n), _ in zip(todo, pool.map(lambda t: fetch(t[1]), todo)):
            if not os.path.exists(f'{sys.argv[1]}/{p}/{n}.webp'):
                convert(p, n, sys.argv[1])
