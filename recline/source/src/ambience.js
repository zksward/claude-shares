// Weather sounds, synthesised so there is nothing to download: steady rain, drops on the pane, and thunder that
// arrives after its lightning, later and duller the further off the strike.
let ctx;
let out;
let rain;

function noiseBuffer(seconds, brown) {
  const b = ctx.createBuffer(2, ctx.sampleRate * seconds, ctx.sampleRate);
  for (let ch = 0; ch < 2; ch++) {
    const d = b.getChannelData(ch);
    let last = 0;
    for (let i = 0; i < d.length; i++) {
      const w = Math.random() * 2 - 1;
      d[i] = brown ? (last = (last + 0.02 * w) / 1.02) * 3.5 : w;
    }
    const n = Math.floor(ctx.sampleRate * 0.2); // blend the ends, so the loop has no seam
    for (let i = 0; i < n; i++) d[i] = d[i] * Math.sqrt(i / n) + d[d.length - n + i] * Math.sqrt(1 - i / n);
  }
  return b;
}

function chain(...nodes) {
  nodes.reduce((a, b) => { a.connect(b); return b; });
  return nodes[0];
}
const filter = (type, frequency, Q = 0.5) => Object.assign(new BiquadFilterNode(ctx, { type, frequency, Q }));
const gain = (v) => new GainNode(ctx, { gain: v });

function tapsBuffer() {
  // Single drops on glass: short, slightly pitched ticks at random moments.
  const s = 7;
  const b = ctx.createBuffer(2, ctx.sampleRate * s, ctx.sampleRate);
  for (let k = 0; k < 260; k++) {
    const at = Math.floor(Math.random() * (b.length - 4000));
    const f = 900 + Math.random() * 2600;
    const loud = 0.03 + Math.random() ** 4 * 0.35;
    const pan = Math.random();
    for (let ch = 0; ch < 2; ch++) {
      const d = b.getChannelData(ch);
      const g = loud * Math.sqrt(ch ? pan : 1 - pan);
      for (let i = 0; i < 2200; i++) d[at + i] += g * Math.exp(-i / 190) * (Math.sin((i * f * 6.283) / ctx.sampleRate) * 0.6 + (Math.random() - 0.5) * 0.8);
    }
  }
  return b;
}

function start() {
  ctx ??= new AudioContext();
  ctx.resume();
  if (rain) return;
  out = gain(0);
  out.connect(ctx.destination);
  const loop = (buffer) => { const s = new AudioBufferSourceNode(ctx, { buffer, loop: true }); s.start(); return s; };
  const white = noiseBuffer(9);
  const brown = noiseBuffer(11, true);
  // Heard from indoors: the hiss is dulled by the glass, with a low body of water and wind under it.
  chain(loop(white), filter('highpass', 350), filter('lowpass', 2600), gain(0.045), out);
  const wind = filter('lowpass', 260, 0.8);
  const sway = new OscillatorNode(ctx, { frequency: 0.07 });
  chain(sway, gain(110), wind.frequency);
  sway.start();
  chain(loop(brown), wind, gain(0.35), out);
  chain(loop(tapsBuffer()), filter('lowpass', 3800), gain(0.16), out);
  rain = { brown };
}

/** @param {boolean} on fades the weather in or out */
export function storm(on) {
  if (!on && !rain) return;
  start();
  const t = ctx.currentTime;
  out.gain.cancelScheduledValues(t);
  out.gain.setTargetAtTime(on ? 0.8 : 0, t, on ? 1.2 : 0.4);
  clearTimeout(rain.rest);
  if (!on) rain.rest = setTimeout(() => ctx.suspend(), 2500);
}

/** @param {number} power 0 to 1  @param {number} side -1 left to 1 right */
export function thunder(power, side) {
  if (!rain || ctx.state !== 'running') return;
  const delay = 1.2 + (1 - power) * 4 + Math.random();
  const t = ctx.currentTime + delay;
  const src = new AudioBufferSourceNode(ctx, { buffer: rain.brown, loop: true });
  const lp = filter('lowpass', 120 + 500 * power * power, 0.3);
  lp.frequency.setTargetAtTime(70, t + 0.4, 1.3);
  const g = gain(0);
  g.gain.setValueAtTime(0, t);
  let at = t;
  const peaks = 4 + Math.floor(Math.random() * 4); // a roll is several arrivals from along the bolt
  for (let i = 0; i < peaks; i++) {
    g.gain.linearRampToValueAtTime((0.5 + 0.9 * power) * (1 - i / (peaks + 1)) * (0.6 + Math.random() * 0.4), at + 0.09 + i * 0.05);
    at += 0.35 + Math.random() * 0.5;
    g.gain.linearRampToValueAtTime(0.18 * power, at);
  }
  g.gain.setTargetAtTime(0, at, 1.4);
  chain(src, lp, g, new StereoPannerNode(ctx, { pan: side * 0.5 }), out);
  src.start(t, Math.random() * 8);
  src.stop(at + 8);
}
