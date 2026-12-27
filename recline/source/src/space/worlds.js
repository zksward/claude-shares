// The heavens: stars, nebulae and the sun, and every world that goes by. The pictures come from scripts/places/asteroid3d/worlds*.py.
import * as THREE from 'three';
import { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
import { add, noiseTexture, own } from '../manor/fire.js';
import { SPACE } from './glsl.js';

// Drawn in this order, all between -20 and -13: solid worlds, then the sky behind them, then stars, then whatever only adds light.
const SOLID = -18.6; const SKY = -18.4; const STARS = -18.3; const CARD = -18.2; const AIRS = -18.15; const RING = -18.1; const GLOW = -18;
const WIDTH = 4096; // of the big maps

const PLACE = SPACE.split('vec3 finishSpace')[0]; // for vertex shaders, which have no last step
const VIEW = /* glsl */`
vec3 eyeAt(){ return (uUnroom * vec4(cameraPosition, 1.)).xyz; }
vec3 colour(vec3 c){ return c * (c * (c * .305306 + .682171) + .012523); }
float lum(vec3 c){ return dot(c, vec3(.3, .5, .2)); }
// Light that is only added on top. Kept as it is while a mirror is being filled.
vec4 glow(vec3 c){ return vec4(uLinear > .5 ? c * c : (1. - exp(-c * uExposure)) * uFade, 0.); }
`;

// ---- Backdrop ----
// How each backdrop is shown: strength of the picture, of the stars; the sun's strength and colour, its streamers.
const LOOKS = {
  deep: { sky: 1.15, stars: .8, sun: 1, tint: [1, .95, .86], ray: .35 },
  rose: { sky: 1.02, stars: .7, sun: .9, tint: [1, .84, .70], ray: .3 },
  teal: { sky: .95, stars: .5, sun: .6, tint: [.86, .97, 1], ray: .2 },
  storm: { sky: 1.1, stars: .45, sun: .35, tint: [.84, .82, 1], ray: .15 },
  gold: { sky: 1.25, stars: .3, sun: 1.5, tint: [1, .83, .55], ray: 1 },
  ice: { sky: 1.25, stars: .9, sun: 1.1, tint: [.90, .97, 1], ray: .5 },
};

const FAR = 'gl_Position.z = gl_Position.w * .999999;'; // as far away as can be: whatever stands in front hides it

function backdrop(read, u) {
  const cube = () => ({ value: null });
  const dark = new THREE.CubeTexture(); // until the first picture is there
  dark.images = Array.from({ length: 6 }, () => new THREE.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1)); dark.needsUpdate = true;
  const mine = { ...u, uSkyA: cube(), uSkyB: cube(), uBolt: cube(), uTurn: { value: 1 }, uGain: { value: new THREE.Vector2(0, 0) }, uFlash: { value: new THREE.Vector4(0, .3, -1, 0) }, uStars: { value: 0 }, uPixel: { value: 1000 }, uSunLit: { value: new THREE.Vector4(1, .95, .86, 1) }, uRay: { value: .3 } };
  mine.uSkyA.value = mine.uSkyB.value = mine.uBolt.value = dark;
  const group = new THREE.Group(); group.name = 'sky';

  const box = new THREE.BoxGeometry(200, 200, 200);
  const sky = own(new THREE.Mesh(box, new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, side: THREE.BackSide, depthWrite: false, uniforms: mine,
    vertexShader: PLACE + `out vec3 vD; void main(){ vD = position; gl_Position = projectionMatrix * vec4(mat3(viewMatrix) * (position * mat3(uUnroom)), 1.); ${FAR} }`,
    fragmentShader: SPACE + VIEW + /* glsl */`
    in vec3 vD; out vec4 frag; uniform samplerCube uSkyA, uSkyB, uBolt; uniform float uTurn; uniform vec2 uGain; uniform vec4 uFlash;
    void main(){ // the pictures hold square roots of light
      vec3 b = texture(uSkyB, vD).rgb, c = b * b * uGain.y * uTurn; if (uTurn < 1.) { vec3 a = texture(uSkyA, vD).rgb; c += a * a * uGain.x * (1. - uTurn); }
      if (uFlash.w > 0.) { float f = texture(uBolt, vD).r; c += vec3(.62, .60, 1.) * f * f * uFlash.w * 1.6 * exp((dot(normalize(vD), uFlash.xyz) - 1.) * 9.); }
      frag = vec4(finishSpace(c), 1.); }` })), 'backdrop', SKY);

  const stars = own(new THREE.Points(new THREE.BufferGeometry(), add({ uniforms: mine,
    vertexShader: PLACE + /* glsl */`
    in vec4 star; out vec3 vC; uniform float uStars, uPixel; in vec3 tint;
    void main(){ vec3 d = position; gl_Position = projectionMatrix * vec4(mat3(viewMatrix) * (d * mat3(uUnroom)) * 100., 1.); ${FAR}
      // Never smaller than a soft disc of a few pixels, or it would sparkle as the head moves; what makes a star bright is light first, then size.
      float light = star.x, wide = 2.5 + 6.4 * pow(light, .38); gl_PointSize = max(wide, wide * uPixel / 1100.); vC = tint * min(1.35, .10 + 1.9 * pow(light, .42)) * uStars; }`,
    fragmentShader: SPACE + VIEW + 'in vec3 vC; out vec4 frag; void main(){ vec2 p = gl_PointCoord * 2. - 1.; float r = dot(p, p); if (r > 1.) discard; float f = exp(-r * 5.) * (1. - r); frag = glow(vC * f * 1.8 + f * f * f * lum(vC) * .8); }' })), 'stars', STARS);
  stars.material.uniforms = mine;
  const now = new THREE.Vector4();
  stars.onBeforeRender = (r, _, camera) => { const v = r.getRenderTarget() ?? r.getCurrentViewport(now); mine.uPixel.value = (v.height ?? v.w) * camera.projectionMatrix.elements[5] / 2; };

  const sun = own(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), add({ uniforms: mine, side: THREE.DoubleSide,
    vertexShader: PLACE + /* glsl */`
    out vec2 vQ; void main(){ vQ = position.xy * .62; vec3 x = normalize(cross(vec3(0., 1., 0.), uSunDir)), y = cross(uSunDir, x), d = uSunDir + x * vQ.x + y * vQ.y;
      gl_Position = projectionMatrix * vec4(mat3(viewMatrix) * (d * mat3(uUnroom)) * 100., 1.); ${FAR} }`,
    fragmentShader: SPACE + VIEW + /* glsl */`
    in vec2 vQ; out vec4 frag; uniform vec4 uSunLit; uniform float uRay; uniform sampler2D uGrain;
    void main(){ float r = length(vQ), a = atan(vQ.y, vQ.x) / 6.2831853, edge = 1. - smoothstep(.15, .62, r);
      // Streamers: long soft petals with finer threads in them, drifting very slowly.
      float n = texture(uGrain, vec2(a, r * .35 - uTime * .0006)).r * .6 + texture(uGrain, vec2(a * 3., r * .8 - uTime * .0011)).g * .4, s = smoothstep(.38, .72, n);
      float disc = 1. - smoothstep(.0145, .0165, r), q = r / .016; // a little larger than the sun from the earth
      vec3 warm = uSunLit.rgb * uSunLit.rgb; vec3 c = mix(vec3(1.), uSunLit.rgb, .5) * disc * 9. * min(uSunLit.w, 1.);
      c += (uSunLit.rgb * 3.4 / (1. + q * q * .45) + warm * .55 / (1. + q * q * .030) + warm * .055 / (1. + q * .25)) * uSunLit.w * edge;
      c += warm * s * uRay * .55 * uSunLit.w * exp(-r * 7.5) * smoothstep(.012, .05, r) * edge;
      frag = glow(c); }` })), 'sun', GLOW);
  group.add(sky, stars, sun);

  read.bytes('stars.bin').then((buf) => {
    const v = new Int16Array(buf); const n = v.length / 4; const at = new Float32Array(n * 3); const light = new Float32Array(n); const tint = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) {
      for (let k = 0; k < 3; k++) at[i * 3 + k] = v[i * 4 + k] / 32767;
      light[i] = 2.512 ** -((v[i * 4 + 3] & 255) / 25.5 - 2 + .5);
      const c = heat(2500 + (v[i * 4 + 3] >> 8) / 127 * 27500); for (let k = 0; k < 3; k++) tint[i * 3 + k] = c[k];
    }
    const g = stars.geometry; g.setAttribute('position', new THREE.BufferAttribute(at, 3)); g.setAttribute('star', new THREE.BufferAttribute(light, 1)); g.setAttribute('tint', new THREE.BufferAttribute(tint, 3));
  });

  let look = null; let since = null; let wait = Promise.resolve();
  sky.onBeforeRender = () => { // one picture melts into the next
    if (since === null) return;
    const k = Math.min(1, (performance.now() - since) / 2500); mine.uTurn.value = k * k * (3 - 2 * k);
    if (k === 1) { since = null; if (mine.uSkyA.value !== dark) mine.uSkyA.value.dispose(); mine.uSkyA.value = dark; }
  };
  /** m: { look, flash: 0..1, flashAt: Vector3 in the room } and, if wanted, sky, stars, sun, ray, tint to replace the look's own. `m.cut` skips the slow change. Resolves when the picture is up. */
  group.mood = (m) => {
    const L = { ...LOOKS[m.look ?? look ?? 'deep'], ...m };
    mine.uStars.value = L.stars; mine.uSunLit.value.set(...L.tint, L.sun); mine.uRay.value = L.ray; mine.uFlash.value.w = L.flash ?? 0;
    if (L.flashAt) { const { x, y, z } = L.flashAt; const q = 1 / Math.hypot(x, y, z); mine.uFlash.value.set(x * q, y * q, z * q, L.flash ?? 0); }
    if ((m.look ?? look) === look && look) { mine.uGain.value.y = L.sky; return wait; }
    const mineNow = look = m.look ?? 'deep';
    wait = Promise.all([read.cube(`${look}.webp`), look === 'storm' && mine.uBolt.value === dark && read.cube('flash.webp', true)]).then(([t, bolt]) => {
      if (bolt) mine.uBolt.value = bolt;
      if (look !== mineNow) { t.dispose(); return; }
      if (mine.uSkyA.value !== dark) mine.uSkyA.value.dispose();
      mine.uSkyA.value = mine.uSkyB.value; mine.uGain.value.x = mine.uGain.value.y; mine.uSkyB.value = t; mine.uGain.value.y = L.sky; mine.uTurn.value = 0; since = m.cut ? -1e9 : performance.now();
    });
    return wait;
  };
  /** When the headset can't keep up: only the brighter half of the stars. */
  const ease = (level) => stars.geometry.setDrawRange(0, level > 0 ? 12000 : Infinity);
  return { group, uniforms: mine, ease };
}

/** The colour of something glowing at t kelvin, brightest channel 1, a little richer than the eye would see. */
function heat(t) {
  const x = t / 100; const c = x <= 66 ? [255, 99.47 * Math.log(x) - 161.12, x <= 19 ? 0 : 138.52 * Math.log(x - 10) - 305.04] : [329.7 * (x - 60) ** -.1332, 288.12 * (x - 60) ** -.0755, 255];
  return c.map((v) => (Math.min(255, Math.max(0, v)) / 255) ** 1.6);
}

// ---- Round worlds ----
const GLOBE_V = PLACE + /* glsl */`
uniform float uFlat; uniform mat3 uIn; out vec3 vP, vN, vO, vA, vQ; out vec2 vUv;
void main(){ vec3 p = position * vec3(1., uFlat, 1.); mat3 m = mat3(uUnroom) * mat3(modelMatrix); vec4 w = modelMatrix * vec4(p, 1.);
  vP = (uUnroom * w).xyz; vN = m * (normal / vec3(1., uFlat, 1.)); vO = p; vA = m * vec3(0., 1., 0.); vQ = uIn * (m * p) / length(m[0]); vUv = uv; gl_Position = projectionMatrix * viewMatrix * w; }`;

// Compiled per kind: SLOPES (relief), GREY (one channel, coloured by a ramp from dark to bright), EARTH, GAS, RINGED, HAZE (nothing but haze).
const GLOBE_F = SPACE + VIEW + /* glsl */`
in vec3 vP, vN, vO, vA, vQ; in vec2 vUv; out vec4 frag; // vQ: the place on the globe in axes that do not spin with it
uniform sampler2D uMap, uHue, uRamp, uMore, uCloud, uGrain; uniform vec4 uPole; uniform vec3 uL, uTintA, uTintB, uAir; uniform vec4 uHow; uniform float uFlat, uTexels, uDrift, uNight; // uHow: air on the disc, darkening of the limb, relief, brightness
#ifdef RINGED
uniform sampler2D uRing; uniform mat3 uIn; uniform vec4 uRingAt;
#endif
void main(){
  vec3 N = normalize(vN), A = normalize(vA), V = normalize(eyeAt() - vP), L = uL, G = N; float mu = max(dot(N, V), 0.), l = dot(N, L);
  vec3 E = normalize(cross(A, N) + 1e-5), S = cross(N, E);
  // Close up, where the map runs out, a grain of its own carries on.
  vec2 fw = fwidth(vUv * vec2(1., .5)) * uTexels; float close = smoothstep(.9, .3, max(fw.x, fw.y)) * smoothstep(0., .25, 1. - abs(vO.y / uFlat));
  vec4 g = texture(uGrain, vUv * vec2(64., 32.)); float grain = (g.r + g.g * .6 + g.b * .4 - 1.) * close;
#ifdef HAZE
  vec3 c = mix(uTintA, uTintB, smoothstep(-.2, .9, vO.y + .25 * (texture(uGrain, vUv * vec2(1., 2.)).r - .5)));
#elif defined(GREY)
  float v = texture(uMap, vUv).r; vec3 c = texture(uRamp, vec2(v * .984375 + .0078125, .5)).rgb; c = mix(c * c, c * c * uPole.rgb, smoothstep(uPole.w, uPole.w + .22, vO.y + .22 * (g.r - .5)));
#else
  vec3 c = colour(min(texture(uMap, vUv).r * texture(uHue, vUv).rgb * 2., 1.)); // light in one picture, colour in another, smaller
#endif
#ifdef EARTH
  vec4 more = texture(uMore, vUv); vec2 cu = vUv + vec2(uDrift, 0.), toSun = vec2(dot(L, E), -2. * dot(L, S)) / max(.25, l + .1);
  float cloud = texture(uCloud, cu).r, shade = texture(uCloud, cu + toSun * .0011, .8).r, sea = more.g; cloud = clamp(cloud * (1. + .35 * grain) * 1.12, 0., 1.);
  c *= 1. + grain * .22;
#elif !defined(HAZE)
  c *= 1. + grain * .30;
#endif
#ifdef SLOPES
  vec2 s = (texture(uMore, vUv).rg * 2. - 1.) * uHow.z; s += (g.ba - .5) * close * .22 * uHow.z; N = normalize(N - E * s.x - S * s.y); // slopes lean away from the way they climb
#endif
  float day = dot(N, L), edge = smoothstep(-.02, .06, l);
#ifdef GAS
  // A deep bright haze: soft over the edge of night, darker and warmer towards the limb.
  float lit = pow(max(l + .06, 0.) / 1.06, 1.2) * 1.06; vec3 limb = pow(vec3(max(mu, .03)), uHow.y * vec3(.55, .75, 1.1)); vec3 sun = lit * limb * mix(vec3(1.05, .84, .66), vec3(1.), smoothstep(-.02, .30, l));
#elif defined(EARTH) || defined(HAZE)
  float lit = smoothstep(-.10, .25, l) * max(l * .92 + .10, 0.); vec3 sun = lit * mix(vec3(1.), pow(vec3(max(mu, .05)), vec3(.35)), uHow.y); sun *= exp(-vec3(.02, .055, .13) / (max(l, 0.) + .10));
#else
  // Bare rock and ice send light back towards the sun: full moons look flat, and shadows are long at the edge of night.
  float rock = max(day, 0.) * edge; rock = mix(rock, rock / (rock + mu * .9 + .06) * 1.55, .55); c = mix(vec3(lum(c)), c, 1.05) * pow(max(lum(c) * 2.2, .02), (1. - clamp(l, 0., 1.)) * uHow.y); vec3 sun = vec3(rock);
#endif
#ifdef RINGED
  { // the rings' shadow, and the light they throw on the night
    vec3 Q = vQ, D = uIn * L; float t = -Q.y / D.y; vec2 h = Q.xz + D.xz * t; float r = length(h), k = (r - uRingAt.x) / (uRingAt.y - uRingAt.x);
    if (t > 0. && k > 0. && k < 1.) { float a = textureLod(uRing, vec2(k, .5), 3.).a; sun *= mix(1., pow(1. - a * .985, 1. / max(abs(D.y) * 1.6, .35)), uRingAt.z); }
    sun += vec3(.011, .009, .006) * uRingAt.z * smoothstep(.0, .5, abs(Q.y)) * (Q.y * D.y > 0. ? 1. : .35);
  }
#endif
  vec3 full = uSun * uHow.w; c = c * (sun * full + vec3(.030, .036, .050) * (.45 + .55 * mu)); // the night is lit a little by everything around it
#ifdef EARTH
  vec3 H = normalize(L + V); float nh = max(dot(N, H), 0.), f = .02 + .98 * pow(1. - max(dot(H, V), 0.), 5.);
  c *= 1. - .55 * smoothstep(.1, .8, shade) * (1. - cloud); c += full * sun * sea * f * (pow(nh, 260.) * 9. + pow(nh, 38.) * 1.5) * (1. - .85 * cloud);
  c += vec3(1., .58, .22) * more.r * more.r * 1.6 * uNight * smoothstep(.06, -.10, l) * (1. - .75 * cloud) * (.35 + .65 * mu);
  c = mix(c, vec3(.92, .95, 1.) * (sun * full * (.95 - .25 * smoothstep(.2, 1., shade) * (1. - l)) + .003), min(cloud * 1.02, .96));
#endif
  // Air between the eye and the ground: thin in the middle, thick at the limb, red where the sun is setting.
  if (uHow.x > 0.) { float thick = 1. - exp(-uHow.x / (mu + .09)), d = smoothstep(-.16, .30, l); vec3 dusk = mix(uAir * vec3(1.6, .75, .35), uAir, smoothstep(-.06, .22, l)); float toward = pow(max(dot(-V, L), 0.), 6.); c = c * (1. - thick * .55) + dusk * thick * d * full * (.62 + 1.6 * toward); }
  frag = vec4(finishSpace(c), 1.);
}`;

// The rim of air outside the disc, worked out from how close the line of sight passes to the ground.
const AIR = {
  vertexShader: PLACE + 'uniform vec4 uRim; uniform float uFlat; out vec3 vP; flat out vec3 vC, vA; flat out float vR; void main(){ mat4 m = uUnroom * modelMatrix; vec4 w = modelMatrix * vec4(position * vec3(1., uFlat, 1.) * uRim.w, 1.); vC = m[3].xyz; vR = length(m[0].xyz); vA = m[1].xyz / vR; vP = (uUnroom * w).xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
  fragmentShader: SPACE + VIEW + /* glsl */`
  in vec3 vP; flat in vec3 vC, vA; flat in float vR; out vec4 frag; uniform vec4 uRim, uLayer; uniform float uFlat; uniform vec3 uL, uAir; // uRim: thickness, strength, dusk, shell; uLayer: colour and height of a second, detached layer
  vec3 squash(vec3 p){ return p + vA * dot(p, vA) * (1. / uFlat - 1.); }
  void main(){ vec3 E = squash((eyeAt() - vC) / vR), d = squash(normalize(vP - eyeAt())), D = normalize(d); vec3 q = E - D * dot(E, D); float b = length(q), h = max(b - 1., 0.); vec3 n = q / b;
    float end = smoothstep(uRim.w, 1. + (uRim.w - 1.) * .6, b), l = dot(n, uL), lit = smoothstep(-.22, .30, l), to = max(dot(D, uL), 0.), glare = 1. + 2.5 * pow(to, 5.) + 9. * pow(to, 60.);
    vec3 c = mix(uAir * mix(vec3(1.), vec3(1.7, .8, .32), uRim.z), uAir, smoothstep(-.10, .25, l)) * exp(-h / uRim.x) * uRim.y;
    c += uLayer.rgb * exp(-pow((h - uLayer.w) / (uRim.x * .30), 2.)) * step(.001, uLayer.w);
    frag = glow(c * uSun * lit * glare * end); }`,
};

// Rings: a flat sheet, bright by reflected light on the sunny side, by light that sifts through on the other.
const RINGS = {
  vertexShader: PLACE + 'uniform vec4 uRingAt; out vec3 vP, vO, vA; void main(){ float r = mix(uRingAt.x, uRingAt.y, uv.x) * mix(1., 1.0002, uv.x); vec3 p = vec3(position.x * r, 0., position.z * r); vO = p; vec4 w = modelMatrix * vec4(p, 1.); vP = (uUnroom * w).xyz; vA = mat3(uUnroom) * mat3(modelMatrix) * vec3(0., 1., 0.); gl_Position = projectionMatrix * viewMatrix * w; }',
  fragmentShader: SPACE + VIEW + /* glsl */`
  in vec3 vP, vO, vA; out vec4 frag; uniform sampler2D uRing, uGrain; uniform vec4 uRingAt; uniform mat3 uIn; uniform vec3 uL; uniform float uFlat;
  void main(){ float r = length(vO.xz), k = (r - uRingAt.x) / (uRingAt.y - uRingAt.x); if (k < 0. || k > 1.) discard;
    float wide = length(vec2(dFdx(k), dFdy(k))); vec4 t = textureLod(uRing, vec2(k, .5), log2(max(wide * 4096., 1.))); vec3 V = normalize(eyeAt() - vP), A = normalize(vA), D = uIn * uL; float mv = max(abs(dot(A, V)), .03), ms = max(abs(D.y), .06), side = dot(A, V) * D.y;
    float close = smoothstep(.0006, .0001, wide); float tau = -log(max(1. - t.a * .985, .012)) * (1. + close * 1.1 * (texture(uGrain, vec2(k * 90., .3)).r - .5)), cover = 1. - exp(-tau / mv);
    // The globe's shadow falls straight across, soft at its rim.
    vec3 O = vO * vec3(1., 1. / uFlat, 1.), Q = normalize(D * vec3(1., 1. / uFlat, 1.)); float s = dot(O, Q); vec3 c0 = O - Q * s; float lit = s > 0. ? 1. : smoothstep(.985, 1.015, length(c0));
    float face = ms / (ms + mv) * (1. - exp(-tau * (1. / ms + 1. / mv))), sift = ms / max(abs(ms - mv), .02) * abs(exp(-tau / max(ms, mv)) - exp(-tau / min(ms, mv)));
    float back = max(dot(-V, uL), 0.), phase = side > 0. ? 1.0 + .4 * pow(max(dot(V, uL), 0.), 8.) : 0.; float through = sift * (.55 + 2.8 * pow(back, 6.));
    float lets = texture(uGrain, vec2(k * 9., .21)).r * .5 + texture(uGrain, vec2(k * 37., .63)).g * .35 + texture(uGrain, vec2(k * 141., .37)).b * .15 * (1. - smoothstep(.002, .012, wide)); // ringlets within the rings
    t.rgb *= mix(1., .50 + .75 * smoothstep(.30, .68, lets), 1. - smoothstep(.004, .03, wide));
    vec3 c = colour(t.rgb) * (face * phase + through) * uSun * lit * .95 + colour(t.rgb) * cover * .003;
    float a = cover; frag = uLinear > .5 ? vec4(c, a) : vec4(finishSpace(c / max(a, .02)) * min(1., a / .02) * a, a); }`,
};

const VEIL = { blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, depthWrite: false };

/** A sphere whose maps have north on top, the middle of the picture towards +x and east towards -z. `shape` may push the ground in or out: (x, y, z) -> radius. */
function ball(w, h, shape) {
  const P = []; const N = []; const UV = []; const I = [];
  for (let j = 0; j <= h; j++) for (let i = 0; i <= w; i++) {
    const u = i / w; const v = j / h; const a = (u - .5) * 2 * Math.PI; const b = (.5 - v) * Math.PI; const n = [Math.cos(b) * Math.cos(a), Math.sin(b), -Math.cos(b) * Math.sin(a)]; const r = shape ? shape(...n) : 1;
    P.push(n[0] * r, n[1] * r, n[2] * r); N.push(...n); UV.push(u, v);
    if (i < w && j < h) { const o = j * (w + 1) + i; if (j > 0) I.push(o, o + w + 1, o + 1); if (j < h - 1) I.push(o + 1, o + w + 1, o + w + 2); }
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(UV, 2)); g.setIndex(I);
  if (shape) { // smooth across the seam where the map meets itself
    g.computeVertexNormals(); const n = g.attributes.normal; const m = new THREE.Vector3(); const k = new THREE.Vector3();
    for (let j = 0; j <= h; j++) { const a = j * (w + 1); m.fromBufferAttribute(n, a).add(k.fromBufferAttribute(n, a + w)).normalize(); n.setXYZ(a, ...m); n.setXYZ(a + w, ...m); }
    for (const j of [0, h]) for (let i = 0; i <= w; i++) n.setXYZ(j * (w + 1) + i, 0, j ? -1 : 1, 0);
  }
  return g;
}

// Every world: its maps, how it is lit (air on the disc, limb, relief, brightness), its air, how fast it turns (radians a second), how it is turned at first.
const WORLDS = {
  earth: { colour: 'earth', more: 'n_earth.ktx2', cloud: 'clouds.webp', kind: 'EARTH', how: [.05, .5, 0, 1.0], air: [.24, .47, .95], rim: [.0105, 1.05, .9, 1.075], spin: .010, at: .6 },
  moon: { map: 'moon.webp', more: 'n_moon.ktx2', kind: 'GREY SLOPES', ramp: [[0, 0, 0, 0], [1, 243, 237, 228]], how: [0, .35, .9, 0.98], spin: .004, at: 0 },
  mars: { map: 'mars.webp', more: 'n_mars.ktx2', kind: 'GREY SLOPES', ramp: [[0, 56, 42, 38], [.22, 98, 66, 51], [.44, 160, 100, 66], [.66, 198, 134, 89], [.89, 230, 180, 132], [.93, 226, 214, 204], [1, 250, 247, 242]], how: [.045, .30, .8, 1.0], air: [.85, .60, .42], rim: [.007, .42, -.6, 1.05], spin: .010, at: .9 },
  phobos: { map: 'phobos.webp', more: 'n_phobos.ktx2', kind: 'GREY SLOPES', ramp: [[0, 0, 0, 0], [1, 202, 188, 176]], how: [0, .3, 1, 1], spin: .02, at: .9, shape: phobos, texels: 2048 },
  jupiter: { colour: 'jupiter', kind: 'GAS', how: [.018, .55, 0, .98], air: [.80, .72, .66], rim: [.0035, .30, 0, 1.03], flat: .935, spin: .022, at: .66 },
  io: { colour: 'io', how: [0, .22, 0, 0.86], spin: .014, at: 2.4 },
  europa: { map: 'europa.webp', kind: 'GREY', ramp: [[0, 84, 56, 42], [.25, 146, 112, 86], [.5, 194, 174, 152], [.75, 224, 216, 202], [1, 248, 247, 243]], how: [0, .30, 0, 0.8], spin: .010, at: 1 },
  ganymede: { colour: 'ganymede', how: [0, .32, 0, 0.95], spin: .008, at: 2 },
  saturn: { colour: 'saturn', kind: 'GAS RINGED', how: [.03, .60, 0, 1.0], air: [.95, .84, .60], rim: [.004, .30, 0, 1.03], flat: .905, ring: ['ring_saturn.webp', 1.10, 2.34, 1], spin: .020, at: 0 },
  enceladus: { map: 'enceladus.webp', kind: 'GREY', ramp: [[0, 92, 132, 156], [.35, 180, 202, 216], [.6, 226, 232, 236], [1, 255, 254, 252]], how: [0, .45, 0, 0.74], spin: .010, at: 1.5, plumes: true },
  titan: { kind: 'HAZE', a: [.60, .27, .06], b: [.70, .36, .10], how: [.20, .7, 0, 0.92], air: [.92, .52, .17], rim: [.022, .75, .3, 1.16], layer: [.22, .24, .52, .062], spin: .003, at: 0 },
  uranus: { colour: 'uranus', kind: 'GAS RINGED', how: [.05, .50, 0, 0.8], air: [.62, .92, .98], rim: [.005, .35, 0, 1.03], flat: .977, ring: ['ring_uranus.webp', 1.55, 2.06, .1], spin: .012, at: 0 },
  neptune: { colour: 'neptune', kind: 'GAS', how: [.07, .55, 0, 0.92], air: [.30, .56, 1], rim: [.006, .55, 0, 1.04], flat: .983, spin: .014, at: -.5 },
  triton: { map: 'triton.webp', kind: 'GREY', ramp: [[0, 96, 84, 84], [.3, 150, 142, 140], [.6, 206, 190, 180], [1, 252, 240, 230]], how: [.006, .30, 0, 0.72], air: [.6, .7, .9], rim: [.004, .12, 0, 1.03], spin: .006, at: 0 },
  pluto: { map: 'pluto.webp', kind: 'GREY', ramp: [[0, 46, 28, 22], [.2, 92, 58, 42], [.45, 158, 122, 94], [.7, 208, 182, 152], [1, 248, 236, 218]], how: [.012, .30, 0, 0.74], air: [.42, .60, 1], rim: [.014, .34, 0, 1.09], spin: .004, at: .1 },
  charon: { map: 'charon.webp', kind: 'GREY', ramp: [[0, 40, 38, 38], [.5, 128, 122, 118], [1, 214, 206, 198]], pole: [.95, .62, .50, .74], how: [0, .35, 0, 0.95], spin: .004, at: 0 },
  venus: { colour: 'venus', kind: 'GAS', how: [.14, .42, 0, 0.8], air: [1, .88, .62], rim: [.008, .8, 0, 1.05], spin: -.008, at: 0 },
  exo: { colour: 'exo', kind: 'GAS RINGED', how: [.05, .50, 0, 1.05], air: [.62, .46, .95], rim: [.007, .55, 0, 1.05], flat: .95, ring: ['ring_exo.webp', 1.45, 2.25, .8], spin: .020, at: -.9 },
};

/** Colours from dark to bright, [where, r, g, b] as seen on a screen, as a small picture that holds square roots of light. */
function shades(stops) {
  const d = new Uint8Array(64 * 4);
  for (let i = 0; i < 64; i++) { const x = i / 63; let k = 1; while (k < stops.length - 1 && stops[k][0] < x) k++; const a = stops[k - 1]; const b = stops[k]; const t = Math.min(1, Math.max(0, (x - a[0]) / (b[0] - a[0]))); for (let c = 1; c < 4; c++) d[i * 4 + c - 1] = 255 * ((a[c] + (b[c] - a[c]) * t) / 255) ** 1.1; d[i * 4 + 3] = 255; }
  const t = new THREE.DataTexture(d, 64, 1); t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; return t;
}

/** Phobos is no ball: 27 by 22 by 18 km, with one huge crater and a few broad dents. */
function phobos(x, y, z) {
  let r = 1 / Math.hypot(x / 1.17, y / .80, z / .97);
  for (const [lon, lat, wide, deep] of [[-54, -4, .40, .115], [-108, 48, .36, .06], [120, -30, .42, .05], [40, 30, .30, .035], [170, 25, .34, .045], [75, -55, .28, .04], [-10, -48, .3, .035], [-150, -20, .25, .03]]) {
    const a = lon * Math.PI / 180; const b = lat * Math.PI / 180; const q = Math.acos(Math.min(1, x * Math.cos(b) * Math.cos(a) + y * Math.sin(b) - z * Math.cos(b) * Math.sin(a))) / wide;
    r += q < 1 ? deep * (1.25 * q * q - 1) : deep * .25 * Math.exp(-(q - 1) * 5);
  }
  return r + .022 * Math.sin(x * 4.1 + 1) * Math.sin(y * 3.7 + 2) * Math.sin(z * 4.7) + .010 * Math.sin(x * 9 + z * 5) * Math.sin(y * 8 - x * 3);
}

/** Loads whatever a body names once, and lets go of it again. `pics`: uniform name -> [file, kind]. */
function lazy(read, name, object, uniforms, pics, update, more = {}) {
  let coming = null; const had = {}; const parts = [...object.children]; for (const m of parts) m.visible = false;
  const body = { object, radius: 1, ready: false, ...more,
    load() {
      coming ??= Promise.all(Object.entries(pics).map(async ([k, [f, kind]]) => { had[k] = await read[kind](f); return [k, had[k]]; })).then((all) => {
        if (!coming) { for (const [, t] of all) t.dispose(); return; }
        for (const [k, t] of all) uniforms[k].value = t;
        for (const m of parts) m.visible = true; body.ready = true;
      }).catch((e) => { coming = null; throw e; });
      return coming;
    },
    free() { for (const k in had) { had[k].dispose(); delete had[k]; uniforms[k].value = null; } for (const m of parts) m.visible = false; coming = null; body.ready = false; },
    update(t) { if (!coming && object.visible) body.load().catch(() => {}); update(t); },
  };
  object.name = name; object.userData.body = body; return body;
}

/** Everything in the sky. See the end for what comes back. */
export async function loadWorlds(renderer, base, u) {
  const ktx = new KTX2Loader().detectSupport(renderer); const fine = Math.min(8, renderer.capabilities.getMaxAnisotropy());
  const get = async (f, as) => { const r = await fetch(base + f); if (!r.ok) throw new Error(`${f}: ${r.status}`); return r[as](); };
  const flat = { premultiplyAlpha: 'none', colorSpaceConversion: 'none' };
  const ready = (t, wrap = true) => { if (wrap) t.wrapS = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = fine; t.needsUpdate = true; renderer.initTexture(t); return t; };
  const picture = async (f, format, wrap) => { const t = new THREE.Texture(await createImageBitmap(await get(f, 'blob'), flat)); t.flipY = false; t.format = format; t.unpackAlignment = 1; t.generateMipmaps = true; return ready(t, wrap); };
  const read = {
    bytes: (f) => get(f, 'arrayBuffer'),
    ktx: async (f) => ready(await ktx.loadAsync(base + f)),
    grey: (f) => picture(f, THREE.RedFormat),
    rgb: (f) => picture(f, THREE.RGBAFormat),
    ring: (f) => picture(f, THREE.RGBAFormat, false),
    async cube(f, grey) { // six squares in one picture, three by two
      const blob = await get(f, 'blob'); const whole = await createImageBitmap(blob, flat); const n = whole.width / 3 - 16; // each with an edge of 8 to spare
      const t = new THREE.CubeTexture(await Promise.all([0, 1, 2, 3, 4, 5].map((i) => createImageBitmap(whole, (i % 3) * (n + 16) + 8, Math.floor(i / 3) * (n + 16) + 8, n, n, flat)))); whole.close();
      t.flipY = false; t.unpackAlignment = 1; if (grey) t.format = THREE.RedFormat; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.needsUpdate = true; renderer.initTexture(t); return t;
    },
  };
  const all = { ...u, uGrain: { value: noiseTexture(128) } }; all.uGrain.value.anisotropy = 4;
  const { group: sky, uniforms: heaven, ease } = backdrop(read, all);
  const round = ball(144, 72); const plain = ball(72, 36); const bodies = {};
  const M2 = new THREE.Matrix3();
  /** The sun as this body sees it, in the room, and the way from the room into the body's own axes. */
  const light = (object, mine) => { const L = object.userData.sun ?? u.uSunDir.value; mine.uL.value.copy(L).normalize(); if (mine.uIn) { object.updateMatrixWorld(); mine.uIn.value.setFromMatrix4(object.matrixWorld).premultiply(M2.setFromMatrix4(u.uUnroom.value)); const s = Math.hypot(...mine.uIn.value.elements.slice(0, 3)); mine.uIn.value.multiplyScalar(1 / s).transpose(); } };
  const mesh = (geometry, material, name, order) => own(new THREE.Mesh(geometry, material), name, order);
  const program = (o) => new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, ...o });
  const kit = { all, heaven, read, mesh, program, light, round, plain };

  for (const [name, w] of Object.entries(WORLDS)) {
    const kinds = (w.kind ?? '').split(' ').filter(Boolean); const V3 = (a = [0, 0, 0]) => ({ value: new THREE.Vector3(...a) });
    const mine = { ...all, uMap: { value: null }, uMore: { value: null }, uHue: { value: null }, uRamp: { value: w.ramp && shades(w.ramp) }, uPole: { value: new THREE.Vector4(...(w.pole ?? [1, 1, 1, 2])) }, uCloud: { value: null }, uRing: { value: null }, uL: V3([0, 1, 0]), uTintA: V3(w.a), uTintB: V3(w.b), uAir: V3(w.air), uHow: { value: new THREE.Vector4(...w.how) }, uFlat: { value: w.flat ?? 1 },
      uTexels: { value: w.texels ?? (['earth', 'moon', 'mars', 'jupiter', 'saturn', 'exo'].includes(name) ? WIDTH : 2048) }, uDrift: { value: 0 }, uNight: { value: 1 }, uIn: { value: new THREE.Matrix3() }, uRingAt: { value: new THREE.Vector4(...(w.ring?.slice(1) ?? [2, 3, 0]), 0) },
      uRim: { value: new THREE.Vector4(...(w.rim ?? [0, 0, 0, 1])) }, uLayer: { value: new THREE.Vector4(...(w.layer ?? [0, 0, 0, 0])) } };
    const object = new THREE.Group(); const globe = mesh(w.shape ? ball(144, 72, w.shape) : round, program({ uniforms: mine, defines: Object.fromEntries(kinds.map((k) => [k, 1])), vertexShader: GLOBE_V, fragmentShader: GLOBE_F }), name, SOLID); object.add(globe);
    const pics = {}; if (w.map) pics.uMap = [w.map, 'grey']; if (w.colour) { pics.uMap = [`y_${w.colour}.webp`, 'grey']; pics.uHue = [`c_${w.colour}.webp`, 'rgb']; } if (w.more) pics.uMore = [w.more, 'ktx']; if (w.cloud) pics.uCloud = [w.cloud, 'grey'];
    if (w.rim) object.add(mesh(plain, add({ uniforms: mine, side: THREE.BackSide, ...AIR }), `${name} air`, AIRS));
    if (w.ring) { pics.uRing = [w.ring[0], 'ring']; object.add(mesh(sheet(), program({ uniforms: mine, side: THREE.DoubleSide, ...VEIL, ...RINGS }), `${name} rings`, RING)); }
    if (w.plumes) object.add(plumes(kit, mine));
    bodies[name] = lazy(read, name, object, mine, pics, (t) => { globe.rotation.y = w.at + t * w.spin; mine.uDrift.value = (t * .00012) % 1; light(object, mine); }, { reach: w.ring ? w.ring[2] : w.rim ? w.rim[3] : 1, uniforms: mine });
  }
  Object.assign(bodies, { comet: comet(kit), hole: hole(kit), galaxy: galaxy(kit), shell: shell(kit) });
  return { sky, bodies, ease, ktx };
}

let ringSheet; // a flat ring one unit wide; uv.x: 0 inside, 1 outside
function sheet() {
  if (ringSheet) return ringSheet; const P = []; const UV = []; const I = []; const n = 192;
  for (let i = 0; i <= n; i++) { const a = i / n * 2 * Math.PI; for (const k of [0, 1]) { P.push(Math.cos(a), 0, Math.sin(a)); UV.push(k, i / n); } if (i < n) { const o = i * 2; I.push(o, o + 1, o + 2, o + 2, o + 1, o + 3); } }
  ringSheet = new THREE.BufferGeometry(); ringSheet.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); ringSheet.setAttribute('uv', new THREE.Float32BufferAttribute(UV, 2)); ringSheet.setIndex(I); return ringSheet;
}

/** Ice blown out of the cracks round Enceladus' south pole: thin fans, bright only against the sun. */
function plumes({ all, mesh }, mine) {
  const g = new THREE.PlaneGeometry(2, 1); g.translate(0, .5, 0);
  return mesh(g, add({ uniforms: mine, side: THREE.DoubleSide,
    vertexShader: PLACE + VIEW + 'out vec2 vQ; out vec3 vP; void main(){ vQ = position.xy; mat4 m = uUnroom * modelMatrix; vec3 c = m[3].xyz, down = -m[1].xyz, x = cross(normalize(eyeAt() - c), down); vP = c + down * (.93 + position.y * .75) + x * position.x * .62; gl_Position = projectionMatrix * viewMatrix * inverse(uUnroom) * vec4(vP, 1.); }',
    fragmentShader: SPACE + VIEW + /* glsl */`
    in vec2 vQ; in vec3 vP; out vec4 frag; uniform sampler2D uGrain; uniform vec3 uL;
    void main(){ float y = max(vQ.y, 0.), c = 0.; for (int i = 0; i < 5; i++) { float n = float(i), lean = (n - 2.) * .20 + .05 * sin(n * 7.), x = vQ.x - (n - 2.) * .055 - lean * y, w = .020 + .17 * y; c += exp(-x * x / (w * w)) * (.6 + .4 * sin(n * 5. + 1.)) * .05 / (.07 + y); }
      c *= .7 + .6 * texture(uGrain, vec2(vQ.x / (.12 + y) * .22, y * .35 - uTime * .010)).r; float to = max(dot(normalize(vP - eyeAt()), uL), 0.);
      frag = glow(vec3(.72, .86, 1.) * c * exp(-y * 2.4) * smoothstep(1., .55, y) * (.5 + 6. * to * to * to)); }` }), 'plumes', GLOW);
}

/**
 * A comet. 1 = the radius of its bright head; the tails run 16 and 22 away from the sun. The dust tail bends towards object.userData.bend (room direction, default down and back).
 */
function comet({ all, read, mesh, program, light }) {
  const mine = { ...all, uL: { value: new THREE.Vector3(0, 1, 0) }, uBend: { value: new THREE.Vector3(.3, -.4, 1) } }; const object = new THREE.Group();
  const lump = (x, y, z) => { const two = (a, b) => Math.max(a, b) + .035 * Math.exp(-Math.abs(a - b) * 14); const r = (cx, rad) => { const b = x * cx; const d = b * b - cx * cx + rad * rad; return d > 0 ? b + Math.sqrt(d) : 0; }; const base = two(r(.45, .72), r(-.52, .60)); let n = 0; for (let i = 0, f = 3; i < 5; i++, f *= 1.9) n += Math.sin(x * f + i * 3) * Math.sin(y * f * 1.1 + i) * Math.sin(z * f * .9 + i * 5) / f; return base + n * .55; };
  const core = mesh(ball(96, 48, lump), program({ uniforms: mine, vertexShader: PLACE + 'out vec3 vP, vN, vO; void main(){ vO = position; vec4 w = modelMatrix * vec4(position, 1.); vP = (uUnroom * w).xyz; vN = mat3(uUnroom) * mat3(modelMatrix) * normal; gl_Position = projectionMatrix * viewMatrix * w; }',
    fragmentShader: SPACE + VIEW + 'in vec3 vP, vN, vO; out vec4 frag; uniform vec3 uL; uniform sampler2D uGrain; void main(){ vec3 N = normalize(vN); float a = texture(uGrain, vO.xy * 1.3 + vO.z * .4).r, b = texture(uGrain, vO.yz * 4.1 + vO.x).g; N = normalize(N + (texture(uGrain, vO.xz * 3.3 + vO.y).rgb - .5) * .55); float l = max(dot(N, uL), 0.); frag = vec4(finishSpace(vec3(.105, .092, .080) * (.5 + .6 * a + .4 * b) * (l * uSun * 1.3 + .05)), 1.); }' }), 'nucleus', SOLID);
  core.scale.setScalar(.055); object.add(core);
  const card = new THREE.PlaneGeometry(2, 2);
  object.add(mesh(card, add({ uniforms: mine, vertexShader: PLACE + VIEW + 'out vec2 vQ; flat out vec2 vS; uniform vec3 uL; void main(){ vQ = position.xy * 2.2; mat4 m = uUnroom * modelMatrix; vec3 c = m[3].xyz, v = normalize(eyeAt() - c), x = normalize(cross(vec3(0., 1., 0.), v)), y = cross(v, x); float s = length(m[0].xyz); vS = vec2(dot(uL, x), dot(uL, y)); gl_Position = projectionMatrix * viewMatrix * inverse(uUnroom) * vec4(c + (x * vQ.x + y * vQ.y) * s + v * s * .06, 1.); }',
    fragmentShader: SPACE + VIEW + /* glsl */`
    in vec2 vQ; flat in vec2 vS; out vec4 frag; uniform sampler2D uGrain;
    void main(){ vec2 q = vQ; float s = dot(q, vS); q -= vS * max(s, 0.) * -.45; float r = length(q), a = atan(q.y, q.x) / 6.2831853; // pressed flat on the sunny side
      float jet = texture(uGrain, vec2(a * 2. + r * .10, r * .22 - uTime * .004)).r * .6 + texture(uGrain, vec2(a * 5. - r * .15, r * .30 - uTime * .006)).g * .4; jet = .35 + .45 * smoothstep(.25, .80, jet);
      vec3 c = vec3(.40, .72, .56) * .20 * exp(-r * 2.4) * (.6 + .8 * jet) + vec3(1., .93, .80) * (.050 / (r + .045) - .022) * (.55 + .9 * jet) * step(r, 2.2) + vec3(1., .97, .9) * exp(-r * r * 240.) * .55;
      frag = glow(max(c, 0.) * smoothstep(2.2, 1.1, length(vQ)) * uSun); }` }), 'coma', GLOW));
  const strip = new THREE.PlaneGeometry(1, 1, 48, 8); strip.translate(.5, 0, 0);
  const tail = (dust) => mesh(strip, add({ side: THREE.DoubleSide, defines: dust ? { DUST: 1 } : {}, uniforms: mine,
    vertexShader: PLACE + VIEW + /* glsl */`
    out vec2 vQ; uniform vec3 uL, uBend;
    void main(){ float x = position.x, y = position.y * 2.; mat4 m = uUnroom * modelMatrix; vec3 c = m[3].xyz, A = -uL, B = normalize(uBend - A * dot(uBend, A)); float s = length(m[0].xyz);
    #ifdef DUST
      vec3 at = A * (x * 16. - .75) + B * x * x * 7.5, way = normalize(A * 16. + B * x * 15.); float w = .9 + 4.6 * pow(x, .75);
    #else
      vec3 at = A * (x * 22. - .4), way = A; float w = .55 + 1.7 * x;
    #endif
      vec3 P = c + at * s, side = normalize(cross(way, eyeAt() - P) + 1e-4); 
    #ifdef DUST
      side = normalize(side * .55 + B * sign(dot(side, B) + 1e-4) * .8); y *= sign(dot(side, B) + 1e-4);
    #endif
      vQ = vec2(x, y); gl_Position = projectionMatrix * viewMatrix * inverse(uUnroom) * vec4(P + side * y * w * s, 1.); }`,
    fragmentShader: SPACE + VIEW + /* glsl */`
    in vec2 vQ; out vec4 frag; uniform sampler2D uGrain;
    void main(){ float x = vQ.x, y = vQ.y, e = max(1. - y * y, 0.);
    #ifdef DUST // broad, creamy, with faint stripes that fan out behind the head
      float n = texture(uGrain, vec2(x * .16 - uTime * .0010, y * .34 + x * .25)).r * .6 + texture(uGrain, vec2(x * .34 - uTime * .0016, y * 1.1 - x * .5)).g * .4, f = pow(e, 1.6) * (.55 + .9 * smoothstep(.25, .75, n)) * (1. + .5 * y);
      vec3 c = mix(vec3(1., .88, .66), vec3(.95, .66, .44), x) * f * smoothstep(.0, 1.6, x * 18. - y * y * 1.7) * pow(1. - x, 1.7) * (.20 + .42 * exp(-x * 7.));
    #else // narrow, blue, made of straight threads with knots running down them
      float n = texture(uGrain, vec2(x * .16 - uTime * .0035, y * .85)).b * .5 + texture(uGrain, vec2(x * .36 - uTime * .0050, y * 2.6)).g * .5, f = pow(e, 1.6) * (.25 + 1.4 * pow(smoothstep(.25, .85, n), 1.5));
      vec3 c = mix(vec3(.45, .74, 1.), vec3(.24, .42, 1.), x) * f * smoothstep(0., 1.4, x * 26. - y * y * 1.2) * pow(1. - x, 1.4) * (.24 + .50 * exp(-x * 9.));
    #endif
      frag = glow(c * uSun); }` }), dust ? 'dust tail' : 'ion tail', GLOW);
  object.add(tail(true), tail(false));
  return lazy(read, 'comet', object, mine, {}, (t) => { core.rotation.set(.4, t * .05, .9); light(object, mine); const b = object.userData.bend; if (b) mine.uBend.value.copy(b); }, { reach: 22 });
}

/**
 * A black hole. 1 = the radius of its dark heart as seen from afar; its fiery disc (across the object's y axis) reaches 4.2, the sky is bent out to 7.
 * The path of light round it is worked out beforehand: for every distance by which a ray misses the middle, how far out it is after every angle.
 */
function hole({ all, heaven, read, mesh, program }) {
  const B0 = 2.598; const BM = B0 * 7; const W = 256; const H = 256; const TURN = 3.2 * Math.PI; const data = new Float32Array(W * H * 4);
  for (let i = 0; i < W; i++) {
    const k = i / (W - 1) * 2 - 1; const b = k < 0 ? Math.max(.02, B0 * (1 - k * k)) : B0 + (BM - B0) * k * k; let s = 0; let v = 1 / b; let out = -1; const n = 16; const h = TURN / (H - 1) / n; // s: one over the distance; the horizon is at 1
    for (let j = 0; j < H; j++) {
      const o = (j * W + i) * 4; data[o] = Math.max(-1.5, Math.min(1.5, s));
      for (let q = 0; q < n; q++) { if (s >= 1.5 || s <= -1.5) continue; const f = (x) => -x + 1.5 * x * x; const a1 = s < 0 ? 0 : f(s); const m = s + v * h / 2; const v2 = v + a1 * h / 2; const s1 = s + v2 * h; v += (m < 0 ? 0 : f(m)) * h; if (s1 < 0 && out < 0 && j > 2) out = (j + (q + s / (s - s1)) / n) / (H - 1) * TURN - Math.PI; s = s1; }
    }
    for (let j = 0; j < H; j++) data[(j * W + i) * 4 + 1] = out < 0 ? 9 : out;
  }
  const paths = new THREE.DataTexture(Uint16Array.from(data, THREE.DataUtils.toHalfFloat), W, H, THREE.RGBAFormat, THREE.HalfFloatType); paths.minFilter = paths.magFilter = THREE.LinearFilter; paths.needsUpdate = true;
  const mine = { ...heaven, uPaths: { value: paths }, uIn: { value: new THREE.Matrix3() }, uL: { value: new THREE.Vector3() } }; const object = new THREE.Group();
  object.add(mesh(new THREE.PlaneGeometry(2, 2), program({ uniforms: mine, depthWrite: false,
    vertexShader: PLACE + VIEW + 'out vec3 vP; flat out vec3 vC; flat out mat3 vM; flat out float vScale; void main(){ mat4 m = uUnroom * modelMatrix; vec3 c = m[3].xyz, v = normalize(eyeAt() - c), x = normalize(cross(vec3(0., 1., 0.), v)), y = cross(v, x); vC = c; float s = vScale = length(m[0].xyz); vM = mat3(m) / s; float near = 7. * s / length(eyeAt() - c); vP = c + (x * position.x + y * position.y) * s * 7.1 / sqrt(max(.08, 1. - near * near)); /* seen from close by, a flat card has to reach further */ gl_Position = projectionMatrix * viewMatrix * inverse(uUnroom) * vec4(vP, 1.); }',
    fragmentShader: SPACE + VIEW + /* glsl */`
    in vec3 vP; flat in vec3 vC; flat in mat3 vM; flat in float vScale; out vec4 frag; uniform sampler2D uPaths, uGrain; uniform samplerCube uSkyB; uniform vec2 uGain; uniform float uStars;
    const float B0 = 2.598, BM = 18.186, TURN = 10.0531, IN = 2.7, OUT = 10.9;
    float hash3(vec3 p){ p = fract(p * vec3(.1031, .1030, .0973)); p += dot(p, p.yxz + 33.33); return fract((p.x + p.y) * p.z); }
    float speck(vec3 d){ vec3 p = d * 70., c = floor(p); float h = hash3(c); if (h < .93) return 0.; vec3 at = c + .3 + .4 * vec3(hash3(c + 7.), hash3(c + 13.), hash3(c + 29.)); float r = length(p - at * (length(p) / length(at))); return exp(-r * r * 60.) * pow((h - .93) / .07, 3.); }
    // Glowing gas at (r, a), seen along d (all in the hole's own axes): hotter inside, brighter where it rushes towards us.
    vec4 gas(float r, float a, vec3 d){ if (r < IN || r > OUT) return vec4(0.);
      float lr = log(r), w = 2.4 * pow(r / 3., -1.5), T = uTime * .16, f1 = fract(T * .05), f2 = fract(T * .05 + .5), k = abs(f1 * 2. - 1.), turn = a / 6.2831853;
      vec2 n1 = texture(uGrain, vec2(turn * 2. - (f1 - .5) * 20. * w / 6.2831853 * 2., lr * 2.6)).rg, n2 = texture(uGrain, vec2(turn * 2. - (f2 - .5) * 20. * w / 6.2831853 * 2. + .37, lr * 2.6 + .4)).rg; float n = mix(n1.r * .6 + n1.g * .4, n2.r * .6 + n2.g * .4, k), fine = texture(uGrain, vec2(.2, lr * 9.)).b;
      float v = sqrt(.5 / (r - 1.)), g = sqrt(1. - 1.5 / r) / (1. + v * dot(vec3(-sin(a), 0., cos(a)), d)); // shift of the light
      float t = pow(IN * 1.05 / r, .75) * g, thick = smoothstep(IN, IN * 1.18, r) * smoothstep(OUT, OUT * .45, r), dens = thick * (.25 + 1.5 * smoothstep(.25, .78, n)) * (.65 + .7 * fine);
      vec3 c = mix(vec3(.75, .10, .012), vec3(1., .42, .10), smoothstep(.18, .48, t)); c = mix(c, vec3(1., .80, .52), smoothstep(.45, .85, t)); c = mix(c, vec3(.86, .92, 1.), smoothstep(.95, 1.5, t));
      return vec4(c * dens * pow(g, 3.) * pow(t, 1.4) * 2.5, 1. - exp(-dens * 1.7)); }
    void main(){ vec3 E = (eyeAt() - vC) * vM, d = normalize((vP - eyeAt()) * vM); vec3 q = E - d * dot(E, d);
      float big = length(q), b = big / vScale * 2.598; if (b > BM) discard; vec3 p = q / max(big, 1e-6);
      float k = b < B0 ? .5 - .5 * sqrt(1. - b / B0) : .5 + .5 * sqrt((b - B0) / (BM - B0)), x = k * 255. / 256. + .5 / 256.; float bent = texture(uPaths, vec2(x, .5)).g;
      // Starting far behind the eye, the ray sweeps round the middle in the plane of -d and p; it meets the disc half a turn apart.
      vec3 a0 = -d; float first = atan(-a0.y, p.y); if (first < 0.) first += 3.14159265; vec4 sum = vec4(0.);
      for (int i = 0; i < 3; i++) { float f = first + float(i) * 3.14159265; if (f > TURN) break; float o = texture(uPaths, vec2(x, f / TURN * 255. / 256. + .5 / 256.)).r; if (o < .06 || o > .5) continue;
        vec3 at = (a0 * cos(f) + p * sin(f)); vec4 h = gas(1. / o, atan(at.z, at.x), normalize(d * cos(f - 1.5708) - p * sin(f - 1.5708))); sum += vec4(h.rgb, h.a) * (1. - sum.a) * (i == 2 ? .7 : 1.); }
      vec3 back = vec3(0.); float rim = smoothstep(BM, BM * .55, b);
      if (bent < 6. && b > B0) { float t = bent * mix(rim, 1., .0); vec3 w = vM * (d * cos(t) - p * sin(t)); vec3 z = texture(uSkyB, w, -.5).rgb; back = z * z * uGain.y + speck(w) * uStars * 1.2; }
      float ring = exp(-abs(b - B0 * 1.012) * 26.) * .9; back += vec3(1., .72, .42) * ring * step(B0 * .99, b);
      vec3 c = back * mix(1., .8, rim) * (1. - sum.a) + sum.rgb; c += vec3(1., .42, .14) * .035 * exp(-abs(b - 5.) * .30) * rim * smoothstep(1.8, 3., b);
      frag = vec4(finishSpace(c), 1.); }` }), 'black hole', CARD));
  return lazy(read, 'hole', object, mine, {}, () => {}, { reach: 7 });
}

/** A spiral galaxy lying across the object's y axis, 1 = its radius: starlight, dust and glowing knots in five sheets, one above the other. */
function galaxy({ all, read, mesh, plain }) {
  const mine = { ...all, uMap: { value: null }, uL: { value: new THREE.Vector3() } }; const object = new THREE.Group();
  object.add(mesh(plain, add({ uniforms: mine, side: THREE.BackSide, depthTest: true,
    vertexShader: PLACE + 'out vec3 vO; out vec3 vE; void main(){ vO = position * vec3(1.05, .36, 1.05); mat4 m = modelMatrix; mat3 r = mat3(m); float s = dot(r[0], r[0]); vE = ((cameraPosition - m[3].xyz) * r) / s; gl_Position = projectionMatrix * viewMatrix * m * vec4(vO, 1.); }',
    fragmentShader: SPACE + VIEW + /* glsl */`
    in vec3 vO, vE; out vec4 frag; uniform sampler2D uMap;
    void main(){ vec3 d = normalize(vO - vE), c = vec3(0.); float left = 1., up = d.y < 0. ? 1. : -1., s = 1. / max(abs(d.y), .10);
      for (int i = 0; i < 5; i++) { float h = up * (2. - float(i)) * .008; vec3 p = vE + d * ((h - vE.y) / (abs(d.y) < .02 ? .02 * -up : d.y)); float r = length(p.xz); if (r > 1.) continue;
        vec4 t = texture(uMap, p.xz * .5 + .5, -.4); float w = i == 2 ? .34 : i == 1 || i == 3 ? .20 : .13; c += t.rgb * t.rgb * w * min(s, 3.) * left; left *= 1. - (1. - t.a) * (i == 2 ? .75 : .35); }
      // The old yellow heart, thicker than the disc, half hidden behind its dust.
      vec3 k = vec3(1., 1. / .62, 1.), o = vE * k, e = normalize(d * k); float b = length(o - e * dot(o, e)); c += vec3(1., .74, .44) * (.012 / (b * b * 14. + .035) * exp(-b * 6.) + .07 * exp(-b * 7.)) * (.45 + .55 * left);
      frag = glow(c * 1.15); }` }), 'galaxy', GLOW));
  return lazy(read, 'galaxy', object, mine, { uMap: ['galaxy.webp', 'ring'] }, () => {});
}

/** The breath of a dying star: glowing shells of gas inside one another, 1 = the outermost. */
function shell({ all, read, mesh, plain }) {
  const mine = { ...all, uMap: { value: null }, uL: { value: new THREE.Vector3() } }; const object = new THREE.Group();
  object.add(mesh(plain, add({ uniforms: mine, side: THREE.BackSide,
    vertexShader: PLACE + 'out vec3 vO, vE; void main(){ vO = position * 1.03; mat3 r = mat3(modelMatrix); float s = dot(r[0], r[0]); vE = ((cameraPosition - modelMatrix[3].xyz) * r) / s; gl_Position = projectionMatrix * viewMatrix * modelMatrix * vec4(vO, 1.); }',
    fragmentShader: SPACE + VIEW + /* glsl */`
    in vec3 vO, vE; out vec4 frag; uniform sampler2D uMap;
    vec2 at(vec3 p){ p = normalize(p); return vec2(atan(-p.z, p.x) / 6.2831853 + .5, .5 - asin(clamp(p.y, -1., 1.)) / 3.14159265); }
    // Light of a thick egg-shaped shell, soft at its rim: as much as the line of sight runs through gas, in front of the hollow and behind it.
    vec3 skin(vec3 k, float inner, vec3 hue, float lod, float turn, vec3 d){ vec3 o = vE / k, e = d / k; e *= inversesqrt(dot(e, e)); float b = dot(o, e); vec3 c = o - e * b; float q = dot(c, c); if (q > 1.) return vec3(0.);
      float z = sqrt(1. - q), gas = z - sqrt(max(inner * inner - q, 0.)), w = (z + z - gas) * .5; vec3 A = c - e * w, B = c + e * w;
      float n = textureLod(uMap, at(A) + vec2(turn, 0.), lod).r, m = textureLod(uMap, at(B) + vec2(turn, 0.), lod).r; n = n * n + m * m;
      return hue * gas * smoothstep(1., .62, q) * (.30 + 2.6 * n); }
    void main(){ vec3 d = normalize(vO - vE); float l = 1.;
      vec3 c = skin(vec3(1., .86, 1.), .52, vec3(.62, .10, .10), l, 0., d) * .75 + skin(vec3(.80, .70, .80), .62, vec3(1., .36, .12), l, .31, d) * .85 + skin(vec3(.62, .58, .62), .55, vec3(.10, .74, .60), l + .4, .57, d) * 1.05;
      vec3 q = vE - d * dot(vE, d); float b = length(q); c += vec3(.12, .42, .80) * .34 * exp(-b * b * 11.) + vec3(.8, .92, 1.) * (exp(-b * b * 9000.) * 2. + .0006 / (b * b + .0009));
      frag = glow(c * 1.1); }` }), 'shell', GLOW));
  return lazy(read, 'shell', object, mine, { uMap: ['shell.webp', 'grey'] }, () => {});
}
