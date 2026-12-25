// The built page in a hidden browser, as a phone or a desktop sees it.
import { createReadStream, existsSync, statSync } from 'node:fs';
import { createServer } from 'node:http';
import type { AddressInfo } from 'node:net';
import { extname, join, normalize } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createGzip } from 'node:zlib';
import { type Browser, type BrowserContextOptions, chromium, type Page } from 'playwright-core';

const root = normalize(fileURLToPath(new URL('../dist/', import.meta.url)));
const TYPES: Record<string, string> = {
  '.html': 'text/html',
  '.js': 'text/javascript',
  '.css': 'text/css',
  '.webp': 'image/webp',
  '.glb': 'model/gltf-binary',
};

export async function serve(): Promise<{ readonly address: string; close(): void }> {
  const server = createServer((request, response) => {
    const asked = new URL(request.url ?? '/', 'http://local').pathname.replace(/\/$/, '/index.html');
    const path = normalize(join(root, asked));
    if (!path.startsWith(root) || !existsSync(path) || !statSync(path).isFile()) {
      response.writeHead(404).end();
      return;
    }
    const kind = extname(path);
    const text = ['.html', '.js', '.css'].includes(kind);
    response.writeHead(200, {
      'content-type': TYPES[kind] ?? 'application/octet-stream',
      ...(text ? { 'content-encoding': 'gzip' } : { 'content-length': statSync(path).size }),
    });
    const file = createReadStream(path);
    if (text) file.pipe(createGzip()).pipe(response);
    else file.pipe(response);
  });
  await new Promise<void>((resolve) => server.listen(0, '127.0.0.1', resolve));
  const { port } = server.address() as AddressInfo;
  return { address: `http://127.0.0.1:${port}/`, close: () => server.close() };
}

const touch = (width: number, height: number, deviceScaleFactor: number): BrowserContextOptions => ({
  viewport: { width, height },
  deviceScaleFactor,
  isMobile: true,
  hasTouch: true,
});
export const WINDOWS = {
  phone: touch(390, 844, 3),
  short: touch(390, 664, 3),
  sideways: touch(844, 390, 3),
  desktop: { viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1 },
} as const satisfies Record<string, BrowserContextOptions>;
export type WindowName = keyof typeof WINDOWS;

export const hidden = (): Promise<Browser> => chromium.launch({ channel: 'chromium', headless: true });

export interface Opened {
  readonly page: Page;
  /** Errors, warnings, failed files, requests to other addresses, and shader programs that came too late. */
  readonly problems: string[];
  /** Bytes that came over the line so far. */
  bytes(): number;
  /** Milliseconds until the game could be played. */
  readonly ready: number;
}

/**
 * To build a shader program takes up to a second and stops the page, so all of them have to be there before a look
 * shows its first picture.
 */
function warnOfLatePrograms(): void {
  const { linkProgram } = WebGL2RenderingContext.prototype;
  WebGL2RenderingContext.prototype.linkProgram = function (program) {
    const { state, accident, line } = document.documentElement.dataset;
    const coming = this.canvas instanceof HTMLCanvasElement && this.canvas.classList.contains('coming');
    if (state && !coming)
      console.warn(`a shader program too late: accident ${accident}, ${state}, line ${line}`);
    linkProgram.call(this, program);
  };
}

export async function openPage(
  browser: Browser,
  address: string,
  options: BrowserContextOptions,
  before: (page: Page) => Promise<unknown> = async () => {},
  query = '',
): Promise<Opened> {
  const context = await browser.newContext(options);
  const page = await context.newPage();
  const problems: string[] = [];
  page.on('console', (message) => {
    if (message.type() === 'error' || message.type() === 'warning')
      problems.push(`${message.type()}: ${message.text()}`);
  });
  page.on('pageerror', (error) => problems.push(`threw: ${error.message}`));
  page.on('request', (request) => {
    if (!request.url().startsWith(address) && !/^(data|blob):/.test(request.url()))
      problems.push(`asked for ${request.url()}`);
  });
  page.on('response', (response) => {
    if (response.status() >= 400) problems.push(`${response.status()}: ${response.url()}`);
  });
  await page.addInitScript(warnOfLatePrograms);
  const session = await context.newCDPSession(page);
  await session.send('Network.enable');
  let bytes = 0;
  session.on('Network.loadingFinished', ({ encodedDataLength }) => {
    bytes += encodedDataLength;
  });
  await before(page);
  const began = performance.now();
  await page.goto(address + query);
  await page.waitForSelector(':root[data-state]', { state: 'attached', timeout: 60_000 });
  return { page, problems, bytes: () => bytes, ready: performance.now() - began };
}
