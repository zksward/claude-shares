// Typesets a chapter's blocks into fixed-size pages and paints them on a canvas.
export const PAGE = { w: 1536, h: 2112, mx: 150, top: 150, bottom: 190 };

// `ratio` evens out faces that are drawn large, so switching font keeps the same apparent size.
export const FONTS = {
  serif: { label: 'Literata', css: "'Literata', Georgia, serif" },
  atkinson: { label: 'Atkinson', css: "'Atkinson Hyperlegible Next', system-ui, sans-serif" },
  lexend: { label: 'Lexend', css: "'Lexend', system-ui, sans-serif", ratio: 0.94 },
  dyslexic: { label: 'OpenDyslexic', css: "'OpenDyslexic', system-ui, sans-serif", ratio: 0.84 },
};
export const THEMES = {
  paper: { label: 'Paper', bg: '#f3efe4', ink: '#24211c', soft: '#7d7666' },
  sepia: { label: 'Sepia', bg: '#dcc9a3', ink: '#33261a', soft: '#7f6a4b' },
  night: { label: 'Night', bg: '#15171c', ink: '#c3bcae', soft: '#7b776f' },
};

// Text colors. `null` follows the page color.
export const INKS = {
  auto: { label: 'Match page', ink: null },
  white: { label: 'White', ink: '#ffffff' },
  cream: { label: 'Cream', ink: '#efe0c0' },
  amber: { label: 'Amber', ink: '#f2b566' },
  black: { label: 'Black', ink: '#0c0b0a' },
};
export const inkOf = (s) => INKS[s.ink]?.ink ?? THEMES[s.theme].ink;
// Below this the surroundings show through enough to need a soft edge around each letter.
export const seeThrough = (s) => s.opacity < 0.65;
const luma = (hex) => [1, 3, 5].reduce((sum, i, k) => sum + parseInt(hex.slice(i, i + 2), 16) * [0.3, 0.59, 0.11][k], 0);

const measurer = document.createElement('canvas').getContext('2d');
const widths = new Map();
const measure = (font, text) => {
  let table = widths.get(font);
  if (!table) widths.set(font, (table = new Map()));
  let w = table.get(text);
  if (w === undefined) {
    measurer.font = font;
    table.set(text, (w = measurer.measureText(text).width));
  }
  return w;
};

export async function loadFonts() {
  await Promise.all(Object.values(FONTS).flatMap(({ css }) => ['400', 'italic 400', '700', 'italic 700']
    .map((v) => document.fonts.load(`${v} 40px ${css}`))));
  widths.clear();
}

const CJK = /[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af\uff00-\uffef]/;
/** Split into words; a break is allowed after spaces, hyphens, dashes and between CJK characters. */
const tokenize = (text) => {
  const out = text.match(/\s+|[^\s\-\u2013\u2014]*[\-\u2013\u2014]+|[^\s\-\u2013\u2014]+/g) ?? [];
  return CJK.test(text) ? out.flatMap((t) => (CJK.test(t) ? [...t] : [t])) : out;
};

/**
 * @returns {{pages: object[], length: number, anchors: Map<string, number>}}
 * Each page: { items, start } where `start` is the character offset it begins at, so a
 * reading position survives a change of font or size.
 */
export function paginate(blocks, images, opts) {
  const size = Math.round(opts.size * (FONTS[opts.font].ratio ?? 1));
  const lead = Math.round(opts.size * opts.leading);
  const family = FONTS[opts.font].css;
  const full = PAGE.w - PAGE.mx * 2;
  const bottom = PAGE.h - PAGE.bottom;
  const pages = [];
  const anchors = new Map();
  let offset = 0;
  let page;
  let y;
  const newPage = () => { page = { items: [], start: offset }; pages.push(page); y = PAGE.top; };
  newPage();

  blocks.forEach((block, bi) => {
    for (const id of block.ids ?? []) anchors.set(id, offset);

    if (block.type === 'rule') {
      if (y + lead * 2 > bottom) newPage();
      page.items.push({ rule: true, x: PAGE.w / 2, y: y + lead });
      y += lead * 2;
      offset += 1;
      return;
    }
    if (block.type === 'image') {
      const img = images.get(block.src);
      if (img) {
        // Print-resolution art is shown at up to 2.4x its CSS size: a canvas pixel is far finer than a CSS one.
        let s = Math.min(full / img.width, (bottom - PAGE.top) / img.height, 2.4);
        if (img.height * s > bottom - y) {
          if (y > PAGE.top && img.height * s > (bottom - y) && (bottom - y) / img.height < s * 0.75) newPage();
          s = Math.min(s, (bottom - y) / img.height);
        }
        const w = img.width * s;
        const h = img.height * s;
        page.items.push({ img, x: (PAGE.w - w) / 2, y, w, h });
        y += h + lead * 0.6;
      }
      offset += 1;
      return;
    }

    const fs = Math.round(size * block.scale);
    const lh = block.heading ? Math.round(fs * 1.28) : lead;
    const inset = Math.min(block.indent, 4) * size * 1.4;
    const x0 = PAGE.mx + inset;
    const width = full - inset * (block.marker || block.pre ? 1 : 1.5);
    const fontOf = (r) => `${r.italic ? 'italic ' : ''}${r.bold ? 700 : 400} ${Math.round(r.sup ? fs * 0.65 : r.caps ? fs * 0.82 : fs)}px ${family}`;

    const prev = blocks[bi - 1];
    if (y > PAGE.top) y += block.heading ? lead * 1.1 : (prev?.heading ? lead * 0.6 : 0);
    // A paragraph that follows another is marked by its indent, as in print; the first after a heading is not.
    const align = block.align;
    const indentFirst = prev?.type === 'text' && !prev.heading && !align && !block.heading && !block.marker && !block.pre && !block.indent
      ? size * 1.3 : 0;
    if (!indentFirst && prev && !block.heading && !prev.heading && y > PAGE.top && !(prev.align && align)) y += lead * 0.35;

    // Break into lines.
    const lines = [];
    let line = { parts: [], w: 0, chars: 0, hard: false };
    let avail = width - indentFirst;
    const push = (hard) => {
      let trailing = 0;
      while (line.parts.length && line.parts.at(-1).space) { trailing += line.parts.at(-1).w; line.parts.pop(); }
      line.w -= trailing;
      line.hard = hard;
      lines.push(line);
      line = { parts: [], w: 0, chars: 0, hard: false };
      avail = width;
    };
    // Tokens with no space between them (a word that turns italic halfway) must stay together.
    let word = [];
    const place = () => {
      if (!word.length) return;
      const w = word.reduce((a, p) => a + p.w, 0);
      if (line.w + w > avail && line.parts.some((p) => !p.space)) push(false);
      if (w > avail) {
        for (const p of word) {
          for (const ch of p.text) {
            const cw = measure(p.font, ch);
            if (line.w + cw > avail && line.parts.length) push(false);
            line.parts.push({ ...p, text: ch, w: cw });
            line.w += cw;
            line.chars += ch.length;
          }
        }
      } else {
        for (const p of word) { line.parts.push(p); line.w += p.w; line.chars += p.text.length; }
      }
      word = [];
    };
    for (const run of block.runs) {
      if (run.br) { place(); push(true); continue; }
      const font = fontOf(run);
      for (const text of tokenize(run.text)) {
        const space = /^\s/.test(text) && !text.includes('\u00a0');
        const part = { text, font, w: measure(font, text), space, sup: run.sup };
        if (space) {
          place();
          if (line.parts.length || block.pre) { line.parts.push(part); line.w += part.w; }
          line.chars += text.length;
        } else {
          word.push(part);
          if (/[\-\u2013\u2014]$/.test(text) || CJK.test(text)) place();
        }
      }
    }
    place();
    push(true);

    // Keep headings with what follows; avoid a lone first or last line of a paragraph.
    if (block.heading && y > PAGE.top && y + lines.length * lh + lead * 2.6 > bottom) newPage();
    lines.forEach((ln, i) => {
      const left = lines.length - i;
      const widow = lines.length > 3 && left === 2 && y + lh <= bottom && y + lh * 2 > bottom;
      const orphan = lines.length > 2 && i === 0 && y + lh * 2 > bottom;
      if ((y + lh > bottom || widow || orphan) && page.items.length) newPage();
      const first = i === 0 ? indentFirst : 0;
      const free = width - first - ln.w;
      const gaps = ln.parts.filter((p) => p.space).length;
      let x = x0 + first;
      let extra = 0;
      if (align === 'center') x = x0 + (width - ln.w) / 2;
      else if (align === 'right') x = x0 + width - ln.w;
      else if (!ln.hard && opts.justify && !align && !block.heading && gaps && free / gaps < fs * 0.45) extra = free / gaps;
      const base = y + lh * 0.5 + fs * 0.34;
      if (i === 0 && block.marker) {
        const font = `400 ${fs}px ${family}`;
        page.items.push({ text: block.marker, font, x: x0 - measure(font, block.marker) - size * 0.4, y: base });
      }
      // Merge neighbours that share a font so that kerning and ligatures survive; justified gaps split them.
      let run = null;
      for (const p of ln.parts) {
        const dy = p.sup === 'sup' ? -fs * 0.33 : p.sup === 'sub' ? fs * 0.12 : 0;
        if (p.space && extra) { x += p.w + extra; run = null; continue; }
        if (run && run.font === p.font && run.y === base + dy) run.text += p.text;
        else { run = { text: p.text, font: p.font, x, y: base + dy }; page.items.push(run); }
        x += p.w;
      }
      y += lh;
      offset += ln.chars;
    });
    if (block.heading) y += lead * 0.2;
  });

  while (pages.length > 1 && !pages.at(-1).items.length) pages.pop();
  return { pages, anchors, length: Math.max(offset, 1) };
}

export function pageAt(chapter, offset) {
  let i = chapter.pages.length - 1;
  while (i > 0 && chapter.pages[i].start > offset) i--;
  return i;
}

/** The paper goes down at half strength and the ink at full, so that the alpha channel says which is which: that lets
 * the page be made see-through without touching the words or pictures (see `pageMaterial` in styles.js). */
export function paint(ctx, page, x, settings, footer) {
  const { theme, font } = settings;
  const own = INKS[settings.ink]?.ink;
  const t = { ...THEMES[theme], ink: inkOf(settings) };
  ctx.save();
  ctx.translate(x, 0);
  ctx.clearRect(0, 0, PAGE.w, PAGE.h);
  ctx.globalAlpha = 0.5;
  ctx.fillStyle = t.bg;
  ctx.fillRect(0, 0, PAGE.w, PAGE.h);
  ctx.globalAlpha = 1;
  if (seeThrough(settings)) {
    ctx.shadowColor = luma(t.ink) > 128 ? 'rgba(0,0,0,.75)' : 'rgba(255,250,238,.75)';
    ctx.shadowBlur = 9;
  }
  ctx.fillStyle = t.ink;
  ctx.textBaseline = 'alphabetic';
  ctx.textAlign = 'left';
  for (const it of page?.items ?? []) {
    if (it.img) {
      // Line art often has a transparent background that assumes white paper.
      ctx.fillStyle = '#fff';
      ctx.fillRect(it.x, it.y, it.w, it.h);
      ctx.drawImage(it.img, it.x, it.y, it.w, it.h);
      if (theme === 'night') { ctx.fillStyle = 'rgba(21,23,28,.2)'; ctx.fillRect(it.x, it.y, it.w, it.h); }
      ctx.fillStyle = t.ink;
    } else if (it.rule) {
      ctx.fillStyle = t.soft;
      ctx.fillRect(it.x - 90, it.y, 180, 3);
      ctx.fillStyle = t.ink;
    } else {
      ctx.font = it.font;
      ctx.fillText(it.text, it.x, it.y);
    }
  }
  if (footer) {
    ctx.fillStyle = own ?? t.soft;
    if (own) ctx.globalAlpha = 0.65;
    ctx.font = `400 32px ${FONTS[font].css}`;
    const by = PAGE.h - 84;
    let left = footer.left ?? '';
    const max = PAGE.w - PAGE.mx * 2 - ctx.measureText(footer.right).width - 60;
    if (ctx.measureText(left).width > max) {
      while (left && ctx.measureText(`${left}…`).width > max) left = left.slice(0, -1);
      left += '…';
    }
    ctx.fillText(left, PAGE.mx, by);
    ctx.textAlign = 'right';
    ctx.fillText(footer.right, PAGE.w - PAGE.mx, by);
  }
  ctx.restore();
}
