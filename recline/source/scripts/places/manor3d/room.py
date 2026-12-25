"""The whole manor. `python room.py seat[,seat] [samples] [exposure] [part,part]` looks at it from the seats."""
import sys

import m3
import shell

SEATS = {  # name: eye (x, y, z), degrees to the right of the fire
    'carpet': (0, 0, 1.25, 0), 'sofa': (-1.95, 3.0, 1.12, 42), 'chair': (1.85, 3.4, 1.15, -42), 'hearth': (.95, 4.35, .8, -24),
    'bar': (-2.4, -3.45, 1.35, -90), 'chaise': (3.3, .1, 1.1, -40), 'corner': (3.7, -3.9, 1.15, -20), 'doors': (0, -4.6, 1.6, 0), 'back': (0, 4.2, 1.6, 180), 'windows': (-3.2, 2.2, 1.5, 100), 'salon': (1.6, 2.6, 1.6, -90),
}


def build(parts='shell,art,seating,curios,bar'):
    import importlib
    m3.start()
    for p in parts.split(','):
        importlib.import_module(p).build()


if __name__ == '__main__':
    import math
    import bpy
    seats, spp, ev = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 24, float(sys.argv[3]) if len(sys.argv) > 3 else 1.5
    build(*sys.argv[4:5])
    print(m3.tris())
    first = True
    for s in seats.split(','):
        x, y, z, t = SEATS[s]
        a = math.radians(t)
        m3.look(f'/home/user/manor/out/room_{s}.jpg', (x, y, z), (x + math.sin(a), y + math.cos(a), z - .02), 85, samples=spp, exposure=ev, fill=.15) if first else None
        if not first:
            c = bpy.context.scene.camera
            c.location, c.rotation_euler = (x, y, z), (math.radians(89), 0, -a)
            bpy.context.scene.render.filepath = f'/home/user/manor/out/room_{s}.jpg'
            bpy.ops.render.render(write_still=True)
        first = False
