"""Step 3: one stack of square pictures for the whole room. a_NN.png colour; n_NN.png = normal x, y, roughness, metal.
Run: python textures.py WORKDIR. Materials that only differ in tint share a layer."""
import json
import os
import sys

import numpy as np
from PIL import Image

W = sys.argv[1].rstrip('/') + '/'
J = json.load(open(W + 'raw.json'))
O = W + 'tex/'
os.makedirs(O, exist_ok=True)
S = 1024


def op(p, mode='RGB'):
    im = Image.open(p)
    if im.mode in ('I;16', 'I'):
        im = Image.fromarray((np.asarray(im).astype('f4') / 257).astype('u1'))
    im = im.convert(mode)
    return im if im.size == (S, S) else im.resize((S, S), Image.LANCZOS)


lin = lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
srgb = lambda c: (np.clip(np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 0, None) ** (1 / 2.4) - .055), 0, 1) * 255 + .5).astype('u1')
layers, used = [None], {}
for name in {o['mat']: 0 for o in J['objs']} | {n: 0 for n in J.get('extra', [])}:
    q = J['mats'][name]
    if not (q['a'] or q['n']):
        used[name] = dict(layer=0, gain=1.0)
        continue
    key = (q['a'], q['n'], q['r'], q['arm'], round(q['sat'] * 4) / 4 if q['a'] else 1, round(q['bump'], 1) if q['n'] else 0)
    if key not in layers:
        layers.append(key)
    used[name] = dict(layer=layers.index(key), gain=1.0)
for i, key in enumerate(layers):
    if key is None:
        a = np.full((S, S, 3), 255, 'u1')
        n = np.dstack([np.full((S, S), v, 'u1') for v in (128, 128, 128, 0)])
        g = 1.0
    else:
        A, N, R, ARM, sat, bump = key
        a = np.full((S, S, 3), 255, 'u1')
        g = 1.0
        if A:
            c = lin(np.asarray(op(A)).astype('f4') / 255)
            y = (c @ np.array([.3, .55, .15], 'f4'))[..., None]
            c = np.clip(y + (c - y) * sat, 0, None)
            top = np.percentile(c, 99.7)
            g = float(max(top, .02))          # dark pictures are stored bright and dimmed again by the tint
            a = srgb(c / g)
        xy = np.zeros((S, S, 2), 'f4')
        if N:
            xy = (np.asarray(op(N)).astype('f4')[..., :2] / 127.5 - 1) * bump
            xy /= np.maximum(1, np.linalg.norm(xy, axis=2, keepdims=True) / .95)
        if ARM:
            m = np.asarray(op(ARM)); ro, me = m[..., 1], m[..., 2]
        else:
            ro, me = np.asarray(op(R, 'L')) if R else np.full((S, S), 128, 'u1'), np.zeros((S, S), 'u1')
        n = np.dstack([np.clip(xy[..., 0] * 127.5 + 128, 0, 255).astype('u1'), np.clip(xy[..., 1] * 127.5 + 128, 0, 255).astype('u1'), ro, me])
    for f, im in (('a', Image.fromarray(a)), ('n', Image.fromarray(n, 'RGBA'))):
        im.save(f'{O}{f}_{i:02d}.png', compress_level=1)
    for q in used.values():
        if q['layer'] == i:
            q['gain'] = g
    print(i, key and [os.path.basename(os.path.dirname(k)) + '/' + os.path.basename(k) if isinstance(k, str) else k for k in key], round(g, 3))
json.dump(dict(count=len(layers), used=used), open(W + 'layers.json', 'w'))
print('layers', len(layers))
