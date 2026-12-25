import{A as e,At as t,B as n,Bt as r,C as i,D as a,E as o,Et as s,F as c,J as l,Mt as u,N as d,P as C,Rt as p,T,Y,a as y,b,f,g,h,j,jt as S,k,kt as w,o as m,r as E,t as D,u as O,v,vt as A,x,y as ee,z,zt as N}from"./three.module-DaswURzV.js";import{t as P}from"./KTX2Loader-DSOZ0ang.js";var F=`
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
`,I=F+`
vec4 finish(vec3 c, float dist, float a){
  if (uLinear > .5) return vec4(c, a);
  c = mix(uHazeColor, c, exp(-dist * uHaze));
  c = aces(c * uExposure);
  c = pow(c, vec3(1. / 2.2)) * uFade + (hash(gl_FragCoord.xy) - .5) / 200.;
  return vec4(c, a);
}
`,L=`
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
`,te=`
uniform sampler3D uProbe0, uProbe1;
vec3 probe(sampler3D t, vec3 P, vec3 N, float top){
  vec3 b = vec3(P.x, -P.z, P.y), n = vec3(N.x, -N.z, N.y), u = clamp((b - vec3(-4.5, -5., .3)) / vec3(9., 22., 7.2), 0., 1.);
  vec3 q = (u * vec3(9., 22., 8.) + .5) / vec3(10., 23., 54.); vec3 s = n * n;
  vec3 f = vec3(n.x < 0. ? 1. : 0., n.y < 0. ? 3. : 2., n.z < 0. ? 5. : 4.) / 6.;
  return cube(texture(t, q + vec3(0, 0, f.x)).rgb, top) * s.x + cube(texture(t, q + vec3(0, 0, f.y)).rgb, top) * s.y + cube(texture(t, q + vec3(0, 0, f.z)).rgb, top) * s.z;
}
`,R=new N(.7767,.5878,-.2265).normalize();function ne(e,t,n){let r=e.distanceTo(t);return r<n&&r>.001&&e.sub(t).multiplyScalar(n/r).add(t),e}var M=e=>new s({glslVersion:T,depthWrite:!1,blending:5,blendSrc:201,blendDst:201,...e});function re(t,r=46){let a=new e;a.setAttribute(`position`,new i([-1,-1,0,1,-1,0,1,1,0,-1,1,0],3)),a.setIndex([0,1,2,0,2,3]);let o=new k(new Float32Array(r*4),4);o.setUsage(b),a.setAttribute(`iAt`,o),a.instanceCount=r;let s=new n(a,M({uniforms:t,vertexShader:F+`
    in vec4 iAt; out vec2 vUv; flat out float vB;
    void main(){ vUv = position.xy; vB = iAt.w; vec4 c = viewMatrix * uRoom * vec4(iAt.xyz, 1.); float s = max(.042, -c.z * .013); c.xy += position.xy * s; gl_Position = projectionMatrix * c; }`,fragmentShader:I+`
    in vec2 vUv; flat in float vB; out vec4 frag; void main(){ float r = length(vUv), f = max(0., 1. - r); vec3 c = vec3(.55, 1., .16) * (f * f * f * .8) + vec3(1., 1., .7) * smoothstep(.26, .08, r) * 1.5; frag = vec4(c * vB * uFade, 0.); }`}));s.frustumCulled=!1,s.renderOrder=-14,s.name=`fireflies`;let c=Array.from({length:r},(e,t)=>{let n=e=>{let n=Math.sin(t*127.1+e*311.7)*43758.5453;return n-Math.floor(n)};return{r:Array.from({length:9},(e,t)=>n(t)),p:new N}}),l={value:1},u=new N,d=t.uFly.value;return{object:s,update:function(e,t,n,r){if(r)c.forEach((t,r)=>{let[i,a,s,c,l,d,C]=t.r,p=.1+i*.12;u.set((a-.5)*3+.8*Math.sin(e*p*1.3+s*9)+.3*Math.sin(e*p*3.1+c*9),.35+c*2.3+.35*Math.sin(e*p*1.9+l*9),.8-s*12+.9*Math.cos(e*p+d*9)+.25*Math.sin(e*p*4.3+C*9)),ne(u,n.position,1.7),t.p.copy(u);let T=(.5+.5*Math.sin(e*(.5+l*.7)+C*20))**2.2;t.b=T,o.setXYZW(r,u.x,u.y,u.z,T)}),o.needsUpdate=!0,[...c].sort((e,t)=>e.p.distanceToSquared(n.position)-t.p.distanceToSquared(n.position)).slice(0,6).forEach((e,t)=>{let r=Math.min(1,Math.max(0,(7-e.p.distanceTo(n.position))/2));d[t].set(e.p.x,e.p.y,e.p.z,.0034*l.value*e.b*r)});else for(let e of d)e.w=0},gain:l}}function ie(e,t=420){let n=new m,r=new Float32Array(t*3);for(let e=0;e<t*3;e++){let t=Math.sin(e*91.7)*47453.5453;r[e]=t-Math.floor(t)}n.setAttribute(`position`,new y(r,3));let i=new l(n,M({uniforms:e,vertexShader:F+`
    out float vA; void main(){ vec3 q = position + vec3(sin(uTime * .05 + position.y * 40.) * .03, -uTime * .0035 * (.4 + position.x), cos(uTime * .04 + position.x * 50.) * .02); q = fract(q); vec3 P = vec3((q.x - .5) * 5., q.y * 3.6 + .1, 2.5 - q.z * 11.); vec4 c = viewMatrix * uRoom * vec4(P, 1.); float z = -c.z;
      vA = smoothstep(.25, .7, z) * smoothstep(9., 3., z) * (.4 + .6 * sin(uTime * .8 + position.z * 90.) * sin(uTime * .8 + position.z * 90.)); gl_Position = projectionMatrix * c; gl_PointSize = clamp(5.5 / z, 1.5, 7.); }`,fragmentShader:I+`in float vA; out vec4 frag; void main(){ float r = length(gl_PointCoord - .5) * 2.; frag = vec4((uWarm * vec3(.9, .55, .28) * .06 + uSky * vec3(.35, .5, .9) * .06) * vA * smoothstep(1., .2, r) * uFade, 0.); }`}));return i.frustumCulled=!1,i.renderOrder=-16,i.name=`dust`,i}var ae=[[.3,.07,.05],[.07,.13,.09],[.08,.09,.19],[.24,.13,.05],[.2,.04,.09],[.1,.16,.19],[.33,.3,.22]],B=25,V=14;async function oe(t,l,d=()=>{}){let j=async(e,t=`arrayBuffer`)=>{let n=await fetch(l+e);if(!n.ok)throw Error(`${e}: ${n.status}`);return n[t]()},E=async(e,t)=>{let n=await createImageBitmap(await j(e,`blob`),{premultiplyAlpha:`none`,colorSpaceConversion:`none`}),r=new u(n);return r.flipY=!1,r.generateMipmaps=t,r.minFilter=t?c:C,r.needsUpdate=!0,r},oe=0,H=e=>e.then(e=>(d(++oe/37),e)),U=await H(j(`scene.json`,`json`)),ce=new P().detectSupport(t),le=async e=>{let t=await Promise.all(Array.from({length:V},(t,n)=>H(ce.loadAsync(`${l}tex/${e}_${String(n).padStart(2,`0`)}.ktx2`)))),n=t[0].mipmaps.map((e,n)=>{let r=e.data.byteLength,i=new Uint8Array(r*V);return t.forEach((e,t)=>i.set(new Uint8Array(e.mipmaps[n].data.buffer,e.mipmaps[n].data.byteOffset,r),t*r)),{data:i,width:e.width,height:e.height}}),r=new f(n,t[0].image.width,t[0].image.height,V,t[0].format,t[0].type);return r.wrapS=r.wrapT=A,r.minFilter=c,r.magFilter=C,r.anisotropy=4,r.needsUpdate=!0,t.forEach(e=>e.dispose()),r},[W,ue,de,et,tt,nt,rt,it,at,ot]=await Promise.all([H((async e=>new Response(new Blob([await j(e)]).stream().pipeThrough(new DecompressionStream(`gzip`))).arrayBuffer())(`geo.pack`)),H(j(`probes.bin`)),H(E(`lm_warm.webp`)),H(E(`ld_warm.webp`)),H(E(`lm_sky.webp`)),H(E(`ld_sky.webp`)),H(E(`books_warm.png`)),H(E(`books_sky.png`)),le(`a`),le(`n`)]);ce.dispose();let st=e=>{let t=ue.byteLength/2,n=new v(new Uint8Array(ue,e*t,t),10,23,54);return n.minFilter=n.magFilter=C,n.unpackAlignment=1,n.needsUpdate=!0,n},G=new ee(new Uint8Array(64).fill(200),8,2);G.magFilter=G.minFilter=C,G.needsUpdate=!0;let K=new D(256,{type:a,generateMipmaps:!0,minFilter:c}),q={uTime:{value:0},uRoom:{value:new z},uUnroom:{value:new z},uFade:{value:0},uExposure:{value:1},uLinear:{value:0},uHaze:{value:.01},uHazeColor:{value:new O(.004,.003,.0025)},uWarm:{value:new O},uSky:{value:new O},uFly:{value:Array.from({length:6},()=>new r(0,-50,0,0))},uFlick:{value:G},uCol:{value:at},uNrm:{value:ot},uEnv:{value:K.texture},uEnvAt:{value:new N},uEnvOn:{value:1},uLw:{value:de},uDw:{value:et},uLs:{value:tt},uDs:{value:nt},uBw:{value:rt},uBs:{value:it},uProbe0:{value:st(0)},uProbe1:{value:st(1)}},J=new o,ct=e=>new s({glslVersion:T,uniforms:q,defines:{[e.toUpperCase()]:1},vertexShader:F+`
      in vec4 tint, mat; out vec3 vP, vN; out vec2 vUv; out vec4 vTint; flat out vec2 vMat;
      #ifdef MAP
      in vec2 lm; out vec2 vLm;
      #else
      in vec4 l0, l1; out vec3 vL0, vL1;
      #endif
      void main(){ vP = position; vN = normal; vUv = uv; vTint = tint; vMat = vec2(mat.x * 255., mat.y);
      #ifdef MAP
      vLm = lm;
      #else
      vL0 = l0.rgb; vL1 = l1.rgb;
      #endif
      gl_Position = projectionMatrix * viewMatrix * uRoom * vec4(position, 1.); }`,fragmentShader:I+L+`
      in vec3 vP, vN; in vec2 vUv; in vec4 vTint; flat in vec2 vMat; out vec4 frag;
      #ifdef MAP
      in vec2 vLm; uniform sampler2D uLw, uDw, uLs, uDs;
      #else
      in vec3 vL0, vL1;
      #endif
      void main(){
        float layer = floor(vMat.x + .5);
        vec3 albedo = pow(texture(uCol, vec3(vUv, layer)).rgb, vec3(2.2)) * vTint.rgb * 2.; vec4 q = texture(uNrm, vec3(vUv, layer));
        float rough = clamp(q.b + vTint.a * 2. - 1., .16, 1.), metal = max(q.a, vMat.y);
        vec3 toEye = eyeAt() - vP; float dist = length(toEye); vec3 V = toEye / dist;
        vec3 G = normalize(vN), N = bump(G, vP, vUv, (q.rg * 2. - 1.) * 1.25);
        float fl = flicker(vP), gloss; vec3 warm, moon, spec;
      #ifdef MAP
        vec3 g = vec3(G.x, -G.z, G.y), n = vec3(N.x, -N.z, N.y), v = vec3(V.x, -V.z, V.y); vec3 a = abs(g);
        vec3 T = normalize(cross(a.z > max(a.x, a.y) ? vec3(0., 1., 0.) : vec3(0., 0., 1.), g)), B = cross(g, T); mat3 F = mat3(T, B, g);
        vec3 ts = n * F, vs = v * F, r, L; float k;
        warm = cube(texture(uLw, vLm).rgb, TOP.x) * uWarm * fl; r = texture(uDw, vLm).rgb; r *= r; lean(ts, r, k, L); spec = warm * glint(ts, L, vs, rough); warm *= k;
        moon = cube(texture(uLs, vLm).rgb, TOP.y) * uSky; r = texture(uDs, vLm).rgb; r *= r; lean(ts, r, k, L); spec += moon * glint(ts, L, vs, rough); moon *= k;
      #else
        float k = .75 + .5 * max(0., dot(N, G)); warm = cube(vL0, TOP.x) * uWarm * fl * k * .8; moon = cube(vL1, TOP.y) * uSky * k * .8; spec = vec3(0.);
      #endif
        vec3 light = warm + moon; float lum = dot(light, vec3(.3, .5, .2));
        vec3 f0 = mix(vec3(.04), albedo, metal); vec3 env = mirror(vP, reflect(-V, N), rough);
        vec3 c = albedo * (1. - metal) * (light + flies(vP, N)) + spec * mix(vec3(1.), albedo * 6., metal);
        c += env * fresnel(f0, rough, max(dot(N, V), 0.)) * (metal > .5 ? 1. : smoothstep(0., .035, lum) * .9 + .1) * uEnvOn;
        frag = finish(c, dist, 1.);
      }`}),lt={map:ct(`map`),vert:ct(`vert`)},ut={pos:[`position`,Float32Array,3,!1],nor:[`normal`,Int8Array,4,!0],uv:[`uv`,Float32Array,2,!1],tint:[`tint`,Uint8Array,4,!0],mat:[`mat`,Uint8Array,4,!0],lm:[`lm`,Uint16Array,2,!0],l0:[`l0`,Uint8Array,4,!0],l1:[`l1`,Uint8Array,4,!0]};for(let e of U.chunks){let t=new m;for(let[n,r]of Object.entries(e.attrs)){let[i,a,o,s]=ut[n];t.setAttribute(i,new y(new a(W,r,e.verts*o),o,s))}t.setIndex(new y(new Uint32Array(W,e.index,e.count),1)),t.computeBoundingSphere();let r=new n(t,lt[e.kind]);r.name=e.kind,r.renderOrder=-20,J.add(r)}let dt=se(U.books,W,q);J.add(dt.group);let _=new o;J.add(_);let X=re(q),Z=function(t,r){let a=function(){let t=[],n=[],r=[],a=(e,i)=>{let a=t.length/3;for(let r=0;r<=e;r++)for(let a of[0,1]){let o=i(r/e,a);t.push(...o[0]),n.push(...o[1])}for(let t=0;t<e;t++){let e=a+t*2;r.push(e,e+2,e+1,e+1,e+2,e+3)}};for(let e of[-1,1]){a(8,(t,n)=>[[e,t,n],[0,0]]),a(8,(t,n)=>[[e,t,n],[0,.06]]),a(12,(t,n)=>[[e,t*.965,.02+n*.96],[1,1]]),a(1,(t,n)=>[[e,.965,.02+n*.96],[2,.06+t*.94]]);for(let t of[.02,.98])a(12,(n,r)=>[[e,n*.965,t],[2,.06+r*.94]])}a(6,(e,t)=>[[e*2-1,0,t],[3,0]]),a(12,(e,t)=>[[1,e*.96,.025+t*.95],[4,1]]);let o=new e;return o.setAttribute(`position`,new i(t,3)),o.setAttribute(`part`,new i(n,2)),o.setIndex(r),o}(),o=(e,t)=>{let n=new k(new Float32Array(B*t),t);return n.setUsage(b),a.setAttribute(e,n),n},c=o(`iPos`,3),l=o(`iQuat`,4),u=o(`iPose`,4),d=o(`iSize`,4),C=o(`iTone`,3);a.instanceCount=B;let p=new s({glslVersion:T,uniforms:t,side:2,vertexShader:F+te+`
      in vec2 part; in vec3 iPos, iTone; in vec4 iQuat, iPose, iSize; // pose: wing angle, bend, loose leaf 0..1, art. size: width, height, thickness, glow
      out vec3 vP, vN, vTone, vWarm, vMoon; out vec2 vUv; flat out float vPart; out float vGlow, vIn;
      vec3 turn(vec4 q, vec3 v){ return v + 2. * cross(q.xyz, cross(q.xyz, v) + q.w * v); }
      vec3 shape(float s, float t, float up, float p, float inside){
        float th = iSize.z, open = iPose.x;
        float hinge = th * .5 * sin(clamp(open, 0., 1.57));
        if (p == 3.) return vec3(s * max(hinge, .002), -th * .22 * (1. - s * s) * sin(clamp(open, 0., 1.57)), (up - .5) * iSize.y);
        float w = iSize.x, a0 = open, side = s;
        if (p == 4.) { float f = iPose.z; a0 = mix(open, 3.14159 - open, f); side = 1.; float lift = sin(f * 3.14159); float a = a0 + (1. - 2. * f) * -.0 + lift * .55 * (.5 - t) * (f < .5 ? 1. : -1.); 
          vec2 q = vec2(cos(a), sin(a)) * t * w * .97; q += vec2(0., 1.) * th * .30 * (1. - t * .5) * sqrt(min(1., t * 8.)); return vec3(q.x, q.y + th * .04, (up - .5) * iSize.y); }
        float a = a0 + iPose.y * t * t; vec2 dir = vec2(cos(a), sin(a)); vec2 mid = vec2(cos(a0 + iPose.y * t * t * .4), sin(a0 + iPose.y * t * t * .4)) * t * w; vec2 inn = vec2(-dir.y, dir.x);
        float fat = th * .5 * inside * (p == 0. ? 1. : mix(sqrt(clamp(t * 9., 0.04, 1.)) * (1.12 - .35 * t), .92, smoothstep(.9, 1.5, open)));
        mid += inn * fat; return vec3(side * (hinge + mid.x), mid.y, (up - .5) * iSize.y);
      }
      void main(){
        float s = position.x, t = position.y, e = .02; vec3 q = shape(s, t, position.z, part.x, part.y), du, dv = vec3(0., 0., 1.);
        if (part.x == 3.) du = shape(s + e, t, position.z, 3., 0.) - shape(s - e, t, position.z, 3., 0.);
        else if (part.x == 2. && t > .964) du = vec3(0., 1., 0.);
        else du = shape(s, min(t + e, 1.), position.z, part.x, part.y) - shape(s, max(t - e, 0.), position.z, part.x, part.y);
        vec3 n = normalize(cross(dv, du)); if (part.x == 2. && t <= .964) n = vec3(0., 0., position.z < .5 ? -1. : 1.);
        if (part.x == 1. || part.x == 4.) n *= sign(n.y + .001 * sign(n.x) * -s) ; 
        vP = iPos + turn(iQuat, q); vN = turn(iQuat, n); vTone = iTone; vPart = part.x; vIn = part.y;
        if (part.x == 1.) vUv = vec2(.5 + s * .5 * t, position.z); else if (part.x == 4.) vUv = vec2(.5 + .5 * t, position.z); else if (part.x == 3.) vUv = vec2((mod(iPose.w, 8.) + .5 + s * .5) / 8., (floor(iPose.w / 8.) + position.z) / 4.); else vUv = vec2(t, position.z);
        vGlow = iSize.w;
        vec3 at = iPos + turn(iQuat, vec3(q.x, q.y + .05, q.z)); vWarm = probe(uProbe0, at, vN, TOP.x); vMoon = probe(uProbe1, at, vN, TOP.y);
        // light also soaks through a page from behind
        if (part.x == 1. || part.x == 4.) { vWarm += .35 * probe(uProbe0, at, -vN, TOP.x); vMoon += .35 * probe(uProbe1, at, -vN, TOP.y); }
        gl_Position = projectionMatrix * viewMatrix * uRoom * vec4(vP, 1.);
      }`,fragmentShader:I+L+`
      in vec3 vP, vN, vTone, vWarm, vMoon; in vec2 vUv; flat in float vPart; in float vGlow, vIn; out vec4 frag;
      void main(){
        vec3 V = eyeAt() - vP; float dist = length(V); V /= dist; vec3 N = normalize(vN); if (dot(N, V) < 0. && vPart != 1. && vPart != 4.) N = -N;
        vec3 albedo; float gilt = 0., rough = .85;
        if (vPart == 1. || vPart == 4.) albedo = pow(texture(uCol, vec3(vUv, 13.)).rgb, vec3(2.2)) * vec3(.80, .85, 1.02);
        else if (vPart == 2.) albedo = vec3(.42, .33, .20) * (.72 + .28 * step(.5, fract(vIn * 14.)));
        else if (vPart == 3.) { vec3 t = pow(texture(uCol, vec3(vUv, 12.)).rgb, vec3(2.2)); vec4 q = texture(uNrm, vec3(vUv, 12.)); gilt = q.a; albedo = mix(t * vTone * 2.6, t, gilt); rough = q.b; }
        else { float l = texture(uCol, vec3(vUv * vec2(.8, 1.2), 5.)).g; l = pow(l, 2.2); albedo = vTone * l * 2.2; rough = .5; vec2 e = min(vUv, 1. - vUv) * vec2(.8, 1.2); float d = min(e.x, e.y);
          gilt = smoothstep(.006, .002, abs(d - .06)) + smoothstep(.004, .001, abs(d - .075)); vec2 c = (vUv - .5) * vec2(.8, 1.2); float r = length(c), an = atan(c.y, c.x); gilt += smoothstep(.007, .002, abs(r - .12 - .035 * cos(an * 8.))) + smoothstep(.006, .002, abs(r - .05)); gilt = min(gilt, 1.) * .85; albedo = mix(albedo, vec3(.60, .36, .12), gilt); rough = mix(rough, .3, gilt); }
        vec3 light = vWarm * uWarm * flicker(vP) + vMoon * uSky;
        vec3 c = albedo * (light + flies(vP, N) + vGlow * vec3(1., .62, .25)); vec3 f0 = mix(vec3(.04), albedo, gilt);
        if (vPart != 1. && vPart != 4.) c += mirror(vP, reflect(-V, N), rough) * fresnel(f0, rough, max(dot(N, V), 0.)) * uEnvOn;
        frag = finish(c, dist, 1.);
      }`}),y=new n(a,p);y.frustumCulled=!1,y.name=`floating`,y.renderOrder=-20;let f=(()=>{let e=77;return()=>(e=e*16807%0x7fffffff)/0x7fffffff})(),g=Array.from({length:B},(e,t)=>({kind:t===0?`shelver`:t<10?`bird`:`drift`,r:Array.from({length:8},f),p:new N,q:new Y,open:1.2,bend:0,leaf:0,glow:0,tone:ae[t%ae.length],art:Math.floor(f()*32),w:.13+f()*.05,h:.2+f()*.08,th:.025+f()*.03})),h=new x,j=new N,S=new N,w=new N,m=new N,E=new z,D=new Y,O=new Y,v=e=>(e=Math.min(1,Math.max(0,e)))*e*(3-2*e);function A(e,t){let[n,r,i,a,o]=e.r,s=t*(.055+n*.035)*Math.PI*2+r*6.28,c=.9+i*.55,l=3+a*3.2,u=(e,t)=>t.set(Math.sin(e)*c,4.15+o*1.25+.25*Math.sin(e*2+n*9),-6.5+Math.cos(e)*l);u(s,e.p),u(s+.02,j).sub(e.p).normalize(),m.copy(j).negate(),w.set(-Math.cos(s)*0-Math.sin(s)*.35,1,0),S.crossVectors(w,m).normalize(),w.crossVectors(m,S),e.q.setFromRotationMatrix(E.makeBasis(S,w,m));let d=v(Math.sin(t*.31+r*20)*1.5+.4),C=t*(6.2+i*1.5)+a*9;e.open=.16+(1-d)*.55*Math.sin(C)+.04*Math.sin(t+i),e.bend=-(1-d)*.55*Math.cos(C)-.12,e.p.y+=(1-d)*.035*-Math.sin(C)}function ee(e,t){let[n,r,i,a,o,s,c]=e.r,l=n<.5?-1:1;e.p.set(l*(.62+r*.85)+.12*Math.sin(t*.11+i*9),1.75+a*1.75+.09*Math.sin(t*(.35+o*.2)+s*9),-(1.7+c*9.5)+.16*Math.sin(t*.09+r*12)),h.set(.35*Math.sin(t*.13+r*8)+(i-.5)*1.2,t*(.04+a*.07)*l+o*6.28,.5*Math.sin(t*.1+s*7)),e.q.setFromEuler(h);let u=v(Math.sin(t*.17+s*30)*2-.6);e.open=1.5-u*(1.15+i*.15),e.bend=u*-.1;let d=(t*.22+o*5)%1;e.leaf=u>.8?v(d*1.6):0}let P={t:-1,book:null,next:3};function R(e,t,n,i){if(P.t<0){if(e.w=0,P.next-=n,P.next>0)return;for(let e=0;e<400;e++){let e=r.at(Math.floor(f()*r.count));j.copy(e.p).sub(i.position);let t=j.length();if(t>1.3&&t<4.2&&e.p.y>.9&&e.p.y<2.6&&Math.abs(e.p.x)<3.6&&e.t>.026&&j.dot(i.forward)>t*.45&&e.s*j.z<-.4){P.book=e;break}}if(!P.book){P.next=1;return}P.t=0;let t=P.book;Object.assign(e,{w:t.d,h:t.h,th:t.t,tone:t.tone,art:t.art}),r.show(t.i,!1),P.home=new N(t.p.x+t.t/2*t.s,t.p.y+t.h/2,t.p.z),w.set(0,0,-t.s),m.set(0,-1,0),S.crossVectors(w,m),P.q=new Y().setFromRotationMatrix(E.makeBasis(S,w,m)),P.out=P.home.clone().add(new N(0,.03,t.s*.34)),P.far=i.position.clone().addScaledVector(i.forward,1.9).addScaledVector(S.set(-i.forward.z,0,i.forward.x).normalize(),j.dot(S)>0?1.15:-1.15),P.far.y+=.3}P.t+=n;let a=P.t<13?P.t:26-P.t,o=v(a/2.2),s=v((a-2)/6.5);e.p.lerpVectors(P.home,P.out,o),j.copy(P.out).lerp(P.far,.5),j.y+=.45,S.copy(e.p).lerp(j,s),w.copy(j).lerp(P.far,s),e.p.lerpVectors(S,w,s),e.p.y+=.03*s*Math.sin(t*.9),D.copy(P.q),w.copy(i.position).sub(e.p).normalize(),m.set(0,1,0),S.crossVectors(m,w).normalize(),m.crossVectors(S,w),O.setFromRotationMatrix(E.makeBasis(S,w,m)),e.q.slerpQuaternions(D,O,s);let c=v((a-6.5)/3);e.open=1.56-c*1.25,e.leaf=c>.95?v(a*.35%1*1.5):0,e.glow=.012*v((a-1)/2),P.t>=26&&(r.show(P.book.i,!0,P.book.h),P.book=null,P.t=-1,P.next=5+f()*6,e.w=0)}return{object:y,update:function(e,t,n,r){if(r){for(let r of g)r.kind===`bird`?A(r,e):r.kind===`shelver`?R(r,e,t,n):(ee(r,e),ne(r.p,n.position,2));g.forEach((e,t)=>{c.setXYZ(t,e.p.x,e.p.y,e.p.z),l.setXYZW(t,e.q.x,e.q.y,e.q.z,e.q.w),u.setXYZW(t,e.open,e.bend,e.leaf,e.art);let n=+!!e.w;d.setXYZW(t,e.w,e.h*n,e.th*n,e.glow),C.setXYZ(t,...e.tone)});for(let e of[c,l,u,d,C])e.needsUpdate=!0}}}}(q,dt),Q=function(t,r){let a=new e,o=[],s=[],c=[];for(let e=0;e<2;e++){let t=o.length/3;for(let[t,n]of[[-1,-1],[1,-1],[1,1],[-1,1]])o.push(t,n,e),s.push(t,n);c.push(t,t+1,t+2,t,t+2,t+3)}a.setAttribute(`position`,new i(o,3)),a.setAttribute(`uv`,new i(s,2)),a.setIndex(c),a.setAttribute(`iAt`,new k(new Float32Array(t.flatMap(e=>[...e.p,e.w])),4)),a.instanceCount=t.length;let l=new n(a,M({uniforms:r,vertexShader:F+`
    in vec4 iAt; out vec2 vUv; flat out float vHalo, vW, vPhase; out float vDist;
    void main(){ vUv = uv; vHalo = position.z; vW = iAt.w; vPhase = iAt.x * 17. + iAt.z * 5.; vec3 c = iAt.xyz; vec3 V = eyeAt() - c; vDist = length(V); V /= vDist;
      vec3 right = normalize(cross(vec3(0., 1., 0.), V)), up = vHalo > .5 ? cross(V, right) : vec3(0., 1., 0.); float big = iAt.w > 20. ? 1.9 : iAt.w > 5. ? 1.3 : 1.;
      vec2 s = vHalo > .5 ? vec2(.17 * big + .08) : vec2(.017, .030) * big; if (vHalo > .5) c += V * .05; else c.y += .004;
      gl_Position = projectionMatrix * viewMatrix * uRoom * vec4(c + right * position.x * s.x + up * position.y * s.y, 1.); }`,fragmentShader:I+`
    in vec2 vUv; flat in float vHalo, vW, vPhase; in float vDist; out vec4 frag;
    void main(){ float br = .88 + .12 * sin(uTime * 9.1 + vPhase) * sin(uTime * 3.7 + vPhase * 2.); vec3 c;
      if (vHalo > .5) { float r = length(vUv); float f = max(0., 1. - r); c = vec3(1., .42, .12) * (f * f * f * .035 + f * f * f * f * f * f * .10) * br; }
      else { float y = vUv.y * .5 + .5; float sway = (sin(uTime * 2.3 + vPhase) * .22 + sin(uTime * 7.1 + vPhase * 3.) * .08) * y * y; float x = (vUv.x - sway) ; float w = .62 * sqrt(max(y, 0.)) * pow(max(0., 1. - y), .62) * 1.65; float d = abs(x) / max(w, .001);
        float a = smoothstep(1., .55, d) * smoothstep(0., .06, y) * smoothstep(1., .9, y); vec3 hot = mix(vec3(.10, .2, .9) * .5, mix(vec3(1., .60, .22), vec3(1., .30, .05), smoothstep(.45, 1., y)), smoothstep(.02, .28, y)); hot = mix(hot, vec3(1., .80, .48), smoothstep(.8, .0, d) * smoothstep(.12, .4, y) * .8); c = hot * a * 1.9 * br; }
      if (uLinear > .5) { frag = vec4(vHalo > .5 ? vec3(0.) : c * 3., 0.); return; }
      frag = vec4(c * uFade, 0.); }`}));return l.frustumCulled=!1,l.renderOrder=-15,l.name=`flames`,l}(U.lights,q),en=function(e,t){let r=[],a=[],o=[];for(let t of e){let e=t.map(e=>e[0]);if(Math.min(...e)<4)continue;let n=Math.min(...t.map(e=>e[2])),i=Math.max(...t.map(e=>e[2])),s=Math.min(...t.map(e=>e[1])),c=Math.max(...t.map(e=>e[1]));for(let e=0;e<6;e++){let t=(e+.5)/6,l=n+(i-n)*t,u=s+(c-s)*(1-.62*Math.abs(t*2-1)**1.7),d=r.length/3;for(let[t,n]of[[0,s],[1,u]])for(let i of[0,9])r.push(4.75-R.x*i,n-R.y*i-.28,l-R.z*i),a.push(i/9,t,e+l*3);o.push(d,d+1,d+2,d+1,d+3,d+2)}}let s=new m;s.setAttribute(`position`,new i(r,3)),s.setAttribute(`uvw`,new i(a,3)),s.setIndex(o);let c={value:1},l=new N(R.y,-R.x,0).normalize(),u=new N().crossVectors(R,l).normalize(),d=new n(s,M({side:2,uniforms:{...t,uBeam:c,uFace:{value:u}},vertexShader:F+`in vec3 uvw; out vec3 vU, vP; void main(){ vU = uvw; vP = position; gl_Position = projectionMatrix * viewMatrix * uRoom * vec4(position, 1.); }`,fragmentShader:I+`in vec3 vU, vP; uniform float uBeam; uniform vec3 uFace; out vec4 frag;
    void main(){ if (uLinear > .5) discard; vec3 V = normalize(eyeAt() - vP); float d = distance(eyeAt(), vP); float side = abs(dot(V, uFace));
      float edge = smoothstep(0., .22, vU.y) * smoothstep(1., .72, vU.y); float mote = .65 + .7 * vnoise(vec2(vU.x * 14. - uTime * .02, vU.y * 4. + vU.z * 7. + uTime * .03)); float bars = .86 + .14 * sin(vU.y * 26.);
      float a = edge * mote * bars * smoothstep(1., .25, vU.x) * smoothstep(.05, .5, side) * smoothstep(.15, 1.1, d); frag = vec4(uSky * vec3(.36, .50, .80) * a * uBeam * uFade * .03, 0.); }`}));return d.frustumCulled=!1,d.renderOrder=-17,d.userData.strength=c,d.name=`beams`,d}(U.panes,q),$=ie(q);_.add(X.object,Z.object);let tn=function(e){let t=new n(new S(70,40,24),new s({glslVersion:T,side:1,depthWrite:!1,uniforms:{...e,uMoon:{value:R}},vertexShader:F+`out vec3 vD; void main(){ vD = position; gl_Position = projectionMatrix * viewMatrix * uRoom * vec4(position + vec3(0., 1.6, -6.), 1.); }`,fragmentShader:I+`in vec3 vD; uniform vec3 uMoon; out vec4 frag;
    void main(){ vec3 d = normalize(vD); float h = d.y, m = dot(d, uMoon), az = atan(d.x, -d.z); vec3 c = mix(vec3(.070, .105, .19), vec3(.014, .026, .070), smoothstep(-.05, .6, h));
      vec2 q = d.xz / (h + .25) * 1.6 + vec2(uTime * .004, 0.); float cl = smoothstep(.42, .85, vnoise(q * 1.7) * .55 + vnoise(q * 3.9 + 7.) * .3 + vnoise(q * 9.) * .15);
      vec2 s = vec2(az * 60., h * 70.); vec2 id = floor(s); float st = step(.965, hash(id)) * smoothstep(.40, .0, length(fract(s) - .5 - .3 * (hash(id + 3.) - .5))) * (.6 + .4 * sin(uTime * (1. + hash(id + 5.) * 2.) + hash(id) * 40.)); c += st * (1. - cl) * vec3(.5, .55, .7) * smoothstep(.0, .3, h);
      c = mix(c, vec3(.06, .085, .15) + vec3(.35, .42, .5) * pow(max(m, 0.), 10.) * .5, cl * .75); c += vec3(.35, .45, .65) * (pow(max(m, 0.), 60.) * .25 + pow(max(m, 0.), 900.) * .5); c = mix(c, vec3(1.7, 1.75, 1.7) * (.8 + .2 * vnoise(d.yz * 60.)), smoothstep(.99955, .9997, m));
      float hill = .075 + .035 * sin(az * 3. + 1.) + .02 * sin(az * 7. + 2.) + .012 * vnoise(vec2(az * 60., 1.)); float near = .03 + .03 * sin(az * 4.) + .03 * vnoise(vec2(az * 26., 3.)) + .012 * vnoise(vec2(az * 140., 5.));
      c = mix(c, vec3(.022, .034, .062), smoothstep(.004, -.004, h - hill)); c = mix(c, vec3(.006, .010, .018), smoothstep(.003, -.003, h - near));
      frag = finish(c * (.35 + .65 * uSky.b) * (uLinear > .5 ? .5 : .22), 0., 1.); }`}));return t.frustumCulled=!1,t.renderOrder=-19,t.name=`sky`,t}(q);J.add(Q,en,$,tn,function(e,t){let r=[],a=[];for(let t of e){let e=r.length/3;for(let e of t)r.push(...e);for(let n of w.triangulateShape(t.map(e=>new p(Math.abs(t[0][0])>4&&Math.abs(t[0][0]-t[1][0])<.3?e[2]:e[0],e[1])),[]))a.push(...n.map(t=>t+e))}let o=new m;o.setAttribute(`position`,new i(r,3)),o.setIndex(a);let c=new n(o,new s({glslVersion:T,depthWrite:!1,side:2,blending:5,blendSrc:204,blendDst:205,blendSrcAlpha:200,blendDstAlpha:201,uniforms:t,vertexShader:F+`out vec3 vP; void main(){ vP = position; gl_Position = projectionMatrix * viewMatrix * uRoom * vec4(position, 1.); }`,fragmentShader:I+`in vec3 vP; out vec4 frag; void main(){ if (uLinear > .5) discard; float u = (abs(vP.x) > 4.6 ? vP.z : vP.x) / .15, w = vP.y / .2175; vec2 id = floor(vec2(w + u, w - u)); float r = hash(id), k = hash(id + 9.) * .6 + .2;
      vec3 c = uSky * mix(vec3(.05, .085, .12), vec3(.075, .095, .085), r) * (.35 + .9 * k * vnoise(vP.yz * 9. + vP.x * 7.)); frag = finish(c * .28, 0., 1.); frag.a = .30 + .35 * k * r; }`}));return c.renderOrder=-18,c.name=`panes`,c}(U.panes,q));let nn=U.lights.map((e,t)=>t*7.13),rn=G.image.data,an=(e,t,n)=>{q.uTime.value=e;for(let t=0;t<16;t++){let n=nn[t]||t,r=.86+.07*Math.sin(e*2.1+n)+.05*Math.sin(e*5.3+n*2.3)+.05*Math.sin(e*11.9+n*1.7)*Math.sin(e*.7+n);rn[t*4]=Math.min(255,r*255)}G.needsUpdate=!0,X.update(e,t,n,_.visible),Z.update(e,t,n,_.visible)},on=new h(.1,90,K),sn=new z,cn=e=>J.traverse(t=>t.matrixWorld.copy(e));return{group:J,uniforms:q,update:an,reflectFrom:e=>{let n=t.xr.enabled,r=[Q.visible,_.visible,$.visible];t.xr.enabled=!1,_.visible=$.visible=!1,q.uLinear.value=1,q.uEnvOn.value=0;let i=new g;q.uEnv.value=i,on.position.copy(e),q.uEnvAt.value.copy(e);let{uRoom:a,uUnroom:o,uFade:s}=q,c=[a.value,o.value,s.value];a.value=o.value=sn,s.value=1;let{matrixWorldAutoUpdate:l}=J,u=J.matrixWorld.clone();J.matrixWorldAutoUpdate=!1,cn(sn),on.update(t,J),cn(u),J.matrixWorldAutoUpdate=l,[a.value,o.value,s.value]=c,q.uEnv.value=K.texture,q.uLinear.value=0,q.uEnvOn.value=1,[Q.visible,_.visible,$.visible]=r,t.xr.enabled=n},mood:e=>{q.uWarm.value.setRGB(...e.warm),q.uSky.value.setRGB(...e.sky),q.uExposure.value=e.exposure,Q.visible=e.warm[0]>0,en.userData.strength.value=e.beams,X.gain.value=e.fly||1},night:tn,magic:_,ease:e=>{$.visible=en.visible=e<1,e>1&&(Z.object.geometry.instanceCount=13)}}}function se({offset:r,count:a,stride:c,groups:l},u,C){let p=new j(new Float32Array(u,r,a*c).slice(),c);p.setUsage(b);let Y=[],y=[],f=[],g=(e,t,n)=>{for(let r of[0,1,2,0,2,3])Y.push(...e[r]),y.push(...t[r]),f.push(...n[r])},h=e=>.5-Math.cos(Math.PI*e/6)/2,S=e=>-Math.sin(Math.PI*e/6)*.22,k=e=>[-Math.cos(Math.PI*e/6),-Math.sin(Math.PI*e/6),0];for(let e=0;e<6;e++)g([[h(e),S(e),0],[h(e+1),S(e+1),0],[h(e+1),S(e+1),1],[h(e),S(e),1]],[k(e),k(e+1),k(e+1),k(e)],[[e/6,0],[(e+1)/6,0],[(e+1)/6,1],[e/6,1]]);let w=e=>[e,e,e,e],m=e=>w([e,0]);g([[0,0,1],[1,0,1],[1,9,1],[0,9,1]],w([0,0,1]),m(-1)),g([[0,9,0],[0,0,0],[0,0,1],[0,9,1]],w([-1,0,0]),m(-3)),g([[1,0,0],[1,9,0],[1,9,1],[1,0,1]],w([1,0,0]),m(-3));let D=new i(Y,3),O=new i(y,3),v=new i(f,2),A=new s({glslVersion:T,uniforms:C,vertexShader:F+`
      in vec4 iA, iB; in vec3 iC; in vec2 iD; // place + facing, size + lean, colour, art + number
      out vec3 vP, vN, vTone; out vec2 vUv, vLm; flat out float vKind;
      void main(){
        float s = iA.w; vec3 q = vec3(position.x * iB.x, position.y == 9. ? iB.z : position.y * iB.x, position.z * iB.y); q.x += sin(iB.w) * q.z;
        vP = iA.xyz + vec3(q.x * s, q.z, -q.y * s); vN = vec3(normal.x * s, normal.z, -normal.y * s); vTone = iC; vKind = uv.x < -2. ? 2. : uv.x < 0. ? 1. : 0.;
        vec2 u = vKind > 0. ? vec2(.5, 1.) : uv; vUv = vec2((mod(iD.x, 8.) + u.x) / 8., (floor(iD.x / 8.) + 1. - u.y) / 4.); if (vKind > 1.) vUv = q.yz * 4.;
        vLm = (vec2(mod(iD.y, 128.), floor(iD.y / 128.)) * 4. + .5 + u * 3.) / vec2(512., 640.);
        gl_Position = projectionMatrix * viewMatrix * uRoom * vec4(vP, 1.);
      }`,fragmentShader:I+L+`
      in vec3 vP, vN, vTone; in vec2 vUv, vLm; flat in float vKind; out vec4 frag; uniform sampler2D uBw, uBs;
      void main(){
        float layer = vKind > 1.5 ? 5. : 12.; vec3 t = pow(texture(uCol, vec3(vUv, layer)).rgb, vec3(2.2)); vec4 q = texture(uNrm, vec3(vUv, layer)); if (vKind > .5) q.a = 0.;
        vec3 albedo = vKind == 1. ? vec3(.34, .27, .17) : mix(t * vTone * 2.6, t, q.a);
        vec3 toEye = eyeAt() - vP; float dist = length(toEye); vec3 V = toEye / dist, G = normalize(vN), N = vKind == 1. ? G : bump(G, vP, vUv, (q.rg * 2. - 1.) * .9);
        float k = clamp(1. + 1.4 * (dot(N, normalize(G + vec3(0., .55, 0.))) - dot(G, normalize(G + vec3(0., .55, 0.)))), .4, 1.8) * (vKind > .5 ? .55 : 1.);
        vec3 light = (cube(texture(uBw, vLm).rgb, TOP.x) * uWarm * flicker(vP) + cube(texture(uBs, vLm).rgb, TOP.y) * uSky) * k;
        float rough = clamp(q.b, .25, 1.); vec3 f0 = mix(vec3(.04), albedo, q.a), F = fresnel(f0, rough, max(dot(N, V), 0.));
        vec3 c = albedo * (1. - q.a * .7) * (light + flies(vP, N)) + (mirror(vP, reflect(-V, N), rough) * .8 + light * q.a * 1.2) * F * smoothstep(0., .03, dot(light, vec3(.33))) * uEnvOn;
        frag = finish(c, dist, 1.);
      }`}),x=new o;for(let r of l){let i=new e;i.setAttribute(`position`,D),i.setAttribute(`normal`,O),i.setAttribute(`uv`,v),i.instanceCount=r.count;let a=new j(p.array.subarray(r.start*c,(r.start+r.count)*c),c);r.buffer=a;for(let[e,t,n]of[[`iA`,4,0],[`iB`,4,4],[`iC`,3,8],[`iD`,2,11]])i.setAttribute(e,new d(a,t,n));let o=new N(...r.lo),s=new N(...r.hi);i.boundingSphere=new E().setFromPoints([o,s]).expandByScalar(.25).getBoundingSphere(new t);let l=new n(i,A);l.name=`books`,l.renderOrder=-20,x.add(l)}return{group:x,at:e=>{let t=e*c,n=p.array;return{i:e,p:new N(n[t],n[t+1],n[t+2]),s:n[t+3],t:n[t+4],h:n[t+5],d:n[t+6],tone:[n[t+8],n[t+9],n[t+10]],art:n[t+11]}},show:(e,t,n)=>{let r=l.find(t=>e>=t.start&&e<t.start+t.count),i=e*c+5;p.array[i]=t?n:0,r.buffer.needsUpdate=!0},count:a}}export{oe as loadLibrary};