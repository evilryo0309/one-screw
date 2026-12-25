// Cuts a piece out of a picture and enlarges it. node art/crop.mjs <in> <out> <x> <y> <w> <h> [zoom] (pixels of the picture)
import { readFileSync } from 'node:fs';
import { chromium } from 'playwright-core';

const [from, to, x, y, w, h, zoom = 1] = process.argv.slice(2).map((v, i) => (i < 2 ? v : Number(v)));
const browser = await chromium.launch({ channel: 'chromium', headless: true });
const page = await browser.newPage({
  viewport: { width: Math.round(w * zoom), height: Math.round(h * zoom) },
});
const type = from.endsWith('jpg') ? 'jpeg' : 'png';
await page.setContent(
  `<body style="margin:0;overflow:hidden"><img src="data:image/${type};base64,${readFileSync(from).toString('base64')}" style="position:absolute;left:${-x * zoom}px;top:${-y * zoom}px;transform-origin:0 0;transform:scale(${zoom})">`,
);
await page.screenshot({ path: to, ...(to.endsWith('jpg') ? { type: 'jpeg', quality: 90 } : {}) });
await browser.close();
