// Compresses the fleet's sheets: colour + lamp light small (ETC1S), relief + roughness + metal with more care (UASTC).
// Run in a folder that has ktx2-encoder and sharp: node fleet_ktx.mjs WORK/tex OUT [name...]
import { createRequire } from 'node:module';
import { readFileSync, writeFileSync, readdirSync, existsSync, statSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
const home = `${process.cwd()}/node_modules/ktx2-encoder/`;
const { exports: ways } = JSON.parse(readFileSync(`${home}package.json`));
const way = ways['.'] ?? ways;
const { encodeToKTX2 } = await import(pathToFileURL(home + (typeof way === 'string' ? way : way.node?.import ?? way.node ?? way.import?.default ?? way.import ?? way.default)).href);
const sharp = createRequire(`${process.cwd()}/`)('sharp');
const [work, out, ...only] = process.argv.slice(2);
const imageDecoder = async (b) => { const { data, info } = await sharp(b).ensureAlpha().raw().toBuffer({ resolveWithObject: true }); return { data: new Uint8Array(data), width: info.width, height: info.height }; };
for (const f of readdirSync(work).filter((x) => x.endsWith('.png'))) {
  const name = f.slice(0, -6);
  if (only.length && !only.includes(name)) continue;
  const to = `${out}/${f.replace('png', 'ktx2')}`;
  if (existsSync(to) && statSync(to).mtimeMs > statSync(`${work}/${f}`).mtimeMs) continue;
  const set = JSON.parse(readFileSync(`${work}/${name}.json`));
  const how = f.endsWith('_n.png') ? { isUASTC: true, needSupercompression: true, uastcLDRQualityLevel: 1, enableRDO: true, rdoQualityLevel: set.rdo ?? 3 } : { isUASTC: false, qualityLevel: set.quality, compressionLevel: 1 };
  const d = await encodeToKTX2(readFileSync(`${work}/${f}`), { imageDecoder, generateMipmap: true, isPerceptual: false, isSetKTX2SRGBTransferFunc: false, isKTX2File: true, ...how });
  writeFileSync(to, d);
  console.log(f, Math.round(d.length / 1024), 'KB');
}
