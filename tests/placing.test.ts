import assert from 'node:assert/strict';
import { test } from 'node:test';
import { layout } from '../town/layout.ts';
import type { Moment } from '../town/moment.ts';
import { placesOf } from '../town/placing.ts';

const still: Moment = {
  tram: { at: [4.2, 2.1, 0], faces: -90 },
  flour: { at: [-4.4, 2.5, 0], faces: -90 },
  boat: { at: [1.3, 2.1, -0.35], faces: -90 },
  bridge: 0,
  crane: { faces: -107, crate: [-2.2, 0.3, 0.15] },
  mill: { turned: 0, sack: 0 },
  signal: 0,
};
const near = (seen: readonly number[], wanted: readonly number[], by = 0.01) => {
  for (const [i, v] of seen.entries())
    assert.ok(Math.abs(v - (wanted[i] ?? 0)) < by, `${seen} is not ${wanted}`);
};

test('a cart stands where the simulation says and looks along its rails', () => {
  const { tram } = placesOf(layout, still);
  assert.deepEqual([tram.at, tram.faces], [[4.2, 2.1, 0], -90]);
});

test('the bridge lifts its free end round the hinge', () => {
  const { leaf } = placesOf(layout, { ...still, bridge: 75 });
  assert.deepEqual([leaf.at, leaf.faces, leaf.lift], [[0.55, -0.8, 0], 0, 75]);
});

test('the sails turn round the shaft of the mill', () => {
  const { sails } = placesOf(layout, { ...still, mill: { turned: 672, sack: 1 } });
  assert.deepEqual([sails.at, sails.faces, sails.roll], [[-5.02, 1.59, 2.45], -40, 672]);
});

test('a sack that was dropped rides in the bed of the cart, behind its nose', () => {
  const moment: Moment = { ...still, flour: { at: [-2, 1.3, 0], faces: 0 }, mill: { turned: 0, sack: 1 } };
  const { sack } = placesOf(layout, moment);
  near(sack.at, [-2.19, 1.3, 0.27]);
  assert.equal(sack.faces, 0);
});

test('a sack that was not dropped yet waits on the mill, above the cart', () => {
  const { sack } = placesOf(layout, still);
  assert.ok(sack.at[2] > 0.6);
  assert.ok(Math.hypot(sack.at[0] + 5.75, sack.at[1] - 2.2) < 1, `${sack.at}`);
});

test('the rope hangs straight down from the arm to the crate that the crane carries', () => {
  const crate = [1.3, 2.4, 0.15] as const;
  const { rope, hook } = placesOf(layout, { ...still, crane: { faces: -7.59, crate } });
  near(rope.at.slice(0, 2), [1.3, 2.54], 0.12);
  assert.equal(rope.lift, -90);
  near([hook.at[2] + (rope.length ?? 0)], [rope.at[2]]);
  assert.ok(hook.at[2] > 0.65 && hook.at[2] < 1.2, `${hook.at}`);
});

test('the hook stays above the crate all the way, also where the crate goes over the boat', () => {
  const { points } = layout.crane.swing;
  const { armFrom, armTo, crate: box } = layout.crane;
  const low = points.filter((crate, i) => {
    const faces = armFrom + ((armTo - armFrom) * i) / (points.length - 1);
    const { hook } = placesOf(layout, { ...still, crane: { faces, crate } });
    return hook.at[2] < crate[2] + box.size[2] + 0.4;
  });
  assert.deepEqual(low, []);
});

test('the hook is pulled up once the boat has taken the crate away', () => {
  const { hook } = placesOf(layout, { ...still, crane: { faces: -7.59, crate: [1.3, -1.96, 0] } });
  assert.ok(hook.at[2] > 1.5, `${hook.at}`);
});

test('both chains reach from the top of the frame to the free end of the lifted bridge', () => {
  const { 'chain left': chain } = placesOf(layout, { ...still, bridge: 90 });
  const { at, faces, lift, length = 0 } = chain;
  const [turn, up] = [(faces * Math.PI) / 180, (lift * Math.PI) / 180];
  const end = [
    at[0] + Math.cos(turn) * Math.cos(up) * length,
    at[1] + Math.sin(turn) * Math.cos(up) * length,
    at[2] + Math.sin(up) * length,
  ];
  near(end, [0.55, -0.2, 1.4], 0.08);
});
