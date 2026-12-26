// The castle chamber: a vaulted stone room by firelight, live like the manor (see manor.js), with two knights who walk through now and then.
// It was made by scripts/places/castle3d.
import { base as rooms, liveRoom } from './manor.js';

const SEATS = [ // right, height of the eyes, forward (metres), degrees to the right
  ['On the settle by the fire', -1.5, 1.18, 1.75, 50], ['In the great armchair', 2.35, 1.18, 2.75, -42], ['On the furs by the hearth', 1.35, 0.85, 2.7, -24], ['In the window seat', 5.35, 1.3, -0.2, -62],
  ['At the long table', 2.35, 1.18, -2.4, -48], ['In the high seat', 3.5, 1.38, -5.95, -22], ['At the lectern', -1.9, 1.6, -2.05, 8], ['By the great doors', 0.5, 1.62, -5.7, 0],
];
const base = { ...rooms, fire: 0.85, tint: [0.82, 0.82, 1.1], candle: [0.82, 0.90, 1.2], air: 0.0022, ember: 0.9 };
const LIGHT = {
  storm: { ...base },
  sunny: { ...base, fire: 0.5, candle: [0.30, 0.33, 0.42], flame: 0.4, sky: [7.8, 7.3, 6.5], sun: [4.6, 3.7, 2.5], beam: 0.0004, exposure: 7.5, haze: [0.010, 0.0095, 0.008], open: 2, seen: 0.8 },
  dusk: { ...base, fire: 0.85, sky: [1.0, 0.72, 0.82], sun: [0.55, 0.22, 0.08], beam: 0.003, seen: 0.7 },
  fog: { ...base, fire: 0.8, sky: [1.2, 1.3, 1.35], haze: [0.010, 0.011, 0.012], fog: 0.02, seen: 0.55 },
  snow: { ...base, fire: 0.95, sky: [1.5, 1.7, 2.0], seen: 0.6 },
  night: { ...base, fire: 0.66, tint: [0.95, 0.80, 0.85], ember: 1.5, candle: [0.62, 0.66, 0.82], flame: 0.7, sky: [0.26, 0.31, 0.42], sun: [0.075, 0.10, 0.15], beam: 0.0016, exposure: 7, night: true },
};

export const castleLive = (dir) => liveRoom(dir, { seats: SEATS, light: LIGHT, guests: 'Knights' });
