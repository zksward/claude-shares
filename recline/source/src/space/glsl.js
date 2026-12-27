// What everything out in space shares: the same tone curve as the live rooms, and noise.
export const SPACE = /* glsl */`
precision highp float; precision highp int; precision highp sampler2DArray;
uniform float uTime, uExposure, uFade, uLinear;
uniform mat4 uUnroom;
uniform vec3 uSunDir, uSun;
float hash(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
vec3 aces(vec3 x){ float l = max(dot(x, vec3(.3, .5, .2)), .3) - .3; x *= (.3 + l / (1. + l * 1.35)) / (.3 + l); return clamp((x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14), 0., 1.); }
// The last step for every color: exposure, tone curve, fade and a little grain against banding. While a mirror is being filled it stays linear, and uExposure puts it on the room's own scale.
vec3 finishSpace(vec3 c){ return uLinear > .5 ? c * uExposure : pow(aces(c * uExposure), vec3(1. / 2.2)) * uFade + (hash(gl_FragCoord.xy) - .5) / 200.; }
`;
