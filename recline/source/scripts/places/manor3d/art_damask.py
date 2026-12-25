"""The silk damask for the walls: ogee lattice, pomegranate and acanthus. Writes art/damask/{diff,nor,rough}.png, seamless, 1.15 m."""
import math
import os

import cv2
import numpy as np

from art_draw import Pen, curve, ellipse, flower, noise, normals, spiral

OUT = os.path.join(os.environ.get('MANOR_ART', '/home/user/manor/art'), 'damask')
S = 2048  # pixels for one ogee: 1 wide, 2 tall (0.575 x 1.15 m)


def design():
    img = np.zeros((2 * S, S), 'u1')
    copies = [(i + (k % 2) * .5, k) for k in range(-2, 4) for i in range(-2, 3)]
    p = Pen(img, S, (S / 2, S), copies, gap=.0065)
    two, one = ((1, 1), (-1, 1)), ((1, 1),)
    hi, mid = 255, 120
    # the ogee: a ribbon with a beaded middle, and leaves that curl off it
    y = np.linspace(-1, 1, 161)
    og = np.c_[.25 * (1 + np.cos(math.pi * y)), y]
    p.mirror = one
    side = og[(og[:, 1] > -.93) & (og[:, 1] < .93)]
    p.mirror = two
    p.stroke(side, .058 * (1 - .45 * np.abs(np.linspace(-1, 1, len(side)))), hi)
    inner = side[8:-8]
    p.stroke(inner, .030 * (1 - .45 * np.abs(np.linspace(-1, 1, len(inner)))), 0, 0)
    for i in range(4, len(side) - 4, 3):
        p.fill(ellipse(side[i], .0085, .0125), hi, 0)

    def on(v):
        return np.array([.25 * (1 + math.cos(math.pi * v)), v])
    for v, l, s in ((-.62, .22, -1), (-.36, .20, -1), (.30, .20, -1)):  # outward and inward acanthus on the ribbon
        a = on(v)
        p.leaf([a, a + (s * l * .30, l * .40), a + (s * l * .42, l * .85), a + (s * l * .18, l * 1.12)], .046, hi, 0, .0035, lobes=5, cut=.5)
    # the tie where four ogees meet, a collar with a palmette crown
    for q in range(3):
        an = (.0, .42, .84)[q]
        l = (.20, .165, .125)[q]
        p.mirror = one if q == 0 else two
        b = np.array([.012 * q, .985])
        d = np.array([math.sin(an), math.cos(an)])
        nn = np.array([d[1], -d[0]])
        p.leaf([b, b + d * l * .5, b + d * l * .85 + nn * l * .06 * q, b + d * l + nn * l * .16 * q], .036, hi, 0, .0035, lobes=4 if q else 5, cut=.4)
    p.mirror = one
    p.fill([(-.055, .955), (.055, .955), (.043, .982), (.055, 1.005), (-.055, 1.005), (-.043, .982)], hi)
    for x in (-.033, -.011, .011, .033):
        p.fill(ellipse((x, .981), .007, .010), 0, 0)
    # the stem of the great flower
    p.mirror = one
    p.stroke(curve([(0, -.90), (.0, -.62), (0, -.25)]), np.linspace(.026, .016, 40), hi)
    p.mirror = two
    # low scrolls with little roses
    c = np.vstack([curve([(.0, -.80), (.045, -.70), (.10, -.63), (.155, -.60)], 30)[:-1], spiral((.155, -.535), .065, -math.pi / 2, .95, 50, .3)])
    p.stroke(c, np.linspace(.018, .010, len(c)), hi)
    p.fill(flower((.155, -.535), .040, 6, .2), hi)
    p.fill(ellipse((.155, -.535), .013, .013), 0, 0)
    p.leaf([(.065, -.665), (.05, -.60), (.075, -.53), (.06, -.47)], .030, hi, 0, .003, lobes=4)
    p.leaf([(.02, -.80), (.06, -.80), (.10, -.76), (.105, -.715)], .022, hi, 0, .003, lobes=3)
    p.leaf([(.0, -.60), (.03, -.53), (.075, -.47), (.13, -.455)], .024, hi, 0, .003, lobes=4)
    # great acanthus leaves embracing the pomegranate, back ones first
    p.leaf([(.03, -.40), (.20, -.33), (.315, -.13), (.33, .10), (.255, .26)], .083, mid, 0, .0045, lobes=8, cut=.46, peak=.46)
    p.leaf([(.02, -.44), (.15, -.44), (.27, -.36), (.345, -.20), (.31, -.11)], .066, hi, 0, .0045, lobes=7, cut=.5, peak=.5)
    p.leaf([(.02, -.38), (.14, -.27), (.225, -.06), (.215, .14), (.13, .25)], .070, hi, 0, .0045, lobes=8, cut=.45, peak=.45)
    # sprays above
    p.leaf([(.05, .20), (.13, .32), (.155, .44), (.10, .55)], .050, hi, 0, .004, lobes=6, cut=.5)
    p.leaf([(.012, .56), (.03, .62), (.065, .655), (.10, .64)], .020, hi, 0, .003, lobes=3)
    p.leaf([(.012, .50), (.05, .56), (.075, .60), (.125, .60)], .022, hi, 0, .003, lobes=4)
    # the pomegranate
    p.mirror = one
    t = np.linspace(0, math.tau, 160, endpoint=False)
    body = lambda k: np.c_[.165 * k * np.sin(t) * (1 - .16 * np.cos(t)), -.055 - .235 * k * np.cos(t)]
    p.fill(body(1), hi)
    p.fill(body(.87), 0, 0)
    seg = body(.80)
    lay = np.zeros_like(img)
    q = Pen(lay, S, p.o, copies)
    for j in range(-9, 10):  # diaper of scales with a seed in each
        for i in range(-5, 6):
            x, yy = (i + (j % 2) * .5) * .054, -.055 + j * .0335
            q.fill([(x, yy - .034), (x + .0245, yy), (x, yy + .034), (x - .0245, yy)], mid)
            q.fill(ellipse((x, yy - .002), .0095, .0145), hi, 0)
    clip = np.zeros_like(img)
    Pen(clip, S, p.o, copies).fill(seg, 255)
    np.maximum(img, (lay.astype('f4') * clip / 255).astype('u1'), out=img)
    p.mirror = one
    p.fill(flower((0, -.345), .052, 7, .22), hi)
    p.fill(ellipse((0, -.345), .018, .018), 0, 0)
    # calyx crown and the flower that opens out of it
    p.mirror = two
    p.leaf([(.0, -.29), (.075, -.26), (.13, -.17), (.125, -.09)], .036, hi, 0, .0035, lobes=5)
    p.leaf([(.01, .17), (.075, .24), (.115, .31), (.175, .315)], .032, hi, 0, .0035, lobes=4)
    p.leaf([(.0, .17), (.045, .27), (.055, .37), (.095, .43)], .032, hi, 0, .0035, lobes=5)
    p.mirror = one
    p.leaf([(0, .16), (0, .30), (0, .44), (0, .60)], .048, hi, 0, .004, lobes=7, cut=.42)
    p.leaf([(0, -.30), (0, -.22), (0, -.15), (0, -.10)], .034, hi, 0, .0035, lobes=4)
    p.fill([(-.062, .150), (.062, .150), (.048, .172), (.062, .194), (-.062, .194), (-.048, .172)], hi)
    for x in (-.036, -.012, .012, .036):
        p.fill(ellipse((x, .172), .0075, .010), 0, 0)
    p.fill(flower((0, .72), .040, 8, 0), hi)
    p.fill(ellipse((0, .72), .014, .014), 0, 0)
    p.stroke(curve([(0, .60), (0, .64), (0, .68)]), .010, hi, 0)
    # small seeds so the ground is never empty
    p.mirror = two
    for x, yy, r in ((.045, -.93, .008), (.030, .84, .009), (.075, .76, .008), (.40, .19, .009), (.395, -.02, .008), (.235, .36, .010), (.22, .43, .008), (.21, -.66, .009), (.245, -.60, .007)):
        p.fill(ellipse((x, yy), r, r * 1.25), hi)
    return img


def make():
    os.makedirs(OUT, exist_ok=True)
    n = 1024
    d = cv2.resize(design(), (n // 2, n), interpolation=cv2.INTER_AREA).astype('f4') / 255
    f = np.hstack([d, d])
    rng = np.random.default_rng(11)
    # silk: warp-faced ground (upright threads), weft floats in the figure (level threads), slubs, and a slow unevenness of dye
    warp = noise(n, n, 14, .55, rng)
    weft = noise(n, n, .55, 9, rng)
    slub = noise(n, n, .8, 40, rng) ** 3
    slow = noise(n, n, 120, 90, rng)
    yy, xx = np.mgrid[:n, :n]
    twill = np.where((xx + yy) % 4 < 2, 1., -1.)
    ribs = np.where(yy % 4 < 2, 1., -1.)
    th = (1 - f) * (warp * .8 + twill * .12) + f * (weft * .8 + ribs * .16) + .5 * slub
    g, c, m = np.array([.0215, .0110, .0205]), np.array([.104, .041, .057]), None
    lin = g + (c - g) * f[..., None] ** 1.1
    lin *= (1 + .24 * th + .13 * slow)[..., None]
    lin = np.maximum(lin, .003)
    srgb = np.where(lin < .0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - .055)
    cv2.imwrite(f'{OUT}/diff.png', (srgb * 255 + rng.random((n, n, 1)) - .5).clip(0, 255).round().astype('u1')[..., ::-1])
    soft = cv2.copyMakeBorder(f, 8, 8, 8, 8, cv2.BORDER_WRAP)
    soft = cv2.GaussianBlur(soft, (0, 0), 1.3)[8:-8, 8:-8]
    cv2.imwrite(f'{OUT}/nor.png', normals(soft * 1.1 + th * .16, 1.0)[..., ::-1])
    r = .70 + (.35 - .70) * f + .035 * th - .02 * slow
    cv2.imwrite(f'{OUT}/rough.png', (r.clip(0, 1) * 255).round().astype('u1'))


if __name__ == '__main__':
    make()
    a = cv2.imread(f'{OUT}/diff.png')
    cv2.imwrite('/home/user/manor/out/art/damask_flat.png', np.clip(cv2.resize(np.hstack([a, a]), (1600, 800), interpolation=cv2.INTER_AREA) * 1.6, 0, 255))
