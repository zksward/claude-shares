// Emulated Quest 3 in the live Dark manor, with both eyes drawn: seats, moods, lying back, keeping up, and how much there is to draw.
import { start } from './browser.mjs';
import { writeFileSync } from 'node:fs';
const { browser, page, errors } = await start({ xr: true });
const ok = (n, c, x = '') => { console.log(c ? 'ok  ' : 'FAIL', n, x); if (!c) process.exitCode = 1; };
const wait = (ms = 400) => page.waitForTimeout(ms);
const shot = async (n) => { const d = await page.evaluate(() => new Promise((res) => { const r = __app().reader; const o = r.renderer.render; r.renderer.render = function (...a) { o.apply(this, a); r.renderer.render = o; res(r.renderer.domElement.toDataURL('image/jpeg', .85)); }; })); writeFileSync(`/tmp/recline-${n}.jpg`, Buffer.from(d.split(',')[1], 'base64')); };
const room = (fn, arg) => page.evaluate(`(${fn})(__app().reader.places.current.userData, ${JSON.stringify(arg)})`);
const go = async (seat, mood) => {
  await page.evaluate(({ seat, mood }) => { __app().reader.set({ place: 'manorlive', mood, seats: { manorlive: seat } }); }, { seat, mood });
  await page.waitForFunction(({ seat, mood }) => { const u = __app().reader.places.current.userData; return u.now?.seat === seat && u.now.mood === mood && u.room.uniforms.uFade.value > 0.9; }, { seat, mood }, { timeout: 90000 });
};
/** Where the reader's eyes are, in the room's own space. */
const eyes = () => page.evaluate(() => { const r = __app().reader; const { group } = r.places.current.userData.room; return r.headPos().applyMatrix4(group.matrixWorld.clone().invert()).toArray().map((v) => +v.toFixed(2)); });
const near = (a, b) => a.every((v, i) => Math.abs(v - b[i]) < 0.03);

await page.evaluate(() => { xrd.stereoEnabled = true; });
await page.click('#shelf .open >> nth=0');
await page.waitForFunction(() => __app().reader?.texture);
await page.click('#vr'); await wait(900);
await go(0, 'storm');
let p = await eyes(); ok('eyes at the first seat', near(p, [0, 1.25, 0]), p);
const load = await page.evaluate(() => new Promise((res) => { const { renderer: g } = __app().reader; const o = g.render; g.render = function (...a) { o.apply(this, a); g.render = o; res([g.info.render.calls, g.info.render.triangles, g.xr.getFoveation()]); }; }));
ok('light enough for a headset (both eyes)', load[0] < 120 && load[1] < 2.4e6, load.join(' '));
ok('page is shown in the room', await page.evaluate(() => { const r = __app().reader; return r.body.group.visible && r.places.seated; }));
ok('nothing of the room is drawn after the page', await page.evaluate(() => { let good = true; __app().reader.places.current.traverse((o) => { if (o.isMesh || o.isPoints) good &&= !o.material.transparent && o.renderOrder >= -20 && o.renderOrder <= -12; }); return good; }));
await wait(1200);
const s = await room((u) => u.stats()); ok('tells how fast it runs', s.fps > 0 && s.calls > 0 && s.triangles > 0 && s.level >= 0, JSON.stringify(s));
await shot('v1');
await page.evaluate(() => { xrd.position.set(0, .6, 0); xrd.quaternion.set(Math.sin(.7), 0, 0, Math.cos(.7)); }); await wait();
await page.evaluate(() => xrd.controllers.right.updateButtonValue('a-button', 1)); await wait(300); await page.evaluate(() => xrd.controllers.right.updateButtonValue('a-button', 0)); await wait();
p = await eyes(); ok('lying back, the eyes stay at the seat', near(p, [0, 1.25, 0]), p); await shot('v2');
const seats = await room((u) => u.seats.length); ok('eight seats', seats === 8);
await go(4, 'night'); p = await eyes(); ok('another seat', near(p, [-2.4, 1.35, 3.45]), p); await shot('v3');
ok('the fire burns low at night', await room((u) => u.room.uniforms.uFire.value < 0.6 && u.uniforms.uNight.value === 1));
for (const mood of ['storm', 'sunny', 'dusk', 'fog', 'snow']) await go(4, mood);
ok('snow outside', await room((u) => u.uniforms.uSnow.value === 1 && u.uniforms.uNight.value === 0));
ok('the fire flickers', await page.evaluate(async () => { const f = __app().reader.places.current.userData.room.uniforms.uFireLit; const seen = new Set(); for (let i = 0; i < 6; i++) { await new Promise((k) => setTimeout(k, 180)); seen.add(f.value.toFixed(4)); } return seen.size > 2; }));
const before = await room((u) => u.room.group.children.filter((o) => o.visible).length);
await room((u) => { for (const l of [1, 2, 3]) u.room.ease(l); }); await wait(3000);
ok('can draw less', await room((u, n) => u.room.group.children.filter((o) => o.visible).length < n && u.room.group.children.some((o) => o.material.defines?.LITE), before));
await page.evaluate(() => { __app().reader.set({ place: 'dusk' }); }); await wait();
ok('other places are level and full sharp', await page.evaluate(() => { const r = __app().reader; return r.places.group.rotation.y === 0 && r.renderer.xr.getFoveation() === 0; }));
ok('no page errors', !errors.length, JSON.stringify(errors)); await browser.close();
