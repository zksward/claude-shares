import{C as e,H as t,L as n,N as r,O as i,U as a,Vn as o,X as s,Z as c,a as l,at as u,ln as d,o as f,yn as p,yt as m}from"./three.core-nH_VkGms.js";var h=`
precision highp float; precision highp int; precision highp sampler2DArray;
uniform float uTime, uExposure, uFade, uLinear;
uniform mat4 uRoom, uUnroom;
uniform vec3 uFireTint, uCandle, uSky, uSun, uSunDir, uFireAt, uHaze;
uniform float uFireLit, uFog, uAir, uBeam;
uniform vec4 uBeamY; uniform vec3 uBeamA, uBeamB; // where the sunlit windows begin and end; uBeamY.z: how far to the right their glass is
uniform vec3 uLow, uHigh; // the room as a box
uniform sampler2D uFlick, uNoise;
const vec3 FLAME = vec3(1., .40, .10);
vec3 eyeAt(){ return (uUnroom * vec4(cameraPosition, 1.)).xyz; }
float hash(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
// Every corner of the room breathes with the candles that light it.
float flicker(vec3 P){ return texture(uFlick, (P.xz - uLow.xz) / (uHigh.xz - uLow.xz)).r * 1.6; }
// Bright light is eased off by brightness first, not channel by channel, so that firelight stays amber instead of going yellow.
vec3 aces(vec3 x){ float l = max(dot(x, vec3(.3, .5, .2)), .3) - .3; x *= (.3 + l / (1. + l * 1.35)) / (.3 + l); return clamp((x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14), 0., 1.); }
`,g=`
const vec3 B0 = vec3(.8164966, 0., .5773503), B1 = vec3(-.4082483, .7071068, .5773503), B2 = vec3(-.4082483, -.7071068, .5773503);
vec3 cube(vec3 c, float top){ return c * c * c * top; }
vec3 colour(vec3 c){ return c * (c * (c * .305306 + .682171) + .012523); }
// Out of the shares caught by three tilted planes comes the direction of the light, in the room's space.
vec3 whence(vec2 q, vec3 G){
  q *= q; vec3 l = B0 * q.x + B1 * q.y + B2 * max(0., 1. - q.x - q.y);
  vec3 g = vec3(G.x, -G.z, G.y), a = abs(g); // the light was baked with z up
  vec3 T = normalize(cross(a.z > max(a.x, a.y) ? vec3(0., 1., 0.) : vec3(0., 0., 1.), g)), w = T * l.x + cross(g, T) * l.y + g * l.z;
  return normalize(vec3(w.x, w.z, -w.y));
}
`,_=`
uniform sampler2DArray uCol, uNrm; uniform samplerCube uEnv; uniform vec3 uEnvAt; uniform float uEnvLit;
vec3 bump(vec3 N, vec3 P, vec2 uv, vec2 n){
  vec3 dx = dFdx(P), dy = dFdy(P); vec2 ux = dFdx(uv), uy = dFdy(uv);
  vec3 a = cross(dy, N), b = cross(N, dx); vec3 T = a * ux.x + b * uy.x, B = a * ux.y + b * uy.y;
  float s = inversesqrt(max(max(dot(T, T), dot(B, B)), 1e-20));
  return normalize(T * s * n.x - B * s * n.y + N * sqrt(max(0., 1. - dot(n, n))));
}
// How much more, or less, a bump catches than the smooth surface the light was painted on.
float lean(vec3 N, vec3 G, vec3 L){ return (max(dot(N, L), 0.) + .3) / (max(dot(G, L), 0.) + .3); }
// GGX highlight for light already counted as irradiance / pi; Fresnel and shadowing folded in.
float glint(vec3 N, vec3 L, vec3 V, float a){
  vec3 H = normalize(L + V); float a2 = a * a, h = max(dot(N, H), 0.), d = h * h * (a2 - 1.) + 1.001, l = max(dot(L, H), 0.);
  return a2 / (d * d * max(.1, l * l) * (a * 4. + 2.));
}
vec3 walls(vec3 P, vec3 R){ // from P along R to the walls of the room
#ifdef OPEN_SKY
  return P + normalize(R) * 40.;
#endif
  R += vec3(1e-4); vec3 m = max((uLow - P) / R, (uHigh - P) / R);
  return P + R * max(.01, min(m.x, min(m.y, m.z)));
}
vec3 around(vec3 P, vec3 R, float rough){ return textureLod(uEnv, walls(P, R) - uEnvAt, rough * (1.7 - .7 * rough) * 6.5).rgb; }
// How strongly a surface of this roughness mirrors at this angle.
vec3 gloss(vec3 f0, float rough, float nv){
  vec4 r = rough * vec4(-1., -.0275, -.572, .022) + vec4(1., .0425, 1.04, -.04);
  float a = min(r.x * r.x, exp2(-9.28 * nv)) * r.x + r.y; vec2 k = vec2(-1.04, 1.04) * a + r.zw; return f0 * k.x + k.y;
}
// A picture taken from the eye's own reflection. Its fourth channel is the distance seen, which keeps feet of chairs sharp and
// far things soft, and puts the image at its true depth for both eyes.
vec3 still(samplerCube t, vec3 at, vec3 P, vec3 R, float a){
  vec3 d = walls(P, R) - at;
#ifndef LITE
  float seen = textureLod(t, d, 2.).a; d = P + R * max(.02, dot(at + normalize(d) * seen - P, R)) - at;
#endif
  float s = distance(at + d, P) / length(d);
  return textureLod(t, d, log2(1. + a * s * 200.)).rgb;
}
`,v=h+g+`
in vec4 tint, mat; out vec3 vP, vN; out vec2 vUv; out vec4 vTint; flat out vec4 vMat;
#ifdef MAP
in vec2 lm; out vec2 vLm;
#else
in vec4 l0, l1, l2, dir; out vec4 vFire, vCandle, vSky; out vec3 vLc, vLs; uniform vec3 uTop;
#endif
#ifdef SPECIAL
in vec2 glow; out vec2 vGlow;
#endif
void main(){
  vP = position; vN = normal; vUv = uv; vTint = tint; vMat = vec4(mat.x * 255., mat.yz, mat.w * 255.);
#ifdef MAP
  vLm = lm;
#else
  vec3 G = normalize(normal); vFire = vec4(cube(l0.rgb, uTop.x), l0.a); vCandle = vec4(cube(l1.rgb, uTop.y) * flicker(position), l1.a); vSky = vec4(cube(l2.rgb, uTop.z), l2.a);
  vLc = whence(dir.rg, G); vLs = whence(dir.ba, G);
#endif
#ifdef SPECIAL
  vGlow = glow;
#endif
  gl_Position = projectionMatrix * viewMatrix * uRoom * vec4(position, 1.);
}`,y=h+`
in float seen; in vec4 tint, mat, bone; out vec3 vP, vN; out vec2 vUv; out vec4 vTint; flat out vec4 vMat; out vec4 vFire, vCandle, vSky; out vec3 vLc, vLs;
uniform vec4 uBones[BONES * 3]; uniform vec3 uCatch[54]; // three lights, at three heights, from six sides
vec3 caught(int o, vec3 n){ vec3 q = n * n; ivec3 s = ivec3(lessThan(n, vec3(0.))); return uCatch[o + s.x] * q.x + uCatch[o + 2 + s.y] * q.y + uCatch[o + 4 + s.z] * q.z; }
vec3 whither(int o, vec3 n){ const vec3 w = vec3(.3, .5, .2); vec3 l = vec3(dot(uCatch[o] - uCatch[o + 1], w), dot(uCatch[o + 2] - uCatch[o + 3], w), dot(uCatch[o + 4] - uCatch[o + 5], w)); return normalize(l + n * (length(l) * .35 + 1e-4)); }
void main(){
  int a = int(bone.x + .5) * 3, b = int(bone.y + .5) * 3; float w = bone.z / 255.; vec4 p = vec4(position, 1.);
  vec4 x = mix(uBones[b], uBones[a], w), y = mix(uBones[b + 1], uBones[a + 1], w), z = mix(uBones[b + 2], uBones[a + 2], w);
  vP = vec3(dot(x, p), dot(y, p), dot(z, p)); vN = vec3(dot(x.xyz, normal), dot(y.xyz, normal), dot(z.xyz, normal)); vec3 G = normalize(vN);
  vUv = uv; vTint = tint; vMat = vec4(mat.x * 255., mat.yz, mat.w * 255.); float open = seen;
  float h = clamp((vP.y - .35) / .7, 0., 1.999); int k = int(h) * 18; h = fract(h);
  vFire = vec4(mix(caught(k, G), caught(k + 18, G), h) * sqrt(open), open);
  vCandle = vec4(mix(caught(k + 6, G), caught(k + 24, G), h) * flicker(vP) * open, 1.);
  vSky = vec4(mix(caught(k + 12, G), caught(k + 30, G), h) * open, 0.);
  vLc = whither(k + 6, G); vLs = whither(k + 12, G);
  gl_Position = projectionMatrix * viewMatrix * uRoom * vec4(vP, 1.);
}`,b=h+g+`
// Firelight and moonlight hanging in the air between the eye and what it sees, both solved exactly along the line of sight.
vec3 air(vec3 E, vec3 d, float far){
  vec3 q = E - uFireAt; float b = dot(d, q), s = inversesqrt(max(dot(q, q) - b * b, .03));
  vec3 c = FLAME * uFireLit * uAir * s * (atan((far + b) * s) - atan(b * s));
  if (uBeam > 0.) {
    vec2 k = uSunDir.yz / uSunDir.x, o = E.yz + (uBeamY.z - E.x) * k, v = d.yz - d.x * k;
    v += vec2(v.x < 0. ? -1e-4 : 1e-4, v.y < 0. ? -1e-4 : 1e-4);
    vec2 y = (uBeamY.xy - o.x) / v.x; vec3 a = (uBeamA - o.y) / v.y, z = (uBeamB - o.y) / v.y;
    vec3 t0 = max(max(min(a, z), vec3(min(y.x, y.y))), vec3(0.)), t1 = min(min(max(a, z), vec3(max(y.x, y.y))), vec3(far));
    vec3 len = max(t1 - t0, 0.), deep = clamp(uBeamY.z - (E.x + d.x * (t0 + t1) * .5), 0., 12.);
    c += (uSun + uSky * .15) * uBeam * dot(len, exp(-deep * .33));
  }
  return c;
}
vec4 finish(vec3 c, vec3 E, vec3 d, float dist){
#ifndef LITE
  c = mix(uHaze, c, exp(-dist * uFog)) + air(E, d, dist);
#endif
  c = pow(aces(c * uExposure), vec3(1. / 2.2)) * uFade + (hash(gl_FragCoord.xy) - .5) / 200.;
  return vec4(c, 1.);
}
`+_+`
in vec3 vP, vN; in vec2 vUv; in vec4 vTint; flat in vec4 vMat; out vec4 frag;
uniform vec3 uTop; uniform float uEmber;
#ifdef OPEN_SKY
uniform vec3 uShine, uShineDir, uSpotAt, uSpotLit; // the light of worlds going by, and of whatever hovers above
#endif
#ifdef MAP
in vec2 vLm; uniform sampler2D uLf, uLc, uLs, uDc, uDs;
#else
in vec4 vFire, vCandle, vSky; in vec3 vLc, vLs;
#endif
#ifdef SPECIAL
in vec2 vGlow;
#endif
#ifdef CAPTURE
uniform vec4 uCut;
#endif
#ifdef FLOOR
uniform samplerCube uUnder; uniform vec3 uUnderAt;
#endif
#ifdef MIRROR
uniform samplerCube uBehind; uniform vec3 uBehindAt;
#endif
#ifdef FIGURES
uniform vec4 uMen[2], uFeet[4]; uniform float uHere;
// What people walking through take away from the light: x, of the fire they stand in front of; y, of everything, close to their feet.
vec2 shade(vec3 P){
  vec2 s = vec2(1.), d = uFireAt.xz - P.xz; float dd = dot(d, d);
  for (int i = 0; i < 2; i++) {
    vec2 m = uMen[i].xy; float k = clamp(dot(m - P.xz, d) / dd, 0., 1.), gap = length(P.xz + d * k - m), soft = .05 + .34 * k;
    s.x *= 1. - uMen[i].z * .9 * (1. - smoothstep(max(0., .21 - soft), .21 + soft, gap)) * min(1., .42 / (.65 * k + .01)) * smoothstep(1.95, 1.6, mix(P.y, uFireAt.y, k));
    vec2 q = P.xz - m; s.y *= 1. - uMen[i].z * .4 * exp(-dot(q, q) * 5. - P.y * 1.6);
  }
  for (int i = 0; i < 4; i++) { vec2 q = P.xz - uFeet[i].xy; s.y *= 1. - uFeet[i].z * .8 * exp(-dot(q, q) * 42. - P.y * 9.); }
  return s;
}
#endif
void main(){
  vec3 uvw = vec3(vUv, floor(vMat.x + .5));
  vec4 q = texture(uNrm, uvw); vec3 paint = texture(uCol, uvw).rgb; float code = floor(vMat.w + .5), ao = 1.;
#ifdef OPEN_SKY
  if (code == 8.) { // open ground: a second, larger and turned reading hides that the picture repeats
    vec3 w = vec3(mat2(.8, .6, -.6, .8) * vUv * .31 + .37, uvw.z), t = texture(uCol, w).rgb; paint = mix(paint, t, .45) * (.55 + .95 * textureLod(uCol, vec3(w.xy * .23, w.z), 3.).g);
    q.rg = mix(q.rg, texture(uNrm, w).rg, .35); q.rg = mix(vec2(.5), q.rg, .7);
  }
#endif
  vec3 albedo = colour(paint) * vTint.rgb * vTint.rgb * 2.;
#ifdef OPEN_SKY
  if (code == 8.) albedo *= .32;
#endif
  float metal = max(q.a, vMat.y), sheen = vMat.z;
  float rough = clamp(q.b + (code == 2. ? 0. : vTint.a * 2. - 1.), .07, 1.);
  vec3 E = eyeAt(), V = E - vP; float dist = length(V); V /= dist;
  vec3 G = normalize(vN);

  // The three lights that were painted, each with where it comes from.
  vec3 fire, candle, sky, Lc, Ls; float sun;
#ifdef MAP
  fire = cube(texture(uLf, vLm).rgb, uTop.x); candle = cube(texture(uLc, vLm).rgb, uTop.y) * flicker(vP); sky = cube(texture(uLs, vLm).rgb, uTop.z);
  vec3 k = texture(uDc, vLm).rgb; Lc = whence(k.rg, G); ao = k.b; k = texture(uDs, vLm).rgb; Ls = whence(k.rg, G); sun = k.b * k.b * k.b * 4.;
#else
  fire = vFire.rgb; candle = vCandle.rgb; sky = vSky.rgb; Lc = normalize(vLc); Ls = normalize(vLs); sun = vSky.a * vSky.a * vSky.a * 4.; ao = vFire.a;
#endif
  fire *= uFireTint * uFireLit; candle *= uCandle; vec3 day = uSun * sun;
#ifdef OPEN_SKY
  { vec3 b = uSpotAt - vP; float k = length(b.xz) / 4.2, h = max(b.y, 1.); vec3 open = sky;
    sky *= uSky + uShine * pow(max(dot(G, uShineDir) * .5 + .5, 0.), 1.5) * 1.6;
    sky += open * uSpotLit * exp(-k * k * k) * max(G.y, .1) * (1. + .35 * sin(length(b.xz) * 5. - uTime * 4.)); }
#else
  sky *= uSky;
#endif
#ifdef SPECIAL
  if (code == 3.) fire *= vec3(.22, .13, .08); // the logs burn from within; what falls on them from outside is little
#endif
  fire /= 1. + dot(fire, vec3(.35, .35, .1)); candle /= 1. + dot(candle, vec3(.14, .14, .04)); // right beside a flame the eye would adapt

#ifdef FIGURES
  if (uHere > 0.) { vec2 s = shade(vP); fire *= s.x * mix(1., s.y, .5); candle *= s.y; sky *= s.y; ao *= s.y; }
#endif
#ifdef CAPTURE
  if (dot(vP, uCut.xyz) < uCut.w) discard;
  vec3 seen = albedo * (fire + candle + sky + day) * (1. + metal);
#else
  vec3 N = bump(G, vP, vUv, (q.rg * 2. - 1.) *
#ifdef FLOOR
    .5
#elif defined(MIRROR)
    .015
#else
    1.
#endif
  );
  // Fine relief that is too small to see makes a gleam wider, not sparkling.
  vec3 nx = dFdx(N), ny = dFdy(N); float a = rough * rough; a = sqrt(min(1., a * a + min(.5 * (dot(nx, nx) + dot(ny, ny)), .12)));
  float r = sqrt(a), nv = max(dot(N, V), 0.); vec3 R = reflect(-V, N);

  vec3 f = uFireAt - vP; float far = length(f); vec3 Lf = f / far;
  vec3 light = fire * lean(N, G, Lf) + candle * lean(N, G, Lc) + sky * lean(N, G, Ls) + day * lean(N, G, uSunDir);
  float lum = dot(light, vec3(.3, .5, .2));

  // Gleams. The fire is a broad thing, so the nearest part of it to the mirrored line of sight is what shows.
  vec3 to = dot(f, R) * R - f; vec3 Lb = normalize(f + to * min(1., .26 / max(length(to), 1e-3)));
  vec3 spec = fire * glint(N, Lb, V, max(a, .03)) * smoothstep(-.05, .25, dot(G, Lf)) + candle * glint(N, Lc, V, max(a, .02));
#ifndef LITE
  spec += sky * glint(N, Ls, V, max(a, .12)) * .6 + day * glint(N, uSunDir, V, max(a, .02));
#endif
  vec3 f0 = mix(vec3(mix(.006, .045, smoothstep(.002, .010, dot(albedo, vec3(.3, .5, .2))))), albedo, metal); // soot hardly shines
  vec3 shine = spec * f0; vec3 c = albedo * (1. - metal) * light + shine / (1. + dot(shine, vec3(2.6, 3.0, 1.)) * mix(2.6, 1., metal)) * (.4 + .6 * ao);

  // What it mirrors, dimmed where little can be seen from there.
  float open = clamp(pow(nv + ao, exp2(-16. * a - 1.)) - 1. + ao, 0., 1.) * mix(1., min(1., lum * uEnvLit), .75); open = mix(open, 1., metal * smoothstep(.32, .1, rough));
#ifdef FLOOR
  c += still(uUnder, uUnderAt, vP, R, a) * gloss(f0, r, nv) * mix(1., open, .5);
#elif defined(MIRROR)
  c = still(uBehind, uBehindAt, vP, R, .012) * vec3(.62, .57, .48) * (1. - .8 * smoothstep(.25, .8, r));
#else
  c += around(vP, R, r) * gloss(f0, r, nv) * open;
#endif
  // Velvet: the nap catches light along every edge that turns away.
  float rim = 1. - nv; c += light * (albedo * 2.4 + .012) * sheen * rim * rim * rim * 1.6;
  vec3 seen = c;
#endif

#ifdef SPECIAL
  if (code == 1.) seen += uCandle * vec3(1., .42, .12) * (vGlow.x * .9) * flicker(vP); // light soaking down through the wax
  else if (code == 2.) seen += albedo * uCandle * vec3(1., .70, .46) * (vGlow.x * .42);
#ifdef OPEN_SKY
  else if (code == 7.) { // crystals that hold a little light of their own, deeper where one looks further into them
    vec3 F = normalize(cross(dFdx(vP), dFdy(vP))); float into = abs(dot(F, V)); vec2 p = vP.xz * .7 + vP.y * vec2(.9, -.6);
    float vein = texture(uNoise, p + V.xy * .10).r, deep = texture(uNoise, p * 2.1 - V.yz * .16).g, breath = .85 + .15 * sin(uTime * .5 + vP.x * .7 + vP.z);
    vec3 hue = albedo / max(max(albedo.r, albedo.g), max(albedo.b, .01));
    float edge = 1. - into, tip = texture(uNoise, vP.xz * .4 + vP.y * .55).b;
    seen = seen * .16 + hue * hue * hue * (.010 + .050 * into * into * smoothstep(.15, .9, vein) + .12 * pow(max(0., deep - .45), 1.5) + .035 * edge * edge * edge) * (.45 + 1.1 * tip) * breath * dot(uCandle, vec3(.4));
    seen += mix(vec3(1.), hue, .6) * around(vP, refract(-V, F, .66), .15) * .5 + around(vP, reflect(-V, F), .03) * (.05 + .8 * pow(edge, 4.));
  }
#endif
  else if (code == 3.) { // embers: slow heat crawling through the cracks
    vec2 p = vP.xz * 5.3 + vP.y * vec2(3.9, -4.7); vec4 n = texture(uNoise, p + vec2(uTime * .005, -uTime * .003)), m = texture(uNoise, p * 2.3 - uTime * .009);
    float crack = 1. - abs(n.r + m.g - 1.) * 5., deep = clamp(vGlow.x, 0., 1.), breath = .55 + .45 * m.b + .25 * (uFireLit - 1.);
    float hot = clamp(max(crack * .55, (n.b - .42) * 2.4) + deep * 1.1 - .55, 0., 1.) * breath; hot *= hot;
    seen += mix(vec3(.9, .045, .002), vec3(1.1, .30, .035), smoothstep(.15, .8, hot)) * hot * uEmber * .13;
  }
#endif

#ifdef CAPTURE
  frag = vec4(mix(vec3(0.), seen, lessThan(abs(seen - 20.), vec3(20.))), dist); // one bad dot here would spoil every reflection
#else
  frag = finish(seen, E, -V, dist);
#endif
}`,x=h+g+_+`
in vec3 vP, vN; in vec2 vUv; in vec4 vTint; flat in vec4 vMat; in vec4 vFire, vCandle, vSky; in vec3 vLc, vLs; out vec4 frag;
uniform vec4 uNear[8];
void main(){
  if (uLinear > .5) { frag = vec4((vFire.rgb * uFireTint * uFireLit + vCandle.rgb * uCandle) * .2, 0.); return; }
  vec3 E = eyeAt(), V = normalize(E - vP), F = normalize(cross(dFdx(vP), dFdy(vP))); if (dot(F, V) < 0.) F = -F;
  vec3 G = normalize(vN), N = normalize(mix(G, F, .75)); float nv = max(dot(N, V), 0.);
  vec3 R = reflect(-V, N), T = refract(-V, N, .66); T = reflect(T, normalize(F + .55 * sin(F.yzx * 37.))); // in, off a back facet, and out
  vec3 light = vCandle.rgb * uCandle + vFire.rgb * uFireTint * uFireLit + vSky.rgb * uSky;
#ifdef OPEN_SKY
  vec3 c = around(vP, R, .1) * (.03 + .55 * pow(1. - nv, 5.)) + around(vP, T, .3) * .012 + light * .010; // clean panes, so that the stars are what one sees
#else
  vec3 c = around(vP, R, .08) * (.05 + .95 * pow(1. - nv, 5.)) + around(vP, T, .2) * vec3(.20, .19, .17) + light * .018;
#endif
  vec3 spread = normalize(cross(F, V) + 1e-4) * .015, s = vec3(0.);
  for (int i = 0; i < 8; i++) {
    vec3 L = uNear[i].xyz - vP; float q = inversesqrt(dot(L, L)); L *= q;
    vec3 d = vec3(dot(T + spread, L), dot(T, L), dot(T - spread, L)) / 1.0003; float m = max(dot(R, L), 0.);
    s += (exp2((d - 1.) * 420.) * 2.2 + exp2((m - 1.) * 900.) * 1.4) * uNear[i].w;
  }
#ifdef OPEN_SKY
  s = vec3(0.);
#endif
  c = (c + s * uCandle * vec3(1., .74, .46)) * vTint.rgb * vTint.rgb * 2.;
  frag = vec4(pow(aces(c * uExposure), vec3(1. / 2.2)) * uFade * .85, 0.);
}`,S=e=>new p({glslVersion:n,depthWrite:!1,blending:5,blendSrc:201,blendDst:201,...e}),C=(e,t,n)=>(e.frustumCulled=!1,e.name=t,e.renderOrder=n,e),w=e=>{let t=Math.sin(e*127.1+311.7)*43758.5453;return t-Math.floor(t)},T=(e,t)=>{let n=Math.floor(e),r=e-n,i=r*r*(3-2*r);return(w(n+t*57)*(1-i)+w(n+1+t*57)*i)*2-1},E=(e,t,n=1)=>{let r=0,i=.55,a=.45*n;for(let n=0;n<6;n++)r+=i*T(e*a,t+n*3.7),i*=.72,a*=2.13;return r*.75};function D(t=128){let n=new Uint8Array(t*t*4);for(let e=0;e<4;e++){let r=new Float32Array(t*t),i=9,a=-9;for(let n=0;n<t;n++)for(let o=0;o<t;o++){let s=0;for(let r=0,i=e===3?16:4,a=1;r<4;r++,i*=2,a*=.52){let c=o/t*i,l=n/t*i,u=Math.floor(c),d=Math.floor(l),f=c-u,p=l-d,m=(t,n)=>{let a=w((u+t)%i*7.3+(d+n)%i*131.9+r*977+e*3571)*Math.PI*2;return Math.cos(a)*(f-t)+Math.sin(a)*(p-n)},h=f*f*f*(f*(f*6-15)+10),g=p*p*p*(p*(p*6-15)+10);s+=a*((m(0,0)*(1-h)+m(1,0)*h)*(1-g)+(m(0,1)*(1-h)+m(1,1)*h)*g)}r[n*t+o]=s,i=Math.min(i,s),a=Math.max(a,s)}for(let o=0;o<t*t;o++)n[o*4+e]=(r[o]-i)/(a-i)*255}let r=new e(n,t,t);return r.wrapS=r.wrapT=d,r.magFilter=s,r.minFilter=c,r.generateMipmaps=!0,r.needsUpdate=!0,r}function O({p:e,w:t,h:n},i){let a=new f;a.setAttribute(`position`,new r([-1,0,0,1,0,0,1,1,0,-1,1,0],3)),a.setIndex([0,1,2,0,2,3]);let s=S({blendDst:205,blendSrcAlpha:200,blendDstAlpha:201,defines:{SHEETS:4},uniforms:{...i,uBed:{value:new o(...e,t)},uTall:{value:n}},vertexShader:h+`
    uniform vec4 uBed; uniform float uTall; out vec3 vP; flat out vec3 vRight;
    void main(){ vec3 v = eyeAt() - uBed.xyz; v.y = 0.; v = normalize(v); vRight = normalize(cross(vec3(0., 1., 0.), v));
      vP = uBed.xyz + vRight * position.x * uBed.w * .72 + vec3(0., position.y * uTall * 1.5 - .03, 0.);
      gl_Position = projectionMatrix * viewMatrix * uRoom * vec4(vP, 1.); }`,fragmentShader:h+`
    in vec3 vP; flat in vec3 vRight; out vec4 frag; uniform vec4 uBed; uniform float uTall, uFire;
    void main(){
      vec3 E = eyeAt(), d = normalize(vP - E), front = cross(vRight, vec3(0., 1., 0.)); float t = uTime * (.55 + .45 * min(uFire, 1.)), slant = 1. / min(dot(d, front), -.2);
      vec3 c = vec3(0.); float left = 1.;
      for (int i = 0; i < SHEETS; i++) {
        float n = float(i), at = (.5 - (n + .5) / float(SHEETS)) * uBed.w * .42; vec3 Q = vP + d * at * slant - uBed.xyz;
        float x = dot(Q, vRight) / (uBed.w * .5), y = Q.y / uTall; if (y < -.05) continue;
        vec2 sway = texture(uNoise, vec2(x * .17 + n * .31, y * .22 - t * .23 + n * .17)).rg - .5; // the slow curl of the rising air
        float u = x + sway.x * (.12 + 1.25 * max(y, 0.)) + n * .13 - .2;
        float lick = texture(uNoise, vec2(u * .27 + n * .43, t * .13 + n * .7)).b;      // tongues that grow and die
        float tear = texture(uNoise, vec2(u * .62 + n * .27, y * .30 - t * .62)).g;     // quick, stretched, pulling pieces off
        float fine = texture(uNoise, vec2(u * 1.7 + n * .57, y * .62 - t * 1.15)).r;
        float body = 1. - x * x * (1. + .5 * y), tall = (.20 + 1.75 * lick * lick) * (.36 + .80 * uFireLit) * smoothstep(0., .8, body);
        float v = tall * (.35 + .95 * tear + .35 * (fine - .5)) - y * (.86 + .3 * fine);
        float a = smoothstep(0., .24, v) * smoothstep(-.05, .05, y), heat = clamp(v * 1.35 * (.55 + .9 * fine) * (1.15 - .45 * x * x), 0., 1.);
        vec3 k = mix(vec3(.42, .06, .004), vec3(1.05, .30, .03), smoothstep(.0, .22, heat)); k = mix(k, vec3(1.35, .62, .13), smoothstep(.15, .55, heat)); k = mix(k, vec3(1.75, 1.12, .48), smoothstep(.45, .95, heat));
        k = mix(k, vec3(.8, .20, .03), smoothstep(.16, -.02, y) * .75);
        c += k * a * left * (.45 + .55 * heat); left *= 1. - a * (.45 + .2 * heat);
      }
      c *= smoothstep(0., .25, uFire) * mix(vec3(1.), vec3(1.05, .88, .72), smoothstep(.8, .3, uFire));
      frag = uLinear > .5 ? vec4(c * .75, 0.) : vec4((1. - exp(-c * 1.1)) * uFade, (1. - left) * .6 * uFade);
    }`}),c=C(new u(a,s),`hearth`,-15);return c.position.set(0,0,0),c}function k({p:e,w:t,h:n},r,i=14){let a=new f;a.setAttribute(`position`,new l(Float32Array.from({length:i*3},(e,t)=>w(t*3.3)),3));let s=S({uniforms:{...r,uBed:{value:new o(...e,t)},uTall:{value:n}},vertexShader:h+`
    uniform vec4 uBed; uniform float uTall, uFire; out float vA;
    void main(){ float life = 1.5 + position.x * 1.8, k = uTime / life + position.y * 7., turn = floor(k), f = fract(k), a = hash(vec2(turn, position.z * 31.)), b = hash(vec2(turn + 9., position.x * 17.));
      vec3 P = uBed.xyz + vec3((a - .5) * uBed.w * .6, f * (1.5 - .5 * f) * uTall * 1.5, (b - .5) * uBed.w * .25);
      P.x += sin(f * 9. + a * 6.) * .05 * f + sin(f * 23. + b * 6.) * .012; P.z += cos(f * 7. + b * 6.) * .03 * f;
      vA = step(.62, b) * smoothstep(0., .04, f) * smoothstep(1., .35, f) * (.6 + .4 * sin(uTime * 31. + a * 40.)) * min(uFire * 1.4, 1.);
      vec4 c = viewMatrix * uRoom * vec4(P, 1.); gl_Position = projectionMatrix * c; gl_PointSize = clamp(9. / -c.z, 1.6, 7.); }`,fragmentShader:h+`in float vA; out vec4 frag; void main(){ float r = length(gl_PointCoord - .5) * 2.; frag = vec4(vec3(1., .46, .12) * smoothstep(1., .1, r) * 1.5 * vA * uFade, 0.); }`});return C(new m(a,s),`sparks`,-14.9)}function A(e,n){let o=new a,s=[],c=[];for(let e=0;e<2;e++){let t=s.length/3;for(let[t,n]of[[-1,-1],[1,-1],[1,1],[-1,1]])s.push(t,n,1-e);c.push(t,t+1,t+2,t,t+2,t+3)}o.setAttribute(`position`,new r(s,3)),o.setIndex(c),o.setAttribute(`iAt`,new t(new Float32Array(e.flatMap(({p:e,s:t,t:n})=>[...e,n?-t:t])),4));let l=new t(new Float32Array(e.length).fill(1),1);l.setUsage(i),o.setAttribute(`iLit`,l),o.instanceCount=e.length;let d=S({uniforms:n,vertexShader:h+`
    in vec4 iAt; in float iLit; out vec2 vUv; flat out float vHalo, vLit, vPhase; out float vFar;
    void main(){ vUv = position.xy; vHalo = position.z; vLit = iLit; vPhase = iAt.x * 17. + iAt.z * 5.; float size = max(iAt.w, 0.), torch = max(-iAt.w, 0.), tall = .021 * size * (.62 + .38 * iLit);
      vec3 c = iAt.xyz + vec3(0., tall + .002 + .13 * torch, 0.), V = eyeAt() - c; float far = length(V); V /= far; vFar = far;
      vec3 right = normalize(cross(vec3(0., 1., 0.), V)), up = vHalo > .5 ? cross(V, right) : vec3(0., 1., 0.);
      vec2 s = vHalo > .5 ? vec2(.115 * (.7 + .3 * size) + .40 * torch + .012 * far) : vec2(.0115 * size, tall); if (vHalo > .5) c += V * .06;
      gl_Position = projectionMatrix * viewMatrix * uRoom * vec4(c + right * position.x * s.x + up * position.y * s.y, 1.); }`,fragmentShader:h+`
    in vec2 vUv; flat in float vHalo, vLit, vPhase; in float vFar; out vec4 frag; uniform float uFlame;
    void main(){ vec3 c;
      if (vHalo > .5) { float f = max(0., 1. - length(vUv)); f *= f; c = vec3(1., .44, .13) * (f * .045 + f * f * f * .22) * vLit * uFlame; if (uLinear > .5) c = vec3(0.); }
      else { float y = vUv.y * .5 + .5, sway = (sin(uTime * 2.1 + vPhase) * .20 + sin(uTime * 6.7 + vPhase * 3.) * .10 * (2. - vLit)) * y * y, w = 1.62 * sqrt(max(y, 0.)) * pow(max(0., 1. - y), .72) * (1. + .25 * (1. - y)), d = abs(vUv.x - sway) / max(w, .001);
        float a = smoothstep(1., .5, d) * smoothstep(0., .08, y); vec3 hot = mix(vec3(.05, .10, .45), mix(vec3(1., .62, .24), vec3(1., .38, .07), smoothstep(.5, 1., y)), smoothstep(.03, .3, y));
        hot = mix(hot, vec3(1., .86, .58), smoothstep(.85, .1, d) * smoothstep(.16, .42, y) * smoothstep(1.05, .7, y)); c = hot * a * (1.5 + .3 * vLit) * min(uFlame * 1.4, 1.); if (uLinear > .5) c *= 9.; }
      frag = vec4(c * uFade, 0.); }`});return Object.assign(C(new u(o,d),`candles`,-14.8),{lit:l})}function j(e,n){let i=new a;i.setAttribute(`position`,new r([-1,0,0,1,0,0,1,1,0,-1,1,0],3)),i.setIndex([0,1,2,0,2,3]),i.setAttribute(`iAt`,new t(new Float32Array(e.flatMap(({p:e,s:t})=>[...e,t])),4)),i.instanceCount=e.length;let o=S({blendDst:205,blendSrcAlpha:200,blendDstAlpha:201,uniforms:n,vertexShader:h+`
    in vec4 iAt; out vec2 vUv; flat out float vPhase;
    void main(){ vec3 v = eyeAt() - iAt.xyz; v.y = 0.; vec3 right = normalize(cross(vec3(0., 1., 0.), v)); vUv = position.xy; vPhase = fract(iAt.x * 3.7 + iAt.z * 1.3);
      gl_Position = projectionMatrix * viewMatrix * uRoom * vec4(iAt.xyz + (right * position.x * .17 + vec3(0., position.y * .50 - .03, 0.)) * iAt.w, 1.); }`,fragmentShader:h+`
    in vec2 vUv; flat in float vPhase; out vec4 frag; uniform float uFlame;
    void main(){ float y = vUv.y, t = uTime * .85 + vPhase * 37.; vec3 c = vec3(0.); float left = 1.;
      for (int i = 0; i < 2; i++) { float n = float(i) * .37 + vPhase;
        float sway = (texture(uNoise, vec2(n + .1, y * .20 - t * .26)).r - .5) * 1.5 * y, x = (vUv.x - sway) / (.62 - .22 * y);
        float tear = texture(uNoise, vec2(x * .13 + n, y * .34 - t * .62)).g, fine = texture(uNoise, vec2(x * .30 + n * 2., y * .55 - t * 1.05)).b, tall = .55 + .45 * texture(uNoise, vec2(n, t * .21)).a;
        float v = (1. - x * x * (.75 + .9 * y)) * smoothstep(-.02, .12, y) * tall * (.62 + .75 * tear) - y * (.72 + .5 * fine), a = smoothstep(0., .16, v), heat = clamp(v * 1.7, 0., 1.);
        vec3 k = mix(vec3(.50, .07, .005), vec3(1.05, .31, .03), smoothstep(0., .2, heat)); k = mix(k, vec3(1.4, .68, .16), smoothstep(.15, .5, heat)); k = mix(k, vec3(1.8, 1.2, .55), smoothstep(.45, .95, heat));
        c += k * a * left; left *= 1. - a * .6; }
      c *= min(1., .25 + uFlame); frag = uLinear > .5 ? vec4(c * .8, 0.) : vec4((1. - exp(-c * 1.15)) * uFade, (1. - left) * .5 * uFade); }`});return C(new u(i,o),`torches`,-14.85)}function M(t){let n=new Uint8Array(256).fill(160),r=new e(n,8,8);r.magFilter=r.minFilter=s,r.needsUpdate=!0;let i=t.flames,{lo:a,hi:o}=t.box,c=new Float32Array(i.length+1).fill(1),l=t.lights.filter(e=>e.group!==`fire`).map(e=>({...e,of:i.findIndex(({p:t})=>Math.hypot(t[0]-e.p[0],t[1]-e.p[1],t[2]-e.p[2])<.12)})),u=Array.from({length:64},(e,t)=>{let n=a[0]+(t%8+.5)/8*(o[0]-a[0]),r=a[2]+(Math.floor(t/8)+.5)/8*(o[2]-a[2]),s=l.map(e=>({k:e.of<0?i.length:e.of,w:e.w/((e.p[0]-n)**2+(e.p[2]-r)**2+.5)})).sort((e,t)=>t.w-e.w).slice(0,8),c=s.reduce((e,t)=>e+t.w,0)||1;return s.map(e=>[e.k,e.w/c])});return{texture:r,update:(e,t)=>{for(let n=0;n<i.length;n++){let r=i[n].p,a=n*3.1+5,o=Math.max(0,T(e*.21,a)-.62)*2.2;i[n].t?c[n]=1+.2*E(e,a,3)-o*.25:c[n]=Math.max(.25,1+.1*E(e,a,2.2)-o*(.35+.3*T(e*9,a))+.05*T(e*.6+r[0],3)),t.setX(n,c[n])}t.needsUpdate=!0,u.forEach((e,t)=>{let r=+!e.length;for(let[t,n]of e)r+=c[t]*n;n[t*4]=Math.min(255,r*255/1.6)}),r.needsUpdate=!0},now:c}}export{D as a,j as c,y as d,b as f,O as i,E as l,v as m,A as n,C as o,x as p,M as r,k as s,S as t,h as u};