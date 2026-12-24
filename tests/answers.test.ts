import assert from 'node:assert/strict';
import { test } from 'node:test';
import { answers, faults } from '../src/rules/answers.ts';
import { quiet, smallTown, straight, withRoute } from './small-town.ts';

const home = (at: number) => ({ name: 'home', at, until: { seconds: 0 }, job: true }) as const;

test('the search finds every part and every stretch of time that saves the town', () => {
  // The flour cart has its job done at 3 m, then rolls on into the tram's line.
  const town = withRoute(smallTown(), 'flour', straight([5, -4.95, 0], [5, 5.05, 0], [home(3)]));
  const found = answers(town, quiet());
  // The job is done at tick 31. At tick 40 the cart stands 0.95 m from the tram's line, so 39 is the last tick.
  assert.deepEqual(found, [{ part: 'flour', from: 31, to: 39 }]);
});

test('an accident is fair only if it happens, can be saved, leaves half a second, and has no obvious answer', () => {
  const across = (job: number) =>
    withRoute(smallTown(), 'flour', straight([5, -4.95, 0], [5, 5.05, 0], [home(job)]));
  assert.deepEqual(faults(smallTown(), quiet()), ['nothing crashes']);
  assert.deepEqual(faults(across(9), quiet()), ['nothing saves the town']);
  assert.deepEqual(faults(across(3), quiet()), ['stopping flour saves the town, and flour is in the crash']);
  assert.deepEqual(faults(across(3.7), quiet()), [
    'stopping flour saves the town, and flour is in the crash',
    'flour leaves only 0.2 s',
  ]);
});

test('the tick of the crash itself is too late for the screw', () => {
  // The tram brushes the parked flour cart for one tick only, at 5 m.
  const town = withRoute(smallTown(), 'flour', straight([5, 0.9999, 0], [5, 1, 0], [home(0)]));
  const parked = { ...town, movers: { ...town.movers, flour: { ...town.movers.flour, speed: 0 } } };
  assert.deepEqual(answers(parked, quiet()), []);
});
