// How long one picture takes the processor and the graphics chip, while time runs from 0 s to 20 s and back.
// node looks/white-paper/trial/speed.ts [way=page] [chip=low] [slower=4] [rounds=3]
import type { Page } from 'playwright-core';
import { WINDOWS } from '../../../tools/browser.ts';
import { openTrial } from './open.ts';

const options = Object.fromEntries(process.argv.slice(2).map((arg) => arg.split('=')));
const at = (values: readonly number[], share: number): string =>
  [...values].sort((a, b) => a - b)[Math.floor((values.length - 1) * share)]?.toFixed(2) ?? '-';
const row = (values: readonly number[]): string =>
  `${at(values, 0.5)} / ${at(values, 0.95)} / ${at(values, 1)}`;

/** Runs the time there and back at the speed of the screen. */
const runs = (page: Page) =>
  page.evaluate(async () => {
    const [frames, work]: [number[], number[]] = [[], []];
    const next = () => new Promise<number>((done) => requestAnimationFrame(done));
    let before = await next();
    for (let i = 0; i <= 480; i++) {
      const began = performance.now();
      window.trial.show({ accident: 0, seconds: 20 - Math.abs(20 - i / 12), saved: true });
      work.push(performance.now() - began);
      const now = await next();
      frames.push(now - before);
      before = now;
    }
    return { frames, work };
  });

/** Many pictures without a pause, so that the chip is awake and nothing else sets the pace. */
const burst = (page: Page) =>
  page.evaluate(() => {
    const canvas = document.querySelector('canvas');
    const gl = canvas?.getContext('webgl2');
    if (!gl) throw new Error('no picture');
    const pixel = new Uint8Array(4);
    const settle = () => gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel);
    const all: number[] = [];
    for (let round = 0; round < 12; round++) {
      settle();
      const began = performance.now();
      for (let i = 0; i < 20; i++) window.trial.show({ accident: 0, seconds: 1 + i, saved: true });
      settle();
      all.push((performance.now() - began) / 20);
    }
    const info = gl.getExtension('WEBGL_debug_renderer_info');
    return {
      best: Math.min(...all),
      name: info ? String(gl.getParameter(info.UNMASKED_RENDERER_WEBGL)) : '',
      size: `${gl.drawingBufferWidth}x${gl.drawingBufferHeight}`,
    };
  });

const trial = await openTrial(options.chip === 'low' ? ['--force_low_power_gpu'] : []);
const ways = options.way ? [options.way] : ['page', 'turning'];
const slower = Number(options.slower ?? 4);
for (let round = 0; round < Number(options.rounds ?? 3); round++)
  for (const way of ways)
    for (const window of ['phone', 'desktop'] as const) {
      const page: Page = await trial.page(WINDOWS[window], `?shadow=${way}`);
      const { best, name, size } = await burst(page);
      if (round === 0) console.log(`${window} ${size} on ${name}`);
      const session = await page.context().newCDPSession(page);
      await session.send('Emulation.setCPUThrottlingRate', { rate: slower });
      const { frames, work } = await runs(page);
      console.log(
        `${way} ${window}: whole picture ${best.toFixed(2)} ms at full speed; ${slower} times slower, ` +
          `middle / 95 of 100 / worst: own work ${row(work)}, picture to picture ${row(frames)}`,
      );
      await page.close();
    }
await trial.close();
