// Weather, light and sound to suit the book. A mood changes every readingscape: rendered rooms relight themselves from
// their separate layers of light (see photo-place.js), and what is outside the window changes with it.
//
//   warm   strength of the candles, lamps and fires
//   sky    color and strength of daylight coming in; null keeps the place's own night
//   sun    color and strength of direct sunlight
//   view   picture beyond the glass, in public/views; null is drawn live: the thunderstorm, or a clear night without `flash`
//   seen   how bright that picture is
//   wet    drops on the glass; rain and snow fall outside; flash allows lightning
//   fire   how high the fire burns, 0 to 1; 1 if left out. A low one pops less and more softly
//   sound  levels for ambience.js; `hearth` is only heard in places that have a fire
export const MOODS = {
  storm: {
    label: 'Stormy', warm: 1, sky: null, sun: null, view: null, seen: 1, wet: 1, rain: 1, snow: 0, flash: true,
    sound: { rain: 1, wind: 1, hearth: 0.9 }, thunder: true,
  },
  sunny: {
    label: 'Sunny', warm: 0.16, sky: [2.4, 2.2, 1.95], sun: [0.85, 0.68, 0.48], view: 'sunny', seen: 0.17, wet: 0, rain: 0, snow: 0,
    sound: { piano: 0.6, birds: 0.5, hearth: 0.65 },
  },
  dusk: {
    label: 'Dusk', warm: 0.85, sky: [0.72, 0.54, 0.62], sun: [0.22, 0.075, 0.025], view: 'dusk', seen: 0.05, wet: 0, rain: 0, snow: 0,
    sound: { crickets: 0.7, wind: 0.15, hearth: 0.8 },
  },
  fog: {
    label: 'Foggy', warm: 0.75, sky: [1.0, 1.12, 1.2], sun: null, view: 'fog', seen: 0.062, wet: 0.6, rain: 0.35, snow: 0,
    sound: { rain: 0.4, wind: 0.25, hearth: 0.8 },
  },
  snow: {
    label: 'Snowy', warm: 0.8, sky: [1.4, 1.65, 2.0], sun: null, view: 'snow', seen: 0.085, wet: 0, rain: 0, snow: 1,
    sound: { wind: 0.55, hearth: 1 },
  },
  night: {
    label: 'Night', warm: 0.7, fire: 0.45, sky: null, sun: null, view: null, seen: 1, wet: 0, rain: 0, snow: 0, flash: false,
    sound: { crickets: 0.12, owl: 0.5, wind: 0.2, hearth: 0.8 },
  },
};

// Out in space the same six moods are six skies, with sounds of their own.
export const SKIES = {
  storm: { label: 'Storm cloud', sound: { space: 0.8, wind: 0.5, hearth: 0.9 } },
  sunny: { label: 'Golden', sound: { space: 0.7, hearth: 0.8 } },
  dusk: { label: 'Rose cloud', sound: { space: 1, hearth: 0.8 } },
  fog: { label: 'Teal mist', sound: { space: 1, wind: 0.12, hearth: 0.8 } },
  snow: { label: 'Icy', sound: { space: 0.9, wind: 0.25, hearth: 0.9 } },
  night: { label: 'Deep space', sound: { space: 0.9, hearth: 0.8 } },
};
