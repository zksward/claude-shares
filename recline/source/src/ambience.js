// Sounds for each mood. All but the piano are synthesised, so there is nothing to download: rain, wind, crickets, birds,
// a fire, and thunder that arrives after its lightning, later and duller the further off the strike.
let ctx;
let out;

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

function crickets() {
  // A few individuals, each with its own pitch, pace and place in the dark.
  const s = 13;
  const b = ctx.createBuffer(2, ctx.sampleRate * s, ctx.sampleRate);
  for (let k = 0; k < 7; k++) {
    const f = 3900 + Math.random() * 900;
    const beats = Math.round(s * (1.1 + Math.random() * 0.9)); // whole chirps per loop, so it has no seam
    const pulses = 3 + Math.floor(Math.random() * 2);
    const near = 0.05 + Math.random() ** 2 * 0.22;
    const pan = Math.random();
    for (let i = 0; i < beats; i++) {
      if (Math.random() < 0.12) continue;
      for (let j = 0; j < pulses; j++) {
        const at = Math.floor(((i + 0.1 + Math.random() * 0.03) / beats) * b.length + j * 0.031 * ctx.sampleRate);
        const n = Math.floor(0.019 * ctx.sampleRate);
        for (let q = 0; q < n && at + q < b.length; q++) {
          const v = near * Math.sin((q / n) * Math.PI) ** 1.5 * Math.sin((q * f * 6.283) / ctx.sampleRate) * (0.6 + j * 0.13);
          b.getChannelData(0)[at + q] += v * Math.sqrt(1 - pan);
          b.getChannelData(1)[at + q] += v * Math.sqrt(pan);
        }
      }
    }
  }
  return b;
}

function birds() {
  // Songs are short phrases of sliding whistles, answered now and then from somewhere else in the garden.
  const s = 31;
  const b = ctx.createBuffer(2, ctx.sampleRate * s, ctx.sampleRate);
  const singers = Array.from({ length: 5 }, () => ({
    f: 2300 + Math.random() * 2600, pan: Math.random(), near: 0.05 + Math.random() * 0.14,
    song: Array.from({ length: 3 + Math.floor(Math.random() * 5) }, () => ({ d: 0.05 + Math.random() * 0.13, gap: 0.03 + Math.random() * 0.07, a: 0.8 + Math.random() * 0.5, z: 0.75 + Math.random() * 0.6, trill: Math.random() < 0.3 })),
  }));
  for (const { f, pan, near, song } of singers) {
    for (let t = Math.random() * 6; t < s - 3; t += 3.5 + Math.random() * 7) {
      let at = t;
      for (const n of song) {
        const len = Math.floor(n.d * ctx.sampleRate);
        const from = Math.floor(at * ctx.sampleRate);
        let ph = 0;
        for (let q = 0; q < len; q++) {
          const x = q / len;
          ph += (f * (n.a + (n.z - n.a) * x) * (1 + (n.trill ? 0.05 * Math.sin(x * n.d * 260) : 0)) * 6.283) / ctx.sampleRate;
          const v = near * Math.sin(x * Math.PI) ** 1.3 * (Math.sin(ph) + 0.12 * Math.sin(ph * 2));
          b.getChannelData(0)[from + q] += v * Math.sqrt(1 - pan);
          b.getChannelData(1)[from + q] += v * Math.sqrt(pan);
        }
        at += n.d + n.gap;
      }
    }
  }
  return b;
}

function crackle() {
  // Wood burning: scattered snaps, now and then a run of them.
  const s = 17;
  const b = ctx.createBuffer(2, ctx.sampleRate * s, ctx.sampleRate);
  for (let t = 0; t < s - 0.2; t += -Math.log(1 - Math.random()) * 0.09) {
    const burst = Math.random() < 0.07 ? 5 : 1;
    for (let k = 0; k < burst; k++) {
      const at = Math.floor((t + k * 0.02 * Math.random()) * ctx.sampleRate);
      const loud = 0.03 + Math.random() ** 5 * 0.7;
      const slow = 12 + Math.random() * 90;
      const pan = 0.35 + Math.random() * 0.3;
      for (let i = 0; i < 900 && at + i < b.length; i++) {
        const v = loud * Math.exp(-i / slow) * (Math.random() * 2 - 1);
        b.getChannelData(0)[at + i] += v * Math.sqrt(1 - pan);
        b.getChannelData(1)[at + i] += v * Math.sqrt(pan);
      }
    }
  }
  return b;
}

const noises = {};
const white = () => (noises.white ??= noiseBuffer(9));
const brown = () => (noises.brown ??= noiseBuffer(11, true));
const loop = (buffer) => { const s = new AudioBufferSourceNode(ctx, { buffer, loop: true }); s.start(); return s; };

// Each part is built the first time it is needed and connects itself to the gain it is given.
const PARTS = {
  rain(to) { // heard from indoors: the hiss is dulled by the glass
    chain(loop(white()), filter('highpass', 350), filter('lowpass', 2600), gain(0.045), to);
    chain(loop(tapsBuffer()), filter('lowpass', 3800), gain(0.16), to);
  },
  wind(to) {
    const low = filter('lowpass', 260, 0.8);
    const sway = new OscillatorNode(ctx, { frequency: 0.07 });
    chain(sway, gain(110), low.frequency);
    sway.start();
    chain(loop(brown()), low, gain(0.35), to);
  },
  crickets(to) { chain(loop(crickets()), filter('lowpass', 6500), gain(0.10), to); },
  birds(to) { chain(loop(birds()), filter('lowpass', 7000), gain(0.16), to); },
  hearth(to) {
    chain(loop(crackle()), filter('bandpass', 1900, 0.4), gain(0.5), to);
    chain(loop(brown()), filter('lowpass', 150), gain(0.16), to);
  },
  async piano(to) {
    const data = await (await fetch('./sounds/piano.ogg')).arrayBuffer();
    chain(loop(await ctx.decodeAudioData(data)), gain(0.8), to);
  },
};
const parts = {};
let rest;

/** Fades to a mix of sounds. @param {object} levels part name to loudness, 0 to 1; empty for silence */
export function play(levels) {
  const on = Object.values(levels).some(Boolean);
  if (!on && !ctx) return;
  ctx ??= new AudioContext();
  clearTimeout(rest);
  if (on) ctx.resume();
  if (!out) { out = gain(0.8); out.connect(ctx.destination); }
  for (const name of Object.keys(PARTS)) {
    const level = levels[name] ?? 0;
    if (!level && !parts[name]) continue;
    if (!parts[name]) {
      parts[name] = gain(0);
      parts[name].connect(out);
      Promise.resolve(PARTS[name](parts[name])).catch((e) => { console.warn('sound', name, e); parts[name].disconnect(); delete parts[name]; });
    }
    parts[name]?.gain.cancelScheduledValues(ctx.currentTime);
    parts[name]?.gain.setTargetAtTime(level, ctx.currentTime, level ? 1.2 : 0.5);
  }
  if (!on) rest = setTimeout(() => ctx.suspend(), 2500);
}

/** @param {number} power 0 to 1  @param {number} side -1 left to 1 right */
export function thunder(power, side) {
  if (!parts.rain || ctx.state !== 'running') return;
  const delay = 1.2 + (1 - power) * 4 + Math.random();
  const t = ctx.currentTime + delay;
  const src = new AudioBufferSourceNode(ctx, { buffer: brown(), loop: true });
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
