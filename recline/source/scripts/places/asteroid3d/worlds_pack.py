"""Packs the colour maps: light in full detail as one grey picture, colour (each channel over the light, halved) at half the size. Compressing to blocks would leave patches of false colour.
Run: python worlds_pack.py [name,name]: WORK/tex/a_<name>.png to sky/y_<name>.webp and sky/c_<name>.webp"""
import glob
import os
import sys

import cv2
import numpy as np
from PIL import Image

from worlds_lib import OUT, WORK, byte

only = sys.argv[1].split(',') if len(sys.argv) > 1 else None
for f in sorted(glob.glob(WORK + 'tex/a_*.png')):
    name = os.path.basename(f)[2:-4]
    if only and name not in only:
        continue
    a = np.asarray(Image.open(f)).astype('f4') / 255
    h, w = a.shape[:2]
    y = np.maximum(a @ np.array([.35, .5, .15], 'f4'), .004)
    small = lambda v: cv2.resize(v, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
    c = small(a) / small(y)[..., None] * .5
    Image.fromarray(byte(y)).save(OUT + f'y_{name}.webp', quality=91, method=6)
    Image.fromarray(byte(c.clip(0, 1))).save(OUT + f'c_{name}.webp', quality=88, method=6)
    print(name, *(os.path.getsize(OUT + f'{k}_{name}.webp') // 1000 for k in 'yc'), 'kB', flush=True)
