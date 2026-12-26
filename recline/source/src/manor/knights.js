// People who walk through the room. How they move was worked out ahead of time, 30 poses a second (see scripts/places/castle3d/march.py);
// here they are hung on their bones, lit by where they are, and their steps are told to whoever makes the sounds.
import * as THREE from 'three';
import { FIGURE, FRAGMENT } from './glsl.js';

const SPAN = 32767;
const HEIGHTS = [0.35, 1.05, 1.75]; // of the little cubes that caught the light along their way
const LIGHTS = ['fire', 'candle', 'sky'];

export function knights([meta, data], { probes }, uniforms) {
  const { bones } = meta;
  const n = bones.length;
  const level = HEIGHTS.map((h) => probes.filter((q) => Math.abs(q.p[1] - h) < 0.1));
  const foot = ['L', 'R'].map((s) => [bones.findIndex((b) => b.name === `foot_${s}`), bones.findIndex((b) => b.name === `toe_${s}`)]);
  Object.assign(uniforms, {
    uHere: { value: 0 },
    uMen: { value: [new THREE.Vector4(), new THREE.Vector4()] },
    uFeet: { value: Array.from({ length: 4 }, () => new THREE.Vector4()) },
  });
  const group = new THREE.Group();
  group.name = 'knights';
  group.visible = false;

  const materials = [];
  const men = meta.men.map((m, i) => {
    const g = new THREE.BufferGeometry();
    const at = (k, Type, size) => new Type(data, m.attrs[k], m.verts * size);
    const nor = at('nor', Int8Array, 4);
    g.setAttribute('position', new THREE.BufferAttribute(at('pos', Float32Array, 3), 3));
    const both = new THREE.InterleavedBuffer(nor, 4);
    g.setAttribute('normal', new THREE.InterleavedBufferAttribute(both, 3, 0, true));
    g.setAttribute('seen', new THREE.InterleavedBufferAttribute(both, 1, 3, true));
    g.setAttribute('uv', new THREE.BufferAttribute(at('uv', Float32Array, 2), 2));
    g.setAttribute('tint', new THREE.BufferAttribute(at('tint', Uint8Array, 4), 4, true));
    g.setAttribute('mat', new THREE.BufferAttribute(at('mat', Uint8Array, 4), 4, true));
    g.setAttribute('bone', new THREE.BufferAttribute(at('bone', Uint8Array, 4), 4));
    g.setIndex(new THREE.BufferAttribute(new Uint32Array(data, m.index, m.count), 1));
    const own = { uBones: { value: new Float32Array(n * 12) }, uCatch: { value: new Float32Array(54 * 3) } };
    const make = (defines) => new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: { ...uniforms, ...own }, defines: { VERT: 1, BONES: n, ...defines }, vertexShader: FIGURE, fragmentShader: FRAGMENT });
    const mesh = new THREE.Mesh(g, make({}));
    materials.push(() => { mesh.material.dispose(); mesh.material = make({ LITE: 1 }); });
    mesh.name = `knight ${i}`;
    mesh.frustumCulled = false;
    mesh.renderOrder = -19.8; // usually in front of what is behind them
    group.add(mesh);
    return { mesh, own, P: new Float32Array(n * 3), Q: new Float32Array(n * 4) };
  });
  const acts = meta.acts.map((a) => ({
    ...a, seconds: (a.frames - 1) / a.fps,
    men: a.men.map((m) => ({ at: new Int16Array(data, m.at, a.frames * 3), turn: new Int16Array(data, m.turn, a.frames * n * 4), steps: m.steps })),
  }));
  acts.forEach((a) => a.men.forEach((m) => { m.steps = m.steps.map(([t, x, y, loud]) => ({ t, at: [x, 0.02, -y], loud })); }));

  /** Puts one of them in his pose at time t and works out what light reaches him there. */
  function pose(man, i, { at, turn }, act, t) {
    const f = Math.min(act.frames - 1.001, Math.max(0, t * act.fps));
    const a = Math.floor(f);
    const k = f - a;
    const { P, Q, own } = man;
    const M = own.uBones.value;
    for (let c = 0; c < 3; c++) P[c] = (at[a * 3 + c] * (1 - k) + at[a * 3 + 3 + c] * k) / 3000;
    for (let b = 0; b < n; b++) {
      const q = (a * n + b) * 4;
      let s = 0;
      for (let c = 0; c < 4; c++) { const v = (turn[q + c] * (1 - k) + turn[q + n * 4 + c] * k) / SPAN; Q[b * 4 + c] = v; s += v * v; }
      s = 1 / Math.sqrt(s);
      const [x, y, z, w] = [Q[b * 4] * s, Q[b * 4 + 1] * s, Q[b * 4 + 2] * s, Q[b * 4 + 3] * s];
      const R = [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)];
      const { parent, at: rest } = bones[b];
      for (let r = 0; r < 3; r++) {
        if (parent >= 0) { // where his parent bone carries this joint
          const o = (parent * 3 + r) * 4;
          P[b * 3 + r] = M[o] * rest[0] + M[o + 1] * rest[1] + M[o + 2] * rest[2] + M[o + 3];
        }
        const o = (b * 3 + r) * 4;
        M[o] = R[r * 3]; M[o + 1] = R[r * 3 + 1]; M[o + 2] = R[r * 3 + 2];
        M[o + 3] = P[b * 3 + r] - R[r * 3] * rest[0] - R[r * 3 + 1] * rest[1] - R[r * 3 + 2] * rest[2];
      }
    }
    const C = own.uCatch.value.fill(0);
    level.forEach((list, h) => {
      const w = list.map(({ p }) => 1 / ((p[0] - P[0]) ** 2 + (p[2] - P[2]) ** 2 + 0.06) ** 2);
      const sum = w.reduce((x, y) => x + y, 0);
      list.forEach((q, j) => {
        const share = w[j] / sum;
        if (share > 0.004) LIGHTS.forEach((l, e) => { for (let d = 0; d < 6; d++) for (let c = 0; c < 3; c++) C[((h * 3 + e) * 6 + d) * 3 + c] += q[l][d][c] * share; });
      });
    });
    uniforms.uMen.value[i].set(P[0], P[2], 1, 0);
    foot.forEach(([ankle, toe], s) => {
      const [x, y, z] = [0, 1, 2].map((c) => (P[ankle * 3 + c] * 0.45 + P[toe * 3 + c] * 0.55));
      uniforms.uFeet.value[i * 2 + s].set(x, z, Math.exp(-Math.max(0, y - 0.065) * 9), 0);
    });
  }

  let now = null; // { act, t }
  const show = (act, t) => { acts[act].men.forEach((m, i) => pose(men[i], i, m, acts[act], t)); group.visible = true; uniforms.uHere.value = 1; };
  const leave = () => { now = null; group.visible = false; uniforms.uHere.value = 0; };
  return {
    group, acts, show, leave,
    get now() { return now; },
    enter(act) { now = { act: act % acts.length, t: 0 }; },
    /** Moves them on. Returns the steps that fell since the last time. */
    tick(dt) {
      if (!now) return [];
      const act = acts[now.act];
      const from = now.t;
      now.t += dt;
      if (now.t >= act.seconds) { leave(); return []; }
      show(now.act, now.t);
      return act.men.flatMap((m) => m.steps.filter((s) => s.t > from && s.t <= now.t));
    },
    lite() { materials.splice(0).forEach((f) => f()); },
  };
}
