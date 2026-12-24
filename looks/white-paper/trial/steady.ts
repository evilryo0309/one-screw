// Which way casts the calmer shadows? The town stands still, the sun goes on in small steps, and each pixel is
// followed. A shadow that passes makes a pixel darker or lighter once. A pixel that goes back again is a flicker.
// node looks/white-paper/trial/steady.ts [way ...]
import sharp from 'sharp';
import { WINDOWS } from '../../../tools/browser.ts';
import { openTrial } from './open.ts';

/** Pictures at 60 a second. In a tenth of a second no shadow comes and goes, so whatever goes back is a flicker. */
const STEPS = 7;
const STEP = 1 / 60;
/** Changes smaller than this, out of 255, nobody sees. */
const SEEN = 6;
/** The town, without the fan, which does move. */
const TOWN = { left: 0, top: 0, width: 780, height: 1180 };

const trial = await openTrial();
for (const way of process.argv.length > 2 ? process.argv.slice(2) : ['page', 'turning']) {
  const page = await trial.page({ ...WINDOWS.phone, deviceScaleFactor: 2 }, `?shadow=${way}`);
  for (const from of [3, 9, 16]) {
    const rows: Buffer[] = [];
    for (let i = 0; i < STEPS; i++) {
      await page.evaluate((asked) => window.trial.show(asked), {
        accident: 0,
        seconds: 5,
        more: { seconds: from + i * STEP },
      });
      const picture = await page.screenshot({ scale: 'device' });
      rows.push(await sharp(picture).extract(TOWN).greyscale().raw().toBuffer());
    }
    let [back, worst, moved, gone] = [0, 0, 0, 0];
    for (let at = 0; at < TOWN.width * TOWN.height; at++) {
      const values = rows.map((row) => row[at] ?? 0);
      let [up, down] = [0, 0];
      for (let i = 1; i < STEPS; i++) {
        const by = (values[i] ?? 0) - (values[i - 1] ?? 0);
        if (by > 0) up += by;
        else down -= by;
      }
      const flicker = Math.min(up, down);
      moved += Math.max(up, down);
      gone += flicker;
      worst = Math.max(worst, flicker);
      if (flicker >= SEEN) back++;
    }
    console.log(
      `${way.padEnd(8)} from ${String(from).padStart(2)} s: ${back} pixels flicker, worst ${worst} of 255, ` +
        `${((100 * gone) / moved).toFixed(1)}% of all change goes back`,
    );
  }
  await page.close();
}
await trial.close();
