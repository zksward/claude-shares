"""Draws the knights' six pictures (all 1024): bright used steel (diff, nor, rough), mail (diff, nor) and the blue-and-gold livery cloth.
Run once: python knights_art.py"""
import math
import os

import cv2
import numpy as np

OUT = '/home/user/castle/art/knights/'
S = 1024
FEATHER = 152          # rows at the top of the livery picture that hold the plume's barbs
TAU_ = math.tau
rnd = np.random.default_rng(1450)


def noise(lo, hi, stretch=1.0, seed=0):
    """Seamless noise with waves between lo and hi per picture, -1..1-ish (one standard deviation = 1)."""
    r = np.random.default_rng(seed)
    f = np.fft.fft2(r.standard_normal((S, S)))
    fy, fx = np.meshgrid(np.fft.fftfreq(S) * S, np.fft.fftfreq(S) * S, indexing='ij')
    k = np.hypot(fx * stretch, fy)
    f *= np.exp(-((np.log(k + 1e-6) - math.log((lo * hi) ** .5)) / (math.log(hi / lo) / 2 + 1e-6)) ** 2)
    a = np.fft.ifft2(f).real
    return (a - a.mean()) / a.std()


def scratches(n, l0, l1, seed, width=1, bias=None):
    """Fine lines that wrap round the edges."""
    r = np.random.default_rng(seed)
    im = np.zeros((S * 3, S * 3), 'f4')
    for _ in range(n):
        x, y = r.uniform(0, S, 2)
        a = r.uniform(0, math.pi) if bias is None or r.random() < .35 else r.normal(bias, .18)
        l = math.exp(r.uniform(math.log(l0), math.log(l1)))
        bend = r.normal(0, .12)
        p = [(x + S + math.cos(a + bend * t) * l * t, y + S + math.sin(a + bend * t) * l * t) for t in np.linspace(-.5, .5, 7)]
        one = np.zeros_like(im) if False else im
        cv2.polylines(one, [np.round(np.array(p) * 8).astype('i4')], False, float(r.uniform(.25, 1)), width, cv2.LINE_AA, 3)
    out = np.zeros((S, S), 'f4')
    for i in range(3):
        for j in range(3):
            out = np.maximum(out, im[i * S:(i + 1) * S, j * S:(j + 1) * S])
    return out


def normal(h, scale):
    """h in pixels of height."""
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2 * scale
    dy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) / 2 * scale  # picture rows run down, v runs up
    n = np.stack([-dx, -dy, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return (n * 127.5 + 127.5).round().astype('u1')


def save(name, rgb):
    cv2.imwrite(OUT + name, rgb[..., ::-1] if rgb.ndim == 3 else rgb)


def steel():
    fine = scratches(2600, 14, 130, 1, 1, bias=.3)
    deep = scratches(70, 30, 260, 2, 1)
    hammer = noise(9, 22, 1, 3)            # faint planishing marks under the polish
    big = noise(2, 5, 1, 4)
    grain = noise(120, 330, 1, 5)
    pits = np.clip(noise(60, 170, 1, 6) - 2.55, 0, 1) * (np.clip(noise(4, 10, 1, 7), 0, 1))
    stain = np.clip(noise(3, 12, 1, 8) * .6 + noise(14, 50, 1, 9) * .4, -2, 2)
    h = hammer * .34 + big * 1.3 - fine * .05 - deep * .16 + grain * .006 - pits * .5
    save('nor.png', normal(h.astype('f4'), 1))
    rough = .235 + .035 * stain + .022 * big + .10 * fine + .16 * deep + .5 * pits + .012 * grain
    save('rough.png', (np.clip(rough, .13, .8) * 255).astype('u1'))
    v = .80 + .028 * stain - .02 * big - .03 * fine - .06 * deep - .55 * pits
    warm = np.clip(-stain, 0, 2)[..., None] * np.array([0, -.012, -.030])
    save('diff.png', (np.clip(v[..., None] * np.array([1, .985, .955]) + warm, .1, .97) * 255).astype('u1'))


def mail():
    """Riveted 4-in-1 mail: 16 x 20 rings per picture. Every other row leans the other way."""
    nx, ny = 16, 24
    R, r = S / nx * .56, S / nx * .135
    h = np.full((S, S), -30.0, 'f4'); tone = np.zeros((S, S), 'f4')
    yy, xx = np.mgrid[0:S, 0:S].astype('f4') + .5
    for j in range(ny):
        for i in range(nx):
            cx, cy = (i + .5 * (j % 2) + .25) * S / nx, (j + .5) * S / ny
            dx = (xx - cx + S / 2) % S - S / 2; dy = (yy - cy + S / 2) % S - S / 2
            near = (np.abs(dx) < R + r + 2) & (np.abs(dy) < R + r + 2)
            x, y = dx[near], dy[near] * 1.05
            d = np.hypot(x, y); t = np.abs(d - R) / r
            lean = (1 if j % 2 else -1) * x / R * 5.5 + y / R * 4.0
            z = np.where(t < 1, np.sqrt(np.clip(1 - t * t, 0, 1)) * r + lean, -30)
            a = rnd.uniform(0, 6.28) if rnd.random() < .5 else 1.2  # the rivet's little lump
            z = z + np.where(t < 1.0, 2.6 * np.exp(-((x - R * math.cos(a)) ** 2 + (y - R * math.sin(a)) ** 2) / 14), 0)
            old = h[near]; up = z > old
            old[up] = z[up]; h[near] = old
            q = tone[near]; q[up] = rnd.uniform(.72, 1.0); tone[near] = q
    hole = h < -20
    b = np.where(hole, -9, h)
    b = cv2.GaussianBlur(np.pad(b, 8, mode='wrap'), (0, 0), 1.1)[8:-8, 8:-8]
    save('mail_nor.png', normal(b, .8))
    depth = np.clip((b + 9) / 16, 0, 1)
    v = np.where(hole, .10, tone * (.34 + .66 * depth ** .8))
    v = cv2.GaussianBlur(np.pad(v.astype('f4'), 8, mode='wrap'), (0, 0), .7)[8:-8, 8:-8] * (1 + .05 * noise(3, 9, 1, 12))
    save('mail_diff.png', (np.clip(v[..., None] * np.array([.86, .835, .79]), 0, 1) * 255).astype('u1'))


def bez(p, n=24):
    p = np.array(p, 'f8'); t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 3 * p[0] + 3 * (1 - t) ** 2 * t * p[1] + 3 * (1 - t) * t * t * p[2] + t ** 3 * p[3]


def fleur():
    """A fleur-de-lis as polygons in a box about -1..1 (y up)."""
    mid = np.concatenate([bez([(0, 1.05), (.10, .80), (.34, .62), (.27, .28)]), bez([(.27, .28), (.22, .08), (.10, -.02), (.09, -.18)])])
    mid = np.concatenate([mid, mid[::-1] * [-1, 1]])
    s = np.concatenate([bez([(.13, -.18), (.16, .20), (.34, .66), (.64, .60)]), bez([(.64, .60), (.93, .54), (.95, .14), (.68, .06)]),
                        bez([(.68, .06), (.60, .05), (.55, .10), (.56, .18)]), bez([(.56, .18), (.68, .22), (.66, .38), (.55, .36)]), bez([(.55, .36), (.38, .32), (.36, .02), (.30, -.18)])])
    bar = np.array([(-.42, -.18), (.42, -.18), (.42, -.33), (-.42, -.33)])
    foot = np.concatenate([bez([(-.09, -.33), (-.10, -.60), (-.02, -.75), (0, -1.0)]), bez([(0, -1.0), (.02, -.75), (.10, -.60), (.09, -.33)])])
    fl = np.concatenate([bez([(.13, -.33), (.16, -.60), (.32, -.76), (.52, -.66)]), bez([(.52, -.66), (.46, -.52), (.34, -.48), (.30, -.33)])])
    return [mid, s, s * [-1, 1], foot, fl, fl * [-1, 1], bar]


def livery():
    """Front (and back) of the livery coat: woad blue wool, a gold chevron between three fleurs, orphrey borders. u = 0..1 across .50 m, v = 0..1 up .86 m."""
    K = 2; N = S * K
    W, H = .50, .86
    px = lambda p: np.stack([np.asarray(p)[:, 0] / W * N, (1 - np.asarray(p)[:, 1] / H) * N], 1)
    mask = np.zeros((N, N), 'f4')

    def poly(p, val=1.0):
        cv2.fillPoly(mask, [np.round(px(p) * 16).astype('i4')], val, cv2.LINE_AA, 4)
    for cx, cy, s in ((.128, .565, .052), (.372, .565, .052), (.25, .305, .060), (.105, .12, .040), (.395, .12, .040)):
        for q in fleur():
            poly(np.array(q) * s + [cx, cy])
    for o, w in ((0, .046),):
        poly([(.03, .335 - o), (.25, .515 - o), (.47, .335 - o), (.47, .335 - o + w), (.25, .515 - o + w), (.03, .335 - o + w)])
    # thin couched cords beside the chevron
    for o in (-.012, .056):
        poly([(.03, .335 + o), (.25, .515 + o), (.47, .335 + o), (.47, .339 + o), (.25, .519 + o), (.03, .339 + o)])
    border = np.zeros_like(mask)
    e = lambda m, v=1.0: [int(m / W * N), int(m / H * N)]
    for a, b, v in ((.0, .026, 1), (.0045, .0215, .55), (.030, .033, 1)):
        x0, y0 = e(a); x1, y1 = e(b)
        fr = np.zeros_like(mask)
        fr[:, x0:x1] = fr[:, N - x1:N - x0] = 1; fr[N - y1:N - y0, :] = 1
        border = np.where(fr > 0, v, border)
    yy, xx = np.mgrid[0:N, 0:N]
    X, Y = xx / N * W, (1 - yy / N) * H
    # lozenges along the borders
    al = np.where((X < .026) | (X > W - .026), Y, X); ac = np.where((X < .026), X, np.where(X > W - .026, W - X, Y)) - .013
    loz = (np.abs((al % .026) - .013) + np.abs(ac) * 1.35) < .0088
    border = np.where((border == .55) & loz, 1, border)
    up = lambda a: cv2.resize(a.astype('f4'), (N, N), interpolation=cv2.INTER_CUBIC)
    gold = np.clip(mask + border * (border > .9), 0, 1)
    dark = (border > .5) & (border < .9)
    th = np.sin(X / .0011 * math.tau) * np.sin(Y / .0011 * math.tau)
    weave = up(noise(90, 300, 1, 21)) * .5 + .5 * np.sin((X + Y) / .0016 * math.tau)
    blot = up(noise(2, 7, 1, 22)); fuzz = up(noise(40, 200, 1, 23))
    blue = np.array([33, 62, 116.]) * (1 + .055 * blot + .05 * fuzz + .10 * weave * .5)[..., None]
    # tone-on-tone damask of pomegranates, barely there
    d = np.cos(X / .083 * math.tau) * np.cos(Y / .11 * math.tau) + .35 * np.cos(X / .0415 * math.tau) * np.cos(Y / .055 * math.tau)
    blue *= (1 + .035 * np.tanh(d * 6))[..., None]
    dist = cv2.GaussianBlur(gold, (0, 0), 5)
    edge = np.clip(gold - dist, 0, 1)                 # embroidery is raised: light rim, dark foot
    lay = np.sin((X * .6 + Y) / .0022 * math.tau)
    au = np.array([198, 150, 62.]) * (.83 + .10 * lay + .05 * fuzz + .05 * blot + .25 * edge)[..., None]
    red = np.array([112, 26, 28.]) * (.95 + .08 * fuzz)[..., None]
    shade = 1 - .55 * np.clip(cv2.GaussianBlur(gold, (0, 0), 6) - gold, 0, 1) - .25 * np.clip(np.roll(cv2.GaussianBlur(gold, (0, 0), 4), 7, 0) - gold, 0, 1)
    im = blue * (1 - gold[..., None]) * shade[..., None] + au * gold[..., None]
    im = np.where(dark[..., None], red, im)
    g = np.clip(1 - Y / .10, 0, 1) * (.5 + .5 * np.clip(blot, -1, 1))       # a little road at the hem
    im = im * (1 - .22 * g[..., None]) * (1 + .02 * th[..., None])
    im = cv2.resize(np.clip(im, 0, 255).astype('u1'), (S, S - FEATHER), interpolation=cv2.INTER_AREA)
    save('livery.png', np.concatenate([feather(), im]))


def feather():
    """The strip along the top: ostrich barbs side by side, pale; the quill at the bottom, the loose tips at the top."""
    r = np.random.default_rng(31); h = FEATHER - 8
    a = noise(60, 150, 1, 41)[0] * .55 + noise(20, 60, 1, 42)[0] * .45 + .0
    a2 = noise(120, 300, 1, 43)[0]
    out = np.zeros((h, S)); x = np.arange(S)
    for j in range(h):
        t = j / h                                      # 0 at the quill
        wob = 9 * np.sin(x / S * TAU_ * 3 + t * 3) * t
        i = (x + 46 * t ** 1.3 + wob)
        q = np.interp(i % S, x, a) + (.35 + .5 * t) * np.interp((i * 1 + 5 * np.sin(t * 9)) % S, x, a2)
        out[j] = .80 + (.065 + .10 * t) * np.tanh(q * 1.1) - .10 * np.exp(-(t / .06) ** 2)
    out = np.concatenate([np.repeat(out[:1], 4, 0), out, np.repeat(out[-1:], 4, 0)])[::-1]
    return (np.clip(out, .15, .98)[..., None] * [255, 252, 244]).astype('u1')


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    steel(); mail(); livery()
