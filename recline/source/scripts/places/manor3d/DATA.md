# What the headset downloads: `public/places/dark-manor-live/`

Three.js axes in every file: x right, y up, -z forward (Blender's +Y). Written by `pack.py`, read by `src/manor/`.

- `scene.json`
  - `layers` number of texture layers; `top` `{fire, candle, sky}` brightest value of each painted light
  - `chunks[]` `{kind, group, count, verts, index, attrs}`: byte offsets into the unzipped `geo.pack`; index is u32
    - `kind` `map` (light from pictures) · `vert` (light per corner) · `glass` (as `vert`; crystal, decanters: draw last of the room, additive sparkle)
    - every kind: `pos` f32x3, `nor` i8x4n, `uv` f32x2, `tint` u8x4n (rgb squared x2, a = roughness shift x2-1), `mat` u8x4n (layer x255, metal, sheen, code x255)
    - `map`: `lm` u16x2n. `vert`/`glass`: `l0` fire, `l1` candle, `l2` sky, all u8x4n: rgb cube-root coded colour (value = c^3 x top), fire's a = ambient occlusion, sky's a = sun;
      `dir` u8x4n: sqrt of the first two direction shares for candle (rg) and sky (ba); the third is 1 - the others
    - `code`: 0 nothing · 1 wax (glows near its flame) · 2 lit from within (lampshades, stained glass by lamplight: emits albedo x mat... see `emit`) · 3 embers and charred logs · 4 floor (mirrors the room) · 5 other flat polished tops · 6 the one upright mirror (one flat plane facing along x or z)
  - `emit[]` strengths for code 2, by layer-independent id: tint.a is the index when code = 2
  - `lights[]` `{p, w, group}` · `flames[]` `{p, s}` candle flames to draw · `fire` `{p, w, h}` the hearth: middle of the ember bed, width, height
  - `panes[]` polygons of window glass (4 corners each) · `sun` direction towards the sun
- `geo.pack` gzip of all the above arrays
- `lm_fire.webp`, `lm_candle.webp`, `lm_sky.webp` 2048² painted light, colour cube-root coded · `ld_candle.webp`, `ld_sky.webp` 1024² lossless:
  r, g = sqrt of the first two direction shares; b = ambient occlusion (`ld_candle`) and direct sunlight, cube-root coded x top 4 (`ld_sky`)
- `tex/a_NN.ktx2` colour (sRGB coded, sampled raw and decoded in the shader, as in midnight), `tex/n_NN.ktx2` normal x, y, roughness, metal

The three tilted directions and their frame are exactly those of `src/midnight/glsl.js` (B0, B1, B2) and `../midnight/bake.py`.
The light baked is irradiance/pi with no colour of the receiving surface in it (Cycles diffuse, direct + indirect, no colour).
Fire needs no direction picture: it comes from the hearth, so its direction is known.
