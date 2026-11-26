// Rendert die Bildstreifen aus auftrag.json mit der gebauten Probebühne.
// Bestehende Dateien bleiben stehen (nur Neues wird gerendert); --alle
// rendert alles neu. Software-WebGL (SwiftShader): langsam, aber ohne GPU.
// Aufruf: node rendern.mjs <buehne-dist> <auftrag.json> <zielordner> [--alle] [--nur=<datei>]
import { createRequire } from 'node:module';
import { readdirSync, readFileSync, writeFileSync, existsSync, statSync, mkdirSync, renameSync } from 'node:fs';
import { homedir } from 'node:os';
import { join, extname } from 'node:path';
const require = createRequire(import.meta.url);
const npx = `${homedir()}/.npm/_npx`;
const pw = readdirSync(npx).map((d) => `${npx}/${d}/node_modules/playwright-core`)
  .find((p) => { try { require.resolve(p); return true; } catch { return false; } });
const { chromium } = require(pw);

const [dist, auftragPfad, ziel, ...schalter] = process.argv.slice(2);
const alle = schalter.includes('--alle');
const nur = schalter.find((s) => s.startsWith('--nur='))?.slice(6);
const { groesse, rahmen, auftraege } = JSON.parse(readFileSync(auftragPfad, 'utf8'));
mkdirSync(ziel, { recursive: true });
const TYPEN = { '.js': 'text/javascript', '.css': 'text/css', '.html': 'text/html', '.woff2': 'font/woff2' };

const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const seite = await browser.newPage({ viewport: { width: groesse, height: groesse }, deviceScaleFactor: 1 });
seite.on('pageerror', (e) => console.error('Seitenfehler:', e.message));
await seite.route('http://buehne.probe/**', (route) => {
  const url = new URL(route.request().url());
  let datei = join(dist, url.pathname);
  if (!existsSync(datei) || statSync(datei).isDirectory()) datei = join(dist, 'index.html');
  return route.fulfill({ status: 200, contentType: TYPEN[extname(datei)] ?? 'application/octet-stream', body: readFileSync(datei) });
});

let gemacht = 0;
const offen = auftraege.filter((a) => (nur ? a.datei === nur : alle || !existsSync(join(ziel, a.datei))));
console.log(`${offen.length} von ${auftraege.length} Streifen zu rendern`);
await seite.goto(`http://buehne.probe/index.html?streifen=${rahmen}&groesse=${groesse}`);
await seite.waitForFunction(() => typeof window.streifenRendern === 'function', null, { timeout: 120000 });
for (const a of offen) {
  const start = Date.now();
  let streifen;
  try {
    streifen = await seite.evaluate((job) => window.streifenRendern(job),
      { muster: a.muster, werte: a.werte, dreh: a.dreh, neigung: a.neigung });
  } catch (e) {
    console.error(`${a.datei}: ${e.message}`);
    continue;
  }
  if (!streifen?.startsWith('data:image/webp;base64,')) {
    console.error(`${a.datei}: kein WebP`);
    continue;
  }
  // Erst neben das Ziel, dann umbenennen: ein Abbruch hinterlässt keine halbe Datei.
  const tmp = join(ziel, a.datei + '.tmp');
  writeFileSync(tmp, Buffer.from(streifen.split(',')[1], 'base64'));
  renameSync(tmp, join(ziel, a.datei));
  gemacht++;
  console.log(`${gemacht}/${offen.length} ${a.datei} ${Math.round((Date.now() - start) / 1000)} s`);
}
await browser.close();
