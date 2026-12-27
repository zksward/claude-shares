// node fleet_shot.mjs out.jpg shots.json   (or a JSON string): pictures of ships, laid out as one sheet. W, H size of each; TILE columns.
import { createRequire } from 'node:module'; import http from 'node:http'; import { readFileSync, existsSync, writeFileSync } from 'node:fs'; import { execFileSync } from 'node:child_process';
const repo = '/home/user/vr-ereader/', here = `${repo}scripts/places/asteroid3d/`; const { chromium } = createRequire(repo + 'package.json')('playwright-core');
const [out, what] = process.argv.slice(2); const shots = JSON.parse(existsSync(what) ? readFileSync(what) : what); const E = process.env; const W = +(E.W ?? 960), H = +(E.H ?? 600);
const kind = { js: 'text/javascript', html: 'text/html', json: 'application/json', wasm: 'application/wasm' };
const server = http.createServer((q, a) => { const p = decodeURIComponent(q.url.split('?')[0]); const f = p === '/' ? here + 'fleet_test.html' : p.startsWith('/repo/') ? repo + p.slice(6) : p.startsWith('/fleet/') ? '/home/user/space/build/fleet/' + p.slice(7) : ''; if (!f || p.includes('..') || !existsSync(f)) { a.writeHead(404).end(); return; } a.writeHead(200, { 'content-type': kind[f.split('.').pop()] ?? 'application/octet-stream' }).end(readFileSync(f)); });
await new Promise((k) => server.listen(0, '127.0.0.1', k));
const b = await chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--no-sandbox'] }); const p = await b.newPage({ viewport: { width: W, height: H } });
p.on('console', (m) => ['error', 'warning'].includes(m.type()) && !/GPU stall|favicon|404/.test(m.text()) && console.log(m.text().slice(0, 1800))); p.on('pageerror', (e) => console.log('PAGEERR', e.message));
await p.goto(`http://127.0.0.1:${server.address().port}/`); await p.waitForFunction(() => window.ready); const files = [];
for (const [i, s] of shots.entries()) { const r = await p.evaluate((s) => window.shot(s), s); const f = `/tmp/fleet-${process.pid}-${i}.png`; writeFileSync(f, Buffer.from(r.png.split(',')[1], 'base64')); files.push(f); console.log(s.name, s.dist ?? '', JSON.stringify(r.info)); }
await b.close(); server.close();
execFileSync('montage', [...files, '-tile', `${E.TILE ?? 2}x`, '-geometry', '+3+3', '-background', '#333', '-quality', '91', out]); execFileSync('rm', files);
