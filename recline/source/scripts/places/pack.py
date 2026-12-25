"""Turns rendered layers into the files the reader loads: python pack.py storm_window LAYERS_DIR ../../public/places/storm-window"""
import importlib
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

name, src, out = sys.argv[1:4]
place = importlib.import_module(name)
os.makedirs(out, exist_ok=True)
GAIN = 10.0


def read(p):
    im = bpy.data.images.load(os.path.abspath(p))
    im.colorspace_settings.name = 'Non-Color'
    w, h = im.size
    a = np.empty(w * h * im.channels, 'f4')
    im.pixels.foreach_get(a)
    return a.reshape(h, w, im.channels)[::-1, :, :3]


def encode(a):
    x = np.maximum(a, 0) * GAIN
    e = (x / (1 + x)) ** (1 / 2.2) * 255
    e += np.random.default_rng(0).random(e.shape[:2])[..., None] - 0.5  # hides steps in the shadows
    return Image.fromarray(e.round().clip(0, 255).astype('u1'))


encode(read(f'{src}/warm.exr')).save(f'{out}/warm.webp', quality=93, method=5)
encode(read(f'{src}/sky.exr')).save(f'{out}/sky.webp', quality=90, method=5)

m = read(f'{src}/mask.exr')
h, w = m.shape[:2]
glass = m[..., 0].clip(0, 1)
LIVE = hasattr(place, 'PANE')  # a window with weather drawn live behind it
if LIVE:
    ys, xs = np.where(glass > 0.01)
    x0, x1, y0, y1 = xs.min() - 2, xs.max() + 3, ys.min() - 2, ys.max() + 3
    Image.fromarray((glass[y0:y1, x0:x1] * 255).astype('u1')).convert('RGB').save(f'{out}/mask.webp', quality=92)
metres = 1 / np.maximum(m[..., 1], 0.02) - 1
dw, dh = 1024, 512
d = np.asarray(Image.fromarray(m[..., 1].astype('f4')).resize((dw, dh), Image.BOX))
((1 / np.maximum(d, 0.063) - 1) * 4096).clip(0, 65535).astype('<u2').tofile(f'{out}/depth.bin')

if not LIVE:
    json.dump({'depth': [dw, dh], **place.LIGHT}, open(f'{out}/place.json', 'w'), indent=1)
    print({f: os.path.getsize(f'{out}/{f}') // 1024 for f in os.listdir(out)})
    sys.exit()

# The storm: a photographed stormy sky, kept as brightness only and graded live.
o = place.OUTSIDE
from kit import ASSETS
s = read(f"{ASSETS}/hdri/{o['hdri']}.hdr")
s = np.roll(s, int(s.shape[1] * o['turn'] / 360), 1)
lum = s @ np.array([.3, .5, .2], 'f4')
ref = np.percentile(lum[: s.shape[0] // 2], 97)
lum = np.minimum(lum / ref, 1.6) / 1.6
half = lum.shape[0] // 2
up = lum[:half].copy()
def blur(a, r):
    k = np.exp(-(np.arange(-3 * r, 3 * r + 1) / r) ** 2 / 2).astype('f4')
    k /= k.sum()
    for ax, mode in ((1, 'wrap'), (0, 'edge')):
        pad = [(0, 0), (0, 0)]
        pad[ax] = (3 * r, 3 * r)
        b = np.pad(a, pad, mode=mode)
        a = sum(w * (b[:, i:i + a.shape[1]] if ax else b[i:i + a.shape[0]]) for i, w in enumerate(k))
    return a


# Take the photograph's own trees out: below the skyline, carry the sky down to the horizon.
first = int(half * 0.80)
level = np.median(up[int(half * .70):int(half * .85)], axis=0) * 0.5
k = up.shape[1] // 40
level = np.convolve(np.pad(level, k, mode='wrap'), np.ones(2 * k + 1) / (2 * k + 1), 'valid')
soft = blur(up, 24)
for x in range(up.shape[1]):
    dark = np.where(up[first:, x] < level[x])[0]
    if len(dark):
        cut = first + dark[0] - 6
        up[cut:, x] = soft[max(0, cut - 60), x]
low = blur(up, 14)
mix = np.clip((np.arange(half) - first) / (half * .06), 0, 1)[:, None]
up = up * (1 - mix) + low * mix
clouds = np.clip((up - np.percentile(up, 2)) / (np.percentile(up, 99.7) - np.percentile(up, 2)), 0, 1) ** 1.5
full = np.zeros((lum.shape[0], lum.shape[1], 3), 'f4')
full[:half, :, 0] = np.sqrt(clouds)
full[half:, :, 0] = np.sqrt(np.clip(lum[half:] * 2.5, 0, 1))
full[..., 1] = full[..., 2] = full[..., 0]
Image.fromarray((full * 255).astype('u1')).resize((4096, 2048), Image.LANCZOS).save(f'{out}/storm.webp', quality=90)


def trees(path):
    """Bare winter trees against the storm, in three depths: far wood (red), garden trees (green), the near oak (blue)."""
    W,H=4096,1365   # 150 degrees of azimuth, elevation -6 to 44 degrees
    PX=W/150
    S=2
    def layer(items,seed):
        r=random.Random(seed); im=Image.new('L',(W*S//1,H*S),0); d=ImageDraw.Draw(im)
        def branch(x,y,a,ln,w,lv,droop):
            n=4; px,py=x,y
            for i in range(n):
                a+=r.gauss(0,.13)+droop*math.cos(a)*.03
                nx,ny=px+math.cos(a)*ln/n,py-math.sin(a)*ln/n
                d.line([px,py,nx,ny],fill=255,width=max(1,int(w*(1-.3*i/n)+.5)))
                if w>3: d.ellipse([nx-w*.45,ny-w*.45,nx+w*.45,ny+w*.45],fill=255)
                if lv<8 and i>0 and r.random()<.55:
                    branch(nx,ny,a+r.choice([-1,1])*r.uniform(.5,1.1),ln*r.uniform(.45,.7),w*.45,lv+1,droop)
                px,py=nx,ny
            if ln>5*S and lv<10:
                for s in (-1,1):
                    branch(px,py,a+s*r.uniform(.18,.62),ln*r.uniform(.66,.86),w*.66,lv+1,droop)
        for az,h,base,lean in items:
            x=(az+75)*PX*S; y=(44-base)*PX*S; ln=h*PX*S*.24
            branch(x,y,math.pi/2+lean,ln,max(1.5,h*PX*S*.034),2 if h>16 else 3,1)
        return im
    r=random.Random(8)
    far=layer([(-75+i*1.15+r.uniform(-.5,.5),r.uniform(4,8.5),-1.0,r.uniform(-.1,.1)) for i in range(131)],1)
    d=ImageDraw.Draw(far); pts=[(0,H*S)]
    for i in range(400):
        az=-75+i*150/399; h=1.5+.8*math.sin(i*.11)+.5*math.sin(i*.37+1)+r.uniform(-.25,.35)
        pts.append(((az+75)*PX*S,(44-h)*PX*S))
    d.polygon(pts+[(W*S,H*S)],fill=255)
    mid=layer([(-52,17,-2.5,.05),(-38,13,-2,-.06),(-21, 15, -1.8, .04), (-7, 9, -1.6, .03),(8,14.5,-2,.03),(15, 10, -1.8, -.05),(47,18,-2.5,.02),(63,15,-2,.05)],5)
    near=layer([(24.5, 36, -5, .10), (-60, 40, -5, -.08)],12)
    out=Image.merge('RGB',[x.resize((W,H),Image.LANCZOS) for x in (far,mid,near)])
    out.save(path, quality=88)

trees(f'{out}/trees.webp')


def bolt(rng, w=512, h=1024):
    img = np.zeros((h, w), 'f4')

    def stroke(x, y, x2, y2, bright, width, depth):
        pts = [(x, y), (x2, y2)]
        amp = np.hypot(x2 - x, y2 - y) * 0.075
        while len(pts) < 260:
            q = [pts[0]]
            for a, b in zip(pts, pts[1:]):
                q += [((a[0] + b[0]) / 2 + rng.normal() * amp, (a[1] + b[1]) / 2 + rng.normal() * amp * .35), b]
            pts, amp = q, amp * 0.56
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1])) * 1.5) + 1
            k = bright * (1 - 0.95 * i / len(pts) if depth else 1)
            for t in np.linspace(0, 1, n):
                cx, cy = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                for ox in range(-3, 4):
                    ix, iy = int(cx) + ox, int(cy)
                    if 0 <= ix < w and 0 <= iy < h:
                        img[iy, ix] = max(img[iy, ix], k * np.exp(-((ix - cx) / width) ** 2))
        if depth < 3:
            for _ in range(rng.integers(3, 6) if depth == 0 else rng.integers(0, 3)):
                j = rng.integers(20, len(pts) - 60)
                s_ = rng.choice([-1, 1])
                ln = rng.uniform(.12, .34) * h / (depth + 1)
                stroke(*pts[j], pts[j][0] + s_ * ln * rng.uniform(.35, .8), pts[j][1] + ln, bright * .62, width * .8, depth + 1)
    stroke(w * rng.uniform(.4, .6), 0, w * rng.uniform(.35, .65), h - 1, 1.0, 1.5, 0)
    core = Image.fromarray((img.clip(0, 1) * 255).astype('u1'))
    glow = sum(np.asarray(core.filter(ImageFilter.GaussianBlur(r))).astype('f4') * k for r, k in ((3, 1.0), (12, 1.6), (40, 2.2)))
    fade = np.linspace(.35, 1, 60)
    v = np.maximum(np.asarray(core), glow * .8)
    v[:60] *= fade[:, None]
    edge = np.minimum(np.arange(w), np.arange(w)[::-1]) / 40
    return v * edge.clip(0, 1)


Image.fromarray(np.hstack([bolt(np.random.default_rng(k)) for k in (4, 9, 21)]).clip(0, 255).astype('u1')).convert('RGB').save(f'{out}/bolts.webp', quality=88)

p = place.PANE
json.dump({
    'mask': [x0 / w, 1 - y1 / h, (x1 - x0) / w, (y1 - y0) / h],
    'pane': [-p['y'], p['half'], p['light'], p['inset']],
    'rows': [p['low'], p['transom'], p['high'], 0],
    'depth': [dw, dh], **place.LIGHT,
}, open(f'{out}/place.json', 'w'), indent=1)
print({f: os.path.getsize(f'{out}/{f}') // 1024 for f in os.listdir(out)})
