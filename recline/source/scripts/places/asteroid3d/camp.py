"""The camp on the asteroid: everything someone who reads and watches stars has carried here. Parts: camp_fire (fireside, lantern line),
camp_dome (observatory), camp_rocket, camp_spots (prow, stern, crystal hollow); shared makers in camp_kit, pictures from camp_art.
python camp.py count | python camp_views.py camp <view+view> [samples]"""
import place  # noqa: F401
import m3
import camp_dome
import camp_fire
import camp_rocket
import camp_spots

PARTS = dict(fire=camp_fire, dome=camp_dome, rocket=camp_rocket, spots=camp_spots)


def build(only=None):
    for k, part in PARTS.items():
        if only is None or k in only: part.build()


if __name__ == '__main__':
    import collections
    import bpy
    total = 0
    for k in PARTS:
        m3.start(); build((k,)); n = m3.tris()[0]; total += n; c = collections.Counter(); dg = bpy.context.evaluated_depsgraph_get()
        for o in bpy.data.objects:
            assert o.type not in ('MESH', 'CURVE') or o.name.startswith('camp_'), o.name
            if o.type in ('MESH', 'CURVE'): e = o.evaluated_get(dg); m = e.to_mesh(); c[o.name.split('.')[0]] += sum(len(p.vertices) - 2 for p in m.polygons); e.to_mesh_clear()
        print(k, n, 'lights', len(m3.LIGHTS), [round(l['w']) for l in m3.LIGHTS], dict(c.most_common(45)))
    m3.start(); build(); files = {m[q] for m in m3.MATS.values() for q in ('a', 'n', 'r', 'arm') if m[q]}; print('ALL', total, 'lights', len(m3.LIGHTS), 'materials', len(m3.MATS), 'pictures', len(files)); print('\n'.join(sorted(files)))
