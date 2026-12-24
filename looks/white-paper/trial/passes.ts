// Where the graphics chip spends its time: one timer for each target that is drawn to.
// node looks/white-paper/trial/passes.ts [way=page] [window=phone] [chip=low]
import { WINDOWS, type WindowName } from '../../../tools/browser.ts';
import { openTrial } from './open.ts';

const options = Object.fromEntries(process.argv.slice(2).map((arg) => arg.split('=')));
const trial = await openTrial(options.chip === 'low' ? ['--force_low_power_gpu'] : []);
const page = await trial.page(
  WINDOWS[(options.window ?? 'phone') as WindowName],
  `?shadow=${options.way ?? 'page'}`,
);
const passes = await page.evaluate(async () => {
  const gl = document.querySelector('canvas')?.getContext('webgl2');
  const timer = gl?.getExtension('EXT_disjoint_timer_query_webgl2');
  if (!gl || !timer) throw new Error('no timer');
  const pictures: WebGLQuery[][] = [];
  const bind = gl.bindFramebuffer.bind(gl);
  let open = false;
  const stop = () => {
    if (open) gl.endQuery(timer.TIME_ELAPSED_EXT);
    open = false;
  };
  gl.bindFramebuffer = (target, buffer) => {
    stop();
    bind(target, buffer);
    const query = gl.createQuery();
    gl.beginQuery(timer.TIME_ELAPSED_EXT, query);
    open = true;
    pictures.at(-1)?.push(query);
  };
  for (let i = 0; i < 90; i++) {
    pictures.push([]);
    window.trial.show({ accident: 0, seconds: 1 + i / 5, saved: true });
    stop();
    await new Promise((done) => requestAnimationFrame(done));
  }
  await new Promise((done) => setTimeout(done, 1000));
  return pictures
    .slice(20)
    .map((queries) => queries.map((query) => gl.getQueryParameter(query, gl.QUERY_RESULT) / 1e6));
});
const count = Math.max(...passes.map((all) => all.length));
for (let i = 0; i < count; i++) {
  const all = passes.map((one) => one[i] ?? 0).sort((a, b) => a - b);
  console.log(`pass ${i}: ${all[Math.floor(all.length / 2)]?.toFixed(2)} ms, best ${all[0]?.toFixed(2)} ms`);
}
await trial.close();
