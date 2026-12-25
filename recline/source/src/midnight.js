// The Midnight Library: a real room rather than a picture of one. Its light was worked out ahead of time and laid on
// real shapes (see scripts/places/midnight), so books can fly through it and fireflies can light what they pass.
// It answers the same calls as the rendered rooms (photo-place.js) and is only downloaded when it is chosen.
import * as THREE from 'three';
import { EYE, WEATHER, blank, lightning, settle, view } from './photo-place.js';
import { MOODS } from './moods.js';

const SEATS = [ // right, height of the eyes, forward (metres), degrees to the right
  ['In the middle of the aisle', 0, 1.25, 0, 0], ['At the long table', 0.84, 1.2, 3.9, -32], ['Left alcove, by the window', -3.25, 1.25, 2.55, 75], ['Right alcove', 3.1, 1.25, 7.95, -75],
  ['Under the great window', 0, 1.25, 11.6, 0], ['Looking back from the far end', 0, 1.25, 15.6, 180], ['By the door', 0.9, 1.55, -4.3, -8],
];
// How each mood lights the room: the candles, whatever comes in at the windows, the shafts of light, and the fireflies.
const LIGHT = {
  storm: { warm: [0.80, 0.93, 1.38], sky: [0.42, 0.44, 0.46], exposure: 18, beams: 0 },
  sunny: { warm: [0.16, 0.18, 0.26], sky: [12.5, 6.8, 3.3], exposure: 20, beams: 0.22 },
  dusk: { warm: [0.88, 1.02, 1.5], sky: [0.6, 0.6, 0.6], exposure: 18, beams: 1.6, night: true },
  fog: { warm: [0.72, 0.84, 1.24], sky: [0.95, 0.80, 0.72], exposure: 18, beams: 0.3, seen: 0.55 },
  snow: { warm: [0.80, 0.93, 1.38], sky: [1.5, 1.22, 1.02], exposure: 17, beams: 0.2, seen: 0.6 },
  night: { warm: [0.62, 0.72, 1.06], sky: [0.7, 0.72, 0.78], exposure: 18, beams: 1.6, night: true },
};

/** What is beyond the glass in every mood but the midnight one, which has its own moon and stars. */
function outside(uniforms) {
  const mesh = new THREE.Mesh(new THREE.SphereGeometry(60, 40, 24), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, uniforms,
    vertexShader: /* glsl */`
      varying vec2 vUv; varying vec3 vLocal; varying vec3 vRay; uniform mat4 uRoom, uUnroom;
      void main(){
        vUv = uv; vRay = vLocal = position;
        gl_Position = projectionMatrix * viewMatrix * uRoom * vec4(position + (uUnroom * vec4(cameraPosition, 1.)).xyz, 1.);
      }`,
    fragmentShader: `${WEATHER}
      uniform float uLinear;
      void main(){
        vec3 c = weather(scene(vRay, 0.), vRay);
        gl_FragColor = uLinear > .5 ? vec4(c * .1, 1.) : vec4(pow(tone(c * uFade), vec3(1. / 2.2)) + (h2(gl_FragCoord.xy) - .5) / 255., 1.);
      }`,
  }));
  mesh.frustumCulled = false;
  mesh.renderOrder = -19;
  return mesh;
}

/** Drawn last of all the room, so that the page is always in front of it. */
function curtain() {
  const g = new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(9, 3));
  const mesh = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false }));
  mesh.frustumCulled = false;
  mesh.renderOrder = -12;
  mesh.onAfterRender = (renderer) => renderer.clearDepth();
  return mesh;
}

export function midnight(dir) {
  const place = new THREE.Group();
  const { userData } = place;
  userData.photo = true;
  userData.seats = SEATS.map((s) => s[0]);
  userData.info = Promise.resolve();
  userData.foveation = 0.4; // this room asks more of the headset than a picture, so the edges of the view are drawn a little softer

  const eye = { position: new THREE.Vector3(), forward: new THREE.Vector3() };
  const at = new THREE.Vector3();
  let loading;
  let room;
  let weather;
  let sky;
  let strike;
  let renderer;
  let fade = 0;
  let turn = 0;
  let clock = 0;
  let stale = false;

  async function load(r) {
    renderer = r;
    const { loadLibrary } = await import('./midnight/library.js');
    room = await loadLibrary(r, `${dir}/`);
    const v3 = () => ({ value: new THREE.Vector3() });
    const n = (value = 0) => ({ value });
    const { uRoom, uUnroom, uLinear, uFade } = room.uniforms;
    weather = {
      uRoom, uUnroom, uLinear, uFade,
      tStorm: { value: blank }, tTrees: { value: blank }, tBolts: { value: blank }, tView: { value: blank },
      uFlash: { value: new THREE.Vector4(0, 0, 1, 0) }, uBolt: { value: new THREE.Vector4() }, uCam: v3(),
      uTime: n(), uAmbient: n(0.55), uSeen: n(1), uRain: n(), uSnow: n(),
    };
    userData.uniforms = weather;
    strike = lightning(weather);
    sky = outside(weather);
    room.group.add(sky, curtain());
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
    const m = MOODS[id];
    const l = LIGHT[id];
    const [picture, storm, trees, bolts] = await Promise.all(l.night ? [blank] : m.view ? [view(m.view)] : [blank, view('storm'), view('trees'), view('bolts')]);
    return () => {
      room.mood(l);
      room.night.visible = !!l.night;
      sky.visible = !l.night;
      weather.tView.value = picture;
      if (storm) for (const [key, t] of [['tStorm', storm], ['tTrees', trees], ['tBolts', bolts]]) weather[key].value = t;
      weather.uSeen.value = m.view ? m.seen * (l.seen ?? 1.3) : 0;
      weather.uRain.value = m.rain;
      weather.uSnow.value = m.snow;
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
    room.group.visible = true;
    userData.now = { seat: k, mood: id };
    fade = 1;
  };

  // If the headset can't keep up, give up what will be missed least: sharp edges, then dust and shafts of light, then half the books.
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
      room.ease(pace.level - 1);
      pace.n = -90;
    } else pace.n = 0;
    pace.sum = 0;
    userData.level = pace.level;
  }

  /** Called before every picture. `head` is where the eyes are, `gap` the seconds since the last one. */
  userData.tick = (head, gap = 0, session = null) => {
    if (!userData.now) return;
    const dt = Math.min(gap, 0.05);
    const { uRoom, uUnroom, uFade, uSky } = room.uniforms;
    clock = userData.clock ?? clock + dt;
    uFade.value = userData.clock != null ? 1 : settle(uFade.value, fade, 1 - Math.exp(-dt * 7));
    place.updateWorldMatrix(true, true);
    uRoom.value.copy(room.group.matrixWorld);
    uUnroom.value.copy(uRoom.value).invert();
    eye.position.setFromMatrixPosition(head).applyMatrix4(uUnroom.value);
    eye.forward.set(0, 0, -1).transformDirection(head).transformDirection(uUnroom.value);
    weather.uTime.value = clock % 3600;
    if (userData.clock == null) strike(clock, MOODS[userData.now.mood].flash);
    const flash = weather.uFlash.value.x; // lightning comes in at the windows
    uSky.value.setRGB(...LIGHT[userData.now.mood].sky).addScalar(flash * 7);
    room.update(clock, dt, eye);
    if (stale) { stale = false; room.reflectFrom(at); }
    keepUp(gap, session);
  };
  return place;
}
