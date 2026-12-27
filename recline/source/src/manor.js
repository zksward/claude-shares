// The live dark manor: a real drawing room by firelight. Its light was worked out ahead of time and laid on real shapes (see
// scripts/places/manor3d); the fire, the candles, everything that gleams and the weather are drawn as you watch.
// It answers the same calls as the rendered rooms (photo-place.js) and is only downloaded when it is chosen.
import * as THREE from 'three';
import { EYE, blank, lightning, settle, view } from './photo-place.js';
import { MOODS } from './moods.js';

const SEATS = [ // right, height of the eyes, forward (metres), degrees to the right
  ['In the middle of the carpet', 0, 1.25, 0, 0], ['On the sofa', -1.95, 1.12, 3.0, 42], ['In the fireside chair', 1.85, 1.15, 3.4, -42], ['On the hearth rug', 0.95, 0.8, 4.35, -24],
  ['At the bar', -2.4, 1.35, -3.45, -90], ['On the window chaise', 3.3, 1.1, 0.1, -40], ['In the tapestry corner', 3.7, 1.15, -3.9, -20], ['By the doors', 0, 1.6, -4.6, 0],
];
// How each mood lights the room.
//   fire     strength of the hearth, 0 to 1.3, with the color of its light in `tint`; `ember` how much the logs glow
//   candle   light of candles and lamps; `flame` the size of their glow
//   sky      light from the windows; sun: the sun or moon itself; beam: how much it shows in the air
//   haze     color of the air, fog how thick it is, air how much firelight hangs in it
//   open     how readily dim corners mirror the room
export const base = { fire: 1, tint: [0.80, 0.93, 1.25], ember: 1.2, candle: [0.80, 0.93, 1.25], flame: 1, sky: [0.4, 0.42, 0.46], sun: [0, 0, 0], beam: 0, exposure: 6.8, haze: [0.004, 0.0034, 0.003], fog: 0.012, air: 0.004, open: 5, seen: 1 };
const LIGHT = {
  storm: { ...base },
  sunny: { ...base, fire: 0.55, candle: [0.16, 0.18, 0.24], flame: 0.35, sky: [3.4, 3.1, 2.7], sun: [3.4, 2.7, 1.8], beam: 0.0008, exposure: 6, haze: [0.012, 0.011, 0.009], open: 2, seen: 0.8 },
  dusk: { ...base, fire: 1.05, sky: [1.0, 0.72, 0.82], sun: [0.55, 0.22, 0.08], beam: 0.003, seen: 0.7 },
  fog: { ...base, fire: 0.9, sky: [1.2, 1.3, 1.35], haze: [0.010, 0.011, 0.012], fog: 0.02, seen: 0.55 },
  snow: { ...base, fire: 1.15, sky: [1.5, 1.7, 2.0], seen: 0.6 },
  night: { ...base, fire: 0.42, tint: [0.95, 0.80, 0.85], ember: 2.4, candle: [0.52, 0.56, 0.70], flame: 0.7, sky: [0.26, 0.31, 0.42], sun: [0.075, 0.10, 0.15], beam: 0.0016, exposure: 7, night: true },
};
const NIGHT = { view: null, seen: 1, wet: 0, rain: 0, snow: 0, flash: false };
const moodOf = (id) => MOODS[id] ?? NIGHT;

/** Drawn last of all the room, so that the page is always in front of it. */
function curtain() {
  const g = new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(9, 3));
  const mesh = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false }));
  mesh.frustumCulled = false;
  mesh.renderOrder = -12;
  mesh.name = 'curtain';
  mesh.onAfterRender = (renderer) => renderer.clearDepth();
  return mesh;
}

export const manorLive = (dir) => liveRoom(dir, { seats: SEATS, light: LIGHT });

/**
 * A room that is really there, from the files in `dir`.
 * @param {{ seats: Array, light: object, guests?: string }} room  `light` has an entry for each mood; `guests` names the people who now and then walk
 *   through, if any do: then `userData.guests` can call them; `flight` fetches what flies past a place that is out in space
 */
export function liveRoom(dir, { seats: SEATS, light: LIGHT, guests, flight }) {
  const base = LIGHT.storm;
  const place = new THREE.Group();
  const { userData } = place;
  userData.photo = true;
  userData.seats = SEATS.map((s) => s[0]);
  userData.info = Promise.resolve();
  if (flight) userData.far = 9000;
  userData.foveation = 0.4; // this room asks more of the headset than a picture, so the edges of the view are drawn a little softer
  userData.light = LIGHT;

  const at = new THREE.Vector3();
  let loading;
  let room;
  let weather;
  let strike;
  let renderer;
  let fade = 0;
  let turn = 0;
  let clock = 0;
  let stale = false;
  let ready = false;

  async function load(r) {
    renderer = r;
    const n = (value = 0) => ({ value });
    weather = {
      tStorm: { value: blank }, tTrees: { value: blank }, tBolts: { value: blank }, tView: { value: blank },
      uFlash: { value: new THREE.Vector4(0, 0, 1, 0) }, uBolt: { value: new THREE.Vector4() }, uCam: { value: new THREE.Vector3() },
      uTime: n(), uAmbient: n(0.55), uSeen: n(1), uRain: n(), uSnow: n(), uWet: n(), uNight: n(),
    };
    const { loadManor } = await import('./manor/room.js');
    room = await loadManor(r, `${dir}/`, weather, flight && (await flight()).loadFlight);
    if (room.flight) userData.flight = tour(room.flight);
    userData.uniforms = weather;
    userData.room = room;
    const { p } = room.meta.fire;
    userData.hearth = { at: [p[0], p[1] + 0.25, p[2]], in: room.group }; // where the crackling comes from
    strike = lightning(weather);
    room.group.add(curtain());
    room.group.matrixAutoUpdate = false;
    room.group.visible = false;
    place.add(room.group);
  }

  function sit(k) {
    const [, x, y, z, degrees] = SEATS[k];
    at.set(x, y, -z);
    room.group.matrix.makeTranslation(0, EYE, 0).multiply(new THREE.Matrix4().makeRotationY(-THREE.MathUtils.degToRad(degrees)).setPosition(at).invert());
    room.group.matrixWorldNeedsUpdate = true;
  }

  async function feel(id) {
    const m = moodOf(id);
    const l = LIGHT[id] ?? base;
    if (room.flight) { await room.flight.mood(l); return () => room.mood(l); }
    const live = !m.view && !l.night;
    const [picture, storm, trees, bolts] = await Promise.all([
      m.view ? view(m.view) : blank, live ? view('storm') : null, live || l.night ? view('trees') : null, live ? view('bolts') : null,
    ]);
    return () => {
      room.mood(l);
      weather.tView.value = picture;
      for (const [key, t] of [['tStorm', storm], ['tTrees', trees], ['tBolts', bolts]]) if (t) weather[key].value = t;
      weather.uNight.value = l.night ? 1 : 0;
      weather.uSeen.value = m.view ? m.seen * l.seen : 0;
      weather.uRain.value = l.night ? 0 : m.rain;
      weather.uSnow.value = l.night ? 0 : m.snow;
      weather.uWet.value = l.night ? 0 : m.wet;
    };
  }

  userData.move = async (k, id, r) => {
    const mine = ++turn;
    k = Math.min(k, SEATS.length - 1);
    try { await (loading ??= load(r)); } catch (e) { loading = null; throw e; } // choosing it again tries again
    const { now } = userData;
    if (mine !== turn) return;
    if (now?.seat === k && now.mood === id) { fade = 1; return; }
    const light = id !== now?.mood && await feel(id);
    if (mine !== turn) return;
    if (now) {
      fade = 0;
      await new Promise((done) => setTimeout(done, 350));
      if (mine !== turn) return;
    }
    if (light) light();
    if (k !== now?.seat) sit(k);
    stale = true;
    ready = false;
    room.group.visible = true;
    userData.now = { seat: k, mood: id };
    fade = 1;
  };

  // If the headset can't keep up, give up what will be missed least: sharp edges and dust, then the finer gleams and the haze, then half the fire.
  const pace = { sum: 0, n: 0, level: 0, session: null };
  function keepUp(gap, session) {
    if (session !== pace.session) {
      Object.assign(pace, { sum: 0, n: -90, session }); // the first second is always rough
      if (session?.supportedFrameRates?.includes(72)) session.updateTargetFrameRate(72).catch(() => {});
    }
    if (!session || gap > 0.2 || ++pace.n < 1) return;
    pace.sum += gap;
    if (pace.n < 180) return;
    if (pace.sum / pace.n > 0.0165 && pace.level < 3) {
      pace.level++;
      userData.foveation = 1;
      room.ease(pace.level);
      pace.n = -90;
    } else pace.n = 0;
    pace.sum = 0;
    userData.level = pace.level;
  }
  userData.level = 0;

  // The last two seconds, for whoever wants to show how fast it runs.
  const log = [];
  userData.stats = () => {
    const time = log.reduce((s, l) => s + l[0], 0);
    const mean = (k) => (log.length ? Math.round(log.reduce((s, l) => s + l[k], 0) / log.length) : 0);
    return { fps: time ? Math.round(log.length / time * 10) / 10 : 0, level: pace.level, calls: mean(1), triangles: mean(2) };
  };
  function note(gap) {
    if (gap <= 0) return;
    const { calls, triangles } = renderer.info.render; // still those of the picture before this one
    log.push([gap, calls, triangles]);
    let time = log.reduce((s, l) => s + l[0], 0);
    while (log.length > 1 && time - log[0][0] > 2) time -= log.shift()[0];
  }

  // ---- A flight ----
  let leap = 0; // seconds to skip as soon as it is dark
  const tour = (f) => ({
    /** What is passing: { name, ship }, either may be null. */
    get now() { return f.now; },
    get next() { return f.onward(clock); },
    /** On to the next world, through a moment of darkness. */
    onward() { leap = f.onward(clock).wait; fade = 0; },
    call() { f.call(clock); },
  });

  // ---- People passing through ----
  let next = 35; // seconds until they come: soon after sitting down, then every few minutes
  let act = 0;
  if (guests) {
    userData.heard = []; // their steps, for the sounds: { at: [x, y, z] in the world, loud }
    userData.guests = { name: guests, on: true, get here() { return !!room?.men?.now; }, call() { next = 0; } };
  }
  const step = new THREE.Vector3();
  function visit(dt) {
    const { men } = room;
    if (userData.scene) { men.show(...userData.scene); return; } // [act, seconds]: for pictures and tests
    if (!men.now) {
      next -= dt;
      if (next > 0) return;
      men.enter(act++);
      next = 140 + Math.random() * 130;
    }
    for (const { at: where, loud } of men.tick(dt)) if (userData.heard.length < 12) userData.heard.push({ at: step.fromArray(where).applyMatrix4(room.group.matrixWorld).toArray(), loud });
  }

  /** Called before every picture. `gap` is the seconds since the last one. */
  userData.tick = (_head, gap = 0, session = null) => {
    if (!userData.now) return;
    note(gap);
    const dt = Math.min(gap, 0.05);
    const { uRoom, uUnroom, uFade, uSky } = room.uniforms;
    const held = userData.clock != null; // a stopped clock is for pictures and tests
    clock = userData.clock ?? clock + dt;
    place.updateWorldMatrix(true, true);
    uRoom.value.copy(room.group.matrixWorld);
    uUnroom.value.copy(uRoom.value).invert();
    weather.uTime.value = clock % 3600;
    if (!held && !room.flight) strike(clock, moodOf(userData.now.mood).flash);
    const l = LIGHT[userData.now.mood] ?? base;
    const flash = weather.uFlash.value.x; // lightning comes in at the windows
    uSky.value.set(...l.sky).addScalar(flash * 7);
    room.update(clock % 3600);
    if (leap && uFade.value < 0.03) { room.flight.leap(clock, leap); leap = 0; fade = 1; }
    room.flight?.tick(clock, held ? 0 : dt, held);
    if (room.men) { if (userData.guests.on || !next || room.men.now || userData.scene) visit(held ? 0 : dt); }
    if (stale) { stale = false; room.reflectFrom(at); }
    if (!ready) ready = room.settle(held);
    uFade.value = held ? 1 : settle(uFade.value, ready ? fade : 0, 1 - Math.exp(-dt * 7));
    keepUp(gap, session);
  };
  return place;
}
