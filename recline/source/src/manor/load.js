// Fetches the manor and sorts it into as few pieces as can be drawn well.
import * as THREE from 'three';
import { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';

const ATTR = {
  pos: ['position', Float32Array, 3, false], nor: ['normal', Int8Array, 4, true], uv: ['uv', Float32Array, 2, false], tint: ['tint', Uint8Array, 4, true], mat: ['mat', Uint8Array, 4, true],
  lm: ['lm', Uint16Array, 2, true], l0: ['l0', Uint8Array, 4, true], l1: ['l1', Uint8Array, 4, true], l2: ['l2', Uint8Array, 4, true], dir: ['dir', Uint8Array, 4, true], glow: ['glow', Float32Array, 2, false],
};

export async function fetchManor(renderer, base) {
  const get = async (n, as = 'arrayBuffer') => { const r = await fetch(base + n); if (!r.ok) throw new Error(`${n}: ${r.status}`); return r[as](); };
  const image = async (n) => {
    const b = await createImageBitmap(await get(n, 'blob'), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' });
    const t = new THREE.Texture(b);
    t.flipY = false; t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; t.needsUpdate = true;
    return t;
  };
  const meta = await get('scene.json', 'json');
  meta.box ??= { lo: [-4.75, 0, -5.65], hi: [4.75, 5, 5.45], glass: 4.7 };
  const n = meta.layers;
  const ktx = new KTX2Loader().detectSupport(renderer);
  const stack = async (k) => {
    const all = await Promise.all(Array.from({ length: n }, (_, i) => ktx.loadAsync(`${base}tex/${k}_${String(i).padStart(2, '0')}.ktx2`)));
    const mips = all[0].mipmaps.map((m, l) => {
      const size = m.data.byteLength;
      const data = new Uint8Array(size * n);
      all.forEach((t, i) => { const d = t.mipmaps[l].data; data.set(new Uint8Array(d.buffer, d.byteOffset, size), i * size); });
      return { data, width: m.width, height: m.height };
    });
    const t = new THREE.CompressedArrayTexture(mips, all[0].image.width, all[0].image.height, n, all[0].format, all[0].type);
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = 4; t.needsUpdate = true;
    all.forEach((x) => x.dispose());
    return t;
  };
  const unzip = async (f) => new Response(new Blob([await get(f)]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  const people = meta.probes && Promise.all([get('knights.json', 'json'), unzip('knights.pack')]);
  const [geo, lf, lc, ls, dc, ds, col, nrm] = await Promise.all([
    unzip('geo.pack'), image('lm_fire.webp'), image('lm_candle.webp'), image('lm_sky.webp'), image('ld_candle.webp'), image('ld_sky.webp'), stack('a'), stack('n'),
  ]);
  ktx.dispose();
  return { meta, light: { lf, lc, ls, dc, ds }, col, nrm, parts: sort(meta, geo), people: await people };
}

/** Splits off what needs a shader of its own (floor, mirror, things that glow) so that everything else stays plain. */
function sort(meta, geo) {
  const parts = [];
  const apart = {}; // name -> triangles taken out of the chunks, with where they came from
  for (const ch of meta.chunks) {
    const a = {};
    for (const [k, at] of Object.entries(ch.attrs)) { const [, Type, size] = ATTR[k]; a[k] = new Type(geo, at, ch.verts * size); }
    let index = new Uint32Array(geo, ch.index, ch.count);
    if (ch.kind !== 'glass') {
      const keep = [];
      const out = {};
      for (let i = 0; i < index.length; i += 3) {
        const v = index[i];
        const code = a.mat[v * 4 + 3];
        const as = code === 4 ? 'floor' : code === 6 || (code === 5 && Math.abs(a.nor[v * 4 + 1]) < 40) ? 'mirror' : (code >= 1 && code <= 3) || code === 7 ? 'special' : null;
        (as ? (out[as] ??= []) : keep).push(index[i], index[i + 1], index[i + 2]);
      }
      for (const [as, list] of Object.entries(out)) (apart[`${ch.kind} ${as}`] ??= []).push({ a, list });
      if (keep.length < index.length) index = Uint32Array.from(keep);
    }
    if (index.length) parts.push({ kind: ch.kind, as: null, group: ch.group, geometry: shape(a, index) });
  }
  for (const [name, from] of Object.entries(apart)) {
    const [kind, as] = name.split(' ');
    const { a, index } = gather(from);
    if (as === 'special') a.glow = glow(meta, a);
    parts.push({ kind, as, group: as, geometry: shape(a, index) });
  }
  return parts;
}

function gather(from) {
  const seen = from.map(({ list }) => { const m = new Map(); for (const v of list) if (!m.has(v)) m.set(v, m.size); return m; });
  const verts = seen.reduce((s, m) => s + m.size, 0);
  const a = {};
  for (const k of Object.keys(from[0].a)) {
    const [, Type, size] = ATTR[k];
    a[k] = new Type(verts * size);
    let base = 0;
    from.forEach(({ a: src }, i) => { for (const [v, to] of seen[i]) for (let c = 0; c < size; c++) a[k][(base + to) * size + c] = src[k][v * size + c]; base += seen[i].size; });
  }
  const index = new Uint32Array(from.reduce((s, f) => s + f.list.length, 0));
  let base = 0;
  let n = 0;
  from.forEach(({ list }, i) => { for (const v of list) index[n++] = base + seen[i].get(v); base += seen[i].size; });
  return { a, index };
}

/** How much each corner glows: wax by its distance under the flame, shades by their own strength, logs by how near the middle of the fire. */
function glow(meta, { pos, mat, tint }) {
  const n = pos.length / 3;
  const out = new Float32Array(n * 2);
  const f = meta.fire;
  for (let i = 0; i < n; i++) {
    const [x, y, z] = [pos[i * 3], pos[i * 3 + 1], pos[i * 3 + 2]];
    const code = mat[i * 4 + 3];
    if (code === 1) {
      let best = 0;
      for (const { p, s } of meta.flames) {
        const side = Math.hypot(x - p[0], z - p[2]);
        const down = Math.max(0, p[1] - y);
        if (side < 0.09 && down < 0.4) best = Math.max(best, Math.exp(-down / (0.028 * s)) + 0.12 * Math.exp(-down / 0.12));
      }
      out[i * 2] = best;
    } else if (code === 2) out[i * 2] = meta.emit?.[tint[i * 4 + 3]] ?? 1;
    else if (code === 3) out[i * 2] = Math.max(0, 1 - Math.hypot((x - f.p[0]) / f.w, (z - f.p[2]) / f.w) * 1.7) - Math.max(0, y - f.p[1]) / f.h * 1.2;
  }
  return out;
}

function shape(a, index) {
  const g = new THREE.BufferGeometry();
  for (const [k, data] of Object.entries(a)) { const [name, , size, norm] = ATTR[k]; g.setAttribute(name, new THREE.BufferAttribute(data, size, norm)); }
  g.setIndex(new THREE.BufferAttribute(index, 1));
  // Only the corners this piece uses count towards its size, since pieces may share corners.
  const box = new THREE.Box3();
  const p = new THREE.Vector3();
  for (const v of index) box.expandByPoint(p.fromArray(a.pos, v * 3));
  g.boundingBox = box;
  g.boundingSphere = box.getBoundingSphere(new THREE.Sphere());
  return g;
}
