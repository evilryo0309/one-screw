// Pictures of the live look at chosen moments. node looks/white-paper/trial/shoot.ts <folder> [phone|desktop|sideways] [name ...] [way=turning]
import { mkdirSync } from 'node:fs';
import { join } from 'node:path';
import { WINDOWS, type WindowName } from '../../../tools/browser.ts';
import { openTrial } from './open.ts';
import type { Asked } from './trial.ts';

export const MOMENTS: Readonly<Record<string, Asked>> = {
  '2': { accident: 0, seconds: 2, more: { lit: 'signal' } },
  '7.3': { accident: 2, seconds: 20 },
  '12.7': { accident: 0, seconds: 20 },
  '13.4': { accident: 1, seconds: 20 },
  '19': { accident: 0, seconds: 19, saved: true },
};

const args = process.argv.slice(2);
const [out = '.', screen = 'phone', ...names] = args.filter((arg) => !arg.includes('='));
const way = args.find((arg) => arg.startsWith('way='))?.slice(4);
mkdirSync(out, { recursive: true });
const trial = await openTrial();
const page = await trial.page(
  { ...WINDOWS[screen as WindowName], ...(screen !== 'desktop' && { deviceScaleFactor: 2 }) },
  way ? `?shadow=${way}` : '',
);
for (const name of names.length ? names : Object.keys(MOMENTS)) {
  const asked = MOMENTS[name];
  if (!asked) throw new Error(`no moment is called ${name}`);
  await page.evaluate((what) => window.trial.show(what), asked);
  await page.waitForTimeout(100);
  await page.screenshot({ path: join(out, `${screen}-${name}${way ? `-${way}` : ''}.png`) });
}
await trial.close();
