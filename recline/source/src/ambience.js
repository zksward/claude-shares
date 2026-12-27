// Sounds for each mood. All but the piano are synthesised, so there is nothing to download: rain, wind, crickets, birds,
// an owl, a longcase clock, and thunder that arrives after its lightning, later and duller the further off the strike.
// The fire is laid snap by snap while it burns, so it never repeats.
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

function pendulum() {
  // A longcase clock beats once a second. Each beat is the escapement letting go and landing, heard through a tall wooden case.
  const b = ctx.createBuffer(1, ctx.sampleRate * 4, ctx.sampleRate);
  const d = b.getChannelData(0);
  for (let k = 0; k < 4; k++) {
    const tock = k % 2;
    for (const [late, loud] of [[0, 0.45], [0.021, 1]]) {
      const from = Math.floor((k + 0.2 + late + (tock ? 0.012 : 0)) * ctx.sampleRate);
      for (const [f, slow, g] of [[tock ? 118 : 131, 0.045, 0.5], [tock ? 385 : 440, 0.022, 0.6], [tock ? 960 : 1130, 0.011, 0.45], [2350, 0.004, 0.25]]) {
        for (let i = 0; i < slow * 7 * ctx.sampleRate; i++) d[from + i] += loud * g * Math.min(1, i / 30) * Math.exp(-i / slow / ctx.sampleRate) * Math.sin((i * f * 6.283) / ctx.sampleRate);
      }
    }
  }
  return b;
}

function wander(seconds, pace) {
  // A slow random line between 0 and 1, to move a gain by: how a flame leans and flutters.
  const rate = 8000;
  const b = ctx.createBuffer(1, rate * seconds, rate);
  const d = b.getChannelData(0);
  const n = seconds * pace;
  const v = Float32Array.from({ length: n }, () => Math.random() ** 1.5);
  for (let i = 0; i < d.length; i++) {
    const x = (i / d.length) * n;
    const k = Math.floor(x);
    const f = (1 - Math.cos((x - k) * Math.PI)) / 2;
    d[i] = v[k] * (1 - f) + v[(k + 1) % n] * f;
  }
  return b;
}

function kindling() {
  // The fine, faint crackling that never stops, thicker and thinner by turns. The clear sounds are laid over it live.
  const s = 31;
  const b = ctx.createBuffer(2, ctx.sampleRate * s, ctx.sampleRate);
  const chs = [b.getChannelData(0), b.getChannelData(1)];
  for (let k = 0; k < s * 55; k++) {
    const x = Math.random();
    if (Math.random() > 0.55 + 0.45 * Math.sin(x * 6.283 * 9) * Math.sin(x * 6.283 * 4 + 1)) continue;
    const pan = between(0.25, 0.75);
    const at = x * (s - 0.05);
    const loud = faint(0.1);
    const slow = between(0.0004, 0.003);
    const bright = between(0.2, 0.9);
    chs.forEach((d, ch) => snap(d, ctx.sampleRate, at, loud * Math.sqrt(ch ? pan : 1 - pan), slow, bright));
  }
  return b;
}

function chamber() {
  // The room itself: half a second of soft, dark reflections from paneling, rugs and curtains.
  const b = ctx.createBuffer(2, ctx.sampleRate * 0.6, ctx.sampleRate);
  for (let ch = 0; ch < 2; ch++) {
    const d = b.getChannelData(ch);
    let dull = 0;
    for (let i = 0; i < d.length; i++) {
      const t = i / ctx.sampleRate;
      dull += (Math.random() * 2 - 1 - dull) * (0.12 + 0.4 * Math.exp(-t * 14));
      d[i] = t < 0.006 ? 0 : dull * Math.exp(-t * 11) * Math.min(1, (0.6 - t) * 20);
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
  space(to) {
    // Space has no sound, so this is what it feels like: a few low, warm notes that come and go, and a glimmer far above.
    const soft = filter('lowpass', 900, 0.3);
    chain(soft, gain(0.05), to);
    [[55, 0.45], [82.4, 0.55], [110, 0.6], [164.8, 0.34], [220, 0.22], [277.2, 0.15], [329.6, 0.13], [493.9, 0.07]].forEach(([f, loud], i) => {
      const swell = gain(loud * 0.25);
      chain(loop(wander(31 + i * 7, 0.12)), gain(loud), swell.gain);
      for (const [k, side] of [[1, -0.6], [1.0035, 0.6]]) {
        const o = new OscillatorNode(ctx, { type: i < 3 ? 'triangle' : 'sine', frequency: f * k });
        chain(o, swell);
        o.start();
        chain(swell, new StereoPannerNode(ctx, { pan: side * (i % 2 ? 1 : -1) * 0.6 }), soft);
      }
    });
    chimes = gain(1);
    chain(chimes, to);
  },
  owl(to) { hoots = gain(1); chain(hoots, filter('lowpass', 1500), to); },
  clock(to) { chain(loop(pendulum()), filter('lowpass', 2600), gain(0.11), to); },
  hearth(to) {
    // Everything the fire does is mixed in `fire`, held under a soft ceiling so that no pop can startle, and then heard
    // from where the fire is; a third of it comes back from all round, as it does in a room.
    fire = gain(1);
    const ceiling = new WaveShaperNode(ctx, { curve: Float32Array.from({ length: 2049 }, (_, i) => Math.tanh((i / 1024 - 1) * 7) / 7) });
    shade = filter('lowpass', 14000);
    from = new PannerNode(ctx, { panningModel: 'equalpower', distanceModel: 'inverse', refDistance: 2, rolloffFactor: 0.4, positionZ: -2 });
    chain(fire, new BiquadFilterNode(ctx, { type: 'highshelf', frequency: 6000, gain: -2 }), ceiling, shade, from, gain(1.8), to);
    chain(shade, gain(0.95), to);

    bed = gain(1);
    bed.connect(fire);
    chain(loop(kindling()), bed);
    // The draught in the chimney and the flames' low flutter.
    const draught = gain(0.25);
    const flutter = gain(0.1);
    chain(loop(wander(23, 1)), gain(0.5), draught.gain);
    chain(loop(wander(19, 7)), gain(0.9), flutter.gain);
    chain(loop(brown()), filter('lowpass', 170), draught, gain(0.07), bed);
    chain(loop(brown()), filter('bandpass', 330, 0.6), flutter, gain(0.1), bed);
    // The breath of the embers.
    const breath = gain(0.35);
    chain(loop(wander(29, 2)), gain(0.8), breath.gain);
    chain(loop(white()), filter('highpass', 1800), filter('lowpass', 5200), breath, gain(0.008), bed);
  },
  async piano(to) {
    const data = await (await fetch('./sounds/piano.ogg')).arrayBuffer();
    chain(loop(await ctx.decodeAudioData(data)), gain(0.8), to);
  },
};
const parts = {};
const ROOMY = { space: 1.2, hearth: 0.5, clock: 0.9, owl: 1.6 }; // how much of these the room gives back
let room;
let rest;

// ---- The fire, laid live ------------------------------------------------------------------

let fire; // everything it does is played into this
let bed; // the steady part of it
let from; // where it is
let shade; // duller when it is behind the reader
let hoots;
let chimes;
let strength = 1;

const between = (a, b) => a + Math.random() * (b - a);
/** Waiting time for something that happens every `mean` seconds or so, never in less than a quarter of it. */
const wait = (mean) => mean * (0.25 - 0.75 * Math.log(1 - Math.random()));

/** Plays short mono sounds, written by `draw(samples, rate)`, once. */
function once(t, seconds, pan, draw, to = fire) {
  const b = ctx.createBuffer(1, Math.ceil(seconds * ctx.sampleRate), ctx.sampleRate);
  draw(b.getChannelData(0), ctx.sampleRate);
  const s = new AudioBufferSourceNode(ctx, { buffer: b });
  const p = new StereoPannerNode(ctx, { pan });
  chain(s, p, to);
  s.onended = () => p.disconnect();
  s.start(t);
}

/** One fibre letting go: a click of noise, brighter or duller, gone in a few thousandths of a second. */
function snap(d, rate, at, loud, slow, bright) {
  const a = Math.floor(at * rate);
  let y = 0;
  for (let i = 0; i < slow * 14 * rate && a + i < d.length; i++) {
    y += (Math.random() * 2 - 1 - y) * bright;
    const x = i / (slow * rate);
    d[a + i] += loud * Math.min(1, (i + 1) / 5) * (0.9 * Math.exp(-x) + 0.1 * Math.exp(-x / 3)) * y; // and a little ring after it
  }
}

/** Mostly faint, now and then a clear one: the way the loudness of real crackles is spread. */
const faint = (top) => top * 0.09 / (0.09 + Math.random() ** 1.6) * between(0.5, 1);

// Each kind of sound: how long until the next one, and how to play one at time t.
const FIRE = {
  crackle: {
    next: () => -Math.log(1 - Math.random()) / (4 + 9 * strength),
    play(t) {
      const slow = between(0.0005, 0.0032);
      once(t, slow * 14, between(-0.35, 0.35), (d, rate) => snap(d, rate, 0, faint(0.3) * (0.45 + 0.55 * strength), slow, between(0.25, 0.9)));
    },
  },
  // A run of crackles as a splinter catches, thick at first and then thinning out.
  burst: {
    next: () => wait(3.4 / (0.3 + 0.7 * strength)),
    play(t) {
      const long = between(0.25, 1.3);
      const n = Math.round(long * between(14, 34) * (0.5 + 0.5 * strength));
      once(t, long + 0.05, between(-0.3, 0.3), (d, rate) => {
        for (let i = 0; i < n; i++) snap(d, rate, long * Math.random() ** 1.7, faint(0.19) * (0.5 + 0.5 * strength), between(0.0003, 0.0018), between(0.3, 0.95));
      });
    },
  },
  // Steam breaking out of the wood: a sharp crack, the log ringing briefly behind it, and crumbs.
  pop: {
    next: () => wait(4.2 / strength ** 1.4),
    play(t) {
      const loud = between(0.13, 0.27) * (0.5 + 0.5 * strength);
      const size = between(0.75, 1.5);
      once(t, 0.4, between(-0.25, 0.25), (d, rate) => {
        snap(d, rate, 0, loud * 1.1, between(0.0012, 0.003), between(0.4, 0.8));
        if (Math.random() < 0.4) snap(d, rate, between(0.008, 0.03), loud * 0.7, 0.0015, 0.6);
        for (const [f, slow, g] of [[310, 0.016, 0.5], [690, 0.010, 0.42], [1480, 0.005, 0.3], [2700, 0.0025, 0.2]]) {
          const w = (6.283 * f * between(0.9, 1.1)) / size / rate;
          for (let i = 0; i < slow * 7 * rate; i++) d[i] += loud * g * Math.min(1, i / 12) * Math.exp(-i / (slow * size * rate)) * Math.sin(i * w);
        }
        for (let i = between(0, 7); i > 0; i--) snap(d, rate, between(0.03, 0.36), loud * between(0.05, 0.25), 0.0009, 0.7);
      });
    },
  },
  // Sap boiling at the end of a log: it swells, sputters and dies away.
  sizzle: {
    next: () => wait(9 / (0.35 + 0.65 * strength)),
    play(t) {
      const long = between(1, 4);
      const loud = between(0.017, 0.042) * (0.5 + 0.5 * strength);
      const s = new AudioBufferSourceNode(ctx, { buffer: white(), loop: true, playbackRate: between(0.8, 1.1) });
      const tone = filter('bandpass', between(3800, 5200), between(0.7, 1.6));
      tone.frequency.setTargetAtTime(between(4200, 7500), t, long / 2);
      const g = gain(0);
      const p = new StereoPannerNode(ctx, { pan: between(-0.3, 0.3) });
      // The hiss is made of many small bubbles, so its loudness is never still.
      const steps = Math.round(long * 45);
      const peak = between(0.2, 0.5);
      let sputter = 1;
      const shape = Float32Array.from({ length: steps }, (_, i) => {
        const x = i / (steps - 1);
        const swell = x < peak ? Math.sin((x / peak) * 1.5708) ** 2 : Math.cos(((x - peak) / (1 - peak)) * 1.5708) ** 1.5;
        sputter += (between(0.25, 1.6) - sputter) * 0.5;
        return loud * swell * sputter;
      });
      shape[0] = shape[steps - 1] = 0;
      g.gain.setValueCurveAtTime(shape, t, long);
      chain(s, tone, g, p, fire);
      s.onended = () => p.disconnect();
      s.start(t, between(0, 8));
      s.stop(t + long + 0.05);
    },
  },
  // Embers cooling and shifting: tiny glassy ticks, the more of them the lower the fire.
  ember: {
    next: () => wait(0.3 + 0.9 * strength),
    play(t) {
      const f = between(2600, 5200);
      const loud = between(0.012, 0.04);
      once(t, 0.03, between(-0.4, 0.4), (d, rate) => { for (let i = 0; i < d.length; i++) d[i] = loud * Math.min(1, i / 6) * Math.exp(-i / (0.0025 * rate)) * Math.sin((i * f * 6.283) / rate); });
    },
  },
  // Now and then a log burns through and settles: a soft, low bump, and what it shakes loose.
  settle: {
    next: () => wait(75),
    play(t) {
      const loud = between(0.07, 0.11) * (0.6 + 0.4 * strength);
      once(t, 1.6, between(-0.15, 0.15), (d, rate) => {
        for (const [at, g] of [[0, 1], [between(0.12, 0.3), 0.55]]) {
          const f = between(72, 105);
          const a = Math.floor(at * rate);
          let y = 0;
          for (let i = 0; i < 0.35 * rate; i++) {
            y += (Math.random() * 2 - 1 - y) * 0.03;
            d[a + i] += loud * g * Math.min(1, i / (0.006 * rate)) * (Math.sin((i * f * 6.283) / rate) + y * 2.5) * Math.exp(-i / (0.06 * rate));
          }
        }
        for (let i = 0; i < 45; i++) snap(d, rate, 0.02 + 1.4 * Math.random() ** 2, faint(0.14), between(0.0005, 0.003), between(0.15, 0.7));
      });
    },
  },
};

/** A tawny owl a long way off: one long note, a pause, a faint short one, then a wavering long one. */
function hoot(t) {
  const f = between(690, 780);
  const loud = between(0.03, 0.06);
  const notes = [[0, 0.75, 1, 0], [between(2.6, 3.6), 0.12, 0.45, 0]];
  notes.push([notes[1][0] + 0.42, 1.35, 0.9, 1]);
  once(t, 6, between(-0.7, 0.7), (d, rate) => {
    for (const [at, long, g, waver] of notes) {
      let ph = 0;
      const n = Math.floor(long * rate);
      for (let i = 0; i < n; i++) {
        const x = i / n;
        const shake = waver * Math.max(0, 1 - x * 1.5);
        ph += (6.283 * f * (0.94 + 0.08 * Math.sin(x * 2.6) + 0.012 * shake * Math.sin((i / rate) * 94))) / rate;
        d[Math.floor(at * rate) + i] += loud * g * Math.sin(x * Math.PI) ** 0.8 * (1 - 0.45 * shake * (0.5 + 0.5 * Math.sin((i / rate) * 94))) * (Math.sin(ph) + 0.08 * Math.sin(ph * 2));
      }
    }
  }, hoots);
}

/** One or two far, glassy notes. */
function glimmer(t) {
  const notes = [659.3, 740, 880, 987.8, 1318.5];
  const n = Math.random() < 0.4 ? 2 : 1;
  once(t, 7, between(-0.8, 0.8), (d, rate) => {
    for (let k = 0; k < n; k++) {
      const f = notes[Math.floor(Math.random() * notes.length)];
      const a = Math.floor(k * between(0.5, 1.1) * rate);
      for (const [m, slow, g] of [[1, 1.5, 0.020], [2.004, 0.8, 0.006], [3.01, 0.4, 0.003]]) for (let i = 0; a + i < d.length; i++) d[a + i] += g * Math.min(1, i / (0.05 * rate)) * Math.exp(-i / (slow * rate)) * Math.min(1, (d.length - a - i) / rate) * Math.sin((i * f * m * 6.283) / rate);
    }
  }, chimes);
}

// Sounds that come now and then, with the part of the mix each belongs to.
const LONELY = { owl: { next: () => wait(70), play: hoot, to: () => hoots }, space: { next: () => wait(16), play: glimmer, to: () => chimes } };
const KINDS = { ...FIRE, ...LONELY };
const due = {};
let levelsNow = {};
let tending;

/** Schedules whatever live sounds fall in the next few seconds. Called often; only needed by hand when rendering offline. */
export function tend(seconds = 1.5) {
  const now = ctx.currentTime;
  for (const [name, kind] of Object.entries(KINDS)) {
    const on = LONELY[name] ? levelsNow[name] && kind.to() : levelsNow.hearth && fire;
    if (!on) { delete due[name]; continue; }
    due[name] ??= now + kind.next() * (LONELY[name] ? 0.3 : 1);
    while (due[name] < now + seconds) {
      if (due[name] >= now) kind.play(due[name]); // after a pause, carry on from here instead of catching up
      else due[name] = now;
      due[name] += kind.next();
    }
  }
}

/**
 * Fades to a mix of sounds.
 * @param {object} levels part name to loudness, 0 to 1; empty for silence
 * @param {{ strength?: number }} fire how high it burns, 0 to 1: a low one pops less and more softly, and its embers tick
 */
export function play(levels, { strength: burning = 1 } = {}) {
  const on = Object.values(levels).some(Boolean);
  if (!on && !ctx) return;
  ctx ??= new AudioContext();
  clearTimeout(rest);
  if (on) ctx.resume();
  if (!out) { out = gain(0.8); out.connect(ctx.destination); }
  strength = Math.min(1, Math.max(0.1, burning));
  levelsNow = levels;
  for (const name of Object.keys(PARTS)) {
    const level = levels[name] ?? 0;
    if (!level && !parts[name]) continue;
    if (!parts[name]) {
      parts[name] = gain(0);
      parts[name].connect(out);
      if (ROOMY[name]) {
        if (!room) { room = new ConvolverNode(ctx, { buffer: chamber() }); room.connect(out); }
        chain(parts[name], gain(ROOMY[name]), room);
      }
      Promise.resolve(PARTS[name](parts[name])).catch((e) => { console.warn('sound', name, e); parts[name].disconnect(); delete parts[name]; });
    }
    parts[name]?.gain.cancelScheduledValues(ctx.currentTime);
    parts[name]?.gain.setTargetAtTime(level, ctx.currentTime, level ? 1.2 : 0.5);
  }
  bed?.gain.setTargetAtTime(0.35 + 0.65 * strength, ctx.currentTime, 1.5);
  clearInterval(tending);
  if (levels.hearth || levels.owl || levels.space) { tend(); tending = setInterval(() => tend(), 400); }
  if (!on) rest = setTimeout(() => ctx.suspend(), 2500);
}

/** Where the fire is in the pictured rooms, in the room's own metres (x right, y up, -z ahead). */
export const HEARTHS = { manor: [0, 0.4, -5.7], cottage: [-3.6, 0.4, -0.85], chalet: [3.45, 0.45, -1.05] };

const heard = { x: 0, y: 0, z: -2 };
/**
 * Where the fire is heard from. Call it as often as the head moves; it does nothing until something has changed.
 * @param {{ fire?: number[] | null, ears: { elements: ArrayLike<number> } }} at `fire` is [x, y, z] in the world, or null for
 *   straight ahead; `ears` is the head's Matrix4 (position and rotation, looking along -z)
 */
export function place({ fire: spot, ears }) {
  if (!from) return;
  let [x, y, z] = [0, 0, -2];
  if (spot) {
    const e = ears.elements;
    const [a, b, c] = [spot[0] - e[12], spot[1] - e[13], spot[2] - e[14]];
    [x, y, z] = [0, 4, 8].map((k) => a * e[k] + b * e[k + 1] + c * e[k + 2]);
  }
  if (Math.abs(x - heard.x) + Math.abs(y - heard.y) + Math.abs(z - heard.z) < 0.02) return;
  Object.assign(heard, { x, y, z });
  const t = ctx.currentTime;
  for (const [p, v] of [[from.positionX, x], [from.positionY, y], [from.positionZ, z]]) p.setTargetAtTime(v, t, 0.03);
  const behind = Math.max(0, z / Math.hypot(x, y, z)); // the ears themselves are duller towards the back
  shade.frequency.setTargetAtTime(14000 - 8500 * behind, t, 0.05);
}

// ---- Ships ------------------------------------------------------------------------------------

let ship; // one voice is enough: the nearest craft
/**
 * The hum of a ship going by.
 * @param {{ at: number[], kind: 'saucer' | 'engine' | 'whoosh', loud: number } | null} what  where, in `frame`'s own axes; how loud at 20 m, 0 to 1
 * @param {{ elements: ArrayLike<number> }} ears the head's Matrix4  @param {{ matrixWorld: object }} frame
 */
export function hum(what, ears, frame) {
  if (!ctx || ctx.state !== 'running' || (!what && !ship) || !out) return;
  const t = ctx.currentTime;
  if (!what || !frame) { ship.level.gain.setTargetAtTime(0, t, 0.6); return; }
  if (!ship) {
    const spot = new PannerNode(ctx, { panningModel: 'HRTF', rolloffFactor: 0, positionZ: -5 });
    const level = gain(0);
    chain(level, spot, out);
    const voices = Object.fromEntries(['saucer', 'engine', 'whoosh'].map((k) => { const g = gain(0); g.connect(level); return [k, g]; }));
    // The saucer sings to itself: two gentle notes that slide and shiver.
    const slide = gain(26);
    chain(loop(wander(17, 0.5)), slide);
    const shiver = new OscillatorNode(ctx, { frequency: 5.2 });
    const depth = gain(5);
    chain(shiver, depth);
    shiver.start();
    for (const [f, g] of [[294, 0.10], [441, 0.05], [147, 0.12]]) { const o = new OscillatorNode(ctx, { frequency: f }); slide.connect(o.frequency); depth.connect(o.frequency); chain(o, gain(g), voices.saucer); o.start(); }
    for (const [f, g] of [[58, 0.20], [87.4, 0.12], [116.6, 0.06]]) { const o = new OscillatorNode(ctx, { type: 'triangle', frequency: f }); chain(o, gain(g), voices.engine); o.start(); }
    chain(loop(brown()), filter('lowpass', 420), gain(0.5), voices.engine);
    chain(loop(white()), filter('bandpass', 900, 0.7), gain(0.35), voices.whoosh);
    chain(loop(brown()), filter('lowpass', 700), gain(0.6), voices.whoosh);
    ship = { spot, level, voices };
  }
  const m = frame.matrixWorld.elements;
  const e = ears.elements;
  const v = [0, 1, 2].map((k) => m[k] * what.at[0] + m[k + 4] * what.at[1] + m[k + 8] * what.at[2] + m[k + 12] - e[k + 12]);
  const [x, y, z] = [0, 4, 8].map((k) => v[0] * e[k] + v[1] * e[k + 1] + v[2] * e[k + 2]);
  const far = Math.hypot(x, y, z);
  for (const [p, q] of [[ship.spot.positionX, x], [ship.spot.positionY, y], [ship.spot.positionZ, z]]) p.setTargetAtTime(q / far * 5, t, 0.05);
  ship.level.gain.setTargetAtTime(Math.min(1, 20 / far) ** 1.2 * what.loud, t, 0.12);
  for (const [k, g] of Object.entries(ship.voices)) g.gain.setTargetAtTime(k === what.kind ? 1 : 0, t, 0.4);
}

// ---- Armor ------------------------------------------------------------------------------------

let hall; // a big stone room answering
const plate = [];

/** One armored step: the foot's weight on stone, the sole's click, then plates, straps and mail settling after it. */
function stride(d, rate, heavy) {
  const ring = (at, f, slow, g) => {
    const a = Math.floor(at * rate);
    const p = Math.random() * 6.28;
    for (let i = 0; i < slow * 7 * rate && a + i < d.length; i++) d[a + i] += g * Math.min(1, i / 9) * Math.exp(-i / (slow * rate)) * Math.sin(p + (i * f * 6.283) / rate);
  };
  const rustle = (at, long, g, bright) => {
    const a = Math.floor(at * rate);
    let y = 0;
    let z = 0;
    for (let i = 0; i < long * rate && a + i < d.length; i++) {
      const w = Math.random() * 2 - 1;
      y += (w - y) * bright; z += (y - z) * 0.12;
      const x = i / (long * rate);
      d[a + i] += g * (y - z) * Math.sin(x * Math.PI) ** 2 * (0.5 + 0.5 * Math.random());
    }
  };
  if (heavy) {
    ring(0, between(62, 84), 0.045, 0.42);
    ring(0.004, between(130, 190), 0.022, 0.30);
  }
  for (const [at, g] of [[0, 1], [between(0.07, 0.11), 0.55]]) { // heel, then sole
    snap(d, rate, at, 0.5 * g, 0.0035, 0.35);
    for (const f of [820, 1730, 2650]) ring(at, f * between(0.85, 1.15), between(0.006, 0.016), 0.12 * g);
  }
  const loose = heavy ? 9 : 6;
  for (let k = 0; k < loose; k++) { // thin steel is damped by what it is strapped to, so each plate only chinks
    const at = 0.02 + 0.3 * Math.random() ** 1.4;
    const f = between(1500, 4300);
    const g = 0.34 * Math.random() ** 1.5 * Math.exp(-at * 4);
    for (const m of [1, 1.47, 2.09, 2.76]) ring(at, f * m * between(0.97, 1.03), between(0.010, 0.045) / m, g / m);
  }
  rustle(0.02, between(0.22, 0.34), 0.10, 0.75);
}

/**
 * Something heard once from somewhere in the room.
 * @param {{ at: number[], loud: number }} what  where in the world; how hard a step falls, or 9 for the foot of a halberd set down on stone
 * @param {{ elements: ArrayLike<number> }} ears the head's Matrix4
 */
export function clank({ at, loud }, ears) {
  if (!ctx || ctx.state !== 'running' || !Object.values(levelsNow).some(Boolean)) return;
  if (!plate.length) {
    for (let k = 0; k < 11; k++) {
      const b = ctx.createBuffer(1, ctx.sampleRate * 0.7, ctx.sampleRate);
      const d = b.getChannelData(0);
      if (k < 10) stride(d, ctx.sampleRate, k < 7);
      else { // wood shod with iron, set down on a flagstone
        snap(d, ctx.sampleRate, 0, 0.6, 0.003, 0.4);
        for (const [f, slow, g] of [[210, 0.05, 0.5], [540, 0.028, 0.28], [1240, 0.03, 0.2], [2870, 0.05, 0.12]]) for (let i = 0; i < slow * 7 * ctx.sampleRate; i++) d[i] += g * Math.min(1, i / 12) * Math.exp(-i / (slow * ctx.sampleRate)) * Math.sin((i * f * 6.283) / ctx.sampleRate);
      }
      plate.push(b);
    }
    const b = ctx.createBuffer(2, ctx.sampleRate * 2, ctx.sampleRate);
    for (let ch = 0; ch < 2; ch++) {
      const d = b.getChannelData(ch);
      let dull = 0;
      for (let i = 0; i < d.length; i++) {
        const t = i / ctx.sampleRate;
        dull += (Math.random() * 2 - 1 - dull) * (0.10 + 0.5 * Math.exp(-t * 4));
        d[i] = t < 0.012 ? 0 : dull * Math.exp(-t * 3.6) * Math.min(1, (2 - t) * 4);
      }
    }
    hall = new ConvolverNode(ctx, { buffer: b });
    chain(hall, gain(0.55), out);
  }
  const e = ears.elements;
  const v = [at[0] - e[12], at[1] - e[13], at[2] - e[14]];
  const [x, y, z] = [0, 4, 8].map((k) => v[0] * e[k] + v[1] * e[k + 1] + v[2] * e[k + 2]);
  const far = Math.hypot(x, y, z);
  const staff = loud > 2;
  const s = new AudioBufferSourceNode(ctx, { buffer: plate[staff ? 10 : loud < 0.8 ? 7 + Math.floor(Math.random() * 3) : Math.floor(Math.random() * 7)], playbackRate: between(0.93, 1.08) });
  const spot = new PannerNode(ctx, { panningModel: 'HRTF', distanceModel: 'inverse', refDistance: 1.6, rolloffFactor: 1.1, positionX: x, positionY: y, positionZ: z });
  const g = gain((staff ? 0.30 : 0.17 + 0.09 * loud) * between(0.8, 1.1));
  const dull = filter('lowpass', Math.max(2600, 11000 - far * 900));
  const back = gain(0.30); // the room answers about as loudly wherever they are
  chain(s, g, dull, spot, out);
  chain(dull, back, hall);
  s.onended = () => { spot.disconnect(); back.disconnect(); };
  s.start();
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
