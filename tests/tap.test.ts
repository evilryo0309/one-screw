import assert from 'node:assert/strict';
import { test } from 'node:test';
import type { View } from '../town/layout.ts';
import { project, smallestSide } from '../town/tap.ts';

/** Ten metres out on the x axis, looking home. The screen's 100 px of height cover 20 m there. */
const view: View = {
  screen: [200, 100],
  at: [10, 0, 0],
  lookAt: [0, 0, 0],
  fov: 90,
  town: { x: [0, 200], y: [0, 100] },
};

test('from +x, the y axis runs to the right of the screen and z runs up', () => {
  assert.deepEqual(project(view, [0, 0, 0]).map(Math.round), [100, 50]);
  assert.deepEqual(project(view, [0, 2, 0]).map(Math.round), [110, 50]);
  assert.deepEqual(project(view, [0, 0, 4]).map(Math.round), [100, 30]);
  // Half as far away, twice as large.
  assert.deepEqual(project(view, [5, 2, 0]).map(Math.round), [120, 50]);
});

test('a finger gets the shorter side of what a part covers on the screen', () => {
  assert.equal(
    Math.round(
      smallestSide(view, [
        [0, -2, 0],
        [0, 2, 0],
        [0, -2, 6],
        [0, 2, 6],
      ]),
    ),
    20,
  );
});
