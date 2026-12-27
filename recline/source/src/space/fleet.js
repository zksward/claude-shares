// The visitors: liner, star sailer, courier, hauler, saucer, scouts, the living ship, and probes sent out from Earth.
// Each ship is one mesh with two pictures (colour + lamp light; relief + roughness + metal) and, at every corner, how much
// of the sky it sees along six ways, which is where its own shadow comes from. Made by scripts/places/asteroid3d/fleet*.py.
import * as THREE from 'three';
import { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
import { SPACE } from './glsl.js';

const ORDER = { hull: -18, sails: -17.9, glass: -17.6, lights: -17.5, beam: -17.4 };
const premultiplied = { depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor };

// Everything is lit in the ship's own space: sun, fill light and eye are turned into it once per corner.
const UNIFORMS = /* glsl */`
uniform vec3 uShine, uShineDir, uMood, uGround; uniform float uBlink, uThrust, uLamps, uClock;
#ifndef WHICH
#define WHICH gl_InstanceID
#endif
#ifdef PARTS
uniform mat4 uParts[PARTS];
#endif
#ifdef FLOCK
uniform mat4 uFlock[FLOCK];
#endif
`;
const SHIP = SPACE + UNIFORMS;
const SHIP_V = SPACE.replace(/^.*finishSpace.*$/m, '') + UNIFORMS; // the last step looks at the pixel, so corners go without it
const PLACE = /* glsl */`
uniform vec3 uLo, uHi;
mat4 whereIs(int part){
  mat4 m = modelMatrix;
#ifdef FLOCK
  m = m * uFlock[WHICH];
#endif
#ifdef PARTS
  m = m * uParts[part];
#endif
  return m;
}
// Lamps that run round the rim: a slow double chase; while it blinks hello, three soft pulses, a turn, and a shimmer.
float chase(float n){
  float a = n / 24., idle = .30 + .70 * pow(.5 + .5 * cos(6.2832 * (a * 2. - uClock * .13)), 3.);
  float p = uBlink, on = smoothstep(0., .06, p) * smoothstep(1., .92, p);
  float pulse = smoothstep(.06, .14, p) * smoothstep(.24, .16, p) + smoothstep(.24, .32, p) * smoothstep(.40, .34, p) + smoothstep(.40, .46, p) * smoothstep(.54, .48, p);
  float turn = smoothstep(.54, .58, p) * smoothstep(.80, .76, p) * exp(-6. * fract(a - (p - .54) * 7.7));
  float shimmer = smoothstep(.80, .84, p) * (.4 + .6 * step(.5, fract(n * .5 + floor(p * 45.) * .5)));
  return mix(idle, .10 + 1.5 * (pulse + turn + shimmer), on);
}`;
const LIGHTING = /* glsl */`
vec3 colour(vec3 c){ return c * (c * (c * .305306 + .682171) + .012523); }
// Of what lies along direction d, the share this place can see past the rest of the ship.
float opening(vec3 a, vec3 b, vec3 d){ vec3 q = d * d; return dot(q, mix(b, a, step(0., d))); }
vec3 bump(vec3 N, vec3 P, vec2 uv, vec2 n){
  vec3 dx = dFdx(P), dy = dFdy(P); vec2 ux = dFdx(uv), uy = dFdy(uv);
  vec3 a = cross(dy, N), b = cross(N, dx), T = a * ux.x + b * uy.x, B = a * ux.y + b * uy.y;
  float s = inversesqrt(max(max(dot(T, T), dot(B, B)), 1e-20)) * (dot(cross(dx, dy), N) < 0. ? -1. : 1.);
  return normalize(T * s * n.x + B * s * n.y + N * sqrt(max(0., 1. - dot(n, n))));
}
float glint(vec3 N, vec3 L, vec3 V, float a){
  vec3 H = normalize(L + V); float a2 = a * a, h = max(dot(N, H), 0.), d = h * h * (a2 - 1.) + 1.00001, l = max(dot(L, H), 0.);
  return a2 / (d * d * max(.1, l * l) * (a * 4. + 2.));
}
vec3 gloss(vec3 f0, float rough, float nv){
  vec4 r = rough * vec4(-1., -.0275, -.572, .022) + vec4(1., .0425, 1.04, -.04);
  float a = min(r.x * r.x, exp2(-9.28 * nv)) * r.x + r.y; vec2 k = vec2(-1.04, 1.04) * a + r.zw; return f0 * k.x + k.y;
}
// What there is to mirror out here: a wide lit planet on one side, a pale river of stars, sunlit rock below if there is any, and the faint dark.
vec3 heavens(vec3 R, vec3 shineDir, vec3 sunDir, float rough){
  float d = dot(R, shineDir), w = .06 + .75 * rough;
  vec3 c = uShine * smoothstep(.62 - w, .62 + w, d) * 1.7;
  vec3 way = normalize(shineDir + sunDir * .7 + vec3(.3, .1, .2)); float band = dot(R, way);
  c += (vec3(.030, .032, .042) * exp(-band * band / (.03 + .5 * rough * rough)) + vec3(.010, .011, .016)) * (1. + dot(uSun, vec3(.12)));
  c += uGround * smoothstep(.10 - w, .10 + w, -R.y) * 1.3;
  return c + uSun * .05 * smoothstep(.2 - rough, 1.2, dot(R, sunDir));
}
`;
const HULL_V = SHIP_V + PLACE + /* glsl */`
in vec4 aP, aVisA, aVisB; in vec2 aUv, aN;
out vec3 vP, vN, vA, vB, vGlow; out vec2 vUv; flat out vec3 vEye, vSun, vShine;
void main(){
  vec3 p = mix(uLo, uHi, aP.xyz), n = vec3(aN, 1. - abs(aN.x) - abs(aN.y)); if (n.z < 0.) n.xy = (1. - abs(n.yx)) * vec2(n.x < 0. ? -1. : 1., n.y < 0. ? -1. : 1.);
  mat4 m = whereIs(int(aP.w * 65535. + .5)), r = uUnroom * m; mat3 q = mat3(r); float s = 1. / dot(q[0], q[0]);
  vEye = (((uUnroom * vec4(cameraPosition, 1.)).xyz - r[3].xyz) * q) * s; vSun = normalize(uSunDir * q); vShine = normalize(uShineDir * q);
  vP = p; vN = normalize(n); vUv = aUv; vA = vec3(aVisA.x, aVisA.z, aVisB.x); vB = vec3(aVisA.y, aVisA.w, aVisB.y);
  float lamp = floor(aVisB.z * 255. + .5), hue = floor(aVisB.w * 255. + .5);
  vGlow = hue > 2.5 ? vec3(.25, .55, 1.) * uThrust : hue > 1.5 ? vec3(1., .10, .04) : hue > .5 ? uMood * (lamp > .5 ? chase(lamp) : .8) : vec3(1., .60, .27) * uLamps;
  gl_Position = projectionMatrix * viewMatrix * m * vec4(p, 1.);
}`;
const HULL_F = SHIP + LIGHTING + /* glsl */`
in vec3 vP, vN, vA, vB, vGlow; in vec2 vUv; flat in vec3 vEye, vSun, vShine; out vec4 frag; uniform sampler2D uCol, uNrm; uniform float uGlowGain;
void main(){
  vec4 t = texture(uCol, vUv), q = texture(uNrm, vUv); vec3 base = colour(t.rgb), V = normalize(vEye - vP), G = normalize(vN);
#ifdef DOUBLE
  if (dot(G, V) < 0.) G = -G; // thin panels, modelled with one side only
#endif
  vec3 N = bump(G, vP, vUv, q.rg * 2. - 1.); float metal = q.a, rough = max(q.b, .06);
#ifndef LITE
  vec3 nx = dFdx(N), ny = dFdy(N); float a = rough * rough; a = sqrt(min(1., a * a + min(.5 * (dot(nx, nx) + dot(ny, ny)), .18))); rough = sqrt(a);
#else
  float a = rough * rough;
#endif
  float nv = max(dot(N, V), 0.), open = smoothstep(.12, .72, opening(vA, vB, vSun)) * smoothstep(-.02, .12, dot(G, vSun));
  vec3 day = uSun * open * max(dot(N, vSun), 0.);
  float w = max(dot(N, vShine) * .6 + .4, 0.), sky = dot(max(vA, vB), vec3(.3333));
  vec3 light = day + uShine * w * w * opening(vA, vB, vShine) + (uShine * .08 + vec3(.006, .007, .010)) * sky + uGround * max(.35 - .65 * N.y, 0.) * vB.y;
  vec3 f0 = mix(vec3(.045), base, metal), R = reflect(-V, N);
#ifdef TURNED
  // Metal brushed in circles: the sun's gleam draws out across the brush lines into two long fans, as on a watch dial.
  vec3 T = normalize(vec3(-vP.z, 1e-4, vP.x)); T = normalize(T - N * dot(N, T)); vec3 H = normalize(vSun + V), Bt = cross(N, T); float ax = a * .32, ay = min(a * 2.6 + .12, 1.);
  float hx = dot(H, T) / ax, hy = dot(H, Bt) / ay, hn = dot(N, H), dd = hx * hx + hy * hy + hn * hn, lh = max(dot(vSun, H), 0.); float gleam = mix(glint(N, vSun, V, max(a, .012)), 1. / (ax * ay * dd * dd * max(.1, lh * lh) * 4.), metal);
#else
  float gleam = glint(N, vSun, V, max(a, .012));
#endif
  vec3 c = base * (1. - metal) * light + min(day * gleam, vec3(30.)) * f0;
  c += heavens(R, vShine, vSun, rough) * gloss(f0, rough, nv) * mix(opening(vA, vB, R), 1., .15);
  c += base * vGlow * (t.a * t.a * uGlowGain);
  frag = vec4(finishSpace(c), 1.);
}`;
// Clear canopies and glass roofs: only what the glass itself adds.
const GLASS_F = SHIP + LIGHTING + /* glsl */`
in vec3 vP, vN, vA, vB, vGlow; in vec2 vUv; flat in vec3 vEye, vSun, vShine; out vec4 frag; uniform sampler2D uCol, uNrm; uniform float uGlowGain;
void main(){
  vec3 V = normalize(vEye - vP), N = normalize(vN); if (dot(N, V) < 0.) N = -N; float nv = max(dot(N, V), 0.), f = .05 + .95 * pow(1. - nv, 5.);
  vec3 c = heavens(reflect(-V, N), vShine, vSun, .05) * f * 1.3 + min(uSun * glint(N, vSun, V, .012) * .05, vec3(14.)) * step(0., dot(N, vSun));
  c += uSun * (.004 + .05 * f) * max(dot(N, vSun), 0.) + vGlow * f * .05;
  frag = vec4(finishSpace(c), .12 + .6 * f);
}`;

// Every lamp, beacon and exhaust of a ship: one card each, all in one draw.
const LIGHT_V = SHIP_V + 'in vec2 iMore;' + PLACE + /* glsl */`
in vec4 iAt, iCol, iWay; out vec2 vQ; flat out vec4 vC; flat out float vKind, vLong;
void main(){
  int kind = int(iCol.w + .5); float phase = iMore.x, lamp = floor(phase), k = 1.; vKind = float(kind); vLong = 0.;
  mat4 m = whereIs(int(iMore.y + .5)); float big = length(m[0].xyz); vec4 c = viewMatrix * m * vec4(iAt.xyz, 1.); vec3 way = mat3(viewMatrix) * mat3(m) * iWay.xyz / big; float far = length(c.xyz), size = iAt.w * big;
  vec3 tint = iCol.rgb;
  if (kind == 1) k = pow(.5 + .5 * cos(6.2832 * (uClock * .45 + iWay.w)), 24.) * 1.6 + .05;                             // beacon
  else if (kind == 2) k = .50 + .09 * sin(uClock * 3.1 + iWay.w * 40.) * sin(uClock * 1.7 + iWay.w * 23.);                 // lantern
  else if (kind == 3) { k = chase(lamp); tint = uMood; }
  else if (kind == 4) { k = uThrust * (.93 + .07 * sin(uClock * 23. + iWay.w * 9.)); }
  else if (kind == 5) k = (.50 + .16 * sin(uClock * .9 + iWay.w * 40.)) * uLamps;                                        // a glow without a flame
  else k *= uLamps;
  vec3 eye = -c.xyz / far; float face = dot(iWay.xyz, iWay.xyz) > .01 && kind != 4 ? smoothstep(-.25, .5, dot(normalize(way), eye)) : 1.;
  float least = far * .0011, grow = max(size, least); k *= face * min(1., size * size / (grow * grow) * 1.6);             // never smaller than about a pixel; dimmer instead
  vQ = position.xy; vec3 p;
  if (kind == 4) { // a plume: the card lies along it and turns to the eye
    float len = length(way), ends = abs(dot(way / len, eye)); vec3 side = normalize(cross(way, eye) + vec3(1e-5, 0., 0.));
    vLong = len / size; p = c.xyz + side * position.x * size * 1.9 + way * (position.y * .5 + .5) - way / len * size * 1.2 * (.5 - position.y * .5); k *= 1. - .93 * ends * ends * ends;
  } else p = c.xyz + vec3(position.xy * grow, 0.) + eye * size * .12;
  vC = vec4(tint, k); gl_Position = projectionMatrix * vec4(p, 1.); if (k < .002) gl_Position = vec4(2., 2., 2., 1.);
}`;
const LIGHT_F = SHIP + /* glsl */`
in vec2 vQ; flat in vec4 vC; flat in float vKind, vLong; out vec4 frag;
void main(){
  float g;
  if (vKind > 4.5) { float r = dot(vQ, vQ); g = max(0., exp(-r * 5.) - .0067) * .75; }
  else if (vKind > 3.5) { float y = vQ.y * .5 + .5, wide = .52 - .30 * y, x = vQ.x / wide; g = exp(-x * x * 1.6) * smoothstep(0., .10, y) * exp(-y * 4.2) * (1. - y) * 1.5; g *= smoothstep(1., .6, abs(vQ.x)); }
  else { float r = length(vQ), f = max(0., 1. - r); f *= f; g = f * .10 + f * f * f * .5 + smoothstep(.17, .09, r) * 1.6; }
  vec3 c = vC.rgb * g * vC.a; c += dot(c, vec3(.33)) * smoothstep(.7, 2., g * vC.a) * .8;
  frag = vec4(uLinear > .5 ? c : (1. - exp(-c * 1.4 * uExposure)) * uFade, 0.);
}`;

// A saucer's dome: frosted glass, warm inside, with its people as soft shapes at their true depth behind it.
const DOME_F = SHIP + LIGHTING + /* glsl */`
in vec3 vP, vN, vA, vB, vGlow; in vec2 vUv; flat in vec3 vEye, vSun, vShine; out vec4 frag; uniform vec3 uDome; uniform sampler2D uCol, uNrm; uniform float uGlowGain;
float blob(vec2 p, vec2 r){ return length(p / r) - 1.; }
void main(){
  vec3 V = normalize(vEye - vP), N = normalize(vN), d = -V; float nv = max(dot(N, V), 0.), R = uDome.y;
  vec3 f = normalize(vec3(V.x, 0., V.z) + 1e-5), right = vec3(f.z, 0., -f.x); vec3 C = vec3(0., uDome.x, 0.);
  float h = (vP.y - uDome.x) / uDome.z, shade = 0.;
  for (int i = 0; i < 3; i++) {
    float n = float(i), a = n * 2.1 + .5 + .10 * sin(uClock * .31 + n * 2.), tall = (.60 + .10 * sin(n * 5.)) * R; vec3 at = C + vec3(cos(a), 0., sin(a)) * R * .40;
    float t = dot(at - vP, f) / min(dot(d, f), -.12); vec3 Q = vP + d * max(t, 0.) - at;
    vec2 p = vec2(dot(Q, right), Q.y) / tall; p.x -= .05 * sin(uClock * .7 + n * 1.9) * p.y;
    float lean = .12 * sin(uClock * .5 + n * 2.7); vec2 q = p - vec2(lean * .3, .74); float c = cos(lean), s = sin(lean); q = mat2(c, s, -s, c) * q;
    float body = min(blob(q - vec2(0., .02), vec2(.225 + .035 * smoothstep(-.1, .2, q.y), .25)), min(blob(p - vec2(0., .13), vec2(.20, .50)), blob(p - vec2(0., -.05), vec2(.42, .34))));
    if (i == 0) { float w = smoothstep(0., .1, uBlink) * smoothstep(1., .9, uBlink); vec2 e = vec2(.30 + .10 * sin(uClock * 7.) * w, mix(.12, .62, w)), o = p - vec2(.13, .20), g = e - vec2(.13, .20); body = min(body, length(o - g * clamp(dot(o, g) / dot(g, g), 0., 1.)) / .075 - 1.); } // one of them waves
    float soft = .12 + .22 * clamp(t / R, 0., 1.);
    shade = max(shade, (1. - smoothstep(-soft, soft * 1.3, body)) * (.97 - .42 * clamp(t / R * .6, 0., 1.)));
  }
  shade *= smoothstep(.95, .70, V.y);                                                      // from right above there is only the glow
  float deep = dot(d, normalize(C + vec3(0., .25 * uDome.z, 0.) - vP));                    // looking toward the lamp in the middle, or past it
  vec3 warm = mix(vec3(.80, .20, .035), vec3(1.12, .46, .115), smoothstep(.45, 1., deep)) * (.35 + .75 * smoothstep(.0, .8, nv));
  warm += vec3(.55, .42, .22) * exp(-h * 6.) * .45;                                       // the glow of their instruments
  vec3 c = warm * mix(vec3(1.), vec3(.16, .11, .10), shade) * uLamps; float open = smoothstep(-.05, .1, dot(N, vSun));
  float fr = .05 + .95 * pow(1. - nv, 5.);
  c += uSun * open * (max(dot(N, vSun), 0.) * vec3(.022, .020, .016) + min(glint(N, vSun, V, .02) * .045, 20.)) + heavens(reflect(-V, N), vShine, vSun, .12) * fr * 1.2 + uShine * .05;
  frag = vec4(finishSpace(c), 1.);
}`;
// The light below a saucer: a cone that is thin at its edges, with bright dust drifting up in it.
const BEAM_V = SHIP_V + PLACE + /* glsl */`
uniform vec3 uCone; uniform float uBeamOn; out vec3 vP, vN; out float vY; flat out vec3 vEye;
void main(){ float y = position.y, r = mix(uCone.y, uCone.y * 3.1, y * uBeamOn); mat4 m = whereIs(0), q = uUnroom * m; mat3 t = mat3(q);
  vEye = (((uUnroom * vec4(cameraPosition, 1.)).xyz - q[3].xyz) * t) / dot(t[0], t[0]); vY = y;
  vP = vec3(position.x * r, uCone.x - y * uCone.z * uBeamOn, position.z * r); vN = normalize(vec3(position.x, .15, position.z)); gl_Position = projectionMatrix * viewMatrix * m * vec4(vP, 1.); }`;
const BEAM_F = SHIP + /* glsl */`
in vec3 vP, vN; in float vY; flat in vec3 vEye; uniform float uBeamOn; uniform vec3 uCone; out vec4 frag;
void main(){ vec3 V = normalize(vEye - vP), N = normalize(vN); float nv = abs(dot(N, V)), side = length(V.xz);
  float g = nv * nv / max(side, .25) * exp(-vY * 2.6) * (1. - smoothstep(.75, 1., vY)) * .42 * uBeamOn;
  float a = atan(vP.z, vP.x) * 9.; vec2 q = vec2(a, vY * 26. + uTime * .55), i = floor(q); float s = hash(i + 3.); q = fract(q) - .5 - (vec2(s, hash(i + 11.)) - .5) * .6;
  g += smoothstep(.16, 0., length(q * vec2(1., .45))) * step(.72, s) * g * 3.;
  vec3 c = mix(uMood, vec3(1.), .45) * g; frag = vec4(uLinear > .5 ? c : (1. - exp(-c * 1.5 * uExposure)) * uFade, 0.); }`;

const SAIL_V = HULL_V.replace('mat4 m = whereIs', /* glsl */`float loose = aVisB.z; // how far this corner is from ropes and spars
  p += normalize(n) * loose * (.55 * sin(uClock * .42 + p.y * .13 + p.x * .11) + .22 * sin(uClock * .93 + p.x * .37 - p.z * .21) + .05 * sin(uClock * 2.3 + p.y * .9 + p.x * .6));
  mat4 m = whereIs`);
// Gold film a few atoms thick: a mirror from the front, a glowing window when the sun is behind it.
const SAIL_F = SHIP + LIGHTING + /* glsl */`
in vec3 vP, vN, vA, vB, vGlow; in vec2 vUv; flat in vec3 vEye, vSun, vShine; out vec4 frag; uniform sampler2D uCol, uNrm; uniform float uGlowGain;
void main(){
  vec4 t = texture(uCol, vUv), q = texture(uNrm, vUv); vec3 base = colour(t.rgb), V = normalize(vEye - vP), G = normalize(vN) * (dot(vN, V) < 0. ? -1. : 1.);
  vec3 N = bump(G, vP, vUv, (q.rg * 2. - 1.)); float nv = max(dot(N, V), .0), nl = dot(N, vSun), rough = q.b, a = rough * rough;
  float film = .5 + .5 * cos(9. * (1. - nv) + q.b * 11. + vP.y * .05); vec3 tint = mix(base, base * vec3(1.05, .86, .80) + vec3(.02, .0, .035), film * .5); // a breath of colour, as on a soap bubble
  float lit = max(nl, 0.), through = max(-nl, 0.), halo = pow(max(dot(-V, vSun), 0.), 5.);
  vec3 c = tint * uSun * lit * .13 + min(uSun * lit * (glint(N, vSun, V, max(a, .05)) + glint(N, vSun, V, .35) * .5), vec3(9.)) * tint * .55;
  c += uSun * mix(vec3(1., .40, .075), vec3(1., .60, .24), halo) * t.a * t.a * (through * .42 + halo * .75 * smoothstep(0., .25, through));    // t.a: how much light the film lets through
  c += heavens(reflect(-V, N), vShine, vSun, rough) * gloss(tint, rough, nv) * 1.4 + tint * uShine * .25 + tint * vec3(1., .55, .22) * uLamps * .02;
  frag = vec4(finishSpace(c), q.a);
}`;

// The visitor, half ship and half creature: a bell of living glass that breathes itself forward, with ribbons drifting behind.
const LIVING = SHIP_V + /* glsl */`
// How far the bell is drawn in: a quick, soft squeeze and a long letting go.
float beat(float lag){ float x = fract(uClock / 9. - lag); return x < .34 ? smoothstep(0., .34, x) : 1. - smoothstep(.34, 1., x); }
vec3 bell(float a, float v){
  float th = v * 2.02, c = beat(v * .10) * v * v, r = 13. * sin(th) * (1. - .17 * c) * (1. + .018 * cos(a * 12.) * smoothstep(.1, .5, v)), lip = smoothstep(.78, 1., v);
  r += lip * .35 * sin(a * 36. + uClock * .5); float z = -cos(th) * 11.5 - 6. - 1.6 * c + lip * (.75 * cos(a * 12.) + .25 * sin(a * 36. + uClock * .5));
  return vec3(cos(a) * r, sin(a) * r, z);
}
mat4 roomFrom(){ return uUnroom * modelMatrix; }
`;
const BELL_V = LIVING + /* glsl */`
in vec2 aAt; out vec3 vP, vN; out vec2 vAV; flat out vec3 vEye, vSun, vShine; out float vBeat;
void main(){ float a = aAt.x, v = aAt.y; vP = bell(a, v); vec3 e = bell(a + .01, v) - vP, f = bell(a, v + .005) - vP; vN = normalize(cross(e, f) + vec3(0., 0., -1e-5)); if (v < .01) vN = vec3(0., 0., -1.);
  mat4 r = roomFrom(); mat3 q = mat3(r); vEye = (((uUnroom * vec4(cameraPosition, 1.)).xyz - r[3].xyz) * q) / dot(q[0], q[0]); vSun = normalize(uSunDir * q); vShine = normalize(uShineDir * q);
  vAV = vec2(a, v); vBeat = beat(.05 + v * .3); gl_Position = projectionMatrix * viewMatrix * modelMatrix * vec4(vP, 1.); }`;
const BELL_F = SHIP + LIGHTING + /* glsl */`
in vec3 vP, vN; in vec2 vAV; flat in vec3 vEye, vSun, vShine; in float vBeat; out vec4 frag; uniform sampler2D uCol;
void main(){
  float a = vAV.x, v = vAV.y; vec4 t = texture(uCol, vec2(a * .477465, v)); vec3 V = normalize(vEye - vP), N = normalize(vN); bool inner = dot(N, V) < 0.; if (inner) N = -N;
  float nv = max(dot(N, V), 0.), rim = pow(1. - nv, 2.2), nl = dot(N, vSun), crown = smoothstep(.30, .14, v + .045 * cos(a * 12.));
  vec3 film = .5 + .5 * cos(6.2832 * (vec3(0., .33, .67) + nv * .9 + v * .7 + t.g * .15));                                 // nacre: colours that slide as you pass
  vec3 body = mix(vec3(.05, .20, .30), vec3(.20, .08, .28), smoothstep(.2, 1., v)) * (.6 + .6 * t.g);
  float soak = .30 + .70 * smoothstep(-.7, 1., nl) + .8 * pow(max(dot(-V, vSun), 0.), 4.);                                   // sunlight wanders about inside the jelly
  vec3 c = body * uSun * soak * (.07 + .22 * rim) + mix(vec3(.08, .32, .42), film, .35) * rim * (.05 + .07 * dot(uSun, vec3(.33)) * max(nl + .4, 0.));
  float wave = pow(.5 + .5 * sin(6.2832 * (v * 1.3 - uClock * .16)), 4.);                                                  // light running down its canals
  c += vec3(.25, .85, 1.) * t.r * (.06 + .34 * wave + .14 * vBeat) * uLamps * (inner ? .5 : 1.);
  c += mix(vec3(1., .55, .30), vec3(1., .42, .62), fract(floor(a * 7.6) * .37)) * t.b * (.55 + .45 * sin(uClock * .8 + a * 3. + v * 9.)) * uLamps * (inner ? .3 : .75);
  float alpha = clamp(.12 + .50 * rim + .22 * t.r + .10 * t.g + .15 * smoothstep(.86, 1., v), 0., .9);
  if (!inner) { // the crown is armoured, and gleams
    vec3 shell = mix(vec3(.17, .21, .33), film * .6, .10) * (.35 + .65 * t.a), h = shell * (uSun * max(nl, 0.) * .55 + uShine * (dot(N, vShine) * .5 + .5) + .015) + (heavens(reflect(-V, N), vShine, vSun, .2) + min(uSun * max(nl, 0.) * glint(N, vSun, V, .06), vec3(9.)) * .35) * mix(vec3(.3), film, .3) * t.a;
    c = mix(c, h + vec3(.25, .85, 1.) * t.r * (.08 + .4 * wave), crown * .93); alpha = mix(alpha, 1., crown * .93);
  }
  c += min(uSun * max(nl, 0.) * glint(N, vSun, V, .015) * .02, vec3(1.2)) * (inner ? 0. : 1.);
  frag = vec4(finishSpace(c) * (uLinear > .5 ? 1. : smoothstep(0., .02, alpha)), alpha);
}`;
const TRAIN_V = LIVING + /* glsl */`
in vec4 aAt; in vec2 aKind; out vec2 vQ; out vec3 vTint; flat out float vKind; out float vThin, vLit; // aAt: angle, along, across, seed
vec3 line(float a, float l, float s, float kind){
  float arm = step(kind, .5), long_ = mix(34. + 16. * s, 27. + 8. * s, arm); vec3 root = arm > .5 ? vec3(cos(a) * 2.4, sin(a) * 2.4, -7.) : bell(a, .955);
  float open = arm > .5 ? 1.8 * sin(min(l * 2.4, 1.57)) : -.30 * length(root.xy) * smoothstep(0., 1., l), w = uClock * .55 - l * (3.6 + s) + s * 6.;
  vec2 o = normalize(root.xy) * open + vec2(sin(w + a), cos(w * .83 + a * 2.)) * (l * (1.2 + 3.0 * l)) + vec2(sin(w * 2.3), cos(w * 1.9 + 1.)) * l * .5;
  return root + vec3(o, long_ * l * (1. - .05 * beat(.2 + l * .5)));
}
void main(){
  float a = aAt.x, l = aAt.y, x = aAt.z, s = aAt.w, kind = aKind.x; vec3 p = line(a, l, s, kind), T = normalize(line(a, l + .012, s, kind) - p);
  mat4 r = roomFrom(); mat3 q = mat3(r); vec3 eye = (((uUnroom * vec4(cameraPosition, 1.)).xyz - r[3].xyz) * q) / dot(q[0], q[0]), V = eye - p; float far = length(V); vThin = 1.;
  if (kind < .5) { vec3 out_ = normalize(vec3(cos(a + l * 2.5), sin(a + l * 2.5), 0.)), side = normalize(cross(T, out_)); float w = (1.35 * pow(sin(min(l * 2.2 + .15, 1.571)), .7)) * (1. - l * l * .85);
    p += side * x * w + out_ * w * x * x * .55 * sin(l * 46. + s * 9. + sign(x) * 1.3 - uClock * .6); vec3 n = normalize(cross(side, T)); vLit = .35 + .65 * abs(dot(n, normalize(uSunDir * q))); }
  else { float w = .075 * (1. - .7 * l), least = far * .0009; vThin = min(1., w / least); p += normalize(cross(T, V)) * x * max(w, least) * 3.; vLit = 1.; }
  vQ = vec2(x, l); vKind = kind; vTint = mix(vec3(1., .50, .34), mix(vec3(.30, .75, 1.), vec3(.62, .38, 1.), fract(s * 7.3)), kind < .5 ? smoothstep(.1, .9, l) : 1.);
  gl_Position = projectionMatrix * viewMatrix * modelMatrix * vec4(p, 1.); vThin *= 1. - smoothstep(.75, 1., l); vLit *= .6 + .4 * sin(uClock * .5 + s * 20.); }`;
const TRAIN_F = SHIP + /* glsl */`
in vec2 vQ; in vec3 vTint; flat in float vKind; in float vThin, vLit; out vec4 frag; uniform sampler2D uCol;
void main(){ float x = abs(vQ.x), l = vQ.y; vec3 c; float alpha;
  float run = pow(.5 + .5 * sin(6.2832 * (l * 3. - uClock * .16)), 6.);
  if (vKind < .5) { vec4 t = texture(uCol, vec2(l * 4., .55 + vQ.x * .28)); float hem = smoothstep(.80, .97, x), spine = exp(-x * x * 60.);
    c = vTint * (dot(uSun, vec3(.33)) * .05 * vLit * (.5 + t.g) + .03 + (hem * .14 + spine * .26 + t.r * .15) * (.4 + run) * uLamps); alpha = (.10 + .16 * t.g + .3 * spine + .2 * hem) * vThin; c *= vThin; }
  else { float d = fract(l * 34.), bead = smoothstep(.22, .05, length(vec2(x * .5, (d - .5) * 1.1))), cord = smoothstep(.42, .20, x); // a cord with beads of light along it
    c = vTint * (cord * (.07 + .03 * dot(uSun, vec3(.33))) + bead * (.25 + 1.5 * run) * uLamps) * vThin; alpha = cord * .5 * vThin; }
  frag = vec4(finishSpace(c) * step(.001, alpha + dot(c, vec3(1.))), alpha);
}`;

const PARTS = 8;
const M = new THREE.Matrix4(); const Q = new THREE.Quaternion(); const v3 = (a) => new THREE.Vector3(...a);
const read = async (url, as) => { const r = await fetch(url); if (!r.ok) throw new Error(`${url}: ${r.status}`); return r[as](); };

/** Columns of differences back into corners: see geometry() in fleetkit.py. */
function unpack(buf, J) {
  const n = J.verts; const wide = new Uint16Array(buf, 0, n * 5); const slim = new Uint8Array(buf, n * 10, n * 11); const step = new Int32Array(buf, J.index, J.tris * 3);
  const a = { aP: new Uint16Array(n * 4), aUv: new Uint16Array(n * 2), aN: new Int8Array(n * 4), aVisA: new Uint8Array(n * 4), aVisB: new Uint8Array(n * 4) };
  const col = (from, at, to, size, off) => { for (let i = 0, v = 0; i < n; i++) { v += from[at * n + i]; to[i * size + off] = v; v = to[i * size + off]; } };
  for (let k = 0; k < 3; k++) col(wide, k, a.aP, 4, k);
  for (let k = 0; k < 2; k++) { col(wide, 3 + k, a.aUv, 2, k); col(slim, k, a.aN, 4, k); }
  for (let k = 0; k < 4; k++) col(slim, 2 + k, a.aVisA, 4, k);
  col(slim, 6, a.aVisB, 4, 0); col(slim, 7, a.aVisB, 4, 1); col(slim, 9, a.aVisB, 4, 2); col(slim, 10, a.aVisB, 4, 3); col(slim, 8, a.aP, 4, 3);
  const index = new (n > 65535 ? Uint32Array : Uint16Array)(step.length); let v = 0;
  for (let i = 0; i < step.length; i++) index[i] = v += step[i];
  return { a, index };
}

/**
 * Everything that visits. Nothing is fetched but a list until a ship's load() is called.
 * ships[name]: object (add it to the scene; nose along -z), length, load(), free(), update(t, dt, state); `ready` once it can be seen.
 */
export async function loadFleet(renderer, base, u, ktx = new KTX2Loader().detectSupport(renderer)) {
  const list = await read(`${base}fleet.json`, 'json'); const ships = {}; let lite = false;
  for (const J of list) ships[J.name] = J.name === 'visitor' ? being(J) : make(J);
  return { ships, ease(level) { const now = level > 0; if (now === lite) return; lite = now; for (const s of Object.values(ships)) s.lite(now); } };

  /** The visitor: no picture of a hull, only of a skin. Bell inside and out, its train, its lights: three draws. */
  function being(J) {
    const object = new THREE.Group(); object.name = J.name; const state = { lamps: 1 }; let meshes = []; let wanted = 0; let count = 0; // which load is under way, so that a late one is dropped
   
    const own = { ...u, uCol: { value: null }, uClock: { value: 0 }, uLamps: { value: 1 }, uMood: { value: new THREE.Vector3(1, 1, 1) }, uGround: { value: new THREE.Vector3() }, uBlink: { value: 0 }, uThrust: { value: 1 }, uLo: { value: new THREE.Vector3() }, uHi: { value: new THREE.Vector3() } };
    const net = (rows, cols, f) => { const p = []; const i = []; for (let y = 0; y <= rows; y++) for (let x = 0; x <= cols; x++) { p.push(...f(x / cols, y / rows)); if (x < cols && y < rows) { const k = y * (cols + 1) + x; i.push(k, k + 1, k + cols + 2, k, k + cols + 2, k + cols + 1); } } return { p, i }; };
    const ship = { object, length: J.length, triangles: 27224, state, ready: false, load, free, update, lite() {} };
    function put(g, vertexShader, fragmentShader, order, how, defines = {}) { const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: own, vertexShader, fragmentShader, defines, ...premultiplied, ...how })); m.name = `visitor ${order}`; m.renderOrder = ORDER[order]; g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 0, 14), 38); meshes.push(m); object.add(m); }
    async function load() {
      if (wanted) return ship.loading; const mine = wanted = ++count;
      return (ship.loading = (async () => {
         const skin = await ktx.loadAsync(`${base}visitor_a.ktx2`);  if (wanted !== mine) { skin.dispose(); return; }
        skin.colorSpace = THREE.NoColorSpace; skin.wrapS = THREE.RepeatWrapping; skin.anisotropy = 4; renderer.initTexture(skin); own.uCol.value = skin;
        const rnd = (n) => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); }; const bell = net(40, 108, (x, y) => [x * Math.PI * 2, y]); const n = bell.i.length;
        const g = new THREE.BufferGeometry(); g.setAttribute('aAt', new THREE.Float32BufferAttribute(bell.p, 2)); g.setIndex([...Array.from({ length: n / 3 }, (_, k) => [bell.i[k * 3], bell.i[k * 3 + 2], bell.i[k * 3 + 1]]).flat(), ...bell.i]); // the far wall first, then the near one
        const P = []; const K = []; const I = [];
        const strand = (kind, a, seed, rows, cols) => { const s = net(rows, cols, (x, y) => [a, y, x * 2 - 1, seed]); const o = P.length / 4; P.push(...s.p); I.push(...s.i.map((k) => k + o)); for (let k = 0; k < s.p.length / 4; k++) K.push(kind, 0); };
        for (let k = 0; k < 7; k++) strand(0, k / 7 * Math.PI * 2, rnd(k), 80, 6); for (let k = 0; k < 36; k++) strand(1, (k + .5) / 36 * Math.PI * 2, rnd(k + 20), 44, 1);
        const train = new THREE.BufferGeometry(); train.setAttribute('aAt', new THREE.Float32BufferAttribute(P, 4)); train.setAttribute('aKind', new THREE.Float32BufferAttribute(K, 2)); train.setIndex(I);
        const lamps = [[0, 0, -9, 7.5, 1, .46, .22, 5, 0, 0, 0, 0, 0, 0], [0, 0, -9, 2.6, 1, .72, .42, 5, .4, 0, 0, 0, 0, 0]];
        for (let k = 0; k < 26; k++) { const a = k * 2.4; const r = 1.6 + 5.2 * rnd(k + 3); lamps.push([Math.cos(a) * r, Math.sin(a) * r, -13.5 + 8 * rnd(k + 60) + r * .35, .9 + 1.1 * rnd(k + 90), ...(k % 3 ? [1, .5, .28] : [.4, .85, 1]), 5, rnd(k + 5), 0, 0, 0, 0, 0]); }
        put(train, TRAIN_V, TRAIN_F, 'sails', { side: THREE.DoubleSide }); put(cards(lamps, 0), LIGHT_V, LIGHT_F, 'glass', { blendDst: THREE.OneFactor }, { WHICH: '0' }); put(g, BELL_V, BELL_F, 'lights', { side: THREE.FrontSide }); ship.ready = true;
      })());
    }
    function free() { wanted = 0; ship.ready = false; for (const m of meshes) { object.remove(m); m.geometry.dispose(); m.material.dispose(); } meshes = []; own.uCol.value?.dispose(); own.uCol.value = null; }
    function update(t, dt = 0, now) { if (now) Object.assign(state, now); own.uClock.value = t % 3600; own.uLamps.value = state.lamps; }
    return ship;
  }

  function make(J) {
    const object = new THREE.Group(); object.name = J.name; const x = J.extra ?? {}; const flock = x.flock ?? 0; const state = { beam: 0, blink: 0, thrust: 1, lamps: 1, mood: [.45, .8, 1.], ground: [0, 0, 0] };
    const parts = Array.from({ length: PARTS }, () => new THREE.Matrix4()); const poses = Array.from({ length: flock || 1 }, () => new THREE.Matrix4());
    const own = { ...u, uLo: { value: v3(J.lo) }, uHi: { value: v3(J.hi) }, uCol: { value: null }, uNrm: { value: null }, uMood: { value: v3(state.mood) }, uGround: { value: new THREE.Vector3() }, uBlink: { value: 0 }, uThrust: { value: 1 }, uLamps: { value: 1 }, uClock: { value: 0 },
      uGlowGain: { value: x.gain ?? 3 }, uParts: { value: parts }, uFlock: { value: poses }, uDome: { value: v3(x.dome ?? [0, 0, 0]) }, uCone: { value: new THREE.Vector3(...(x.beam ?? [0, 0]), 15) }, uBeamOn: { value: 0 } };
    const defines = { ...(x.parts && { PARTS }), ...(x.turned && { TURNED: 1 }), ...(x.double && { DOUBLE: 1 }), ...(flock && { FLOCK: flock }) }; const size = Math.hypot(...J.hi.map((h, i) => Math.max(Math.abs(h), Math.abs(J.lo[i]))));
    let meshes = []; let wanted = 0; let count = 0; // which load is under way, so that a late one is dropped
    let beam = null;
    const ship = { object, length: J.length, triangles: J.tris * (flock || 1), state, ready: false, load, free, update, lite(on) { for (const m of meshes) { if (on) m.material.defines.LITE = 1; else delete m.material.defines.LITE; m.material.needsUpdate = true; } } };

    function put(g, vertexShader, fragmentShader, order, how = {}, more = {}) {
      const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: own, vertexShader, fragmentShader, ...how, defines: { ...defines, ...(lite && { LITE: 1 }), ...more } }));
      m.name = `${J.name} ${order}`; m.renderOrder = ORDER[order]; m.frustumCulled = !flock; g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), size * 1.15); meshes.push(m); object.add(m); return m;
    }
    async function load() {
      if (wanted) return ship.loading; const mine = wanted = ++count;
      return (ship.loading = (async () => {
        
        const [buf, col, nrm] = await Promise.all([fetch(`${base}${J.name}.pack`).then((r) => new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()), ktx.loadAsync(`${base}${J.name}_a.ktx2`), ktx.loadAsync(`${base}${J.name}_n.ktx2`)]);
         if (wanted !== mine) { col.dispose(); nrm.dispose(); return; }
        for (const t of [col, nrm]) { t.colorSpace = THREE.NoColorSpace; t.anisotropy = 4; t.minFilter = THREE.LinearMipmapLinearFilter; renderer.initTexture(t); }
        own.uCol.value = col; own.uNrm.value = nrm;
        const { a, index } = unpack(buf, J); const at = {}; for (const [k, v] of Object.entries(a)) at[k] = new THREE.BufferAttribute(v, k === 'aUv' ? 2 : 4, true);
        const whole = new THREE.BufferAttribute(index, 1); let from = 0;
        const piece = (k) => { const g = flock ? new THREE.InstancedBufferGeometry() : new THREE.BufferGeometry(); if (flock) g.instanceCount = flock; for (const [n, v] of Object.entries(at)) g.setAttribute(n, v); g.setIndex(whole); g.setDrawRange(from, J.sets[k] * 3); from += J.sets[k] * 3; return g; };
        const [hull, glass, sails, dome] = J.sets.map((_, k) => piece(k));
        put(hull, HULL_V, HULL_F, 'hull', x.double ? { side: THREE.DoubleSide } : {});
        if (J.sets[1]) put(glass, HULL_V, GLASS_F, 'glass', { ...premultiplied, side: THREE.DoubleSide });
        if (J.sets[2]) put(sails, SAIL_V, SAIL_F, 'sails', { ...premultiplied, depthWrite: true, side: THREE.DoubleSide });
        if (J.sets[3]) put(dome, HULL_V, DOME_F, 'hull');
        if (J.lights.length) put(cards(J.lights, flock), LIGHT_V, LIGHT_F, 'lights', { ...premultiplied, blendDst: THREE.OneFactor }, { WHICH: 'int(iMore.y + .5)' });
        if (x.beam) { const g = new THREE.CylinderGeometry(1, 1, 1, 48, 12, true); g.translate(0, .5, 0); beam = put(g, BEAM_V, BEAM_F, 'beam', { ...premultiplied, blendDst: THREE.OneFactor, side: THREE.BackSide }); }
        ship.ready = true; update(own.uClock.value, 0);
      })());
    }
    function free() {
      wanted = 0; ship.ready = false; for (const m of meshes) { object.remove(m); m.geometry.dispose(); m.material.dispose(); } meshes = []; beam = null;
      for (const k of ['uCol', 'uNrm']) { own[k].value?.dispose(); own[k].value = null; }
    }
    function update(t, dt = 0, now) {
      if (now) Object.assign(state, now); own.uClock.value = t % 3600; const m = state.mood; if (m.isColor) own.uMood.value.set(m.r, m.g, m.b); else own.uMood.value.set(...m);
      own.uGround.value.set(...state.ground); own.uBlink.value = state.blink; own.uThrust.value = state.thrust; own.uLamps.value = state.lamps; own.uBeamOn.value = state.beam; if (beam) beam.visible = state.beam > .01;
      x.parts?.forEach((p, i) => { // turning rings, dishes and gimbals: round `axis` through `at`
        const a = p.turn ? (t * p.turn) % (Math.PI * 2) : p.sway * Math.sin(t * p.rate + i * 2.1);
        parts[i + 1].makeRotationFromQuaternion(Q.setFromAxisAngle(v3(p.axis), a)).setPosition(v3(p.at)).multiply(M.makeTranslation(-p.at[0], -p.at[1], -p.at[2]));
      });
      if (flock) for (let i = 0; i < flock; i++) play(poses[i], t, i);
    }
    return ship;
  }
}

/** One card for every lamp. */
function cards(lights, flock) {
  const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
  const all = flock ? Array.from({ length: flock }, (_, i) => lights.map((l) => [...l.slice(0, 13), i])).flat() : lights; const put = (name, n, f) => g.setAttribute(name, new THREE.InstancedBufferAttribute(new Float32Array(all.flatMap(f)), n));
  put('iAt', 4, (l) => l.slice(0, 4)); put('iCol', 4, (l) => l.slice(4, 8)); put('iWay', 4, (l) => [...l.slice(10, 13), l[8]]); put('iMore', 2, (l) => [l[9], l[13]]);
  g.instanceCount = all.length; return g;
}

// Three scouts at play: one long loop round the rock, each a little behind the last, leaping above the horizon and diving under it.
const P0 = new THREE.Vector3(); const P1 = new THREE.Vector3(); const P2 = new THREE.Vector3(); const X = new THREE.Vector3(); const Y = new THREE.Vector3(); const Z = new THREE.Vector3();
const loop = (out, t, i) => {
  const a = t * .21 - i * .13; const wild = Math.sin(t * .11 + i * 2.4); const far = 1 + .10 * Math.sin(a * 2.3 + i) + .05 * i;
  return out.set(Math.cos(a) * 27 * far + Math.sin(a * 3 + i) * 1.4, 3.6 + 5.4 * Math.sin(a * 3 + .4 * i) + 1.3 * wild, Math.sin(a) * 37 * far);
};
function play(m, t, i) {
  loop(P0, t - .15, i); loop(P1, t, i); loop(P2, t + .15, i); const spin = Math.floor(t / 13 + i * .37); const k = Math.min(1, ((t / 13 + i * .37) - spin) * 6); // now and then a barrel roll
  const roll = k * k * (3 - 2 * k) * Math.PI * 2 * (spin % 2 ? 1 : -1);
  Z.subVectors(P0, P2).normalize(); Y.set(0, 1, 0).addScaledVector(P0.add(P2).addScaledVector(P1, -2), 6); X.crossVectors(Y, Z).normalize(); Y.crossVectors(Z, X);
  X.multiplyScalar(Math.cos(roll)).addScaledVector(Y, Math.sin(roll)); Y.crossVectors(Z, X); m.makeBasis(X, Y, Z).setPosition(P1);
}
