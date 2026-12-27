// The gallery of surroundings.
//
// To add one: give PLACES an entry with a label and a `build()` returning an Object3D, built the first time it is
// chosen. The reader sits at the origin with the floor at y = 0 and faces -z; leave about 4 m clear in front for the
// Screen style. Then run `npm run thumbs` to make its gallery picture.
import * as THREE from 'three';
import { photoPlace } from './photo-place.js';
import { woods } from './woods.js';
import { midnight } from './midnight.js';
import { asteroidLive } from './asteroid.js';
import { castleLive } from './castle.js';
import { manorLive } from './manor.js';

const NOISE = /* glsl */`
varying vec3 vDir;
float hash(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float hash3(vec3 p){ p = fract(p * vec3(.1271, .3117, .0747)); p += dot(p, p.yzx + 33.33); return fract((p.x + p.y) * p.z); }
vec3 stars(vec3 d, float amount){
  vec3 q = d * 160.;
  vec3 cell = floor(q);
  float r = hash3(cell);
  float s = step(1. - amount, r) * smoothstep(.45, .05, length(fract(q) - .5));
  return s * (.3 + .7 * hash3(cell + 7.)) * mix(vec3(1., .86, .72), vec3(.78, .87, 1.), hash3(cell + 19.));
}
// Without this the gradients band visibly in the headset.
vec3 dither(vec3 c){ return c + (hash(gl_FragCoord.xy) - .5) / 255. * 1.5; }
`;

function dome(fragment, uniforms = {}) {
  const mesh = new THREE.Mesh(new THREE.SphereGeometry(80, 48, 32), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, uniforms,
    vertexShader: 'varying vec3 vDir; void main(){ vDir = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    fragmentShader: NOISE + fragment,
  }));
  mesh.renderOrder = -10;
  mesh.frustumCulled = false;
  return mesh;
}

const LAKE = /* glsl */`
uniform vec3 uWarm, uCool, uMidWarm, uMidCool, uTop, uFar, uNear;
uniform float uStars, uWater;
// Integer frequencies, so the ridgeline closes on itself.
float ridge(float a, float s){
  return sin(a*3.+s)*.5 + sin(a*7.+s*2.3)*.28 + sin(a*13.+s*4.1)*.14 + sin(a*29.+s*1.7)*.06 + sin(a*61.+s*3.3)*.025;
}
vec3 sky(float h, float az){
  float glow = .5 + .5 * cos(az);
  vec3 c = mix(mix(uCool, uWarm, glow * glow), mix(uMidCool, uMidWarm, glow), smoothstep(0., .22, h));
  return mix(c, uTop, smoothstep(.12, .75, h));
}
void main(){
  vec3 d = normalize(vDir);
  float az = atan(d.x, -d.z);
  bool water = d.y < 0.;
  float h = abs(d.y);
  if (water) h += .006 * sin(d.x / (h + .02) * 9. + d.z / (h + .02) * 23.) * smoothstep(0., .1, h);
  h = max(h, 0.);
  vec3 c = sky(h, az);
  if (!water && uStars > 0.) c += stars(d, .004) * uStars * smoothstep(.1, .5, h);
  float e = .0012;
  float far = .060 + .030 * ridge(az, 1.);
  float mid = .036 + .024 * ridge(az, 4.);
  float near = .012 + .014 * ridge(az, 9.);
  vec3 haze = sky(.02, az);
  c = mix(c, mix(haze, uFar, .62), smoothstep(far + e, far - e, h));
  c = mix(c, mix(haze, mix(uFar, uNear, .55), .8), smoothstep(mid + e, mid - e, h));
  c = mix(c, uNear, smoothstep(near + e, near - e, h));
  if (water) c *= mix(uWater, uWater * .45, smoothstep(0., .8, h));
  gl_FragColor = vec4(dither(c), 1.);
}`;

const ORBIT = /* glsl */`
float vnoise(vec3 p){
  vec3 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f);
  #define H(a) hash3(i + a)
  return mix(mix(mix(H(vec3(0)), H(vec3(1,0,0)), f.x), mix(H(vec3(0,1,0)), H(vec3(1,1,0)), f.x), f.y),
             mix(mix(H(vec3(0,0,1)), H(vec3(1,0,1)), f.x), mix(H(vec3(0,1,1)), H(vec3(1)), f.x), f.y), f.z);
}
float fbm(vec3 p){ return .5 * vnoise(p) + .25 * vnoise(p * 2.1) + .125 * vnoise(p * 4.3) + .0625 * vnoise(p * 8.7); }
void main(){
  vec3 d = normalize(vDir);
  vec3 centre = normalize(vec3(.25, -1., -.62)) * 1.32;
  vec3 sun = normalize(vec3(-.75, .35, -.55));
  float b = dot(d, centre);
  float miss = sqrt(max(dot(centre, centre) - b * b, 0.)); // closest approach to the planet's centre
  vec3 c = stars(d, .006);
  if (b > 0.) {
    float disc = 1. - miss * miss;
    if (disc > 0.) {
      vec3 n = d * (b - sqrt(disc)) - centre;
      float day = smoothstep(-.12, .55, dot(n, sun));
      float land = smoothstep(.47, .53, fbm(n * 2.6 + 4.));
      float cloud = smoothstep(.46, .72, fbm(n * vec3(4., 8., 4.) + 11.));
      vec3 ground = mix(vec3(.02, .09, .20), vec3(.15, .17, .11), land);
      ground = mix(ground, vec3(.62, .68, .74), cloud * .85);
      vec3 lit = ground * day + vec3(1., .62, .28) * land * (1. - day) * step(.80, vnoise(n * 90.)) * .35;
      float rim = pow(1. - max(dot(n, -d), 0.), 3.);
      c = mix(lit, vec3(.24, .47, .85), rim * .75 * smoothstep(-.3, .4, dot(n, sun)));
    }
    float air = exp(-max(miss - 1., 0.) * 42.) * step(1., miss);
    vec3 edge = normalize(d * b - centre);
    c += vec3(.22, .46, .90) * air * smoothstep(-.35, .5, dot(edge, sun)) * .8;
  }
  gl_FragColor = vec4(dither(c), 1.);
}`;

const rgb = (...v) => ({ value: new THREE.Vector3(...v) });
const lake = (o) => dome(LAKE, {
  uWarm: rgb(...o.warm), uCool: rgb(...o.cool), uMidWarm: rgb(...o.midWarm), uMidCool: rgb(...o.midCool),
  uTop: rgb(...o.top), uFar: rgb(...o.far), uNear: rgb(...o.near), uStars: { value: o.stars }, uWater: { value: o.water },
});

// A small seeded generator keeps every room identical from one visit to the next.
const seeded = (a) => () => { a = (a * 16807) % 2147483647; return (a - 1) / 2147483646; };

function woodTexture(base, planks = 16) {
  const c = document.createElement('canvas');
  c.width = c.height = 1024;
  const g = c.getContext('2d');
  const rnd = seeded(42);
  const pw = 1024 / planks;
  for (let i = 0; i < planks; i++) {
    const k = 0.85 + rnd() * 0.3;
    g.fillStyle = `rgb(${base.map((v) => Math.round(v * k)).join()})`;
    g.fillRect(i * pw, 0, pw, 1024);
    for (let n = 0; n < 14; n++) {
      g.fillStyle = `rgba(${rnd() > 0.5 ? '255,215,175,.03' : '0,0,0,.07'})`;
      g.fillRect(i * pw + 4 + rnd() * (pw - 8), rnd() * 1024 - 200, 1 + rnd() * 2, 200 + rnd() * 500);
    }
    g.fillStyle = 'rgba(0,0,0,.5)';
    g.fillRect(i * pw, 0, 3, 1024);
    g.fillRect(i * pw, rnd() * 1024, pw, 3);
  }
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  return t;
}

// Many small triangles rather than CircleGeometry's fan: the fan meets right under the reader's eyes, where a vertex
// level with the eye can throw off the depth of the whole floor and let it cover the page.
const disc = (r) => new THREE.RingGeometry(0, r, 64, 12);

function deck(tint = 1, color = [40, 30, 27]) {
  const m = new THREE.Mesh(disc(2.4), new THREE.MeshBasicMaterial({ map: woodTexture(color) }));
  m.material.color.setScalar(tint);
  m.rotation.x = -Math.PI / 2;
  return m;
}

const DUSK = {
  warm: [0.62, 0.34, 0.23], cool: [0.23, 0.16, 0.24], midWarm: [0.24, 0.16, 0.27], midCool: [0.10, 0.10, 0.20],
  top: [0.018, 0.026, 0.066], far: [0.11, 0.11, 0.18], near: [0.028, 0.034, 0.058], stars: 0.8, water: 0.72,
};
const MORNING = {
  warm: [0.96, 0.80, 0.62], cool: [0.70, 0.78, 0.84], midWarm: [0.62, 0.74, 0.84], midCool: [0.46, 0.63, 0.78],
  top: [0.20, 0.40, 0.64], far: [0.38, 0.50, 0.58], near: [0.13, 0.22, 0.20], stars: 0, water: 0.88,
};

function study() {
  const room = new THREE.Group();
  const rnd = seeded(7);
  const W = 7;
  const front = -4.6;
  const rear = 3;
  const H = 3.5;
  const D = rear - front;
  const mid = (rear + front) / 2;
  const lit = (color, extra) => new THREE.MeshLambertMaterial({ color, ...extra });
  const wall = lit(0x3b4a45);
  const wood = lit(0x5b3a26);
  const box = (w, h, d, x, y, z, mat) => {
    const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
    m.position.set(x, y, z);
    room.add(m);
    return m;
  };

  room.add(lake({ ...DUSK, water: 0.5 }));
  const floorMap = woodTexture([150, 100, 66], 14);
  floorMap.repeat.set(2, 2);
  box(W, 0.1, D, 0, -0.05, mid, lit(0xffffff, { map: floorMap }));
  box(W, 0.1, D, 0, H + 0.05, mid, lit(0x54483c));
  for (let i = 0; i < 5; i++) box(W, 0.18, 0.16, 0, H - 0.09, front + 0.9 + i * 1.5, wood);
  box(0.1, H, D, -W / 2 - 0.05, H / 2, mid, wall);
  box(0.1, H, D, W / 2 + 0.05, H / 2, mid, wall);
  box(W, H, 0.1, 0, H / 2, rear + 0.05, wall);
  // The front wall leaves a wide window between its two banks of shelves.
  const gap = 2.8;
  const side = (W - gap) / 2;
  for (const s of [-1, 1]) box(side, H, 0.1, s * (gap / 2 + side / 2), H / 2, front - 0.05, wall);
  box(gap, 0.7, 0.1, 0, 0.35, front - 0.05, wall);
  box(gap, 0.5, 0.1, 0, H - 0.25, front - 0.05, wall);
  box(gap + 0.1, 0.05, 0.34, 0, 0.72, front + 0.12, wood);
  for (const x of [-gap / 2, -gap / 6, gap / 6, gap / 2]) box(0.05, 2.3, 0.06, x, 1.85, front, wood);
  box(gap, 0.04, 0.05, 0, 2.25, front, wood);

  const boards = [];
  const books = [];
  const tones = [0x7c2f2a, 0x2f4d5e, 0x3d5a41, 0x8a6a37, 0x574067, 0x9a8f7a, 0x36363f, 0xa4552f, 0x5f2338, 0x25606a];
  const shelfH = 0.4;
  const bay = (x, z, turn, width) => {
    const at = new THREE.Matrix4().makeRotationY(turn).setPosition(x, 0, z);
    const put = (list, w, h, d, px, py, pz, color, tilt = 0) => list.push({
      m: at.clone().multiply(new THREE.Matrix4().compose(
        new THREE.Vector3(px, py, pz), new THREE.Quaternion().setFromEuler(new THREE.Euler(0, 0, tilt)), new THREE.Vector3(w, h, d),
      )),
      color,
    });
    for (const s of [-1, 1]) put(boards, 0.035, 2.95, 0.3, (s * width) / 2, 1.475, 0.15, 0x5b3a26);
    for (let k = 0; k < 8; k++) {
      const y = 0.08 + k * shelfH;
      put(boards, width, 0.03, 0.3, 0, y, 0.15, 0x5b3a26);
      if (k === 7) break;
      let px = -width / 2 + 0.04;
      while (px < width / 2 - 0.07) {
        if (rnd() < 0.035) { px += 0.06 + rnd() * 0.12; continue; }
        const t = 0.02 + rnd() * 0.034;
        const h = 0.21 + rnd() * 0.13;
        put(books, t * 0.94, h, 0.15 + rnd() * 0.06, px + t / 2, y + 0.015 + h / 2, 0.12, tones[Math.floor(rnd() * tones.length)], rnd() < 0.03 ? 0.1 : 0);
        px += t;
      }
    }
  };
  for (const s of [-1, 1]) for (const i of [0, 1]) bay(s * (gap / 2 + side * (0.25 + i * 0.5)), front, 0, side / 2);
  const n = 7;
  for (let i = 0; i < n; i++) {
    const z = front + 0.3 + ((D - 0.3) / n) * (i + 0.5);
    bay(-W / 2, z, Math.PI / 2, (D - 0.3) / n);
    bay(W / 2, z, -Math.PI / 2, (D - 0.3) / n);
  }
  for (const list of [boards, books]) {
    const inst = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshLambertMaterial(), list.length);
    const c = new THREE.Color();
    list.forEach(({ m, color }, i) => { inst.setMatrixAt(i, m); inst.setColorAt(i, c.set(color)); });
    inst.frustumCulled = false;
    room.add(inst);
  }

  const rug = new THREE.Mesh(disc(1.7), lit(0x6e3a33));
  const ring = new THREE.Mesh(new THREE.RingGeometry(1.45, 1.53, 64), lit(0xb99a6b));
  rug.rotation.x = ring.rotation.x = -Math.PI / 2;
  rug.position.set(0, 0.006, -0.4);
  ring.position.set(0, 0.01, -0.4);
  room.add(rug, ring);

  const lamp = (x, z, power) => {
    box(0.025, 1.5, 0.025, x, 0.75, z, lit(0x2b2622));
    box(0.3, 0.03, 0.3, x, 0.015, z, lit(0x2b2622));
    const shadeMesh = new THREE.Mesh(new THREE.CylinderGeometry(0.13, 0.21, 0.26, 32, 1, true), new THREE.MeshBasicMaterial({ color: 0xffd49a, side: THREE.DoubleSide }));
    shadeMesh.position.set(x, 1.6, z);
    const light = new THREE.PointLight(0xffc894, power, 0, 1.6);
    light.position.set(x, 1.65, z);
    room.add(shadeMesh, light);
  };
  lamp(-2.3, -2.9, 5);
  lamp(2.1, 0.7, 3.6);
  room.add(new THREE.HemisphereLight(0x9a94b8, 0x4a3426, 0.6));
  return room;
}

// Photographed places: [picture, name of the seat, degrees to turn it so that its best side is ahead].
const MOSSY = [
  ['mossy_forest', 'By the mossy stones', 0], ['whipple_creek_regional_park_04', 'Among the ferns', 0],
  ['rainforest_trail', 'Where the light comes in', 0], ['monks_forest', 'At the fork in the path', 0],
  ['woods', 'Under the leaning trees', 0], ['epping_forest_01', 'By the pond', 0],
];
const PINES = [
  ['forest_slope', 'On the forest slope', 0], ['misty_pines', 'High on the ridge', 0],
  ['sunset_forest', 'Where the paths meet', 0], ['snowy_forest', 'Deep in the pines', 0],
];
const SNOWY = [
  ['snowy_forest_path_01', 'Beside the snowy path', 0], ['snowy_forest_path_02', 'Under the bare oaks', 0],
  ['snowy_hillside', 'Above the village', 0],
];

const REDWOODS = ['In the ring of giants', 'At the foot of a giant', 'Inside the hollow tree', 'On the fallen giant', 'On the path', 'Among the ferns']
  .map((name, k) => [`s${k}`, name, 0, { sun: 1, solid: 1, haze: 0.8, cover: k === 2 ? 1 : 0, lift: k === 2 ? 5 : 0 }]);

const ENCHANTED = ['Beside the still pool', 'Among the old roots', 'In the mushroom ring', 'On the mossy steps', 'Under the hanging moss', 'Where the bluebells begin']
  .map((name, k) => [`s${k}`, name, 0, { sun: 1, solid: 1, lamps: 1, lampsFrom: 2, haze: 0.8, grade: { dusk: { canopy: 0.4, land: [0.31, 0.36, 0.43], fog: [0.036, 0.05, 0.075], low: [0.17, 0.15, 0.23], mid: [0.07, 0.09, 0.18], glow: [0.35, 0.16, 0.07] } } }]);
const COTSWOLDS = ['On the green', 'On the bridge', 'In the lane', 'In the cottage garden', 'By the water', 'Under the willow']
  .map((name, k) => [`s${k}`, name, 0, { sun: 1, solid: 1, lamps: 1 }]);

const DARK_WOOD = [
  ['forest_grove', 'Among the bare oaks', 0], ['xanderklinge', 'In the mossy ravine', 0, { solid: 1 }],
  ['dark_autumn_forest', 'Where the paths part', 0], ['felsenlabyrinth', 'In the stone maze', 0], ['muddy_autumn_forest', 'On the fallen leaves', 0],
];
const COURTS = [
  ['historic_cloister_passage', 'In the cloister', 0, { cover: 1, solid: 1 }], ['cambridge', 'College court, after rain', 0, { solid: 1 }], ['bellapais_abbey_cloister', 'The long arcade', 0, { cover: 1, solid: 1 }],
  ['zavelstein', 'Inside the ruined keep', 0, { solid: 1 }], ['cobblestone_parish_road', 'The old church lane', 0, { solid: 1 }],
];
const LONDON = [
  ['leadenhall_market', 'Leadenhall Market', 90, { cover: 1, lamps: 1, solid: 1 }], ['roof_garden', 'The roof garden, Canary Wharf', 0], ['canary_wharf', 'Canary Wharf', 90, { solid: 1 }],
  ['greenwich_park', 'Greenwich Park', 90, { solid: 1 }],
];

// `mood` is what a place opens with until the reader picks one; `hearth` places have a fire to hear.
export const PLACES = {
  asteroid: { label: 'Asteroid ride', mood: 'night', hearth: true, space: true, build: () => asteroidLive('./places/asteroid-live') },
  castlelive: { label: 'Castle chamber in 3D', mood: 'night', hearth: true, build: () => castleLive('./places/castle-chamber-live') },
  manorlive: { label: 'Dark manor in 3D', mood: 'night', hearth: true, build: () => manorLive('./places/dark-manor-live') },
  midnight: { label: 'Midnight library', mood: 'dusk', build: () => midnight('./places/midnight-library') },
  storm: { label: 'Storm window', mood: 'storm', build: () => photoPlace('./places/storm-window') },
  library: { label: 'Castle library', mood: 'storm', build: () => photoPlace('./places/castle-library') },
  hall: { label: 'Great hall', mood: 'dusk', build: () => photoPlace('./places/great-hall') },
  manor: { label: 'Dark manor', mood: 'storm', hearth: true, build: () => photoPlace('./places/dark-manor') },
  cottage: { label: 'Witch cottage', mood: 'dusk', hearth: true, build: () => photoPlace('./places/witch-cottage') },
  chalet: { label: 'Ski chalet', mood: 'snow', hearth: true, build: () => photoPlace('./places/ski-chalet') },
  mossy: { label: 'Mossy wood', mood: 'dusk', build: () => woods('./places/mossy-wood', MOSSY, { fireflies: 240 }) },
  redwood: { label: 'Redwood grove', mood: 'sunny', build: () => woods('./places/redwood', REDWOODS) },
  enchanted: { label: 'Enchanted forest', mood: 'dusk', build: () => woods('./places/enchanted', ENCHANTED, { fireflies: 320 }) },
  cotswolds: { label: 'Cotswold village', mood: 'sunny', build: () => woods('./places/cotswolds', COTSWOLDS) },
  darkwood: { label: 'Dark forest', mood: 'fog', build: () => woods('./places/dark-forest', DARK_WOOD) },
  courts: { label: 'Castle courts', mood: 'storm', build: () => woods('./places/castle-courts', COURTS) },
  london: { label: 'London', mood: 'fog', build: () => woods('./places/london', LONDON) },
  pines: { label: 'Tall pines', mood: 'sunny', build: () => woods('./places/pines', PINES) },
  snow: { label: 'Snowy wood', mood: 'snow', build: () => woods('./places/snowy-wood', SNOWY, { gain: 3 }) },
  dusk: { label: 'Dusk lake', build: () => new THREE.Group().add(lake(DUSK), deck()) },
  morning: { label: 'Morning lake', build: () => new THREE.Group().add(lake(MORNING), deck(1, [168, 140, 112])) },
  study: { label: 'Study', build: study },
  orbit: { label: 'Orbit', build: () => new THREE.Group().add(dome(ORBIT), deck(0.45, [60, 64, 74])) },
  dark: { label: 'Dark', build: () => new THREE.Group().add(deck(0.16)) },
};

// Drafts are still being rendered: they show while developing and are left out of the built site.
if (import.meta.env.PROD) for (const id of Object.keys(PLACES)) if (PLACES[id].draft) delete PLACES[id];

export function makePlaces() {
  const group = new THREE.Group();
  const built = new Map();
  let now = null;
  return {
    group,
    /** The rendered rooms are pictured from one seat, so the reader has to be put in it. */
    get seated() { return !!built.get(now)?.userData.photo; },
    get current() { return built.get(now); },
    /** @param {string|null} name null shows nothing, for passthrough */
    set(name) {
      now = name;
      if (name && !built.has(name)) {
        const place = PLACES[name].build();
        built.set(name, place);
        group.add(place);
      }
      for (const [id, place] of built) place.visible = id === name;
    },
  };
}
