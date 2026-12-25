import{A as e,At as t,B as n,Bt as r,C as i,D as a,E as o,Et as s,F,G as l,J,Mt as d,P,T,a as m,b,f,g,h,k,o as v,r as ee,t as te,vt as x,y,z,zt as w}from"./three.module-DaswURzV.js";import{t as p}from"./KTX2Loader-DSOZ0ang.js";import{r as ne}from"./photo-place-XCmYplVg.js";var E=`
precision highp float; precision highp int; precision highp sampler2DArray;
uniform float uTime, uExposure, uFade, uLinear;
uniform mat4 uRoom, uUnroom;
uniform vec3 uFireTint, uCandle, uSky, uSun, uSunDir, uFireAt, uHaze;
uniform float uFireLit, uFog, uAir, uBeam;
uniform vec4 uBeamY; uniform vec3 uBeamA, uBeamB; // where the sunlit windows begin and end
uniform sampler2D uFlick, uNoise;
const vec3 FLAME = vec3(1., .40, .10);
vec3 eyeAt(){ return (uUnroom * vec4(cameraPosition, 1.)).xyz; }
float hash(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
// Every corner of the room breathes with the candles that light it.
float flicker(vec3 P){ return texture(uFlick, vec2(P.x / 9.4 + .5, (P.z + 5.6) / 11.)).r * 1.6; }
// Bright light is eased off by brightness first, not channel by channel, so that firelight stays amber instead of going yellow.
vec3 aces(vec3 x){ float l = max(dot(x, vec3(.3, .5, .2)), .3) - .3; x *= (.3 + l / (1. + l * 1.35)) / (.3 + l); return clamp((x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14), 0., 1.); }
`,D=`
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
`,O=`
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
  R += vec3(1e-4); vec3 m = max((vec3(-4.75, 0., -5.65) - P) / R, (vec3(4.75, 5., 5.45) - P) / R);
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
`,S=E+D+`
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
}`,re=E+D+`
// Firelight and moonlight hanging in the air between the eye and what it sees, both solved exactly along the line of sight.
vec3 air(vec3 E, vec3 d, float far){
  vec3 q = E - uFireAt; float b = dot(d, q), s = inversesqrt(max(dot(q, q) - b * b, .03));
  vec3 c = FLAME * uFireLit * uAir * s * (atan((far + b) * s) - atan(b * s));
  if (uBeam > 0.) {
    vec2 k = uSunDir.yz / uSunDir.x, o = E.yz + (4.7 - E.x) * k, v = d.yz - d.x * k;
    v += vec2(v.x < 0. ? -1e-4 : 1e-4, v.y < 0. ? -1e-4 : 1e-4);
    vec2 y = (uBeamY.xy - o.x) / v.x; vec3 a = (uBeamA - o.y) / v.y, z = (uBeamB - o.y) / v.y;
    vec3 t0 = max(max(min(a, z), vec3(min(y.x, y.y))), vec3(0.)), t1 = min(min(max(a, z), vec3(max(y.x, y.y))), vec3(far));
    vec3 len = max(t1 - t0, 0.), deep = clamp(4.7 - (E.x + d.x * (t0 + t1) * .5), 0., 12.);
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
`+O+`
in vec3 vP, vN; in vec2 vUv; in vec4 vTint; flat in vec4 vMat; out vec4 frag;
uniform vec3 uTop; uniform float uEmber;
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
void main(){
  vec3 uvw = vec3(vUv, floor(vMat.x + .5));
  vec3 albedo = colour(texture(uCol, uvw).rgb) * vTint.rgb * vTint.rgb * 2.; vec4 q = texture(uNrm, uvw);
  float metal = max(q.a, vMat.y), sheen = vMat.z, code = floor(vMat.w + .5), ao = 1.;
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
  fire *= uFireTint * uFireLit; candle *= uCandle; sky *= uSky; vec3 day = uSun * sun;
#ifdef SPECIAL
  if (code == 3.) fire *= vec3(.22, .13, .08); // the logs burn from within; what falls on them from outside is little
#endif
  fire /= 1. + dot(fire, vec3(.35, .35, .1)); candle /= 1. + dot(candle, vec3(.14, .14, .04)); // right beside a flame the eye would adapt

#ifdef SPECIAL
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
  vec3 f0 = mix(vec3(.045), albedo, metal);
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
  else if (code == 3.) { // embers: slow heat crawling through the cracks
    vec2 p = vP.xz * 5.3 + vP.y * vec2(3.9, -4.7); vec4 n = texture(uNoise, p + vec2(uTime * .005, -uTime * .003)), m = texture(uNoise, p * 2.3 - uTime * .009);
    float crack = 1. - abs(n.r + m.g - 1.) * 5., deep = clamp(vGlow.x, 0., 1.), breath = .55 + .45 * m.b + .25 * (uFireLit - 1.);
    float hot = clamp(max(crack * .55, (n.b - .42) * 2.4) + deep * 1.1 - .55, 0., 1.) * breath; hot *= hot;
    seen += mix(vec3(.9, .045, .002), vec3(1.1, .30, .035), smoothstep(.15, .8, hot)) * hot * uEmber * .13;
  }
#endif

#ifdef CAPTURE
  frag = vec4(seen, dist);
#else
  frag = finish(seen, E, -V, dist);
#endif
}`,ie=E+D+O+`
in vec3 vP, vN; in vec2 vUv; in vec4 vTint; flat in vec4 vMat; in vec4 vFire, vCandle, vSky; in vec3 vLc, vLs; out vec4 frag;
uniform vec4 uNear[8];
void main(){
  if (uLinear > .5) { frag = vec4((vFire.rgb * uFireTint * uFireLit + vCandle.rgb * uCandle) * .2, 0.); return; }
  vec3 E = eyeAt(), V = normalize(E - vP), F = normalize(cross(dFdx(vP), dFdy(vP))); if (dot(F, V) < 0.) F = -F;
  vec3 G = normalize(vN), N = normalize(mix(G, F, .75)); float nv = max(dot(N, V), 0.);
  vec3 R = reflect(-V, N), T = refract(-V, N, .66); T = reflect(T, normalize(F + .55 * sin(F.yzx * 37.))); // in, off a back facet, and out
  vec3 light = vCandle.rgb * uCandle + vFire.rgb * uFireTint * uFireLit + vSky.rgb * uSky;
  vec3 c = around(vP, R, .08) * (.05 + .95 * pow(1. - nv, 5.)) + around(vP, T, .2) * vec3(.20, .19, .17) + light * .018;
  vec3 spread = normalize(cross(F, V) + 1e-4) * .015, s = vec3(0.);
  for (int i = 0; i < 8; i++) {
    vec3 L = uNear[i].xyz - vP; float q = inversesqrt(dot(L, L)); L *= q;
    vec3 d = vec3(dot(T + spread, L), dot(T, L), dot(T - spread, L)) / 1.0003; float m = max(dot(R, L), 0.);
    s += (exp2((d - 1.) * 420.) * 2.2 + exp2((m - 1.) * 900.) * 1.4) * uNear[i].w;
  }
  c = (c + s * uCandle * vec3(1., .74, .46)) * vTint.rgb * vTint.rgb * 2.;
  frag = vec4(pow(aces(c * uExposure), vec3(1. / 2.2)) * uFade * .85, 0.);
}`,A={pos:[`position`,Float32Array,3,!1],nor:[`normal`,Int8Array,4,!0],uv:[`uv`,Float32Array,2,!1],tint:[`tint`,Uint8Array,4,!0],mat:[`mat`,Uint8Array,4,!0],lm:[`lm`,Uint16Array,2,!0],l0:[`l0`,Uint8Array,4,!0],l1:[`l1`,Uint8Array,4,!0],l2:[`l2`,Uint8Array,4,!0],dir:[`dir`,Uint8Array,4,!0],glow:[`glow`,Float32Array,2,!1]};async function ae(e,t){let n=async(e,n=`arrayBuffer`)=>{let r=await fetch(t+e);if(!r.ok)throw Error(`${e}: ${r.status}`);return r[n]()},r=async e=>{let t=await createImageBitmap(await n(e,`blob`),{premultiplyAlpha:`none`,colorSpaceConversion:`none`}),r=new d(t);return r.flipY=!1,r.generateMipmaps=!1,r.minFilter=P,r.needsUpdate=!0,r},i=await n(`scene.json`,`json`),a=i.layers,o=new p().detectSupport(e),s=async e=>{let n=await Promise.all(Array.from({length:a},(n,r)=>o.loadAsync(`${t}tex/${e}_${String(r).padStart(2,`0`)}.ktx2`))),r=n[0].mipmaps.map((e,t)=>{let r=e.data.byteLength,i=new Uint8Array(r*a);return n.forEach((e,n)=>{let a=e.mipmaps[t].data;i.set(new Uint8Array(a.buffer,a.byteOffset,r),n*r)}),{data:i,width:e.width,height:e.height}}),i=new f(r,n[0].image.width,n[0].image.height,a,n[0].format,n[0].type);return i.wrapS=i.wrapT=x,i.minFilter=F,i.magFilter=P,i.anisotropy=4,i.needsUpdate=!0,n.forEach(e=>e.dispose()),i},[l,J,T,m,b,g,h,k]=await Promise.all([(async e=>new Response(new Blob([await n(e)]).stream().pipeThrough(new DecompressionStream(`gzip`))).arrayBuffer())(`geo.pack`),r(`lm_fire.webp`),r(`lm_candle.webp`),r(`lm_sky.webp`),r(`ld_candle.webp`),r(`ld_sky.webp`),s(`a`),s(`n`)]);return o.dispose(),{meta:i,light:{lf:J,lc:T,ls:m,dc:b,ds:g},col:h,nrm:k,parts:function(e,t){let n=[],r={};for(let i of e.chunks){let e={};for(let[n,r]of Object.entries(i.attrs)){let[,a,o]=A[n];e[n]=new a(t,r,i.verts*o)}let a=new Uint32Array(t,i.index,i.count);if(i.kind!==`glass`){let t=[],n={};for(let r=0;r<a.length;r+=3){let i=a[r],o=e.mat[i*4+3],s=o===4?`floor`:o===6||o===5&&Math.abs(e.nor[i*4+1])<40?`mirror`:o>=1&&o<=3?`special`:null;(s?n[s]??=[]:t).push(a[r],a[r+1],a[r+2])}for(let[t,a]of Object.entries(n))(r[`${i.kind} ${t}`]??=[]).push({a:e,list:a});t.length<a.length&&(a=Uint32Array.from(t))}a.length&&n.push({kind:i.kind,as:null,group:i.group,geometry:N(e,a)})}for(let[t,i]of Object.entries(r)){let[r,a]=t.split(` `),{a:o,index:s}=j(i);a===`special`&&(o.glow=M(e,o)),n.push({kind:r,as:a,group:a,geometry:N(o,s)})}return n}(i,l)}}function j(e){let t=e.map(({list:e})=>{let t=new Map;for(let n of e)t.has(n)||t.set(n,t.size);return t}),n=t.reduce((e,t)=>e+t.size,0),r={};for(let i of Object.keys(e[0].a)){let[,a,o]=A[i];r[i]=new a(n*o);let s=0;e.forEach(({a:e},n)=>{for(let[a,F]of t[n])for(let t=0;t<o;t++)r[i][(s+F)*o+t]=e[i][a*o+t];s+=t[n].size})}let i=new Uint32Array(e.reduce((e,t)=>e+t.list.length,0)),a=0,o=0;return e.forEach(({list:e},n)=>{for(let r of e)i[o++]=a+t[n].get(r);a+=t[n].size}),{a:r,index:i}}function M(e,{pos:t,mat:n,tint:r}){let i=t.length/3,a=new Float32Array(i*2),o=e.fire;for(let s=0;s<i;s++){let[i,F,l]=[t[s*3],t[s*3+1],t[s*3+2]],J=n[s*4+3];if(J===1){let t=0;for(let{p:n,s:r}of e.flames){let e=Math.hypot(i-n[0],l-n[2]),a=Math.max(0,n[1]-F);e<.09&&a<.4&&(t=Math.max(t,Math.exp(-a/(.028*r))+.12*Math.exp(-a/.12)))}a[s*2]=t}else J===2?a[s*2]=e.emit?.[r[s*4+3]]??1:a[s*2]=Math.max(0,1-Math.hypot((i-o.p[0])/o.w,(l-o.p[2])/o.w)*1.7)-Math.max(0,F-o.p[1])/o.h*1.2}return a}function N(e,n){let r=new v;for(let[t,n]of Object.entries(e)){let[e,,i,a]=A[t];r.setAttribute(e,new m(n,i,a))}r.setIndex(new m(n,1));let i=new ee,a=new w;for(let t of n)i.expandByPoint(a.fromArray(e.pos,t*3));return r.boundingBox=i,r.boundingSphere=i.getBoundingSphere(new t),r}var _=e=>new s({glslVersion:T,depthWrite:!1,blending:5,blendSrc:201,blendDst:201,...e}),c=(e,t,n)=>(e.frustumCulled=!1,e.name=t,e.renderOrder=n,e),I=e=>{let t=Math.sin(e*127.1+311.7)*43758.5453;return t-Math.floor(t)},L=(e,t)=>{let n=Math.floor(e),r=e-n,i=r*r*(3-2*r);return(I(n+t*57)*(1-i)+I(n+1+t*57)*i)*2-1},R=(e,t,n=1)=>{let r=0,i=.55,a=.45*n;for(let n=0;n<6;n++)r+=i*L(e*a,t+n*3.7),i*=.72,a*=2.13;return r*.75};function oe(e=128){let t=new Uint8Array(e*e*4);for(let n=0;n<4;n++){let r=new Float32Array(e*e),i=9,a=-9;for(let t=0;t<e;t++)for(let o=0;o<e;o++){let s=0;for(let r=0,i=n===3?16:4,a=1;r<4;r++,i*=2,a*=.52){let F=o/e*i,l=t/e*i,J=Math.floor(F),d=Math.floor(l),P=F-J,T=l-d,m=(e,t)=>{let a=I((J+e)%i*7.3+(d+t)%i*131.9+r*977+n*3571)*Math.PI*2;return Math.cos(a)*(P-e)+Math.sin(a)*(T-t)},b=P*P*P*(P*(P*6-15)+10),f=T*T*T*(T*(T*6-15)+10);s+=a*((m(0,0)*(1-b)+m(1,0)*b)*(1-f)+(m(0,1)*(1-b)+m(1,1)*b)*f)}r[t*e+o]=s,i=Math.min(i,s),a=Math.max(a,s)}for(let o=0;o<e*e;o++)t[o*4+n]=(r[o]-i)/(a-i)*255}let n=new y(t,e,e);return n.wrapS=n.wrapT=x,n.magFilter=P,n.minFilter=F,n.generateMipmaps=!0,n.needsUpdate=!0,n}function se({p:e,w:t,h:a},o){let s=new v;s.setAttribute(`position`,new i([-1,0,0,1,0,0,1,1,0,-1,1,0],3)),s.setIndex([0,1,2,0,2,3]);let F=_({blendDst:205,blendSrcAlpha:200,blendDstAlpha:201,defines:{SHEETS:4},uniforms:{...o,uBed:{value:new r(...e,t)},uTall:{value:a}},vertexShader:E+`
    uniform vec4 uBed; uniform float uTall; out vec3 vP; flat out vec3 vRight;
    void main(){ vec3 v = eyeAt() - uBed.xyz; v.y = 0.; v = normalize(v); vRight = normalize(cross(vec3(0., 1., 0.), v));
      vP = uBed.xyz + vRight * position.x * uBed.w * .72 + vec3(0., position.y * uTall * 1.5 - .03, 0.);
      gl_Position = projectionMatrix * viewMatrix * uRoom * vec4(vP, 1.); }`,fragmentShader:E+`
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
    }`}),l=c(new n(s,F),`hearth`,-15);return l.position.set(0,0,0),l}function ce({p:e,w:t,h:n},i,a=14){let o=new v;o.setAttribute(`position`,new m(Float32Array.from({length:a*3},(e,t)=>I(t*3.3)),3));let s=_({uniforms:{...i,uBed:{value:new r(...e,t)},uTall:{value:n}},vertexShader:E+`
    uniform vec4 uBed; uniform float uTall, uFire; out float vA;
    void main(){ float life = 1.5 + position.x * 1.8, k = uTime / life + position.y * 7., turn = floor(k), f = fract(k), a = hash(vec2(turn, position.z * 31.)), b = hash(vec2(turn + 9., position.x * 17.));
      vec3 P = uBed.xyz + vec3((a - .5) * uBed.w * .6, f * (1.5 - .5 * f) * uTall * 1.5, (b - .5) * uBed.w * .25);
      P.x += sin(f * 9. + a * 6.) * .05 * f + sin(f * 23. + b * 6.) * .012; P.z += cos(f * 7. + b * 6.) * .03 * f;
      vA = step(.62, b) * smoothstep(0., .04, f) * smoothstep(1., .35, f) * (.6 + .4 * sin(uTime * 31. + a * 40.)) * min(uFire * 1.4, 1.);
      vec4 c = viewMatrix * uRoom * vec4(P, 1.); gl_Position = projectionMatrix * c; gl_PointSize = clamp(9. / -c.z, 1.6, 7.); }`,fragmentShader:E+`in float vA; out vec4 frag; void main(){ float r = length(gl_PointCoord - .5) * 2.; frag = vec4(vec3(1., .46, .12) * smoothstep(1., .1, r) * 1.5 * vA * uFade, 0.); }`});return c(new J(o,s),`sparks`,-14.9)}var le=`
uniform float uNight, uLinear, uExposure; uniform vec3 uSunDir, uEnvAt; uniform samplerCube uEnv; varying vec3 vIn;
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
`,ue=`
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
  vec3 R = reflect(ray, vIn) + vec3(tilt.x, tilt.y, tilt.x) * 1.5, m = max((vec3(-4.75, 0., -5.65) - vLocal) / R, (vec3(4.75, 5., 5.45) - vLocal) / R);
  float nv = abs(dot(ray, vIn)); vec3 room = textureLod(uEnv, vLocal + R * max(.01, min(m.x, min(m.y, m.z))) - uEnvAt, 0.).rgb;
  c += room * uExposure * (.05 + .95 * pow(1. - nv, 5.));
  gl_FragColor = vec4(pow(tone(c), vec3(1. / 2.2)) * uFade + (h2(gl_FragCoord.xy) - .5) / 200., 1.);
}`;function de(e,t=360){let n=new v;return n.setAttribute(`position`,new m(Float32Array.from({length:t*3},(e,t)=>{let n=Math.sin(t*91.7)*47453.5453;return n-Math.floor(n)}),3)),c(new J(n,_({uniforms:e,vertexShader:E+`
    out vec3 vC; void main(){ vec3 q = fract(position + vec3(sin(uTime * .05 + position.y * 40.) * .03, -uTime * .003 * (.4 + position.x), cos(uTime * .04 + position.x * 50.) * .02)), P = vec3(q.x * 9. - 4.5, q.y * 3.8 + .1, q.z * 10.4 - 5.4);
      vec4 c = viewMatrix * uRoom * vec4(P, 1.); float z = -c.z, tw = sin(uTime * .8 + position.z * 90.); vec2 o = P.yz + (4.7 - P.x) * uSunDir.yz / uSunDir.x; vec3 i = step(uBeamA, vec3(o.y)) * step(vec3(o.y), uBeamB);
      float lit = step(uBeamY.x, o.x) * step(o.x, uBeamY.y) * (i.x + i.y + i.z) * step(.0001, uBeam); vec3 f = P - uFireAt;
      vC = (uSun * lit * .30 + FLAME * uFireLit * .02 / (dot(f, f) + .4)) * smoothstep(.25, .8, z) * smoothstep(9., 3., z) * (.35 + .65 * tw * tw); gl_Position = projectionMatrix * c; gl_PointSize = clamp(5. / z, 1.5, 6.); }`,fragmentShader:E+`in vec3 vC; out vec4 frag; void main(){ float r = length(gl_PointCoord - .5) * 2.; frag = vec4(vC * smoothstep(1., .2, r) * uFade, 0.); }`})),`dust`,-14.7)}var C=new z,B=async(e,t)=>{let n=new l;e.extensions.has(`KHR_parallel_shader_compile`)?await e.compileAsync(t,n):e.compile(t,n)};async function V(t,l,J){let{meta:d,light:m,col:f,nrm:ee,parts:x}=await ae(t,l),p=function(e){let t=new Uint8Array(256).fill(160),n=new y(t,8,8);n.magFilter=n.minFilter=P,n.needsUpdate=!0;let r=e.flames,i=new Float32Array(r.length+1).fill(1),a=e.lights.filter(e=>e.group!==`fire`).map(e=>({...e,of:r.findIndex(({p:t})=>Math.hypot(t[0]-e.p[0],t[1]-e.p[1],t[2]-e.p[2])<.12)})),o=Array.from({length:64},(e,t)=>{let n=(t%8+.5)/8*9.4-4.7,i=(Math.floor(t/8)+.5)/8*11-5.6,o=a.map(e=>({k:e.of<0?r.length:e.of,w:e.w/((e.p[0]-n)**2+(e.p[2]-i)**2+.5)})).sort((e,t)=>t.w-e.w).slice(0,8),s=o.reduce((e,t)=>e+t.w,0)||1;return o.map(e=>[e.k,e.w/s])});return{texture:n,update:(e,a)=>{for(let t=0;t<r.length;t++){let n=r[t].p,o=t*3.1+5,s=Math.max(0,L(e*.21,o)-.62)*2.2;i[t]=Math.max(.25,1+.1*R(e,o,2.2)-s*(.35+.3*L(e*9,o))+.05*L(e*.6+n[0],3)),a.setX(t,i[t])}a.needsUpdate=!0,o.forEach((e,n)=>{let r=+!e.length;for(let[t,n]of e)r+=i[t]*n;t[n*4]=Math.min(255,r*255/1.6)}),n.needsUpdate=!0},now:i}}(d),D=(...e)=>({value:new w(...e)}),O=(e=0)=>({value:e}),A=e=>new te(e,{type:a,generateMipmaps:!0,minFilter:F}),{fire:j}=d,M=new w(j.p[0],j.p[1]+j.h*.38,j.p[2]),N={uTime:O(),uExposure:O(1),uFade:O(),uLinear:O(),uRoom:{value:new z},uUnroom:{value:new z},uFireTint:D(1,1,1),uCandle:D(1,1,1),uSky:D(),uSun:D(),uSunDir:D(...d.sun??[.8,.55,-.25]),uFireAt:{value:M.clone()},uHaze:D(),uFire:O(1),uFireLit:O(1),uFlame:O(1),uEmber:O(1),uFog:O(),uAir:O(),uBeam:O(),...function(e){let t=[],n=9,i=0;for(let r of e){if(Math.min(...r.map(e=>e[0]))<4)continue;let e=r.map(e=>e[2]),a=t.find(t=>Math.min(...e)<t[1]+.35&&Math.max(...e)>t[0]-.35);a?(a[0]=Math.min(a[0],...e),a[1]=Math.max(a[1],...e)):t.push([Math.min(...e),Math.max(...e)]),n=Math.min(n,...r.map(e=>e[1])),i=Math.max(i,...r.map(e=>e[1]))}let a=e=>({value:new w(...[0,1,2].map(n=>t[n]?.[e]??99))});return{uBeamY:{value:new r(n,i,0,0)},uBeamA:a(0),uBeamB:a(1)}}(d.panes),uFlick:{value:p.texture},uNoise:{value:oe()},uCol:{value:f},uNrm:{value:ee},uLf:{value:m.lf},uLc:{value:m.lc},uLs:{value:m.ls},uDc:{value:m.dc},uDs:{value:m.ds},uTop:D(d.top.fire,d.top.candle,d.top.sky),uEnvLit:O(4),uEnv:{value:null},uEnvAt:D(),uUnder:{value:null},uUnderAt:D(),uBehind:{value:null},uBehindAt:D(),uCut:{value:new r}};N.uSunDir.value.normalize();let I=new o,V=new Map,H=(e,t,n)=>{let r=[e,t,n].join();if(!V.has(r)){let i={[e.toUpperCase()]:1};t&&(n!==`CAPTURE`||t===`special`)&&(i[t.toUpperCase()]=1),n&&(i[n]=1),V.set(r,new s({glslVersion:T,uniforms:N,defines:i,vertexShader:S,fragmentShader:re}))}return V.get(r)},U=[],W=[];for(let{kind:e,as:t,geometry:i,group:a}of x){let o;if(e===`glass`){let e=i.boundingSphere.center,t=[...d.flames].sort((t,n)=>e.distanceToSquared(new w(...t.p))-e.distanceToSquared(new w(...n.p))).slice(0,8),a={value:Array.from({length:8},(e,n)=>t[n]?new r(t[n].p[0],t[n].p[1]+.025,t[n].p[2],1):new r(0,9,0,0))};o=new n(i,new s({glslVersion:T,uniforms:{...N,uNear:a},defines:{VERT:1},vertexShader:S,fragmentShader:ie,depthWrite:!1,blending:5,blendSrc:201,blendDst:201})),o.renderOrder=-16,o.userData.near=t.map(e=>d.flames.indexOf(e)),W.push(o)}else o=new n(i,H(e,t)),o.userData={kind:e,as:t},U.push(o);o.name=`${a??``} ${e}${t?` ${t}`:``}`,I.add(o)}let et=function(e,t,r){let a=[],o=[],F=[];for(let t of e){let e=t.map(e=>new w(...e)),n=new w().crossVectors(e[1].clone().sub(e[0]),e[2].clone().sub(e[0])).setY(0).normalize();n.dot(e[0].clone().setY(0))>0&&n.negate();let r=a.length/3;for(let t of e)a.push(t.x,t.y,t.z),o.push(n.x,n.y,n.z);F.push(r,r+1,r+2,r,r+2,r+3)}let l=new v;l.setAttribute(`position`,new i(a,3)),l.setAttribute(`normal`,new i(o,3)),l.setIndex(F);let{uRoom:J,uUnroom:d,uFade:P,uLinear:T,uSunDir:m,uEnv:b,uEnvAt:f,uExposure:g}=t;return c(new n(l,new s({side:2,uniforms:{...r,uRoom:J,uUnroom:d,uFade:P,uLinear:T,uSunDir:m,uEnv:b,uEnvAt:f,uExposure:g},vertexShader:`
      varying vec2 vUv; varying vec3 vLocal, vRay, vIn; uniform mat4 uRoom, uUnroom;
      void main(){
        vLocal = position; vIn = normal; vUv = vec2(dot(position, vec3(-normal.z, 0., normal.x)), position.y);
        vRay = position - (uUnroom * vec4(cameraPosition, 1.)).xyz;
        gl_Position = projectionMatrix * viewMatrix * uRoom * vec4(position, 1.);
      }`,fragmentShader:`${ne}${le}${ue}`})),`panes`,-18)}(d.panes,N,J),G=se(j,N),K=ce(j,N),q=function(t,r){let a=new e,o=[],s=[];for(let e=0;e<2;e++){let t=o.length/3;for(let[t,n]of[[-1,-1],[1,-1],[1,1],[-1,1]])o.push(t,n,1-e);s.push(t,t+1,t+2,t,t+2,t+3)}a.setAttribute(`position`,new i(o,3)),a.setIndex(s),a.setAttribute(`iAt`,new k(new Float32Array(t.flatMap(({p:e,s:t})=>[...e,t])),4));let F=new k(new Float32Array(t.length).fill(1),1);F.setUsage(b),a.setAttribute(`iLit`,F),a.instanceCount=t.length;let l=_({uniforms:r,vertexShader:E+`
    in vec4 iAt; in float iLit; out vec2 vUv; flat out float vHalo, vLit, vPhase; out float vFar;
    void main(){ vUv = position.xy; vHalo = position.z; vLit = iLit; vPhase = iAt.x * 17. + iAt.z * 5.; float tall = .021 * iAt.w * (.62 + .38 * iLit);
      vec3 c = iAt.xyz + vec3(0., tall + .002, 0.), V = eyeAt() - c; float far = length(V); V /= far; vFar = far;
      vec3 right = normalize(cross(vec3(0., 1., 0.), V)), up = vHalo > .5 ? cross(V, right) : vec3(0., 1., 0.);
      vec2 s = vHalo > .5 ? vec2(.115 * (.7 + .3 * iAt.w) + .012 * far) : vec2(.0115 * iAt.w, tall); if (vHalo > .5) c += V * .06;
      gl_Position = projectionMatrix * viewMatrix * uRoom * vec4(c + right * position.x * s.x + up * position.y * s.y, 1.); }`,fragmentShader:E+`
    in vec2 vUv; flat in float vHalo, vLit, vPhase; in float vFar; out vec4 frag; uniform float uFlame;
    void main(){ vec3 c;
      if (vHalo > .5) { float f = max(0., 1. - length(vUv)); f *= f; c = vec3(1., .44, .13) * (f * .045 + f * f * f * .22) * vLit * uFlame; if (uLinear > .5) c = vec3(0.); }
      else { float y = vUv.y * .5 + .5, sway = (sin(uTime * 2.1 + vPhase) * .20 + sin(uTime * 6.7 + vPhase * 3.) * .10 * (2. - vLit)) * y * y, w = 1.62 * sqrt(max(y, 0.)) * pow(max(0., 1. - y), .72) * (1. + .25 * (1. - y)), d = abs(vUv.x - sway) / max(w, .001);
        float a = smoothstep(1., .5, d) * smoothstep(0., .08, y); vec3 hot = mix(vec3(.05, .10, .45), mix(vec3(1., .62, .24), vec3(1., .38, .07), smoothstep(.5, 1., y)), smoothstep(.03, .3, y));
        hot = mix(hot, vec3(1., .86, .58), smoothstep(.85, .1, d) * smoothstep(.16, .42, y) * smoothstep(1.05, .7, y)); c = hot * a * (1.5 + .3 * vLit) * min(uFlame * 1.4, 1.); if (uLinear > .5) c *= 9.; }
      frag = vec4(c * uFade, 0.); }`});return Object.assign(c(new n(a,l),`candles`,-14.8),{lit:F})}(d.flames,N),u=de(N);I.add(et,G,K,q,u);let tt=new w,nt=e=>{let t=t=>{let{position:n}=t.geometry.attributes,r=t.geometry.index.array,i=0,a=Math.max(3,Math.floor(r.length/600)),o=0;for(let t=0;t<r.length;t+=a)i+=tt.fromBufferAttribute(n,r[t]).distanceTo(e),o++;return i/o+(t.userData.as===`floor`?3:0)+(/room|shell|wall/.test(t.name)?6:0)};[...U].map(e=>[t(e),e]).sort((e,t)=>e[0]-t[0]).forEach(([,e],t)=>{e.renderOrder=-20+t*.015})},Y=U.find(e=>e.userData.as===`mirror`),X={uEnv:A(256),uUnder:A(512),uBehind:Y&&A(512)},rt=new g;for(let e of Object.keys(X))N[e].value=X[e]?.texture??rt;let Z=Object.fromEntries(Object.entries(X).filter(([,e])=>e).map(([e,t])=>[e,new h(.05,60,t)])),Q;if(Y){let{normal:e,position:t}=Y.geometry.attributes,n=Math.abs(e.getX(0))>.6?0:2;Q={a:n,s:Math.sign(e.getComponent(0,n)),at:t.getComponent(0,n)}}let it=e=>I.traverse(t=>t.matrixWorld.copy(e)),at=(e,n)=>{let r=N[`${e}At`].value.copy(n),i=[u,K],{uRoom:a,uUnroom:o,uFade:s,uLinear:F,uCut:l,uFireLit:J,uFire:d}=N;if(l.value.set(0,1,0,-9),e===`uUnder`&&(r.y=-n.y,l.value.w=.002,i.push(...U.filter(e=>e.userData.as===`floor`))),e===`uBehind`){let{a:e,s:t,at:a}=Q;r.setComponent(e,2*a-n.getComponent(e)),l.value.set(0,0,0,t*a+.004).setComponent(e,t),i.push(Y)}let P=i.map(e=>e.visible);i.forEach(e=>{e.visible=!1});for(let e of U)e.material=H(e.userData.kind,e.userData.as,`CAPTURE`);let T=[a.value,o.value,s.value,J.value],m=Object.keys(X).map(e=>N[e].value);for(let e of Object.keys(X))N[e].value=rt;a.value=o.value=C,s.value=1,F.value=1,J.value=d.value;let b=t.xr.enabled;t.xr.enabled=!1;let f=I.matrixWorldAutoUpdate,g=I.matrixWorld.clone();I.matrixWorldAutoUpdate=!1,it(C),Z[e].position.copy(r),Z[e].update(t,I),it(g),I.matrixWorldAutoUpdate=f,t.xr.enabled=b,[a.value,o.value,s.value,J.value]=T,F.value=0,Object.keys(X).forEach((e,t)=>{N[e].value=m[t]}),i.forEach((e,t)=>{e.visible=P[t]}),st()},ot=``,st=()=>{for(let e of U)e.material=H(e.userData.kind,e.userData.as,ot)},$=[],ct=new w;return await B(t,I),{group:I,uniforms:N,update:e=>{let t=N;t.uTime.value=e;let n=R(e,1,1.5);t.uFireLit.value=t.uFire.value*Math.max(.55,1+.17*n),t.uFireAt.value.set(M.x+.09*R(e,11,1.2),M.y+.05*n,M.z+.03*R(e,23)),p.update(e,q.lit);for(let e of W)e.userData.near.forEach((t,n)=>{e.material.uniforms.uNear.value[n].w=p.now[t]})},reflectFrom:e=>{ct.copy(e),nt(e),$=Object.keys(Z).filter(t=>t!==`uBehind`||(e.getComponent(Q.a)-Q.at)*Q.s>.05)},settle:e=>{do{let e=$.shift();e&&at(e,ct)}while(e&&$.length);return!$.length},mood:e=>{let t=N;t.uFire.value=e.fire,t.uFireTint.value.set(...e.tint),t.uCandle.value.set(...e.candle),t.uSun.value.set(...e.sun),t.uHaze.value.set(...e.haze),t.uExposure.value=e.exposure,t.uFog.value=e.fog,t.uAir.value=e.air,t.uBeam.value=e.beam,t.uFlame.value=e.flame,t.uEmber.value=e.ember,t.uEnvLit.value=e.open},ease:e=>{if(u.visible=K.visible=e<1,e===2){let e=new o;for(let t of U)e.add(new n(t.geometry,H(t.userData.kind,t.userData.as,`LITE`)));B(t,e).then(()=>{ot=`LITE`,st()})}e===3&&(G.material.defines.SHEETS=2,G.material.needsUpdate=!0)},meta:d}}export{V as loadManor};