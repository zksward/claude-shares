// Books that have come off the shelves: some drift, some flap about the roof like slow birds, one takes itself out and puts itself back.
import * as THREE from 'three';
import { apart } from './magic.js';
import { COMMON, FRAG, SURFACE, PROBE } from './glsl.js';

const TONES = [[.30, .07, .05], [.07, .13, .09], [.08, .09, .19], [.24, .13, .05], [.20, .04, .09], [.10, .16, .19], [.33, .30, .22]];
const COUNT = 25;

function bookShape() {
  // a = (side, along the leaf 0..1, up the page 0..1), b = (part, inside 0..1). Parts: 0 cover, 1 page face, 2 page edge, 3 spine, 4 a loose leaf.
  const a = [], b = [], idx = [];
  const sheet = (nu, f) => { const o = a.length / 3; for (let i = 0; i <= nu; i++) for (const v of [0, 1]) { const q = f(i / nu, v); a.push(...q[0]); b.push(...q[1]); } for (let i = 0; i < nu; i++) { const k = o + i * 2; idx.push(k, k + 2, k + 1, k + 1, k + 2, k + 3); } };
  for (const s of [-1, 1]) {
    sheet(8, (u, v) => [[s, u, v], [0, 0]]); sheet(8, (u, v) => [[s, u, v], [0, .06]]);
    sheet(12, (u, v) => [[s, u * .965, .02 + v * .96], [1, 1]]);
    sheet(1, (u, v) => [[s, .965, .02 + v * .96], [2, .06 + u * .94]]);
    for (const e of [.02, .98]) sheet(12, (u, v) => [[s, u * .965, e], [2, .06 + v * .94]]);
  }
  sheet(6, (u, v) => [[u * 2 - 1, 0, v], [3, 0]]);
  sheet(12, (u, v) => [[1, u * .96, .025 + v * .95], [4, 1]]);
  const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(a, 3)); g.setAttribute('part', new THREE.Float32BufferAttribute(b, 2)); g.setIndex(idx); return g;
}

export function floatingBooks(uniforms, shelves) {
  const geom = bookShape(), I = (n, size) => { const x = new THREE.InstancedBufferAttribute(new Float32Array(COUNT * size), size); x.setUsage(THREE.DynamicDrawUsage); geom.setAttribute(n, x); return x; };
  const iPos = I('iPos', 3), iQuat = I('iQuat', 4), iPose = I('iPose', 4), iSize = I('iSize', 4), iTone = I('iTone', 3); geom.instanceCount = COUNT;
  const mat = new THREE.ShaderMaterial({
    glslVersion: THREE.GLSL3, uniforms, side: THREE.DoubleSide,
    vertexShader: COMMON + PROBE + /* glsl */`
      in vec2 part; in vec3 iPos, iTone; in vec4 iQuat, iPose, iSize; // pose: wing angle, bend, loose leaf 0..1, art. size: width, height, thickness, glow
      out vec3 vP, vN, vTone, vWarm, vMoon; out vec2 vUv; flat out float vPart; out float vGlow, vIn;
      vec3 turn(vec4 q, vec3 v){ return v + 2. * cross(q.xyz, cross(q.xyz, v) + q.w * v); }
      vec3 shape(float s, float t, float up, float p, float inside){
        float th = iSize.z, open = iPose.x;
        float hinge = th * .5 * sin(clamp(open, 0., 1.57));
        if (p == 3.) return vec3(s * max(hinge, .002), -th * .22 * (1. - s * s) * sin(clamp(open, 0., 1.57)), (up - .5) * iSize.y);
        float w = iSize.x, a0 = open, side = s;
        if (p == 4.) { float f = iPose.z; a0 = mix(open, 3.14159 - open, f); side = 1.; float lift = sin(f * 3.14159); float a = a0 + (1. - 2. * f) * -.0 + lift * .55 * (.5 - t) * (f < .5 ? 1. : -1.); 
          vec2 q = vec2(cos(a), sin(a)) * t * w * .97; q += vec2(0., 1.) * th * .30 * (1. - t * .5) * sqrt(min(1., t * 8.)); return vec3(q.x, q.y + th * .04, (up - .5) * iSize.y); }
        float a = a0 + iPose.y * t * t; vec2 dir = vec2(cos(a), sin(a)); vec2 mid = vec2(cos(a0 + iPose.y * t * t * .4), sin(a0 + iPose.y * t * t * .4)) * t * w; vec2 inn = vec2(-dir.y, dir.x);
        float fat = th * .5 * inside * (p == 0. ? 1. : mix(sqrt(clamp(t * 9., 0.04, 1.)) * (1.12 - .35 * t), .92, smoothstep(.9, 1.5, open)));
        mid += inn * fat; return vec3(side * (hinge + mid.x), mid.y, (up - .5) * iSize.y);
      }
      void main(){
        float s = position.x, t = position.y, e = .02; vec3 q = shape(s, t, position.z, part.x, part.y), du, dv = vec3(0., 0., 1.);
        if (part.x == 3.) du = shape(s + e, t, position.z, 3., 0.) - shape(s - e, t, position.z, 3., 0.);
        else if (part.x == 2. && t > .964) du = vec3(0., 1., 0.);
        else du = shape(s, min(t + e, 1.), position.z, part.x, part.y) - shape(s, max(t - e, 0.), position.z, part.x, part.y);
        vec3 n = normalize(cross(dv, du)); if (part.x == 2. && t <= .964) n = vec3(0., 0., position.z < .5 ? -1. : 1.);
        if (part.x == 1. || part.x == 4.) n *= sign(n.y + .001 * sign(n.x) * -s) ; 
        vP = iPos + turn(iQuat, q); vN = turn(iQuat, n); vTone = iTone; vPart = part.x; vIn = part.y;
        if (part.x == 1.) vUv = vec2(.5 + s * .5 * t, position.z); else if (part.x == 4.) vUv = vec2(.5 + .5 * t, position.z); else if (part.x == 3.) vUv = vec2((mod(iPose.w, 8.) + .5 + s * .5) / 8., (floor(iPose.w / 8.) + position.z) / 4.); else vUv = vec2(t, position.z);
        vGlow = iSize.w;
        vec3 at = iPos + turn(iQuat, vec3(q.x, q.y + .05, q.z)); vWarm = probe(uProbe0, at, vN, TOP.x); vMoon = probe(uProbe1, at, vN, TOP.y);
        // light also soaks through a page from behind
        if (part.x == 1. || part.x == 4.) { vWarm += .35 * probe(uProbe0, at, -vN, TOP.x); vMoon += .35 * probe(uProbe1, at, -vN, TOP.y); }
        gl_Position = projectionMatrix * viewMatrix * uRoom * vec4(vP, 1.);
      }`,
    fragmentShader: FRAG + SURFACE + /* glsl */`
      in vec3 vP, vN, vTone, vWarm, vMoon; in vec2 vUv; flat in float vPart; in float vGlow, vIn; out vec4 frag;
      void main(){
        vec3 V = eyeAt() - vP; float dist = length(V); V /= dist; vec3 N = normalize(vN); if (dot(N, V) < 0. && vPart != 1. && vPart != 4.) N = -N;
        vec3 albedo; float gilt = 0., rough = .85;
        if (vPart == 1. || vPart == 4.) albedo = pow(texture(uCol, vec3(vUv, 13.)).rgb, vec3(2.2)) * vec3(.80, .85, 1.02);
        else if (vPart == 2.) albedo = vec3(.42, .33, .20) * (.72 + .28 * step(.5, fract(vIn * 14.)));
        else if (vPart == 3.) { vec3 t = pow(texture(uCol, vec3(vUv, 12.)).rgb, vec3(2.2)); vec4 q = texture(uNrm, vec3(vUv, 12.)); gilt = q.a; albedo = mix(t * vTone * 2.6, t, gilt); rough = q.b; }
        else { float l = texture(uCol, vec3(vUv * vec2(.8, 1.2), 5.)).g; l = pow(l, 2.2); albedo = vTone * l * 2.2; rough = .5; vec2 e = min(vUv, 1. - vUv) * vec2(.8, 1.2); float d = min(e.x, e.y);
          gilt = smoothstep(.006, .002, abs(d - .06)) + smoothstep(.004, .001, abs(d - .075)); vec2 c = (vUv - .5) * vec2(.8, 1.2); float r = length(c), an = atan(c.y, c.x); gilt += smoothstep(.007, .002, abs(r - .12 - .035 * cos(an * 8.))) + smoothstep(.006, .002, abs(r - .05)); gilt = min(gilt, 1.) * .85; albedo = mix(albedo, vec3(.60, .36, .12), gilt); rough = mix(rough, .3, gilt); }
        vec3 light = vWarm * uWarm * flicker(vP) + vMoon * uSky;
        vec3 c = albedo * (light + flies(vP, N) + vGlow * vec3(1., .62, .25)); vec3 f0 = mix(vec3(.04), albedo, gilt);
        if (vPart != 1. && vPart != 4.) c += mirror(vP, reflect(-V, N), rough) * fresnel(f0, rough, max(dot(N, V), 0.)) * uEnvOn;
        frag = finish(c, dist, 1.);
      }`,
  });
  const mesh = new THREE.Mesh(geom, mat); mesh.frustumCulled = false; mesh.name = 'floating'; mesh.renderOrder = -20;
  const rnd = (() => { let s = 77; return () => (s = (s * 16807) % 2147483647) / 2147483647; })();
  const all = Array.from({ length: COUNT }, (_, i) => ({ kind: i === 0 ? 'shelver' : i < 10 ? 'bird' : 'drift', r: Array.from({ length: 8 }, rnd), p: new THREE.Vector3(), q: new THREE.Quaternion(), open: 1.2, bend: 0, leaf: 0, glow: 0, tone: TONES[i % TONES.length], art: Math.floor(rnd() * 32), w: .13 + rnd() * .05, h: .20 + rnd() * .08, th: .025 + rnd() * .03 }));
  const e = new THREE.Euler(), v = new THREE.Vector3(), X = new THREE.Vector3(), Y = new THREE.Vector3(), Z = new THREE.Vector3(), m4 = new THREE.Matrix4(), qa = new THREE.Quaternion(), qb = new THREE.Quaternion();
  const smooth = (x) => { x = Math.min(1, Math.max(0, x)); return x * x * (3 - 2 * x); };

  function bird(b, t) {
    const [r0, r1, r2, r3, r4] = b.r, sp = .055 + r0 * .035, a = t * sp * Math.PI * 2 + r1 * 6.28, rx = .9 + r2 * .55, rz = 3 + r3 * 3.2, cz = -6.5;
    const at = (a, o) => o.set(Math.sin(a) * rx, 4.15 + r4 * 1.25 + .25 * Math.sin(a * 2 + r0 * 9), cz + Math.cos(a) * rz);
    at(a, b.p); at(a + .02, v).sub(b.p).normalize(); Z.copy(v).negate(); Y.set(-Math.cos(a) * 0 - Math.sin(a) * .35, 1, 0); X.crossVectors(Y, Z).normalize(); Y.crossVectors(Z, X); b.q.setFromRotationMatrix(m4.makeBasis(X, Y, Z));
    const glide = smooth(Math.sin(t * .31 + r1 * 20) * 1.5 + .4), f = t * (6.2 + r2 * 1.5) + r3 * 9; b.open = .16 + (1 - glide) * .55 * Math.sin(f) + .04 * Math.sin(t + r2); b.bend = -(1 - glide) * .55 * Math.cos(f) - .12; b.p.y += (1 - glide) * .035 * -Math.sin(f);
  }
  function drift(b, t) {
    const [r0, r1, r2, r3, r4, r5, r6] = b.r; const s = r0 < .5 ? -1 : 1;
    b.p.set(s * (.62 + r1 * .85) + .12 * Math.sin(t * .11 + r2 * 9), 1.75 + r3 * 1.75 + .09 * Math.sin(t * (.35 + r4 * .2) + r5 * 9), -(1.7 + r6 * 9.5) + .16 * Math.sin(t * .09 + r1 * 12));
    e.set(.35 * Math.sin(t * .13 + r1 * 8) + (r2 - .5) * 1.2, t * (.04 + r3 * .07) * s + r4 * 6.28, .5 * Math.sin(t * .1 + r5 * 7)); b.q.setFromEuler(e);
    const wake = smooth(Math.sin(t * .17 + r5 * 30) * 2 - .6); b.open = 1.5 - wake * (1.15 + r2 * .15); b.bend = wake * -.1; const p = (t * .22 + r4 * 5) % 1; b.leaf = wake > .8 ? smooth(p * 1.6) : 0;
  }
  // One book at a time leaves its place on a shelf, wanders over for a look at you, and goes home.
  const trip = { t: -1, book: null, next: 3 };
  function shelver(b, t, dt, view) {
    if (trip.t < 0) {
      b.w = 0; trip.next -= dt; if (trip.next > 0) return;
      for (let k = 0; k < 400; k++) { const c = shelves.at(Math.floor(rnd() * shelves.count)); v.copy(c.p).sub(view.position); const d = v.length(); if (d > 1.3 && d < 4.2 && c.p.y > .9 && c.p.y < 2.6 && Math.abs(c.p.x) < 3.6 && c.t > .026 && v.dot(view.forward) > d * .45 && c.s * v.z < -.4) { trip.book = c; break; } }
      if (!trip.book) { trip.next = 1; return; }
      trip.t = 0; const c = trip.book; Object.assign(b, { w: c.d, h: c.h, th: c.t, tone: c.tone, art: c.art }); shelves.show(c.i, false);
      trip.home = new THREE.Vector3(c.p.x + c.t / 2 * c.s, c.p.y + c.h / 2, c.p.z); Y.set(0, 0, -c.s); Z.set(0, -1, 0); X.crossVectors(Y, Z); trip.q = new THREE.Quaternion().setFromRotationMatrix(m4.makeBasis(X, Y, Z));
      trip.out = trip.home.clone().add(new THREE.Vector3(0, .03, c.s * .34)); trip.far = view.position.clone().addScaledVector(view.forward, 1.9).addScaledVector(X.set(-view.forward.z, 0, view.forward.x).normalize(), v.dot(X) > 0 ? 1.15 : -1.15); trip.far.y += .3;
    }
    trip.t += dt; const T = 26, u = trip.t < T / 2 ? trip.t : T - trip.t; // the way back is the way out, reversed
    const a = smooth(u / 2.2), f = smooth((u - 2) / 6.5); b.p.lerpVectors(trip.home, trip.out, a); v.copy(trip.out).lerp(trip.far, .5); v.y += .45; X.copy(b.p).lerp(v, f); Y.copy(v).lerp(trip.far, f); b.p.lerpVectors(X, Y, f); b.p.y += .03 * f * Math.sin(t * .9);
    qa.copy(trip.q); Y.copy(view.position).sub(b.p).normalize(); Z.set(0, 1, 0); X.crossVectors(Z, Y).normalize(); Z.crossVectors(X, Y); qb.setFromRotationMatrix(m4.makeBasis(X, Y, Z)); b.q.slerpQuaternions(qa, qb, f);
    const o = smooth((u - 6.5) / 3); b.open = 1.56 - o * 1.25; b.leaf = o > .95 ? smooth(((u * .35) % 1) * 1.5) : 0; b.glow = .012 * smooth((u - 1) / 2);
    if (trip.t >= T) { shelves.show(trip.book.i, true, trip.book.h); trip.book = null; trip.t = -1; trip.next = 5 + rnd() * 6; b.w = 0; }
  }
  function update(t, dt, view, on) {
    if (!on) return;
    for (const b of all) {
      if (b.kind === 'bird') bird(b, t); else if (b.kind === 'shelver') shelver(b, t, dt, view); else { drift(b, t); apart(b.p, view.position, 2); }
    }
    all.forEach((b, i) => { iPos.setXYZ(i, b.p.x, b.p.y, b.p.z); iQuat.setXYZW(i, b.q.x, b.q.y, b.q.z, b.q.w); iPose.setXYZW(i, b.open, b.bend, b.leaf, b.art); const k = b.w ? 1 : 0; iSize.setXYZW(i, b.w, b.h * k, b.th * k, b.glow); iTone.setXYZ(i, ...b.tone); });
    for (const x of [iPos, iQuat, iPose, iSize, iTone]) x.needsUpdate = true;
  }
  return { object: mesh, update };
}
