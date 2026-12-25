// Photographed places: real 360-degree pictures, relit to suit the mood. Alpha in each picture marks open sky, which is
// replaced; the rest is graded, fogged or lit by lightning. The ground is brought in to where it would really be, so
// that it has depth in the headset, and fireflies are true points in space.
import * as THREE from 'three';
import { EYE, VERT, WEATHER, blank, lightning, load, settle, view } from './photo-place.js';
import { MOODS } from './moods.js';

const FRAG = /* glsl */`${WEATHER}
uniform sampler2D tPhoto;
uniform float uGain, uStars, uFlat, uGrey, uMist, uSkyMist, uOwnSky, uCanopy, uCover, uLamps, uLampAt, uLift, uDeep, uSolid;
uniform vec3 uLand, uLow, uMid, uHigh, uGlow, uFog;
void main(){
  vec3 ray = normalize(vLocal);
  float up = asin(clamp(ray.y, -1., 1.));
  float az = atan(ray.x, -ray.z);
  vec4 t = texture2D(tPhoto, vec2(1.5 - vUv.x, vUv.y)); // the sphere is seen from inside, which would mirror it
  float open = clamp((1. - t.a) / .88, 0., 1.);
  vec3 c = light(t.rgb) * uGain;
  vec3 photo = c;
  float l = dot(c, vec3(.2126, .7152, .0722));
  c *= 1. + uLift * exp(-l * 12.); // eyes get used to the dark
  if (uFlat > 0. && uSolid < .5) {
    // The old sky's light leaks round the edges of leaves: anything pale and bluish overhead is let through to the new one.
    float blue = c.b / max(max(c.r, c.g), 1e-4);
    float leak = smoothstep(.62, .92, blue) * smoothstep(.12, .6, l) * smoothstep(.12, .4, up);
    open = max(open, leak);
  }
  // Sunlit patches are pulled in, or the wood would look like noon with the lights turned down.
  if (uFlat > 0.) c = mix(c, vec3(l) * vec3(1.04, 1., .93), .85 * smoothstep(2.5, 9., l)); // near white, the stored color is mostly noise
  if (uFlat > 0.) c = c / (1. + l * uFlat) * pow(l * uFlat / (1. + l * uFlat), .7) * 1.5; // shadows stay deep
  c = mix(c, vec3(dot(c, vec3(.2126, .7152, .0722))), uGrey) * uLand;
  c *= mix(1., 1.35 * l / (l + .22), uDeep); // night gathers in the shadows first
  c *= mix(1., uCanopy, smoothstep(.1, .9, up)); // leaves overhead are seen against the light
  if (uLamps > 0. && uFlat > 0.) {
    // Lamps stay lit: whatever is bright and warm. The very brightest are stored as plain white, so they get their warmth back here.
    float warm = smoothstep(.45, .8, 1. - photo.b / max(photo.r, 1e-4)) * smoothstep(1.02, 1.25, photo.r / max(photo.g, 1e-4));
    float white = smoothstep(uLampAt * 6., uLampAt * 12., l) * step(1., uLampAt);
    c += mix(photo * warm, min(l, 5.) * vec3(1., .66, .34), white) * smoothstep(uLampAt, uLampAt * 4.6, l) * uLamps * .5;
  }
  if (uFlash.x > 0.) c += photo * vec3(.55, .66, .85) * uFlash.x * .55;

  vec3 s;
  if (uOwnSky > 0.) s = min(photo, vec3(2.4)) * .48;
  else if (uSeen < 0.) s = storm(vec3(ray.x, max(ray.y, .02), ray.z), 0.) * .7 + uFog * 1.6;
  else {
    float h = clamp(up / 1.3, 0., 1.);
    s = mix(mix(uLow, uMid, smoothstep(0., .3, h)), uHigh, smoothstep(.12, .75, h));
    s += uGlow * exp(-pow(az / .9, 2.)) * exp(-h * 5.);
    if (uStars > 0.) {
      vec2 g = vec2(az * cos(up), up) * 70.;
      vec3 r = h3(floor(g));
      s += smoothstep(.09, .0, length(fract(g) - .2 - r.xy * .6)) * step(.86, r.z) * uStars * (.6 + .4 * sin(uTime * (1. + 3. * r.x) + r.y * 40.)) * smoothstep(.15, .7, up);
    }
  }
  if (uMist > 0.) {
    // How far off things are is unknown, but in a wood the far ones crowd round the horizon.
    float far = exp(-pow(max(abs(up) - .02, 0.) * (up < 0. ? 3.4 : 1.25), 1.15)) * mix(.72, 1.08, smoothstep(.05, .7, l)); // and brighter ones are farther
    float drift = .75 + .5 * noise(vec2(az * 2.4 + uTime * .015, up * 7.)) ;
    float inside = mix(1., smoothstep(.02, .2, dot(photo, vec3(.2126, .7152, .0722))), uCover); // none on the dark walls of a shelter
    c = mix(c, uFog, clamp(far * uMist * drift * (1. - .7 * uCover) * inside, 0., .97));
    s = mix(s, uFog, min(1., uMist) * uSkyMist);
  }
  c = mix(c, s, open);
  vec3 haze = mix(uFog, vec3(.05, .06, .08), step(uSeen, -.5)) + vec3(.7, .8, 1.) * uFlash.x * .25;
  float out_ = mix(1., open, uCover); // under a roof the weather stays outside
  if (uRain > 0.) c += haze * rainfall(ray) * .42 * uRain * out_;
  if (uSnow > 0.) c = mix(c, haze * 1.4 + .1, min(1., snowfall(ray)) * .85 * uSnow * out_);
  c = pow(tone(c * uFade), vec3(1. / 2.2));
  c += (h2(gl_FragCoord.xy) - .5) / 255. * 1.6;
  gl_FragColor = vec4(c, 1.);
}`;

// Grades: land tint, low, middle (as low if left out) and high sky, a glow on the horizon ahead, fog color.
const GRADE = {
  storm: { canopy: 0.4, land: [0.21, 0.26, 0.32], flat: 3.5, low: [0, 0, 0], high: [0, 0, 0], glow: [0, 0, 0], fog: [0.028, 0.037, 0.048], mist: 0.30, grey: 0.4, stars: 0, own: 0, seen: -1 },
  sunny: { canopy: 1, land: [0.50, 0.47, 0.41], flat: 0, low: [0, 0, 0], high: [0, 0, 0], glow: [0, 0, 0], fog: [1, 0.95, 0.8], mist: 0, grey: 0, stars: 0, own: 1, seen: 1 },
  dusk: { canopy: 0.28, land: [0.27, 0.285, 0.35], deep: 1, flat: 3, low: [0.44, 0.185, 0.10], mid: [0.165, 0.092, 0.112], high: [0.022, 0.036, 0.10], glow: [0.75, 0.28, 0.06], fog: [0.046, 0.047, 0.066], mist: 0.26, skyMist: 0.3, grey: 0.05, stars: 0.3, own: 0, seen: 1 },
  fog: { canopy: 0.6, land: [0.50, 0.54, 0.55], flat: 3, low: [0.27, 0.29, 0.305], high: [0.27, 0.29, 0.305], glow: [0, 0, 0], fog: [0.24, 0.26, 0.275], mist: 0.85, grey: 0.35, stars: 0, own: 0, seen: 1 },
  snow: { canopy: 0.65, land: [0.62, 0.68, 0.77], flat: 2.2, low: [0.36, 0.385, 0.43], high: [0.25, 0.28, 0.33], glow: [0, 0, 0], fog: [0.33, 0.355, 0.40], mist: 0.5, grey: 0.5, stars: 0, own: 0, seen: 1 },
  night: { canopy: 0.25, land: [0.15, 0.18, 0.26], deep: 1, flat: 3, low: [0.040, 0.058, 0.098], mid: [0.020, 0.032, 0.066], high: [0.008, 0.014, 0.036], glow: [0.012, 0.018, 0.028], fog: [0.026, 0.034, 0.052], mist: 0.24, skyMist: 0.3, grey: 0.45, stars: 0.6, own: 0, seen: 1 },
};

function ground() {
  const g = new THREE.SphereGeometry(1, 128, 96);
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const y = p.getY(i);
    const d = y < 0 ? Math.min(16, 1.55 / Math.max(-y, 0.02)) : 16;
    p.setXYZ(i, p.getX(i) * d, y * d, p.getZ(i) * d);
  }
  return g;
}

function swarm(n) {
  const pos = new Float32Array(n * 3);
  const seed = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) {
    const a = Math.random() * Math.PI * 2;
    const d = 1.6 + Math.random() ** 0.7 * 9;
    pos.set([Math.sin(a) * d, 0.15 + Math.random() ** 1.6 * 2.6, Math.cos(a) * d], i * 3);
    seed.set([Math.random(), Math.random(), Math.random()], i * 3);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.setAttribute('seed', new THREE.BufferAttribute(seed, 3));
  const m = new THREE.ShaderMaterial({
    // Not marked transparent, or they would be drawn after the page and drift across the words.
    depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending,
    uniforms: { uTime: { value: 0 }, uFade: { value: 1 }, uSize: { value: 1 } },
    vertexShader: /* glsl */`
      attribute vec3 seed; uniform float uTime, uSize; varying float vOn;
      void main(){
        float t = uTime * (.10 + .14 * seed.x) + seed.y * 60.;
        vec3 p = position + vec3(sin(t * 1.7) + .5 * sin(t * 3.1 + 1.), .55 * sin(t * 2.3 + seed.z * 6.), cos(t * 1.3 + seed.z * 9.) + .5 * cos(t * 2.9)) * .55;
        // Each glows for a second or two, then goes dark for longer.
        float b = fract(uTime / (4. + 5. * seed.z) + seed.x * 9.);
        vOn = smoothstep(0., .07, b) * smoothstep(.42, .16, b);
        vec4 v = modelViewMatrix * vec4(p, 1.);
        gl_Position = projectionMatrix * v;
        gl_PointSize = clamp(uSize * .24 / max(-v.z, .3), 5., 160.);
      }`,
    fragmentShader: /* glsl */`
      varying float vOn; uniform float uFade;
      void main(){
        float d = length(gl_PointCoord - .5) * 2.;
        float g = exp(-d * d * 110.) * 1.8 + exp(-d * d * 22.) * .35 + exp(-d * d * 6.) * .06 - .0004;
        gl_FragColor = vec4(mix(vec3(.75, .95, .22), vec3(1., 1., .75), exp(-d * d * 110.)) * max(g, 0.) * vOn * uFade, 1.);
      }`,
  });
  const points = new THREE.Points(g, m);
  points.frustumCulled = false;
  points.renderOrder = -9;
  points.onBeforeRender = (renderer, _s, camera) => {
    const h = renderer.xr.isPresenting ? renderer.xr.getBaseLayer?.()?.framebufferHeight ?? renderer.xr.getBaseLayer?.()?.textureHeight ?? 2200 : renderer.domElement.height;
    m.uniforms.uSize.value = h * camera.projectionMatrix.elements[5] * 0.5;
    m.uniformsNeedUpdate = true;
  };
  return points;
}

/**
 * @param {Array} spots [picture, seat name, degrees to turn it, { cover: 1 under a roof, lamps: 1 to keep lamps lit in dark moods,
 *   lampsFrom: how bright a lamp is at least, where sunlit leaves would pass for lamps; lift: brightens deep shadow;
 *   grade: changes to a mood's grade below, as { dusk: { land: [...] } };
 *   haze: less than 1 when the picture has mist of its own,
 *   solid: 1 when pale blue things are walls or water, not sky between leaves,
 *   sun: 1 when a second picture, <picture>-sun, was made in sunlight }]
 * @param {{ fireflies?: number, gain?: number }} options
 */
export function woods(dir, spots, { fireflies = 0, gain = 1 } = {}) {
  const place = new THREE.Group();
  const { userData } = place;
  userData.photo = true;
  userData.seats = spots.map((s) => s[1]);
  userData.info = Promise.resolve();
  const v3 = () => ({ value: new THREE.Vector3() });
  const n = (value = 0) => ({ value });
  const uniforms = {
    tPhoto: { value: blank }, tStorm: { value: blank }, tTrees: { value: blank }, tBolts: { value: blank }, tView: { value: blank },
    uFlash: { value: new THREE.Vector4(0, 0, 1, 0) }, uBolt: { value: new THREE.Vector4() }, uCam: v3(),
    uTime: n(), uFade: n(), uAmbient: n(0.55), uSeen: n(1), uRain: n(), uSnow: n(), uGain: n(gain), uStars: n(), uGrey: n(), uFlat: n(), uMist: n(), uCanopy: n(1), uCover: n(), uLamps: n(), uLampAt: n(0.35), uLift: n(), uDeep: n(), uSkyMist: n(1), uSolid: n(), uOwnSky: n(1),
    uLand: v3(), uLow: v3(), uMid: v3(), uHigh: v3(), uGlow: v3(), uFog: v3(),
  };
  userData.uniforms = uniforms;
  const shell = new THREE.Mesh(ground(), new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader: FRAG, uniforms, side: THREE.BackSide }));
  shell.position.y = EYE;
  shell.frustumCulled = false;
  shell.renderOrder = -10;
  shell.visible = false;
  place.add(shell);
  const flies = fireflies && swarm(fireflies);
  if (flies) { flies.visible = false; place.add(flies); }
  const step = lightning(uniforms);
  let last = 0;
  let fade = 1;
  let turn = 0;
  shell.onBeforeRender = () => {
    const t = userData.clock ?? performance.now() / 1000;
    if (t !== last) {
      uniforms.uFade.value = userData.clock != null ? 1 : settle(uniforms.uFade.value, fade, 1 - Math.exp(-Math.min(0.1, t - last) * 7));
      last = t;
    }
    uniforms.uTime.value = t % 3600;
    if (flies) { flies.material.uniforms.uTime.value = t % 3600; flies.material.uniforms.uFade.value = uniforms.uFade.value; }
    if (userData.clock == null) step(t, MOODS[userData.now?.mood]?.flash);
    shell.material.uniformsNeedUpdate = true;
  };
  shell.onAfterRender = (renderer) => renderer.clearDepth(); // the page is always in front

  userData.move = async (k, id) => {
    const mine = ++turn;
    k = Math.min(k, spots.length - 1);
    const now = userData.now;
    if (now?.seat === k && now.mood === id) return;
    const m = MOODS[id];
    const g = { ...GRADE[id], ...spots[k][3]?.grade?.[id] };
    const picture = spots[k][0] + (spots[k][3]?.sun && id === 'sunny' ? '-sun' : '');
    const [photo, storm, bolts] = await Promise.all([
      picture !== now?.picture && load(`${dir}/${picture}.webp`, { wrap: true }),
      m.flash && view('storm'), m.flash && view('bolts'),
    ]);
    if (mine !== turn) return;
    if (now) {
      fade = 0;
      await new Promise((r) => setTimeout(r, 350));
      if (mine !== turn) { fade = 1; return; }
    }
    if (photo) {
      if (uniforms.tPhoto.value !== blank) uniforms.tPhoto.value.dispose();
      uniforms.tPhoto.value = photo;
      shell.rotation.y = (spots[k][2] * Math.PI) / 180;
      uniforms.uCover.value = spots[k][3]?.cover ?? 0;
      uniforms.uLamps.value = spots[k][3]?.lamps ?? 0;
      uniforms.uLampAt.value = spots[k][3]?.lampsFrom ?? 0.35;
      uniforms.uLift.value = spots[k][3]?.lift ?? 0;
      uniforms.uSolid.value = spots[k][3]?.solid ?? 0;
    }
    if (storm) { uniforms.tStorm.value = storm; uniforms.tBolts.value = bolts; }
    for (const [u, key] of [['uLand', 'land'], ['uLow', 'low'], ['uMid', 'mid'], ['uHigh', 'high'], ['uGlow', 'glow'], ['uFog', 'fog']]) uniforms[u].value.set(...(g[key] ?? g.low));
    for (const [u, x] of [['uMist', g.mist * (spots[k][3]?.haze ?? 1)], ['uSkyMist', g.skyMist ?? 1], ['uCanopy', g.canopy], ['uGrey', g.grey], ['uDeep', g.deep ?? 0], ['uFlat', g.flat], ['uStars', g.stars], ['uOwnSky', g.own], ['uSeen', g.seen], ['uRain', m.rain], ['uSnow', m.snow]]) uniforms[u].value = x;
    if (flies) flies.visible = id === 'dusk';
    userData.now = { seat: k, mood: id, picture };
    shell.visible = true;
    fade = 1;
  };
  return place;
}
