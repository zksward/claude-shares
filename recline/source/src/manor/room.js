// The manor's drawing room: a few dozen pieces, one shader compiled several ways, and three pictures taken from every seat
// for shiny things to mirror.
import * as THREE from 'three';
import { VERTEX, FRAGMENT, GLASS } from './glsl.js';
import { fetchManor } from './load.js';
import { candles, flicker, hearth, noiseTexture, sparks, torches, waver } from './fire.js';
import { knights } from './knights.js';
import { dust, panes } from './windows.js';

const still = new THREE.Matrix4();

/** Gets shaders ready ahead of time, in the background where the browser can. */
const prepare = async (renderer, group) => {
  const camera = new THREE.PerspectiveCamera();
  if (renderer.extensions.has('KHR_parallel_shader_compile')) await renderer.compileAsync(group, camera);
  else renderer.compile(group, camera);
};

/** `outer`: makes what is outside, for a place that has no windows but the open sky (see space/flight.js). */
export async function loadManor(renderer, base, weather, outer) {
  const { meta, light, col, nrm, parts, people } = await fetchManor(renderer, base);
  if (outer) meta.box = { lo: [-13, -1, -21], hi: [12, 14, 21], glass: 0 }; // the part of it that has lamps
  const move = flicker(meta);
  const v3 = (...a) => ({ value: new THREE.Vector3(...a) });
  const n = (value = 0) => ({ value });
  const target = (size) => new THREE.WebGLCubeRenderTarget(size, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
  const { fire } = meta;
  const rest = new THREE.Vector3(fire.p[0], fire.p[1] + fire.h * 0.38, fire.p[2]); // the middle of the flames
  const uniforms = {
    uTime: n(), uExposure: n(1), uFade: n(), uLinear: n(), uRoom: { value: new THREE.Matrix4() }, uUnroom: { value: new THREE.Matrix4() },
    uFireTint: v3(1, 1, 1), uCandle: v3(1, 1, 1), uSky: v3(), uSun: v3(), uSunDir: v3(...(meta.sun ?? [0.8, 0.55, -0.25])), uFireAt: { value: rest.clone() }, uHaze: v3(),
    uFire: n(1), uFireLit: n(1), uFlame: n(1), uEmber: n(1), uFog: n(), uAir: n(), uBeam: n(), ...beams(meta.panes, meta.box.glass), uLow: v3(...meta.box.lo), uHigh: v3(...meta.box.hi), uFlick: { value: move.texture }, uNoise: { value: noiseTexture() },
    uCol: { value: col }, uNrm: { value: nrm }, uLf: { value: light.lf }, uLc: { value: light.lc }, uLs: { value: light.ls }, uDc: { value: light.dc }, uDs: { value: light.ds },
    uTop: v3(meta.top.fire, meta.top.candle, meta.top.sky), uEnvLit: n(4),
    ...(outer && { uShine: v3(), uShineDir: v3(0, 1, 0), uSpotAt: v3(), uSpotLit: v3(), uGround: n() }),
    uEnv: { value: null }, uEnvAt: v3(), uUnder: { value: null }, uUnderAt: v3(), uBehind: { value: null }, uBehindAt: v3(), uCut: { value: new THREE.Vector4() },
  };
  uniforms.uSunDir.value.normalize();

  const men = people && knights(people, meta, uniforms);
  const group = new THREE.Group();
  const made = new Map();
  const material = (kind, as, extra) => {
    const key = [kind, as, extra].join();
    if (!made.has(key)) {
      const defines = { [kind.toUpperCase()]: 1 };
      if (as && !(extra === 'CAPTURE' && as !== 'special')) defines[as.toUpperCase()] = 1;
      if (extra) defines[extra] = 1;
      if (outer) defines.OPEN_SKY = 1;
      if (men && extra !== 'CAPTURE') defines.FIGURES = 1;
      made.set(key, new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, uniforms, defines, vertexShader: VERTEX, fragmentShader: FRAGMENT }));
    }
    return made.get(key);
  };
  const solid = [];
  const glass = [];
  for (const { kind, as, geometry, group: name } of parts) {
    let m;
    if (kind === 'glass') {
      const c = geometry.boundingSphere.center;
      const near = [...meta.flames].sort((a, b) => c.distanceToSquared(new THREE.Vector3(...a.p)) - c.distanceToSquared(new THREE.Vector3(...b.p))).slice(0, 8);
      const uNear = { value: Array.from({ length: 8 }, (_, i) => (near[i] ? new THREE.Vector4(near[i].p[0], near[i].p[1] + 0.025, near[i].p[2], 1) : new THREE.Vector4(0, 9, 0, 0))) };
      m = new THREE.Mesh(geometry, new THREE.ShaderMaterial({
        glslVersion: THREE.GLSL3, uniforms: { ...uniforms, uNear }, defines: { VERT: 1, ...(outer && { OPEN_SKY: 1 }) }, vertexShader: VERTEX, fragmentShader: GLASS,
        depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor,
      }));
      m.renderOrder = -16;
      m.userData.near = near.map((f) => meta.flames.indexOf(f));
      glass.push(m);
    } else {
      m = new THREE.Mesh(geometry, material(kind, as));
      m.userData = { kind, as };
      solid.push(m);
    }
    m.name = `${name ?? ''} ${kind}${as ? ` ${as}` : ''}`;
    group.add(m);
  }
  for (const { geometry: { attributes: { mat }, index } } of outer ? parts : []) for (const v of index.array) if (mat.array[v * 4 + 3] === 8) { uniforms.uGround.value = mat.array[v * 4]; break; } // which picture is open ground
  const flight = outer && await outer(renderer, base, uniforms);
  const outside = flight ? flight.group : panes(meta.panes, uniforms, weather);
  const blaze = hearth(fire, uniforms);
  const spark = sparks(fire, uniforms);
  const flames = candles(meta.flames, uniforms);
  const motes = !flight && dust(uniforms);
  group.add(outside, blaze, spark, flames);
  if (motes) group.add(motes);
  const burning = meta.flames.filter((f) => f.t);
  if (burning.length) group.add(torches(burning, uniforms));
  if (men) group.add(men.group);

  // Near things first, so that whatever they hide is never worked out.
  const p = new THREE.Vector3();
  const sortFrom = (eye) => {
    const far = (m) => {
      const { position } = m.geometry.attributes;
      const index = m.geometry.index.array;
      let sum = 0;
      const k = Math.max(3, Math.floor(index.length / 600));
      let count = 0;
      for (let i = 0; i < index.length; i += k) { sum += p.fromBufferAttribute(position, index[i]).distanceTo(eye); count++; }
      return sum / count + (m.userData.as === 'floor' ? 3 : 0) + (/room|shell|wall/.test(m.name) ? 6 : 0);
    };
    [...solid].map((m) => [far(m), m]).sort((a, b) => a[0] - b[0]).forEach(([, m], i) => { m.renderOrder = -20 + i * 0.015; });
  };

  // ---- What shiny things see ----
  const mirror = solid.find((m) => m.userData.as === 'mirror');
  const views = { uEnv: target(256), uUnder: target(512), uBehind: mirror && target(512) };
  const blank = new THREE.CubeTexture();
  for (const k of Object.keys(views)) uniforms[k].value = views[k]?.texture ?? blank;
  const cams = Object.fromEntries(Object.entries(views).filter(([, t]) => t).map(([k, t]) => [k, new THREE.CubeCamera(0.05, outer ? 2000 : 60, t)]));
  let glassPlane; // where the mirror hangs, and which way it looks
  if (mirror) {
    const { normal, position } = mirror.geometry.attributes;
    const a = Math.abs(normal.getX(0)) > 0.6 ? 0 : 2;
    glassPlane = { a, s: Math.sign(normal.getComponent(0, a)), at: position.getComponent(0, a) };
  }
  const carry = (m) => group.traverse((o) => { if (o === group) o.matrixWorld.copy(m); else o.matrixWorld.multiplyMatrices(o.parent.matrixWorld, o.matrix); });
  const shoot = (k, eye) => {
    const at = uniforms[`${k}At`].value.copy(eye);
    const hidden = flight ? [spark, ...flight.hidden()] : [motes, spark];
    if (men) hidden.push(men.group);
    const { uRoom, uUnroom, uFade, uLinear, uCut, uFireLit, uFire } = uniforms;
    uCut.value.set(0, 1, 0, -9);
    if (k === 'uUnder') { at.y = -eye.y; uCut.value.w = 0.002; hidden.push(...solid.filter((m) => m.userData.as === 'floor')); }
    if (k === 'uBehind') {
      const { a, s, at: where } = glassPlane;
      at.setComponent(a, 2 * where - eye.getComponent(a));
      uCut.value.set(0, 0, 0, s * where + 0.004).setComponent(a, s);
      hidden.push(mirror);
    }
    const was = hidden.map((o) => o.visible);
    hidden.forEach((o) => { o.visible = false; });
    for (const m of solid) m.material = material(m.userData.kind, m.userData.as, 'CAPTURE');
    const had = [uRoom.value, uUnroom.value, uFade.value, uFireLit.value];
    const taken = Object.keys(views).map((v) => uniforms[v].value);
    for (const v of Object.keys(views)) uniforms[v].value = blank; // nothing may read what is being drawn
    uRoom.value = uUnroom.value = still; uFade.value = 1; uLinear.value = 1; uFireLit.value = uFire.value;
    if (flight) flight.uniforms.uExposure.value = 1 / uniforms.uExposure.value; // the sky is drawn as bright as it should look, the room in its own light
    const xr = renderer.xr.enabled;
    renderer.xr.enabled = false;
    const auto = group.matrixWorldAutoUpdate;
    const placed = group.matrixWorld.clone();
    group.matrixWorldAutoUpdate = false;
    carry(still);
    cams[k].position.copy(at);
    cams[k].update(renderer, group);
    carry(placed);
    group.matrixWorldAutoUpdate = auto;
    renderer.xr.enabled = xr;
    [uRoom.value, uUnroom.value, uFade.value, uFireLit.value] = had;
    uLinear.value = 0;
    if (flight) flight.uniforms.uExposure.value = 1;
    Object.keys(views).forEach((v, i) => { uniforms[v].value = taken[i]; });
    hidden.forEach((o, i) => { o.visible = was[i]; });
    dress();
  };
  let lite = '';
  const dress = () => { for (const m of solid) m.material = material(m.userData.kind, m.userData.as, lite); if (lite) men?.lite(); };
  let todo = [];
  const seat = new THREE.Vector3();
  /** Asks for new pictures from this seat. They are taken one per frame, while the room is still dark. */
  const reflectFrom = (eye) => { seat.copy(eye); sortFrom(eye); todo = Object.keys(cams).filter((k) => k !== 'uBehind' || (eye.getComponent(glassPlane.a) - glassPlane.at) * glassPlane.s > 0.05); };
  const settle = (all) => { do { const k = todo.shift(); if (k) shoot(k, seat); } while (all && todo.length); return !todo.length; };

  const mood = (m) => {
    const u = uniforms;
    u.uFire.value = m.fire; u.uFireTint.value.set(...m.tint); u.uCandle.value.set(...m.candle); u.uSun.value.set(...m.sun); u.uHaze.value.set(...m.haze);
    u.uExposure.value = m.exposure; u.uFog.value = m.fog; u.uAir.value = m.air; u.uBeam.value = m.beam; u.uFlame.value = m.flame; u.uEmber.value = m.ember; u.uEnvLit.value = m.open;
  };
  const update = (t) => {
    const u = uniforms;
    u.uTime.value = t;
    const f = waver(t, 1, 1.5);
    u.uFireLit.value = u.uFire.value * Math.max(0.55, 1 + 0.17 * f);
    // The flames lean about, so the shadows and gleams that they make do too.
    u.uFireAt.value.set(rest.x + 0.09 * waver(t, 11, 1.2), rest.y + 0.05 * f, rest.z + 0.03 * waver(t, 23));
    move.update(t, flames.lit);
    for (const m of glass) m.userData.near.forEach((k, i) => { m.material.uniforms.uNear.value[i].w = move.now[k]; });
  };
  /** Draw less: 1 leaves out dust and sparks, 2 uses the plain shader, 3 thins the fire. */
  const ease = (level) => {
    spark.visible = level < 1;
    if (motes) motes.visible = level < 1;
    flight?.ease(level);
    if (level === 2) {
      const next = new THREE.Group();
      for (const m of solid) next.add(new THREE.Mesh(m.geometry, material(m.userData.kind, m.userData.as, 'LITE')));
      prepare(renderer, next).then(() => { lite = 'LITE'; dress(); });
    }
    if (level === 3) { blaze.material.defines.SHEETS = 2; blaze.material.needsUpdate = true; }
  };
  if (men) men.group.visible = true;
  await prepare(renderer, group);
  if (men) men.group.visible = false;
  return { group, men, flight, uniforms, update, reflectFrom, settle, mood, ease, meta };
}

/** Where the tall windows on the right let the sun or moon in, as three spans along the wall. */
function beams(list, glass) {
  const spans = [];
  let y0 = 9;
  let y1 = 0;
  for (const pane of list) {
    if (Math.min(...pane.map((p) => p[0])) < 4) continue;
    const z = pane.map((p) => p[2]);
    const span = spans.find((s) => Math.min(...z) < s[1] + 0.35 && Math.max(...z) > s[0] - 0.35);
    if (span) { span[0] = Math.min(span[0], ...z); span[1] = Math.max(span[1], ...z); } else spans.push([Math.min(...z), Math.max(...z)]);
    y0 = Math.min(y0, ...pane.map((p) => p[1]));
    y1 = Math.max(y1, ...pane.map((p) => p[1]));
  }
  const at = (k) => ({ value: new THREE.Vector3(...[0, 1, 2].map((i) => spans[i]?.[k] ?? 99)) });
  return { uBeamY: { value: new THREE.Vector4(y0, y1, glass, 0) }, uBeamA: at(0), uBeamB: at(1) };
}
