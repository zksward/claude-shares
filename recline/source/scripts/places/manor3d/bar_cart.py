"""The drinks trolley: near-black carved wood, caned scroll sides, spindle galleries, spoked wheels."""
import math

import numpy as np

import bar_sheet
import kit
import m3
import palette
from bar_kit import G, TAU, ball, block, chain, dome, flip, foil, leaf, move, pipe, quad, ribbon, run, spiral, turned

HW = .205          # half width between the side frames
L0, L1 = -.36, .20 # the trays' straight part; beyond L1 they end in a half round


def plan(d=0.0, x0=L0, n=12):
    """Outline of a tray, d outwards, from the back left corner round the front to the back right."""
    r = HW + d
    return [(x0, -r)] + [(L1 + r * math.cos(a) * .92, r * math.sin(a)) for a in np.linspace(-math.pi / 2, math.pi / 2, n + 1)] + [(x0, r)]


def around(prof, d0=0.0, x0=L0):
    """A moulding that runs round a tray's outline: prof [(out, z)]."""
    rows = [plan(d0 + o, x0) for o, _ in prof]
    k, n = len(prof), len(rows[0])
    v = [(*rows[q][i], prof[q][1]) for i in range(n) for q in range(k)]
    return v, [(i * k + q, (i + 1) * k + q, (i + 1) * k + q + 1, i * k + q + 1) for i in range(n - 1) for q in range(k - 1)]


def along(step, d, x0, x1=None):
    """Evenly spaced places on the outline."""
    p = np.array(plan(d, x0, 40))
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    n = round(s[-1] / step)
    return [(np.interp(q, s, p[:, 0]), np.interp(q, s, p[:, 1])) for q in np.linspace(0, s[-1], n + 1)]


def trolley(at, turn, Bar):
    E, BR = palette.ebony(), palette.brass()
    M = move(at, turn)
    post, wood, cane = G('cart_posts', E, 40), G('cart_wood', E, 40), G('cart_cane', m3.image('bar_cane', bar_sheet.OUT, rough=.5), 30)
    br = G('cart_brass', BR, 45)
    u0, v0, u1, v1 = bar_sheet.uv(bar_sheet.BOX['cane'])
    ZL, ZU = .285, .735
    for z, x0 in ((ZL, L0), (ZU, L0 + .03)):
        o = plan(-.006, x0)
        wood.add(([(x, y, z) for x, y in o], [tuple(range(len(o)))]), M)
        wood.add(([(x, y, z - .020) for x, y in o], [tuple(range(len(o)))[::-1]]), M)
        wood.add(around([(-.012, z - .020), (.012, z - .019), (.020, z - .008), (.013, z), (-.006, z)], 0, x0), M)
        wood.add(([(x0, -HW, z - .02), (x0, HW, z - .02), (x0, HW, z), (x0, -HW, z)], [(3, 2, 1, 0)]), M)
        # spindle gallery with its rail; open towards the handle
        top = .078 if z == ZL else .070
        sp = [(.0068, 0), (.0046, .009), (.0092, top * .42), (.0048, top * .70), (.0062, top - .006)]
        for x, y in along(.068, -.006, x0 + .02):
            wood.add(turned(sp, 5), chain(lambda p, x=x, y=y: (p[0] + x, p[1] + y, p[2] + z), M))
        wood.add(around([(-.014, z + top + .004), (-.011, z + top - .006), (.001, z + top - .006), (.004, z + top + .004), (-.005, z + top + .010), (-.014, z + top + .004)], 0, x0 + .02), M)
    # apron below the lower tray, bowed, with cane let in and a carved leaf spray in front
    wood.add(around([(-.012, ZL - .118), (.004, ZL - .118), (.006, ZL - .110), (.004, ZL - .102), (-.002, ZL - .100)], 0), M)
    wood.add(around([(-.002, ZL - .036), (.006, ZL - .034), (.006, ZL - .020)], 0), M)
    pl = plan(-.002)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.array(pl), axis=0), axis=1))]
    k = (u1 - u0) / .40
    tri = lambda t: abs((t / .40 + 1) % 2 - 1) * .40      # to and fro over the same patch of cane
    v, uv, f = [], [], []
    for i in range(len(pl) - 1):   # every facet carries its own piece, folded where the patch ends
        b = len(v)
        a_, b_ = s[i], s[i + 1]
        n = max(1, math.ceil((b_ - a_) / .20 - 1e-6))
        for j in range(n):
            b = len(v)
            p0, p1 = [np.array(pl[i]) + (np.array(pl[i + 1]) - np.array(pl[i])) * q / n for q in (j, j + 1)]
            t0 = (a_ + (b_ - a_) * j / n) % .18
            w = (b_ - a_) / n
            for p, t in ((p0, t0), (p1, t0 + w)):
                for z, h in ((ZL - .101, 0), (ZL - .035, .066)):
                    v.append((*p, z)); uv.append((u0 + t * k, v0 + h * k))
            f.append((b, b + 2, b + 3, b + 1))
    cane.add((v, f), M, uv)
    for tn, l in ((0, .085), (38, .115), (-38, .115), (72, .12), (-72, .12)):
        for sg in (1,):
            a = math.radians(tn)
            def g(p, a=a):
                x, y = p[0] * math.cos(a) + p[1] * math.sin(a), -p[0] * math.sin(a) + p[1] * math.cos(a)
                th = x / (HW * .96)
                r = HW + .010 + abs(p[2])
                return L1 + r * math.cos(th) * .92, r * math.sin(th), ZL - .112 + y * .92
            wood.add(leaf(l, .042, .16, 6, .35), chain(g, M))
    wood.add(dome(.020, .020, .012, 10, 3, (0, 0, 0)), chain(lambda p: (L1 + (HW + .010) * .92 + p[2], p[0], ZL - .092 + p[1]), M))
    # sides: a tall scrolled board at the handle end sweeping down to a low scroll in front, its field caned
    for sy in (-1, 1):
        y = sy * (HW + .022)
        out = [(-.43, .165), (-.40, .30), (-.385, .46), (-.40, .60), (-.44, .74), (-.475, .84)]
        c = lambda pts, n=3: smooth(pts, n)
        lines = [
            (c([(-.36, .150), (-.352, .32), (-.345, .50), (-.365, .65), (-.415, .79), (-.470, .872), (-.520, .885), (-.545, .850), (-.528, .818), (-.503, .828)]), .017),      # back post, curling to the handle
            (c([(-.35, .660), (-.27, .700), (-.16, .705), (-.075, .665), (-.010, .600), (.045, .575), (.085, .600), (.078, .640), (.050, .640)]), .013),                          # shoulder
            (c([(-.005, .590), (-.045, .52), (-.052, .44), (-.015, .375), (.060, .345), (.130, .355), (.160, .392), (.140, .422), (.112, .410)]), .013),                            # the sweep down to the lower tray
            (c([(-.352, .300), (-.20, .288), (.0, .288), (.14, .300)]), .012),
            (c([(-.36, .172), (-.18, .158), (.02, .158), (.20, .172)]), .012)]
        for pts, r in lines:
            (post if r == .017 else wood).add(pipe([(x, y, z) for x, z in pts], r, 5, True, .72, axis=(1, 0, 0) if abs(pts[1][1] - pts[0][1]) > .05 else (0, 0, 1)), M)
        for x, z in ((-.503, .828), (.050, .640), (.112, .410)):
            wood.add(dome(.0125, .0125, .009, 8, 2, (0, 0, 0)), chain(lambda p, x=x, z=z: (x - p[0] * sy, y + sy * (.010 + p[2]), z + p[1]), M))
        # the caned fields
        field = c([(-.350, .305), (-.342, .50), (-.355, .640), (-.27, .692), (-.16, .697), (-.075, .657), (-.012, .592), (-.050, .52), (-.056, .44), (-.018, .372), (.040, .342), (.06, .300)], 3)
        low = [(-.355, .166), (-.355, .292), (.045, .290), (.045, .160)]
        for q in (field, low):
            for e in (1, -1):
                vs = [(x, y + e * .002, z) for x, z in q]
                us = [(u0 + min(.40, max(0, x + .36)) * k, v0 + min(.40, max(0, (z - .30 if q is field else z - .16))) * k) for x, z in q]
                idx = tuple(range(len(vs)))
                n = np.sum([np.cross(np.array(vs[i]) - vs[0], np.array(vs[i + 1]) - vs[0]) for i in range(1, len(vs) - 1)], 0)
                cane.add((vs, [idx if n[1] * e > 0 else idx[::-1]]), M, us)
        wood.add(block((-.365, y - .012, .118), (-.325, y + .012, .175), .004), M)
        # wheels in front, castors behind
        wheel(wood, br, .165, y + sy * .030, .130, sy, M)
        br.add(turned([(.010, 0), (.012, .004), (.012, .034), (.008, .038), (.006, .075)], 8), chain(lambda p: (p[0] - .345, p[1] + y, p[2] + .045), M))
        br.add(turned([(.0001, -.008), (.018, -.008), (.0215, -.004), (.0215, .004), (.018, .008), (.0001, .008)], 12), chain(lambda p: (p[0] - .358, y + p[2], .0215 + p[1]), M))
        br.f[-60:] = [q[::-1] for q in br.f[-60:]]
    # axle, and the turned handle between the scrolls
    wood.add(pipe([(.165, -HW - .02, .130), (.165, HW + .02, .130)], .011, 8), M)
    n = 13
    hp = [(-.527, (HW + .020) * (2 * i / (n - 1) - 1), .853) for i in range(n)]
    wood.add(pipe(hp, [.011, .015, .011, .017, .018, .013, .016, .013, .018, .017, .011, .015, .011], 9), M)
    for g in (post, wood, cane, br):
        g.make()
    # what it carries
    import random
    r = random.Random(8)
    b = Bar('cart', r)
    w = lambda x, y, z: M((x, y, z))
    zu, zl = ZU + .0012, ZL + .0012
    face = math.radians(turn) - math.pi / 2
    b.bottle('fizz', w(.13, .02, zu), face)
    b.bottle('claret', w(.20, .10, zu), face, 'black')
    b.bottle('spirit', w(.22, -.06, zu), face, drink='amber')
    b.wine(w(-.12, .07, zu), 1, 'ruby'); b.coupe(w(-.02, -.10, zu))
    b.bottle('burgundy', w(.02, .10, zu), face, 'green')
    b.bottle('crock', w(.12, -.08, zl), face); b.bottle('claret', w(.22, .06, zl), face); b.bottle('flask', w(.02, .08, zl), face, 'brown'); b.decanter(w(-.14, -.03, zl), 1, 'amber')
    b.make()


def smooth(pts, n):
    from bar_dragon import catmull
    return [tuple(p) for p in catmull(pts, n)]


def wheel(g, br, x, y, r, sy, M):
    """Twelve turned spokes between hub and felloe."""
    def T(p):   # the lathe's axis lies across the trolley
        return M((x + p[0], y + p[2] * sy, r + p[1] * -sy))
    n = 20
    ri, ro, h = r - .022, r, .011
    loop = [(ro, -h), (ro, h), (ri + .003, h + .002), (ri, 0), (ri + .003, -h - .002), (ro, -h)]
    g.add(turned(loop, n), T)
    g.add(turned([(.0001, -.020), (.026, -.016), (.027, .012), (.017, .022), (.016, .031), (.0001, .033)], 10), T)
    br.add(turned([(.012, .0315), (.010, .037), (.0001, .040)], 8), T)
    for i in range(10):
        a = TAU * i / 10
        pr = [(.0048, .022), (.0084, .048), (.0046, .072), (.0056, r - .018)]
        g.add(turned(pr, 5), chain(lambda p, a=a: (p[2] * math.cos(a) - p[0] * math.sin(a), p[2] * math.sin(a) + p[0] * math.cos(a), p[1]), T))
