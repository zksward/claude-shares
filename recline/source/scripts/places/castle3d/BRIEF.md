# The live castle chamber: brief for everyone working on it

The great chamber of a medieval castle (about 1450) at night, for reading in, worn on a **Meta Quest 3** (a phone-class graphics chip).
The aim: **majestic but warm and cozy, as realistic as possible, enchanting and never scary.** Pale stone gone golden in firelight, a vaulted ceiling, a great
hooded hearth, tapestries, banners, furs, carved oak, black iron, beeswax candles. Palette: warm stone, smoke-dark oak, deep madder red, woad blue, forest green, old gold.
Two knights in full plate armor walk through now and then. The site is public: **no names, words, crests or likenesses from any film, game or book series**; heraldry is invented or generic
(lions, stags, fleurs, chevrons), any text is illegible or real old Latin. The standard to meet is the finished 3D manor in `../manor3d` (pictures: `/mnt/project-files/vr-ereader/manor-3d/live-v1.jpg` and `live-v2-night.jpg`; look at them first).

## The room (metres; Blender axes: +Y to the fireplace, +X to the windows, Z up)
Inner walls x = ±5.2, y = +6.2 (hearth) and -6.6 (great doors). Stone rib vault in three bays along Y: springing z 3.4, apex z 6.2; wall shafts at y 6.2, 1.93, -2.33, -6.6 on both long walls (each sticks out .22, .44 wide).
| Zone | Where |
| --- | --- |
| Great hearth (shell) | centre (0, 6.2), opening 2.2 wide x 1.55 high, stone jambs out to x ±1.55, hood above tapering to the vault, front edge of the mantel y 5.45, mantel top z 1.95, hearthstone to y 4.75 |
| Windows (shell) | right wall, three deep pointed embrasures centred y 4.07, -.2, -4.47: 2.0 wide, sill (a stone window seat) z .55, going .95 deep to the glass at x 6.15, top of arch z 3.9 |
| **Archway A** (shell) | front wall, x -3.7, 1.5 wide, pointed, top z 2.75: a torchlit passage beyond |
| **Archway B** (shell) | back wall, x -3.7, same: a passage beyond |
| Great doors (shell) | back wall, centre x .9, 2.6 wide, pointed top z 3.5, closed |
| **THE KNIGHTS' WAY: keep completely clear, floor to z 2.4** | x -4.45..-2.75 for all y; and the strip y 3.45..4.7 from x -2.75 to x 1.3 (they come to warm their hands). Rugs under 1 cm thick may lie there |
| Fireside | reading group round a rug centred (.45, 1.9): high-backed carved settle along Y at (-1.55, 1.75) facing +X, two great carved armchairs at (2.35, 2.75) and (2.45, 1.25) facing -X and a little to the fire, low oak chest as a table at (.5, 1.75), floor furs before the hearth at (.9, 3.2)-ish (flat, under 4 cm; not in the strip y>3.45) |
| Long table | trestle table 3.2 x .95 along Y centred (1.5, -2.4), top z .76; bench on its right (+X) side, two stools and a bench on its left |
| High seat | a low dais (shell: x 2.3..4.7, y -6.6..-5.2, z .18) against the back wall right of the great doors, with a canopied high-backed chair at (3.5, -6.05) facing +Y, side table |
| Scholar's corner | left wall between shafts, y -1.9..1.5, out to x -4.55 only: a chained-book press (oak shelves 2.1 high, .5 deep) and on the window side of the way, a standing lectern with a great illuminated book at (-1.9, -1.4) |
| Arms | left wall, y -6.2..-2.7: rack of polearms and swords, painted shields, out to x -4.7 |
| Tapestries | left wall, y 2.3..5.8, z .9..3.3 (the big one); back wall over the dais as a cloth of estate, x 2.5..4.5, z .9..3.6; front wall right of the hearth, x 2.0..4.9, z .9..3.3 |
| Banners | hang from iron brackets on the shafts at y 1.93 and -2.33 both sides, z 2.5..4.3, at most .5 from the wall |
| Light | two iron ring chandeliers, 12 candles each, at (.45, 1.9) and (1.2, -2.4), rings at z 3.0 (chains up to the vault z 6.1); wall torches in iron cressets at (-5.2, 1.93), (-5.2, -2.33), (±2.05, 6.2), (-.9, -6.6), (2.05, -6.6), all z 2.05; standing iron candelabra by the settle (-1.5, .55) and by the dais (2.35, -5.0) |

Readers sit at eye height at: settle, armchair (2.35, 2.75), on the furs (.9, 3.0, z .8), middle window seat (5.4, -.2), long table's right bench (2.35, -2.4), the high seat, the lectern (standing, z 1.6), and by the great doors.

## How to build
Write `<part>.py` in this folder with `import place` first and `def build():` that puts your pieces in their final places, plus an `if __name__ == '__main__':` that makes the pictures you judge by.
Read `../manor3d/m3.py` and `../kit.py` first, then borrow freely from the manor's helpers (`curios_geo.Geo`, `seating_kit`, `bar_kit`, `art_draw`; importing works after `import place`). Some of those import the manor's `palette` names: if one is missing, define what you need in your own file instead.
**Only m3.tile / m3.image / m3.solid / m3.scan materials** (no shader nodes: the headset can't use them). Shared ones are in `palette.py`; don't change those, add your own in your file.
Lights only through m3.candle / m3.wax (candles) and `m3.torch(p, power=30, size=1)` (p = where the torch flame begins). Real modeling carries the realism: bevels on every edge that can catch light, thickness, joints, wear, small irregularities.
Name objects with a prefix for your part (`furniture_settle`). Big flat or gently curved surfaces that light falls across get painted light; small, dense or curly things get light per corner: set `o['lm'] = 'vert'` on those, and leave the rest alone.
Keep big flat pieces as single clean quads. No coplanar overlapping faces, no open backs a seated reader could see, no faces nobody can see if easily avoided.
Triangle budgets are hard limits (`m3.tris()`). Different texture pictures are precious: at most 46 in the whole room, 1024 px each (they are resized to square 1024), so reuse tiles, and let several small pictures share one sheet through UVs.
Art you draw or fetch goes in `/home/user/castle/art/<part>/`. Museum works: public domain only, from upload.wikimedia.org (the search API rate-limits hard: few, slow requests, and stop if refused), and record title, maker and source in `/home/user/castle/art/<part>/credits.json`.
CPU is shared by five of us (4 cores): pictures at most 960 px and 32 samples, one render at a time. Poly Haven assets: `/home/user/envwork/assets/{models,tex}`; more can be fetched with `../fetch.py`'s helpers (CC0 only).
Python: `/home/user/env/v/bin/python`. Scratch pictures: `/home/user/castle/out/<part>/`. Don't touch anyone else's files, don't publish or push anything, and don't message anyone.

## What good looks like
Judge your own pictures hard, at the distance a reader would sit from it (1 to 4 m), and fix the worst thing, at least three rounds.
Would someone take it for a photograph of a real, loved, lived-in castle? Nothing toy-like, no plastic, no perfect repeats, nothing floating or cutting through.
Finish with a short report: files, triangle count, new textures, picture paths, what is still weak.
