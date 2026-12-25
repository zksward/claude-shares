// Emulated Quest 3 in a rendered room: both eyes, the reader's seat, sound, and putting the book away.
import { start } from './browser.mjs';
import { writeFileSync } from 'node:fs';
const { browser, page, errors } = await start({ xr: true });
const ok = (n, c, x = '') => { console.log(c ? 'ok  ' : 'FAIL', n, x); if (!c) process.exitCode = 1; };
const wait = (ms = 400) => page.waitForTimeout(ms);
const shot = async (n) => { const d = await page.evaluate(() => new Promise((res) => { const r = __app().reader; const o = r.renderer.render; r.renderer.render = function (...a) { o.apply(this, a); r.renderer.render = o; res(r.renderer.domElement.toDataURL('image/jpeg', .85)); }; })); writeFileSync(`/tmp/recline-${n}.jpg`, Buffer.from(d.split(',')[1], 'base64')); };
const place = () => page.evaluate(() => { const r = __app().reader; const g = r.places.group; const h = r.headPos(); return { off: [g.position.x - h.x, g.position.y - h.y, g.position.z - h.z].map((v) => +v.toFixed(2)), turn: +g.rotation.y.toFixed(2) }; });
const press = async (b) => { await page.evaluate((b) => xrd.controllers.right.updateButtonValue(b, 1), b); await wait(150); await page.evaluate((b) => xrd.controllers.right.updateButtonValue(b, 0), b); await wait(); };
await page.click('#shelf .open >> nth=0');
await page.waitForFunction(() => __app().reader?.texture);
await page.click('#vr'); await wait(900);
const go = async (seat, mood, name = 'storm') => {
  await page.evaluate(({ seat, mood, name }) => { __app().reader.set({ place: name, mood, seats: { [name]: seat } }); }, { seat, mood, name });
  await page.waitForFunction(({ seat, mood }) => { const u = __app().reader.places.current.userData; return u.now?.seat === seat && u.now.mood === mood; }, { seat, mood });
  await wait(900);
};
await go(0, 'storm');
let p = await place(); ok('eyes at the pictured seat', p.off[1] === -1.25 && !p.off[0] && !p.off[2] && p.turn === 0, JSON.stringify(p));
await shot('p1');
await page.evaluate(() => { xrd.position.set(.3, 1.1, .2); const a = Math.PI / 4; xrd.quaternion.set(0, Math.sin(a), 0, Math.cos(a)); }); await wait(); await press('a-button');
p = await place(); ok('window follows when brought here', Math.abs(p.turn - Math.PI / 2) < .02 && Math.abs(p.off[1] + 1.25) < .02, JSON.stringify(p));
await shot('p2');
await page.evaluate(() => { xrd.position.set(0, .6, 0); xrd.quaternion.set(Math.sin(.7), 0, 0, Math.cos(.7)); }); await wait(); await press('a-button');
p = await place(); ok('lying back: window towards the feet', Math.abs(p.turn) < .05, JSON.stringify(p));
await shot('p3');
const flash = await page.evaluate(async () => { const u = __app().reader.places.current.userData.uniforms.uFlash.value; let top = 0; const t = performance.now(); while (top < .1 && performance.now() - t < 30000) { top = Math.max(top, u.x); await new Promise((r) => setTimeout(r, 15)); } return top; });
ok('lightning strikes', flash > .1, flash.toFixed(2));
for (const mood of ['sunny', 'dusk', 'fog', 'snow']) await go(0, mood);
ok('no lightning in calm moods', await page.evaluate(() => { const r = __app().reader; return !r.places.current.userData.uniforms.uRain.value; }));
for (const seat of [1, 5, 0]) { await go(seat, 'dusk', 'mossy'); }
ok('fireflies come out at dusk', await page.evaluate(() => __app().reader.places.current.children.some((c) => c.isPoints && c.visible)));
await shot('wood');
await go(0, 'storm', 'mossy');
ok('and hide in a storm', await page.evaluate(() => !__app().reader.places.current.children.some((c) => c.isPoints && c.visible)));
await page.evaluate(() => __app().reader.set({ place: 'dusk' })); await wait(); p = await page.evaluate(() => __app().reader.places.group.rotation.y); ok('other places are level again', p === 0);
await page.evaluate(() => __app().reader.session.end()); await wait(600);
await page.evaluate(() => __app().reader.set({ place: 'storm' })); await wait(); await page.evaluate(() => document.getElementById('back').click()); await wait(); // the emulator leaves its canvas over the bar
ok('closing the book stops the room', await page.evaluate(() => __app().reader.resting));
ok('no page errors', !errors.length, JSON.stringify(errors)); await browser.close();
