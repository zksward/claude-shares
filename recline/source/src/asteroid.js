// A camp on a small asteroid that flies through space: an armchair by a fire, a glass dome, a little rocket, and worlds and ships going by.
// The rock is a live room like the manor (see manor.js), made by scripts/places/asteroid3d; what passes is in src/space.
import { base as rooms, liveRoom } from './manor.js';

const SEATS = [ // right, height of the eyes, forward (metres), degrees to the right
  ['In the armchair by the fire', 2.1, 1.15, 1.7, -34], ['On the cushions', -2.0, 0.85, 1.5, 24], ['Under the glass dome', -8.12, 1.2, 3.12, 0], ['Among the crystals', 6.6, 1.35, 8.0, -20],
  ['On the bench at the bow', 0.6, 1.9, 19.6, 0], ['Beside the rocket', 6.8, 1.6, -3.2, -30], ['Lying on the blanket', 1.0, 0.45, -2.4, -20], ['Looking back from the stern', -1.5, 1.3, -18.8, 180],
];
// Besides the lights of any live room: `look` the sky behind it all, `heaven` changes to that, `drift` how much dust and ice flies past,
// `meteors` how often one falls, `shine` how much the worlds light the rock.
const base = { ...rooms, fire: 0.8, tint: [0.86, 0.80, 0.98], ember: 1, candle: [0.62, 0.66, 0.84], flame: 0.8, sky: [0.030, 0.036, 0.055], sun: [0.125, 0.122, 0.116], exposure: 6.8, haze: [0, 0, 0], fog: 0, air: 0.0016, open: 4, drift: 0.5, meteors: 0.35, shine: 0.32, look: 'deep' };
const LIGHT = {
  storm: { ...base, look: 'storm', sky: [0.036, 0.036, 0.062], sun: [0.06, 0.06, 0.075], flash: true, meteors: 2.6 },
  sunny: { ...base, look: 'gold', fire: 0.7, candle: [0.4, 0.44, 0.56], sky: [0.070, 0.058, 0.040], sun: [0.42, 0.34, 0.22], drift: 0.7, meteors: 0 },
  dusk: { ...base, look: 'rose', sky: [0.066, 0.036, 0.050], sun: [0.16, 0.12, 0.09] },
  fog: { ...base, look: 'teal', sky: [0.028, 0.056, 0.060], sun: [0.09, 0.105, 0.11], drift: 0.8 },
  snow: { ...base, look: 'ice', sky: [0.044, 0.056, 0.078], sun: [0.19, 0.20, 0.21], drift: 1.6 },
  night: { ...base },
};

export const asteroidLive = (dir) => liveRoom(dir, { seats: SEATS, light: LIGHT, flight: () => import('./space/flight.js') });
