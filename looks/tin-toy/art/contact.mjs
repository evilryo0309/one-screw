// One picture of every printed sheet, to check the print. node art/contact.mjs
import { readdirSync, readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const here = (p) => fileURLToPath(new URL(p, import.meta.url));
const { chromium } = createRequire('a-path-that-stood-here/package.json')(
  'playwright',
);
const names = readdirSync(here('../out/sheets')).filter((f) => !f.includes('relief') && f !== 'tray.png');
const src = (f) => `data:image/png;base64,${readFileSync(here(`../out/sheets/${f}`)).toString('base64')}`;
const browser = await chromium.launch({ headless: true });
const page = await browser.newPage({ viewport: { width: 1800, height: 1000 } });
await page.setContent(
  `<body style="margin:8px;background:#888">${names.map((f) => `<img src="${src(f)}" style="max-height:200px;max-width:880px;margin:3px">`).join('')}`,
);
await page.screenshot({ path: here('../out/contact.png'), fullPage: true });
await page.setViewportSize({ width: 1800, height: 1060 });
await page.setContent(`<body style="margin:0"><img src="${src('tray.png')}" style="width:1800px">`);
await page.screenshot({ path: here('../out/contact-tray.png') });
await browser.close();
