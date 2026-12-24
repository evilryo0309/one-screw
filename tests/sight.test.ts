import assert from 'node:assert/strict';
import { test } from 'node:test';
import type { Box } from '../town/boxes.ts';
import type { View } from '../town/layout.ts';
import { seen } from '../town/sight.ts';

/** Far out on the x axis, looking home. The screen's 100 px of height cover 20 m at zero. */
const view: View = {
  screen: [200, 100],
  at: [1000, 0, 0],
  lookAt: [0, 0, 0],
  fov: 1.145877,
  town: { x: [0, 200], y: [0, 100] },
};
const box = (piece: string, part: Box['part'], x: number, y: Box['y'], z: Box['z']): Box => ({
  piece,
  part,
  x: [0, 0.1],
  y,
  z,
  at: [x, 0, 0],
  faces: 0,
  lift: 0,
  roll: 0,
});
const cart = box('flour', 'flour', 0, [-4, 4], [-2, 2]);

const flour = ({ part }: Box) => part === 'flour';
const bridge = ({ part }: Box) => part === 'bridge';

const close = (value: number, wanted: number) =>
  assert.ok(Math.abs(value - wanted) < 0.03 * wanted + 0.01, `${value} is not ${wanted}`);

test('a part in the open is seen whole, and its size is the side of a square as large as what is seen', () => {
  const { share, side } = seen(view, [cart], flour);
  assert.equal(share, 1);
  // 8 m by 4 m is 40 px by 20 px.
  close(side, Math.sqrt(800));
});

test('what stands nearer to the camera covers a part, and what stands behind it does not', () => {
  const quarter = box('mast', 'crane', 5, [2, 9], [-9, 9]);
  const { share, side } = seen(view, [cart, quarter], flour);
  close(share, 0.75);
  close(side, Math.sqrt(600));
  assert.equal(seen(view, [cart, { ...quarter, at: [-5, 0, 0] }], flour).share, 1);
});

test('two boxes of the same part never cover each other', () => {
  const top = box('flour top', 'flour', 1, [-2, 2], [-2, 2]);
  assert.equal(seen(view, [cart, top], flour).share, 1);
});

test('a lifted leaf seen from its edge is whole, but small', () => {
  const leaf: Box = { ...box('leaf', 'bridge', 0, [-4, 4], [0, 0.1]), x: [0, 4] };
  close(seen(view, [{ ...leaf, lift: 90 }], bridge).side, Math.sqrt(40 * 20));
  assert.ok(seen(view, [leaf], bridge).side < 10);
});

test('a part beside the screen is not seen at all', () => {
  assert.deepEqual(seen(view, [{ ...cart, at: [0, 30, 0] }], flour), { share: 0, side: 0 });
});
