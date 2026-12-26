// Books and reading positions, kept in this browser only (IndexedDB). Falls back to memory where storage is blocked.
import { STYLES } from './styles.js';
import { PLACES } from './places.js';
import { MOODS } from './moods.js';
import { FONTS, THEMES, INKS } from './layout.js';

const memory = { books: new Map(), files: new Map() };
let dbPromise;

const open = () => (dbPromise ??= new Promise((resolve) => {
  try {
    const req = indexedDB.open('recline', 1);
    req.onupgradeneeded = () => {
      req.result.createObjectStore('books', { keyPath: 'id' });
      req.result.createObjectStore('files');
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => resolve(null);
  } catch { resolve(null); }
}));

async function run(store, mode, fn, fallback) {
  const db = await open();
  if (!db) return fallback(memory[store]);
  return new Promise((resolve, reject) => {
    const tx = db.transaction(store, mode);
    const req = fn(tx.objectStore(store));
    tx.oncomplete = () => resolve(req.result);
    tx.onerror = tx.onabort = () => reject(tx.error ?? new Error('Storage failed'));
  });
}

export const listBooks = async () => (await run('books', 'readonly', (s) => s.getAll(), (m) => [...m.values()]))
  .sort((a, b) => b.opened - a.opened);
export const getBook = (id) => run('books', 'readonly', (s) => s.get(id), (m) => m.get(id));
export const putBook = (b) => run('books', 'readwrite', (s) => s.put(b), (m) => m.set(b.id, b));
export const getFile = (id) => run('files', 'readonly', (s) => s.get(id), (m) => m.get(id));
export const putFile = (id, data) => run('files', 'readwrite', (s) => s.put(data, id), (m) => m.set(id, data));
export async function removeBook(id) {
  await run('books', 'readwrite', (s) => s.delete(id), (m) => m.delete(id));
  await run('files', 'readwrite', (s) => s.delete(id), (m) => m.delete(id));
}

const KEY = 'recline-settings';

export const DEFAULTS = {
  style: 'page',  font: 'serif', size: 52, leading: 1.5, justify: false, spread: false,
  theme: 'sepia', brightness: 0.85, distance: 1.5, scale: 1, place: 'dusk', sound: true, glide: false, guests: true,
  ink: 'auto', opacity: 1,
  mood: null, seats: {}, // mood null: whatever suits the place
};
export function loadSettings() {
  let s = { ...DEFAULTS };
  try { s = { ...s, ...JSON.parse(localStorage.getItem(KEY)) }; } catch { /* start fresh */ }
  // A saved choice may no longer exist after an update.
  for (const [key, known] of [['style', STYLES], ['place', PLACES], ['font', FONTS], ['theme', THEMES], ['ink', INKS]]) {
    if (!Object.hasOwn(known, s[key])) s[key] = DEFAULTS[key];
  }
  if (!Object.hasOwn(MOODS, s.mood ?? '')) s.mood = null;
  if (!s.seats || typeof s.seats !== 'object') s.seats = {};
  return s;
}
export function saveSettings(s) {
  try { localStorage.setItem(KEY, JSON.stringify(s)); } catch { /* settings just won't persist */ }
}
