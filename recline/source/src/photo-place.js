// Path-traced surroundings. A room is rendered ahead of time (scripts/places) from each of its seats into separate
// layers of light, and blended live here: lamplight can flicker, and lightning can light the room, without real-time
// lighting. The picture is wrapped on a mesh shaped by its own depth, so both eyes and small head movements see true
// parallax. What is outside the window is drawn live, through rain on the glass.
import * as THREE from 'three';
import { thunder } from './ambience.js';
import { MOODS } from './moods.js';

export const EYE = 1.25; // height of the seat's eye point in the rendered rooms

export const VERT = /* glsl */`
varying vec2 vUv; varying vec3 vLocal; varying vec3 vRay;
uniform vec3 uCam;
void main(){
  vUv = uv; vLocal = position; vRay = position - uCam;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.);
}`;

// Noise, the layers' encoding, the storm and whatever falls from the sky: shared with woods.js.
export const WEATHER = /* glsl */`
precision highp float;
varying vec2 vUv; varying vec3 vLocal; varying vec3 vRay;
uniform sampler2D tWarm, tSky, tSun, tMask, tStorm, tBolts, tTrees, tView;
uniform vec4 uMaskRect, uPane, uRows, uFlash, uBolt;
uniform float uTime, uWarm, uAmbient, uFade, uSeen, uWet, uRain, uSnow, uCalm;
uniform vec3 uSky, uSun;
uniform vec3 uCam;

float h1(float n){ return fract(sin(n * 127.1) * 43758.5453); }
float h2(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
vec3 h3(vec2 p){ vec3 q = fract(vec3(p.xyx) * vec3(.1031, .1030, .0973)); q += dot(q, q.yxz + 33.33); return fract((q.xxy + q.yzz) * q.zyx); }
float noise(vec2 p){
  vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f);
  return mix(mix(h2(i), h2(i + vec2(1, 0)), f.x), mix(h2(i + vec2(0, 1)), h2(i + 1.), f.x), f.y);
}
vec3 tone(vec3 x){ return clamp((x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14), 0., 1.); }
// The layers hold x / (1 + x), gamma encoded: fine steps in the shadows, and room for a flame.
vec3 light(vec3 t){ vec3 x = pow(t, vec3(2.2)); return x / max(1. - x, .004); }

vec2 toUv(vec3 d){ return vec2(atan(d.x, -d.z) / 6.2831853 + .5, asin(clamp(d.y, -1., 1.)) / 3.14159265 + .5); }

// The storm in direction d (any length). lod blurs it. The trees stand in three depths, each with more
// rain in front of it than the one before.
vec3 storm(vec3 d, float lod){
  d = normalize(d);
  float az = atan(d.x, -d.z);
  float up = asin(clamp(d.y, -1., 1.));
  vec2 uv = vec2(fract(az / 6.2831853) - .5, up / 3.14159265 + .5);
  uv.x = az / 6.2831853 + .5;
  vec4 t = textureLod(tStorm, uv, lod);
  float cloud = t.r * t.r;
  // Lightning inside the cloud: brightest around the strike, picking out the shapes of the clouds.
  float da = az - uFlash.y;
  float near = exp(-da * da * 2.6) * exp(-pow(max(up - .28, 0.) * 2.1, 2.));
  vec3 cold = vec3(.70, .80, 1.);
  float strike = uFlash.x * (.20 + 1.5 * near);
  vec3 skyc = (cloud * .85 + .035) * vec3(.52, .74, 1.05) * uAmbient + cold * (cloud * 3.6 + cloud * cloud * 9. + .06) * strike;
  if (uBolt.x > 0.) {
    vec2 b = vec2((az - uBolt.y) / .34 + .5, up / .55);
    if (b.x > 0. && b.x < 1. && b.y > 0. && b.y < 1.) {
      float v = textureLod(tBolts, vec2((b.x + uBolt.z) / 3., b.y), lod * .4).r;
      skyc += cold * (v * v * 45. + v * 2.2) * uBolt.x;
    }
  }
  // Rain hangs in the air: everything far off sinks into it, and it lights up with the flash.
  vec3 haze = vec3(.030, .043, .062) * uAmbient + cold * .22 * strike;
  if (uCalm > 0.) {
    // A clear night instead: stars, a small moon, and what is left of the clouds, thin and lit by it.
    float off = distance(d, normalize(vec3(-.30, .42, -1.)));
    float thin = smoothstep(.25, .85, t.r) * .5;
    vec3 moon = vec3(.80, .88, 1.);
    vec2 g = vec2(az * cos(up), up) * 70.;
    vec3 r = h3(floor(g) + vec2(213., 171.));
    float star = smoothstep(.09, .0, length(fract(g) - .2 - r.xy * .6)) * step(.88, r.z) * (.7 + .3 * sin(uTime * (1. + 2. * r.x) + r.y * 40.));
    skyc = mix(vec3(.030, .046, .082), vec3(.008, .014, .034), smoothstep(0., .8, up)) + thin * moon * (.022 + .10 * exp(-off * 4.));
    skyc += star * .32 * (1. - thin) * smoothstep(.05, .4, up) * step(lod, 1.);
    skyc += moon * (smoothstep(.0135, .0115, off) * 1.6 + exp(-off * 14.) * .07);
    haze = vec3(.022, .032, .050);
  }
  vec3 c = mix(skyc, haze * 1.15, exp(-max(up, 0.) * 26.) * .34);
  float lift = clamp((up + .1) * 1.6, 0., 1.);
  float gust = noise(vec2(uTime * .35, az * 1.5)) * lift;
  vec2 sway = vec2((sin(uTime * 1.1 + up * 6.) * .5 + sin(uTime * 2.7 + up * 17. + az * 9.) * .25) * .010 * gust, 0.);
  vec2 q = vec2(az / 2.617994 + .5, (up + .1047) / .872665);
  bool wood = abs(q.x - .5) < .495 && q.y > 0. && q.y < 1.;
  if (wood && up > -.012) c = mix(c, haze * .42, textureLod(tTrees, q + sway * .2, lod * .8).r);
  // A lawn running down to the trees, wet enough to shine a little.
  if (up < 0.) {
    float dist = 1.6 / max(-d.y, .004); // the window stands a little above the garden
    vec2 g = d.xz / max(-d.y, .004) * 1.6;
    float grass = noise(g * 1.3) * .5 + noise(g * 5.) * .3 + noise(g * 17.) * .2 * smoothstep(30., 5., dist);
    vec3 lawn = haze * (.16 + .26 * grass);
    c = mix(lawn, haze * .72, smoothstep(8., 90., dist));
  }
  if (wood) {
    c = mix(c, haze * .17, textureLod(tTrees, q + sway * .5, lod * .8).g);
    c = mix(c, haze * .04, textureLod(tTrees, q + sway, lod * .7).b);
  }
  return c;
}

// Whatever is out there: the live storm, or a photographed landscape in calmer moods.
vec3 scene(vec3 d, float lod){
  if (uSeen <= 0.) return storm(d, lod);
  d = normalize(d);
  vec2 uv = vec2(atan(d.x, -d.z) / 6.2831853 + .5, (asin(clamp(d.y, -1., 1.)) * 57.29578 + 20.) / 110.);
  // The picture stops 20 degrees below the horizon: from there down, fold its lowest 6 degrees back and forth, for more ground instead of streaks.
  float v = uv.y < 0. ? .055 - abs(mod(-uv.y, .11) - .055) : uv.y;
  return light(textureLod(tView, vec2(uv.x, clamp(v, .002, .998)), lod).rgb) * uSeen;
}

// Rain in the air, seen best when lightning is behind it.
float rainfall(vec3 ray){
  vec2 k = vec2(atan(ray.x, -ray.z), ray.y / length(ray.xz));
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
  return fall * smoothstep(3., 1.2, abs(k.y));
}

// Snow: soft flakes in five depths, the nearer ones larger and quicker, all wandering as they come down.
float snowfall(vec3 ray){
  vec2 k = vec2(atan(ray.x, -ray.z), ray.y / length(ray.xz));
  float c = 0.;
  for (int n = 0; n < 5; n++) {
    float f = float(n);
    float s = 9. + 8. * f;
    vec2 g = vec2(k.x * s + .5 * sin(uTime * (.35 + .07 * f) + k.y * 3. + f * 2.) + uTime * .12, k.y * s + uTime * (1.0 + .25 * f));
    vec2 id = floor(g);
    vec3 r = h3(id + f * 19.);
    float d = length(fract(g) - .5 - (r.xy - .5) * .6);
    float rad = .05 + .07 * r.z;
    c += step(.35, r.z) * smoothstep(rad, rad * .25, d) * (.9 - .13 * f);
  }
  return c * smoothstep(4., 1.5, abs(k.y));
}

vec3 weather(vec3 c, vec3 ray){
  vec3 haze = scene(vec3(ray.x, .25 * length(ray.xz), ray.z), 6.);
  if (uRain > 0.) c += haze * rainfall(ray) * .16 * uRain;
  if (uSnow > 0.) c = mix(c, haze * 1.15 + .12, min(1., snowfall(ray)) * .85 * uSnow);
  return c;
}

`;

const FRAG = /* glsl */`${WEATHER}
#ifdef PANE
// Drops clinging to the pane. p in metres; returns slope in xy and cover in z.
vec3 beads(vec2 p, float px, float size, float seed, float keep){
  vec2 g = p / size, id = floor(g);
  vec3 out3 = vec3(0.);
  vec3 r = h3(id + seed);
  float age = fract(uTime * (.012 + .02 * r.z) + r.x * 7.);
  float live = step(1. - keep, fract(r.y * 17.3 + floor(uTime * (.012 + .02 * r.z) + r.x * 7.) * .37));
  float rad = (.10 + .30 * r.z * r.z) * smoothstep(0., .12, age) * (1. - smoothstep(.93, 1., age));
  vec2 c = .5 + (r.xy - .5) * (1. - 2. * rad) * .9;
  vec2 q = (fract(g) - c) / max(rad, .001);
  q.y *= q.y > 0. ? .78 : 1.05;
  q.x += .15 * sin(r.x * 40. + q.y * 2.);
  q += (vec2(noise(p / size * 5. + 9.), noise(p / size * 5. + 31.)) - .5) * .34; // never a perfect circle
  float l = length(q);
  float aa = clamp(px / (rad * size + 1e-5), .15, .8);
  float m = (1. - smoothstep(1. - aa, 1. + aa * .4, l)) * live;
  return vec3(q * l, m * smoothstep(.9, 2.2, rad * size / px));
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
  float on = step(.12, h1(col * 9.1 + lane * 5.3 + seed));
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

vec3 pane(vec3 ray){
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
  vec2 tilt = (h3(q).xy - .5) * .014 + (vec2(noise(p * 21.), noise(p * 21. + 40.)) - .5) * .009;

  if (uWet <= 0.) return weather(scene(ray + vec3(tilt * .35, 0.) * -ray.z, .2), ray);
  float px = length(fwidth(p)) * .7;
  // Distance to the nearest lead, and to the lower leads where water gathers.
  vec2 e = fract(vec2(v - u, v + u));
  float quarry = (lw - 2. * uPane.w) / 4. * .8176; // height of a unit cell, measured across the lead
  float lead = min(min(e.x, 1. - e.x), min(e.y, 1. - e.y)) * quarry - .0042;
  float low = min(e.x, e.y) * quarry - .0042;
  vec3 a = beads(p, px, .036, 3., .72), b = beads(p + .37, px, .019, 11., .55);
  vec4 r = runner(p, .047, 5.), s = runner(p + vec2(.021, .7), .069, 23.);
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

  drop.z *= uWet;
  mist *= uWet;
  if (uSeen > 0.) tilt *= .35;
  vec3 through = scene(ray + vec3(tilt + r.xy * r.w * .05 + s.xy * s.w * .05, 0.) * -ray.z, .6 + 2.2 * mist);
  through *= 1. - .10 * mist;
  // A drop is a tiny lens: the scene upside down, dark at its rim.
  vec3 lens = scene(vec3(ray.x / -ray.z - drop.x * .95, ray.y / -ray.z - drop.y * .75 + .16, -1.), 2.6);
  float rim = smoothstep(1.05, .35, length(drop.xy));
  lens *= .62 + .55 * rim;
  lens += vec3(1., .5, .2) * .035 * smoothstep(.16, .0, length(drop.xy - vec2(.38, -.42))) * uWarm;
  vec3 c = mix(through, min(lens, through * 2.2 + .03), drop.z * .85); // water shows by bending the view, not by glowing

  return mix(weather(c, ray), c, drop.z);
}
#endif

vec3 outside(vec3 ray){
#ifdef PANE
  return pane(ray);
#else
  return weather(scene(ray + (vec3(noise(ray.xy * 60.), noise(ray.yz * 60. + 9.), 0.) - .5) * .0025 * length(ray), .3), ray);
#endif
}

void main(){
  vec3 ray = normalize(vRay);
  // Candles waver a little out of step with each other around the room.
  float f = uTime * 1.7;
  float flicker = 1. + .05 * (noise(vec2(f, 1.)) - .5) + .05 * (noise(vec2(f * 2.9, 7.)) - .5) * sin(vUv.x * 25. + 2.);
  vec3 warm = light(texture2D(tWarm, vUv).rgb) * uWarm * flicker;
  vec3 sky = light(texture2D(tSky, vUv).rgb) * (uSky + uFlash.x * uFlash.z * vec3(.85, .95, 1.1));
  float glass = 0.;
#ifdef GLASS
  vec2 m = (vUv - uMaskRect.xy) / uMaskRect.zw;
  if (m.x > 0. && m.x < 1. && m.y > 0. && m.y < 1.) glass = texture2D(tMask, m).r;
  warm *= 1. - glass * (uSeen > 0. ? .9 : .45); // candles mirrored in the panes: faint at night, lost by day
#endif
  vec3 c = warm + sky;
  if (uSun.r > 0.) c += light(texture2D(tSun, vUv).rgb) * uSun;
  // Highlights are eased off by brightness, not channel by channel, so that firelight stays amber and sunlit cloth keeps its color.
  float l = dot(c, vec3(.2126, .7152, .0722));
  if (l > .3) c *= (.3 + (l - .3) / (1. + (l - .3) * .75)) / l;
#ifdef GLASS
  if (glass > .004) c += outside(ray) * glass;
#endif
  c = pow(tone(c * uFade), vec3(1. / 2.2));
  c += (h2(gl_FragCoord.xy) - .5) / 255. * 1.6;
  gl_FragColor = vec4(c, 1.);
}`;

const loader = new THREE.TextureLoader();
export async function load(url, { format, filter = true, wrap } = {}) {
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
      pos[n * 3 + 1] = Math.sin(lat) * d;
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
export function lightning(u) {
  let next = 4;
  let pulses = [];
  let start = 0;
  return (t, on) => {
    if (!on) { next = Math.max(next, t + 4); u.uFlash.value.x = u.uBolt.value.x = 0; pulses = []; return; }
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

const shared = new Map();
/** Pictures of the outdoors, used by every room that has a window. */
export const view = (name) => {
  if (!shared.has(name)) shared.set(name, load(`./views/${name}.webp`, { wrap: true }));
  return shared.get(name);
};

export const blank = new THREE.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1);
blank.needsUpdate = true;
export const settle = (x, to, k) => x + (to - x) * k;

/**
 * A rendered room. `userData.photo` tells the reader to keep the room around the seat it was pictured from.
 * `userData.move(seat, mood)` changes either and resolves once it shows; `userData.seats` holds their names after `ready`.
 */
export function photoPlace(dir) {
  const room = new THREE.Group();
  const { userData } = room;
  userData.photo = true;
  const uniforms = {
    tWarm: { value: blank }, tSky: { value: blank }, tSun: { value: blank }, tMask: { value: blank },
    tStorm: { value: blank }, tTrees: { value: blank }, tBolts: { value: blank }, tView: { value: blank },
    uFlash: { value: new THREE.Vector4() }, uBolt: { value: new THREE.Vector4() },
    uMaskRect: { value: new THREE.Vector4() }, uPane: { value: new THREE.Vector4() }, uRows: { value: new THREE.Vector4() },
    uTime: { value: 0 }, uWarm: { value: 1 }, uAmbient: { value: 1 }, uFade: { value: 0 },
    uSeen: { value: 0 }, uWet: { value: 1 }, uRain: { value: 1 }, uSnow: { value: 0 }, uCalm: { value: 0 },
    uSky: { value: new THREE.Vector3() }, uSun: { value: new THREE.Vector3() }, uCam: { value: new THREE.Vector3() },
  };
  userData.uniforms = uniforms;
  const mesh = new THREE.Mesh(new THREE.BufferGeometry(), null);
  mesh.matrixAutoUpdate = false;
  mesh.frustumCulled = false;
  mesh.renderOrder = -10;
  mesh.visible = false;
  room.add(mesh);
  const step = lightning(uniforms);
  const inverse = new THREE.Matrix4();
  let meta;
  let sat = null;
  let mood = null;
  let turn = 0;
  let fade = 1;
  let last = 0;
  mesh.onBeforeRender = (_renderer, _scene, camera) => {
    const t = userData.clock ?? performance.now() / 1000;
    if (t !== last) {
      uniforms.uFade.value = userData.clock != null ? 1 : settle(uniforms.uFade.value, fade, 1 - Math.exp(-Math.min(0.1, t - last) * 7));
      last = t;
    }
    uniforms.uTime.value = t % 3600;
    if (userData.clock == null) step(t, MOODS[mood]?.flash);
    uniforms.uCam.value.setFromMatrixPosition(camera.matrixWorld).applyMatrix4(inverse.copy(mesh.matrixWorld).invert());
    mesh.material.uniformsNeedUpdate = true;
  };
  mesh.onAfterRender = (renderer) => renderer.clearDepth(); // the page is always in front of the room

  userData.info = (async () => {
    meta = await (await fetch(`${dir}/place.json`)).json();
    userData.seats = meta.seats.map((s) => s.label);
    if (meta.pane) uniforms.uPane.value.set(...meta.pane);
    if (meta.rows) uniforms.uRows.value.set(...meta.rows);
    uniforms.uAmbient.value = meta.ambient;
    mesh.material = new THREE.ShaderMaterial({
      defines: { ...(meta.seats.some((s) => s.mask) && { GLASS: 1 }), ...(meta.pane && { PANE: 1 }) },
      vertexShader: VERT, fragmentShader: FRAG, uniforms, side: THREE.DoubleSide,
    });
  })();

  async function sit(k) {
    const s = meta.seats[k];
    const at = `${dir}/${s.dir}`;
    const [warm, sky, sun, mask, depth] = await Promise.all([
      load(`${at}/warm.webp`), load(`${at}/sky.webp`), load(`${at}/sun.webp`),
      s.mask ? load(`${at}/mask.webp`, { format: THREE.RedFormat }) : blank,
      fetch(`${at}/depth.bin`).then((r) => r.arrayBuffer()),
    ]);
    return () => {
      for (const [key, v] of [['tWarm', warm], ['tSky', sky], ['tSun', sun], ['tMask', mask]]) {
        if (uniforms[key].value !== blank) uniforms[key].value.dispose();
        uniforms[key].value = v;
      }
      if (s.mask) uniforms.uMaskRect.value.set(...s.mask);
      const place = new THREE.Matrix4().makeRotationY(-s.turn * Math.PI / 180).setPosition(...s.at);
      mesh.geometry.dispose();
      mesh.geometry = shell(Float32Array.from(new Uint16Array(depth), (v) => v / 4096), ...meta.depth).applyMatrix4(place);
      mesh.matrix.makeTranslation(0, EYE, 0).multiply(place.invert());
      mesh.matrixWorldNeedsUpdate = true;
      sat = k;
      mesh.visible = true;
    };
  }

  async function feel(id) {
    const m = MOODS[id];
    const [picture, storm, trees, bolts] = await Promise.all(
      m.view ? [view(meta.views?.[id] ?? m.view)] : [blank, view('storm'), view('trees'), view('bolts')],
    );
    return () => {
      uniforms.tView.value = picture;
      if (storm) Object.assign(uniforms.tStorm, { value: storm }), Object.assign(uniforms.tTrees, { value: trees }), Object.assign(uniforms.tBolts, { value: bolts });
      const tune = meta.tune?.[id] ?? {}; // a room may want less firelight, or more daylight, in one mood
      uniforms.uWarm.value = meta.warm * m.warm * (tune.warm ?? 1);
      if (m.sky) uniforms.uSky.value.set(...m.sky).multiplyScalar((meta.day ?? 1) * (tune.sky ?? 1));
      else uniforms.uSky.value.set(...meta.night).multiplyScalar(meta.ambient);
      uniforms.uSun.value.set(...(m.sun ?? [0, 0, 0]));
      uniforms.uSeen.value = m.view ? m.seen : 0;
      uniforms.uWet.value = m.wet;
      uniforms.uRain.value = m.rain;
      uniforms.uSnow.value = m.snow;
      uniforms.uCalm.value = m.view || m.flash ? 0 : 1;
      uniforms.uFlash.value.z = meta.flash;
      mood = id;
    };
  }

  /** Dims the room, changes seat or weather, and brings it back. The latest request wins. */
  userData.move = async (k, id) => {
    const mine = ++turn;
    await userData.info;
    k = Math.min(k, meta.seats.length - 1);
    if (mine !== turn || (k === sat && id === mood)) return;
    const jobs = await Promise.all([k !== sat && sit(k), id !== mood && feel(id)]);
    if (mine !== turn) { return; }
    if (sat !== null) {
      fade = 0;
      await new Promise((r) => setTimeout(r, 350));
      if (mine !== turn) { fade = 1; return; }
    }
    for (const apply of jobs) if (apply) apply();
    userData.now = { seat: k, mood: id };
    fade = 1;
  };
  return room;
}
