// Fotografiert die gebaute Probebühne.
// Aufruf: node foto.mjs <ausgabe.png>[@query] [<ausgabe2.png>@query2 ...]
import { createRequire } from 'node:module';
import { readdirSync } from 'node:fs';
import { homedir } from 'node:os';
const require = createRequire(import.meta.url);
const npx = `${homedir()}/.npm/_npx`;
const pw = readdirSync(npx).map((d) => `${npx}/${d}/node_modules/playwright-core`)
  .find((p) => { try { require.resolve(p); return true; } catch { return false; } });
const { chromium } = require(pw);
const port = process.env.PORT ?? '8797';
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const seite = await browser.newPage({ viewport: { width: 520, height: 720 } });
seite.on('pageerror', (e) => console.error('Seitenfehler:', e.message));
for (const arg of process.argv.slice(2)) {
  const [aus, query = ''] = arg.split('@');
  await seite.goto(`http://127.0.0.1:${port}/index.html${query ? '?' + query : ''}`);
  await seite.waitForSelector('[data-bereit="1"]', { timeout: 60000 });
  await seite.waitForTimeout(Number(process.env.WARTE ?? 600));
  await seite.screenshot({ path: aus, timeout: 180000 });
}
await browser.close();
