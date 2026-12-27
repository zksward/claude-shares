// Looks at the heavens in headless Chrome. node worlds_shot.mjs out.jpg shot [shot ...]; W, H, TILE in the environment.
// shot: "name:key=value,..." with name a body, or "sky". Keys: look, dist (in radii), lon, lat (where the eye stands), sun (degrees from behind the eye), sunup, t, fov, az, el, tilt, flash.
import { execSync } from 'node:child_process';
import { createReadStream, existsSync, writeFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';

const root = new URL('../../../', import.meta.url).pathname; const { chromium } = createRequire(`${root}package.json`)('playwright-core');
const E = process.env; const W = +(E.W ?? 960); const H = +(E.H ?? 640); const [out, ...shots] = process.argv.slice(2);
const kinds = { js: 'text/javascript', html: 'text/html', wasm: 'application/wasm', webp: 'image/webp' };
const page = `<!doctype html><body style="margin:0"><script type="importmap">{"imports":{"three":"/nm/three/build/three.module.js","three/examples/":"/nm/three/examples/"}}</script><script type="module">
import * as THREE from 'three'; import { loadWorlds } from '/src/space/worlds.js';
const r = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true }); r.setSize(${W}, ${H}); r.outputColorSpace = THREE.LinearSRGBColorSpace; document.body.append(r.domElement);
const v = (value) => ({ value }); const D = Math.PI / 180;
const u = { uTime: v(0), uFade: v(1), uExposure: v(1), uLinear: v(0), uUnroom: v(new THREE.Matrix4()), uSunDir: v(new THREE.Vector3(.788, .545, -.287)), uSun: v(new THREE.Vector3(1.6, 1.52, 1.42)) };
const scene = new THREE.Scene(); const cam = new THREE.PerspectiveCamera(40, ${W / H}, .1, 2000); const home = u.uSunDir.value.clone();
const w = await loadWorlds(r, '/sky/', u); scene.add(w.sky); for (const b of Object.values(w.bodies)) { b.object.visible = false; scene.add(b.object); }
await new Promise((k) => setTimeout(k, 500));
window.shoot = async (name, o) => {
  const n = (k, d) => +(o[k] ?? d); const t = n('t', 0); u.uTime.value = t + 40; for (const b of Object.values(w.bodies)) b.object.visible = false;
  cam.fov = n('fov', name === 'sky' ? 75 : 40); cam.updateProjectionMatrix(); cam.position.set(0, 0, 0);
  const at = o.at ? new THREE.Vector3(Math.sin(n('at') * D), .3, -Math.cos(n('at') * D)) : home;
  await w.sky.mood({ look: o.look ?? 'deep', cut: true, flash: n('flash', 0), flashAt: at }); u.uSunDir.value.copy(home);
  cam.rotation.set(n('el', 10) * D, -n('az', 0) * D, 0, 'YXZ'); let b;
  if (name !== 'sky') { b = w.bodies[name]; const s = 30; const dist = n('dist', 3.4) * s; b.object.scale.setScalar(s); b.object.position.copy(new THREE.Vector3(0, 0, -dist).applyEuler(cam.rotation)); b.object.visible = true;
    // Turn the body so that the eye stands over lon, lat; then put the sun where it is wanted.
    b.object.rotation.set(0, 0, 0); const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(n('lat', 10) * D, 0, 0)); const lon = new THREE.Quaternion().setFromEuler(new THREE.Euler(0, (n('lon', 0) - 90) * D, 0)); const roll = new THREE.Quaternion().setFromEuler(new THREE.Euler(0, 0, n('tilt', 12) * D));
    b.object.quaternion.copy(cam.quaternion).multiply(roll).multiply(q).multiply(lon); const a = n('sun', 50) * D; const up = n('sunup', 15) * D; b.object.userData.sun = new THREE.Vector3(Math.sin(a) * Math.cos(up), Math.sin(up), Math.cos(a) * Math.cos(up)).applyEuler(cam.rotation); if (o.real) delete b.object.userData.sun;
    if (o.bend) b.object.userData.bend = new THREE.Vector3(-1, .3, 0); await b.load(); b.object.updateMatrixWorld(true); b.update(t); }
  if (o.aim) cam.rotation.y -= n('aim') * D;
  r.render(scene, cam); r.render(scene, cam); const c = r.info.render; console.log('#', name, JSON.stringify(o), c.calls, 'calls', c.triangles, 'triangles'); const f = r.domElement.toDataURL('image/png'); if (b) b.free(); return f;
};
window.ready = true;
</script>`;
const server = createServer((q, a) => {
  const p = decodeURIComponent(q.url.split('?')[0]); if (p === '/') { a.setHeader('content-type', 'text/html'); a.end(page); return; }
  const f = p.startsWith('/nm/') ? `${root}node_modules/${p.slice(4)}` : p.startsWith('/src/') ? root + p.slice(1) : p.startsWith('/sky/') ? `${E.SPACE ?? '/home/user/space'}/build${p}` : ''; if (!f || p.includes('..') || !existsSync(f)) { a.statusCode = 404; a.end(); return; }
  a.setHeader('content-type', kinds[f.split('.').pop()] ?? 'application/octet-stream'); createReadStream(f).pipe(a);
}).listen(0);
const b = await chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--no-sandbox'] });
const p = await b.newPage({ viewport: { width: W, height: H } });
p.on('console', (m) => (['error', 'warning'].includes(m.type()) || /^#/.test(m.text())) && !/GPU stall|favicon|404|INVALID_OPERATION/.test(m.text()) && console.log(m.text().slice(0, 1400))); p.on('pageerror', (e) => console.log('PAGEERR', e.message));
await p.goto(`http://localhost:${server.address().port}/`); await p.waitForFunction(() => window.ready, null, { timeout: 60000 });
const files = [];
for (const s of shots) { const [name, keys = ''] = s.split(':'); const o = Object.fromEntries(keys.split(',').filter(Boolean).map((k) => k.split('='))); const d = await p.evaluate(([n, k]) => window.shoot(n, k), [name, o]); const f = `/tmp/worlds-${process.pid}-${files.length}.png`; writeFileSync(f, Buffer.from(d.split(',')[1], 'base64')); files.push(f); }
await b.close(); server.close();
execSync(files.length > 1 ? `montage ${files.join(' ')} -tile ${E.TILE ?? 2}x -geometry +3+3 -background black -quality 90 ${out}` : `convert ${files[0]} -quality 93 ${out}`); execSync(`rm ${files.join(' ')}`);
