// Step 6: compress the texture stack: colour small (ETC1S), normals careful (UASTC)
import { encodeToKTX2 } from 'ktx2-encoder'; import sharp from 'sharp'; import { readFileSync, writeFileSync, mkdirSync, readdirSync } from 'node:fs';
const src = '/home/user/lab/library/work/tex/', out = 'public/library/tex/'; mkdirSync(out, { recursive: true });
const imageDecoder = async (b) => { const { data, info } = await sharp(b).ensureAlpha().raw().toBuffer({ resolveWithObject: true }); return { data: new Uint8Array(data), width: info.width, height: info.height }; };
for (const f of (process.argv[2] ? process.argv.slice(2) : readdirSync(src))) {
  const n = f[0] === 'n'; const t = Date.now();
  const d = await encodeToKTX2(readFileSync(src + f), { imageDecoder, generateMipmap: true, isPerceptual: false, isSetKTX2SRGBTransferFunc: false, isKTX2File: true, ...(n ? { isUASTC: true, needSupercompression: true, uastcLDRQualityLevel: 1, enableRDO: true, rdoQualityLevel: 1.5 } : { isUASTC: false, qualityLevel: 190, compressionLevel: 1 }) });
  writeFileSync(out + f.replace('png', 'ktx2'), d); console.log(f, (d.length / 1e6).toFixed(2), 'MB', Date.now() - t, 'ms');
}
