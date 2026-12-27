"""The visitor's skin: one picture that goes round a third of its bell. Red: canals that carry light; green: fine cells of the membrane;
blue: small lights under the skin; alpha: hard mother-of-pearl plates at the crown. Its shape and movement are in src/space/fleet.js."""
from fleetkit import *
from PIL import Image


def visitor():
    n = 1024
    v, u = np.mgrid[0:n, 0:n] / n                               # u round, v from the crown (0) to the rim (1)
    a = u.ravel() * TAU
    v = v.ravel()
    P = np.column_stack([np.cos(a) * 1.6, np.sin(a) * 1.6, v * 6])
    w = noise(P, .9, 4, seed=1) - .5
    w2 = noise(P, .8, 4, seed=2) - .5
    # canals: four strong ones per picture that fork twice on their way down
    canal = np.zeros(n * n)
    for k, (v0, wid) in enumerate(((.0, .016), (.34, .011), (.62, .008))):
        spread = smooth(v0, min(v0 + .30, 1), v)
        x = u.ravel() * 4 + w * .16 * smooth(0, .3, v)
        x = (x % 1) - .5
        for j in range(2 ** k):
            off = (j - (2 ** k - 1) / 2) / 2 ** k * spread * .92
            canal = np.maximum(canal, np.exp(-((x - off - w2 * .05) / (wid * (1.3 - .5 * v) * 1.6)) ** 2) * (smooth(v0 - .02, v0 + .06, v) if k else 1) * (1, .8, .6)[k])
    fine = 1 - np.abs(noise(P + np.column_stack([w, w2, w]) * .5, .22, 3, .6, seed=5) - .5) * 9
    canal = np.maximum(canal, np.clip(fine, 0, 1) * .30 * smooth(.15, .5, v))
    # cells of the membrane
    cell = np.full(n * n, 9.)
    second = np.full(n * n, 9.)
    U, V = u.ravel() * 40, v * 30
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            i, j = np.floor(U) + di, np.floor(V) + dj
            d = np.hypot(U - i - .15 - .7 * rnd(i % 40, j), V - j - .15 - .7 * rnd(i % 40, j, 5))
            second = np.minimum(np.maximum(cell, d), second)
            cell = np.minimum(cell, d)
    mem = smooth(.0, .30, second - cell) * (.55 + .45 * noise(P, .3, 3, seed=8))
    # lights under the skin, in loose garlands
    dots = np.zeros(n * n)
    for row, (rv, m, size) in enumerate(((.30, 12, .010), (.46, 20, .012), (.60, 20, .009), (.74, 28, .013), (.90, 48, .012))):
        q = u.ravel() * m
        i = np.floor(q) % m
        ox, oy = (rnd(i, row) - .5) * .5, (rnd(i, row, 3) - .5) * .05
        d = np.hypot(((q % 1) - .5 - ox) / m * 1.25, v - rv - oy - .03 * np.cos(u.ravel() * TAU * 4))
        s = size * (.5 + .8 * rnd(i, row, 7))
        dots = np.maximum(dots, np.exp(-(d / s) ** 2) + .35 * np.exp(-(d / s / 2.8) ** 2))
    # plates of the crown, overlapping like scales
    vv = v + .012 * w2                                          # not too regular: it grew
    row = np.floor(vv * 44)
    q = u.ravel() * 8 + .5 * (row % 2) + .25 * w
    f, g = q % 1 - .5, vv * 44 - row
    scale = np.clip((g - 1.5 * f * f) * 1.4 + .35, 0, 1)
    plate = (.55 + .45 * scale) * (.6 + .4 * noise(P, .2, 3, seed=11))
    out = np.stack([canal, mem, np.clip(dots, 0, 1), plate], -1).reshape(n, n, 4)
    os.makedirs(WORK + 'tex', exist_ok=True)
    Image.fromarray((np.clip(out, 0, 1) * 255).astype('u1'), 'RGBA').save(WORK + 'tex/visitor_a.png')
    json.dump(dict(quality=150), open(WORK + 'tex/visitor.json', 'w'))
    json.dump(dict(name='visitor', length=60, tris=0), open(OUT + 'visitor.json', 'w'))


if __name__ == '__main__':
    visitor()
