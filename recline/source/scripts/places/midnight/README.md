# Midnight library

Turns the room modeled in `../castle_library.py` into something a headset can draw live. Run in order:

| Step | What it does |
| --- | --- |
| `extract.py` | Builds the room in Blender, thins it out, and saves the shapes, lamps, windows and shelf books |
| `charts.py` | Lays every surface out flat, so that light can be painted on it |
| `albedo.py`, `textures.py` | Materials: 14 layers of color, and of relief and shine |
| `bake.py 48` | Works out the light alone, from the lamps and from the sky, in three directions each |
| `pack.py` | Cleans up the light and writes the files in `places/midnight-library` |
| `ktx.mjs` | Compresses the materials (needs `ktx2-encoder` and `sharp`) |

The scripts expect to live in `/home/user/lab/library`, with the Poly Haven scans in `/home/user/lab/assets`; change the paths at their tops.
