// Emulated Quest 3: enter VR, turn pages with the controller, lie down, use passthrough.
import { start } from './browser.mjs';
import { writeFileSync } from 'node:fs';
const { browser, page, errors } = await start({ xr: true });
const ok = (n, c, x = '') => { console.log(c ? 'ok  ' : 'FAIL', n, x); if (!c) process.exitCode = 1; };
await page.click('#shelf .open >> nth=0');
await page.waitForFunction(() => __app().reader?.texture);
await page.waitForTimeout(300);
ok('both buttons offered', await page.isVisible('#vr') && await page.isVisible('#ar'));
await page.evaluate(() => { const r = __app().reader; return r.goTo(r.view.book.toc.at(2)); });
const st = () => page.evaluate(() => { const r = __app().reader; const d = r.desk; const h = r.headPos(); const z = d.position.clone().sub(h); return { page: r.view.page, dist: +z.length().toFixed(2), dir: z.normalize().toArray().map((v) => +v.toFixed(2)), up: d.up.clone().applyQuaternion(d.quaternion).toArray().map((v) => +v.toFixed(2)), mode: r.mode, s: !!r.session }; });
const wait = (ms = 350) => page.waitForTimeout(ms);
const shot = async (n) => { const d = await page.evaluate(() => new Promise((res) => { const r = __app().reader; const o = r.renderer.render; r.renderer.render = function (...a) { o.apply(this, a); r.renderer.render = o; res(r.renderer.domElement.toDataURL('image/jpeg', .85)); }; })); writeFileSync(`/tmp/recline-${n}.jpg`, Buffer.from(d.split(',')[1], 'base64')); };
await page.click('#vr'); await wait(800);
let s = await st(); ok('session on, page ahead', s.s && s.dir[2] < -0.95, JSON.stringify(s));
// aim right controller at a world point
const aim = (fn) => page.evaluate((f) => { const r = __app().reader; const T = r.desk.position.constructor; const p = eval(f)(r, T); const c = xrd.controllers.right; const o = new T(0.2, 1.3, -0.2); c.position.set(o.x, o.y, o.z); const q = r.desk.quaternion.clone().setFromUnitVectors(new T(0, 0, -1), p.sub(o).normalize()); c.quaternion.set(q.x, q.y, q.z, q.w); }, fn);
const press = async (b, h = 'right') => { await page.evaluate(([b, h]) => xrd.controllers[h].updateButtonValue(b, 1), [b, h]); await wait(150); await page.evaluate(([b, h]) => xrd.controllers[h].updateButtonValue(b, 0), [b, h]); await wait(300); };
await aim('(r,T)=>r.desk.localToWorld(new T(.2,0,0))'); await wait();
await shot('x1');
await press('trigger'); s = await st(); ok('trigger on page → next', s.page === 1, s.page);
await aim('(r,T)=>r.desk.localToWorld(new T(-.4,0,0))'); await wait(); await press('trigger'); s = await st(); ok('left edge → back', s.page === 0, s.page);
await aim('(r,T)=>new T(5,3,2)'); await wait(); await press('trigger'); s = await st(); ok('trigger off page → next', s.page === 1, s.page);
await page.evaluate(() => xrd.controllers.right.updateAxes('thumbstick', 1, 0)); await wait(); await page.evaluate(() => xrd.controllers.right.updateAxes('thumbstick', 0, 0)); await wait(); s = await st(); ok('stick flick = exactly one page', s.page === 2, s.page);
// the left stick turns the surroundings, not the page
const facing = () => page.evaluate(() => { const r = window.__app().reader; return { turn: r.places.group.rotation.y, desk: r.desk.position.toArray().join(), page: r.view.pos.offset, to: r.facing.to }; });
const f0 = await facing();
await page.evaluate(() => xrd.controllers.left.updateAxes('thumbstick', 1, 0)); await wait(); await page.evaluate(() => xrd.controllers.left.updateAxes('thumbstick', 0, 0)); await wait(1200);
const f1 = await facing(); ok('left stick looks round, page stays', Math.abs(f1.to - Math.PI / 6) < 1e-6 && Math.abs(f1.turn - f0.turn - Math.PI / 6) < 0.01 && f1.desk === f0.desk && f1.page === f0.page, JSON.stringify([f0, f1]));
// toolbar: press each menu
const bar = async (id) => { await page.evaluate((id) => { window.__w = __app().reader.bar.list.find((b) => b.id === id); }, id); await aim('(r,T)=>{const b=r.bar,w=window.__w;return b.mesh.localToWorld(new T(((w.x+w.w/2)/b.canvas.width-.5)*1.12,(.5-(w.y+w.h/2)/b.canvas.height)*.095,0))}'); await wait(); await press('trigger'); };
await bar('places'); s = await st(); ok('Places opens', s.mode === 'places', s.mode); await shot('x2');
await bar('places'); s = await st(); ok('Places closes', s.mode === null, s.mode);
// grip drag
await aim('(r,T)=>r.desk.position.clone()'); await wait();
const before = await st();
await page.evaluate(() => xrd.controllers.right.updateButtonValue('squeeze', 1)); await wait(150);
await page.evaluate(() => { const r = __app().reader; const T = r.desk.position.constructor; const q = xrd.controllers.right.quaternion; const n = r.desk.quaternion.clone().setFromAxisAngle(new T(0, 1, 0), 0.6).multiply(r.desk.quaternion.clone().set(q.x, q.y, q.z, q.w)); q.set(n.x, n.y, n.z, n.w); }); await wait(200);
await page.evaluate(() => xrd.controllers.right.updateButtonValue('squeeze', 0)); await wait();
s = await st(); ok('grip moves page left, still upright', s.dir[0] < -0.4 && s.up[1] > .9, JSON.stringify([before.dir, s.dir, s.up]));
// lying on the back, head toward +z
const pose = (x, y, z, w, h) => page.evaluate(([x, y, z, w, h]) => { xrd.quaternion.set(x, y, z, w); xrd.position.set(0, h, 0); }, [x, y, z, w, h]);
await pose(Math.sin(.7), 0, 0, Math.cos(.7), .6); await wait(); await press('a-button'); s = await st(); ok('lying back: page overhead', s.dir[1] > .9, JSON.stringify(s)); await shot('x3');
// lying on the right side: head rolled 90°
await pose(0, 0, -Math.SQRT1_2, Math.SQRT1_2, .5); await wait(); await press('a-button'); s = await st(); ok('on side: page rolls with head', Math.abs(s.up[0]) > .95, JSON.stringify(s)); await shot('x4');
await press('b-button'); ok('B hides controls', await page.evaluate(() => !__app().reader.bar.mesh.visible));
await pose(0, 0, 0, 1, 1.5); await wait(); await press('b-button'); await press('a-button');
// book switch inside VR
await page.evaluate(() => { const r = __app().reader; r.setStyle('book'); return r.busy; }); await wait(); await press('trigger', 'left'); await wait(700); await shot('x5');
// hands
await page.evaluate(() => { xrd.primaryInputMode = 'hand'; }); await wait(400);
const pg = (await st()).page; await page.evaluate(() => { xrd.hands.right.position.set(.2, 1.3, -.3); xrd.hands.right.quaternion.set(0, 1, 0, 0); }); await wait();
await page.evaluate(() => xrd.hands.right.updatePinchValue(1)); await wait(200); await page.evaluate(() => xrd.hands.right.updatePinchValue(0)); await wait(); s = await st(); ok('stray pinch ignored', s.page === pg, `${pg}→${s.page}`);
await page.evaluate(() => xrd.hands.right.quaternion.set(0, 0, 0, 1)); await wait();
await page.evaluate(() => xrd.hands.right.updatePinchValue(1)); await wait(200); await page.evaluate(() => xrd.hands.right.updatePinchValue(0)); await wait(700); s = await st(); ok('pinch on page turns', s.page !== pg, `${pg}→${s.page}`);
const see = await page.evaluate(async () => {
  const { reader: r, store } = __app();
  const at = (x, y) => { const [cr, cg, cb, ca] = r.sheets.find((q) => q.texture === r.texture).ctx.getImageData(x, y, 1, 1).data; return [cr, cg, cb, ca]; };
  r.set({ opacity: 0.2, ink: 'white' }); await r.busy;
  const paper = at(20, 20);
  const c = r.sheets.find((q) => q.texture === r.texture); const d = c.ctx.getImageData(0, 0, c.canvas.width, c.canvas.height).data;
  let white = 0; for (let i = 0; i < d.length; i += 4) if (d[i] > 250 && d[i + 1] > 250 && d[i + 2] > 250 && d[i + 3] > 250) white++;
  const saved = store.loadSettings();
  r.set({ opacity: 1, ink: 'auto' }); await r.busy;
  return { paper: paper[3], white, saved: [saved.opacity, saved.ink] };
});
ok('see-through page, white words', Math.abs(see.paper - 128) < 3 && see.white > 2000 && see.saved[0] === 0.2 && see.saved[1] === 'white', JSON.stringify(see));
await page.evaluate(() => __app().reader.session.end()); await wait(600); ok('exit restores 2D bar', await page.isVisible('#back')); await page.screenshot({ path: '/tmp/recline-x6.jpg', type: 'jpeg' });
await page.evaluate(() => document.getElementById('ar').click()); await wait(700); ok('passthrough hides place', await page.evaluate(() => { const r = __app().reader; return r.passthrough && !r.scene.background && r.places.group.children.every((c) => !c.visible); }));
await page.evaluate(() => __app().reader.session.end()); await wait(500);
await page.reload(); await page.waitForSelector('#shelf li'); await page.click('#shelf .open >> nth=0'); await page.waitForFunction(() => __app().reader?.texture); const re = await st(); ok('position survives reload', re.page === s.page, re.page);
console.log(errors); await browser.close();
