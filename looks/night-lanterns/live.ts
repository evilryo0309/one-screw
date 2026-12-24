// Plays the built page and saves a picture of every state that a look has to draw, in every kind of window.
// npx vite build && node looks/night-lanterns/live.ts <folder> [windows] [pictures], for example `out phone,desktop 1-crash,hold`
import { mkdirSync } from 'node:fs';
import { join } from 'node:path';
import type { Page } from 'playwright-core';
import { hidden, openPage, serve, WINDOWS, type WindowName } from '../../tools/browser.ts';
import { BrowserPlayer } from '../../tools/browser-player.ts';
import { TRIES } from '../../tools/tries.ts';

const [out = '.', windows = Object.keys(WINDOWS).join(), wanted] = process.argv.slice(2);
const only = wanted?.split(',');
mkdirSync(out, { recursive: true });
const site = await serve();
const browser = await hidden();

async function pictures(name: WindowName, page: Page): Promise<void> {
  const player = new BrowserPlayer(page, name === 'desktop' ? 'mouse' : 'touch');
  const shoot = async (what: string): Promise<void> => {
    await player.frames(3);
    if (!only || only.includes(what)) await page.screenshot({ path: join(out, `${name}-${what}.png`) });
  };
  const wants = (...some: string[]): boolean => !only || some.some((what) => only.includes(what));
  const open = async (accident: number): Promise<void> => {
    if (accident > 1) await player.press(`#accidents button:nth-child(${accident})`);
    await player.until('resting');
    if (accident === 1) await player.untilLine('turn');
    await player.until('resting');
    await page.waitForTimeout(1600);
  };
  const run = async (accident: number, which: number): Promise<void> => {
    const { part, seconds } = TRIES[accident - 1]?.at(which) ?? { part: 'mill', seconds: 1 };
    await player.turnTo(seconds);
    await player.place(part);
    await player.until('running');
    await player.until('resting', 40);
  };

  await open(1);
  await shoot('1-crash');
  if (wants('early', 'hold', 'carry', 'drive')) {
    await player.turnTo(2);
    await shoot('early');
    const { x, y } = await player.part('crane');
    await player.finger('down', x + 6, y + 6);
    await shoot('hold');
    await player.finger('move', x + 90, y - 200);
    await player.finger('up', x + 90, y - 200);
    const from = await player.screw();
    await player.finger('down', from.x, from.y);
    await player.finger('move', from.x + 30, from.y - 40);
    const tram = await player.part('tram');
    await player.finger('move', tram.x, tram.y + (name === 'desktop' ? 0 : 56));
    await shoot('carry');
    await player.finger('up', tram.x, tram.y + (name === 'desktop' ? 0 : 56));
    await page.waitForTimeout(120);
    await shoot('drive');
    await player.until('resting', 40);
    await player.takeOut();
  }
  if (wants('1-missing')) {
    await run(1, 2);
    await page.waitForTimeout(100);
    await shoot('1-missing');
    await player.takeOut();
  }
  if (wants('1-saved', '1-screw')) {
    await run(1, -1);
    await page.waitForTimeout(1600);
    await shoot('1-saved');
    await player.turnTo(12.7);
    await shoot('1-screw');
  }
  if (wants('2-crash', 'strain')) {
    await open(2);
    await shoot('2-crash');
    await player.turnTo(9);
    await shoot('strain');
  }
  if (wants('3-crash', 'way')) {
    await open(3);
    await shoot('3-crash');
    await player.turnTo(2.6);
    await shoot('way');
  }
}

try {
  for (const name of windows.split(',') as WindowName[]) {
    const options = { ...WINDOWS[name], deviceScaleFactor: 2 };
    const address = `${site.address}?look=night-lanterns`;
    const { page, problems, bytes } = await openPage(browser, address, options);
    await pictures(name, page);
    const real = problems.filter((each) => !each.startsWith(`asked for ${site.address}`));
    console.log(name, real.join('\n') || 'no problems', `${(bytes() / 1024).toFixed(0)} KB`);
    await page.context().close();
  }
} finally {
  await browser.close();
  site.close();
}
