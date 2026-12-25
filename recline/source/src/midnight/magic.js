// The small living things in the room: flames, fireflies, dust, moonbeams, and the night outside.
import * as THREE from 'three';
import { COMMON, FRAG } from './glsl.js';

// Nothing here is marked transparent, or three.js would draw it after the page and over the words.
export const MOON = new THREE.Vector3(.7767, .5878, -.2265).normalize();
/** Keeps a wanderer from coming between the reader and the page. */
export function apart(p, eye, far) { const d = p.distanceTo(eye); if (d < far && d > .001) p.sub(eye).multiplyScalar(far / d).add(eye); return p; }
const add = (o) => new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, ...o });

export function flames(lights, uniforms) {
  const g = new THREE.InstancedBufferGeometry(); const P = [], U = [], idx = [];
  for (let k = 0; k < 2; k++) { const o = P.length / 3; for (const [x, y] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { P.push(x, y, k); U.push(x, y); } idx.push(o, o + 1, o + 2, o, o + 2, o + 3); }
  g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); g.setIndex(idx);
  g.setAttribute('iAt', new THREE.InstancedBufferAttribute(new Float32Array(lights.flatMap((l) => [...l.p, l.w])), 4)); g.instanceCount = lights.length;
  const m = new THREE.Mesh(g, add({ uniforms, vertexShader: COMMON + /* glsl */`
    in vec4 iAt; out vec2 vUv; flat out float vHalo, vW, vPhase; out float vDist;
    void main(){ vUv = uv; vHalo = position.z; vW = iAt.w; vPhase = iAt.x * 17. + iAt.z * 5.; vec3 c = iAt.xyz; vec3 V = eyeAt() - c; vDist = length(V); V /= vDist;
      vec3 right = normalize(cross(vec3(0., 1., 0.), V)), up = vHalo > .5 ? cross(V, right) : vec3(0., 1., 0.); float big = iAt.w > 20. ? 1.9 : iAt.w > 5. ? 1.3 : 1.;
      vec2 s = vHalo > .5 ? vec2(.17 * big + .08) : vec2(.017, .030) * big; if (vHalo > .5) c += V * .05; else c.y += .004;
      gl_Position = projectionMatrix * viewMatrix * uRoom * vec4(c + right * position.x * s.x + up * position.y * s.y, 1.); }`,
    fragmentShader: FRAG + /* glsl */`
    in vec2 vUv; flat in float vHalo, vW, vPhase; in float vDist; out vec4 frag;
    void main(){ float br = .88 + .12 * sin(uTime * 9.1 + vPhase) * sin(uTime * 3.7 + vPhase * 2.); vec3 c;
      if (vHalo > .5) { float r = length(vUv); float f = max(0., 1. - r); c = vec3(1., .42, .12) * (f * f * f * .035 + f * f * f * f * f * f * .10) * br; }
      else { float y = vUv.y * .5 + .5; float sway = (sin(uTime * 2.3 + vPhase) * .22 + sin(uTime * 7.1 + vPhase * 3.) * .08) * y * y; float x = (vUv.x - sway) ; float w = .62 * sqrt(max(y, 0.)) * pow(max(0., 1. - y), .62) * 1.65; float d = abs(x) / max(w, .001);
        float a = smoothstep(1., .55, d) * smoothstep(0., .06, y) * smoothstep(1., .9, y); vec3 hot = mix(vec3(.10, .2, .9) * .5, mix(vec3(1., .60, .22), vec3(1., .30, .05), smoothstep(.45, 1., y)), smoothstep(.02, .28, y)); hot = mix(hot, vec3(1., .80, .48), smoothstep(.8, .0, d) * smoothstep(.12, .4, y) * .8); c = hot * a * 1.9 * br; }
      if (uLinear > .5) { frag = vec4(vHalo > .5 ? vec3(0.) : c * 3., 0.); return; }
      frag = vec4(c * uFade, 0.); }` }));
  m.frustumCulled = false; m.renderOrder = -15; m.name = 'flames'; return m;
}

export function fireflies(uniforms, n = 46) {
  const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
  const at = new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4); at.setUsage(THREE.DynamicDrawUsage); g.setAttribute('iAt', at); g.instanceCount = n;
  const mesh = new THREE.Mesh(g, add({ uniforms, vertexShader: COMMON + /* glsl */`
    in vec4 iAt; out vec2 vUv; flat out float vB;
    void main(){ vUv = position.xy; vB = iAt.w; vec4 c = viewMatrix * uRoom * vec4(iAt.xyz, 1.); float s = max(.042, -c.z * .013); c.xy += position.xy * s; gl_Position = projectionMatrix * c; }`,
    fragmentShader: FRAG + /* glsl */`
    in vec2 vUv; flat in float vB; out vec4 frag; void main(){ float r = length(vUv), f = max(0., 1. - r); vec3 c = vec3(.55, 1., .16) * (f * f * f * .8) + vec3(1., 1., .7) * smoothstep(.26, .08, r) * 1.5; frag = vec4(c * vB * uFade, 0.); }` }));
  mesh.frustumCulled = false; mesh.renderOrder = -14; mesh.name = 'fireflies';
  const bugs = Array.from({ length: n }, (_, i) => { const r = (k) => { const x = Math.sin(i * 127.1 + k * 311.7) * 43758.5453; return x - Math.floor(x); }; return { r: Array.from({ length: 9 }, (_, k) => r(k)), p: new THREE.Vector3() }; });
  const gain = { value: 1 }; const w = new THREE.Vector3(); const lit = uniforms.uFly.value;
  function update(t, dt, view, on) {
    if (!on) { for (const u of lit) u.w = 0; return; }
    bugs.forEach((b, i) => {
      const [a, c, d, e, f, g2, h] = b.r; const s = .10 + a * .12;
      w.set((c - .5) * 3 + .8 * Math.sin(t * s * 1.3 + d * 9) + .3 * Math.sin(t * s * 3.1 + e * 9), .35 + e * 2.3 + .35 * Math.sin(t * s * 1.9 + f * 9), .8 - d * 12 + .9 * Math.cos(t * s + g2 * 9) + .25 * Math.sin(t * s * 4.3 + h * 9));
      apart(w, view.position, 1.7); b.p.copy(w); const blink = Math.pow(.5 + .5 * Math.sin(t * (.5 + f * .7) + h * 20), 2.2); b.b = blink; at.setXYZW(i, w.x, w.y, w.z, blink);
    });
    at.needsUpdate = true;
    // The six nearest really light what they pass.
    const near = [...bugs].sort((p, q) => p.p.distanceToSquared(view.position) - q.p.distanceToSquared(view.position)).slice(0, 6);
    near.forEach((b, i) => { const edge = Math.min(1, Math.max(0, (7 - b.p.distanceTo(view.position)) / 2)); lit[i].set(b.p.x, b.p.y, b.p.z, .0034 * gain.value * b.b * edge); });
  }
  return { object: mesh, update, gain };
}

export function dust(uniforms, n = 420) {
  const g = new THREE.BufferGeometry(); const p = new Float32Array(n * 3); for (let i = 0; i < n * 3; i++) { const x = Math.sin(i * 91.7) * 47453.5453; p[i] = x - Math.floor(x); } g.setAttribute('position', new THREE.BufferAttribute(p, 3));
  const m = new THREE.Points(g, add({ uniforms, vertexShader: COMMON + /* glsl */`
    out float vA; void main(){ vec3 q = position + vec3(sin(uTime * .05 + position.y * 40.) * .03, -uTime * .0035 * (.4 + position.x), cos(uTime * .04 + position.x * 50.) * .02); q = fract(q); vec3 P = vec3((q.x - .5) * 5., q.y * 3.6 + .1, 2.5 - q.z * 11.); vec4 c = viewMatrix * uRoom * vec4(P, 1.); float z = -c.z;
      vA = smoothstep(.25, .7, z) * smoothstep(9., 3., z) * (.4 + .6 * sin(uTime * .8 + position.z * 90.) * sin(uTime * .8 + position.z * 90.)); gl_Position = projectionMatrix * c; gl_PointSize = clamp(5.5 / z, 1.5, 7.); }`,
    fragmentShader: FRAG + /* glsl */`in float vA; out vec4 frag; void main(){ float r = length(gl_PointCoord - .5) * 2.; frag = vec4((uWarm * vec3(.9, .55, .28) * .06 + uSky * vec3(.35, .5, .9) * .06) * vA * smoothstep(1., .2, r) * uFade, 0.); }` }));
  m.frustumCulled = false; m.renderOrder = -16; m.name = 'dust'; return m;
}

export function moonbeams(paneList, uniforms) {
  const P = [], U = [], N = [], idx = []; const SHEETS = 6;
  for (const pane of paneList) {
    const xs = pane.map((p) => p[0]); if (Math.min(...xs) < 4) continue;
    const z0 = Math.min(...pane.map((p) => p[2])), z1 = Math.max(...pane.map((p) => p[2])), y0 = Math.min(...pane.map((p) => p[1])), y1 = Math.max(...pane.map((p) => p[1]));
    for (let i = 0; i < SHEETS; i++) {
      const f = (i + .5) / SHEETS, z = z0 + (z1 - z0) * f, top = y0 + (y1 - y0) * (1 - .62 * Math.abs(f * 2 - 1) ** 1.7), o = P.length / 3, L = 9;
      for (const [k, y] of [[0, y0], [1, top]]) for (const d of [0, L]) { P.push(4.75 - MOON.x * d, y - MOON.y * d - .28, z - MOON.z * d); U.push(d / L, k, i + z * 3); }
      idx.push(o, o + 1, o + 2, o + 1, o + 3, o + 2);
    }
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uvw', new THREE.Float32BufferAttribute(U, 3)); g.setIndex(idx); void N;
  const strength = { value: 1 }; const n = new THREE.Vector3(MOON.y, -MOON.x, 0).normalize(); const face = new THREE.Vector3().crossVectors(MOON, n).normalize();
  const m = new THREE.Mesh(g, add({ side: THREE.DoubleSide, uniforms: { ...uniforms, uBeam: strength, uFace: { value: face } }, vertexShader: COMMON + 'in vec3 uvw; out vec3 vU, vP; void main(){ vU = uvw; vP = position; gl_Position = projectionMatrix * viewMatrix * uRoom * vec4(position, 1.); }',
    fragmentShader: FRAG + /* glsl */`in vec3 vU, vP; uniform float uBeam; uniform vec3 uFace; out vec4 frag;
    void main(){ if (uLinear > .5) discard; vec3 V = normalize(eyeAt() - vP); float d = distance(eyeAt(), vP); float side = abs(dot(V, uFace));
      float edge = smoothstep(0., .22, vU.y) * smoothstep(1., .72, vU.y); float mote = .65 + .7 * vnoise(vec2(vU.x * 14. - uTime * .02, vU.y * 4. + vU.z * 7. + uTime * .03)); float bars = .86 + .14 * sin(vU.y * 26.);
      float a = edge * mote * bars * smoothstep(1., .25, vU.x) * smoothstep(.05, .5, side) * smoothstep(.15, 1.1, d); frag = vec4(uSky * vec3(.36, .50, .80) * a * uBeam * uFade * .03, 0.); }` }));
  m.frustumCulled = false; m.renderOrder = -17; m.userData.strength = strength; m.name = 'beams'; return m;
}

export function sky(uniforms) {
  const m = new THREE.Mesh(new THREE.SphereGeometry(70, 40, 24), new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, side: THREE.BackSide, depthWrite: false, uniforms: { ...uniforms, uMoon: { value: MOON } },
    vertexShader: COMMON + 'out vec3 vD; void main(){ vD = position; gl_Position = projectionMatrix * viewMatrix * uRoom * vec4(position + vec3(0., 1.6, -6.), 1.); }',
    fragmentShader: FRAG + /* glsl */`in vec3 vD; uniform vec3 uMoon; out vec4 frag;
    void main(){ vec3 d = normalize(vD); float h = d.y, m = dot(d, uMoon), az = atan(d.x, -d.z); vec3 c = mix(vec3(.070, .105, .19), vec3(.014, .026, .070), smoothstep(-.05, .6, h));
      vec2 q = d.xz / (h + .25) * 1.6 + vec2(uTime * .004, 0.); float cl = smoothstep(.42, .85, vnoise(q * 1.7) * .55 + vnoise(q * 3.9 + 7.) * .3 + vnoise(q * 9.) * .15);
      vec2 s = vec2(az * 60., h * 70.); vec2 id = floor(s); float st = step(.965, hash(id)) * smoothstep(.40, .0, length(fract(s) - .5 - .3 * (hash(id + 3.) - .5))) * (.6 + .4 * sin(uTime * (1. + hash(id + 5.) * 2.) + hash(id) * 40.)); c += st * (1. - cl) * vec3(.5, .55, .7) * smoothstep(.0, .3, h);
      c = mix(c, vec3(.06, .085, .15) + vec3(.35, .42, .5) * pow(max(m, 0.), 10.) * .5, cl * .75); c += vec3(.35, .45, .65) * (pow(max(m, 0.), 60.) * .25 + pow(max(m, 0.), 900.) * .5); c = mix(c, vec3(1.7, 1.75, 1.7) * (.8 + .2 * vnoise(d.yz * 60.)), smoothstep(.99955, .9997, m));
      float hill = .075 + .035 * sin(az * 3. + 1.) + .02 * sin(az * 7. + 2.) + .012 * vnoise(vec2(az * 60., 1.)); float near = .03 + .03 * sin(az * 4.) + .03 * vnoise(vec2(az * 26., 3.)) + .012 * vnoise(vec2(az * 140., 5.));
      c = mix(c, vec3(.022, .034, .062), smoothstep(.004, -.004, h - hill)); c = mix(c, vec3(.006, .010, .018), smoothstep(.003, -.003, h - near));
      frag = finish(c * (.35 + .65 * uSky.b) * (uLinear > .5 ? .5 : .22), 0., 1.); }` }));
  m.frustumCulled = false; m.renderOrder = -19; m.name = 'sky'; return m;
}

export function panes(list, uniforms) {
  const P = [], idx = []; for (const p of list) { const o = P.length / 3; for (const q of p) P.push(...q); for (const t of THREE.ShapeUtils.triangulateShape(p.map((q) => new THREE.Vector2(Math.abs(p[0][0]) > 4 && Math.abs(p[0][0] - p[1][0]) < .3 ? q[2] : q[0], q[1])), [])) idx.push(...t.map((k) => k + o)); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(idx);
  const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor, uniforms, vertexShader: COMMON + 'out vec3 vP; void main(){ vP = position; gl_Position = projectionMatrix * viewMatrix * uRoom * vec4(position, 1.); }',
    fragmentShader: FRAG + /* glsl */`in vec3 vP; out vec4 frag; void main(){ if (uLinear > .5) discard; float u = (abs(vP.x) > 4.6 ? vP.z : vP.x) / .15, w = vP.y / .2175; vec2 id = floor(vec2(w + u, w - u)); float r = hash(id), k = hash(id + 9.) * .6 + .2;
      vec3 c = uSky * mix(vec3(.05, .085, .12), vec3(.075, .095, .085), r) * (.35 + .9 * k * vnoise(vP.yz * 9. + vP.x * 7.)); frag = finish(c * .28, 0., 1.); frag.a = .30 + .35 * k * r; }` }));
  m.renderOrder = -18; m.name = 'panes'; return m;
}
