// The tall windows: weather or a moonlit garden beyond them, rain on the glass, the room faintly mirrored in it, and dust in the air.
import * as THREE from 'three';
import { WEATHER } from '../photo-place.js';
import { COMMON } from './glsl.js';
import { add, own } from './fire.js';

/** The outdoors is drawn only where there is glass. */
export function panes(list, uniforms, weather) {
  const P = [];
  const N = [];
  const idx = [];
  for (const pane of list) {
    const c = pane.map((q) => new THREE.Vector3(...q));
    const n = new THREE.Vector3().crossVectors(c[1].clone().sub(c[0]), c[2].clone().sub(c[0])).setY(0).normalize();
    if (n.dot(c[0].clone().setY(0)) > 0) n.negate(); // towards the middle of the room
    const o = P.length / 3;
    for (const q of c) { P.push(q.x, q.y, q.z); N.push(n.x, n.y, n.z); }
    idx.push(o, o + 1, o + 2, o, o + 2, o + 3);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3));
  g.setIndex(idx);
  const { uRoom, uUnroom, uFade, uLinear, uSunDir, uEnv, uEnvAt, uExposure, uLow, uHigh } = uniforms;
  return own(new THREE.Mesh(g, new THREE.ShaderMaterial({
    side: THREE.DoubleSide, uniforms: { ...weather, uRoom, uUnroom, uFade, uLinear, uSunDir, uEnv, uEnvAt, uExposure, uLow, uHigh },
    vertexShader: /* glsl */`
      varying vec2 vUv; varying vec3 vLocal, vRay, vIn; uniform mat4 uRoom, uUnroom;
      void main(){
        vLocal = position; vIn = normal; vUv = vec2(dot(position, vec3(-normal.z, 0., normal.x)), position.y);
        vRay = position - (uUnroom * vec4(cameraPosition, 1.)).xyz;
        gl_Position = projectionMatrix * viewMatrix * uRoom * vec4(position, 1.);
      }`,
    fragmentShader: `${WEATHER}${GARDEN}${GLASS}`,
  })), 'panes', -18);
}

const GARDEN = /* glsl */`
uniform float uNight, uLinear, uExposure; uniform vec3 uSunDir, uEnvAt, uLow, uHigh; uniform samplerCube uEnv; varying vec3 vIn;
// A calm, clear night: a moon, a few thin clouds, old trees standing in ground mist, and a lawn running down to them.
vec3 garden(vec3 d, vec3 moon, float lod){
  d = normalize(d); float az = atan(d.x, -d.z), up = d.y, m = max(dot(d, moon), 0.);
  vec3 c = mix(vec3(.052, .082, .150), vec3(.010, .018, .048), smoothstep(-.02, .75, up)) + vec3(.10, .13, .19) * pow(m, 7.);
  vec2 q = d.xz / (max(up, 0.) + .22) * vec2(1.1, 2.) + vec2(uTime * .003, 0.);
  float cl = smoothstep(.46, .92, noise(q) * .55 + noise(q * 2.7 + 7.) * .3 + noise(q * 7.1) * .15);
  vec2 s = vec2(az, up) * 48., id = floor(s); vec3 r = h3(id);
  c += step(.90, r.z) * smoothstep(.085, .0, length(fract(s) - .5 - (r.xy - .5) * .7)) * (.25 + 1.2 * r.x * r.x) * (.75 + .25 * sin(uTime * (1. + r.y * 2.) + r.x * 40.)) * vec3(.62, .68, .8) * (1. - cl) * smoothstep(.02, .3, up) * step(lod, 1.);
  c = mix(c, vec3(.085, .110, .165) + vec3(.42, .48, .56) * pow(m, 14.), cl * .7);
  c += vec3(.40, .48, .62) * (pow(m, 90.) * .22 + pow(m, 1400.) * .7);
  c = mix(c, vec3(2.3, 2.3, 2.15) * (.72 + .28 * noise(d.yz * 46.)), smoothstep(.99965, .99978, m));
  vec3 mist = vec3(.066, .092, .142) + vec3(.05, .06, .08) * pow(m, 3.);
  vec2 k = vec2(az / 2.617994 + .5, (asin(clamp(up, -1., 1.)) + .1047) / .872665); bool wood = abs(k.x - .5) < .495 && k.y > 0. && k.y < 1.;
  vec2 sway = vec2(sin(uTime * .6 + up * 9. + az * 5.) * .0007 * max(up, 0.) * 6., 0.);
  if (wood) c = mix(c, mist * .62, textureLod(tTrees, k, lod).r);
  c = mix(c, mist * 1.1, exp(-abs(up) * 30.) * .55);
  if (up < 0.) {
    vec2 g = d.xz / max(-up, .004) * 1.7; float far = length(g), grass = noise(g * 1.1) * .45 + noise(g * 5.) * .3 + noise(g * 19.) * .25 * smoothstep(26., 5., far);
    vec3 lawn = vec3(.030, .048, .062) * (.45 + 1.1 * grass) + vec3(.05, .06, .075) * step(.93, h2(floor(g * 34.))) * smoothstep(12., 3., far); // dew
    float path = smoothstep(.75, .55, abs(g.x - 1.4 - 1.6 * sin(g.y * .13))); lawn = mix(lawn, vec3(.105, .125, .155) * (.8 + .4 * noise(g * 9.)), path * .8);
    float shade = smoothstep(.45, .7, noise(vec2(g.x * .35 + g.y * .12, g.y * .10) + 3.)); lawn *= 1. - .55 * shade; // long shadows of the trees
    c = mix(lawn, mist * .9, smoothstep(9., 70., far));
  }
  if (wood) { c = mix(c, vec3(.018, .027, .045), textureLod(tTrees, k + sway, lod).g); c = mix(c, vec3(.006, .010, .017), textureLod(tTrees, k + sway * 2., lod).b); }
  return c;
}
`;

const GLASS = /* glsl */`
// Drops that cling, and drops that let go and run. Slope in xy, cover in z.
vec3 beads(vec2 p, float size, float seed, float px){
  vec2 g = p / size, id = floor(g); vec3 r = h3(id + seed); float t = uTime * (.012 + .02 * r.z) + r.x * 7., age = fract(t);
  float rad = (.10 + .29 * r.z * r.z) * smoothstep(0., .12, age) * (1. - smoothstep(.93, 1., age)) * step(.34, fract(r.y * 17.3 + floor(t) * .37));
  vec2 q = (fract(g) - .5 - (r.xy - .5) * (1. - 2. * rad) * .9) / max(rad, .001); q.y *= q.y > 0. ? .78 : 1.05; q += (vec2(noise(g * 5.), noise(g * 5. + 31.)) - .5) * .34;
  float l = length(q); return vec3(q * l, (1. - smoothstep(.75, 1.05, l)) * smoothstep(.8, 2.2, rad * size / px));
}
vec4 runner(vec2 p, float w, float seed){
  float col = floor(p.x / w); vec3 r = h3(vec2(col, seed)); float H = 1.5 + r.x, t = uTime * (.03 + .06 * r.y) + r.z * 9., fall = t + .05 * sin(t * 23.) + .03 * sin(t * 61.);
  float v = -(p.y + fall) / H + r.y * 5., back = H - fract(v) * H, lane = floor(v); float R = .0055 + .003 * r.z;
  float dx = p.x - (col + .5 + .3 * (h1(col * 3.7 + lane) - .5) + .10 * sin(p.y * 31. + r.x * 20.) + .05 * sin(p.y * 83.)) * w, on = step(.25, h1(col * 9.1 + lane * 5.3 + seed));
  vec2 q = vec2(dx, back - R) / R; q.y *= q.y > 0. ? .62 : 1.; float l = length(q), head = 1. - smoothstep(.75, 1.05, l), track = smoothstep(R * .85, R * .4, abs(dx)) * smoothstep(.9, 0., back) * step(R, back);
  return vec4(mix(vec2(dx / R * .5 * track, 0.), q * l, head), head * on, track * on);
}
vec3 beyond(vec3 d, vec3 moon, float lod){ return uNight > .5 ? garden(d, moon, lod) : scene(d, lod); }
void main(){
  vec3 side = vec3(vIn.z, 0., -vIn.x), ray = normalize(vRay); // turned so that every wall looks out at the best of the picture
  vec3 d = vec3(dot(ray, side), ray.y, dot(ray, vIn)), moon = vec3(dot(uSunDir, side), uSunDir.y, dot(uSunDir, vIn));
  if (uLinear > .5) { gl_FragColor = vec4(beyond(d, moon, 3.) * (uSeen > 0. ? .16 : uNight > .5 ? .09 : .035), 12.); return; }
  vec2 p = vUv; float px = length(fwidth(p)) * .7;
  vec2 tilt = (vec2(noise(p * 7.), noise(p * 7. + 40.)) - .5) * .010; // old glass is never quite flat
  vec3 c;
  if (uWet > 0.) {
    vec3 a = beads(p, .034, 3., px), b = beads(p + .37, .018, 11., px), drop = a.z > b.z ? a : b; vec4 r = runner(p, .06, 5.), s = runner(p + vec2(.021, .7), .083, 23.); float wet = max(r.w, s.w);
    drop.z *= 1. - wet; drop = mix(drop, vec3(r.xy, 1.), r.z); drop = mix(drop, vec3(s.xy, 1.), s.z); drop.z *= uWet;
    float mist = (.5 + .5 * noise(p * 3.)) * (1. - .85 * wet) * uWet * smoothstep(2.6, .5, p.y);
    c = weather(beyond(d + vec3(tilt + r.xy * r.w * .05 + s.xy * s.w * .05, 0.), moon, .4 + 2.6 * mist), d);
    vec3 lens = beyond(vec3(d.x / -d.z - drop.x * .95, d.y / -d.z - drop.y * .75 + .16, -1.), moon, 2.6) * (.62 + .55 * smoothstep(1.05, .35, length(drop.xy)));
    c = mix(c, min(lens, c * 2.4 + .03), drop.z * .85);
  } else c = weather(beyond(d + vec3(tilt * .5, 0.), moon, .2), d);
  // The room, faint in the glass, as it is on any lit evening.
  vec3 R = reflect(ray, vIn) + vec3(tilt.x, tilt.y, tilt.x) * 1.5, m = max((uLow - vLocal) / R, (uHigh - vLocal) / R);
  float nv = abs(dot(ray, vIn)); vec3 room = textureLod(uEnv, vLocal + R * max(.01, min(m.x, min(m.y, m.z))) - uEnvAt, 0.).rgb;
  c += room * uExposure * (.05 + .95 * pow(1. - nv, 5.));
  gl_FragColor = vec4(pow(tone(c), vec3(1. / 2.2)) * uFade + (h2(gl_FragCoord.xy) - .5) / 200., 1.);
}`;

/** Dust: bright where the sun or moon comes in, a little warm near the hearth. */
export function dust(uniforms, n = 360) {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(Float32Array.from({ length: n * 3 }, (_, i) => { const x = Math.sin(i * 91.7) * 47453.5453; return x - Math.floor(x); }), 3));
  return own(new THREE.Points(g, add({ uniforms, vertexShader: COMMON + /* glsl */`
    out vec3 vC; void main(){ vec3 q = fract(position + vec3(sin(uTime * .05 + position.y * 40.) * .03, -uTime * .003 * (.4 + position.x), cos(uTime * .04 + position.x * 50.) * .02)), P = vec3(mix(uLow.x + .25, uHigh.x - .25, q.x), q.y * 3.8 + .1, mix(uLow.z + .25, uHigh.z - .35, q.z));
      vec4 c = viewMatrix * uRoom * vec4(P, 1.); float z = -c.z, tw = sin(uTime * .8 + position.z * 90.); vec2 o = P.yz + (uBeamY.z - P.x) * uSunDir.yz / uSunDir.x; vec3 i = step(uBeamA, vec3(o.y)) * step(vec3(o.y), uBeamB);
      float lit = step(uBeamY.x, o.x) * step(o.x, uBeamY.y) * (i.x + i.y + i.z) * step(.0001, uBeam); vec3 f = P - uFireAt;
      vC = (uSun * lit * .30 + FLAME * uFireLit * .02 / (dot(f, f) + .4)) * smoothstep(.25, .8, z) * smoothstep(9., 3., z) * (.35 + .65 * tw * tw); gl_Position = projectionMatrix * c; gl_PointSize = clamp(5. / z, 1.5, 6.); }`,
    fragmentShader: COMMON + 'in vec3 vC; out vec4 frag; void main(){ float r = length(gl_PointCoord - .5) * 2.; frag = vec4(vC * smoothstep(1., .2, r) * uFade, 0.); }' })), 'dust', -14.7);
}
