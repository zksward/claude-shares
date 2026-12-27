// Compresses slopes and masks (n_*.png) as UASTC. Run from a folder that has ktx2-encoder and sharp: node worlds_ktx.mjs TEXDIR OUTDIR [name,name]
import { createRequire } from 'node:module';
import { existsSync, readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

const need = createRequire(`${process.cwd()}/`); const home = `${process.cwd()}/node_modules/ktx2-encoder/`;
const { exports: ways } = JSON.parse(readFileSync(`${home}package.json`)); const way = ways['.'] ?? ways;
const { encodeToKTX2 } = await import(pathToFileURL(home + (typeof way === 'string' ? way : way.node?.import ?? way.node ?? way.import?.default ?? way.import ?? way.default)).href);
const sharp = need('sharp');
const [from, to, only] = process.argv.slice(2);
const imageDecoder = async (b) => { const { data, info } = await sharp(b, { limitInputPixels: false }).ensureAlpha().raw().toBuffer({ resolveWithObject: true }); return { data: new Uint8Array(data), width: info.width, height: info.height }; };
for (const f of readdirSync(from).sort()) {
  const name = f.replace('.png', ''); if (!/^n_.*png$/.test(f) || (only && !only.split(',').includes(name))) continue;
  const out = `${to}/${name}.ktx2`; if (existsSync(out) && statSync(out).mtimeMs > statSync(`${from}/${f}`).mtimeMs) continue;
  const t = Date.now(); const d = await encodeToKTX2(readFileSync(`${from}/${f}`), { imageDecoder, generateMipmap: true, isPerceptual: false, isSetKTX2SRGBTransferFunc: false, isKTX2File: true, isUASTC: true, needSupercompression: true, uastcLDRQualityLevel: 1, enableRDO: true, rdoQualityLevel: 3 });
  writeFileSync(out, d); console.log(name, (d.length / 1e6).toFixed(2), 'MB', Math.round((Date.now() - t) / 1000), 's');
}
