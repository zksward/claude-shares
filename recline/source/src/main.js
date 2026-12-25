import '@fontsource/literata/latin-400.css';
import '@fontsource/literata/latin-400-italic.css';
import '@fontsource/literata/latin-700.css';
import '@fontsource/literata/latin-700-italic.css';
import '@fontsource/atkinson-hyperlegible-next/latin-400.css';
import '@fontsource/atkinson-hyperlegible-next/latin-400-italic.css';
import '@fontsource/atkinson-hyperlegible-next/latin-700.css';
import '@fontsource/atkinson-hyperlegible-next/latin-700-italic.css';
import '@fontsource/lexend/latin-400.css';
import '@fontsource/lexend/latin-700.css';
import '@fontsource/opendyslexic/latin-400.css';
import '@fontsource/opendyslexic/latin-400-italic.css';
import '@fontsource/opendyslexic/latin-700.css';
import '@fontsource/opendyslexic/latin-700-italic.css';
import './style.css';
import { openEpub, zipBook } from './epub.js';
import { loadFonts } from './layout.js';
import { PLACES } from './places.js';
import { Reader } from './reader.js';
import * as store from './store.js';

const $ = (id) => document.getElementById(id);
const say = (text) => { $('status').textContent = text; };
const settings = store.loadSettings();
const fonts = loadFonts();
let reader;
let openId = null;
let saveTimer;
let latest = null;

async function addFile(data) {
  const book = await openEpub(data);
  const id = `${book.title}|${book.author}|${data.byteLength}`;
  if (!await store.getBook(id)) {
    await store.putFile(id, data);
    await store.putBook({ id, title: book.title, author: book.author, cover: book.cover, pos: null, progress: 0, opened: Date.now() });
  }
  return id;
}

async function readFile(file) {
  try { return await file.arrayBuffer(); } catch {
    // Quest Browser has refused to hand over files with extensions it doesn't know; it goes by name alone.
    throw new Error('this browser wouldn’t let the page read the file. Rename it to end in .png and add it again.');
  }
}

async function addFiles(files) {
  const problems = [];
  let added = 0;
  for (const f of files) {
    say(`Adding ${f.name}…`);
    try { await addFile(await readFile(f)); added++; } catch (e) { problems.push(`${f.name}: ${e.message}`); }
  }
  await renderShelf();
  say(problems.length ? problems.join(' ') : `Added ${added} ${added === 1 ? 'book' : 'books'}.`);
  if (added) navigator.storage?.persist?.().catch(() => {});
}

let covers = [];
async function renderShelf() {
  covers.forEach(URL.revokeObjectURL);
  covers = [];
  const books = await store.listBooks();
  $('shelf').replaceChildren(...books.map((b) => {
    const li = document.createElement('li');
    const open = document.createElement('button');
    open.className = 'open';
    const cover = document.createElement('span');
    cover.className = 'cover';
    if (b.cover) {
      const img = new Image();
      img.alt = '';
      img.src = URL.createObjectURL(b.cover);
      covers.push(img.src);
      cover.append(img);
    } else {
      const t = document.createElement('span');
      t.textContent = b.title;
      cover.append(t);
    }
    const name = document.createElement('span');
    name.className = 'name';
    name.textContent = b.title;
    const by = document.createElement('span');
    by.className = 'by';
    by.textContent = [b.author, b.progress > 0 && `${Math.round(b.progress * 100)}% read`].filter(Boolean).join(' · ');
    open.append(cover, name, by);
    open.addEventListener('click', () => openBook(b.id));
    const remove = document.createElement('button');
    remove.className = 'remove';
    remove.textContent = 'Remove';
    remove.setAttribute('aria-label', `Remove ${b.title}`);
    remove.addEventListener('click', async () => {
      if (remove.dataset.sure) { await store.removeBook(b.id); await renderShelf(); return; }
      remove.dataset.sure = '1';
      remove.textContent = 'Remove for good?';
      setTimeout(() => { delete remove.dataset.sure; remove.textContent = 'Remove'; }, 4000);
    });
    li.append(open, remove);
    return li;
  }));
}

async function flush() {
  clearTimeout(saveTimer);
  if (!latest) return;
  const { id, pos, progress } = latest;
  latest = null;
  const b = await store.getBook(id);
  if (b) await store.putBook({ ...b, pos, progress, opened: Date.now() });
}

async function openBook(id) {
  say('Opening…');
  try {
    await flush();
    const [record, data] = await Promise.all([store.getBook(id), store.getFile(id), fonts]);
    const book = await openEpub(data);
    $('library').hidden = true;
    $('stage').hidden = $('hud').hidden = false;
    reader ??= new Reader($('stage'), settings, {
      onMove: (pos, progress) => {
        latest = { id: openId, pos: { ...pos }, progress };
        clearTimeout(saveTimer);
        saveTimer = setTimeout(flush, 500);
      },
      onSettings: store.saveSettings,
      onClose: closeBook,
      books: store.listBooks,
      onOpen: openBook,
      onSession: (on) => { $('hud').hidden = on || $('stage').hidden; if (!on) flush(); },
    });
    openId = reader.bookId = id;
    await reader.open(book, record.pos);
    document.title = `${book.title}: Recline`;
    if (reader.session) $('hud').hidden = true;
    say('');
  } catch (e) {
    console.error(e);
    if (!reader?.session) await closeBook();
    say(e.message);
  }
}

async function closeBook() {
  reader?.rest();
  await flush();
  $('stage').hidden = $('hud').hidden = true;
  $('library').hidden = false;
  document.title = 'Recline: read in VR';
  await renderShelf();
}

async function checkXr() {
  const can = async (mode) => { try { return !!await navigator.xr?.isSessionSupported(mode); } catch { return false; } };
  const [vr, ar] = await Promise.all([can('immersive-vr'), can('immersive-ar')]);
  $('vr').hidden = !vr;
  $('ar').hidden = !ar;
  $('xr-note').textContent = vr || ar ? '' : window.top !== window ? 'Flat preview. VR needs the hosted version.' : 'Open this page in your headset’s browser to read in VR.';
}

const enter = (mode) => reader.enter(mode).catch((e) => { $('xr-note').textContent = `Couldn’t start: ${e.message}`; });
$('vr').addEventListener('click', () => enter('immersive-vr'));
$('ar').addEventListener('click', () => enter('immersive-ar'));
$('back').addEventListener('click', closeBook);
$('file').addEventListener('change', async (e) => { await addFiles([...e.target.files]); e.target.value = ''; });
addEventListener('dragover', (e) => { e.preventDefault(); document.body.classList.add('drop'); });
addEventListener('dragleave', (e) => { if (!e.relatedTarget) document.body.classList.remove('drop'); });
addEventListener('drop', (e) => {
  e.preventDefault();
  document.body.classList.remove('drop');
  if (e.dataTransfer.files.length) { if (!$('stage').hidden) closeBook(); addFiles([...e.dataTransfer.files]); }
});
addEventListener('keydown', (e) => {
  if ($('stage').hidden || e.target.closest?.('button')) return;
  const act = {
    ArrowRight: () => reader.turn(1), ' ': () => reader.turn(1), PageDown: () => reader.turn(1),
    ArrowLeft: () => reader.turn(-1), PageUp: () => reader.turn(-1),
    Escape: () => (reader.mode ? reader.setMode(null) : closeBook()),
  }[e.key];
  if (act) { e.preventDefault(); act(); }
});
addEventListener('visibilitychange', () => { if (document.hidden) flush(); });
navigator.xr?.addEventListener?.('devicechange', checkXr);

if (import.meta.env.DEV) Object.assign(window, { __app: () => ({ reader, openBook, addFile, store, places: Object.keys(PLACES).filter((id) => !PLACES[id].draft) }) });

await checkXr();
const seeded = () => { try { return !!localStorage.getItem('recline-seeded'); } catch { return false; } };
if (!seeded() && !(await store.listBooks()).length) {
  try {
    await addFile(await zipBook(await (await fetch(new URL('./sample.json', document.baseURI))).json()));
    try { localStorage.setItem('recline-seeded', '1'); } catch { /* storage is blocked */ }
  } catch { /* the sample is optional */ }
}
await renderShelf();
