// How heavy the look is on the built page: bytes, time to play at 10 Mbit/s, and the work in every frame of a run.
// npx vite build && node looks/night-lanterns/speed.ts
import type { Page } from 'playwright-core';
import { hidden, openPage, serve, WINDOWS } from '../../tools/browser.ts';
import { BrowserPlayer } from '../../tools/browser-player.ts';

interface Watched {
  steps: { gap: number; work: number }[];
  drawn: number[];
  gpu: string;
}

/** Times every frame's script, and the graphics card's own time for it where Chrome can tell. */
function watch(): void {
  const page = window as unknown as Watched;
  Object.assign(page, { steps: [], drawn: [], gpu: '' });
  let gl: WebGL2RenderingContext | undefined;
  let timer: { TIME_ELAPSED_EXT: number; GPU_DISJOINT_EXT: number } | undefined;
  const open = HTMLCanvasElement.prototype.getContext;
  HTMLCanvasElement.prototype.getContext = function (this: HTMLCanvasElement, ...asked: unknown[]) {
    const context = Reflect.apply(open, this, asked);
    if (context instanceof WebGL2RenderingContext) {
      gl = context;
      timer ??= context.getExtension('EXT_disjoint_timer_query_webgl2') ?? undefined;
      const names = context.getExtension('WEBGL_debug_renderer_info');
      if (names) page.gpu = context.getParameter(names.UNMASKED_RENDERER_WEBGL);
    }
    return context;
  } as typeof open;
  const waiting: WebGLQuery[] = [];
  const ask = window.requestAnimationFrame.bind(window);
  let last = 0;
  window.requestAnimationFrame = (callback) =>
    ask((now) => {
      if (document.documentElement.dataset.state !== 'running') {
        last = 0;
        callback(now);
        return;
      }
      const query = timer && waiting.length < 8 ? gl?.createQuery() : undefined;
      if (gl && timer && query) gl.beginQuery(timer.TIME_ELAPSED_EXT, query);
      const began = performance.now();
      callback(now);
      const work = performance.now() - began;
      if (gl && timer && query) {
        gl.endQuery(timer.TIME_ELAPSED_EXT);
        waiting.push(query);
        const [first] = waiting;
        if (first && gl.getQueryParameter(first, gl.QUERY_RESULT_AVAILABLE)) {
          waiting.shift();
          const took = gl.getQueryParameter(first, gl.QUERY_RESULT) / 1e6;
          if (took && !gl.getParameter(timer.GPU_DISJOINT_EXT)) page.drawn.push(took);
        }
      }
      if (now !== last) page.steps.push({ gap: last ? now - last : 0, work: 0 });
      // the browser player waits in the same frames, and that is not a frame of its own
      const step = page.steps.at(-1);
      if (step) step.work += work;
      last = now;
    });
}

const slowed = (rate: number) => async (page: Page) => {
  await page.addInitScript(watch);
  const session = await page.context().newCDPSession(page);
  const speed = 10_000_000 / 8;
  await session.send('Network.enable');
  await session.send('Network.emulateNetworkConditions', {
    offline: false,
    latency: 40,
    downloadThroughput: speed,
    uploadThroughput: speed,
  });
  await session.send('Emulation.setCPUThrottlingRate', { rate });
};
/** Chrome slows the processor by pauses. A few frames take a whole pause, so the mean tells more than the slowest. */
const share = (values: readonly number[]): string => {
  const sorted = [...values].sort((a, b) => a - b);
  const at = (part: number): string =>
    (sorted[Math.floor((sorted.length - 1) * part)] ?? Number.NaN).toFixed(1);
  const mean = sorted.reduce((sum, value) => sum + value, 0) / sorted.length;
  return `mean ${mean.toFixed(1)}, half under ${at(0.5)}, 95% under ${at(0.95)}, slowest ${at(1)} ms (${sorted.length})`;
};

const TRIES = 4;
const site = await serve();
const browser = await hidden();

async function run(rate: number) {
  const { page, bytes, ready } = await openPage(
    browser,
    site.address,
    WINDOWS.phone,
    slowed(rate),
    '?look=night-lanterns',
  );
  const player = new BrowserPlayer(page, 'touch');
  await player.untilLine('turn', 60);
  await player.until('resting', 60);
  await player.turnTo(6.5);
  await player.place('bridge');
  await player.until('running');
  await player.until('resting', 60);
  const { steps, drawn, gpu } = await page.evaluate(() => {
    const { steps, drawn, gpu } = window as unknown as Watched;
    return { steps, drawn, gpu };
  });
  await page.context().close();
  return {
    ready,
    bytes: bytes(),
    gaps: steps.map(({ gap }) => gap).filter(Boolean),
    work: steps.map(({ work }) => work),
    drawn,
    gpu,
  };
}

try {
  for (const rate of [1, 4]) {
    // other work on this PC only ever makes a page slower, so the best run is the page's own
    const runs = [];
    for (let i = 0; i < TRIES; i++) runs.push(await run(rate));
    const best = runs.reduce((a, b) => (a.gaps.length > b.gaps.length ? a : b));
    const ready = Math.min(...runs.map((each) => each.ready));
    console.log(
      [
        `processor ${rate} times slower, best of ${TRIES}, ${best.gpu}`,
        `  ${(best.bytes / 1024).toFixed(0)} KB, to play after ${(ready / 1000).toFixed(1)} s at 10 Mbit/s`,
        `  from frame to frame: ${share(best.gaps)}`,
        `  script in a frame:   ${share(best.work)}`,
        `  graphics card:       ${share(best.drawn)}`,
      ].join('\n'),
    );
  }
} finally {
  await browser.close();
  site.close();
}
