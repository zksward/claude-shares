// Emulated Quest 3 on the asteroid, with both eyes drawn: seats, skies, the whole flight, calling the saucer, and how much there is to draw.
import { start } from './browser.mjs';
import { writeFileSync } from 'node:fs';
const part = process.argv[2]; // `seats` or `flight` for one half alone; both without it
const { browser, page, errors } = await start({ xr: true });
const ok = (n, c, x = '') => { console.log(c ? 'ok  ' : 'FAIL', n, x); if (!c) process.exitCode = 1; };
const wait = (ms = 400) => page.waitForTimeout(ms);
const shot = async (n) => { const d = await page.evaluate(() => new Promise((res) => { const r = __app().reader; const o = r.renderer.render; r.renderer.render = function (...a) { o.apply(this, a); r.renderer.render = o; res(r.renderer.domElement.toDataURL('image/jpeg', 0.8)); }; })); writeFileSync(`/tmp/asteroid-${n}.jpg`, Buffer.from(d.split(',')[1], 'base64')); };
const room = (fn, arg) => page.evaluate(`(${fn})(__app().reader.places.current.userData, ${JSON.stringify(arg)})`);
const go = async (seat, mood) => {
  await page.evaluate(({ seat, mood }) => { __app().reader.set({ place: 'asteroid', mood, seats: { asteroid: seat } }); }, { seat, mood });
  await page.waitForFunction(({ seat, mood }) => { const u = __app().reader.places.current.userData; return u.now?.seat === seat && u.now.mood === mood && u.room.uniforms.uFade.value > 0.9; }, { seat, mood }, { timeout: 60000 });
};
const eyes = () => page.evaluate(() => { const r = __app().reader; const { group } = r.places.current.userData.room; return r.headPos().applyMatrix4(group.matrixWorld.clone().invert()).toArray().map((v) => +v.toFixed(2)); });
const near = (a, b) => a.every((v, i) => Math.abs(v - b[i]) < 0.03);

await page.evaluate(() => { xrd.stereoEnabled = true; });
await page.click('#shelf .open >> nth=0');
await page.waitForFunction(() => __app().reader?.texture);
await page.click('#vr'); await wait(900);
await go(0, 'night');
let p = await eyes(); ok('eyes at the first seat', near(p, [2.1, 1.15, -1.7]), p);
await page.waitForFunction(() => { const f = __app().reader.places.current.userData.room.flight; return f.worlds.bodies.earth.ready && f.worlds.bodies.earth.object.visible; }, null, { timeout: 60000 }); await wait(600);
const load = await page.evaluate(() => new Promise((res) => { const { renderer: g } = __app().reader; const o = g.render; g.render = function (...a) { o.apply(this, a); g.render = o; res([g.info.render.calls, g.info.render.triangles]); }; }));
ok('light enough for a headset (both eyes)', load[0] < 120 && load[1] < 1.4e6, load.join(' '));
ok('page is shown in front', await page.evaluate(() => { const r = __app().reader; return r.body.group.visible && r.places.seated; }));
ok('nothing of the place is drawn after the page', await page.evaluate(() => { let good = true; __app().reader.places.current.traverse((o) => { if (o.isMesh || o.isPoints) good &&= !o.material.transparent && o.renderOrder <= -12; }); return good; }));
if (part !== 'flight') {
ok('worlds far away are not cut off', await page.evaluate(() => __app().reader.camera.far > 6000));
ok('the first thing one sees is the earth', (await room((u) => u.flight.now.name)) === 'Earth'); await shot('v1');
ok('eight seats', await room((u) => u.seats.length) === 8);
for (const mood of ['storm', 'sunny', 'dusk', 'fog', 'snow']) { await go(4, mood); ok(`sky: ${mood}`, await room((u) => Number.isFinite(u.room.uniforms.uShine.value.x))); }
await go(3, 'night');

// The menu
await page.evaluate(() => { __app().reader.setMode('places'); }); await wait();
const cells = await page.evaluate(() => { const r = __app().reader; return r.menuWidgets(1720, 1960).filter((c) => ['onward', 'call', 'm-night', 'm-fog'].includes(c.id)).map((c) => c.label); }); await shot('menu');
const next = await room((u) => u.flight.next); ok('says what comes next', !!next.name && next.wait > 0, `${JSON.stringify(cells)} ${JSON.stringify(next)}`);
await page.evaluate(() => { __app().reader.setMode(null); });
await room((u) => { u.flight.onward(); });
await page.waitForFunction((w) => __app().reader.places.current.userData.flight.now.f > w && __app().reader.places.current.userData.room.uniforms.uFade.value > 0.9, 60, { timeout: 20000 }); ok('flies on', true, JSON.stringify(await room((u) => u.flight.now)));
await room((u) => { u.flight.call(); });
await page.waitForFunction(() => { const s = __app().reader.places.current.userData.room.flight.fleet.ships.saucer; return s.ready && s.object.visible; }, null, { timeout: 40000 }); ok('a saucer comes when called', true); await shot('saucer');

}
if (part !== 'seats') {
// The whole journey, second by second, without waiting for it or fetching anything.
const trip = await page.evaluate(() => {
  const r = __app().reader; const u = r.places.current.userData; r.renderer.setAnimationLoop(null); const f = u.room.flight; const all = [...Object.values(f.worlds.bodies), ...Object.values(f.fleet.ships)];
  for (const b of all) { b.load = async () => {}; b.free = () => {}; b.object.visible = false; Object.defineProperty(b, 'ready', { get: () => b.object.userData.want ?? true, set() {}, configurable: true }); }
  const out = { bad: [], most: 0, dull: 0, dullest: 0, close: 99, who: '', names: new Set(), ships: new Set(), quick: 0, fast: '' }; const was = {}; let base = 5000;
  for (let t = 0; t < 1920; t += 0.5) {
    f.tick(base + t, 0.5, true); const { now } = f; const q = u.room.uniforms; if (![...q.uShine.value, ...q.uShineDir.value, ...q.uSpotLit.value].every(Number.isFinite)) out.bad.push(['light', t]);
    if (now.name) { out.names.add(now.name); } if (now.ship) out.ships.add(now.ship);
    if (now.name || now.ship) out.dull = 0; else out.dullest = Math.max(out.dullest, out.dull += 0.5);
    out.most = Math.max(out.most, Object.values(f.worlds.bodies).filter((b) => b.object.visible).length);
    for (const [n, s] of Object.entries(f.fleet.ships)) {
      if (!s.object.visible) { delete was[n]; continue; } const { x, y, z } = s.object.position; if (![x, y, z, s.object.scale.x].every(Number.isFinite)) out.bad.push([n, t]);
      if (n === 'scout') continue; const gap = Math.hypot(x / 22, y / 12, z / 35); const room = Math.hypot(x, y, z) - s.length / 2; if (gap < 1.0 && Math.hypot(x, z) < 34 && y < 8) out.bad.push([n, 'hits', t]); if (room < out.close) { out.close = room; out.who = `${n} ${t}`; }
    }
  }
  return { ...out, names: [...out.names], ships: [...out.ships], bad: out.bad.slice(0, 6) };
});
ok('the whole flight runs clean', !trip.bad.length, JSON.stringify(trip.bad)); ok('never more than six worlds at once', trip.most <= 6, trip.most);
ok('every world and every ship is met', trip.names.length >= 17 && trip.ships.length === 13, `${trip.names.length} ${trip.ships.length} ${trip.ships}`); ok('never long without something to see', trip.dullest < 40, `${trip.dullest} s`); console.log('     nearest ship', trip.close.toFixed(1), 'm', trip.who);
await room((u) => { for (const l of [1, 2, 3]) u.room.ease(l); }); await wait(3000);
ok('can draw less', await room((u) => u.room.group.children.some((o) => o.material?.defines?.LITE)));
await page.evaluate(() => { const r = __app().reader; r.set({ place: 'dusk' }); r.tick(performance.now()); }); await wait();
ok('other places are as before', await page.evaluate(() => { const r = __app().reader; return r.camera.far === 200; }));
}
ok('no page errors', !errors.length, JSON.stringify(errors)); await browser.close();
