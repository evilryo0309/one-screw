// Opens the built page in a hidden browser, saves its pictures, and prints its size, its frame times and its errors.
// node tools/shoot.ts [folder] [--at <seconds>] [--only phone|desktop] [--quick]
import { createReadStream, existsSync, mkdirSync, statSync } from 'node:fs';
import { createServer } from 'node:http';
import type { AddressInfo } from 'node:net';
import { extname, join, normalize } from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';
import { createGzip } from 'node:zlib';
import { chromium, type Page } from 'playwright-core';

const { positionals, values } = parseArgs({
  allowPositionals: true,
  options: { at: { type: 'string' }, only: { type: 'string' }, quick: { type: 'boolean' } },
});
const root = fileURLToPath(new URL('../dist/', import.meta.url));
const out = positionals[0] ?? fileURLToPath(new URL('../docs/look/', import.meta.url));
mkdirSync(out, { recursive: true });

const TYPES: Record<string, string> = {
  '.html': 'text/html',
  '.js': 'text/javascript',
  '.css': 'text/css',
  '.webp': 'image/webp',
  '.glb': 'model/gltf-binary',
};
const server = createServer((request, response) => {
  const path = normalize(
    join(root, new URL(request.url ?? '/', 'http://local').pathname.replace(/\/$/, '/index.html')),
  );
  if (!path.startsWith(normalize(root)) || !existsSync(path) || !statSync(path).isFile()) {
    response.writeHead(404).end();
    return;
  }
  const kind = extname(path);
  const text = kind === '.html' || kind === '.js' || kind === '.css';
  response.writeHead(200, {
    'content-type': TYPES[kind] ?? 'application/octet-stream',
    ...(text && { 'content-encoding': 'gzip' }),
  });
  const file = createReadStream(path);
  if (text) file.pipe(createGzip()).pipe(response);
  else file.pipe(response);
});
await new Promise<void>((resolve) => server.listen(0, '127.0.0.1', resolve));
const address = `http://127.0.0.1:${(server.address() as AddressInfo).port}/`;

const rests = (page: Page) =>
  page.waitForFunction(() => document.querySelector('canvas')?.dataset.rests === 'true', null, {
    timeout: 60_000,
  });

/** Runs the town from its first second to the crash, and returns the time between each two frames in milliseconds. */
async function frameTimes(page: Page): Promise<number[]> {
  await page.focus('canvas');
  await page.keyboard.press('Home');
  await rests(page);
  const run = page.evaluate(
    () =>
      new Promise<number[]>((resolve) => {
        const canvas = document.querySelector('canvas') as HTMLCanvasElement;
        const seen: number[] = [];
        let last = 0;
        const step = (now: number) => {
          if (Number(canvas.ariaValueNow) > 0) {
            if (last) seen.push(now - last);
            last = now;
          }
          if (canvas.ariaValueNow === canvas.ariaValueMax) resolve(seen);
          else requestAnimationFrame(step);
        };
        requestAnimationFrame(step);
      }),
  );
  await page.keyboard.press('Space');
  return run;
}

const browser = await chromium.launch({ channel: 'chromium', headless: true });
const VIEWS = {
  phone: { viewport: { width: 390, height: 844 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true },
  desktop: { viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1 },
};
const problems: string[] = [];
for (const [name, options] of Object.entries(VIEWS)) {
  if (values.only && values.only !== name) continue;
  const context = await browser.newContext(options);
  const page = await context.newPage();
  page.on('console', (message) => {
    if (message.type() === 'error' || message.type() === 'warning')
      problems.push(`${name} ${message.type()}: ${message.text()}`);
  });
  page.on('pageerror', (error) => problems.push(`${name} threw: ${error.message}`));
  page.on('response', (response) => {
    if (response.status() >= 400) problems.push(`${name} ${response.status()}: ${response.url()}`);
  });
  const session = await context.newCDPSession(page);
  await session.send('Network.enable');
  let bytes = 0;
  session.on('Network.loadingFinished', ({ encodedDataLength }) => {
    bytes += encodedDataLength;
  });
  const began = performance.now();
  await page.goto(address);
  await page
    .waitForSelector('canvas.ready', { timeout: 60_000 })
    .catch(() => problems.push(`${name}: never ready`));
  const ready = performance.now() - began;
  if (values.at) {
    const opens = Number(await page.getAttribute('canvas', 'aria-valuenow'));
    const steps = Math.round((Number(values.at) - opens) * 10);
    await page.focus('canvas');
    for (let i = 0; i < Math.abs(steps); i++)
      await page.keyboard.press(steps < 0 ? 'ArrowLeft' : 'ArrowRight');
    await page.waitForTimeout(50);
  }
  await rests(page).catch(() => problems.push(`${name}: never came to rest`));
  await page.waitForTimeout(500);
  await page.screenshot({ path: join(out, `${name}.png`) });
  console.log(`${name}: ${(bytes / 1024 / 1024).toFixed(2)} MB downloaded, ready in ${ready.toFixed(0)} ms`);
  if (!values.quick) {
    const times = (await frameTimes(page)).sort((a, b) => a - b);
    const at = (share: number) => (times[Math.floor((times.length - 1) * share)] ?? 0).toFixed(1);
    const slow = times.filter((ms) => ms > 20).length;
    console.log(
      `${name}: ${times.length} frames while it ran, median ${at(0.5)} ms, 95% under ${at(0.95)} ms, slowest ${at(1)} ms, ${slow} over 20 ms`,
    );
  }
  await context.close();
}
await browser.close();
server.close();
console.log(problems.length ? `console: ${problems.join('\n')}` : 'console: no errors, no warnings');
