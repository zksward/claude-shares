// The hearth and the candles: flames, sparks and the way their light wavers.
import * as THREE from 'three';
import { COMMON } from './glsl.js';

// Nothing here is marked transparent, or three.js would draw it after the page and over the words.
export const add = (o) => new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, ...o });
export const own = (mesh, name, order) => { mesh.frustumCulled = false; mesh.name = name; mesh.renderOrder = order; return mesh; };

const rnd = (n) => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
const wave = (t, seed) => { const i = Math.floor(t); const f = t - i; const s = f * f * (3 - 2 * f); return (rnd(i + seed * 57) * (1 - s) + rnd(i + 1 + seed * 57) * s) * 2 - 1; };
/** Restless the way fire is: slow swells large, quick trembles small, about -1 to 1. */
export const waver = (t, seed, speed = 1) => { let v = 0; let a = 0.55; let f = 0.45 * speed; for (let i = 0; i < 6; i++) { v += a * wave(t * f, seed + i * 3.7); a *= 0.72; f *= 2.13; } return v * 0.75; };

/** Smooth noise that repeats, in four flavours. */
export function noiseTexture(n = 128) {
  const data = new Uint8Array(n * n * 4);
  for (let k = 0; k < 4; k++) {
    const v = new Float32Array(n * n);
    let lo = 9;
    let hi = -9;
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
      let s = 0;
      for (let o = 0, cells = k === 3 ? 16 : 4, a = 1; o < 4; o++, cells *= 2, a *= 0.52) {
        const px = x / n * cells; const py = y / n * cells; const ix = Math.floor(px); const iy = Math.floor(py); const fx = px - ix; const fy = py - iy;
        const g = (i, j) => { const t = rnd(((ix + i) % cells) * 7.3 + ((iy + j) % cells) * 131.9 + o * 977 + k * 3571) * Math.PI * 2; return Math.cos(t) * (fx - i) + Math.sin(t) * (fy - j); };
        const sx = fx * fx * fx * (fx * (fx * 6 - 15) + 10); const sy = fy * fy * fy * (fy * (fy * 6 - 15) + 10);
        s += a * ((g(0, 0) * (1 - sx) + g(1, 0) * sx) * (1 - sy) + (g(0, 1) * (1 - sx) + g(1, 1) * sx) * sy);
      }
      v[y * n + x] = s; lo = Math.min(lo, s); hi = Math.max(hi, s);
    }
    for (let i = 0; i < n * n; i++) data[i * 4 + k] = ((v[i] - lo) / (hi - lo)) * 255;
  }
  const t = new THREE.DataTexture(data, n, n);
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.needsUpdate = true;
  return t;
}

/** The fire: one card always turned to the eye, with several sheets of flame inside it at their true depths. */
export function hearth({ p, w, h }, uniforms) {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0], 3));
  g.setIndex([0, 1, 2, 0, 2, 3]);
  const mat = add({ blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor, defines: { SHEETS: 4 },
    uniforms: { ...uniforms, uBed: { value: new THREE.Vector4(...p, w) }, uTall: { value: h } },
    vertexShader: COMMON + /* glsl */`
    uniform vec4 uBed; uniform float uTall; out vec3 vP; flat out vec3 vRight;
    void main(){ vec3 v = eyeAt() - uBed.xyz; v.y = 0.; v = normalize(v); vRight = normalize(cross(vec3(0., 1., 0.), v));
      vP = uBed.xyz + vRight * position.x * uBed.w * .72 + vec3(0., position.y * uTall * 1.5 - .03, 0.);
      gl_Position = projectionMatrix * viewMatrix * uRoom * vec4(vP, 1.); }`,
    fragmentShader: COMMON + /* glsl */`
    in vec3 vP; flat in vec3 vRight; out vec4 frag; uniform vec4 uBed; uniform float uTall, uFire;
    void main(){
      vec3 E = eyeAt(), d = normalize(vP - E), front = cross(vRight, vec3(0., 1., 0.)); float t = uTime * (.55 + .45 * min(uFire, 1.)), slant = 1. / min(dot(d, front), -.2);
      vec3 c = vec3(0.); float left = 1.;
      for (int i = 0; i < SHEETS; i++) {
        float n = float(i), at = (.5 - (n + .5) / float(SHEETS)) * uBed.w * .42; vec3 Q = vP + d * at * slant - uBed.xyz;
        float x = dot(Q, vRight) / (uBed.w * .5), y = Q.y / uTall; if (y < -.05) continue;
        vec2 sway = texture(uNoise, vec2(x * .17 + n * .31, y * .22 - t * .23 + n * .17)).rg - .5; // the slow curl of the rising air
        float u = x + sway.x * (.12 + 1.25 * max(y, 0.)) + n * .13 - .2;
        float lick = texture(uNoise, vec2(u * .27 + n * .43, t * .13 + n * .7)).b;      // tongues that grow and die
        float tear = texture(uNoise, vec2(u * .62 + n * .27, y * .30 - t * .62)).g;     // quick, stretched, pulling pieces off
        float fine = texture(uNoise, vec2(u * 1.7 + n * .57, y * .62 - t * 1.15)).r;
        float body = 1. - x * x * (1. + .5 * y), tall = (.20 + 1.75 * lick * lick) * (.36 + .80 * uFireLit) * smoothstep(0., .8, body);
        float v = tall * (.35 + .95 * tear + .35 * (fine - .5)) - y * (.86 + .3 * fine);
        float a = smoothstep(0., .24, v) * smoothstep(-.05, .05, y), heat = clamp(v * 1.35 * (.55 + .9 * fine) * (1.15 - .45 * x * x), 0., 1.);
        vec3 k = mix(vec3(.42, .06, .004), vec3(1.05, .30, .03), smoothstep(.0, .22, heat)); k = mix(k, vec3(1.35, .62, .13), smoothstep(.15, .55, heat)); k = mix(k, vec3(1.75, 1.12, .48), smoothstep(.45, .95, heat));
        k = mix(k, vec3(.8, .20, .03), smoothstep(.16, -.02, y) * .75);
        c += k * a * left * (.45 + .55 * heat); left *= 1. - a * (.45 + .2 * heat);
      }
      c *= smoothstep(0., .25, uFire) * mix(vec3(1.), vec3(1.05, .88, .72), smoothstep(.8, .3, uFire));
      frag = uLinear > .5 ? vec4(c * .75, 0.) : vec4((1. - exp(-c * 1.1)) * uFade, (1. - left) * .6 * uFade);
    }` });
  const m = own(new THREE.Mesh(g, mat), 'hearth', -15);
  m.position.set(0, 0, 0);
  return m;
}

/** Sparks that let go now and then and wander up the chimney. */
export function sparks({ p, w, h }, uniforms, n = 14) {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(Float32Array.from({ length: n * 3 }, (_, i) => rnd(i * 3.3)), 3));
  const mat = add({ uniforms: { ...uniforms, uBed: { value: new THREE.Vector4(...p, w) }, uTall: { value: h } },
    vertexShader: COMMON + /* glsl */`
    uniform vec4 uBed; uniform float uTall, uFire; out float vA;
    void main(){ float life = 1.5 + position.x * 1.8, k = uTime / life + position.y * 7., turn = floor(k), f = fract(k), a = hash(vec2(turn, position.z * 31.)), b = hash(vec2(turn + 9., position.x * 17.));
      vec3 P = uBed.xyz + vec3((a - .5) * uBed.w * .6, f * (1.5 - .5 * f) * uTall * 1.5, (b - .5) * uBed.w * .25);
      P.x += sin(f * 9. + a * 6.) * .05 * f + sin(f * 23. + b * 6.) * .012; P.z += cos(f * 7. + b * 6.) * .03 * f;
      vA = step(.62, b) * smoothstep(0., .04, f) * smoothstep(1., .35, f) * (.6 + .4 * sin(uTime * 31. + a * 40.)) * min(uFire * 1.4, 1.);
      vec4 c = viewMatrix * uRoom * vec4(P, 1.); gl_Position = projectionMatrix * c; gl_PointSize = clamp(9. / -c.z, 1.6, 7.); }`,
    fragmentShader: COMMON + 'in float vA; out vec4 frag; void main(){ float r = length(gl_PointCoord - .5) * 2.; frag = vec4(vec3(1., .46, .12) * smoothstep(1., .1, r) * 1.5 * vA * uFade, 0.); }' });
  return own(new THREE.Points(g, mat), 'sparks', -14.9);
}

/** Candle flames, each with a soft glow round it that stands in for a camera's bloom. */
export function candles(list, uniforms) {
  const g = new THREE.InstancedBufferGeometry();
  const P = [];
  const idx = [];
  for (let k = 0; k < 2; k++) { const o = P.length / 3; for (const [x, y] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) P.push(x, y, 1 - k); idx.push(o, o + 1, o + 2, o, o + 2, o + 3); }
  g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3));
  g.setIndex(idx);
  g.setAttribute('iAt', new THREE.InstancedBufferAttribute(new Float32Array(list.flatMap(({ p, s, t }) => [...p, t ? -s : s])), 4));
  const lit = new THREE.InstancedBufferAttribute(new Float32Array(list.length).fill(1), 1);
  lit.setUsage(THREE.DynamicDrawUsage);
  g.setAttribute('iLit', lit);
  g.instanceCount = list.length;
  const mat = add({ uniforms, vertexShader: COMMON + /* glsl */`
    in vec4 iAt; in float iLit; out vec2 vUv; flat out float vHalo, vLit, vPhase; out float vFar;
    void main(){ vUv = position.xy; vHalo = position.z; vLit = iLit; vPhase = iAt.x * 17. + iAt.z * 5.; float size = max(iAt.w, 0.), torch = max(-iAt.w, 0.), tall = .021 * size * (.62 + .38 * iLit);
      vec3 c = iAt.xyz + vec3(0., tall + .002 + .13 * torch, 0.), V = eyeAt() - c; float far = length(V); V /= far; vFar = far;
      vec3 right = normalize(cross(vec3(0., 1., 0.), V)), up = vHalo > .5 ? cross(V, right) : vec3(0., 1., 0.);
      vec2 s = vHalo > .5 ? vec2(.115 * (.7 + .3 * size) + .40 * torch + .012 * far) : vec2(.0115 * size, tall); if (vHalo > .5) c += V * .06;
      gl_Position = projectionMatrix * viewMatrix * uRoom * vec4(c + right * position.x * s.x + up * position.y * s.y, 1.); }`,
    fragmentShader: COMMON + /* glsl */`
    in vec2 vUv; flat in float vHalo, vLit, vPhase; in float vFar; out vec4 frag; uniform float uFlame;
    void main(){ vec3 c;
      if (vHalo > .5) { float f = max(0., 1. - length(vUv)); f *= f; c = vec3(1., .44, .13) * (f * .045 + f * f * f * .22) * vLit * uFlame; if (uLinear > .5) c = vec3(0.); }
      else { float y = vUv.y * .5 + .5, sway = (sin(uTime * 2.1 + vPhase) * .20 + sin(uTime * 6.7 + vPhase * 3.) * .10 * (2. - vLit)) * y * y, w = 1.62 * sqrt(max(y, 0.)) * pow(max(0., 1. - y), .72) * (1. + .25 * (1. - y)), d = abs(vUv.x - sway) / max(w, .001);
        float a = smoothstep(1., .5, d) * smoothstep(0., .08, y); vec3 hot = mix(vec3(.05, .10, .45), mix(vec3(1., .62, .24), vec3(1., .38, .07), smoothstep(.5, 1., y)), smoothstep(.03, .3, y));
        hot = mix(hot, vec3(1., .86, .58), smoothstep(.85, .1, d) * smoothstep(.16, .42, y) * smoothstep(1.05, .7, y)); c = hot * a * (1.5 + .3 * vLit) * min(uFlame * 1.4, 1.); if (uLinear > .5) c *= 9.; }
      frag = vec4(c * uFade, 0.); }` });
  return Object.assign(own(new THREE.Mesh(g, mat), 'candles', -14.8), { lit });
}

/** Torches: a ragged tongue of flame on each, always turned to the eye. */
export function torches(list, uniforms) {
  const g = new THREE.InstancedBufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0], 3));
  g.setIndex([0, 1, 2, 0, 2, 3]);
  g.setAttribute('iAt', new THREE.InstancedBufferAttribute(new Float32Array(list.flatMap(({ p, s }) => [...p, s])), 4));
  g.instanceCount = list.length;
  const mat = add({ blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor, uniforms, vertexShader: COMMON + /* glsl */`
    in vec4 iAt; out vec2 vUv; flat out float vPhase;
    void main(){ vec3 v = eyeAt() - iAt.xyz; v.y = 0.; vec3 right = normalize(cross(vec3(0., 1., 0.), v)); vUv = position.xy; vPhase = fract(iAt.x * 3.7 + iAt.z * 1.3);
      gl_Position = projectionMatrix * viewMatrix * uRoom * vec4(iAt.xyz + (right * position.x * .17 + vec3(0., position.y * .50 - .03, 0.)) * iAt.w, 1.); }`,
    fragmentShader: COMMON + /* glsl */`
    in vec2 vUv; flat in float vPhase; out vec4 frag; uniform float uFlame;
    void main(){ float y = vUv.y, t = uTime * .85 + vPhase * 37.; vec3 c = vec3(0.); float left = 1.;
      for (int i = 0; i < 2; i++) { float n = float(i) * .37 + vPhase;
        float sway = (texture(uNoise, vec2(n + .1, y * .20 - t * .26)).r - .5) * 1.5 * y, x = (vUv.x - sway) / (.62 - .22 * y);
        float tear = texture(uNoise, vec2(x * .13 + n, y * .34 - t * .62)).g, fine = texture(uNoise, vec2(x * .30 + n * 2., y * .55 - t * 1.05)).b, tall = .55 + .45 * texture(uNoise, vec2(n, t * .21)).a;
        float v = (1. - x * x * (.75 + .9 * y)) * smoothstep(-.02, .12, y) * tall * (.62 + .75 * tear) - y * (.72 + .5 * fine), a = smoothstep(0., .16, v), heat = clamp(v * 1.7, 0., 1.);
        vec3 k = mix(vec3(.50, .07, .005), vec3(1.05, .31, .03), smoothstep(0., .2, heat)); k = mix(k, vec3(1.4, .68, .16), smoothstep(.15, .5, heat)); k = mix(k, vec3(1.8, 1.2, .55), smoothstep(.45, .95, heat));
        c += k * a * left; left *= 1. - a * .6; }
      c *= min(1., .25 + uFlame); frag = uLinear > .5 ? vec4(c * .8, 0.) : vec4((1. - exp(-c * 1.15)) * uFade, (1. - left) * .5 * uFade); }` });
  return own(new THREE.Mesh(g, mat), 'torches', -14.85);
}

/**
 * How the light moves. Each candle has a life of its own; what they light together is a small map of the floor, eight by eight,
 * so that the light on a wall trembles with the candle next to it.
 */
export function flicker(meta) {
  const N = 8;
  const data = new Uint8Array(N * N * 4).fill(160);
  const texture = new THREE.DataTexture(data, N, N);
  texture.magFilter = texture.minFilter = THREE.LinearFilter; texture.needsUpdate = true;
  const flames = meta.flames;
  const { lo, hi } = meta.box;
  const now = new Float32Array(flames.length + 1).fill(1); // the last one never moves: lamps
  const lights = meta.lights.filter((l) => l.group !== 'fire').map((l) => ({ ...l, of: flames.findIndex(({ p }) => Math.hypot(p[0] - l.p[0], p[1] - l.p[1], p[2] - l.p[2]) < 0.12) }));
  const share = Array.from({ length: N * N }, (_, i) => {
    const x = lo[0] + ((i % N) + 0.5) / N * (hi[0] - lo[0]); const z = lo[2] + (Math.floor(i / N) + 0.5) / N * (hi[2] - lo[2]);
    const all = lights.map((l) => ({ k: l.of < 0 ? flames.length : l.of, w: l.w / ((l.p[0] - x) ** 2 + (l.p[2] - z) ** 2 + 0.5) })).sort((a, b) => b.w - a.w).slice(0, 8);
    const sum = all.reduce((s, a) => s + a.w, 0) || 1;
    return all.map((a) => [a.k, a.w / sum]);
  });
  const update = (t, attr) => {
    for (let i = 0; i < flames.length; i++) {
      const p = flames[i].p;
      const seed = i * 3.1 + 5;
      const draught = Math.max(0, wave(t * 0.21, seed) - 0.62) * 2.2; // now and then one gutters
      if (flames[i].t) { now[i] = 1 + 0.20 * waver(t, seed, 3) - draught * 0.25; attr.setX(i, now[i]); continue; }
      now[i] = Math.max(0.25, 1 + 0.10 * waver(t, seed, 2.2) - draught * (0.35 + 0.3 * wave(t * 9, seed)) + 0.05 * wave(t * 0.6 + p[0], 3));
      attr.setX(i, now[i]);
    }
    attr.needsUpdate = true;
    share.forEach((s, i) => { let v = s.length ? 0 : 1; for (const [k, w] of s) v += now[k] * w; data[i * 4] = Math.min(255, v * 255 / 1.6); });
    texture.needsUpdate = true;
  };
  return { texture, update, now };
}
