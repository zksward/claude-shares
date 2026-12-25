import { chromium } from 'playwright-core';
import { readFileSync } from 'node:fs';
export async function start({ xr = false, size = { width: 1280, height: 800 } } = {}) {
  const browser = await chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--no-sandbox'] });
  const page = await browser.newPage({ viewport: size });
  page.setDefaultTimeout(8000);
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') { if (!/GPU stall|swiftshader|willReadFrequently/i.test(m.text())) errors.push(m.text()); } });
  if (xr) {
    await page.addInitScript(readFileSync('node_modules/iwer/build/iwer.min.js', 'utf8'));
    await page.addInitScript(() => { const { XRDevice, metaQuest3 } = window.IWER; window.xrd = new XRDevice(metaQuest3); xrd.installRuntime({ forceInstall: true }); xrd.stereoEnabled = false; });
  }
  await page.goto('http://localhost:5199/');
  await page.waitForSelector('#shelf li');
  return { browser, page, errors };
}
