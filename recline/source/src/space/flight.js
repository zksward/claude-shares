// The flight: which worlds go by and when, which ships come calling, and what drifts past in between.
// The rock itself stays still; everything else comes from ahead (-z) and is left behind (+z). Everything is in the room's own axes.
import * as THREE from 'three';
import { add, own } from '../manor/fire.js';
import { SPACE } from './glsl.js';
import { loadFleet } from './fleet.js';
import { loadWorlds } from './worlds.js';

export const LAP = 1920; // seconds for the whole journey, which then begins again
const BEHIND = 1500; // worlds are drawn at least this far off, so that every ship passes in front of them

// Worlds, by the second at which each is level with us. `side`: where it passes, right and up; `size`: its radius as a share of its distance
// then; `pace`: seconds in which it moves by about a radian at its nearest; `tilt` or `up`: how it leans; `near`: we go right through its rings; `sun`: where its light comes from, if our own sun would leave it dark; `glow`: the light it throws on the rock.
const WORLDS = [
  { body: 'earth', name: 'Earth', at: 48, side: [-1, 0.32], size: 0.60, pace: 62, tilt: [0.3, 0, 0.38], glow: [0.34, 0.52, 0.86] },
  { body: 'moon', name: 'The Moon', at: 118, side: [-0.55, 0.85], size: 0.17, pace: 40, tilt: [0.1, 0, 0.1], glow: [0.5, 0.5, 0.48] },
  { body: 'phobos', name: 'Phobos', at: 212, side: [-0.35, 0.94], size: 0.20, pace: 26, tilt: [0.3, 0.5, 0.2], glow: [0.3, 0.27, 0.24] },
  { body: 'mars', name: 'Mars', at: 262, side: [-1, 0.24], size: 0.52, pace: 58, tilt: [0.2, 0, 0.42], glow: [0.86, 0.44, 0.24] },
  { body: 'io', name: 'Io', at: 548, side: [-0.5, 0.86], size: 0.085, pace: 36, tilt: [0, 0, 0.1], glow: [0.8, 0.7, 0.3] },
  { body: 'jupiter', name: 'Jupiter', at: 585, side: [-1, 0.34], size: 0.70, pace: 74, tilt: [0.16, 0, 0.12], glow: [0.86, 0.66, 0.46] },
  { body: 'europa', name: 'Europa', at: 650, side: [-0.25, 0.97], size: 0.075, pace: 34, tilt: [0, 0, 0.1], glow: [0.8, 0.8, 0.8] },
  { body: 'comet', name: 'A comet', at: 765, side: [-0.9, 0.5], size: 0.075, pace: 60, tilt: [0, 0, 0], glow: [0.4, 0.7, 0.8] },
  { body: 'titan', name: 'Titan', at: 868, side: [0.85, 0.5], size: 0.13, pace: 40, tilt: [0, 0, 0.2], glow: [0.8, 0.5, 0.2] },
  { body: 'saturn', name: 'Saturn and its rings', at: 935, side: [-1, 0.18], size: 0.56, pace: 72, up: [0.10, 0.80, 0.58], near: true, glow: [0.86, 0.72, 0.46] },
  { body: 'enceladus', name: 'Enceladus', at: 1010, side: [0.3, 0.95], size: 0.10, pace: 36, tilt: [0.5, 0, 0.3], glow: [0.7, 0.8, 0.86] },
  { body: 'uranus', name: 'Uranus', at: 1130, side: [1, 0.42], size: 0.40, pace: 50, tilt: [0.5, 0, 1.45], sun: [0.35, 0.45, 0.75], glow: [0.4, 0.7, 0.76] },
  { body: 'triton', name: 'Triton', at: 1205, side: [0.35, 0.94], size: 0.09, pace: 34, tilt: [0, 0, 0.3], glow: [0.6, 0.56, 0.54] },
  { body: 'neptune', name: 'Neptune', at: 1245, side: [-1, 0.36], size: 0.55, pace: 56, tilt: [0.2, 0, 0.5], glow: [0.2, 0.36, 0.9] },
  { body: 'pluto', name: 'Pluto', at: 1375, side: [-0.92, 0.42], size: 0.30, pace: 48, tilt: [0.1, 0.4, 0.3], glow: [0.6, 0.5, 0.4] },
  { body: 'charon', name: 'Charon', at: 1405, side: [0.5, 0.86], size: 0.12, pace: 36, tilt: [0, 0, 0.2], glow: [0.4, 0.4, 0.4] },
  { body: 'hole', name: 'A black hole', at: 1525, side: [-0.8, 0.6], size: 0.115, pace: 78, up: [0.45, 0.86, -0.13], glow: [1.1, 0.62, 0.26] },
  { body: 'galaxy', name: 'A distant galaxy', at: 1640, side: [-0.72, 0.7], size: 0.42, pace: 66, tilt: [0.9, 0, 0.5], glow: [0, 0, 0] },
  { body: 'exo', name: 'A world with no name', at: 1755, side: [1, 0.40], size: 0.52, pace: 60, tilt: [0.34, 0, -0.44], sun: [0.05, 0.5, 0.75], glow: [0.56, 0.36, 0.86] },
  { body: 'venus', name: 'Venus', at: 1865, side: [-0.95, 0.3], size: 0.36, pace: 40, tilt: [0, 0, 0.05], glow: [0.9, 0.8, 0.6] },
];
// Rocks and ice on the way: when, how big, how near, how fast, their color.
const FIELDS = [
  { name: 'The asteroid belt', from: 352, till: 500, size: [1.2, 15], near: 62, wide: 300, speed: 8, tint: [1, 0.84, 0.70] },
  { name: 'Ice from the rings', from: 905, till: 965, size: [0.25, 3.4], near: 46, wide: 170, speed: 13, tint: [2.6, 2.75, 2.9] },
];
// Ships. `pass`: metres right and up at its nearest, `pace` seconds a radian; `back` for one that overtakes us; `lean` turns its road.
const SHIPS = [
  { ship: 'iss', name: 'The space station', at: 22, pass: [96, 66], pace: 15, turn: [0.3, 1.2, 0.2] },
  { ship: 'hubble', name: 'The Hubble telescope', at: 98, pass: [38, 24], pace: 13, turn: [0.5, 0.7, 0.4], roll: 0.02 },
  { ship: 'saucer', name: 'A flying saucer', at: 140, hover: [-12, 12.5, -21], stay: 26 },
  { ship: 'courier', name: 'A courier', at: 196, pass: [17, 24], pace: 1.7, back: true },
  { ship: 'liner', name: 'A star liner', at: 318, pass: [168, 62], pace: 26, back: true, lean: 0.10 },
  { ship: 'hauler', name: 'An ore hauler', at: 428, pass: [-125, 42], pace: 22, lean: -0.14 },
  { ship: 'scout', name: 'Three little scouts', at: 500, loop: 52 },
  { ship: 'juno', name: 'The Juno probe', at: 612, pass: [44, 30], pace: 16, turn: [0.6, 0.5, 0.2], roll: 0.10 },
  { ship: 'sailer', name: 'A star sailer', at: 700, pass: [58, 40], pace: 22, lean: 0.2 },
  { ship: 'saucer', name: 'A flying saucer', at: 812, hover: [13, 13.5, -19], stay: 30 },
  { ship: 'cassini', name: 'The Cassini probe', at: 895, pass: [30, 24], pace: 15, turn: [0.3, 2.4, 0.3], roll: 0.03 },
  { ship: 'visitor', name: 'Something alive', at: 1065, pass: [-64, 44], pace: 24, back: true },
  { ship: 'voyager', name: 'Voyager', at: 1180, pass: [-28, 21], pace: 15, turn: [0.2, 0.6, 0.3], roll: 0.03 },
  { ship: 'liner', name: 'A star liner', at: 1310, pass: [-190, 74], pace: 30, lean: 0.12 },
  { ship: 'sailer', name: 'A star sailer', at: 1455, pass: [72, 46], pace: 24, back: true, lean: -0.15 },
  { ship: 'saucer', name: 'A flying saucer', at: 1580, hover: [-15, 11.5, -17], stay: 28 },
  { ship: 'visitor', name: 'Something alive', at: 1690, pass: [70, 36], pace: 24 },
  { ship: 'scout', name: 'Three little scouts', at: 1800, loop: 46 },
  { ship: 'webb', name: 'The Webb telescope', at: 1893, pass: [34, 26], pace: 15, face: [0.25, 0.42, 0.88] },
];
// What a ship sounds like, how readily it drowns out the others, how loud.
const VOICES = { saucer: ['saucer', 3, 0.32], courier: ['whoosh', 2, 0.7], scout: ['whoosh', 1, 0.22], liner: ['engine', 1, 0.8], hauler: ['engine', 1, 0.7], sailer: ['engine', 0.6, 0.18] };
const FAR = 4.6; // paces before and after its nearest that a ship is shown
const COME = 3.9; const GO = 3.1; // and a world: only a few at a time, for they are large
const smooth = (a, b, x) => { const k = Math.min(1, Math.max(0, (x - a) / (b - a))); return k * k * (3 - 2 * k); };
const rnd = (n) => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
/** Seconds from `at` to now, on a journey that goes round and round. */
const since = (now, at) => { const d = (((now - at) % LAP) + LAP) % LAP; return d > LAP / 2 ? d - LAP : d; };

export async function loadFlight(renderer, base, room) {
  const u = {
    uTime: room.uTime, uFade: room.uFade, uLinear: room.uLinear, uRoom: room.uRoom, uUnroom: room.uUnroom, uSunDir: room.uSunDir, uNoise: room.uNoise,
    uExposure: { value: 1 }, uSun: { value: new THREE.Vector3(3.1, 2.95, 2.75) }, uShine: { value: new THREE.Vector3(0.10, 0.13, 0.19) }, uShineDir: { value: new THREE.Vector3(0, 1, 0) },
  };
  const worlds = await loadWorlds(renderer, `${base}sky/`, { ...u, uSun: { value: new THREE.Vector3(1.5, 1.42, 1.33) } });
  const fleet = await loadFleet(renderer, `${base}fleet/`, u, worlds.ktx); // one reader of pictures serves both
  const group = new THREE.Group(); group.name = 'flight';
  const drift = specks(u); const meteors = streaks(u); const rocks = boulders(u, room);
  group.add(worlds.sky, drift, meteors, rocks);
  for (const { object } of [...Object.values(worlds.bodies), ...Object.values(fleet.ships)]) { object.visible = false; group.add(object); }

  let look = {}; let dir = 'deep'; let ahead = 0; let extra = null; let lite = 0; let now = null;
  const P = new THREE.Vector3(); const V = new THREE.Vector3(); const W = new THREE.Vector3(); const Q = new THREE.Quaternion(); const Q2 = new THREE.Quaternion(); const E = new THREE.Euler();
  const UP = new THREE.Vector3(0, 1, 0); const M = new THREE.Matrix4(); const shine = new THREE.Vector3(); const shineTo = new THREE.Vector3(); const spot = new THREE.Vector3();
  const P2 = new THREE.Vector3(); const shipTo = new THREE.Vector3(0, 1, 0); let hum = null; // the ship that is heard
  const nap = new Set(); // what is wanted this frame, so that the rest can be let go

  function world(w, f, clock) {
    const x = since(f, w.at) / w.pace; const b = worlds.bodies[w.body];
    if (x < -COME - 0.25 || x > GO) return 0;
    nap.add(b); b.load().catch(() => {});
    const seen = x > -COME && b.ready;
    if (b.object.visible !== seen) b.object.visible = seen;
    if (!seen) return 0;
    const [sx, sy] = w.side; const q = 1 / Math.hypot(sx, sy);
    P.set(sx * q, sy * q, Math.sinh(x)); // in units of its distance when it is nearest
    const far = P.length(); const grown = smooth(-COME, -COME + 0.9, x) * smooth(GO, GO - 0.6, x);
    // Right inside its rings nothing may be pushed about; anywhere else it is drawn behind every ship.
    const wide = w.size * (b.reach ?? 1) / far; const off = w.near ? BEHIND * 1.9 * far : BEHIND / (1 - Math.min(0.72, wide));
    P.multiplyScalar(off / far); b.object.position.copy(P); b.object.scale.setScalar(Math.max(1e-3, w.size * off / far * grown));
    if (w.up) b.object.quaternion.setFromUnitVectors(UP, V.set(...w.up).normalize()); else b.object.rotation.set(...w.tilt);
    if (w.sun) b.object.userData.sun ??= new THREE.Vector3(...w.sun).normalize();
    b.update(clock);
    P.normalize(); const s = w.size / far; const lit = 0.12 + 0.88 * (1 - P.dot(u.uSunDir.value)) / 2;
    const power = Math.min(0.5, s * s * 1.5) * lit * grown; // its light on the rock
    shine.x += w.glow[0] * power; shine.y += w.glow[1] * power; shine.z += w.glow[2] * power; shineTo.addScaledVector(P, power);
    return x > -2.4 && x < 0.9 ? s * grown * (1 + (x < 0 ? 0.4 : 0)) : 0;
  }

  function craft(e, x, clock, dt) { // x: seconds from when it is nearest, or from when it arrives
    const s = fleet.ships[e.ship]; const { object } = s; const state = {};
    const span = e.pass ? e.pace * FAR : 0; const begin = e.pass ? -span : e.hover ? -11 : -7; const end = e.pass ? span : (e.stay ?? e.loop) + 9;
    if (x < begin - 9 || x > end) return false;
    nap.add(s); s.load().catch(() => {});
    if (x < begin || !s.ready) { object.visible = false; return false; }
    object.visible = true; let size = 1;
    if (e.pass) {
      const k = x / e.pace; const [px, py] = e.pass; const near = Math.hypot(px, py); const way = e.back ? -1 : 1; const lean = e.lean ?? 0;
      W.set(0, lean, 1).normalize(); if (e.lean) W.applyAxisAngle(UP, lean * 1.5); W.multiplyScalar(way); // the way it goes
      P.set(px, py, 0).addScaledVector(W, near * Math.sinh(k)); const d = P.length(); if (d > 1300) { size = 1300 / d; P.multiplyScalar(size); }
      size *= smooth(-FAR, -FAR + 0.7, k) * smooth(FAR, FAR - 0.7, k);
      object.position.copy(P);
      if (e.face) object.quaternion.setFromUnitVectors(V.set(...e.face).normalize(), W.set(8, 0, -14).sub(P).normalize()); // shows us its good side
      else if (e.turn) object.rotation.set(e.turn[0], e.turn[1] + x * (e.roll ?? 0.01), e.turn[2]);
      else {
        M.lookAt(P, V.copy(P).add(W), UP); object.quaternion.setFromRotationMatrix(M); // the nose is -z, as a camera's is
        const bank = e.ship === 'courier' ? 0.75 * Math.exp(-k * k) * Math.sign(px) * way : 0.06 * Math.sin(x * 0.12); object.quaternion.multiply(Q.setFromEuler(E.set(0, 0, bank)));
        if (e.ship === 'liner' && Math.abs(x) < 6) state.blink = (x + 6) / 12;
      }
      state.thrust = e.ship === 'courier' ? 1 : 0.8;
    } else if (e.hover) {
      // Down out of nowhere, a long friendly look, a wave with all its lamps, and off again.
      const come = 1 - Math.exp(-Math.max(0, x + 11) * 0.46); const go = Math.max(0, x - e.stay); const [hx, hy, hz] = e.hover; const calm = come * (1 - smooth(0, 1.2, go));
      P.set(hx * (1 + 30 * (1 - come) * (0.35 + come)), hy + 340 * (1 - come), hz - 700 * (1 - come));
      P.x += (Math.sin(x * 0.61) * 0.55 + Math.sin(x * 0.17) * 1.6) * calm; P.y += Math.sin(x * 0.93) * 0.32 * calm; P.z += (Math.cos(x * 0.43) * 0.5 + Math.sin(x * 0.13) * 2) * calm;
      const fly = go * go * go * 34; P.x += Math.sign(hx) * fly * 0.75; P.y += fly * 0.62; P.z -= fly;
      const d = P.length(); if (d > 1300) { size = Math.max(0, 1 - (d - 1300) / 900) * 1300 / d; P.multiplyScalar(1300 / d); }
      object.position.copy(P); object.rotation.set((1 - come) * 0.7 + Math.sin(x * 0.7) * 0.05 * calm - Math.min(0.5, go * 0.5), x * 0.12, Math.sin(x * 0.61 + 1) * 0.06 * calm + Math.sign(-hx) * (0.5 * (1 - come) + Math.min(0.6, go * 0.6)));
      state.blink = x > 4 && x < 10 ? (x - 4) / 6 : x > e.stay - 5 && x < e.stay ? (x - e.stay + 5) / 5 : 0;
      state.beam = smooth(12, 14, x) * smooth(e.stay - 6, e.stay - 8, x); state.mood = [0.45, 0.85, 1]; state.ground = [0.16, 0.13, 0.10]; state.thrust = 0.6;
      if (state.beam > 0) { spot.copy(P); }
      room.uSpotLit.value.set(0.45, 0.85, 1).multiplyScalar(state.beam * 1.5); room.uSpotAt.value.copy(P);
    } else {
      const come = 1 - smooth(-7, 5, x); const go = smooth(e.loop - 6, e.loop + 9, x); object.position.set(260 * come * come * come, 60 * come - 40 * go * go, -900 * come * come + 1000 * go * go);
      object.rotation.set(0, 0, 0); size = 1; state.ground = [0.16, 0.13, 0.10];
    }
    object.scale.setScalar(Math.max(1e-3, size)); s.update(clock, dt, { beam: 0, blink: 0, thrust: 0.8, lamps: 1, ...state });
    const near = P.length(); const sound = VOICES[e.ship]; if (sound && near < 500 && size > 0.05 && (!hum || near * hum.reach < P2.length() * sound[1])) { P2.copy(P); hum = { at: P.toArray(), kind: sound[0], loud: sound[2], reach: sound[1] }; }
    if (size > 0.05 && near < 420) shipTo.copy(P).normalize();
    return size > 0.05 && near < 420;
  }

  const flashAt = new THREE.Vector3(); let struck = -99; let nextStrike = 6; let flash = 0; let stood = null;
  /** `clock`: seconds, for everything that moves; `held` when it stands still for a picture. */
  function tick(clock, dt, held) {
    const f = (((clock + ahead) % LAP) + LAP) % LAP; nap.clear(); shine.set(0, 0, 0); shineTo.set(0, 0, 0); room.uSpotLit.value.set(0, 0, 0);
    hum = null; let best = 0.03; let name = null;
    for (const w of WORLDS) { const s = world(w, f, clock); if (s > best) { best = s; name = w.name; } }
    let ship = null; let extras = extra;
    if (extra) { const x = clock - extra.from; const busy = craft(extra, x, clock, dt); if (busy) ship = extra.name; if (x > extra.stay + 10) extra = null; }
    for (const e of SHIPS) { if (extras && e.ship === extras.ship) continue; if (craft(e, since(f, e.at), clock, dt)) ship = e.name; }
    for (const b of [...Object.values(worlds.bodies), ...Object.values(fleet.ships)]) if (!nap.has(b) && (b.object.visible || b.ready)) { b.object.visible = false; b.free(); }

    let field = null; for (const q of FIELDS) if (f > q.from - 30 && f < q.till + 30) field = q;
    rocks.visible = !!field; if (field) { rocks.userData.play(field, f, lite); if (!name && f > field.from - 10 && f < field.till) name = field.name; }
    drift.visible = lite < 3; drift.material.uniforms.uMuch.value = look.drift ?? 0.5; meteors.userData.play(clock, look.meteors ?? 0);

    // Lightning far away in a storm cloud: a flutter of light behind the cloud, and its glow on the rock.
    if (look.flash) {
      if (!held && clock > nextStrike) { struck = clock; nextStrike = clock + 4 + Math.random() * 11; const a = Math.random() * 6.28; const y = 0.15 + Math.random() * 0.7; flashAt.set(Math.cos(a), y, Math.sin(a)).normalize(); }
      const x = clock - struck; flash = x < 0 || x > 1.6 ? 0 : Math.max(0, Math.exp(-x * 3.2) * (0.55 + 0.45 * Math.sin(x * 34) * Math.sin(x * 21 + 1)));
    } else flash = 0;
    if (flash || stood) worlds.sky.mood({ look: dir, ...look.heaven, flash, flashAt }); stood = flash > 0;
    if (flash) { shine.x += flash * 0.10; shine.y += flash * 0.10; shine.z += flash * 0.17; shineTo.addScaledVector(flashAt, flash * 0.12); }

    if (shineTo.lengthSq() < 1e-6) shineTo.set(-0.4, 0.8, -0.4);
    room.uShine.value.copy(shine).multiplyScalar(look.shine ?? 1); room.uShineDir.value.copy(shineTo).normalize();
    // Whoever comes by is also lit from our side, or those between us and the sun would be no more than shadows.
    if (ship) u.uShineDir.value.copy(shipTo).negate(); else u.uShineDir.value.copy(room.uShineDir.value);
    u.uShine.value.set(0.42, 0.44, 0.50).add(shine);
    now = { name, ship, f, hum };
  }

  /** What to look out for next, seen from just before it is at its best. */
  function onward(clock) {
    const f = (clock + ahead) % LAP; const stops = [...WORLDS.filter((w) => w.size > 0.25 || w.body === 'comet' || w.body === 'hole').map((w) => ({ name: w.name, at: w.at - w.pace * 1.05 })), { name: FIELDS[0].name, at: FIELDS[0].from + 12 }];
    return stops.map((s) => ({ ...s, wait: (((s.at - f) % LAP) + LAP) % LAP })).filter((s) => s.wait > 6).sort((a, b) => a.wait - b.wait)[0];
  }

  return {
    group, tick, onward, uniforms: u, worlds, fleet,
    get now() { return now; },
    leap(clock, seconds) { ahead += seconds; },
    call(clock) { if (!extra && !SHIPS.some((e) => e.ship === 'saucer' && Math.abs(since(clock + ahead, e.at + 10)) < 40)) extra = { ship: 'saucer', name: 'A flying saucer', hover: [Math.random() < 0.5 ? -12 : 13, 12.5, -19], stay: 26, from: clock + 12 }; },
    /** Resolves when the new sky has come down. */
    mood(m) { look = m; dir = m.look; return worlds.sky.mood({ look: m.look, ...m.heaven }); },
    hidden: () => group.children.filter((o) => o !== worlds.sky).concat(worlds.sky.children.filter((o) => o.name === 'sun')),
    ease(level) { lite = level; worlds.ease(level); fleet.ease(level > 1 ? level : 0); },
  };
}

const PLACE = SPACE.split('vec3 finishSpace')[0];

/** Dust and ice that we fly through: tiny, and the only thing that shows how fast we go. */
function specks(u, n = 1600) {
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(Float32Array.from({ length: n * 3 }, (_, i) => rnd(i * 1.37)), 3));
  return own(new THREE.Points(g, add({ uniforms: { ...u, uMuch: { value: 0.5 } }, vertexShader: PLACE + /* glsl */`
    uniform mat4 uRoom; uniform float uMuch; out vec3 vC;
    void main(){ vec3 q = position; q.z = fract(q.z + uTime * (.010 + .006 * position.x)); vec3 P = (q - vec3(.5, .30, .62)) * vec3(150., 90., 190.);
      vec3 e = P / vec3(27., 15., 41.); float out1 = smoothstep(1., 1.25, dot(e, e)), ends = smoothstep(0., .08, q.z) * smoothstep(1., .94, q.z), few = step(fract(position.x * 917.), .08 + uMuch * .8);
      vec4 c = viewMatrix * uRoom * vec4(P, 1.); float z = max(-c.z, .1), tw = .55 + .45 * sin(uTime * (1. + 2. * position.y) + position.x * 400.);
      vC = uSun * .17 * uMuch * out1 * ends * few * tw * smoothstep(120., 30., z); gl_Position = projectionMatrix * c; gl_PointSize = clamp(90. * (.3 + position.y) / z, 1.6, 7.); }`,
  fragmentShader: SPACE + 'in vec3 vC; out vec4 frag; void main(){ float r = length(gl_PointCoord - .5) * 2.; frag = vec4(finishSpace(vC * smoothstep(1., .1, r) + 1e-5) * step(.0004, vC.g), 0.); }' })), 'drift', -17.3);
}

/** Meteors: thin bright strokes that cross the sky and are gone. */
function streaks(u, n = 7) {
  const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([0, -1, 0, 1, -1, 0, 1, 1, 0, 0, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
  const at = new THREE.InstancedBufferAttribute(new Float32Array(n * 3), 3); const way = new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4); g.setAttribute('iAt', at); g.setAttribute('iWay', way); g.instanceCount = n;
  const m = own(new THREE.Mesh(g, add({ uniforms: u, side: THREE.DoubleSide, vertexShader: PLACE + /* glsl */`
    uniform mat4 uRoom; in vec3 iAt; in vec4 iWay; out vec3 vQ;
    void main(){ vec3 P = iAt - iWay.xyz * position.x, E = (uUnroom * vec4(cameraPosition, 1.)).xyz, s = normalize(cross(iWay.xyz, P - E)); float far = length(P - E);
      vQ = vec3(position.xy, iWay.w); gl_Position = projectionMatrix * viewMatrix * uRoom * vec4(P + s * position.y * far * .0032, 1.); }`,
  fragmentShader: SPACE + `in vec3 vQ; out vec4 frag; void main(){ float t = 1. - vQ.x, a = smoothstep(0., .05, vQ.x) * exp(-vQ.y * vQ.y * (3. + 14. * vQ.x)) * t * t; vec3 c = mix(vec3(.35, .6, 1.), vec3(1.1, 1., .85), t * t * t) * a * vQ.z * 1.6; if (c.g < .003) discard; frag = vec4(finishSpace(c), 0.); }` })), 'meteors', -17.8);
  m.userData.play = (t, often) => {
    m.visible = often > 0; if (!often) return;
    for (let i = 0; i < n; i++) {
      const every = (9 + 7 * rnd(i + 5)) / often; const k = Math.floor(t / every + rnd(i)); const x = (t / every + rnd(i) - k) * every; const s = k * 13.7 + i * 91.3; const long = 1.1 + rnd(s + 4) * 1.4; const live = x < long ? Math.sin(x / long * Math.PI) : 0;
      const a = rnd(s) * 6.283; const R = 380 + 420 * rnd(s + 1); const y = 90 + 380 * rnd(s + 2); const speed = 190 + 160 * rnd(s + 3); // all come from about the same corner of the sky
      const [dx, dy, dz] = [0.55 + 0.2 * rnd(s + 6), -0.34, 0.72]; at.setXYZ(i, Math.cos(a) * R + dx * speed * (x - long / 2), y + dy * speed * (x - long / 2), Math.sin(a) * R + dz * speed * (x - long / 2)); way.setXYZW(i, dx * 95, dy * 95, dz * 95, live);
    }
    at.needsUpdate = way.needsUpdate = true;
  };
  return m;
}

/** Tumbling rocks, or lumps of ice. */
function boulders(u, room, n = 64) {
  const ico = new THREE.IcosahedronGeometry(1, 7); const p = ico.attributes.position; const lump = new Float32Array(p.count * 3); const v = new THREE.Vector3();
  const dents = Array.from({ length: 9 }, (_, i) => [new THREE.Vector3(rnd(i) - 0.5, rnd(i + 20) - 0.5, rnd(i + 40) - 0.5).normalize(), 0.25 + 0.4 * rnd(i + 60)]);
  for (let i = 0; i < p.count; i++) {
    v.fromBufferAttribute(p, i).normalize(); let r = 1 + 0.16 * Math.sin(v.x * 3.1 + 1) * Math.sin(v.y * 2.7 + 2) + 0.10 * Math.sin(v.z * 5.3 + v.x * 3) + 0.05 * Math.sin(v.y * 11 + v.z * 7) * Math.sin(v.x * 9);
    for (const [c, w] of dents) { const q = Math.acos(Math.min(1, v.dot(c))) / w; r += q < 1 ? 0.17 * w * (1.3 * q * q - 1) : 0.05 * w * Math.exp(-(q - 1) * 6); }
    v.multiplyScalar(r); lump.set([v.x, v.y * 0.78, v.z * 1.15], i * 3);
  }
  const merged = new Map(); const at = []; const index = []; // corners in the same place become one, so that light runs smoothly over them
  for (let i = 0; i < p.count; i++) { const k = [0, 1, 2].map((c) => Math.round(lump[i * 3 + c] * 1e4)).join(); if (!merged.has(k)) { merged.set(k, at.length / 3); at.push(lump[i * 3], lump[i * 3 + 1], lump[i * 3 + 2]); } index.push(merged.get(k)); }
  const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(at, 3)); g.setIndex(index); g.computeVertexNormals();
  const rows = [0, 1, 2].map((k) => { const a = new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4); g.setAttribute(`iRow${k}`, a); return a; });
  const tint = { value: new THREE.Vector3(1, 1, 1) };
  const m = own(new THREE.Mesh(g, new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: { ...u, uCol: room.uCol, uNrm: room.uNrm, uGround: room.uGround, uTint: tint }, vertexShader: PLACE + /* glsl */`
    uniform mat4 uRoom; in vec4 iRow0, iRow1, iRow2; out vec3 vN, vO, vG; flat out float vK;
    void main(){ vec4 p = vec4(position, 1.); vO = position; vG = normal; vN = vec3(dot(iRow0.xyz, normal), dot(iRow1.xyz, normal), dot(iRow2.xyz, normal)); vK = length(iRow0.xyz); gl_Position = projectionMatrix * viewMatrix * uRoom * vec4(dot(iRow0, p), dot(iRow1, p), dot(iRow2, p), 1.); }`,
  fragmentShader: SPACE + /* glsl */`
    in vec3 vN, vO, vG; flat in float vK; out vec4 frag; uniform sampler2DArray uCol, uNrm; uniform float uGround; uniform vec3 uShine, uShineDir, uTint;
    vec4 wrap(sampler2DArray t, float k){ vec3 w = pow(abs(normalize(vG)), vec3(5.)); w /= w.x + w.y + w.z; return texture(t, vec3(vO.yz * k, uGround)) * w.x + texture(t, vec3(vO.zx * k, uGround)) * w.y + texture(t, vec3(vO.xy * k, uGround)) * w.z; }
    void main(){ float k = 1.1; vec4 n = wrap(uNrm, k); vec3 N = normalize(normalize(vN) + (n.x - .5) * normalize(cross(vN, vec3(0., 1., .1))) * 1.6 + (n.y - .5) * normalize(cross(vN, vec3(1., 0., .1))) * 1.6);
      vec3 c = wrap(uCol, k).rgb; c *= c; c *= wrap(uCol, .23).g * 1.6; vec3 l = uSun * smoothstep(-.02, .5, dot(N, uSunDir)) * max(dot(N, uSunDir), 0.) + uShine * .35 * (.35 + .65 * max(dot(N, uShineDir), 0.));
      frag = vec4(finishSpace(c * uTint * l * .12), 1.); }` })), 'rocks', -18.55);
  const Q = new THREE.Quaternion(); const A = new THREE.Vector3(); const M = new THREE.Matrix4(); const S = new THREE.Vector3(); const P = new THREE.Vector3();
  m.userData.play = (q, f, lite) => {
    tint.value.set(...q.tint); const long = 900; const much = smooth(q.from - 30, q.from + 12, f) * smooth(q.till + 30, q.till - 12, f);
    for (let i = 0; i < n; i++) {
      const s = i * 7.7 + q.from; const speed = q.speed * (0.75 + 0.5 * rnd(s + 1)); const x = ((rnd(s) * long + f * speed) % long) / long; const a = rnd(s + 2) * 6.283; const r = q.near + q.wide * rnd(s + 3) ** 1.3;
      const big = q.size[0] + (q.size[1] - q.size[0]) * rnd(s + 4) ** 3; const e = smooth(0, 0.12, x) * smooth(1, 0.94, x) * smooth(0, 0.35, much * 1.35 - rnd(s + 5));
      A.set(rnd(s + 6) - 0.5, rnd(s + 7) - 0.5, rnd(s + 8) - 0.5).normalize(); Q.setFromAxisAngle(A, f * (0.05 + 0.25 * rnd(s + 9)) / Math.max(1, big * 0.3) + s);
      P.set(Math.cos(a) * r, Math.sin(a) * r * 0.72 + 12, (x - 0.68) * long); S.setScalar(Math.max(1e-4, big * e)); M.compose(P, Q, S); const { elements: o } = M;
      for (let k = 0; k < 3; k++) rows[k].setXYZW(i, o[k], o[k + 4], o[k + 8], o[k + 12]);
    }
    for (const a of rows) a.needsUpdate = true; g.instanceCount = lite > 1 ? n / 2 : n;
  };
  return m;
}
