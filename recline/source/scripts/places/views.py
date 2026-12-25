"""Pictures of the outdoors for the calmer moods, from CC0 360-degree photographs: python views.py ../../public/views"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from PIL import Image

from kit import ASSETS

GAIN = 10.0
# mood: photograph, degrees to turn it so its best side is ahead, brightness of its sky, tint
VIEWS = {
    'sunny': ('evening_meadow', 0, .62, (1, 1, 1)),
    'dusk': ('sunset_meadow_path', 0, .62, (1.08, .92, .98)),
    'fog': ('misty_pines', 0, .62, (.97, 1, 1.03)),
    'snow': ('snowy_forest_path_01', 0, .62, (1, 1, 1.02)),
    # the ski chalet has snow on the ground whatever the weather
    'alp-sunny': ('stierberg_sunrise', 150, .62, (1.05, 1, .95)),
    'alp-dusk': ('stierberg_sunrise', 150, .45, (1.25, .86, .92)),
    'alp-snow': ('snowy_hillside', -30, .55, (1, 1, 1.02)),
}
for mood, (name, turn, sky, tint) in VIEWS.items():
    if sys.argv[2:] and mood not in sys.argv[2:]:
        continue
    im = bpy.data.images.load(f'{ASSETS}/hdri/{name}.hdr')
    im.colorspace_settings.name = 'Non-Color'
    w, h = im.size
    a = np.empty(w * h * im.channels, 'f4')
    im.pixels.foreach_get(a)
    a = a.reshape(h, w, im.channels)[::-1, :, :3]
    a = a[: round(h * 110 / 180)]  # from straight up to 20 degrees below the horizon
    a = np.roll(a, -round(turn / 360 * w), 1)
    lum = a @ np.array([.2126, .7152, .0722], 'f4')
    a = a / np.percentile(lum[: h // 2], 60) * sky * np.array(tint, 'f4')
    x = np.minimum(a, 30) * GAIN
    e = (x / (1 + x)) ** (1 / 2.2) * 255
    Image.fromarray(e.round().clip(0, 255).astype('u1')).save(f'{sys.argv[1]}/{mood}.webp', quality=88, method=5)
    print(mood, os.path.getsize(f'{sys.argv[1]}/{mood}.webp') // 1024, 'KB')
