// Builds the trial page and opens it in a hidden browser. Everything here ends with close().
import { fileURLToPath } from 'node:url';
import type { BrowserContextOptions, Page } from 'playwright-core';
import { build, preview } from 'vite';
import { hidden } from '../../../tools/browser.ts';

const at = (path: string): string => fileURLToPath(new URL(path, import.meta.url));
const root = at('.');
const outDir = at('../../../models/out/trial');

export async function openTrial(browserArgs: readonly string[] = []) {
  await build({
    configFile: false,
    root,
    base: './',
    logLevel: 'warn',
    build: { outDir, emptyOutDir: true, target: 'es2024', assetsInlineLimit: 0 },
  });
  const server = await preview({
    configFile: false,
    root,
    logLevel: 'warn',
    build: { outDir },
    preview: { port: 0, host: '127.0.0.1' },
  });
  const address = server.resolvedUrls?.local[0];
  if (!address) throw new Error('the trial page has no address');
  const browser = browserArgs.length
    ? await (await import('playwright-core')).chromium.launch({
        channel: 'chromium',
        headless: true,
        args: [...browserArgs],
      })
    : await hidden();
  return {
    browser,
    async page(options: BrowserContextOptions, query = ''): Promise<Page> {
      const page = await browser.newPage(options);
      page.on('console', (message) => {
        if (message.type() !== 'log') console.log(`${message.type()}: ${message.text().slice(0, 1500)}`);
      });
      page.on('pageerror', (error) => console.log(`threw: ${error.message}`));
      await page.goto(`${address}${query}`);
      await page.waitForFunction(() => 'trial' in window, null, { timeout: 60_000 });
      return page;
    },
    async close(): Promise<void> {
      await browser.close();
      await new Promise((done) => server.httpServer.close(done));
    },
  };
}
