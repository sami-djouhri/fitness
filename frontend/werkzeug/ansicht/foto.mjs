// Ansichtsprobe des ganzen Webs mit erfundenen Daten, ohne Dienst.
// Seiten und API kommen aus Playwright-Routen: die gebaute App aus <dist>,
// die API aus der Attrappe (attrappe.py). Unbekannte API-Pfade antworten [].
// Aufruf: node foto.mjs <dist> <attrappe.json> <ausgabe.png>@<pfad> ...
import { createRequire } from 'node:module';
import { readdirSync, readFileSync, existsSync, statSync } from 'node:fs';
import { homedir } from 'node:os';
import { join, extname } from 'node:path';
const require = createRequire(import.meta.url);
const npx = `${homedir()}/.npm/_npx`;
const pw = readdirSync(npx).map((d) => `${npx}/${d}/node_modules/playwright-core`)
  .find((p) => { try { require.resolve(p); return true; } catch { return false; } });
const { chromium } = require(pw);

const [dist, attrappePfad, ...aufnahmen] = process.argv.slice(2);
const attrappe = JSON.parse(readFileSync(attrappePfad, 'utf8'));
const TYPEN = { '.js': 'text/javascript', '.css': 'text/css', '.html': 'text/html',
  '.woff2': 'font/woff2', '.svg': 'image/svg+xml', '.png': 'image/png', '.webp': 'image/webp',
  '.json': 'application/json', '.webmanifest': 'application/manifest+json' };

const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const seite = await browser.newPage({ viewport: { width: 412, height: 915 }, deviceScaleFactor: 1 });
seite.on('pageerror', (e) => console.error('Seitenfehler:', e.message));
await seite.route('http://fitness.probe/**', (route) => {
  const url = new URL(route.request().url());
  if (url.pathname.startsWith('/api/')) {
    // Ein bewusstes null aus der Attrappe bleibt null, nur Unbekanntes wird [].
    const body = url.pathname in attrappe ? attrappe[url.pathname] : [];
    return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(body) });
  }
  let datei = join(dist, url.pathname);
  if (!existsSync(datei) || statSync(datei).isDirectory()) datei = join(dist, 'index.html');
  return route.fulfill({ status: 200, contentType: TYPEN[extname(datei)] ?? 'application/octet-stream',
    body: readFileSync(datei) });
});
// Fremde Adressen (Kopfleiste der Suite) gar nicht erst anfragen.
await seite.route(/^(?!http:\/\/fitness\.probe\/).*/, (route) => route.abort());
for (const arg of aufnahmen) {
  const [aus, pfad = '/'] = arg.split('@');
  await seite.goto(`http://fitness.probe${pfad}`);
  await seite.waitForTimeout(Number(process.env.WARTE ?? 2500));
  await seite.screenshot({ path: aus, fullPage: process.env.GANZ === '1', timeout: 180000 });
}
await browser.close();
