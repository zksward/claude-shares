// The castle library as a real room: baked light on real geometry, with things that move in it.
// Axes: y up, the reader faces -z.
import * as THREE from 'three';
import { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
import { COMMON, FRAG, SURFACE, PROBE } from './glsl.js';
import { floatingBooks } from './floating-books.js';
import { fireflies, flames, dust, moonbeams, sky, panes } from './magic.js';

const LAYERS = 14;

export async function loadLibrary(renderer, base, progress = () => {}) {
  const get = async (n, as = 'arrayBuffer') => { const r = await fetch(base + n); if (!r.ok) throw new Error(`${n}: ${r.status}`); return r[as](); };
  const image = async (n, mips) => {
    const b = await createImageBitmap(await get(n, 'blob'), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' });
    const t = new THREE.Texture(b); t.flipY = false; t.generateMipmaps = mips; t.minFilter = mips ? THREE.LinearMipmapLinearFilter : THREE.LinearFilter; t.needsUpdate = true; return t;
  };
  let done = 0; const step = (p) => p.then((v) => { progress(++done / (LAYERS * 2 + 9)); return v; });
  const meta = await step(get('scene.json', 'json'));
  const ktx = new KTX2Loader().detectSupport(renderer);
  const stack = async (k) => {
    const all = await Promise.all(Array.from({ length: LAYERS }, (_, i) => step(ktx.loadAsync(`${base}tex/${k}_${String(i).padStart(2, '0')}.ktx2`))));
    const mips = all[0].mipmaps.map((m, l) => { const n = m.data.byteLength, data = new Uint8Array(n * LAYERS); all.forEach((t, i) => data.set(new Uint8Array(t.mipmaps[l].data.buffer, t.mipmaps[l].data.byteOffset, n), i * n)); return { data, width: m.width, height: m.height }; });
    const t = new THREE.CompressedArrayTexture(mips, all[0].image.width, all[0].image.height, LAYERS, all[0].format, all[0].type);
    t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = 4; t.needsUpdate = true; all.forEach((x) => x.dispose()); return t;
  };
  const unzip = async (n) => new Response(new Blob([await get(n)]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  const [geo, probes, lw, dw, ls, ds, bw, bs, col, nrm] = await Promise.all([step(unzip('geo.pack')), step(get('probes.bin')),
    step(image('lm_warm.webp')), step(image('ld_warm.webp')), step(image('lm_sky.webp')), step(image('ld_sky.webp')), step(image('books_warm.png')), step(image('books_sky.png')), stack('a'), stack('n')]);
  ktx.dispose();
  const vol = (k) => { const n = probes.byteLength / 2; const t = new THREE.Data3DTexture(new Uint8Array(probes, k * n, n), 10, 23, 54); t.minFilter = t.magFilter = THREE.LinearFilter; t.unpackAlignment = 1; t.needsUpdate = true; return t; };
  const flick = new THREE.DataTexture(new Uint8Array(8 * 2 * 4).fill(200), 8, 2); flick.magFilter = flick.minFilter = THREE.LinearFilter; flick.needsUpdate = true;
  const env = new THREE.WebGLCubeRenderTarget(256, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
  const uniforms = {
    uTime: { value: 0 }, uRoom: { value: new THREE.Matrix4() }, uUnroom: { value: new THREE.Matrix4() }, uFade: { value: 0 }, uExposure: { value: 1 }, uLinear: { value: 0 }, uHaze: { value: .010 }, uHazeColor: { value: new THREE.Color(.004, .003, .0025) }, uWarm: { value: new THREE.Color() }, uSky: { value: new THREE.Color() },
    uFly: { value: Array.from({ length: 6 }, () => new THREE.Vector4(0, -50, 0, 0)) }, uFlick: { value: flick }, uCol: { value: col }, uNrm: { value: nrm }, uEnv: { value: env.texture }, uEnvAt: { value: new THREE.Vector3() }, uEnvOn: { value: 1 },
    uLw: { value: lw }, uDw: { value: dw }, uLs: { value: ls }, uDs: { value: ds }, uBw: { value: bw }, uBs: { value: bs }, uProbe0: { value: vol(0) }, uProbe1: { value: vol(1) },
  };
  const group = new THREE.Group();
  const room = (kind) => new THREE.ShaderMaterial({
    glslVersion: THREE.GLSL3, uniforms, defines: { [kind.toUpperCase()]: 1 },
    vertexShader: COMMON + /* glsl */`
      in vec4 tint, mat; out vec3 vP, vN; out vec2 vUv; out vec4 vTint; flat out vec2 vMat;
      #ifdef MAP
      in vec2 lm; out vec2 vLm;
      #else
      in vec4 l0, l1; out vec3 vL0, vL1;
      #endif
      void main(){ vP = position; vN = normal; vUv = uv; vTint = tint; vMat = vec2(mat.x * 255., mat.y);
      #ifdef MAP
      vLm = lm;
      #else
      vL0 = l0.rgb; vL1 = l1.rgb;
      #endif
      gl_Position = projectionMatrix * viewMatrix * uRoom * vec4(position, 1.); }`,
    fragmentShader: FRAG + SURFACE + /* glsl */`
      in vec3 vP, vN; in vec2 vUv; in vec4 vTint; flat in vec2 vMat; out vec4 frag;
      #ifdef MAP
      in vec2 vLm; uniform sampler2D uLw, uDw, uLs, uDs;
      #else
      in vec3 vL0, vL1;
      #endif
      void main(){
        float layer = floor(vMat.x + .5);
        vec3 albedo = pow(texture(uCol, vec3(vUv, layer)).rgb, vec3(2.2)) * vTint.rgb * 2.; vec4 q = texture(uNrm, vec3(vUv, layer));
        float rough = clamp(q.b + vTint.a * 2. - 1., .16, 1.), metal = max(q.a, vMat.y);
        vec3 toEye = eyeAt() - vP; float dist = length(toEye); vec3 V = toEye / dist;
        vec3 G = normalize(vN), N = bump(G, vP, vUv, (q.rg * 2. - 1.) * 1.25);
        float fl = flicker(vP), gloss; vec3 warm, moon, spec;
      #ifdef MAP
        vec3 g = vec3(G.x, -G.z, G.y), n = vec3(N.x, -N.z, N.y), v = vec3(V.x, -V.z, V.y); vec3 a = abs(g);
        vec3 T = normalize(cross(a.z > max(a.x, a.y) ? vec3(0., 1., 0.) : vec3(0., 0., 1.), g)), B = cross(g, T); mat3 F = mat3(T, B, g);
        vec3 ts = n * F, vs = v * F, r, L; float k;
        warm = cube(texture(uLw, vLm).rgb, TOP.x) * uWarm * fl; r = texture(uDw, vLm).rgb; r *= r; lean(ts, r, k, L); spec = warm * glint(ts, L, vs, rough); warm *= k;
        moon = cube(texture(uLs, vLm).rgb, TOP.y) * uSky; r = texture(uDs, vLm).rgb; r *= r; lean(ts, r, k, L); spec += moon * glint(ts, L, vs, rough); moon *= k;
      #else
        float k = .75 + .5 * max(0., dot(N, G)); warm = cube(vL0, TOP.x) * uWarm * fl * k * .8; moon = cube(vL1, TOP.y) * uSky * k * .8; spec = vec3(0.);
      #endif
        vec3 light = warm + moon; float lum = dot(light, vec3(.3, .5, .2));
        vec3 f0 = mix(vec3(.04), albedo, metal); vec3 env = mirror(vP, reflect(-V, N), rough);
        vec3 c = albedo * (1. - metal) * (light + flies(vP, N)) + spec * mix(vec3(1.), albedo * 6., metal);
        c += env * fresnel(f0, rough, max(dot(N, V), 0.)) * (metal > .5 ? 1. : smoothstep(0., .035, lum) * .9 + .1) * uEnvOn;
        frag = finish(c, dist, 1.);
      }`,
  });
  const mats = { map: room('map'), vert: room('vert') };
  const attr = { pos: ['position', Float32Array, 3, false], nor: ['normal', Int8Array, 4, true], uv: ['uv', Float32Array, 2, false], tint: ['tint', Uint8Array, 4, true], mat: ['mat', Uint8Array, 4, true], lm: ['lm', Uint16Array, 2, true], l0: ['l0', Uint8Array, 4, true], l1: ['l1', Uint8Array, 4, true] };
  for (const ch of meta.chunks) {
    const g = new THREE.BufferGeometry();
    for (const [k, at] of Object.entries(ch.attrs)) { const [name, Type, n, norm] = attr[k]; g.setAttribute(name, new THREE.BufferAttribute(new Type(geo, at, ch.verts * n), n, norm)); }
    g.setIndex(new THREE.BufferAttribute(new Uint32Array(geo, ch.index, ch.count), 1)); g.computeBoundingSphere();
    const m = new THREE.Mesh(g, mats[ch.kind]); m.name = ch.kind; m.renderOrder = -20; group.add(m);
  }
  const shelves = shelfBooks(meta.books, geo, uniforms); group.add(shelves.group);
  const magic = new THREE.Group(); group.add(magic);
  const fly = fireflies(uniforms), books = floatingBooks(uniforms, shelves), fire = flames(meta.lights, uniforms), beams = moonbeams(meta.panes, uniforms), motes = dust(uniforms);
  magic.add(fly.object, books.object); const night = sky(uniforms); group.add(fire, beams, motes, night, panes(meta.panes, uniforms));

  const wave = meta.lights.map((_, i) => i * 7.13); const data = flick.image.data;
  const update = (t, dt, view) => {
    uniforms.uTime.value = t;
    for (let i = 0; i < 16; i++) { const p = wave[i] || i; const f = .86 + .07 * Math.sin(t * 2.1 + p) + .05 * Math.sin(t * 5.3 + p * 2.3) + .05 * Math.sin(t * 11.9 + p * 1.7) * Math.sin(t * .7 + p); data[i * 4] = Math.min(255, f * 255); }
    flick.needsUpdate = true; fly.update(t, dt, view, magic.visible); books.update(t, dt, view, magic.visible);
  };
  // What shiny things see: taken once from each seat.
  const cam = new THREE.CubeCamera(.1, 90, env), still = new THREE.Matrix4();
  const carry = (m) => group.traverse((o) => o.matrixWorld.copy(m)); // everything in the room is modeled in place
  const reflectFrom = (p) => {
    const xr = renderer.xr.enabled, was = [fire.visible, magic.visible, motes.visible]; renderer.xr.enabled = false; magic.visible = motes.visible = false; uniforms.uLinear.value = 1; uniforms.uEnvOn.value = 0;
    const blank = new THREE.CubeTexture(); uniforms.uEnv.value = blank; cam.position.copy(p); uniforms.uEnvAt.value.copy(p); const { uRoom, uUnroom, uFade } = uniforms, had = [uRoom.value, uUnroom.value, uFade.value]; uRoom.value = uUnroom.value = still; uFade.value = 1;
    const { matrixWorldAutoUpdate } = group, placed = group.matrixWorld.clone(); group.matrixWorldAutoUpdate = false; carry(still); cam.update(renderer, group); carry(placed); group.matrixWorldAutoUpdate = matrixWorldAutoUpdate; [uRoom.value, uUnroom.value, uFade.value] = had;
    uniforms.uEnv.value = env.texture; uniforms.uLinear.value = 0; uniforms.uEnvOn.value = 1; [fire.visible, magic.visible, motes.visible] = was; renderer.xr.enabled = xr;
  };
  const mood = (m) => { uniforms.uWarm.value.setRGB(...m.warm); uniforms.uSky.value.setRGB(...m.sky); uniforms.uExposure.value = m.exposure; fire.visible = m.warm[0] > 0; beams.userData.strength.value = m.beams; fly.gain.value = m.fly || 1; };
  /** Draw less: 1 leaves out dust and shafts of light, 2 half the flying books as well. */
  const ease = (level) => { motes.visible = beams.visible = level < 1; if (level > 1) books.object.geometry.instanceCount = 13; };
  return { group, uniforms, update, reflectFrom, mood, night, magic, ease };
}

function shelfBooks({ offset, count, stride, groups }, geo, uniforms) {
  const buf = new THREE.InstancedInterleavedBuffer(new Float32Array(geo, offset, count * stride).slice(), stride); buf.setUsage(THREE.DynamicDrawUsage);
  const S = 6, pos = [], nor = [], uv = [];
  const quad = (q, n, u) => { for (const k of [0, 1, 2, 0, 2, 3]) { pos.push(...q[k]); nor.push(...n[k]); uv.push(...u[k]); } };
  const px = (i) => .5 - Math.cos(Math.PI * i / S) / 2, py = (i) => -Math.sin(Math.PI * i / S) * .22, pn = (i) => [-Math.cos(Math.PI * i / S), -Math.sin(Math.PI * i / S), 0];
  for (let i = 0; i < S; i++) quad([[px(i), py(i), 0], [px(i + 1), py(i + 1), 0], [px(i + 1), py(i + 1), 1], [px(i), py(i), 1]], [pn(i), pn(i + 1), pn(i + 1), pn(i)], [[i / S, 0], [(i + 1) / S, 0], [(i + 1) / S, 1], [i / S, 1]]);
  const four = (n) => [n, n, n, n], no = (k) => four([k, 0]);
  quad([[0, 0, 1], [1, 0, 1], [1, 9, 1], [0, 9, 1]], four([0, 0, 1]), no(-1)); quad([[0, 9, 0], [0, 0, 0], [0, 0, 1], [0, 9, 1]], four([-1, 0, 0]), no(-3)); quad([[1, 0, 0], [1, 9, 0], [1, 9, 1], [1, 0, 1]], four([1, 0, 0]), no(-3));
  const P = new THREE.Float32BufferAttribute(pos, 3), N = new THREE.Float32BufferAttribute(nor, 3), U = new THREE.Float32BufferAttribute(uv, 2);
  const mat = new THREE.ShaderMaterial({
    glslVersion: THREE.GLSL3, uniforms,
    vertexShader: COMMON + /* glsl */`
      in vec4 iA, iB; in vec3 iC; in vec2 iD; // place + facing, size + lean, colour, art + number
      out vec3 vP, vN, vTone; out vec2 vUv, vLm; flat out float vKind;
      void main(){
        float s = iA.w; vec3 q = vec3(position.x * iB.x, position.y == 9. ? iB.z : position.y * iB.x, position.z * iB.y); q.x += sin(iB.w) * q.z;
        vP = iA.xyz + vec3(q.x * s, q.z, -q.y * s); vN = vec3(normal.x * s, normal.z, -normal.y * s); vTone = iC; vKind = uv.x < -2. ? 2. : uv.x < 0. ? 1. : 0.;
        vec2 u = vKind > 0. ? vec2(.5, 1.) : uv; vUv = vec2((mod(iD.x, 8.) + u.x) / 8., (floor(iD.x / 8.) + 1. - u.y) / 4.); if (vKind > 1.) vUv = q.yz * 4.;
        vLm = (vec2(mod(iD.y, 128.), floor(iD.y / 128.)) * 4. + .5 + u * 3.) / vec2(512., 640.);
        gl_Position = projectionMatrix * viewMatrix * uRoom * vec4(vP, 1.);
      }`,
    fragmentShader: FRAG + SURFACE + /* glsl */`
      in vec3 vP, vN, vTone; in vec2 vUv, vLm; flat in float vKind; out vec4 frag; uniform sampler2D uBw, uBs;
      void main(){
        float layer = vKind > 1.5 ? 5. : 12.; vec3 t = pow(texture(uCol, vec3(vUv, layer)).rgb, vec3(2.2)); vec4 q = texture(uNrm, vec3(vUv, layer)); if (vKind > .5) q.a = 0.;
        vec3 albedo = vKind == 1. ? vec3(.34, .27, .17) : mix(t * vTone * 2.6, t, q.a);
        vec3 toEye = eyeAt() - vP; float dist = length(toEye); vec3 V = toEye / dist, G = normalize(vN), N = vKind == 1. ? G : bump(G, vP, vUv, (q.rg * 2. - 1.) * .9);
        float k = clamp(1. + 1.4 * (dot(N, normalize(G + vec3(0., .55, 0.))) - dot(G, normalize(G + vec3(0., .55, 0.)))), .4, 1.8) * (vKind > .5 ? .55 : 1.);
        vec3 light = (cube(texture(uBw, vLm).rgb, TOP.x) * uWarm * flicker(vP) + cube(texture(uBs, vLm).rgb, TOP.y) * uSky) * k;
        float rough = clamp(q.b, .25, 1.); vec3 f0 = mix(vec3(.04), albedo, q.a), F = fresnel(f0, rough, max(dot(N, V), 0.));
        vec3 c = albedo * (1. - q.a * .7) * (light + flies(vP, N)) + (mirror(vP, reflect(-V, N), rough) * .8 + light * q.a * 1.2) * F * smoothstep(0., .03, dot(light, vec3(.33))) * uEnvOn;
        frag = finish(c, dist, 1.);
      }`,
  });
  const group = new THREE.Group();
  for (const g of groups) {
    const geom = new THREE.InstancedBufferGeometry(); geom.setAttribute('position', P); geom.setAttribute('normal', N); geom.setAttribute('uv', U); geom.instanceCount = g.count;
    // Each stand reads its own part of one shared buffer.
    const part = new THREE.InstancedInterleavedBuffer(buf.array.subarray(g.start * stride, (g.start + g.count) * stride), stride); g.buffer = part;
    for (const [n, size, at] of [['iA', 4, 0], ['iB', 4, 4], ['iC', 3, 8], ['iD', 2, 11]]) geom.setAttribute(n, new THREE.InterleavedBufferAttribute(part, size, at));
    const lo = new THREE.Vector3(...g.lo), hi = new THREE.Vector3(...g.hi); const box = new THREE.Box3().setFromPoints([lo, hi]).expandByScalar(.25); geom.boundingSphere = box.getBoundingSphere(new THREE.Sphere());
    const m = new THREE.Mesh(geom, mat); m.name = 'books'; m.renderOrder = -20; group.add(m);
  }
  const at = (i) => { const o = i * stride, a = buf.array; return { i, p: new THREE.Vector3(a[o], a[o + 1], a[o + 2]), s: a[o + 3], t: a[o + 4], h: a[o + 5], d: a[o + 6], tone: [a[o + 8], a[o + 9], a[o + 10]], art: a[o + 11] }; };
  const show = (i, on, h) => { const g = groups.find((q) => i >= q.start && i < q.start + q.count); const o = i * stride + 5; buf.array[o] = on ? h : 0; g.buffer.needsUpdate = true; };
  return { group, at, show, count };
}
