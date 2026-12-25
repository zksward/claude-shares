"""Paints the three sheets the curiosities share: book spines, papers and dials, petals and leaves. python curios_art.py"""
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = os.environ.get('MANOR_ART', '/home/user/manor/art')
S = 2  # painted at twice the size, then reduced
FONT = '/usr/share/fonts/truetype/'
SERIF, BOLD, ITAL = FONT + 'liberation/LiberationSerif-Regular.ttf', FONT + 'freefont/FreeSerifBold.ttf', FONT + 'liberation/LiberationSerif-Italic.ttf'


def noise(h, w, cells, seed, octaves=4):
    g = np.random.default_rng(seed)
    out, amp, tot = np.zeros((h, w), 'f4'), 1.0, 0
    for o in range(octaves):
        c = cells * 2 ** o
        n = Image.fromarray(g.random((max(2, int(c * h / w) + 2), c + 2)).astype('f4')).resize((w, h), Image.BICUBIC)
        out += amp * np.asarray(n)
        tot += amp
        amp *= .55
    return out / tot


def normals(height, strength):
    gy, gx = np.gradient(height)
    n = np.dstack([-gx * strength, gy * strength, np.ones_like(gx)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return n * .5 + .5


def save(folder, **pics):
    os.makedirs(f'{OUT}/{folder}', exist_ok=True)
    for k, a in pics.items():
        im = Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('u1'))
        im.resize((1024, 1024), Image.LANCZOS).save(f'{OUT}/{folder}/{k}.png')


# ---- books: three rows of spines (14, 20, 20), then a strip with page edges and five front covers ------------------------
ROWS = [(0, 14), (256, 20), (512, 20)]  # top in pixels, how many
TONES = [(74, 24, 17), (30, 44, 32), (27, 32, 58), (86, 50, 24), (46, 27, 19), (112, 78, 42), (27, 26, 28), (66, 18, 34), (124, 104, 74), (36, 52, 60), (58, 34, 52), (92, 36, 20)]
TITLES = '''THE ODYSSEY|HOMER;MIDDLE-MARCH|G. ELIOT;PARADISE LOST|MILTON;ESSAYS|MONTAIGNE;NATURAL HISTORY|VOL. II;TRAVELS IN THE EAST|;SONNETS|SHAKE-SPEARE;THE GARDEN|HERBAL;
VILLETTE|C. BRONTË;PERSUASION|J. AUSTEN;POEMS|KEATS;IVANHOE|SCOTT;MOTHS|& BUTTER-FLIES;FAUST|GOETHE;BLEAK HOUSE|DICKENS;THE NIGHT SKY|;WALDEN|THOREAU;EMMA|J. AUSTEN;
THE ILIAD|HOMER;DON QUIXOTE|VOL. I;FAIRY TALES|;IDYLLS|TENNYSON;CRANFORD|GASKELL;AENEID|VIRGIL;FERNS|OF BRITAIN;SHELLEY|POEMS;THE MOON-STONE|COLLINS;MEDITA-TIONS|;
EVELINA|BURNEY;WAVERLEY|SCOTT;BYRON|VOL. III;OLD BALLADS|;CLOCKS|& DIALS;SHIRLEY|C. BRONTË;ROSES|;SEA VOYAGES|;PLUTARCH|LIVES;OVID|'''.replace('\n', '').split(';')


def spines():
    r = random.Random(11)
    N = 1024 * S
    col = np.zeros((N, N, 3), 'f4')
    gold = Image.new('L', (N, N), 0)
    dg = ImageDraw.Draw(gold)
    hgt = np.zeros((N, N), 'f4')
    label = Image.new('RGBA', (N, N), (0, 0, 0, 0))
    dl = ImageDraw.Draw(label)
    grain, blot, fine = noise(N, N, 150, 1, 3), noise(N, N, 14, 2, 4), noise(N, N, 300, 3, 2)
    wear = np.zeros((N, N), 'f4')
    k = 0

    def words(d, cx, cy, w, h, text, fill, font=BOLD, big=1.0):
        lines = [q for part in text.split() for q in part.split('-')]
        size = min(h / max(1, len(lines)) * .98, 24 * S * big)
        while size > 5:
            f = ImageFont.truetype(font, int(size))
            if max(f.getlength(q) for q in lines) <= w and size * 1.0 * len(lines) <= h:
                break
            size -= 1
        for i, q in enumerate(lines):
            d.text((cx, cy + (i - (len(lines) - 1) / 2) * size * .98), q, fill=fill, font=f, anchor='mm')

    def ornament(cx, cy, q, kind):
        if kind == 0:  # quatrefoil
            for a in range(4):
                x, y = cx + q * .5 * math.cos(a * math.pi / 2), cy + q * .5 * math.sin(a * math.pi / 2)
                dg.ellipse([x - q * .36, y - q * .36, x + q * .36, y + q * .36], outline=235, width=S)
            dg.ellipse([cx - q * .14, cy - q * .14, cx + q * .14, cy + q * .14], fill=235)
        elif kind == 1:  # a leafy sprig
            dg.line([(cx, cy + q), (cx, cy - q)], fill=235, width=S)
            for t in (-.5, 0, .5):
                for s in (-1, 1):
                    dg.ellipse([cx + s * q * .34 - q * .26, cy + t * q - q * .13, cx + s * q * .34 + q * .26, cy + t * q + q * .13], fill=225)
        elif kind == 2:  # star
            for a in range(8):
                l = q * (.95 if a % 2 == 0 else .5)
                dg.line([(cx, cy), (cx + l * math.cos(a * math.pi / 4), cy + l * math.sin(a * math.pi / 4))], fill=235, width=int(1.5 * S))
        else:  # lozenge with dots
            dg.polygon([(cx, cy - q), (cx + q * .6, cy), (cx, cy + q), (cx - q * .6, cy)], outline=235, width=S)
            dg.ellipse([cx - q * .2, cy - q * .2, cx + q * .2, cy + q * .2], fill=235)
    cells = []
    for top, n in ROWS:
        w = N / n
        for i in range(n):
            x0, x1, y0, y1 = int(i * w), int((i + 1) * w), top * S, (top + 256) * S
            tone = np.array(TONES[(k * 5 + k // 12) % 12], 'f4') / 255 * r.uniform(.8, 1.2)
            col[y0:y1, x0:x1] = tone
            cells.append((x0, y0, x1, y1, tuple(tone)))
            cx, cw = (x0 + x1) / 2, x1 - x0
            H = y1 - y0
            style = r.choice(['bands', 'bands', 'bands', 'cloth', 'plain'])
            edges = [0, 1]
            yy = np.arange(y0, y1)[:, None]
            if style == 'bands':
                nb = r.choice([4, 5, 5])
                bz = [.07 + .84 * (q + (1 if q else .85)) / (nb + 1) for q in range(nb)]
                edges = [.03] + bz + [.965]
                for b in bz:
                    c = y0 + b * H
                    hgt[y0:y1, x0:x1] += 1.0 * np.clip(1 - np.abs(yy - c) / (4.2 * S), 0, 1) ** .5
                    wear[y0:y1, x0:x1] += .8 * np.clip(1 - np.abs(yy - c) / (4 * S), 0, 1)
                    for o in (-6, 6):
                        dg.line([(x0, c + o * S), (x1, c + o * S)], fill=230, width=S)
                kind = r.randrange(4)
                t = r.choice([1, 1, 2])
                for q in range(nb + 1):
                    a, b = y0 + edges[q] * H + 8 * S, y0 + edges[q + 1] * H - 8 * S
                    if q not in (t, t + 1) and r.random() < .92:
                        ornament(cx, (a + b) / 2, min((b - a) * .40, cw * .30), kind)
                    if q == t or (q == t + 1 and TITLES[k % len(TITLES)].split('|')[1] and nb > 3):
                        if r.random() < .7:
                            c = r.choice([(92, 20, 16), (22, 34, 26), (24, 22, 24), (120, 84, 40)])
                            dl.rectangle([x0, a - 1 * S, x1, b + 1 * S], fill=(*c, 255))
                            dg.line([(x0, a), (x1, a)], fill=220, width=S); dg.line([(x0, b), (x1, b)], fill=220, width=S)
                        words(dg, cx, (a + b) / 2, cw * .78, (b - a) * .84, TITLES[k % len(TITLES)].split('|')[0 if q == t else 1] or '~', 240)
            elif style == 'cloth':  # blocked cloth, all over with gilt
                a, b = y0 + .13 * H, y0 + .42 * H
                for z in (.035, .05, .10, .45, .90, .95, .965):
                    dg.line([(x0, y0 + z * H), (x1, y0 + z * H)], fill=225, width=S * r.choice([1, 1, 2]))
                words(dg, cx, (a + b) / 2, cw * .80, b - a, TITLES[k % len(TITLES)].split('|')[0], 240, big=1.25)
                for z in (.52, .62, .72, .82):
                    ornament(cx, y0 + (z + .01) * H, cw * .28, k % 4)
            else:
                a, b = y0 + .2 * H, y0 + .46 * H
                for z in (.06, .18, .48, .88, .94):
                    dg.line([(x0, y0 + z * H), (x1, y0 + z * H)], fill=225, width=S)
                words(dg, cx, (a + b) / 2, cw * .78, b - a, TITLES[k % len(TITLES)].split('|')[0], 235)
            e = np.clip(np.minimum(yy - y0, y1 - yy) / (12 * S), 0, 1)
            wear[y0:y1, x0:x1] += (1 - e) * .9
            across = np.abs(np.linspace(-1, 1, x1 - x0))[None]
            wear[y0:y1, x0:x1] += .35 * across ** 6
            k += 1
    # page edges
    y0 = 768 * S
    lines = noise(256 * S, 1, 2, 5, 1)
    g = np.random.default_rng(3)
    row = g.random((1, 128 * S)).astype('f4')
    row = (row + np.roll(row, 1, 1)) / 2
    pg = (np.array([.52, .42, .27], 'f4') * (.62 + .55 * row[..., None])) * (.8 + .4 * noise(256 * S, 128 * S, 5, 6)[..., None])
    # front covers: the same leathers as spines 0..4
    for i in range(5):
        x0, x1 = (144 + 176 * i) * S, (144 + 176 * (i + 1)) * S
        col[y0:, x0:x1] = cells[i][4]
        for o, wd in ((9, 2), (14, 1), (26, 1)):
            dg.rectangle([x0 + o * S, y0 + o * S, x1 - o * S, y0 + (256 - o) * S], outline=225, width=wd * S)
        cx, cy = (x0 + x1) / 2, y0 + 128 * S
        for a, b in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            ornament(cx + a * 50 * S, cy + b * 90 * S, 11 * S, (i + 1) % 4)
        for t in range(16):
            a = t * math.tau / 16
            ornament(cx + 30 * S * math.cos(a), cy + 42 * S * math.sin(a), 6 * S, 1 if i % 2 else 2)
        ornament(cx, cy, 20 * S, i % 4)
        xx, yy = np.abs(np.linspace(-1, 1, x1 - x0))[None], np.abs(np.linspace(-1, 1, N - y0))[:, None]
        wear[y0:, x0:x1] += np.maximum(xx ** 30, yy ** 40) * 1.2
    lb = np.asarray(label).astype('f4') / 255
    col = col * (1 - lb[..., 3:]) + lb[..., :3] * lb[..., 3:]
    wear = np.clip(wear, 0, 1) * np.clip((blot - .38) * 4, 0, 1)
    col *= (.55 + .62 * blot + .30 * (grain - .5))[..., None]
    col = col + (np.array([.42, .27, .15], 'f4') - col) * (wear * .5)[..., None]
    go = np.asarray(gold.filter(ImageFilter.GaussianBlur(.5 * S))).astype('f4') / 255
    go *= np.clip(1.25 - 1.5 * np.clip(blot - .52, 0, 1) * 2 - wear * .9 + .4 * (fine - .5), 0, 1)
    gc = np.array([.80, .57, .25], 'f4') * (.8 + .4 * fine)[..., None]
    col = col * (1 - go[..., None]) + gc * go[..., None]
    rough = np.clip(.50 + .25 * (grain - .5) + .2 * wear, 0, 1) * (1 - go) + .36 * go
    col[y0:, :128 * S], rough[y0:, :128 * S] = pg, .9
    hgt += .10 * grain - .25 * go + .05 * fine
    hgt[y0:, :128 * S] = row * .35
    arm = np.dstack([np.ones_like(rough), rough, go * .9])
    save('curios_books', diff=col, nor=normals(hgt, 2.6), arm=arm)


# ---- papers and dials --------------------------------------------------------------------------------------------------------
CELL = dict(book=(0, 0, 640, 448), dial=(640, 0, 1024, 384), mini=(640, 384, 832, 640), letter=(832, 384, 1024, 512), moth=(832, 512, 1024, 640), globe=(0, 448, 512, 704),
            silk=(0, 704, 512, 1024), music=(512, 704, 1024, 1024), paper=(520, 640, 632, 696), wine=(520, 456, 568, 500))
LAND = [  # longitude, latitude: rough old-map continents
    [(-165, 65), (-130, 70), (-95, 72), (-80, 65), (-62, 58), (-55, 50), (-70, 43), (-81, 30), (-83, 26), (-90, 29), (-97, 25), (-92, 16), (-82, 9), (-88, 14), (-105, 20), (-115, 30), (-124, 42), (-132, 55), (-155, 58)],
    [(-78, 9), (-60, 9), (-50, 0), (-35, -7), (-40, -22), (-55, -35), (-66, -45), (-70, -54), (-74, -48), (-71, -25), (-80, -5)],
    [(-16, 14), (-6, 35), (10, 37), (32, 31), (43, 11), (51, 11), (40, -5), (40, -17), (30, -31), (18, -34), (12, -17), (9, 3), (-8, 5)],
    [(-9, 38), (-1, 44), (-4, 48), (5, 52), (10, 56), (6, 60), (14, 67), (28, 71), (60, 69), (100, 77), (140, 73), (178, 67), (160, 60), (156, 52), (138, 54), (128, 40), (120, 32), (108, 20), (104, 9), (98, 15), (88, 21), (80, 10), (73, 19), (62, 25), (52, 18), (43, 13), (35, 29), (36, 36), (27, 37), (22, 38), (18, 41), (14, 38), (12, 44), (3, 42)],
    [(114, -22), (130, -12), (142, -11), (153, -26), (148, -38), (131, -32), (116, -35)], [(-50, 60), (-22, 70), (-30, 82), (-60, 80)],
    [(-5, 50), (1, 51), (-2, 57), (-6, 57)], [(131, 32), (141, 36), (144, 43), (138, 37)], [(44, -24), (49, -14), (47, -25)], [(96, 4), (106, -5), (118, -8), (140, -6), (118, 4), (108, 2)]]


def curio():
    N = 1024 * S
    r = random.Random(4)
    im = Image.new('RGB', (N, N), (150, 122, 82))
    d = ImageDraw.Draw(im)
    gold = Image.new('L', (N, N), 0)
    f = lambda p, q: ImageFont.truetype(p, int(q * S))
    P = lambda c, x, y: ((CELL[c][0] + x) * S, (CELL[c][1] + y) * S)
    ink = (44, 30, 20)
    # open book
    text = ('The evening had drawn in early, and the fire was made up high. She had chosen the deep chair by the window, where the last of the light came through the old glass, '
            'and there with a lamp at her shoulder and the rain upon the leaves outside she read on, page after page, until the clock in the corner struck and nobody heard it. ').split()
    j = 0
    for side in (0, 1):
        x0, wd, y = 40 + side * 320, 240, 40
        d.text(P('book', x0 + wd / 2, 26), 'CHAPTER THE NINTH' if side else 'AN EVENING BOOK', fill=ink, font=f(SERIF, 11), anchor='mm')
        if side == 0:  # an engraving of a fern and a moth
            cx, cy = x0 + wd / 2, 118
            d.rectangle([*P('book', cx - 78, cy - 70), *P('book', cx + 78, cy + 70)], outline=ink, width=S)
            for a in (-.5, -.05, .45):
                for t in range(26):
                    q = t / 26
                    px, py = cx + math.sin(a) * 110 * q + 14 * a * q * q, cy + 60 - 118 * q * math.cos(a)
                    l = 20 * (1 - q) + 2
                    for s in (-1, 1):
                        d.line([P('book', px, py), P('book', px + s * l, py - l * .5)], fill=ink, width=S)
            y = 206
        ft = f(SERIF, 11.5)
        while y < 420:
            line = []
            while ft.getlength(' '.join(line + [text[j % len(text)]])) < wd * S and len(line) < 14:
                line.append(text[j % len(text)]); j += 1
            gap = (wd * S - sum(ft.getlength(q) for q in line)) / max(1, len(line) - 1)
            x = P('book', x0, 0)[0]
            for q in line:
                d.text((x, P('book', 0, y)[1]), q, fill=ink, font=ft); x += ft.getlength(q) + gap
            y += 14.5
    # dial
    cx, cy = P('dial', 192, 192)
    d.rectangle([*P('dial', 0, 0), *P('dial', 384, 384)], fill=(112, 78, 34))
    d.ellipse([cx - 188 * S, cy - 188 * S, cx + 188 * S, cy + 188 * S], fill=(196, 180, 146))
    for k in range(60):
        a = k * math.tau / 60
        q0 = 168 if k % 5 else 162
        d.line([(cx + q0 * S * math.sin(a), cy - q0 * S * math.cos(a)), (cx + 176 * S * math.sin(a), cy - 176 * S * math.cos(a))], fill=ink, width=(2 if k % 5 else 5) * S)
    d.ellipse([cx - 178 * S, cy - 178 * S, cx + 178 * S, cy + 178 * S], outline=ink, width=S)
    for k, t in enumerate('XII I II III IIII V VI VII VIII IX X XI'.split()):
        q = Image.new('L', (110 * S, 60 * S), 0)
        ImageDraw.Draw(q).text((55 * S, 30 * S), t, fill=255, font=f(BOLD, 42), anchor='mm')
        q = q.rotate(-k * 30, expand=True, resample=Image.BICUBIC)
        a = k * math.pi / 6
        im.paste((26, 18, 14), (int(cx + 134 * S * math.sin(a) - q.width / 2), int(cy - 134 * S * math.cos(a) - q.height / 2)), q)
    d.ellipse([cx - 96 * S, cy - 96 * S, cx + 96 * S, cy + 96 * S], outline=(150, 108, 50), width=2 * S)
    for t in range(12):
        a = t * math.tau / 12
        d.ellipse([cx + 60 * S * math.cos(a) - 20 * S, cy + 60 * S * math.sin(a) - 20 * S, cx + 60 * S * math.cos(a) + 20 * S, cy + 60 * S * math.sin(a) + 20 * S], outline=(164, 124, 66), width=S)
    for deg, l, w in ((292, 88, 9), (258, 146, 6)):  # a quarter to ten
        a = math.radians(deg)
        u, v = (math.sin(a), -math.cos(a)), (math.cos(a), math.sin(a))
        d.polygon([(cx + (u[0] * p + v[0] * q) * S, cy + (u[1] * p + v[1] * q) * S) for p, q in ((-16, -2), (-16, 2), (l * .6, 2), (l * .72, w), (l, 0), (l * .72, -w), (l * .6, -2))], fill=(14, 12, 14))
    d.ellipse([cx - 7 * S, cy - 7 * S, cx + 7 * S, cy + 7 * S], fill=(120, 84, 34))
    # miniature: a cut-paper profile
    d.rectangle([*P('mini', 0, 0), *P('mini', 192, 256)], fill=(190, 170, 130))
    prof = [(66, 256), (70, 214), (84, 196), (82, 178), (64, 176), (58, 168), (61, 160), (54, 153), (57, 147), (50, 140), (60, 122), (57, 108), (62, 90), (78, 72), (98, 64), (114, 50), (132, 50), (140, 66), (134, 80), (142, 98), (140, 122), (126, 142), (118, 160), (120, 184), (136, 204), (160, 216), (170, 256)]
    d.polygon([P('mini', *q) for q in prof], fill=(24, 19, 18))
    for a in range(9):
        d.line([P('mini', 122 + a, 60 + a * 3), P('mini', 136, 48 + a * 4)], fill=(60, 50, 44), width=1)
    # letter with a seal
    d.rectangle([*P('letter', 0, 0), *P('letter', 192, 128)], fill=(186, 162, 118))
    for q in ((0, 0), (192, 0)):
        d.line([P('letter', *q), P('letter', 96, 72)], fill=(130, 104, 66), width=2 * S)
    d.ellipse([*P('letter', 80, 56), *P('letter', 112, 88)], fill=(96, 14, 16)); d.ellipse([*P('letter', 86, 62), *P('letter', 106, 82)], outline=(140, 34, 30), width=2 * S)
    # moth wing: root on the left, tip on the right
    d.rectangle([*P('moth', 0, 0), *P('moth', 192, 128)], fill=(122, 92, 56))
    for q in range(192):
        t = q / 192
        c = (int(96 + 66 * math.sin(t * 7) ** 2), int(66 + 54 * math.sin(t * 7) ** 2), int(38 + 30 * math.sin(t * 7) ** 2))
        d.line([P('moth', q, 0), P('moth', q + 6 * math.sin(q), 128)], fill=c, width=S)
    for a in range(9):
        d.line([P('moth', 0, 64), P('moth', 192, a * 16)], fill=(66, 44, 26), width=S)
    d.ellipse([*P('moth', 108, 34), *P('moth', 142, 68)], fill=(30, 22, 26)); d.ellipse([*P('moth', 116, 42), *P('moth', 134, 60)], fill=(170, 140, 90))
    # globe
    d.rectangle([*P('globe', 0, 0), *P('globe', 512, 256)], fill=(120, 110, 78))
    pt = lambda lo, la: P('globe', (lo + 180) / 360 * 512, (90 - la) / 180 * 256)
    for i, c in enumerate(LAND):
        d.polygon([pt(*q) for q in c], fill=[(160, 118, 66), (142, 124, 70), (164, 104, 62), (150, 126, 78), (158, 112, 70), (170, 150, 110)][i % 6], outline=(66, 42, 24))
    for lo in range(-180, 181, 15):
        d.line([pt(lo, 90), pt(lo, -90)], fill=(92, 78, 52), width=1)
    for la in range(-75, 76, 15):
        d.line([pt(-180, la), pt(180, la)], fill=(92, 78, 52), width=1 if la else 3)
    # music
    d.rectangle([*P('music', 0, 0), *P('music', 512, 320)], fill=(180, 156, 112))
    d.text(P('music', 256, 24), 'NOCTURNE', fill=ink, font=f(SERIF, 20), anchor='mm')
    for s in range(5):
        y = 52 + s * 54
        for l in range(5):
            d.line([P('music', 26, y + l * 6), P('music', 486, y + l * 6)], fill=ink, width=S // 2 or 1)
        x = 48
        while x < 480:
            q = r.randrange(0, 9) * 3
            d.ellipse([*P('music', x - 4, y + q - 3), *P('music', x + 4, y + q + 3)], fill=ink)
            d.line([P('music', x + 4, y + q), P('music', x + 4, y + q - 18)], fill=ink, width=S)
            x += r.choice([12, 14, 24])
    d.rectangle([*P('wine', 0, 0), *P('wine', 48, 44)], fill=(40, 5, 9))
    a = np.asarray(im).astype('f4') / 255
    age = noise(N, N, 9, 8)
    a *= (.66 + .55 * age)[..., None]
    a[..., 2] *= .93
    fold = np.exp(-((np.arange(640 * S) - 320 * S) / (15. * S)) ** 2)
    a[:448 * S, :640 * S] *= (1 - .55 * fold)[None, :, None]
    # pleated silk, brighter where the lamp stands behind it
    x0, y0, x1, y1 = [q * S for q in CELL['silk']]
    u, v = np.meshgrid(np.linspace(0, 1, x1 - x0), np.linspace(0, 1, y1 - y0))
    pl = u * 26 + .06 * np.sin(v * 5 + u * 40)
    fr = pl % 1
    shade = .50 + .50 * np.sin(math.pi * fr) ** .7
    shade *= .8 + .4 * np.random.default_rng(5).random(40)[pl.astype(int) % 40]
    glow = .30 + .85 * np.exp(-((v - .58) / .30) ** 2)
    weave = .92 + .16 * noise(y1 - y0, x1 - x0, 90, 12, 2)
    a[y0:y1, x0:x1] = np.array([.86, .47, .17], 'f4') * (shade * glow * weave)[..., None]
    save('curios_paper', diff=a)


# ---- petals and leaves: sixteen cells, every one drawn from its root (bottom) to its tip (top) ------------------------------
FLORA = ['hyd0', 'hyd1', 'hyd2', 'hyd3', 'hyd4', 'rose0', 'rose1', 'rose2', 'leaf0', 'leaf1', 'fern', 'ivy', 'moss', 'stem', 'dry', 'heart']


def flora():
    c = 256 * S
    out = np.zeros((4 * c, 4 * c, 3), 'f4')
    v, u = np.meshgrid(np.linspace(1, 0, c), np.linspace(-1, 1, c), indexing='ij')

    def petal(root, mid, edge, seed, veins=9, dark=.22):
        n = noise(c, c, 7, seed)
        t = np.clip(v + .25 * (n - .5), 0, 1)[..., None]
        root, mid, edge = (np.array(q, 'f4') / 255 for q in (root, mid, edge))
        a = np.where(t < .5, root + (mid - root) * (t * 2), mid + (edge - mid) * (t * 2 - 1))
        fan = np.sin((u / (.35 + .65 * v)) * veins * 2.4 + 2 * n)
        a = a * (1 - dark * np.clip(fan, 0, 1) ** 4 * (1 - v * .5))[..., None]
        return a * (.78 + .44 * n)[..., None]

    def leaf(dark, light, vein, seed, side=7, slope=.8):
        n = noise(c, c, 10, seed)
        k = ((v - np.abs(u) * slope) * side) % 1
        ve = np.maximum(np.clip(1 - np.abs(k - .5) * 14, 0, 1) * .75, np.clip(1 - np.abs(u) * 26, 0, 1))
        dark, light, vein = (np.array(q, 'f4') / 255 for q in (dark, light, vein))
        a = dark + (light - dark) * (np.clip(np.abs(k - .5) * 1.6, 0, 1) * .6 + .5 * (n - .3))[..., None]
        return (a + (vein - a) * ve[..., None] * .6) * (.75 + .5 * n)[..., None]
    pics = dict(hyd0=petal((120, 126, 128), (72, 82, 122), (48, 52, 92), 1), hyd1=petal((126, 112, 124), (92, 62, 108), (58, 32, 74), 2), hyd2=petal((132, 134, 96), (112, 112, 88), (104, 74, 84), 3),
                hyd3=petal((112, 108, 120), (70, 56, 100), (40, 30, 66), 4), hyd4=petal((122, 126, 104), (94, 102, 110), (72, 72, 104), 5),
                rose0=petal((44, 6, 10), (92, 12, 20), (112, 20, 28), 6, 6, .15), rose1=petal((60, 14, 22), (116, 36, 44), (134, 58, 60), 7, 6, .15), rose2=petal((92, 48, 32), (158, 112, 88), (172, 128, 108), 8, 6, .15),
                leaf0=leaf((16, 32, 16), (44, 66, 32), (92, 108, 62), 9), leaf1=leaf((10, 24, 14), (30, 50, 26), (64, 82, 48), 10, 6, .6), fern=leaf((22, 42, 18), (58, 84, 34), (92, 110, 56), 11, 12, .5),
                ivy=leaf((14, 30, 18), (34, 54, 32), (132, 138, 98), 12, 4, 1.2))
    n1, n2 = noise(c, c, 26, 13, 4), noise(c, c, 60, 14, 3)
    pics['moss'] = np.array([.20, .27, .08], 'f4') * (.25 + 1.5 * np.clip(n1 * n2 * 2.2 - .15, 0, 1))[..., None]
    pics['stem'] = np.array([.16, .15, .07], 'f4') * (.7 + .6 * n1)[..., None]
    pics['dry'] = np.array([.40, .28, .24], 'f4') * (.6 + .8 * n1)[..., None]
    pics['heart'] = np.array([.12, .10, .06], 'f4') * (.6 + .8 * n2)[..., None]
    for i, k in enumerate(FLORA):
        y, x = divmod(i, 4)
        out[y * c:(y + 1) * c, x * c:(x + 1) * c] = pics[k]
    save('curios_flora', diff=out)


if __name__ == '__main__':
    spines(); curio(); flora()
