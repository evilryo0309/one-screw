import assert from 'node:assert/strict';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import sharp from 'sharp';
import { planOf } from '../src/night-lanterns/plans.ts';
import { layout } from '../town/layout.ts';
import { project } from '../town/tap.ts';

/** As far from the screw as an eye takes in with it, in pixels of the page. */
const BESIDE = 130;

for (const name of ['phone', 'sideways', 'desktop'] as const)
  test(`nothing small floats beside the screw and looks as if it matters: ${name}`, async () => {
    const { view, plate, post } = planOf(layout, name);
    const file = fileURLToPath(new URL(`../src/night-lanterns/assets/${name}/wet.webp`, import.meta.url));
    // the alpha of this picture is 0 on open water
    const { data, info } = await sharp(file)
      .extractChannel('alpha')
      .raw()
      .toBuffer({ resolveWithObject: true });
    const { width } = info;
    const sharpness = width / plate[0];
    const [x, y] = project(view, [post.at[0], post.at[1], layout.canal.water]);
    const foot = [
      ((plate[0] - view.screen[0]) / 2 + x) * sharpness,
      ((plate[1] - view.screen[1]) / 2 + y) * sharpness,
    ] as const;
    const seen = new Uint8Array(data.length);
    const floating: string[] = [];
    for (let from = 0; from < data.length; from++) {
      if (seen[from] || (data[from] ?? 0) < 128) continue;
      seen[from] = 1;
      const thing = [from];
      let nearest = Number.POSITIVE_INFINITY;
      for (const at of thing) {
        const [px, py] = [at % width, Math.floor(at / width)];
        nearest = Math.min(nearest, Math.hypot(px - foot[0], py - foot[1]));
        for (const next of [at - 1, at + 1, at - width, at + width])
          if (!seen[next] && (data[next] ?? 0) >= 128) {
            seen[next] = 1;
            thing.push(next);
          }
      }
      const large = thing.length / sharpness ** 2;
      const isPost = nearest < 1;
      if (!isPost && nearest < BESIDE * sharpness && large > 40 && large < 6000)
        floating.push(`${large.toFixed(0)} px² ${(nearest / sharpness).toFixed(0)} px from it`);
    }
    assert.deepEqual(floating, []);
  });
