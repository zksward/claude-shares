// The 3D reader: page, controls, pointing (controllers, hands, mouse) and WebXR sessions.
import * as THREE from 'three';
import { PAGE, FONTS, THEMES, INKS, inkOf, seeThrough } from './layout.js';
import { BookView } from './book-view.js';
import { Panel, roundedPlane, canvasTexture } from './panel.js';
import { makePlaces, PLACES } from './places.js';
import { EYE } from './photo-place.js';
import * as ambience from './ambience.js';
import { MOODS, SKIES } from './moods.js';
import { STYLES, isSpread, setPaper } from './styles.js';

const thumbs = {};
for (const [path, url] of Object.entries(import.meta.glob('./thumbs/*.jpg', { eager: true, import: 'default' }))) {
  const img = new Image();
  img.src = url;
  thumbs[path.match(/([^/]+)\.jpg$/)[1]] = img;
}


const PAGE_H = 1.24; // metres at scale 1, seen from 1.5 m
const PAGE_W = (PAGE_H * PAGE.w) / PAGE.h;
const STEP = Math.PI / 6; // one flick of the left stick
const REST = { yaw: 0, pitch: -0.09 }; // flat view: frames the page and the controls below it
const NIGHT = new THREE.Color(0x040406);
const BAR_W = 1.12;
const UP = new THREE.Vector3(0, 1, 0);
const clamp = THREE.MathUtils.clamp;
const SPOT = new THREE.Vector3();
const HEARTH = [0, 0, 0];

export class Reader {
  /**
   * @param {object} hooks onMove(pos, progress), onSettings(settings), onClose(), books(), onOpen(id), onSession(active)
   */
  constructor(canvas, settings, hooks) {
    this.settings = settings;
    this.hooks = hooks;
    this.view = null;
    this.mode = null; // which menu is open: 'books' | 'contents' | 'text' | 'view' | 'places'
    this.scroll = 0;
    this.busy = Promise.resolve();
    this.dirty = true;

    const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
    this.renderer = renderer;
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    renderer.xr.enabled = true;
    // Small text needs every pixel: render above the default eye-buffer size and never blur the periphery.
    renderer.xr.setFramebufferScaleFactor(1.4);
    renderer.xr.setFoveation(0);

    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(60, 1, 0.05, 200);
    this.camera.position.set(0, 1.5, 0);
    this.look = { ...REST };
    this.places = makePlaces();
    this.scene.add(this.places.group);

    // Everything the reader touches hangs off `desk`, whose origin is the centre of the page.
    this.desk = new THREE.Group();
    this.scene.add(this.desk);
    this.head = new THREE.Matrix4().makeTranslation(0, 1.5, 0);
    this.needsPlacing = true;
    this.facing = { at: 0, to: 0 }; // how far the left stick has turned the surroundings, and where it is taking them

    this.sheets = [0, 1, 2].map(() => {
      const c = document.createElement('canvas');
      return { canvas: c, ctx: c.getContext('2d'), texture: null, key: null };
    });
    this.bar = new Panel(renderer, BAR_W, 0.095, (w, h) => this.barWidgets(w, h));
    this.menu = new Panel(renderer, 0.86, 0.98, (w, h) => this.menuWidgets(w, h));
    this.menu.mesh.position.z = 0.12; // clear of the Book style's raised pages
    this.menu.mesh.visible = false;
    this.handle = new THREE.Mesh(roundedPlane(0.3, 0.018, 0.009), new THREE.MeshBasicMaterial({ color: 0x8d8a86 }));
    // The visible handle is slim; what you can hit is much larger.
    this.handleHit = new THREE.Mesh(new THREE.PlaneGeometry(0.42, 0.07), new THREE.MeshBasicMaterial({ transparent: true, opacity: 0, depthWrite: false }));
    this.handleHit.userData.handle = true;
    this.desk.add(this.bar.mesh, this.menu.mesh, this.handle, this.handleHit);

    this.raycaster = new THREE.Raycaster();
    this.pointers = [0, 1].map((i) => this.makePointer(i));
    this.mouse = { matrix: new THREE.Matrix4(), hit: null };
    this.bindMouse(canvas);

    this.applyLook();
    addEventListener('resize', () => this.resize());
    addEventListener('visibilitychange', () => this.listen());
    this.resize();
    renderer.setAnimationLoop((t, frame) => this.tick(t, frame));
  }

  // ---- Book -------------------------------------------------------------------------------

  async open(book, pos) {
    this.sheets.forEach((s) => { s.key = null; });
    this.bookSerial = (this.bookSerial ?? 0) + 1;
    this.view = new BookView(book, this.settings, pos);
    this.resting = false;
    this.setMode(null);
    await this.refresh();
  }

  /** Run page work one at a time, so quick presses queue instead of racing. */
  queue(fn) {
    this.busy = this.busy.then(fn).catch((e) => console.error(e));
    return this.busy;
  }

  refresh() {
    return this.queue(async () => { await this.view.sync(); await this.show(); });
  }

  turn(delta) {
    if (!this.view || this.pending > 2) return this.busy;
    this.pending = (this.pending ?? 0) + 1;
    return this.queue(async () => {
      try { if (await this.view.turn(delta)) await this.show(delta); } finally { this.pending--; }
    });
  }

  goTo(entry) {
    return this.queue(async () => { await this.view.goTo(entry.index, entry.hash); await this.show(); });
  }

  key(v) { return `${this.bookSerial}|${v.index}|${v.page}|${this.view.layoutKey()}|${this.settings.theme}|${inkOf(this.settings)}|${seeThrough(this.settings)}|${this.view.step}`; }

  async sheet(v, keep) {
    const key = this.key(v);
    let s = this.sheets.find((x) => x.key === key);
    if (s) return s;
    s = this.sheets.find((x) => !keep.includes(x.key));
    const w = PAGE.w * this.view.step;
    if (s.canvas.width !== w || s.canvas.height !== PAGE.h) {
      s.canvas.width = w;
      s.canvas.height = PAGE.h;
      s.texture?.dispose();
      s.texture = canvasTexture(this.renderer, s.canvas);
    }
    s.key = null;
    await this.view.draw(s.ctx, v);
    s.texture.needsUpdate = true;
    s.key = key;
    this.renderer.initTexture(s.texture); // upload now, so the turn itself doesn't hitch
    return s;
  }

  async show(turned = 0) {
    const { view } = this;
    this.body?.finish?.(); // a page still in the air holds on to a sheet we may be about to repaint
    const now = { index: view.pos.index, page: view.page };
    const sheet = await this.sheet(now, []);
    this.shape();
    if (turned && this.body.turn) this.body.turn(sheet.texture, turned);
    else this.body.show(sheet.texture);
    this.texture = sheet.texture;
    this.bar.draw();
    this.dirty = true;
    this.hooks.onMove?.(view.pos, view.progress);
    // Get the neighbours ready while the reader is reading.
    clearTimeout(this.idle);
    this.idle = setTimeout(() => this.queue(async () => {
      if (view !== this.view) return;
      const next = await view.peek(1);
      const prev = await view.peek(-1);
      const keep = [now, next, prev].filter(Boolean).map((v) => this.key(v));
      if (next) await this.sheet(next, keep);
      if (prev) await this.sheet(prev, keep);
    }), 120);
  }

  shape() {
    const s = this.settings;
    const style = STYLES[s.style];
    const shape = `${s.style}|${isSpread(s)}`;
    if (shape !== this.shaped) {
      this.shaped = shape;
      this.body?.group.traverse((o) => { o.geometry?.dispose(); o.material?.dispose(); });
      this.body?.group.removeFromParent();
      this.body = style.build(PAGE_W, PAGE_H, isSpread(s) ? 2 : 1);
      for (const m of this.body.hits) m.userData.page = true;
      this.desk.add(this.body.group);
    }
    setPaper(THEMES[s.theme].bg, s.opacity);
    this.body.tint(s.brightness, THEMES[s.theme].bg, s.opacity >= 1);
    this.bar.mesh.position.set(0, -PAGE_H / 2 - 0.085, 0.05);
    this.bar.mesh.rotation.x = -0.3;
    this.handle.position.set(0, -PAGE_H / 2 - 0.17, 0.08);
    this.handleHit.position.copy(this.handle.position);
    this.desk.scale.setScalar(s.scale * style.scale);
    this.places.set(this.passthrough ? null : s.place);
    this.settle();
    this.listen();
    this.clearFloor();
    this.scene.background = this.passthrough ? null : NIGHT;
  }

  get mood() { return this.settings.mood ?? PLACES[this.settings.place].mood ?? null; }

  /** Take the chosen seat, in the chosen weather. */
  settle() {
    const room = this.places.current?.userData;
    if (!room?.move) return;
    const redraw = () => { if (this.mode === 'places') { this.menu.draw(); this.dirty = true; } };
    room.info.then(redraw, () => {});
    if (room.guests) room.guests.on = this.settings.guests;
    room.move(this.settings.seats[this.settings.place] ?? 0, this.mood, this.renderer).then(redraw).catch((e) => console.error('This place could not be loaded', e));
  }

  // ---- Controls ---------------------------------------------------------------------------

  set(change) {
    if ('place' in change || 'seats' in change) { this.facing = { at: 0, to: 0 }; this.clearFloor(); }
    const soft = seeThrough(this.settings);
    Object.assign(this.settings, change);
    const relayout = ['font', 'size', 'leading', 'justify', 'theme', 'ink', 'spread', 'style'].some((k) => k in change) || soft !== seeThrough(this.settings);
    this.hooks.onSettings?.(this.settings);
    this.menu.draw();
    if (!relayout) this.shape(); // otherwise wait for the new pages, so shape and texture change together
    this.dirty = true;
    if (relayout && this.view) this.refresh();
  }

  setStyle(id) {
    if (id === this.settings.style) return;
    this.set({ style: id, scale: 1 });
    this.setDistance(STYLES[id].distance);
  }

  setMode(mode) {
    this.mode = this.mode === mode ? null : mode;
    this.scroll = 0;
    if (this.mode === 'contents') {
      const { toc } = this.view.book;
      const here = toc.findLastIndex((t) => t.index <= this.view.pos.index);
      this.scroll = Math.max(0, Math.floor(here / 9) * 9);
    }
    const draw = () => {
      this.menu.mesh.visible = !!this.mode;
      if (this.mode) this.menu.draw();
      this.bar.draw();
      this.dirty = true;
    };
    if (this.mode === 'books') Promise.resolve(this.hooks.books()).then((b) => { this.bookList = b; draw(); });
    else draw();
  }

  barWidgets(w, h) {
    const items = [
      ['books', 'Books', () => this.setMode('books')],
      ['contents', 'Contents', () => this.setMode('contents')],
      ['text', 'Text', () => this.setMode('text')],
      ['view', 'View', () => this.setMode('view')],
      ['places', 'Places', () => this.setMode('places')],
      ['place', 'Bring here', () => this.recenter()],
      ['exit', this.session ? 'Exit VR' : 'Close', () => (this.session ? this.session.end() : this.hooks.onClose())],
    ];
    const pad = 12;
    const cw = (w - pad * 2) / items.length;
    return items.map(([id, label, act], i) => ({
      id, label, act, on: this.mode === id, quiet: true, size: 36, x: pad + i * cw + 3, y: pad, w: cw - 6, h: h - pad * 2,
    }));
  }

  menuWidgets(w) {
    const out = [];
    const m = 44;
    const iw = w - m * 2;
    const title = { contents: 'Contents', books: 'Books', text: 'Text', view: 'View', places: 'Places' }[this.mode] ?? '';
    out.push({ label: title, align: 'left', pad: 0, bold: true, size: 48, x: m, y: 30, w: iw - 120, h: 80 });
    out.push({ id: 'x', label: '×', size: 58, quiet: true, x: w - m - 84, y: 28, w: 84, h: 84, act: () => this.setMode(null) });
    let y = 134;
    const label = (text, value) => {
      out.push({ label: text, soft: true, align: 'left', pad: 0, size: 32, x: m, y, w: iw, h: 40 });
      if (value) out.push({ label: value, align: 'right', pad: 0, size: 32, x: m, y, w: iw, h: 40 });
      y += 48;
    };
    const row = (cells, h = 84) => {
      const gap = 14;
      const cw = (iw - gap * (cells.length - 1)) / cells.length;
      cells.forEach((c, i) => out.push({ x: m + i * (cw + gap), y, w: cw, h, ...c }));
      y += h + 26;
    };
    const s = this.settings;
    const step = (key, delta, lo, hi) => () => this.set({ [key]: Math.round(clamp(s[key] + delta, lo, hi) * 100) / 100 });
    const stepper = (text, value, key, delta, lo, hi, less, more) => {
      label(text, value);
      row([{ id: `${key}-`, label: less, act: step(key, -delta, lo, hi) }, { id: `${key}+`, label: more, act: step(key, delta, lo, hi) }]);
    };

    const pager = (count, per) => {
      const move = (d) => () => { this.scroll = clamp(this.scroll + d * per, 0, Math.floor((count - 1) / per) * per); this.menu.draw(); this.dirty = true; };
      row([
        { id: 'up', label: 'Earlier', act: move(-1) },
        { label: `${this.scroll / per + 1} of ${Math.ceil(count / per)}`, soft: true, size: 32 },
        { id: 'down', label: 'Later', act: move(1) },
      ]);
    };

    if (this.mode === 'text') {
      label('Font');
      const fonts = Object.entries(FONTS).map(([id, f]) => ({ id, label: f.label, face: f.css, on: s.font === id, act: () => this.set({ font: id }) }));
      row(fonts.slice(0, 2), 92);
      y -= 12;
      row(fonts.slice(2), 92);
      stepper('Size', `${s.size}`, 'size', 4, 36, 96, 'Smaller', 'Larger');
      stepper('Line spacing', s.leading.toFixed(1), 'leading', 0.1, 1.2, 2.2, 'Tighter', 'Looser');
      label('Alignment');
      row([
        { id: 'rag', label: 'Left aligned', on: !s.justify, act: () => this.set({ justify: false }) },
        { id: 'just', label: 'Justified', on: s.justify, act: () => this.set({ justify: true }) },
      ]);
      label('Text color', INKS[s.ink].label);
      row(Object.entries(INKS).map(([id, t]) => ({
        id: `ink-${id}`, label: id === 'auto' ? 'Match' : '', swatch: t.ink, size: 32, on: s.ink === id, act: () => this.set({ ink: id }),
      })));
    } else if (this.mode === 'view') {
      label('Style');
      row(Object.entries(STYLES).map(([id, t]) => ({ id: `s-${id}`, label: t.label, on: s.style === id, act: () => this.setStyle(id) })));
      if (!STYLES[s.style].spread) {
        label('Pages');
        row([
          { id: 'one', label: 'One', on: !s.spread, act: () => this.set({ spread: false }) },
          { id: 'two', label: 'Two', on: s.spread, act: () => this.set({ spread: true }) },
        ]);
      }
      label('Page color');
      row(Object.entries(THEMES).map(([id, t]) => ({ id, label: t.label, on: s.theme === id, act: () => this.set({ theme: id }) })));
      stepper('Page brightness', `${Math.round(s.brightness * 100)}%`, 'brightness', 0.1, 0.25, 1, 'Dimmer', 'Brighter');
      stepper('Page opacity', s.opacity ? `${Math.round(s.opacity * 100)}%` : 'Clear', 'opacity', 0.1, 0, 1, 'More see-through', 'More solid');
      stepper('Page size', `${Math.round(s.scale * 100)}%`, 'scale', 0.1, 0.5, 2, 'Smaller', 'Larger');
      label('Distance', `${s.distance.toFixed(1)} m`);
      row([
        { id: 'near', label: 'Closer', act: () => this.setDistance(s.distance - 0.2) },
        { id: 'far', label: 'Farther', act: () => this.setDistance(s.distance + 0.2) },
      ]);
    } else if (this.mode === 'places') {
      if (!this.passthrough) {
        out.push({ id: 'sound', label: s.sound ? 'Sound on' : 'Sound off', on: s.sound, size: 34, x: w - m - 84 - 250, y: 30, w: 230, h: 80, act: () => this.set({ sound: !s.sound }) });
        out.push({ id: 'glide', label: s.glide ? 'Stick: smooth' : 'Stick: steps', size: 34, x: w - m - 84 - 520, y: 30, w: 254, h: 80, act: () => this.set({ glide: !s.glide }) });
      }
      const all = Object.entries(PLACES);
      const per = 4;
      if (this.passthrough) label('You’re reading in your own room. These are for VR.');
      const speed = !this.passthrough && this.places.current?.userData.stats?.(); // how fast it ran just before the menu opened
      label('Mood', speed?.fps ? `${Math.round(speed.fps)} fps, detail ${3 - speed.level} of 3` : undefined);
      row(Object.entries(MOODS).map(([id, t]) => ({ id: `m-${id}`, label: (PLACES[s.place].space ? SKIES[id] : t).label, size: 32, on: this.mood === id, act: () => this.set({ mood: id }) })), 78);
      const seats = this.places.current?.userData.seats;
      if (seats?.length > 1) {
        const k = Math.min(s.seats[s.place] ?? 0, seats.length - 1);
        const go = (d) => () => this.set({ seats: { ...s.seats, [s.place]: (k + d + seats.length) % seats.length } });
        label('Seat', `${k + 1} of ${seats.length}`);
        out.push({ id: 'seat-', label: '‹', size: 52, x: m, y, w: 90, h: 78, act: go(-1) });
        out.push({ label: seats[k], size: 36, x: m + 100, y, w: iw - 200, h: 78 });
        out.push({ id: 'seat+', label: '›', size: 52, x: m + iw - 90, y, w: 90, h: 78, act: go(1) });
        y += 104;
      }
      const { guests, flight } = this.passthrough ? {} : this.places.current?.userData ?? {};
      if (guests) { // people who now and then walk through
        const each = (iw - 20) / 2;
        out.push({ id: 'guests', label: s.guests ? `${guests.name}: now and then` : `${guests.name}: never`, size: 34, on: s.guests, x: m, y, w: each, h: 78, act: () => { this.set({ guests: !s.guests }); guests.on = this.settings.guests; } });
        out.push({ id: 'call', label: guests.here ? 'They are here' : 'Call them in now', size: 34, x: m + each + 20, y, w: each, h: 78, act: () => { if (!guests.here) { guests.call(); this.setMode(null); } } });
        y += 104;
      }
      if (flight?.next) { // out in space: what is going by, and on to the next sight
        const each = (iw - 20) / 2;
        const { now, next } = flight;
        out.push({ id: 'onward', label: `Fly on to ${next.name.replace(/^(The|A|An) /, (a) => a.toLowerCase())}`, size: 32, x: m, y, w: each, h: 78, act: () => { flight.onward(); this.setMode(null); } });
        out.push({ id: 'call', label: now?.ship === 'A flying saucer' ? 'A saucer is here' : 'Call a flying saucer', size: 32, x: m + each + 20, y, w: each, h: 78, act: () => { flight.call(); this.setMode(null); } });
        y += 104;
      }
      all.slice(this.scroll, this.scroll + per).forEach(([id, p], i) => {
        const cw = (iw - 20) / 2;
        const ch = 232;
        out.push({
          id: `p-${id}`, label: p.label, image: thumbs[id], on: s.place === id, size: 34,
          x: m + (i % 2) * (cw + 20), y: y + Math.floor(i / 2) * (ch + 20), w: cw, h: ch, act: () => this.set({ place: id }),
        });
      });
      y += 2 * 252;
      if (all.length > per) pager(all.length, per);
    } else if (this.mode === 'contents' || this.mode === 'books') {
      const per = 9;
      const rows = this.mode === 'books'
        ? (this.bookList ?? []).map((b) => ({ title: b.title, note: `${Math.round((b.progress ?? 0) * 100)}%`, on: b.id === this.bookId, act: () => { this.setMode(null); this.hooks.onOpen(b.id); } }))
        : this.view.book.toc.map((t) => ({ title: t.title, depth: t.depth, on: t === this.current(), act: () => { this.setMode(null); this.goTo(t); } }));
      rows.slice(this.scroll, this.scroll + per).forEach((r, i) => {
        out.push({ id: `r${i}`, label: r.title, note: r.note, on: r.on, quiet: true, align: 'left', pad: 24 + (r.depth ?? 0) * 34, size: 36, x: m - 12, y, w: iw + 24, h: 84, act: r.act });
        y += 90;
      });
      y = 134 + per * 90 + 14;
      if (rows.length > per) pager(rows.length, per);
    }
    return out;
  }

  current() {
    const { view } = this;
    const title = view.sectionTitle(view.pos.index, view.pos.offset);
    return view.book.toc.findLast((t) => t.index <= view.pos.index && t.title === title);
  }

  // ---- Placement --------------------------------------------------------------------------

  headPos() { return new THREE.Vector3().setFromMatrixPosition(this.head); }

  /** Put the page in front of wherever the reader is looking, including straight up or lying on one side. */
  recenter() {
    const q = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().extractRotation(this.head));
    const fwd = new THREE.Vector3(0, 0, -1).applyQuaternion(q);
    const up = new THREE.Vector3(0, 1, 0).applyQuaternion(q);
    const upright = Math.abs(fwd.y) < 0.5 && up.y > 0.8;
    if (upright) {
      // Sitting: square to the horizon and slightly low, which is easier on the neck.
      fwd.y = 0;
      fwd.normalize();
      fwd.y = -0.06;
      fwd.normalize();
      up.copy(UP);
    }
    this.desk.position.copy(this.headPos()).addScaledVector(fwd, this.settings.distance);
    this.face(up);
    // Which way a rendered room should face: ahead, or towards the feet of someone lying on their back.
    const ahead = Math.abs(fwd.y) < 0.8 ? fwd : up.clone().multiplyScalar(-Math.sign(fwd.y));
    const { x, y, z } = this.headPos();
    this.seat = { x, y, z, turn: Math.atan2(-ahead.x, -ahead.z) };
    this.facing = { at: 0, to: 0 };
    this.clearFloor();
    this.dirty = true;
  }

  /** Lower the surroundings if the page would dip through the floor, as it does when reading from a bed. */
  clearFloor() {
    this.desk.updateMatrixWorld();
    const x = Math.max(BAR_W, PAGE_W * (isSpread(this.settings) ? 2 : 1)) / 2;
    let low = Infinity;
    for (const [cx, cy] of [[-x, PAGE_H / 2], [x, PAGE_H / 2], [-x, -PAGE_H / 2 - 0.2], [x, -PAGE_H / 2 - 0.2]]) {
      low = Math.min(low, this.desk.localToWorld(new THREE.Vector3(cx, cy, 0)).y);
    }
    const { group } = this.places;
    const { at } = this.facing;
    if (this.places.seated) {
      if (this.seat) {
        group.position.set(this.seat.x, this.seat.y - EYE, this.seat.z);
        group.rotation.y = this.seat.turn + at;
      }
      return;
    }
    const { x: hx, z: hz } = this.seat ?? { x: 0, z: 0 };
    group.position.set(hx - hx * Math.cos(at) - hz * Math.sin(at), Math.min(0, low - 0.1), hz + hx * Math.sin(at) - hz * Math.cos(at));
    group.rotation.y = at;
  }

  face(up) {
    const z = this.headPos().sub(this.desk.position).normalize();
    if (!up) {
      up = UP.clone().applyQuaternion(this.desk.quaternion);
      if (Math.abs(z.y) < 0.6 && up.y > 0.7) up.copy(UP);
    }
    const x = new THREE.Vector3().crossVectors(up, z).normalize();
    const y = new THREE.Vector3().crossVectors(z, x);
    this.desk.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, z));
  }

  setDistance(d, save = true) {
    d = clamp(d, 0.6, 8);
    const dir = this.desk.position.clone().sub(this.headPos()).normalize();
    this.desk.position.copy(this.headPos()).addScaledVector(dir, d);
    this.clearFloor();
    if (save) this.set({ distance: Math.round(d * 100) / 100 });
    else this.settings.distance = d;
    this.dirty = true;
  }

  startGrab(matrix) {
    this.grab = { matrix, local: this.desk.position.clone().applyMatrix4(matrix.clone().invert()) };
  }

  endGrab() {
    if (!this.grab) return;
    this.grab = null;
    this.clearFloor();
    this.set({ distance: clamp(this.desk.position.distanceTo(this.headPos()), 0.6, 8) });
  }

  // ---- Pointing ---------------------------------------------------------------------------

  cast(matrix) {
    const { ray } = this.raycaster;
    ray.origin.setFromMatrixPosition(matrix);
    ray.direction.set(0, 0, -1).transformDirection(matrix);
    this.scene.updateMatrixWorld();
    const targets = [this.bar.mesh, this.handleHit, ...(this.menu.visible ? [this.menu.mesh] : this.body?.hits ?? [])];
    const hit = this.raycaster.intersectObjects(targets.filter((o) => o.visible), false)[0];
    if (!hit) return null;
    const { panel, page, handle } = hit.object.userData;
    return { ...hit, panel, page, handle, widget: panel?.at(hit.uv) ?? null };
  }

  press(hit, matrix) {
    if (!hit) return false;
    if (hit.handle) this.startGrab(matrix);
    else if (hit.widget) hit.widget.act();
    else if (hit.page) this.turn(hit.uv.x < (this.body.split ?? 0.3) ? -1 : 1);
    return true;
  }

  makePointer(i) {
    const ctrl = this.renderer.xr.getController(i);
    const line = new THREE.Mesh(
      new THREE.CylinderGeometry(0.0012, 0.0018, 1, 8).rotateX(-Math.PI / 2).translate(0, 0, -0.5),
      new THREE.MeshBasicMaterial({ color: 0xe0a868, transparent: true, opacity: 0.45, depthWrite: false }),
    );
    const wand = new THREE.Mesh(
      new THREE.CapsuleGeometry(0.012, 0.07, 6, 12).rotateX(Math.PI / 2).translate(0, 0, 0.04),
      new THREE.MeshBasicMaterial({ color: 0x4a4d59 }),
    );
    const dot = new THREE.Mesh(new THREE.CircleGeometry(0.006, 20), new THREE.MeshBasicMaterial({ color: 0xe0a868, transparent: true, depthTest: false }));
    dot.renderOrder = 10;
    ctrl.add(line, wand);
    this.scene.add(ctrl, dot);
    line.visible = wand.visible = dot.visible = false;
    const p = { ctrl, line, wand, dot, source: null, hit: null, held: [], still: 0, last: new THREE.Vector3() };
    ctrl.addEventListener('connected', (e) => { p.source = e.data; });
    ctrl.addEventListener('disconnected', () => { p.source = null; if (this.grab?.by === p) this.endGrab(); });
    ctrl.addEventListener('selectstart', () => {
      p.hit = this.cast(ctrl.matrixWorld);
      p.still = 0;
      if (this.press(p.hit, ctrl.matrixWorld)) { if (this.grab) this.grab.by = p; return; }
      // Aiming isn't needed with a controller: any trigger pull turns the page. A stray pinch does nothing.
      if (p.source && !p.source.hand && p.source.gamepad && !this.menu.visible) this.turn(1);
    });
    ctrl.addEventListener('selectend', () => { if (this.grab?.by === p) this.endGrab(); });
    ctrl.addEventListener('squeezestart', () => { this.startGrab(ctrl.matrixWorld); this.grab.by = p; });
    ctrl.addEventListener('squeezeend', () => { if (this.grab?.by === p) this.endGrab(); });
    return p;
  }

  updatePointer(p, dt) {
    const on = !!p.source && p.ctrl.visible;
    p.hit = on && !this.grab ? this.cast(p.ctrl.matrixWorld) : null;
    p.wand.visible = on && !p.source.hand && p.source.targetRayMode === 'tracked-pointer';
    const moved = p.hit ? p.last.distanceTo(p.hit.point) > 0.004 : false;
    if (p.hit) p.last.copy(p.hit.point);
    p.still = moved ? 0 : p.still + dt;
    // While reading, the pointer gets out of the way.
    const active = p.hit && (!p.hit.page || p.still < 1.2);
    p.line.visible = !!active && p.source.targetRayMode === 'tracked-pointer';
    p.dot.visible = !!active;
    if (active) {
      p.line.scale.z = Math.max(0.05, p.hit.distance - 0.02);
      p.dot.position.copy(p.hit.point);
      p.dot.quaternion.copy(this.desk.quaternion);
    }
    if (on) this.readGamepad(p, dt);
  }

  readGamepad(p, dt) {
    const pad = p.source.gamepad;
    if (!pad || p.source.hand) return;
    const edge = (i, down, fn) => { if (down && !p.held[i]) fn(); p.held[i] = down; };
    const x = pad.axes[2] ?? 0;
    const y = pad.axes[3] ?? 0;
    const looking = p.source.handedness === 'left' && !this.passthrough; // the left stick looks around, the right one turns pages
    if (looking && this.settings.glide) {
      const push = Math.abs(x) > 0.2 ? (x - Math.sign(x) * 0.2) / 0.8 : 0;
      if (push) this.swivel(push * dt * 1.4, true);
    } else {
      // Wider threshold to fire than to release, so one flick is one page.
      edge('right', x > (p.held.right ? 0.3 : 0.7), () => (looking ? this.swivel(STEP) : this.turn(1)));
      edge('left', x < (p.held.left ? -0.3 : -0.7), () => (looking ? this.swivel(-STEP) : this.turn(-1)));
    }
    if (Math.abs(y) > 0.35 && Math.abs(x) < 0.5) {
      if (this.grab) this.grab.local.z = clamp(this.grab.local.z * (1 - y * dt), -8, -0.4);
      else { this.setDistance(this.settings.distance * (1 - y * dt * 0.8), false); p.moving = true; }
    } else if (p.moving) { p.moving = false; this.set({ distance: this.settings.distance }); }
    edge(4, !!pad.buttons[4]?.pressed, () => this.recenter());
    edge(5, !!pad.buttons[5]?.pressed, () => this.toggleBar());
  }

  /** Turns the surroundings about the reader, who seems to look round; the page stays where it is. Radians to the right. */
  swivel(by, now = false) {
    this.facing.to += by;
    if (now) this.facing.at = this.facing.to;
    this.clearFloor();
    this.dirty = true;
  }

  toggleBar() {
    const show = !this.bar.mesh.visible;
    this.bar.mesh.visible = this.handle.visible = this.handleHit.visible = show;
    if (!show && this.mode) this.setMode(null);
    this.dirty = true;
  }

  bindMouse(el) {
    let down = null;
    const aim = (e) => {
      const r = el.getBoundingClientRect();
      const v = new THREE.Vector3(((e.clientX - r.left) / r.width) * 2 - 1, 1 - ((e.clientY - r.top) / r.height) * 2, 0.5);
      this.camera.updateMatrixWorld();
      v.unproject(this.camera);
      const m = this.mouse.matrix.lookAt(this.camera.position, v, UP);
      m.setPosition(this.camera.position);
      return m;
    };
    el.addEventListener('pointerdown', (e) => {
      if (this.session) return;
      el.setPointerCapture(e.pointerId);
      const hit = this.cast(aim(e));
      down = { x: e.clientX, y: e.clientY, hit, drag: false };
      if (hit?.handle) this.press(hit, this.mouse.matrix);
    });
    el.addEventListener('pointermove', (e) => {
      if (this.session) return;
      const m = aim(e);
      if (this.grab) { this.dirty = true; return; }
      if (down && !down.drag && Math.hypot(e.clientX - down.x, e.clientY - down.y) > 6) down.drag = true;
      if (down?.drag) {
        const k = THREE.MathUtils.degToRad(this.camera.fov) / el.clientHeight;
        this.look.yaw += (e.clientX - down.x) * k;
        this.look.pitch = clamp(this.look.pitch + (e.clientY - down.y) * k, -1.5, 1.5);
        down.x = e.clientX;
        down.y = e.clientY;
        this.applyLook();
        return;
      }
      this.mouse.hit = this.cast(m);
      this.updateHover();
      el.style.cursor = this.mouse.hit?.handle ? 'grab' : this.mouse.hit?.widget || this.mouse.hit?.page ? 'pointer' : 'default';
    });
    const up = () => {
      if (this.grab) this.endGrab();
      else if (down && !down.drag) this.press(down.hit, this.mouse.matrix);
      down = null;
    };
    el.addEventListener('pointerup', up);
    el.addEventListener('pointercancel', () => { down = null; this.endGrab(); });
    el.addEventListener('wheel', (e) => {
      e.preventDefault();
      if (!this.session) this.setDistance(this.settings.distance * (1 + Math.sign(e.deltaY) * 0.05));
    }, { passive: false });
  }

  updateHover() {
    const hits = [...this.pointers.map((p) => p.hit), this.session ? null : this.mouse.hit];
    for (const panel of [this.bar, this.menu]) {
      if (!panel.visible) continue;
      if (panel.setHover(hits.find((h) => h?.panel === panel && h.widget)?.widget)) this.dirty = true;
    }
    const hot = this.grab || hits.some((h) => h?.handle);
    if (hot !== this.handleHot) {
      this.handleHot = hot;
      this.handle.material.color.set(hot ? 0xe0a868 : 0x8d8a86);
      this.dirty = true;
    }
  }

  applyLook() {
    this.camera.rotation.set(this.look.pitch, this.look.yaw, 0, 'YXZ');
    this.camera.updateMatrixWorld();
    this.head.copy(this.camera.matrixWorld);
    this.dirty = true;
  }

  resize() {
    if (this.renderer.xr.isPresenting) return;
    const { innerWidth: w, innerHeight: h } = window;
    this.renderer.setSize(w, h);
    const aspect = w / h;
    const half = (BAR_W * 0.54) / 1.4; // keep the page and controls in view on a narrow window
    this.camera.aspect = aspect;
    this.camera.fov = Math.max(62, THREE.MathUtils.radToDeg(2 * Math.atan(half / aspect)));
    this.camera.updateProjectionMatrix();
    this.dirty = true;
  }

  // ---- Loop and sessions ------------------------------------------------------------------

  /** The book has been put away: stop drawing and stop the weather. */
  rest() {
    this.resting = true;
    this.listen();
  }

  listen() {
    const away = this.resting || (document.hidden && !this.session);
    const place = PLACES[this.settings.place];
    const sounds = { ...(place.space ? SKIES : MOODS)[this.mood]?.sound };
    if (!place.hearth) delete sounds.hearth;
    if (this.settings.place.startsWith('manor')) sounds.clock = 0.5;
    ambience.play(!away && this.settings.sound && !this.passthrough ? sounds : {}, { strength: MOODS[this.mood]?.fire ?? 1 });
  }

  /** Keeps the fire where it is as the head turns. A place may give `userData.hearth = { at: [x, y, z], in: Object3D }`; pictured rooms are looked up. */
  hearken() {
    const { current } = this.places;
    const { at, in: frame } = current?.userData.hearth ?? { at: ambience.HEARTHS[this.settings.place], in: current?.children[0] };
    ambience.place({ fire: at && frame ? SPOT.fromArray(at).applyMatrix4(frame.matrixWorld).toArray(HEARTH) : null, ears: this.head });
    ambience.hum(this.settings.sound && !this.passthrough ? current?.userData.flight?.now?.hum : null, this.head, current?.userData.hearth?.in);
    for (const step of current?.userData.heard?.splice(0) ?? []) if (this.settings.sound && !this.passthrough) ambience.clank(step, this.head);
  }

  tick(time, frame) {
    const gap = (time - (this.lastTime ?? time)) / 1000;
    const dt = Math.min(0.05, gap);
    this.lastTime = time;
    if (this.session && frame) {
      const pose = frame.getViewerPose(this.renderer.xr.getReferenceSpace());
      if (pose) this.head.fromArray(pose.transform.matrix);
      if (pose && this.needsPlacing) { this.needsPlacing = false; this.recenter(); }
      this.pointers.forEach((p) => this.updatePointer(p, dt));
      this.updateHover();
    }
    if (this.grab) {
      this.desk.position.copy(this.grab.local).applyMatrix4(this.grab.matrix);
      this.face();
      this.dirty = true;
    }
    if (this.body?.update?.(dt)) this.dirty = true;
    if (this.facing.at !== this.facing.to) {
      const left = this.facing.to - this.facing.at;
      this.facing.at = Math.abs(left) < 0.002 ? this.facing.to : this.facing.at + left * (1 - Math.exp(-dt * 16));
      this.clearFloor();
      this.dirty = true;
    }
    if (!this.session && this.needsPlacing) { this.needsPlacing = false; this.recenter(); }
    // On a monitor, only draw when something changed.
    if (!this.session && !this.dirty && (this.resting || !this.places.seated)) return; // a rendered room is always moving
    this.dirty = false;
    const room = this.places.current?.userData;
    room?.tick?.(this.head, gap, this.session);
    this.hearken();
    const far = room?.far ?? 200;
    if (this.camera.far !== far) { this.camera.far = far; this.camera.updateProjectionMatrix(); }
    if (this.session && this.renderer.xr.getFoveation() !== (room?.foveation ?? 0)) this.renderer.xr.setFoveation(room?.foveation ?? 0);
    this.renderer.render(this.scene, this.camera);
  }

  async enter(mode) {
    const session = await navigator.xr.requestSession(mode, { optionalFeatures: ['local-floor', 'hand-tracking', 'layers'] });
    this.passthrough = mode === 'immersive-ar';
    this.session = session;
    session.addEventListener('end', () => {
      this.session = null;
      this.passthrough = false;
      this.grab = null;
      this.pointers.forEach((p) => { p.line.visible = p.wand.visible = p.dot.visible = false; p.hit = null; });
      this.bar.mesh.visible = this.handle.visible = this.handleHit.visible = true;
      this.camera.position.set(0, 1.5, 0);
      this.look = { ...REST };
      this.applyLook();
      this.needsPlacing = true;
      this.shape();
      this.bar.draw();
      this.hooks.onSession?.(false);
      setTimeout(() => this.resize());
    });
    try { await this.renderer.xr.setSession(session); } catch (e) { session.end(); throw e; }
    this.renderer.xr.getReferenceSpace().addEventListener?.('reset', () => { this.needsPlacing = true; });
    this.needsPlacing = true;
    this.shape();
    this.bar.draw();
    this.hooks.onSession?.(true);
  }
}
