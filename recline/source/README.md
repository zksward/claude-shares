# Recline

An EPUB reader for VR headsets that runs in the browser (WebXR). Built for Quest 3. "Recline" is a working name.

## Run it

    npm install
    npm run dev        # http://localhost:5173
    npm run build      # static site in dist/, works from any folder on any HTTPS host

WebXR only works on HTTPS or localhost. To try a local copy on a Quest over USB (developer mode on):

    adb reverse tcp:5173 tcp:5173      # then open http://localhost:5173 in Quest Browser

## Where things are

| File | What it does |
| --- | --- |
| `src/epub.js` | Reads EPUB 2/3: spine, contents, covers, and chapters as text blocks |
| `src/layout.js` | Fonts, page colors, line breaking and pagination |
| `src/book-view.js` | Reading position, page turns, preloading |
| `src/styles.js` | Rendering styles: Page, Book, Screen |
| `src/places.js` | The gallery of environments |
| `src/photo-place.js` | Path-traced rooms: layers of light, depth, rain and lightning, blended live |
| `src/midnight.js`, `src/midnight/` | The Midnight library: a real 3D room with its light worked out ahead of time, flying books and fireflies |
| `src/moods.js` | Moods: how each one lights a place, its weather and its sounds |
| `src/ambience.js` | Synthesised rain, wind, thunder, crickets, birds, owl, clock and a live fire, and the recorded piano |
| `src/photo-place.js`, `src/woods.js` | Rendered rooms and photographed woods, with their seats |
| `src/reader.js` | Scene, menus, controllers, hands, mouse, VR sessions |
| `src/store.js` | Library and settings, saved in this browser |

New styles and environments are one entry each in `styles.js` and `places.js`; the menus pick them up. After adding a
place, run `npx vite --port 5199` and `npm run thumbs` to make its gallery picture.

`npx vite --port 5199` then `npm test` drives the app in an emulated Quest 3.

The sample, Moby-Dick, is public domain; `npm run sample` rebuilds it. Fonts are under the SIL Open Font License.
The piano piece is written for this app by `scripts/sounds/piano.py` and played on samples of the Salamander Grand Piano
by Alexander Holm (CC BY 3.0). The woods are CC0 photographs from Poly Haven, prepared by `scripts/places/woods.py`.

## Path-traced rooms

`scripts/places` builds a room in Blender (`pip install bpy pillow`), renders it from every seat, and packs it for
the web. Furniture and materials are CC0 scans from Poly Haven, read from the folder named by `PLACE_ASSETS`.

    python scripts/places/render.py storm_window out --seats all --layers warm,sky,sun,mask --width 6144 --samples 24
    python scripts/places/encode.py storm_window out public/places/storm-window

The rendered layers are not in the published source: copy the site's `places`, `views` and `sounds` folders into `public/` to run it locally.

## The asteroid ride

A camp on a small asteroid that flies past twenty worlds in 32 minutes, with ships and saucers calling in between. `src/asteroid.js` holds the
seats and the six skies, `src/space/flight.js` the timetable (what passes, when, how near), `src/space/worlds.js` and `fleet.js` draw what passes.
`scripts/places/asteroid3d` makes the rock and the camp with the dark manor's tools (`python run.py extract|textures|bake|pack`), and the worlds and
ships (`worlds_*.py`, `fleet*.py`). `node test/asteroid.mjs seats` and `... flight` check it.

Thanks to: the [HYG star database](https://github.com/astronexus/HYG-Database) by David Nash (CC BY-SA 4.0), from which the stars are drawn, so
`stars.bin` is shared under the same license; NASA, JPL, USGS and JAXA (Kaguya) for the maps of the planets and moons; NASA 3D Resources for the spacecraft; the
[three-globe](https://github.com/vasturiano/three-globe) examples (MIT) for pictures of the Earth. The nebulae, clouds, giant planets' weather and all other ships are our own.

## The castle chamber and its knights

`scripts/places/castle3d` builds the chamber with the dark manor's tools (`python run.py extract|textures|bake|pack`). Its hangings,
rugs and pages are drawn for this project. The knights' walk follows recordings from mocap.cs.cmu.edu, a database created with
funding from NSF EIA-0196217.
