import assert from 'node:assert/strict';
import { test } from 'node:test';
import { play } from '../src/rules/play.ts';
import { layout } from '../town/layout.ts';
import { momentOf } from '../town/moment.ts';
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
  assert.equal(moment.crane.faces, 189.8658);
  assert.deepEqual(moment.crane.crate, [-2.3005, 0.1999, 0.15]);
});

test('when the crane has swung, the crate goes with the boat and the arm points at the hold', () => {
  const accident = quiet({ crane: [{ at: 0, to: 1, takes: 1 }], bridge: [{ at: 0, to: 1, takes: 1 }] });
  const moment = at(60, accident);
  assert.equal(moment.crane.faces, 56.169);
  assert.equal(moment.bridge, 75);
  // The crate landed 0.44 m behind the middle of the boat, and the boat has gone on.
  assert.equal((moment.crane.crate[1] - moment.boat.at[1]).toFixed(2), '0.44');
  assert.ok(moment.boat.at[1] < 2);
});
