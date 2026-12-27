// Renders a gallery picture for every place into src/thumbs. Needs Chrome and `npm run dev` on port 5199:
//   npx vite --port 5199   then   npm run thumbs
import { writeFileSync } from 'node:fs';
import { chromium } from 'playwright-core';

const browser = await chromium.launch({ executablePath: process.env.CHROME ?? '/usr/bin/google-chrome', args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--no-sandbox'] });
const page = await browser.newPage({ viewport: { width: 520, height: 206 } });
await page.goto('http://localhost:5199/');
await page.click('#shelf .open');
await page.waitForFunction(() => window.__app().reader?.body);
await page.waitForTimeout(500);
const shots = [];
const VIEWS = { asteroid: [0.56, 0.12, 905] }; // turn, tilt and time of the picture, where straight ahead is not the best one
const only = process.argv.slice(2); // npm run thumbs -- midnight
for (const id of only.length ? only : await page.evaluate(() => window.__app().places)) {
  const url = await page.evaluate(async ([name, view]) => {
    const { reader: r } = window.__app();
    r.set({ place: name, mood: null, seats: {} });
    const { userData } = r.places.current;
    if (userData.move) {
      userData.clock = view[2];
      while (!userData.now) await new Promise((k) => setTimeout(k, 50));
    }
    r.places.group.position.set(0, r.places.seated ? r.camera.position.y - 1.25 : 0, 0);
    r.desk.visible = false;
    r.camera.rotation.set(view[1], view[0], 0, 'YXZ');
    r.camera.fov = 58;
    r.camera.updateProjectionMatrix();
    const flies = !!userData.flight;
    for (let i = 0; i < (flies ? 60 : 1); i++) { // what passes in space loads as it comes near
      if (i) await new Promise((k) => setTimeout(k, 100));
      if (flies) userData.clock = view[2];
      userData.tick?.(r.camera.matrixWorld);
    }
    r.renderer.render(r.scene, r.camera);
    return r.renderer.domElement.toDataURL('image/jpeg', 0.86);
  }, [id, VIEWS[id] ?? [0, 0.06, 137.3]]);
  shots.push([id, url]);
}
await browser.close();
// Written last, because the dev server reloads the page when these files change.
for (const [id, url] of shots) writeFileSync(`src/thumbs/${id}.jpg`, Buffer.from(url.split(',')[1], 'base64'));
console.log(shots.map(([id]) => id).join(', '));
