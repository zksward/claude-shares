# The live dark manor: brief for everyone working on it

A drawing room in a great English house at night, for reading in, worn on a **Meta Quest 3** (a phone-class graphics chip).
Kara, who it is for, wants: **Victorian, cozy, dark, rich, as realistic as possible, enchanting and never scary.** Firelight, velvet, dark carved
wood, gilt, damask, many paintings. Palette: near-black walnut and ebony, deep bottle green, plum, burgundy, navy, old gold, warm candle orange.
Her reference pictures (look at them, take the feeling and the craft, copy nothing outright): `/mnt/user-data/uploads/`
`3d72a680-image.png` green gothic lounge · `678645b2-image.png` navy velvet wingbacks, tufted chaise, crystal chandelier, longcase clock, damask ·
`aeaf85a9-image.png` burgundy tufted tub chairs, carved mantel and portrait, coffered ceiling, sconces · `eabdc233-image.png` gothic hall, scroll sofa ·
`f1b3f23b-image.png` THE BAR: blue and gold, gothic tracery panels, canopy, winged column, foot rail · `a9f893f5-image.png` carved bar cart ·
`294bd99e-image.png` tapestry over a console, fringed lamps, tattered armchair · `c24ad7c0-image.png` salon hang on navy damask.
The site is public: **no names, words, crests or likenesses from any film or book series**, and no copies of those pictures.

## The room (metres; Blender axes: +Y to the fireplace, +X to the tall windows, Z up)
Walls at x = -4.7 and +4.7, y = +5.6 (fireplace) and -5.4 (doors, x -1..1). Ceiling 5.0. Wainscot to z 1.18 on the walls.
Right wall: three windows centred y -2.9, 0.35, 3.6 (half width .98, z .62 to 4.35, velvet drapes either side). Front wall: windows at x ±3.05 (half width .70).
Fireplace centre (0, 5.6), black marble, mantel shelf top z 1.745, x ±1.4, front edge y 5.15.
| Zone | Where |
| --- | --- |
| Fireside (keep this arrangement, she loves it) | sofa (-2.05, 3.05) facing +X · two chairs (1.95, 3.45) and (2.0, 2.05) facing the sofa and a little to the fire · low table (0, 2.85) · rug 5.1 x 3.5 at (0, 2.55) |
| **Bar** | back left corner, along the left wall: back bar against x -4.7 (depth .45), y -5.2 to -1.7; standing room; counter x -3.45..-2.85, front face to the room (+X), its end near y -1.7 curving back to the wall; canopy above; stools at x -2.4, y -4.3, -3.45, -2.6 |
| Tall bookcase | left wall, y -1.45 to 0.75, 3.4 high, depth .38 |
| Salon hang | left wall, y 0.95 to 5.4, z 1.35 to 4.3; console under it at (-4.35, 2.9) |
| Tapestry corner | back wall right of the doors: tapestry x 1.55..4.45, z 1.45..4.1; console below it at (3.0, -5.1) with two fringed lamps; worn armchair at (3.75, -3.95) facing the room |
| Window nook | tufted chaise at (3.35, .35) along Y, by the middle window; small round table at (2.45, .95) |
| Middle | round pedestal table with flowers at (1.75, -2.1); second rug under it; keep x -0.9..0.9 clear from the doors to the fireside |
| Chandelier | hangs at (0, .95), lowest point z 2.75 |

## How to build
Write `<part>.py` in this folder with `def build():` that puts your pieces in their final places, plus a `if __name__ == '__main__':` that makes the pictures you judge by.
`import m3, kit` and read both files first. **Only m3.tile / m3.image / m3.solid / m3.scan materials** (no shader nodes: the headset can't use them).
Lights only through m3.candle / m3.wax / m3.lamp. Real modeling carries the realism: bevels on every edge that can catch light, thickness, seams, small irregularities.
Name objects after what they are, with a prefix for your part (`bar_counter`). Big flat or gently curved surfaces that light falls across get painted light;
small, dense or curly things get light per corner: set `o['lm'] = 'vert'` on those (carvings, legs, beads, handles, fringe), and leave the rest alone.
Keep big flat pieces as single clean quads; do not subdivide what is flat. No coplanar overlapping faces, no open backs a seated reader could see, no faces nobody can see if easily avoided.
Triangle budgets are hard limits (check with `m3.tris()`). Different texture pictures are precious: **at most 48 in the whole room**, 1024 px each, so reuse tiles; several small pictures share one sheet through UVs.
Tiles to share under these exact names (import `palette.py`): see that file. Add new shared ones only there, and never change one that exists.
CPU is shared by six of us (4 cores): pictures at most 960 px and 40 samples, one render at a time, no renders just to admire. Poly Haven assets: `/home/user/envwork/assets/{models,tex}`; more can be fetched with `../fetch.py`'s helpers (CC0 only).
Python: `/home/user/env/v/bin/python`. Scratch pictures: `/home/user/manor/out/<part>/`. Don't touch anyone else's files, don't publish or push anything, and don't message anyone.

## What good looks like
Judge your own pictures hard, next to the references, at the distance a reader would sit from it (1 to 4 m), and fix the worst thing, at least three rounds.
Would someone take it for a photograph of a real, loved, old house? Nothing toy-like, no plastic, no perfect repeats, no floating or cutting through.
Finish with a short report: files, triangle count, new textures, picture paths, what is still weak.
