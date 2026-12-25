import assert from 'node:assert/strict';
import { test } from 'node:test';
import { Sharpness } from '../src/white-paper/sharpness.ts';

/** Draws for some seconds on a phone whose pictures take as long as it says for each number of pixels. */
function play(sharpness: Sharpness, seconds: number, takes: (ratio: number) => number, from = 0): number[] {
  const ratios = [sharpness.ratio(3)];
  for (let now = from; now < from + seconds * 1000; now += takes(sharpness.ratio(3)))
    if (sharpness.changesAt(now)) ratios.push(sharpness.ratio(3));
  return ratios;
}

test('a phone that keeps up gets two pixels for each css pixel, and an old screen gets what it has', () => {
  const sharpness = new Sharpness();
  assert.deepEqual(
    play(sharpness, 20, () => 16.7),
    [2],
  );
  assert.equal(sharpness.ratio(1), 1);
});

test('a phone whose pictures take too long gets coarser ones until it keeps up', () => {
  const steps = play(new Sharpness(), 20, (ratio) => 12 * ratio);
  assert.deepEqual(steps, [2, 1.5]);
  const slower = play(new Sharpness(), 20, (ratio) => 20 * ratio);
  assert.deepEqual(slower, [2, 1.5, 1.2]);
});

test('coarser pictures that do not help are taken back for good, as on a phone that saves power', () => {
  assert.deepEqual(
    play(new Sharpness(), 60, () => 33.3),
    [2, 1.5, 2],
  );
});

test('a stop between two games and one late picture count for nothing', () => {
  const sharpness = new Sharpness();
  for (let game = 0; game < 50; game++) {
    const ratios = play(sharpness, 0.5, () => 16.7, game * 1000);
    assert.deepEqual(ratios, [2]);
  }
  let pictures = 0;
  assert.deepEqual(
    play(sharpness, 20, () => (pictures++ % 10 ? 16.7 : 90), 60_000),
    [2],
  );
});
