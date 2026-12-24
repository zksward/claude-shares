// Reading state for one open book: which page we're on, laying chapters out, turning pages.
import { PAGE, paginate, pageAt, paint } from './layout.js';
import { isSpread } from './styles.js';

const LAYOUT_KEYS = ['font', 'size', 'leading', 'justify'];

export class BookView {
  constructor(book, settings, pos) {
    this.book = book;
    this.settings = settings;
    this.pos = { index: Math.min(pos?.index ?? 0, book.spine.length - 1), offset: pos?.offset ?? 0 };
    this.page = 0;
    this.sources = new Map(); // index -> promise of { blocks, images }
    this.laid = new Map(); // index -> paginated chapter
    this.total = book.weights.reduce((a, b) => a + b, 0) || 1;
  }

  source(i) {
    if (!this.sources.has(i)) {
      this.sources.set(i, (async () => {
        const blocks = await this.book.chapter(i);
        const images = new Map();
        await Promise.all([...new Set(blocks.filter((b) => b.src).map((b) => b.src))].map(async (src) => {
          try {
            const img = await decode(await this.book.blob(src));
            if (img) images.set(src, img);
          } catch { /* a missing or broken picture is skipped */ }
        }));
        return { blocks, images };
      })());
    }
    return this.sources.get(i);
  }

  async chapter(i) {
    if (this.laid.has(i)) return this.laid.get(i);
    const { blocks, images } = await this.source(i);
    const key = this.layoutKey();
    const laid = paginate(blocks, images, this.settings);
    if (key === this.layoutKey()) this.laid.set(i, laid);
    return laid;
  }

  layoutKey() { return LAYOUT_KEYS.map((k) => this.settings[k]).join('|'); }

  /** Re-derive the page from the saved character offset. Call after opening or changing text settings. */
  async sync() {
    const key = this.layoutKey();
    if (key !== this.key) { this.laid.clear(); this.key = key; }
    const ch = await this.chapter(this.pos.index);
    this.page = this.align(pageAt(ch, this.pos.offset));
    this.preload();
  }

  align(p) { return isSpread(this.settings) ? p - (p % 2) : p; }

  get step() { return isSpread(this.settings) ? 2 : 1; }

  preload() {
    const near = [this.pos.index + 1, this.pos.index - 1];
    for (const i of near) if (i >= 0 && i < this.book.spine.length) this.chapter(i).catch(() => {});
    for (const map of [this.laid, this.sources]) {
      for (const i of map.keys()) if (Math.abs(i - this.pos.index) > 2) map.delete(i);
    }
  }

  /** The view `delta` turns away, or null at either end of the book. */
  async peek(delta) {
    let { index } = this.pos;
    let page = this.page + delta * this.step;
    let ch = await this.chapter(index);
    while (page >= ch.pages.length) {
      if (++index >= this.book.spine.length) return null;
      ch = await this.chapter(index);
      page = 0;
    }
    while (page < 0) {
      if (--index < 0) return null;
      ch = await this.chapter(index);
      page = this.align(ch.pages.length - 1);
    }
    return { index, page };
  }

  async turn(delta) {
    const to = await this.peek(delta);
    if (!to) return false;
    const ch = await this.chapter(to.index);
    this.pos = { index: to.index, offset: ch.pages[to.page].start };
    this.page = to.page;
    this.preload();
    return true;
  }

  async goTo(index, hash) {
    const ch = await this.chapter(index);
    this.pos = { index, offset: (hash && ch.anchors.get(hash)) || 0 };
    await this.sync();
  }

  progressAt(index, page) {
    const ch = this.laid.get(index);
    const before = this.book.weights.slice(0, index).reduce((a, b) => a + b, 0);
    const last = ch && page + this.step >= ch.pages.length;
    const frac = !ch ? 0 : last ? 1 : ch.pages[page].start / ch.length;
    return (before + frac * this.book.weights[index]) / this.total;
  }

  get progress() { return this.progressAt(this.pos.index, this.page); }

  sectionTitle(index, offset) {
    let title = '';
    const anchors = this.laid.get(index)?.anchors;
    for (const t of this.book.toc) {
      if (t.index > index) break;
      if (t.index === index && t.hash && (anchors?.get(t.hash) ?? 0) > offset) break;
      title = t.title;
    }
    return title;
  }

  async draw(ctx, view) {
    const ch = await this.chapter(view.index);
    for (let k = 0; k < this.step; k++) {
      const p = view.page + k;
      const page = ch.pages[p];
      const right = k === this.step - 1;
      const left = page ? this.sectionTitle(view.index, page.start) : '';
      paint(ctx, page, k * PAGE.w, this.settings, {
        left: k === 0 ? (left || this.book.title) : '',
        right: page ? `${p + 1} of ${ch.pages.length}${right || !ch.pages[p + 1] ? `  ·  ${Math.round(this.progressAt(view.index, view.page) * 100)}%` : ''}` : '',
      });
    }
  }
}

async function decode(blob) {
  if (!blob) return null;
  const img = new Image();
  img.src = URL.createObjectURL(blob);
  try {
    await img.decode();
    // SVGs without a size report 0; give them something sensible to scale from.
    const w = img.naturalWidth || 800;
    const h = img.naturalHeight || 800;
    const k = Math.min(1, 2048 / Math.max(w, h));
    const c = document.createElement('canvas');
    c.width = Math.max(1, Math.round(w * k));
    c.height = Math.max(1, Math.round(h * k));
    c.getContext('2d').drawImage(img, 0, 0, c.width, c.height);
    return c;
  } finally { URL.revokeObjectURL(img.src); }
}
