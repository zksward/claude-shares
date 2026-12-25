// How the open book looks. Each style owns its meshes and shows a texture holding one page or a two-page spread.
//
// To add one: give it an entry in STYLES with a `build(w, h)` returning
//   { group, hits: Mesh[], show(texture), turn?(from, to, dir), update?(dt) -> stillMoving, tint(value) }
// Hit meshes must carry UVs that run 0..1 across the whole texture.
import * as THREE from 'three';
import { roundedPlane } from './panel.js';

// How much of the paper is there, and its color: shared by every page surface.
const paperUniforms = { uOpacity: { value: 1 }, uPaper: { value: new THREE.Color() } };
export function setPaper(color, opacity) {
  paperUniforms.uPaper.value.set(color);
  paperUniforms.uOpacity.value = opacity;
}

/** A page surface. Sheets hold paper at half alpha and ink at full (see `paint`), so coverage can be read back here
 * and the paper thinned out behind words and pictures that stay solid. */
function pageMaterial(extra) {
  const m = new THREE.MeshBasicMaterial({ ...extra, transparent: true });
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, paperUniforms);
    sh.fragmentShader = `uniform float uOpacity; uniform vec3 uPaper;\n${sh.fragmentShader}`.replace('#include <map_fragment>', /* glsl */`
#ifdef USE_MAP
      vec4 t = texture2D(map, vMapUv);
      float ink = clamp(2. * t.a - 1., 0., 1.);
      float a = mix(uOpacity, 1., ink);
      vec3 c = max(t.rgb - (1. - uOpacity) * (1. - ink) * uPaper, 0.);
      diffuseColor *= vec4(c / max(a, .001), a);
#endif`);
  };
  return m;
}

const flat = (extra) => new THREE.MeshBasicMaterial({ ...extra });

function pageStyle(w, h, pages) {
  const mesh = new THREE.Mesh(roundedPlane(w * pages, h, 0.018), pageMaterial());
  const group = new THREE.Group().add(mesh);
  return {
    group,
    hits: [mesh],
    show(t) { setMap(mesh, t); },
    tint(v) { mesh.material.color.setScalar(v); },
  };
}

function screenStyle(w, h) {
  const W = w * 2;
  const R = 1.9; // gentle curve towards the viewer
  const curve = (gw, gh, z) => {
    const g = new THREE.PlaneGeometry(gw, gh, 48, 1);
    const p = g.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const a = p.getX(i) / R;
      p.setXYZ(i, Math.sin(a) * R, p.getY(i), R - Math.cos(a) * R + z);
    }
    return g;
  };
  const mesh = new THREE.Mesh(curve(W, h, 0), pageMaterial());
  const bezel = new THREE.Mesh(curve(W + 0.03, h + 0.03, -0.006), flat({ color: 0x08080b }));
  const back = new THREE.Mesh(curve(W + 0.03, h + 0.03, -0.007), flat({ color: 0x050507, side: THREE.BackSide }));
  return {
    group: new THREE.Group().add(back, bezel, mesh),
    hits: [mesh],
    show(t) { setMap(mesh, t); },
    tint(v, paper, solid) { mesh.material.color.setScalar(v); bezel.visible = back.visible = solid; },
  };
}

function setMap(mesh, texture) {
  if (mesh.material.map === texture) return;
  const first = !mesh.material.map;
  mesh.material.map = texture;
  if (first) mesh.material.needsUpdate = true;
}

const SEG = 28;
// Height of a resting page above the boards, by distance from the spine (0..1).
const rest = (s) => 0.055 * Math.sqrt(Math.min(1, s * 5)) * (1 - 0.45 * s) + 0.004;
const shade = (s) => 0.58 + 0.42 * Math.min(1, s * 5.5) ** 0.6;

function bookStyle(w, h) {
  const group = new THREE.Group();
  /** side -1 is the left page, +1 the right; UVs address that half of the spread. */
  const leafGeometry = (side) => {
    const g = new THREE.PlaneGeometry(1, h, SEG, 1);
    const { position: p, uv } = g.attributes;
    const colors = new Float32Array(p.count * 3);
    for (let i = 0; i < p.count; i++) {
      const s = side > 0 ? uv.getX(i) : 1 - uv.getX(i); // 0 at the spine
      p.setXYZ(i, side * s * w * 0.995, p.getY(i), rest(s));
      colors.fill(shade(s), i * 3, i * 3 + 3);
      uv.setX(i, side > 0 ? 0.5 + s / 2 : 0.5 - s / 2);
    }
    g.setAttribute('color', new THREE.BufferAttribute(colors, 3));
    return g;
  };
  const left = new THREE.Mesh(leafGeometry(-1), pageMaterial({ vertexColors: true }));
  const right = new THREE.Mesh(leafGeometry(1), pageMaterial({ vertexColors: true }));
  const front = new THREE.Mesh(leafGeometry(1), pageMaterial({ vertexColors: true }));
  const back = new THREE.Mesh(leafGeometry(-1), pageMaterial({ vertexColors: true }));
  front.visible = back.visible = false;
  front.frustumCulled = back.frustumCulled = false;

  // Boards and the edges of the other pages.
  const board = new THREE.Mesh(new THREE.BoxGeometry(w * 2 + 0.05, h + 0.05, 0.014), flat({ color: 0x4a2a22 }));
  board.position.z = -0.045;
  group.add(board, left, right, front, back);
  const edges = [];
  for (let i = 0; i < 5; i++) {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w * 2 + 0.012 - i * 0.002, h + 0.012 - i * 0.002), flat({ color: 0xffffff }));
    m.position.z = -0.034 + i * 0.007;
    m.userData.tone = i % 2 ? 0.62 : 0.78;
    edges.push(m);
    group.add(m);
  }

  let anim = null;
  let shown = null;
  // Bend the moving leaf: each point swings about the spine, with the outer edge trailing behind.
  const pose = (t) => {
    const lift = Math.sin(t * Math.PI);
    for (const [mesh, side] of [[front, 1], [back, -1]]) {
      const { position: p, color: c, uv } = mesh.geometry.attributes;
      for (let i = 0; i < p.count; i++) {
        const s = Math.abs(uv.getX(i) - 0.5) * 2;
        const a = Math.PI * Math.min(1, Math.max(0, t - 0.10 * lift * (s - 0.35)));
        const r = s * w * 0.995;
        const z = Math.sin(a) * r + rest(s) * Math.abs(Math.cos(a)) + 0.003;
        p.setXYZ(i, Math.cos(a) * r, p.getY(i), z);
        c.setXYZ(i, ...Array(3).fill(shade(s) * (1 - 0.32 * lift * (side > 0 ? t : 1 - t))));
      }
      p.needsUpdate = c.needsUpdate = true;
    }
  };
  const finish = () => {
    if (!anim) return;
    front.visible = back.visible = false;
    setMap(left, anim.to);
    setMap(right, anim.to);
    anim = null;
  };
  return {
    group,
    hits: [left, right],
    split: 0.5,
    show(t) { finish(); shown = t; setMap(left, t); setMap(right, t); },
    turn(to, dir) {
      finish();
      const from = shown;
      shown = to;
      if (!from || from === to) { setMap(left, to); setMap(right, to); return; }
      // Forward: the old right page lifts to reveal the new one. Back: the same leaf, played in reverse.
      const [before, after] = dir > 0 ? [from, to] : [to, from];
      setMap(left, before);
      setMap(right, after);
      setMap(front, before);
      setMap(back, after);
      anim = { t: 0, dir, to };
      pose(dir > 0 ? 0 : 1);
      front.visible = back.visible = true;
    },
    finish,
    update(dt) {
      if (!anim) return false;
      anim.t += dt / 0.5;
      if (anim.t >= 1) { finish(); return true; }
      const e = anim.t * anim.t * (3 - 2 * anim.t);
      pose(anim.dir > 0 ? e : 1 - e);
      return true;
    },
    tint(v, paper, solid) {
      for (const m of [board, ...edges]) m.visible = solid; // only the open pages, once they can be seen through
      for (const m of [left, right, front, back]) m.material.color.setScalar(v);
      for (const m of edges) m.material.color.set(paper).multiplyScalar(v * m.userData.tone);
      board.material.color.set(0x5a3026).multiplyScalar(0.35 + v * 0.65);
    },
  };
}

// `scale` and `distance` are where the style is most comfortable; the reader can still move and resize it.
export const STYLES = {
  page: { label: 'Page', scale: 1, distance: 1.5, spread: false, build: (w, h, pages) => pageStyle(w, h, pages) },
  book: { label: 'Book', scale: 0.8, distance: 1.4, spread: true, build: (w, h) => bookStyle(w, h) },
  screen: { label: 'Screen', scale: 2, distance: 3.2, spread: true, build: (w, h) => screenStyle(w, h) },
};
export const isSpread = (s) => STYLES[s.style].spread || s.spread;
