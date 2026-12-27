// Holt die Körperkarte für die App aus der Probebühne (Kartenmodus) und legt
// karte.json samt Lichtbildern in den Bildordner (frontend/public/uebungen).
// Aufruf: node karte.mjs <buehne-dist> <zielordner>
import { createRequire } from 'node:module';
import { readdirSync, readFileSync, writeFileSync, existsSync, statSync, renameSync } from 'node:fs';
import { homedir } from 'node:os';
import { join, extname } from 'node:path';
const require = createRequire(import.meta.url);
const npx = `${homedir()}/.npm/_npx`;
const pw = readdirSync(npx).map((d) => `${npx}/${d}/node_modules/playwright-core`)
  .find((p) => { try { require.resolve(p); return true; } catch { return false; } });
const { chromium } = require(pw);
const [dist, ziel] = process.argv.slice(2);
const TYPEN = { '.js': 'text/javascript', '.css': 'text/css', '.html': 'text/html', '.woff2': 'font/woff2' };

const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const seite = await browser.newPage({ viewport: { width: 400, height: 800 } });
seite.on('pageerror', (e) => console.error('Seitenfehler:', e.message));
await seite.route('http://buehne.probe/**', (route) => {
  const url = new URL(route.request().url());
  let datei = join(dist, url.pathname);
  if (!existsSync(datei) || statSync(datei).isDirectory()) datei = join(dist, 'index.html');
  return route.fulfill({ status: 200, contentType: TYPEN[extname(datei)] ?? 'application/octet-stream', body: readFileSync(datei) });
});
await seite.goto('http://buehne.probe/index.html?karte=1&breite=360&hoehe=720');
await seite.waitForFunction(() => window.karte || window.karteFehler, null, { timeout: 600000, polling: 500 });
const { karte, fehler } = await seite.evaluate(() => ({ karte: window.karte, fehler: window.karteFehler }));
await browser.close();
if (fehler) { console.error(fehler); process.exit(1); }
for (const seiteName of ['vorne', 'hinten']) {
  const a = karte.ansichten[seiteName];
  const datei = `karte-${seiteName}.webp`;
  writeFileSync(join(ziel, datei), Buffer.from(a.bild.split(',')[1], 'base64'));
  a.bild = datei;
  const punkte = Object.values(a.muskeln).flat().reduce((n, r) => n + r.length / 2, 0);
  console.log(`${seiteName}: ${Object.keys(a.muskeln).length} Muskeln, ${punkte} Punkte`);
}
writeFileSync(join(ziel, 'karte.json.tmp'), JSON.stringify(karte));
renameSync(join(ziel, 'karte.json.tmp'), join(ziel, 'karte.json'));
