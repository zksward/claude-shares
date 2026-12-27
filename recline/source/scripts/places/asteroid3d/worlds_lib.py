"""What the makers of the heavens share: the C helpers, colour, spheres and files."""
import ctypes as C
import os
import subprocess

import numpy as np
from PIL import Image, ImageFile

Image.MAX_IMAGE_PIXELS = None
ImageFile.LOAD_TRUNCATED_IMAGES = True
HERE = os.path.dirname(os.path.abspath(__file__))
SPACE = os.environ.get('SPACE', '/home/user/space')
DL, WORK, OUT = SPACE + '/dl/', SPACE + '/worlds/', SPACE + '/build/sky/'
THREADS = os.environ.setdefault('OMP_NUM_THREADS', '4')
os.makedirs(WORK + 'tex', exist_ok=True)
os.makedirs(OUT, exist_ok=True)
_so = WORK + 'worlds_lib.so'
if not os.path.exists(_so) or os.path.getmtime(_so) < os.path.getmtime(HERE + '/worlds_lib.c'):
    subprocess.check_call(['gcc', '-Ofast', '-march=native', '-mprefer-vector-width=512', '-fopenmp', '-shared', '-fPIC', HERE + '/worlds_lib.c', '-o', _so, '-lm'])
lib = C.CDLL(_so)
F = C.c_float


def ptr(a):
    assert a.dtype == np.float32 and a.flags.c_contiguous
    return a.ctypes.data_as(C.POINTER(F))


def fbm(p, freq, octaves=6, rough=.5, seed=0, ridged=False):
    """Noise at points p (..., 3)."""
    p = np.ascontiguousarray(p, 'f4')
    out = np.empty(p.shape[:-1], 'f4')
    lib.fbm3(ptr(p), ptr(out), C.c_long(out.size), F(freq), octaves, F(rough), C.c_uint32(seed), int(ridged))
    return out


def lin(a):
    a = np.asarray(a, 'f4')
    a = a / 255 if a.max() > 1.5 else a
    return np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4).astype('f4')


def srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)


def byte(a):
    """0..1 to bytes, with a little noise so that smooth skies don't band."""
    r = np.random.default_rng(1).random(a.shape, 'f4')
    return np.clip(a * 255 + r, 0, 255).astype('u1')


def sphere(w, h):
    """Unit vectors for each pixel of a w x h map: longitude 0 in the middle, north on top; x to lon 0, y north, z to lon -90."""
    lon = (np.arange(w, dtype='f4') + .5) / w * 2 * np.pi - np.pi
    lat = np.pi / 2 - (np.arange(h, dtype='f4') + .5) / h * np.pi
    c = np.cos(lat)[:, None]
    return np.stack([c * np.cos(lon), np.broadcast_to(np.sin(lat)[:, None], (h, w)), -c * np.sin(lon)], -1).astype('f4')


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)
