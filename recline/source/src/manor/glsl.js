// The manor's shader. Light painted ahead of time on real shapes; gleam, reflections, haze and fire worked out live.
// Everything that lights the room is in the room's own space: x right, y up, the hearth at -z.
export const COMMON = /* glsl */`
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
`;

export const FINISH = /* glsl */`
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
`;

// What both halves of the shader need to unpack painted light.
export const UNPACK = /* glsl */`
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
`;

export const SURFACE = /* glsl */`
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
`;

// Compiled several ways: MAP or VERT (where the light is kept), FLOOR, MIRROR, SPECIAL (wax, lampshades, embers),
// LITE (when the headset can't keep up), CAPTURE (for the pictures that shiny things reflect).
export const VERTEX = COMMON + UNPACK + /* glsl */`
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
}`;

// People: each one mesh hung on its bones, lit by what little cubes caught along the way they walk. The rest is FRAGMENT.
export const FIGURE = COMMON + /* glsl */`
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
}`;

export const FRAGMENT = COMMON + UNPACK + FINISH + SURFACE + /* glsl */`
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
}`;

// Crystal and cut glass: added on top, every facet flashing when it lines up with a flame.
export const GLASS = COMMON + UNPACK + SURFACE + /* glsl */`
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
}`;
