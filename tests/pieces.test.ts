import assert from 'node:assert/strict';
import { test } from 'node:test';
import type { Shown } from '../src/play/look.ts';
import { piecesAt, piecesOf } from '../src/tin/pieces.ts';
import { layout } from '../town/layout.ts';
import { placesOf } from '../town/placing.ts';
import { Player } from './player.ts';

/** What a look is given at the first crash, some real seconds after it. */
function crashed(age: number, calm = false): Shown {
  const player = new Player({ calm });
  player.rest();
  const { end, ...now } = player.now;
  assert.ok(end);
  return { ...now, end: { ...end, age } };
}

test('both toys of a crash jump, lean over, and stay on the ground', () => {
  const still = placesOf(layout, crashed(0).moment);
  const up = piecesAt(layout, crashed(0.15));
  const after = piecesAt(layout, crashed(1.5));
  for (const id of ['tram', 'flour'] as const) {
    assert.ok(up[id].at[2] > still[id].at[2] + 0.15, `${id} does not jump`);
    assert.equal(after[id].at[2], still[id].at[2]);
    assert.ok(Math.abs(after[id].roll) > 2 && Math.abs(after[id].roll) < 12);
  }
  assert.deepEqual(up.boat, still.boat);
  assert.ok(up.sack.at[2] > still.sack.at[2] + 0.15, 'the sack rides on the cart');
});

test('a held part shakes while time moves, and never with reduced motion', () => {
  const { end: _, ...now } = crashed(0);
  const held: Shown = { ...now, strains: ['tram'] };
  const xs = [0, 0.02, 0.04, 0.06].map((more) => piecesAt(layout, { ...held, seconds: 9 + more }).tram.at);
  assert.ok(new Set(xs.map(String)).size > 2);
  const [x, y] = placesOf(layout, held.moment).tram.at;
  for (const at of xs) assert.ok(Math.hypot(at[0] - x, at[1] - y) < 0.04);
  assert.deepEqual(piecesAt(layout, { ...held, calm: true }).tram.at, [x, y, 0]);
});

test('the sack belongs to the mill until it lies on the cart, and the crate to the crane until it lands', () => {
  const player = new Player();
  player.rest();
  player.do({ is: 'first' });
  assert.deepEqual(piecesOf(player.now.moment, 'flour'), ['flour']);
  assert.ok(piecesOf(player.now.moment, 'crane').includes('crate'));
  player.do({ is: 'last' });
  assert.deepEqual(piecesOf(player.now.moment, 'flour'), ['flour', 'sack']);
  assert.deepEqual(piecesOf(player.now.moment, 'boat'), ['boat', 'crate']);
});
