"""The whole chamber. `python room.py seat[,seat] [samples] [exposure] [part,part]` looks at it from the seats."""
import math
import sys

import place  # noqa: F401
import m3

SEATS = {  # name: eye (x, y, z), degrees to the right of the hearth
    'settle': (-1.35, 1.75, 1.15, 48), 'chair': (2.2, 2.75, 1.15, -45), 'furs': (.9, 2.6, .85, -10), 'window': (5.35, -.2, 1.2, -75),
    'table': (2.35, -2.4, 1.2, -50), 'high': (3.5, -5.95, 1.45, -18), 'lectern': (-1.8, -2.05, 1.6, -8), 'doors': (.6, -5.9, 1.65, -6),
    'back': (.4, 4.3, 1.6, 180), 'left': (2.6, 0, 1.6, -90),
}


def build(parts='shell,furniture,hangings,things'):
    import importlib
    m3.start()
    for p in parts.split(','):
        importlib.import_module(p).build()


if __name__ == '__main__':
    import bpy
    seats, spp, ev = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 24, float(sys.argv[3]) if len(sys.argv) > 3 else 1.5
    build(*sys.argv[4:5])
    print(m3.tris())
    first = True
    for s in seats.split(','):
        x, y, z, t = SEATS[s]
        a = math.radians(t)
        if first:
            m3.look(f'/home/user/castle/out/room_{s}.jpg', (x, y, z), (x + math.sin(a), y + math.cos(a), z - .02), 85, samples=spp, exposure=ev, fill=.15)
        else:
            c = bpy.context.scene.camera
            c.location, c.rotation_euler = (x, y, z), (math.radians(89), 0, -a)
            bpy.context.scene.render.filepath = f'/home/user/castle/out/room_{s}.jpg'
            bpy.ops.render.render(write_still=True)
        first = False
