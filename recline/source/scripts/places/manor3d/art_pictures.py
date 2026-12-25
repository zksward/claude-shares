"""Packs the fetched paintings (public domain, Wikimedia Commons) into sheets, as if under old varnish.
Run with -I: it only reads the downloads. Writes art/paintings/{pN.png,layout.json} and art_credits.json.

    python -I art_pictures.py <folder with name.img + name.json>"""
import json
import math
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.environ.get('MANOR_ART', '/home/user/manor/art'), 'paintings')
N = 1024
CREDITS = json.load(open(f'{HERE}/art_sheets.json'))


def blur_noise(h, w, s, rng):
    q = cv2.resize(rng.standard_normal((max(2, int(h / s) + 2), max(2, int(w / s) + 2))).astype('f4'), (w, h), interpolation=cv2.INTER_CUBIC)
    return q


def varnish(im, light, rng, warm=1.0):
    """Linear light in, linear light out."""
    h, w = im.shape[:2]
    lum = im @ np.array([.2126, .7152, .0722], 'f4')
    # bring the middle of the picture to a common, readable level; keep highlights below glare
    key = np.exp(np.log(lum + .004).mean())
    im = im * (light / key) ** .65
    im = im / (1 + im * .55) * 1.12
    lum = (im @ np.array([.2126, .7152, .0722], 'f4'))[..., None]
    im = lum * .14 + im * .86
    im = im * (1 + (np.array([1.10, .98, .72], 'f4') - 1) * warm) + np.array([.0075, .0050, .0026], 'f4')  # yellowed resin
    y, x = np.mgrid[:h, :w].astype('f4')
    e = np.minimum(np.minimum(x, w - 1 - x) / w, np.minimum(y, h - 1 - y) / h)
    im *= (.74 + .26 * np.clip(e / .10, 0, 1) ** .7)[..., None]
    im *= (1 + .045 * blur_noise(h, w, 60, rng) + .025 * blur_noise(h, w, 1.6, rng))[..., None]
    # craquelure: a faint net, not everywhere
    a = np.abs(blur_noise(h, w, 9, rng)); b = np.abs(blur_noise(h, w, 7, rng))
    net = np.clip(1 - np.minimum(a, b) / .035, 0, 1) * np.clip(blur_noise(h, w, 90, rng) + .3, 0, 1)
    return im * (1 - .22 * net)[..., None]


def make(src):
    os.makedirs(OUT, exist_ok=True)
    rng = np.random.default_rng(3)
    layout, credits = {}, []
    for sheet, rows in CREDITS['sheets'].items():
        img = np.zeros((N, N, 3), 'f4')
        ims = {}
        for row in rows:
            for q in row:
                a = cv2.imdecode(np.fromfile(f'{src}/{q["id"]}.img', 'u1'), cv2.IMREAD_COLOR)[..., ::-1].astype('f4') / 255
                l, t, r, b = q.get('crop', (0, 0, 1, 1))
                H, W = a.shape[:2]
                ims[q['id']] = a[round(t * H):round(b * H), round(l * W):round(r * W)] ** 2.2
        asp = lambda q: q.get('aspect') or ims[q['id']].shape[1] / ims[q['id']].shape[0]
        hs = [N / sum(asp(q) for q in row) for row in rows]
        k = N / sum(hs)
        y = 0
        for i, (row, h) in enumerate(zip(rows, hs)):
            y1 = N if i == len(rows) - 1 else round(y + h * k)
            x = 0
            for j, q in enumerate(row):
                x1 = N if j == len(row) - 1 else round(x + asp(q) * h)
                a = ims[q['id']]
                H, W = a.shape[:2]
                w_, h_ = x1 - x, y1 - y
                want = q.get('stretch') or w_ / h_  # a picture with a sheet to itself fills it, whatever its shape
                fx, fy = q.get('focus', (.5, .4))
                if W / H > want:
                    c = round(H * want); o = round((W - c) * fx); a = a[:, o:o + c]
                else:
                    c = round(W / want); o = round((H - c) * fy); a = a[o:o + c]
                s = cv2.resize(a, (w_, h_), interpolation=cv2.INTER_AREA if a.shape[1] > w_ else cv2.INTER_CUBIC)
                s = s + .45 * (s - cv2.GaussianBlur(s, (0, 0), 1.1))
                img[y:y1, x:x1] = varnish(s.clip(0, 1), q.get('light', .10), rng, q.get('warm', 1.0))
                g = 2.5  # stay clear of the neighbour
                layout[q['id']] = dict(sheet=sheet, box=[x + g, y + g, x1 - g, y1 - g], aspect=want)
                m = json.load(open(f'{src}/{q["id"]}.json'))
                credits.append(dict(id=q['id'], title=q['title'], artist=q['artist'], year=q['year'], license=m['lic'], page=m['page'], sheet=f'{sheet}.png'))
                x = x1
            y = y1
        cv2.imwrite(f'{OUT}/{sheet}.png', (img.clip(0, 1) ** (1 / 2.2) * 255 + .5).astype('u1')[..., ::-1])
    json.dump(layout, open(f'{OUT}/layout.json', 'w'), indent=1)
    json.dump(credits, open(f'{HERE}/art_credits.json', 'w'), indent=1, ensure_ascii=False)


if __name__ == '__main__':
    make(sys.argv[1])
