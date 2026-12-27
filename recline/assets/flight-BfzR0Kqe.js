import{Bn as R,C,En as te,Et as ne,H as i,L as a,N as o,R as s,U as c,V as l,Vn as u,X as d,Z as f,_t as p,a as m,at as h,b as g,bt as _,i as v,it as y,k as b,ln as x,o as S,rt as A,sn as T,w,wn as E,y as D,yn as O,yt as k,z,zn as j}from"./three.core-nH_VkGms.js";import{a as M,o as N,t as P}from"./fire-DInNLTiQ.js";import{t as ee}from"./KTX2Loader-gFyaZ8n0.js";var F=`
precision highp float; precision highp int; precision highp sampler2DArray;
uniform float uTime, uExposure, uFade, uLinear;
uniform mat4 uUnroom;
uniform vec3 uSunDir, uSun;
float hash(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
vec3 aces(vec3 x){ float l = max(dot(x, vec3(.3, .5, .2)), .3) - .3; x *= (.3 + l / (1. + l * 1.35)) / (.3 + l); return clamp((x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14), 0., 1.); }
// The last step for every color: exposure, tone curve, fade and a little grain against banding. While a mirror is being filled it stays linear, and uExposure puts it on the room's own scale.
vec3 finishSpace(vec3 c){ return uLinear > .5 ? c * uExposure : pow(aces(c * uExposure), vec3(1. / 2.2)) * uFade + (hash(gl_FragCoord.xy) - .5) / 200.; }
`,I={hull:-18,sails:-17.9,glass:-17.6,lights:-17.5,beam:-17.4},L={depthWrite:!1,blending:5,blendSrc:201,blendDst:205,blendSrcAlpha:200,blendDstAlpha:201},e=`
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
`,t=F+e,n=F.replace(/^.*finishSpace.*$/m,``)+e,r=`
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
}`,B=`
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
`,V=n+r+`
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
}`,H=t+B+`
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
}`,re=t+B+`
in vec3 vP, vN, vA, vB, vGlow; in vec2 vUv; flat in vec3 vEye, vSun, vShine; out vec4 frag; uniform sampler2D uCol, uNrm; uniform float uGlowGain;
void main(){
  vec3 V = normalize(vEye - vP), N = normalize(vN); if (dot(N, V) < 0.) N = -N; float nv = max(dot(N, V), 0.), f = .05 + .95 * pow(1. - nv, 5.);
  vec3 c = heavens(reflect(-V, N), vShine, vSun, .05) * f * 1.3 + min(uSun * glint(N, vSun, V, .012) * .05, vec3(14.)) * step(0., dot(N, vSun));
  c += uSun * (.004 + .05 * f) * max(dot(N, vSun), 0.) + vGlow * f * .05;
  frag = vec4(finishSpace(c), .12 + .6 * f);
}`,U=n+`in vec2 iMore;`+r+`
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
}`,ie=t+`
in vec2 vQ; flat in vec4 vC; flat in float vKind, vLong; out vec4 frag;
void main(){
  float g;
  if (vKind > 4.5) { float r = dot(vQ, vQ); g = max(0., exp(-r * 5.) - .0067) * .75; }
  else if (vKind > 3.5) { float y = vQ.y * .5 + .5, wide = .52 - .30 * y, x = vQ.x / wide; g = exp(-x * x * 1.6) * smoothstep(0., .10, y) * exp(-y * 4.2) * (1. - y) * 1.5; g *= smoothstep(1., .6, abs(vQ.x)); }
  else { float r = length(vQ), f = max(0., 1. - r); f *= f; g = f * .10 + f * f * f * .5 + smoothstep(.17, .09, r) * 1.6; }
  vec3 c = vC.rgb * g * vC.a; c += dot(c, vec3(.33)) * smoothstep(.7, 2., g * vC.a) * .8;
  frag = vec4(uLinear > .5 ? c : (1. - exp(-c * 1.4 * uExposure)) * uFade, 0.);
}`,ae=t+B+`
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
}`,oe=n+r+`
uniform vec3 uCone; uniform float uBeamOn; out vec3 vP, vN; out float vY; flat out vec3 vEye;
void main(){ float y = position.y, r = mix(uCone.y, uCone.y * 3.1, y * uBeamOn); mat4 m = whereIs(0), q = uUnroom * m; mat3 t = mat3(q);
  vEye = (((uUnroom * vec4(cameraPosition, 1.)).xyz - q[3].xyz) * t) / dot(t[0], t[0]); vY = y;
  vP = vec3(position.x * r, uCone.x - y * uCone.z * uBeamOn, position.z * r); vN = normalize(vec3(position.x, .15, position.z)); gl_Position = projectionMatrix * viewMatrix * m * vec4(vP, 1.); }`,se=t+`
in vec3 vP, vN; in float vY; flat in vec3 vEye; uniform float uBeamOn; uniform vec3 uCone; out vec4 frag;
void main(){ vec3 V = normalize(vEye - vP), N = normalize(vN); float nv = abs(dot(N, V)), side = length(V.xz);
  float g = nv * nv / max(side, .25) * exp(-vY * 2.6) * (1. - smoothstep(.75, 1., vY)) * .42 * uBeamOn;
  float a = atan(vP.z, vP.x) * 9.; vec2 q = vec2(a, vY * 26. + uTime * .55), i = floor(q); float s = hash(i + 3.); q = fract(q) - .5 - (vec2(s, hash(i + 11.)) - .5) * .6;
  g += smoothstep(.16, 0., length(q * vec2(1., .45))) * step(.72, s) * g * 3.;
  vec3 c = mix(uMood, vec3(1.), .45) * g; frag = vec4(uLinear > .5 ? c : (1. - exp(-c * 1.5 * uExposure)) * uFade, 0.); }`,ce=V.replace(`mat4 m = whereIs`,`float loose = aVisB.z; // how far this corner is from ropes and spars
  p += normalize(n) * loose * (.55 * sin(uClock * .42 + p.y * .13 + p.x * .11) + .22 * sin(uClock * .93 + p.x * .37 - p.z * .21) + .05 * sin(uClock * 2.3 + p.y * .9 + p.x * .6));
  mat4 m = whereIs`),le=t+B+`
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
}`,ue=n+`
// How far the bell is drawn in: a quick, soft squeeze and a long letting go.
float beat(float lag){ float x = fract(uClock / 9. - lag); return x < .34 ? smoothstep(0., .34, x) : 1. - smoothstep(.34, 1., x); }
vec3 bell(float a, float v){
  float th = v * 2.02, c = beat(v * .10) * v * v, r = 13. * sin(th) * (1. - .17 * c) * (1. + .018 * cos(a * 12.) * smoothstep(.1, .5, v)), lip = smoothstep(.78, 1., v);
  r += lip * .35 * sin(a * 36. + uClock * .5); float z = -cos(th) * 11.5 - 6. - 1.6 * c + lip * (.75 * cos(a * 12.) + .25 * sin(a * 36. + uClock * .5));
  return vec3(cos(a) * r, sin(a) * r, z);
}
mat4 roomFrom(){ return uUnroom * modelMatrix; }
`,de=ue+`
in vec2 aAt; out vec3 vP, vN; out vec2 vAV; flat out vec3 vEye, vSun, vShine; out float vBeat;
void main(){ float a = aAt.x, v = aAt.y; vP = bell(a, v); vec3 e = bell(a + .01, v) - vP, f = bell(a, v + .005) - vP; vN = normalize(cross(e, f) + vec3(0., 0., -1e-5)); if (v < .01) vN = vec3(0., 0., -1.);
  mat4 r = roomFrom(); mat3 q = mat3(r); vEye = (((uUnroom * vec4(cameraPosition, 1.)).xyz - r[3].xyz) * q) / dot(q[0], q[0]); vSun = normalize(uSunDir * q); vShine = normalize(uShineDir * q);
  vAV = vec2(a, v); vBeat = beat(.05 + v * .3); gl_Position = projectionMatrix * viewMatrix * modelMatrix * vec4(vP, 1.); }`,et=t+B+`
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
}`,tt=ue+`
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
  gl_Position = projectionMatrix * viewMatrix * modelMatrix * vec4(p, 1.); vThin *= 1. - smoothstep(.75, 1., l); vLit *= .6 + .4 * sin(uClock * .5 + s * 20.); }`,nt=t+`
in vec2 vQ; in vec3 vTint; flat in float vKind; in float vThin, vLit; out vec4 frag; uniform sampler2D uCol;
void main(){ float x = abs(vQ.x), l = vQ.y; vec3 c; float alpha;
  float run = pow(.5 + .5 * sin(6.2832 * (l * 3. - uClock * .16)), 6.);
  if (vKind < .5) { vec4 t = texture(uCol, vec2(l * 4., .55 + vQ.x * .28)); float hem = smoothstep(.80, .97, x), spine = exp(-x * x * 60.);
    c = vTint * (dot(uSun, vec3(.33)) * .05 * vLit * (.5 + t.g) + .03 + (hem * .14 + spine * .26 + t.r * .15) * (.4 + run) * uLamps); alpha = (.10 + .16 * t.g + .3 * spine + .2 * hem) * vThin; c *= vThin; }
  else { float d = fract(l * 34.), bead = smoothstep(.22, .05, length(vec2(x * .5, (d - .5) * 1.1))), cord = smoothstep(.42, .20, x); // a cord with beads of light along it
    c = vTint * (cord * (.07 + .03 * dot(uSun, vec3(.33))) + bead * (.25 + 1.5 * run) * uLamps) * vThin; alpha = cord * .5 * vThin; }
  frag = vec4(finishSpace(c) * step(.001, alpha + dot(c, vec3(1.))), alpha);
}`,rt=8,it=new y,at=new _,W=e=>new R(...e),ot=async(e,t)=>{let n=await fetch(e);if(!n.ok)throw Error(`${e}: ${n.status}`);return n[t]()};async function st(e,t,n,r=new ee().detectSupport(e)){let i=await ot(`${t}fleet.json`,`json`),l={},u=!1;for(let e of i)l[e.name]=e.name===`visitor`?d(e):p(e);return{ships:l,ease(e){let t=e>0;if(t!==u){u=t;for(let e of Object.values(l))e.lite(t)}}};function d(i){let c=new s;c.name=i.name;let l={lamps:1},u=[],d=0,f=0,p={...n,uCol:{value:null},uClock:{value:0},uLamps:{value:1},uMood:{value:new R(1,1,1)},uGround:{value:new R},uBlink:{value:0},uThrust:{value:1},uLo:{value:new R},uHi:{value:new R}},m=(e,t,n)=>{let r=[],i=[];for(let a=0;a<=e;a++)for(let o=0;o<=t;o++)if(r.push(...n(o/t,a/e)),o<t&&a<e){let e=a*(t+1)+o;i.push(e,e+1,e+t+2,e,e+t+2,e+t+1)}return{p:r,i}},g={object:c,length:i.length,triangles:27224,state:l,ready:!1,load:async function(){if(d)return g.loading;let n=d=++f;return g.loading=(async()=>{let i=await r.loadAsync(`${t}visitor_a.ktx2`);if(d!==n){i.dispose();return}i.colorSpace=``,i.wrapS=x,i.anisotropy=4,e.initTexture(i),p.uCol.value=i;let a=e=>{let t=Math.sin(e*127.1+311.7)*43758.5453;return t-Math.floor(t)},s=m(40,108,(e,t)=>[e*Math.PI*2,t]),c=s.i.length,l=new S;l.setAttribute(`aAt`,new o(s.p,2)),l.setIndex([...Array.from({length:c/3},(e,t)=>[s.i[t*3],s.i[t*3+2],s.i[t*3+1]]).flat(),...s.i]);let u=[],f=[],h=[],v=(e,t,n,r,i)=>{let a=m(r,i,(e,r)=>[t,r,e*2-1,n]),o=u.length/4;u.push(...a.p),h.push(...a.i.map(e=>e+o));for(let t=0;t<a.p.length/4;t++)f.push(e,0)};for(let e=0;e<7;e++)v(0,e/7*Math.PI*2,a(e),80,6);for(let e=0;e<36;e++)v(1,(e+.5)/36*Math.PI*2,a(e+20),44,1);let y=new S;y.setAttribute(`aAt`,new o(u,4)),y.setAttribute(`aKind`,new o(f,2)),y.setIndex(h);let b=[[0,0,-9,7.5,1,.46,.22,5,0,0,0,0,0,0],[0,0,-9,2.6,1,.72,.42,5,.4,0,0,0,0,0]];for(let e=0;e<26;e++){let t=e*2.4,n=1.6+5.2*a(e+3);b.push([Math.cos(t)*n,Math.sin(t)*n,-13.5+8*a(e+60)+n*.35,.9+1.1*a(e+90),...e%3?[1,.5,.28]:[.4,.85,1],5,a(e+5),0,0,0,0,0])}_(y,tt,nt,`sails`,{side:2}),_(ct(b,0),U,ie,`glass`,{blendDst:201},{WHICH:`0`}),_(l,de,et,`lights`,{side:0}),g.ready=!0})()},free:function(){d=0,g.ready=!1;for(let e of u)c.remove(e),e.geometry.dispose(),e.material.dispose();u=[],p.uCol.value?.dispose(),p.uCol.value=null},update:function(e,t=0,n){n&&Object.assign(l,n),p.uClock.value=e%3600,p.uLamps.value=l.lamps},lite(){}};function _(e,t,n,r,i,o={}){let s=new h(e,new O({glslVersion:a,uniforms:p,vertexShader:t,fragmentShader:n,defines:o,...L,...i}));s.name=`visitor ${r}`,s.renderOrder=I[r],e.boundingSphere=new E(new R(0,0,14),38),u.push(s),c.add(s)}return g}function p(i){let o=new s;o.name=i.name;let l=i.extra??{},d=l.flock??0,p={beam:0,blink:0,thrust:1,lamps:1,mood:[.45,.8,1],ground:[0,0,0]},_=Array.from({length:rt},()=>new y),v=Array.from({length:d||1},()=>new y),b={...n,uLo:{value:W(i.lo)},uHi:{value:W(i.hi)},uCol:{value:null},uNrm:{value:null},uMood:{value:W(p.mood)},uGround:{value:new R},uBlink:{value:0},uThrust:{value:1},uLamps:{value:1},uClock:{value:0},uGlowGain:{value:l.gain??3},uParts:{value:_},uFlock:{value:v},uDome:{value:W(l.dome??[0,0,0])},uCone:{value:new R(...l.beam??[0,0],15)},uBeamOn:{value:0}},x={...l.parts&&{PARTS:rt},...l.turned&&{TURNED:1},...l.double&&{DOUBLE:1},...d&&{FLOCK:d}},A=Math.hypot(...i.hi.map((e,t)=>Math.max(Math.abs(e),Math.abs(i.lo[t])))),T=[],w=0,D=0,k=null,z={object:o,length:i.length,triangles:i.tris*(d||1),state:p,ready:!1,load:async function(){if(w)return z.loading;let n=w=++D;return z.loading=(async()=>{let[a,o,s]=await Promise.all([fetch(`${t}${i.name}.pack`).then(e=>new Response(e.body.pipeThrough(new DecompressionStream(`gzip`))).arrayBuffer()),r.loadAsync(`${t}${i.name}_a.ktx2`),r.loadAsync(`${t}${i.name}_n.ktx2`)]);if(w!==n){o.dispose(),s.dispose();return}for(let t of[o,s])t.colorSpace=``,t.anisotropy=4,t.minFilter=f,e.initTexture(t);b.uCol.value=o,b.uNrm.value=s;let{a:u,index:p}=function(e,t){let n=t.verts,r=new Uint16Array(e,0,n*5),i=new Uint8Array(e,n*10,n*11),a=new Int32Array(e,t.index,t.tris*3),o={aP:new Uint16Array(n*4),aUv:new Uint16Array(n*2),aN:new Int8Array(n*4),aVisA:new Uint8Array(n*4),aVisB:new Uint8Array(n*4)},s=(e,t,r,i,a)=>{for(let o=0,s=0;o<n;o++)s+=e[t*n+o],r[o*i+a]=s,s=r[o*i+a]};for(let e=0;e<3;e++)s(r,e,o.aP,4,e);for(let e=0;e<2;e++)s(r,3+e,o.aUv,2,e),s(i,e,o.aN,4,e);for(let e=0;e<4;e++)s(i,2+e,o.aVisA,4,e);s(i,6,o.aVisB,4,0),s(i,7,o.aVisB,4,1),s(i,9,o.aVisB,4,2),s(i,10,o.aVisB,4,3),s(i,8,o.aP,4,3);let c=new(n>65535?Uint32Array:Uint16Array)(a.length),l=0;for(let e=0;e<a.length;e++)c[e]=l+=a[e];return{a:o,index:c}}(a,i),h={};for(let[e,t]of Object.entries(u))h[e]=new m(t,e===`aUv`?2:4,!0);let _=new m(p,1),v=0,y=e=>{let t=d?new c:new S;d&&(t.instanceCount=d);for(let[e,n]of Object.entries(h))t.setAttribute(e,n);return t.setIndex(_),t.setDrawRange(v,i.sets[e]*3),v+=i.sets[e]*3,t},[x,A,T,E]=i.sets.map((e,t)=>y(t));if(j(x,V,H,`hull`,l.double?{side:2}:{}),i.sets[1]&&j(A,V,re,`glass`,{...L,side:2}),i.sets[2]&&j(T,ce,le,`sails`,{...L,depthWrite:!0,side:2}),i.sets[3]&&j(E,V,ae,`hull`),i.lights.length&&j(ct(i.lights,d),U,ie,`lights`,{...L,blendDst:201},{WHICH:`int(iMore.y + .5)`}),l.beam){let e=new g(1,1,1,48,12,!0);e.translate(0,.5,0),k=j(e,oe,se,`beam`,{...L,blendDst:201,side:1})}z.ready=!0,M(b.uClock.value,0)})()},free:function(){w=0,z.ready=!1;for(let e of T)o.remove(e),e.geometry.dispose(),e.material.dispose();T=[],k=null;for(let e of[`uCol`,`uNrm`])b[e].value?.dispose(),b[e].value=null},update:M,lite(e){for(let t of T)e?t.material.defines.LITE=1:delete t.material.defines.LITE,t.material.needsUpdate=!0}};function j(e,t,n,r,s={},c={}){let l=new h(e,new O({glslVersion:a,uniforms:b,vertexShader:t,fragmentShader:n,...s,defines:{...x,...u&&{LITE:1},...c}}));return l.name=`${i.name} ${r}`,l.renderOrder=I[r],l.frustumCulled=!d,e.boundingSphere=new E(new R,A*1.15),T.push(l),o.add(l),l}function M(e,t=0,n){n&&Object.assign(p,n),b.uClock.value=e%3600;let r=p.mood;if(r.isColor?b.uMood.value.set(r.r,r.g,r.b):b.uMood.value.set(...r),b.uGround.value.set(...p.ground),b.uBlink.value=p.blink,b.uThrust.value=p.thrust,b.uLamps.value=p.lamps,b.uBeamOn.value=p.beam,k&&(k.visible=p.beam>.01),l.parts?.forEach((t,n)=>{let r=t.turn?e*t.turn%(Math.PI*2):t.sway*Math.sin(e*t.rate+n*2.1);_[n+1].makeRotationFromQuaternion(at.setFromAxisAngle(W(t.axis),r)).setPosition(W(t.at)).multiply(it.makeTranslation(-t.at[0],-t.at[1],-t.at[2]))}),d)for(let t=0;t<d;t++)nn(v[t],e,t)}return z}}function ct(e,t){let n=new c;n.setAttribute(`position`,new o([-1,-1,0,1,-1,0,1,1,0,-1,1,0],3)),n.setIndex([0,1,2,0,2,3]);let r=t?Array.from({length:t},(t,n)=>e.map(e=>[...e.slice(0,13),n])).flat():e,a=(e,t,a)=>n.setAttribute(e,new i(new Float32Array(r.flatMap(a)),t));return a(`iAt`,4,e=>e.slice(0,4)),a(`iCol`,4,e=>e.slice(4,8)),a(`iWay`,4,e=>[...e.slice(10,13),e[8]]),a(`iMore`,2,e=>[e[9],e[13]]),n.instanceCount=r.length,n}var lt=new R,ut=new R,dt=new R,G=new R,K=new R,en=new R,tn=(e,t,n)=>{let r=t*.21-n*.13,i=Math.sin(t*.11+n*2.4),a=1+.1*Math.sin(r*2.3+n)+.05*n;return e.set(Math.cos(r)*27*a+Math.sin(r*3+n)*1.4,3.6+5.4*Math.sin(r*3+.4*n)+1.3*i,Math.sin(r)*37*a)};function nn(e,t,n){tn(lt,t-.15,n),tn(ut,t,n),tn(dt,t+.15,n);let r=Math.floor(t/13+n*.37),i=Math.min(1,(t/13+n*.37-r)*6),a=i*i*(3-2*i)*Math.PI*2*(r%2?1:-1);en.subVectors(lt,dt).normalize(),K.set(0,1,0).addScaledVector(lt.add(dt).addScaledVector(ut,-2),6),G.crossVectors(K,en).normalize(),K.crossVectors(en,G),G.multiplyScalar(Math.cos(a)).addScaledVector(K,Math.sin(a)),K.crossVectors(en,G),e.makeBasis(G,K,en).setPosition(ut)}var rn=-18.6,an=-18.4,on=-18.3,sn=-18.2,cn=-18.15,ln=-18.1,q=-18,un=4096,J=F.split(`vec3 finishSpace`)[0],Y=`
vec3 eyeAt(){ return (uUnroom * vec4(cameraPosition, 1.)).xyz; }
vec3 colour(vec3 c){ return c * (c * (c * .305306 + .682171) + .012523); }
float lum(vec3 c){ return dot(c, vec3(.3, .5, .2)); }
// Light that is only added on top. Kept as it is while a mirror is being filled.
vec4 glow(vec3 c){ return vec4(uLinear > .5 ? c * c : (1. - exp(-c * uExposure)) * uFade, 0.); }
`,dn={deep:{sky:1.15,stars:.8,sun:1,tint:[1,.95,.86],ray:.35},rose:{sky:1.02,stars:.7,sun:.9,tint:[1,.84,.7],ray:.3},teal:{sky:.95,stars:.5,sun:.6,tint:[.86,.97,1],ray:.2},storm:{sky:1.1,stars:.45,sun:.35,tint:[.84,.82,1],ray:.15},gold:{sky:1.25,stars:.3,sun:1.5,tint:[1,.83,.55],ray:1},ice:{sky:1.25,stars:.9,sun:1.1,tint:[.9,.97,1],ray:.5}},er=`gl_Position.z = gl_Position.w * .999999;`;function tr(e){let t=e/100;return(t<=66?[255,99.47*Math.log(t)-161.12,t<=19?0:138.52*Math.log(t-10)-305.04]:[329.7*(t-60)**-.1332,288.12*(t-60)**-.0755,255]).map(e=>(Math.min(255,Math.max(0,e))/255)**1.6)}var nr=J+`
uniform float uFlat; uniform mat3 uIn; out vec3 vP, vN, vO, vA, vQ; out vec2 vUv;
void main(){ vec3 p = position * vec3(1., uFlat, 1.); mat3 m = mat3(uUnroom) * mat3(modelMatrix); vec4 w = modelMatrix * vec4(p, 1.);
  vP = (uUnroom * w).xyz; vN = m * (normal / vec3(1., uFlat, 1.)); vO = p; vA = m * vec3(0., 1., 0.); vQ = uIn * (m * p) / length(m[0]); vUv = uv; gl_Position = projectionMatrix * viewMatrix * w; }`,rr=F+Y+`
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
}`,ir={vertexShader:J+`uniform vec4 uRim; uniform float uFlat; out vec3 vP; flat out vec3 vC, vA; flat out float vR; void main(){ mat4 m = uUnroom * modelMatrix; vec4 w = modelMatrix * vec4(position * vec3(1., uFlat, 1.) * uRim.w, 1.); vC = m[3].xyz; vR = length(m[0].xyz); vA = m[1].xyz / vR; vP = (uUnroom * w).xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,fragmentShader:F+Y+`
  in vec3 vP; flat in vec3 vC, vA; flat in float vR; out vec4 frag; uniform vec4 uRim, uLayer; uniform float uFlat; uniform vec3 uL, uAir; // uRim: thickness, strength, dusk, shell; uLayer: colour and height of a second, detached layer
  vec3 squash(vec3 p){ return p + vA * dot(p, vA) * (1. / uFlat - 1.); }
  void main(){ vec3 E = squash((eyeAt() - vC) / vR), d = squash(normalize(vP - eyeAt())), D = normalize(d); vec3 q = E - D * dot(E, D); float b = length(q), h = max(b - 1., 0.); vec3 n = q / b;
    float end = smoothstep(uRim.w, 1. + (uRim.w - 1.) * .6, b), l = dot(n, uL), lit = smoothstep(-.22, .30, l), to = max(dot(D, uL), 0.), glare = 1. + 2.5 * pow(to, 5.) + 9. * pow(to, 60.);
    vec3 c = mix(uAir * mix(vec3(1.), vec3(1.7, .8, .32), uRim.z), uAir, smoothstep(-.10, .25, l)) * exp(-h / uRim.x) * uRim.y;
    c += uLayer.rgb * exp(-pow((h - uLayer.w) / (uRim.x * .30), 2.)) * step(.001, uLayer.w);
    frag = glow(c * uSun * lit * glare * end); }`},ar={vertexShader:J+`uniform vec4 uRingAt; out vec3 vP, vO, vA; void main(){ float r = mix(uRingAt.x, uRingAt.y, uv.x) * mix(1., 1.0002, uv.x); vec3 p = vec3(position.x * r, 0., position.z * r); vO = p; vec4 w = modelMatrix * vec4(p, 1.); vP = (uUnroom * w).xyz; vA = mat3(uUnroom) * mat3(modelMatrix) * vec3(0., 1., 0.); gl_Position = projectionMatrix * viewMatrix * w; }`,fragmentShader:F+Y+`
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
    float a = cover; frag = uLinear > .5 ? vec4(c, a) : vec4(finishSpace(c / max(a, .02)) * min(1., a / .02) * a, a); }`},or={blending:5,blendSrc:201,blendDst:205,depthWrite:!1};function sr(e,t,n){let r=[],i=[],a=[],s=[];for(let o=0;o<=t;o++)for(let c=0;c<=e;c++){let l=c/e,u=o/t,d=(l-.5)*2*Math.PI,f=(.5-u)*Math.PI,p=[Math.cos(f)*Math.cos(d),Math.sin(f),-Math.cos(f)*Math.sin(d)],m=n?n(...p):1;if(r.push(p[0]*m,p[1]*m,p[2]*m),i.push(...p),a.push(l,u),c<e&&o<t){let n=o*(e+1)+c;o>0&&s.push(n,n+e+1,n+1),o<t-1&&s.push(n+1,n+e+1,n+e+2)}}let c=new S;if(c.setAttribute(`position`,new o(r,3)),c.setAttribute(`normal`,new o(i,3)),c.setAttribute(`uv`,new o(a,2)),c.setIndex(s),n){c.computeVertexNormals();let n=c.attributes.normal,r=new R,i=new R;for(let a=0;a<=t;a++){let t=a*(e+1);r.fromBufferAttribute(n,t).add(i.fromBufferAttribute(n,t+e)).normalize(),n.setXYZ(t,...r),n.setXYZ(t+e,...r)}for(let r of[0,t])for(let t=0;t<=e;t++)n.setXYZ(r*(e+1)+t,0,r?-1:1,0)}return c}var cr={earth:{colour:`earth`,more:`n_earth.ktx2`,cloud:`clouds.webp`,kind:`EARTH`,how:[.05,.5,0,1],air:[.24,.47,.95],rim:[.0105,1.05,.9,1.075],spin:.01,at:.6},moon:{map:`moon.webp`,more:`n_moon.ktx2`,kind:`GREY SLOPES`,ramp:[[0,0,0,0],[1,243,237,228]],how:[0,.35,.9,.98],spin:.004,at:0},mars:{map:`mars.webp`,more:`n_mars.ktx2`,kind:`GREY SLOPES`,ramp:[[0,56,42,38],[.22,98,66,51],[.44,160,100,66],[.66,198,134,89],[.89,230,180,132],[.93,226,214,204],[1,250,247,242]],how:[.045,.3,.8,1],air:[.85,.6,.42],rim:[.007,.42,-.6,1.05],spin:.01,at:.9},phobos:{map:`phobos.webp`,more:`n_phobos.ktx2`,kind:`GREY SLOPES`,ramp:[[0,0,0,0],[1,202,188,176]],how:[0,.3,1,1],spin:.02,at:.9,shape:function(e,t,n){let r=1/Math.hypot(e/1.17,t/.8,n/.97);for(let[i,a,o,s]of[[-54,-4,.4,.115],[-108,48,.36,.06],[120,-30,.42,.05],[40,30,.3,.035],[170,25,.34,.045],[75,-55,.28,.04],[-10,-48,.3,.035],[-150,-20,.25,.03]]){let c=i*Math.PI/180,l=a*Math.PI/180,u=Math.acos(Math.min(1,e*Math.cos(l)*Math.cos(c)+t*Math.sin(l)-n*Math.cos(l)*Math.sin(c)))/o;r+=u<1?s*(1.25*u*u-1):s*.25*Math.exp(-(u-1)*5)}return r+.022*Math.sin(e*4.1+1)*Math.sin(t*3.7+2)*Math.sin(n*4.7)+.01*Math.sin(e*9+n*5)*Math.sin(t*8-e*3)},texels:2048},jupiter:{colour:`jupiter`,kind:`GAS`,how:[.018,.55,0,.98],air:[.8,.72,.66],rim:[.0035,.3,0,1.03],flat:.935,spin:.022,at:.66},io:{colour:`io`,how:[0,.22,0,.86],spin:.014,at:2.4},europa:{map:`europa.webp`,kind:`GREY`,ramp:[[0,84,56,42],[.25,146,112,86],[.5,194,174,152],[.75,224,216,202],[1,248,247,243]],how:[0,.3,0,.8],spin:.01,at:1},ganymede:{colour:`ganymede`,how:[0,.32,0,.95],spin:.008,at:2},saturn:{colour:`saturn`,kind:`GAS RINGED`,how:[.03,.6,0,1],air:[.95,.84,.6],rim:[.004,.3,0,1.03],flat:.905,ring:[`ring_saturn.webp`,1.1,2.34,1],spin:.02,at:0},enceladus:{map:`enceladus.webp`,kind:`GREY`,ramp:[[0,92,132,156],[.35,180,202,216],[.6,226,232,236],[1,255,254,252]],how:[0,.45,0,.74],spin:.01,at:1.5,plumes:!0},titan:{kind:`HAZE`,a:[.6,.27,.06],b:[.7,.36,.1],how:[.2,.7,0,.92],air:[.92,.52,.17],rim:[.022,.75,.3,1.16],layer:[.22,.24,.52,.062],spin:.003,at:0},uranus:{colour:`uranus`,kind:`GAS RINGED`,how:[.05,.5,0,.8],air:[.62,.92,.98],rim:[.005,.35,0,1.03],flat:.977,ring:[`ring_uranus.webp`,1.55,2.06,.1],spin:.012,at:0},neptune:{colour:`neptune`,kind:`GAS`,how:[.07,.55,0,.92],air:[.3,.56,1],rim:[.006,.55,0,1.04],flat:.983,spin:.014,at:-.5},triton:{map:`triton.webp`,kind:`GREY`,ramp:[[0,96,84,84],[.3,150,142,140],[.6,206,190,180],[1,252,240,230]],how:[.006,.3,0,.72],air:[.6,.7,.9],rim:[.004,.12,0,1.03],spin:.006,at:0},pluto:{map:`pluto.webp`,kind:`GREY`,ramp:[[0,46,28,22],[.2,92,58,42],[.45,158,122,94],[.7,208,182,152],[1,248,236,218]],how:[.012,.3,0,.74],air:[.42,.6,1],rim:[.014,.34,0,1.09],spin:.004,at:.1},charon:{map:`charon.webp`,kind:`GREY`,ramp:[[0,40,38,38],[.5,128,122,118],[1,214,206,198]],pole:[.95,.62,.5,.74],how:[0,.35,0,.95],spin:.004,at:0},venus:{colour:`venus`,kind:`GAS`,how:[.14,.42,0,.8],air:[1,.88,.62],rim:[.008,.8,0,1.05],spin:-.008,at:0},exo:{colour:`exo`,kind:`GAS RINGED`,how:[.05,.5,0,1.05],air:[.62,.46,.95],rim:[.007,.55,0,1.05],flat:.95,ring:[`ring_exo.webp`,1.45,2.25,.8],spin:.02,at:-.9}};function lr(e){let t=new Uint8Array(256);for(let n=0;n<64;n++){let r=n/63,i=1;for(;i<e.length-1&&e[i][0]<r;)i++;let a=e[i-1],o=e[i],s=Math.min(1,Math.max(0,(r-a[0])/(o[0]-a[0])));for(let e=1;e<4;e++)t[n*4+e-1]=255*((a[e]+(o[e]-a[e])*s)/255)**1.1;t[n*4+3]=255}let n=new C(t,64,1);return n.minFilter=n.magFilter=d,n.needsUpdate=!0,n}function ur(e,t,n,r,i,a,o={}){let s=null,c={},l=[...n.children];for(let e of l)e.visible=!1;let u={object:n,radius:1,ready:!1,...o,load(){return s??=Promise.all(Object.entries(i).map(async([t,[n,r]])=>(c[t]=await e[r](n),[t,c[t]]))).then(e=>{if(s){for(let[t,n]of e)r[t].value=n;for(let e of l)e.visible=!0;u.ready=!0}else for(let[,t]of e)t.dispose()}).catch(e=>{throw s=null,e})},free(){for(let e in c)c[e].dispose(),delete c[e],r[e].value=null;for(let e of l)e.visible=!1;s=null,u.ready=!1},update(e){!s&&n.visible&&u.load().catch(()=>{}),a(e)}};return n.name=t,n.userData.body=u,u}async function dr(e,t,n){let r=new ee().detectSupport(e),i=Math.min(8,e.capabilities.getMaxAnisotropy()),o=async(e,n)=>{let r=await fetch(t+e);if(!r.ok)throw Error(`${e}: ${r.status}`);return r[n]()},c={premultiplyAlpha:`none`,colorSpaceConversion:`none`},l=(t,n=!0)=>(n&&(t.wrapS=x),t.minFilter=f,t.magFilter=d,t.anisotropy=i,t.needsUpdate=!0,e.initTexture(t),t),g=async(e,t,n)=>{let r=new te(await createImageBitmap(await o(e,`blob`),c));return r.flipY=!1,r.format=t,r.unpackAlignment=1,r.generateMipmaps=!0,l(r,n)},_={bytes:e=>o(e,`arrayBuffer`),ktx:async e=>l(await r.loadAsync(t+e)),grey:e=>g(e,T),rgb:e=>g(e,ne),ring:e=>g(e,ne,!1),async cube(t,n){let r=await o(t,`blob`),i=await createImageBitmap(r,c),a=i.width/3-16,s=new D(await Promise.all([0,1,2,3,4,5].map(e=>createImageBitmap(i,e%3*(a+16)+8,Math.floor(e/3)*(a+16)+8,a,a,c))));return i.close(),s.flipY=!1,s.unpackAlignment=1,n&&(s.format=T),s.generateMipmaps=!0,s.minFilter=f,s.needsUpdate=!0,e.initTexture(s),s}},y={...n,uGrain:{value:M(128)}};y.uGrain.value.anisotropy=4;let{group:b,uniforms:w,ease:E}=function(e,t){let n=()=>({value:null}),r=new D;r.images=Array.from({length:6},()=>new C(new Uint8Array([0,0,0,255]),1,1)),r.needsUpdate=!0;let i={...t,uSkyA:n(),uSkyB:n(),uBolt:n(),uTurn:{value:1},uGain:{value:new j(0,0)},uFlash:{value:new u(0,.3,-1,0)},uStars:{value:0},uPixel:{value:1e3},uSunLit:{value:new u(1,.95,.86,1)},uRay:{value:.3}};i.uSkyA.value=i.uSkyB.value=i.uBolt.value=r;let o=new s;o.name=`sky`;let c=new v(200,200,200),l=N(new h(c,new O({glslVersion:a,side:1,depthWrite:!1,uniforms:i,vertexShader:J+`out vec3 vD; void main(){ vD = position; gl_Position = projectionMatrix * vec4(mat3(viewMatrix) * (position * mat3(uUnroom)), 1.); ${er} }`,fragmentShader:F+Y+`
    in vec3 vD; out vec4 frag; uniform samplerCube uSkyA, uSkyB, uBolt; uniform float uTurn; uniform vec2 uGain; uniform vec4 uFlash;
    void main(){ // the pictures hold square roots of light
      vec3 b = texture(uSkyB, vD).rgb, c = b * b * uGain.y * uTurn; if (uTurn < 1.) { vec3 a = texture(uSkyA, vD).rgb; c += a * a * uGain.x * (1. - uTurn); }
      if (uFlash.w > 0.) { float f = texture(uBolt, vD).r; c += vec3(.62, .60, 1.) * f * f * uFlash.w * 1.6 * exp((dot(normalize(vD), uFlash.xyz) - 1.) * 9.); }
      frag = vec4(finishSpace(c), 1.); }`})),`backdrop`,an),d=N(new k(new S,P({uniforms:i,vertexShader:J+`
    in vec4 star; out vec3 vC; uniform float uStars, uPixel; in vec3 tint;
    void main(){ vec3 d = position; gl_Position = projectionMatrix * vec4(mat3(viewMatrix) * (d * mat3(uUnroom)) * 100., 1.); ${er}
      // Never smaller than a soft disc of a few pixels, or it would sparkle as the head moves; what makes a star bright is light first, then size.
      float light = star.x, wide = 2.5 + 6.4 * pow(light, .38); gl_PointSize = max(wide, wide * uPixel / 1100.); vC = tint * min(1.35, .10 + 1.9 * pow(light, .42)) * uStars; }`,fragmentShader:F+Y+`in vec3 vC; out vec4 frag; void main(){ vec2 p = gl_PointCoord * 2. - 1.; float r = dot(p, p); if (r > 1.) discard; float f = exp(-r * 5.) * (1. - r); frag = glow(vC * f * 1.8 + f * f * f * lum(vC) * .8); }`})),`stars`,on);d.material.uniforms=i;let f=new u;d.onBeforeRender=(e,t,n)=>{let r=e.getRenderTarget()??e.getCurrentViewport(f);i.uPixel.value=(r.height??r.w)*n.projectionMatrix.elements[5]/2};let g=N(new h(new p(2,2),P({uniforms:i,side:2,vertexShader:J+`
    out vec2 vQ; void main(){ vQ = position.xy * .62; vec3 x = normalize(cross(vec3(0., 1., 0.), uSunDir)), y = cross(uSunDir, x), d = uSunDir + x * vQ.x + y * vQ.y;
      gl_Position = projectionMatrix * vec4(mat3(viewMatrix) * (d * mat3(uUnroom)) * 100., 1.); ${er} }`,fragmentShader:F+Y+`
    in vec2 vQ; out vec4 frag; uniform vec4 uSunLit; uniform float uRay; uniform sampler2D uGrain;
    void main(){ float r = length(vQ), a = atan(vQ.y, vQ.x) / 6.2831853, edge = 1. - smoothstep(.15, .62, r);
      // Streamers: long soft petals with finer threads in them, drifting very slowly.
      float n = texture(uGrain, vec2(a, r * .35 - uTime * .0006)).r * .6 + texture(uGrain, vec2(a * 3., r * .8 - uTime * .0011)).g * .4, s = smoothstep(.38, .72, n);
      float disc = 1. - smoothstep(.0145, .0165, r), q = r / .016; // a little larger than the sun from the earth
      vec3 warm = uSunLit.rgb * uSunLit.rgb; vec3 c = mix(vec3(1.), uSunLit.rgb, .5) * disc * 9. * min(uSunLit.w, 1.);
      c += (uSunLit.rgb * 3.4 / (1. + q * q * .45) + warm * .55 / (1. + q * q * .030) + warm * .055 / (1. + q * .25)) * uSunLit.w * edge;
      c += warm * s * uRay * .55 * uSunLit.w * exp(-r * 7.5) * smoothstep(.012, .05, r) * edge;
      frag = glow(c); }`})),`sun`,q);o.add(l,d,g),e.bytes(`stars.bin`).then(e=>{let t=new Int16Array(e),n=t.length/4,r=new Float32Array(n*3),i=new Float32Array(n),a=new Float32Array(n*3);for(let e=0;e<n;e++){for(let n=0;n<3;n++)r[e*3+n]=t[e*4+n]/32767;i[e]=2.512**-((t[e*4+3]&255)/25.5-2+.5);let n=tr(2500+(t[e*4+3]>>8)/127*27500);for(let t=0;t<3;t++)a[e*3+t]=n[t]}let o=d.geometry;o.setAttribute(`position`,new m(r,3)),o.setAttribute(`star`,new m(i,1)),o.setAttribute(`tint`,new m(a,3))});let _=null,y=null,b=Promise.resolve();return l.onBeforeRender=()=>{if(y===null)return;let e=Math.min(1,(performance.now()-y)/2500);i.uTurn.value=e*e*(3-2*e),e===1&&(y=null,i.uSkyA.value!==r&&i.uSkyA.value.dispose(),i.uSkyA.value=r)},o.mood=t=>{let n={...dn[t.look??_??`deep`],...t};if(i.uStars.value=n.stars,i.uSunLit.value.set(...n.tint,n.sun),i.uRay.value=n.ray,i.uFlash.value.w=n.flash??0,n.flashAt){let{x:e,y:t,z:r}=n.flashAt,a=1/Math.hypot(e,t,r);i.uFlash.value.set(e*a,t*a,r*a,n.flash??0)}if((t.look??_)===_&&_)return i.uGain.value.y=n.sky,b;let a=_=t.look??`deep`;return b=Promise.all([e.cube(`${_}.webp`),_===`storm`&&i.uBolt.value===r&&e.cube(`flash.webp`,!0)]).then(([e,o])=>{o&&(i.uBolt.value=o),_===a?(i.uSkyA.value!==r&&i.uSkyA.value.dispose(),i.uSkyA.value=i.uSkyB.value,i.uGain.value.x=i.uGain.value.y,i.uSkyB.value=e,i.uGain.value.y=n.sky,i.uTurn.value=0,y=t.cut?-1e9:performance.now()):e.dispose()})},{group:o,uniforms:i,ease:e=>d.geometry.setDrawRange(0,e>0?12e3:1/0)}}(_,y),z=sr(144,72),I=sr(72,36),L={},B=new A,V=(e,t)=>{let r=e.userData.sun??n.uSunDir.value;if(t.uL.value.copy(r).normalize(),t.uIn){e.updateMatrixWorld(),t.uIn.value.setFromMatrix4(e.matrixWorld).premultiply(B.setFromMatrix4(n.uUnroom.value));let r=Math.hypot(...t.uIn.value.elements.slice(0,3));t.uIn.value.multiplyScalar(1/r).transpose()}},H=(e,t,n,r)=>N(new h(e,t),n,r),re=e=>new O({glslVersion:a,...e}),U={all:y,heaven:w,read:_,mesh:H,program:re,light:V,round:z,plain:I};for(let[e,t]of Object.entries(cr)){let n=(t.kind??``).split(` `).filter(Boolean),r=(e=[0,0,0])=>({value:new R(...e)}),i={...y,uMap:{value:null},uMore:{value:null},uHue:{value:null},uRamp:{value:t.ramp&&lr(t.ramp)},uPole:{value:new u(...t.pole??[1,1,1,2])},uCloud:{value:null},uRing:{value:null},uL:r([0,1,0]),uTintA:r(t.a),uTintB:r(t.b),uAir:r(t.air),uHow:{value:new u(...t.how)},uFlat:{value:t.flat??1},uTexels:{value:t.texels??([`earth`,`moon`,`mars`,`jupiter`,`saturn`,`exo`].includes(e)?un:2048)},uDrift:{value:0},uNight:{value:1},uIn:{value:new A},uRingAt:{value:new u(...t.ring?.slice(1)??[2,3,0],0)},uRim:{value:new u(...t.rim??[0,0,0,1])},uLayer:{value:new u(...t.layer??[0,0,0,0])}},a=new s,o=H(t.shape?sr(144,72,t.shape):z,re({uniforms:i,defines:Object.fromEntries(n.map(e=>[e,1])),vertexShader:nr,fragmentShader:rr}),e,rn);a.add(o);let c={};t.map&&(c.uMap=[t.map,`grey`]),t.colour&&(c.uMap=[`y_${t.colour}.webp`,`grey`],c.uHue=[`c_${t.colour}.webp`,`rgb`]),t.more&&(c.uMore=[t.more,`ktx`]),t.cloud&&(c.uCloud=[t.cloud,`grey`]),t.rim&&a.add(H(I,P({uniforms:i,side:1,...ir}),`${e} air`,cn)),t.ring&&(c.uRing=[t.ring[0],`ring`],a.add(H(ei(),re({uniforms:i,side:2,...or,...ar}),`${e} rings`,ln))),t.plumes&&a.add(ti(U,i)),L[e]=ur(_,e,a,i,c,e=>{o.rotation.y=t.at+e*t.spin,i.uDrift.value=e*12e-5%1,V(a,i)},{reach:t.ring?t.ring[2]:t.rim?t.rim[3]:1,uniforms:i})}return Object.assign(L,{comet:ni(U),hole:ri(U),galaxy:ii(U),shell:ai(U)}),{sky:b,bodies:L,ease:E,ktx:r}}var X;function ei(){if(X)return X;let e=[],t=[],n=[];for(let r=0;r<=192;r++){let i=r/192*2*Math.PI;for(let n of[0,1])e.push(Math.cos(i),0,Math.sin(i)),t.push(n,r/192);if(r<192){let e=r*2;n.push(e,e+1,e+2,e+2,e+1,e+3)}}return(X=new S).setAttribute(`position`,new o(e,3)),X.setAttribute(`uv`,new o(t,2)),X.setIndex(n),X}function ti({all:e,mesh:t},n){let r=new p(2,1);return r.translate(0,.5,0),t(r,P({uniforms:n,side:2,vertexShader:J+Y+`out vec2 vQ; out vec3 vP; void main(){ vQ = position.xy; mat4 m = uUnroom * modelMatrix; vec3 c = m[3].xyz, down = -m[1].xyz, x = cross(normalize(eyeAt() - c), down); vP = c + down * (.93 + position.y * .75) + x * position.x * .62; gl_Position = projectionMatrix * viewMatrix * inverse(uUnroom) * vec4(vP, 1.); }`,fragmentShader:F+Y+`
    in vec2 vQ; in vec3 vP; out vec4 frag; uniform sampler2D uGrain; uniform vec3 uL;
    void main(){ float y = max(vQ.y, 0.), c = 0.; for (int i = 0; i < 5; i++) { float n = float(i), lean = (n - 2.) * .20 + .05 * sin(n * 7.), x = vQ.x - (n - 2.) * .055 - lean * y, w = .020 + .17 * y; c += exp(-x * x / (w * w)) * (.6 + .4 * sin(n * 5. + 1.)) * .05 / (.07 + y); }
      c *= .7 + .6 * texture(uGrain, vec2(vQ.x / (.12 + y) * .22, y * .35 - uTime * .010)).r; float to = max(dot(normalize(vP - eyeAt()), uL), 0.);
      frag = glow(vec3(.72, .86, 1.) * c * exp(-y * 2.4) * smoothstep(1., .55, y) * (.5 + 6. * to * to * to)); }`}),`plumes`,q)}function ni({all:e,read:t,mesh:n,program:r,light:i}){let a={...e,uL:{value:new R(0,1,0)},uBend:{value:new R(.3,-.4,1)}},o=new s,c=n(sr(96,48,(e,t,n)=>{let r=(t,n)=>{let r=e*t,i=r*r-t*t+n*n;return i>0?r+Math.sqrt(i):0},i=((e,t)=>Math.max(e,t)+.035*Math.exp(-Math.abs(e-t)*14))(r(.45,.72),r(-.52,.6)),a=0;for(let r=0,i=3;r<5;r++,i*=1.9)a+=Math.sin(e*i+r*3)*Math.sin(t*i*1.1+r)*Math.sin(n*i*.9+r*5)/i;return i+a*.55}),r({uniforms:a,vertexShader:J+`out vec3 vP, vN, vO; void main(){ vO = position; vec4 w = modelMatrix * vec4(position, 1.); vP = (uUnroom * w).xyz; vN = mat3(uUnroom) * mat3(modelMatrix) * normal; gl_Position = projectionMatrix * viewMatrix * w; }`,fragmentShader:F+Y+`in vec3 vP, vN, vO; out vec4 frag; uniform vec3 uL; uniform sampler2D uGrain; void main(){ vec3 N = normalize(vN); float a = texture(uGrain, vO.xy * 1.3 + vO.z * .4).r, b = texture(uGrain, vO.yz * 4.1 + vO.x).g; N = normalize(N + (texture(uGrain, vO.xz * 3.3 + vO.y).rgb - .5) * .55); float l = max(dot(N, uL), 0.); frag = vec4(finishSpace(vec3(.105, .092, .080) * (.5 + .6 * a + .4 * b) * (l * uSun * 1.3 + .05)), 1.); }`}),`nucleus`,rn);c.scale.setScalar(.055),o.add(c);let l=new p(2,2);o.add(n(l,P({uniforms:a,vertexShader:J+Y+`out vec2 vQ; flat out vec2 vS; uniform vec3 uL; void main(){ vQ = position.xy * 2.2; mat4 m = uUnroom * modelMatrix; vec3 c = m[3].xyz, v = normalize(eyeAt() - c), x = normalize(cross(vec3(0., 1., 0.), v)), y = cross(v, x); float s = length(m[0].xyz); vS = vec2(dot(uL, x), dot(uL, y)); gl_Position = projectionMatrix * viewMatrix * inverse(uUnroom) * vec4(c + (x * vQ.x + y * vQ.y) * s + v * s * .06, 1.); }`,fragmentShader:F+Y+`
    in vec2 vQ; flat in vec2 vS; out vec4 frag; uniform sampler2D uGrain;
    void main(){ vec2 q = vQ; float s = dot(q, vS); q -= vS * max(s, 0.) * -.45; float r = length(q), a = atan(q.y, q.x) / 6.2831853; // pressed flat on the sunny side
      float jet = texture(uGrain, vec2(a * 2. + r * .10, r * .22 - uTime * .004)).r * .6 + texture(uGrain, vec2(a * 5. - r * .15, r * .30 - uTime * .006)).g * .4; jet = .35 + .45 * smoothstep(.25, .80, jet);
      vec3 c = vec3(.40, .72, .56) * .20 * exp(-r * 2.4) * (.6 + .8 * jet) + vec3(1., .93, .80) * (.050 / (r + .045) - .022) * (.55 + .9 * jet) * step(r, 2.2) + vec3(1., .97, .9) * exp(-r * r * 240.) * .55;
      frag = glow(max(c, 0.) * smoothstep(2.2, 1.1, length(vQ)) * uSun); }`}),`coma`,q));let u=new p(1,1,48,8);u.translate(.5,0,0);let d=e=>n(u,P({side:2,defines:e?{DUST:1}:{},uniforms:a,vertexShader:J+Y+`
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
      vQ = vec2(x, y); gl_Position = projectionMatrix * viewMatrix * inverse(uUnroom) * vec4(P + side * y * w * s, 1.); }`,fragmentShader:F+Y+`
    in vec2 vQ; out vec4 frag; uniform sampler2D uGrain;
    void main(){ float x = vQ.x, y = vQ.y, e = max(1. - y * y, 0.);
    #ifdef DUST // broad, creamy, with faint stripes that fan out behind the head
      float n = texture(uGrain, vec2(x * .16 - uTime * .0010, y * .34 + x * .25)).r * .6 + texture(uGrain, vec2(x * .34 - uTime * .0016, y * 1.1 - x * .5)).g * .4, f = pow(e, 1.6) * (.55 + .9 * smoothstep(.25, .75, n)) * (1. + .5 * y);
      vec3 c = mix(vec3(1., .88, .66), vec3(.95, .66, .44), x) * f * smoothstep(.0, 1.6, x * 18. - y * y * 1.7) * pow(1. - x, 1.7) * (.20 + .42 * exp(-x * 7.));
    #else // narrow, blue, made of straight threads with knots running down them
      float n = texture(uGrain, vec2(x * .16 - uTime * .0035, y * .85)).b * .5 + texture(uGrain, vec2(x * .36 - uTime * .0050, y * 2.6)).g * .5, f = pow(e, 1.6) * (.25 + 1.4 * pow(smoothstep(.25, .85, n), 1.5));
      vec3 c = mix(vec3(.45, .74, 1.), vec3(.24, .42, 1.), x) * f * smoothstep(0., 1.4, x * 26. - y * y * 1.2) * pow(1. - x, 1.4) * (.24 + .50 * exp(-x * 9.));
    #endif
      frag = glow(c * uSun); }`}),e?`dust tail`:`ion tail`,q);return o.add(d(!0),d(!1)),ur(t,`comet`,o,a,{},e=>{c.rotation.set(.4,e*.05,.9),i(o,a);let t=o.userData.bend;t&&a.uBend.value.copy(t)},{reach:22})}function ri({all:e,heaven:t,read:n,mesh:r,program:i}){let a=3.2*Math.PI,o=new Float32Array(262144);for(let e=0;e<256;e++){let t=e/255*2-1,n=t<0?Math.max(.02,2.598*(1-t*t)):2.598+15.588000000000001*t*t,r=0,i=1/n,s=-1,c=a/255/16;for(let t=0;t<256;t++){let n=(t*256+e)*4;o[n]=Math.max(-1.5,Math.min(1.5,r));for(let e=0;e<16;e++){if(r>=1.5||r<=-1.5)continue;let n=e=>-e+1.5*e*e,o=r<0?0:n(r),l=r+i*c/2,u=i+o*c/2,d=r+u*c;i+=(l<0?0:n(l))*c,d<0&&s<0&&t>2&&(s=(t+(e+r/(r-d))/16)/255*a-Math.PI),r=d}}for(let t=0;t<256;t++)o[(t*256+e)*4+1]=s<0?9:s}let c=new C(Uint16Array.from(o,w.toHalfFloat),256,256,ne,z);c.minFilter=c.magFilter=d,c.needsUpdate=!0;let l={...t,uPaths:{value:c},uIn:{value:new A},uL:{value:new R}},u=new s;return u.add(r(new p(2,2),i({uniforms:l,depthWrite:!1,vertexShader:J+Y+`out vec3 vP; flat out vec3 vC; flat out mat3 vM; flat out float vScale; void main(){ mat4 m = uUnroom * modelMatrix; vec3 c = m[3].xyz, v = normalize(eyeAt() - c), x = normalize(cross(vec3(0., 1., 0.), v)), y = cross(v, x); vC = c; float s = vScale = length(m[0].xyz); vM = mat3(m) / s; float near = 7. * s / length(eyeAt() - c); vP = c + (x * position.x + y * position.y) * s * 7.1 / sqrt(max(.08, 1. - near * near)); /* seen from close by, a flat card has to reach further */ gl_Position = projectionMatrix * viewMatrix * inverse(uUnroom) * vec4(vP, 1.); }`,fragmentShader:F+Y+`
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
      frag = vec4(finishSpace(c), 1.); }`}),`black hole`,sn)),ur(n,`hole`,u,l,{},()=>{},{reach:7})}function ii({all:e,read:t,mesh:n,plain:r}){let i={...e,uMap:{value:null},uL:{value:new R}},a=new s;return a.add(n(r,P({uniforms:i,side:1,depthTest:!0,vertexShader:J+`out vec3 vO; out vec3 vE; void main(){ vO = position * vec3(1.05, .36, 1.05); mat4 m = modelMatrix; mat3 r = mat3(m); float s = dot(r[0], r[0]); vE = ((cameraPosition - m[3].xyz) * r) / s; gl_Position = projectionMatrix * viewMatrix * m * vec4(vO, 1.); }`,fragmentShader:F+Y+`
    in vec3 vO, vE; out vec4 frag; uniform sampler2D uMap;
    void main(){ vec3 d = normalize(vO - vE), c = vec3(0.); float left = 1., up = d.y < 0. ? 1. : -1., s = 1. / max(abs(d.y), .10);
      for (int i = 0; i < 5; i++) { float h = up * (2. - float(i)) * .008; vec3 p = vE + d * ((h - vE.y) / (abs(d.y) < .02 ? .02 * -up : d.y)); float r = length(p.xz); if (r > 1.) continue;
        vec4 t = texture(uMap, p.xz * .5 + .5, -.4); float w = i == 2 ? .34 : i == 1 || i == 3 ? .20 : .13; c += t.rgb * t.rgb * w * min(s, 3.) * left; left *= 1. - (1. - t.a) * (i == 2 ? .75 : .35); }
      // The old yellow heart, thicker than the disc, half hidden behind its dust.
      vec3 k = vec3(1., 1. / .62, 1.), o = vE * k, e = normalize(d * k); float b = length(o - e * dot(o, e)); c += vec3(1., .74, .44) * (.012 / (b * b * 14. + .035) * exp(-b * 6.) + .07 * exp(-b * 7.)) * (.45 + .55 * left);
      frag = glow(c * 1.15); }`}),`galaxy`,q)),ur(t,`galaxy`,a,i,{uMap:[`galaxy.webp`,`ring`]},()=>{})}function ai({all:e,read:t,mesh:n,plain:r}){let i={...e,uMap:{value:null},uL:{value:new R}},a=new s;return a.add(n(r,P({uniforms:i,side:1,vertexShader:J+`out vec3 vO, vE; void main(){ vO = position * 1.03; mat3 r = mat3(modelMatrix); float s = dot(r[0], r[0]); vE = ((cameraPosition - modelMatrix[3].xyz) * r) / s; gl_Position = projectionMatrix * viewMatrix * modelMatrix * vec4(vO, 1.); }`,fragmentShader:F+Y+`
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
      frag = glow(c * 1.1); }`}),`shell`,q)),ur(t,`shell`,a,i,{uMap:[`shell.webp`,`grey`]},()=>{})}var Z=1920,oi=1500,si=[{body:`earth`,name:`Earth`,at:48,side:[-1,.32],size:.6,pace:62,tilt:[.3,0,.38],glow:[.34,.52,.86]},{body:`moon`,name:`The Moon`,at:118,side:[-.55,.85],size:.17,pace:40,tilt:[.1,0,.1],glow:[.5,.5,.48]},{body:`phobos`,name:`Phobos`,at:212,side:[-.35,.94],size:.2,pace:26,tilt:[.3,.5,.2],glow:[.3,.27,.24]},{body:`mars`,name:`Mars`,at:262,side:[-1,.24],size:.52,pace:58,tilt:[.2,0,.42],glow:[.86,.44,.24]},{body:`io`,name:`Io`,at:548,side:[-.5,.86],size:.085,pace:36,tilt:[0,0,.1],glow:[.8,.7,.3]},{body:`jupiter`,name:`Jupiter`,at:585,side:[-1,.34],size:.7,pace:74,tilt:[.16,0,.12],glow:[.86,.66,.46]},{body:`europa`,name:`Europa`,at:650,side:[-.25,.97],size:.075,pace:34,tilt:[0,0,.1],glow:[.8,.8,.8]},{body:`comet`,name:`A comet`,at:765,side:[-.9,.5],size:.075,pace:60,tilt:[0,0,0],glow:[.4,.7,.8]},{body:`titan`,name:`Titan`,at:868,side:[.85,.5],size:.13,pace:40,tilt:[0,0,.2],glow:[.8,.5,.2]},{body:`saturn`,name:`Saturn and its rings`,at:935,side:[-1,.18],size:.56,pace:72,up:[.1,.8,.58],near:!0,glow:[.86,.72,.46]},{body:`enceladus`,name:`Enceladus`,at:1010,side:[.3,.95],size:.1,pace:36,tilt:[.5,0,.3],glow:[.7,.8,.86]},{body:`uranus`,name:`Uranus`,at:1130,side:[1,.42],size:.4,pace:50,tilt:[.5,0,1.45],sun:[.35,.45,.75],glow:[.4,.7,.76]},{body:`triton`,name:`Triton`,at:1205,side:[.35,.94],size:.09,pace:34,tilt:[0,0,.3],glow:[.6,.56,.54]},{body:`neptune`,name:`Neptune`,at:1245,side:[-1,.36],size:.55,pace:56,tilt:[.2,0,.5],glow:[.2,.36,.9]},{body:`pluto`,name:`Pluto`,at:1375,side:[-.92,.42],size:.3,pace:48,tilt:[.1,.4,.3],glow:[.6,.5,.4]},{body:`charon`,name:`Charon`,at:1405,side:[.5,.86],size:.12,pace:36,tilt:[0,0,.2],glow:[.4,.4,.4]},{body:`hole`,name:`A black hole`,at:1525,side:[-.8,.6],size:.115,pace:78,up:[.45,.86,-.13],glow:[1.1,.62,.26]},{body:`galaxy`,name:`A distant galaxy`,at:1640,side:[-.72,.7],size:.42,pace:66,tilt:[.9,0,.5],glow:[0,0,0]},{body:`exo`,name:`A world with no name`,at:1755,side:[1,.4],size:.52,pace:60,tilt:[.34,0,-.44],sun:[.05,.5,.75],glow:[.56,.36,.86]},{body:`venus`,name:`Venus`,at:1865,side:[-.95,.3],size:.36,pace:40,tilt:[0,0,.05],glow:[.9,.8,.6]}],ci=[{name:`The asteroid belt`,from:352,till:500,size:[1.2,15],near:62,wide:300,speed:8,tint:[1,.84,.7]},{name:`Ice from the rings`,from:905,till:965,size:[.25,3.4],near:46,wide:170,speed:13,tint:[2.6,2.75,2.9]}],li=[{ship:`iss`,name:`The space station`,at:22,pass:[96,66],pace:15,turn:[.3,1.2,.2]},{ship:`hubble`,name:`The Hubble telescope`,at:98,pass:[38,24],pace:13,turn:[.5,.7,.4],roll:.02},{ship:`saucer`,name:`A flying saucer`,at:140,hover:[-12,12.5,-21],stay:26},{ship:`courier`,name:`A courier`,at:196,pass:[17,24],pace:1.7,back:!0},{ship:`liner`,name:`A star liner`,at:318,pass:[168,62],pace:26,back:!0,lean:.1},{ship:`hauler`,name:`An ore hauler`,at:428,pass:[-125,42],pace:22,lean:-.14},{ship:`scout`,name:`Three little scouts`,at:500,loop:52},{ship:`juno`,name:`The Juno probe`,at:612,pass:[44,30],pace:16,turn:[.6,.5,.2],roll:.1},{ship:`sailer`,name:`A star sailer`,at:700,pass:[58,40],pace:22,lean:.2},{ship:`saucer`,name:`A flying saucer`,at:812,hover:[13,13.5,-19],stay:30},{ship:`cassini`,name:`The Cassini probe`,at:895,pass:[30,24],pace:15,turn:[.3,2.4,.3],roll:.03},{ship:`visitor`,name:`Something alive`,at:1065,pass:[-64,44],pace:24,back:!0},{ship:`voyager`,name:`Voyager`,at:1180,pass:[-28,21],pace:15,turn:[.2,.6,.3],roll:.03},{ship:`liner`,name:`A star liner`,at:1310,pass:[-190,74],pace:30,lean:.12},{ship:`sailer`,name:`A star sailer`,at:1455,pass:[72,46],pace:24,back:!0,lean:-.15},{ship:`saucer`,name:`A flying saucer`,at:1580,hover:[-15,11.5,-17],stay:28},{ship:`visitor`,name:`Something alive`,at:1690,pass:[70,36],pace:24},{ship:`scout`,name:`Three little scouts`,at:1800,loop:46},{ship:`webb`,name:`The Webb telescope`,at:1893,pass:[34,26],pace:15,face:[.25,.42,.88]}],ui={saucer:[`saucer`,3,.32],courier:[`whoosh`,2,.7],scout:[`whoosh`,1,.22],liner:[`engine`,1,.8],hauler:[`engine`,1,.7],sailer:[`engine`,.6,.18]},di=4.6,ea=3.1,Q=(e,t,n)=>{let r=Math.min(1,Math.max(0,(n-e)/(t-e)));return r*r*(3-2*r)},$=e=>{let t=Math.sin(e*127.1+311.7)*43758.5453;return t-Math.floor(t)},ta=(e,t)=>{let n=((e-t)%Z+Z)%Z;return n>960?n-Z:n};async function na(e,t,n){let r={uTime:n.uTime,uFade:n.uFade,uLinear:n.uLinear,uRoom:n.uRoom,uUnroom:n.uUnroom,uSunDir:n.uSunDir,uNoise:n.uNoise,uExposure:{value:1},uSun:{value:new R(3.1,2.95,2.75)},uShine:{value:new R(.1,.13,.19)},uShineDir:{value:new R(0,1,0)}},i=await dr(e,`${t}sky/`,{...r,uSun:{value:new R(1.5,1.42,1.33)}}),a=await st(e,`${t}fleet/`,r,i.ktx),o=new s;o.name=`flight`;let c=ia(r),l=aa(r),u=oa(r,n);o.add(i.sky,c,l,u);for(let{object:e}of[...Object.values(i.bodies),...Object.values(a.ships)])e.visible=!1,o.add(e);let d={},f=`deep`,p=0,m=null,h=0,g=null,v=new R,x=new R,S=new R,A=new _;new _;let T=new b,w=new R(0,1,0),E=new y,D=new R,O=new R,k=new R,z=new R,j=new R(0,1,0),M=null,N=new Set;function P(e,t,n){let a=ta(t,e.at)/e.pace,o=i.bodies[e.body];if(a<-4.15||a>ea)return 0;N.add(o),o.load().catch(()=>{});let s=a>-3.9&&o.ready;if(o.object.visible!==s&&(o.object.visible=s),!s)return 0;let[c,l]=e.side,u=1/Math.hypot(c,l);v.set(c*u,l*u,Math.sinh(a));let d=v.length(),f=Q(-3.9,-3,a)*Q(ea,2.5,a),p=e.size*(o.reach??1)/d,m=e.near?oi*1.9*d:oi/(1-Math.min(.72,p));v.multiplyScalar(m/d),o.object.position.copy(v),o.object.scale.setScalar(Math.max(.001,e.size*m/d*f)),e.up?o.object.quaternion.setFromUnitVectors(w,x.set(...e.up).normalize()):o.object.rotation.set(...e.tilt),e.sun&&(o.object.userData.sun??=new R(...e.sun).normalize()),o.update(n),v.normalize();let h=e.size/d,g=.12+.88*(1-v.dot(r.uSunDir.value))/2,_=Math.min(.5,h*h*1.5)*g*f;return D.x+=e.glow[0]*_,D.y+=e.glow[1]*_,D.z+=e.glow[2]*_,O.addScaledVector(v,_),a>-2.4&&a<.9?h*f*(1+(a<0?.4:0)):0}function ee(e,t,r,i){let o=a.ships[e.ship],{object:s}=o,c={},l=e.pass?e.pace*di:0,u=e.pass?-l:e.hover?-11:-7,d=e.pass?l:(e.stay??e.loop)+9;if(t<u-9||t>d)return!1;if(N.add(o),o.load().catch(()=>{}),t<u||!o.ready)return s.visible=!1,!1;s.visible=!0;let f=1;if(e.pass){let n=t/e.pace,[r,i]=e.pass,a=Math.hypot(r,i),o=e.back?-1:1,l=e.lean??0;S.set(0,l,1).normalize(),e.lean&&S.applyAxisAngle(w,l*1.5),S.multiplyScalar(o),v.set(r,i,0).addScaledVector(S,a*Math.sinh(n));let u=v.length();if(u>1300&&(f=1300/u,v.multiplyScalar(f)),f*=Q(-4.6,-4.6+.7,n)*Q(di,3.8999999999999995,n),s.position.copy(v),e.face)s.quaternion.setFromUnitVectors(x.set(...e.face).normalize(),S.set(8,0,-14).sub(v).normalize());else if(e.turn)s.rotation.set(e.turn[0],e.turn[1]+t*(e.roll??.01),e.turn[2]);else{E.lookAt(v,x.copy(v).add(S),w),s.quaternion.setFromRotationMatrix(E);let i=e.ship===`courier`?.75*Math.exp(-n*n)*Math.sign(r)*o:.06*Math.sin(t*.12);s.quaternion.multiply(A.setFromEuler(T.set(0,0,i))),e.ship===`liner`&&Math.abs(t)<6&&(c.blink=(t+6)/12)}c.thrust=e.ship===`courier`?1:.8}else if(e.hover){let r=1-Math.exp(-Math.max(0,t+11)*.46),i=Math.max(0,t-e.stay),[a,o,l]=e.hover,u=r*(1-Q(0,1.2,i));v.set(a*(1+30*(1-r)*(.35+r)),o+340*(1-r),l-700*(1-r)),v.x+=(Math.sin(t*.61)*.55+Math.sin(t*.17)*1.6)*u,v.y+=Math.sin(t*.93)*.32*u,v.z+=(Math.cos(t*.43)*.5+Math.sin(t*.13)*2)*u;let d=i*i*i*34;v.x+=Math.sign(a)*d*.75,v.y+=d*.62,v.z-=d;let p=v.length();p>1300&&(f=Math.max(0,1-(p-1300)/900)*1300/p,v.multiplyScalar(1300/p)),s.position.copy(v),s.rotation.set((1-r)*.7+Math.sin(t*.7)*.05*u-Math.min(.5,i*.5),t*.12,Math.sin(t*.61+1)*.06*u+Math.sign(-a)*(.5*(1-r)+Math.min(.6,i*.6))),c.blink=t>4&&t<10?(t-4)/6:t>e.stay-5&&t<e.stay?(t-e.stay+5)/5:0,c.beam=Q(12,14,t)*Q(e.stay-6,e.stay-8,t),c.mood=[.45,.85,1],c.ground=[.16,.13,.1],c.thrust=.6,c.beam>0&&k.copy(v),n.uSpotLit.value.set(.45,.85,1).multiplyScalar(c.beam*1.5),n.uSpotAt.value.copy(v)}else{let n=1-Q(-7,5,t),r=Q(e.loop-6,e.loop+9,t);s.position.set(260*n*n*n,60*n-40*r*r,-900*n*n+1e3*r*r),s.rotation.set(0,0,0),f=1,c.ground=[.16,.13,.1]}s.scale.setScalar(Math.max(.001,f)),o.update(r,i,{beam:0,blink:0,thrust:.8,lamps:1,...c});let p=v.length(),m=ui[e.ship];return m&&p<500&&f>.05&&(!M||p*M.reach<z.length()*m[1])&&(z.copy(v),M={at:v.toArray(),kind:m[0],loud:m[2],reach:m[1]}),f>.05&&p<420&&j.copy(v).normalize(),f>.05&&p<420}let F=new R,I=-99,L=6,C=0,te=null;return{group:o,tick:function(e,t,o){let s=((e+p)%Z+Z)%Z;N.clear(),D.set(0,0,0),O.set(0,0,0),n.uSpotLit.value.set(0,0,0),M=null;let _=.03,v=null;for(let t of si){let n=P(t,s,e);n>_&&(_=n,v=t.name)}let y=null,b=m;if(m){let n=e-m.from;ee(m,n,e,t)&&(y=m.name),n>m.stay+10&&(m=null)}for(let n of li)b&&n.ship===b.ship||ee(n,ta(s,n.at),e,t)&&(y=n.name);for(let e of[...Object.values(i.bodies),...Object.values(a.ships)])!N.has(e)&&(e.object.visible||e.ready)&&(e.object.visible=!1,e.free());let x=null;for(let e of ci)s>e.from-30&&s<e.till+30&&(x=e);if(u.visible=!!x,x&&(u.userData.play(x,s,h),!v&&s>x.from-10&&s<x.till&&(v=x.name)),c.visible=h<3,c.material.uniforms.uMuch.value=d.drift??.5,l.userData.play(e,d.meteors??0),d.flash){if(!o&&e>L){I=e,L=e+4+Math.random()*11;let t=Math.random()*6.28,n=.15+Math.random()*.7;F.set(Math.cos(t),n,Math.sin(t)).normalize()}let t=e-I;C=t<0||t>1.6?0:Math.max(0,Math.exp(-t*3.2)*(.55+.45*Math.sin(t*34)*Math.sin(t*21+1)))}else C=0;(C||te)&&i.sky.mood({look:f,...d.heaven,flash:C,flashAt:F}),te=C>0,C&&(D.x+=C*.1,D.y+=C*.1,D.z+=C*.17,O.addScaledVector(F,C*.12)),O.lengthSq()<1e-6&&O.set(-.4,.8,-.4),n.uShine.value.copy(D).multiplyScalar(d.shine??1),n.uShineDir.value.copy(O).normalize(),y?r.uShineDir.value.copy(j).negate():r.uShineDir.value.copy(n.uShineDir.value),r.uShine.value.set(.42,.44,.5).add(D),g={name:v,ship:y,f:s,hum:M}},onward:function(e){let t=(e+p)%Z;return[...si.filter(e=>e.size>.25||e.body===`comet`||e.body===`hole`).map(e=>({name:e.name,at:e.at-e.pace*1.05})),{name:ci[0].name,at:ci[0].from+12}].map(e=>({...e,wait:((e.at-t)%Z+Z)%Z})).filter(e=>e.wait>6).sort((e,t)=>e.wait-t.wait)[0]},uniforms:r,worlds:i,fleet:a,get now(){return g},leap(e,t){p+=t},call(e){!m&&!li.some(t=>t.ship===`saucer`&&Math.abs(ta(e+p,t.at+10))<40)&&(m={ship:`saucer`,name:`A flying saucer`,hover:[Math.random()<.5?-12:13,12.5,-19],stay:26,from:e+12})},mood(e){return d=e,f=e.look,i.sky.mood({look:e.look,...e.heaven})},hidden:()=>o.children.filter(e=>e!==i.sky).concat(i.sky.children.filter(e=>e.name===`sun`)),ease(e){h=e,i.ease(e),a.ease(e>1?e:0)}}}var ra=F.split(`vec3 finishSpace`)[0];function ia(e,t=1600){let n=new S;return n.setAttribute(`position`,new m(Float32Array.from({length:t*3},(e,t)=>$(t*1.37)),3)),N(new k(n,P({uniforms:{...e,uMuch:{value:.5}},vertexShader:ra+`
    uniform mat4 uRoom; uniform float uMuch; out vec3 vC;
    void main(){ vec3 q = position; q.z = fract(q.z + uTime * (.010 + .006 * position.x)); vec3 P = (q - vec3(.5, .30, .62)) * vec3(150., 90., 190.);
      vec3 e = P / vec3(27., 15., 41.); float out1 = smoothstep(1., 1.25, dot(e, e)), ends = smoothstep(0., .08, q.z) * smoothstep(1., .94, q.z), few = step(fract(position.x * 917.), .08 + uMuch * .8);
      vec4 c = viewMatrix * uRoom * vec4(P, 1.); float z = max(-c.z, .1), tw = .55 + .45 * sin(uTime * (1. + 2. * position.y) + position.x * 400.);
      vC = uSun * .17 * uMuch * out1 * ends * few * tw * smoothstep(120., 30., z); gl_Position = projectionMatrix * c; gl_PointSize = clamp(90. * (.3 + position.y) / z, 1.6, 7.); }`,fragmentShader:F+`in vec3 vC; out vec4 frag; void main(){ float r = length(gl_PointCoord - .5) * 2.; frag = vec4(finishSpace(vC * smoothstep(1., .1, r) + 1e-5) * step(.0004, vC.g), 0.); }`})),`drift`,-17.3)}function aa(e,t=7){let n=new c;n.setAttribute(`position`,new o([0,-1,0,1,-1,0,1,1,0,0,1,0],3)),n.setIndex([0,1,2,0,2,3]);let r=new i(new Float32Array(t*3),3),a=new i(new Float32Array(t*4),4);n.setAttribute(`iAt`,r),n.setAttribute(`iWay`,a),n.instanceCount=t;let s=N(new h(n,P({uniforms:e,side:2,vertexShader:ra+`
    uniform mat4 uRoom; in vec3 iAt; in vec4 iWay; out vec3 vQ;
    void main(){ vec3 P = iAt - iWay.xyz * position.x, E = (uUnroom * vec4(cameraPosition, 1.)).xyz, s = normalize(cross(iWay.xyz, P - E)); float far = length(P - E);
      vQ = vec3(position.xy, iWay.w); gl_Position = projectionMatrix * viewMatrix * uRoom * vec4(P + s * position.y * far * .0032, 1.); }`,fragmentShader:F+`in vec3 vQ; out vec4 frag; void main(){ float t = 1. - vQ.x, a = smoothstep(0., .05, vQ.x) * exp(-vQ.y * vQ.y * (3. + 14. * vQ.x)) * t * t; vec3 c = mix(vec3(.35, .6, 1.), vec3(1.1, 1., .85), t * t * t) * a * vQ.z * 1.6; if (c.g < .003) discard; frag = vec4(finishSpace(c), 0.); }`})),`meteors`,-17.8);return s.userData.play=(e,n)=>{if(s.visible=n>0,n){for(let i=0;i<t;i++){let t=(9+7*$(i+5))/n,o=Math.floor(e/t+$(i)),s=(e/t+$(i)-o)*t,c=o*13.7+i*91.3,l=1.1+$(c+4)*1.4,u=s<l?Math.sin(s/l*Math.PI):0,d=$(c)*6.283,f=380+420*$(c+1),p=90+380*$(c+2),m=190+160*$(c+3),[h,g,_]=[.55+.2*$(c+6),-.34,.72];r.setXYZ(i,Math.cos(d)*f+h*m*(s-l/2),p+g*m*(s-l/2),Math.sin(d)*f+_*m*(s-l/2)),a.setXYZW(i,h*95,g*95,_*95,u)}r.needsUpdate=a.needsUpdate=!0}},s}function oa(e,t,n=64){let r=new l(1,7).attributes.position,s=new Float32Array(r.count*3),u=new R,d=Array.from({length:9},(e,t)=>[new R($(t)-.5,$(t+20)-.5,$(t+40)-.5).normalize(),.25+.4*$(t+60)]);for(let e=0;e<r.count;e++){u.fromBufferAttribute(r,e).normalize();let t=1+.16*Math.sin(u.x*3.1+1)*Math.sin(u.y*2.7+2)+.1*Math.sin(u.z*5.3+u.x*3)+.05*Math.sin(u.y*11+u.z*7)*Math.sin(u.x*9);for(let[e,n]of d){let r=Math.acos(Math.min(1,u.dot(e)))/n;t+=r<1?.17*n*(1.3*r*r-1):.05*n*Math.exp(-(r-1)*6)}u.multiplyScalar(t),s.set([u.x,u.y*.78,u.z*1.15],e*3)}let f=new Map,p=[],m=[];for(let e=0;e<r.count;e++){let t=[0,1,2].map(t=>Math.round(s[e*3+t]*1e4)).join();f.has(t)||(f.set(t,p.length/3),p.push(s[e*3],s[e*3+1],s[e*3+2])),m.push(f.get(t))}let g=new c;g.setAttribute(`position`,new o(p,3)),g.setIndex(m),g.computeVertexNormals();let v=[0,1,2].map(e=>{let t=new i(new Float32Array(n*4),4);return g.setAttribute(`iRow${e}`,t),t}),b={value:new R(1,1,1)},x=N(new h(g,new O({glslVersion:a,uniforms:{...e,uCol:t.uCol,uNrm:t.uNrm,uGround:t.uGround,uTint:b},vertexShader:ra+`
    uniform mat4 uRoom; in vec4 iRow0, iRow1, iRow2; out vec3 vN, vO, vG; flat out float vK;
    void main(){ vec4 p = vec4(position, 1.); vO = position; vG = normal; vN = vec3(dot(iRow0.xyz, normal), dot(iRow1.xyz, normal), dot(iRow2.xyz, normal)); vK = length(iRow0.xyz); gl_Position = projectionMatrix * viewMatrix * uRoom * vec4(dot(iRow0, p), dot(iRow1, p), dot(iRow2, p), 1.); }`,fragmentShader:F+`
    in vec3 vN, vO, vG; flat in float vK; out vec4 frag; uniform sampler2DArray uCol, uNrm; uniform float uGround; uniform vec3 uShine, uShineDir, uTint;
    vec4 wrap(sampler2DArray t, float k){ vec3 w = pow(abs(normalize(vG)), vec3(5.)); w /= w.x + w.y + w.z; return texture(t, vec3(vO.yz * k, uGround)) * w.x + texture(t, vec3(vO.zx * k, uGround)) * w.y + texture(t, vec3(vO.xy * k, uGround)) * w.z; }
    void main(){ float k = 1.1; vec4 n = wrap(uNrm, k); vec3 N = normalize(normalize(vN) + (n.x - .5) * normalize(cross(vN, vec3(0., 1., .1))) * 1.6 + (n.y - .5) * normalize(cross(vN, vec3(1., 0., .1))) * 1.6);
      vec3 c = wrap(uCol, k).rgb; c *= c; c *= wrap(uCol, .23).g * 1.6; vec3 l = uSun * smoothstep(-.02, .5, dot(N, uSunDir)) * max(dot(N, uSunDir), 0.) + uShine * .35 * (.35 + .65 * max(dot(N, uShineDir), 0.));
      frag = vec4(finishSpace(c * uTint * l * .12), 1.); }`})),`rocks`,-18.55),S=new _,A=new R,T=new y,w=new R,E=new R;return x.userData.play=(e,t,r)=>{b.value.set(...e.tint);let i=Q(e.from-30,e.from+12,t)*Q(e.till+30,e.till-12,t);for(let r=0;r<n;r++){let n=r*7.7+e.from,a=e.speed*(.75+.5*$(n+1)),o=($(n)*900+t*a)%900/900,s=$(n+2)*6.283,c=e.near+e.wide*$(n+3)**1.3,l=e.size[0]+(e.size[1]-e.size[0])*$(n+4)**3,u=Q(0,.12,o)*Q(1,.94,o)*Q(0,.35,i*1.35-$(n+5));A.set($(n+6)-.5,$(n+7)-.5,$(n+8)-.5).normalize(),S.setFromAxisAngle(A,t*(.05+.25*$(n+9))/Math.max(1,l*.3)+n),E.set(Math.cos(s)*c,Math.sin(s)*c*.72+12,(o-.68)*900),w.setScalar(Math.max(1e-4,l*u)),T.compose(E,S,w);let{elements:d}=T;for(let e=0;e<3;e++)v[e].setXYZW(r,d[e],d[e+4],d[e+8],d[e+12])}for(let e of v)e.needsUpdate=!0;g.instanceCount=r>1?n/2:n},x}export{Z as LAP,na as loadFlight};