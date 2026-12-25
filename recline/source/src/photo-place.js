// Path-traced surroundings. A room is rendered ahead of time (scripts/places) from the reader's seat into separate
// layers of light, and blended live here: lamplight can flicker, and lightning can light the room, without real-time
// lighting. The picture is wrapped on a mesh shaped by its own depth, so both eyes and small head movements see true
// parallax. What is outside the window is drawn live, through rain on the glass.
import * as THREE from 'three';
import { thunder } from './ambience.js';

export const EYE = 1.25; // height of the seat's eye point in the rendered rooms

const VERT = /* glsl */`
varying vec2 vUv; varying vec3 vLocal; varying vec3 vRay;
uniform vec3 uCam;
void main(){
  vUv = uv; vLocal = position; vRay = position - uCam;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.);
}`;

const FRAG = /* glsl */`
precision highp float;
varying vec2 vUv; varying vec3 vLocal; varying vec3 vRay;
uniform sampler2D tWarm, tSky, tMask, tStorm, tBolts;
uniform vec4 uMaskRect, uPane, uRows, uFlash, uBolt;
uniform float uTime, uWarm, uAmbient;
uniform vec3 uCam;

float h1(float n){ return fract(sin(n * 127.1) * 43758.5453); }
float h2(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
vec3 h3(vec2 p){ vec3 q = fract(vec3(p.xyx) * vec3(.1031, .1030, .0973)); q += dot(q, q.yxz + 33.33); return fract((q.xxy + q.yzz) * q.zyx); }
float noise(vec2 p){
  vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f);
  return mix(mix(h2(i), h2(i + vec2(1, 0)), f.x), mix(h2(i + vec2(0, 1)), h2(i + 1.), f.x), f.y);
}
// The layers hold x / (1 + x), gamma encoded: fine steps in the shadows, and room for a flame.
vec3 light(vec3 t){ vec3 x = pow(t, vec3(2.2)); return x / max(1. - x, .004); }

vec2 toUv(vec3 d){ return vec2(atan(d.x, -d.z) / 6.2831853 + .5, asin(clamp(d.y, -1., 1.)) / 3.14159265 + .5); }

#ifdef STORM
// The storm in direction d (any length). lod blurs it. The picture holds cloud brightness in red and open sky in green.
vec3 storm(vec3 d, float lod){
  d = normalize(d);
  float az = atan(d.x, -d.z);
  float up = asin(clamp(d.y, -1., 1.));
  vec2 uv = vec2(fract(az / 6.2831853) - .5, up / 3.14159265 + .5);
  uv.x = az / 6.2831853 + .5;
  vec4 t = textureLod(tStorm, uv, lod);
  float cloud = t.r * t.r;
  float open = up > 0. ? t.g : 0.;
  // Lightning inside the cloud: brightest around the strike, picking out the shapes of the clouds.
  float da = az - uFlash.y;
  float near = exp(-da * da * 2.6) * exp(-pow(max(up - .28, 0.) * 2.1, 2.));
  vec3 cold = vec3(.70, .80, 1.);
  float strike = uFlash.x * (.24 + 1.5 * near);
  vec3 skyc = (cloud * .85 + .035) * vec3(.52, .74, 1.05) * uAmbient + cold * (cloud * 3.6 + cloud * cloud * 9. + .06) * strike;
  if (uBolt.x > 0.) {
    vec2 b = vec2((az - uBolt.y) / .34 + .5, up / .55);
    if (b.x > 0. && b.x < 1. && b.y > 0. && b.y < 1.) {
      float v = textureLod(tBolts, vec2((b.x + uBolt.z) / 3., b.y), lod * .4).r;
      skyc += cold * (v * v * 30. + v * 1.2) * uBolt.x;
    }
  }
  // Rain hangs in the air: everything far off sinks into it, and it lights up with the flash.
  vec3 haze = vec3(.030, .043, .062) * uAmbient + cold * .30 * strike;
  float far = exp(-max(up, 0.) * 26.);
  vec3 c = mix(skyc, haze * 1.15, far * .55);
  vec3 trees = haze * mix(.20, .62, far);
  c = mix(trees, c, smoothstep(.25, .75, open));
  // A lawn running down to the trees, wet enough to shine a little.
  if (up < 0.) {
    float dist = 1.6 / max(-d.y, .004); // the window stands a little above the garden
    vec2 g = d.xz / max(-d.y, .004) * 1.6;
    float grass = noise(g * 1.3) * .5 + noise(g * 5.) * .3 + noise(g * 17.) * .2 * smoothstep(30., 5., dist);
    vec3 lawn = haze * (.16 + .26 * grass);
    c = mix(lawn, haze * .72, smoothstep(8., 90., dist));
  }
  // Nearer trees, stirred by the wind: the same skyline seen larger, from another side.
  float sway = sin(uTime * .9 + az * 5.) * .0035 + sin(uTime * 2.3 + az * 13.) * .0014;
  vec2 q = vec2(fract((az * .42 + sway * smoothstep(.0, .3, up)) / 6.2831853 + .27), (up + .055) * .62 / 3.14159265 + .5);
  float clump = smoothstep(.15, .5, abs(az + .08 + .12 * sin(az * 9.))); // leave the middle open
  float wood = (1. - smoothstep(.3, .7, textureLod(tStorm, q, max(0., lod - 1.4)).g)) * clump * smoothstep(-.050, -.035, up);
  c = mix(c, haze * .10, wood);
  return c;
}

// Drops clinging to the pane. p in metres; returns slope in xy and cover in z.
vec3 beads(vec2 p, float px, float size, float seed, float keep){
  vec2 g = p / size, id = floor(g);
  vec3 out3 = vec3(0.);
  vec3 r = h3(id + seed);
  float age = fract(uTime * (.012 + .02 * r.z) + r.x * 7.);
  float live = step(1. - keep, fract(r.y * 17.3 + floor(uTime * (.012 + .02 * r.z) + r.x * 7.) * .37));
  float rad = (.07 + .33 * r.z * r.z * r.z) * smoothstep(0., .12, age) * (1. - smoothstep(.93, 1., age));
  vec2 c = .5 + (r.xy - .5) * (1. - 2. * rad) * .9;
  vec2 q = (fract(g) - c) / max(rad, .001);
  q.y *= q.y > 0. ? .78 : 1.05;
  q.x += .15 * sin(r.x * 40. + q.y * 2.);
  q += (vec2(noise(p / size * 5. + 9.), noise(p / size * 5. + 31.)) - .5) * .55; // never a perfect circle
  float l = length(q);
  float aa = clamp(px / (rad * size + 1e-5), .15, .8);
  float m = (1. - smoothstep(1. - aa, 1. + aa * .4, l)) * live;
  return vec3(q * l, m * smoothstep(.45, 1.3, rad * size / px));
}

// Drops that gather, let go and run, each leaving a wet track.
vec4 runner(vec2 p, float w, float seed){
  float col = floor(p.x / w);
  vec3 r = h3(vec2(col, seed));
  float H = 1.5 + r.x;
  float speed = .035 + .07 * r.y;
  float t = uTime * speed + r.z * 9.;
  float fall = t + .10 * sin(t * 23. + r.x * 6.) * .5 + .045 * sin(t * 61.);
  float y = fract(-(p.y + fall) / H + r.y * 5.) * H; // 0 at the drop, growing upwards behind it
  float back = H - y;
  float lane = floor((p.y + fall) / H - r.y * 5.);
  float cx = (.5 + .30 * (h1(col * 3.7 + lane) - .5) + .10 * sin(p.y * 31. + r.x * 20.) + .05 * sin(p.y * 83. + r.y * 9.)) * w;
  float dx = p.x - col * w - cx;
  float on = step(.22, h1(col * 9.1 + lane * 5.3 + seed));
  float R = .0060 + .0034 * r.z;
  vec2 q = vec2(dx, back - R) / R;
  q.y *= q.y > 0. ? .62 : 1.;
  float l = length(q);
  float head = 1. - smoothstep(.75, 1.05, l);
  float len = .55 + .5 * r.y;
  float track = smoothstep(R * .85, R * .45, abs(dx)) * smoothstep(len, 0., back) * step(R, back);
  // Beads left behind in the track.
  float k = floor(p.y / .013);
  float rb = R * (.25 + .4 * h1(k + col * 7.)) * smoothstep(len, .05, back);
  vec2 qb = vec2(dx + (h1(k * 3. + col) - .5) * R * .7, (fract(p.y / .013) - .5) * .013) / max(rb, 1e-5);
  float lb = length(qb), bead = (1. - smoothstep(.7, 1.05, lb)) * step(R * 2., back);
  vec3 n = mix(vec3(dx / R * .5, 0., 0.) * track, vec3(qb * lb, 1.), bead);
  n = mix(n, vec3(q * l, 1.), head);
  return vec4(n.xy, max(head, bead) * on, track * on);
}

vec3 outside(vec3 ray){
  float t = (uPane.x - uCam.z) / ray.z;
  vec2 p = (uCam + ray * t).xy;
  // Old hand-blown glass: every quarry sits at its own slight angle and bends the view differently.
  float lw = uPane.z;
  float i = floor((p.x + uPane.y) / lw);
  float u = (p.x + uPane.y - i * lw - uPane.w) / ((lw - 2. * uPane.w) / 4.);
  float top = step(uRows.y, p.y);
  float dz = (lw - 2. * uPane.w) / 4. * 1.42;
  float v = (p.y - mix(uRows.x, uRows.z, top)) / dz;
  vec2 q = floor(vec2(v - u, v + u)) + i * 13. + top * 57.;
  vec2 tilt = (h3(q).xy - .5) * .014 + (vec2(noise(p * 21.), noise(p * 21. + 40.)) - .5) * .022;

  float px = length(fwidth(p)) * .7;
  // Distance to the nearest lead, and to the lower leads where water gathers.
  vec2 e = fract(vec2(v - u, v + u));
  float quarry = (lw - 2. * uPane.w) / 4. * .8176; // height of a unit cell, measured across the lead
  float lead = min(min(e.x, 1. - e.x), min(e.y, 1. - e.y)) * quarry - .0042;
  float low = min(e.x, e.y) * quarry - .0042;
  vec3 a = beads(p, px, .030, 3., .60), b = beads(p + .37, px, .016, 11., .5);
  vec4 r = runner(p, .053, 5.), s = runner(p + vec2(.021, .7), .083, 23.);
  float wet = max(r.w, s.w);
  vec3 drop = a.z > b.z ? a : b;
  drop.z *= 1. - wet;
  drop = mix(drop, vec3(r.xy, 1.), r.z);
  drop = mix(drop, vec3(s.xy, 1.), s.z);
  drop.z *= smoothstep(.0, .004, lead);
  // Water held along the lower leads of every quarry.
  float pool = .0035 + .0075 * pow(noise(p * vec2(46., 46.) + q), 2.);
  float held = smoothstep(pool, pool * .6, low);
  drop = mix(drop, vec3((noise(p * 90.) - .5) * .8, .9 - 1.7 * low / pool, 1.), held * .85);
  float mist = (.55 + .45 * noise(p * 3.)) * (1. - .85 * wet);

  vec3 through = storm(ray + vec3(tilt + r.xy * r.w * .05 + s.xy * s.w * .05, 0.) * -ray.z, .6 + 2.2 * mist);
  through *= 1. - .10 * mist;
  // A drop is a tiny lens: the scene upside down, dark at its rim.
  vec3 lens = storm(vec3(ray.x / -ray.z - drop.x * .95, ray.y / -ray.z - drop.y * .75 + .16, -1.), 2.6);
  float rim = smoothstep(1.05, .35, length(drop.xy));
  lens *= .62 + .55 * rim;
  lens += vec3(1., .5, .2) * .035 * smoothstep(.16, .0, length(drop.xy - vec2(.38, -.42))) * uWarm;
  vec3 c = mix(through, lens, drop.z);

  // Rain in the air outside, seen best when the lightning is behind it.
  vec2 k = vec2(atan(ray.x, -ray.z), ray.y / -ray.z);
  float fall = 0.;
  for (int n = 0; n < 3; n++) {
    float f = float(n);
    vec2 g = vec2((k.x + k.y * (.05 + .02 * f)) * (70. + 45. * f), k.y * (3.2 + f) + uTime * (5.2 - f * .8));
    float id = floor(g.x);
    g.y += h1(id + f * 31.) * 7.;
    float cell = h2(vec2(id, floor(g.y)) + f * 7.);
    float y = fract(g.y);
    fall += step(.55, cell) * smoothstep(.5, .1, abs(fract(g.x) - .5)) * smoothstep(0., .5, y) * smoothstep(1., .6, y) * (.5 - .12 * f);
  }
  c += storm(vec3(ray.x, .25 * -ray.z, ray.z), 6.) * fall * .16 * (1. - drop.z);
  return c;
}

#endif

vec3 tone(vec3 x){ return clamp((x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14), 0., 1.); }

void main(){
  vec3 ray = normalize(vRay);
  // Candles waver a little out of step with each other around the room.
  float f = uTime * 1.7;
  float flicker = 1. + .05 * (noise(vec2(f, 1.)) - .5) + .05 * (noise(vec2(f * 2.9, 7.)) - .5) * sin(vUv.x * 25. + 2.);
  vec3 warm = light(texture2D(tWarm, vUv).rgb) * uWarm * flicker;
  vec3 sky = light(texture2D(tSky, vUv).rgb) * (uAmbient + uFlash.x * uFlash.z * vec3(.85, .95, 1.1));
  vec3 c = warm + sky;
#ifdef STORM
  vec2 m = (vUv - uMaskRect.xy) / uMaskRect.zw;
  if (m.x > 0. && m.x < 1. && m.y > 0. && m.y < 1.) {
    float glass = texture2D(tMask, m).r;
    if (glass > .004) c += outside(ray) * glass;
  }
#endif
  c = pow(tone(c), vec3(1. / 2.2));
  c += (h2(gl_FragCoord.xy) - .5) / 255. * 1.6;
  gl_FragColor = vec4(c, 1.);
}`;

const loader = new THREE.TextureLoader();
async function load(url, { format, filter = true, wrap } = {}) {
  const t = await loader.loadAsync(url);
  t.colorSpace = THREE.NoColorSpace;
  if (format) t.format = format;
  t.anisotropy = 4;
  t.generateMipmaps = filter;
  t.minFilter = filter ? THREE.LinearMipmapLinearFilter : THREE.LinearFilter;
  if (wrap) t.wrapS = THREE.RepeatWrapping;
  return t;
}

function shell(depth, dw, dh) {
  const W = 512;
  const H = 256;
  const pos = new Float32Array((W + 1) * (H + 1) * 3);
  const uv = new Float32Array((W + 1) * (H + 1) * 2);
  const at = (x, y) => depth[Math.min(dh - 1, Math.max(0, y)) * dw + ((x % dw) + dw) % dw];
  for (let j = 0, n = 0; j <= H; j++) {
    for (let i = 0; i <= W; i++, n++) {
      const u = i / W;
      const v = j / H;
      const x = u * dw - 0.5;
      const y = v * dh - 0.5;
      const fx = x - Math.floor(x);
      const fy = y - Math.floor(y);
      const [a, b] = [Math.floor(x), Math.floor(y)];
      const d = (at(a, b) * (1 - fx) + at(a + 1, b) * fx) * (1 - fy) + (at(a, b + 1) * (1 - fx) + at(a + 1, b + 1) * fx) * fy;
      const lon = (u - 0.5) * Math.PI * 2;
      const lat = (0.5 - v) * Math.PI;
      pos[n * 3] = Math.sin(lon) * Math.cos(lat) * d;
      pos[n * 3 + 1] = Math.sin(lat) * d + EYE;
      pos[n * 3 + 2] = -Math.cos(lon) * Math.cos(lat) * d;
      uv[n * 2] = u;
      uv[n * 2 + 1] = 1 - v;
    }
  }
  const index = new Uint32Array(W * H * 6);
  for (let j = 0, k = 0; j < H; j++) {
    for (let i = 0; i < W; i++) {
      const a = j * (W + 1) + i;
      const c = a + W + 1;
      index.set([a, c, a + 1, a + 1, c, c + 1], k);
      k += 6;
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  g.setIndex(new THREE.BufferAttribute(index, 1));
  return g;
}

/** Timing of the storm. Flashes are soft and never faster than about three a second. */
function weather(u) {
  let next = 4;
  let pulses = [];
  let start = 0;
  return (t) => {
    if (t > next) {
      start = t;
      const n = 1 + Math.floor(Math.random() * 3);
      const power = 0.45 + Math.random() * 0.55;
      pulses = Array.from({ length: n }, (_, i) => ({ at: i * 0.36 + Math.random() * 0.08, p: power * (i ? 0.35 + Math.random() * 0.5 : 0.85) }));
      u.uFlash.value.y = (Math.random() - 0.5) * 1.3;
      u.uBolt.value.y = u.uFlash.value.y;
      u.uBolt.value.z = Math.floor(Math.random() * 3);
      u.uBolt.value.w = Math.random() < 0.4 ? power : 0;
      thunder(power, u.uFlash.value.y);
      next = t + 9 + Math.random() * 17;
    }
    let f = 0;
    for (const { at, p } of pulses) {
      const d = t - start - at;
      if (d > 0) f = Math.max(f, p * Math.min(1, d / 0.05) * Math.exp(-d * 4.2));
    }
    u.uFlash.value.x = f;
    u.uBolt.value.x = u.uBolt.value.w * Math.max(0, 1 - Math.max(0, t - start - 0.12) * 3.2) * Math.min(1, (t - start) / 0.04) * (t > start ? 1 : 0);
  };
}

export function photoPlace(dir) {
  const room = new THREE.Group();
  room.userData.photo = true; // the reader is kept in the seat it was rendered from
  room.userData.ready = (async () => {
    const meta = await (await fetch(`${dir}/place.json`)).json();
    const [warm, sky, depth] = await Promise.all([
      load(`${dir}/warm.webp`), load(`${dir}/sky.webp`), fetch(`${dir}/depth.bin`).then((r) => r.arrayBuffer()),
    ]);
    const live = meta.pane && await Promise.all([
      load(`${dir}/mask.webp`, { format: THREE.RedFormat }), load(`${dir}/storm.webp`, { wrap: true }), load(`${dir}/bolts.webp`, { format: THREE.RedFormat }),
    ]);
    const metres = Float32Array.from(new Uint16Array(depth), (v) => v / 4096);
    const uniforms = {
      tWarm: { value: warm }, tSky: { value: sky },
      uFlash: { value: new THREE.Vector4(0, 0, meta.flash, 0) }, uBolt: { value: new THREE.Vector4() },
      uTime: { value: 0 }, uWarm: { value: meta.warm }, uAmbient: { value: meta.ambient }, uCam: { value: new THREE.Vector3() },
    };
    if (live) {
      ['tMask', 'tStorm', 'tBolts'].forEach((k, i) => { uniforms[k] = { value: live[i] }; });
      for (const [k, v] of [['uMaskRect', meta.mask], ['uPane', meta.pane], ['uRows', meta.rows]]) uniforms[k] = { value: new THREE.Vector4(...v) };
    }
    const mesh = new THREE.Mesh(shell(metres, meta.depth[0], meta.depth[1]), new THREE.ShaderMaterial({ defines: live ? { STORM: 1 } : {}, vertexShader: VERT, fragmentShader: FRAG, uniforms, side: THREE.DoubleSide, depthTest: true, depthWrite: true }));
    mesh.frustumCulled = false;
    mesh.renderOrder = -10;
    const step = weather(uniforms);
    const inverse = new THREE.Matrix4();
    mesh.onBeforeRender = (renderer, _scene, camera) => {
      const t = room.userData.clock ?? performance.now() / 1000;
      uniforms.uTime.value = t % 3600;
      if (live && room.userData.clock == null) step(t);
      uniforms.uCam.value.setFromMatrixPosition(camera.matrixWorld).applyMatrix4(inverse.copy(mesh.matrixWorld).invert());
      mesh.material.uniformsNeedUpdate = true;
    };
    mesh.onAfterRender = (renderer) => renderer.clearDepth(); // the page is always in front of the room
    room.userData.uniforms = uniforms;
    room.add(mesh);
  })();
  return room;
}
