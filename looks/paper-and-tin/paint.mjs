// Paints every sheet with a hidden browser: node paint.mjs [name,name]
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';

const here = new URL('.', import.meta.url);
const { chromium } = createRequire(process.env.PLAYWRIGHT_FROM ?? import.meta.url)('playwright');
const only = process.argv[2]?.split(',');
const layout = JSON.parse(readFileSync(new URL('../../town/layout.json', here), 'utf8'));
mkdirSync(new URL('work/sheets/', here), { recursive: true });

const browser = await chromium.launch({ headless: true });
const page = await browser.newPage();
page.on('pageerror', (error) => console.error(String(error)));
await page.route('http://paint.local/**', (route) => {
  const name = new URL(route.request().url()).pathname.slice(1);
  if (!name) return route.fulfill({ contentType: 'text/html', body: '<!doctype html><title>paint</title>' });
  return route.fulfill({
    contentType: 'text/javascript',
    body: readFileSync(new URL(`paint/${name}`, here), 'utf8'),
  });
});
await page.goto('http://paint.local/');
const names = await page.evaluate(async () => Object.keys((await import('/sheets.js')).sheets));
for (const name of names.filter((n) => !only || only.includes(n))) {
  const [colour, bare] = await page.evaluate(
    async ([id, town]) => {
      const sheet = (await import('/sheets.js')).sheets[id](id, town);
      return [sheet.c.canvas.toDataURL('image/png'), sheet.m.canvas.toDataURL('image/jpeg', 0.85)];
    },
    [name, layout],
  );
  const save = (file, url) =>
    writeFileSync(new URL(`work/sheets/${file}`, here), Buffer.from(url.split(',')[1], 'base64'));
  save(`${name}.png`, colour);
  save(`${name}.bare.jpg`, bare);
}
await browser.close();
console.log('painted', only ?? names.length);
