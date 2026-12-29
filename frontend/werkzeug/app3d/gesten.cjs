// Nach erzeugen.sh: node gesten.cjs <playwright-core> <chrome> [Assetverzeichnis]
// Offline mit Testdaten. Die echte Touch-Ereignisfolge enthält auch Pointer-Events.
const { chromium } = require(process.argv[2]);
const assert = require('node:assert/strict');
const path = require('node:path');
const assets = process.argv[4] ?? '/tmp/fitness-app3d';

(async () => {
  const browser = await chromium.launch({
    executablePath: process.argv[3], args: ['--enable-unsafe-swiftshader'],
  });
  try {
    const page = await browser.newPage({ viewport: { width: 340, height: 460 }, hasTouch: true });
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    await page.route('**/*', route => {
      const file = new URL(route.request().url()).pathname.slice(1) || 'index.html';
      return /^[a-z.]+$/.test(file) ? route.fulfill({ path: path.join(assets, file) }) : route.abort();
    });
    await page.addInitScript(() => {
      window.taps = [];
      window.Fitness = { bereit: () => { window.ready = true; }, muskel: id => window.taps.push(id) };
    });
    await page.goto('https://appassets.local/');
    await page.waitForFunction(() => window.ready && window.figur);
    await page.evaluate(() => window.figur({
      werte: { vastus_medialis: 1, rectus_femoris: 2, vastus_lateralis: 3 },
      faerbung: 'muskeln', ausgewaehlt: null,
    }));
    const cdp = await page.context().newCDPSession(page);
    for (const [type, d] of [['touchStart', 12], ['touchMove', 24], ['touchMove', 46], ['touchEnd', 0]]) {
      await cdp.send('Input.dispatchTouchEvent', {
        type, touchPoints: d ? [{ x: 170 - d, y: 330 }, { x: 170 + d, y: 330 }] : [],
      });
    }
    // Die Kamera nähert sich pro Bild um 20 Prozent dem Ziel.
    await page.evaluate(async () => {
      for (let i = 0; i < 32; i++) await new Promise(requestAnimationFrame);
    });
    assert.deepEqual(await page.evaluate(() => window.taps), []);
    await page.touchscreen.tap(96, 168);
    assert.deepEqual(await page.evaluate(() => window.taps), ['rectus_femoris']);
    await page.getByRole('button', { name: 'Ganze Figur von vorne' }).tap();
    assert.deepEqual(await page.evaluate(() => window.taps), ['rectus_femoris']);
    assert.deepEqual(errors, []);
    console.log('Zoom, Muskeltipp und Rückkehr zur Vorderansicht geprüft.');
  } finally {
    await browser.close();
  }
})();
