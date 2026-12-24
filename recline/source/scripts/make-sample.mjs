// Builds public/sample.json (Moby-Dick, public domain) from the text in @stdlib/datasets-moby-dick.
// It holds an EPUB's files by path. The app zips them on first run, because some hosts won't serve an .epub to a page.
import { readFileSync, readdirSync, writeFileSync } from 'node:fs';

const dir = process.argv[2] ?? 'node_modules/@stdlib/datasets-moby-dick/data';
const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const curl = (s) => s.replace(/(^|[\s(\u2014\u2013-])"/g, '$1“').replace(/"/g, '”').replace(/(^|[\s(\u2014\u201c-])'/g, '$1‘').replace(/'/g, '’');
const all = readdirSync(dir).filter((f) => f.endsWith('.json')).map((f) => ({ f, ...JSON.parse(readFileSync(`${dir}/${f}`)) }));
const num = (c) => Number(c.chapter);
const parts = [
  ...all.filter((c) => /etym/i.test(c.f)), ...all.filter((c) => /extract/i.test(c.f)),
  ...all.filter((c) => num(c)).sort((a, b) => num(a) - num(b)), ...all.filter((c) => /epilogue/i.test(c.f)),
].map((c, i) => {
  const n = num(c);
  const heading = n ? `${n}. ${curl(c.title.replace(/\.$/, ''))}` : curl(c.chapter);
  let paras = c.text.split(/\n\s*\n/).map((p) => p.replace(/\s+/g, ' ').trim()).filter(Boolean);
  if (!n) paras = paras.filter((p, k) => k || !p.toLowerCase().startsWith(c.chapter.toLowerCase()));
  return { id: `c${i}`, heading, body: paras.map((p) => `<p>${esc(curl(p))}</p>`).join('\n') };
});

const xhtml = (title, body) => `<?xml version="1.0" encoding="UTF-8"?>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"><head><title>${esc(title)}</title></head><body>${body}</body></html>`;
const cover = `<svg xmlns="http://www.w3.org/2000/svg" width="800" height="1200" viewBox="0 0 800 1200"><rect width="800" height="1200" fill="#22394a"/>
<path d="M0 760 Q100 720 200 760 T400 760 T600 760 T800 760 V1200 H0Z" fill="#17293a"/><path d="M150 850 C210 640 520 600 640 790 C690 760 700 700 690 650 C730 690 780 690 800 640 C800 760 740 850 640 880 C500 960 230 950 150 850Z" fill="#e9e2d0"/>
<circle cx="245" cy="800" r="9" fill="#22394a"/><path d="M0 900 Q100 860 200 900 T400 900 T600 900 T800 900 V1200 H0Z" fill="#101f2d"/>
<g fill="#e9e2d0" font-family="Georgia,serif" text-anchor="middle"><text x="400" y="270" font-size="128">Moby-Dick</text><text x="400" y="350" font-size="46">or, The Whale</text><text x="400" y="1110" font-size="50">Herman Melville</text></g></svg>`;

const files = {};
const zip = { file: (path, text) => { files[path] = text; } };
zip.file('mimetype', 'application/epub+zip');
zip.file('META-INF/container.xml', '<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/book.opf" media-type="application/oebps-package+xml"/></rootfiles></container>');
zip.file('OEBPS/cover.svg', cover);
zip.file('OEBPS/cover.xhtml', xhtml('Cover', '<p><img src="cover.svg" alt="Moby-Dick by Herman Melville"/></p>'));
zip.file('OEBPS/nav.xhtml', xhtml('Contents', `<nav epub:type="toc"><ol>${parts.map((p) => `<li><a href="${p.id}.xhtml">${esc(p.heading)}</a></li>`).join('')}</ol></nav>`));
for (const p of parts) zip.file(`OEBPS/${p.id}.xhtml`, xhtml(p.heading, `<h1>${esc(p.heading)}</h1>\n${p.body}`));
zip.file('OEBPS/book.opf', `<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="id"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="id">recline-sample-moby-dick</dc:identifier><dc:title>Moby-Dick</dc:title><dc:creator>Herman Melville</dc:creator><dc:language>en</dc:language><meta property="dcterms:modified">2026-12-24T00:00:00Z</meta></metadata>
<manifest><item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/><item id="cov" href="cover.svg" media-type="image/svg+xml" properties="cover-image"/><item id="cover" href="cover.xhtml" media-type="application/xhtml+xml"/>${parts.map((p) => `<item id="${p.id}" href="${p.id}.xhtml" media-type="application/xhtml+xml"/>`).join('')}</manifest>
<spine><itemref idref="cover"/>${parts.map((p) => `<itemref idref="${p.id}"/>`).join('')}</spine></package>`);
writeFileSync('public/sample.json', JSON.stringify(files));
console.log(parts.length, 'sections;', parts.slice(0, 4).map((p) => p.heading), parts.at(-1).heading);
