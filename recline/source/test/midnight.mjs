// Emulated Quest 3 in the Midnight Library, with both eyes drawn: seats, moods, lying back, and how much there is to draw.
import { start } from './browser.mjs';
import { writeFileSync } from 'node:fs';
const { browser, page, errors } = await start({ xr: true });
const ok = (n, c, x = '') => { console.log(c ? 'ok  ' : 'FAIL', n, x); if (!c) process.exitCode = 1; };
const wait = (ms = 400) => page.waitForTimeout(ms);
const shot = async (n) => { const d = await page.evaluate(() => new Promise((res) => { const r = __app().reader; const o = r.renderer.render; r.renderer.render = function (...a) { o.apply(this, a); r.renderer.render = o; res(r.renderer.domElement.toDataURL('image/jpeg', .85)); }; })); writeFileSync(`/tmp/recline-${n}.jpg`, Buffer.from(d.split(',')[1], 'base64')); };
const go = async (seat, mood, name = 'midnight') => {
  await page.evaluate(({ seat, mood, name }) => { __app().reader.set({ place: name, mood, seats: { [name]: seat } }); }, { seat, mood, name });
  await page.waitForFunction(({ seat, mood }) => { const u = __app().reader.places.current.userData; return u.now?.seat === seat && u.now.mood === mood; }, { seat, mood }, { timeout: 40000 });
  await wait(1200);
};
/** Where the reader's eyes are, in the room's own space. */
const eyes = () => page.evaluate(() => { const r = __app().reader; const room = r.places.current.children[0]; return r.headPos().applyMatrix4(room.matrixWorld.clone().invert()).toArray().map((v) => +v.toFixed(2)); });
const near = (a, b) => a.every((v, i) => Math.abs(v - b[i]) < 0.03);

await page.evaluate(() => { xrd.stereoEnabled = true; });
await page.click('#shelf .open >> nth=0');
await page.waitForFunction(() => __app().reader?.texture);
await page.click('#vr'); await wait(900);
await go(0, 'dusk');
let p = await eyes(); ok('eyes at the first seat', near(p, [0, 1.25, 0]), p);
const load = await page.evaluate(() => new Promise((res) => { const { renderer: g } = __app().reader; const o = g.render; g.render = function (...a) { o.apply(this, a); g.render = o; res([g.info.render.calls, g.info.render.triangles, g.xr.getFoveation()]); }; }));
ok('light enough for a headset', load[0] < 120 && load[1] < 1.6e6, load.join(' '));
ok('page is shown in the room', await page.evaluate(() => { const r = __app().reader; return r.body.group.visible && r.places.seated; }));
await shot('m1');
await page.evaluate(() => { xrd.position.set(0, .6, 0); xrd.quaternion.set(Math.sin(.7), 0, 0, Math.cos(.7)); }); await wait();
await page.evaluate(() => xrd.controllers.right.updateButtonValue('a-button', 1)); await wait(200); await page.evaluate(() => xrd.controllers.right.updateButtonValue('a-button', 0)); await wait();
p = await eyes(); ok('lying back, the eyes stay at the seat', near(p, [0, 1.25, 0]), p); await shot('m2');
await go(4, 'dusk'); p = await eyes(); ok('another seat', near(p, [0, 1.25, -11.6]), p);
for (const mood of ['storm', 'sunny', 'fog', 'snow']) await go(4, mood);
ok('snow outside', await page.evaluate(() => __app().reader.places.current.userData.uniforms.uSnow.value === 1));
await page.evaluate(() => { __app().reader.set({ place: 'dusk' }); }); await wait();
ok('other places are level and full sharp', await page.evaluate(() => { const r = __app().reader; return r.places.group.rotation.y === 0 && r.renderer.xr.getFoveation() === 0; }));
ok('no page errors', !errors.length, JSON.stringify(errors)); await browser.close();
