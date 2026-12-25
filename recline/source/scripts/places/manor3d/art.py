"""Art and textiles: the paintings in their carved frames, the tapestry and the carpets.

The pictures come from art_pictures.py (paintings), art_trim.py (carved ornament), art_rugs.py, art_tapestry.py and art_damask.py;
each of those writes its sheets when run by itself. This file only builds."""
import json
import math
import os
import random

import bpy  # noqa: F401  (must come before mathutils and bmesh)
import bmesh
import numpy as np
from mathutils import Matrix, Vector

import art_rugs
import art_trim
import m3  # noqa: E402  (finds kit)
import kit
import palette

A = m3.OWN
SHEET = 1024.0

# ---- surfaces ------------------------------------------------------------------------------------------------


def trim(name, **k):
    d = f'{A}/trim'
    return m3.image(name, f'{d}/diff.png', nor=f'{d}/nor.png', r=f'{d}/rough.png', **k)


def gold(): return trim('art_gilt', metal=1.0)
def old_gold(): return trim('art_gilt_old', metal=1.0, tint=(.62, .55, .46), sat=.9)                 # bronzed, smoked over
def pale_gold(): return trim('art_gilt_pale', metal=1.0, tint=(1.12, 1.12, 1.1), sat=.72)
def silver(): return trim('art_silver', metal=1.0, tint=(.92, .95, 1.0), sat=.13)
def ebonised(): return trim('art_ebonised', metal=0.0, tint=(.062, .056, .054), sat=.25, coat=.35)
def walnut(): return trim('art_walnut_frame', metal=0.0, tint=(.20, .165, .15), sat=.85, coat=.25)
def canvas(sheet): return m3.image(f'art_{sheet}', f'{A}/paintings/{sheet}.png', rough=.42, coat=.10)


# ---- frames --------------------------------------------------------------------------------------------------
# A frame is a list of bands from the picture outwards: (strip of ornament, [(out, height), ...] in metres, surface or None).

STYLES = {
    'grand': dict(mat=gold, bands=[
        ('rope', [(0, .012), (.004, .020), (.010, .021), (.014, .014)], None),
        ('plain', [(.014, .014), (.030, .013), (.044, .020)], None),
        ('egg', [(.044, .020), (.050, .030), (.062, .034)], None),
        ('plain', [(.062, .034), (.078, .038), (.096, .052), (.106, .070)], None),
        ('acanthus', [(.106, .070), (.114, .086), (.132, .096), (.150, .090), (.162, .070)], None),
        ('bead', [(.162, .068), (.168, .074), (.175, .068)], None),
        ('plain', [(.175, .066), (.180, .040), (.180, 0)], None)]),
    'baroque': dict(mat=gold, bands=[
        ('bead', [(0, .012), (.005, .019), (.010, .012)], None),
        ('plain', [(.010, .012), (.024, .012), (.042, .022), (.052, .040)], None),
        ('acanthus', [(.052, .040), (.060, .054), (.076, .060), (.090, .052), (.098, .036)], None),
        ('plain', [(.098, .036), (.104, .024), (.105, 0)], None)]),
    'vine': dict(mat=gold, bands=[
        ('egg', [(0, .009), (.007, .019), (.017, .022)], None),
        ('vine', [(.017, .017), (.040, .020), (.063, .017)], None),
        ('laurel', [(.063, .018), (.069, .030), (.080, .034), (.091, .028), (.096, .016)], None),
        ('plain', [(.096, .016), (.101, .010), (.102, 0)], None)]),
    'laurel': dict(mat=gold, bands=[
        ('plain', [(0, .009), (.010, .016), (.016, .015)], None),
        ('laurel', [(.016, .014), (.022, .030), (.036, .038), (.050, .031), (.058, .014)], None),
        ('plain', [(.058, .014), (.066, .010), (.067, 0)], None)]),
    'dutch': dict(mat=ebonised, bands=[
        ('plain', [(0, .007), (.009, .013)], gold),
        ('ripple', [(.009, .015), (.036, .018), (.052, .030)], None),
        ('plain', [(.052, .030), (.060, .042), (.072, .046)], None),
        ('ripple', [(.072, .044), (.094, .040), (.114, .026)], None),
        ('plain', [(.114, .026), (.121, .018), (.122, 0)], None)]),
    'slip': dict(mat=ebonised, bands=[
        ('rope', [(0, .009), (.004, .016), (.010, .012)], gold),
        ('plain', [(.010, .012), (.022, .022), (.040, .030), (.056, .027), (.064, .016)], None),
        ('bead', [(.064, .016), (.068, .021), (.073, .015)], gold),
        ('plain', [(.073, .015), (.078, .010), (.079, 0)], None)]),
    'silver': dict(mat=silver, bands=[
        ('plain', [(0, .006), (.009, .013)], None),
        ('bead', [(.009, .013), (.013, .018), (.018, .013)], None),
        ('plain', [(.018, .013), (.027, .023), (.036, .022), (.041, .012), (.042, 0)], None)]),
    'walnut': dict(mat=walnut, bands=[
        ('plain', [(0, .007), (.008, .012)], gold),
        ('plain', [(.008, .013), (.020, .015), (.038, .030), (.050, .034), (.060, .024)], None),
        ('rope', [(.060, .024), (.064, .029), (.069, .022)], old_gold),
        ('plain', [(.069, .022), (.073, 0)], None)]),
}
LONG = .30  # metres of moulding that one length of the sheet covers, at scale 1


def width(style, k=1.0):
    return STYLES[style]['bands'][-1][1][-1][0] * k


def surface(style, k):
    """Height of the frame at a distance `out` from the picture."""
    pts = [p for b in STYLES[style]['bands'] for p in b[1]][:-1]
    o, z = np.array(pts).T * k
    return lambda out: float(np.interp(out, o, z))


def grids(name, parts, mat, smooth=True):
    """One mesh from several point grids [(P[i][j], UV[i][j])]; flips each so that it faces +z or outwards."""
    v, f, uv = [], [], []
    for P, T, flip in parts:
        P, T = np.asarray(P, 'f8'), np.asarray(T, 'f8')
        n, m = P.shape[:2]
        b = len(v)
        v += [tuple(q) for q in P.reshape(-1, 3)]
        uv += [tuple(q) for q in T.reshape(-1, 2)]
        for i in range(n - 1):
            for j in range(m - 1):
                q = (b + i * m + j, b + (i + 1) * m + j, b + (i + 1) * m + j + 1, b + i * m + j + 1)
                f.append(q[::-1] if flip else q)
    return kit.mesh(name, v, f, mat, smooth, uv)


def outward(o):
    """The headset does not draw the backs of faces: turn those of a closed piece to the outside."""
    b = bmesh.new()
    b.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.to_mesh(o.data)
    b.free()
    return o


def turned(v, f, a, b):
    """Turn every face so that, seen with axes a to the right and b up, it runs anticlockwise."""
    area = lambda q: sum(v[q[i]][a] * v[q[i - 1]][b] - v[q[i - 1]][a] * v[q[i]][b] for i in range(len(q)))
    return [q if area(q) < 0 else q[::-1] for q in f]


def frame_parts(w, h, style, k=1.0, seg=.14, sweep=0.0, oval=False, only=None):
    """Bands grouped by surface: {surface function: [grids]}."""
    st = STYLES[style]
    out = {}
    for strip, prof, mat in st['bands']:
        a, b = art_trim.ROWS[strip]
        prof = np.array(prof) * k
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(prof, axis=0).T))]
        t = d / d[-1]
        V = 1 - ((b - 1.5) + (a - b + 3) * t) / SHEET  # the foot of the pattern lies towards the picture
        real = (b - a) / SHEET * LONG
        scale = LONG * d[-1] / real if strip not in ('plain',) else LONG
        scale = max(scale, .05)
        g = []
        if oval:
            peri = math.pi * (3 * (w + h) / 2 - math.sqrt((3 * w + h) * (w + 3 * h)) / 2)
            n = max(28, round(peri / .045))
            turns = max(1, round(peri / scale * 12) / 12)
            th = np.linspace(0, math.tau, n + 1)
            P = [[((w / 2 + o) * math.sin(q), (h / 2 + o) * math.cos(q), z) for o, z in prof] for q in th]
            T = [[(turns * i / n, x) for x in V] for i in range(n + 1)]
            g.append((P, T, False))
        else:
            for nx, ny, L, D in ((0, 1, w / 2, h / 2), (1, 0, h / 2, w / 2), (0, -1, w / 2, h / 2), (-1, 0, h / 2, w / 2)):
                n = max(2, 2 * math.ceil(L / seg)) if not sweep else 2 * max(8, math.ceil(L / .05))
                P, T = [], []
                for s in np.linspace(-1, 1, n + 1):
                    q = 1 + sweep * (.5 + .5 * math.cos(math.tau * s) - .35)
                    row, tr = [], []
                    for (o, z), v in zip(prof, V):
                        o2, z2 = o * q, z * (1 + (q - 1) * .7)
                        x, y = s * (L + o2), D + o2
                        row.append((x * ny + y * nx, y * ny - x * nx, z2))
                        tr.append((abs(x) / scale + .5 / 12, v))
                    P.append(row); T.append(tr)
                g.append((P, T, False))
        out.setdefault(mat or st['mat'], []).extend(g)
    return out


_cv = {}


def carving(name, size, depth, put, base, mat, n=18, tag='art_carving'):
    """A modelled ornament from the sheet's carvings. `put` maps the tile (x right, y down, 0..1) to the frame's plane; `base(x, y)` is
    the height of what it sits on there."""
    if not _cv:
        _cv.update(np.load(f'{A}/trim/carvings.npz'))
    H, M = _cv[name + '_h'], _cv[name + '_m'] > .5
    from scipy.ndimage import distance_transform_edt
    if name + '_i' not in _cv:
        _cv[name + '_i'] = distance_transform_edt(~M, return_distances=False, return_indices=True)
    near = _cv[name + '_i']
    top = H.max()
    ids, v, uv, f = {}, [], [], []
    g = np.linspace(2, 253, n + 1).round().astype(int)
    ox, oy = art_trim.CARVE[name]

    def vert(i, j):
        if (i, j) not in ids:
            r, c = g[i], g[j]
            inside = M[r, c]
            if not inside:
                r, c = near[0][r, c], near[1][r, c]
            x, y = put(c / 255 * size, r / 255 * size)
            z = base(x, y) + (H[r, c] / top * depth if inside else -.0015)
            ids[i, j] = len(v)
            v.append((x, y, z)); uv.append(((ox + c + .5) / SHEET, 1 - (oy + r + .5) / SHEET))
        return ids[i, j]
    for i in range(n):
        for j in range(n):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            if sum(M[g[a], g[b]] for a, b in q) >= 1:
                k = [vert(*e) for e in q]
                pts = {tuple(np.round(v[e][:2], 5)) for e in k}
                if len(pts) >= 3:
                    f.append(k)
    o = kit.mesh(tag, v, turned(v, f, 0, 1), mat, True, uv)
    o['lm'] = 'vert'
    return o


WALLS = {'left': ((-m3.W, 0), (0, 1), (1, 0)), 'right': ((m3.W, 0), (0, -1), (-1, 0)), 'fire': ((0, m3.F), (1, 0), (0, -1)), 'door': ((0, m3.B), (-1, 0), (0, 1))}


def on_wall(wall, u, z, off=0.0):
    """Matrix from (right, up, out) at a spot on a wall; u is the room's own x or y there."""
    (ox, oy), r, n = WALLS[wall]
    at = (ox + n[0] * off if r[0] == 0 else u, oy + n[1] * off if r[0] else u, z)
    return Matrix(((r[0], 0, n[0], at[0]), (r[1], 0, n[1], at[1]), (0, 1, 0, at[2]), (0, 0, 0, 1)))


PICS = None


def pictures():
    global PICS
    if PICS is None:
        PICS = json.load(open(f'{A}/paintings/layout.json'))
    return PICS


def hang(pic, wall, u, z, h, style, k=1.0, tilt=1.6, turn=0.0, sweep=0.0, oval=False, corner=None, middle=None, size=.0, bow=0, cord=None, plate=False, off=.006, mat=None, n=16):
    """A painting `h` tall (the painted part) with its middle at (u, z) on a wall."""
    P = pictures()[pic]
    x0, y0, x1, y1 = P['box']
    w = h * P.get('aspect', (x1 - x0) / (y1 - y0))
    before = set(bpy.data.objects)
    fw = width(style, k)
    st = STYLES[style]
    swap = (lambda m: mat if (mat and m is st['mat']) else m)
    for fn, g in frame_parts(w, h, style, k, sweep=sweep, oval=oval).items():
        o = grids('art_frame', g, swap(fn)())
        o['lm'] = 'vert'
    # the painting
    zc = st['bands'][0][1][0][1] * k - .003
    U = lambda x, y: ((x0 + (x / w + .5) * (x1 - x0)) / SHEET, 1 - (y0 + (.5 - y / h) * (y1 - y0)) / SHEET)
    if oval:
        q = [(w / 2 * 1.004 * math.cos(a), h / 2 * 1.004 * math.sin(a)) for a in np.linspace(0, math.tau, 44, endpoint=False)]
    else:
        q = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    kit.mesh('art_painting', [(x, y, zc) for x, y in q], [tuple(range(len(q)))], canvas(P['sheet']), False, [U(x, y) for x, y in q])
    # carved ornament
    hi = surface(style, k)
    m = (mat or st['mat'])
    grow = 1 + sweep * .65
    W2, H2 = w / 2 + fw * grow, h / 2 + fw * grow
    size = size or fw * 1.9
    lift = .004 * k

    def base(x, y):
        return hi(max(0.0, max(abs(x) - w / 2, abs(y) - h / 2) / grow))
    if corner:
        for sx in (-1, 1):
            for sy in (-1, 1):
                ov = size * .045
                carving(corner, size, .021 * k * (size / fw / 1.9) ** .5 + lift, lambda x, y: (sx * (W2 + ov - x), sy * (H2 + ov - y)), base, m(), n)
    if middle:
        for nx, ny in middle:
            s = size * .92
            ov = s * .06

            def put(x, y):
                a, b = x - s / 2, (W2 if nx else H2) + ov - y + s * .02
                return (a * ny + b * nx, b * ny - a * nx)
            carving('shell', s, .020 * k + lift, put, base, m(), n)
    if bow:
        carving('bow', bow, .016, lambda x, y: (x - bow / 2, h / 2 + fw * .55 + bow * .74 - y), lambda x, y: .010, m(), n)
    if plate:
        kit.box('art_plate', (-.045 * k, -h / 2 - fw * .62, hi(fw * .5)), (.045 * k, -h / 2 - fw * .62 + .017 * k, hi(fw * .5) + .0045), palette.brass(), .001)['lm'] = 'vert'
    objs = [o for o in bpy.data.objects if o not in before]
    # lean forward from the foot, and hang a hair off true
    foot = -h / 2 - fw
    M = on_wall(wall, u, z, off) @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ Matrix.Translation((0, foot, 0)) @ Matrix.Rotation(math.radians(tilt), 4, 'X') @ Matrix.Translation((0, -foot, 0))
    for o in objs:
        o.matrix_world = M @ o.matrix_basis
    if cord:
        hangers(M, wall, u, w, h, fw, cord)
    return M


RAIL = 4.35


def hangers(M, wall, u, w, h, fw, kind):
    """Cords or chains from the picture rail down to the two rings on the frame."""
    e = w / 2 * .72
    W = on_wall(wall, 0, 0)
    (ox, oy), r, nrm = WALLS[wall]
    for s in (-1, 1):
        a = M @ Vector((s * e, h / 2 + fw * .9, .010))
        one = kind.endswith('1')
        x = u if one else u + (s * e * (r[0] + r[1]) * (.96))
        b = (Vector((x, oy, RAIL)) if r[0] else Vector((ox, x, RAIL))) + Vector((*nrm, 0)) * .034
        d = b - a
        L = d.length
        rot = Matrix.Translation(a) @ d.to_track_quat('Z', 'X').to_matrix().to_4x4()
        if kind.startswith('chain'):
            n = round(L / .031)
            v, f = [], []
            for i in range(n):
                p, qn = (i + .5) * L / n, i % 2
                ring = 8
                b0 = len(v)
                for t in range(ring):
                    an = t * math.tau / ring
                    cx, cz = math.cos(an) * .0085, math.sin(an) * .019
                    for c in range(3):
                        ca = c * math.tau / 3
                        ex, ey = math.cos(ca) * .0024, math.sin(ca) * .0024
                        q = (cx + ex * math.cos(an), ey, cz + ex * math.sin(an))
                        v.append((q[0], q[1], p + q[2]) if qn else (q[1], q[0], p + q[2]))
                for t in range(ring):
                    for c in range(3):
                        g = (b0 + t * 3 + c, b0 + (t + 1) % ring * 3 + c, b0 + (t + 1) % ring * 3 + (c + 1) % 3, b0 + t * 3 + (c + 1) % 3)
                        f.append(g if qn else g[::-1])
            o = outward(kit.mesh('art_chain', v, f, m3.solid('art_chain_brass', (.40, .26, .11), .36, 1.0), True))
        else:
            a0, b0 = art_trim.ROWS['rope']
            R, n = .0042, max(3, round(L / .25))
            P = [[(R * math.cos(t), R * math.sin(t), z) for t in np.linspace(0, math.tau, 6)] for z in np.linspace(0, L, n + 1)]
            T = [[(z / .16, 1 - (a0 + 2 + (b0 - a0 - 4) * j / 5) / SHEET) for j in range(6)] for z in np.linspace(0, L, n + 1)]
            o = grids('art_cord', [(P, T, True)], trim('art_cord_red', tint=(.42, .13, .17), sheen=.2) if 'red' in kind else trim('art_cord_gold', tint=(.75, .62, .44), sheen=.2))
        o.matrix_world = rot
        o['lm'] = 'vert'
        hook(b, nrm)


def hook(at, n):
    """The brass S that rides on the picture rail."""
    n = Vector((*n, 0)); z = Vector((0, 0, 1))
    pts = [at + n * x + z * y for x, y in ((-.004, .030), (.006, .036), (.013, .026), (.012, .004), (.006, -.010), (-.004, -.010), (-.007, .001))]
    o = kit.tube('art_hook', [[tuple(p) for p in pts]], .0034, palette.brass(), 1)
    o['lm'] = 'vert'


# ---- carpets -------------------------------------------------------------------------------------------------


def wool(name, f):
    return m3.image(name, f'{A}/rugs/{f}.png', nor=f'{A}/rugs/{f}_nor.png', rough=.93, sheen=.12, bump=.8)


def rug(name, hx, hy, at, uvf, mat, r=0.0, lift=None, turn=0.0, seed=1, ends='y', thick=.008):
    """A carpet of half sizes hx, hy. uvf maps (|x|, |y|) to its quarter sheet. `lift`: (sx, sy, reach, height) of a corner that curls."""
    rnd = random.Random(seed)
    waves = [(rnd.uniform(1.2, 4), rnd.uniform(0, 6), rnd.uniform(.0015, .0045)) for _ in range(5)]
    wob = lambda s: sum(a * math.sin(s * f + p) for f, p, a in waves)

    def rise(x, y):
        if not lift:
            return thick
        sx, sy, reach, up = lift
        t = max(0.0, 1 - (hx - x * sx + hy - y * sy) / reach)
        return thick + up * t ** 1.8

    def V(x, y):
        """Edges wander by a few millimetres; everything else lies where it was drawn."""
        px = x + (math.copysign(wob(y), x) if abs(x) > hx - 1e-4 else 0)
        py = y + (math.copysign(wob(x + 9), y) if abs(y) > hy - 1e-4 else 0)
        return (px, py, rise(x, y))
    edge_x, edge_y = np.linspace(0, hx - r, max(4, round(hx / .32)) + 1), np.linspace(0, hy - r, max(4, round(hy / .32)) + 1)
    verts, faces, uvs, rim = [], [], [], []
    M = Matrix.Translation((*at, 0)) @ Matrix.Rotation(math.radians(turn), 4, 'Z')

    def add(x, y):
        verts.append(V(x, y)); uvs.append(uvf(abs(x), abs(y)))
        return len(verts) - 1
    for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
        arc = [(hx - r + r * math.sin(a), hy - r + r * math.cos(a)) for a in np.linspace(0, math.pi / 2, 9)[1:-1]] if r else []
        out = [(x, hy) for x in edge_x] + arc + [(hx, y) for y in edge_y[::-1]]
        if lift and (sx, sy) == tuple(lift[:2]):
            bx = np.unique(np.r_[edge_x, hx - lift[2] * np.array([.75, .5, .33, .18, .07])]); by = np.unique(np.r_[edge_y, hy - lift[2] * np.array([.75, .5, .33, .18, .07])])
            out = [(x, hy) for x in bx] + [(hx, y) for y in by[::-1][1:]]
            near = lambda b, h: b[b >= h - lift[2] - 1e-6]
            gx, gy = near(bx, hx), near(by, hy)
            ids = {(x, y): add(sx * x, sy * y) for x in gx for y in gy}
            for x, x2 in zip(gx, gx[1:]):
                for y, y2 in zip(gy, gy[1:]):
                    q = (ids[x, y], ids[x2, y], ids[x2, y2], ids[x, y2])
                    faces.append(q if sx * sy > 0 else q[::-1])
            # the flat rest: two pieces round the curling corner
            a = [(0, 0)] + [(x, 0) for x in edge_x[1:-1]] + [(hx, y) for y in edge_y if y < gy[0]] + [(hx, gy[0])] + [(x, gy[0]) for x in gx[::-1][1:]] + [(0, gy[0])]
            b = [(0, gy[0]), (gx[0], gy[0])] + [(gx[0], y) for y in gy[1:]] + [(x, hy) for x in bx[::-1] if x < gx[0]]
            polys = [a, b]
        else:
            polys = [[(0, 0)] + out]
        for q in polys:
            i = [add(sx * x, sy * y) for x, y in q]
            ar = sum(q[j][0] * q[(j + 1) % len(q)][1] - q[(j + 1) % len(q)][0] * q[j][1] for j in range(len(q)))
            faces.append(i if (ar > 0) == (sx * sy > 0) else i[::-1])
        rim.append(([(sx * x, sy * y) for x, y in out], sx * sy > 0))
    kit.mesh(name, verts, faces, mat, False, uvs).matrix_world = M
    parts = []
    for q, fl in rim:
        P = [[V(x, y), (V(x, y)[0], V(x, y)[1], V(x, y)[2] - thick - .0005)] for x, y in q]
        T = [[uvf(abs(x) * .995, abs(y) * .995)] * 2 for x, y in q]
        parts.append((P, T, not fl))
    e = grids(name + '_edge', parts, mat, False)
    e.matrix_world, e['lm'] = M, 'vert'
    # fringe: knotted warps, combed by nobody
    v, f = [], []
    L, E = (hy, hx) if ends == 'x' else (hx, hy)
    s = -L + r + .01
    while s < L - r - .008:
        s += rnd.uniform(.011, .018)
        for sg in (-1, 1):
            q = (sg * E, s) if ends == 'x' else (s, sg * E)
            z0 = V(*q)
            lean = rnd.gauss(0, .13) + .30 * math.sin(s * 5 + sg) + .15 * math.sin(s * 17)
            ln = rnd.uniform(.045, .078) * (.35 if rnd.random() < .10 else 1)
            for st in (-1, 1):
                w = .0026
                a = lean + st * rnd.uniform(.04, .16)
                cs = [(0, -.002, z0[2] - .003), (ln * .4 * math.sin(a), ln * .4 * math.cos(a), max(.0045, z0[2] - .003)), (ln * math.sin(a * 1.5), ln * math.cos(a * 1.5), max(.002, z0[2] - .012))]
                b = len(v)
                for i, (x, o, z) in enumerate(cs):
                    ww = w * (1, 1.15, .75)[i]
                    for t in (-1, 1):
                        g = x + t * ww + st * .003
                        v.append((z0[0] + sg * o, z0[1] + g, z) if ends == 'x' else (z0[0] + g, z0[1] + sg * o, z))
                up = (sg > 0) == (ends == 'x')
                for i in (0, 2):
                    k = (b + i, b + i + 2, b + i + 3, b + i + 1)
                    f.append(k if up else k[::-1])
    o = kit.mesh(name + '_fringe', v, f, m3.solid('art_fringe', (.200, .148, .090), .95), True)
    o.matrix_world, o['lm'] = M, 'vert'


def carpets():
    B, S, R = (art_rugs.HALF[k] for k in ('big', 'small', 'runner'))
    e = .5 / SHEET
    fit = lambda t: e + t * (1 - 2 * e)
    rug('art_rug', *B, (0, 2.55), lambda x, y: (fit(x / B[0]), fit(y / B[1])), wool('art_rug_big', 'big'), lift=(1, -1, .42, .030), seed=2, ends='x')
    sp = art_rugs.SPLIT
    rug('art_rug2', S[1], S[0], (1.75, -2.1), lambda x, y: ((1 + x / S[1] * (sp - 8)) / SHEET, fit(y / S[0])), wool('art_rug_small', 'small'), r=.16, seed=5, turn=1.2)
    rug('art_runner', *R, (0, -2.72), lambda x, y: ((sp + 1 + x / R[0] * (SHEET - sp - 8)) / SHEET, fit(y / R[1])), wool('art_rug_small', 'small'), seed=7, turn=-.35)


# ---- tapestry ------------------------------------------------------------------------------------------------


def tapestry():
    cx, w, top, h = 3.0, 2.66, 4.035, 2.42
    wall = m3.B
    rnd = random.Random(4)
    rings = 15
    brass, iron = palette.brass(), palette.iron()
    zr = 4.068
    rod_y = wall + .085
    o = kit.lathe('art_tapestry_rod', [(.0001, -1.375), (.0135, -1.375), (.0135, 1.375), (.0001, 1.375)], iron, 12)
    o.matrix_world = Matrix.Translation((cx, rod_y, zr)) @ Matrix.Rotation(math.pi / 2, 4, 'Y'); o['lm'] = 'vert'
    for s in (-1, 1):
        f = kit.lathe('art_tapestry_finial', [(.0135, 0), (.020, .003), (.020, .009), (.012, .013), (.012, .018), (.022, .026), (.025, .037), (.019, .050), (.008, .060), (.007, .064), (.0001, .070)], brass, 14)
        f.matrix_world = Matrix.Translation((cx + s * 1.374, rod_y, zr)) @ Matrix.Rotation(s * math.pi / 2, 4, 'Y'); f['lm'] = 'vert'
        b = kit.lathe('art_tapestry_bracket', [(.0001, 0), (.030, 0), (.030, .005), (.012, .012), (.009, .03), (.009, .072)], iron, 12)
        b.matrix_world = Matrix.Translation((cx + s * 1.30, wall, zr - .012)) @ Matrix.Rotation(-math.pi / 2, 4, 'X'); b['lm'] = 'vert'
    # cloth: hung by rings, so the heading dips a little between them and long soft folds start there
    amp = [(rnd.uniform(1.6, 2.4), rnd.uniform(0, 6.28), .024), (rnd.uniform(3.4, 4.6), rnd.uniform(0, 6.28), .016), (rnd.uniform(7, 8), rnd.uniform(0, 6.28), .0045)]

    def cloth(s, t):
        """s 0..1 from the left as you face it, t 0 at the heading to 1 at the hem. Returns a point in the room."""
        u = s * 2 - 1
        ring = abs(math.sin(math.pi * s * (rings - 1)))
        d = sum(a * math.sin(f * math.pi * u + p + t * .7 * math.sin(p)) for f, p, a in amp) * (.45 + .9 * t)
        d += .012 * ring * math.exp(-t * 7) + .018 * t * t
        e = max(0, abs(u) - .90) / .10  # edges curl out a little
        d += e * e * .020 * (.3 + t)
        z = top - .011 * ring * math.exp(-t * 14) - h * t + .010 * t * math.sin(u * 2.7 + 1) + .008 * t * math.sin(u * 9)
        x = cx - u * (w / 2) * (1 - .012 * t * math.cos(u * 3)) + .004 * math.sin(t * 9 + u) * e
        return (x, wall + .066 + d, z)
    nx, nz = (rings - 1) * 4, 20
    S = np.linspace(0, 1, nx + 1); T = np.linspace(0, 1, nz + 1) ** 1.25
    mat = m3.image('art_tapestry', f'{A}/tapestry/diff.png', nor=f'{A}/tapestry/nor.png', rough=.92, sheen=.10)
    P = [[cloth(s, t) for t in T] for s in S]
    grids('art_tapestry', [(P, [[(s, 1 - t) for t in T] for s in S], True)], mat)
    # frayed hem and sides: loose threads that carry on the colours of the edge
    v, f, uv = [], [], []

    def thread(s, t, dx, dz, wd):
        p = cloth(s, t); b = len(v)
        bend = rnd.uniform(-.4, .4)
        hor = abs(dx) > abs(dz)
        for i, k in enumerate((0, .55, 1)):
            c = (p[0] + dx * k + (0 if hor else bend * abs(dz) * k * k), p[1] + .002 + rnd.uniform(0, .004) * k, p[2] + dz * k - (abs(dx) * .8 * k * k if hor else 0))
            q = wd * (1, .8, .2)[i]
            for m in (-1, 1):
                v.append((c[0] + (0 if hor else -m * q), c[1], c[2] + (m * q if hor else 0)))
                uv.append((min(.995, max(.005, s)), min(.995, max(.005, 1 - t + (k * .02 if t > .5 else 0)))))
        for i in (0, 2):
            g = (b + i, b + i + 1, b + i + 3, b + i + 2)
            f.append(g if (dz < 0 and not hor) or dx < 0 else g[::-1])
    s = .002
    while s < .998:
        thread(s, .999, 0, -rnd.uniform(.012, .034) * (rnd.choice((1, 1, 1, 1.9, .5))), rnd.uniform(.0016, .0036))
        s += rnd.uniform(.0022, .0058)
    for s in (0.0005, .9995):
        t = .02
        while t < .99:
            thread(s, t, (1 if s < .5 else -1) * rnd.uniform(.004, .016) * rnd.choice((1, 1, 2)), 0, .0018)
            t += rnd.uniform(.006, .022)
    kit.mesh('art_tapestry_fray', v, turned([(-x, y, z) for x, y, z in v], f, 0, 2), mat, False, uv)['lm'] = 'vert'
    # rings
    v, f = [], []
    for i in range(rings):
        s = i / (rings - 1)
        x, y, z = cloth(min(.996, max(.004, s)), 0)
        r0 = (zr + .0155 - (z - .012)) / 2
        c = Vector((x, rod_y - .001, zr + .0155 - r0)); tw = rnd.uniform(-.18, .18)
        b, n, m = len(v), 12, 4
        for a in range(n):
            an = a * math.tau / n
            for q in range(m):
                qa = q * math.tau / m + .785
                rr = r0 + .0024 * math.cos(qa)
                e = Vector((.0024 * math.sin(qa) + math.cos(an) * rr * math.sin(tw), math.cos(an) * rr * math.cos(tw), math.sin(an) * rr))
                v.append(tuple(c + e))
        for a in range(n):
            for q in range(m):
                f.append((b + a * m + q, b + (a + 1) % n * m + q, b + (a + 1) % n * m + (q + 1) % m, b + a * m + (q + 1) % m)[::-1])
    outward(kit.mesh('art_tapestry_rings', v, f, brass, True))['lm'] = 'vert'


ALL = ((0, 1), (0, -1), (1, 0), (-1, 0))
TOP = ((0, 1), (0, -1))
SIDE = ((1, 0), (-1, 0))
# picture, wall, along the wall, height of its middle, height of the painted part, frame, and what else is particular to it
HANG = [
    ('dyck_kill', 'fire', 0, 2.95, 1.585, 'grand', dict(corner='corner', middle=ALL, sweep=.16, tilt=2.2, n=22, size=.40)),
    # the salon wall, u = y
    ('wright_lake', 'left', 3.07, 2.72, .86, 'baroque', dict(k=1.25, corner='corner', middle=ALL, sweep=.18, tilt=2.4, turn=.25)),
    ('aiv_moon', 'left', 3.17, 3.74, .52, 'vine', dict(k=.95, corner='leafcorner', tilt=3.2, turn=-.5, cord='chain')),
    ('aiv_storm', 'left', 2.00, 3.10, .80, 'laurel', dict(k=1.15, corner='leafcorner', size=.15, tilt=2.6, turn=-.35)),
    ('law_soth', 'left', 4.20, 3.08, .68, 'baroque', dict(corner='corner', middle=TOP, sweep=.22, tilt=2.6, turn=.4)),
    ('kalf_ewer', 'left', 4.95, 2.93, .56, 'dutch', dict(k=.95, tilt=2.2, turn=-.3, plate=True)),
    ('land_lory', 'left', 1.96, 2.13, .50, 'walnut', dict(k=1.1, tilt=1.8, turn=.5, plate=True)),
    ('schen_read', 'left', 4.22, 2.09, .53, 'dutch', dict(k=.85, tilt=1.8, turn=.2)),
    ('fant_roses', 'left', 1.26, 2.86, .50, 'vine', dict(k=.85, corner='leafcorner', tilt=2.2, turn=.6)),
    ('cdf_greif', 'left', 4.32, 3.855, .37, 'slip', dict(tilt=3.4, turn=.5, cord='chain')),
    ('dyck_lanier', 'left', 1.30, 3.72, .54, 'slip', dict(k=1.1, tilt=3.2, turn=-.4, cord='cord red')),
    ('schen_canal', 'left', 2.21, 3.90, .36, 'baroque', dict(k=.62, mat=old_gold, corner='corner', tilt=3.4, turn=.3, cord='cord1')),
    ('kalf_naut', 'left', 4.95, 2.14, .46, 'silver', dict(k=1.2, tilt=1.6, turn=-.5)),
    ('cos_char', 'left', 3.52, 1.88, .20, 'laurel', dict(k=.62, oval=True, bow=.12, tilt=1, mat=pale_gold)),
    ('cos_floyd', 'left', 2.62, 1.83, .19, 'slip', dict(k=.62, oval=True, tilt=1)),
    ('land_lion', 'left', 1.235, 2.14, .32, 'baroque', dict(k=.62, corner='corner', tilt=1.8, turn=-.4)),
    ('cdf_wood', 'left', 5.05, 3.72, .44, 'vine', dict(k=.7, corner='leafcorner', tilt=3, turn=-.3, cord='cord1 red')),
    ('cdf_sea', 'left', 3.08, 1.80, .27, 'silver', dict(k=.95, tilt=1.2, turn=.3)),
    ('cos_young', 'left', 1.26, 1.62, .17, 'silver', dict(k=.8, tilt=1, turn=.8)),
    # the piers between the windows, u = y
    ('mor_helm', 'right', 1.97, 2.72, .62, 'slip', dict(k=.80, tilt=2, turn=.25, cord='cord1')),
    ('cos_chich', 'right', 1.97, 1.92, .20, 'laurel', dict(k=.62, oval=True, bow=.12, tilt=1)),
    ('dyck_blount', 'right', -1.27, 2.70, .56, 'laurel', dict(k=.72, corner='leafcorner', size=.09, tilt=2, turn=-.3, cord='cord1')),
    ('raeb_pring', 'right', -1.27, 1.93, .26, 'silver', dict(k=.9, tilt=1, turn=.4)),
    # beside the doors, u = x
    ('law_granv', 'door', -1.72, 2.98, .86, 'baroque', dict(k=.85, corner='corner', middle=TOP, sweep=.2, tilt=2.4, turn=.3, cord='chain')),
    ('fant_chrys', 'door', -1.72, 1.95, .46, 'dutch', dict(k=.72, tilt=1.6, turn=-.4, mat=walnut)),
]


def paintings():
    for pic, wall, u, z, h, style, k in HANG:
        hang(pic, wall, u, z, h, style, **k)


def build():
    paintings()
    tapestry()
    carpets()


if __name__ == '__main__':  # python art.py salon|salonclose|over|pier|doors|rugs|rug2|fringe|tap|room [exposure]
    import sys
    m3.start()
    build()
    print(m3.tris())
    D = palette.damask
    kit.box('wl',(-4.75,.0,1.18),(-4.7,5.6,5),D()); kit.box('wr',(4.7,-5.4,1.18),(4.75,5.6,5),D()); kit.box('wf',(-4.7,5.6,1.18),(4.7,5.65,5),D()); kit.box('wd',(-4.7,-5.45,1.18),(4.7,-5.4,5),D())
    kit.box('fl',(-4.7,-5.4,-.05),(4.7,5.6,-.0001),palette.walnut()); kit.box('wn',(-4.72,-5.4,0),(-4.66,5.6,1.18),palette.ebony()); kit.box('ce',(-4.7,-5.4,5),(4.7,5.6,5.05),palette.ebony())
    kit.box('mant',(-1.4,5.15,0),(1.4,5.6,1.745),palette.black_marble())
    for p,w in (((0,.95,3.0),90),((-4.3,2.5,1.45),9),((-4.3,3.6,1.45),9),((-1.2,5.3,2.0),8),((1.2,5.3,2.0),8),((0,4.9,.6),45),((2.2,-4.9,1.75),14),((3.8,-4.9,1.75),14),((4.3,1.97,1.5),4),((4.3,-1.27,1.5),4),((-1.7,-4.6,1.9),8)): m3.lamp(p,w)
    V={'salon':((-.9,2.6,1.5),(-4.7,3.05,2.75),80),'salonclose':((-2.7,3.4,1.9),(-4.7,3.0,2.5),62),'over':((-.7,2.3,1.45),(0,5.6,2.8),50),'pier':((2.6,1.5,1.6),(4.7,1.97,2.4),50),'doors':((-.4,-2.6,1.5),(-1.72,-5.4,2.4),50),
    'rugs':((-2.3,-.6,1.7),(.6,2.9,0),75),'rug2':((.0,-4.9,1.7),(1.2,-1.6,0),76),'room':((2.6,-1.5,1.6),(-3.2,4.6,1.9),85),'fringe':((3.1,1.5,.75),(2.5,2.2,0),50),'tap':((2.6,-2.0,1.6),(3.0,-5.4,2.5),62)}
    v=sys.argv[1]; e=float(sys.argv[2] if len(sys.argv) > 2 else 1.1)
    size=(900,600)
    m3.look(f'/home/user/manor/out/art/{v}.jpg',*V[v],size=size,samples=30,fill=.0,exposure=e)
