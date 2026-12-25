// Light for a baked room: colour maps plus three-way direction maps, a reflection probe, and live little lights.
export const COMMON = /* glsl */`
precision highp float; precision highp int; precision highp sampler2DArray; precision highp sampler3D;
uniform float uTime, uExposure, uLinear, uHaze; uniform vec3 uWarm, uSky, uHazeColor;
uniform vec4 uFly[6];
uniform sampler2D uFlick;
uniform mat4 uRoom, uUnroom; uniform float uFade; // the room is carried to the reader, so its own space is not the world's
vec3 eyeAt(){ return (uUnroom * vec4(cameraPosition, 1.)).xyz; }
const vec3 TOP = vec3(3.0, 1.5, 0.);
vec3 cube(vec3 c, float top){ return c * c * c * top; }
float hash(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float vnoise(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(hash(i), hash(i+vec2(1,0)), f.x), mix(hash(i+vec2(0,1)), hash(i+vec2(1,1)), f.x), f.y); }
// Every lantern bay breathes on its own.
float flicker(vec3 P){ return texture(uFlick, vec2((-P.z + 2.7) / 21.6, .5 + clamp(P.x / 1.7, -1., 1.) * .25)).r; }
vec3 aces(vec3 x){ return clamp((x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14), 0., 1.); }
`;
export const FRAG = COMMON + /* glsl */`
vec4 finish(vec3 c, float dist, float a){
  if (uLinear > .5) return vec4(c, a);
  c = mix(uHazeColor, c, exp(-dist * uHaze));
  c = aces(c * uExposure);
  c = pow(c, vec3(1. / 2.2)) * uFade + (hash(gl_FragCoord.xy) - .5) / 200.;
  return vec4(c, a);
}
`;
export const SURFACE = /* glsl */`
uniform sampler2DArray uCol, uNrm; uniform samplerCube uEnv; uniform vec3 uEnvAt; uniform float uEnvOn;
const vec3 B0 = vec3(.8164966, 0., .5773503), B1 = vec3(-.4082483, .7071068, .5773503), B2 = vec3(-.4082483, -.7071068, .5773503);
vec3 bump(vec3 N, vec3 P, vec2 uv, vec2 n){
  vec3 dx = dFdx(P), dy = dFdy(P); vec2 ux = dFdx(uv), uy = dFdy(uv);
  vec3 a = cross(dy, N), b = cross(N, dx); vec3 T = a * ux.x + b * uy.x, B = a * ux.y + b * uy.y;
  float s = inversesqrt(max(max(dot(T, T), dot(B, B)), 1e-20));
  float z = sqrt(max(0., 1. - dot(n, n)));
  return normalize(T * s * n.x - B * s * n.y + N * z);
}
// How much of the baked light a tilted surface catches, and where most of it comes from.
void lean(vec3 ts, vec3 r, out float k, out vec3 L){
  vec3 w = max(vec3(dot(ts, B0), dot(ts, B1), dot(ts, B2)), 0.); w *= w; w /= w.x + w.y + w.z + 1e-4;
  k = dot(w, r) * 3.; L = normalize(B0 * r.x + B1 * r.y + B2 * r.z + vec3(0., 0., 1e-3));
}
float glint(vec3 N, vec3 L, vec3 V, float rough){
  vec3 H = normalize(L + V); float a = rough * rough, d = max(dot(N, H), 0.); d = d * d * (a * a - 1.) + 1.;
  return a * a / (4. * d * d) / max(.12, dot(L, H) * dot(L, H)) * .055;
}
vec3 mirror(vec3 P, vec3 R, float rough){
  vec3 lo = (vec3(-4.8, 0., -17.6) - P) / R, hi = (vec3(4.8, 7.2, 5.6) - P) / R, m = max(lo, hi);
  vec3 d = P + R * max(.01, min(m.x, min(m.y, m.z))) - uEnvAt;
  return textureLod(uEnv, d, rough * 7.5).rgb;
}
vec3 fresnel(vec3 f0, float rough, float nv){ return f0 + (max(vec3(1. - rough), f0) - f0) * pow(1. - nv, 5.) * (1. - rough * .6); }
vec3 flies(vec3 P, vec3 N){
  vec3 c = vec3(0.);
  for (int i = 0; i < 6; i++){ vec3 d = uFly[i].xyz - P; float q = dot(d, d); c += vec3(.62, 1., .22) * uFly[i].w * (max(dot(N, d), 0.) + .06) / (sqrt(q) * (q + .012)); }
  return c;
}
`;
export const PROBE = /* glsl */`
uniform sampler3D uProbe0, uProbe1;
vec3 probe(sampler3D t, vec3 P, vec3 N, float top){
  vec3 b = vec3(P.x, -P.z, P.y), n = vec3(N.x, -N.z, N.y), u = clamp((b - vec3(-4.5, -5., .3)) / vec3(9., 22., 7.2), 0., 1.);
  vec3 q = (u * vec3(9., 22., 8.) + .5) / vec3(10., 23., 54.); vec3 s = n * n;
  vec3 f = vec3(n.x < 0. ? 1. : 0., n.y < 0. ? 3. : 2., n.z < 0. ? 5. : 4.) / 6.;
  return cube(texture(t, q + vec3(0, 0, f.x)).rgb, top) * s.x + cube(texture(t, q + vec3(0, 0, f.y)).rgb, top) * s.y + cube(texture(t, q + vec3(0, 0, f.z)).rgb, top) * s.z;
}
`;
