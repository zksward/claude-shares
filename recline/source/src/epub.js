// EPUB 2/3 parsing: container -> OPF -> spine/TOC, and chapter XHTML -> flat list of text blocks.
import JSZip from 'jszip';

const FONT_OBFUSCATION = ['http://www.idpf.org/2008/embedding', 'http://ns.adobe.com/pdf/enc#RC'];

const parseXml = (text, type = 'application/xml') => {
  const doc = new DOMParser().parseFromString(text, type);
  if (doc.getElementsByTagName('parsererror').length) {
    return new DOMParser().parseFromString(text, 'text/html');
  }
  return doc;
};
const byTag = (node, name) => [...node.getElementsByTagName('*')].filter((e) => e.localName.toLowerCase() === name);
const first = (node, name) => byTag(node, name)[0];

/** Resolve an href found in `from` to a zip path plus fragment. */
export function resolvePath(from, href) {
  const [path, hash = ''] = href.split('#');
  if (/^[a-z][a-z0-9+.-]*:/i.test(path)) return { path: null, hash };
  if (!path) return { path: from, hash };
  const parts = path.startsWith('/') ? [] : from.split('/').slice(0, -1);
  for (const seg of path.split('/')) {
    if (seg === '..') parts.pop();
    else if (seg && seg !== '.') parts.push(seg);
  }
  let joined = parts.join('/');
  try { joined = decodeURIComponent(joined); } catch { /* keep the raw name */ }
  return { path: joined, hash };
}

export async function openEpub(data) {
  let zip;
  try { zip = await JSZip.loadAsync(data); } catch { throw new Error('That file isn’t a readable EPUB.'); }
  const read = (p) => zip.file(p)?.async('string');

  const container = await read('META-INF/container.xml');
  if (!container) throw new Error('That file isn’t an EPUB (it has no container.xml).');

  const enc = await read('META-INF/encryption.xml');
  if (enc) {
    const algos = byTag(parseXml(enc), 'encryptionmethod').map((e) => e.getAttribute('Algorithm'));
    if (algos.some((a) => !FONT_OBFUSCATION.includes(a))) {
      throw new Error('This book is copy-protected (DRM), so it can’t be opened here.');
    }
  }

  const opfPath = decodeURIComponent(first(parseXml(container), 'rootfile')?.getAttribute('full-path') ?? '');
  const opfText = await read(opfPath);
  if (!opfText) throw new Error('This EPUB is missing its package file.');
  const opf = parseXml(opfText);

  const manifest = new Map();
  for (const item of byTag(opf, 'item')) {
    const href = item.getAttribute('href');
    if (!href) continue;
    manifest.set(item.getAttribute('id'), {
      path: resolvePath(opfPath, href).path,
      type: item.getAttribute('media-type') ?? '',
      props: (item.getAttribute('properties') ?? '').split(/\s+/),
    });
  }
  const spineEl = first(opf, 'spine');
  const spine = byTag(spineEl ?? opf, 'itemref')
    .map((r) => manifest.get(r.getAttribute('idref')))
    .filter((m) => m && /html|xml/.test(m.type) && zip.file(m.path));
  if (!spine.length) throw new Error('This EPUB has no readable chapters.');

  const meta = (name) => first(opf, name)?.textContent.trim().replace(/\s+/g, ' ') || '';
  const items = [...manifest.values()];
  const coverId = byTag(opf, 'meta').find((m) => m.getAttribute('name') === 'cover')?.getAttribute('content');
  const cover = items.find((i) => i.props.includes('cover-image')) ?? manifest.get(coverId);

  const blob = async (path, type) => {
    const f = zip.file(path);
    if (!f) return null;
    const known = type ?? items.find((i) => i.path === path)?.type
      ?? (/\.svg$/i.test(path) ? 'image/svg+xml' : 'image/*');
    return new Blob([await f.async('arraybuffer')], { type: known });
  };

  const book = {
    title: meta('title') || 'Untitled',
    author: byTag(opf, 'creator').map((c) => c.textContent.trim()).join(', '),
    language: meta('language'),
    spine: spine.map((s) => s.path),
    // Uncompressed size stands in for chapter length until a chapter has been laid out.
    weights: [],
    toc: [],
    cover: cover && /^image\//.test(cover.type) ? await blob(cover.path, cover.type) : null,
    blob,
    chapter: (i) => loadChapter(zip, spine[i].path),
  };
  book.weights = await Promise.all(spine.map(async (s) => (await zip.file(s.path).async('uint8array')).length));
  book.toc = await readToc(zip, manifest, spineEl, book.spine);
  return book;
}

/** Pack { path: text } into EPUB bytes. */
export function zipBook(files) {
  const zip = new JSZip();
  for (const [path, text] of Object.entries(files)) zip.file(path, text);
  return zip.generateAsync({ type: 'arraybuffer', compression: 'DEFLATE' });
}

async function readToc(zip, manifest, spineEl, spine) {
  const out = [];
  const add = (title, href, from, depth) => {
    const { path, hash } = resolvePath(from, href);
    const index = spine.indexOf(path);
    title = title.trim().replace(/\s+/g, ' ');
    if (index >= 0 && title) out.push({ title, index, hash, depth });
  };
  const nav = [...manifest.values()].find((m) => m.props.includes('nav'));
  const navText = nav && await zip.file(nav.path)?.async('string');
  if (navText) {
    const navs = byTag(parseXml(navText), 'nav');
    const toc = navs.find((n) => /\btoc\b/.test(n.getAttribute('epub:type') ?? n.getAttribute('role') ?? '')) ?? navs[0];
    const walk = (list, depth) => {
      for (const li of list.children) {
        if (li.localName !== 'li') continue;
        for (const c of li.children) {
          if (c.localName === 'a') add(c.textContent, c.getAttribute('href') ?? '', nav.path, depth);
          if (c.localName === 'ol') walk(c, depth + 1);
        }
      }
    };
    const list = toc && first(toc, 'ol');
    if (list) walk(list, 0);
  }
  if (out.length) return out;

  const ncx = manifest.get(spineEl?.getAttribute('toc')) ?? [...manifest.values()].find((m) => /ncx/.test(m.type));
  const ncxText = ncx && await zip.file(ncx.path)?.async('string');
  if (ncxText) {
    const walk = (node, depth) => {
      for (const p of node.children) {
        if (p.localName !== 'navPoint') continue;
        const kids = [...p.children];
        add(
          kids.find((k) => k.localName === 'navLabel')?.textContent ?? '',
          kids.find((k) => k.localName === 'content')?.getAttribute('src') ?? '', ncx.path, depth,
        );
        walk(p, depth + 1);
      }
    };
    const map = first(parseXml(ncxText), 'navmap');
    if (map) walk(map, 0);
  }
  return out.length ? out : spine.map((_, index) => ({ title: `Section ${index + 1}`, index, hash: '', depth: 0 }));
}

// ---- Chapter XHTML -> blocks -------------------------------------------------------------

const BLOCK = new Set(('address article aside blockquote body center dd details div dl dt figcaption figure footer form '
  + 'h1 h2 h3 h4 h5 h6 header hr li main nav ol p pre section table tbody thead tfoot tr ul').split(' '));
const SKIP = new Set('script style head title template audio video iframe object math noscript'.split(' '));
const HEADING = { h1: 1.7, h2: 1.45, h3: 1.25, h4: 1.1, h5: 1, h6: 1 };
const CSS_PROPS = ['display', 'text-align', 'font-style', 'font-weight', 'font-variant', 'font-variant-caps', 'page-break-before', 'break-before'];

/** The few author styles that carry meaning (centring, italics, hidden text). Everything else is the reader's choice. */
function authorRules(cssTexts) {
  const rules = [];
  for (const text of cssTexts) {
    try {
      const sheet = new CSSStyleSheet();
      sheet.replaceSync(text);
      for (const r of sheet.cssRules) {
        if (!r.selectorText) continue;
        const props = {};
        for (const p of CSS_PROPS) { const v = r.style.getPropertyValue(p); if (v) props[p] = v; }
        if (Object.keys(props).length) rules.push({ sel: r.selectorText, props });
      }
    } catch { /* a broken stylesheet only costs its styling */ }
  }
  return rules;
}

/** Constructed stylesheets ignore @import, so follow them by hand. */
async function withImports(zip, path, seen = new Set()) {
  if (seen.has(path) || !zip.file(path)) return [];
  seen.add(path);
  const text = await zip.file(path).async('string');
  const out = [];
  const rest = text.replace(/@import\s+(?:url\()?\s*['"]?([^'")\s;]+)['"]?\s*\)?[^;]*;/g, (_, href) => { out.push(resolvePath(path, href).path); return ''; });
  const inner = await Promise.all(out.filter(Boolean).map((p) => withImports(zip, p, seen)));
  return [...inner.flat(), rest];
}

async function loadChapter(zip, path) {
  const source = await zip.file(path).async('string');
  const doc = parseXml(source, 'application/xhtml+xml');
  const css = [];
  for (const el of byTag(doc, 'link')) {
    if (!/stylesheet/i.test(el.getAttribute('rel') ?? '')) continue;
    const file = zip.file(resolvePath(path, el.getAttribute('href') ?? '').path ?? '');
    if (file) css.push(...await withImports(zip, file.name));
  }
  for (const el of byTag(doc, 'style')) css.push(el.textContent);
  return toBlocks(first(doc, 'body') ?? doc.documentElement, authorRules(css), path);
}

export function toBlocks(body, rules, path) {
  const styles = new Map();
  for (const { sel, props } of rules) {
    let hits = [];
    try { hits = body.querySelectorAll(sel); } catch { /* unsupported selector */ }
    for (const el of hits) styles.set(el, { ...styles.get(el), ...props });
  }

  const blocks = [];
  let cur = null;
  let pendingIds = [];
  const flush = () => {
    if (!cur) return;
    const runs = cur.pre ? cur.runs : trimRuns(cur.runs);
    if (runs.some((r) => r.br || r.text.trim())) blocks.push({ ...cur, runs, type: 'text' });
    else pendingIds.push(...cur.ids);
    cur = null;
  };
  const open = (ctx) => {
    if (!cur) {
      cur = { runs: [], ids: pendingIds, scale: ctx.scale, align: ctx.align, indent: ctx.indent, heading: ctx.heading, pre: ctx.pre, marker: ctx.marker?.text ?? '' };
      if (ctx.marker) ctx.marker.text = '';
      pendingIds = [];
    }
    return cur;
  };

  const visit = (node, ctx) => {
    if (node.nodeType === 3 || node.nodeType === 4) {
      const text = ctx.pre ? node.data : node.data.replace(/[ \t\r\n\f]+/g, ' ');
      if (!cur && !text.trim()) return;
      const block = open(ctx);
      if (ctx.pre) {
        text.split('\n').forEach((line, i) => {
          if (i) block.runs.push({ br: true, text: '' });
          if (line) block.runs.push({ text: line.replace(/\t/g, '    '), bold: ctx.bold, italic: ctx.italic });
        });
      } else {
        block.runs.push({ text: ctx.caps ? text.toUpperCase() : text, bold: ctx.bold, italic: ctx.italic, sup: ctx.sup, caps: ctx.caps });
      }
      return;
    }
    if (node.nodeType !== 1) return;
    const tag = node.localName.toLowerCase();
    if (SKIP.has(tag)) return;
    const inline = {};
    for (const part of (node.getAttribute('style') ?? '').split(';')) {
      const [k, v] = part.split(':');
      if (v && CSS_PROPS.includes(k.trim())) inline[k.trim()] = v.trim();
    }
    const style = { ...styles.get(node), ...inline };
    if (style.display === 'none' || node.hasAttribute('hidden')) return;

    const id = node.getAttribute('id') ?? (tag === 'a' ? node.getAttribute('name') : null);
    const isBlock = BLOCK.has(tag) || style.display === 'block';
    if (isBlock) flush();
    if (id) (cur ? cur.ids : pendingIds).push(id);

    if (tag === 'br') { if (cur) cur.runs.push({ br: true, text: '' }); return; }
    if (tag === 'hr') { blocks.push({ type: 'rule', ids: pendingIds }); pendingIds = []; return; }
    if (tag === 'img' || tag === 'image') {
      const href = node.getAttribute('src') ?? node.getAttribute('href') ?? node.getAttribute('xlink:href');
      const src = href && !href.startsWith('data:') && resolvePath(path, href).path;
      if (src) {
        const small = cur && cur.runs.some((r) => r.text.trim());
        flush();
        blocks.push({ type: 'image', src, alt: node.getAttribute('alt') ?? '', ids: pendingIds, small });
        pendingIds = [];
      }
      return;
    }

    const next = { ...ctx };
    if (/^(i|em|cite|dfn|var)$/.test(tag)) next.italic = !ctx.italic;
    if (/^(b|strong)$/.test(tag)) next.bold = true;
    if (/^(sup|sub)$/.test(tag)) next.sup = tag;
    if (HEADING[tag]) Object.assign(next, { heading: true, bold: true, scale: HEADING[tag], align: 'left' });
    if (tag === 'center') next.align = 'center';
    if (tag === 'th') next.bold = true;
    if (tag === 'blockquote' || tag === 'dd') next.indent = ctx.indent + 1;
    if (tag === 'pre') Object.assign(next, { pre: true, align: 'left' });
    if (tag === 'ul' || tag === 'ol') {
      Object.assign(next, { list: { ordered: tag === 'ol', n: Number(node.getAttribute('start') ?? 1) }, indent: ctx.indent + 1 });
    }
    if (tag === 'li' && ctx.list) next.marker = { text: ctx.list.ordered ? `${ctx.list.n++}.` : '•' };
    if (style['font-style']) next.italic = /italic|oblique/.test(style['font-style']);
    if (style['font-weight']) next.bold = /bold|[6-9]00/.test(style['font-weight']);
    if (/small-caps/.test(style['font-variant'] ?? style['font-variant-caps'] ?? '')) next.caps = true;
    if (isBlock && /^(center|right|left|justify)$/.test(style['text-align'] ?? '')) {
      next.align = style['text-align'] === 'justify' ? '' : style['text-align'];
    }
    if ((tag === 'td' || tag === 'th') && cur) cur.runs.push({ text: '   ' });
    for (const child of node.childNodes) visit(child, next);
    if (isBlock) flush();
  };
  visit(body, { bold: false, italic: false, scale: 1, align: '', indent: 0, heading: false, pre: false, sup: null, caps: false });
  flush();
  if (pendingIds.length && blocks.length) blocks.at(-1).ids.push(...pendingIds);
  return blocks;
}

/** Collapse whitespace across run boundaries the way HTML does. */
function trimRuns(runs) {
  const out = [];
  let space = true;
  for (const r of runs) {
    if (r.br) { out.push(r); space = true; continue; }
    let { text } = r;
    if (space) text = text.replace(/^ +/, '');
    if (!text) continue;
    space = text.endsWith(' ');
    out.push({ ...r, text });
  }
  while (out.length && (out.at(-1).br || !out.at(-1).text.trim())) out.pop();
  while (out.length && out[0].br) out.shift();
  return out;
}
