// Plays the built game with this look, and says what it weighs and how evenly it runs. npx vite build first.
// node looks/white-paper/trial/page.ts <folder for the pictures> [windows=phone,sideways,desktop] [chip=low] [weigh=only]
// index.html fetches the tin toy's town for every look. This takes that line out, unless tin=too.
import assert from 'node:assert/strict';
import { mkdirSync } from 'node:fs';
import { join } from 'node:path';
import { chromium, type Page } from 'playwright-core';
import { filmOf } from '../../../src/play/film.ts';
import { frameFor } from '../../../src/white-paper/framing.ts';
import { hidden, openPage, serve, WINDOWS, type WindowName } from '../../../tools/browser.ts';
import { BrowserPlayer } from '../../../tools/browser-player.ts';
import { TRIES } from '../../../tools/tries.ts';
import { accidents } from '../../../town/accidents.ts';
import { layout } from '../../../town/layout.ts';

const args = process.argv.slice(2);
const options = Object.fromEntries(args.filter((arg) => arg.includes('=')).map((arg) => arg.split('=')));
const out = args.find((arg) => !arg.includes('=')) ?? '.';
mkdirSync(out, { recursive: true });
const TICKS = layout.clock.ticksPerSecond;
/** 10 Mbit/s, in bytes. */
const SPEED = (10 * 1000 * 1000) / 8;

const site = await serve();
const browser =
  options.chip === 'low'
    ? await chromium.launch({ channel: 'chromium', headless: true, args: ['--force_low_power_gpu'] })
    : await hidden();

const open = (name: WindowName, slower: number) =>
  openPage(browser, site.address, WINDOWS[name], async (page) => {
    if (options.tin !== 'too')
      await page.route(site.address, async (route) => {
        const answer = await route.fetch();
        const body = (await answer.text()).replace(/<link rel="preload"[^>]*\.glb"[^>]*>/, '');
        await route.fulfill({ response: answer, body });
      });
    await page.addInitScript(() => history.replaceState(null, '', '?look=white-paper'));
    const session = await page.context().newCDPSession(page);
    await session.send('Network.enable');
    await session.send('Network.emulateNetworkConditions', {
      offline: false,
      latency: 40,
      downloadThroughput: SPEED,
      uploadThroughput: SPEED,
    });
    if (slower > 1) await session.send('Emulation.setCPUThrottlingRate', { rate: slower });
  });

/** The time between two pictures from now on, until it is asked for. */
const watch = (page: Page) =>
  page.evaluate(() => {
    const seen: number[] = [];
    let last = performance.now();
    const step = (now: number) => {
      seen.push(now - last);
      last = now;
      requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
    Object.assign(window, { seen });
  });
const watched = async (page: Page): Promise<number[]> =>
  (await page.evaluate(() => (window as unknown as { seen: number[] }).seen.splice(0)))
    .slice(2)
    .sort((a, b) => a - b);
const at = (times: readonly number[], share: number): string =>
  (times[Math.floor((times.length - 1) * share)] ?? 0).toFixed(1);
const evenness = (times: readonly number[]): string =>
  `half under ${at(times, 0.5)} ms, 95% under ${at(times, 0.95)} ms, slowest ${at(times, 1)} ms`;

/** Drags the fan from the second it shows to another one, and says how evenly it went until the finger lifts. */
async function turnTo(player: BrowserPlayer, seconds: number): Promise<number[]> {
  const [width, height] = await player.page.evaluate(() => [window.innerWidth, window.innerHeight] as const);
  const frame = frameFor(layout, width, height);
  const from = (await player.seen()).seconds;
  await player.finger('down', ...frame.onFan(from, 0.7));
  await player.frames();
  for (let i = 1; i <= 20; i++) {
    await player.finger('move', ...frame.onFan(from + ((seconds - from) * i) / 20, 0.7));
    await player.frames(1);
  }
  const times = await watched(player.page);
  await player.finger('up', ...frame.onFan(seconds, 0.7));
  await player.frames();
  return times;
}

const names = (options.windows ?? 'phone,sideways,desktop').split(',') as WindowName[];
for (const name of names)
  for (const slower of [1, 4]) {
    const { page, problems, bytes, ready } = await open(name, slower);
    const player = new BrowserPlayer(page, name === 'desktop' ? 'mouse' : 'touch');
    await player.untilLine('turn');
    await player.until('resting');
    console.log(
      `${name}, processor ${slower} times slower: ${(bytes() / 1024 / 1024).toFixed(2)} MB, ` +
        `ready after ${(ready / 1000).toFixed(1)} s at 10 Mbit/s`,
    );
    if (options.weigh === 'only') {
      console.log(problems.length ? problems.join('\n') : '  no problems');
      await page.context().close();
      continue;
    }
    await watch(page);
    for (const [accident, tries] of TRIES.entries()) {
      const found = accidents[accident];
      assert.ok(found);
      if (accident) await player.until('opening');
      await player.until('resting');
      for (const [i, { part, seconds }] of tries.entries()) {
        if (i) await player.takeOut();
        await watched(page);
        const turning = await turnTo(player, seconds);
        const [lift = 0] = (await watched(page)).reverse();
        const stands = (await player.seen()).seconds;
        assert.ok(Math.abs(stands - seconds) < 0.1, `the hand stands on ${stands}, not on ${seconds}`);
        const want = filmOf(found, { part, tick: Math.round(stands * TICKS) }, filmOf(found));
        await player.place(part);
        await player.until('running');
        await player.until('resting');
        await player.frames(60);
        const running = await watched(page);
        assert.equal((await player.seen()).line, want.ending.line);
        console.log(
          `  ${accident + 1} ${part} at ${stands}: ${want.ending.line}; turning ${evenness(turning)}, lifting ${lift.toFixed(1)} ms; running ${evenness(running)}`,
        );
        if (slower === 1)
          await page.screenshot({
            path: join(out, `${name}-${accident + 1}-${i + 1}.jpg`),
            type: 'jpeg',
            quality: 88,
          });
      }
      if (accident < 2) await player.press('#next');
    }
    console.log(problems.length ? `  problems:\n${[...new Set(problems)].join('\n')}` : '  no problems');
    await page.context().close();
  }
await browser.close();
site.close();
