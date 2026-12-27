"""Pictures to judge the camp by. python camp_views.py part[,part] view [samples]; views: the readers' seats, or x,y,z:x,y,z:fov"""
import importlib
import math
import os
import sys

import place  # noqa: F401
import bpy
import ground
import m3
import numpy as np

OUT = '/home/user/space/out/camp/'
SEATS = dict(chair=((2.05, 1.72, 1.15), (0, 2.5, .35), 85), chairback=((2.05, 1.72, 1.15), (1.3, -1.5, .3), 85), nest=((-1.95, 1.53, .85), (1.6, 1.8, .45), 85), dome=((-8.08, 3.0, 1.2), (-7.4, 5.2, 1.65), 90), domein=((-5.3, 3.6, 1.75), (-8.2, 3.5, .8), 80),
             domeout=((-2.2, 1.6, 1.7), (-7.5, 3.7, 1.7), 70), hollow=((6.6, 8.0, -.2), (6.6, 10.5, -.6), 85), hollowsee=((8.0, 9.4, .4), (6.6, 7.9, -.9), 60), prow=((.6, 19.6, 1.9), (1.3, 21.0, 1.6), 85), prowsee=((-1.0, 17.6, 2.3), (.8, 19.8, 1.4), 60), rocket=((6.8, -3.2, 1.6), (8.9, -4.0, 1.9), 85),
             rocketsee=((4.0, .2, 1.8), (8.8, -4.0, 2.6), 65), sky=((1.0, -2.4, .45), (1.0, -.6, 1.6), 95), stern=((-1.5, -18.75, 1.3), (-1.2, -20.4, .75), 85), sternsee=((-3.2, -20.6, 1.7), (-1.4, -18.9, .7), 60), fire=((-.6, 5.2, 1.6), (.3, .8, .4), 75), table=((1.95, 3.35, 1.25), (2.45, 2.4, .62), 45), armchair=((.75, 2.55, 1.15), (2.2, 1.6, .5), 50), cushions=((-.55, 2.35, .95), (-2.35, 1.35, .42), 58), blanket=((2.3, -.9, 1.3), (.9, -2.2, .1), 60), orrery=((-7.95, 3.35, 1.45), (-8.68, 3.92, 1.05), 50), desk=((-7.9, 4.35, 1.55), (-7.85, 5.6, .95), 70), shelf=((-7.75, 3.7, 1.35), (-9.4, 3.9, .75), 75), cabin=((7.45, -3.2, 2.1), (8.95, -4.1, 2.15), 75), post=((3.9, 1.0, 1.75), (3.3, .1, 1.7), 60), camp=((3.4, 7.2, 2.6), (-2.0, 1.0, .8), 80))


def floor():
    def patch(x0, x1, y0, y1, s):
        x, y = np.meshgrid(np.arange(x0, x1 + s, s), np.arange(y0, y1 + s, s), indexing='ij'); z = ground.height(x, y); n, m = x.shape; i = np.arange(n * m).reshape(n, m); f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
        me = bpy.data.meshes.new('ground'); me.from_pydata(np.stack([x, y, z], -1).reshape(-1, 3).tolist(), [], f.tolist()); me.polygons.foreach_set('use_smooth', [True] * len(f)); me.materials.append(m3.tile('t_ground', '/home/user/envwork/assets/tex/worn_rock_natural_01', 2.5, tint=(.42, .40, .39), sat=.4)); m3.kit.link(bpy.data.objects.new('ground', me))
    patch(-22, 22, -33, 33, .12)


def clear():
    """As in the bake: glowing paper and glass cast no shadow."""
    old = m3.finish
    def finish():
        out = old()
        for o in out: o.visible_shadow = not any(m and (m3.MATS[m.name]['emit'] or m3.MATS[m.name]['kind'] == 'glass') for m in o.data.materials)
        return out
    m3.finish = finish


def shoot(views, spp=28, ev=0.0, size=(960, 640), sun=1.6, fire=260):
    m3.LIGHTS.append(dict(p=[0, 2.6, .45], w=fire, c=[1, .50, .20], r=.22, group='fire')); first = True
    for v in views:
        if v in SEATS: eye, to, fov = SEATS[v]
        else: a, b, c = v.split(':'); eye, to, fov = [float(q) for q in a.split(',')], [float(q) for q in b.split(',')], float(c)
        name = v if v in SEATS else 'v_' + str(abs(hash(v)) % 10000); path = f'{OUT}{os.environ.get("TAG", "")}{name}.jpg'
        if first:
            s = bpy.data.lights.new('sun', 'SUN'); s.energy, s.angle, s.color = sun, .02, (1, .95, .88); o = m3.kit.link(bpy.data.objects.new('sun', s)); e, a = math.radians(33), math.radians(70); d = m3.Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e))); o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
            m3.look(path, eye, to, fov, size, spp, fill=.10, exposure=ev); first = False
        else:
            c = bpy.context.scene.camera; c.location = eye; c.data.angle = math.radians(fov); c.rotation_euler = (m3.Vector(to) - m3.Vector(eye)).to_track_quat('-Z', 'Y').to_euler(); bpy.context.scene.render.filepath = path; bpy.ops.render.render(write_still=True)
        print('picture', path, flush=True)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); m3.start(); parts = sys.argv[1].split(',')
    for p in parts:
        mod, _, fn = p.partition('.'); getattr(importlib.import_module(mod), fn or 'build')()
    n, top = m3.tris(); print('triangles', n, top)
    if len(sys.argv) > 2: floor(); clear(); shoot(sys.argv[2].split('+'), int(sys.argv[3]) if len(sys.argv) > 3 else 24, float(os.environ.get('EV', 0)))
