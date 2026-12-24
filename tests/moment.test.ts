import assert from 'node:assert/strict';
import { test } from 'node:test';
import { play } from '../src/rules/play.ts';
import { layout } from '../town/layout.ts';
import { blend, momentOf } from '../town/moment.ts';
import { quiet } from './small-town.ts';

const at = (tick: number, accident = quiet()) => {
  const state = play(layout, accident).states[tick];
  assert.ok(state);
  return momentOf(layout, accident, state);
};

test('at the start the tram points to the front, the bridge is flat and the crate hangs over its pile', () => {
  const moment = at(0);
  assert.deepEqual(moment.tram, { at: [4.2, 2.1, 0], faces: -90 });
  assert.deepEqual(moment.boat, { at: [1.3, 2.1, -0.35], faces: -90 });
  assert.equal(moment.bridge, 0);
  // The hold is (2.7, -0.36) from the crane, so the arm is 2.7239 long. The pile is 0.8 to its west, so 2.6037 south.
  assert.equal(moment.crane.faces, -107.0794);
  assert.deepEqual(moment.crane.crate, [-2.2, 0.2962, 0.15]);
});

test('when the crane has swung, the crate goes with the boat and the arm points at the hold', () => {
  const accident = quiet({ crane: [{ at: 0, to: 1, takes: 1 }], bridge: [{ at: 0, to: 1, takes: 1 }] });
  const moment = at(60, accident);
  assert.equal(moment.crane.faces, -7.5946);
  assert.equal(moment.bridge, 75);
  // The crate landed 0.44 m behind the middle of the boat, and the boat has gone on.
  assert.equal((moment.crane.crate[1] - moment.boat.at[1]).toFixed(2), '0.44');
  assert.ok(moment.boat.at[1] < 2);
});

test('half way between two ticks everything stands half way, and a cart turns the short way round', () => {
  const [a, b] = [at(0), at(0)];
  const half = blend(
    { ...a, tram: { at: [4, 2, 0], faces: 170 }, bridge: 10, mill: { turned: 0, sack: 0 } },
    { ...b, tram: { at: [4, 1, 0], faces: -170 }, bridge: 20, mill: { turned: 1.2, sack: 0.5 } },
    0.5,
  );
  assert.deepEqual(half.tram, { at: [4, 1.5, 0], faces: 180 });
  assert.equal(half.bridge, 15);
  assert.deepEqual(half.mill, { turned: 0.6, sack: 0.25 });
  assert.deepEqual(half.crane, a.crane);
});
