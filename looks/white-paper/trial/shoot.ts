// Pictures of the live look at chosen moments. node looks/white-paper/trial/shoot.ts <folder> [phone|desktop|sideways] [name ...] [way=turning]
import { mkdirSync } from 'node:fs';
import { join } from 'node:path';
import { WINDOWS, type WindowName } from '../../../tools/browser.ts';
import { openTrial } from './open.ts';
import type { Asked } from './trial.ts';

const finger = (x: number, y: number) => ({ screw: { on: 'finger', x, y } as const });
const MOMENTS: Readonly<Record<string, (window: { width: number; height: number }) => Asked>> = {
  start: () => ({ accident: 0, seconds: 0, more: { holes: false } }),
  lit: () => ({ accident: 0, seconds: 2, more: { lit: 'signal' } }),
  finger: ({ width, height }) => ({ accident: 2, seconds: 5, more: finger(width * 0.42, height * 0.4) }),
  strain: () => ({ accident: 1, seconds: 9, more: { holes: false } }),
  crash0: () => ({ accident: 0, seconds: 20, more: { holes: false } }),
  crash1: () => ({ accident: 1, seconds: 20, more: { holes: false } }),
  crash2: () => ({ accident: 2, seconds: 20, more: { holes: false } }),
  boat: () => ({ accident: 0, seconds: 20, screw: { part: 'boat', at: 3.2 }, more: { holes: false } }),
  crate: () => ({ accident: 0, seconds: 20, screw: { part: 'crane', at: 0.8 }, more: { holes: false } }),
  tram: () => ({ accident: 1, seconds: 20, screw: { part: 'flour', at: 7.6 }, more: { holes: false } }),
  half: () => ({ accident: 0, seconds: 12, saved: true, more: { holes: false } }),
  saved: () => ({ accident: 0, seconds: 20, saved: true, more: { holes: false } }),
  undone: () => ({ accident: 1, seconds: 20, screw: { part: 'crane', at: 2 }, more: { holes: false } }),
};

const args = process.argv.slice(2);
const [out = '.', screen = 'phone', ...names] = args.filter((arg) => !arg.includes('='));
const way = args.find((arg) => arg.startsWith('way='))?.slice(4);
const size = WINDOWS[screen as WindowName].viewport ?? { width: 390, height: 844 };
mkdirSync(out, { recursive: true });
const trial = await openTrial();
const page = await trial.page(
  { ...WINDOWS[screen as WindowName], ...(screen !== 'desktop' && { deviceScaleFactor: 2 }) },
  way ? `?shadow=${way}` : '',
);
for (const name of names.length ? names : Object.keys(MOMENTS)) {
  const asked = MOMENTS[name];
  if (!asked) throw new Error(`no moment is called ${name}`);
  await page.evaluate((what) => window.trial.show(what), asked(size));
  await page.waitForTimeout(100);
  await page.screenshot({ path: join(out, `${screen}-${name}${way ? `-${way}` : ''}.png`) });
}
await trial.close();
