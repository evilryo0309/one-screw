// Weighs the painted sheets as WebP at the size a page would load: node weigh.mjs
import { readdirSync, readFileSync } from 'node:fs';
import { createRequire } from 'node:module';

const here = new URL('.', import.meta.url);
const { chromium } = createRequire(process.env.PLAYWRIGHT_FROM ?? import.meta.url)('playwright');
const browser = await chromium.launch({ headless: true });
const page = await browser.newPage();
for (const [scale, quality] of [
  [1, 0.8],
  [0.6, 0.75],
]) {
  let bytes = 0;
  let pixels = 0;
  for (const name of readdirSync(new URL('work/sheets/', here)).filter((n) => n.endsWith('.png'))) {
    const url = `data:image/png;base64,${readFileSync(new URL(`work/sheets/${name}`, here), 'base64')}`;
    const [size, area] = await page.evaluate(
      async ([src, k, q]) => {
        const image = new Image();
        image.src = src;
        await image.decode();
        const canvas = document.createElement('canvas');
        canvas.width = Math.round(image.width * k);
        canvas.height = Math.round(image.height * k);
        canvas.getContext('2d').drawImage(image, 0, 0, canvas.width, canvas.height);
        const blob = await new Promise((done) => canvas.toBlob(done, 'image/webp', q));
        return [blob.size, canvas.width * canvas.height];
      },
      [url, scale, quality],
    );
    bytes += size;
    pixels += area;
  }
  console.log(
    `scale ${scale}: ${(bytes / 1e6).toFixed(2)} MB WebP, ${(pixels / 1e6).toFixed(1)} million pixels`,
  );
}
await browser.close();
