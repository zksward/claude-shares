// Step 4: compress the pictures: colour small (ETC1S), relief and shine with more care (UASTC).
// Run from a folder that has ktx2-encoder and sharp installed: node ktx.mjs WORKDIR OUTDIR [part/of parts]
import { createRequire } from 'node:module';
import { readFileSync, writeFileSync, mkdirSync, readdirSync, existsSync, statSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

const need = createRequire(`${process.cwd()}/`);
const home = `${process.cwd()}/node_modules/ktx2-encoder/`;
const { exports: ways } = JSON.parse(readFileSync(`${home}package.json`));
const way = ways['.'] ?? ways;
const { encodeToKTX2 } = await import(pathToFileURL(home + (typeof way === 'string' ? way : way.node?.import ?? way.node ?? way.import?.default ?? way.import ?? way.default)).href);
const sharp = need('sharp');
const [work, out, part = '0/1'] = process.argv.slice(2);
const [k, of] = part.split('/').map(Number);
mkdirSync(`${out}/tex`, { recursive: true });
const imageDecoder = async (b) => {
  const { data, info } = await sharp(b).ensureAlpha().raw().toBuffer({ resolveWithObject: true });
  return { data: new Uint8Array(data), width: info.width, height: info.height };
};
for (const [i, f] of readdirSync(`${work}/tex`).sort().entries()) {
  if (i % of !== k) continue;
  const to = `${out}/tex/${f.replace('png', 'ktx2')}`;
  if (existsSync(to) && statSync(to).mtimeMs > statSync(`${work}/tex/${f}`).mtimeMs) continue;
  const how = f[0] === 'n'
    ? { isUASTC: true, needSupercompression: true, uastcLDRQualityLevel: 1, enableRDO: true, rdoQualityLevel: 1.5 }
    : { isUASTC: false, qualityLevel: 220, compressionLevel: 1 };
  const d = await encodeToKTX2(readFileSync(`${work}/tex/${f}`), { imageDecoder, generateMipmap: true, isPerceptual: false, isSetKTX2SRGBTransferFunc: false, isKTX2File: true, ...how });
  writeFileSync(to, d);
  console.log(f, (d.length / 1e6).toFixed(2), 'MB');
}
