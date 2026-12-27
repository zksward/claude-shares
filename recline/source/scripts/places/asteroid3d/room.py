"""The whole asteroid. `python room.py view[,view] [samples] [exposure] [part,part]` looks at it."""
import math
import sys

import place  # noqa: F401
import m3

VIEWS = {  # name: eye (x, y, z), degrees to the right of straight ahead, degrees up
    'chair': (2.1, 1.7, 1.15, -60, -5), 'camp': (6, -5, 3.2, -45, -8), 'far': (30, -45, 14, -35, -12), 'hollow': (6.6, 7.4, .45, 5, -8), 'prow': (.6, 19.4, 1.95, 0, -5), 'side': (0, -10, 1.6, 0, 0), 'under': (45, 0, -14, -90, 14),
}


def build(parts='shell,camp'):
    import importlib
    m3.start()
    for p in parts.split(','):
        importlib.import_module(p).build()


if __name__ == '__main__':
    import bpy
    views, spp, ev = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 24, float(sys.argv[3]) if len(sys.argv) > 3 else .5
    build(*sys.argv[4:5])
    print(m3.tris())
    for i, s in enumerate(views.split(',')):
        x, y, z, t, u = VIEWS[s]
        a, u = math.radians(t), math.radians(u)
        out = f'/home/user/space/out/room_{s}.jpg'
        if i == 0:
            m3.look(out, (x, y, z), (x + math.sin(a), y + math.cos(a), z + math.tan(u)), 80, samples=spp, exposure=ev, fill=.12)
        else:
            c = bpy.context.scene.camera
            c.location, c.rotation_euler = (x, y, z), (math.pi / 2 + u, 0, -a)
            bpy.context.scene.render.filepath = out
            bpy.ops.render.render(write_still=True)
