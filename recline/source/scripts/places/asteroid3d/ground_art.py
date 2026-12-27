"""Paints the ground itself: regolith, a repeating square of dust, grit and pebbles. python ground_art.py"""
import os

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates

OUT = '/home/user/space/art/regolith/'
S, SIZE = 2048, 3.2  # dots, metres


def noise(beta, seed, lo=1):
    """Fractal noise that repeats: strength falls with frequency as f^-beta."""
    r = np.random.default_rng(seed)
    f = np.hypot(np.fft.fftfreq(S)[:, None] * S, np.fft.rfftfreq(S)[None] * S)
    a = np.where(f >= lo, 1 / np.maximum(f, 1) ** beta, 0)
    z = np.fft.irfft2(a * np.exp(2j * np.pi * r.random(f.shape)), (S, S))
    return z / z.std()


def main():
    os.makedirs(OUT, exist_ok=True)
    r = np.random.default_rng(3)
    px = S / SIZE
    h = noise(1.9, 1, 2) * .010 + noise(1.25, 2, 24) * .0016       # metres: swells and clods, then grain
    tone = noise(1.6, 3, 2) * .055 + noise(.9, 4, 60) * .035
    stones = np.zeros((S, S))
    for k in range(9000):  # pebbles, few large and many small, each a planed lump half sunk in the dust
        R = min(.0035 * (r.pareto(1.75) + 1), .05)
        cx, cy = r.random(2) * S
        n = int(R * px * 1.5) + 2
        y, x = np.mgrid[-n:n + 1, -n:n + 1] / (R * px)
        a = r.random() * np.pi
        u, v = x * np.cos(a) + y * np.sin(a), (y * np.cos(a) - x * np.sin(a)) * r.uniform(1.0, 1.6)
        m = 8
        t = np.sort(r.random(m)) * 2 * np.pi
        side = np.sum([np.clip((u * np.cos(q) + v * np.sin(q)) / r.uniform(.72, 1), 0, None) ** 7 for q in t], 0) ** (1 / 7) * (1 + .06 * np.sin(5 * u + k) * np.sin(6 * v + k * 2))
        top = np.minimum.reduce([r.uniform(.45, .8) + u * np.cos(q) * r.uniform(.1, .5) + v * np.sin(q) * r.uniform(.1, .5) for q in t[:4]])
        dome = np.sqrt(np.clip(1 - side ** 2, 0, None))
        z = -np.log(np.exp(-6 * top) + np.exp(-6 * dome * .95)) / 6 * R * .75 - .10 * R   # flat faces, worn edges
        iy, ix = (int(cy) + np.arange(-n, n + 1)[:, None]) % S, (int(cx) + np.arange(-n, n + 1)[None]) % S
        base = h[iy, ix].mean()
        on = (side < 1) & (base + z > h[iy, ix])
        sub = h[iy, ix]; sub[on] = (base + z + (h[iy, ix] - base) * .25)[on]; h[iy, ix] = sub
        sub = tone[iy, ix]; sub[on] = r.normal(-.02, .10) + tone[iy, ix][on] * .7; tone[iy, ix] = sub
        sub = stones[iy, ix]; sub[on] = 1; stones[iy, ix] = sub
    g = lambda a, s: gaussian_filter(a, s, mode='wrap')
    hollow = sum(np.clip((g(h, s) - h) / (s / px), -1, 1) * w for s, w in ((3, .5), (10, .8), (40, 1.2)))   # dust and shade gather in what lies low
    lum = np.exp(tone - .55 * np.clip(hollow, -.6, 1.2)) * .5
    warm = g(noise(1.4, 9, 3), 2) * .025 + .03 * g(stones, 1.5) * noise(1.2, 12, 8)
    col = np.stack([lum * (1.03 + warm), lum * 1.0, lum * (.965 - warm)], -1)
    srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 1e-6, None) ** (1 / 2.4) - .055)
    save = lambda a, n: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('u1')).resize((1024, 1024), Image.LANCZOS).save(OUT + n, quality=95)
    save(srgb(col), 'diff.jpg')
    dx, dy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * px / 2, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * px / 2
    n = np.stack([-dx, dy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    save(n * .5 + .5, 'nor.jpg')
    save(np.clip(.93 - .14 * stones + .02 * tone, 0, 1), 'rough.jpg')


if __name__ == '__main__':
    main()
